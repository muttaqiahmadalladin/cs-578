# Explainer: the whole project as questions and answers

Updated 15 December 2026. Use it to prepare for the video, the class and reviewers. Each answer is
short enough to say aloud, and each one ends with the file its numbers come from. The talk is
`slides/talk/578ppt_v3.pptx` and its script is `slides/talk/VIDEO_SCRIPT.md`.

Three words are used the same way everywhere:

- A **sample** is one answer the model gave. Ten samples can hold the same answer many times.
- The **judge** is the second model that scores answers. The paper calls it the verifier.
- A **call** is one request to the judge to score one answer.

Where a source says `judge_map.json`, `limit_disjoint.md` or `reanalysis.md`, the file is in
`results/kaxis/`.

---

## Part 1. The idea

### What is Best-of-N?

Ask a model the same question N times. Let a judge give every answer a score from 0 to 100. Keep
the answer with the top score. People use it because a model that is often wrong on one try is
often right on at least one of many tries.

### What question does the project ask?

Does asking the judge more times always help? The usual belief is yes: ask the judge five times,
average the five scores, and the pick gets better. We show that the answer is no. It depends on how
good the judge is.

### What is a tie, and why is it a vote?

A tie is two different answers with the same top score. Take ten samples. Nine say the right
answer and one says a wrong answer. The judge gives both answers 90. If we break the tie by
drawing one of the ten tied samples, we pick the right answer 9 times in 10, because it has nine
copies. So the tie works like a majority vote among the tied answers, and nobody had to ask for a
vote.

### Why would asking more hurt?

Asking again and averaging breaks ties. In the example, keep asking until one answer is ahead.
Now each answer has one chance, however many copies it has, and the vote is gone. The judge has to
pick the right answer more than 9 times in 10 to do better than the tie did. A good judge can. A
judge that is close to guessing cannot.

### So is more checking bad?

No. More checking pays when the judge is good enough to beat the vote it destroys. In our MATH
test, three of four judges gained from five calls. One judge, the one close to guessing, lost.

### Why do copies share a score at all?

In our setup an answer is scored once per call and that score is used for every copy of it. So
copies of one answer always tie with each other, and two different answers tie when the judge
gives them the same number. A judge that answers in round numbers such as 90 ties often. Source:
`README.md`, `experiments/kaxis/judge_map.py`.

---

## Part 2. What we ran and what we found

### What did you actually run?

We took 900 problems from the MATH test set, levels 3 to 5, and had GPT Luna answer each one 64
times. In 417 problems the 64 answers hold at least one right answer and one wrong answer. We call
these mixed pools, and only they can show a difference between judges. Four judges then scored
every distinct answer in those pools five separate times. We kept the answers fixed and compared
the pick after one call with the pick after five. Source: `README.md` section "MATH: answer
pools", `results/math_main_pools.json`.

### Who are the four judges?

GPT Luna and GPT Terra with no reasoning, and GPT Terra and GPT Sol with reasoning effort low. The
slides call the last two "thinking" judges. The two thinking judges were added after the main
analysis, under an addendum to the analysis plan that was written before their calls. Sol scored
all 3,545 answers five times, which is 17,725 calls. Source: `data/math/ANALYSIS_PLAN.md`,
`data/math/main_luna/votes_gpt-6.2-sol_effort-low.jsonl`.

### What happened with five calls instead of one?

| Judge | Right with one call | Right with five | Change, with 95% interval |
|---|---|---|---|
| GPT Luna | 34.20% | 30.72% | −3.49 [−6.32, −0.66] |
| GPT Terra | 53.09% | 60.42% | +7.33 [4.63, 10.13] |
| GPT Terra, thinking | 94.40% | 99.12% | +4.72 [3.55, 5.94] |
| GPT Sol, thinking | 96.43% | 99.19% | +2.77 [1.95, 3.66] |

The judge close to guessing lost 3.5 points. The decent judge gained 7.3. The two thinking judges
were already nearly perfect and gained a few points. Source: `judge_map.json`.

### How does that compare with no judge at all?

A plain majority vote, which keeps the most common answer and uses no judge, is right on 43.88% of
these problems. One sample drawn at random is right 37.37% of the time. So Luna as a judge is
below a single random sample, with one call or with five. Terra is above the vote with one call
and further above it with five. Source: `judge_map.json` (`plurality`), `reanalysis.md`.

### How do you know ties are the reason?

