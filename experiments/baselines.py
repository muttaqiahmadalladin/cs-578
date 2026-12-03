"""Majority vote and a no-signal selector on the saved answer pools.   python -m experiments.baselines

EXPLORATORY. Added on 2 December 2026, after every verifier result in the paper was known. No
prediction was committed for it, and nothing here changes a saved prompt, seed, problem set or
score. It uses no verifier calls.

Selectors, applied to N answers drawn without replacement from a problem's saved pool:
  - Majority vote: the most frequent parsed answer, ties broken uniformly. Unparsed answers
    abstain; a draw with no parsed answer counts as wrong.
  - No-signal selector: a uniformly chosen distinct parsed answer from the draw. Scores are
    cached per distinct answer, so this is what Best-of-N returns with a verifier whose scores
    are independent of correctness and never tie. It is the floor a verifier with no ranking
    ability reaches; it discards how often each answer was drawn.
Both are Monte Carlo estimates for N below the pool size (DRAWS draws per problem and budget,
seed 0) and exact when the whole pool is drawn.

Verifier curves are the exact finite-pool values the paper uses (score -1 for an unparsed
answer, uniform tie-breaking), on the same problems. One-call curves for Gemini and GPT Luna
average the five single-pass curves, as in the paper. Intervals are paired 95% percentile
bootstrap intervals over problems (4,000 draws, seed 0), pointwise.

Tasks: Gemini's multiplication answers (the 85 problems scored by every verifier, and all 96
complete problems), GPT Luna's trivia answers (100 questions), GPT Luna's multiplication answers
(50 problems, 128 answers). Stack Exchange is left out: its candidates are distinct human
answers, so there is nothing to vote over.

Writes results/baselines.json.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from experiments.gpt_jev import load
from experiments.jev_theory import finite_pool
from experiments.revision_checks import boot_ci, load_votes
from experiments.score_priority import load_answers

ROOT = Path(__file__).resolve().parent.parent
DRAWS = 2000
CALLS = 5


def baseline_curves(answers, pids, ns, seed=0):
    """Per-problem accuracy of majority vote and the no-signal selector: two (problems, len(ns)) arrays."""
    rng = np.random.default_rng(seed)
    mv_all, ns_all = [], []
    for pid in pids:
        g = answers[pid]
        keys = sorted({k for k, _ in g if k is not None})
        index = {k: i for i, k in enumerate(keys)}
        ids = np.array([-1 if k is None else index[k] for k, _ in g])
        corr = np.zeros(len(keys))
        for k, c in g:
            if k is not None:
                corr[index[k]] = c
        R, D = len(g), len(keys)
        mv_row, ns_row = [], []
        for n in ns:
            if n >= R:
                rows = ids[None, :]
            else:
                rows = ids[np.argsort(rng.random((DRAWS, R)), axis=1)[:, :n]]
            counts = (rows[:, :, None] == np.arange(D)[None, None, :]).sum(1)
            present = counts > 0
            n_present = present.sum(1)
            ns_acc = np.where(n_present > 0, (present * corr).sum(1) / np.maximum(n_present, 1), 0.0)
            top = counts.max(1) if D else np.zeros(len(rows))
            win = (counts == top[:, None]) & (top[:, None] > 0)
            mv_acc = np.where(top > 0, (win * corr).sum(1) / np.maximum(win.sum(1), 1), 0.0)
            mv_row.append(mv_acc.mean())
            ns_row.append(ns_acc.mean())
        mv_all.append(mv_row)
        ns_all.append(ns_row)
    return np.array(mv_all), np.array(ns_all)


def verifier_curves(answers, pids, score_of, ns):
    out = []
    for pid in pids:
        g = answers[pid]
        S = np.array([-1.0 if k is None else score_of(pid, k) for k, _ in g])
        U = np.array([c for _, c in g], float)
        out.append([finite_pool(S, U, n) for n in ns])
    return np.array(out)


def complete(answers, pids, has):
    return [p for p in pids if all(has(p, k) for k, _ in answers[p] if k is not None)]


def jev_file(path):
    score = {}
    for line in path.read_text().splitlines():
        r = json.loads(line)
        for key, s in r["scores"].items():
            score[(r["pid"], key)] = 100 * float(s)
    return score


def vote_verifiers(name, votes):
    """Five-call and averaged one-call score functions from a vote file."""
    has = lambda p, k: all(j in votes[(p, k)] for j in range(CALLS))
    five = lambda p, k: float(np.mean([votes[(p, k)][j] for j in range(CALLS)]))
    ones = [lambda p, k, j=j: votes[(p, k)][j] for j in range(CALLS)]
    return {f"{name}, five calls": (has, [five]), f"{name}, one call": (has, ones)}


def r4(x):
    return round(float(x), 4)


def paired(d):
    return {"difference": r4(d.mean()), "ci95": boot_ci(d)}


def study(answers, pids, ns, verifiers):
    """Compare both baselines with each verifier on the problems that verifier fully scored."""
    i8, last = ns.index(8), len(ns) - 1
    mv, null = baseline_curves(answers, pids, ns)
    row = {p: i for i, p in enumerate(pids)}
    out = {
        "problems": len(pids), "N": ns,
        "majority_vote": [r4(x) for x in mv.mean(0)],
        "no_signal": [r4(x) for x in null.mean(0)],
        "majority_vote_change_1_to_max": paired(mv[:, last] - mv[:, 0]),
        "no_signal_change_1_to_max": paired(null[:, last] - null[:, 0]),
        "verifiers": {},
    }
    for name, (has, score_fns) in verifiers.items():
        ok = complete(answers, pids, has)
        C = np.mean([verifier_curves(answers, ok, f, ns) for f in score_fns], axis=0)
        idx = [row[p] for p in ok]
        m, z = mv[idx], null[idx]
        out["verifiers"][name] = {
            "problems": len(ok),
            "accuracy": [r4(x) for x in C.mean(0)],
            "majority_vote_on_these_problems": [r4(x) for x in m.mean(0)],
            "no_signal_on_these_problems": [r4(x) for x in z.mean(0)],
            "verifier_minus_majority_at_8": paired(C[:, i8] - m[:, i8]),
            "verifier_minus_majority_at_max": paired(C[:, last] - m[:, last]),
            "verifier_minus_no_signal_at_max": paired(C[:, last] - z[:, last]),
        }
    return out


def main():
    out = {"note": "Exploratory; added after the paper's verifier results were known. See the module docstring.",
           "draws_per_problem_and_budget": DRAWS}
    ns64 = [1, 2, 4, 8, 16, 32, 64]

    # Gemini's multiplication answers.
    data = ROOT / "data" / "full_mul"
    answers = load_answers()
    all96 = sorted(answers)
    jev = jev_file(data / "jev_scores_single.jsonl")
    gem = load_votes(data / "verifications_votes.jsonl")
    luna = load_votes(data / "votes_gpt-6-luna.jsonl")
    shared85 = complete(answers, all96, lambda p, k: all(j in gem[(p, k)] for j in range(CALLS)))
    jev_v = {"Jev, one call": (lambda p, k: (p, k) in jev, [lambda p, k: jev[(p, k)]])}
    verifiers = {**vote_verifiers("Gemini", gem), **vote_verifiers("GPT Luna", luna), **jev_v}
    out["gemini_multiplication_shared_85"] = study(answers, shared85, ns64, verifiers)
    out["gemini_multiplication_all_96"] = study(
        answers, all96, ns64, {**vote_verifiers("GPT Luna", luna), **jev_v})

    # GPT Luna's trivia and multiplication answers.
    for tag, task, responses, ns in [("gpt_luna_trivia", "trivia", 64, ns64),
                                     ("gpt_luna_mul", "mul", 128, ns64 + [128])]:
        args = argparse.Namespace(task=task, tag=tag, per_stratum=25, responses=responses, digits=[4, 5])
        answers, _ = load(args)
        jev = jev_file(ROOT / "data" / tag / "jev_scores_single.jsonl")
        luna = load_votes(ROOT / "data" / tag / "votes_gpt-6-luna.jsonl")
        verifiers = {**vote_verifiers("GPT Luna", luna),
                     "Jev, one call": (lambda p, k, jev=jev: (p, k) in jev, [lambda p, k, jev=jev: jev[(p, k)]])}
        out[tag] = study(answers, sorted(answers), ns, verifiers)

    path = ROOT / "results" / "baselines.json"
    path.write_text(json.dumps(out, indent=2))
    for task, res in out.items():
        if not isinstance(res, dict):
            continue
        print(f"\n{task}: {res['problems']} problems, N = {res['N']}")
        print(f"  majority vote   {res['majority_vote']}")
        print(f"  no-signal       {res['no_signal']}")
        for name, v in res["verifiers"].items():
            d = v["verifier_minus_majority_at_max"]
            print(f"  {name:22s} ({v['problems']}) {v['accuracy']}  minus majority at max N: "
                  f"{d['difference']:+.4f} {d['ci95']}")
    print(f"\nWrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
