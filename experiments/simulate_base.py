"""Simulation on the saved scores: what happens to Best-of-N as the generator's accuracy changes?

    python -m experiments.simulate_base

The real experiments fix the generator, so each problem has one base accuracy. Here the
verifier is kept exactly as measured and the generator's accuracy is set by hand.

For each problem that has at least one correct and one wrong saved answer:
  - a simulated answer is correct with probability pi, chosen by us;
  - a correct one takes its score from the problem's saved correct answers, a wrong one from
    its saved wrong answers, each drawn with replacement in proportion to how often it occurred.
The top-scored of N such answers is selected (ties broken at random). Because the scores take
finitely many values the expected accuracy is exact (the finite-score formula), so nothing is
sampled and there is no Monte Carlo error. Curves are averaged over problems, never pooled.

Only the mix of correct and wrong answers changes. The verifier's scores, and so its ability to
tell a problem's correct answer from its wrong ones, are the measured ones. A problem with no
correct (or no wrong) saved answer has no score to draw from and is left out; the counts are
reported.

Also reported, because the simulation is only useful next to it: the distribution of the real
per-problem base accuracy, and the real finite-pool curves grouped by that base accuracy.
Writes results/simulate_base.json.
"""
import json
from argparse import Namespace
from pathlib import Path

import numpy as np

from experiments.jev_theory import finite_pool, jev_scores
from experiments.revision_checks import load_votes
from experiments.score_priority import load_answers

ROOT = Path(__file__).resolve().parent.parent
PIS = [0.0, 0.01, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99, 1.0]
NS = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024]
BINS = [(0.0, 0.1), (0.1, 0.5), (0.5, 0.9), (0.9, 1.0001)]


def curve(S, U, pi, ns=NS):
    """Exact Best-of-N accuracy when an answer is correct with probability pi."""
    S, U = np.asarray(S, float), np.asarray(U, float)
    w = np.where(U == 1, pi / max(U.sum(), 1), (1 - pi) / max((1 - U).sum(), 1))
    levels = np.unique(S)
    p = np.array([w[S == v].sum() for v in levels])
    c = np.array([w[(S == v) & (U == 1)].sum() for v in levels])
    m = np.divide(c, p, out=np.zeros_like(p), where=p > 0)
    F = np.cumsum(p)
    F0 = np.concatenate([[0.0], F[:-1]])
    return [float(np.sum(m * (F ** n - F0 ** n))) for n in ns]


def boot(d, seed=0, draws=2000):
    rng = np.random.default_rng(seed)
    d = np.asarray(d)
    b = d[rng.integers(0, len(d), (draws, len(d)))].mean(1)
    return [round(float(x), 4) for x in np.percentile(b, [2.5, 97.5])]


def study(name, problems):
    """problems: list of (scores, correct) arrays, one pair per problem."""
    base = np.array([U.mean() for _, U in problems])
    mixed = [(S, U) for S, U in problems if 0 < U.mean() < 1]
    out = {
        "problems": len(problems), "problems_with_both_kinds": len(mixed),
        "problems_no_correct_answer": int((base == 0).sum()), "problems_all_correct": int((base == 1).sum()),
        "real_base_accuracy": {"mean": round(float(base.mean()), 4),
                               "quartiles": [round(float(x), 4) for x in np.percentile(base, [25, 50, 75])],
                               "min": round(float(base.min()), 4), "max": round(float(base.max()), 4)},
        "N": NS, "simulated": {},
    }
    i8, i64, last = NS.index(8), NS.index(64), len(NS) - 1
    for pi in PIS:
        C = np.array([curve(S, U, pi) for S, U in mixed])
        A = C.mean(0)
        k = int(A.argmax())
        out["simulated"][str(pi)] = {
            "accuracy": A.round(4).tolist(), "peak_N": NS[k], "peak_accuracy": round(float(A[k]), 4),
            "gain_at_64": {"value": round(float(A[i64] - pi), 4), "ci95": boot(C[:, i64] - pi)},
            "change_8_to_64": {"value": round(float(A[i64] - A[i8]), 4), "ci95": boot(C[:, i64] - C[:, i8])},
            "change_peak_to_1024": {"value": round(float(A[last] - A[k]), 4), "ci95": boot(C[:, last] - C[:, k])},
        }
    # check: at each problem's own base accuracy the simulation is the plug-in formula on the saved answers
    own = np.array([curve(S, U, U.mean()) for S, U in mixed]).mean(0)
    out["check_at_real_base_accuracy"] = own.round(4).tolist()
    # the real curves, grouped by the real base accuracy (drawing from the saved answers, no replacement)
    R = min(len(S) for S, _ in problems)
    real_ns = [n for n in NS if n <= R]
    out["real_by_base_accuracy"] = {"N": real_ns}
    for lo, hi in BINS:
        sub = [(S, U) for (S, U), b in zip(problems, base) if lo <= b < hi]
        if sub:
            C = np.array([[finite_pool(S, U, n) for n in real_ns] for S, U in sub])
            out["real_by_base_accuracy"][f"{lo:g} to {min(hi, 1):g}"] = {
                "problems": len(sub), "accuracy": C.mean(0).round(4).tolist()}
    row = lambda pi: out["simulated"][str(pi)]
    print(f"\n{name}: {len(mixed)} of {len(problems)} problems used; real base accuracy mean {base.mean():.3f}")
    print("   pi   " + " ".join(f"N={n:<5d}" for n in NS) + " peak")
    for pi in PIS:
        print(f"  {pi:4.2f}  " + " ".join(f"{a:7.3f}" for a in row(pi)["accuracy"]) + f"  {row(pi)['peak_N']}")
    return out


