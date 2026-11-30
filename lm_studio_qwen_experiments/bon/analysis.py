"""Estimate best-of-N performance and score reliability from completed prompts."""

import csv
import json
import random
from collections import Counter
from pathlib import Path


BOOTSTRAP_REPLICATES = 2_000


def sampling_budgets(max_budget: int) -> tuple[int, ...]:
    """Use the proposal's powers of two and include a smaller custom endpoint."""
    if type(max_budget) is not int or not 1 <= max_budget <= 64:
        raise ValueError("The maximum sampling budget must be an integer from 1 to 64.")
    standard = (1, 2, 4, 8, 16, 32, 64)
    return tuple(n for n in standard if n < max_budget) + (max_budget,)


def _prompt_curves(candidates, budgets):
    winning_score = -1
    winner_correct = any_correct = False
    chosen, oracle = [], []
    targets = set(budgets)
    for n, candidate in enumerate(candidates, start=1):
        score = candidate["score"]
        correct = candidate["correct"]
        if type(score) is not int or not 0 <= score <= 100:
            raise ValueError("Verifier scores must be integers from 0 to 100.")
        if type(correct) is not bool:
            raise ValueError("Candidate correctness must be a boolean.")
        if score > winning_score:
            winning_score, winner_correct = score, correct
        any_correct = any_correct or correct
        if n in targets:
            chosen.append(int(winner_correct))
            oracle.append(int(any_correct))
    return chosen, oracle


def _empirical_iid_curve(counts, correct_counts, budgets):
    total = sum(counts.values())
    cumulative = 0
    previous = [0.0] * len(budgets)
    accuracy = [0.0] * len(budgets)
    for score, count in sorted(counts.items()):
        cumulative += count
        cdf = cumulative / total
        correctness = correct_counts[score] / count
        for index, n in enumerate(budgets):
            max_cdf = cdf**n
            accuracy[index] += correctness * (max_cdf - previous[index])
            previous[index] = max_cdf
    return accuracy


def _percentiles(values):
    ordered = sorted(values)

    def percentile(q):
        position = (len(ordered) - 1) * q
        lower = int(position)
        fraction = position - lower
        return ordered[lower] * (1 - fraction) + ordered[lower + 1] * fraction

    return percentile(0.025), percentile(0.975)


def _bootstrap_intervals(chosen, oracle, seed):
    prompt_count = len(chosen)
    budget_count = len(chosen[0])
    if prompt_count < 2:
        return [(None,) * 6] * budget_count

    rng = random.Random(seed)
    accuracy_samples = [[] for _ in range(budget_count)]
    oracle_samples = [[] for _ in range(budget_count)]
    delta_samples = [[] for _ in range(budget_count)]
    for _ in range(BOOTSTRAP_REPLICATES):
        prompts = rng.choices(range(prompt_count), k=prompt_count)
        baseline = sum(chosen[i][0] for i in prompts) / prompt_count
        for index in range(budget_count):
            accuracy = sum(chosen[i][index] for i in prompts) / prompt_count
            coverage = sum(oracle[i][index] for i in prompts) / prompt_count
            accuracy_samples[index].append(accuracy)
            oracle_samples[index].append(coverage)
            delta_samples[index].append(accuracy - baseline)

    return [
        _percentiles(accuracy) + _percentiles(coverage) + _percentiles(delta)
        for accuracy, coverage, delta in zip(
            accuracy_samples, oracle_samples, delta_samples
        )
    ]


