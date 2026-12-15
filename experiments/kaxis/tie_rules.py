"""Tie rules, one call against all calls, for every verifier and task pair (exploratory, saved data only).

Draw rule (random tied sample), value rule (random tied answer), count rule (most frequent tied answer),
count times score, plurality and a random sample, on mixed pools; the N sweep on MATH with Holm-adjusted
paired t tests; the share of scores at 0 or 100; tokens per call; and a split test of the recipe.

    python -m experiments.kaxis.tie_rules
"""
import json
import numpy as np
from math import erfc, sqrt
from experiments.kaxis import data as kd, selectors as ks
from experiments.kaxis.judge_map import auroc

RULES = {"draw": ks.bon_drawn, "value": ks.bon_distinct, "count": ks.bon_mode, "times": ks.score_weighted}
NS = (4, 8, 16, 32, 64)


def holm(p):
    order = np.argsort(p); out = np.zeros(len(p)); run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(p) - r) * p[i])); out[i] = run
    return out


def table(cell, sets):
    rows = []
    for j in cell.judges:
        P = sets[j.name]; acc = {r: [] for r in RULES}; extra = []; scores = []
        for p in P:
            M = kd.call_matrix(j, p); C = p.counts[None, :]; u = p.correct
            for r, f in RULES.items():
                acc[r].append([np.mean([f(C, u, M[:, k])[0] for k in range(j.calls)]), f(C, u, M.sum(1))[0]])
            extra.append([p.counts @ u / p.size, ks.plurality(C, u)[0],
                          np.mean([auroc(p, M[:, k]) for k in range(j.calls)]), auroc(p, M.mean(1))])
            scores.append(M.ravel())
        A = {r: 100 * np.array(v) for r, v in acc.items()}; E = np.array(extra); s = np.concatenate(scores)
        o = {"task": cell.name, "judge": j.name, "problems": len(P), "calls": j.calls,
             "random sample": 100 * E[:, 0].mean(), "plurality": 100 * E[:, 1].mean(),
             "AUROC one": np.nanmean(E[:, 2]), "AUROC all": np.nanmean(E[:, 3]),
             "AUROC change": ks.est((E[:, 3] - E[:, 2])[~np.isnan(E[:, 2])]),
             "share at 0 or 100": float(np.mean((s <= 0) | (s >= 100)))}
        for r in RULES:
            o[r] = {"one": A[r][:, 0].mean(), "all": A[r][:, 1].mean(), "change": ks.est(A[r][:, 1] - A[r][:, 0])}
        o["vote one"] = ks.est(A["draw"][:, 0] - A["value"][:, 0])
        o["count minus draw, one"] = ks.est(A["count"][:, 0] - A["draw"][:, 0])
        o["count minus draw, all"] = ks.est(A["count"][:, 1] - A["draw"][:, 1])
        o["count one minus plurality"] = ks.est(A["count"][:, 0] - 100 * E[:, 1])
        o["count all minus plurality"] = ks.est(A["count"][:, 1] - 100 * E[:, 1])
        o["draw one minus random sample"] = ks.est(A["draw"][:, 0] - 100 * E[:, 0])
        rows.append(o)
    return rows


def sweep(cell, sets, B=200):
    out = []
    for j in cell.judges:
        rng = np.random.default_rng(0); P = sets[j.name]; D = {(r, N): np.zeros((len(P), 2)) for r in ("draw", "count") for N in NS}
        for i, p in enumerate(P):
            M = kd.call_matrix(j, p); u = p.correct
            for N in NS:
                C = ks.draws(p, N, B, rng)
                for r in ("draw", "count"):
                    D[r, N][i] = [np.mean([RULES[r](C, u, M[:, k]).mean() for k in range(j.calls)]), RULES[r](C, u, M.sum(1)).mean()]
        for (r, N), X in D.items():
            d = 100 * (X[:, 1] - X[:, 0]); t = d.mean() / (d.std(ddof=1) / sqrt(len(d)))
            out.append({"judge": j.name, "rule": r, "N": N, "one": 100 * X[:, 0].mean(), "all": 100 * X[:, 1].mean(),
                        "change": ks.est(d), "p": erfc(abs(t) / sqrt(2))})
    for r in ("draw", "count"):
        sel = [o for o in out if o["rule"] == r]
        for o, h in zip(sel, holm(np.array([o["p"] for o in sel]))): o["p Holm"] = float(h)
    return out