def from_keys(answers, score):
    """answers: pid -> [(answer key, correct)]; score: (pid, key) -> score. Unparsed answers score -1."""
    out = []
    for pid, graded in answers.items():
        if all((pid, k) in score for k, _ in graded if k is not None):
            out.append((np.array([-1.0 if k is None else score[(pid, k)] for k, _ in graded]),
                        np.array([c for _, c in graded], float)))
    return out


def five(votes):
    return {key: float(np.mean([d[j] for j in range(5)])) for key, d in votes.items() if all(j in d for j in range(5))}


def jev_file(tag):
    score = {}
    for line in (ROOT / "data" / tag / "jev_scores_single.jsonl").read_text().splitlines():
        r = json.loads(line)
        for key, s in r["scores"].items():
            score[(r["pid"], key)] = 100 * float(s)
    return score


def main():
    out = {"pi": PIS, "note": "simulated curves are exact, not sampled; intervals are a bootstrap over problems"}

    gem = load_answers()
    full = ROOT / "data" / "full_mul"
    out["Multiplication, Gemini answers | Gemini, 5 calls"] = study(
        "mul/Gemini | Gemini 5", from_keys(gem, five(load_votes(full / "verifications_votes.jsonl"))))
    out["Multiplication, Gemini answers | Jev"] = study("mul/Gemini | Jev", from_keys(gem, jev_scores()))
    out["Multiplication, Gemini answers | GPT Luna, 5 calls"] = study(
        "mul/Gemini | Luna 5", from_keys(gem, five(load_votes(full / "votes_gpt-6-luna.jsonl"))))

    from experiments.gpt_jev import load
    for label, tag, task, R in (("Multiplication, Luna answers", "gpt_luna_mul", "mul", 128),
                                ("Trivia, Luna answers", "gpt_luna_trivia", "trivia", 64)):
        answers, _ = load(Namespace(task=task, tag=tag, per_stratum=25, responses=R, digits=[4, 5]))
        out[f"{label} | Jev"] = study(f"{tag} | Jev", from_keys(answers, jev_file(tag)))
        out[f"{label} | GPT Luna, 5 calls"] = study(
            f"{tag} | Luna 5", from_keys(answers, five(load_votes(ROOT / "data" / tag / "votes_gpt-6-luna.jsonl"))))

    from experiments.mse import load_scores, questions
    for cond, label in (("nodate", "timing hidden"), ("date", "timing shown")):
        sc = load_scores(cond)
        probs = [(np.array([sc[(q["qid"], a["aid"])] for a in q["answers"]]),
                  np.array([float(a["accepted"]) for a in q["answers"]])) for q in questions()]
        out[f"Math Stack Exchange, human answers | Jev, {label}"] = study(f"MSE | Jev {cond}", probs)

    (ROOT / "results" / "simulate_base.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
