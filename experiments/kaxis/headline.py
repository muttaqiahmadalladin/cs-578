import numpy as np
from experiments.kaxis import data as kd, selectors as ks
c = kd.load_cells(["math_main"])[0]; S = kd.problem_sets(c, "mixed")
def auroc(p, s):
    idx = p.draw_index[p.draw_index >= 0]
    sc = s[idx]; y = p.correct[idx] > 0
    pos, neg = sc[y], sc[~y]
    if len(pos) == 0 or len(neg) == 0: return np.nan
    d = pos[:, None] - neg[None, :]
    return ((d > 0) + 0.5 * (d == 0)).mean()
for j in c.judges:
    P = S[j.name]; rows = []
    for p in P:
        M = kd.call_matrix(j, p); C = p.counts[None, :]; u = p.correct
        one = lambda f: np.mean([f(C, u, M[:, [k]].sum(1))[0] for k in range(j.calls)])
        five = lambda f: f(C, u, M.sum(1))[0]
        tie1 = np.mean([(ks.top_mask(M[:, [k]].sum(1)[None, :], C > 0).sum() > 1) for k in range(j.calls)])
        tie5 = float(ks.top_mask(M.sum(1)[None, :], C > 0).sum() > 1)
        a1 = np.nanmean([auroc(p, M[:, k]) for k in range(j.calls)]); a5 = auroc(p, M.mean(1))
        rows.append([one(ks.bon_drawn), five(ks.bon_drawn), one(ks.bon_distinct), five(ks.bon_distinct), tie1, tie5, a1, a5])
    R = np.array(rows)
    m = np.nanmean(R, 0)
    print(f"{j.name}: D1 {100*m[0]:.2f} D5 {100*m[1]:.2f} dD {ks.est(100*(R[:,1]-R[:,0]))}; V1 {100*m[2]:.2f} V5 {100*m[3]:.2f} dV {ks.est(100*(R[:,3]-R[:,2]))}; "
          f"B1 {100*(m[0]-m[2]):.2f} B5 {100*(m[1]-m[3]):.2f}; tie1 {m[4]:.3f} tie5 {m[5]:.3f}; AUROC {m[6]:.3f} -> {m[7]:.3f}")
