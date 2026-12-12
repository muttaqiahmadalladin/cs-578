"""One table for every saved answer pool and judge: the numbers the paper's story is built from.

    python -m experiments.story

No model calls. It reads every saved pool that a judge has scored and computes the same
quantities for each (pool, judge), on two problem sets: every complete problem, and the mixed
pools (at least one correct and one wrong or unparsed answer).

Scores. Every judge reports an integer from 0 to 100 (Jev's probability times 100 is rounded to
the integer, as in paper/make_votes_figure.py). One call: each of the judge's single calls taken
alone, the result averaged over the calls. k calls: the sum of the k integer scores (the same
ranking and ties as their mean). Unparsed answers get -1 and so are never chosen over a parsed one.

Per (pool, judge, scoring):
  - A(N): exact Best-of-N accuracy, N answers drawn without replacement from the saved pool,
    top-score ties broken uniformly over the drawn answers (experiments.llm_run.finite_pool);
  - the whole pool drawn (N = pool size), exactly: coverage loss (no correct answer), outright
    loss (every top-scored answer is wrong), tie loss (a correct answer is in the top tier and the
    tie-break picks a wrong one);
  - the same pool with top ties broken uniformly over distinct answers instead of drawn answers:
    this removes only the weight that a tie gives to answers sampled often (the "vote");
  - the top tier: how many distinct answers share the top score on the whole pool;
  - within-problem AUROC of correct against wrong answers (ties count one half), on pools that
    hold both;
  - for judges with five calls, the five-call sum rounded back to the nearest score a single call
    of that judge produced (times five);
  - plurality vote and a uniformly chosen distinct answer, on the whole pool, exactly.
Contrasts are paired over problems, with 95% percentile bootstrap intervals (4,000 draws, seed 0).

Stack Exchange is reported separately: its candidates are distinct human answers, each present
once, so a tie cannot act as a vote there.

Writes results/story.json.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from experiments.gpt_jev import load as load_gpt
from experiments.jev_votes import load_pass
from experiments.llm_run import finite_pool
from experiments.revision_checks import boot_ci, load_votes
from experiments.score_priority import load_answers

ROOT = Path(__file__).resolve().parent.parent
NS = [1, 2, 4, 8, 16, 32, 64]
CALLS = 5
MATH_JUDGES = {"GPT Luna": "gpt-6-luna", "GPT Terra": "gpt-6.1-terra",
               "Claude Sonnet": "claude-sonnet-5-5", "Claude Haiku": "claude-haiku-5-5"}
MATH_POOLS = {"main_luna": "GPT Luna", "main_haiku": "Claude Haiku"}   # folder of data/math -> generator


def math_main_judges(folder):
    """name -> votes of every judge whose five calls cover every candidate of the folder's mixed pools.

    A judge whose file is missing or unfinished is left out (and named on the terminal), so the
    problems of the other judges do not change while its calls are still being collected.
    """
    from experiments.math_main import mixed_candidates
    cands = mixed_candidates(pool=folder.name)[0]
    out = {}
    for name, model in MATH_JUDGES.items():
        path = folder / f"votes_{model}.jsonl"
        if not path.exists():
            continue
        v = load_votes(path)
        left = sum(1 for c in cands for j in range(CALLS) if j not in v.get(c, {}))
        if left:
            print(f"{folder.name}: {name} left out, {left} of {CALLS * len(cands)} ratings not saved yet")
        else:
            out[name] = v
    return out


def r4(x):
    return round(float(x), 4)


def est(d):
    d = np.asarray(d, float)
    return {"mean": r4(d.mean()), "ci95": boot_ci(d)}


def jev_single(path):
    out = {}
    for line in path.read_text().splitlines():
        r = json.loads(line)
        for key, s in r["scores"].items():
            out[(r["pid"], key)] = {0: 100 * float(s)}
    return out


def jev_passes():
    passes = [load_pass(v) for v in range(CALLS)]
    return {key: {v: passes[v][key] for v in range(CALLS) if key in passes[v]} for key in passes[0]}


def jev_transfer(task):
    """Jev on the transfer pools: Luna's file first, then the transfer file; an answer keeps its first score."""
    tag = {"mul": "gpt_luna_mul", "trivia": "gpt_luna_trivia"}[task]
    out = {}
    for path in (ROOT / "data" / tag / "jev_scores_single.jsonl", ROOT / "data" / "transfer" / f"jev_scores_{task}.jsonl"):
        for line in path.read_text().splitlines():
            r = json.loads(line)
            for key, s in r["scores"].items():
                out.setdefault((r["pid"], key), {0: 100 * float(s)})
    return out


