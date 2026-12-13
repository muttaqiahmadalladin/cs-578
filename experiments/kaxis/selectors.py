"""Answer selectors on a drawn set of answers, vectorised over draws, with exact tie handling.

Every selector takes
    C  (B, D) copies of each distinct parsed answer in each of B draws (0 = not drawn),
    u  (D,)   1 if that distinct answer is correct,
    s  (D,)   its k-call score (the sum of k calls; the same ranking as the mean),
and returns (B,) expected accuracy, the tie-break averaged out exactly. Unparsed answers are
never selected; a draw with no parsed answer scores 0. Best-of-N breaks top-score ties in one
of three ways:
    drawn     uniformly over the drawn copies (the paper's rule; a tie becomes a random-ballot vote)
    distinct  uniformly over the distinct answers in the top tier (removes the vote)
    mode      the most frequent answer in the top tier, then uniformly
"""
from __future__ import annotations

import numpy as np

NEG = -np.inf


def top_mask(values, present, atol=1e-9):
    v = np.where(present, values, NEG)
    m = v.max(1, keepdims=True)
    return present & np.isclose(v, m, rtol=0.0, atol=atol) & np.isfinite(m)


def pick(mask, weights, u):
    w = mask * weights
    tot = w.sum(1)
    return np.where(tot > 0, (w * u).sum(1) / np.where(tot > 0, tot, 1.0), 0.0)


def _b(s, C):
    return np.broadcast_to(np.asarray(s, float), C.shape)


def plurality(C, u, s=None):
    present = C > 0
    return pick(top_mask(C, present), 1.0, u)


def uniform_distinct(C, u, s=None):
    present = C > 0
    return pick(present, 1.0, u)


def bon_drawn(C, u, s):
    present = C > 0
    return pick(top_mask(_b(s, C), present), C, u)


def bon_distinct(C, u, s):
    present = C > 0
    return pick(top_mask(_b(s, C), present), 1.0, u)


def bon_mode(C, u, s):
    present = C > 0
    T = top_mask(_b(s, C), present)
    return pick(top_mask(C, T), 1.0, u)


def score_weighted(C, u, s):
    """Sum of scores over the drawn copies (copies times score), ties uniformly over distinct answers."""
    present = C > 0
    return pick(top_mask(C * _b(s, C), present), 1.0, u)


def combined(C, u, z, lam):
    """argmax of log(copies) + lam * z, z the log likelihood ratio of the score (Bayes form).

    lam = 0 is plurality; lam = inf ranks by z first and breaks ties by copies (mode tie-break)."""
    present = C > 0
    if np.isinf(lam):
        T = top_mask(_b(z, C), present)
        return pick(top_mask(C, T), 1.0, u)
    vals = np.log(np.where(present, C, 1.0)) + lam * _b(z, C)
    return pick(top_mask(vals, present, atol=1e-7), 1.0, u)


def pass_at_n(C, u, s=None):
    return ((C > 0) & (u > 0)).any(1).astype(float)


def decompose(C, u, s, tie="drawn"):
    """Theorem part (a): A = W + tau * V for Best-of-N on these draws.

    W   the top tier holds only correct answers (an outright win),
    tau the top tier holds correct and wrong answers (a tie that matters),
    V   given such a tie, the chance the tie-break picks a correct answer
        (drawn: the correct copies' share of the tier, a random-ballot vote; distinct: their share of
        distinct answers in the tier).
    Returns (W, tau, tau*V) arrays, so A = W + tau*V holds draw by draw."""
    present = C > 0
    T = top_mask(_b(s, C), present)
    has_c = (T & (u > 0)).any(1)
    has_w = (T & (u == 0)).any(1)
    W = (has_c & ~has_w).astype(float)
    tau = (has_c & has_w).astype(float)
    weights = C if tie == "drawn" else 1.0
    TV = tau * pick(T, weights, u)
    return W, tau, TV


SELECTORS = {
    "plurality": plurality,
    "uniform over distinct answers": uniform_distinct,
    "Best-of-N, ties over drawn copies": bon_drawn,
    "Best-of-N, ties over distinct answers": bon_distinct,
    "Best-of-N, ties to the most frequent": bon_mode,
    "score-weighted vote": score_weighted,
}
SCORE_FREE = {"plurality", "uniform over distinct answers"}


