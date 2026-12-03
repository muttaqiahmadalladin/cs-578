# Script: what we did and what we found

A read-aloud walkthrough of the project as of 2 December 2026. About eight minutes at a normal
pace. Every number comes from the files in `results/`; the file for each part is named at the end.

---

## 1. The question

Best-of-N is a simple idea. Ask a model the same question N times, have a second model, the
verifier, score every answer, and keep the answer with the highest score.

The usual belief is that more samples can only help. Our project asks when that is false. If the
verifier is imperfect, every extra sample is also one more chance for a wrong answer to get a
high score. So accuracy can go up, flatten, or come back down as N grows. We wanted to see which
one happens, and why.

## 2. The idea behind the maths

For one question, sort the verifier's scores into levels. Two things matter at each level: how
often an answer lands there, and how often an answer at that level is correct.

As N grows, the winner comes more and more from the top level. So with endless samples, accuracy
becomes "how often is a top-scored answer correct". If the top level is the most reliable level,
more samples always help. If some lower level is more reliable than the top one, accuracy rises
for a while and then falls.

This formula and the theorem about its shape are prior work, by Dorner and co-authors and by Gui
and co-authors. We say so in the paper. Our contribution is the experiments.

## 3. The data

We collected everything ourselves and saved every model answer.

**Multiplication, Gemini answers.** Gemini Flash multiplied two numbers of five, six or seven
digits in its head. 96 problems, 64 answers each. Exact grading.

**Multiplication, Luna answers.** GPT Luna did the same with four- and five-digit numbers. 50
problems, 128 answers each. Luna is weaker: 48 percent right at four digits, 7 percent at five.

**Trivia.** 100 questions from SimpleQA whose answer is a number or a date, 64 Luna answers
each. About 30 percent of single answers are right.

**Math Stack Exchange.** No generator here. We took 200 questions where the asker accepted
exactly one answer, with 8 to 23 human answers each, 1,907 answers in total, and later 99 more
questions with 16 to 29 answers. The verifier's job is to pick the accepted answer. We also had
Luna and Terra reword every answer four times each, 15,256 rewrites.

**Stronger generators.** Terra and Sol answered Luna's multiplication and trivia problems, 64
times each, 19,200 answers.

**Three verifiers.** Gemini Flash and GPT Luna rate an answer from 0 to 100 without working it
out. Jev returns a probability. Each verifier scored each distinct answer up to five separate
times, so we can compare one call with the average of five.

One detail matters throughout: an answer is scored once and the score is reused wherever that
answer repeats. So ten copies of the right answer are one candidate, while the wrong answers
keep piling up as different candidates.

## 4. Result one: more verifier calls help one verifier and hurt another

On the same 85 multiplication problems and the same answers, we went from one verifier call to
five.

For Gemini, five calls raised accuracy at N equals 64 from 58.5 percent to 81.2 percent. For
Luna, the drop between N equals 8 and N equals 64 got worse, from 4.3 points to 8.8. Jev drops
about 8 to 9 points either way.

So "average more verifier calls" is not a safe fix. It sharpens whatever the verifier already
believes, right or wrong.

## 5. Result two: the decline is real, and it shows up on trivia too

With Jev on Gemini's multiplication answers, accuracy peaks at 52.5 percent at N equals 6 and is
down to 44.0 percent at N equals 64. From 8 to 64 that is a loss of 8.1 points, and the interval
excludes zero.

On trivia it is worse. Best-of-64 is below a single sample: 5.8 points lower with Jev and 6.5
with Luna. Both verifiers are at chance at telling right from wrong there.

We wrote down two predictions for trivia before scoring, about rounding scores and about
averaging calls. Neither was confirmed. We report that.

## 6. Result three: Math Stack Exchange

Here accuracy rises with N. Jev picks the accepted answer 25 percent of the time from 8
answers, against 11 percent for a random pick. Telling Jev when each answer was posted adds 9
points. On the larger set it keeps rising up to N equals 16. Without the timing, Jev does no
better than picking the earliest answer.

Then the rewrite experiment. We put one target answer in a field of rivals and their rewordings
and grew the field to 64. Against a reference where a rewrite gets the same score as its source,
the target wins 10.3 points less often at N equals 64. Rewording alone, with no new ideas,
creates rivals that outscore the right answer.

## 7. Result four: the simulation

We kept each verifier's real scores and set the generator's accuracy by hand, from 0 to 1.

At accuracy 0 the curve is flat at zero. At exactly 1 it is flat at one. In between, every curve
heads to the same ceiling: how often the verifier's top-scored answer is correct. A generator
below that ceiling gains from sampling. A generator above it loses. For Jev the ceiling is
around 0.27 to 0.37, so in the simulation even a 90 percent accurate generator falls to about
52 percent at N equals 64.

## 8. Result five: checking the simulation on real generators

That last claim is a simulation, so we tested it. We used Luna's scored answers to predict what
happens to Terra and Sol, which are stronger.

On trivia the prediction worked for both. Terra loses 5.3 points, we predicted 6.5. Sol loses
10.5, we predicted 11.6.

On multiplication it did not work. Terra's wrong answers are almost never the ones Luna gave, and
the prediction was off. Sol was 99.9 percent correct and lost nothing.

So the simulation holds where models make the same mistakes and fails where they make different
ones. The paper now says exactly that.

## 9. Where this leaves us

What is solid: the decline with weak verifiers on two tasks, the opposite effect of extra
verifier calls for Gemini and Luna, and the rewording result.

What is weaker: the tasks are small, the verifiers are not well known, and the break-even rule
is only partly confirmed.

It is a workshop paper today. `CONFERENCE_PLAN.md` lists what a conference version needs, mainly
standard benchmarks such as MATH-500 and GSM8K with an open verifier. The ICLR 2027 main deadline
has passed, so the targets are a workshop, ICML, TMLR or NeurIPS.

---

## Where each number comes from

| Part | File |
|---|---|
| One call against five | `paper/tab_votes_paired.tex`, `paper/make_votes_figure.py` |
| Jev peak and decline on multiplication | `results/revision_checks.json` |
| Trivia | `results/trivia_checks.json`, `data/trivia/PREREGISTRATION.md` |
| Stack Exchange, both sets | `results/mse_checks.json`, `results/mse_checks_large16.json` |
| Rewrites | `results/mse_field.json`, `results/mse_paraphrase.json` |
| Simulation | `results/simulate_base.json`, `figures/fig_sim.png` |
| Real generators | `results/transfer.json`, `data/transfer/PREREGISTRATION.md` |
| Paper | `paper/main.pdf` |
