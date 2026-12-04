"""Jev with averaged votes, like the Gemini and GPT Luna verifiers.   python -m experiments.jev_votes

Jev is not deterministic: the same request returns probabilities that differ by about 0.02.
Vote 0 is the original pass (data/full_mul/jev_scores_single.jsonl); votes 1-4 are repeat passes
of the identical requests (jev_scores_single_v1..v4.jsonl, `jev_verify --vote k`). The score
with k votes is the mean of votes 0..k-1.

Analysis planned before the repeat passes were scored, matching what the paper reports for the
other verifiers:
  1. For k = 1, 2, 3, 5 on all 96 problems and on the 85 shared with every verifier: exact
     finite-pool Best-of-N (64 answers per problem), the change from N = 8 to 64 with a
     problem-bootstrap 95% CI, within-problem AUROC, distinct score levels, and A(64), which
     equals the mean top-level correctness m_K.
  2. Five votes against the average of the five one-vote verifiers (each pass on its own),
     paired over problems, as in revision_checks.py for Gemini and Luna.
  3. Call-to-call noise: mean absolute difference between a repeat pass and the original.
Writes results/llm_full_mul_jev_votes.json.
"""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from experiments.jev_theory import finite_pool
from experiments.score_priority import ORDER, PROBS, load_answers
from experiments.revision_checks import load_votes, boot_ci

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "full_mul"
N7 = [1, 2, 4, 8, 16, 32, 64]
VOTES = 5


def load_pass(v):
    path = DATA / ("jev_scores_single.jsonl" if v == 0 else f"jev_scores_single_v{v}.jsonl")
    out = {}
    for line in path.read_text().splitlines():
        r = json.loads(line)
        for key, s in r["scores"].items():
            out[(r["pid"], key)] = 100 * float(s)
    return out


def auroc(S, U):
    pos, neg = S[U == 1], S[U == 0]
    if not len(pos) or not len(neg):
        return None
    return float(np.mean(pos[:, None] > neg[None, :]) + 0.5 * np.mean(pos[:, None] == neg[None, :]))


def per_problem(answers, score_of, pids):
    curves, aurocs, levels = [], [], []
    for pid in pids:
        g = answers[pid]
        S = np.array([-1.0 if key is None else score_of(pid, key) for key, _ in g])
        U = np.array([c for _, c in g], float)
        curves.append([finite_pool(S, U, n) for n in N7])
        a = auroc(S, U)
        if a is not None:
            aurocs.append(a)
        levels.extend(S.tolist())
    return np.array(curves), aurocs, len(np.unique(np.round(levels, 6)))


def summary(C, aurocs, levels):
    d = C[:, 6] - C[:, 3]
    return {"problems": len(C), "N": N7, "bon_accuracy": C.mean(0).round(4).tolist(),
            "best_N": N7[int(np.argmax(C.mean(0).round(4)))],
            "change_8_to_64": {"change": round(float(d.mean()), 4), "ci95": boot_ci(d)},
            "A64_equals_mean_top_level_correctness": round(float(C[:, 6].mean()), 4),
            "within_problem_auroc_mean": round(float(np.mean(aurocs)), 4),
            "distinct_score_levels": levels}


def main():
    answers = load_answers()
    passes = [load_pass(v) for v in range(VOTES)]
    keys = set(passes[0])
    for v, p in enumerate(passes):
        missing = keys - set(p)
        assert not missing, f"vote {v} is missing {len(missing)} answers; finish `jev_verify --vote {v}` first"

    gem = load_votes(DATA / "verifications_votes.jsonl")
    all96 = sorted(answers)
    shared85 = [pid for pid in all96
                if all(all(j in gem[(pid, k)] for j in range(5)) for k in {k for k, _ in answers[pid] if k is not None})]

    out = {"votes_available": VOTES, "noise": {}}
    for v in range(1, VOTES):
        diff = [abs(passes[v][k] - passes[0][k]) / 100 for k in keys]
        out["noise"][f"vote_{v}_vs_original"] = {"mean_abs_diff": round(float(np.mean(diff)), 4),
                                                  "share_identical": round(float(np.mean(np.array(diff) == 0)), 4)}

    for name, pids in [("all_96", all96), ("shared_85", shared85)]:
        res = {}
        for k in [1, 2, 3, 5]:
            score = lambda pid, key, k=k: float(np.mean([passes[j][(pid, key)] for j in range(k)]))
            res[f"{k}_votes"] = summary(*per_problem(answers, score, pids))
            if name == "all_96":
                for s in ORDER:
                    res[f"{k}_votes"][s] = summary(*per_problem(answers, score, [p for p in pids if PROBS[p]["stratum"] == s]))
        out[name] = res

        # Five votes against the average of the five single-vote verifiers, paired over problems.
        five = per_problem(answers, lambda pid, key: float(np.mean([p[(pid, key)] for p in passes])), pids)[0]
        singles = np.mean([per_problem(answers, lambda pid, key, p=p: p[(pid, key)], pids)[0] for p in passes], axis=0)
        d = (five[:, 6] - five[:, 3]) - (singles[:, 6] - singles[:, 3])
        out[name]["five_vs_one_vote_average"] = {
            "change_8_to_64_five_votes": round(float((five[:, 6] - five[:, 3]).mean()), 4),
            "change_8_to_64_one_vote_average": round(float((singles[:, 6] - singles[:, 3]).mean()), 4),
            "difference": {"change": round(float(d.mean()), 4), "ci95": boot_ci(d)},
            "A64_five_votes": round(float(five[:, 6].mean()), 4),
            "A64_one_vote_average": round(float(singles[:, 6].mean()), 4),
            "A64_difference": {"change": round(float((five[:, 6] - singles[:, 6]).mean()), 4),
                               "ci95": boot_ci(five[:, 6] - singles[:, 6])},
        }

    (ROOT / "results" / "llm_full_mul_jev_votes.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out["noise"]))
    for name in ["all_96", "shared_85"]:
        for k in [1, 2, 3, 5]:
            r = out[name][f"{k}_votes"]
            print(f"{name} {k} votes: A={r['bon_accuracy']} 8->64 {r['change_8_to_64']} AUROC {r['within_problem_auroc_mean']} levels {r['distinct_score_levels']}")
        print(name, "five vs one:", json.dumps(out[name]["five_vs_one_vote_average"]))


if __name__ == "__main__":
    main()
