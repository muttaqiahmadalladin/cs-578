"""Exact and Monte Carlo Best-of-N accuracy for two matched synthetic verifiers."""

import argparse
import csv
import json
import math
import random
from bisect import bisect_right
from itertools import accumulate, pairwise
from pathlib import Path


SCORES = (0.20, 0.50, 0.55, 0.60)
MASS = (0.41, 0.32, 0.24, 0.03)
CDF = (*accumulate(MASS[:-1]), 1.0)
VERIFIERS = {
    "monotone": (0.20, 0.65, 0.82, 0.96),
    "upper_tail_failure": (0.20, 0.62, 0.90, 0.64),
}
MAX_N = 64


def accuracy(correctness, n):
    return sum(
        rate * (upper**n - lower**n)
        for rate, (lower, upper) in zip(correctness, pairwise((0.0, *CDF)), strict=True)
    )


def increment(correctness, n):
    return sum(
        (right - left) * cdf**n * (1 - cdf)
        for cdf, (left, right) in zip(CDF[:-1], pairwise(correctness), strict=True)
    )


def global_metrics(correctness):
    bins = list(zip(SCORES, MASS, correctness, strict=True))
    return {
        "candidate_accuracy": sum(p * rate for _, p, rate in bins),
        "threshold_accuracy": sum(p * (rate if score >= 0.5 else 1 - rate)
                                  for score, p, rate in bins),
        "brier_score": sum(p * (rate * (1 - score)**2 + (1 - rate) * score**2)
                           for score, p, rate in bins),
        "ece": sum(p * abs(rate - score) for score, p, rate in bins),
    }


def score_cdf_given_correctness(rates, is_correct):
    weights = [p * (rate if is_correct else 1 - rate)
               for p, rate in zip(MASS, rates, strict=True)]
    total = sum(weights)
    return tuple(value / total for value in accumulate(weights[:-1])) + (1.0,)


def monte_carlo(trials, seed):
    rng = random.Random(seed)
    candidate_accuracy = accuracy(VERIFIERS["monotone"], 1)
    conditional_cdfs = [
        (score_cdf_given_correctness(rates, False), score_cdf_given_correctness(rates, True))
        for rates in VERIFIERS.values()
    ]
    counts = [[0] * MAX_N for _ in conditional_cdfs]
    for _ in range(trials):
        best_bins = [-1] * len(counts)
        winners_correct = [False] * len(counts)
        for i in range(MAX_N):
            # Both verifiers score the same candidate and keep the first max on ties.
            is_correct = rng.random() < candidate_accuracy
            score_draw = rng.random()
            for v, cdfs in enumerate(conditional_cdfs):
                score_bin = bisect_right(cdfs[is_correct], score_draw)
                if score_bin > best_bins[v]:
                    best_bins[v] = score_bin
                    winners_correct[v] = is_correct
                counts[v][i] += winners_correct[v]
    return dict(zip(VERIFIERS, counts, strict=True))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=tuple(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(output, trials, seed):
    metrics = {name: global_metrics(rates) for name, rates in VERIFIERS.items()}
    monotone, failing = VERIFIERS.values()
    assert math.isclose(sum(MASS), 1.0)
    assert all(math.isclose(value, metrics["upper_tail_failure"][metric])
               for metric, value in metrics["monotone"].items())
    for rates in VERIFIERS.values():
        for n in range(1, MAX_N + 1):
            assert math.isclose(accuracy(rates, n + 1) - accuracy(rates, n),
                                increment(rates, n), abs_tol=1e-14)

    # For this profile, dividing the increment by CDF[-2]**n leaves two
    # strictly decreasing positive terms and one negative constant.
    assert all(left < right for left, right in pairwise(failing[:-1]))
    assert failing[-1] < failing[-2] and increment(failing, MAX_N) < 0
    assert all(left < right for left, right in pairwise(monotone))
    peak_n = next(n for n in range(1, MAX_N + 1) if increment(failing, n) <= 0)

    counts = monte_carlo(trials, seed)
    curves, score_rows, summaries = [], [], {}
    for name, rates in VERIFIERS.items():
        for n, count in enumerate(counts[name], start=1):
            estimate = count / trials
            curves.append({"verifier": name, "n": n, "accuracy": accuracy(rates, n),
                           "monte_carlo_accuracy": estimate,
                           "monte_carlo_se": math.sqrt(estimate * (1 - estimate) / trials)})
        for score, p, rate in zip(SCORES, MASS, rates, strict=True):
            score_rows.append({"verifier": name, "score": score, "probability": p,
                               "accuracy": rate})
        finite_peak = peak_n if name == "upper_tail_failure" else None
        summaries[name] = {
            "global_metrics": metrics[name],
            "highest_score": SCORES[-1],
            "highest_score_probability": MASS[-1],
            "highest_score_accuracy": rates[-1],
            "accuracy_at_n1": accuracy(rates, 1),
            "accuracy_at_n64": accuracy(rates, MAX_N),
            "finite_peak_n": finite_peak,
            "finite_peak_accuracy": accuracy(rates, finite_peak) if finite_peak else None,
            "limiting_accuracy": rates[-1],
        }

    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "curve.csv", curves)
    write_csv(output / "score_reliability.csv", score_rows)
    summary = {"seed": seed, "trials": trials, "matched_metrics": list(metrics["monotone"]),
               "verifiers": summaries}
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Synthetic curves written to {output}. The upper-tail failure peaks at N={peak_n}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/synthetic"))
    parser.add_argument("--trials", type=int, default=20_000)
    parser.add_argument("--seed", type=int, default=578)
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials must be at least 1")
    run(args.output, args.trials, args.seed)


if __name__ == "__main__":
    main()