def gpt_answers(task, tag, responses):
    return load_gpt(argparse.Namespace(task=task, tag=tag, per_stratum=25, responses=responses, digits=[4, 5]))[0]


def math_answers(folder="pilot_luna_answer"):
    saved = json.loads((ROOT / "data" / "math" / folder / "answers.json").read_text())
    return {pid: [(c["key"], float(c["correct"])) for c in a["candidates"] for _ in range(c["count"])]
            + [(None, 0.0)] * a["unparsed"] for pid, a in saved.items()}


# ---------------------------------------------------------------------------------------------
# Whole-pool quantities, exact


def whole_pool(S, U, K):
    """(accuracy, coverage, outright, tie, distinct-tie accuracy, distinct answers in the top tier)."""
    top = S == S.max()
    if not U.any():
        return 0.0, 1.0, 0.0, 0.0, 0.0, len(set(K[top]))
    share = U[top].mean()
    keys = set(K[top])
    good = set(K[top & (U == 1)])
    distinct = len(good) / len(keys)
    return share, 0.0, float(share == 0), (1 - share) if share > 0 else 0.0, distinct, len(keys)


def plurality(U, K, parsed):
    keys = K[parsed]
    if not len(keys):
        return 0.0, 0.0
    vals, counts = np.unique(keys, return_counts=True)
    corr = {k: c for k, c in zip(K[parsed], U[parsed])}
    win = vals[counts == counts.max()]
    return float(np.mean([corr[k] for k in win])), float(np.mean([corr[k] for k in vals]))


def auroc(S, U):
    c, w = S[U == 1], S[U == 0]
    if not len(c) or not len(w):
        return None
    d = c[:, None] - w[None, :]
    return float(((d > 0) + 0.5 * (d == 0)).mean())


def evaluate(answers, pids, score_fns, ns):
    """Per-problem arrays for one scoring rule, averaged over its score functions (single calls)."""
    curves, pool, aur = [], [], []
    for p in pids:
        g = answers[p]
        U = np.array([c for _, c in g], float)
        index = {}
        K = np.array([-1 if k is None else index.setdefault(k, len(index)) for k, _ in g])
        cs, ws, au = [], [], []
        for f in score_fns:
            S = np.array([-1.0 if k is None else f(p, k) for k, _ in g])
            cs.append([finite_pool(S, U, n) for n in ns])
            ws.append(whole_pool(S, U, K))
            pk = K >= 0
            au.append(auroc(S[pk], U[pk]))
        curves.append(np.mean(cs, 0))
        # A one-pass tie probability averages indicators, not top-set sizes.
        pool.append(np.r_[np.mean(ws, 0), np.mean([w[5] > 1 for w in ws])])
        aur.append(None if au[0] is None else float(np.mean(au)))
    return np.array(curves), np.array(pool), aur


def scoring_rules(votes, calls):
    """name -> list of score functions; one call averages over each single call."""
    rnd = lambda x: float(round(x))
    one = [lambda p, k, j=j: rnd(votes[(p, k)][j]) for j in range(calls)]
    rules = {"one call": one}
    if calls == CALLS:
        total = lambda p, k: sum(rnd(votes[(p, k)][j]) for j in range(CALLS))
        grid = np.array(sorted({rnd(v) for d in votes.values() for v in d.values()}))
        snap = lambda p, k: CALLS * float(grid[np.abs(grid - total(p, k) / CALLS).argmin()])
        rules["five calls"] = [total]
        rules["five calls, rounded to the one-call grid"] = [snap]
    return rules


