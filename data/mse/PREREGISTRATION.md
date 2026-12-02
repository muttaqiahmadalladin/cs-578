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
