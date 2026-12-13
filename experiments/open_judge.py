"""Part 3 of CONFERENCE_PLAN.md: an open-weight judge served locally, with token probabilities.

    python -m experiments.open_judge check   --model qwen3:4b-instruct-2507-q8_0
    python -m experiments.open_judge collect --set pilot --model qwen3:4b-instruct-2507-q8_0
    python -m experiments.open_judge collect --set main  --model qwen3:4b-instruct-2507-q8_0

The judge sees exactly the prompt the GPT judges saw (llm.tasks.Math500.verify_prompt) on the same
candidates: the 381 pilot candidates (data/math/pilot_luna_answer) or the 3,545 candidates of the
417 mixed main pools (data/math/main_luna, pools in increasing SHA-1 of the problem id). For each
candidate it collects, in this order:

  logits_<slug>.jsonl   one row per candidate: the exact distribution of the 0-100 reply from one
                        call's token probabilities (llm.ollama.score_tree), its mean ("expected"),
                        mode and the greedy reply;
  votes_<slug>.jsonl    five sampled calls at temperature 1, no top-k/top-p truncation, replies
                        capped at llm.ollama.MAX_TOKENS tokens (a reply with no integer is asked
                        again up to three times; every attempt is saved), with the same ids
                        (<pid>_v<sha1(key)[:12]>_k<j>) and fields as the GPT vote files, so the
                        existing loaders (revision_checks.load_votes, tie_audit.load) read them.

The two files are separate so no loader can mistake a probability-derived score for a sampled
vote. Every row records the model tag, digest, Ollama version and sampler options. A candidate is
written only after it is complete and only if the model stayed loaded while it was computed
(Ollama's load_duration); otherwise it is recomputed. Nothing else may use Ollama during a run.
A rerun skips saved work, so the run can be stopped and resumed. Whole candidates are finished one at a time
and pools are visited in a fixed order, so a stopped run leaves a fixed set of complete pools.
The analysis plan for these data is data/math/ANALYSIS_PLAN_OPEN_JUDGE.md.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from llm import ollama
from llm.tasks import Math500

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "math"
CALLS = 5
PARSE_RETRIES = 3    # a reply with no integer is asked again, with a new recorded seed (ANALYSIS_PLAN.md)
RELOAD_RETRIES = 3   # a candidate computed while the model was reloaded is recomputed


def slug(model: str) -> str:
    return model.replace(":", "-").replace("/", "-")


def candidates(which: str):
    """[(pid, key, prompt)] in collection order, and the folder the files go in."""
    if which == "pilot":
        from experiments.math_pilot import PER_LEVEL, problems
        folder = DATA / "pilot_luna_answer"
        by_pid = {p["pid"]: p for p in problems("answer")}
        answers = json.loads((folder / "answers.json").read_text(encoding="utf-8"))
        task = Math500(PER_LEVEL)
        out = [(pid, c["key"]) for pid in sorted(answers) for c in answers[pid]["candidates"]]
    else:
        from experiments.math_main import mixed_candidates, problems
        folder = DATA / "main_luna"
        by_pid = {p["pid"]: p for p in problems()}
        task = Math500()
        out, _ = mixed_candidates()
    return [(pid, key, task.verify_prompt(by_pid[pid], key)) for pid, key in out], folder


def vid(pid: str, key: str) -> str:
    return f"{pid}_v{hashlib.sha1(key.encode()).hexdigest()[:12]}"


def saved_ids(path: Path, field: str) -> set:
    done = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "error" not in r:
                done.add(r[field])
    return done


def keep_awake():
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)  # continuous | system


def setup(model):
    """Model metadata and the raw render that reproduces chat requests (checked on 5 pilot prompts)."""
    meta = ollama.info(model)
    prompts = [p for _, _, p in candidates("pilot")[0][:5]]
    think_block, worst = ollama.detect_think_block(model, prompts, meta["thinking"])
    print(json.dumps({k: v for k, v in meta.items() if k != "template"}), flush=True)
    form = {False: "without an empty think block", True: "with an empty think block",
            ollama.NO_THINK: "with ' /no_think' and an empty think block"}[think_block]
    print(f"raw render {form}; largest "
          f"raw-vs-chat first-token probability difference on 5 prompts: {worst:.2e}", flush=True)
    if worst > 1e-3:
        raise SystemExit("the raw render does not reproduce /api/chat; the logit tree would score a different prompt")
    return meta, think_block


def check(args):
    setup(args.model)


def collect(args):
    keep_awake()
    meta, think_block = setup(args.model)
    tag = {k: meta[k] for k in ("model", "digest", "ollama_version")}
    tag["template_sha1"] = hashlib.sha1(meta["template"].encode()).hexdigest()
    tag["think_block"] = think_block
    cands, folder = candidates(args.set)
    if args.limit:
        cands = cands[:args.limit]
    votes_path, logits_path = folder / f"votes_{slug(args.model)}.jsonl", folder / f"logits_{slug(args.model)}.jsonl"
    have_votes, have_logits = saved_ids(votes_path, "id"), saved_ids(logits_path, "id")
    todo = [c for c in cands if vid(c[0], c[1]) not in have_logits
            or any(f"{vid(c[0], c[1])}_k{k}" not in have_votes for k in range(CALLS))]
    print(f"{args.set}: {len(cands)} candidates, {len(todo)} left; {args.model} {meta['digest'][:12]} "
          f"ollama {meta['ollama_version']} -> {folder.relative_to(ROOT)}", flush=True)
    t0, opts = time.time(), dict(ollama.OPTIONS, num_predict=ollama.MAX_TOKENS)
    tree_opts = {"tree_temperature": ollama.TREE_TEMPERATURE, "top": ollama.TOP, "prune": ollama.PRUNE,
                 "max_tokens": ollama.MAX_TOKENS, "cache_reset_prompt": ollama.CACHE_RESET_PROMPT}
    with open(votes_path, "a", encoding="utf-8") as fv, open(logits_path, "a", encoding="utf-8") as fl:
        for n, (pid, key, prompt) in enumerate(todo, 1):
            base = vid(pid, key)
            for attempt in range(RELOAD_RETRIES + 1):
                # A whole candidate is computed in memory and written only if the model stayed
                # loaded throughout, so every saved number comes from the same cached prompt.
                ollama.reset_stats()
                ollama.warm(args.model, prompt, think_block)
                tree = ollama.score_tree(args.model, prompt, think_block) if base not in have_logits else None
                rows = []
                for k in range(CALLS):
                    jid = f"{base}_k{k}"
                    if jid in have_votes:
                        continue
                    for retry in range(PARSE_RETRIES + 1):
                        tail = "" if retry == 0 else f"_r{retry}"
                        seed = int(hashlib.sha1((jid + tail).encode()).hexdigest()[:8], 16)
                        r = ollama.sample(args.model, prompt, seed, meta["thinking"])
                        rows.append({"id": jid, "pid": pid, "key": key, **r, "num_turns": 1, "seed": seed,
                                     "parse_retry": retry, **tag, "options": opts})
                        if ollama.score(r["response"]) is not None:
                            break
                if ollama.STATS["reloads"] == 0:
                    break
                print(f"  model reloaded during {base} (load {ollama.STATS['max_load_seconds']} s); "
                      f"candidate recomputed", flush=True)
            else:
                raise SystemExit(f"the model kept reloading during {base}: is another client using Ollama?")
            if tree is not None:
                fl.write(json.dumps({"id": base, "pid": pid, "key": key, **tree, **tag, "options": opts,
                                     **tree_opts, "requests": ollama.STATS["requests"]}) + "\n")
                fl.flush()
            for row in rows:
                fv.write(json.dumps(row) + "\n")
            fv.flush()
            if n % 25 == 0 or n == len(todo):
                rate = (time.time() - t0) / n
                print(f"  {n}/{len(todo)} candidates, {rate:.2f} s each, about "
                      f"{rate * (len(todo) - n) / 60:.0f} min left", flush=True)
    print(f"done: {votes_path.relative_to(ROOT)}, {logits_path.relative_to(ROOT)}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--model", required=True)
    g = sub.add_parser("collect")
    g.add_argument("--set", choices=["pilot", "main"], required=True)
    g.add_argument("--model", required=True)
    g.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    {"check": check, "collect": collect}[args.cmd](args)
