"""Every judge on one page: one-call AUROC and tie rate against the change from 1 to all calls
(exploratory, no model calls). Draw rule, full pool, mixed pools only.

    python -m experiments.kaxis.judge_map
"""
import json
import numpy as np
from experiments.kaxis import data as kd, selectors as ks

def auroc(p, s):
    """Within-pool AUROC over samples' distinct answers weighted by count; ties count half."""
    idx = p.draw_index[p.draw_index >= 0]
    sc = s[idx]; y = p.correct[idx] > 0
    if y.all() or not y.any():
        return np.nan
    d = sc[y][:, None] - sc[~y][None, :]
    return float(((d > 0) + 0.5 * (d == 0)).mean())

def main():
    out = []
    for cell in kd.load_cells(["math_main", "mul_gemini"]):
        sets = kd.problem_sets(cell, "mixed")
        for j in cell.judges:
            rows = []
            for p in sets[j.name]:
                M = kd.call_matrix(j, p); C = p.counts[None, :]; u = p.correct; K = j.calls
                f = lambda rule, cols: rule(C, u, M[:, cols].sum(1))[0]
                D1 = np.mean([f(ks.bon_drawn, [k]) for k in range(K)]); DK = f(ks.bon_drawn, list(range(K)))
                V1 = np.mean([f(ks.bon_distinct, [k]) for k in range(K)]); VK = f(ks.bon_distinct, list(range(K)))
                tie = np.mean([ks.top_mask(M[:, [k]].sum(1)[None, :], C > 0).sum() > 1 for k in range(K)])
                tieK = float(ks.top_mask(M.sum(1)[None, :], C > 0).sum() > 1)
                top = p.counts == p.counts.max()
                rows.append([D1, DK, V1, VK, tie, tieK, np.mean([auroc(p, M[:, k]) for k in range(K)]),
                             auroc(p, M.mean(1)), u[top].mean()])
            R = np.array(rows); m = np.nanmean(R, 0)
            out.append({"task": cell.name if hasattr(cell, "name") else "", "judge": j.name, "problems": len(R), "calls": j.calls,
                        "draw one": 100*m[0], "draw all": 100*m[1], "change draw": ks.est(100*(R[:, 1]-R[:, 0])),
                        "value one": 100*m[2], "value all": 100*m[3], "change value": ks.est(100*(R[:, 3]-R[:, 2])),
                        "vote one": 100*(m[0]-m[2]), "vote all": 100*(m[1]-m[3]),
                        "change vote": ks.est(100*((R[:, 1]-R[:, 3])-(R[:, 0]-R[:, 2]))),
                        "top tie one": 100*m[4], "top tie all": 100*m[5], "AUROC one": m[6], "AUROC all": m[7],
                        "change AUROC": ks.est(R[:, 7]-R[:, 6]), "plurality": 100*m[8]})
            o = out[-1]
            print(o["task"][:30], "|", o["judge"], o["problems"], o["calls"], *(f"{k}={o[k]:.3f}" for k in ("draw one","draw all","vote one","vote all","top tie one","top tie all","AUROC one","AUROC all","plurality")), o["change draw"], o["change vote"], o["change AUROC"])
    (kd.ROOT / "results/kaxis/judge_map.json").write_text(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
