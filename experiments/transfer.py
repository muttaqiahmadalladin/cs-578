"""Transfer test: does one generator's scored answers predict Best-of-N for another generator?

    python -m experiments.transfer score      # Jev on answers that have no score yet (resumes)
    python -m experiments.transfer analyse

Analysis fixed before scoring in data/transfer/PREREGISTRATION.md. Three generators (GPT Luna,
Terra, Sol) answered the same multiplication problems and trivia questions. Jev scores are
cached per distinct (problem, answer): an answer two generators share has one score, and each
problem's true answer is scored once whether or not any generator gave it.

Prediction for a target from a source, per problem: an answer is correct with the target's base
accuracy and then has the true answer's score; otherwise it takes the score of one of the
source's incorrect answers on that problem, in proportion to how often the source gave it (if
the source has none there, pooled over the source's other problems of the same stratum). The
curve is the finite-score formula. It is compared with the same formula on the target's own
scored answers. Writes results/transfer.json.
"""
import argparse
import json
import os
import sys
import threading
from argparse import Namespace
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from experiments.gpt_jev import TRIVIA_QUESTION, TRIVIA_SETTING, load
from experiments.jev_theory import finite_pool
from experiments.jev_verify import MODEL, QUESTION, SETTING, call, secret_key

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "transfer"
TASKS = {  # task -> generator -> (tag, saved answers per problem)
    "mul": {"Luna": ("gpt_luna_mul", 128), "Terra": ("gpt_terra_mul", 64), "Sol": ("gpt_sol_low_mul", 64)},
    "trivia": {"Luna": ("gpt_luna_trivia", 64), "Terra": ("gpt_terra_trivia", 64), "Sol": ("gpt_sol_low_trivia", 64)},
}
PRIMARY = [("Luna", "Terra"), ("Luna", "Sol")]
NS = [1, 2, 4, 8, 16, 32, 64]
TARGET_R = 64  # a target's base accuracy and own curve use its first 64 answers (Luna has 128 on multiplication)


def answers_of(task, tag, R):
    return load(Namespace(task=task, tag=tag, per_stratum=25, responses=R, digits=[4, 5]))


def true_key(task, prob):
    return str(prob["a"] * prob["b"]) if task == "mul" else prob["gold"]


def cache(task):
    """(pid, key) -> Jev score on 0-100, from Luna's original file and this experiment's file."""
    score = {}
    for path in (ROOT / "data" / TASKS[task]["Luna"][0] / "jev_scores_single.jsonl", OUT / f"jev_scores_{task}.jsonl"):
        if path.exists():
            for line in path.read_text().splitlines():
                r = json.loads(line)
                for key, s in r["scores"].items():
                    score.setdefault((r["pid"], key), 100 * float(s))  # the first score an answer got is kept
    return score


def score(args):
    key_ = os.environ.get("TYPESAFE_API_KEY") or secret_key() or sys.exit("Set TYPESAFE_API_KEY or secrets.yaml.")
    OUT.mkdir(parents=True, exist_ok=True)
    for task, gens in TASKS.items():
        have, want, probs = cache(task), set(), {}
        for tag, R in gens.values():
            ans, pr = answers_of(task, tag, R)
            probs.update(pr)
            want |= {(pid, k) for pid, g in ans.items() for k, _ in g if k is not None}
            want |= {(pid, true_key(task, pr[pid])) for pid in ans}
        todo = sorted(want - set(have))
        print(f"{task}: {len(want)} distinct answers, {len(todo)} to score", flush=True)
        if args.dry_run or not todo:
            continue

        def work(item, task=task, probs=probs):
            pid, key = item
            if task == "trivia":
                state, q = {"setting": TRIVIA_SETTING, "question": probs[pid]["question"], "proposed_answer": key}, TRIVIA_QUESTION
            else:
                state, q = {"setting": SETTING, "a": probs[pid]["a"], "b": probs[pid]["b"], "claimed_product": int(key)}, QUESTION
            resp = call({"model": MODEL, "state": state, "questions": {"correct": {"type": "noul", "instructions": q}}}, key_)
            return {"id": f"{pid}|{key}", "pid": pid, "model": resp.get("model"), "usage": resp.get("usage"),
                    "scores": {key: resp["answers"]["correct"]["noul"]}}

        lock = threading.Lock()
        with ThreadPoolExecutor(args.workers) as ex, (OUT / f"jev_scores_{task}.jsonl").open("a") as f:
            for i, rec in enumerate(ex.map(work, todo), 1):
                with lock:
                    f.write(json.dumps(rec) + "\n")
                    f.flush()
                if i % 200 == 0 or i == len(todo):
                    print(f"  {i}/{len(todo)} done", flush=True)


