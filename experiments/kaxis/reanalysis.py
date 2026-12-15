"""Free reanalyses for the ICML plan (NEXT_EXPERIMENTS.md, step 1). No model calls.

    python -m experiments.kaxis.reanalysis            # MATH main and the 10-call pools
    python -m experiments.kaxis.reanalysis --quick    # 40 problems, few draws, for a smoke test

Writes results/kaxis/reanalysis.json and results/kaxis/reanalysis.md.

1b  Crossover test on many points. The theorem says A_k -> rho (the chance the correct answer has
    the strictly highest pass rate), so more calls help in the limit exactly when
    rho - W_1 > tau_1 V_1. rho is estimated by the two-call model of forecast.py (cross-fitted by
    fold; it uses correctness labels, so it is a diagnostic). Points: each judge x MATH level, each
    judge x subject, and each judge x number of samples N. The measured change is A_5 - A_1 on the
    raw 0-100 scores with ties over drawn copies.
1c  Forecast against simple baselines, on held-out folds: the two-call model, A_2 carried flat, a
    line in 1/k through A_1 and A_2, and the A_2-anchored curve shape of the other fold.
1d  A count-aware Bayes selector, cross-fitted: logit P(correct | log count, log share) from a
    logistic fit on the other fold, plus the beta-binomial log likelihood ratio of the answer's
    pass count out of k calls (pass = score >= 50), priors fitted on the other fold. Pick the
    argmax; ties uniformly over distinct answers. Under the model it is the Bayes rule, so it should
    not get worse as k grows.
1e  Calls against samples: accuracy and mean verifier calls on the grid N x k for plurality, the
    draw rule and the Bayes selector.
1f  The random-sample baseline: the share of correct samples, on mixed pools and on all problems.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from math import lgamma

import numpy as np

from experiments.kaxis import data as kd
from experiments.kaxis import forecast as fc
from experiments.kaxis import selectors as ks

OUT = kd.ROOT / "results" / "kaxis"
THRESH = 50


def r4(x):
    return None if x is None else round(float(x), 4)


# ---------------------------------------------------------------------------------------------
# Shared pieces

def meta():
    d = json.loads((kd.MATH / "main_problems.json").read_text())
    return {p["pid"]: (p["level"], p["subject"]) for p in d["problems"]}


def subset_mean(fn, M, k, cap, rng):
    cs = ks.combos(M.shape[1], k, cap, rng)
    return np.mean([fn(M[:, list(c)]) for c in cs], axis=0)


def posterior_params(pools, passes, n_fit=2):
    """Per problem, Beta posterior (a, b) for each answer from its first n_fit calls; priors by
    correctness fitted on the other fold (as forecast.py)."""
    priors = {}
    for f in (0, 1):
        tr = [i for i, p in enumerate(pools) if kd.fold_of(p.pid) != f]
        priors[f] = {}
        for c in (0.0, 1.0):
            x = np.concatenate([passes[i][:, :n_fit].sum(1)[pools[i].correct == c] for i in tr])
            priors[f][c] = fc.beta_moments(x, n=n_fit)
    out = []
    for i, p in enumerate(pools):
        pr = priors[kd.fold_of(p.pid)]
        x = passes[i][:, :n_fit].sum(1)
        a = np.array([pr[c][0] for c in p.correct]) + x
        b = np.array([pr[c][1] for c in p.correct]) + n_fit - x
        out.append((a, b))
    return out


def rho_of(C, u, a, b, rng, sims=400):
    """Chance the correct answer has the strictly highest pass rate among answers present in C."""
    theta = rng.beta(a[None, :], b[None, :], size=(sims, len(a)))
    out = np.zeros(C.shape[0])
    for r in range(C.shape[0]):
        present = C[r] > 0
        t = np.where(present[None, :], theta, -1.0)
        win = t.argmax(1)
        out[r] = (u[win] > 0).mean()
    return out


# ---------------------------------------------------------------------------------------------
# 1b crossover

def crossover(pools, raw, passes, groups, Ns, B, cap, seed):
    rng = np.random.default_rng(seed)
    post = posterior_params(pools, passes)
    K = raw[0].shape[1]
    rows = []                      # per problem, per N: (rho, W1, TV1, dA_raw, dA_pass)
    per = {N: np.zeros((len(pools), 5)) for N in Ns}
    for i, p in enumerate(pools):
        a, b = post[i]
        for N in Ns:
            C = ks.draws(p, N, B, rng)
            u = p.correct
            rho = rho_of(C, u, a, b, rng).mean()
            dec = np.array([[x.mean() for x in ks.decompose(C, u, passes[i][:, [j]].sum(1), "drawn")] for j in range(K)]).mean(0)
            A1r = subset_mean(lambda m: ks.bon_drawn(C, u, m.sum(1)).mean(), raw[i], 1, cap, rng)
            AKr = ks.bon_drawn(C, u, raw[i].sum(1)).mean()
            A1p = subset_mean(lambda m: ks.bon_drawn(C, u, m.sum(1)).mean(), passes[i], 1, cap, rng)
            AKp = ks.bon_drawn(C, u, passes[i].sum(1)).mean()
            per[N][i] = [rho, dec[0], dec[2], AKr - A1r, AKp - A1p]
    points = []
    def point(label, idx, N):
        X = per[N][idx].mean(0)
        margin = X[0] - X[1] - X[2]
        d = ks.est(per[N][idx][:, 3])
        points.append({"point": label, "N": N, "problems": int(len(idx)), "rho": r4(X[0]), "W_1": r4(X[1]),
                       "tau_1_V_1": r4(X[2]), "margin rho - W_1 - tau_1 V_1": r4(margin),
                       "A_K - A_1 raw": d, "A_K - A_1 pass/fail": r4(X[4]),
                       "predicted help": bool(margin > 0),
                       "sign agrees (raw)": bool(np.sign(margin) == np.sign(d["mean"])),
                       "measured interval excludes 0": bool(d["ci95"][0] > 0 or d["ci95"][1] < 0)})
    Nmax = max(Ns)
    point("all problems", np.arange(len(pools)), Nmax)
    for name, g in groups.items():
        for val in sorted(set(g)):
            idx = np.array([i for i in range(len(pools)) if g[i] == val])
            if len(idx) >= 15:
                point(f"{name} = {val}", idx, Nmax)
    for N in Ns:
        if N != Nmax:
            point("all problems", np.arange(len(pools)), N)
    return points


# ---------------------------------------------------------------------------------------------
# 1c forecast baselines

def forecast_baselines(pools, raw, passes, cap, sims, seed):
    K = raw[0].shape[1]
    act = fc.actual(pools, passes, raw, K, cap, seed)[("pass", "drawn")]
    ks_all, F, _, _ = fc.forecast(pools, passes, K, sims, seed + 1, kmax_extra=())
    F = F["drawn"]
    folds = np.array([kd.fold_of(p.pid) for p in pools])
    err = defaultdict(list)
    for f in (0, 1):
        te, tr = folds == f, folds != f
        target = act[te].mean(0)
        A1, A2 = F[te, 0].mean(), F[te, 1].mean()
        shape = act[tr].mean(0) - act[tr].mean(0)[1]
        preds = {
            "two-call model": F[te].mean(0),
            "A_2 carried flat": np.full(K, A2),
            "line in 1/k through A_1, A_2": np.array([(2 * A2 - A1) + 2 * (A1 - A2) / k for k in range(1, K + 1)]),
            "other fold's curve, anchored at A_2": A2 + shape,
        }
        for name, pr in preds.items():
            err[name].append(np.mean(np.abs(pr[2:] - target[2:])))
            err[name + " (sign of A_K - A_1)"].append(float(np.sign(pr[-1] - A1) == np.sign(target[-1] - target[0])))
    return {name: r4(np.mean(v) * (100 if "sign" not in name else 1)) for name, v in err.items()}


# ---------------------------------------------------------------------------------------------
# 1d Bayes selector

def lbb(x, n, a, b):
    lb = lambda p, q: lgamma(p) + lgamma(q) - lgamma(p + q)
    lc = lgamma(n + 1) - lgamma(x + 1) - lgamma(n - x + 1)
    return lc + lb(x + a, n - x + b) - lb(a, b)


def fit_logistic(X, y, l2=1e-3, iters=50):
    X = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ w))
        g = X.T @ (p - y) + l2 * w
        H = (X * (p * (1 - p))[:, None]).T @ X + l2 * np.eye(len(w))
        w -= np.linalg.solve(H, g)
    return w


def feats(C):
    n = C.sum(1, keepdims=True)
    with np.errstate(divide="ignore"):
        lc = np.log(np.where(C > 0, C, 1.0))
        ls = np.log(np.where(C > 0, C / np.maximum(n, 1), 1.0))
    return lc, ls


class Bayes:
    """Cross-fitted count prior + beta-binomial score likelihood, refitted for each N."""

    def __init__(self, pools, passes, N, rng, B=8):
        self.fold = {}
        K = passes[0].shape[1]
        for f in (0, 1):
            tr = [i for i, p in enumerate(pools) if kd.fold_of(p.pid) != f]
            X, y = [], []
            for i in tr:
                C = ks.draws(pools[i], N, B, rng)
                lc, ls = feats(C)
                m = C > 0
                X.append(np.column_stack([lc[m], ls[m]]))
                y.append(np.broadcast_to(pools[i].correct, C.shape)[m])
            w = fit_logistic(np.vstack(X), np.concatenate(y))
            pri = {}
            for c in (0.0, 1.0):
                x = np.concatenate([passes[i].sum(1)[pools[i].correct == c] for i in tr])
                pri[c] = fc.beta_moments(x, n=K)
            self.fold[f] = (w, pri)

    def select(self, pid, C, u, x, k):
        w, pri = self.fold[kd.fold_of(pid)]
        lc, ls = feats(C)
        prior = w[0] + w[1] * lc + w[2] * ls
        llr = np.array([lbb(xi, k, *pri[1.0]) - lbb(xi, k, *pri[0.0]) for xi in x])
        z = np.where(C > 0, prior + llr[None, :], -np.inf)
        T = ks.top_mask(z, C > 0, atol=1e-9)
        return ks.pick(T, 1.0, u)


def selectors_grid(pools, raw, passes, Ns, kset, B, cap, seed):
    rng = np.random.default_rng(seed)
    out = {}
    for N in Ns:
        bayes = Bayes(pools, passes, N, rng)
        acc = {name: np.zeros((len(pools), len(kset))) for name in ("plurality", "draw rule", "Bayes selector")}
        calls = np.zeros((len(pools), len(kset)))
        for i, p in enumerate(pools):
            C = ks.draws(p, N, B, rng)
            u = p.correct
            acc["plurality"][i, :] = ks.plurality(C, u).mean()
            for j, k in enumerate(kset):
                cs = ks.combos(raw[i].shape[1], k, cap, rng)
                acc["draw rule"][i, j] = np.mean([ks.bon_drawn(C, u, raw[i][:, list(c)].sum(1)).mean() for c in cs])
                acc["Bayes selector"][i, j] = np.mean([bayes.select(p.pid, C, u, passes[i][:, list(c)].sum(1), k).mean() for c in cs])
                calls[i, j] = (C > 0).sum(1).mean() * k
        out[N] = (acc, calls)
    return out


# ---------------------------------------------------------------------------------------------

def run_cell(cell, args, groups_meta):
    sets = kd.problem_sets(cell, "mixed")
    res = []
    for judge in cell.judges:
        pools = sets[judge.name]
        if args.quick:
            pools = pools[:40]
        raw = [kd.call_matrix(judge, p) for p in pools]
        passes = [(m >= THRESH).astype(float) for m in raw]
        K = judge.calls
        print(f"{cell.label} / {judge.name}: {len(pools)} problems, {K} calls", flush=True)
        groups = {"level": [groups_meta[p.pid][0] for p in pools], "subject": [groups_meta[p.pid][1] for p in pools]}
        Ns = [8, 16, 32, 64]
        r = {"judge": judge.name, "cell": cell.name, "problems": len(pools), "calls": K}
        r["random sample (mixed pools)"] = r4(np.mean([p.correct[p.draw_index[p.draw_index >= 0]].sum() / p.size for p in pools]))
        r["crossover points"] = crossover(pools, raw, passes, groups, Ns, args.draws, args.combos, args.seed)
        r["forecast baselines (mean abs error, points; sign agreement share)"] = forecast_baselines(
            pools, raw, passes, args.combos, args.sims, args.seed)
        kset = list(range(1, K + 1)) if K <= 5 else [1, 2, 3, 5, 10]
        grid = selectors_grid(pools, raw, passes, Ns if not args.quick else [16, 64], kset, args.draws, args.combos, args.seed + 7)
        g = {}
        for N, (acc, calls) in grid.items():
            g[str(N)] = {"k": kset, "mean calls": [r4(x) for x in calls.mean(0)],
                         **{name: [r4(x) for x in a.mean(0)] for name, a in acc.items()},
                         "Bayes minus plurality, last k": ks.est(acc["Bayes selector"][:, -1] - acc["plurality"][:, -1]),
                         "Bayes minus draw rule, last k": ks.est(acc["Bayes selector"][:, -1] - acc["draw rule"][:, -1]),
                         "Bayes: worst step in k": min(
                             (ks.est(acc["Bayes selector"][:, j + 1] - acc["Bayes selector"][:, j]) for j in range(len(kset) - 1)),
                             key=lambda e: e["mean"])}
        r["selectors by N and k"] = g
        res.append(r)
    return res


def all_problem_random(cell):
    vals = []
    for pid, a in cell.answers.items():
        vals.append(np.mean([c for _, c in a]))
    return r4(np.mean(vals)), len(vals)


def markdown(results, extra):
    L = ["# Free reanalyses for the ICML plan", "",
         "No model calls. Generated by `python -m experiments.kaxis.reanalysis`.", ""]
    L += [f"Random-sample baseline on all {extra['all problems'][1]} MATH main problems: {100*extra['all problems'][0]:.2f}%.", ""]
    for r in results:
        L += [f"## {r['judge']} ({r['cell']}, {r['problems']} mixed problems, {r['calls']} calls)", "",
              f"Random sample on these mixed pools: {100*r['random sample (mixed pools)']:.2f}%.", "",
              "### Crossover test (more calls help in the limit iff rho - W_1 > tau_1 V_1)", "",
              "| Point | N | Problems | rho | W_1 | tau_1 V_1 | Margin | Measured A_K - A_1 (raw) [95% CI] | Predicted | Agrees |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for p in r["crossover points"]:
            d = p["A_K - A_1 raw"]
            L.append(f"| {p['point']} | {p['N']} | {p['problems']} | {p['rho']:.3f} | {p['W_1']:.3f} | {p['tau_1_V_1']:.3f} | "
                     f"{p['margin rho - W_1 - tau_1 V_1']:+.3f} | {100*d['mean']:+.1f} [{100*d['ci95'][0]:+.1f}, {100*d['ci95'][1]:+.1f}] | "
                     f"{'help' if p['predicted help'] else 'hurt'} | {'yes' if p['sign agrees (raw)'] else 'no'} |")
        pts = r["crossover points"]
        clear = [p for p in pts if p["measured interval excludes 0"]]
        L += ["", f"Sign agreement: {sum(p['sign agrees (raw)'] for p in pts)} of {len(pts)} points; "
              f"{sum(p['sign agrees (raw)'] for p in clear)} of {len(clear)} where the measured interval excludes zero.", ""]
        L += ["### Forecast against baselines (held-out folds)", "", "| Method | Value |", "|---|---|"]
        for k_, v in r["forecast baselines (mean abs error, points; sign agreement share)"].items():
            L.append(f"| {k_} | {v} |")
        L += ["", "### Selectors by number of samples N and calls k (accuracy %, mean calls)", ""]
        for N, g in r["selectors by N and k"].items():
            L += [f"**N = {N}**", "", "| k | " + " | ".join(str(k) for k in g["k"]) + " |",
                  "|---|" + "---|" * len(g["k"])]
            L.append("| mean calls | " + " | ".join(f"{x:.1f}" for x in g["mean calls"]) + " |")
            for name in ("plurality", "draw rule", "Bayes selector"):
                L.append(f"| {name} | " + " | ".join(f"{100*x:.1f}" for x in g[name]) + " |")
            for key in ("Bayes minus plurality, last k", "Bayes minus draw rule, last k", "Bayes: worst step in k"):
                e = g[key]
                L.append("")
                L.append(f"- {key}: {100*e['mean']:+.1f} [{100*e['ci95'][0]:+.1f}, {100*e['ci95'][1]:+.1f}]")
            L.append("")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", nargs="+", default=["math_main", "math_repeat"])
    ap.add_argument("--draws", type=int, default=48)
    ap.add_argument("--combos", type=int, default=10)
    ap.add_argument("--sims", type=int, default=400)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    if args.quick:
        args.draws, args.sims = 8, 100
    gm = meta()
    results, extra = [], {}
    for cell in kd.load_cells(args.cells):
        if cell.name == "math_main":
            extra["all problems"] = all_problem_random(cell)
        results += run_cell(cell, args, gm)
    OUT.mkdir(parents=True, exist_ok=True)
    tag = "_quick" if args.quick else ""
    (OUT / f"reanalysis{tag}.json").write_text(json.dumps({"results": results, "extra": extra}, indent=1))
    (OUT / f"reanalysis{tag}.md").write_text(markdown(results, extra))
    print("wrote", OUT / f"reanalysis{tag}.md")


if __name__ == "__main__":
    main()
