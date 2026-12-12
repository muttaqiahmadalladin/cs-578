"""Call a Claude model through the Claude Code CLI as a plain text model: no tools, one fresh session per call.

Same job interface as llm/codex.py (`run_jobs`), so the MATH generation and rating commands can
run on a Claude model. The CLI must already be signed in (`claude auth status`) or find an
ANTHROPIC_API_KEY in the environment; this module creates no login and never reads or prints a key.

Every call
  * runs `claude -p` from an empty directory with a clean environment (every CLAUDE* variable and
    ANTHROPIC_BASE_URL of a parent Claude Code session is removed, so no effort level, proxy or
    session token of the parent leaks into the call);
  * has no built-in tools (`--tools ""`), no MCP servers (`--strict-mcp-config`), no customizations
    (`--safe-mode`), no skills, no saved session, and SYSTEM as its whole system prompt;
  * with effort "none" (the default) asks for no extended thinking (THINKING_OFF below). The CLI's
    `--effort` flag has no "none", so the setting is enforced on the reply instead: a reply that
    reports thinking tokens, or more than one turn, is recorded as an error, never as an answer.
Each saved line records the model id the API resolved (the key of the CLI's `modelUsage`), the
token usage, the number of asks, and SETTING, the exact configuration used.

THINKING_OFF has not been confirmed against a live call from this repository yet: the first
calls of a run show whether replies come back with zero thinking tokens. If they do not, every
call fails with "thinking tokens in a no-thinking call" and nothing is saved as an answer.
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

CLAUDE = shutil.which("claude") or str(Path.home() / ".local/bin/claude")
SYSTEM = "You are a helpful assistant."
THINKING_OFF = {"env": {"MAX_THINKING_TOKENS": "0"}, "settings": {"alwaysThinkingEnabled": False}}
SETTING = {"route": "claude -p", "tools": "none", "system_prompt": SYSTEM, "thinking": THINKING_OFF}
# After a rating is rejected on every ask (no integer), its line is an error and a rerun asks again;
# the analyses include a judge only when every candidate has five ratings, and say so when not.
STOP_WORDS = ("usage limit", "rate limit", "quota", "limit reached", "authenticate", "not logged in",
              "invalid api key", "credit balance", "oauth")
_CWD = Path(tempfile.gettempdir()) / "bon_claude_empty"
_CWD.mkdir(exist_ok=True)


def child_env(effort: str) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("CLAUDE") and not (k.startswith("ANTHROPIC_") and k != "ANTHROPIC_API_KEY")
           and k != "MAX_THINKING_TOKENS"}
    if effort == "none":
        env.update(THINKING_OFF["env"])
    return env


def call_once(prompt: str, model: str, effort: str = "none", timeout: int = 240) -> dict:
    """One CLI call. Returns a result dict, or {'error': ..., 'stop': bool}."""
    cmd = [CLAUDE, "-p", "--model", model, "--tools", "", "--strict-mcp-config", "--safe-mode",
           "--disable-slash-commands", "--no-session-persistence", "--system-prompt", SYSTEM,
           "--output-format", "json"]
    if effort == "none":
        cmd += ["--settings", json.dumps(THINKING_OFF["settings"])]
    else:
        cmd += ["--effort", effort]
    t0 = time.time()
    try:
        proc = subprocess.run(cmd, input=prompt, text=True, capture_output=True, timeout=timeout, cwd=_CWD,
                              env=child_env(effort))
    except (subprocess.TimeoutExpired, OSError) as e:
        return {"error": f"{type(e).__name__}: {str(e)[:200]}", "stop": False}
    try:
        out = json.loads(proc.stdout[proc.stdout.index("{"):])
    except ValueError:
        msg = (proc.stderr or proc.stdout)[-400:]
        return {"error": msg, "stop": any(w in msg.lower() for w in STOP_WORDS)}
    if out.get("is_error") or proc.returncode:
        msg = str(out.get("result") or proc.stderr[-400:])[:400]
        return {"error": msg, "stop": any(w in msg.lower() for w in STOP_WORDS)}
    usage = out.get("usage", {})
    thinking = (usage.get("output_tokens_details") or {}).get("thinking_tokens", 0)
    if out.get("num_turns") != 1 or out.get("permission_denials"):
        return {"error": "tool action or extra turn in a text-only call", "stop": False}
    if effort == "none" and thinking:
        return {"error": "thinking tokens in a no-thinking call", "stop": False}
    if not (out.get("result") or "").strip():
        return {"error": "empty answer", "stop": False}
    resolved = sorted(out.get("modelUsage") or {})
    if not any(m.startswith(model) for m in resolved):
        return {"error": f"reply not from {model}: {resolved}", "stop": True}
    return {"response": out["result"], "model": resolved[0] if len(resolved) == 1 else resolved,
            "num_turns": out["num_turns"], "thinking_tokens": thinking,
            "usage": {k: usage.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                   "cache_read_input_tokens", "output_tokens")},
            "cost_usd": out.get("total_cost_usd"), "stop_reason": out.get("stop_reason"),
            "seconds": time.time() - t0}


def run_jobs(jobs: list[dict], model: str, out_path: Path, workers: int = 6, effort: str = "none",
             max_attempts: int = 3, valid=None, re_asks: int = 3) -> list[dict]:
    """Run jobs (each needs 'id' and 'prompt'); append results to a JSONL file and skip saved ids.

    `valid(response)`: when given, a reply it rejects (for a rating: no integer) is asked again, up
    to `re_asks` more times; the saved line records the number of asks. If every ask is rejected the
    line is saved as an error with the last reply, so a rerun asks again and no rejected reply is
    ever read as an answer. A usage-limit or sign-in error stops the run; rerun to resume.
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
        r, asks = {"error": "not run"}, 0
        for ask in range(1 + (re_asks if valid else 0)):
            for attempt in range(max_attempts):
                if stop.is_set():
                    return None
                r = call_once(job["prompt"], model, effort)
                if "error" not in r:
                    break
                if r.get("stop"):
                    print("stopping:", r["error"][:200], flush=True)
                    stop.set()
                    return None
                time.sleep(5 * (attempt + 1))
            if "error" in r:
                break
            asks = ask + 1
            if valid is None or valid(r["response"]):
                break
            r = {"error": "no valid reply", "last_response": r["response"][:400]}
        meta = {k: v for k, v in job.items() if k != "prompt"}
        return {**meta, **{k: v for k, v in r.items() if k != "stop"}, "asks": asks, "setting": SETTING}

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


def runner(model: str):
    """The run_jobs for a model id: this module for Claude models, llm/codex.py otherwise."""
    if model.startswith("claude-"):
        return run_jobs
    from llm.codex import run_jobs as codex_jobs
    return lambda jobs, model, out_path, workers=6, effort="none", valid=None: codex_jobs(
        jobs, model, out_path, workers=workers, effort=effort)
