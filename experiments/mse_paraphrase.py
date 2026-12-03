"""Paraphrase-augmented pools for the Math Stack Exchange task, to reach N = 64.

    python -m experiments.mse_paraphrase generate --model gpt-6-luna      # 4 rewrites per answer
    python -m experiments.mse_paraphrase generate --model gpt-6.1-terra   # 4 more
    python -m experiments.mse_paraphrase score                            # Jev on every rewrite
    python -m experiments.mse_paraphrase analyse

Every answer, accepted or not, is rewritten the same number of times, and a rewrite inherits
its source's label. So the share of accepted candidates stays at 1/R whatever the pool size, and
every answer gets the same number of draws from the verifier. A pool of 9R candidates still
holds only R distinct answers: this tests how the verifier's sensitivity to wording plays out as
N grows, not 9R independent answers. Analysis fixed before scoring: data/mse/PREREGISTRATION.md.
"""
import argparse
import json
import os
import sys
import threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from experiments.jev_theory import finite_pool
from experiments.jev_verify import MODEL, call, secret_key
from experiments.mse import A_CHARS, DATA, QUESTION, Q_CHARS, load_scores, questions, state, vote_share
from experiments.revision_checks import boot_ci

ROOT = Path(__file__).resolve().parent.parent
MODELS = ["gpt-6-luna", "gpt-6.1-terra"]
PER_MODEL = 4
NS = [1, 2, 4, 8, 16, 32, 64]
PROMPT = (
    "Below is a question from a mathematics question-and-answer site and one answer that was posted to it. "
    "Rewrite the answer in your own words. Keep exactly the same mathematical content: the same claims, the "
    "same method, the same steps and the same final result, including any mistakes. Do not correct, improve, "
    "shorten or extend it, and do not add comments about it. Keep roughly the same length and keep the "
    "mathematical notation. Do not use any tools. Reply with only the rewritten answer.\n\n"
    "QUESTION: {title}\n\n{body}\n\nANSWER TO REWRITE:\n{answer}"
)


def generate(args):
    from llm.codex import run_jobs
    jobs = []
    for j in range(PER_MODEL):  # one rewrite of every answer, then the next, so a stopped run stays balanced
        for q in questions()[: args.limit]:
            for a in q["answers"]:
                jobs.append({"id": f"{q['qid']}|{a['aid']}|{j}", "qid": q["qid"], "aid": a["aid"], "j": j,
                             "prompt": PROMPT.format(title=q["title"], body=q["body"][:Q_CHARS], answer=a["text"][:A_CHARS])})
    if args.reverse:  # a second machine works from the other end of the same list
        jobs.reverse()
    print(f"{len(jobs)} rewrites wanted from {args.model}", flush=True)
    run_jobs(jobs, args.model, DATA / f"paraphrases_{args.model}.jsonl", workers=args.workers, effort="none")


def load_paraphrases():
    """(qid, aid) -> list of (pid, text), interleaving the models so truncation stays balanced across them."""
    per_model = {}
    for m in MODELS:
        path = DATA / f"paraphrases_{m}.jsonl"
        d = defaultdict(dict)
        if path.exists():
            for line in path.read_text().splitlines():
                r = json.loads(line)
                if "error" not in r and len(r["response"].strip()) >= 30:
                    d[(r["qid"], r["aid"])][r["j"]] = r["response"].strip()
        per_model[m] = d
    out = defaultdict(list)
    for j in range(PER_MODEL):
        for m in MODELS:
            for key, by_j in per_model[m].items():
                if j in by_j:
                    out[key].append((f"{key[0]}|{key[1]}|{m}|{j}", by_j[j]))
    return out


