"""Limit check with disjoint calls (answers a review point; exploratory, no model calls).

The margin D_inf - D_1 uses calls 1-2 only: D_inf from the posterior per answer (priors from the
other half), and D_1 = W_1 + H_1 nu_1 averaged over calls 1 and 2 on pass/fail scores. The
measured change uses calls 3..K only: draw-rule accuracy with all later calls minus the mean over
single later calls, on raw scores. Margin and measurement share no call. An earlier version took
D_1 from calls 3..K, so the two sides shared that term; its margin is kept as "margin, D_1 from
later calls" for comparison.

    python -m experiments.kaxis.limit_disjoint
"""
import json
import numpy as np
from experiments.kaxis import data as kd, selectors as ks, reanalysis as ra

def run(judge, pools, groups, Ns=(8, 16, 32, 64), B=48, seed=0):
    rng = np.random.default_rng(seed)
    raw = [kd.call_matrix(judge, p) for p in pools]
    passes = [(m >= 50).astype(float) for m in raw]
    post = ra.posterior_params(pools, passes, n_fit=2)
    K = judge.calls
    later = list(range(2, K))
    per = {N: np.zeros((len(pools), 4)) for N in Ns}   # rho, D1 (calls 1-2), D1 (later), measured
    for i, p in enumerate(pools):
        a, b = post[i]
        for N in Ns:
            C = ks.draws(p, N, B, rng); u = p.correct
            rho = ra.rho_of(C, u, a, b, rng).mean()
            d1 = [ks.bon_drawn(C, u, passes[i][:, [j]].sum(1)).mean() for j in range(K)]
            A1 = np.mean([ks.bon_drawn(C, u, raw[i][:, [j]].sum(1)).mean() for j in later])
            AK = ks.bon_drawn(C, u, raw[i][:, later].sum(1)).mean()
            per[N][i] = [rho, np.mean(d1[:2]), np.mean(d1[2:]), AK - A1]
    out = []
    def point(label, idx, N):
        X = per[N][idx].mean(0); margin = X[0] - X[1]; old = X[0] - X[2]; d = ks.est(per[N][idx][:, 3])
        out.append({"point": label, "N": N, "problems": int(len(idx)), "margin": round(float(margin), 4), "margin, D_1 from later calls": round(float(old), 4), "measured": d,
                    "agrees": bool(np.sign(margin) == np.sign(d["mean"])),
                    "clear": bool(d["ci95"][0] > 0 or d["ci95"][1] < 0)})
    point("all problems", np.arange(len(pools)), 64)
    for name, g in groups.items():
        for val in sorted(set(g)):
            idx = np.array([i for i in range(len(pools)) if g[i] == val])
            if len(idx) >= 15:
                point(f"{name} = {val}", idx, 64)
    for N in Ns[:-1]:
        point("all problems", np.arange(len(pools)), N)
    # problem level: correlation of per-problem margin with per-problem measured change at N = 64
    m = per[64][:, 0] - per[64][:, 1]
    r = float(np.corrcoef(m, per[64][:, 3])[0, 1])
    return out, round(r, 3)

def main():
    gm = ra.meta(); res = {}
    lines = ["# Limit check with disjoint calls", "",
             "Margin D_inf - D_1 from calls 1-2 only; measured change from calls 3..K only. "
             "`python -m experiments.kaxis.limit_disjoint`.", ""]
    for cell in kd.load_cells(["math_main", "math_repeat"]):
        sets = kd.problem_sets(cell, "mixed")
        for j in cell.judges:
            pools = sets[j.name]
            groups = {"level": [gm[p.pid][0] for p in pools], "subject": [gm[p.pid][1] for p in pools]}
            pts, r = run(j, pools, groups)
            res[j.name] = {"points": pts, "problem-level correlation at N=64": r}
            ag = sum(p["agrees"] for p in pts); cl = [p for p in pts if p["clear"]]
            lines += [f"## {j.name} ({len(pools)} problems, calls 3..{j.calls} measured)", "",
                      f"Sign agrees at {ag} of {len(pts)} points; {sum(p['agrees'] for p in cl)} of {len(cl)} with intervals excluding zero. "
                      f"Problem-level correlation of margin and measured change at N = 64: {r}.", "",
                      "| Point | N | Problems | Margin | Measured [95% CI] | Agrees |", "|---|---|---|---|---|---|"]
            for p in pts:
                d = p["measured"]
                lines.append(f"| {p['point']} | {p['N']} | {p['problems']} | {100*p['margin']:+.1f} | {100*d['mean']:+.1f} [{100*d['ci95'][0]:+.1f}, {100*d['ci95'][1]:+.1f}] | {'yes' if p['agrees'] else 'no'} |")
            lines.append("")
            print(j.name, ag, len(pts), sum(p['agrees'] for p in cl), len(cl), r, flush=True)
    (kd.ROOT / "results/kaxis/limit_disjoint.json").write_text(json.dumps(res, indent=1))
    (kd.ROOT / "results/kaxis/limit_disjoint.md").write_text("\n".join(lines) + "\n")

if __name__ == "__main__":
    main()
