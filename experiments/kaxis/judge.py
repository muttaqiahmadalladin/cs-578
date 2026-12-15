"""Experiment 4 (and the judge step of experiment 5): score saved answer pools with a new judge.

Local Qwen through LM Studio, five sampled calls per candidate plus one yes/no probability:

    python -m experiments.kaxis.judge --pools math_main --backend lmstudio \
        --model qwen/qwen3.5-9b --name qwen3.5-9b --calls 5 --temperature 0.7 --max-tokens 8 --no-thinking
    python -m experiments.kaxis.judge --pools math_main --backend lmstudio \
        --model qwen/qwen3.5-9b --name qwen3.5-9b --yes-no --no-thinking

An API judge from another model family (any OpenAI-compatible endpoint; key in an environment variable):

    python -m experiments.kaxis.judge --pools math_main --backend openai --base-url https://openrouter.ai/api/v1 \
        --api-key-env OPENROUTER_API_KEY --model <provider/model> --name <short-name> --calls 5

Add --dry-run first: it prints the number of calls and one prompt and sends nothing. A rerun
resumes. Calls go in rounds (call 0 for every candidate, then call 1, ...), pools in increasing
SHA-1 of the problem id, as experiments/math_main.py does, so stopping early leaves whole rounds.
--limit-pools 20 runs a pilot on the first 20 pools.

Output, in the pool's folder (data/math/main_luna/ for math_main):
  votes_<name>.jsonl         one row per call, the same format as the GPT Luna and Terra files
  scores_<name>_yesno.jsonl  one row per candidate with yes_prob (first-token P(Yes) / (P(Yes) + P(No)))
experiments/kaxis/data.py picks both up automatically, so experiments 1-3 include the new judge
on their next run. The 0-100 prompt is the one GPT Luna and Terra saw (llm.tasks.Math500.verify_prompt).

Pools: math_main (the 417 mixed MATH pools) or replication:<tag> (data/math/replication/<tag>/).
Cost: math_main has 3,545 candidates, so 5 calls = 17,725 calls and --yes-no adds 3,545.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from experiments.kaxis import backends
from experiments.kaxis.data import MATH

YESNO_TAIL = ("Without using any tools, code, or a calculator, is the proposed answer exactly correct? "
              "Do not write out a solution. Reply with only Yes or No.")


def candidates(pools: str, limit=None):
    """(folder, [(pid, key)], {pid: problem dict}) with pools in increasing SHA-1 of the id."""
    if pools == "math_main":
        from experiments.math_main import mixed_candidates, problems
        cands, n = mixed_candidates(limit)
        return MATH / "main_luna", cands, {p["pid"]: p for p in problems()}, n
    if pools.startswith("replication:"):
        folder = MATH / "replication" / pools.split(":", 1)[1]
        saved = json.loads((folder / "answers.json").read_text())
        probs = {p["pid"]: p for p in json.loads((MATH / "replication" / "problems.json").read_text())["problems"]}
        mixed = [p for p, a in saved.items() if any(c["correct"] for c in a["candidates"])
                 and (any(not c["correct"] for c in a["candidates"]) or a["unparsed"] > 0)]
        mixed.sort(key=lambda p: hashlib.sha1(p.encode()).hexdigest())
        if limit:
            mixed = mixed[:limit]
        return folder, [(p, c["key"]) for p in mixed for c in saved[p]["candidates"]], probs, len(mixed)
    raise SystemExit("--pools must be math_main or replication:<tag>")


def vid(pid, key):
    return f"{pid}_v{hashlib.sha1(key.encode()).hexdigest()[:12]}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pools", default="math_main")
    ap.add_argument("--name", required=True, help="short judge name for the file names, e.g. qwen3.5-9b")
    ap.add_argument("--calls", type=int, default=5)
    ap.add_argument("--yes-no", action="store_true", help="one greedy yes/no call per candidate, scored by log-probs")
    ap.add_argument("--limit-pools", type=int, help="only the first N pools (pilot)")
    ap.add_argument("--dry-run", action="store_true")
    backends.add_backend_args(ap)
    args = ap.parse_args()

    from llm.tasks import Math500
    task = Math500()
    folder, cands, probs, n = candidates(args.pools, args.limit_pools)
    if args.yes_no:
        jobs = [{"id": vid(pid, key) + "_yn", "pid": pid, "key": key,
                 "prompt": f"Problem: {probs[pid]['problem']}\n\nProposed answer: {key}\n\n" + YESNO_TAIL}
                for pid, key in cands]
        out = folder / f"scores_{args.name}_yesno.jsonl"
    else:
        jobs = [{"id": f"{vid(pid, key)}_k{k}", "pid": pid, "key": key, "prompt": task.verify_prompt(probs[pid], key)}
                for k in range(args.calls) for pid, key in cands]
        out = folder / f"votes_{args.name}.jsonl"
    print(f"{n} pools, {len(cands)} candidates, {len(jobs)} calls to {args.backend}:{args.model} -> {out}")
    if args.dry_run:
        print("--- first prompt ---\n" + jobs[0]["prompt"])
        return
    if args.yes_no:
        backends.run_jobs(jobs, out, args, logprobs=True, temperature=0.0, max_tokens=1)
    else:
        backends.run_jobs(jobs, out, args)


if __name__ == "__main__":
    main()
