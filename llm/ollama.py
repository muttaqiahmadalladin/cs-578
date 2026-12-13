"""A local open-weight judge served by Ollama (http://127.0.0.1:11434), standard library only.

Two kinds of request, both untruncated sampling at temperature 1 so that the token
probabilities the server reports are the distribution the sampled calls are drawn from:

  sample(prompt, seed)        one chat call, the reply text (scored with parse_int like every judge)
  score_tree(prompt)          the exact distribution of the integer reply, read from token
                              log-probabilities by walking the digit prefix tree (Qwen tokenizers
                              split numbers into single digits, so one position is not enough)

`render` must reproduce the chat template exactly; `check_template` compares the first-position
distribution of a raw request with that of a chat request and should be run before a long run.
"""
from __future__ import annotations

import json
import math
import time
import urllib.error
import urllib.request

HOST = "http://127.0.0.1:11434"
OPTIONS = {"temperature": 1.0, "top_k": 0, "top_p": 1.0, "min_p": 0.0, "typical_p": 1.0,
           "repeat_penalty": 1.0, "presence_penalty": 0.0, "frequency_penalty": 0.0, "num_ctx": 2048}
TOP = 20          # Ollama's maximum top_logprobs
PRUNE = 1e-4      # prefixes with less probability than this are not expanded (their mass is reported)


def _post(path: str, body: dict, timeout: int = 900, tries: int = 6) -> dict:
    data = json.dumps(body).encode()
    for attempt in range(tries):
        try:
            req = urllib.request.Request(HOST + path, data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            if attempt == tries - 1:
                raise
            time.sleep(min(60, 5 * 2 ** attempt))
    raise RuntimeError("unreachable")


def info(model: str) -> dict:
    show = _post("/api/show", {"model": model})
    tags = json.load(urllib.request.urlopen(HOST + "/api/tags", timeout=30))
    digest = next((m["digest"] for m in tags["models"] if m["name"] == model or m["model"] == model), None)
    version = json.load(urllib.request.urlopen(HOST + "/api/version", timeout=30))["version"]
    return {"model": model, "digest": digest, "ollama_version": version,
            "thinking": "thinking" in show.get("capabilities", []), "template": show.get("template", "")}


def render(prompt: str, thinking: bool) -> str:
    """Qwen ChatML with a single user turn and no system turn, as /api/chat renders it."""
    head = f"<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n"
    return head + ("<think>\n\n</think>\n\n" if thinking else "")


def sample(model: str, prompt: str, seed: int, thinking: bool, num_predict: int = 16) -> dict:
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False,
            "keep_alive": "60m", "options": dict(OPTIONS, seed=seed, num_predict=num_predict)}
    if thinking:
        body["think"] = False
    t0 = time.time()
    r = _post("/api/chat", body)
    return {"response": r["message"]["content"], "done_reason": r.get("done_reason"),
            "prompt_eval_count": r.get("prompt_eval_count"), "eval_count": r.get("eval_count"),
            "seconds": round(time.time() - t0, 3)}


def first_position(model: str, prompt: str, thinking: bool, raw: bool) -> dict:
    """{token: probability} at the first generated position, via raw generate or chat."""
    opts = dict(OPTIONS, seed=0, num_predict=1)
    if raw:
        r = _post("/api/generate", {"model": model, "prompt": render(prompt, thinking), "raw": True,
                                    "stream": False, "logprobs": True, "top_logprobs": TOP,
                                    "keep_alive": "60m", "options": opts})
    else:
        body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False,
                "logprobs": True, "top_logprobs": TOP, "keep_alive": "60m", "options": opts}
        if thinking:
            body["think"] = False
        r = _post("/api/chat", body)
    return {t["token"]: math.exp(t["logprob"]) for t in r["logprobs"][0]["top_logprobs"]}


def warm(model: str, prompt: str, think_block: bool) -> None:
    """Put the prompt in Ollama's prefix cache and discard the reply.

    The first request on a new prompt computes it in one batch; later requests reuse the cache,
    and on this GPU the two paths give next-token probabilities that differ by up to about 0.03.
    Every measured request for a candidate is therefore made after this warm-up, so the logit tree
    and the sampled calls see the same numbers (cached raw and cached chat requests agree exactly).
    """
    _post("/api/generate", {"model": model, "prompt": render(prompt, think_block), "raw": True, "stream": False,
                            "keep_alive": "60m", "options": dict(OPTIONS, seed=0, num_predict=1)})


