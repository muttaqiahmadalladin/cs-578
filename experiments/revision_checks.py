"""Checks added after an internal review of the draft. Run: python -m experiments.revision_checks

All on Gemini's multiplication answers (64 per problem), exact finite-pool curves, intervals
from a seeded bootstrap over problems. Writes results/revision_checks.json.

1. Jev's peak over every integer budget (the paper had searched powers of two only), and
   whether its accuracy at N = 64 is below the single-sample accuracy.
2. Score resolution: the same Jev scores, rounded to tenths or cut to two levels at 0.5.
   Only the resolution changes, so this isolates it from everything else about the verifier.
3. Votes: the change from N = 8 to 64 with five averaged votes against the average over the
   five possible one-vote verifiers, on the 85 problems scored by every verifier.
"""
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from experiments.jev_theory import finite_pool, jev_scores
from experiments.score_priority import load_answers
from llm.tasks import parse_int

ROOT = Path(__file__).resolve().parent.parent
ALL_N = list(range(1, 65))


def boot_ci(d, seed=0, draws=4000):
    rng = np.random.default_rng(seed)
    d = np.asarray(d)
    b = d[rng.integers(0, len(d), (draws, len(d)))].mean(1)
    return [round(float(x), 4) for x in np.percentile(b, [2.5, 97.5])]


def curves(answers, score_of, pids):
    out = []
    for pid in pids:
        g = answers[pid]
        S = np.array([-1.0 if key is None else score_of(pid, key) for key, _ in g])
        U = np.array([c for _, c in g], float)
        out.append([finite_pool(S, U, n) for n in ALL_N])
    return np.array(out)


def load_votes(path):
    votes = defaultdict(dict)
    for line in path.read_text().splitlines():
        r = json.loads(line)
        s = None if "error" in r else parse_int(r["response"])
        if s is not None:
            votes[(r["pid"], r["key"])][int(r["id"].rsplit("_k", 1)[1])] = float(np.clip(s, 0, 100))
    return votes


def main():
    answers = load_answers()
    pids = sorted(answers)
    jev = jev_scores()  # 0-100
    out = {}

    # 1. peak over every N, and N = 64 against N = 1
    C = curves(answers, lambda p, k: jev[(p, k)], pids)
    A = C.mean(0)
    out["jev_integer_budgets"] = {
        "problems": len(pids), "peak_N": int(A.argmax()) + 1, "peak_accuracy": round(float(A.max()), 4),
        "A1": round(float(A[0]), 4), "A8": round(float(A[7]), 4), "A64": round(float(A[63]), 4),
        "change_peak_to_64": {"change": round(float(A[63] - A.max()), 4),
                              "ci95": boot_ci(C[:, 63] - C[:, int(A.argmax())])},
        "change_1_to_64": {"change": round(float(A[63] - A[0]), 4), "ci95": boot_ci(C[:, 63] - C[:, 0])},
    }

    # 2. score resolution (Jev scores are 0-100 with two decimals of the original 0-1 scale)
    rules = {
        "original (two decimals)": lambda s: s,
        "rounded to tenths": lambda s: math.floor(s / 10 + 0.5) * 10,
        "two levels, cut at 0.5": lambda s: float(s >= 50),
    }
    res = {}
    for name, rule in rules.items():
        Cr = curves(answers, lambda p, k, rule=rule: rule(jev[(p, k)]), pids)
        Ar = Cr.mean(0)
        res[name] = {"A8": round(float(Ar[7]), 4), "A64": round(float(Ar[63]), 4),
                     "peak_N": int(Ar.argmax()) + 1, "peak_accuracy": round(float(Ar.max()), 4),
                     "change_8_to_64": {"change": round(float(Ar[63] - Ar[7]), 4), "ci95": boot_ci(Cr[:, 63] - Cr[:, 7])},
                     "distinct_levels": int(len({rule(v) for v in jev.values()}))}
    base = curves(answers, lambda p, k: jev[(p, k)], pids)
    for name, rule in rules.items():
        if name.startswith("original"):
            continue
        Cr = curves(answers, lambda p, k, rule=rule: rule(jev[(p, k)]), pids)
        res[name]["A64_minus_original"] = {"change": round(float((Cr[:, 63] - base[:, 63]).mean()), 4),
                                           "ci95": boot_ci(Cr[:, 63] - base[:, 63])}
    out["jev_score_resolution"] = res

    # 3. five votes against the average one-vote verifier, same 85 problems
    gem = load_votes(ROOT / "data/full_mul/verifications_votes.jsonl")
    luna = load_votes(ROOT / "data/full_mul/votes_gpt-6-luna.jsonl")
    shared = [p for p in pids if all(all(j in gem[(p, k)] for j in range(5)) for k, _ in answers[p] if k is not None)]
    votes_out = {"problems": len(shared)}
    for name, v in (("Gemini", gem), ("GPT Luna", luna)):
        five = curves(answers, lambda p, k: float(np.mean([v[(p, k)][j] for j in range(5)])), shared)
        ones = np.mean([curves(answers, lambda p, k, j=j: v[(p, k)][j], shared) for j in range(5)], axis=0)
        d5, d1 = five[:, 63] - five[:, 7], ones[:, 63] - ones[:, 7]
        votes_out[name] = {
            "change_8_to_64_five_votes": round(float(d5.mean()), 4),
            "change_8_to_64_one_vote_average": round(float(d1.mean()), 4),
            "difference": {"change": round(float((d5 - d1).mean()), 4), "ci95": boot_ci(d5 - d1)},
            "A64_five_votes": round(float(five[:, 63].mean()), 4),
            "A64_one_vote_average": round(float(ones[:, 63].mean()), 4),
        }
    out["votes_five_vs_one"] = votes_out

    (ROOT / "results" / "revision_checks.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
