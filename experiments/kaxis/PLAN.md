# Plan: the tie-vote theory and how to test it

This is the theory behind the experiments in this folder, the predictions that could refute it,
and the main risk. [README.md](README.md) says how to run each experiment.

## 1. The math

**Setup, for one question.** The pool holds distinct answers a, each with a draw share q_a (the
fraction of the N draws that gave answer a). One answer c is correct. Every copy of an answer gets
the same verifier score. Verifier calls are independent given the answer. The k-call score is the
mean of k calls. T_k is the set of answers tied at the top score. Ties are broken uniformly over
drawn copies, so an answer's chance of being picked is proportional to how often it was drawn.
Most calls from the saved judges are exactly 0 or 100, so a call is close to pass/fail, with a
pass rate theta_a for each answer.

**(a) Exact identity.** A_k = W_k + tau_k * V_k, where

- W_k is the chance that c is alone at the top;
- tau_k is the chance that c is tied at the top with at least one wrong answer;
- V_k = E[q_c / q(T_k) | tie] is the chance that the tie-break picks c.

So a one-call tie is a random-ballot vote inside the top tier: the correct answer wins with
probability equal to its share of the tied draws. It is not a plurality vote, and the paper's
wording should change. For a judge that knows nothing, A_1 = q_c.

**(b) Limit and crossover.** As k grows, A_k tends to rho = P(theta_c > max over wrong theta_w),
with AUROC^(M-1) <= rho <= AUROC, where M is the number of distinct answers. So more calls help in
the limit if and only if rho - W_1 > tau_1 * V_1: the outright wins gained must be worth more than
the vote lost. For a judge at chance, A_infinity = 1/M, a uniform pick over distinct answers.

**(c) Repair.** If answer counts and scores are independent given correctness, the selector
argmax over answers of [log count + lambda * log LR_k(score)] is Bayes-optimal for the right lambda.
It is at least as good as plurality and as Best-of-N, and it never gets worse as k grows
(Blackwell). This concedes the reviewers' point that the harm belongs to the default selector. The
gap between this selector and Best-of-N measures how large that artifact is.

**How this differs from Dorner et al. and Gui et al.** Both treat each candidate as an independent
(score, correctness) pair and vary N. Neither has answer identity, repeated answers that share a
score, answer frequency, or an axis for the number of verifier calls k.

## 2. Predictions that could refute it

1. **P1, forecast before spending.** Fit on calls 1 and 2, then predict the sign of A_5 - A_1 in
   every cell. Refuted by a wrong sign in a cell whose interval excludes zero, or a mean absolute
   error above 3 points. (Experiment 2.)
2. **P2, remove the vote.** With ties broken over distinct answers, five calls no longer hurt GPT
   Luna: A_5 - A_1 >= -1 point. Refuted if the difference is below zero with an interval that
   excludes zero. (Experiment 1.)
3. **P3, the repaired selector does not get worse.** The cross-fitted combined selector never falls
   as k grows and stays at or above plurality minus 2 points. For GPT Luna on MATH that floor is
   41.9. (Experiment 1.)
4. **P4, the tie-rate dial.** Rounding the scores to 2, 3, 5, 11 and 101 levels moves the effect the
   way (a) and (b) predict. Refuted if the Spearman correlation is below 0.5 or has the wrong sign.
   (Experiment 3.)

**Two versions of the combined selector.** The 11-bin score table can be noisy and run backwards in
sparse bins. A second version uses a table that can only rise with the score and fixes lambda at 1.
Both are reported, each with its own P3 check.

## 3. Experiments, cheapest first

Experiments 1 to 3 below are done (results in `results/kaxis/`), together with the two combined
selectors and the selector chosen by the two-call forecast. This section lists what is left, in
order of cost. Call counts are for the 417 MATH pools, which hold 3,545 distinct answers, so one
verifier call on every answer is 3,545 calls. A saved GPT judge call averages about 12k input
tokens, so one such round is roughly 43M input tokens.

### Free: reanalyses of saved data, no model calls

