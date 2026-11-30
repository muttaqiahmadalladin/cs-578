"""Run the real best-of-N study against an OpenAI-compatible LM Studio server."""

import argparse
import hashlib
import json
import sqlite3
import time
from collections import Counter
from concurrent.futures import CancelledError, ThreadPoolExecutor, as_completed
from contextlib import closing
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .analysis import sampling_budgets, write_results
from .tasks import is_correct, make_tasks, parse_answer, plausibility_score, verifier_score


VERIFIERS = {"plausibility": plausibility_score, "modular_control": verifier_score}


def completion(base_url, model, task, index, seed, temperature):
    sample_key = f"{seed}:{task.id}:{index}".encode()
    sample_seed = int.from_bytes(hashlib.sha256(sample_key).digest()[:4], "big") & 0x7FFFFFFF
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": task.prompt}],
        "temperature": temperature,
        "top_p": 0.95,
        "max_tokens": 24,
        "seed": sample_seed,
        "reasoning_effort": "none",
        "chat_template_kwargs": {"enable_thinking": False},
    }
    request = Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    for attempt in range(3):
        try:
            with urlopen(request, timeout=120) as response:
                result = json.load(response)
            break
        except HTTPError as error:
            if error.code not in {429, 500, 502, 503, 504} or attempt == 2:
                detail = error.read().decode(errors="replace")[:400]
                raise RuntimeError(f"LM Studio returned HTTP {error.code}: {detail}") from error
        except (URLError, TimeoutError) as error:
            if attempt == 2:
                raise RuntimeError(f"Could not reach LM Studio at {base_url}: {error}") from error
        time.sleep(2**attempt)
    choice = result["choices"][0]
    message = choice["message"]
    return (
        task.id, index, sample_seed, message.get("content") or "", choice["finish_reason"],
        result.get("usage", {}).get("completion_tokens"),
        result.get("system_fingerprint") or result.get("model"),
    )


def initialize(db, tasks, config):
    db.executescript("""
        PRAGMA journal_mode=WAL;
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS run_config (
            singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
            settings TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            family TEXT NOT NULL,
            prompt TEXT NOT NULL,
            answer INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS samples (
            task_id TEXT NOT NULL REFERENCES tasks(id),
            sample_index INTEGER NOT NULL CHECK (sample_index >= 0),
            sample_seed INTEGER NOT NULL,
            response TEXT NOT NULL,
            finish_reason TEXT,
            completion_tokens INTEGER,
            model_fingerprint TEXT,
            PRIMARY KEY (task_id, sample_index)
        );
    """)
    settings = json.dumps(config, sort_keys=True)
    with db:
        db.execute("INSERT OR IGNORE INTO run_config VALUES (1, ?)", (settings,))
        if db.execute("SELECT settings FROM run_config").fetchone()[0] != settings:
            raise ValueError("Checkpoint settings differ. Reuse the original settings or choose a new output directory.")
        for task in tasks:
            record = (task.family, task.prompt, task.answer)
            db.execute("INSERT OR IGNORE INTO tasks VALUES (?, ?, ?, ?)", (task.id, *record))
            stored = db.execute("SELECT family, prompt, answer FROM tasks WHERE id = ?", (task.id,)).fetchone()
            if stored != record:
                raise ValueError(f"Task {task.id} changed. Use a new output directory.")


def capture(db, tasks, args):
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for task_number, task in enumerate(tasks, start=1):
            existing = {
                row[0] for row in db.execute(
                    "SELECT sample_index FROM samples WHERE task_id = ? AND sample_index < ?",
                    (task.id, args.max_n),
                )
            }
            missing = [index for index in range(args.max_n) if index not in existing]
            if not missing:
                continue
            futures = [
                pool.submit(completion, args.base_url, args.model, task, index, args.seed, args.temperature)
                for index in missing
            ]
            failures = []
            for future in as_completed(futures):
                try:
                    record = future.result()
                except CancelledError:
                    continue
                except (RuntimeError, KeyError, IndexError, TypeError, ValueError) as error:
                    failures.append(error)
                    if len(failures) == 1:
                        for waiting in futures:
                            waiting.cancel()
                    continue
                with db:
                    db.execute("INSERT OR IGNORE INTO samples VALUES (?, ?, ?, ?, ?, ?, ?)", record)
            if failures:
                raise RuntimeError(f"Candidate capture failed for {task.id}: {failures[0]}") from failures[0]
            elapsed = time.monotonic() - start
            print(f"{task_number}/{len(tasks)} prompts | {task.id} | {elapsed:.0f}s since start", flush=True)


