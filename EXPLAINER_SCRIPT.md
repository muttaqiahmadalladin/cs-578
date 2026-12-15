# Explainer: the whole project as questions and answers

Updated 15 December 2026 for the long talk. Use it to prepare for the video, the class and
reviewers. Each answer is short enough to say aloud, and each one ends with the file its numbers
come from. The talk is `slides/talk/578ppt_v4.pptx` and its script is `slides/talk/VIDEO_SCRIPT.md`.

The picture used everywhere is a class of ten students and one teacher. These words are used the
same way in the talk and here:

- A **sample** is one paper: one answer the model gave. Ten samples can hold the same answer many times.
- The **judge** is the teacher: the second model that scores answers. The paper calls it the verifier.
- A **call** is one request to the judge to score one answer.
- A **tie** is two or more different answers that share the top score.
- **Drawing a paper** breaks a tie by picking one of the tied samples at random, so copies count.
  The files call it `draw`.
- **Drawing a slip** breaks a tie by picking one of the tied answers at random, so copies do not
  count. The files call it `value`.
- The **count rule** breaks a tie by taking the tied answer that the most samples gave. The files
  call it `count`.
- A **majority vote** keeps the answer that the most samples gave and uses no judge. The paper and
  the files call it `plurality`.
- A **thinking** judge ran with reasoning effort low. GPT Luna and GPT Terra without the word ran
  with no reasoning.

Where a source says `tie_rules.json`, `judge_map.json`, `limit_disjoint.md` or `reanalysis.md`,
the file is in `results/kaxis/`.

---

## Part 1. The idea

### What is Best-of-N?

Ask a model the same question N times. Let a judge give every answer a score from 0 to 100. Keep
the sample with the top score. In the picture: ten students hand in papers, the teacher scores
them, and the class sends in the paper with the top score.

### What question does the project ask?

Does asking the judge more often always help? The usual belief is yes: ask the judge five times,
average the five scores, and the pick gets better. We show that the answer is no. It depends on
whether the judge is better than a vote that the extra calls take away.

### What is a tie, and why is it a vote?

Take ten papers. Nine give the right answer and one gives a wrong answer. The judge gives both
answers 90. If we break the tie by drawing one of the ten papers, we pick the right answer 9
times in 10, because it is on nine papers. If we drew one slip per answer instead, we would be
right 5 times in 10. So drawing a paper lets the copies vote, and nobody asked for a vote. That is
the hidden majority vote.

### Why would asking more hurt?

Asking again and averaging breaks ties. In the example, suppose the second round gives the right
answer 88 and the wrong one 91 (made-up numbers). Now one answer is on top and wins alone,
however many copies the other has. Everything rests on the judge. A judge that prefers the right
answer 4 times in 5 gets 80%, and the tie gave 90%. To do better than the tie, the judge must be
right more than 9 times in 10.

### What does Theorem 1 say, without the maths?

If the judge's scores carry no information, a smaller tie hurts when the right answer is the most
popular one, and helps when it is the least popular. A worked example: ten papers, six with the
right answer, two with one wrong answer, two with another. If all three answers tie, drawing a
paper is right 6 times in 10, or 60%. If two answers tie, picked at random, the three possible
pairs give 75%, 75% and 0%, which average 50%. If one answer wins alone, it is right 1 time in
3, or 33%. Put the right answer on only two papers and the same sums give 20%, 25% and 33%.
Source: `preprint/main.tex`, Theorem 1. The percentages are arithmetic, not results.

### So is more checking bad?

No. More checking pays when the judge is better than the vote it removes. In our MATH test, three
of four judges gained from five calls. One judge, the one close to guessing, lost.

### Why do copies share a score at all?

In our setup the judge scores each different answer once per call, and every sample with that
answer gets that score. So copies of one answer always tie with each other, and two different
answers tie when the judge gives them the same number. Source: `README.md`,
`experiments/kaxis/judge_map.py`.

---

## Part 2. What we ran and what we found

### What did you actually run?

We took 900 problems from the MATH test set and had GPT Luna answer each one 64 times. In 417
problems the 64 answers hold at least one right answer and at least one wrong answer. Only those
can show a difference between judges, so the main numbers are on them. Four judges then scored
every different answer five separate times. We kept the answers fixed and compared the pick after
one call with the pick after five. Source: `README.md` section "MATH: answer pools",
`results/math_main_pools.json`.

### Who are the four judges?

