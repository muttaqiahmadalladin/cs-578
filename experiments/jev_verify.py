"""Score the saved Gemini answers with TypeSafe's Jev (System One) as a second verifier.

    python -m experiments.jev_verify --dry-run     # request count, token estimate, a sample payload
    export TYPESAFE_API_KEY=...                    # never put the key in a file
    python -m experiments.jev_verify --limit 3     # probe three problems
    python -m experiments.jev_verify               # score every complete problem
    python -m experiments.jev_verify --analyse     # Best-of-N curves with Jev as the verifier
    python -m experiments.jev_verify --vote 2      # a repeat pass, saved to its own file (votes 1-4)

Jev returns a probability for a yes/no question about a JSON state, so one call gives a
graded score (Gemini needed several votes for that). It answers fast and does not work the
product out, which is the kind of imperfect verifier the project is about.

Two request layouts, saved to separate files:
  single  one request per (problem, answer): the score depends on that answer alone, so
          (score, correct) pairs stay IID across a problem's answers. This is the default.
  batch   one request per problem with every distinct answer as its own question. Cheaper,
          but Jev sees the rival answers, so scores are not independent.
Needs no Gemini quota: it only reads data/full_mul/generations.jsonl.
"""
import argparse
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

from experiments.llm_run import bon_empirical, plugin
from experiments.score_priority import ORDER, PROBS, load_answers

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "full_mul"
URL = os.environ.get("TYPESAFE_URL", "https://api.typesafe.ai/v1/systemone")
MODEL = os.environ.get("JEV_MODEL", "jev-latest")  # the resolved version is saved with every response
SETTING = "A claimed result of multiplying two positive integers. The claim may be wrong."
QUESTION = "Is `claimed_product` exactly equal to `a` multiplied by `b`?"
QUESTION_BATCH = "Is the claimed product {key} exactly equal to `a` multiplied by `b`?"


def payloads(mode, limit=None):
    """Yield (request id, payload, {question name: answer key})."""
    answers = load_answers()
    pids = [p for s in ORDER for p in answers if PROBS[p]["stratum"] == s][:limit]
    for pid in pids:
        prob = PROBS[pid]
        keys = sorted({key for key, _ in answers[pid] if key is not None})
        if mode == "batch":
            state = {"setting": SETTING, "a": prob["a"], "b": prob["b"]}
            names = {f"c{i}": key for i, key in enumerate(keys)}
            yield pid, {"model": MODEL, "state": state, "questions": {
                n: {"type": "noul", "instructions": QUESTION_BATCH.format(key=key)} for n, key in names.items()}}, names
        else:
            for key in keys:
                state = {"setting": SETTING, "a": prob["a"], "b": prob["b"], "claimed_product": int(key)}
                yield f"{pid}|{key}", {"model": MODEL, "state": state, "questions": {
                    "correct": {"type": "noul", "instructions": QUESTION}}}, {"correct": key}


