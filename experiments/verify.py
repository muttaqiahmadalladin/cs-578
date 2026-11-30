"""Numerical checks of every formula the project relies on. Run: python -m experiments.verify"""
import numpy as np

from bon import FiniteVerifier, sign_changes, three_level_best_budget

rng = np.random.default_rng(0)


def random_verifier(K):
    s = np.sort(rng.random(K))
    p = rng.dirichlet(np.ones(K))
    m = rng.random(K)
    return FiniteVerifier(s, p, m)


def check_increment_identity(reps=500):
    worst = 0.0
    for _ in range(reps):
        v = random_verifier(rng.integers(2, 12))
        N = np.arange(1, 200)
        direct = v.accuracy(N + 1) - v.accuracy(N)
        worst = max(worst, np.abs(direct - v.increment(N)).max())
    assert worst < 1e-12, worst
    return worst


def check_monte_carlo(reps=8, trials=400_000):
    worst_z = 0.0
    for _ in range(reps):
        v = random_verifier(rng.integers(2, 8))
        for N in (1, 2, 5, 16):
            exact = v.accuracy(N)[0]
            mc = v.simulate(N, trials, rng)
            se = np.sqrt(exact * (1 - exact) / trials)
            worst_z = max(worst_z, abs(mc - exact) / se)
    assert worst_z < 4.5, worst_z  # 32 comparisons
    return worst_z


def check_limits(reps=200):
    for _ in range(reps):
        v = random_verifier(rng.integers(2, 10))
        assert abs(v.accuracy(1)[0] - v.base_accuracy()) < 1e-12
        assert abs(v.accuracy(1e7)[0] - v.limit()) < 1e-6 or v.p[-1] < 1e-5


def check_auroc_identity(reps=500):
    """A(2) = pi^2 + 2 pi (1 - pi) AUROC: AUROC and base accuracy fix BoN at N = 2 only."""
    for _ in range(reps):
        v = random_verifier(rng.integers(2, 12))
        pi = v.base_accuracy()
        assert abs(v.accuracy(2)[0] - (pi**2 + 2 * pi * (1 - pi) * v.auroc())) < 1e-12


def check_monotone_sufficient(reps=300):
    for _ in range(reps):
        K = rng.integers(2, 12)
        v = FiniteVerifier(np.arange(K), rng.dirichlet(np.ones(K)), np.sort(rng.random(K)))
        assert v.increment(np.arange(1, 500)).min() >= -1e-15


def check_sign_change_bound(reps=2000):
    """Laguerre/Descartes: #sign changes of A(N+1)-A(N) in N <= #sign changes of diff(m)."""
    tight = 0
    for _ in range(reps):
        v = random_verifier(rng.integers(3, 9))
        inc = v.increment(np.arange(1, 3000))
        n_inc = sign_changes(inc, tol=1e-300)
        n_m = sign_changes(np.diff(v.m))
        assert n_inc <= n_m, (n_inc, n_m)
        tight += n_inc == n_m
    return tight / reps


def check_three_level(reps=2000):
    for _ in range(reps):
        p = rng.dirichlet(np.ones(3))
        m2 = rng.uniform(0.2, 1.0)
        m = np.array([rng.uniform(0, m2), m2, rng.uniform(0, m2)])
        t = three_level_best_budget(p, m)
        if abs(t - round(t)) < 1e-6 or t > 3000:
            continue
        predicted = max(1, int(np.ceil(t)))
        # Brute force via the sign of the increment (comparing A(N) values directly
        # loses the answer to rounding once the increments fall below ~1e-16).
        inc = FiniteVerifier(np.arange(3), p, m).increment(np.arange(1, 3001))
        brute = int(np.argmax(inc <= 0) + 1)
        assert brute == predicted, (p, m, t)


if __name__ == "__main__":
    print("increment identity, max abs error:", check_increment_identity())
    print("Monte Carlo, worst |z| over 32 comparisons:", round(check_monte_carlo(), 2))
    check_limits()
    print("A(1) = base accuracy and A(inf) = m_K: ok")
    check_auroc_identity()
    print("A(2) = pi^2 + 2 pi (1-pi) AUROC: ok")
    check_monotone_sufficient()
    print("monotone m => monotone A(N): ok")
    print("sign-change bound holds; fraction of cases where it is tight:", check_sign_change_bound())
    check_three_level()
    print("K=3 closed-form best budget matches brute force: ok")
