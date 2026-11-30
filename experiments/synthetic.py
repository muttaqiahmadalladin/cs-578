"""Synthetic experiments for the finite-score BoN model.

Run from the project root:  python -m experiments.synthetic
Writes figures/*.png and results/synthetic.json. Everything except the
plug-in experiment is an exact computation (no sampling noise).
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit

from bon import FiniteVerifier, PromptMixture, plugin_accuracy, three_level_best_budget

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
RES = ROOT / "results"
FIG.mkdir(exist_ok=True)
RES.mkdir(exist_ok=True)
NS = np.array([1, 2, 4, 8, 16, 32, 64])
NS_FINE = np.unique(np.round(np.logspace(0, 3, 200)).astype(int))
plt.rcParams.update({"figure.dpi": 140, "font.size": 9, "axes.grid": True, "grid.alpha": 0.3})
results = {}


# --------------------------------------------------------------------------
# 1. Two verifiers with identical global metrics and opposite BoN scaling
# --------------------------------------------------------------------------
def base_grid(K=20, tail_mass=0.02):
    s = (np.arange(K) + 0.5) / K
    w = (s * (1 - s)) ** 1.5
    w[-1] = 0
    p = (1 - tail_mass) * w / w.sum()
    p[-1] = tail_mass
    return s, p


def matched_pair(K=20, tail_mass=0.02, tail_m=0.3):
    """Tail-flawed verifier T and a monotone verifier B with the same five metrics."""
    s, p = base_grid(K, tail_mass)
    m_base = expit(0.7 * logit(s))  # mildly overconfident everywhere, monotone
    mT = m_base.copy()
    mT[-1] = tail_m  # top `tail_mass` of scores is mostly wrong
    T = FiniteVerifier(s, p, mT)
    target = T.metrics()
    keys = list(target)

    def gap(m):
        got = FiniteVerifier(s, p, np.clip(m, 0, 1)).metrics()
        return np.array([got[k] - target[k] for k in keys])

    mono = [{"type": "ineq", "fun": lambda m: np.diff(m)}]  # monotone => BoN never hurts
    best = None
    rng = np.random.default_rng(0)
    for _ in range(60):
        r = minimize(
            lambda m: 1e4 * np.sum(gap(m) ** 2),
            np.sort(rng.random(K)),
            constraints=mono,
            bounds=[(0, 1)] * K,
            method="SLSQP",
            options={"maxiter": 3000, "ftol": 1e-18},
        )
        err = np.abs(gap(r.x)).max()
        if np.isfinite(err) and (best is None or err < best[0]):
            best = (err, r.x)
    err, mB = best
    B = FiniteVerifier(s, p, np.clip(np.maximum.accumulate(mB), 0, 1))
    return T, B, FiniteVerifier(s, p, m_base)


def exp_matched():
    T, B, base = matched_pair()
    mt, mb = T.metrics(), B.metrics()
    max_gap = max(abs(mt[k] - mb[k]) for k in mt)
    results["matched_metrics"] = {
        "tail_flawed": mt,
        "monotone": mb,
        "max_metric_gap": max_gap,
        "A_tail_flawed": dict(zip(map(int, NS), T.accuracy(NS).round(4))),
        "A_monotone": dict(zip(map(int, NS), B.accuracy(NS).round(4))),
        "best_budget_tail_flawed": T.best_budget(),
        "limit_tail_flawed": T.limit(),
        "limit_monotone": B.limit(),
    }
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.2))
    ax[0].plot(T.s, T.m, "o-", ms=3, label="T: flaw in top 2% of scores")
    ax[0].plot(B.s, B.m, "s-", ms=3, label="B: monotone, same metrics")
    ax[0].plot([0, 1], [0, 1], "k:", lw=0.8, label="perfect calibration")
    ax[0].set(xlabel="verifier score s", ylabel="m(s) = P(correct | s)", title="Conditional correctness")
    ax[0].legend(fontsize=7)
    ax[1].semilogx(NS_FINE, T.accuracy(NS_FINE), label="T")
    ax[1].semilogx(NS_FINE, B.accuracy(NS_FINE), label="B")
    ax[1].axvline(T.best_budget(), color="C0", ls=":", lw=0.8)
    ax[1].set(xlabel="N", ylabel="BoN accuracy A(N)", title="Same global metrics, different scaling")
    ax[1].legend()
    names = ["base acc.", "thr. acc.", "ECE", "Brier", "AUROC"]
    x = np.arange(len(names))
    ax[2].bar(x - 0.2, list(mt.values()), 0.4, label="T")
    ax[2].bar(x + 0.2, list(mb.values()), 0.4, label="B")
    ax[2].set_xticks(x, names, rotation=20)
    ax[2].set(title=f"Global metrics (max gap {max_gap:.1e})")
    ax[2].legend()
    fig.tight_layout()
    fig.savefig(FIG / "fig1_matched_metrics.png")
    plt.close(fig)
    return T, B


# --------------------------------------------------------------------------
# 2. Sampling horizon: a flaw in the top eps of score mass appears at N ~ 1/eps
# --------------------------------------------------------------------------
def exp_horizon(delta=0.6):
    fig, ax = plt.subplots(1, 2, figsize=(8, 3.2))
    out = {}
    for eps in (0.1, 0.03, 0.01, 0.003):
        s, p = base_grid(20, eps)
        clean = FiniteVerifier(s, p, s)  # perfectly calibrated
        m = s.copy()
        m[-1] -= delta
        flawed = FiniteVerifier(s, p, m)
        loss = clean.accuracy(NS_FINE) - flawed.accuracy(NS_FINE)
        assert np.allclose(loss, delta * (1 - (1 - eps) ** NS_FINE))
        ax[0].loglog(NS_FINE, loss, label=f"eps = {eps}")
        ax[1].semilogx(NS_FINE * eps, loss / delta, label=f"eps = {eps}")
        out[str(eps)] = {
            "ece_shift": flawed.ece() - clean.ece(),
            "auroc_shift": flawed.auroc() - clean.auroc(),
            "base_accuracy_shift": flawed.base_accuracy() - clean.base_accuracy(),
            "loss_at_N64": float(delta * (1 - (1 - eps) ** 64)),
        }
    results["horizon"] = out
    ax[0].set(xlabel="N", ylabel="accuracy lost to the tail flaw", title="Loss = delta (1 - (1-eps)^N)")
    ax[0].legend(fontsize=7)
    ax[1].set(xlabel="N x eps", ylabel="loss / delta", title="Collapse: flaw is visible once N ~ 1/eps")
    fig.tight_layout()
    fig.savefig(FIG / "fig2_horizon.png")
    plt.close(fig)


# --------------------------------------------------------------------------
# 3. Finite best budget in the three-level model
# --------------------------------------------------------------------------
def exp_best_budget():
    fig, ax = plt.subplots(1, 2, figsize=(8, 3.2))
    m1, m2 = 0.3, 0.8
    p3s = np.logspace(-3, -0.7, 60)
    for m3 in (0.7, 0.5, 0.2):
        closed, brute = [], []
        for p3 in p3s:
            p = np.array([0.6 * (1 - p3), 0.4 * (1 - p3), p3])
            closed.append(max(1.0, np.ceil(three_level_best_budget(p, [m1, m2, m3]))))
            brute.append(FiniteVerifier(np.arange(3), p, [m1, m2, m3]).best_budget(20000))
        ax[0].loglog(p3s, closed, label=f"m_top = {m3}")
        ax[0].loglog(p3s[::6], brute[::6], "k.", ms=4)
    ax[0].set(xlabel="mass of the flawed top level p_3", ylabel="best budget N*",
              title="Closed form ceil(t*) (lines) vs brute force (dots)")
    ax[0].legend(fontsize=7)
    for p3 in (0.01, 0.03, 0.1):
        p = np.array([0.6 * (1 - p3), 0.4 * (1 - p3), p3])
        v = FiniteVerifier(np.arange(3), p, [m1, m2, 0.2])
        ax[1].semilogx(NS_FINE, v.accuracy(NS_FINE), label=f"p_3 = {p3}, N* = {v.best_budget()}")
    ax[1].set(xlabel="N", ylabel="A(N)", title="Rise, peak, then decline to m_top = 0.2")
    ax[1].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(FIG / "fig3_best_budget.png")
    plt.close(fig)


# --------------------------------------------------------------------------
# 4. Can the BoN curve be predicted from single-response data?
# --------------------------------------------------------------------------
def exp_plugin(T, reps=400):
    rng = np.random.default_rng(2)
    truth = T.accuracy(NS)
    fig, ax = plt.subplots(1, 2, figsize=(8, 3.2))
    out = {}
    for n, c in ((300, "C1"), (3000, "C2"), (30000, "C3")):
        est = np.array([plugin_accuracy(*T.sample(n, rng), len(T.p), NS) for _ in range(reps)])
        lo, hi = np.percentile(est, [5, 95], axis=0)
        rmse = np.sqrt(((est - truth) ** 2).mean(axis=0))
        ax[0].fill_between(NS, lo, hi, color=c, alpha=0.25, label=f"n = {n} (5-95%)")
        ax[1].loglog(NS, rmse, "o-", color=c, ms=3, label=f"n = {n}")
        out[str(n)] = dict(zip(map(int, NS), rmse.round(4)))
    results["plugin_rmse"] = out
    ax[0].semilogx(NS, truth, "k-", label="exact A(N)")
    ax[0].set(xlabel="N", ylabel="predicted A(N)", title="Plug-in prediction from n single responses")
    ax[0].legend(fontsize=7)
    ax[1].set(xlabel="N", ylabel="RMSE of predicted A(N)", title="Error grows with N: fewer samples in the tail")
    ax[1].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(FIG / "fig4_plugin_prediction.png")
    plt.close(fig)


# --------------------------------------------------------------------------
# 5. Pooling across prompts: the pooled m(s) does not determine BoN scaling
# --------------------------------------------------------------------------
def exp_pooling():
    s = np.array([0.1, 0.3, 0.5, 0.7, 0.9])
    lowp = np.array([0.35, 0.3, 0.2, 0.1, 0.05])
    highp = lowp[::-1]
    cases = {
        # Score tracks prompt difficulty only: within a prompt it carries no signal.
        "difficulty only": (np.full(5, 0.2), np.full(5, 0.8)),
        # Within each prompt the verifier prefers wrong answers.
        "within-prompt inverted": (np.linspace(0.35, 0.05, 5), np.linspace(0.95, 0.65, 5)),
        # Within each prompt the verifier is informative.
        "within-prompt informative": (np.linspace(0.05, 0.35, 5), np.linspace(0.65, 0.95, 5)),
    }
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.2), sharey=True)
    out = {}
    for a, (name, (m_hard, m_easy)) in zip(ax, cases.items()):
        mix = PromptMixture(np.array([0.5, 0.5]),
                            (FiniteVerifier(s, lowp, m_hard), FiniteVerifier(s, highp, m_easy)))
        pooled = mix.pooled()
        a.semilogx(NS_FINE, mix.accuracy(NS_FINE), label="true BoN accuracy")
        a.semilogx(NS_FINE, pooled.accuracy(NS_FINE), "--", label="predicted from pooled m(s)")
        a.set(xlabel="N", title=name)
        out[name] = {
            "pooled_m": pooled.m.round(3).tolist(),
            "pooled_monotone": bool(np.all(np.diff(pooled.m) >= -1e-12)),
            "pooled_auroc": pooled.auroc(),
            "true_A64": float(mix.accuracy(64)[0]),
            "pooled_prediction_A64": float(pooled.accuracy(64)[0]),
            "A1": float(mix.accuracy(1)[0]),
        }
    ax[0].set_ylabel("A(N)")
    ax[0].legend(fontsize=7)
    results["pooling"] = out
    fig.tight_layout()
    fig.savefig(FIG / "fig5_pooling.png")
    plt.close(fig)


if __name__ == "__main__":
    T, B = exp_matched()
    exp_horizon()
    exp_best_budget()
    exp_plugin(T)
    exp_pooling()
    (RES / "synthetic.json").write_text(json.dumps(results, indent=2, default=float))
    print(json.dumps(results, indent=2, default=float))