def recipe(cell, sets, cal=100, reps=2000):
    """Choose on cal labelled problems, score on the rest: if one call with the count rule beats plurality
    use that verifier (one call, or all calls), otherwise plurality."""
    out = []
    for j in cell.judges:
        P = sets[j.name]; X = []
        for p in P:
            M = kd.call_matrix(j, p); C = p.counts[None, :]; u = p.correct
            X.append([ks.plurality(C, u)[0], np.mean([ks.bon_mode(C, u, M[:, k])[0] for k in range(j.calls)]),
                      ks.bon_mode(C, u, M.sum(1))[0], np.mean([ks.bon_drawn(C, u, M[:, k])[0] for k in range(j.calls)]),
                      ks.bon_drawn(C, u, M.sum(1))[0]])
        X = 100 * np.array(X); rng = np.random.default_rng(0); R = []
        for _ in range(reps):
            q = rng.permutation(len(X)); a, b = X[q[:cal]].mean(0), X[q[cal:]].mean(0); use = a[1] > a[0]
            R.append([use, b[1] if use else b[0], b[2] if use else b[0], b[0], b[4]])
        m = np.mean(R, 0)
        out.append({"judge": j.name, "calibration": cal, "splits": reps, "uses verifier": m[0], "recipe, one call": m[1],
                    "recipe, all calls": m[2], "plurality": m[3], "draw, all calls": m[4]})
    return out


def by_rank(cell, sets):
    """Change in accuracy and in the vote, by the correct answer's rank in count."""
    out = []
    for j in cell.judges:
        g = {"most": [], "middle": [], "least": []}
        for p in sets[j.name]:
            M = kd.call_matrix(j, p); C = p.counts[None, :]; u = p.correct
            f = lambda r: 100 * (r(C, u, M.sum(1))[0] - np.mean([r(C, u, M[:, k])[0] for k in range(j.calls)]))
            c = p.counts[u > 0].max()
            g["most" if c == p.counts.max() else "least" if c == p.counts.min() else "middle"].append((f(ks.bon_drawn), f(ks.bon_distinct)))
        for k, v in g.items():
            v = np.array(v)
            out.append({"judge": j.name, "correct answer is": k, "problems": len(v), "change draw": ks.est(v[:, 0]), "change vote": ks.est(v[:, 0] - v[:, 1])})
    return out


def tokens():
    out = {}
    for f in sorted((kd.ROOT / "data/math/main_luna").glob("votes_*.jsonl")):
        u = [json.loads(l).get("usage") for l in open(f, encoding="utf-8")]; u = [x for x in u if x]
        out[f.stem] = {k: float(np.mean([x.get(k, 0) for x in u])) for k in ("input_tokens", "output_tokens", "reasoning_output_tokens")}
    return out


def main():
    res = {"table": [], "tokens per call": tokens()}
    for cell in kd.load_cells(["math_main", "mul_gemini"]):
        sets = kd.problem_sets(cell, "mixed"); res["table"] += table(cell, sets)
        if cell.name == "math_main": res["sweep"] = sweep(cell, sets); res["recipe"] = recipe(cell, sets); res["by rank"] = by_rank(cell, sets)
    (kd.ROOT / "results/kaxis/tie_rules.json").write_text(json.dumps(res, indent=1))
    g = lambda e: f"{e['mean']:+.2f} [{e['ci95'][0]:.2f},{e['ci95'][1]:.2f}]"
    for o in res["table"]:
        print(f"\n{o['task']} {o['judge']} n={o['problems']} random {o['random sample']:.2f} plur {o['plurality']:.2f} AUROC {o['AUROC one']:.3f}->{o['AUROC all']:.3f} {g(o['AUROC change'])} at0/100 {o['share at 0 or 100']:.3f}")
        for r in RULES: print(f"   {r:6s} {o[r]['one']:.2f} -> {o[r]['all']:.2f}  {g(o[r]['change'])}")
        for k in ("vote one", "count minus draw, one", "count minus draw, all", "count one minus plurality", "count all minus plurality", "draw one minus random sample"): print("   ", k, g(o[k]))
    for o in res["sweep"]: print(o["judge"], o["rule"], o["N"], f"{o['one']:.2f}->{o['all']:.2f}", g(o["change"]), f"Holm {o['p Holm']:.4f}")
    for o in res["by rank"]: print(o["judge"], o["correct answer is"], o["problems"], "draw", g(o["change draw"]), "vote", g(o["change vote"]))
    for o in res["recipe"]: print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in o.items()})
    print(res["tokens per call"])


if __name__ == "__main__":
    main()
