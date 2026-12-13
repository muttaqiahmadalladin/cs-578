"""Analysis of the open-weight judge (data/math/ANALYSIS_PLAN_OPEN_JUDGE.md).

    python -m experiments.open_judge_analysis --set pilot --model qwen3:4b-instruct-2507-q8_0
    python -m experiments.open_judge_analysis --set main  --model qwen3:4b-instruct-2507-q8_0

No model calls. Reads the judge's sampled calls (votes_<slug>.jsonl) and its one-call score
distributions (logits_<slug>.jsonl) and computes, for every condition of the plan, the quantities
of experiments.story (A(N), whole-pool accuracy D with ties over drawn answers, V with ties over
distinct answers, outright and tie loss, top-tie share, within-problem AUROC), on the mixed pools
whose every candidate has a tree row and all five sampled calls. Scores here are not rounded to
integers (story.scoring_rules rounds; the expected score E must stay continuous).

Writes results/open_judge_<set>_<slug>.json.
"""
import argparse
import itertools
import json
from pathlib import Path

import numpy as np

from experiments.open_judge import slug
from experiments.revision_checks import load_votes
from experiments.story import NS, describe, est, evaluate, math_answers, plurality, r4

ROOT = Path(__file__).resolve().parent.parent
CALLS = 5
GATE = 0.55


def direction(a1):
    """O7's predicted sign from the pilot's one-call AUROC (ANALYSIS_PLAN_OPEN_JUDGE.md)."""
    return "positive (Terra-like)" if a1 >= 0.70 else "negative (Luna-like)" if a1 <= 0.60 else "none (descriptive only)"


def load_trees(path):
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if "error" not in r:
            out[(r["pid"], r["key"])] = r
    return out


def num(x):
    """A tree value; a reply that cannot be scored ranks below every scored one, like an unparsed answer."""
    return -1.0 if x is None else float(x)


def conditions(votes, trees, grid):
    """name -> list of score functions (a list of several is averaged, as one call is).

    grid: the values single sampled calls produced on the analysed candidates (snapping target)."""
    grid = np.asarray(grid, float)
    E = lambda p, k: num(trees[(p, k)]["expected"])
    snap = lambda p, k: E(p, k) if E(p, k) < 0 else float(grid[np.abs(grid - E(p, k)).argmin()])
    rules = {"one call": [lambda p, k, j=j: votes[(p, k)][j] for j in range(CALLS)]}
    for m in range(2, CALLS):
        rules[f"{m} calls"] = [lambda p, k, s=s: sum(votes[(p, k)][j] for j in s)
                               for s in itertools.combinations(range(CALLS), m)]
    rules["five calls"] = [lambda p, k: sum(votes[(p, k)][j] for j in range(CALLS))]
    rules["greedy"] = [lambda p, k: num(trees[(p, k)]["greedy"])]
    rules["E"] = [E]
    rules["E snapped to the one-call grid"] = [snap]
    rules["E rounded to 10"] = [lambda p, k: E(p, k) if E(p, k) < 0 else 10.0 * round(E(p, k) / 10)]
    rules["E rounded to 1"] = [lambda p, k: E(p, k) if E(p, k) < 0 else float(round(E(p, k)))]
    return rules


def contrast(got, a, b, ns):
    """Paired effects of condition a against condition b."""
    Ca, Wa, Aa = got[a]
    Cb, Wb, Ab = got[b]
    i8 = ns.index(8)
    both = [i for i, (x, y) in enumerate(zip(Aa, Ab)) if x is not None and y is not None]
    Ba, Bb = Wa[:, 0] - Wa[:, 4], Wb[:, 0] - Wb[:, 4]
    return {
        "D(max)": est(Wa[:, 0] - Wb[:, 0]),
        "V(max)": est(Wa[:, 4] - Wb[:, 4]),
        "B(max)": est(Ba - Bb),
        "A(8)": est(Ca[:, i8] - Cb[:, i8]),
        "I_D = change in A(max)-A(8)": est((Ca[:, -1] - Ca[:, i8]) - (Cb[:, -1] - Cb[:, i8])),
        "outright_loss": est(Wa[:, 2] - Wb[:, 2]),
        "tie_loss": est(Wa[:, 3] - Wb[:, 3]),
        "share_of_pools_with_a_top_tie": est(Wa[:, 6] - Wb[:, 6]),
        "auroc": est([Aa[i] - Ab[i] for i in both]),
    }


