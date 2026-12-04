"""Main run of Part 2 of CONFERENCE_PLAN.md: the MATH answer pools (Step B).

    python -m experiments.math_main select       # choose the 900 problems
    python -m experiments.math_main generate     # anywhere with Codex: 64 answers per problem
    python -m experiments.math_main analyse      # grade, merge spellings, describe the pools

Source: the full MATH test set (5,000 problems; EleutherAI/hendrycks_math on Hugging Face,
fetched 3 December 2026 into data/math/source/math_test_full.jsonl).

`select` keeps levels 3 to 5, drops every MATH-500 problem (the pilot and an earlier probe used
some of them), takes the gold answer as the last \\boxed{} of the reference solution, drops
problems whose gold answer the grader cannot parse or does not accept as equal to itself, and
draws N_PROBLEMS stratified by level and subject (seed 578). The list is written to
data/math/main_problems.json.

`generate` asks GPT Luna (effort none) for the boxed answer only, the prompt the pilot chose.
`analyse` grades every answer with llm/math500_grader.py, merges spellings of the same value exactly as `math_pilot merge` does, writes
the candidates to data/math/main_luna/answers.json and describes the pools in
results/math_main_pools.json: accuracy, mixed pools (at least one correct and one wrong answer
among the 64), distinct answers, by level and subject. A reply with no \\boxed{} is unparsed.
It computes no selector (no plurality vote, no verifier).

No verifier is called in this file. The analysis plan for the verifier scores is
data/math/ANALYSIS_PLAN.md.
"""
import argparse
import collections
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "math"
N_PROBLEMS, RESPONSES, SEED = 900, 64, 578
PROMPT = ("Solve this problem. Do not use any tools or code, and do not show your "
          "working. Reply with only the final answer in the form \\boxed{answer}.\n\n")


def last_boxed(text):
    i = text.rfind("\\boxed")
    if i < 0:
        return None
    j = text.find("{", i)
    if j < 0:
        return None
    depth = 0
    for k in range(j, len(text)):
        depth += (text[k] == "{") - (text[k] == "}")
        if depth == 0:
            return text[j + 1:k]
    return None


def select(args):
    from llm.tasks import run_grader
    rows = [json.loads(l) for l in (DATA / "source" / "math_test_full.jsonl").read_text().splitlines()]
    m500 = {json.loads(l)["problem"].strip() for l in (DATA / "source" / "math_test.jsonl").read_text().splitlines()}
    drop = collections.Counter()
    cands = []
    for r in rows:
        level = int(r["level"].split()[-1]) if r["level"].split()[-1].isdigit() else 0
        gold = last_boxed(r["solution"])
        if level < 3:
            drop["level 1 or 2 (or no level)"] += 1
        elif r["problem"].strip() in m500:
            drop["in MATH-500"] += 1
        elif gold is None:
            drop["no boxed answer in the solution"] += 1
        else:
            cands.append({"pid": f"math_{r['config']}_{r['row_idx']}", "level": level, "subject": r["type"],
                          "stratum": f"level {level}", "problem": r["problem"], "gold": gold})
    payload = json.dumps([{"gold": c["gold"], "completion": "\\boxed{" + c["gold"] + "}"} for c in cands])
    stdout = run_grader("grade_math500.py", payload)
    ok = [g["correct"] for g in json.loads(stdout[stdout.index("[{"):])]
    drop["gold answer not accepted by the grader"] = ok.count(False)
    cands = [c for c, o in zip(cands, ok) if o]
    rng = np.random.default_rng(SEED)
    strata = collections.defaultdict(list)
    for c in cands:
        strata[(c["level"], c["subject"])].append(c)
    quota = {k: len(v) * N_PROBLEMS / len(cands) for k, v in strata.items()}
    take = {k: int(q) for k, q in quota.items()}
    for k in sorted(quota, key=lambda k: (take[k] - quota[k], k))[: N_PROBLEMS - sum(take.values())]:
        take[k] += 1                                     # largest remainders
    chosen = []
    for k in sorted(strata):
        pool = sorted(strata[k], key=lambda c: c["pid"])
        chosen += [pool[i] for i in sorted(rng.permutation(len(pool))[: take[k]])]
    out = {"source": "EleutherAI/hendrycks_math, test split, fetched 3 December 2026", "seed": SEED,
           "eligible": len(cands), "dropped": dict(drop), "problems": chosen}
    (DATA / "main_problems.json").write_text(json.dumps(out, indent=1))
    print(f"eligible {len(cands)}, dropped {dict(drop)}, chosen {len(chosen)}")
    print(sorted(collections.Counter(c["level"] for c in chosen).items()),
          sorted(collections.Counter(c["subject"] for c in chosen).items()))


def problems():
    return json.loads((DATA / "main_problems.json").read_text())["problems"]


