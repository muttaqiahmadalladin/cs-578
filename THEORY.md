# Theory: Best-of-N with a finite-score verifier

Derivations of the results listed in [README.md](README.md). Every formula is also checked
numerically by `python -m experiments.verify`. The last section applies the theory to the Jev
run, the first real data where Best-of-N accuracy falls with N.

## Setup

Fix one prompt. The generator produces IID responses. Each response has a verifier score
$S \in \{s_1 < \dots < s_K\}$ and a correctness bit $U \in \{0, 1\}$. Write

$$p_j = P(S = s_j), \qquad m_j = P(U = 1 \mid S = s_j), \qquad F_j = P(S \le s_j) = \sum_{i \le j} p_i,$$

with $F_0 = 0$ and $F_K = 1$. Levels with $p_j = 0$ never occur and are dropped, so
$0 < F_1 < \dots < F_{K-1} < 1$. Write $\Delta_j = m_{j+1} - m_j$ for $j < K$.

Best-of-N (BoN) draws $N$ responses and returns one with the largest score, breaking ties
uniformly at random. $A(N)$ is the probability that the returned response is correct.

## 1. The accuracy formula

**Proposition 1.**
$$A(N) = \sum_{j=1}^{K} m_j \left(F_j^N - F_{j-1}^N\right) = m_K - \sum_{j<K} \Delta_j F_j^N.$$

*Proof.* The largest of $N$ IID scores is at most $s_j$ exactly when all $N$ are, which has
probability $F_j^N$. So the top score equals $s_j$ with probability $F_j^N - F_{j-1}^N$.
Given that the top score is $s_j$, the returned response is a uniformly chosen one among those
scoring $s_j$. Each response's correctness depends only on its own score, so the returned
response is correct with probability $m_j$. Summing over $j$ gives the first form.

For the second form, use summation by parts with $F_K = 1$ and $F_0 = 0$:
$$\sum_{j=1}^{K} m_j F_j^N - \sum_{j=1}^{K} m_j F_{j-1}^N
= m_K + \sum_{j=1}^{K-1} m_j F_j^N - \sum_{j=1}^{K-1} m_{j+1} F_j^N
= m_K - \sum_{j<K} \Delta_j F_j^N. \qquad \blacksquare$$

**Corollary (endpoints).** $A(1) = \sum_j p_j m_j = P(U = 1) = \pi$, the generator's base
accuracy. Since $F_j < 1$ for $j < K$, $A(N) \to m_K$ as $N \to \infty$. Large-N BoN accuracy
is set by one number: how often the verifier's top score level is correct.

**Corollary (increment).**
$$A(N+1) - A(N) = \sum_{j<K} \Delta_j F_j^N (1 - F_j).$$
This follows by subtracting the second form of Proposition 1 at $N$ and $N + 1$.

**Proposition 1' (finite pool).** The experiments draw $N$ of $R$ saved answers without
replacement. If $n_j$ of them score $s_j$ and $n_{\le j} = \sum_{i \le j} n_i$, then
$$A_R(N) = \sum_{j=1}^{K} m_j \, \frac{\binom{n_{\le j}}{N} - \binom{n_{\le j} - n_j}{N}}{\binom{R}{N}}.$$
The proof is the same: the fraction is the chance that the draw's top score is $s_j$. Given
that, by symmetry the pick is uniform over the pool's $n_j$ answers at that level, so it is
correct with probability $m_j$. At $N = R$ the whole pool is drawn and $A_R(R) = m_K$. If
$m_K = \max_j m_j$, then $A_R(N) \le m_K$ for every $N$.

## 2. AUROC fixes only N = 2

**Proposition 2.** $A(2) = \pi^2 + 2\pi(1 - \pi)\,\mathrm{AUROC}$, where
$\mathrm{AUROC} = P(S^+ > S^-) + \tfrac12 P(S^+ = S^-)$ for an independent correct response
$S^+$ and incorrect response $S^-$.

*Proof.* Draw two responses. Both are correct with probability $\pi^2$, and BoN is then
correct. Both are wrong with probability $(1-\pi)^2$, and BoN is then wrong. Exactly one is
correct with probability $2\pi(1-\pi)$. In that case its score is distributed as $S^+$ and the
other's as $S^-$, and BoN picks the correct one with probability
$P(S^+ > S^-) + \tfrac12 P(S^+ = S^-)$. $\blacksquare$

