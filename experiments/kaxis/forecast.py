"""Experiment 2: forecast from two verifier calls whether more calls will help, then check.

    python -m experiments.kaxis.forecast                        # all default cells
    python -m experiments.kaxis.forecast --cells math_main math_repeat

No model calls. Writes results/kaxis/forecast.json and results/kaxis/forecast.md.

What it tests (NEW_EXPERIMENT_PLAN prediction P1): fit a model on the first two calls only and
predict A_k for k = 3..K on held-out problems. Refuted by a wrong sign of A_K - A_1 in a cell
whose interval excludes zero, or a mean absolute error above 3 points over k = 3..K.

The model is the theorem's: every answer a has a pass rate theta_a, and calls are independent
given the answer. A call passes when its score is at least --threshold (default 50; the share of
calls at exactly 0 or 100 is reported, since the model assumes calls are nearly pass/fail). The
pass rates of correct answers follow one Beta prior and those of wrong answers another, fitted by
the method of moments on the two calls of the training problems. On a held-out problem each
answer's pass rate is drawn from its posterior given its own two calls, the remaining k - 2 calls
are simulated, and Best-of-N is applied to the whole pool. The forecast for k = 1 and 2 is the
observed value. A_inf (k -> infinity) is the chance the correct answer has the strictly largest
drawn pass rate: the theorem's rho. Two folds by SHA-1 of the problem id; each fold is forecast
from the other.

The target is A_k computed on the same pass/fail calls (the forecast's own scale); A_k on the
raw 0-100 scores is shown next to it.

Independence checks (the model's key assumption):
  - call order: pass rate of each call index, with an interval; a drift means calls are not exchangeable;
  - fit: the number of passes out of K per answer against the count the two-call fit predicts
    (beta-binomial), with a parametric-bootstrap p-value; a misfit means calls are correlated
    beyond the answer's own pass rate;
  - batch effect (the 10-call MATH pools only): correlation of two-call means within a batch
    against across the two batches, which were collected on different days.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

from experiments.kaxis import data as kd
from experiments.kaxis import selectors as ks

OUT = kd.ROOT / "results" / "kaxis"


def r4(x):
    return None if x is None else round(float(x), 4)


def beta_moments(x, n=2):
    """Method-of-moments Beta(alpha, beta) for pass rates, from pass counts x out of n calls."""
    x = np.asarray(x, float)
    if len(x) == 0:
        return 1.0, 1.0
    m = x.mean() / n
    e2 = (x * (x - 1)).mean() / (n * (n - 1))
    var = e2 - m * m
    m = float(np.clip(m, 1e-3, 1 - 1e-3))
    var = float(np.clip(var, 1e-4, m * (1 - m) - 1e-4))
    common = m * (1 - m) / var - 1
    return m * common, (1 - m) * common


def betabinom_pmf(n, a, b):
    from math import lgamma, exp
    lb = lambda x, y: lgamma(x) + lgamma(y) - lgamma(x + y)
    lc = lambda n_, k_: lgamma(n_ + 1) - lgamma(k_ + 1) - lgamma(n_ - k_ + 1)
    return np.array([exp(lc(n, k) + lb(k + a, n - k + b) - lb(a, b)) for k in range(n + 1)])


def whole_pool(C, u, s, tie):
    f = ks.bon_drawn if tie == "drawn" else ks.bon_distinct
    return f(C, u, s)


def actual(pools, passes, raw, K, cap, seed):
    """Observed whole-pool A_k on pass/fail and raw calls, both tie-breaks: dict -> (problems, K)."""
    rng = np.random.default_rng(seed)
    out = {(scale, tie): np.zeros((len(pools), K)) for scale in ("pass", "raw") for tie in ("drawn", "distinct")}
    for i, p in enumerate(pools):
        C = p.counts[None, :]
        for k in range(1, K + 1):
            cs = ks.combos(K, k, cap, rng)
            for scale, M in (("pass", passes[i]), ("raw", raw[i])):
                for tie in ("drawn", "distinct"):
                    out[(scale, tie)][i, k - 1] = np.mean([whole_pool(C, p.correct, M[:, list(c)].sum(1), tie)[0] for c in cs])
    return out


def forecast(pools, passes, K, sims, seed, kmax_extra=(10,)):
    """Forecast A_k (k = 1..max(K, extra)) and A_inf for each problem from its first two calls."""
    rng = np.random.default_rng(seed)
    ks_all = sorted(set(range(1, K + 1)) | {k for k in kmax_extra if k > K})
    out = {tie: np.zeros((len(pools), len(ks_all))) for tie in ("drawn", "distinct")}
    a_inf = np.zeros(len(pools))
    priors = {}
    for f in (0, 1):
        tr = [i for i, p in enumerate(pools) if kd.fold_of(p.pid) != f]
        x = {c: np.concatenate([passes[i][:, :2].sum(1)[pools[i].correct == c] for i in tr]) if tr else np.array([])
             for c in (0.0, 1.0)}
        priors[f] = {c: beta_moments(x[c]) for c in (0.0, 1.0)}
    for i, p in enumerate(pools):
        pr = priors[kd.fold_of(p.pid)]
        x2 = passes[i][:, :2].sum(1)
        a = np.array([pr[c][0] for c in p.correct]) + x2
        b = np.array([pr[c][1] for c in p.correct]) + 2 - x2
        theta = rng.beta(a[None, :], b[None, :], size=(sims, len(a)))
        C = np.broadcast_to(p.counts, theta.shape)
        for j, k in enumerate(ks_all):
            for tie in ("drawn", "distinct"):
                if k <= 2:
                    obs = [whole_pool(p.counts[None, :], p.correct, passes[i][:, list(c)].sum(1), tie)[0]
                           for c in ((0,), (1,))] if k == 1 else \
                          [whole_pool(p.counts[None, :], p.correct, x2, tie)[0]]
                    out[tie][i, j] = np.mean(obs)
                else:
                    s = x2[None, :] + rng.binomial(k - 2, theta)
                    f = ks.bon_drawn if tie == "drawn" else ks.bon_distinct
                    out[tie][i, j] = f(C, p.correct, s).mean()
        top = theta.max(1, keepdims=True)
        win = (theta == top)
        a_inf[i] = (win * p.correct).sum(1).mean()   # ties have probability zero
    return ks_all, out, a_inf, priors


def independence(pools, passes, raw, K, boot, seed):
    rng = np.random.default_rng(seed)
    res = {}
    allraw = np.concatenate([m.ravel() for m in raw])
    res["share_of_calls_at_0_or_100"] = r4(np.isin(allraw, (0, 100)).mean())
    per_call = np.array([[m[:, j].mean() for j in range(K)] for m in passes])   # (problems, K)
    res["pass_rate_by_call_index"] = {str(j): ks.est(per_call[:, j]) for j in range(K)}
    res["last_minus_first_call"] = ks.est(per_call[:, -1] - per_call[:, 0])
    # beta-binomial fit of the K-call pass counts, priors from calls 0 and 1 of all problems
    fit = {}
    for c, lab in ((1.0, "correct answers"), (0.0, "wrong answers")):
        x2 = np.concatenate([m[:, :2].sum(1)[p.correct == c] for p, m in zip(pools, passes)])
        xK = np.concatenate([m.sum(1)[p.correct == c] for p, m in zip(pools, passes)]).astype(int)
        if len(xK) < 10:
            continue
        a, b = beta_moments(x2)
        pmf = betabinom_pmf(K, a, b)
        obs = np.bincount(xK, minlength=K + 1)
        exp_ = pmf * len(xK)
        stat = float(((obs - exp_) ** 2 / np.maximum(exp_, 1e-9)).sum())
        sim = []
        for _ in range(boot):
            th = rng.beta(a, b, size=len(xK))
            xs = rng.binomial(K, th)
            o = np.bincount(xs, minlength=K + 1)
            sim.append(((o - exp_) ** 2 / np.maximum(exp_, 1e-9)).sum())
        fit[lab] = {"candidates": int(len(xK)), "prior_alpha_beta": [r4(a), r4(b)],
                    "observed_counts": obs.tolist(), "expected_counts": [r4(e) for e in exp_],
                    "chi_square": r4(stat), "bootstrap_p": r4(np.mean(np.array(sim) >= stat))}
    res["beta_binomial_fit_of_K_call_pass_counts"] = fit
    if K >= 10:
        means = lambda js: np.concatenate([m[:, js].mean(1) for m in raw])
        within = np.corrcoef(means([0, 1]), means([2, 3]))[0, 1]
        within2 = np.corrcoef(means([5, 6]), means([7, 8]))[0, 1]
        across = np.corrcoef(means([0, 1]), means([5, 6]))[0, 1]
        across2 = np.corrcoef(means([2, 3]), means([7, 8]))[0, 1]
        res["batch_effect_two_call_mean_correlations"] = {
            "within batch 1": r4(within), "within batch 2": r4(within2),
            "across batches": [r4(across), r4(across2)],
            "within minus across (mean)": r4((within + within2 - across - across2) / 2)}
    return res


def run_judge(judge, pools, args):
    K = judge.calls
    raw = [kd.call_matrix(judge, p) for p in pools]
    passes = [(m >= args.threshold).astype(float) for m in raw]
    act = actual(pools, passes, raw, K, args.combos, args.seed)
    ks_all, fc, a_inf, priors = forecast(pools, passes, K, args.sims, args.seed + 1)
    res = {"judge": judge.name, "calls": K, "problems": len(pools), "threshold": args.threshold,
           "priors_by_fold": {str(f): {("correct" if c else "wrong"): [r4(x) for x in v] for c, v in pr.items()}
                              for f, pr in priors.items()},
           "by_tie_break": {}}
    for tie in ("drawn", "distinct"):
        A, Araw, F = act[("pass", tie)], act[("raw", tie)], fc[tie]
        jK = ks_all.index(K)
        err = [abs(F[:, ks_all.index(k)].mean() - A[:, k - 1].mean()) for k in range(3, K + 1)]
        d_act = ks.est(A[:, K - 1] - A[:, 0])
        d_fc = float(F[:, jK].mean() - F[:, 0].mean())
        sign_ok = (np.sign(d_fc) == np.sign(d_act["mean"])) or (d_act["ci95"][0] <= 0 <= d_act["ci95"][1])
        W1, tau1, TV1 = (x.mean() for x in (
            np.array([[ks.decompose(p.counts[None, :], p.correct, passes[i][:, [j]].sum(1), tie)[q][0]
                       for j in range(K)] for i, p in enumerate(pools)]).mean(1)[:, None] for q in range(3)))
        res["by_tie_break"][tie] = {
            "k": ks_all,
            "forecast_A_k": [r4(x) for x in F.mean(0)],
            "actual_A_k_pass_fail": [r4(x) for x in A.mean(0)],
            "actual_A_k_raw_scores": [r4(x) for x in Araw.mean(0)],
            "forecast_A_inf (rho)": r4(a_inf.mean()) if tie == "drawn" else None,
            "actual_A_K_minus_A_1": d_act,
            "forecast_A_K_minus_A_1": r4(d_fc),
            "mean_abs_error_k3_to_K": r4(np.mean(err)) if err else None,
            "crossover (theorem b): rho - W_1 vs tau_1 * V_1": {
                "rho": r4(a_inf.mean()), "W_1": r4(W1), "tau_1": r4(tau1), "tau_1_V_1": r4(TV1),
                "predicts_more_calls_help_in_the_limit": bool(a_inf.mean() - W1 > TV1)} if tie == "drawn" else None,
            "P1_refuted": bool((not sign_ok) or (err and np.mean(err) > args.max_error)),
        }
    res["independence_checks"] = independence(pools, passes, raw, K, args.boot, args.seed + 2)
    return res


def markdown(results):
    lines = ["# Experiment 2: two-call forecast", ""]
    for cell in results["cells"]:
        lines.append(f"## {cell['label']}")
        for r in cell["judges"]:
            lines += ["", f"### {r['judge']} ({r['problems']} problems, {r['calls']} calls)", ""]
            for tie, v in r["by_tie_break"].items():
                lines.append(f"Ties over {tie}: forecast vs actual A_k (pass/fail scale)")
                lines.append("")
                lines.append("| k | " + " | ".join(str(k) for k in v["k"]) + " |")
                lines.append("|---|" + "---|" * len(v["k"]))
                lines.append("| forecast | " + " | ".join(f"{100 * x:.1f}" for x in v["forecast_A_k"]) + " |")
                act = v["actual_A_k_pass_fail"] + [None] * (len(v["k"]) - len(v["actual_A_k_pass_fail"]))
                lines.append("| actual | " + " | ".join("" if x is None else f"{100 * x:.1f}" for x in act) + " |")
                lines.append("")
                lines.append(f"- P1 refuted: {v['P1_refuted']}; mean abs error k=3..K: {v['mean_abs_error_k3_to_K']}")
                if v.get("crossover (theorem b): rho - W_1 vs tau_1 * V_1"):
                    lines.append(f"- Crossover: {json.dumps(v['crossover (theorem b): rho - W_1 vs tau_1 * V_1'])}")
                lines.append("")
            lines.append(f"Independence checks: `{json.dumps(r['independence_checks'])[:1500]}`")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    kd.add_common_args(ap)
    ap.add_argument("--threshold", type=float, default=50.0, help="a call passes at this score or above")
    ap.add_argument("--sims", type=int, default=300, help="posterior simulations per problem")
    ap.add_argument("--combos", type=int, default=10)
    ap.add_argument("--boot", type=int, default=2000, help="parametric bootstrap draws for the fit test")
    ap.add_argument("--max-error", type=float, default=0.03, help="P1 is refuted above this mean absolute error")
    ap.add_argument("--out", default="forecast")
    args = ap.parse_args()
    results = {"note": "See experiments/kaxis/forecast.py. No model calls.", "set": args.set, "cells": []}
    for cell in kd.load_cells(args.cells):
        sets = kd.problem_sets(cell, args.set)
        out = {"cell": cell.name, "label": cell.label, "judges": []}
        for judge in cell.judges:
            if judge.calls < 3 or (args.judges and judge.name not in args.judges):
                continue
            pools = sets[judge.name][: args.max_problems] if args.max_problems else sets[judge.name]
            if len(pools) < 4:
                continue
            print(f"{cell.label} / {judge.name}: {len(pools)} problems", flush=True)
            r = run_judge(judge, pools, args)
            for tie, v in r["by_tie_break"].items():
                print(f"   ties over {tie}: forecast {v['forecast_A_k']}  actual {v['actual_A_k_pass_fail']}  P1 refuted {v['P1_refuted']}")
            out["judges"].append(r)
        results["cells"].append(out)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{args.out}.json").write_text(json.dumps(results, indent=1) + "\n")
    (OUT / f"{args.out}.md").write_text(markdown(results))
    print(f"Wrote results/kaxis/{args.out}.json and .md")


if __name__ == "__main__":
    main()
