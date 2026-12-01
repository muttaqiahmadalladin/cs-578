"""Real-LLM Best-of-N experiment through the Antigravity CLI.

    python -m experiments.llm_run --tag math_probe --task math500 --responses 3

Pipeline: generate R independent responses per problem -> grade each against the
exact answer -> score each distinct (problem, answer) once with the verifier ->
measure BoN accuracy for N <= R and compare with finite-score predictions.
The verifier score is cached per distinct answer, i.e. S is a function of the
response, which keeps (S, U) pairs IID across responses of one problem.
"""
import argparse
import hashlib
import json
from collections import defaultdict
from math import comb
from pathlib import Path

import numpy as np

from bon import FiniteVerifier
from llm.agy import run_jobs
from llm.tasks import TASKS, parse_int

ROOT = Path(__file__).resolve().parent.parent


def generate(args, problems, *, accept_response=None):
    data = ROOT / "data" / args.tag
    gen_jobs = [
        {"id": f"{p['pid']}_r{k}", "pid": p["pid"], "prompt": p["gen_prompt"]}
        for p in problems for k in range(args.responses)
    ]
    print(f"generation: {len(gen_jobs)} calls to {args.generator}", flush=True)
    gens = run_jobs(gen_jobs, args.generator, data / "generations.jsonl", args.workers, args.rate,
                    accept_response=accept_response)
    return gens, len(gen_jobs)


def single_turn(row):
    return row.get("num_turns") == 1


def collect(args):
    data = ROOT / "data" / args.tag
    task = TASKS[args.task](args.per_stratum)
    problems = task.problems()
    by_pid = {p["pid"]: p for p in problems}
    gens, gen_target = generate(args, problems)
    graded = task.grade([(by_pid[g["pid"]], g["response"]) for g in gens])

    distinct = sorted({(g["pid"], key) for g, (key, _) in zip(gens, graded) if key is not None})
    # Each distinct answer gets `votes` independent verifier calls; its score is their mean.
    # A single call returns almost only 0 or 100, which leaves no score tail to study.
    ver_jobs = [
        {"id": f"{pid}_v{hashlib.sha1(key.encode()).hexdigest()[:12]}_k{k}", "pid": pid, "key": key,
         "prompt": task.verify_prompt(by_pid[pid], key)}
        for pid, key in distinct for k in range(args.votes)
    ]
    print(f"verification: {len(distinct)} distinct answers x {args.votes} votes by {args.verifier}", flush=True)
    vers = run_jobs(ver_jobs, args.verifier, data / "verifications_votes.jsonl", args.workers, args.rate)
    votes = defaultdict(list)
    for v in vers:
        s = parse_int(v["response"])
        if s is not None:
            votes[(v["pid"], v["key"])].append(float(np.clip(s, 0, 100)))
    score = {k: float(np.mean(v)) for k, v in votes.items()}
    single_votes = [x for v in votes.values() for x in v]

    rows = []
    for g, (key, correct) in zip(gens, graded):
        s = score.get((g["pid"], key)) if key is not None else None
        rows.append({
            "pid": g["pid"], "stratum": by_pid[g["pid"]]["stratum"], "y": key, "correct": bool(correct),
            # Unparseable answers or scores get the lowest score: never preferred.
            "score": -1.0 if s is None else s,
        })
    meta = {
        "task": args.task, "generator": args.generator, "verifier": args.verifier,
        "calls": len(gens) + len(vers), "calls_expected": gen_target + len(ver_jobs),
        "calls_with_extra_turns": sum(r.get("num_turns") != 1 for r in gens + vers),
        "total_tokens": sum(r.get("usage", {}).get("total_tokens", 0) for r in gens + vers),
        "votes_per_answer": args.votes,
        "single_vote_values": {str(int(k)): int(n) for k, n in sorted(
            zip(*np.unique(single_votes, return_counts=True)))},
        "unparsed_answers": sum(r["y"] is None for r in rows),
        "unparsed_scores": sum(r["score"] == -1 and r["y"] is not None for r in rows),
    }
    (data / "rows.json").write_text(json.dumps(rows))
    return rows, meta


def bon_empirical(S, U, N, rng, draws=4000):
    """BoN accuracy for one problem: N responses drawn without replacement, random ties."""
    R = len(S)
    S = np.unique(S, return_inverse=True)[1].astype(float)  # dense ranks, so the tie-break jitter is safe
    idx = np.argsort(rng.random((draws, R)), axis=1)[:, :N]
    key = S[idx] + rng.random((draws, N)) * 0.5
    pick = idx[np.arange(draws), np.argmax(key, axis=1)]
    return U[pick].mean()


