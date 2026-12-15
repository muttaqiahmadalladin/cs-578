"""Experiment 3: turn the tie rate up and down by coarsening the scores, and watch A_K - A_1.

    python -m experiments.kaxis.tie_dial
    python -m experiments.kaxis.tie_dial --levels 2 3 5 11 101 --cells math_main mul_gemini

No model calls. Writes results/kaxis/tie_dial.json and results/kaxis/tie_dial.md.

Every single call is rounded to L evenly spaced levels on 0-100 (L = 101 keeps the integer
scores; L = 2 makes every call pass/fail at 50), and the k-call score is the sum of the rounded
calls. Fewer levels means more one-call ties. This replaces the paper's Jev rounding result,
whose rule was chosen after seeing the scores: here the grid of levels is fixed in advance and
applied to every judge.

For each (cell, judge, L) on the whole pool: A_1 and A_K for the three Best-of-N tie-breaks
(drawn copies, distinct answers, most frequent), the decomposition W, tau, tau*V at k = 1 and K,
the share of pools with a top-score tie, and two reference values: the random-ballot vote
q = the correct answer's share of the parsed answers (what A_1 equals when every answer ties) and
the distinct-answer value (what A_1 equals under the distinct tie-break when everything ties).

What it tests (prediction P4, written out so it can be fixed before the run):
  P4a  With more one-call ties, the paper's A_1 moves toward the random-ballot vote q: across L,
       within each (cell, judge), the Spearman correlation between the one-call top-tie share and
       |A_1(drawn) - q| is at most -0.5.
  P4b  The vote's effect at one call, A_1(drawn) - A_1(distinct), grows with the tie share in the
       direction of q minus the distinct-answer value: Spearman(tie share, A_1(drawn) - A_1(distinct))
       has the sign of (q - distinct value) and size at least 0.5.
  P4c  Removing the vote removes most of the dial's effect on A_K - A_1: the range of
       A_K - A_1 across L is smaller under the distinct tie-break than under the drawn one.
Refuted where a check fails in a cell with at least 30 problems. These operationalise the plan's
P4 (Spearman >= 0.5, no sign flip); change them here before running if you want different ones.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

from experiments.kaxis import data as kd
from experiments.kaxis import selectors as ks

OUT = kd.ROOT / "results" / "kaxis"
TIES = {"drawn": ks.bon_drawn, "distinct": ks.bon_distinct, "mode": ks.bon_mode}


def r4(x):
    return None if x is None else round(float(x), 4)


def coarsen(M, L):
    return np.round(M / 100.0 * (L - 1))


def run_judge(judge, pools, args):
    K = judge.calls
    raw = [kd.call_matrix(judge, p) for p in pools]
    q = np.array([(p.counts * p.correct).sum() / p.counts.sum() for p in pools])
    dv = np.array([p.correct.mean() for p in pools])
    rng = np.random.default_rng(args.seed)
    res = {"judge": judge.name, "calls": K, "problems": len(pools),
           "random_ballot_vote_q": r4(q.mean()), "distinct_answer_value": r4(dv.mean()), "levels": {}}
    rows = []
    for L in args.levels:
        A = {(t, k): np.zeros(len(pools)) for t in TIES for k in (1, K)}
        dec = {k: np.zeros((len(pools), 3)) for k in (1, K)}
        tie_share = np.zeros(len(pools))
        for i, (p, M) in enumerate(zip(pools, raw)):
            Q = coarsen(M, L)
            C = p.counts[None, :]
            for k in sorted({1, K}):
                cs = ks.combos(K, k, args.combos, rng)
                for t, f in TIES.items():
                    A[(t, k)][i] = np.mean([f(C, p.correct, Q[:, list(c)].sum(1))[0] for c in cs])
                dec[k][i] = np.mean([[x[0] for x in ks.decompose(C, p.correct, Q[:, list(c)].sum(1), "drawn")] for c in cs], 0)
                if k == 1:
                    tie_share[i] = np.mean([ks.top_mask(Q[:, list(c)].sum(1)[None, :], C > 0)[0].sum() > 1 for c in cs])
        entry = {"one_call_top_tie_share": r4(tie_share.mean())}
        for t in TIES:
            entry[f"A_1 ties over {t}"] = r4(A[(t, 1)].mean())
            entry[f"A_K ties over {t}"] = r4(A[(t, K)].mean())
            entry[f"A_K - A_1 ties over {t}"] = ks.est(A[(t, K)] - A[(t, 1)])
        for k in sorted({1, K}):
            entry[f"decomposition k={k}"] = {"W": r4(dec[k][:, 0].mean()), "tau": r4(dec[k][:, 1].mean()),
                                             "tau_times_V": r4(dec[k][:, 2].mean())}
        res["levels"][str(L)] = entry
        rows.append((L, tie_share.mean(), A[("drawn", 1)].mean(), A[("distinct", 1)].mean(),
                     A[("drawn", K)].mean() - A[("drawn", 1)].mean(),
                     A[("distinct", K)].mean() - A[("distinct", 1)].mean()))
    rows = np.array(rows)
    if len(rows) >= 3:
        tie, a1d, a1x, dd, dx = rows[:, 1], rows[:, 2], rows[:, 3], rows[:, 4], rows[:, 5]
        s_a = ks.spearman(tie, np.abs(a1d - q.mean()))
        s_b = ks.spearman(tie, a1d - a1x)
        want_b = np.sign(q.mean() - dv.mean())
        enough = len(pools) >= 30
        res["P4"] = {
            "P4a spearman(tie share, |A_1 drawn - q|)": r4(s_a),
            "P4a refuted": bool(enough and s_a is not None and s_a > -0.5),
            "P4b spearman(tie share, A_1 drawn - A_1 distinct)": r4(s_b), "P4b expected sign": int(want_b),
            "P4b refuted": bool(enough and s_b is not None and (np.sign(s_b) != want_b or abs(s_b) < 0.5)),
            "P4c range of A_K - A_1 across L, drawn vs distinct": [r4(np.ptp(dd)), r4(np.ptp(dx))],
            "P4c refuted": bool(enough and K > 1 and np.ptp(dx) >= np.ptp(dd)),
            "note": "Checks need K > 1 for P4c and at least three levels; cells under 30 problems are reported, not judged.",
        }
    return res


def markdown(results):
    lines = ["# Experiment 3: tie-rate dial", ""]
    for cell in results["cells"]:
        lines.append(f"## {cell['label']}")
        for r in cell["judges"]:
            lines += ["", f"### {r['judge']} ({r['problems']} problems, {r['calls']} calls); "
                          f"random-ballot q = {r['random_ballot_vote_q']}, distinct value = {r['distinct_answer_value']}", "",
                      "| Levels | one-call tie share | A_1 drawn | A_K drawn | A_1 distinct | A_K distinct | A_1 mode | A_K mode |",
                      "|---|---|---|---|---|---|---|---|"]
            for L, e in r["levels"].items():
                lines.append(f"| {L} | {e['one_call_top_tie_share']} | " + " | ".join(
                    f"{100 * e[f'A_{k} ties over {t}']:.1f}" for t in ("drawn", "distinct", "mode") for k in ("1", "K")) + " |")
            if "P4" in r:
                lines.append("")
                lines.append(f"P4: `{json.dumps(r['P4'])}`")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    kd.add_common_args(ap)
    ap.add_argument("--levels", type=int, nargs="+", default=[2, 3, 5, 11, 101])
    ap.add_argument("--combos", type=int, default=10)
    ap.add_argument("--out", default="tie_dial")
    args = ap.parse_args()
    results = {"note": "See experiments/kaxis/tie_dial.py. No model calls.", "set": args.set, "cells": []}
    for cell in kd.load_cells(args.cells):
        sets = kd.problem_sets(cell, args.set)
        out = {"cell": cell.name, "label": cell.label, "judges": []}
        for judge in cell.judges:
            if args.judges and judge.name not in args.judges:
                continue
            pools = sets[judge.name][: args.max_problems] if args.max_problems else sets[judge.name]
            if len(pools) < 4:
                continue
            print(f"{cell.label} / {judge.name}: {len(pools)} problems", flush=True)
            r = run_judge(judge, pools, args)
            if "P4" in r:
                print("   " + json.dumps({k: v for k, v in r["P4"].items() if "refuted" in k}))
            out["judges"].append(r)
        results["cells"].append(out)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{args.out}.json").write_text(json.dumps(results, indent=1) + "\n")
    (OUT / f"{args.out}.md").write_text(markdown(results))
    print(f"Wrote results/kaxis/{args.out}.json and .md")


if __name__ == "__main__":
    main()
