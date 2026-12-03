"""Figure: Best-of-N on the saved scores as the generator's accuracy is varied by hand.

    python -m experiments.simulate_base     # writes results/simulate_base.json
    python paper/make_sim_figure.py         (from the repository root)

Three panels show the simulated curves for one verifier each; the last shows, for every
verifier, the gain of Best-of-64 over a single answer against the generator's accuracy.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "results" / "simulate_base.json").read_text())
INK, INK2 = "#0b0b0b", "#52514e"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"], "mathtext.fontset": "stix",
    "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e4e3df", "grid.linewidth": 0.6,
    "legend.frameon": False, "legend.fontsize": 6.5, "lines.linewidth": 1.3, "lines.markersize": 2.6,
})
PANELS = [
    ("Multiplication, Gemini answers | Gemini, 5 calls", "Multiplication\nverifier: Gemini, 5 calls"),
    ("Multiplication, Gemini answers | Jev", "Multiplication\nverifier: Jev"),
    ("Math Stack Exchange, human answers | Jev, timing hidden", "Math Stack Exchange\nverifier: Jev"),
]
SHOWN = ["0.0", "0.05", "0.1", "0.3", "0.5", "0.7", "0.9", "0.99", "1.0"]
RAMP = ["#b9b8b2", "#9fc0de", "#779fc7", "#4f86c0", "#2f6aa8", "#1f528a", "#163f6c", "#0e2c4e", "#0b0b0b"]
GAIN = [  # key, label, colour, line style
    ("Multiplication, Gemini answers | Gemini, 5 calls", "Mult., Gemini 5 calls", "#2866a8", "-"),
    ("Multiplication, Gemini answers | Jev", "Mult., Jev", "#b66236", "-"),
    ("Multiplication, Gemini answers | GPT Luna, 5 calls", "Mult., Luna 5 calls", "#2b7950", "-"),
    ("Trivia, Luna answers | Jev", "Trivia, Jev", "#b66236", "--"),
    ("Trivia, Luna answers | GPT Luna, 5 calls", "Trivia, Luna 5 calls", "#2b7950", "--"),
    ("Math Stack Exchange, human answers | Jev, timing hidden", "Stack Exch., Jev", "#b66236", ":"),
]

fig, axes = plt.subplots(1, 4, figsize=(8.2, 2.25), gridspec_kw={"width_ratios": [1, 1, 1, 1.25]})
for ax, (key, title) in zip(axes, PANELS):
    r = D[key]
    for pi, color in zip(SHOWN, RAMP):
        ax.plot(r["N"], r["simulated"][pi]["accuracy"], color=color, marker="o", label=f"{float(pi):g}")
    ax.set_xscale("log", base=2)
    ax.set_xticks([1, 4, 16, 64, 256, 1024])
    ax.set_xticklabels(["1", "4", "16", "64", "256", "1024"])
    ax.set_xlim(0.8, 1300)
    ax.set_ylim(-0.03, 1.03)
    ax.set_title(title)
    ax.set_xlabel("Answers sampled, $N$")
axes[0].set_ylabel("Accuracy of the selected answer")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h[::-1], l[::-1], title="Generator\naccuracy", title_fontsize=6.5, loc="center left",
           bbox_to_anchor=(-0.075, 0.55), handlelength=1.4, labelspacing=0.3)

ax = axes[3]
pis = [float(p) for p in D["pi"]]
ax.axhline(0, color=INK2, linewidth=0.6)
for key, label, color, ls in GAIN:
    s = D[key]["simulated"]
    ax.plot(pis, [s[str(p)]["gain_at_64"]["value"] for p in D["pi"]], color=color, linestyle=ls, label=label)
ax.set_title("Gain of Best-of-64\nover one answer")
ax.set_xlabel("Generator accuracy")
ax.set_xlim(0, 1)
ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), handlelength=2.2, labelspacing=0.4)
fig.tight_layout(w_pad=0.8)
fig.savefig(ROOT / "paper" / "fig_sim.pdf", bbox_inches="tight", metadata={"CreationDate": None})
fig.savefig(ROOT / "figures" / "fig_sim.png", dpi=200, bbox_inches="tight")
print("wrote paper/fig_sim.pdf and figures/fig_sim.png")
