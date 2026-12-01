"""Jev as the verifier for the GPT replication (data/<tag>/generations.jsonl).

    python -m experiments.gpt_jev                 # score every distinct answer (resumes)
    python -m experiments.gpt_jev --analyse       # Best-of-N curves to N = 128

Uses the same Jev prompt as experiments/jev_verify.py, one request per distinct answer.
Curves are exact for drawing N of a problem's R saved answers without replacement.

The analysis also runs a held-out check that the Gemini analysis lacked. Each problem's
answers are split in two by sample index. The (p_j, m_j) estimated on one half predict the
curve with the finite-score formula, and the prediction is compared with the curve measured
on the other half, so the theory is tested on answers it has not seen.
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
from experiments.jev_verify import MODEL, QUESTION, SETTING, call, secret_key
from experiments.llm_run import plugin as _plugin
from llm.tasks import Multiplication, Trivia

ROOT = Path(__file__).resolve().parent.parent


def plugin(S, U, n):
    """Finite-score formula on the empirical (score, correct) pairs, as a float."""
    return float(np.atleast_1d(_plugin(S, U, n))[0])


TRIVIA_SETTING = "A proposed answer to a factual question. The answer may be wrong."
TRIVIA_QUESTION = "Is `proposed_answer` exactly the correct answer to `question`?"


def make_task(args):
    if getattr(args, "task", "mul") == "trivia":
        return Trivia(args.per_stratum)
    return Multiplication(args.per_stratum, strata=tuple(args.digits))


def load(args):
    """pid -> list of (answer key, correct) in sample order, for problems with all R answers."""
    task = make_task(args)
    probs = {p["pid"]: p for p in task.problems()}
    gens = defaultdict(dict)
    for line in (ROOT / "data" / args.tag / "generations.jsonl").read_text().splitlines():
        r = json.loads(line)
        if "error" not in r:
            gens[r["pid"]][int(r["id"].rsplit("_r", 1)[1])] = r["response"]
    out = {}
    for pid, by_k in gens.items():
        if all(k in by_k for k in range(args.responses)):
            out[pid] = task.grade([(probs[pid], by_k[k]) for k in range(args.responses)])
    return out, probs


def collect(args):
    answers, probs = load(args)
    out = ROOT / "data" / args.tag / "jev_scores_single.jsonl"
    seen = {json.loads(l)["id"] for l in out.read_text().splitlines()} if out.exists() else set()
    todo = [(pid, key) for pid, graded in answers.items()
            for key in sorted({k for k, _ in graded if k is not None}) if f"{pid}|{key}" not in seen]
    print(f"{len(answers)} complete problems, {len(todo)} distinct answers to score", flush=True)
    if args.dry_run or not todo:
        return
    key_ = os.environ.get("TYPESAFE_API_KEY") or secret_key() or sys.exit(
        "Set TYPESAFE_API_KEY or put typesafe_api_key in secrets.yaml (git-ignored).")
    lock = threading.Lock()

    def work(item):
        pid, key = item
        if getattr(args, "task", "mul") == "trivia":
            state = {"setting": TRIVIA_SETTING, "question": probs[pid]["question"], "proposed_answer": key}
            question = TRIVIA_QUESTION
        else:
            state = {"setting": SETTING, "a": probs[pid]["a"], "b": probs[pid]["b"], "claimed_product": int(key)}
            question = QUESTION
        resp = call({"model": MODEL, "state": state,
                     "questions": {"correct": {"type": "noul", "instructions": question}}}, key_)
        return {"id": f"{pid}|{key}", "pid": pid, "model": resp.get("model"), "usage": resp.get("usage"),
                "scores": {key: resp["answers"]["correct"]["noul"]}}

    with ThreadPoolExecutor(args.workers) as ex, out.open("a") as f:
        for i, rec in enumerate(ex.map(work, todo), 1):
            with lock:
                f.write(json.dumps(rec) + "\n")
                f.flush()
            if i % 200 == 0 or i == len(todo):
                print(f"{i}/{len(todo)} requests done", flush=True)


def auroc(S, U):
    pos, neg = S[U == 1], S[U == 0]
    if not len(pos) or not len(neg):
        return None
    return float(np.mean(pos[:, None] > neg[None, :]) + 0.5 * np.mean(pos[:, None] == neg[None, :]))


def analyse(args):
    score = {}
    for line in (ROOT / "data" / args.tag / "jev_scores_single.jsonl").read_text().splitlines():
        r = json.loads(line)
        for key, s in r["scores"].items():
            score[(r["pid"], key)] = 100 * float(s)
    return analyse_scores(args, score, MODEL, f"{args.tag}_jev")


def analyse_scores(args, score, verifier, out_name):
    """Best-of-N curves for any verifier given as {(pid, answer key): score}."""
    answers, probs = load(args)
    R = args.responses
    Ns = [n for n in (1, 2, 4, 8, 16, 32, 64, 128, 256) if n <= R]
    half = [n for n in Ns if n <= R // 2]
    rng = np.random.default_rng(0)
    items = []
    for pid, graded in answers.items():
        if not all((pid, k) in score for k, _ in graded if k is not None):
            continue
        S = np.array([-1.0 if k is None else score[(pid, k)] for k, _ in graded])
        U = np.array([c for _, c in graded], float)
        levels = np.unique(S)
        m = [U[S == v].mean() for v in levels]
        a, b = np.arange(R) % 2 == 0, np.arange(R) % 2 == 1  # two halves by sample index
        items.append({
            "pid": pid, "stratum": probs[pid]["stratum"], "S": S, "U": U,
            "curve": [finite_pool(S, U, n) for n in Ns], "auroc": auroc(S, U),
            "m_top": m[-1], "top_is_best": m[-1] == max(m) and m[-1] > 0,
            # held-out, kept as two separate directions: fit on one half, measure on the other.
            # (Averaging the two directions before correlating would put both halves on both
            # sides of the comparison and inflate the agreement.)
            "pred_ab": [plugin(S[a], U[a], n) for n in half], "meas_b": [finite_pool(S[b], U[b], n) for n in half],
            "pred_ba": [plugin(S[b], U[b], n) for n in half], "meas_a": [finite_pool(S[a], U[a], n) for n in half],
        })

    def summary(sub):
        C = np.array([x["curve"] for x in sub])
        idx = rng.integers(0, len(C), (2000, len(C)))
        boot = C[idx].mean(1)
        A = C.mean(0)

        def change(i, j):
            d = boot[:, j] - boot[:, i]
            return {"change": round(float(A[j] - A[i]), 4), "ci95": np.percentile(d, [2.5, 97.5]).round(4).tolist()}

        i8, last = Ns.index(8), len(Ns) - 1
        i8h = half.index(8)

        def direction(pk, mk):
            P, M = np.array([x[pk] for x in sub]), np.array([x[mk] for x in sub])
            dp, dm = P[:, -1] - P[:, i8h], M[:, -1] - M[:, i8h]
            ok = np.std(dp) > 0 and np.std(dm) > 0
            return {"predicted": P.mean(0).round(4).tolist(), "measured": M.mean(0).round(4).tolist(),
                    "per_problem_correlation_of_change_8_to_max": round(float(np.corrcoef(dp, dm)[0, 1]), 4) if ok else None}
        aur = [x["auroc"] for x in sub if x["auroc"] is not None]
        S_all, U_all = np.concatenate([x["S"] for x in sub]), np.concatenate([x["U"] for x in sub])
        return {
            "problems": len(sub), "N": Ns, "bon_accuracy": A.round(4).tolist(),
            "ci95": np.percentile(boot, [2.5, 97.5], axis=0).round(4).T.tolist(),
            "best_N": Ns[int(np.argmax(A))],
            f"change_8_to_{Ns[last]}": change(i8, last),
            "change_8_to_64": change(i8, Ns.index(64)) if 64 in Ns else None,
            "within_problem_auroc_mean": round(float(np.mean(aur)), 4) if aur else None,
            "problems_top_level_most_reliable": int(sum(x["top_is_best"] for x in sub)),
            "problems_top_level_all_wrong": int(sum(x["m_top"] == 0 for x in sub)),
            "coverage_any_correct": round(float(np.mean([x["U"].max() for x in sub])), 4),
            "predicted_pooled": [round(float(plugin(S_all, U_all, n)), 4) for n in Ns],
            "held_out": {"N": half, "fit_even_measure_odd": direction("pred_ab", "meas_b"),
                         "fit_odd_measure_even": direction("pred_ba", "meas_a")},
        }

    out = {"verifier": verifier, "generator_tag": args.tag}
    groups = defaultdict(list)
    for x in items:
        groups[x["stratum"]].append(x)
    for name, sub in list(sorted(groups.items())) + [("all", items)]:
        out[name] = r = summary(sub)
        last = f"change_8_to_{Ns[-1]}"
        print(f"{name:9s} n={r['problems']:3d} A(N)={r['bon_accuracy']} best N={r['best_N']} "
              f"8->{Ns[-1]} {r[last]['change']:+.3f} {r[last]['ci95']} AUROC={r['within_problem_auroc_mean']}")
    h = out["all"]["held_out"]
    for name in ("fit_even_measure_odd", "fit_odd_measure_even"):
        d = h[name]
        print(f"held-out {name}: predicted {d['predicted'][-1]} measured {d['measured'][-1]} at N={h['N'][-1]}, "
              f"corr of per-problem change {d['per_problem_correlation_of_change_8_to_max']}")
    (ROOT / "results" / f"{out_name}.json").write_text(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="gpt_luna_mul")
    ap.add_argument("--task", choices=["mul", "trivia"], default="mul")
    ap.add_argument("--digits", type=int, nargs="+", default=[4, 5])
    ap.add_argument("--per-stratum", type=int, default=25)
    ap.add_argument("--responses", type=int, default=128)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--analyse", action="store_true")
    args = ap.parse_args()
    analyse(args) if args.analyse else collect(args)
