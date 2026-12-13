"""Experiment 5: a preregistered replication on fresh MATH problems with a generator from another family.

Commit experiments/kaxis/PREREGISTRATION.md (filled in) before step 2, so the predictions are
fixed before any new answer exists.

    python -m experiments.kaxis.replicate power                       # pools needed for the planned effect
    python -m experiments.kaxis.replicate select --n 1500             # 1. fresh problems -> data/math/replication/problems.json
    python -m experiments.kaxis.replicate generate --tag <tag> --backend openai --base-url ... \
        --api-key-env ... --model <generator> --dry-run                # 2. 64 answers per problem (drop --dry-run to run)
    python -m experiments.kaxis.replicate analyse --tag <tag>         # 3. grade and merge (needs the .grader env, see README)
    python -m experiments.kaxis.judge --pools replication:<tag> --name <judge> ...   # 4. judges, 5 calls each
    python -m experiments.kaxis.selector_suite --cells replication    # 5. the preregistered analysis
    python -m experiments.kaxis.forecast --cells replication
    python -m experiments.kaxis.tie_dial --cells replication

Fresh problems: the MATH test set, levels 3 to 5, minus the 900 main-run problems and minus every
problem in data/cs577_hw2/math500_test.jsonl (the pilot and the earlier feasibility probe), gold
answer = last \\boxed{} of the reference solution, kept only if the grader accepts the gold answer
as equal to itself; stratified by level and subject with largest remainders (seed 579). The
prompt is the main run's (boxed answer only). Generation uses the server's default temperature
unless --temperature is given; record what you used in the preregistration.
"""
from __future__ import annotations

import argparse
import collections
import json
from statistics import NormalDist

import numpy as np

from experiments.kaxis import backends
from experiments.kaxis.data import MATH, ROOT

REP = MATH / "replication"
SEED = 579


def power(args):
    """Mixed pools for 80% power, paired, two-sided, Holm over m tests (the first test at alpha / m)."""
    z = NormalDist().inv_cdf
    print(f"paired SD per problem {args.sd:.2f}, alpha {args.alpha}, power {args.power}, Holm over {args.tests} tests")
    for d in args.effects:
        n = ((z(1 - args.alpha / (2 * args.tests)) + z(args.power)) * args.sd / d) ** 2
        print(f"  effect {100 * d:.1f} points: {int(np.ceil(n))} mixed pools")
    print("The MATH main run had 417 mixed pools out of 900 problems (46%); scale the problem count by your generator's mixed share.")


def select(args):
    from experiments.math_main import last_boxed
    from llm.tasks import run_grader
    rows = [json.loads(l) for l in (MATH / "source" / "math_test_full.jsonl").read_text().splitlines()]
    used = {p["problem"].strip() for p in json.loads((MATH / "main_problems.json").read_text())["problems"]}
    used |= {json.loads(l)["problem"].strip() for l in (ROOT / "data" / "cs577_hw2" / "math500_test.jsonl").read_text().splitlines()}
    drop, cands = collections.Counter(), []
    for r in rows:
        level = int(r["level"].split()[-1]) if r["level"].split()[-1].isdigit() else 0
        gold = last_boxed(r["solution"])
        if level < 3:
            drop["level 1 or 2 (or no level)"] += 1
        elif r["problem"].strip() in used:
            drop["used in the main run, the pilot or the probe"] += 1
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
    n = min(args.n, len(cands))
    rng = np.random.default_rng(SEED)
    strata = collections.defaultdict(list)
    for c in cands:
        strata[(c["level"], c["subject"])].append(c)
    quota = {k: len(v) * n / len(cands) for k, v in strata.items()}
    take = {k: int(q) for k, q in quota.items()}
    for k in sorted(quota, key=lambda k: (take[k] - quota[k], k))[: n - sum(take.values())]:
        take[k] += 1
    chosen = []
    for k in sorted(strata):
        pool = sorted(strata[k], key=lambda c: c["pid"])
        chosen += [pool[i] for i in sorted(rng.permutation(len(pool))[: take[k]])]
    REP.mkdir(parents=True, exist_ok=True)
    out = {"source": "data/math/source/math_test_full.jsonl", "seed": SEED, "eligible": len(cands),
           "dropped": dict(drop), "problems": chosen}
    (REP / "problems.json").write_text(json.dumps(out, indent=1))
    print(f"eligible {len(cands)}, dropped {dict(drop)}, chosen {len(chosen)} -> {REP / 'problems.json'}")


