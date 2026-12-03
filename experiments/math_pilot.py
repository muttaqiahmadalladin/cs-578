"""Pilot for Part 2 of CONFERENCE_PLAN.md: which generator and prompt give informative MATH pools?

    python -m experiments.math_pilot generate --model gpt-6-luna --mode answer
    python -m experiments.math_pilot generate --model gpt-6.1-terra --mode work
    python -m experiments.math_pilot analyse          # needs the CS 577 HW2 grader; run on the laptop

The 60 pilot problems (12 per MATH level, seed 578, from the 200 MATH-500 problems in
data/cs577_hw2) are listed in data/math/pilot_pids.json and are excluded from every
confirmatory number of Part 2. No verifier is called here.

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


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--model", choices=list(MODELS), required=True)
    g.add_argument("--mode", choices=["answer", "work"], required=True)
    g.add_argument("--effort", default="none")
    g.add_argument("--workers", type=int, default=12)
    sub.add_parser("analyse")
    args = ap.parse_args()
    {"generate": generate, "analyse": analyse}[args.cmd](args)
