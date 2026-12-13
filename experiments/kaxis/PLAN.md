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

**Note added after the first run (Dec 13).** P3 was refuted with the original combined selector,
whose 11-bin score table was noisy and could run backwards in sparse bins. A post hoc version with a
table that can only rise with the score and lambda fixed at 1 is now reported beside it. Any claim
based on that version has to say it was added after seeing the results.

## 3. Experiments, in order of value per cost

| # | What | Cost | Tests |
|---|---|---|---|
| 1 | Every selector on every saved pool: MATH 417 pools with GPT Luna and GPT Terra at 5 calls (Luna has a second batch on 100 pools, giving 10 calls), multiplication with Gemini, Luna and Jev, trivia with Luna, the MATH pilot. lambda fitted on half the problems. | Free | P2, P3 |
| 2 | Forecast from two calls on held-out problems; the 10-call pools extend k to 10. Also tests whether calls are independent given the answer. | Free | P1 |
| 3 | Tie-rate dial with three tie-breaks (drawn copies, distinct answers, most frequent in the tier). Replaces the Jev rounding result. | Free | P4 |
| 4 | New judges on the existing 417 MATH pools, no new generation. Local Qwen 3.5 9B: 5 sampled calls plus one probability from token log-probabilities, about 21k local calls. Optionally an API judge from another family, about 18k to 20k calls. | Local compute, plus API calls for the optional judge | Same-family objection; probabilities against more calls |
| 5 | Preregistered replication: a generator from another family, about 1,400 to 1,500 fresh MATH problems with 64 answers each (about 96k short calls), 3 or 4 judges at about 30k calls each. Expected 600 to 700 mixed pools, enough for 80% power on a 3 to 4 point effect with Holm correction. | The main spend | Everything, on new data |

Do 1 to 3 first. They are free and they decide the framing.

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

Check these before claiming novelty for repeated verifier calls: FUSE (arXiv 2604.18547), LLM as a
Verifier (arXiv 2607.05391) and Weaver (Saad-Falcon et al., NeurIPS 2025).