GPT Luna and GPT Terra with no reasoning, and GPT Terra and GPT Sol with reasoning effort low,
which the talk calls Terra thinking and Sol thinking. The two thinking judges were added after
the main analysis, under an addendum to the analysis plan that was written before their calls.
Source: `data/math/ANALYSIS_PLAN.md`.

### Is the hidden vote really in the data?

Yes, for every judge. We took each judge's scores from one call and broke ties two ways: drawing
a paper and drawing a slip. The scores are the same, so the gap is what the vote adds.

| Task | Judge | Points the vote adds, one call |
|---|---|---|
| MATH | GPT Luna | +9.69 |
| MATH | GPT Terra | +6.23 |
| MATH | Terra thinking | +2.37 |
| MATH | Sol thinking | +1.41 |
| Multiplication | Gemini | +18.29 |
| Multiplication | GPT Luna | +10.44 |
| Multiplication | Jev | +3.52 |

All seven 95% intervals exclude zero. Source: `tie_rules.json` (`vote one`).

### Why are ties so common?

Because these judges mostly use two scores. Between 86% and 100% of the scores from the GPT and
Gemini judges are exactly 0 or exactly 100. Jev is the exception: it gives fine-grained scores.
With one call, the top score was tied on 83.3% of problems for Luna and 58.1% for Terra. With
five calls, 40.8% and 20.1%. Source: `tie_rules.json` (`share at 0 or 100`), `judge_map.json`
(`top tie one`, `top tie all`).

### What happened with five calls instead of one?

| Judge | Right with one call | Right with five | Change, with 95% interval |
|---|---|---|---|
| GPT Luna | 34.20% | 30.72% | −3.49 [−6.32, −0.66] |
| GPT Terra | 53.09% | 60.42% | +7.33 [4.63, 10.13] |
| Terra thinking | 94.40% | 99.12% | +4.72 [3.55, 5.94] |
| Sol thinking | 96.43% | 99.19% | +2.77 [1.95, 3.66] |

Ties are broken by drawing a paper. The judge close to guessing lost 3.5 points. The other three
gained. Source: `tie_rules.json` (`draw`), `judge_map.json`.

### How does that compare with no judge at all?

A plain majority vote is right on 43.88% of these problems. One sample drawn at random is right
37.37% of the time. So Luna with one call, at 34.20%, is below a random sample and below the
vote. The other three judges are above the vote with one call. Source: `tie_rules.json`
(`plurality`, `random sample`, `draw one minus random sample`).

### How do you know Luna's loss is about the vote?

Hand Luna's scores out to the answers at random, so that they carry no information. Then the only
thing five calls can do is break ties. That predicts a loss of 4.65 points. The measured loss is
3.49 points, and the two are not clearly different. Source:
`preprint/appendix.tex`, "The random-assignment reference in more detail".

### Did the real data follow Theorem 1?

Yes, for all four judges on MATH. We split the 417 problems by how popular the right answer is
and measured the change in what the vote adds, from one call to five.

| Judge | Right answer most popular (184 problems) | In between (159) | Right answer least popular (74) |
|---|---|---|---|
| GPT Luna | −13.33 | +0.49 | +6.28 |
| GPT Terra | −10.40 | −0.56 | +5.98 |
| Terra thinking | −4.05 | +0.65 | +3.10 |
| Sol thinking | −0.88 | −0.08 | +1.45 |

All eight intervals in the two end columns exclude zero, and none in the middle column does. This
is the change in the vote, not in accuracy. Terra's accuracy in the first group changed by +2.13,
with an interval that includes zero. In plain words: the vote protects popular answers, right or
wrong. Source: `tie_rules.json` (`by rank`).

### Did you see this on anything besides MATH?

On multiplication, with 66 mixed pools of Gemini's answers, we had three judges. Gemini gained
29.29 points from five calls. GPT Luna changed by −4.52 points, but its interval, −11.30 to 2.78,
includes zero, so that loss is not clear. Jev, a decision model from TypeSafe that returns a
probability that a claim is true, changed by +0.15. Source: `tie_rules.json`, task `mul_gemini`.

### Does the judge's skill alone decide who gains?

No. Jev and Gemini rank answers about equally well with one call, 0.691 and 0.683, and Jev gained
+0.15 points while Gemini gained +29.29. A likely reason is that Gemini's top score was tied on
89.7% of problems and Jev's on 34.8%, so Gemini had many more ties to break. We do not draw a
line through seven points. Source: `tie_rules.json` (`AUROC one`), `judge_map.json` (`top tie one`).