def score(args):
    para = load_paraphrases()
    out = DATA / "jev_scores_paraphrase.jsonl"
    seen = {json.loads(l)["id"] for l in out.read_text().splitlines()} if out.exists() else set()
    todo = []
    for q in questions():
        for a in q["answers"]:
            for pid, text in para.get((q["qid"], a["aid"]), []):
                if pid not in seen:
                    todo.append((q, a, pid, text))
    print(f"{len(todo)} rewrites to score", flush=True)
    if args.dry_run or not todo:
        return
    key = os.environ.get("TYPESAFE_API_KEY") or secret_key() or sys.exit("Set TYPESAFE_API_KEY or secrets.yaml.")
    lock = threading.Lock()

    def work(item):
        q, a, pid, text = item
        resp = call({"model": MODEL, "state": state(q, {**a, "text": text}, "nodate"),
                     "questions": {"accepted": {"type": "noul", "instructions": QUESTION}}}, key)
        return {"id": pid, "qid": q["qid"], "aid": a["aid"], "model": resp.get("model"),
                "usage": resp.get("usage"), "score": resp["answers"]["accepted"]["noul"]}

    with ThreadPoolExecutor(args.workers) as ex, out.open("a") as f:
        for i, rec in enumerate(ex.map(work, todo), 1):
            with lock:
                f.write(json.dumps(rec) + "\n")
                f.flush()
            if i % 500 == 0 or i == len(todo):
                print(f"{i}/{len(todo)} requests done", flush=True)


