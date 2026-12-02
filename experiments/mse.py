"""Third task: choosing the accepted answer among human answers on Math Stack Exchange.

    python -m experiments.mse score --condition nodate     # Jev, one request per answer
    python -m experiments.mse score --condition date       # same, with posting time shown
    python -m experiments.mse analyse

No generator: the candidates are the human answers to a question, and Best-of-N draws N of them
without replacement. The verifier scores each answer on its own ("was this answer accepted?").
Two rewards for the selected answer: accepted or not (one per question, the asker's choice), and
its share of the question's upvotes (graded, the community's choice). Neither is an exact ground
truth, which is the point of the task.

Analysis and predictions were fixed before scoring: data/mse/PREREGISTRATION.md.
"""
import argparse
import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from experiments.jev_theory import finite_pool
from experiments.jev_verify import MODEL, call, secret_key
from experiments.revision_checks import boot_ci

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "mse"
SETTING = ("A question from a mathematics question-and-answer site, and one of the answers posted to it. "
           "The asker can mark at most one answer as accepted.")
QUESTION = "Was `answer` marked as the accepted answer by the asker?"
# MSE_SET=large16 switches to the second question set: 16 to 30 human answers each, N up to 16.
SET = os.environ.get("MSE_SET", "main")
SUFFIX = "" if SET == "main" else f"_{SET}"
NS = [1, 2, 3, 4, 5, 6, 7, 8] if SET == "main" else [1, 2, 4, 8, 12, 16]  # every question has at least max(NS) answers
TOP = NS[-1]
Q_CHARS, A_CHARS = 2000, 4000


def questions():
    # split on "\n" only: answer text can contain other Unicode line separators
    return [json.loads(l) for l in (DATA / f"mse_answers{SUFFIX}.jsonl").read_text().split("\n") if l]


def state(q, a, condition):
    s = {"setting": SETTING, "question_title": q["title"], "question_body": q["body"][:Q_CHARS],
         "answer": a["text"][:A_CHARS]}
    if condition == "date":
        s["answer_posted_hours_after_question"] = a["hours_after_question"]
        s["answers_posted_before_this_one"] = a["order"] - 1
    return s


def score(args):
    out = DATA / f"jev_scores_{args.condition}{SUFFIX}.jsonl"
    seen = {json.loads(l)["id"] for l in out.read_text().splitlines()} if out.exists() else set()
    todo = [(q, a) for q in questions()[: args.limit] for a in q["answers"] if f"{q['qid']}|{a['aid']}" not in seen]
    chars = sum(len(json.dumps(state(q, a, args.condition))) for q, a in todo)
    print(f"{args.condition}: {len(todo)} answers to score, about {chars // 4:,} input tokens", flush=True)
    if args.dry_run or not todo:
        return
    key = os.environ.get("TYPESAFE_API_KEY") or secret_key() or sys.exit("Set TYPESAFE_API_KEY or secrets.yaml.")
    lock = threading.Lock()

    def work(item):
        q, a = item
        resp = call({"model": MODEL, "state": state(q, a, args.condition),
                     "questions": {"accepted": {"type": "noul", "instructions": QUESTION}}}, key)
        return {"id": f"{q['qid']}|{a['aid']}", "qid": q["qid"], "aid": a["aid"], "model": resp.get("model"),
                "usage": resp.get("usage"), "score": resp["answers"]["accepted"]["noul"]}

    with ThreadPoolExecutor(args.workers) as ex, out.open("a") as f:
        for i, rec in enumerate(ex.map(work, todo), 1):
            with lock:
                f.write(json.dumps(rec) + "\n")
                f.flush()
            if i % 200 == 0 or i == len(todo):
                print(f"{i}/{len(todo)} requests done", flush=True)


def load_scores(condition):
    path = DATA / f"jev_scores_{condition}{SUFFIX}.jsonl"
    if not path.exists():
        return None
    return {(r["qid"], r["aid"]): 100 * float(r["score"]) for r in map(json.loads, path.read_text().splitlines())}


def vote_share(q):
    v = np.array([max(a["votes"], 0) for a in q["answers"]], float)
    return v / v.sum() if v.sum() > 0 else np.full(len(v), 1 / len(v))


def curves(Q, score_of, reward_of):
    """Per question: exact expected reward of the top-scored answer among N drawn without replacement, N in NS and N = R."""
    out = []
    for q in Q:
        S = np.array([score_of(q, a) for a in q["answers"]], float)
        U = np.asarray(reward_of(q), float)
        out.append([finite_pool(S, U, n) for n in NS] + [finite_pool(S, U, len(S))])
    return np.array(out)


