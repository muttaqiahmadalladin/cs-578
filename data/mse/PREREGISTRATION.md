# Math Stack Exchange task: analysis fixed before scoring

Written and committed on 2 Dec 2026, before any verifier scored these answers. At this commit
`data/mse/` holds only the questions and human answers. The analysis is `experiments/mse.py`.

## Data

- 200 questions from Math Stack Exchange with 8 to 30 answers, exactly one of them accepted, not
  closed: 100 created in 2011-2016 ("old") and 100 created in 2021-2026 ("recent"), sampled at
  random (seed 578) from 1,193 and 142 eligible questions. 1,907 answers, 8 to 23 per question.
- Content is user-contributed, licensed CC BY-SA; each question's URL is in `mse_answers.jsonl`.
  No user names are stored.
- Known before scoring, from the metadata alone: the accepted answer is the earliest answer on
  30% of questions and the most upvoted on 65%; a random pick is accepted 11% of the time.

## Setup

- No generator. The candidates are the human answers; Best-of-N draws N of a question's answers
  without replacement and keeps the one the verifier scores highest. N runs from 1 to 8, plus the
  whole pool.
- Verifier: Jev, one request per answer, asked whether this answer was marked accepted. Two
  conditions: timing hidden, and timing shown (hours after the question, and how many answers
  were posted earlier). Question text is cut at 2,000 characters and answers at 4,000.
- Rewards for the selected answer: (a) accepted or not; (b) its share of the question's upvotes.
- Baselines computed from metadata: random, earliest answer, longest answer, most upvoted.
- Intervals: bootstrap over questions, seed 0, 4,000 draws, 95%.

## Predictions

- **P1.** With timing hidden, Jev's accepted-accuracy at N = 8 is above the random baseline.
- **P2.** Showing timing raises Jev's accepted-accuracy at N = 8.
- **P3.** Jev's accepted-accuracy at N = 8 is higher on old questions than on recent ones, as it
  would be if the model had seen famous threads.

## Descriptive, no prediction

- The shape of each curve from N = 1 to the whole pool, for both rewards: whether it rises,
  plateaus or falls, and where it peaks.
- Whether Jev beats the earliest-answer baseline.

Everything above is reported whatever the outcome. Anything else is labelled exploratory.

---

# Addendum: growing the field with rewrites (2 Dec 2026)

Written and committed before any rewrite was generated or scored. Code: `experiments/mse_paraphrase.py`.

## Design

One real target among a growing field of rivals. The target is always present, so N is the size
of the field and the outcome is the chance that the target has the top Jev score (timing
hidden). Two targets: the accepted answer, and the single most upvoted answer (questions with a
tie for most votes are left out for that target). Rivals are the other human answers plus
rewrites of them: GPT Luna and GPT Terra each rewrite every answer four times, keeping the
content. N runs over 1, 2, 4, 8, 16, 32, 64, averaged exactly over every choice of rivals.

Accuracy must fall as N grows for any verifier that is not perfect, so the fall alone is not a
finding. It is read against two lines:

- **Reference:** every rewrite is given its source's score. Rewrites add no new ideas, so a
  verifier that ignored wording would sit on this line.
- **Chance:** 1/N.

Style check: the target is replaced by one rewrite of itself and only rewrites are rivals, so
every candidate is model-written.

## Predictions

- **Q1.** At N = 64 the actual curve is below the reference (wording alone costs accuracy):
  the paired difference has a 95% interval above zero. Same test at N = 8.
- **Q2.** Accuracy is higher when the target is the most upvoted answer than when it is the
  accepted answer, at N = 8 and N = 64.
- **Descriptive:** whether Jev scores rewrites higher or lower than their sources on average,
  and whether the all-rewritten curve differs from the mixed one.

Also computed, as the balanced alternative: every answer and its rewrites pooled with labels
inherited, drawing N without replacement (the `analyse` command).

---

# Addendum: a second question set with larger real pools (2 Dec 2026)

Written and committed before any answer in this set was scored. Data: `mse_answers_large16.jsonl`,
99 questions with 16 to 29 human answers and exactly one accepted (all eligible questions among
the 1,715 fetched that are not in the first set; 86 from 2011-2016). Run with `MSE_SET=large16`.

Same verifier, prompts, rewards and baselines as the first set. Best-of-N draws N of a question's
answers for N in 1, 2, 4, 8, 12, 16, plus the whole pool. No rewrites are involved.

We had planned to use questions with 30 or more answers, but only 21 exist with an accepted
answer and they are list-style threads, so the threshold is 16.

## Predictions

- **R1.** As in the first set, Jev (timing hidden) is above random at the largest common N (16).
- **R2.** The accepted-accuracy curve does not decline between N = 8 and N = 16: the change is
  positive. This set exists to check whether the rise seen up to N = 8 continues.
- **R3.** Showing timing raises accuracy at N = 16.