Two measurements. First, five calls cut the share of problems with a tie at the top: for Luna
from 83.3% to 40.8%, for Terra from 58.1% to 20.1%. Second, we replayed the same scores under a
rule that ignores copies and picks evenly among the tied distinct answers. The gap between the
usual rule and that rule is what the hidden vote adds. For Luna it is 9.69 points with one call
and 5.10 with five. Source: `judge_map.json` (`top tie`, `vote`).

### What happens if you take the vote away on purpose?

Under the rule that ignores copies, five calls no longer hurt Luna: the change is +1.10 points,
with an interval of −1.31 to 3.60 that includes zero. Under the usual rule the change is −3.49. So
Luna's loss comes from the vote that the extra calls removed, not from Luna's scores getting
worse. Source: `judge_map.json` (`change value`).

### Did you see this on anything besides MATH?

On multiplication, with 66 mixed pools of Gemini's answers, we had three judges. Gemini gained
29.29 points from five calls. GPT Luna changed by −4.52 points, but its interval, −11.30 to 2.78,
includes zero, so that loss is not clear. Jev, a decision model from TypeSafe that returns a
probability that a claim is true, changed by +0.15. Source: `judge_map.json`, `mul_gemini`.

### What does the chart with every judge show?

Seven points, one for each judge on each task. Left to right is how well the judge ranks answers
with one call. Up and down is what five calls did. The judge close to guessing loses. Decent
judges gain the most, because they have many ties to break and the skill to break them. Very
strong judges gain less, because little is left to fix. We do not draw a line through seven
points. Source: `judge_map.json`.

---

## Part 3. Terms people ask about

### What is AUROC?

It is a score for how well a judge ranks answers. Take one right answer and one wrong answer to
the same problem. AUROC is how often the judge gives the right one the higher score, with a tie
counted as half. 0.5 is a coin flip and 1.0 is perfect. Luna's is 0.520 on MATH, Terra's is 0.741,
and the two thinking judges are at 0.965 and 0.980. Source: `judge_map.json` (`AUROC one`).

### What is a majority vote here?

Keep the answer that appears most often among the 64 samples. It needs no judge and no extra
calls. The paper calls it plurality. On the 417 mixed MATH problems it is right 43.88% of the
time. Source: `judge_map.json`.

### What is the "draw rule"?

It is how we break a tie at the top: draw one of the tied samples at random. An answer with nine
copies is nine times as likely to be drawn as an answer with one copy. This is the rule that
makes a tie act like a vote. The other rule, the distinct-answer rule, picks evenly among the
tied answers and ignores how many copies each has.

### What does "points" mean?

Percentage points of accuracy. Going from 34.2% right to 30.7% right is a loss of 3.5 points.

### What is a 95% interval?

A range that we expect to hold the true change, built by resampling the problems many times. If
the range includes zero, we cannot say whether the true change is a gain or a loss.

---

## Part 4. The hard questions

### Isn't Luna just a bad judge?

Yes, on this task Luna is close to guessing: AUROC 0.520. We say so on the slide. That is the
point of the result and also its limit. You might expect a bad judge to gain nothing from more
calls. Ours lost 3.5 points, because the calls removed a vote that was doing better than the
judge. Source: `judge_map.json`.

### Luna wrote the answers and also judged them. Is that the real cause?

We cannot separate the two. Luna is weak as a judge and it is rating its own answers, and both
are true of the one judge that lost. Terra and Sol rated Luna's answers, not their own. We state
this as a limit and do not claim the loss holds for a weak judge that rates another model's
answers.

### Did you show that a judge can rank better and still pick worse?

Only in theory. In a model with two answers we prove that more calls can raise AUROC and lower
accuracy at the same time. We also see it in our data when we set the shares of each answer
ourselves. On natural data we have not shown it with a clear interval. On MATH,
Luna's AUROC went from 0.520 to 0.529 and the interval of that change includes zero. On
multiplication, Luna's AUROC rose by 0.065, interval 0.014 to 0.115, but the fall in accuracy
there has an interval that includes zero. Source: `judge_map.json` (`change AUROC`).

### Why only the 417 mixed problems? Isn't that cherry-picking?

When all 64 answers are right, or all are wrong, no judge and no tie rule can change the result.
So those problems add nothing but zeros. Over all 900 problems the changes are smaller and keep
their signs: −1.61 points for Luna and +3.40 for Terra. Source: `README.md`, opening summary.

### Can your theory predict which judge will lose?

