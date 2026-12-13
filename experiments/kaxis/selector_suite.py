"""Experiment 1: every selector, at every number of verifier calls, on every saved pool.

    python -m experiments.kaxis.selector_suite                     # all default cells
    python -m experiments.kaxis.selector_suite --cells math_main   # one cell
    python -m experiments.kaxis.selector_suite --max-problems 20   # quick check

No model calls. Writes results/kaxis/selector_suite.json and results/kaxis/selector_suite.md.

What it tests (NEW_EXPERIMENT_PLAN predictions P2 and P3):
  P2  Remove the vote. With top-score ties broken over distinct answers instead of drawn copies,
      five calls no longer hurt: A_K - A_1 >= -1 point for every judge. Refuted if the difference
      is below zero with a 95% interval that excludes zero.
  P3  The repaired selector is monotone. The cross-fitted combined selector (log copies + lambda times
      the score's log likelihood ratio) never falls as calls are added and is at least plurality
      minus 2 points. Refuted, for GPT Luna on MATH, if it falls below plurality - 2 (43.9 - 2 = 41.9).
  P3 post hoc. Added after the first run refuted P3: the same check on a second combined selector
      whose likelihood-ratio table can only rise with the score (selectors.fit_loglr_monotone) and
      whose lambda is fixed at 1, the value theorem part (c) gives, so nothing is tuned. The first
      selector and its P3 check are kept unchanged, so both results are reported.
It also checks theorem part (a), A = W + tau * V, on every pool (the identity must hold exactly).

For each cell and judge, on the judge's complete problems (mixed pools by default):
  - whole pool (N = pool size), exact, for k = 1..K calls: every selector in selectors.SELECTORS,
    the combined selector, pass@N; k-call scores average over up to --combos subsets of the K calls;
  - the decomposition W_k, tau_k, V_k for both Best-of-N tie-breaks;
  - curves A(N) for N in 1, 2, 4, ..., pool size at k = 1 and k = K (Monte Carlo, --draws draws per
    problem and budget, exact at the whole pool), with the total calls per row: N generations plus
    k verifier calls per distinct parsed answer drawn;
  - matched-compute plurality: plurality on N' = N + k * (distinct answers drawn) samples, capped at
    the pool size (so at the whole pool it is plain plurality);
  - paired contrasts with 95% percentile bootstrap intervals over problems (4,000 draws).
The combined selector is cross-fitted by problem (two folds by SHA-1 of the problem id): the
likelihood-ratio table and lambda are fitted on one fold (lambda chosen on the whole-pool accuracy
from a grid that includes 0 = plurality and inf = rank by score, ties to the most frequent) and
applied to the other.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from experiments.kaxis import data as kd
from experiments.kaxis import selectors as ks

ROOT = kd.ROOT
OUT = ROOT / "results" / "kaxis"
LAMBDAS = [0.0, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0, np.inf]
NS = [1, 2, 4, 8, 16, 32, 64, 128]


def r4(x):
    return None if x is None else round(float(x), 4)


def score_sets(M, k, cap, rng):
    """List of (D,) k-call score sums, one per subset of the calls."""
    return [M[:, list(c)].sum(1) for c in ks.combos(M.shape[1], k, cap, rng)]


def fit_combined(pools, mats, k, cap, seed):
    """Per fold: (loglr table, lambda) fitted on the other fold."""
    rng = np.random.default_rng(seed)
    fitted = {}
    for f in (0, 1):
        train = [i for i, p in enumerate(pools) if kd.fold_of(p.pid) != f]
        means, corr, per = [], [], []
        for i in train:
            sets = score_sets(mats[i], k, cap, rng)
            per.append(sets)
            for s in sets:
                means += list(s / k)
                corr += list(pools[i].correct)
        table = ks.fit_loglr(means, corr) if means else np.zeros(ks.BINS)
        best, best_acc = 0.0, -1.0
        for lam in LAMBDAS:
            acc = []
            for i, sets in zip(train, per):
                C = pools[i].counts[None, :]
                acc.append(np.mean([ks.combined(C, pools[i].correct, table[ks.score_bin(s / k)], lam)[0] for s in sets]))
            a = float(np.mean(acc)) if acc else 0.0
            if a > best_acc + 1e-12:
                best, best_acc = lam, a
        fitted[f] = (table, best)
    return fitted


MONO = "combined, monotone LR, lambda=1 (post hoc)"


def fit_monotone(pools, mats, k, cap, seed):
    """Per fold: monotone log-LR table fitted on the other fold; lambda fixed at 1."""
    rng = np.random.default_rng(seed)
    fitted = {}
    for f in (0, 1):
        means, corr = [], []
        for i, p in enumerate(pools):
            if kd.fold_of(p.pid) == f:
                continue
            for s in score_sets(mats[i], k, cap, rng):
                means += list(s / k)
                corr += list(p.correct)
        fitted[f] = (ks.fit_loglr_monotone(means, corr) if means else np.zeros(ks.BINS), 1.0)
    return fitted


def whole_pool_k(pools, mats, k, cap, seed, fitted, mono):
    """(problems, columns) whole-pool accuracies for one k, plus decomposition arrays."""
    rng = np.random.default_rng(seed)
    names = list(ks.SELECTORS) + ["combined (cross-fitted)", MONO, "pass@N"]
    acc = np.zeros((len(pools), len(names)))
    dec = np.zeros((len(pools), 6))   # W, tau, tauV for drawn, then distinct
    for i, (p, M) in enumerate(zip(pools, mats)):
        C = p.counts[None, :]
        table, lam = fitted[kd.fold_of(p.pid)]
        mtable = mono[kd.fold_of(p.pid)][0]
        rows, drows = [], []
        for s in score_sets(M, k, cap, rng):
            row = [f(C, p.correct, s)[0] for f in ks.SELECTORS.values()]
            row.append(ks.combined(C, p.correct, table[ks.score_bin(s / k)], lam)[0])
            row.append(ks.combined(C, p.correct, mtable[ks.score_bin(s / k)], 1.0)[0])
            row.append(ks.pass_at_n(C, p.correct)[0])
            rows.append(row)
            d = [x[0] for x in ks.decompose(C, p.correct, s, "drawn")] + \
                [x[0] for x in ks.decompose(C, p.correct, s, "distinct")]
            drows.append(d)
        acc[i] = np.mean(rows, 0)
        dec[i] = np.mean(drows, 0)
    return names, acc, dec


def curves(pools, mats, k, cap, ns, B, seed, fitted, mono):
    """Monte Carlo A(N) at this k: selector -> (problems, len(ns)); also distinct answers drawn."""
    rng = np.random.default_rng(seed)
    names = ["Best-of-N, ties over drawn copies", "Best-of-N, ties over distinct answers",
             "Best-of-N, ties to the most frequent", "score-weighted vote", "plurality",
             "combined (cross-fitted)", MONO, "pass@N"]
    out = {n: np.zeros((len(pools), len(ns))) for n in names}
    distinct = np.zeros((len(pools), len(ns)))
    for i, (p, M) in enumerate(zip(pools, mats)):
        sets = score_sets(M, k, cap, rng)
        table, lam = fitted[kd.fold_of(p.pid)]
        mtable = mono[kd.fold_of(p.pid)][0]
        for j, n in enumerate(ns):
            C = ks.draws(p, n, B, rng)
            distinct[i, j] = (C > 0).sum(1).mean()
            for name in names:
                if name == "plurality":
                    v = ks.plurality(C, p.correct).mean()
                elif name == "pass@N":
                    v = ks.pass_at_n(C, p.correct).mean()
                elif name == "combined (cross-fitted)":
                    v = np.mean([ks.combined(C, p.correct, table[ks.score_bin(s / k)], lam).mean() for s in sets])
                elif name == MONO:
                    v = np.mean([ks.combined(C, p.correct, mtable[ks.score_bin(s / k)], 1.0).mean() for s in sets])
                else:
                    v = np.mean([ks.SELECTORS[name](C, p.correct, s).mean() for s in sets])
                out[name][i, j] = v
    return out, distinct


def matched_plurality(pools, ns, distinct, k, B, seed):
    rng = np.random.default_rng(seed + 1)
    out = np.zeros((len(pools), len(ns)))
    for i, p in enumerate(pools):
        for j, n in enumerate(ns):
            n2 = int(min(p.size, round(n + k * distinct[i, j])))
            out[i, j] = ks.plurality(ks.draws(p, n2, B, rng), p.correct).mean()
    return out


def run_judge(cell, judge, pools, args):
    K = judge.calls
    mats = [kd.call_matrix(judge, p) for p in pools]
    R = max(p.size for p in pools)
    ns = [n for n in NS if n < R] + [R]
    res = {"judge": judge.name, "calls": K, "problems": len(pools), "N": ns, "by_k": {}}
    fitted_by_k, mono_by_k, acc_by_k = {}, {}, {}
    for k in range(1, K + 1):
        fitted = fit_combined(pools, mats, k, args.combos, args.seed + k)
        fitted_by_k[k] = fitted
        mono = fit_monotone(pools, mats, k, args.combos, args.seed + k)
        mono_by_k[k] = mono
        names, acc, dec = whole_pool_k(pools, mats, k, args.combos, args.seed + k, fitted, mono)
        acc_by_k[k] = acc
        total = acc[:, names.index("Best-of-N, ties over drawn copies")]
        ident = dec[:, 0] + dec[:, 2]
        res["by_k"][str(k)] = {
            "whole_pool": {n: r4(acc[:, i].mean()) for i, n in enumerate(names)},
            "lambda_by_fold": {str(f): ("inf" if np.isinf(v[1]) else v[1]) for f, v in fitted.items()},
            "decomposition_ties_over_drawn": {"W": r4(dec[:, 0].mean()), "tau": r4(dec[:, 1].mean()),
                                              "tau_times_V": r4(dec[:, 2].mean()),
                                              "identity_max_error": r4(np.abs(total - ident).max())},
            "decomposition_ties_over_distinct": {"W": r4(dec[:, 3].mean()), "tau": r4(dec[:, 4].mean()),
                                                 "tau_times_V": r4(dec[:, 5].mean())},
        }
    col = {n: i for i, n in enumerate(names)}
    A1, AK = acc_by_k[1], acc_by_k[K]
    contrasts = {}
    if K > 1:
        for n in ("Best-of-N, ties over drawn copies", "Best-of-N, ties over distinct answers",
                  "Best-of-N, ties to the most frequent", "score-weighted vote", "combined (cross-fitted)", MONO):
            contrasts[f"{n}: A_K - A_1"] = ks.est(AK[:, col[n]] - A1[:, col[n]])
    for k in (1, K):
        for n in ("Best-of-N, ties over drawn copies", "Best-of-N, ties over distinct answers",
                  "combined (cross-fitted)", MONO, "score-weighted vote"):
            contrasts[f"{n} minus plurality, k={k}"] = ks.est(acc_by_k[k][:, col[n]] - acc_by_k[k][:, col["plurality"]])
    contrasts["combined minus Best-of-N drawn (size of the selector artifact), k=1"] = ks.est(
        A1[:, col["combined (cross-fitted)"]] - A1[:, col["Best-of-N, ties over drawn copies"]])
    if K > 1:
        contrasts[f"combined minus Best-of-N drawn, k={K}"] = ks.est(
            AK[:, col["combined (cross-fitted)"]] - AK[:, col["Best-of-N, ties over drawn copies"]])
    for k in sorted({1, K}):
        for n in ("Best-of-N, ties over drawn copies", "Best-of-N, ties to the most frequent"):
            contrasts[f"{MONO} minus {n}, k={k}"] = ks.est(acc_by_k[k][:, col[MONO]] - acc_by_k[k][:, col[n]])
    res["contrasts"] = contrasts

    plur = float(A1[:, col["plurality"]].mean())

    def p3(name):
        comb = [float(acc_by_k[k][:, col[name]].mean()) for k in range(1, K + 1)]
        drops = [comb[i] - comb[i + 1] for i in range(len(comb) - 1)]
        worst = int(np.argmax(drops)) if drops else None
        drop_est = None if worst is None else ks.est(acc_by_k[worst + 2][:, col[name]]
                                                    - acc_by_k[worst + 1][:, col[name]])
        return {"combined_by_k": [r4(x) for x in comb], "plurality": r4(plur),
                "worst_step": None if worst is None else {"from_k": worst + 1, "to_k": worst + 2, "change": drop_est},
                "refuted": bool(min(comb) < plur - 0.02 or (drop_est is not None and drop_est["ci95"][1] < 0))}

    d_dist = contrasts.get("Best-of-N, ties over distinct answers: A_K - A_1")
    res["predictions"] = {
        "P2 distinct tie-break: A_K - A_1 >= -0.01, refuted if CI excludes 0 below": None if d_dist is None else {
            "estimate": d_dist, "refuted": bool(d_dist["ci95"][1] < 0)},
        "P3 combined selector monotone in k and >= plurality - 0.02": p3("combined (cross-fitted)"),
        "P3 post hoc, monotone LR with lambda=1: monotone in k and >= plurality - 0.02": p3(MONO),
    }

    if not args.no_curves:
        res["curves"] = {}
        for k in sorted({1, K}):
            cur, distinct = curves(pools, mats, k, args.combos, ns, args.draws, args.seed + 100 + k, fitted_by_k[k],
                                   mono_by_k[k])
            mp = matched_plurality(pools, ns, distinct, k, args.draws, args.seed + 200 + k)
            res["curves"][str(k)] = {
                "A(N)": {n: [r4(x) for x in v.mean(0)] for n, v in cur.items()},
                "matched-compute plurality": [r4(x) for x in mp.mean(0)],
                "total_calls_per_problem": [r4(n + k * d) for n, d in zip(ns, distinct.mean(0))],
                "distinct_parsed_answers_drawn": [r4(x) for x in distinct.mean(0)],
            }
    return res


def markdown(results):
    lines = ["# Experiment 1: selector suite", "",
             "Whole pool (N = pool size), mixed pools unless stated. Generated by "
             "`python -m experiments.kaxis.selector_suite`.", ""]
    for cell in results["cells"]:
        lines.append(f"## {cell['label']}")
        for r in cell["judges"]:
            K = r["calls"]
            lines += ["", f"### {r['judge']} ({r['problems']} problems, {K} calls)", ""]
            names = list(r["by_k"]["1"]["whole_pool"])
            lines.append("| Selector | " + " | ".join(f"k={k}" for k in range(1, K + 1)) + " |")
            lines.append("|---|" + "---|" * K)
            for n in names:
                lines.append(f"| {n} | " + " | ".join(f"{100 * r['by_k'][str(k)]['whole_pool'][n]:.1f}"
                                                     for k in range(1, K + 1)) + " |")
            lines.append("")
            for n, e in r["contrasts"].items():
                lines.append(f"- {n}: {100 * e['mean']:+.1f} [{100 * e['ci95'][0]:+.1f}, {100 * e['ci95'][1]:+.1f}]")
            for n, v in r["predictions"].items():
                if v is not None:
                    lines.append(f"- **{n}**: refuted = {v['refuted']}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    kd.add_common_args(ap)
    ap.add_argument("--combos", type=int, default=10, help="subsets of the calls averaged per k (default 10)")
    ap.add_argument("--draws", type=int, default=400, help="Monte Carlo draws per problem and budget (default 400)")
    ap.add_argument("--no-curves", action="store_true", help="whole pool only (much faster)")
    ap.add_argument("--out", default="selector_suite", help="output file stem in results/kaxis/")
    args = ap.parse_args()

    results = {"note": "See experiments/kaxis/selector_suite.py. No model calls.", "set": args.set, "cells": []}
    for cell in kd.load_cells(args.cells):
        sets = kd.problem_sets(cell, args.set)
        out = {"cell": cell.name, "label": cell.label, "judges": []}
        for judge in cell.judges:
            if args.judges and judge.name not in args.judges:
                continue
            pools = sets[judge.name][: args.max_problems] if args.max_problems else sets[judge.name]
            if len(pools) < 4:
                print(f"skip {cell.name} / {judge.name}: {len(pools)} complete problems")
                continue
            print(f"{cell.label} / {judge.name}: {len(pools)} problems, {judge.calls} calls", flush=True)
            r = run_judge(cell, judge, pools, args)
            out["judges"].append(r)
            for n, v in r["predictions"].items():
                if v is not None:
                    print(f"   {n}: {json.dumps(v)}")
        results["cells"].append(out)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{args.out}.json").write_text(json.dumps(results, indent=1) + "\n")
    (OUT / f"{args.out}.md").write_text(markdown(results))
    print(f"Wrote results/kaxis/{args.out}.json and .md")


if __name__ == "__main__":
    main()
