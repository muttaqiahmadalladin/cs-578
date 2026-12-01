"""A GPT model (through the Codex CLI) as the verifier, with k votes per distinct answer.

    python -m experiments.gpt_verify                                  # Luna scores Luna's answers
    python -m experiments.gpt_verify --tag full_mul --digits 5 6 7 --per-stratum 34 --responses 64
                                                                      # Luna scores Gemini's answers
    python -m experiments.gpt_verify --analyse --k 1 3 5

Uses the same verifier prompt the Gemini verifier saw (llm/tasks.py). Votes are collected in
rounds (vote 0 for every answer, then vote 1, ...), so an interrupted run still leaves a usable
k-vote verifier. A problem enters the k-vote analysis only when all its answers have k votes.
"""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from experiments.gpt_jev import analyse_scores, load, make_task
from llm.codex import run_jobs
from llm.tasks import parse_int

ROOT = Path(__file__).resolve().parent.parent


def vote_file(args):
    return ROOT / "data" / args.tag / f"votes_{args.model}.jsonl"


def collect(args):
    answers, probs = load(args)
    task = make_task(args)
    order = sorted(answers, key=lambda p: (-probs[p].get("a", 0), p))  # multiplication: largest numbers first
    jobs = []
    for k in range(args.votes):
        for pid in order:
            for key in sorted({key for key, _ in answers[pid] if key is not None}):
                jobs.append({"id": f"{pid}_v{hashlib.sha1(key.encode()).hexdigest()[:12]}_k{k}", "pid": pid,
                             "key": key, "prompt": task.verify_prompt(probs[pid], key)})
    print(f"{len(jobs)} votes wanted from {args.model} on {args.tag}", flush=True)
    run_jobs(jobs, args.model, vote_file(args), workers=args.workers, effort=args.effort)


def analyse(args):
    votes = defaultdict(dict)
    for line in vote_file(args).read_text().splitlines():
        r = json.loads(line)
        if "error" in r:
            continue
        s = parse_int(r["response"])
        if s is not None:
            votes[(r["pid"], r["key"])][int(r["id"].rsplit("_k", 1)[1])] = float(np.clip(s, 0, 100))
    single = [v for d in votes.values() for v in d.values()]
    vals, counts = np.unique(single, return_counts=True)
    print("single-vote values:", {int(v): int(c) for v, c in zip(vals, counts) if c > len(single) * 0.01})
    for k in args.k:
        score = {key: float(np.mean([d[j] for j in range(k)])) for key, d in votes.items()
                 if all(j in d for j in range(k))}
        print(f"--- {k} vote(s)")
        analyse_scores(args, score, f"{args.model}, {k} vote(s)", f"{args.tag}_{args.model}_{k}votes")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="gpt_luna_mul")
    ap.add_argument("--task", choices=["mul", "trivia"], default="mul")
    ap.add_argument("--digits", type=int, nargs="+", default=[4, 5])
    ap.add_argument("--per-stratum", type=int, default=25)
    ap.add_argument("--responses", type=int, default=128)
    ap.add_argument("--model", default="gpt-6-luna")
    ap.add_argument("--effort", default="none")
    ap.add_argument("--votes", type=int, default=5)
    ap.add_argument("--k", type=int, nargs="+", default=[1, 3, 5])
    ap.add_argument("--workers", type=int, default=32)
    ap.add_argument("--analyse", action="store_true")
    args = ap.parse_args()
    analyse(args) if args.analyse else collect(args)
