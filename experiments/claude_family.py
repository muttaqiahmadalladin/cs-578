"""Table 1 of the manuscript for every MATH pool and judge with five saved ratings per candidate.

    python -m experiments.claude_family            # prints Markdown, writes results/claude_family.json

No model calls. Pools: data/math/main_luna (GPT Luna's answers) and, when present,
data/math/main_haiku (Claude Haiku's answers). Judges: the GPT judges and every Claude judge whose
five ratings cover each candidate of the pool's mixed pools (experiments.tie_audit.judge_models).

Per (pool, judge), on the mixed pools at N = 64 (the whole pool), one rating against the sum of five:
  D  draw accuracy, top ties broken uniformly over the 64 draws;
  V  value accuracy, top ties broken uniformly over distinct answers;
  B = D - V;
  tie loss (a correct answer is in the top tier and a wrong draw wins the tie-break) and outright
  loss (the correct answer is below the top score); with a correct answer present they sum to 1 - D;
  within-problem AUROC over (correct draw, parsed wrong draw) pairs, ties one half;
  the 8-to-64 interaction of D: (five minus one at N = 64) minus (five minus one at N = 8);
  plurality vote (uniform among the most frequent answers);
  D over all problems of the pool (an all-correct pool counts 1, an all-wrong pool 0).
One rating: each of the five rounds alone, averaged. Intervals: paired 95% percentile bootstrap
over problems, 4,000 draws, seed 0, as in experiments/tie_audit.py.
"""
import json
from pathlib import Path

import numpy as np

from experiments.tie_audit import evaluate, judge_models, load

ROOT = Path(__file__).resolve().parent.parent
POOLS = {"main_luna": "GPT Luna", "main_haiku": "Claude Haiku"}
NAMES = {"gpt-6-luna": "GPT Luna", "gpt-6.1-terra": "GPT Terra",
         "claude-sonnet-5-5": "Claude Sonnet", "claude-haiku-5-5": "Claude Haiku"}


def ci(x, scale=100):
    x = np.asarray(x, float) * scale
    b = np.random.default_rng(0).integers(0, len(x), (4000, len(x)))
    lo, hi = np.percentile(x[b].mean(1), [2.5, 97.5])
    return [round(float(x.mean()), 6), round(float(lo), 6), round(float(hi), 6)]


def extra(counts, calls):
    """Outright loss, tie loss and AUROC for one pool; index 0 is the correct answer."""
    s, v = np.array(calls, int), np.array(counts)
    out = {}
    for k, cols in ((1, s.T), (5, [s.sum(1)])):
        o, t, a = [], [], []
        for col in cols:
            top = col == col.max()
            o.append(float(not top[0]))
            t.append(0.0 if not top[0] else 1 - v[0] / v[top].sum())
            if len(v) > 1:
                a.append(float((v[1:] * ((col[0] > col[1:]) + 0.5 * (col[0] == col[1:]))).sum() / v[1:].sum()))
        out[f"outright{k}"], out[f"tie_loss{k}"] = np.mean(o), np.mean(t)
        out[f"auroc{k}"] = np.mean(a) if a else None
    return out


def pool_judge(folder, model):
    pools = json.loads((folder / "answers.json").read_text())
    votes = load(folder / f"votes_{model}.jsonl")
    rows, n_right, n_wrong = [], 0, 0
    for pid, pool in sorted(pools.items()):
        cands = sorted(pool["candidates"], key=lambda c: not c["correct"])
        m = sum(c["count"] for c in cands) + pool["unparsed"]
        good = sum(c["count"] for c in cands if c["correct"])
        if good == 0:
            n_wrong += 1
        elif good == m:
            n_right += 1
        else:
            assert m == 64, (pid, m)
            counts = [c["count"] for c in cands]
            calls = [[votes[pid, c["key"]][i] for i in range(5)] for c in cands]
            rows.append({**evaluate(counts, calls, pool["unparsed"]), **extra(counts, calls)})
    col = lambda k: np.array([r[k] for r in rows], float)
    D1, D5, V1, V5 = col("draw1_64"), col("draw5_64"), col("distinct1_64"), col("distinct5_64")
    both = [r for r in rows if r["auroc1"] is not None]
    pad = lambda x: np.r_[x, np.ones(n_right), np.zeros(n_wrong)]
    triple = lambda a, b: {"one": ci(a), "five": ci(b), "change": ci(b - a)}
    return {
        "problems": len(pools), "mixed_pools": len(rows), "all_correct_pools": n_right, "all_wrong_pools": n_wrong,
        "D": triple(D1, D5), "V": triple(V1, V5), "B": triple(D1 - V1, D5 - V5),
        "tie_loss": triple(col("tie_loss1"), col("tie_loss5")),
        "outright_loss": triple(col("outright1"), col("outright5")),
        "top_tie_rate": triple(col("tie1"), col("tie5")),
        "auroc": {"pools": len(both), **{k: [round(x, 4) for x in ci(v, 1)] for k, v in zip(
            ("one", "five", "change"), (lambda a, b: (a, b, b - a))(
                np.array([r["auroc1"] for r in both]), np.array([r["auroc5"] for r in both])))}},
        "D_change_at_8": ci(col("draw_delta_8")),
        "interaction_8_to_64": {"D": ci(col("draw_interaction")), "V": ci(col("distinct_interaction")),
                                "B": ci(col("weight_interaction"))},
        "plurality": ci(col("plurality")),
        "all_problems": {"D": triple(pad(D1), pad(D5)), "plurality": ci(pad(col("plurality")))},
    }