def finite_pool(S, U, N):
    """Exact BoN accuracy when drawing N saved answers without replacement."""
    levels = np.unique(S)
    counts = np.array([(S == value).sum() for value in levels])
    correctness = np.array([U[S == value].mean() for value in levels])
    cumulative = np.cumsum(counts)
    # Count draws whose top score is each level, then average over ties at that level.
    total = sum(m * (comb(int(upper), N) - comb(int(upper - count), N))
                for m, upper, count in zip(correctness, cumulative, counts))
    return total / comb(len(S), N)


def plugin(S, U, N):
    """Finite-score formula applied to the empirical (score, correct) pairs."""
    levels = np.unique(S)
    p = np.array([(S == v).mean() for v in levels])
    m = np.array([U[S == v].mean() for v in levels])
    return FiniteVerifier(levels.astype(float), p, m).accuracy(N)


def analyse(rows, args):
    rng = np.random.default_rng(0)
    Ns = np.array([n for n in (1, 2, 4, 8, 16, 32, 64) if n <= args.responses])
    groups = defaultdict(list)
    for r in rows:
        groups[r["pid"]].append(r)
    emp, pred_within = [], []
    for g in groups.values():
        S = np.array([r["score"] for r in g], float)
        U = np.array([r["correct"] for r in g], float)
        emp.append([bon_empirical(S, U, n, rng) for n in Ns])
        pred_within.append(plugin(S, U, Ns))
    emp, pred_within = np.array(emp), np.array(pred_within)
    S_all = np.array([r["score"] for r in rows], float)
    U_all = np.array([r["correct"] for r in rows], float)
    boot = np.array([emp[rng.integers(0, len(emp), len(emp))].mean(0) for _ in range(2000)])
    S_bin = np.where(S_all < 0, -1, np.round(S_all / 20) * 20)
    levels = np.unique(S_bin)
    out = {
        "problems": len(groups), "responses_per_problem": args.responses, "N": Ns.tolist(),
        "bon_accuracy": emp.mean(0).round(4).tolist(),
        "bon_accuracy_ci95": np.percentile(boot, [2.5, 97.5], axis=0).round(4).T.tolist(),
        "predicted_within_prompt": pred_within.mean(0).round(4).tolist(),
        "predicted_pooled": plugin(S_all, U_all, Ns).round(4).tolist(),
        "distinct_scores_per_problem_mean": float(np.mean([len({r["score"] for r in g}) for g in groups.values()])),
        "distinct_answers_per_problem_mean": float(np.mean([len({r["y"] for r in g}) for g in groups.values()])),
        "score_table": [
            {"score_bin": int(v), "share": round(float((S_bin == v).mean()), 4),
             "P(correct)": round(float(U_all[S_bin == v].mean()), 4), "n": int((S_bin == v).sum())}
            for v in levels
        ],
        "accuracy_by_stratum": {
            d: round(float(np.mean([r["correct"] for r in rows if r["stratum"] == d])), 4)
            for d in sorted({r["stratum"] for r in rows})
        },
        "problems_all_correct": int(sum(all(r["correct"] for r in g) for g in groups.values())),
        "problems_all_wrong": int(sum(not any(r["correct"] for r in g) for g in groups.values())),
    }
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--task", choices=sorted(TASKS), required=True)
    ap.add_argument("--per-stratum", type=int, default=None,
                    help="problems per difficulty stratum (math500: default all)")
    ap.add_argument("--responses", type=int, default=16)
    ap.add_argument("--votes", type=int, default=5, help="verifier calls per distinct answer")
    ap.add_argument("--rate", type=float, default=60, help="maximum calls started per minute")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--generator", default="gemini-3.8-flash-low")
    ap.add_argument("--verifier", default="gemini-3.8-flash-low")
    ap.add_argument("--generate-only", action="store_true", help="save generations without scoring or analysis")
    args = ap.parse_args()
    if args.generate_only:
        gens, target = generate(args, TASKS[args.task](args.per_stratum).problems(),
                                accept_response=single_turn)
        print(f"saved {len(gens)} of {target} generation calls", flush=True)
        raise SystemExit(0 if len(gens) == target else 1)
    rows, meta = collect(args)
    out = {**meta, **analyse(rows, args)}
    res = ROOT / "results" / f"llm_{args.tag}.json"
    res.write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
