"""Exact Best-of-N (BoN) accuracy for a verifier with finitely many score levels.

Model (matches the proposal): for one prompt, responses are IID. Each response
has a verifier score S in {s_1 < ... < s_K} and a correctness bit U in {0, 1}.

    p_j = P(S = s_j),   m_j = P(U = 1 | S = s_j),   F_j = P(S <= s_j).

BoN draws N responses and returns one with the largest score (ties broken
uniformly at random, which does not matter because tied responses are
exchangeable). Its accuracy is

    A(N) = sum_j m_j (F_j^N - F_{j-1}^N).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class FiniteVerifier:
    s: np.ndarray  # score levels, strictly increasing
    p: np.ndarray  # P(S = s_j), sums to 1
    m: np.ndarray  # P(U = 1 | S = s_j)

    def __post_init__(self):
        s, p, m = (np.asarray(a, dtype=float) for a in (self.s, self.p, self.m))
        object.__setattr__(self, "s", s)
        object.__setattr__(self, "p", p)
        object.__setattr__(self, "m", m)
        if not (s.shape == p.shape == m.shape and s.ndim == 1):
            raise ValueError("s, p, m must be 1-D arrays of equal length")
        if np.any(np.diff(s) <= 0):
            raise ValueError("score levels must be strictly increasing")
        if np.any(p < 0) or abs(p.sum() - 1) > 1e-9:
            raise ValueError("p must be a probability vector")
        if np.any(m < -1e-12) or np.any(m > 1 + 1e-12):
            raise ValueError("m must lie in [0, 1]")

    @property
    def F(self) -> np.ndarray:
        F = np.cumsum(self.p)
        F[-1] = 1.0
        return F

    # ---- BoN accuracy -------------------------------------------------
    def accuracy(self, N) -> np.ndarray:
        """Exact A(N) for scalar or array N (N >= 1)."""
        N = np.atleast_1d(np.asarray(N, dtype=float))
        F = self.F
        Fprev = np.concatenate([[0.0], F[:-1]])
        w = F[None, :] ** N[:, None] - Fprev[None, :] ** N[:, None]
        return w @ self.m

    def increment(self, N) -> np.ndarray:
        """Exact A(N+1) - A(N) = sum_{j<K} (m_{j+1} - m_j) F_j^N (1 - F_j)."""
        N = np.atleast_1d(np.asarray(N, dtype=float))
        F = self.F[:-1]
        c = np.diff(self.m) * (1 - F)
        return (F[None, :] ** N[:, None]) @ c

    def limit(self) -> float:
        """lim A(N): conditional correctness at the highest score with mass."""
        return float(self.m[np.nonzero(self.p > 0)[0][-1]])

    def best_budget(self, n_max: int = 4096) -> int:
        """Smallest N in [1, n_max] maximising A(N)."""
        A = self.accuracy(np.arange(1, n_max + 1))
        return int(np.argmax(A >= A.max() - 1e-15) + 1)

    # ---- global verifier metrics --------------------------------------
    def base_accuracy(self) -> float:
        """P(U = 1) = A(1): accuracy of the generator alone."""
        return float(self.p @ self.m)

    def ece(self) -> float:
        """Expected calibration error, treating s_j as a probability."""
        return float(self.p @ np.abs(self.s - self.m))

    def brier(self) -> float:
        return float(self.p @ (self.m * (1 - self.s) ** 2 + (1 - self.m) * self.s**2))

    def threshold_accuracy(self, t: float = 0.5) -> float:
        """Accuracy of the classifier 'response is correct iff S >= t'."""
        pos = self.s >= t
        return float(self.p @ np.where(pos, self.m, 1 - self.m))

    def auroc(self) -> float:
        """P(S+ > S-) + 0.5 P(S+ = S-) for a correct/incorrect response pair."""
        pos = self.p * self.m
        neg = self.p * (1 - self.m)
        below = np.concatenate([[0.0], np.cumsum(neg)[:-1]])
        return float((pos @ below + 0.5 * pos @ neg) / (pos.sum() * neg.sum()))

    def metrics(self) -> dict:
        return {
            "base_accuracy": self.base_accuracy(),
            "threshold_accuracy": self.threshold_accuracy(),
            "ece": self.ece(),
            "brier": self.brier(),
            "auroc": self.auroc(),
        }

    # ---- sampling -----------------------------------------------------
    def sample(self, n: int, rng: np.random.Generator):
        """n IID (score index, correctness) pairs."""
        j = rng.choice(len(self.p), size=n, p=self.p)
        u = rng.random(n) < self.m[j]
        return j, u

    def simulate(self, N: int, trials: int, rng: np.random.Generator) -> float:
        """Monte Carlo BoN accuracy with uniform random tie-breaking."""
        j, u = self.sample(N * trials, rng)
        j = j.reshape(trials, N)
        u = u.reshape(trials, N)
        key = j + rng.random((trials, N))  # random tie-break within a level
        pick = np.argmax(key, axis=1)
        return float(u[np.arange(trials), pick].mean())


def three_level_best_budget(p, m) -> float:
    """Closed-form optimal N for K = 3 with m_1 < m_2 > m_3 (interior peak).

    A(N+1) > A(N) iff N < t*, with
        t* = log[(m2 - m1)(1 - F1) / ((m2 - m3)(1 - F2))] / log(F2 / F1),
    so the best budget is max(1, ceil(t*)).
    """
    p = np.asarray(p, float)
    m = np.asarray(m, float)
    F1, F2 = p[0], p[0] + p[1]
    if not (m[1] > m[0] and m[1] > m[2]):
        raise ValueError("requires m_1 < m_2 > m_3")
    return float(
        np.log((m[1] - m[0]) * (1 - F1) / ((m[1] - m[2]) * (1 - F2))) / np.log(F2 / F1)
    )


def sign_changes(x, tol: float = 0.0) -> int:
    x = np.asarray(x, float)
    sg = np.sign(x[np.abs(x) > tol])
    return int(np.sum(sg[1:] != sg[:-1]))


def plugin_accuracy(j: np.ndarray, u: np.ndarray, K: int, N) -> np.ndarray:
    """Plug-in estimate of A(N) from n IID single-response (score, correct) pairs.

    Uses the empirical p and m. No BoN run is needed: this predicts the whole
    scaling curve from N = 1 data.
    """
    counts = np.bincount(j, minlength=K).astype(float)
    hits = np.bincount(j, weights=u.astype(float), minlength=K)
    p_hat = counts / counts.sum()
    m_hat = np.divide(hits, counts, out=np.zeros(K), where=counts > 0)
    keep = counts > 0
    v = FiniteVerifier(np.arange(K, dtype=float)[keep], p_hat[keep], m_hat[keep])
    return v.accuracy(N)


@dataclass(frozen=True)
class PromptMixture:
    """A population of prompts, each with its own finite-score verifier.

    BoN takes the maximum *within* a prompt, so population accuracy is the
    weighted mean of per-prompt curves, not the curve of the pooled verifier.
    All components must share the same score grid.
    """

    weights: np.ndarray
    components: tuple

    def accuracy(self, N) -> np.ndarray:
        return sum(w * c.accuracy(N) for w, c in zip(self.weights, self.components))

    def pooled(self) -> FiniteVerifier:
        s = self.components[0].s
        p = sum(w * c.p for w, c in zip(self.weights, self.components))
        hit = sum(w * c.p * c.m for w, c in zip(self.weights, self.components))
        m = np.divide(hit, p, out=np.zeros_like(p), where=p > 0)
        return FiniteVerifier(s, p, m)