def _global_metrics(counts, correct_counts):
    sample_count = sum(counts.values())
    threshold_hits = 0
    squared_error = 0.0
    calibration_bins = [0.0] * 10
    for score, count in counts.items():
        hits = correct_counts[score]
        probability = score / 100
        threshold_hits += hits if score >= 50 else count - hits
        squared_error += hits * (1 - probability) ** 2 + (count - hits) * probability**2
        calibration_bins[min(score // 10, 9)] += probability * count - hits
    return {
        "candidate_accuracy": sum(correct_counts.values()) / sample_count,
        "classification_accuracy_at_50": threshold_hits / sample_count,
        "brier_score": squared_error / sample_count,
        "expected_calibration_error_10_bins": (
            sum(abs(error) for error in calibration_bins) / sample_count
        ),
    }


def _write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_results(results, output, budgets, *, metadata=None, seed=42) -> dict:
    """Write best-of-N curves, score reliability, and metadata for a real run."""
    budgets = tuple(budgets)
    if (
        not budgets
        or budgets[0] != 1
        or any(type(n) is not int or not 1 <= n <= 64 for n in budgets)
        or tuple(sorted(set(budgets))) != budgets
    ):
        raise ValueError("Use increasing integer budgets starting at 1 and ending at 64 or less.")
    if not results:
        raise ValueError("At least one completed prompt is required.")

    chosen, oracle, plugin = [], [], []
    counts, correct_counts = Counter(), Counter()
    for candidates in results:
        if len(candidates) != budgets[-1]:
            raise ValueError("Each completed prompt must have candidates at the maximum budget.")
        prompt_chosen, prompt_oracle = _prompt_curves(candidates, budgets)
        prompt_counts = Counter(candidate["score"] for candidate in candidates)
        prompt_correct = Counter(
            candidate["score"] for candidate in candidates if candidate["correct"]
        )
        chosen.append(prompt_chosen)
        oracle.append(prompt_oracle)
        plugin.append(_empirical_iid_curve(prompt_counts, prompt_correct, budgets))
        counts.update(prompt_counts)
        correct_counts.update(prompt_correct)

    prompt_count = len(chosen)
    baseline = sum(row[0] for row in chosen) / prompt_count
    intervals = _bootstrap_intervals(chosen, oracle, seed)
    curve = []
    for index, n in enumerate(budgets):
        low, high, oracle_low, oracle_high, delta_low, delta_high = intervals[index]
        accuracy = sum(row[index] for row in chosen) / prompt_count
        curve.append(
            {
                "n": n,
                "accuracy": accuracy,
                "accuracy_ci95_low": low,
                "accuracy_ci95_high": high,
                "oracle_accuracy": sum(row[index] for row in oracle) / prompt_count,
                "oracle_ci95_low": oracle_low,
                "oracle_ci95_high": oracle_high,
                "delta_vs_n1": accuracy - baseline,
                "delta_vs_n1_ci95_low": delta_low,
                "delta_vs_n1_ci95_high": delta_high,
                "prompt_plugin_accuracy": sum(row[index] for row in plugin) / prompt_count,
            }
        )
    reliability = [
        {
            "score": score,
            "count": count,
            "correct_count": correct_counts[score],
            "accuracy": correct_counts[score] / count,
        }
        for score, count in sorted(counts.items())
    ]
    summary = {
        "prompt_count": prompt_count,
        "candidate_count": sum(counts.values()),
        "metadata": dict(metadata or {}),
        "empirical_best_n": max(curve, key=lambda row: row["accuracy"])["n"],
        "global_metrics": _global_metrics(counts, correct_counts),
        "curve": curve,
        "method": {
            "selection": "Nested candidate prefixes, breaking score ties by earliest candidate.",
            "oracle_accuracy": "Fraction of prompts with any correct candidate in the prefix.",
            "intervals": (
                "Pointwise 95% paired percentile intervals from resampling whole prompts. "
                "Intervals require at least two completed prompts."
            ),
            "bootstrap_replicates": BOOTSTRAP_REPLICATES if prompt_count >= 2 else 0,
            "bootstrap_seed": seed,
            "prompt_plugin_accuracy": (
                "Theoretical formula using each prompt's observed joint score-correctness "
                "distribution, then averaging over prompts. This diagnostic models "
                "resampling with replacement from the observed candidates."
            ),
            "global_metrics": (
                "Computed across pooled candidates. Calibration metrics interpret score/100 "
                "as predicted correctness probability. ECE uses ten equal-width score bins."
            ),
        },
    }

    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    _write_csv(output / "curve.csv", curve)
    _write_csv(output / "score_reliability.csv", reliability)
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    from math import isclose
    from tempfile import TemporaryDirectory

    results = [
        [
            {"correct": True, "score": 50},
            {"correct": False, "score": 50},
            {"correct": False, "score": 90},
        ],
        [
            {"correct": False, "score": 40},
            {"correct": True, "score": 70},
            {"correct": True, "score": 70},
        ],
    ]
    assert sampling_budgets(64) == (1, 2, 4, 8, 16, 32, 64)
    with TemporaryDirectory() as directory:
        summary = write_results(results, directory, sampling_budgets(3))
        curve = summary["curve"]
        assert [row["accuracy"] for row in curve] == [0.5, 1.0, 0.5]
        assert [row["oracle_accuracy"] for row in curve] == [0.5, 1.0, 1.0]
        assert [row["delta_vs_n1"] for row in curve] == [0.0, 0.5, 0.0]
        assert isclose(curve[1]["prompt_plugin_accuracy"], 5 / 9)
        assert curve[0]["delta_vs_n1_ci95_low"] == curve[0]["delta_vs_n1_ci95_high"] == 0
        assert set(path.name for path in Path(directory).iterdir()) == {
            "curve.csv", "score_reliability.csv", "summary.json"
        }
    print("Analysis self-check passed.")
