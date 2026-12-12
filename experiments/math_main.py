"""Main run of Part 2 of CONFERENCE_PLAN.md: the MATH answer pools (Step B).

    python -m experiments.math_main select       # choose the 900 problems
    python -m experiments.math_main generate     # anywhere with Codex: 64 answers per problem
    python -m experiments.math_main analyse      # grade, merge spellings, describe the pools
    python -m experiments.math_main votes --model gpt-6-luna     # judge calls on the mixed pools

`generate`, `analyse` and `votes` take `--pool` (default main_luna), the folder of data/math that
holds one generator's answers; `--pool main_haiku` is the same 900 problems answered by another
generator. A model id starting with `claude-` is called through llm/claude.py, any other through
llm/codex.py. With a Claude judge, a rating with no integer in it is asked again up to three times.
`analyse` writes results/math_main_pools.json for main_luna and results/math_main_pools_<pool>.json
for any other pool.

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

`votes` asks a judge (the pilot's prompt, Math500.verify_prompt: problem, proposed answer, an
integer from 0 to 100) to score every candidate of every mixed pool, five independent calls per
candidate, collected in rounds: call 0 for every candidate, then call 1, and so on; within a round
pools go in increasing SHA-1 of the problem id. Stopping early therefore leaves whole rounds and a
fixed set of pools. Calls are appended to data/math/main_luna/votes_<model>.jsonl and a rerun
resumes. `--batch 2 --pools 100` is the repeatability batch: five more calls on the 100 mixed pools
with the smallest SHA-1, in votes_<model>_batch2.jsonl. The analysis is data/math/ANALYSIS_PLAN.md.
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
    from llm.claude import runner
    run_jobs = runner(args.model)
    probs = problems()
    jobs = [{"id": f"{p['pid']}_r{k}", "pid": p["pid"], "prompt": PROMPT + p["problem"]}
            for k in range(RESPONSES) for p in probs]
    if args.reverse:
        jobs.reverse()
    out = DATA / args.pool / (args.file or "generations.jsonl")
    print(f"{len(jobs)} calls to {args.model} (effort {args.effort}), {args.workers} workers", flush=True)
    res = run_jobs(jobs, args.model, out, workers=args.workers, effort=args.effort)
    print(f"saved {len(res)} answers to {out}", flush=True)


def mixed_candidates(pools=None, pool="main_luna"):
    """(pid, candidate key) for every candidate of the mixed pools, pools in increasing SHA-1 of the id."""
    import hashlib
    saved = json.loads((DATA / pool / "answers.json").read_text())
    mixed = [p for p, a in saved.items()
             if any(c["correct"] for c in a["candidates"])
             and (any(not c["correct"] for c in a["candidates"]) or a["unparsed"] > 0)]
    mixed.sort(key=lambda p: hashlib.sha1(p.encode()).hexdigest())
    if pools:
        mixed = mixed[:pools]
    return [(p, c["key"]) for p in mixed for c in saved[p]["candidates"]], len(mixed)


def votes(args):
    import hashlib
    from llm.claude import runner
    from llm.tasks import Math500, parse_int
    run_jobs = runner(args.model)
    task, by_pid = Math500(), {p["pid"]: p for p in problems()}
    cands, n_pools = mixed_candidates(args.pools, args.pool)
    jobs = [{"id": f"{pid}_v{hashlib.sha1(key.encode()).hexdigest()[:12]}_k{k}", "pid": pid, "key": key,
             "prompt": task.verify_prompt(by_pid[pid], key)}
            for k in range(args.calls) for pid, key in cands]
    name = args.file or f"votes_{args.model}" + ("" if args.batch == 1 else f"_batch{args.batch}") + ".jsonl"
    out = DATA / args.pool / name
    print(f"{n_pools} mixed pools, {len(cands)} candidates, {len(jobs)} calls to {args.model} "
          f"(effort {args.effort}), {args.workers} workers -> {out.relative_to(ROOT)}", flush=True)
    if args.dry_run:
        print(jobs[0]["prompt"])
        return
    if args.check:   # exit status 0 when every call has a saved reply
        done = set()
        if out.exists():
            for line in out.read_text().splitlines():
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if "error" not in r:
                    done.add(r["id"])
        left = len({j["id"] for j in jobs} - done)
        print(f"{len(jobs) - left} of {len(jobs)} calls saved", flush=True)
        raise SystemExit(0 if left == 0 else 1)
    res = run_jobs(jobs, args.model, out, workers=args.workers, effort=args.effort,
                   valid=lambda reply: parse_int(reply) is not None)
    print(f"saved {len(res)} calls to {out}", flush=True)


def analyse(args):
    from llm.tasks import Math500, run_grader
    probs = {p["pid"]: p for p in problems()}
    ok = {}
    for line in (DATA / args.pool / "generations.jsonl").read_text().splitlines():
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
    (DATA / args.pool / "answers.json").write_text(json.dumps(answers, indent=1))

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
    name = "math_main_pools.json" if args.pool == "main_luna" else f"math_main_pools_{args.pool}.json"
    (ROOT / "results" / name).write_text(json.dumps(out, indent=1))
    print(f"{out['answers']} answers, smallest pool {out['smallest_pool']}")
    for k, v in [("all", out["all"]), *out["by_level"].items(), *out["by_subject"].items()]:
        print(f"  {k:24s} {json.dumps(v)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("select")
    a = sub.add_parser("analyse")
    g = sub.add_parser("generate")
    g.add_argument("--model", default="gpt-6-luna")
    g.add_argument("--effort", default="none")
    g.add_argument("--workers", type=int, default=32)
    g.add_argument("--reverse", action="store_true", help="work through the job list from the end")
    g.add_argument("--file", help="output file name inside the pool folder (default generations.jsonl)")
    v = sub.add_parser("votes")
    v.add_argument("--model", required=True,
                   choices=["gpt-6-luna", "gpt-6.1-terra", "claude-sonnet-5-5", "claude-haiku-5-5"])
    v.add_argument("--effort", default="none")
    v.add_argument("--workers", type=int, default=16)
    v.add_argument("--calls", type=int, default=5)
    v.add_argument("--batch", type=int, default=1)
    v.add_argument("--pools", type=int, help="only the first N mixed pools by SHA-1 (repeatability batch)")
    v.add_argument("--dry-run", action="store_true")
    v.add_argument("--file", help="output file name inside the pool folder (for a test run; default votes_<model>.jsonl)")
    v.add_argument("--check", action="store_true", help="report progress; exit 0 when complete")
    for s in (a, g, v):
        s.add_argument("--pool", default="main_luna", help="folder of data/math with one generator's answers")
    args = ap.parse_args()
    {"select": select, "generate": generate, "analyse": analyse, "votes": votes}[args.cmd](args)
