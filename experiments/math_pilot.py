"""Pilot for Part 2 of CONFERENCE_PLAN.md: which generator and prompt give informative MATH pools?

    python -m experiments.math_pilot generate --model gpt-6-luna --mode answer
    python -m experiments.math_pilot generate --model gpt-6.1-terra --mode work
    python -m experiments.math_pilot analyse          # needs the CS 577 HW2 grader; run on the laptop
    python -m experiments.math_pilot merge            # laptop too: merge spellings, write answers.json
    python -m experiments.math_pilot votes            # verifier calls on the pilot pools (allowed
                                                      # before pre-registration: pilot problems only)

The 60 pilot problems (12 per MATH level, seed 578, from the 200 MATH-500 problems in
data/cs577_hw2) are listed in data/math/pilot_pids.json and are excluded from every
confirmatory number of Part 2. `generate`, `analyse` and `merge` call no verifier.

Two prompts, 64 answers per problem each:
  answer: reply with the boxed answer only, no working (the paper's setting);
  work:   show the working, then the boxed answer (needed if a judge is to read the solution).

A pool is "mixed" when it holds at least one correct and one wrong answer; only mixed pools say
anything about selection. The generator and prompt for the main run are chosen by the share of
mixed pools. `analyse` writes results/math_pilot.json.
"""
import argparse
import collections
import json
from pathlib import Path

from llm.tasks import Math500

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "math"
PER_LEVEL, RESPONSES = 12, 64
MODELS = {"gpt-6-luna": "luna", "gpt-6.1-terra": "terra"}
WORK = ("Solve this problem. Do not use any tools or code. Show your working step by step, then "
        "end with the final answer in the form \\boxed{answer}.\n\n")


def problems(mode):
    out = Math500(PER_LEVEL).problems()
    if mode == "work":
        for p in out:
            p["gen_prompt"] = WORK + p["problem"]
    return out


def generate(args):
    from llm.codex import run_jobs
    probs = problems(args.mode)
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "pilot_pids.json").write_text(json.dumps(sorted(p["pid"] for p in probs), indent=1))
    jobs = [{"id": f"{p['pid']}_r{k}", "pid": p["pid"], "prompt": p["gen_prompt"]}
            for k in range(RESPONSES) for p in probs]
    out = DATA / f"pilot_{MODELS[args.model]}_{args.mode}" / "generations.jsonl"
    print(f"{len(jobs)} calls to {args.model} (effort {args.effort}, {args.mode}), {args.workers} workers", flush=True)
    res = run_jobs(jobs, args.model, out, workers=args.workers, effort=args.effort)
    print(f"saved {len(res)} answers to {out}", flush=True)


def analyse(args):
    task, out = Math500(PER_LEVEL), {}
    for name in MODELS.values():
        for mode in ("answer", "work"):
            path = DATA / f"pilot_{name}_{mode}" / "generations.jsonl"
            if not path.exists():
                continue
            by_pid = {p["pid"]: p for p in problems(mode)}
            rows = [r for r in map(json.loads, path.read_text().splitlines()) if "error" not in r]
            graded = task.grade([(by_pid[r["pid"]], r["response"]) for r in rows])
            pools = collections.defaultdict(list)
            for r, g in zip(rows, graded):
                pools[r["pid"]].append(g)
            levels = collections.defaultdict(list)
            for pid, g in pools.items():
                c = sum(ok for _, ok in g)
                levels[by_pid[pid]["stratum"]].append({
                    "accuracy": c / len(g), "mixed": 0 < c < len(g), "all_correct": c == len(g),
                    "distinct": len({k for k, _ in g}), "unparsed": sum(k is None for k, _ in g) / len(g)})
            mean = lambda rows, k: round(sum(r[k] for r in rows) / len(rows), 4)
            every = [r for v in levels.values() for r in v]
            summ = lambda v: {"problems": len(v), "accuracy": mean(v, "accuracy"), "mixed_share": mean(v, "mixed"),
                              "all_correct_share": mean(v, "all_correct"), "distinct_answers": mean(v, "distinct"),
                              "unparsed": mean(v, "unparsed")}
            out[f"{name}, {mode}"] = {
                "answers": len(rows), "smallest_pool": min(len(g) for g in pools.values()),
                "output_tokens_mean": round(sum(r["usage"].get("output_tokens", 0) for r in rows) / len(rows), 1),
                "seconds_mean": round(sum(r["seconds"] for r in rows) / len(rows), 1),
                "all": summ(every), **{lv: summ(v) for lv, v in sorted(levels.items())}}
            a = out[f"{name}, {mode}"]
            print(f"\n{name}, {mode}: {a['answers']} answers, smallest pool {a['smallest_pool']}, "
                  f"{a['output_tokens_mean']} output tokens, {a['seconds_mean']} s per call")
            for k in ["all"] + sorted(levels):
                print(f"  {k:8s} {json.dumps(a[k])}")
    (ROOT / "results" / "math_pilot.json").write_text(json.dumps(out, indent=1))


