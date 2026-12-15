"""Send prompts to a model and append one JSON row per call; a rerun skips saved ids.

Backends:
  codex      GPT models through the Codex CLI, exactly as the rest of the repo (llm/codex.py)
  lmstudio   a local OpenAI-compatible server, LM Studio by default (http://127.0.0.1:1234/v1)
  openai     any OpenAI-compatible chat-completions endpoint (OpenAI, OpenRouter, Together, vLLM...):
             --base-url and the name of the environment variable that holds the key (--api-key-env).
             The key is read from the environment and never written anywhere.

Rows keep every job field except the prompt, plus response, model, usage, seconds and, when
requested, yes_prob (the first token's probability of "Yes" against "No", from top log-probs).
A failed call is saved with an "error" field and retried on the next run.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DEFAULT_URLS = {"lmstudio": "http://127.0.0.1:1234/v1", "openai": "https://api.openai.com/v1"}


def add_backend_args(ap, default_backend="lmstudio"):
    ap.add_argument("--backend", default=default_backend, choices=["codex", "lmstudio", "openai"])
    ap.add_argument("--model", required=True, help="model name as the backend knows it, e.g. qwen/qwen3.5-9b")
    ap.add_argument("--base-url", help="chat-completions base URL (lmstudio/openai)")
    ap.add_argument("--api-key-env", default="OPENAI_API_KEY", help="environment variable with the API key (openai)")
    ap.add_argument("--effort", default="none", help="reasoning effort (codex)")
    ap.add_argument("--temperature", type=float, help="sampling temperature (lmstudio/openai); default: the server's")
    ap.add_argument("--max-tokens", type=int, help="cap on reply tokens (lmstudio/openai)")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--no-thinking", action="store_true",
                    help="lmstudio: send chat_template_kwargs enable_thinking=false (Qwen-style models)")


def saved_ids(path: Path):
    done = set()
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "error" not in r:
                done.add(r["id"])
    return done


def _seed(job_id: str) -> int:
    return int.from_bytes(hashlib.sha256(job_id.encode()).digest()[:4], "big") & 0x7FFFFFFF


def _yes_prob(choice):
    try:
        top = choice["logprobs"]["content"][0]["top_logprobs"]
    except (KeyError, IndexError, TypeError):
        return None
    yes = sum(math.exp(t["logprob"]) for t in top if t["token"].strip().lower() == "yes")
    no = sum(math.exp(t["logprob"]) for t in top if t["token"].strip().lower() == "no")
    return yes / (yes + no) if yes + no > 0 else None


def http_call(prompt, job_id, args, logprobs=False, temperature=None, max_tokens=None):
    base = (args.base_url or DEFAULT_URLS[args.backend]).rstrip("/")
    payload = {"model": args.model, "messages": [{"role": "user", "content": prompt}], "seed": _seed(job_id)}
    temp = args.temperature if temperature is None else temperature
    if temp is not None:
        payload["temperature"] = temp
    mt = args.max_tokens if max_tokens is None else max_tokens
    if mt is not None:
        payload["max_tokens"] = mt
    if logprobs:
        payload["logprobs"] = True
        payload["top_logprobs"] = 10
    if args.backend == "lmstudio" and args.no_thinking:
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    headers = {"Content-Type": "application/json"}
    if args.backend == "openai":
        key = os.environ.get(args.api_key_env)
        if not key:
            return {"error": f"environment variable {args.api_key_env} is not set", "fatal": True}
        headers["Authorization"] = f"Bearer {key}"
    req = Request(f"{base}/chat/completions", data=json.dumps(payload).encode(), headers=headers)
    t0 = time.time()
    for attempt in range(4):
        try:
            with urlopen(req, timeout=300) as resp:
                out = json.load(resp)
            break
        except HTTPError as e:
            body = e.read().decode(errors="replace")[:300]
            if e.code in (401, 402, 403):
                return {"error": f"HTTP {e.code}: {body}", "fatal": True}
            if e.code not in (408, 409, 429, 500, 502, 503, 504) or attempt == 3:
                return {"error": f"HTTP {e.code}: {body}"}
        except (URLError, TimeoutError, ConnectionError) as e:
            if attempt == 3:
                return {"error": f"{type(e).__name__}: {e}"}
        time.sleep(2 ** attempt * 2)
    choice = out["choices"][0]
    row = {"response": (choice.get("message") or {}).get("content") or "", "model": out.get("model", args.model),
           "finish_reason": choice.get("finish_reason"), "usage": out.get("usage", {}),
           "seconds": time.time() - t0, "seed": payload["seed"]}
    if temp is not None:
        row["temperature"] = temp
    if logprobs:
        row["yes_prob"] = _yes_prob(choice)
        if row["yes_prob"] is None:
            row["error"] = "no Yes/No log-probabilities in the reply (does this server return logprobs?)"
    return row


def run_jobs(jobs, out_path: Path, args, logprobs=False, temperature=None, max_tokens=None):
    """Each job needs 'id' and 'prompt'. Appends rows to out_path and skips ids already saved."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if args.backend == "codex":
        if logprobs:
            raise SystemExit("the codex backend gives no log-probabilities; use lmstudio or openai for yes/no scores")
        from llm.codex import run_jobs as codex_jobs
        return codex_jobs(jobs, args.model, out_path, workers=args.workers, effort=args.effort)
    done = saved_ids(out_path)
    todo = [j for j in jobs if j["id"] not in done]
    print(f"{len(todo)} of {len(jobs)} calls left -> {out_path}", flush=True)
    stop = threading.Event()
    lock = threading.Lock()

    def work(job):
        if stop.is_set():
            return None
        r = http_call(job["prompt"], job["id"], args, logprobs, temperature, max_tokens)
        if r.get("fatal"):
            print("stopping:", r["error"], flush=True)
            stop.set()
            return None
        return {**{k: v for k, v in job.items() if k != "prompt"}, **r}

    n = 0
    with ThreadPoolExecutor(args.workers) as ex, out_path.open("a") as f:
        for r in ex.map(work, todo):
            if r is None:
                continue
            with lock:
                f.write(json.dumps(r) + "\n")
                f.flush()
            n += 1
            if n % 50 == 0 or n == len(todo):
                print(f"[{time.strftime('%H:%M:%S')}] {n}/{len(todo)} calls", flush=True)
    if stop.is_set():
        raise SystemExit("stopped early; fix the error above and rerun to resume")