# ---------------------------------------------------------------------------------------------
# Draws


def draws(pool, N, B, rng):
    """(B', D) copy counts for N answers drawn without replacement; the whole pool is one exact row."""
    D = len(pool.keys)
    if N >= pool.size:
        return pool.counts[None, :].copy()
    idx = np.argsort(rng.random((B, pool.size)), axis=1)[:, :N]
    rows = pool.draw_index[idx]
    C = np.zeros((B, D))
    for d in range(D):
        C[:, d] = (rows == d).sum(1)
    return C


# ---------------------------------------------------------------------------------------------
# Log likelihood ratio of a k-call mean score, fitted on training problems


BINS = 11


def score_bin(mean_score):
    return np.clip(np.round(np.asarray(mean_score, float) / 10.0), 0, BINS - 1).astype(int)


def fit_loglr(means, correct, alpha=0.5):
    """log P(bin | correct) - log P(bin | wrong), with add-alpha smoothing; means in 0-100."""
    b = score_bin(means)
    correct = np.asarray(correct) > 0
    hc = np.bincount(b[correct], minlength=BINS) + alpha
    hw = np.bincount(b[~correct], minlength=BINS) + alpha
    return np.log(hc / hc.sum()) - np.log(hw / hw.sum())


def fit_loglr_monotone(means, correct, alpha=0.5):
    """Post hoc (added after seeing the first results): a log likelihood ratio that can only rise
    with the score. P(correct | bin) is smoothed with alpha pseudo-counts per class, made
    non-decreasing by weighted pool-adjacent-violators, and turned into
    logit P(correct | bin) - logit P(correct). Empty bins borrow from their neighbours through the
    pooling, so a nearly empty bin can no longer count as strong evidence either way."""
    b = score_bin(means)
    correct = np.asarray(correct) > 0
    nc = np.bincount(b[correct], minlength=BINS).astype(float)
    nw = np.bincount(b[~correct], minlength=BINS).astype(float)
    n = nc + nw
    p = (nc + alpha) / (n + 2 * alpha)
    w = n + 2 * alpha
    blocks = []                      # [value, weight, size]
    for v, wt in zip(p, w):
        blocks.append([v, wt, 1])
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            v2, w2, s2 = blocks.pop()
            v1, w1, s1 = blocks.pop()
            blocks.append([(v1 * w1 + v2 * w2) / (w1 + w2), w1 + w2, s1 + s2])
    iso = np.concatenate([[v] * s for v, _, s in blocks])
    base = (nc.sum() + alpha) / (n.sum() + 2 * alpha)
    logit = lambda x: np.log(x) - np.log1p(-x)
    return logit(np.clip(iso, 1e-6, 1 - 1e-6)) - logit(base)


def spearman(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3:
        return None
    rank = lambda a: _avg_rank(a)
    rx, ry = rank(x), rank(y)
    if rx.std() == 0 or ry.std() == 0:
        return None
    return float(np.corrcoef(rx, ry)[0, 1])


def _avg_rank(a):
    order = np.argsort(a, kind="mergesort")
    ranks = np.empty(len(a))
    ranks[order] = np.arange(len(a), dtype=float)
    vals = a[order]
    i = 0
    while i < len(a):
        j = i
        while j + 1 < len(a) and vals[j + 1] == vals[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0
        i = j + 1
    return ranks


def boot_ci(d, seed=0, draws_=4000):
    d = np.asarray(d, float)
    rng = np.random.default_rng(seed)
    b = d[rng.integers(0, len(d), (draws_, len(d)))].mean(1)
    return [round(float(x), 4) for x in np.percentile(b, [2.5, 97.5])]


def est(d):
    d = np.asarray(d, float)
    return {"mean": round(float(d.mean()), 4), "ci95": boot_ci(d)}


def combos(calls, k, cap, rng):
    """Up to cap subsets of k of the calls (all of them when there are at most cap)."""
    from itertools import combinations
    allc = list(combinations(range(calls), k))
    if len(allc) <= cap:
        return allc
    pick_ = rng.choice(len(allc), size=cap, replace=False)
    return [allc[i] for i in sorted(pick_)]