def describe(C, W, A, ns):
    i8 = ns.index(8)
    has_both = [a is not None for a in A]
    return {
        "problems": len(C),
        "A(N)": {str(n): r4(C[:, i].mean()) for i, n in enumerate(ns)},
        "A(max)-A(8)": est(C[:, -1] - C[:, i8]),
        "A(max)-A(1)": est(C[:, -1] - C[:, 0]),
        "whole_pool": {"N": "pool size", "accuracy": r4(W[:, 0].mean()), "coverage_loss": r4(W[:, 1].mean()),
                       "outright_loss": r4(W[:, 2].mean()), "tie_loss": r4(W[:, 3].mean()),
                       "accuracy_ties_over_distinct_answers": r4(W[:, 4].mean()),
                       "distinct_answers_in_top_tier_mean": r4(W[:, 5].mean()),
                       "share_of_pools_with_a_top_tie": r4(W[:, 6].mean())},
        "auroc": {"pools": int(sum(has_both)),
                  "mean": r4(np.mean([a for a in A if a is not None])) if any(has_both) else None},
    }


def study(name, answers, judges, pid_filter=None):
    """judges: name -> (votes, calls). All judges of a pool use the problems every judge completed."""
    first = next(iter(answers.values()))
    R = len(first)
    ns = [n for n in NS if n <= R] + ([R] if R not in NS else [])

    def complete(p, votes, calls):
        return all(all(j in votes.get((p, k), {}) for j in range(calls)) for k, _ in answers[p] if k is not None)

    pids = [p for p in sorted(answers) if all(complete(p, v, c) for v, c in judges.values())]
    if pid_filter:
        pids = [p for p in pids if pid_filter(p)]
    mixed = [p for p in pids if any(c for _, c in answers[p]) and not all(c for _, c in answers[p])]
    out = {"pool": name, "answers_per_problem": R, "N": ns, "problems": len(pids), "mixed_pools": len(mixed),
           "distinct_parsed_answers_per_problem": r4(np.mean([len({k for k, _ in answers[p] if k is not None}) for p in pids])),
           "single_answer_accuracy": r4(np.mean([np.mean([c for _, c in answers[p]]) for p in pids])),
           "sets": {}}
    per_judge = {}
    for set_name, ps in (("all", pids), ("mixed", mixed)):
        row = {p: i for i, p in enumerate(pids)}
        idx = [row[p] for p in ps]
        res = {"problems": len(ps), "judges": {}}
        # baselines, whole pool, exact
        base = []
        for p in ps:
            g = answers[p]
            U = np.array([c for _, c in g], float)
            index = {}
            K = np.array([-1 if k is None else index.setdefault(k, len(index)) for k, _ in g])
            base.append(plurality(U, K, K >= 0))
        base = np.array(base)
        res["plurality_whole_pool"] = r4(base[:, 0].mean())
        res["random_distinct_whole_pool"] = r4(base[:, 1].mean())
        for jname, (votes, calls) in judges.items():
            rules = scoring_rules(votes, calls)
            got = {r: evaluate(answers, ps, fs, ns) for r, fs in rules.items()}
            j = {r: describe(*got[r], ns) for r in got}
            C1, W1, A1 = got["one call"]
            j["one call"]["ties_over_distinct_minus_drawn"] = est(W1[:, 4] - W1[:, 0])
            j["one call"]["minus_plurality_whole_pool"] = est(W1[:, 0] - base[:, 0])
            if "five calls" in got:
                C5, W5, A5 = got["five calls"]
                CR, WR, _ = got["five calls, rounded to the one-call grid"]
                i8 = ns.index(8)
                both = [i for i, (a, b) in enumerate(zip(A1, A5)) if a is not None and b is not None]
                j["five minus one"] = {
                    "A(max)": est(C5[:, -1] - C1[:, -1]),
                    "A(8)": est(C5[:, i8] - C1[:, i8]),
                    "A(max)-A(8)": est((C5[:, -1] - C5[:, i8]) - (C1[:, -1] - C1[:, i8])),
                    "outright_loss_whole_pool": est(W5[:, 2] - W1[:, 2]),
                    "tie_loss_whole_pool": est(W5[:, 3] - W1[:, 3]),
                    "auroc": est([A5[i] - A1[i] for i in both]),
                }
                j["five calls"]["minus_plurality_whole_pool"] = est(W5[:, 0] - base[:, 0])
                j["rounded minus unrounded five calls, whole pool"] = est(WR[:, 0] - W5[:, 0])
                j["ties_over_distinct_one_call_minus_five_calls, whole pool"] = est(W1[:, 4] - W5[:, 0])
                per_judge.setdefault(set_name, {})[jname] = ((C5[:, -1] - C5[:, i8]) - (C1[:, -1] - C1[:, i8]),
                                                             C5[:, -1] - C1[:, -1])
            res["judges"][jname] = j
        # paired contrasts between judges of the same pool, on the same problems
        pj = per_judge.get(set_name, {})
        names = list(pj)
        res["judge_contrasts"] = {
            f"{a} minus {b}": {"effect of five calls on A(max)-A(8)": est(pj[a][0] - pj[b][0]),
                               "effect of five calls on A(max)": est(pj[a][1] - pj[b][1])}
            for i, a in enumerate(names) for b in names[i + 1:]}
        out["sets"][set_name] = res
    return out


