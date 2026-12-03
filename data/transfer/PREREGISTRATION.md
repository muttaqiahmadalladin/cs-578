# Transfer test of the base-accuracy simulation: analysis fixed before scoring

Committed 2 December 2026, while the new answers are being generated and before any of them
has a verifier score. Part 1 of `CONFERENCE_PLAN.md`.

## Question

`experiments/simulate_base.py` predicts Best-of-N for a generator of any accuracy from a
verifier's scores on one generator's answers. Does that prediction hold for a real, different
generator on the same problems?

## Data

- Problems: the 50 multiplication problems (25 each at 4 and 5 digits) and the 100 SimpleQA
  number and date questions already answered by GPT Luna (`data/gpt_luna_mul`, 128 answers per
  problem; `data/gpt_luna_trivia`, 64 answers per question). Seeds and prompts unchanged.
- New generators on the same problems, 64 answers each: GPT Terra (`gpt-6.1-terra`, effort
  none) and GPT Sol (`gpt-6.2-sol`, effort low; Sol rejects effort none). A four-answer probe of
  Terra gave about 0.80 at 4 digits and 0.16 at 5 digits (Luna: 0.48 and 0.07). Sol was not probed.
- Verifier: Jev, one call per distinct answer, same prompts as before. Scores are cached per
  distinct answer, so an answer Luna also gave keeps its existing score. Each problem's true
  answer also gets one Jev call, so every problem has a correct-answer score.

## Prediction for a target generator from a source generator

Per problem: the target's base accuracy is the share of its 64 answers that are correct (grading
only). A predicted answer is correct with that probability and then has the true answer's Jev
score; otherwise it takes the score of one of the source's incorrect answers on that problem, in
proportion to how often the source gave it. If the source has no incorrect answer on that
problem, the incorrect scores are pooled from the source's answers to the other problems of the
same stratum. Unparsed answers are incorrect with score -1. The curve is the finite-score
formula. The comparison curve is the same formula on the target's own 64 scored answers. The
exact finite-pool curve of the target is reported next to it.

Primary direction: source Luna, targets Terra and Sol (a cheap pilot predicting a stronger
generator). The other four source-target pairs are secondary.

## Tests (95% percentile intervals, 4,000 bootstrap draws over problems, seed 0)

For each task and each primary pair, at N = 8 and N = 64:

- **T1.** The mean absolute error of the transfer prediction, over problems, is smaller than
  that of the no-change baseline (predicting the target's base accuracy at every N). Confirmed
  if the interval of the paired difference is below zero.
- **T2.** Across problems, the predicted change from N = 1 to N = 64 correlates positively with
  the change from the target's own scores. Confirmed if the interval of the correlation is
  above zero.

Descriptive, no decision rule: predicted and own mean curves for N = 1 to 64; the sign of the
mean change from 1 to 64 in each generator-by-stratum cell; how much of the target's incorrect
answers the source also gave.

## What would count against the simulation

If T1 fails, a generator's incorrect answers differ enough from another's that one generator's
scores do not predict the other's curve, and the simulation's high-accuracy end should be
presented as a property of the saved answers only.