def formula(scores, weights, correct, ns=NS):
    """Exact Best-of-N accuracy for IID draws from a weighted set of (score, correct) points."""
    S, w, U = np.asarray(scores, float), np.asarray(weights, float), np.asarray(correct, float)
    levels = np.unique(S)
    p = np.array([w[S == v].sum() for v in levels])
    c = np.array([(w * U)[S == v].sum() for v in levels])
    m = np.divide(c, p, out=np.zeros_like(p), where=p > 0)
    F = np.cumsum(p) / p.sum()
    F0 = np.concatenate([[0.0], F[:-1]])
    return np.array([float(np.sum(m * (F ** n - F0 ** n))) for n in ns])


def wrong_points(graded, sc, pid):
    """Score -> count over a generator's incorrect answers to one problem (unparsed answers score -1)."""
    out = Counter()
    for k, c in graded:
        if not c:
            out[-1.0 if k is None else sc[(pid, k)]] += 1
    return out


def boot_mean(d, draws=4000, seed=0):
    rng = np.random.default_rng(seed)
    d = np.asarray(d, float)
    return [round(float(x), 4) for x in np.percentile(d[rng.integers(0, len(d), (draws, len(d)))].mean(1), [2.5, 97.5])]


def boot_corr(x, y, draws=4000, seed=0):
    """Correlation with a percentile interval; resamples in which either side is constant are dropped and counted."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or x.std() == 0 or y.std() == 0:
        return {"r": None, "ci95": None, "problems": len(x), "resamples_dropped": None}
    rng = np.random.default_rng(seed)
    rs, dropped = [], 0
    for _ in range(draws):
        i = rng.integers(0, len(x), len(x))
        if x[i].std() == 0 or y[i].std() == 0:
            dropped += 1
            continue
        rs.append(np.corrcoef(x[i], y[i])[0, 1])
    return {"r": round(float(np.corrcoef(x, y)[0, 1]), 4), "ci95": [round(float(v), 4) for v in np.percentile(rs, [2.5, 97.5])],
            "problems": len(x), "resamples_dropped": dropped}


def analyse(_args):
    out = {"N": NS, "primary_pairs": PRIMARY,
           "note": "errors are against the formula on the target's own answers; the finite-pool curve is shown alongside"}
    for task, gens in TASKS.items():
        sc = cache(task)
        data, probs = {}, {}
        for g, (tag, R) in gens.items():
            data[g], pr = answers_of(task, tag, R)
            probs.update(pr)
        pids = sorted(set.intersection(*(set(d) for d in data.values())))
        missing = [(p, k) for g in gens for p in pids for k, _ in data[g][p] if k is not None and (p, k) not in sc]
        missing += [p for p in pids if (p, true_key(task, probs[p])) not in sc]
        if missing:
            sys.exit(f"{task}: {len(missing)} answers have no Jev score; run `score` first")
        strata = sorted({probs[p]["stratum"] for p in pids})
        res = {"problems": len(pids), "generators": {}, "pairs": {}}

        own, base, wrong, pool, fin = {}, {}, {}, {}, {}
        for g in gens:
            own[g], base[g], wrong[g], fin[g] = {}, {}, {}, {}
            pool[g] = {s: Counter() for s in strata}
            for p in pids:
                full, tgt = data[g][p], data[g][p][:TARGET_R]
                S = np.array([-1.0 if k is None else sc[(p, k)] for k, _ in tgt])
                U = np.array([c for _, c in tgt], float)
                base[g][p] = float(U.mean())
                own[g][p] = formula(S, np.ones(len(S)), U)
                fin[g][p] = np.array([finite_pool(S, U, n) for n in NS])
                wrong[g][p] = wrong_points(full, sc, p)  # a source uses every saved answer
                pool[g][probs[p]["stratum"]].update(wrong[g][p])
            b = np.array([base[g][p] for p in pids])
            res["generators"][g] = {
                "base_accuracy": round(float(b.mean()), 4),
                "by_stratum": {s: round(float(np.mean([base[g][p] for p in pids if probs[p]["stratum"] == s])), 4) for s in strata},
                "problems_all_correct": int((b == 1).sum()), "problems_none_correct": int((b == 0).sum()),
                "own_formula_curve": np.mean([own[g][p] for p in pids], axis=0).round(4).tolist(),
                "own_finite_pool_curve": np.mean([fin[g][p] for p in pids], axis=0).round(4).tolist(),
            }

        def predict(src, tgt, p):
            pi, t = base[tgt][p], sc[(p, true_key(task, probs[p]))]
            w = wrong[src][p] or pool[src][probs[p]["stratum"]]
            if pi == 1 or not w:
                return np.full(len(NS), pi), False
            tot = sum(w.values())
            S = [t] + list(w)
            W = [pi] + [(1 - pi) * n / tot for n in w.values()]
            return formula(S, W, [1] + [0] * len(w)), not wrong[src][p]

        # check: a generator predicting itself reproduces its own formula curve wherever it has both kinds of answer
        # and gave all 64 of the answers the source side uses (Luna's 128 multiplication answers differ from its first 64)
        worst = 0.0
        for g, (_, R) in gens.items():
            if R != TARGET_R:
                continue
            for p in pids:
                if 0 < base[g][p] < 1:
                    worst = max(worst, float(np.abs(predict(g, g, p)[0] - own[g][p]).max()))
        res["check_self_prediction_max_error"] = round(worst, 10)

        i8, i64 = NS.index(8), NS.index(64)
        for src in gens:
            for tgt in gens:
                if src == tgt:
                    continue
                P, fallback = zip(*(predict(src, tgt, p) for p in pids))
                P = np.array(P)
                O = np.array([own[tgt][p] for p in pids])
                B = np.array([[base[tgt][p]] * len(NS) for p in pids])
                mixed = np.array([0 < base[tgt][p] < 1 for p in pids])
                # share of the target's incorrect answers (by count) that the source also gave to the same problem
                tw = Counter(); shared = 0; total = 0
                for p in pids:
                    src_keys = {k for k, c in data[src][p] if not c}
                    for k, c in data[tgt][p][:TARGET_R]:
                        if not c:
                            total += 1
                            shared += k in src_keys
                r = {"primary": [src, tgt] in [list(x) for x in PRIMARY],
                     "predicted_curve": P.mean(0).round(4).tolist(), "own_formula_curve": O.mean(0).round(4).tolist(),
                     "own_finite_pool_curve": np.mean([fin[tgt][p] for p in pids], axis=0).round(4).tolist(),
                     "problems_using_stratum_fallback": int(sum(fallback)),
                     "target_incorrect_answers_also_given_by_source": round(shared / total, 4) if total else None,
                     "T1": {}, "by_stratum": {}}
                for name, i in (("N=8", i8), ("N=64", i64)):
                    e_pred, e_base = np.abs(P[:, i] - O[:, i]), np.abs(B[:, i] - O[:, i])
                    r["T1"][name] = {"mae_transfer": round(float(e_pred.mean()), 4), "mae_no_change": round(float(e_base.mean()), 4),
                                     "difference": round(float((e_pred - e_base).mean()), 4), "ci95": boot_mean(e_pred - e_base),
                                     "sensitivity_problems_with_both_kinds": {
                                         "problems": int(mixed.sum()),
                                         "mae_transfer": round(float(e_pred[mixed].mean()), 4) if mixed.any() else None,
                                         "mae_no_change": round(float(e_base[mixed].mean()), 4) if mixed.any() else None,
                                         "ci95": boot_mean((e_pred - e_base)[mixed]) if mixed.sum() > 1 else None}}
                dp, do = P[:, i64] - P[:, 0], O[:, i64] - O[:, 0]
                r["T2"] = {"all_problems": boot_corr(dp, do), "sensitivity_problems_with_both_kinds": boot_corr(dp[mixed], do[mixed])}
                for s in strata:
                    m = np.array([probs[p]["stratum"] == s for p in pids])
                    r["by_stratum"][s] = {"base": round(float(B[m, 0].mean()), 4),
                                          "predicted_change_1_to_64": round(float(dp[m].mean()), 4),
                                          "own_change_1_to_64": round(float(do[m].mean()), 4)}
                res["pairs"][f"{src} -> {tgt}"] = r
        out[task] = res

        print(f"\n== {task}: {len(pids)} problems; self-prediction check, max error {worst:.2e}")
        for g, v in res["generators"].items():
            print(f"  {g:5s} base {v['base_accuracy']:.3f}  own formula {v['own_formula_curve']}  finite pool {v['own_finite_pool_curve']}")
        for name, r in res["pairs"].items():
            if r["primary"]:
                print(f"  {name}: predicted {r['predicted_curve']}")
                print(f"      overlap of incorrect answers {r['target_incorrect_answers_also_given_by_source']}, fallback on {r['problems_using_stratum_fallback']} problems")
                for k, t in r["T1"].items():
                    print(f"      T1 {k}: transfer MAE {t['mae_transfer']:.4f} vs no-change {t['mae_no_change']:.4f}, difference {t['difference']:+.4f} {t['ci95']}"
                          f" | both kinds ({t['sensitivity_problems_with_both_kinds']['problems']}): {t['sensitivity_problems_with_both_kinds']['ci95']}")
                print(f"      T2: {r['T2']['all_problems']} | both kinds: {r['T2']['sensitivity_problems_with_both_kinds']}")
    (ROOT / "results" / "transfer.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["score", "analyse"])
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    {"score": score, "analyse": analyse}[args.command](args)