---

## Part 3. Using the vote on purpose

### What is the count rule?

When answers tie at the top, take the tied answer that the most samples gave, and do not draw a
paper. In the ten-paper example it sees nine against one and takes the nine, so it is right every
time in that example. If the popular tied answer is wrong, it picks wrong. It needs no extra
calls, because the system already knows how many samples gave each answer.

### Does the count rule help?

With one call it raised accuracy for all seven pairs of judge and task.

| Task | Judge | Drawing a paper | Count rule | Gain |
|---|---|---|---|---|
| MATH | GPT Luna | 34.20% | 37.87% | +3.67 |
| MATH | GPT Terra | 53.09% | 56.41% | +3.32 |
| MATH | Terra thinking | 94.40% | 95.06% | +0.66 |
| MATH | Sol thinking | 96.43% | 96.71% | +0.29 (interval includes zero) |
| Multiplication | Gemini | 46.51% | 60.61% | +14.10 |
| Multiplication | GPT Luna | 31.32% | 36.52% | +5.20 |
| Multiplication | Jev | 33.49% | 35.45% | +1.97 |

Source: `tie_rules.json` (`count`, `count minus draw, one`).

### Does the count rule fix the loss from extra calls?

No, and we must not say it does. With the count rule, Luna falls from 37.87% with one call to
31.89% with five. That is a loss of 5.98 points, more than the 3.49 under drawing a paper, and
still below the majority vote at 43.88%. The count rule acts only when there is a tie, and five
calls break many ties. It is a better way to break ties. It is not a cure for a weak judge.
Source: `tie_rules.json` (GPT Luna, `count`).

### How do I know whether my judge is good enough?

Check it first. Take 100 problems with known answers. If one call with the count rule beats a
majority vote there, use the judge with five calls. If it does not, use the majority vote.

### Does that check work?

On our data, yes. We chose on 100 of the 417 problems and scored on the other 317, over 2,000
random splits.

| Judge | What the check said | Accuracy following the recipe |
|---|---|---|
| GPT Luna | rejected in 98% of splits | 43.66% (majority vote 43.90%; five calls without the check 30.69%) |
| GPT Terra | accepted every time | 61.31% |
| Terra thinking | accepted every time | 99.52% |
| Sol thinking | accepted every time | 99.28% |

The limit: we designed the check after seeing the results and ran it on the same 417 problems. It
shows the recipe is sensible. It is not a test on new data. Source: `tie_rules.json` (`recipe`).

---

## Part 4. Terms people ask about

### What is AUROC? The talk says "skill".

It is a score for how well a judge ranks answers. Take one right answer and one wrong answer to
the same problem. AUROC is how often the judge gives the right one the higher score, with a tie
counted as half. 0.5 is a coin flip and 1.0 is perfect. With one call, Luna's is 0.520 on MATH and
Terra's is 0.741. Source: `tie_rules.json` (`AUROC one`).

### What does "points" mean?

Percentage points of accuracy. Going from 34.2% right to 30.7% right is a loss of 3.5 points.

### What is a 95% interval? The talk says "range of uncertainty".

A range that we expect to hold the true change, built by resampling the problems many times. If
the range includes zero, we cannot say whether the true change is a gain or a loss.

### What does "borderline after correcting for 20 comparisons" mean?

We compared one call with five at five numbers of samples for each of four judges, which is 20
comparisons. With that many, one can look clear by luck, so we apply a standard correction
(Holm). After it, Luna's loss at 64 samples has p = 0.076, just short of the usual 0.05 line.
Source: `tie_rules.json` (`sweep`, `p Holm`).

---

## Part 5. The hard questions

### Isn't Luna just a bad judge?

Yes, on this task Luna is close to guessing: AUROC 0.520. We say so in the talk. That is the point
of the result and also its limit. You might expect a bad judge to gain nothing from more calls.
Ours lost 3.5 points, because the calls removed a vote that was doing better than the judge.
Source: `tie_rules.json`.

### Luna wrote the answers and also judged them. Is that the real cause?

We cannot separate the two. Luna is weak as a judge and it is rating its own answers, and both
are true of the one judge that lost. Terra and Sol rated Luna's answers, not their own. We state
this as a limit and do not claim the loss holds for a weak judge that rates another model's
answers.