def call(payload, key, tries=6):
    body = json.dumps(payload).encode()
    for attempt in range(tries):
        req = urllib.request.Request(URL, data=body, method="POST", headers={
            "Authorization": f"Bearer {key}", "Content-Type": "application/json",
            "Accept": "application/json", "User-Agent": "bon-jev-verify/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:600]
            if e.code in (429, 500, 502, 503, 504) and attempt < tries - 1:
                time.sleep(min(60, 2 ** attempt * 2))
                continue
            raise SystemExit(f"HTTP {e.code} from TypeSafe: {detail}")  # a failed call is never an answer
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as e:
            if attempt < tries - 1:
                time.sleep(min(60, 2 ** attempt * 2))
                continue
            raise SystemExit(f"Network error reaching {URL}: {e}")


def secret_key():
    """typesafe_api_key from the git-ignored secrets.yaml at the repository root, if present."""
    path = ROOT / "secrets.yaml"
    if path.exists():
        for line in path.read_text().splitlines():
            name, _, value = line.partition(":")
            if name.strip() == "typesafe_api_key":
                return value.strip().strip("\"'") or None
    return None


def out_path(mode, vote=0):
    """Vote 0 is the original pass; repeat passes (same requests, Jev is not deterministic) get their own files."""
    return DATA / (f"jev_scores_{mode}.jsonl" if vote == 0 else f"jev_scores_{mode}_v{vote}.jsonl")


def collect(args):
    todo = list(payloads(args.mode, args.limit))
    if args.dry_run:
        chars = sum(len(json.dumps(p)) for _, p, _ in todo)
        print(f"mode {args.mode}: {len(todo)} requests, about {chars // 4:,} input tokens")
        print(json.dumps(todo[0][1], indent=1)[:900])
        return
    key = os.environ.get("TYPESAFE_API_KEY") or secret_key() or sys.exit(
        "Set TYPESAFE_API_KEY or put typesafe_api_key in secrets.yaml (git-ignored).")
    out = out_path(args.mode, args.vote)
    seen = {json.loads(l)["id"] for l in out.read_text().splitlines()} if out.exists() else set()
    with out.open("a") as f:
        for i, (rid, payload, names) in enumerate(todo, 1):
            if rid in seen:
                continue
            resp = call(payload, key)
            missing = set(payload["questions"]) - set(resp.get("answers", {}))
            if missing:
                raise SystemExit(f"{rid}: {len(missing)} questions unanswered")
            f.write(json.dumps({"id": rid, "pid": rid.split("|")[0], "model": resp.get("model"),
                                "usage": resp.get("usage"),
                                "scores": {names[n]: a["noul"] for n, a in resp["answers"].items()}}) + "\n")
            f.flush()
            if i % 50 == 0 or i == len(todo):
                print(f"{i}/{len(todo)} requests done", flush=True)


def analyse(args):
    answers = load_answers()
    score = {}
    for line in out_path(args.mode).read_text().splitlines():
        r = json.loads(line)
        for key, s in r["scores"].items():
            score[(r["pid"], key)] = 100 * float(s)
    Ns = np.array([1, 2, 4, 8, 16, 32, 64])
    rng = np.random.default_rng(0)
    per = {s: [] for s in ORDER}
    for pid, graded in answers.items():
        keys = {key for key, _ in graded if key is not None}
        if not all((pid, key) in score for key in keys):
            continue
        S = np.array([-1.0 if key is None else score[(pid, key)] for key, _ in graded])
        U = np.array([c for _, c in graded], float)
        pos, neg = S[U == 1], S[U == 0]
        auroc = float(np.mean(pos[:, None] > neg[None, :]) + 0.5 * np.mean(pos[:, None] == neg[None, :])) \
            if len(pos) and len(neg) else None
        per[PROBS[pid]["stratum"]].append({"curve": [bon_empirical(S, U, n, rng) for n in Ns], "auroc": auroc,
                                           "top_correct": float(U[S == S.max()].mean()), "S": S, "U": U})
    out = {}
    for name, items in {**per, "all": [x for v in per.values() for x in v]}.items():
        if not items:
            continue
        C = np.array([x["curve"] for x in items])
        boot = np.array([C[rng.integers(0, len(C), len(C))].mean(0) for _ in range(2000)])
        S_all, U_all = np.concatenate([x["S"] for x in items]), np.concatenate([x["U"] for x in items])
        aurocs = [x["auroc"] for x in items if x["auroc"] is not None]
        out[name] = {
            "problems": len(items), "N": Ns.tolist(), "bon_accuracy": C.mean(0).round(4).tolist(),
            "ci95": np.percentile(boot, [2.5, 97.5], axis=0).round(4).T.tolist(),
            "best_N": int(Ns[np.argmax(C.mean(0))]),
            "change_best_to_64": round(float(C[:, 6].mean() - C.mean(0).max()), 4),
            "change_8_to_64": round(float((C[:, 6] - C[:, 3]).mean()), 4),
            "change_8_to_64_ci95": np.percentile(boot[:, 6] - boot[:, 3], [2.5, 97.5]).round(4).tolist(),
            "within_problem_auroc_mean": round(float(np.mean(aurocs)), 4) if aurocs else None,
            "problems_where_top_score_is_wrong": int(np.sum([x["top_correct"] < 0.5 for x in items])),
            "predicted_pooled": plugin(S_all, U_all, Ns).round(4).tolist(),
            "distinct_score_values": int(len(np.unique(S_all))),
        }
        r = out[name]
        print(f"{name:9s} n={r['problems']:3d} A(N)={r['bon_accuracy']} best N={r['best_N']} "
              f"8->64 {r['change_8_to_64']:+.3f} {r['change_8_to_64_ci95']} AUROC={r['within_problem_auroc_mean']}")
    (ROOT / "results" / f"llm_full_mul_jev_{args.mode}.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["single", "batch"], default="single")
    ap.add_argument("--limit", type=int, help="only the first LIMIT problems (hardest first)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--analyse", action="store_true")
    ap.add_argument("--vote", type=int, default=0, help="repeat pass number; 0 is the original pass")
    args = ap.parse_args()
    analyse(args) if args.analyse else collect(args)
