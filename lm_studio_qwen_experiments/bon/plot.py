"""Plot a completed synthetic or Qwen study with Matplotlib."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def read_curve(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def plot(run):
    fig, ax = plt.subplots(figsize=(8, 4.7), layout="constrained")
    if (run / "curve.csv").is_file():
        groups = {}
        for row in read_curve(run / "curve.csv"):
            groups.setdefault(row["verifier"], []).append(row)
        labels = {"monotone": "Monotone verifier", "upper_tail_failure": "Upper-tail failure"}
        for name, rows in groups.items():
            line, = ax.plot(
                [int(row["n"]) for row in rows], [float(row["accuracy"]) for row in rows],
                label=labels.get(name, name), linewidth=2.2,
            )
            measured = [row for row in rows if int(row["n"]) in {1, 2, 4, 8, 16, 32, 64}]
            ax.scatter(
                [int(row["n"]) for row in measured],
                [float(row["monte_carlo_accuracy"]) for row in measured],
                color=line.get_color(), s=24, zorder=3,
            )
        ax.set_title("Matched global metrics, different Best-of-N accuracy", loc="left")
        ax.set_xlabel("Candidates sampled, N  •  lines: exact  •  points: Monte Carlo")
        ax.set_ylabel("Accuracy")
    else:
        sources = [
            ("plausibility", "Plausibility verifier"),
            ("modular_control", "Modular control"),
        ]
        for folder, label in sources:
            rows = read_curve(run / folder / "curve.csv")
            budgets = [int(row["n"]) for row in rows]
            ax.plot(budgets, [float(row["accuracy"]) for row in rows], "o-", label=label)
        ax.plot(
            budgets, [float(row["oracle_accuracy"]) for row in rows],
            "--", color="#777777", label="Oracle coverage",
        )
        summary = json.loads((run / "plausibility" / "summary.json").read_text(encoding="utf-8"))
        profile = summary["metadata"].get("task_profile", "mixed")
        label = "hard-only" if profile == "hard" else "mixed difficulty"
        ax.set_title(f"Qwen Best-of-N accuracy ({summary['prompt_count']} prompts, {label})", loc="left")
        ax.set_ylabel("Accuracy or coverage")
        ax.set_xlabel("Candidates sampled, N")
    ax.set_xscale("log", base=2)
    ticks = [n for n in (1, 2, 4, 8, 16, 32, 64) if n <= ax.get_xlim()[1]]
    ax.set_xticks(ticks, [str(n) for n in ticks])
    ax.set_ylim(0, 1.02)
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    ax.grid(axis="y", alpha=0.25)
    ax.legend(loc="best", frameon=False)
    target = run / "accuracy.png"
    fig.savefig(target, dpi=160)
    plt.close(fig)
    print(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="Directory containing a completed run.")
    plot(parser.parse_args().run)