def report(db, tasks, args, config):
    results = {name: [] for name in VERIFIERS}
    families = Counter()
    difficulties = Counter()
    invalid = 0
    finish_reasons = Counter()
    fingerprints = set()
    for task in tasks:
        attempts = db.execute(
            """SELECT response, finish_reason, model_fingerprint FROM samples
               WHERE task_id = ? AND sample_index < ? ORDER BY sample_index""",
            (task.id, args.max_n),
        ).fetchall()
        if len(attempts) != args.max_n:
            continue
        families[task.family] += 1
        difficulties[task.difficulty] += 1
        for response, finish_reason, fingerprint in attempts:
            invalid += parse_answer(response) is None
            finish_reasons[finish_reason or "unknown"] += 1
            if fingerprint:
                fingerprints.add(fingerprint)
        labels = [is_correct(task, response) for response, _, _ in attempts]
        for name, score in VERIFIERS.items():
            results[name].append([
                {"correct": correct, "score": score(task, response)}
                for correct, (response, _, _) in zip(labels, attempts, strict=True)
            ])

    if not families:
        raise ValueError(f"No prompts have {args.max_n} saved samples yet.")
    metadata = {
        **config,
        "requested_prompts": len(tasks),
        "prompt_families": dict(families),
        "prompt_difficulties": dict(difficulties),
        "task_profile": args.profile,
        "unparseable_candidates": invalid,
        "finish_reasons": dict(finish_reasons),
        "model_fingerprints": sorted(fingerprints),
    }
    for name, data in results.items():
        summary = write_results(
            data, args.output / name, sampling_budgets(args.max_n),
            metadata={**metadata, "verifier": name}, seed=args.seed,
        )
        results_text = ", ".join(f"N={row['n']}: {row['accuracy']:.1%}" for row in summary["curve"])
        print(f"{name} ({summary['prompt_count']}/{len(tasks)} prompts) | {results_text}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:1234/v1")
    parser.add_argument("--model", default="qwen/qwen3.5-9b")
    parser.add_argument("--prompts", type=int, default=240)
    parser.add_argument("--profile", choices=("mixed", "hard"), default="mixed")
    parser.add_argument("--max-n", type=int, default=64)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--temperature", type=float, default=0.85)
    parser.add_argument("--seed", type=int, default=578)
    parser.add_argument("--output", type=Path, default=Path("results/qwen"))
    parser.add_argument("--report-only", action="store_true", help="Analyze complete prompts already saved locally.")
    args = parser.parse_args()
    if args.prompts < 1 or args.workers < 1 or not 1 <= args.max_n <= 64:
        parser.error("Use at least one prompt and worker, and a maximum budget from 1 to 64.")
    if not 0 < args.temperature <= 2:
        parser.error("Use a temperature greater than zero and at most two.")
    args.base_url = args.base_url.rstrip("/")
    tasks = make_tasks(args.prompts, args.seed, profile=args.profile)
    checkpoint = args.output / "samples.sqlite3"
    if args.report_only and not checkpoint.is_file():
        parser.error(f"No checkpoint exists at {checkpoint}.")
    args.output.mkdir(parents=True, exist_ok=True)
    config = {
        "base_url": args.base_url, "model": args.model, "seed": args.seed,
        "temperature": args.temperature, "top_p": 0.95, "max_tokens": 24,
        "thinking": "disabled in request", "capture_version": 1,
    }
    if args.profile != "hard":
        config["task_profile"] = args.profile
    try:
        with closing(sqlite3.connect(checkpoint, timeout=30)) as db:
            initialize(db, tasks, config)
            if not args.report_only:
                capture(db, tasks, args)
            report(db, tasks, args, config)
    except (RuntimeError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
