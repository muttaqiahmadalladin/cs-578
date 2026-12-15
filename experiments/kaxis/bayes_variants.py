"""Compare count-aware Bayes selector variants at N = 64 (exploratory, no model calls)."""
import numpy as np
from experiments.kaxis import data as kd, selectors as ks, reanalysis as ra

def run(judge, pools, B=48, cap=10, seed=11):
    rng = np.random.default_rng(seed)
    raw = [kd.call_matrix(judge, p) for p in pools]
    passes = [(m >= 50).astype(float) for m in raw]
    K = judge.calls
    bayes = ra.Bayes(pools, passes, 64, rng)
    # per-fold: logistic count weights (from Bayes), isotonic LR tables for mean score per k, per-call LR table
    lr_mean, lr_call = {}, {}
    for f in (0, 1):
        tr = [i for i, p in enumerate(pools) if kd.fold_of(p.pid) != f]
        for k in range(1, K + 1):
            ms, ys = [], []
            for i in tr:
                for c in ks.combos(K, k, cap, rng):
                    ms.append(raw[i][:, list(c)].mean(1)); ys.append(pools[i].correct)
            lr_mean[(f, k)] = ks.fit_loglr_monotone(np.concatenate(ms), np.concatenate(ys))
        lr_call[f] = ks.fit_loglr_monotone(np.concatenate([raw[i].ravel() for i in tr]),
                                           np.concatenate([np.repeat(pools[i].correct, K) for i in tr]))
    acc = {v: np.zeros((len(pools), K)) for v in ("pass-count", "mean-score", "per-call")}
    for i, p in enumerate(pools):
        f = kd.fold_of(p.pid)
        w = bayes.fold[f][0]
        C = ks.draws(p, 64, B, rng); u = p.correct
        lc, ls = ra.feats(C)
        prior = w[0] + w[1] * lc + w[2] * ls
        for k in range(1, K + 1):
            r1, r2, r3 = [], [], []
            for c in ks.combos(K, k, cap, rng):
                M = raw[i][:, list(c)]
                r1.append(bayes.select(p.pid, C, u, passes[i][:, list(c)].sum(1), k).mean())
                for z, out in ((lr_mean[(f, k)][ks.score_bin(M.mean(1))], r2),
                               (lr_call[f][ks.score_bin(M)].sum(1), r3)):
                    Z = np.where(C > 0, prior + z[None, :], -np.inf)
                    out.append(ks.pick(ks.top_mask(Z, C > 0), 1.0, u).mean())
            acc["pass-count"][i, k-1], acc["mean-score"][i, k-1], acc["per-call"][i, k-1] = map(np.mean, (r1, r2, r3))
    for v, a in acc.items():
        steps = [ks.est(a[:, j+1] - a[:, j]) for j in range(K - 1)]
        worst = min(steps, key=lambda e: e["mean"])
        print(f"  {v:11s}", " ".join(f"{100*x:.1f}" for x in a.mean(0)), " worst step", worst)

for cell in kd.load_cells(["math_main", "math_repeat"]):
    sets = kd.problem_sets(cell, "mixed")
    for j in cell.judges:
        print(cell.name, j.name, len(sets[j.name]), flush=True)
        run(j, sets[j.name])