def other_judges(folder, answers, pids, ns):
    """GPT judges on the same pools: per-problem effects of five calls against one."""
    out = {}
    for name in ("gpt-6-luna", "gpt-6.1-terra"):
        path = folder / f"votes_{name}.jsonl"
        if not path.exists():
            continue
        v = load_votes(path)
        if not all(all(j in v.get((p, k), {}) for j in range(CALLS)) for p in pids for k, _ in answers[p] if k is not None):
            continue
        one = [lambda p, k, j=j: float(round(v[(p, k)][j])) for j in range(CALLS)]
        five = [lambda p, k: sum(float(round(v[(p, k)][j])) for j in range(CALLS))]
        C1, W1, _ = evaluate(answers, pids, one, ns)
        C5, W5, _ = evaluate(answers, pids, five, ns)
        i8 = ns.index(8)
        out[name] = {"dD": W5[:, 0] - W1[:, 0], "I_D": (C5[:, -1] - C5[:, i8]) - (C1[:, -1] - C1[:, i8]),
                     "D1": W1[:, 0], "D5": W5[:, 0]}
    return out


def tree_checks(votes, trees, keys):
    """Agreement of sampled replies with the tree, and where the tree's mass went."""
    low, n, mass = 0, 0, {"valid": [], "invalid": [], "unseen": [], "truncated": []}
    sample_mean, expected = [], []
    for key in keys:
        t = trees[key]
        d = {int(k): p for k, p in t["dist"].items()}
        for j in range(CALLS):
            n += 1
            low += d.get(int(round(votes[key][j])), 0.0) < 1e-4
        for m in mass:
            mass[m].append(t.get(f"{m}_mass", 0.0))
        sample_mean.append(np.mean([votes[key][j] for j in range(CALLS)]))
        expected.append(t["expected"])
    return {"sampled_calls": n, "sampled_values_with_tree_probability_below_1e-4": int(low),
            "mass_mean": {m: r4(np.mean(x)) for m, x in mass.items()},
            "mass_max": {m: float(np.max(x)) for m, x in mass.items()},
            "corr_E_with_mean_of_five_samples": r4(np.corrcoef(sample_mean, expected)[0, 1]),
            "mean_E_minus_mean_of_samples": r4(np.mean(expected) - np.mean(sample_mean)),
            "eos_assumed_total": int(sum(trees[k]["eos_assumed"] for k in keys)),
            "greedy_unscorable": int(sum(trees[k]["greedy"] is None for k in keys)),
            "expected_undefined": int(sum(trees[k]["expected"] is None for k in keys))}