def merge(args):
    """Merge spellings of the same value and write answers.json: the candidates a verifier scores.

    Scores are kept per distinct answer, so `11` and `x=11` must be one candidate. All answers
    graded correct form one candidate. Wrong answers are grouped by llm/merge_math500.py. Each
    candidate is shown to the verifier as its most frequent spelling.
    """
    import subprocess
    from llm.tasks import HW2
    task = Math500(PER_LEVEL)
    by_pid = {p["pid"]: p for p in problems("answer")}
    pool = DATA / f"pilot_{args.pool}"
    rows = [r for r in map(json.loads, (pool / "generations.jsonl").read_text().splitlines()) if "error" not in r]
    graded = task.grade([(by_pid[r["pid"]], r["response"]) for r in rows])
    right, wrong, unparsed = (collections.defaultdict(collections.Counter) for _ in range(3))
    for r, (key, ok) in zip(rows, graded):
        (unparsed if key is None else right if ok else wrong)[r["pid"]][str(key)] += 1
    pids = sorted(by_pid)
    groups = [[k for k, _ in wrong[p].most_common()] for p in pids]
    run = subprocess.run([str(HW2 / ".venv/bin/python"), str(ROOT / "llm/merge_math500.py"), str(HW2 / "code")],
                         input=json.dumps(groups), capture_output=True, text=True, check=True)
    clusters = json.loads(run.stdout[run.stdout.rindex("[["):])
    out, before, after, merged = {}, 0, 0, []
    for pid, strings, idx in zip(pids, groups, clusters):
        cands = []
        if right[pid]:
            cands.append({"key": right[pid].most_common(1)[0][0], "correct": True,
                          "count": sum(right[pid].values()), "spellings": dict(right[pid])})
        for c in sorted(set(idx)):
            members = [s for s, i in zip(strings, idx) if i == c]
            cands.append({"key": members[0], "correct": False, "count": sum(wrong[pid][m] for m in members),
                          "spellings": {m: wrong[pid][m] for m in members}})
        out[pid] = {"stratum": by_pid[pid]["stratum"], "unparsed": sum(unparsed[pid].values()), "candidates": cands}
        before += len(right[pid]) + len(wrong[pid])
        after += len(cands)
        merged += [list(c["spellings"]) for c in cands if len(c["spellings"]) > 1]
    (pool / "answers.json").write_text(json.dumps(out, indent=1))
    print(f"{args.pool}: {before} distinct spellings -> {after} candidates over {len(pids)} problems")
    for m in merged:
        print("  merged:", m)


def votes(args):
    """Collect verifier calls, one round at a time, for every candidate in answers.json."""
    import hashlib
    from llm.codex import run_jobs
    task = Math500(PER_LEVEL)
    by_pid = {p["pid"]: p for p in problems("answer")}
    pool = DATA / f"pilot_{args.pool}"
    answers = json.loads((pool / "answers.json").read_text())
    jobs = [{"id": f"{pid}_v{hashlib.sha1(c['key'].encode()).hexdigest()[:12]}_k{k}", "pid": pid, "key": c["key"],
             "prompt": task.verify_prompt(by_pid[pid], c["key"])}
            for k in range(args.votes) for pid in sorted(answers) for c in answers[pid]["candidates"]]
    print(f"{len(jobs)} votes wanted from {args.model} on {args.pool}", flush=True)
    run_jobs(jobs, args.model, pool / f"votes_{args.model}.jsonl", workers=args.workers, effort=args.effort)


def scores(args):
    """The loss split of experiments/decompose.py on the scored pilot pools. Pilot only: exploratory."""
    from experiments.baselines import baseline_curves
    from experiments.decompose import CALLS, study
    from experiments.revision_checks import load_votes
    pool = DATA / f"pilot_{args.pool}"
    saved = json.loads((pool / "answers.json").read_text())
    votes = load_votes(pool / f"votes_{args.model}.jsonl")
    answers = {pid: [(c["key"], float(c["correct"])) for c in a["candidates"] for _ in range(c["count"])]
               + [(None, 0.0)] * a["unparsed"] for pid, a in saved.items()}
    done = [p for p in sorted(answers)
            if all(all(j in votes[(p, k)] for j in range(CALLS)) for k, _ in answers[p] if k is not None)]
    ns = [2, 4, 8, 16, 32, 64]
    out = {"note": "Pilot problems only; excluded from every confirmatory number.", "model": args.model}
    sets = {"all levels": done, "levels 3 to 5": [p for p in done if saved[p]["stratum"] in
                                                   ("level 3", "level 4", "level 5")]}
    sets["mixed pools"] = [p for p in done if 0 < sum(c for _, c in answers[p]) < len(answers[p])]
    for label, pids in sets.items():
        out[label] = study(f"{args.pool} | {args.model} | {label}", answers, pids, votes, ns)
        mv, nosig = baseline_curves(answers, pids, ns)
        out[label]["majority_vote"] = mv.mean(0).round(4).tolist()
        out[label]["no_signal"] = nosig.mean(0).round(4).tolist()
        print("  majority vote", out[label]["majority_vote"], "\n  no signal    ", out[label]["no_signal"])
    (ROOT / "results" / f"math_pilot_scores_{args.model}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--model", choices=list(MODELS), required=True)
    g.add_argument("--mode", choices=["answer", "work"], required=True)
    g.add_argument("--effort", default="none")
    g.add_argument("--workers", type=int, default=12)
    sub.add_parser("analyse")
    m = sub.add_parser("merge")
    m.add_argument("--pool", default="luna_answer")
    v = sub.add_parser("votes")
    v.add_argument("--pool", default="luna_answer")
    v.add_argument("--model", default="gpt-6-luna")
    v.add_argument("--effort", default="none")
    v.add_argument("--votes", type=int, default=5)
    v.add_argument("--workers", type=int, default=24)
    sc = sub.add_parser("scores")
    sc.add_argument("--pool", default="luna_answer")
    sc.add_argument("--model", default="gpt-6-luna")
    args = ap.parse_args()
    {"generate": generate, "analyse": analyse, "merge": merge, "votes": votes, "scores": scores}[args.cmd](args)