def fmt(e, signed=False):
    return f"{e[0]:+.2f} [{e[1]:.2f}, {e[2]:.2f}]" if signed else f"{e[0]:.2f}"


def markdown(pool, judge, r):
    lines = [f"### {pool}'s answers, judge {judge}", "",
             f"{r['problems']} problems: {r['mixed_pools']} mixed pools, {r['all_correct_pools']} all correct, "
             f"{r['all_wrong_pools']} all wrong. Percentages; changes in points with paired 95% intervals.", "",
             "| Pools | Quantity | One | Five | Change [95% CI] |", "|---|---|---:|---:|---|"]
    rows = [(f"Mixed ({r['mixed_pools']})", "Draw D", r["D"]), ("", "Value V", r["V"]), ("", "B = D - V", r["B"]),
            ("", "Tie loss", r["tie_loss"]), ("", "Outright loss", r["outright_loss"]),
            ("", "Top tie rate", r["top_tie_rate"]), (f"All ({r['problems']})", "Draw D", r["all_problems"]["D"])]
    for where, name, t in rows:
        lines.append(f"| {where} | {name} | {fmt(t['one'])} | {fmt(t['five'])} | {fmt(t['change'], True)} |")
    a, i = r["auroc"], r["interaction_8_to_64"]
    lines += ["", f"Within-problem AUROC ({a['pools']} pools): {a['one'][0]:.3f} with one rating, {a['five'][0]:.3f} "
              f"with five, change {a['change'][0]:+.3f} [{a['change'][1]:.3f}, {a['change'][2]:.3f}].",
              f"8-to-64 interaction: D {fmt(i['D'], True)}, V {fmt(i['V'], True)}, B {fmt(i['B'], True)}; "
              f"five minus one at N = 8: {fmt(r['D_change_at_8'], True)}.",
              f"Plurality vote: {fmt(r['plurality'])} on mixed pools, {fmt(r['all_problems']['plurality'])} on all problems.", ""]
    return "\n".join(lines)


def check_against_story(out):
    """Every quantity that results/story.json also holds must agree with it (two separate implementations)."""
    story = json.loads((ROOT / "results" / "story.json").read_text())
    n = 0
    for name, r in out.items():
        gen, judge = name.split("'s answers | ")
        s = story.get(f"MATH main, {gen}'s answers", {}).get("sets", {}).get("mixed", {})
        j = s.get("judges", {}).get(judge)
        if j is None:
            print(f"not in results/story.json yet (run experiments.story): {name}")
            continue
        f, w1, w5 = j["five minus one"], j["one call"]["whole_pool"], j["five calls"]["whole_pool"]
        pairs = [(r["D"]["one"][0], 100 * w1["accuracy"]), (r["D"]["five"][0], 100 * w5["accuracy"]),
                 (r["V"]["one"][0], 100 * w1["accuracy_ties_over_distinct_answers"]),
                 (r["V"]["five"][0], 100 * w5["accuracy_ties_over_distinct_answers"]),
                 (r["tie_loss"]["one"][0], 100 * w1["tie_loss"]), (r["tie_loss"]["five"][0], 100 * w5["tie_loss"]),
                 (r["outright_loss"]["one"][0], 100 * w1["outright_loss"]),
                 (r["outright_loss"]["five"][0], 100 * w5["outright_loss"]),
                 (r["top_tie_rate"]["one"][0], 100 * w1["share_of_pools_with_a_top_tie"]),
                 (r["plurality"][0], 100 * s["plurality_whole_pool"]),
                 ]
        for key, mine in (("A(max)", r["D"]["change"]), ("A(8)", r["D_change_at_8"]),
                          ("A(max)-A(8)", r["interaction_8_to_64"]["D"]),
                          ("outright_loss_whole_pool", r["outright_loss"]["change"]),
                          ("tie_loss_whole_pool", r["tie_loss"]["change"])):
            pairs += [(mine[0], 100 * f[key]["mean"]), (mine[1], 100 * f[key]["ci95"][0]), (mine[2], 100 * f[key]["ci95"][1])]
        a, n_pct = r["auroc"]["change"], len(pairs)
        aur = [(r["auroc"]["one"][0], j["one call"]["auroc"]["mean"]),
               (r["auroc"]["five"][0], j["five calls"]["auroc"]["mean"])] + [(a[0], f["auroc"]["mean"]), (a[1], f["auroc"]["ci95"][0]), (a[2], f["auroc"]["ci95"][1])]
        for mine, theirs in pairs[:n_pct]:                   # story.json rounds fractions to 4 places
            assert abs(mine - theirs) < 0.0051, (name, mine, theirs)
        for mine, theirs in aur:
            assert abs(mine - theirs) < 0.000051, (name, mine, theirs)
        pairs += aur
        n += len(pairs)
    print(f"agrees with results/story.json on {n} shared numbers")


def main():
    out, text = {}, []
    for name, gen in POOLS.items():
        folder = ROOT / "data" / "math" / name
        if not (folder / "answers.json").exists():
            continue
        for model in judge_models(folder):
            r = pool_judge(folder, model)
            out[f"{gen}'s answers | {NAMES[model]}"] = r
            text.append(markdown(gen, NAMES[model], r))
    (ROOT / "results" / "claude_family.json").write_text(json.dumps(out, indent=1) + "\n")
    check_against_story(out)
    print("\n".join(text))


if __name__ == "__main__":
    main()