Partly. The theory gives the accuracy that a judge reaches with endless calls. Its sign matched
the measured change in 62 of 67 groups of problems, and in all 39 groups where the measured
change was clear of zero. But the groups share problems, so in effect this is one sign per
judge. It also needs to know which answers are right, so it checks the theory and is not a tool
anyone can deploy. And the limit does not tell you about five calls: the theory has cases where
endless calls are perfect and five calls are still worse than one. Source: `limit_disjoint.md`.

### A reviewer said the limit check used the same calls twice. Is that fixed?

Yes. The prediction now uses calls 1 and 2 only, and the measured change uses calls 3 to 5 only,
so no call is on both sides. With that fix the measured change for Luna is −2.5 points [−5.2,
−0.0] against a predicted margin of −4.4, and for Terra +4.4 [2.1, 6.7] against +13.1. The sign
is right and the size is not. Source: `limit_disjoint.md`.

### Is there a way to pick that more calls cannot hurt?

We built a selector that models both the scores and the number of copies, and picks the answer
most likely to be right under that model. With 64 samples it went from 43.86% to 44.24% for Luna
and from 56.07% to 58.99% for Terra, from one call to five. This is not a guarantee. It never
fell by more than 0.8 points at any step in what we observed, and we chose it after other
versions did worse. One of those fell 4.8 points over ten Luna calls. Source: `reanalysis.md`,
`bayes_variants.md`.

### Why not test open models as judges?

We tried four open Qwen judges. We had set a bar before running them: AUROC of at least 0.55 in a
pilot. The best reached 0.544, so none went into the main experiment. Source: the paper's
open-judge pilot, `results/open_judge_pilot_*.json`.

### Did you control the judge's temperature?

No. We call the GPT judges through the Codex command-line client. Our code sets the model name and
the reasoning effort. It does not set a temperature, and the saved outputs do not report one. So
the spread between repeated calls is whatever that client produces. Source: `llm/codex.py`.

### Does this matter for strong judges?

Less. The thinking judges tie on 13.5% and 8.7% of problems with one call, against 83.3% for
Luna, so there is little vote to lose. They still gained 4.7 and 2.8 points from five calls. For
them, more calls are a small, safe gain. Source: `judge_map.json`.

### What about the older results on sampling more answers?

Earlier in the project we varied N, the number of samples, and found that a weak judge can do
worse with more samples. On 100 trivia questions one sample is right 29.7% of the time, and the
judge's favourite of 64 is right 23.9% with Jev and 23.3% with Luna. Those results stand. The
new work changes the other dial, the number of judge calls, and explains the loss through ties.
Source: `results/trivia_checks.json`.

---

## Part 5. What to take away

### What can't you claim?

Three things. The clear loss is for one judge that is close to guessing and that rated its own
answers, on one benchmark. "Ranks better and picks worse" is proved for two answers and is not
shown on real data. And the theory's limit gives the sign for each judge, not the size, and says
nothing certain about five calls.

### What should I do with this?

1. Record how often your top score is tied, and how you break ties.
2. On a small set of problems with known answers, compare one judge call with a majority vote.
3. If the judge does not beat the vote, use the vote, or a rule that counts copies.
4. If it does, spend the extra calls on the tied answers.

### What is the one sentence to remember?

More checking pays only if the judge is good enough to beat the vote it destroys.

---

## Where each number comes from

| Part | File |
|---|---|
| One call against five, ties, the vote, AUROC, majority vote, all seven judge-and-task pairs | `results/kaxis/judge_map.json`, `python -m experiments.kaxis.judge_map` |
| MATH pools: 900 problems, 417 mixed, 64 answers each | `results/math_main_pools.json`, `README.md` |
| Luna and Terra on MATH, same numbers in the main repo | `results/story.json`, `README.md` table "Judges on the 417 mixed pools" |
| All 900 problems: −1.61 and +3.40 | `README.md`, opening summary |
| Limit check with separate calls | `results/kaxis/limit_disjoint.md` and `.json` |
| Selector that models scores and copies, random sample 37.37% | `results/kaxis/reanalysis.md` |
| The two thinking judges and their plan | `data/math/ANALYSIS_PLAN.md`, addendum of 13 December |
| Trivia | `results/trivia_checks.json` |
| Jev | `README.md`, "Jev verifier" |
| How GPT judges are called | `llm/codex.py` |
| Paper | `preprint/main.tex` |
