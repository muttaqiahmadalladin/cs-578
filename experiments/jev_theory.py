"""Apply the finite-score theory (THEORY.md) to the Jev scores.   python -m experiments.jev_theory

For every problem, the empirical (p_j, m_j) of Jev's scores over its 64 answers give a
predicted curve by Proposition 1 (an endless pool of answers like these) and the exact curve
for drawing from the 64 saved answers without replacement (Proposition 1'). Both are averaged
over problems (Section 7: never pool). Problems are split by Theorem 3: monotone m (no decline
possible) versus m dipping at the top level.
Also scores Jev on the 85 problems Gemini has five votes for, so the two compare like for like.
Writes results/llm_full_mul_jev_theory.json.
"""
import json
from collections import defaultdict
from math import comb
from pathlib import Path

import numpy as np

from bon import FiniteVerifier
from experiments.score_priority import ORDER, PROBS, load_answers, parse_int

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "full_mul"
Ns = np.array([1, 2, 4, 8, 16, 32, 64])


def jev_scores():
    score = {}
    for line in (DATA / "jev_scores_single.jsonl").read_text().splitlines():
        r = json.loads(line)
        for key, s in r["scores"].items():
            score[(r["pid"], key)] = 100 * float(s)
    return score


def finite_pool(S, U, N):
    """Exact BoN accuracy drawing N of the R saved answers without replacement (THEORY.md, 1').

    The top level in the draw is s_j with probability [C(n_<=j, N) - C(n_<j, N)] / C(R, N), and
    the pick within it is uniform, so it is correct with probability m_j. This is the quantity
    the measured curves estimate by Monte Carlo.
    """
    levels = np.unique(S)
    n = np.array([(S == v).sum() for v in levels])
    m = np.array([U[S == v].mean() for v in levels])
    upto = np.cumsum(n)
    return sum(m[j] * (comb(int(upto[j]), N) - comb(int(upto[j] - n[j]), N)) for j in range(len(levels))) / comb(len(S), N)


def gemini_five_vote_pids(answers):
    votes = defaultdict(set)
    for line in (DATA / "verifications_votes.jsonl").read_text().splitlines():
        r = json.loads(line)
        if "error" not in r and parse_int(r["response"]) is not None:
            votes[(r["pid"], r["key"])].add(int(r["id"].rsplit("_k", 1)[1]))
    return {pid for pid, g in answers.items()
            if all(set(range(5)) <= votes[(pid, k)] for k in {k for k, _ in g if k is not None})}


def main():
    answers, score = load_answers(), jev_scores()
    rows = []
    for pid, graded in answers.items():
        keys = {k for k, _ in graded if k is not None}
        if not all((pid, k) in score for k in keys):
            continue
        S = np.array([-1.0 if k is None else score[(pid, k)] for k, _ in graded])
        U = np.array([c for _, c in graded], float)
        levels = np.unique(S)
        p = np.array([(S == v).mean() for v in levels])
        m = np.array([U[S == v].mean() for v in levels])
        v = FiniteVerifier(levels, p, m)
        rows.append({"pid": pid, "stratum": PROBS[pid]["stratum"], "predicted": v.accuracy(Ns),
                     "exact": np.array([finite_pool(S, U, int(n)) for n in Ns]),
                     "m_top": m[-1], "top_dip": bool(m[-1] < m.max()),
                     "best_budget": v.best_budget(4096)})

    def summary(items):
        P, M = np.array([r["predicted"] for r in items]), np.array([r["exact"] for r in items])
        return {"problems": len(items), "predicted": P.mean(0).round(4).tolist(),
                "exact_finite_pool": M.mean(0).round(4).tolist(),
                "mean_m_top": round(float(np.mean([r["m_top"] for r in items])), 4),
                "change_8_to_64_exact": round(float((M[:, 6] - M[:, 3]).mean()), 4),
                "problems_declining_8_to_64": int(np.sum(M[:, 6] < M[:, 3] - 1e-9))}

    out = {"N": Ns.tolist(), "all": summary(rows)}
    for s in ORDER:
        out[s] = summary([r for r in rows if r["stratum"] == s])
    out["monotone_m"] = summary([r for r in rows if not r["top_dip"]])
    out["top_dip_m"] = summary([r for r in rows if r["top_dip"]])
    bb = [r["best_budget"] for r in rows if r["top_dip"]]
    out["top_dip_m"]["best_budget_median"] = float(np.median(bb))
    shared = gemini_five_vote_pids(answers)
    out["gemini_85"] = summary([r for r in rows if r["pid"] in shared])

    for k in ["all", "monotone_m", "top_dip_m", "gemini_85"]:
        r = out[k]
        print(f"{k:11s} n={r['problems']:3d} exact={r['exact_finite_pool']} predicted={r['predicted']} "
              f"m_top={r['mean_m_top']} declining={r['problems_declining_8_to_64']}")
    (ROOT / "results" / "llm_full_mul_jev_theory.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