def check_template(model: str, prompt: str, thinking: bool, think_block: bool | None = None) -> float:
    """Largest absolute difference between raw-render and chat first-position probabilities.

    `thinking` says whether chat requests carry think=false (the model advertises thinking);
    `think_block` whether the raw render appends an empty think block (defaults to `thinking`).
    """
    tb = thinking if think_block is None else think_block
    warm(model, prompt, tb)
    opts = dict(OPTIONS, seed=0, num_predict=1)
    r = _post("/api/generate", {"model": model, "prompt": render(prompt, tb), "raw": True, "stream": False,
                                "logprobs": True, "top_logprobs": TOP, "keep_alive": "60m", "options": opts})
    a = {t["token"]: math.exp(t["logprob"]) for t in r["logprobs"][0]["top_logprobs"]}
    b = first_position(model, prompt, thinking, False)
    return max(abs(a.get(k, 0.0) - b.get(k, 0.0)) for k in set(a) | set(b))


def detect_think_block(model: str, prompts: list[str], thinking: bool) -> tuple[bool, float]:
    """Which raw render reproduces /api/chat exactly: (think_block, worst difference)."""
    best = None
    for tb in (False, True):
        worst = max(check_template(model, p, thinking, tb) for p in prompts)
        if best is None or worst < best[1]:
            best = (tb, worst)
    return best


EOS_TRIES = 40
TREE_TEMPERATURE = 50.0


def _next(model: str, text: str) -> tuple[list[tuple[str, float]], bool]:
    """Top-20 next-token probabilities after `text`. End of turn appears as the token ''.

    Ollama omits the log-probabilities of a position whose sampled token is end of turn. The
    reported log-probabilities are those of the model before temperature (checked on 13 December
    2026, Ollama 0.40.22: identical at temperature 1 and 50), so the one token sampled by a tree
    request is drawn at temperature 50, where it is almost never end of turn, and the reported
    distribution is unchanged. If end of turn is still drawn, other seeds are tried; if it is drawn
    every time it is taken as certain (returned flag True).
    """
    for seed in range(EOS_TRIES):
        r = _post("/api/generate", {"model": model, "prompt": text, "raw": True, "stream": False,
                                    "logprobs": True, "top_logprobs": TOP, "keep_alive": "60m",
                                    "options": dict(OPTIONS, temperature=TREE_TEMPERATURE, seed=seed,
                                                    num_predict=1)})
        if r.get("logprobs"):
            return [(t["token"], math.exp(t["logprob"])) for t in r["logprobs"][0]["top_logprobs"]], False
    return [("", 1.0)], True


def score_tree(model: str, prompt: str, think_block: bool) -> dict:
    """Distribution over the integer score 0..100 (values above 100 clipped, as parse_int + clip do).

    A reply that starts with a non-digit token is 'invalid' mass; probability outside the top 20
    alternatives at any expanded node, and prefixes below PRUNE, are 'unseen' mass.
    """
    base = render(prompt, think_block)
    dist: dict[int, float] = {}
    invalid = unseen = 0.0
    calls = eos_assumed = 0
    seen_alts: dict[str, list[tuple[str, float]]] = {}
    stack = [("", 1.0)]
    while stack:
        prefix, p = stack.pop()
        if prefix and p < PRUNE:
            unseen += p
            continue
        alts, assumed = _next(model, base + prefix)
        eos_assumed += assumed
        seen_alts[prefix] = alts
        calls += 1
        seen = sum(q for _, q in alts)
        unseen += p * max(0.0, 1.0 - seen)
        for tok, q in alts:
            mass = p * q
            t = tok.strip() if not prefix else tok
            if t.isdigit() and t:
                s = prefix + t
                if len(s) >= 4:                       # 1000 or more: clipped to 100
                    dist[100] = dist.get(100, 0.0) + mass
                else:
                    stack.append((s, mass))
            elif prefix:
                v = min(int(prefix), 100)
                dist[v] = dist.get(v, 0.0) + mass
            else:
                invalid += mass
    valid = sum(dist.values())
    norm = {v: q / valid for v, q in sorted(dist.items())} if valid > 0 else {}
    expected = sum(v * q for v, q in norm.items()) if norm else None
    # greedy decoding: follow the most probable token from the root
    greedy, prefix = None, ""
    while prefix in seen_alts:
        tok = max(seen_alts[prefix], key=lambda a: a[1])[0]
        t = tok.strip() if not prefix else tok
        if t.isdigit() and t and len(prefix + t) < 4:
            prefix += t
            continue
        greedy = min(int(prefix), 100) if prefix else None
        if t.isdigit() and t:
            greedy = 100
        break
    else:
        greedy = min(int(prefix), 100) if prefix else None
    return {"dist": {str(v): round(q, 8) for v, q in norm.items() if q > 1e-6},
            "valid_mass": round(valid, 8), "invalid_mass": round(invalid, 8), "unseen_mass": round(unseen, 8),
            "expected": expected, "mode": max(norm, key=norm.get) if norm else None,
            "greedy": greedy, "tree_calls": calls, "eos_assumed": eos_assumed}
