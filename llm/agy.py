"""Call a model through the Antigravity CLI (`agy`), one fresh conversation per call.

Each call is an independent sample: no shared conversation, run from an empty
directory so the agent has no project context to read. The CLI is an agent
with tools, so prompts must forbid tool use and callers should check
`num_turns == 1` (a tool call would add turns).

`run_jobs` is a resumable, rate-limited queue:
  * every finished call is appended to a JSONL file, and a rerun skips them;
  * call starts are spaced to at most `rate_per_min`;
  * on a quota error all workers pause until the quota resets, then carry on;
  * the ~0.5 MB conversation the CLI stores for each call is deleted afterwards;
  * the run stops if free disk space falls below 2 GB.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AGY = shutil.which("agy") or str(Path.home() / ".local/bin/agy")
STORE = Path.home() / ".gemini" / "antigravity-cli"
MIN_FREE_BYTES = 2 * 1024**3
_CWD = Path(tempfile.gettempdir()) / "bon_agy_empty"
_CWD.mkdir(exist_ok=True)
_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def forget(conversation_id: str | None) -> None:
    """Delete what the CLI stored for one conversation this module created."""
    if not conversation_id or not _UUID.match(conversation_id):
        return
    for sub in ("conversations", "brain", "presence", "implicit"):
        for path in (STORE / sub).glob(conversation_id + "*"):
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)


def quota_wait_seconds(message: str) -> int:
    """Seconds until the quota resets, read from e.g. 'Resets in 2h48m12s'; default 30 min."""
    m = re.search(r"[Rr]esets in\s*((?:\d+\s*[hms]\s*)+)", message)
    if not m:
        return 1800
    parts = dict((unit, int(n)) for n, unit in re.findall(r"(\d+)\s*([hms])", m.group(1)))
    return parts.get("h", 0) * 3600 + parts.get("m", 0) * 60 + parts.get("s", 0)


def call_once(prompt: str, model: str, timeout: int = 180) -> dict:
    """One CLI call. Returns a result dict, or {'error': ..., 'quota': bool}."""
    t0 = time.time()
    try:
        out = subprocess.run(
            [AGY, "-p", prompt, "--model", model, "--output-format", "json",
             "--print-timeout", f"{timeout}s"],
            capture_output=True, text=True, timeout=timeout + 30, cwd=_CWD,
        )
        rec = json.loads(out.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError, OSError) as e:
        return {"error": f"{type(e).__name__}: {str(e)[:300]}", "quota": False}
    forget(rec.get("conversation_id"))
    if rec.get("status") == "SUCCESS":
        return {"response": rec.get("response", ""), "num_turns": rec.get("num_turns"),
                "usage": rec.get("usage", {}), "seconds": time.time() - t0}
    err = str(rec.get("error") or rec)[:400]
    return {"error": err, "quota": "quota" in err.lower()}


class _Gate:
    """Spaces call starts and holds every worker while the quota is exhausted."""

    def __init__(self, rate_per_min: float):
        self.interval = 60.0 / rate_per_min
        self.lock = threading.Lock()
        self.next_start = 0.0
        self.resume_at = 0.0

    def wait_turn(self):
        while True:
            with self.lock:
                now = time.time()
                if now >= self.resume_at and now >= self.next_start:
                    self.next_start = now + self.interval
                    return
                delay = max(self.resume_at, self.next_start) - now
            time.sleep(min(delay, 30))

    def pause(self, seconds: float, reason: str):
        with self.lock:
            until = time.time() + seconds
            if until > self.resume_at + 60:  # one message per quota window, not one per worker
                print(f"[{time.strftime('%H:%M:%S')}] quota reached; paused until "
                      f"{time.strftime('%H:%M:%S', time.localtime(until))} ({reason[:120]})", flush=True)
            self.resume_at = max(self.resume_at, until)


def run_jobs(jobs: list[dict], model: str, out_path: Path, workers: int = 8,
             rate_per_min: float = 60, max_attempts: int = 4) -> list[dict]:
    """Run jobs (each needs 'id' and 'prompt'); results are appended to a JSONL file."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if out_path.exists():
        for line in out_path.read_text().splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue  # a line cut short by a crash
            if "error" not in r:
                done[r["id"]] = r
    todo = [j for j in jobs if j["id"] not in done]
    gate = _Gate(rate_per_min)
    stop = threading.Event()

    def work(job):
        attempts = 0
        while not stop.is_set():
            if shutil.disk_usage(Path.home()).free < MIN_FREE_BYTES:
                print("stopping: less than 2 GB of disk space free", flush=True)
                stop.set()
                break
            gate.wait_turn()
            r = call_once(job["prompt"], model)
            if "error" not in r:
                return {**{k: v for k, v in job.items() if k != "prompt"}, **r}
            if r["quota"]:  # not the job's fault: wait for the reset and try again
                gate.pause(quota_wait_seconds(r["error"]) + 60, r["error"])
                continue
            if "authentication" in r["error"].lower():
                print("stopping: the Antigravity CLI is not signed in; run `agy` once to log in", flush=True)
                stop.set()
                break
            attempts += 1
            if attempts >= max_attempts:
                return {**{k: v for k, v in job.items() if k != "prompt"}, "error": r["error"]}
            time.sleep(10 * attempts)
        return None

    with ThreadPoolExecutor(workers) as ex, out_path.open("a") as f:
        for i, r in enumerate(ex.map(work, todo), 1):
            if r is None:
                continue
            f.write(json.dumps(r) + "\n")
            f.flush()
            os.fsync(f.fileno())
            if "error" not in r:
                done[r["id"]] = r
            if i % 50 == 0 or i == len(todo):
                print(f"[{time.strftime('%H:%M:%S')}]   {i}/{len(todo)} calls done", flush=True)
    if stop.is_set():
        raise SystemExit(f"run stopped early with {len(done)} of {len(jobs)} calls complete; rerun to resume")
    return [done[j["id"]] for j in jobs if j["id"] in done]
