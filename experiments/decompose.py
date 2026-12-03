"""Why does Best-of-N pick a wrong answer? Coverage, outright losses and tie losses.

    python -m experiments.decompose

EXPLORATORY. Added on 3 December 2026, after every result in the paper was known and after an
outside reviewer suggested the split. Nothing was committed in advance. It uses no new model
calls and changes no saved prompt, seed, problem set or score.

For N answers drawn without replacement from a problem's saved pool, a wrong selection is one of
  - coverage loss: no drawn answer is correct;
  - outright loss: a correct answer was drawn, and every top-scored answer is wrong;
  - tie loss: a correct answer shares the top score with a wrong one and the uniform tie-break
    picks the wrong one (counted as the wrong share of the top-scored draws).
The three sum to one minus the Best-of-N accuracy. Estimated by Monte Carlo (DRAWS draws per
problem and budget, seed 0), exact when the whole pool is drawn. One-call figures average the
five single calls. Intervals are paired 95% percentile bootstrap intervals over problems.

Also reported, on the whole pools:
  - within-problem AUROC of the score for correct against wrong answers (ties count one half),
    averaged over problems that have both kinds;
  - the five-call mean rounded back to the nearest score a single call actually produced
    (same five calls, original score resolution);
  - one call with top ties broken uniformly over distinct answers instead of drawn answers,
    which removes the weight a tie gives to answers that were sampled often;
  - persistence: given that a distinct wrong answer outscored the correct answer in one call,
    how often it does so again in a different call, against the unconditional rate.

Writes results/decompose.json.
"""
import argparse
import json
from itertools import permutations
from pathlib import Path

import numpy as np

from experiments.baselines import complete
from experiments.gpt_jev import load
from experiments.revision_checks import boot_ci, load_votes
from experiments.score_priority import load_answers

ROOT = Path(__file__).resolve().parent.parent
DRAWS, CALLS = 2000, 5


def split(S, U, n, rng, K=None):
    """Mean (coverage, outright, tie) loss over draws of n answers.

    With K (an id per distinct answer) a top tie is broken uniformly over the distinct answers
    in it, not over the drawn answers, so how often an answer was drawn no longer counts."""
    R = len(S)
    if n >= R:
        idx = np.arange(R)[None, :]
    else:
        idx = np.argsort(rng.random((DRAWS, R)), axis=1)[:, :n]
    s, u = S[idx], U[idx]
    top = s == s.max(1, keepdims=True)
    has = u.any(1)
    if K is None:
        share = (u * top).sum(1) / top.sum(1)      # correct share of the top-scored draws
    else:
        k = K[idx]
        share = np.array([len(set(r[t & (c == 1)])) / len(set(r[t])) for r, t, c in zip(k, top, u)])
    cov = ~has
    out = has & (share == 0)
    tie = np.where(has & (share > 0), 1 - share, 0.0)
    return np.array([cov.mean(), out.mean(), tie.mean()])


def auroc(S, U):
    c, w = S[U == 1], S[U == 0]
    if not len(c) or not len(w):
        return None
    d = c[:, None] - w[None, :]
    return float(((d > 0) + 0.5 * (d == 0)).mean())