def generate(args):
    from experiments.math_main import PROMPT, RESPONSES
    probs = json.loads((REP / "problems.json").read_text())["problems"]
    if args.limit:
        probs = probs[: args.limit]
    jobs = [{"id": f"{p['pid']}_r{k}", "pid": p["pid"], "prompt": PROMPT + p["problem"]}
            for k in range(RESPONSES) for p in probs]
    out = REP / args.tag / "generations.jsonl"
    print(f"{len(probs)} problems x {RESPONSES} answers = {len(jobs)} calls to {args.backend}:{args.model} -> {out}")
    if args.dry_run:
        print("--- first prompt ---\n" + jobs[0]["prompt"])
        return
    (REP / args.tag).mkdir(parents=True, exist_ok=True)
    meta = REP / args.tag / "generator.json"
    if not meta.exists():
        meta.write_text(json.dumps({"backend": args.backend, "model": args.model, "temperature": args.temperature,
                                    "max_tokens": args.max_tokens, "prompt": PROMPT}, indent=1))
    backends.run_jobs(jobs, out, args)


def analyse(args):
    """Grade every answer, merge spellings of the same value, write answers.json (as math_main analyse)."""
    from concurrent.futures import ThreadPoolExecutor
    from llm.tasks import Math500, run_grader
    probs = {p["pid"]: p for p in json.loads((REP / "problems.json").read_text())["problems"]}
    folder = REP / args.tag
    ok = {}
    for line in (folder / "generations.jsonl").read_text().splitlines():
        r = json.loads(line)
        if "error" not in r:
            ok[r["id"]] = r
    by_pid = collections.Counter(r["pid"] for r in ok.values())
    complete = {p for p, c in by_pid.items() if c == 64}
    rows = sorted((r for r in ok.values() if r["pid"] in complete), key=lambda r: r["id"])
    graded = Math500().grade([(probs[r["pid"]], r["response"]) for r in rows])
    right, wrong, unparsed = (collections.defaultdict(collections.Counter) for _ in range(3))
    for r, (key, good) in zip(rows, graded):
        (unparsed if key is None else right if good else wrong)[r["pid"]][str(key)] += 1
    pids = sorted(complete)
    groups = [[k for k, _ in wrong[p].most_common()] for p in pids]
    chunks = [groups[i::8] for i in range(8)]
    with ThreadPoolExecutor(8) as ex:
        outs = list(ex.map(lambda c: run_grader("merge_math500.py", json.dumps(c)) if c else "", chunks))
    parts = [json.loads(o[o.rindex("[["):]) if c else [] for o, c in zip(outs, chunks)]
    clusters = [parts[i % 8][i // 8] for i in range(len(groups))]
    answers, mixed = {}, 0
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
        c = sum(right[pid].values())
        mixed += 0 < c < 64
    (folder / "answers.json").write_text(json.dumps(answers, indent=1))
    acc = np.mean([sum(right[p].values()) / 64 for p in pids]) if pids else float("nan")
    print(f"{len(pids)} complete problems (of {len(probs)}), accuracy {acc:.3f}, {mixed} mixed pools, "
          f"{sum(len(a['candidates']) for p, a in answers.items())} candidates -> {folder / 'answers.json'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("power")
    p.add_argument("--sd", type=float, default=0.29, help="paired SD per problem of the five-minus-one difference")
    p.add_argument("--effects", type=float, nargs="+", default=[0.03, 0.035, 0.04])
    p.add_argument("--alpha", type=float, default=0.05)
    p.add_argument("--power", type=float, default=0.8)
    p.add_argument("--tests", type=int, default=4, help="size of the Holm family (default: the four judges)")
    s = sub.add_parser("select")
    s.add_argument("--n", type=int, default=1500)
    g = sub.add_parser("generate")
    g.add_argument("--tag", required=True, help="folder name, e.g. the generator's short name")
    g.add_argument("--limit", type=int, help="first N problems only (pilot)")
    g.add_argument("--dry-run", action="store_true")
    backends.add_backend_args(g, default_backend="openai")
    a = sub.add_parser("analyse")
    a.add_argument("--tag", required=True)
    args = ap.parse_args()
    {"power": power, "select": select, "generate": generate, "analyse": analyse}[args.cmd](args)


if __name__ == "__main__":
    main()
