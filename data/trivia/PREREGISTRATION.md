# Trivia task: analysis fixed before scoring

Written and committed on 1 Dec 2026, before any verifier scored the trivia answers. At this
commit `data/gpt_luna_trivia/` holds only GPT Luna's answers (100 questions x 64) and no verifier
scores. The analysis code is `experiments/trivia_checks.py` at this commit.

## Data

- Answers: GPT Luna (`gpt-6-luna`, no reasoning, tools off), 64 per question, 100 SimpleQA number
  and date questions (25 per kind, seed 578).
- Verifier 1: Jev (`jev-latest`), one request per distinct answer, asked whether the proposed
  answer is exactly correct.
- Verifier 2: GPT Luna, five independent votes per distinct answer, same rating prompt as on
  multiplication (`llm/trivia.py`).

## What is computed

Best-of-N accuracy for every N from 1 to 64, exact for drawing N of a question's 64 answers
without replacement. Intervals: bootstrap over questions, seed 0, 4,000 draws, 95%.

## Hypotheses

**H1, score resolution.** Rounding Jev's score to one decimal gives higher accuracy at N = 64
than the score as returned. Test: the 95% interval of the paired difference in A(64) excludes
zero and is positive. The three rules are the same as on multiplication: as returned, rounded
to one decimal (half up), and two levels cut at 0.5.

**H2, votes amplify the verifier's direction.** If GPT Luna's one-vote verifier (averaged over the
five possible single votes) declines from N = 8 to 64, five votes decline more; if it rises, five
votes rise more. Test: the paired difference in the change from N = 8 to 64 (five votes minus the
one-vote average) has the same sign as the one-vote change, with an interval excluding zero.

**Descriptive, no prediction.** Whether either verifier declines on this task at all. On
multiplication both were weak verifiers; on trivia we do not know.

## Reporting

All of the above is reported whether or not the hypotheses hold. Anything else we look at is
labelled exploratory.
