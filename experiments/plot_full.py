"""Figure for the full multiplication run. Run after `score_priority --analyse`:

    python -m experiments.plot_full --k 5
"""
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
plt.rcParams.update({"figure.dpi": 160, "font.size": 10, "axes.grid": True, "grid.alpha": 0.3})

ap = argparse.ArgumentParser()
ap.add_argument("--k", type=int, default=1, help="votes per answer for the left panel")
ap.add_argument("--responses", type=int, choices=(64, 128), default=64)
args = ap.parse_args()
suffix = "_n128" if args.responses == 128 else ""
res = json.loads((ROOT / "results" / f"llm_full_mul{suffix}.json").read_text())
main = res.get(f"{args.k}_votes", {})
if "all" not in main:
    ap.error(f"no {args.responses}-answer pools with {args.k} verifier votes per answer")
NS = main["all"]["N"]

fig, ax = plt.subplots(1, 2, figsize=(11.5, 5.2))
for name, color in (("5 digits", "C2"), ("6 digits", "C0"), ("7 digits", "C3"), ("all", "k")):
    if name not in main or (args.responses == 128 and name == "all" and len(main) == 2):
        continue
    r = main[name]
    A, ci = np.array(r["bon_accuracy"]), np.array(r["ci95"])
    ax[0].plot(NS, A, "o-", color=color, lw=2.4 if name == "all" else 1.5, ms=4,
               label=f"{name} ({r['problems']} problems), best N = {r['best_N']}")
    ax[0].fill_between(NS, ci[:, 0], ci[:, 1], color=color, alpha=0.10)
if args.responses == 128:
    ax[0].set(title=f"Best-of-N with {args.k} verifier vote{'s' if args.k != 1 else ''} per answer")
else:
    ax[0].set(title=f"{args.k} verifier vote per answer: gains stop by N = 16")

detail_groups = (("7 digits", "C3"), ("6 digits", "C0"))
if args.responses == 128 and not any(name in group for name, _ in detail_groups for group in res.values()):
    detail_groups = (("5 digits", "C2"),)
for name, color in detail_groups:
    for k, style in (("1_votes", ":"), ("2_votes", "--"), ("3_votes", "-")):
        if k in res and name in res[k]:
            r = res[k][name]
            ax[1].plot(NS, r["bon_accuracy"], style, color=color, marker="o", ms=3.5, lw=1.8,
                       label=f"{name}, {k[0]} vote{'s' if k[0] != '1' else ''} ({r['problems']} problems)")
ax[1].set(title="Accuracy by verifier vote count" if args.responses == 128
          else "More verifier votes per answer: higher ceiling")

for a in ax:
    a.set_xscale("log", base=2)
    a.set_xticks(NS, NS)
    a.set(xlabel="N (answers sampled per problem)", ylabel="Best-of-N accuracy", ylim=(0, 1.0))
    if a.lines:
        a.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False)
fig.suptitle("Gemini 3.8 Flash on mental multiplication, verified by Gemini 3.8 Flash", fontsize=11)
fig.tight_layout()
out = ROOT / "figures" / f"fig6_llm_full_mul{suffix}.png"
fig.savefig(out)
print("wrote", out)