def call_checks(path, keys):
    """Sampled replies that needed a retry, were cut by the length cap, or never gave an integer."""
    keys = set(keys)
    retries = length = 0
    final = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if (r["pid"], r["key"]) not in keys:
            continue
        retries += r.get("parse_retry", 0) > 0
        length += r.get("done_reason") == "length"
        final[r["id"]] = r["response"]
    from llm.tasks import parse_int
    return {"rows": len(final), "retried_calls": int(retries), "length_capped_replies": int(length),
            "calls_without_an_integer_after_retries": int(sum(parse_int(v) is None for v in final.values()))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["pilot", "main"], required=True)
    ap.add_argument("--model", required=True)
    args = ap.parse_args()
    folder = ROOT / "data" / "math" / ("pilot_luna_answer" if args.set == "pilot" else "main_luna")
    answers = math_answers(folder.name)
    votes = load_votes(folder / f"votes_{slug(args.model)}.jsonl")
    trees = load_trees(folder / f"logits_{slug(args.model)}.jsonl")
    R = len(next(iter(answers.values())))
    ns = [n for n in NS if n <= R] + ([R] if R not in NS else [])

    def complete(p):
        return all((p, k) in trees and all(j in votes.get((p, k), {}) for j in range(CALLS))
                   for k, _ in answers[p] if k is not None)

    mixed = [p for p in sorted(answers) if any(c for _, c in answers[p]) and not all(c for _, c in answers[p])]
    pids = [p for p in mixed if complete(p)]
    started = [p for p in mixed if any((p, k) in trees for k, _ in answers[p] if k is not None)]
    keys = [(p, k) for p in pids for k in sorted({k for k, _ in answers[p] if k is not None})]
    out = {"set": args.set, "model": args.model, "answers_per_problem": R, "N": ns,
           "mixed_pools": len(mixed), "complete_mixed_pools": len(pids), "candidates": len(keys),
           "pools_started_but_incomplete": [p for p in started if p not in set(pids)]}
    if not pids:
        raise SystemExit("no complete mixed pool yet")

    one_values = sorted({votes[k][j] for k in keys for j in range(CALLS)})
    out["distinct_single_call_values"] = len(one_values)
    out["single_call_values"] = one_values
    out["share_of_calls_at_0_or_100"] = r4(np.mean([votes[k][j] in (0.0, 100.0) for k in keys for j in range(CALLS)]))
    out["tree_checks"] = tree_checks(votes, trees, keys)
    out["call_checks"] = call_checks(folder / f"votes_{slug(args.model)}.jsonl", keys)

    base = []
    for p in pids:
        g = answers[p]
        U = np.array([c for _, c in g], float)
        index = {}
        K = np.array([-1 if k is None else index.setdefault(k, len(index)) for k, _ in g])
        base.append(plurality(U, K, K >= 0))
    base = np.array(base)
    out["plurality_whole_pool"] = r4(base[:, 0].mean())
    out["random_distinct_whole_pool"] = r4(base[:, 1].mean())

    got = {name: evaluate(answers, pids, fs, ns) for name, fs in conditions(votes, trees, one_values).items()}
    out["conditions"] = {}
    for name, (C, W, A) in got.items():
        d = describe(C, W, A, ns)
        d["B(max) = D - V, whole pool"] = est(W[:, 0] - W[:, 4])
        d["minus_plurality_whole_pool"] = est(W[:, 0] - base[:, 0])
        out["conditions"][name] = d

    vs_one = ["2 calls", "3 calls", "4 calls", "five calls", "greedy", "E", "E snapped to the one-call grid",
              "E rounded to 10", "E rounded to 1"]
    out["against one call"] = {c: contrast(got, c, "one call", ns) for c in vs_one}
    out["E against five calls"] = contrast(got, "E", "five calls", ns)
    out["snapped E against E"] = contrast(got, "E snapped to the one-call grid", "E", ns)

    # The plan's hypotheses, read off the numbers above.
    W1, W5, WE, WS = got["one call"][1], got["five calls"][1], got["E"][1], got["E snapped to the one-call grid"][1]
    Wg = got["greedy"][1]
    a1 = out["conditions"]["one call"]["auroc"]["mean"]
    if args.set == "pilot":
        out["gate (one-call AUROC >= 0.55)"] = "passed" if a1 >= GATE else "failed: no signal, not used on the main pools"
        out["O7 predicted direction"] = direction(a1) if a1 >= GATE else None
    else:
        pilot = json.loads((ROOT / "results" / f"open_judge_pilot_{slug(args.model)}.json").read_text(encoding="utf-8"))
        out["O7 predicted direction (from the pilot)"] = pilot.get("O7 predicted direction")
    out["tie_share_order (greedy, one, five, E)"] = [r4(Wg[:, 6].mean()), r4(W1[:, 6].mean()),
                                                     r4(W5[:, 6].mean()), r4(WE[:, 6].mean())]

    # Contrasts with the GPT judges on the same pools (descriptive).
    i8 = ns.index(8)
    q = {"five calls": {"dD": W5[:, 0] - W1[:, 0],
                        "I_D": (got["five calls"][0][:, -1] - got["five calls"][0][:, i8])
                        - (got["one call"][0][:, -1] - got["one call"][0][:, i8])},
         "E": {"dD": WE[:, 0] - W1[:, 0],
               "I_D": (got["E"][0][:, -1] - got["E"][0][:, i8]) - (got["one call"][0][:, -1] - got["one call"][0][:, i8])}}
    gpt = other_judges(folder, answers, pids, ns)
    out["against GPT judges, same pools"] = {
        f"Qwen {qc} minus {g} five calls": {"effect on D(max)": est(q[qc]["dD"] - gpt[g]["dD"]),
                                            "effect on I_D": est(q[qc]["I_D"] - gpt[g]["I_D"])}
        for qc in q for g in gpt}
    out["GPT judges on these pools"] = {g: {"D one call": r4(v["D1"].mean()), "D five calls": r4(v["D5"].mean()),
                                            "five minus one, D": est(v["dD"])} for g, v in gpt.items()}

    path = ROOT / "results" / f"open_judge_{args.set}_{slug(args.model)}.json"
    path.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    c = out["conditions"]
    print(f"{args.set}: {len(pids)}/{len(mixed)} mixed pools, {len(keys)} candidates; "
          f"{out['distinct_single_call_values']} single-call values; plurality {out['plurality_whole_pool']}")
    for name in got:
        print(f"  {name:32s} D {c[name]['whole_pool']['accuracy']:.4f}  V {c[name]['whole_pool']['accuracy_ties_over_distinct_answers']:.4f}"
              f"  tie share {c[name]['whole_pool']['share_of_pools_with_a_top_tie']:.3f}  AUROC {c[name]['auroc']['mean']}")
    for k in ("gate (one-call AUROC >= 0.55)", "O7 predicted direction", "O7 predicted direction (from the pilot)"):
        if k in out:
            print(f"  {k}: {out[k]}")
    print("  tree checks:", json.dumps(out["tree_checks"]))
    print("  call checks:", json.dumps(out["call_checks"]))
    print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
