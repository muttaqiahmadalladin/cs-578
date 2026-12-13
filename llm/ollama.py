"""A local open-weight judge served by Ollama (http://127.0.0.1:11434), standard library only.

Two kinds of request, both sampling at temperature 1 with no top-k/top-p/min-p truncation and the
same reply-length cap (MAX_TOKENS), so that the token probabilities the server reports are the
distribution the sampled calls are drawn from:

  sample(prompt, seed)        one chat call, the reply text (scored with parse_int like every judge)
  score_tree(prompt)          the exact distribution of the scored reply, read from token
                              log-probabilities by following every likely reply to its end (Qwen
                              tokenizers split numbers into single digits, so one position is not
                              enough) and scoring it exactly as a sampled reply is scored

Every response's load_duration is tracked in STATS, so a caller can tell when the model was
reloaded (another client asked for another model) and the prefix cache was lost.

`render` must reproduce the chat template exactly; `check_template` compares the first-position
distribution of a raw request with that of a chat request and should be run before a long run.
"""
from __future__ import annotations

import heapq
import json
import math
import time
import urllib.error
import urllib.request

from llm.tasks import parse_int

HOST = "http://127.0.0.1:11434"
OPTIONS = {"temperature": 1.0, "top_k": 0, "top_p": 1.0, "min_p": 0.0, "typical_p": 1.0,
           "repeat_penalty": 1.0, "presence_penalty": 0.0, "frequency_penalty": 0.0, "num_ctx": 2048}
TOP = 20          # Ollama's maximum top_logprobs
PRUNE = 1e-4      # prefixes with less probability than this are not expanded (their mass is reported)


RELOAD_SECONDS = 1.0   # a request whose load_duration exceeds this reloaded the model (prefix cache lost)
STATS = {"requests": 0, "reloads": 0, "max_load_seconds": 0.0}


def reset_stats() -> None:
    STATS.update(requests=0, reloads=0, max_load_seconds=0.0)


def _post(path: str, body: dict, timeout: int = 900, tries: int = 6) -> dict:
    data = json.dumps(body).encode()
    for attempt in range(tries):
        try:
            req = urllib.request.Request(HOST + path, data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                out = json.load(r)
            load = (out.get("load_duration") or 0) / 1e9
            STATS["requests"] += 1
            STATS["reloads"] += load > RELOAD_SECONDS
            STATS["max_load_seconds"] = max(STATS["max_load_seconds"], round(load, 3))
            return out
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


NO_THINK = "no_think"
RENDERS = (False, True, NO_THINK)   # tried in this order by detect_think_block


def render(prompt: str, thinking: bool | str) -> str:
    """Qwen ChatML with a single user turn and no system turn, as /api/chat renders it.

    thinking: False, no think block (instruct models); True, an empty think block opens the reply
    (Qwen3.5 with think=false); NO_THINK, as True and the user turn also ends with " /no_think"
    (Ollama's Qwen3 template with think=false, e.g. qwen3:8b).
    """
    suffix = " /no_think" if thinking == NO_THINK else ""
    head = f"<|im_start|>user\n{prompt}{suffix}<|im_end|>\n<|im_start|>assistant\n"
    return head + ("<think>\n\n</think>\n\n" if thinking else "")


def sample(model: str, prompt: str, seed: int, thinking: bool, num_predict: int | None = None) -> dict:
    num_predict = MAX_TOKENS if num_predict is None else num_predict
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


CACHE_RESET_PROMPT = "0"


def warm(model: str, prompt: str, think_block: bool) -> None:
    """Put the prompt in Ollama's prefix cache, the same way for every candidate.

    The first request on a new prompt computes it in one batch; later requests reuse the cache,
    and on this GPU the two paths give next-token probabilities that differ by up to about 0.03.
    Every measured request for a candidate is therefore made after this warm-up, so the logit tree
    and the sampled calls see the same numbers (cached raw and cached chat requests agree exactly).
    A fixed unrelated prompt is evaluated first, so that the candidate's prompt is always computed
    from the same cached state (only the chat header shared) and not from whatever the previous
    candidate left in the cache: a candidate's numbers do not depend on the order of the run.
    """
    for p in (CACHE_RESET_PROMPT, prompt):
        _post("/api/generate", {"model": model, "prompt": render(p, think_block), "raw": True, "stream": False,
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
    for tb in RENDERS:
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


MAX_TOKENS = 64   # reply length cap, the same for sampled calls (num_predict) and for the tree
MAX_TREE_CALLS = 3000   # per candidate; prefixes are expanded most probable first, the rest is 'truncated'


def score(text: str) -> int | None:
    """The score a sampled reply gets: parse_int, clipped to 0..100 (as revision_checks.load_votes)."""
    v = parse_int(text)
    return None if v is None else min(max(v, 0), 100)


def score_tree(model: str, prompt: str, think_block: bool) -> dict:
    """Exact distribution of score(reply) for one call, read from token probabilities.

    The tree is over whole replies: every token sequence whose probability is at least PRUNE is
    followed until end of turn, and the finished reply is scored with `score`, exactly as a sampled
    reply is. Replies that `score` cannot read are 'invalid' mass (a sampled call would be asked
    again, so the distribution is renormalised over valid replies); probability outside the 20
    reported alternatives and sequences below PRUNE are 'unseen' mass; sequences still open after
    MAX_TOKENS tokens are 'truncated' mass. Greedy decoding follows the most probable token.
    """
    base = render(prompt, think_block)
    cache: dict[str, list[tuple[str, float]]] = {}
    counts = {"calls": 0, "eos_assumed": 0}

    def nxt(text: str):
        if text not in cache:
            alts, assumed = _next(model, base + text)
            cache[text] = alts
            counts["calls"] += 1
            counts["eos_assumed"] += assumed
        return cache[text]

    dist: dict[int, float] = {}
    invalid = unseen = truncated = 0.0
    heap = [(-1.0, 0, "", 0)]                 # most probable reply prefix first
    order = 1
    while heap:
        negp, _, text, depth = heapq.heappop(heap)
        p = -negp
        if counts["calls"] >= MAX_TREE_CALLS:  # safety cap: whatever is left is reported as truncated
            truncated += p
            continue
        alts = nxt(text)
        unseen += p * max(0.0, 1.0 - sum(q for _, q in alts))
        for tok, q in alts:
            mass = p * q
            if tok == "":                                   # end of turn: the reply is finished
                v = score(text)
                if v is None:
                    invalid += mass
                else:
                    dist[v] = dist.get(v, 0.0) + mass
            elif mass < PRUNE:
                unseen += mass
            elif depth + 1 >= MAX_TOKENS:
                truncated += mass
            else:
                heapq.heappush(heap, (-mass, order, text + tok, depth + 1))
                order += 1
    valid = sum(dist.values())
    norm = {v: q / valid for v, q in sorted(dist.items())} if valid > 0 else {}
    expected = sum(v * q for v, q in norm.items()) if norm else None

    greedy, text = None, ""
    for _ in range(MAX_TOKENS):
        tok = max(nxt(text), key=lambda a: a[1])[0]
        if tok == "":
            greedy = score(text)
            break
        text += tok
    return {"dist": {str(v): round(q, 8) for v, q in norm.items() if q > 1e-6},
            "valid_mass": round(valid, 8), "invalid_mass": round(invalid, 8), "unseen_mass": round(unseen, 8),
            "truncated_mass": round(truncated, 8), "expected": expected,
            "mode": max(norm, key=norm.get) if norm else None, "greedy": greedy, "greedy_text": text,
            "tree_calls": counts["calls"], "eos_assumed": counts["eos_assumed"]}