| # | What | What it shows | Concern it answers |
|---|---|---|---|
| F1 | Rerun the 10-call cell with every subset of calls (`--combos` large enough to enumerate all 252), in both `selector_suite.py` and `gated.py`. | The middle-k numbers then agree across files. | Inconsistent numbers between result files |
| F2 | Report accuracy on all 900 problems, not only the 417 mixed pools. Pools whose answers are all correct or all wrong score the same under every selector, so this needs no new calls. | The effects shrink by about 417/900: Luna's loss becomes about -1.6 points and Terra's gain about +3.4. Smaller, but honest and comparable with published Best-of-N numbers. | Filtered pools inflate the effect |
| F3 | Held-out forecast against simple baselines. Fit on one half of the problems, score on the other half, for k = 3 to K. Baselines: A_2 carried flat; a line in 1/k through measured A_1 and A_2; the curve measured on the fitting half. Also an overdispersed prior for wrong answers (a two-component Beta mixture). | Whether the two-call model adds anything beyond the obvious extrapolations, and whether a better prior fixes the 10-call miss. | Forecast is in-sample and has no baseline |
| F4 | Selector choice against a plain dev-set choice at equal calls: measure every selector on the fitting half using only 2 calls, pick the best, score on the other half. Add the combined and score-weighted selectors to the menu. | Whether the forecast-based choice is worth having. If it only ties the dev-set choice, drop it from the paper. | Gate adds nothing over a dev set |
| F5 | Crossover across subgroups. Split the 417 pools by MATH level (1 to 5) and subject, and in each subgroup compare the predicted sign of A_5 - A_1 (from the crossover margin) with the measured one. | Many points on the crossover plot instead of two, with the same judges. | Crossover tested on only two judges |
| F6 | N sweep. Subsample N = 8, 16, 32, 64 draws from each saved pool and recompute tie share, the identity terms, the crossover margin and A_5 - A_1. | How the hidden vote and the harm change with N, a new test of (a) and (b). | N fixed at 64 |
| F7 | Calls against samples at equal compute, inside the saved draws: for example N = 32 with 2 calls against N = 64 with 1 call, for every selector, with total calls on each row. | Whether extra verifier calls or extra samples are the better use of a budget. | No compute-matched comparison |

### Cheap: one new judge on the existing pools, no new generation

| # | What | Cost | What it shows |
|---|---|---|---|
| C1 | Experiment 4: local Qwen 3.5 9B judge, 5 sampled calls plus one probability from token log-probabilities. | About 21k local calls, no API spend | A second model family, an open-weight judge and a continuous score, which tests whether the effect survives without ties. |
| C2 | Astra and Sol as judges. Run 2 calls on every answer first, write down the forecast of A_3 to A_5 and the predicted sign, then run calls 3 to 5. | About 17.7k calls each, roughly 213M input tokens each | Two more points on the crossover plot at different judge quality, and a forecast made before the data exist. Same model family as Terra and Luna, so they do not answer the family question alone. |
| C3 | One judge from a third, non-GPT family, same protocol as C2. | About 17.7k calls | Three families in total. |

### Moderate

| # | What | Cost | What it shows |
|---|---|---|---|
| M1 | 20 calls per answer for Luna and Terra on a held-out subset of about 150 pools (about 1,300 distinct answers), forecast from 2 calls fitted on the other pools. | About 15 x 1,300 x 2 = 39k calls | Whether the forecast extrapolates to k = 20. |

### Expensive

| # | What | Cost | What it shows |
|---|---|---|---|
| E1 | Experiment 5: preregistered replication with a generator from another family on about 1,400 to 1,500 fresh MATH problems, 3 or 4 judges. | About 96k generator calls and 100k to 140k verifier calls | Everything, on new data. |

**Suggested order:** F1 to F7 (about a day of analysis), then C1, then C2 and C3 with the forecast
written down after 2 calls, then M1. Run E1 only if the judges in C1 to C3 show that the effect
matters for judges people would use.

**Baselines in every table:** a single draw; plurality; a uniform pick over distinct answers;
Best-of-N at k = 1 and k = 5 with the drawn, distinct and most-frequent tie-breaks; a score-weighted
vote (the sum of scores over copies); the cross-fitted combined selector; the pass@N ceiling; and a
plurality that spends the extra verifier calls on more samples instead. Report total calls on every
row.

## 4. The main risk

The combined selector will probably erase the harm. If it does, "more calls hurt" becomes "the
default tie-break is the problem", and reviewers may call the fix known weighted voting (Weaver,
weighted self-consistency). The contribution then has to be the k axis of the theorem plus the
two-call forecast: a test that says, before you pay, whether more verifier calls will help
Best-of-N. If the forecast also fails, the fallback is an evaluation paper on the size of the
selector artifact across judges, generators and benchmarks.

Check these before claiming novelty for repeated verifier calls: Chen et al. 2024, "Are More LLM Calls All You Need?" (accuracy that is not monotone in the number of calls, predicted from a small sample), FUSE (arXiv 2604.18547), LLM as a
Verifier (arXiv 2607.05391) and Weaver (Saad-Falcon et al., NeurIPS 2025).