def analyse(_args):
    Q = questions()
    orig = load_scores("nodate")
    ps = defaultdict(list)
    for line in (DATA / "jev_scores_paraphrase.jsonl").read_text().splitlines():
        r = json.loads(line)
        ps[(r["qid"], r["aid"])].append((r["id"], 100 * float(r["score"])))
    rows, shifts, within, between, used_k = [], [], [], [], []
    for q in Q:
        k = min(len(ps.get((q["qid"], a["aid"]), [])) for a in q["answers"])  # same number of rewrites for every answer
        if k == 0:
            continue
        used_k.append(k)
        share = vote_share(q)
        S, acc, vs, is_orig = [], [], [], []
        for a, sh in zip(q["answers"], share):
            o = orig[(q["qid"], a["aid"])]
            p = [s for _, s in sorted(ps[(q["qid"], a["aid"])])[:k]]
            shifts.append(np.mean(p) - o)
            within.append(np.std(p + [o]))
            for s, flag in [(o, True)] + [(x, False) for x in p]:
                S.append(s); acc.append(float(a["accepted"])); vs.append(sh); is_orig.append(flag)
        S, acc, vs, is_orig = map(np.array, (S, acc, vs, is_orig))
        between.append(np.std([orig[(q["qid"], a["aid"])] for a in q["answers"]]))
        ns = [n for n in NS if n <= len(S)]
        rows.append({"qid": q["qid"], "pool": len(S), "R": len(q["answers"]),
                     "acc": {n: finite_pool(S, acc, n) for n in ns}, "votes": {n: finite_pool(S, vs, n) for n in ns},
                     "orig_acc": {n: finite_pool(S[is_orig], acc[is_orig], n) for n in NS if n <= is_orig.sum()},
                     "top_from_accepted": float(acc[S == S.max()].mean())})
    full = [r for r in rows if r["pool"] >= 64]
    out = {"questions_with_rewrites": len(rows), "questions_with_pool_64": len(full),
           "rewrites_per_answer_used": {"min": int(min(used_k)), "median": float(np.median(used_k)), "max": int(max(used_k))},
           "rewrite_minus_original_score": {"mean": round(float(np.mean(shifts)), 3), "ci95": boot_ci(np.array(shifts))},
           "score_sd_within_answer": round(float(np.mean(within)), 3),
           "score_sd_between_answers_in_question": round(float(np.mean(between)), 3)}
    for name in ("acc", "votes"):
        C = np.array([[r[name][n] for n in NS] for r in full])
        A = C.mean(0)
        out["accepted" if name == "acc" else "vote_share"] = {
            "N": NS, "value": A.round(4).tolist(), "peak_N": NS[int(A.argmax())],
            "change_8_to_64": {"change": round(float(A[6] - A[3]), 4), "ci95": boot_ci(C[:, 6] - C[:, 3])},
            "change_1_to_64": {"change": round(float(A[6] - A[0]), 4), "ci95": boot_ci(C[:, 6] - C[:, 0])},
            "change_peak_to_64": {"change": round(float(A[6] - A.max()), 4), "ci95": boot_ci(C[:, 6] - C[:, int(A.argmax())])}}
    out["originals_only_accepted"] = {str(n): round(float(np.mean([r["orig_acc"][n] for r in full if n in r["orig_acc"]])), 4) for n in (1, 2, 4, 8)}
    out["top_scored_candidate_comes_from_accepted_answer"] = round(float(np.mean([r["top_from_accepted"] for r in full])), 4)
    (ROOT / "results" / "mse_paraphrase.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


def p_target_top(s_t, rivals, n):
    """Chance the target outscores n - 1 rivals drawn without replacement (ties split evenly). Exact."""
    from math import comb
    rivals = np.asarray(rivals, float)
    D, m = len(rivals), n - 1
    if m == 0:
        return 1.0
    e = int((rivals == s_t).sum())
    lower = int((rivals < s_t).sum())
    total = comb(D, m)
    return sum(comb(e, j) * comb(lower, m - j) / total / (j + 1) for j in range(0, min(e, m) + 1))


def field(_args):
    """One real target among a growing field of rivals (the 'one accepted answer' design).

    The target is always present, so N is the size of the field and the value is the chance
    the target has the top score. Rivals are the other human answers and their rewrites. The
    reference line gives every rewrite its source's score: rewrites add no new ideas, so a
    verifier that ignored wording would sit on it. The style check replaces the target by one
    rewrite of itself and uses rewrites only, so every candidate is model-written.
    """
    Q = questions()
    orig = load_scores("nodate")
    ps = defaultdict(list)
    for line in (DATA / "jev_scores_paraphrase.jsonl").read_text().splitlines():
        r = json.loads(line)
        ps[(r["qid"], r["aid"])].append((r["id"], 100 * float(r["score"])))
    targets = {
        "accepted": lambda q: next(a for a in q["answers"] if a["accepted"]),
        # 'best' = the single most upvoted answer; questions with a tie for most votes are left out
        "most_upvoted": lambda q: (lambda top: top[0] if len(top) == 1 else None)(
            [a for a in q["answers"] if a["votes"] == max(b["votes"] for b in q["answers"])]),
    }
    out = {}
    for tname, pick in targets.items():
        rows = defaultdict(list)
        for q in Q:
            tgt = pick(q)
            others = [a for a in q["answers"] if tgt is not None and a["aid"] != tgt["aid"]]
            if tgt is None:
                continue
            k = min(len(ps.get((q["qid"], a["aid"]), [])) for a in q["answers"])
            if k == 0:
                continue
            s_t = orig[(q["qid"], tgt["aid"])]
            o_scores = [orig[(q["qid"], a["aid"])] for a in others]
            rew = {a["aid"]: [s for _, s in sorted(ps[(q["qid"], a["aid"])])[:k]] for a in q["answers"]}
            rivals = o_scores + [s for a in others for s in rew[a["aid"]]]
            reference = o_scores + [orig[(q["qid"], a["aid"])] for a in others for _ in range(k)]
            rew_rivals = [s for a in others for s in rew[a["aid"]]]
            for n in NS:
                if n - 1 > len(rivals):
                    continue
                rows[("actual", n)].append(p_target_top(s_t, rivals, n))
                rows[("reference", n)].append(p_target_top(s_t, reference, n))
                if n - 1 <= len(o_scores):
                    rows[("human_only", n)].append(p_target_top(s_t, o_scores, n))
                if n - 1 <= len(rew_rivals):
                    rows[("all_rewritten", n)].append(float(np.mean([p_target_top(s, rew_rivals, n) for s in rew[tgt["aid"]]])))
        res = {"questions": len(rows[("actual", 1)])}
        for series in ("actual", "reference", "human_only", "all_rewritten"):
            res[series] = {str(n): round(float(np.mean(rows[(series, n)])), 4) for n in NS if rows.get((series, n))}
            res[series + "_questions"] = {str(n): len(rows[(series, n)]) for n in NS if rows.get((series, n))}
        res["chance"] = {str(n): round(1 / n, 4) for n in NS}
        for n in (8, 64):
            a, r = np.array(rows[("actual", n)]), np.array(rows[("reference", n)])
            if len(a) and len(a) == len(r):
                res[f"wording_gap_at_{n}"] = {"reference_minus_actual": round(float((r - a).mean()), 4), "ci95": boot_ci(r - a)}
        out[tname] = res
    (ROOT / "results" / "mse_field.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["generate", "score", "analyse", "field"])
    ap.add_argument("--model", choices=MODELS, default=MODELS[0])
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=36)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--reverse", action="store_true", help="work through the job list from the end")
    args = ap.parse_args()
    {"generate": generate, "score": score, "analyse": analyse, "field": field}[args.command](args)