For $N \ge 3$ the curve is not a function of $\pi$ and AUROC. Figure 1 gives two verifiers
with the same $\pi$, AUROC, ECE, Brier score and threshold accuracy (to $10^{-9}$). One rises
to 0.675. The other peaks at N = 9 and falls to 0.444 by N = 64.

## 3. Shape: the curve has at most as many turns as m

Let $V(x)$ be the number of sign changes in a real sequence $x$, ignoring zeros.

**Theorem 3.** The sequence $A(N+1) - A(N)$, $N = 1, 2, \dots$, changes sign at most
$V(\Delta_1, \dots, \Delta_{K-1})$ times.

The proof rests on Laguerre's extension of Descartes' rule of signs to sums of exponentials.

**Lemma (Laguerre).** Let $f(t) = \sum_{j=1}^{n} a_j e^{\lambda_j t}$ with
$\lambda_1 < \dots < \lambda_n$ and not all $a_j = 0$. The number $Z(f)$ of real zeros of $f$,
counted with multiplicity, is at most $V(a_1, \dots, a_n)$.

*Proof.* Induction on $V = V(a)$. If $V = 0$, every nonzero $a_j$ has the same sign, so
$f(t)$ is a sum of terms of one sign and never vanishes.

If $V \ge 1$, pick consecutive nonzero coefficients $a_k$ and $a_l$ ($k < l$) of opposite
sign, and choose $\mu$ with $\lambda_k < \mu < \lambda_l$. The function
$g(t) = e^{-\mu t} f(t)$ has the same zeros as $f$, with the same multiplicities. Its derivative
is
$$g'(t) = \sum_j b_j e^{(\lambda_j - \mu)t}, \qquad b_j = a_j(\lambda_j - \mu).$$
For $j \le k$, $\lambda_j - \mu < 0$, so $b_j$ has the opposite sign of $a_j$. For $j \ge l$,
$b_j$ has the same sign as $a_j$. Sign changes inside each group are unchanged. At the
boundary, $b_k$ has sign $-\operatorname{sgn} a_k = \operatorname{sgn} a_l = \operatorname{sgn} b_l$,
so that change disappears. Hence $V(b) = V - 1$, and the $b_j$ are not all zero because
$\lambda_j \ne \mu$. By Rolle's theorem (a zero of multiplicity $r$ is a zero of $g'$ of
multiplicity $r - 1$, and $g'$ also vanishes strictly between consecutive distinct zeros),
$Z(g) \le Z(g') + 1$. By induction $Z(g') \le V - 1$, so $Z(f) = Z(g) \le V$. $\blacksquare$

