"""Verifier votes for the full multiplication run, most informative first.

    python -m experiments.score_priority            # collect votes
    python -m experiments.score_priority --analyse  # curves from the votes saved so far

Only problems with all requested answers are scored. Votes are collected in rounds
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

from experiments.llm_run import bon_empirical, finite_pool, plugin
from llm.agy import run_jobs
from llm.tasks import Multiplication, parse_int

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "full_mul"
task = Multiplication(34)
PROBS = {p["pid"]: p for p in task.problems()}
ORDER = ["7 digits", "6 digits", "5 digits"]


def vote_id(pid, key, k):
    return f"{pid}_v{hashlib.sha1(key.encode()).hexdigest()[:12]}_k{k}"


def load_answers(responses=64):
    """pid -> list of (answer key, correct) for complete candidate pools."""
    gens = defaultdict(dict)
    expected = {
        f"{pid}_r{i}": (pid, i) for pid in PROBS for i in range(responses)
    }
    for line in (DATA / "generations.jsonl").read_text().splitlines():
        r = json.loads(line)
        if "error" in r or r["id"] not in expected:
            continue
        pid, i = expected[r["id"]]
        if r["pid"] != pid or (responses == 128 and r.get("num_turns") != 1):
            continue
        gens[pid][i] = r["response"]
    out = {}
    for pid, rs in gens.items():
        if len(rs) == responses:
            out[pid] = task.grade([(PROBS[pid], rs[i]) for i in range(responses)])
    return out


def usable_vote(record):
    return record.get("num_turns") == 1 and parse_int(record.get("response")) is not None


def collect(args):
    answers = load_answers(args.responses)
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
    options = {"accept_response": usable_vote} if args.responses == 128 else {}
    run_jobs(jobs, args.model, DATA / "verifications_votes.jsonl", args.workers, args.rate, **options)


def analyse(args):
    answers = load_answers(args.responses)
    votes = defaultdict(dict)
    expected = {
        vote_id(pid, key, k): (pid, key, k)
        for pid, graded in answers.items()
        for key in {key for key, _ in graded if key is not None}
        for k in range(max(args.k))
    }
    for line in (DATA / "verifications_votes.jsonl").read_text().splitlines():
        r = json.loads(line)
        if "error" in r or r["id"] not in expected:
            continue
        pid, key, k = expected[r["id"]]
        if (pid, key) != (r["pid"], r["key"]):
            continue
        if args.responses == 128 and not usable_vote(r):
            continue
        s = parse_int(r["response"])
        if s is not None:
            votes[(pid, key)][k] = float(np.clip(s, 0, 100))
    Ns = 2 ** np.arange(args.responses.bit_length())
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
            if args.responses == 128:
                curve = [finite_pool(S, U, int(n)) for n in Ns]
            else:
                curve = [bon_empirical(S, U, n, rng) for n in Ns]
            per[PROBS[pid]["stratum"]].append({
                "pid": pid, "curve": curve,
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
            average = C.mean(0)
            best = average.round(12) if args.responses == 128 else average
            S_all = np.concatenate([x["S"] for x in items])
            U_all = np.concatenate([x["U"] for x in items])
            res[name] = {
                "problems": len(items), "N": Ns.tolist(),
                "bon_accuracy": average.round(4).tolist(),
                "ci95": np.percentile(boot, [2.5, 97.5], axis=0).round(4).T.tolist(),
                "predicted_pooled": plugin(S_all, U_all, Ns).round(4).tolist(),
                "limit_N_to_infinity": round(float(np.mean([x["limit"] for x in items])), 4),
                "problems_declining_8_to_64": int(np.sum(C[:, 3] - C[:, 6] > 0.02)),
                "problems_where_top_score_is_wrong": int(np.sum([x["limit"] < 0.5 for x in items])),
                "best_N": int(Ns[np.argmax(best)]),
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
            if args.responses == 128:
                res[name]["change_64_to_128"] = round(float((C[:, 7] - C[:, 6]).mean()), 4)
                res[name]["change_64_to_128_ci95"] = np.percentile(
                    boot[:, 7] - boot[:, 6], [2.5, 97.5]
                ).round(4).tolist()
        out[f"{k}_votes"] = res
    if args.responses == 128 and not any(out.values()):
        raise SystemExit("No complete 128-answer pools have the requested verifier votes.")
    suffix = "_n128" if args.responses == 128 else ""
    (ROOT / "results" / f"llm_full_mul{suffix}.json").write_text(json.dumps(out, indent=2))
    change = "64_to_128" if args.responses == 128 else "8_to_64"
    for k, res in out.items():
        print(k)
        for name in ORDER + ["all"]:
            if name in res:
                r = res[name]
                print(f"  {name:9s} n={r['problems']:3d} A(N)={r['bon_accuracy']} limit={r['limit_N_to_infinity']} "
                      f"declining={r['problems_declining_8_to_64']} best N={r['best_N']} "
                      f"change {change.replace('_to_', '->')} {r[f'change_{change}']:+.3f} "
                      f"{r[f'change_{change}_ci95']}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--analyse", action="store_true")
    ap.add_argument("--responses", type=int, choices=(64, 128), default=64)
    ap.add_argument("--votes", type=int, default=5)
    ap.add_argument("--k", type=int, nargs="+", default=[1, 3, 5])
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--rate", type=float, default=120)
    ap.add_argument("--model", default="gemini-3.8-flash-low")
    args = ap.parse_args()
    analyse(args) if args.analyse else collect(args)