def math_repeatability(answers, batch1, batch2, pids):
    """GPT Luna's two independent batches of five calls on the same MATH pools: is an outright loss repeatable?"""
    def whole(v, p):
        g = answers[p]
        S = np.array([-1.0 if k is None else sum(round(v[(p, k)][j]) for j in range(CALLS)) for k, _ in g])
        U = np.array([c for _, c in g], float)
        share = U[S == S.max()].mean()
        return share, share == 0
    a1, o1 = map(np.array, zip(*[whole(batch1, p) for p in pids]))
    a2, o2 = map(np.array, zip(*[whole(batch2, p) for p in pids]))
    keys = [(p, k) for p in pids for k in {k for k, _ in answers[p] if k is not None}]
    m1 = np.array([np.mean([batch1[x][j] for j in range(CALLS)]) for x in keys])
    m2 = np.array([np.mean([batch2[x][j] for j in range(CALLS)]) for x in keys])
    return {"pools": len(pids), "candidates": len(keys),
            "five_call_accuracy_whole_pool": {"batch 1": r4(a1.mean()), "batch 2": r4(a2.mean())},
            "lost_outright": {"batch 1": r4(o1.mean()), "batch 2": r4(o2.mean()),
                              "batch 2 given batch 1": r4(o2[o1].mean()), "pools lost outright in batch 1": int(o1.sum())},
            "five_call_mean_scores": {"pearson_r": r4(np.corrcoef(m1, m2)[0, 1]),
                                      "mean_absolute_difference": r4(np.abs(m1 - m2).mean())}}


def stack_exchange():
    """Jev choosing the accepted answer among human answers: each candidate present once."""
    out = {}
    for label, suffix in (("first set (200 questions)", ""), ("second set (99 questions)", "_large16")):
        Q = [json.loads(l) for l in (ROOT / "data" / "mse" / f"mse_answers{suffix}.jsonl").read_text().split("\n") if l]
        res = {}
        for cond in ("nodate", "date"):
            path = ROOT / "data" / "mse" / f"jev_scores_{cond}{suffix}.jsonl"
            if not path.exists():
                continue
            sc = {(r["qid"], r["aid"]): float(round(100 * float(r["score"]))) for r in map(json.loads, path.read_text().splitlines())}
            rows = []
            for q in Q:
                if not all((q["qid"], a["aid"]) in sc for a in q["answers"]):
                    continue
                S = np.array([sc[(q["qid"], a["aid"])] for a in q["answers"]])
                U = np.array([float(a["accepted"]) for a in q["answers"]])
                top = S == S.max()
                rows.append([finite_pool(S, U, 1), finite_pool(S, U, 8), U[top].mean(), top.sum(), auroc(S, U) or 0.5])
            rows = np.array(rows)
            res[cond] = {"questions": len(rows), "A(1)": r4(rows[:, 0].mean()), "A(8)": r4(rows[:, 1].mean()),
                         "A(whole pool)": r4(rows[:, 2].mean()), "A(whole pool)-A(1)": est(rows[:, 2] - rows[:, 0]),
                         "top_tier_size_mean": r4(rows[:, 3].mean()),
                         "share_with_a_top_tie": r4((rows[:, 3] > 1).mean()), "auroc": r4(rows[:, 4].mean())}
        out[label] = res
    return out