def generate(args):
    from llm.codex import run_jobs
    probs = problems()
    jobs = [{"id": f"{p['pid']}_r{k}", "pid": p["pid"], "prompt": PROMPT + p["problem"]}
            for k in range(RESPONSES) for p in probs]
    if args.reverse:
        jobs.reverse()
    out = DATA / "main_luna" / (args.file or "generations.jsonl")
    print(f"{len(jobs)} calls to {args.model} (effort {args.effort}), {args.workers} workers", flush=True)
    res = run_jobs(jobs, args.model, out, workers=args.workers, effort=args.effort)
    print(f"saved {len(res)} answers to {out}", flush=True)


def analyse(args):
    from llm.tasks import Math500, run_grader
    probs = {p["pid"]: p for p in problems()}
    ok = {}
    for line in (DATA / "main_luna" / "generations.jsonl").read_text().splitlines():
        r = json.loads(line)
        if "error" not in r:
            ok[r["id"]] = r                                # one successful row per id
    rows = sorted(ok.values(), key=lambda r: r["id"])
    graded = Math500().grade([(probs[r["pid"]], r["response"]) for r in rows])
    right, wrong, unparsed = (collections.defaultdict(collections.Counter) for _ in range(3))
    for r, (key, good) in zip(rows, graded):
        (unparsed if key is None else right if good else wrong)[r["pid"]][str(key)] += 1
    pids = [p["pid"] for p in problems()]
    groups = [[k for k, _ in wrong[p].most_common()] for p in pids]
    from concurrent.futures import ThreadPoolExecutor
    chunks = [groups[i::8] for i in range(8)]              # problems merge independently: run 8 at once
    with ThreadPoolExecutor(8) as ex:
        outs = list(ex.map(lambda c: run_grader("merge_math500.py", json.dumps(c)), chunks))
    parts = [json.loads(o[o.rindex("[["):]) if c else [] for o, c in zip(outs, chunks)]
    clusters = [parts[i % 8][i // 8] for i in range(len(groups))]
    answers, pools = {}, []
    for pid, strings, idx in zip(pids, groups, clusters):
        cands = []
        if right[pid]:
            cands.append({"key": right[pid].most_common(1)[0][0], "correct": True,
                          "count": sum(right[pid].values()), "spellings": dict(right[pid])})
        for c in sorted(set(idx)):
            members = [s for s, i in zip(strings, idx) if i == c]
            cands.append({"key": members[0], "correct": False, "count": sum(wrong[pid][m] for m in members),
                          "spellings": {m: wrong[pid][m] for m in members}})
        p = probs[pid]
        answers[pid] = {"level": p["level"], "subject": p["subject"], "unparsed": sum(unparsed[pid].values()),
                        "candidates": cands}
        n = sum(c["count"] for c in cands) + answers[pid]["unparsed"]
        c = sum(right[pid].values())
        pools.append({"level": p["level"], "subject": p["subject"], "answers": n, "accuracy": c / n,
                      "mixed": 0 < c < n, "all_correct": c == n, "all_wrong": c == 0,
                      "spellings": len(right[pid]) + len(wrong[pid]), "candidates": len(cands),
                      "unparsed": answers[pid]["unparsed"]})
    (DATA / "main_luna" / "answers.json").write_text(json.dumps(answers, indent=1))

    def summ(v):
        m = lambda k: round(float(np.mean([x[k] for x in v])), 4)
        return {"problems": len(v), "mixed_pools": sum(x["mixed"] for x in v), "mixed_share": m("mixed"),
                "accuracy": m("accuracy"), "all_correct_share": m("all_correct"), "all_wrong_share": m("all_wrong"),
                "spellings": m("spellings"), "candidates": m("candidates"),
                "unparsed_answers": sum(x["unparsed"] for x in v)}
    out = {"answers": len(rows), "smallest_pool": min(x["answers"] for x in pools),
           "target_mixed_pools": 330, "all": summ(pools),
           "by_level": {f"level {lv}": summ([x for x in pools if x["level"] == lv]) for lv in (3, 4, 5)},
           "by_subject": {s: summ([x for x in pools if x["subject"] == s])
                          for s in sorted({x["subject"] for x in pools})},
           "mixed_pools_candidates_histogram": dict(sorted(collections.Counter(
               x["candidates"] for x in pools if x["mixed"]).items()))}
    (ROOT / "results" / "math_main_pools.json").write_text(json.dumps(out, indent=1))
    print(f"{out['answers']} answers, smallest pool {out['smallest_pool']}")
    for k, v in [("all", out["all"]), *out["by_level"].items(), *out["by_subject"].items()]:
        print(f"  {k:24s} {json.dumps(v)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("select")
    sub.add_parser("analyse")
    g = sub.add_parser("generate")
    g.add_argument("--model", default="gpt-6-luna")
    g.add_argument("--effort", default="none")
    g.add_argument("--workers", type=int, default=32)
    g.add_argument("--reverse", action="store_true", help="work through the job list from the end")
    g.add_argument("--file", help="output file name inside data/math/main_luna (default generations.jsonl)")
    args = ap.parse_args()
    {"select": select, "generate": generate, "analyse": analyse}[args.cmd](args)
