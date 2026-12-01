"""Figure: Best-of-N accuracy with 1, 2, 3, 4 and 5 averaged verifier calls, for each verifier.

    python paper/make_votes_figure.py      (from the repository root)

Same Gemini answers and the same 85 problems in every panel (the problems on which all three
verifiers have five calls per distinct answer). The score with k calls is the mean of calls
0..k-1. Curves are exact for drawing N of a problem's 64 answers. Writes paper/fig_votes.pdf and
results/votes_1_to_5.json.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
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
    "Gemini": ["#b9d4f5", "#86b6ef", "#5598e7", "#2a78d6", "#184f95"],
    "GPT Luna": ["#c4e6d2", "#9fd3b4", "#6fbf93", "#3e9d6c", "#1f6b43"],
    "Jev": ["#f9cdb8", "#f3a987", "#ee885b", "#e0672f", "#a8481b"],
}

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
out = {"problems": len(pids), "N": N7}
fig, axes = plt.subplots(1, 3, figsize=(5.5, 2.1), sharey=True, gridspec_kw={"wspace": 0.08})
for ax, (name, src) in zip(axes, SOURCES.items()):
    out[name] = {}
    for k in range(1, 6):
        C = []
        for pid in pids:
            g = answers[pid]
            S = np.array([-1.0 if key is None else float(np.mean([src[(pid, key)][j] for j in range(k)])) for key, _ in g])
            U = np.array([c for _, c in g], float)
            C.append([finite_pool(S, U, n) for n in N7])
        C = np.array(C)
        A = C.mean(0)
        out[name][f"{k}_calls"] = {"bon_accuracy": A.round(4).tolist(),
                                   "change_8_to_64": {"change": round(float(A[6] - A[3]), 4),
                                                      "ci95": boot_ci(C[:, 6] - C[:, 3])}}
        ax.plot(N7, A, "-o", color=RAMPS[name][k - 1], label=f"{k} call{'s' if k > 1 else ''}")
    ax.set_xscale("log", base=2)
    ax.set_xticks(N7, [str(n) for n in N7])
    ax.minorticks_off()
    ax.set_xlabel("$N$ (answers sampled)")
    ax.set_title(f"{name} as verifier", loc="left")
    ax.legend(loc="lower right" if name == "Gemini" else "upper right", handlelength=1.4, labelspacing=0.25)
axes[0].set_ylabel("Best-of-$N$ accuracy")
axes[0].set_ylim(0.38, 0.86)
fig.savefig(ROOT / "paper" / "fig_votes.pdf", bbox_inches="tight")
(ROOT / "results" / "votes_1_to_5.json").write_text(json.dumps(out, indent=2))
for name in SOURCES:
    print(name, {k: (v["bon_accuracy"][3], v["bon_accuracy"][6], v["change_8_to_64"]["change"], v["change_8_to_64"]["ci95"])
                 for k, v in out[name].items()})
print("problems", len(pids))