def main():
    out = {"note": "See the module docstring. No model calls."}
    luna_v = lambda tag: load_votes(ROOT / "data" / tag / "votes_gpt-6-luna.jsonl")

    gem_answers = load_answers()
    full = ROOT / "data" / "full_mul"
    out["Multiplication, Gemini's answers"] = study("Multiplication, Gemini's answers", gem_answers, {
        "Gemini": (load_votes(full / "verifications_votes.jsonl"), CALLS),
        "GPT Luna": (load_votes(full / "votes_gpt-6-luna.jsonl"), CALLS),
        "Jev": (jev_passes(), CALLS)})

    for task, tag, R in (("mul", "gpt_luna_mul", 128), ("trivia", "gpt_luna_trivia", 64)):
        a = gpt_answers(task, tag, R)
        out[f"{'Multiplication' if task == 'mul' else 'Trivia'}, GPT Luna's answers"] = study(
            tag, a, {"GPT Luna": (luna_v(tag), CALLS), "Jev": (jev_single(ROOT / "data" / tag / "jev_scores_single.jsonl"), 1)})

    for task in ("mul", "trivia"):
        jev = jev_transfer(task)
        for gen, tag in (("GPT Terra", f"gpt_terra_{task}"), ("GPT Sol", f"gpt_sol_low_{task}")):
            a = gpt_answers(task, tag, 64)
            out[f"{'Multiplication' if task == 'mul' else 'Trivia'}, {gen}'s answers"] = study(tag, a, {"Jev": (jev, 1)})

    pilot = ROOT / "data" / "math" / "pilot_luna_answer"
    out["MATH pilot, GPT Luna's answers"] = study("MATH pilot (60 MATH-500 problems)", math_answers(), {
        "GPT Luna": (load_votes(pilot / "votes_gpt-6-luna.jsonl"), CALLS),
        "GPT Terra": (load_votes(pilot / "votes_gpt-6.1-terra.jsonl"), CALLS)})

    for folder_name, gen in MATH_POOLS.items():
        folder = ROOT / "data" / "math" / folder_name
        if not (folder / "answers.json").exists():
            continue
        votes = math_main_judges(folder)
        if not votes:
            continue
        answers = math_answers(folder_name)
        n_mixed = sum(any(c for _, c in g) and not all(c for _, c in g) for g in answers.values())
        # Only mixed pools were scored, so only they are complete; "all" and "mixed" coincide.
        out[f"MATH main, {gen}'s answers"] = study(f"MATH main ({n_mixed} mixed pools, levels 3 to 5)", answers,
                                                   {n: (v, CALLS) for n, v in votes.items()})
        b2 = folder / "votes_gpt-6-luna_batch2.jsonl"
        if b2.exists() and "GPT Luna" in votes:
            from experiments.math_main import mixed_candidates
            first100 = sorted({p for p, _ in mixed_candidates(100, folder_name)[0]})
            out["MATH main, GPT Luna repeatability (second batch of five calls)"] = math_repeatability(
                answers, votes["GPT Luna"], load_votes(b2), first100)

    out["Stack Exchange, human answers, Jev"] = stack_exchange()

    path = ROOT / "results" / "story.json"
    path.write_text(json.dumps(out, indent=1) + "\n")
    for pool, res in out.items():
        if "sets" not in res:
            continue
        for set_name in ("all", "mixed"):
            s = res["sets"][set_name]
            print(f"\n{pool} [{set_name}, {s['problems']} problems] plurality {s['plurality_whole_pool']} "
                  f"random-distinct {s['random_distinct_whole_pool']}")
            for jname, j in s["judges"].items():
                for rule in ("one call", "five calls"):
                    if rule in j:
                        w = j[rule]["whole_pool"]
                        print(f"  {jname:9s} {rule:10s} A {j[rule]['A(N)']}  whole: acc {w['accuracy']} out {w['outright_loss']} "
                              f"tie {w['tie_loss']} distinct-ties {w['accuracy_ties_over_distinct_answers']} "
                              f"top-tie share {w['share_of_pools_with_a_top_tie']}  AUROC {j[rule]['auroc']['mean']}")
                if "five minus one" in j:
                    print(f"  {jname:9s} five-one: " + json.dumps(j["five minus one"]))
                print(f"  {jname:9s} distinct-minus-drawn (one call): {j['one call']['ties_over_distinct_minus_drawn']}"
                      f"  A(max)-A(1) one call: {j['one call']['A(max)-A(1)']}")
            for c, v in s["judge_contrasts"].items():
                print(f"  {c}: {json.dumps(v)}")
    print(json.dumps(out["Stack Exchange, human answers, Jev"], indent=1))
    print(f"\nWrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
