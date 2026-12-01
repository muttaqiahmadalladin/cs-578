"""Second-task test of the vote and score-resolution findings, on the trivia answers.

    python -m experiments.trivia_checks

The rules below were fixed and committed before any verifier scored these answers
(data/trivia/PREREGISTRATION.md). Inputs: GPT Luna's 64 answers to 100 SimpleQA number and date
questions, Jev's score for each distinct answer, and five GPT Luna votes for each distinct
answer. Curves are exact for drawing N of a question's 64 answers; intervals are a seeded
bootstrap over questions. Writes results/trivia_checks.json.
"""
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from experiments.gpt_jev import load
from experiments.jev_theory import finite_pool
from experiments.revision_checks import boot_ci
from llm.tasks import parse_int

ROOT = Path(__file__).resolve().parent.parent
TAG = "gpt_luna_trivia"
ALL_N = list(range(1, 65))
# Fixed in advance: the same three rules as on multiplication (scores on a 0-100 scale).
RULES = {
    "as returned (two decimals)": lambda s: s,
    "rounded to one decimal": lambda s: math.floor(s / 10 + 0.5) * 10,
    "two levels, cut at 0.5": lambda s: float(s >= 50),
}


def curves(answers, score_of, pids):
    out = []
    for pid in pids:
        g = answers[pid]
        S = np.array([-1.0 if key is None else score_of(pid, key) for key, _ in g])
        U = np.array([c for _, c in g], float)
        out.append([finite_pool(S, U, n) for n in ALL_N])
    return np.array(out)


def summary(C):
    A = C.mean(0)
    return {"A1": round(float(A[0]), 4), "A8": round(float(A[7]), 4), "A64": round(float(A[63]), 4),
            "peak_N": int(A.argmax()) + 1, "peak_accuracy": round(float(A.max()), 4),
            "change_1_to_64": {"change": round(float(A[63] - A[0]), 4), "ci95": boot_ci(C[:, 63] - C[:, 0])},
            "change_8_to_64": {"change": round(float(A[63] - A[7]), 4), "ci95": boot_ci(C[:, 63] - C[:, 7])}}


def main():
    args = argparse.Namespace(task="trivia", tag=TAG, per_stratum=25, responses=64, digits=[4, 5])
    answers, _ = load(args)
    pids = sorted(answers)
    out = {"questions": len(pids), "coverage_any_correct": round(float(np.mean(
        [max(c for _, c in answers[p]) for p in pids])), 4)}

    jev_path = ROOT / "data" / TAG / "jev_scores_single.jsonl"
    if jev_path.exists():
        jev = {}
        for line in jev_path.read_text().splitlines():
            r = json.loads(line)
            for key, s in r["scores"].items():
                jev[(r["pid"], key)] = 100 * float(s)
        ok = [p for p in pids if all((p, k) in jev for k, _ in answers[p] if k is not None)]
        base = curves(answers, lambda p, k: jev[(p, k)], ok)
        res = {"questions": len(ok)}
        for name, rule in RULES.items():
            C = curves(answers, lambda p, k, rule=rule: rule(jev[(p, k)]), ok)
            res[name] = summary(C)
            res[name]["distinct_levels"] = int(len({rule(v) for v in jev.values()}))
            if not name.startswith("as returned"):
                d = C[:, 63] - base[:, 63]
                res[name]["A64_minus_as_returned"] = {"change": round(float(d.mean()), 4), "ci95": boot_ci(d)}
        out["jev_score_resolution"] = res

    vote_path = ROOT / "data" / TAG / "votes_gpt-6-luna.jsonl"
    if vote_path.exists():
        votes = defaultdict(dict)
        for line in vote_path.read_text().splitlines():
            r = json.loads(line)
            s = None if "error" in r else parse_int(r["response"])
            if s is not None:
                votes[(r["pid"], r["key"])][int(r["id"].rsplit("_k", 1)[1])] = float(np.clip(s, 0, 100))
        ok = [p for p in pids if all(all(j in votes[(p, k)] for j in range(5)) for k, _ in answers[p] if k is not None)]
        five = curves(answers, lambda p, k: float(np.mean([votes[(p, k)][j] for j in range(5)])), ok)
        ones = np.mean([curves(answers, lambda p, k, j=j: votes[(p, k)][j], ok) for j in range(5)], axis=0)
        d5, d1 = five[:, 63] - five[:, 7], ones[:, 63] - ones[:, 7]
        out["luna_votes"] = {
            "questions": len(ok), "five_votes": summary(five), "one_vote_average": summary(ones),
            "difference_in_change_8_to_64": {"change": round(float((d5 - d1).mean()), 4), "ci95": boot_ci(d5 - d1)},
            "difference_in_A64": {"change": round(float((five[:, 63] - ones[:, 63]).mean()), 4),
                                  "ci95": boot_ci(five[:, 63] - ones[:, 63])},
        }

    (ROOT / "results" / "trivia_checks.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
