"""Replicate the multiplication task with a GPT generator through the Codex CLI.

    python -m experiments.gpt_run                      # 25 problems each at 4 and 5 digits, 128 answers
    python -m experiments.gpt_run --workers 32

Saves every answer to data/<tag>/generations.jsonl and skips saved ones on rerun. The digit
sizes are smaller than in the Gemini run because the GPT model is weaker at this task: a probe
gave Luna 0.44 at 4 digits and 0.12 at 5, against Gemini Flash 0.78 / 0.40 / 0.15 at 5 / 6 / 7.
"""
import argparse
import collections
import json
from pathlib import Path

from llm.codex import run_jobs
from llm.tasks import Multiplication, Trivia

ROOT = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gpt-6-luna")
    ap.add_argument("--effort", default="none")
    ap.add_argument("--tag", default="gpt_luna_mul")
    ap.add_argument("--task", choices=["mul", "trivia"], default="mul")
    ap.add_argument("--digits", type=int, nargs="+", default=[4, 5])
    ap.add_argument("--per-stratum", type=int, default=25)
    ap.add_argument("--responses", type=int, default=128)
    ap.add_argument("--workers", type=int, default=32)
    args = ap.parse_args()

    task = (Trivia(args.per_stratum) if args.task == "trivia"
            else Multiplication(args.per_stratum, strata=tuple(args.digits)))
    problems = task.problems()
    by_pid = {p["pid"]: p for p in problems}
    # Sample index outermost: an interrupted run leaves every problem with the same number of answers.
    jobs = [{"id": f"{p['pid']}_r{k}", "pid": p["pid"], "prompt": p["gen_prompt"]}
            for k in range(args.responses) for p in problems]
    print(f"{len(jobs)} calls to {args.model} (effort {args.effort}), {args.workers} workers", flush=True)
    out = ROOT / "data" / args.tag
    res = run_jobs(jobs, args.model, out / "generations.jsonl", workers=args.workers, effort=args.effort)
    graded = task.grade([(by_pid[r["pid"]], r["response"]) for r in res])
    acc, distinct = collections.defaultdict(list), collections.defaultdict(set)
    for r, (key, correct) in zip(res, graded):
        acc[by_pid[r["pid"]]["stratum"]].append(correct)
        distinct[r["pid"]].add(key)
    summary = {
        "model": args.model, "effort": args.effort, "answers": len(res), "problems": len(problems),
        "base_accuracy": {s: round(sum(v) / len(v), 4) for s, v in sorted(acc.items())},
        "distinct_answers": sum(len(v) for v in distinct.values()),
        "unparsed": sum(key is None for key, _ in graded),
        "input_tokens": sum(r["usage"].get("input_tokens", 0) for r in res),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