*Proof of Theorem 3.* Extend the increment to real $t \ge 1$:
$$D(t) = \sum_{j<K} c_j e^{\lambda_j t}, \qquad c_j = \Delta_j (1 - F_j), \qquad \lambda_j = \ln F_j.$$
The $\lambda_j$ are strictly increasing because the $F_j$ are, and $1 - F_j > 0$, so
$\operatorname{sgn} c_j = \operatorname{sgn} \Delta_j$ and $V(c) = V(\Delta)$. If $D(N)$ and
$D(N')$ have opposite signs, the intermediate value theorem gives a real zero of $D$ between
$N$ and $N'$. So the integer sequence has at most $Z(D) \le V(\Delta)$ sign changes. If all
$\Delta_j = 0$ then $D \equiv 0$ and there is nothing to prove. $\blacksquare$

**Corollary 3a (monotone verifier).** If $m_1 \le \dots \le m_K$, every term of the increment
is nonnegative, so $A(N)$ never decreases. More sampling can only hurt if some higher score is
less often correct than a lower one.

**Corollary 3b (single-peaked verifier, one best budget).** Suppose
$m_1 \le \dots \le m_r \ge \dots \ge m_K$ with $m_r > m_K$. Then there is an $N^*$ with $A$
nondecreasing on $[1, N^*]$ and nonincreasing on $[N^*, \infty)$, and
$$A(N^*) - \lim_{N \to \infty} A(N) = A(N^*) - m_K > 0.$$
So there is one best budget, and sampling past it strictly lowers accuracy.

*Proof.* Here $\Delta_j \ge 0$ for $j < r$ and $\Delta_j \le 0$ for $j \ge r$, so
$V(\Delta) \le 1$. Let $q$ be the largest $j$ with $\Delta_j \ne 0$. Then $\Delta_q < 0$
because $m_r > m_K$. As $N \to \infty$, $D(N) / F_q^N \to c_q < 0$, so $D(N) < 0$ for all
large $N$. With at most one sign change, the increments are $\ge 0$ up to some $N^*$ and
$\le 0$ after it, and eventually strictly negative. Then
$A(N^*) - m_K = -\sum_{N \ge N^*} D(N) > 0$. $\blacksquare$

If $m$ is single-peaked only up to noise, the theorem still bounds the turns by $V(\Delta)$. A
verifier whose $m$ goes up, down, up can make $A(N)$ rise, fall and rise again, but no more
often than that.

## 4. The best budget for K = 3

**Proposition 4.** Let $K = 3$ with $m_1 < m_2 > m_3$. Then $A(N+1) > A(N)$ exactly when
$N < t^*$, where
$$t^* = \frac{\ln\big[(m_2 - m_1)(1 - F_1) \,/\, ((m_2 - m_3)(1 - F_2))\big]}{\ln(F_2 / F_1)}.$$
If $t^*$ is not an integer, the best budget is $N^* = \max(1, \lceil t^* \rceil)$.

*Proof.* The increment is $c_1 F_1^N + c_2 F_2^N$ with $c_1 = (m_2 - m_1)(1 - F_1) > 0$ and
$c_2 = -(m_2 - m_3)(1 - F_2) < 0$. It is positive when $(F_2 / F_1)^N < c_1 / |c_2|$. Since
$F_2 / F_1 > 1$, taking logs gives $N < t^*$. So $A$ increases up to the first integer at or
above $t^*$ and decreases after it. $\blacksquare$

A rarer top level (small $1 - F_2$) pushes $t^*$ up: the flaw needs more samples before it is
drawn. This is the next result in quantitative form.

## 5. Sampling horizon: why global metrics miss the tail

**Proposition 5.** Take a verifier and lower $m_K$ by $\delta$ on a top level of mass
$p_K = \varepsilon$. Then base accuracy, ECE and Brier score each move by at most
$\varepsilon\delta$, but
$$\Delta A(N) = -\delta\left(1 - (1 - \varepsilon)^N\right).$$

*Proof.* $m_K$ enters $A(N)$ with weight $F_K^N - F_{K-1}^N = 1 - (1 - \varepsilon)^N$ by
Proposition 1, and nothing else changes. Base accuracy is $\sum_j p_j m_j$, which moves by
exactly $\varepsilon\delta$. ECE is $\sum_j p_j |s_j - m_j|$; by the triangle inequality the
$K$-th term moves by at most $\varepsilon\delta$. Brier is
$\sum_j p_j [m_j (1 - s_j)^2 + (1 - m_j) s_j^2]$, which is linear in $m_K$ with slope
$p_K[(1 - s_K)^2 - s_K^2] = p_K(1 - 2 s_K)$, so it moves by at most $\varepsilon\delta$.
$\blacksquare$

For $N \ll 1/\varepsilon$ the BoN loss is about $N\varepsilon\delta$, invisible like the
metrics. For $N \gg 1/\varepsilon$ the full $\delta$ is paid. Every metric that averages over
the score distribution weights the top level by $\varepsilon$. BoN at budget $N$ weights it by
about $\min(1, N\varepsilon)$.

## 6. Predicting the curve from N = 1 data

Proposition 1 needs only $(p_j, m_j)$, which can be estimated from $n$ single responses with
scores and correctness labels. The plug-in estimate $\hat A(N)$ predicts the whole curve
without running BoN.

How much data does it need? At budget $N$, BoN mostly returns responses from the top
$\approx 1/N$ of the score distribution, so $\hat A(N)$ is mostly an estimate of $m$ over that
tail. Only about $n / N$ of the $n$ samples land there, so the standard error is about
$\sqrt{N / n}$. This is a heuristic, not a proof. It matches the simulation in Figure 4: RMSE
at N = 64 of 0.16, 0.045 and 0.016 for n = 300, 3,000 and 30,000.

## 7. Pooling across prompts breaks the prediction

Let prompts $i$ have weights $w_i$ and their own $(p^i, m^i)$ on a shared score grid. BoN
picks within a prompt, so the population curve is
$$A(N) = \sum_i w_i A_i(N).$$
The pooled verifier has $\bar p_j = \sum_i w_i p^i_j$ and
$\bar m_j = \sum_i w_i p^i_j m^i_j / \bar p_j$. Its curve $\bar A(N)$ agrees with $A(N)$ at
$N = 1$, where both equal the average base accuracy. For $N \ge 2$ they differ in general,
because $\bar F_j^N \ne \sum_i w_i (F^i_j)^N$.

**Example.** Two equally likely prompts. On the easy one every response scores high and is
correct with probability 0.9. On the hard one every response scores low and is correct with
probability 0.1. Within each prompt the score carries no information, so $A(N) = 0.5$ for all
$N$. Pooled, high scores are 90% correct and low scores 10%, so
$\bar A(N) = 0.9 - 0.8 \cdot 0.5^N \to 0.9$. The pooled data predicts a gain of 40 points that
BoN cannot deliver. The score measures how hard the prompt is, not which answer to the prompt
is right.

The same mechanism drives the pilot's pooled prediction 0.10 above the measured curve at
N = 16. The fix is to estimate $(p, m)$ within each prompt, or within difficulty strata.

## 8. Applied to the Jev run

`python -m experiments.jev_theory` writes `results/llm_full_mul_jev_theory.json`. For each of
the 96 problems it takes the empirical $(p_j, m_j)$ of Jev's scores over that problem's 64
answers. It evaluates Proposition 1' (the exact value of the measured curve, which estimates it
by Monte Carlo) and Proposition 1 (an endless pool of answers like these), then averages over
problems, as Section 7 requires.