def summarise(C):
    A = C.mean(0)
    i4, i8 = NS.index(4), NS.index(TOP)  # i8 is the largest common N (8 in the main set)
    return {"N": NS + ["all"], "value": A.round(4).tolist(), "peak_N": (NS + ["all"])[int(A.argmax())],
            "change_1_to_8": {"change": round(float(A[i8] - A[0]), 4), "ci95": boot_ci(C[:, i8] - C[:, 0])},
            "change_4_to_8": {"change": round(float(A[i8] - A[i4]), 4), "ci95": boot_ci(C[:, i8] - C[:, i4])},
            "change_8_to_all": {"change": round(float(A[-1] - A[i8]), 4), "ci95": boot_ci(C[:, -1] - C[:, i8])},
            "largest_common_N": TOP}


def analyse(_args):
    Q = questions()
    accepted = lambda q: [float(a["accepted"]) for a in q["answers"]]
    verifiers = {
        "random": lambda q, a: 0.0,
        "earliest answer": lambda q, a: -a["order"],
        "longest answer": lambda q, a: len(a["text"]),
        "most upvoted (oracle for votes)": lambda q, a: a["votes"],
    }
    for cond, label in (("nodate", "Jev"), ("date", "Jev, timing shown")):
        sc = load_scores(cond)
        if sc is not None and all((q["qid"], a["aid"]) in sc for q in Q for a in q["answers"]):
            verifiers[label] = lambda q, a, sc=sc: sc[(q["qid"], a["aid"])]
    out = {"questions": len(Q), "answers": sum(len(q["answers"]) for q in Q),
           "pool_size": {"min": min(len(q["answers"]) for q in Q), "median": float(np.median([len(q["answers"]) for q in Q])),
                         "max": max(len(q["answers"]) for q in Q)},
           "accepted": {}, "vote_share": {}}
    C = {}
    for name, f in verifiers.items():
        C[name] = (curves(Q, f, accepted), curves(Q, f, vote_share))
        out["accepted"][name], out["vote_share"][name] = summarise(C[name][0]), summarise(C[name][1])
    i8 = NS.index(TOP)
    tests = {"largest_common_N": TOP}
    if "Jev" in C:
        d = C["Jev"][0][:, i8] - C["random"][0][:, i8]
        tests["P1_jev_above_random_at_8"] = {"difference": round(float(d.mean()), 4), "ci95": boot_ci(d)}
        period = np.array([q["period"] for q in Q])
        a8 = C["Jev"][0][:, i8]
        rng = np.random.default_rng(0)
        o, r = a8[period == "old"], a8[period == "recent"]
        b = [o[rng.integers(0, len(o), len(o))].mean() - r[rng.integers(0, len(r), len(r))].mean() for _ in range(4000)]
        tests["P3_old_minus_recent_at_8"] = {"old": round(float(o.mean()), 4), "recent": round(float(r.mean()), 4),
                                             "difference": round(float(o.mean() - r.mean()), 4),
                                             "ci95": [round(float(x), 4) for x in np.percentile(b, [2.5, 97.5])]}
        tests["top_pick_is_accepted_full_pool"] = round(float(C["Jev"][0][:, -1].mean()), 4)
    if "Jev" in C and "Jev, timing shown" in C:
        d = C["Jev, timing shown"][0][:, i8] - C["Jev"][0][:, i8]
        tests["P2_timing_shown_minus_hidden_at_8"] = {"difference": round(float(d.mean()), 4), "ci95": boot_ci(d)}
    out["tests"] = tests
    (ROOT / "results" / f"mse_checks{SUFFIX}.json").write_text(json.dumps(out, indent=2))
    for reward in ("accepted", "vote_share"):
        print(reward)
        for name, r in out[reward].items():
            print(f"  {name:32s} {r['value']} peak {r['peak_N']} 1->8 {r['change_1_to_8']['change']:+.3f} {r['change_1_to_8']['ci95']} 8->all {r['change_8_to_all']['change']:+.3f} {r['change_8_to_all']['ci95']}")
    print(json.dumps(tests, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["score", "analyse"])
    ap.add_argument("--condition", choices=["nodate", "date"], default="nodate")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    score(args) if args.command == "score" else analyse(args)
