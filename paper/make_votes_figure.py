"""Figure: Best-of-N accuracy with 1, 2, 3, 4 and 5 averaged verifier calls, for each verifier.

    python paper/make_votes_figure.py      (from the repository root)

For each k, average the exact selection curves over all k-call subsets of the five saved
passes, on the same Gemini problems for each verifier. The paired contrasts use prompts
as the bootstrap unit. Also check Luna's one- and five-call endpoints on its own answers.
"""
import json
import sys
from argparse import Namespace
from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from experiments.gpt_jev import load as load_gpt_answers  # noqa: E402
from experiments.jev_theory import finite_pool  # noqa: E402
from experiments.jev_votes import load_pass  # noqa: E402
from experiments.revision_checks import boot_ci, load_votes  # noqa: E402
from experiments.score_priority import load_answers  # noqa: E402

N7 = [1, 2, 4, 8, 16, 32, 64]
INK, INK2 = "#0b0b0b", "#52514e"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"], "mathtext.fontset": "stix",
    "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e4e3df", "grid.linewidth": 0.6,
    "legend.frameon": False, "legend.fontsize": 6.5, "lines.linewidth": 1.4, "lines.markersize": 3.2,
})
RAMPS = {  # light to dark = 1 to 5 calls
    "Gemini": ["#779fc7", "#6093c8", "#4083cf", "#2866a8", "#16477b"],
    "GPT Luna": ["#76a58b", "#609e7c", "#408963", "#2b7950", "#175631"],
    "Jev": ["#cd9a7f", "#c48b6c", "#bf7853", "#b66236", "#863c1b"],
}
STYLES = [("o", ":"), ("^", "--"), ("s", "-."), ("D", "--"), ("o", "-")]


def problem_votes(answers, votes, pids):
    problems = []
    for pid in pids:
        graded = answers[pid]
        # All three APIs report integer percentages on this scale. Store these as integers
        # so that identical mean scores tie even when Jev's original probabilities were floats.
        ratings = [[round(votes[(pid, key)][v]) for v in range(5)] if key is not None else [-1] * 5
                   for key, _ in graded]
        problems.append((np.array(ratings), np.array([u for _, u in graded], dtype=float)))
    return problems


def subset_curves(problems, budgets, k):
    subsets = list(combinations(range(5), k))
    curves = []
    for ratings, correct in problems:
        by_subset = []
        for subset in subsets:
            # At fixed k, the sum and mean induce exactly the same ranking and ties.
            scores = ratings[:, subset].sum(axis=1)
            by_subset.append([finite_pool(scores, correct, n) for n in budgets])
        curves.append(np.mean(by_subset, axis=0))
    return np.array(curves)


def estimate(values):
    return {"change": round(float(values.mean()), 5), "ci95": boot_ci(values)}


def table_cell(values):
    lo, hi = boot_ci(values)
    return f"${100 * values.mean():+.2f}\\,[{100 * lo:+.2f},{100 * hi:+.2f}]$"


answers = load_answers()
gem = load_votes(ROOT / "data/full_mul/verifications_votes.jsonl")
luna = load_votes(ROOT / "data/full_mul/votes_gpt-6-luna.jsonl")
jev_passes = [load_pass(v) for v in range(5)]
jev = {key: {v: jev_passes[v][key] for v in range(5) if key in jev_passes[v]} for key in jev_passes[0]}
SOURCES = {"Gemini": gem, "GPT Luna": luna, "Jev": jev}


def complete(pid):
    keys = {k for k, _ in answers[pid] if k is not None}
    return all(all(j in src.get((pid, k), {}) for j in range(5)) for src in SOURCES.values() for k in keys)


pids = sorted(p for p in answers if complete(p))
out = {"problems": len(pids), "N": N7, "curve_aggregation": "mean over all k-call subsets of five passes"}
effects = {}
fig, axes = plt.subplots(1, 3, figsize=(5.5, 2.05), sharey=True, gridspec_kw={"wspace": 0.12})
for ax, (name, src) in zip(axes, SOURCES.items()):
    problems = problem_votes(answers, src, pids)
    by_k = {k: subset_curves(problems, N7, k) for k in range(1, 6)}
    out[name] = {}
    for k, C in by_k.items():
        A = C.mean(0)
        out[name][f"{k}_calls"] = {"bon_accuracy": A.round(4).tolist(),
                                   "change_8_to_64": estimate(C[:, -1] - C[:, N7.index(8)])}
        marker, line = STYLES[k - 1]
        color = RAMPS[name][k - 1]
        ax.plot(N7, A, marker=marker, linestyle=line, color=color,
                markerfacecolor="white" if k < 5 else color)
    effects[name] = by_k[5] - by_k[1]
    ax.set_xscale("log", base=2)
    ax.set_xticks(N7, [str(n) for n in N7])
    ax.minorticks_off()
    ax.set_xlabel("$N$ (answers sampled)")
    ax.set_title(f"{name} as verifier", loc="left")
axes[0].set_ylabel("Best-of-$N$ accuracy")
axes[0].set_ylim(0.38, 0.86)
handles = [Line2D([], [], color=INK2, marker=m, linestyle=ls, markerfacecolor="white" if k < 5 else INK2,
                  label=f"{k} call{'s' if k > 1 else ''}") for k, (m, ls) in enumerate(STYLES, 1)]
fig.legend(handles=handles, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.13))
fig.savefig(ROOT / "paper" / "fig_votes.pdf", bbox_inches="tight", metadata={"CreationDate": None})

effects["Gemini minus GPT Luna"] = effects["Gemini"] - effects["GPT Luna"]
out["paired_five_minus_one"] = {}
table_rows = [r"\begin{tabular}{lrr}", r"\toprule",
              r"Verifier & Effect on $A(64)-A(8)$ & Effect on $A(64)$ \\", r"\midrule"]
for name, effect in effects.items():
    endpoint = effect[:, -1]
    scaling = endpoint - effect[:, N7.index(8)]
    out["paired_five_minus_one"][name] = {"change_8_to_64": estimate(scaling), "A64": estimate(endpoint)}
    if name == "Gemini minus GPT Luna":
        table_rows.append(r"\midrule")
    table_rows.append(f"{name} & {table_cell(scaling)} & {table_cell(endpoint)}" + r" \\")
table_rows.extend([r"\bottomrule", r"\end{tabular}"])
(ROOT / "paper" / "tab_votes_paired.tex").write_text("\n".join(table_rows) + "\n")

own, _ = load_gpt_answers(Namespace(tag="gpt_luna_mul", digits=[4, 5], per_stratum=25, responses=128))
own_votes = load_votes(ROOT / "data/gpt_luna_mul/votes_gpt-6-luna.jsonl")
own_problems = problem_votes(own, own_votes, sorted(own))
one = subset_curves(own_problems, [8, 128], 1)
five = subset_curves(own_problems, [8, 128], 5)
effect = five - one
out["luna_on_own_answers"] = {
    "problems": len(own), "N": [8, 128], "one_call": one.mean(0).round(5).tolist(),
    "five_calls": five.mean(0).round(5).tolist(), "difference_in_A128": estimate(effect[:, 1]),
    "difference_in_change_8_to_128": estimate(effect[:, 1] - effect[:, 0]),
}
(ROOT / "results" / "votes_1_to_5.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps({key: out[key] for key in ("problems", "paired_five_minus_one", "luna_on_own_answers")}, indent=2))
