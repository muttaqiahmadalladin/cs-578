"""Verifier votes for the full multiplication run, most informative first.

    python -m experiments.score_priority            # collect votes
    python -m experiments.score_priority --analyse  # curves from the votes saved so far

Only problems with all 64 answers are scored. Votes are collected in rounds
(vote 0 for every distinct answer, then vote 1, ...), hardest problems first,
so an interrupted run still leaves a usable k-vote verifier. Job ids and the
output file match experiments.llm_run, which reuses these votes.
"""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from experiments.llm_run import bon_empirical, plugin
from llm.agy import run_jobs
from llm.tasks import Multiplication, parse_int

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "full_mul"
R = 64
task = Multiplication(34)
PROBS = {p["pid"]: p for p in task.problems()}
ORDER = ["7 digits", "6 digits", "5 digits"]


def vote_id(pid, key, k):
    return f"{pid}_v{hashlib.sha1(key.encode()).hexdigest()[:12]}_k{k}"


def load_answers():
    """pid -> list of (answer key, correct) for problems with all R answers."""
    gens = defaultdict(list)
    for line in (DATA / "generations.jsonl").read_text().splitlines():
        r = json.loads(line)
        if "error" not in r:
            gens[r["pid"]].append(r)
    out = {}
    for pid, rs in gens.items():
        if len(rs) >= R:
            rs = sorted(rs, key=lambda r: int(r["id"].rsplit("_r", 1)[1]))[:R]
            out[pid] = task.grade([(PROBS[pid], r["response"]) for r in rs])
    return out


def collect(args):
    answers = load_answers()
    jobs = []
    for k in range(args.votes):
        for stratum in ORDER:
            for pid, graded in answers.items():
                if PROBS[pid]["stratum"] != stratum:
                    continue
                for key in sorted({key for key, _ in graded if key is not None}):
                    jobs.append({"id": vote_id(pid, key, k), "pid": pid, "key": key,
                                 "prompt": task.verify_prompt(PROBS[pid], key)})
    print(f"{len(jobs)} votes wanted", flush=True)
    run_jobs(jobs, args.model, DATA / "verifications_votes.jsonl", args.workers, args.rate)


def analyse(args):
    answers = load_answers()
    votes = defaultdict(dict)
    for line in (DATA / "verifications_votes.jsonl").read_text().splitlines():
        r = json.loads(line)
        if "error" in r:
            continue
        s = parse_int(r["response"])
        if s is not None:
            votes[(r["pid"], r["key"])][int(r["id"].rsplit("_k", 1)[1])] = float(np.clip(s, 0, 100))
    Ns = np.array([1, 2, 4, 8, 16, 32, 64])
    rng = np.random.default_rng(0)
    out = {}
    for k in args.k:
        per = defaultdict(list)
        for pid, graded in answers.items():
            keys = {key for key, _ in graded if key is not None}
            if not all(all(j in votes[(pid, key)] for j in range(k)) for key in keys):
                continue  # this problem does not have k votes on every answer yet
            S = np.array([-1.0 if key is None else np.mean([votes[(pid, key)][j] for j in range(k)])
                          for key, _ in graded])
            U = np.array([c for _, c in graded], float)
            top = S == S.max()
            per[PROBS[pid]["stratum"]].append({
                "pid": pid, "curve": [bon_empirical(S, U, n, rng) for n in Ns],
                "limit": float(U[top].mean()), "plugin": plugin(S, U, Ns).tolist(),
                "S": S, "U": U,
            })
        res = {}
        groups = {**per, "all": [x for v in per.values() for x in v]}
        for name, items in groups.items():
            if not items:
                continue
            C = np.array([x["curve"] for x in items])
            boot = np.array([C[rng.integers(0, len(C), len(C))].mean(0) for _ in range(2000)])
            S_all = np.concatenate([x["S"] for x in items])
            U_all = np.concatenate([x["U"] for x in items])
            res[name] = {
                "problems": len(items), "N": Ns.tolist(),
                "bon_accuracy": C.mean(0).round(4).tolist(),
                "ci95": np.percentile(boot, [2.5, 97.5], axis=0).round(4).T.tolist(),
                "predicted_pooled": plugin(S_all, U_all, Ns).round(4).tolist(),
                "limit_N_to_infinity": round(float(np.mean([x["limit"] for x in items])), 4),
                "problems_declining_8_to_64": int(np.sum(C[:, 3] - C[:, 6] > 0.02)),
                "problems_where_top_score_is_wrong": int(np.sum([x["limit"] < 0.5 for x in items])),
                "best_N": int(Ns[np.argmax(C.mean(0))]),
                # Paired change over problems; negative means more sampling hurt.
                "change_16_to_64": round(float((C[:, 6] - C[:, 4]).mean()), 4),
                "change_16_to_64_ci95": np.percentile((boot[:, 6] - boot[:, 4]), [2.5, 97.5]).round(4).tolist(),
                "change_32_to_64": round(float((C[:, 6] - C[:, 5]).mean()), 4),
                "change_32_to_64_ci95": np.percentile((boot[:, 6] - boot[:, 5]), [2.5, 97.5]).round(4).tolist(),
                "problems_lower_at_64_than_32": int(np.sum(C[:, 5] - C[:, 6] > 0.02)),
                "problems_higher_at_64_than_32": int(np.sum(C[:, 6] - C[:, 5] > 0.02)),
                "change_8_to_64": round(float((C[:, 6] - C[:, 3]).mean()), 4),
                "change_8_to_64_ci95": np.percentile((boot[:, 6] - boot[:, 3]), [2.5, 97.5]).round(4).tolist(),
            }
        out[f"{k}_votes"] = res
    (ROOT / "results" / "llm_full_mul.json").write_text(json.dumps(out, indent=2))
    for k, res in out.items():
        print(k)
        for name in ORDER + ["all"]:
            if name in res:
                r = res[name]
                print(f"  {name:9s} n={r['problems']:3d} A(N)={r['bon_accuracy']} limit={r['limit_N_to_infinity']} "
                      f"declining={r['problems_declining_8_to_64']} best N={r['best_N']} "
                      f"change 8->64 {r['change_8_to_64']:+.3f} {r['change_8_to_64_ci95']}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--analyse", action="store_true")
    ap.add_argument("--votes", type=int, default=5)
    ap.add_argument("--k", type=int, nargs="+", default=[1, 3, 5])
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--rate", type=float, default=120)
    ap.add_argument("--model", default="gemini-3.8-flash-low")
    args = ap.parse_args()
    analyse(args) if args.analyse else collect(args)