| N | 1 | 2 | 4 | 8 | 16 | 32 | 64 |
|---|---|---|---|---|---|---|---|
| Measured (Monte Carlo) | 0.463 | 0.499 | 0.522 | 0.521 | 0.493 | 0.460 | 0.440 |
| Exact, 64-answer pool (1') | 0.463 | 0.499 | 0.522 | 0.521 | 0.493 | 0.460 | 0.440 |
| Endless pool (1) | 0.463 | 0.499 | 0.521 | 0.522 | 0.499 | 0.470 | 0.451 |

- **The limit is the top level.** The mean of $m_K$ over problems is 0.440, below the base
  accuracy of 0.463. The endless-pool curve tends to this value. The 64-answer pool reaches
  it at N = 64.
- **Theorem 3 sorts the problems exactly.** On 48 problems Jev's top score level has the
  highest correctness ($m_K = \max_j m_j$). By Proposition 1' none of them can decline, and
  none does (mean change from N = 8 to 64: +0.029). On the other 48, every answer at Jev's top
  score is wrong ($m_K = 0$ on all 48) while some lower score holds the correct answer. 47 of
  them decline (mean change −0.192). The 48th is already at zero by N = 8. Under
  Proposition 1 their best budgets have median 2.5 (half are at most 2, half at least 3).
- The whole population decline comes from the second group. Jev's high-scoring wrong answers
  are drawn rarely at small N and almost surely at large N, which is the horizon effect of
  Section 5.

This is a check that the measured curves obey the formula, not independent evidence. The
formula is exact for each problem's empirical distribution. What the data adds is the fact
that Jev puts a wrong answer strictly on top in half the problems, often enough for the loss
there to outweigh the gain on the rest.

## 9. More verifier calls with repeated answers: the general result (13 December 2026)

This section answers the mock reviewers' request for a result beyond two answers. It extends
Proposition 3 of the paper to any number of distinct answers, and states when a count-aware
selector cannot get worse with more calls. `results/kaxis/reanalysis.md` (branch
`kaxis-experiments`) tests it on the saved MATH ratings.

**Setup.** One problem has d distinct answers with counts c_1, ..., c_d summing to N. Answer c is
correct. Every copy of an answer shares its score. Answer i has a pass rate theta_i, and given the
pass rates, the k calls on each answer are independent passes or fails (a score of at least 50 is a
pass). The k-call score of answer i is its number of passes S_i. Let T_k be the set of answers tied
at the top, and pick a tied *sample* uniformly (the draw rule). A_k is the chance the pick is correct,
averaged over the calls and over the pass rates.

**(a) Identity.** Condition on how the correct answer stands at the top:

    A_k = W_k + tau_k V_k,

where W_k = P(T_k = {c}) is the chance it wins alone, tau_k = P(c in T_k and |T_k| > 1) the chance it
ties at the top, and V_k = E[c_c / sum_{i in T_k} c_i | tie] its share of the tied samples. This
holds exactly for any score law. The vote lives entirely in tau_k V_k.

**(b) Limit.** Suppose the pass rates are almost surely distinct (for example, drawn from continuous
distributions). By the strong law, S_i / k -> theta_i for every answer, so for large k the top set is
the single answer with the highest pass rate. By dominated convergence,

    A_k -> rho = P(theta_c > max over wrong w of theta_w).

With fixed pass rates the limit is 1 or 0. tau_k -> 0, so the vote disappears.

**(c) Bounds on rho.** rho <= min over w of P(theta_c > theta_w), because the event is contained in
each pairwise event; this needs no independence. If all pass rates are independent (theta_c and
every wrong theta_w), with distribution functions G_w, then rho = E[prod_w G_w(theta_c)]. Each G_w
is nondecreasing in the same variable theta_c, so by the Harris (Chebyshev) association inequality

    rho >= prod_w E[G_w(theta_c)] = prod_w AUROC_w,

where AUROC_w = P(theta_c > theta_w). With a common AUROC this is AUROC^(d-1) <= rho <= AUROC. (Corrected 14 December 2026: independence
of the wrong rates given theta_c is not enough. Three mock reviewers gave counterexamples where
the wrong rates are functions of theta_c, all a_w = 1/2, and rho = 0.) Since W_1 + tau_1 V_1 = A_1,
the condition in (d) is just rho > A_1; the split only shows what is traded.

(Corrected 15 December 2026. An earlier version said that if answers can share a pass rate, ties
and the vote survive in the limit. That holds only when the shared top rate is 0 or 1, where the
answers tie on every call. If several answers share a top rate strictly between 0 and 1, the chance
of an exact tie after k calls goes to 0 like 1/sqrt(k), and by symmetry each of these answers wins
equally often. The limit is then the distinct-answer (value) rule on that set, with no vote.)

**(d) When more calls help in the limit.** From (a) at k = 1 and (b),

    lim_k A_k - A_1 = rho - W_1 - tau_1 V_1.

So more calls help in the limit exactly when the outright wins they make possible (rho - W_1) are
worth more than the vote they remove (tau_1 V_1). The condition uses only one-call quantities and
rho, so it predicts the sign before any extra call is made, given an estimate of rho.

**(e) A verifier at chance.** If the pass rates are exchangeable across answers (the verifier knows
nothing) and almost surely distinct, rho = 1/d, which is G_1 of Theorem 1 with one correct answer.
The one-call scores are then exchangeable too, so given the number h of answers tied at the top,
every set of h answers is equally likely, and A_1 is an average of G_h over the one-call tie sizes.
By Theorem 1, G_h >= G_1 when the correct answer is the most frequent, so more calls weakly hurt
in the limit, and G_h <= G_1 when it is the least frequent, so they weakly help. (Corrected 15
December 2026. The earlier version also assumed that one call ties every answer, which cannot hold
together with distinct pass rates.)

**(f) A selector that cannot get worse.** Suppose the counts and the calls are independent given the
labels, and the model above is the true one. Let the selector pick the answer with the highest
posterior probability of being correct given the counts and all k calls. The k-call data is a
garbling of the (k+1)-call data: drop the last call. So by Blackwell's theorem the Bayes rule's
expected accuracy is non-decreasing in k. In practice the posterior must be estimated, and an
estimated rule can still fall. The reanalysis fits it by cross-fitting: logit P(correct | log count,
log share) plus the beta-binomial log likelihood ratio of the pass count.

**What this does not cover.** Between k = 1 and the limit the curve can fall and rise. Proposition 3
gives the exact path for two answers, and Appendix G of the paper shows it can alternate under
dependence. (d) is about the limit only, and rho is estimated with correctness labels, so (d) is a
diagnostic, not a deployable rule.