### Does the loss show up with fewer samples?

No. With 8 samples per problem, five calls changed Luna's accuracy by about +0.2 points, which is
no loss. The loss grows with the number of samples and is 3.49 points at 64. So this matters for
systems that draw many samples. Source: `tie_rules.json` (`sweep`).

### Why only the 417 mixed problems? Isn't that cherry-picking?

When all 64 answers are right, or all are wrong, no judge and no tie rule can change the result.
So those problems add nothing but zeros. Over all 900 problems the changes are smaller and keep
their signs: −1.61 points for Luna and +3.40 for Terra. Source: `README.md`, opening summary.

### Did you show that a judge can rank better and still pick worse?

Only in theory. In a model with two answers we prove that more calls can raise AUROC and lower
accuracy at the same time. On natural data we have not shown it with a clear interval. On MATH,
Luna's AUROC went from 0.520 to 0.529 and the interval of that change includes zero. On
multiplication, Luna's AUROC rose by 0.065, interval 0.014 to 0.115, but the fall in accuracy
there has an interval that includes zero. Source: `tie_rules.json` (`AUROC change`).

### Does the gain follow how much the judge's ranking improves?

No, and we do not claim it. Luna on multiplication ranks clearly better with five calls and does
not pick better. Source: `tie_rules.json`, task `mul_gemini`, GPT Luna.

### Does this matter for strong judges?

Less. The thinking judges tie on 13.5% and 8.7% of problems with one call, against 83.3% for
Luna, so there is little vote to lose. They still gained 4.7 and 2.8 points from five calls. For
them, more calls were a small gain. Source: `judge_map.json`.

### How narrow is the setting?

Narrow, and we say so. The answers are short. The judge sees only the final answer and not the
working. One model wrote the answers for each task. All the models are closed commercial ones,
and we did not set their sampling temperature.

---

## Part 6. Answers kept from the last version

These cover side checks that the long talk does not present. Their numbers were checked for the
last version against the files they name.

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

### What about the older results on sampling more answers?

Earlier in the project we varied N, the number of samples, and found that a weak judge can do
worse with more samples. On 100 trivia questions one sample is right 29.7% of the time, and the
judge's favourite of 64 is right 23.9% with Jev and 23.3% with Luna. Those results stand. The
new work changes the other dial, the number of judge calls, and explains the loss through ties.
Source: `results/trivia_checks.json`.

---

## Part 7. What to take away

### What can't you claim?

Four things. That the count rule fixes or removes the loss: it does not. That more calls always
hurt weak judges: we have one clear case, for one judge close to guessing that rated its own
answers. That the judge's skill alone decides who gains: Jev and Gemini say otherwise. And that
"ranks better and picks worse" was seen in real data: it is proved for two answers only.

### What should I do with this?

1. Write down how often your top score is tied, and how you break ties.
2. When scores tie, use the count rule. It costs no extra calls.
3. On about 100 problems with known answers, check that one judge call beats a majority vote.
4. If it does, spend the extra calls. If it does not, use the majority vote.

### What is the one sentence to remember?

A tie is a vote, and extra calls pay only if the judge is better than the vote.

---

## Where each number comes from

| Part | File |
|---|---|
| Tie rules (drawing a paper, drawing a slip, count rule), the vote, majority vote, random sample, scores at 0 or 100, groups by popularity, sweep over the number of samples, the check on 100 problems | `results/kaxis/tie_rules.json`, `python -m experiments.kaxis.tie_rules` |
| One call against five, share of problems with a tie at the top, all seven judge-and-task pairs | `results/kaxis/judge_map.json`, `python -m experiments.kaxis.judge_map` |
| Prediction from scores handed out at random (−4.65) | `preprint/appendix.tex`, "The random-assignment reference in more detail" |
| MATH pools: 900 problems, 417 mixed, 64 answers each | `results/math_main_pools.json`, `README.md` |
| All 900 problems: −1.61 and +3.40 | `README.md`, opening summary |
| Limit check with separate calls | `results/kaxis/limit_disjoint.md` and `.json` |
| Selector that models scores and copies | `results/kaxis/reanalysis.md` |
| The two thinking judges and their plan | `data/math/ANALYSIS_PLAN.md`, addendum of 13 December |
| Trivia | `results/trivia_checks.json` |
| Jev | `README.md`, "Jev verifier" |
| How GPT judges are called | `llm/codex.py` |
| Paper | `preprint/main.tex` |
