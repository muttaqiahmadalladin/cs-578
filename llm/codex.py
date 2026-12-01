"""Call a GPT model through the Codex CLI as a plain text model: no tools, one fresh session per call.

Same job interface as llm/agy.py (`run_jobs`), so a task can be replicated on a GPT
generator. The invocation follows the text-only setup used in the CS 577 project:
ephemeral session, read-only sandbox, every tool feature disabled, run from an empty
directory, and the user's Codex config ignored. A call that performs any tool action is
recorded as an error, never as an answer.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CODEX = shutil.which("codex") or "/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex"
FEATURES_OFF = ["shell_snapshot", "shell_tool", "unified_exec", "apps", "browser_use", "computer_use",
                "plugins", "multi_agent", "image_generation", "skill_search", "tool_suggest"]
FORBIDDEN = {"command_execution", "file_change", "mcp_tool_call", "web_search"}
_CWD = Path(tempfile.gettempdir()) / "bon_codex_empty"
_CWD.mkdir(exist_ok=True)


def call_once(prompt: str, model: str, effort: str = "none", timeout: int = 240) -> dict:
    cmd = [CODEX, "exec", "--ignore-user-config", "--skip-git-repo-check", "--ephemeral",
           "--sandbox", "read-only", "--model", model, "-c", f'model_reasoning_effort="{effort}"',
           "-c", "model_providers.openai.supports_websockets=false", "--json"]
    for feature in FEATURES_OFF:
        cmd += ["--disable", feature]
    cmd.append("-")
    env = {k: v for k, v in os.environ.items() if "API_KEY" not in k and not k.startswith("AZURE_")}
    t0 = time.time()
    try:
        proc = subprocess.run(cmd, input=prompt, text=True, capture_output=True, timeout=timeout, cwd=_CWD, env=env)
    except (subprocess.TimeoutExpired, OSError) as e:
        return {"error": f"{type(e).__name__}: {str(e)[:200]}", "quota": False}
    events = []
    for line in proc.stdout.splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    done = [e for e in events if e.get("type") == "turn.completed"]
    if proc.returncode or not done:
        errs = [e for e in events if e.get("type") in ("error", "turn.failed")]
        msg = str(errs or proc.stderr[-400:])[:400]
        return {"error": msg, "quota": any(w in msg.lower() for w in ("usage limit", "quota", "rate limit"))}
    if any(e.get("item", {}).get("type") in FORBIDDEN for e in events):
        return {"error": "tool action in a text-only call", "quota": False}
    texts = [e["item"]["text"] for e in events
             if e.get("type") == "item.completed" and e.get("item", {}).get("type") == "agent_message"]
    if not texts:
        return {"error": "empty answer", "quota": False}
    return {"response": texts[-1], "num_turns": len(done), "usage": done[-1].get("usage", {}),
            "seconds": time.time() - t0}


def run_jobs(jobs: list[dict], model: str, out_path: Path, workers: int = 6, effort: str = "none",
             max_attempts: int = 3) -> list[dict]:
    """Run jobs (each needs 'id' and 'prompt'); append results to a JSONL file and skip saved ids.

    A quota or usage-limit error stops the run so nothing burns retries; rerun to resume.
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if out_path.exists():
        for line in out_path.read_text().splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "error" not in r:
                done[r["id"]] = r
    todo = [j for j in jobs if j["id"] not in done]
    stop = threading.Event()

    def work(job):
        r = {"error": "not run"}
        for attempt in range(max_attempts):
            if stop.is_set():
                return None
            r = call_once(job["prompt"], model, effort)
            if "error" not in r:
                break
            if r.get("quota"):
                print("stopping:", r["error"][:200], flush=True)
                stop.set()
                return None
            time.sleep(5 * (attempt + 1))
        return {**{k: v for k, v in job.items() if k != "prompt"}, **{k: v for k, v in r.items() if k != "quota"}}

    with ThreadPoolExecutor(workers) as ex, out_path.open("a") as f:
        for i, r in enumerate(ex.map(work, todo), 1):
            if r is None:
                continue
            f.write(json.dumps(r) + "\n")
            f.flush()
            if "error" not in r:
                done[r["id"]] = r
            if i % 25 == 0 or i == len(todo):
                print(f"[{time.strftime('%H:%M:%S')}]   {i}/{len(todo)} calls done", flush=True)
    if stop.is_set():
        raise SystemExit(f"run stopped early with {len(done)} of {len(jobs)} calls complete; rerun to resume")
    return [done[j["id"]] for j in jobs if j["id"] in done]