def study(name, answers, pids, votes, ns):
    rng = np.random.default_rng(0)
    one = [lambda p, k, j=j: votes[(p, k)][j] for j in range(CALLS)]
    five = lambda p, k: float(np.mean([votes[(p, k)][j] for j in range(CALLS)]))
    grid = np.array(sorted({v for d in votes.values() for v in d.values()}))
    snap = lambda p, k: float(grid[np.abs(grid - five(p, k)).argmin()])

    def arrays(f, p):
        g = answers[p]
        return (np.array([-1.0 if k is None else f(p, k) for k, _ in g]), np.array([c for _, c in g], float))

    def ids(p):
        index = {}
        return np.array([index.setdefault(k, len(index)) for k, _ in answers[p]])

    def table(fs, distinct=False):   # (problems, len(ns), 3), averaged over the score functions in fs
        return np.mean([[[split(*arrays(f, p), n, rng, ids(p) if distinct else None) for n in ns]
                         for p in pids] for f in fs], 0)

    T = {"one call": table(one), "five calls": table([five]),
         "five calls, rounded to the single-call grid": table([snap]),
         "one call, ties broken over distinct answers": table(one, distinct=True)}
    out = {"problems": len(pids), "N": ns, "distinct_single_call_scores": len(grid),
           "pools_with_a_correct_answer": int(sum(any(c for _, c in answers[p]) for p in pids))}
    for label, t in T.items():
        m = t.mean(0)
        out[label] = {"coverage_loss": m[:, 0].round(4).tolist(), "outright_loss": m[:, 1].round(4).tolist(),
                      "tie_loss": m[:, 2].round(4).tolist(), "accuracy": (1 - m.sum(1)).round(4).tolist()}
    d = T["five calls"] - T["one call"]
    r = T["five calls, rounded to the single-call grid"] - T["one call"]
    acc = {k: 1 - t.sum(2) for k, t in T.items()}
    pair = lambda a, b, i: {"difference": round(float((acc[a] - acc[b])[:, i].mean()), 4),
                            "ci95": boot_ci((acc[a] - acc[b])[:, i])}
    out["accuracy_contrasts"] = {
        str(n): {"rounded_minus_unrounded_five_calls": pair("five calls, rounded to the single-call grid", "five calls", i),
                 "one_call_distinct_ties_minus_one_call": pair("one call, ties broken over distinct answers", "one call", i),
                 "one_call_distinct_ties_minus_five_calls": pair("one call, ties broken over distinct answers", "five calls", i)}
        for i, n in enumerate(ns)}
    out["five_minus_one"] = {
        str(n): {"outright_loss": {"difference": round(float(d[:, i, 1].mean()), 4), "ci95": boot_ci(d[:, i, 1])},
                 "tie_loss": {"difference": round(float(d[:, i, 2].mean()), 4), "ci95": boot_ci(d[:, i, 2])},
                 "accuracy": {"difference": round(float(-d[:, i].sum(1).mean()), 4), "ci95": boot_ci(-d[:, i].sum(1))},
                 "accuracy_rounded": {"difference": round(float(-r[:, i].sum(1).mean()), 4),
                                      "ci95": boot_ci(-r[:, i].sum(1))}}
        for i, n in enumerate(ns)}

    a1 = [[auroc(*arrays(f, p)) for f in one] for p in pids]
    a5 = [auroc(*arrays(five, p)) for p in pids]
    keep = [i for i, a in enumerate(a5) if a is not None]
    a1 = np.array([np.mean(a1[i]) for i in keep])
    a5 = np.array([a5[i] for i in keep])
    out["within_problem_auroc"] = {"problems": len(keep), "one call": round(float(a1.mean()), 4),
                                   "five calls": round(float(a5.mean()), 4),
                                   "difference": round(float((a5 - a1).mean()), 4), "ci95": boot_ci(a5 - a1)}

    # persistence of outright wins by a distinct wrong answer over the correct answer, across calls
    again = base = pairs = cond = 0
    for p in pids:
        keys = {k: c for k, c in answers[p] if k is not None}
        good = [k for k, c in keys.items() if c]
        bad = [k for k, c in keys.items() if not c]
        if not good or not bad:
            continue
        best = lambda j: max(votes[(p, k)][j] for k in good)
        for w in bad:
            win = [votes[(p, w)][j] > best(j) for j in range(CALLS)]
            for j, k in permutations(range(CALLS), 2):
                pairs += 1
                base += win[k]
                if win[j]:
                    cond += 1
                    again += win[k]
    out["persistence"] = {"wrong_answer_beats_correct_rate": round(base / max(pairs, 1), 4),
                          "rate_given_it_did_in_another_call": round(again / max(cond, 1), 4),
                          "ordered_call_pairs": pairs}
    i = len(ns) - 1
    print(f"\n{name}: {len(pids)} problems, N = {ns[i]}")
    for label in T:
        o = out[label]
        print(f"  {label:45s} coverage {o['coverage_loss'][i]:.3f} outright {o['outright_loss'][i]:.3f} "
              f"tie {o['tie_loss'][i]:.3f} accuracy {o['accuracy'][i]:.3f}")
    print("  five minus one:", json.dumps(out["five_minus_one"][str(ns[i])]))
    print("  contrasts:", json.dumps(out["accuracy_contrasts"][str(ns[i])]))
    print("  AUROC:", out["within_problem_auroc"], "\n  persistence:", out["persistence"])
    return out


def main():
    out = {"note": "Exploratory; see the module docstring.", "draws_per_problem_and_budget": DRAWS}
    ns = [2, 4, 8, 16, 32, 64]
    answers = load_answers()
    data = ROOT / "data" / "full_mul"
    gem = load_votes(data / "verifications_votes.jsonl")
    luna = load_votes(data / "votes_gpt-6-luna.jsonl")
    full = lambda v: (lambda p, k: all(j in v[(p, k)] for j in range(CALLS)))
    shared = complete(answers, sorted(answers), full(gem))
    out["Multiplication, Gemini answers | Gemini"] = study("mul/Gemini | Gemini", answers, shared, gem, ns)
    out["Multiplication, Gemini answers | GPT Luna"] = study(
        "mul/Gemini | Luna", answers, complete(answers, shared, full(luna)), luna, ns)
    for label, tag, task, R in (("Multiplication, Luna answers", "gpt_luna_mul", "mul", 128),
                                ("Trivia, Luna answers", "gpt_luna_trivia", "trivia", 64)):
        a, _ = load(argparse.Namespace(task=task, tag=tag, per_stratum=25, responses=R, digits=[4, 5]))
        v = load_votes(ROOT / "data" / tag / "votes_gpt-6-luna.jsonl")
        out[f"{label} | GPT Luna"] = study(f"{tag} | Luna", a, complete(a, sorted(a), full(v)),
                                           v, ns + ([128] if R == 128 else []))
    (ROOT / "results" / "decompose.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
