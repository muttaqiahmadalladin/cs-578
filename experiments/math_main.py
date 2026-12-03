"""Main run of Part 2 of CONFERENCE_PLAN.md: frozen MATH pools.

    python -m experiments.math_main select       # laptop (needs the CS 577 HW2 grader): freeze the problems
    python -m experiments.math_main generate     # anywhere with Codex: 64 answers per problem

Source: the full MATH test set (5,000 problems; EleutherAI/hendrycks_math on Hugging Face,
fetched 3 December 2026 into data/math/source/math_test_full.jsonl).

`select` keeps levels 3 to 5, drops every MATH-500 problem (the pilot and an earlier probe used
some of them), takes the gold answer as the last \\boxed{} of the reference solution, drops
problems whose gold answer the grader cannot parse or does not accept as equal to itself, and
draws N_PROBLEMS stratified by level and subject (seed 578). The list is written to
data/math/main_problems.json and is never changed afterwards.

`generate` asks GPT Luna (effort none) for the boxed answer only, the prompt the pilot chose.
No verifier is called in this file. Verifier calls come only after data/math/PREREGISTRATION.md
is committed.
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
    import subprocess
    from llm.tasks import HW2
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
    run = subprocess.run([str(HW2 / ".venv/bin/python"), str(ROOT / "llm/grade_math500.py"), str(HW2 / "code")],
                         input=payload, capture_output=True, text=True, check=True)
    ok = [g["correct"] for g in json.loads(run.stdout[run.stdout.index("[{"):])]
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


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("select")
    g = sub.add_parser("generate")
    g.add_argument("--model", default="gpt-6-luna")
    g.add_argument("--effort", default="none")
    g.add_argument("--workers", type=int, default=32)
    g.add_argument("--reverse", action="store_true", help="work through the job list from the end")
    g.add_argument("--file", help="output file name inside data/math/main_luna (default generations.jsonl)")
    args = ap.parse_args()
    {"select": select, "generate": generate}[args.cmd](args)
