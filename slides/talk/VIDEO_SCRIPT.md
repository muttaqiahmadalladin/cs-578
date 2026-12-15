# Video script: A Tie Is a Vote

Long version for CS 578, spoken over the deck `slides/talk/578ppt_v4.pptx` (23 slides).

- **Total:** 3,665 spoken words, about 27:09 at 135 words a minute. The hard limit is 30:00.
- **About 25 minutes:** skip slides 12, 15 (3,359 words, about 24:53).
- **About 12 minutes:** say only slides 1, 2, 4, 5, 6, 8, 11, 13, 21, 23 (1,590 words, about 11:47). That means skipping slides 3, 7, 9, 10, 12, 14, 15, 16, 17, 18, 19, 20, 22. For 10 minutes, also leave out points two and three on slide 21 and the last paragraph of slide 11.
- Slides marked **[skip for the short version]** below are the ones the 12-minute version leaves out. Every slide left in still makes sense without them.

## How to use this file

- Each section is one slide. Under the heading are the speaker, the time and the word count, then the exact words to say.
- The same words are in the speaker notes of the deck. `python slides/talk/make_v4.py` reads them from this file, so edit the words here and rebuild.
- Short paragraphs are breaths. Pause between them.
- Numbers are said to one decimal. The table at the end gives the exact value and its source file.

## The one picture

A class of ten students and one teacher. Use these words the same way all the way through.

| In the picture | The word we use | What it is in the experiment |
|---|---|---|
| One student's paper | sample | one answer the model gave to the question |
| What is written on the paper | answer | the final answer; several samples can give the same one |
| The teacher | judge | a second model that scores answers (the paper says verifier) |
| One round of grading | call | one request to the judge to score one answer |
| Two answers with the same top score | tie | the same |
| Draw a paper from the hat | drawing a paper | pick a tied sample at random (the paper's random-sample rule) |
| Draw a slip, one per answer | drawing a slip | pick a tied answer at random, ignoring copies |
| Go with what most papers say | majority vote | keep the most frequent answer, no judge (the paper says plurality) |
| In a tie, take the answer on the most papers | count rule | the most frequent tied answer |
| Terra thinking, Sol thinking | thinking judge | GPT Terra and GPT Sol with reasoning effort low |

## The story in five sentences

1. Does asking the judge more often always help? No.
2. A tie between answers is a hidden majority vote, and asking again takes it away.
3. So extra calls pay only if the judge is better than the vote. On 417 MATH problems, five calls cost the weakest judge 3.5 points and gained the other three 2.8 to 7.3.
4. The count rule uses the vote on purpose and costs nothing, but it does not rescue a weak judge.
5. So check on 100 labelled problems that your judge beats a majority vote before paying for more calls.

## Who says what

Three speakers, one long block each, so one person can also read it all. The words do not depend on who speaks, except the names on slides 1 and 23.

| Slides | Speaker | Words | Time |
|---|---|---|---|
| 1 to 7 | Nalin Rajput | 1,123 | 8:19 |
| 8 to 15 | Sai Dhanush Bharata | 1,292 | 9:34 |
| 16 to 23 | Muttaqi Ahmad Alladin | 1,250 | 9:16 |

---

## Slide 1: A Tie Is a Vote

**Speaker:** Nalin Rajput · **Time:** 0:00 to 0:48 · **Words:** 109

Hello. I'm Nalin Rajput, and with me are Muttaqi Ahmad Alladin and Sai Dhanush Bharata. Our project is called A Tie Is a Vote.

Many AI systems now check their own answers. One model writes several answers, and a second model, a judge, picks the best one. A common belief is that asking the judge more often can only help. We asked: is that always true?

The answer is no. The reason is something small that is easy to miss: what happens when two answers get the same score.

We will go slowly and use one picture the whole way. You do not need to know any machine learning.

## Slide 2: What picture should you keep in mind?

**Speaker:** Nalin Rajput · **Time:** 0:48 to 2:01 · **Words:** 163

What picture should you keep in mind? A class of ten students and one teacher.

The teacher writes one math question on the board. Each of the ten students hands in a paper with a final answer on it. The teacher gives each answer a score from 0 to 100. Then the class sends one paper to the principal: the paper with the top score.

In AI, the ten students are really one model that we ask the same question ten times. Each try is one paper, and we call each paper a sample. Several samples can carry the same answer, just as several students can write the same number.

The teacher is a second AI model. We call it the judge. Our paper calls it the verifier, and that is the same thing.

The whole method has a name: Best-of-N. N is the number of samples. Take N samples, let the judge score them, and keep the one with the top score.

## Slide 3: Can the judge be wrong?

**Speaker:** Nalin Rajput · **Time:** 2:01 to 3:05 · **Words:** 145 · **[skip for the short version]**

Can the judge be wrong? Yes, and often.

A teacher can give a wrong answer a high score, and so can an AI judge. An AI judge is also not steady. Ask it to score the same answer twice, and it may give two different scores.

So people use a natural fix. Ask the judge again, and again, and average the scores. Each time we ask the judge to score one answer is called a call. On the slide, three calls give 90, 70 and 80, and the average is 80. That is an example we made up, not a result.

It seems obvious that five calls are better than one. So here is our question. Does asking the judge more often always help us pick the right answer?

We will show that it does not. To see why, we need to look at ties.

## Slide 4: What if two answers get the same score?

**Speaker:** Nalin Rajput · **Time:** 3:05 to 4:14 · **Words:** 155

What happens if two different answers get the same score? We call that a tie, and we have to break it somehow.

Here is the example we will use for the whole talk. Ten papers. Nine of them give the right answer. One gives a wrong answer.

The teacher does not grade ten papers. The teacher grades each different answer once, and every paper with that answer gets that score. So there are only two answers to grade.

Suppose the teacher gives both answers 90. That is a tie at the top. All ten papers now carry a score of 90.

The simplest way to break the tie is to put the ten papers in a hat and draw one. That is what a system does when it picks at random among its top samples.

How often do we draw the right answer? Nine of the ten papers have it. So nine times in ten.

## Slide 5: Why is a tie a hidden vote?

**Speaker:** Nalin Rajput · **Time:** 4:14 to 5:23 · **Words:** 155

Why do we call that a hidden vote? Because the copies counted, and nobody asked them to.

Think about another way to break the same tie. Write each different answer on one slip. Two answers, so two slips. Draw a slip. Now we are right one time in two.

Same answers, same scores, same judge. Drawing a paper is right nine times in ten. Drawing a slip is right five times in ten. The whole difference is that the right answer was on nine papers, and each paper was one ticket in the hat.

That is what a majority vote does. A majority vote means: forget the judge, and keep the answer that the most papers agree on. When we draw a paper from a tie, the popular answer usually wins. So the tie is quietly running a vote among the tied answers.

That is the title of our project. A tie is a vote.

## Slide 6: What does asking the judge again do?

**Speaker:** Nalin Rajput · **Time:** 5:23 to 6:37 · **Words:** 166

So what does asking the judge again do? It breaks the tie, and the vote goes with it.

Go back to the ten papers. Both answers had 90. Now we ask the teacher to score both answers again, and we average. This time the averages differ a little. Say the right answer gets 88 and the wrong answer gets 91. Those are made-up numbers.

The tie is broken. One answer is on top, and it wins alone. It no longer matters that nine papers said the other thing.

Now everything rests on the judge. Suppose this teacher, comparing these two answers, prefers the right one four times in five. That sounds like a good teacher. Four in five is 80 percent. But the hat gave us nine in ten, which is 90 percent.

We asked a fairly good judge for more help, and we got worse. To do better than the tie, the judge has to pick the right answer more than nine times in ten.

## Slide 7: When does losing a tie hurt?

**Speaker:** Nalin Rajput · **Time:** 6:37 to 8:19 · **Words:** 230 · **[skip for the short version]**

When does losing a tie hurt? When the right answer is the popular one. That is the first theorem in our paper. Here is the idea, with numbers you can check in your head.

Ten papers again, but three different answers. Six papers give the right answer. Two give one wrong answer, and two give another. Now imagine a judge that knows nothing, so the top scores land on answers at random.

If all three answers tie, we draw from ten papers, and six are right. Sixty percent.

If only two answers tie at the top, there are three possible pairs. Two of those pairs hold the right answer, with six papers against two. That is six in eight, or 75 percent. The third pair holds two wrong answers, so zero. The average of 75, 75 and zero is 50 percent.

If one answer wins alone, it is the right one a third of the time. 33 percent.

Sixty, fifty, thirty-three. Each time the tie shrinks, we lose.

And it flips. If the right answer were on only two of the papers, the same sums give 20, 25 and 33, so a smaller tie would help.

The theorem says this holds in general for a judge whose scores carry no information. Smaller ties hurt when the right answer is the most popular, and help when it is the least popular.

## Slide 8: How did we test this?

**Speaker:** Sai Dhanush Bharata · **Time:** 8:19 to 9:34 · **Words:** 168

That was the idea. How did we test it on real models?

We took 900 problems from a standard collection of math problems called MATH. A model called GPT Luna answered each problem 64 times. So here the class has 64 students, not ten.

On some problems all 64 papers were right, and on some all 64 were wrong. There, no judge can change anything. That leaves 417 problems where the pile holds at least one right answer and at least one wrong answer. All our main numbers are on those 417.

Then four judges scored every different answer, five separate times. Two are quick judges that score without thinking first: GPT Luna and GPT Terra. Two are judges that think a little before they score. We call them Terra thinking and Sol thinking.

Two things to know. The judge sees only the final answer, not the working. And we never change the answers. We keep the same papers, and compare one call with the average of five.

## Slide 9: Is the hidden vote really there?

**Speaker:** Sai Dhanush Bharata · **Time:** 9:34 to 10:46 · **Words:** 163 · **[skip for the short version]**

First question for the data. Is the hidden vote really there? Yes, for every judge in our experiment.

Why run this check? Because the vote is only a story until we measure it. We took each judge's scores from one call and broke ties in the two ways you saw. Once by drawing a paper, where copies count. Once by drawing a slip, where each answer gets one ticket. The scores are the same both times, so the gap is what the hidden vote adds.

For Luna on the math problems, the vote adds 9.7 points. A point means one percentage point of problems answered right. For Terra it adds 6.2 points. For the two thinking judges it adds 2.4 and 1.4, because they tie less often.

We also had a second task, multiplying large numbers, with three judges. There the vote adds 18.3, 10.4 and 3.5 points.

In all seven cases, the range of uncertainty stays above zero. The vote is real.

## Slide 10: Why are ties so common?

**Speaker:** Sai Dhanush Bharata · **Time:** 10:46 to 11:49 · **Words:** 142 · **[skip for the short version]**

Why would ties be common enough to matter? Because these judges mostly use just two scores: 0 and 100.

We allowed any score from 0 to 100. But for the GPT and Gemini judges, between 86 and 100 percent of the scores were exactly 0 or exactly 100. If a teacher only ever writes "perfect" or "zero", many different answers share the top score.

The chart shows how often the top score was shared by different answers. With one call, Luna had a tie at the top on 83 percent of the problems. With five calls, 41 percent. For Terra it goes from 58 percent to 20. The thinking judges tie much less to begin with.

So two things are true. Ties are common. And asking again breaks many of them. Every broken tie takes away a piece of the hidden vote.

## Slide 11: What did five calls do to the weakest judge?

**Speaker:** Sai Dhanush Bharata · **Time:** 11:49 to 13:09 · **Words:** 180

Now the main experiment. What did five calls do to the weakest judge? It got worse.

Why look at this judge first? Because the idea says the danger is a judge that cannot beat the vote, and Luna is that judge. On these problems it is close to guessing.

With one call, keeping Luna's top answer was right on 34.2 percent of the problems. With five calls averaged, 30.7 percent. That is a loss of 3.5 points, for five times the cost. The range of uncertainty runs from a loss of 6.3 points to a loss of 0.7, so it does not include zero.

Now look at the other two bars. They use no judge at all. Hand in one paper at random: 37.4 percent. Take a majority vote: 43.9 percent. So Luna with one call is already below a random paper, and well below the vote. Asking it four more times pushed it further down.

One caution. Luna also wrote these answers, so it is grading its own work. We cannot separate being a weak judge from grading yourself.

## Slide 12: Is that loss just the lost vote?

**Speaker:** Sai Dhanush Bharata · **Time:** 13:09 to 14:02 · **Words:** 118 · **[skip for the short version]**

Is that loss really about the vote, or did Luna's scores get worse with more calls? It is about what losing the vote alone would predict.

Here is the check. Take Luna's scores and hand them out to the answers at random, like shuffling the grades before giving the papers back. Now the scores know nothing about which answer is right. The only thing five calls can still do is break ties.

In that shuffled version, five calls would cost 4.65 points. The loss we measured with the real scores is 3.5 points, and the two are not clearly different.

So for this judge, the extra calls break ties, the vote goes, and nothing better takes its place.

## Slide 13: What did five calls do to the better judges?

**Speaker:** Sai Dhanush Bharata · **Time:** 14:02 to 15:09 · **Words:** 151

What about the better judges? All three gained.

GPT Terra, the quick but decent judge, went from 53.1 percent with one call to 60.4 with five. That is a gain of 7.3 points. Terra thinking went from 94.4 to 99.1, a gain of 4.7. Sol thinking went from 96.4 to 99.2, a gain of 2.8.

The dashed line on the chart is the majority vote, at 43.9 percent. Luna is below the line, and it loses. The other three are above the line with one call, and they gain.

These judges lost some of the hidden vote too, when their ties broke. The difference is that they had something better to put in its place. Their judgment is worth more than the vote it removes.

So does asking the judge more often always help? No. Did it help the judges that were already better than the vote? In our data, yes.

## Slide 14: Did the real data follow that idea?

**Speaker:** Sai Dhanush Bharata · **Time:** 15:09 to 16:30 · **Words:** 182 · **[skip for the short version]**

Our theorem said that losing the vote hurts when the right answer is the popular one, and helps when it is the rare one. Did the real data do that? Yes, for all four judges.

We sorted the 417 problems into three groups. In 184 problems the right answer was the most popular answer in the pile. In 74 problems it was the least popular. The other 159 are in between.

Then we measured what the hidden vote added with one call, and with five. Where the right answer was the most popular, the vote's help fell for every judge. For Luna it fell by 13.3 points. Where it was the least popular, the vote's help rose for every judge. For Luna it rose by 6.3 points. In between, no judge showed a clear change.

So the vote protects popular answers, right or wrong. Take the vote away, and popular right answers suffer, while rare right answers get a chance.

One caution. This is the change in the vote, not in accuracy. For Terra, accuracy in the first group did not fall.

## Slide 15: Does the judge's skill alone decide it?

**Speaker:** Sai Dhanush Bharata · **Time:** 16:30 to 17:53 · **Words:** 188 · **[skip for the short version]**

Can we tell from a judge's skill alone whether more calls will help? No.

Here is a simple measure of skill. Give the judge one right answer and one wrong answer to the same problem. How often does it score the right one higher? A coin flip gets 50 percent. Luna on the math problems gets 52. Terra gets 74.

On this chart, left to right is that skill with one call. Up and down is what five calls did. Each dot is one judge on one task.

Look at two dots from the multiplication task, Jev and Gemini. They have almost the same skill, 69 and 68 percent. Jev's change from five calls was 0.15 points, which we cannot tell from zero. Gemini gained 29.3 points. A likely reason is that Gemini's top score was tied on 90 percent of problems, so it had many ties to break. Jev gives fine-grained scores, and it tied on 35 percent.

So skill alone does not decide it. Another question told us more: does the judge already beat a majority vote with one call? Gemini did, and Jev did not.

## Slide 16: Can we use the vote on purpose?

**Speaker:** Muttaqi Ahmad Alladin · **Time:** 17:53 to 19:09 · **Words:** 171 · **[skip for the short version]**

So far the vote was an accident. Can we use it on purpose? Yes, with one small change that we call the count rule.

The count rule says this. When answers tie at the top, do not draw a paper. Count the papers, and take the tied answer that the most papers agree on.

Back to our ten papers. Nine give the right answer, one gives a wrong answer, and both score 90. Drawing a paper was right nine times in ten. The count rule looks at the tie, sees nine against one, and takes the nine. In this example it is right every time.

It is not magic. If the popular answer in the tie is a wrong one, the count rule picks wrong. It helps when the right answer tends to be the popular one.

And notice what it costs. Nothing. There are no extra calls to the judge. We already know how many papers gave each answer. We only change what we do when there is a tie.

## Slide 17: Does the count rule help?

**Speaker:** Muttaqi Ahmad Alladin · **Time:** 19:09 to 20:14 · **Words:** 145 · **[skip for the short version]**

Does the count rule help on real data? Yes. With one call it raised accuracy for all seven pairs of judge and task, and six of the seven gains are clear of zero.

For Luna on the math problems, accuracy went from 34.2 percent to 37.9. That is 3.7 points for free. For Terra, 53.1 to 56.4, a gain of 3.3.

On multiplication, Gemini went from 46.5 percent to 60.6. That is 14.1 points without one extra call. Luna on multiplication gained 5.2 points, and Jev gained 2.0.

For the thinking judges the gain is small, 0.7 and 0.3 points, because they rarely tie. For Sol, the range of uncertainty includes zero, so we do not claim a gain there.

So if your system already knows how many samples gave each answer, use that when scores tie. It is the cheapest improvement in this talk.

## Slide 18: Does the count rule rescue a weak judge?

**Speaker:** Muttaqi Ahmad Alladin · **Time:** 20:14 to 21:30 · **Words:** 171 · **[skip for the short version]**

Now a question we hoped would have a happier answer. Does the count rule rescue a weak judge from the harm of extra calls? No.

Take Luna with the count rule. With one call it is right on 37.9 percent of problems. With five calls it falls to 31.9. That is a loss of 6.0 points, which is more than the 3.5 it lost under the old rule.

Why? The count rule only acts when there is a tie. Five calls break many of the ties. With fewer ties, the count rule has fewer chances to help, and the weak judge decides more problems on its own.

Either way, Luna stays below the plain majority vote at 43.9 percent.

So we want to be exact about what the count rule is. It is a better way to break ties. It is not a cure for a judge that cannot tell right from wrong. For that judge, the answer is not to ask more often. It is to stop using the judge.

## Slide 19: How do you know if your judge is good enough?

**Speaker:** Muttaqi Ahmad Alladin · **Time:** 21:30 to 22:32 · **Words:** 139 · **[skip for the short version]**

So everything depends on the judge. How do you know if yours is good enough? Test it against the majority vote before you pay for more calls.

Here is the recipe. Take 100 problems where you already know the right answers. On those, measure two things. First, how often the plain majority vote is right. That needs no judge. Second, how often your judge is right with one call and the count rule.

Then decide. If the judge beats the vote, keep the judge, and go ahead and ask it five times. If the judge does not beat the vote, drop the judge and use the majority vote.

A school would do the same. Before paying a teacher for five rounds of grading, check on a small pile of papers whether one round beats the answer most students gave.

## Slide 20: Does the check work?

**Speaker:** Muttaqi Ahmad Alladin · **Time:** 22:32 to 23:47 · **Words:** 169 · **[skip for the short version]**

Does that check work? On our data, yes. It turned the weak judge away and kept the good ones.

We tried it like this. Split the 417 problems at random into 100 for the check and 317 to score the result. Repeat that 2,000 times with different splits.

For Luna, the check said "do not use this judge" in 98 percent of the splits. Following the recipe gave 43.7 percent, almost the same as the majority vote at 43.9. Without the check, five calls to Luna under the old rule gave 30.7 percent on the same problems. So the check saved about 13 points.

For Terra and the two thinking judges, the check said "use the judge" every time. With five calls and the count rule they reached 61.3, 99.5 and 99.3 percent.

One honest note. We designed this check after seeing the results, and we ran it on the same 417 problems. So it shows that the recipe is sensible. It is not a test on new data.

## Slide 21: What did we not show?

**Speaker:** Muttaqi Ahmad Alladin · **Time:** 23:47 to 25:19 · **Words:** 207

What did we not show? Quite a lot, and you should know it.

One. We found one clear loss, for one weak judge that also graded its own answers. That is one case, not a law.

Two. The loss depends on how many samples there are. With 8 samples per problem there was no loss. The change was about plus 0.2 points. The loss appears as the pile grows, and at 64 samples it is the 3.5 points you saw. We made 20 such comparisons across pile sizes and judges. When we correct for that, this one result is borderline, not firm.

Three. Our numbers are for the 417 problems where a judge can matter. Over all 900 problems the changes are smaller: minus 1.6 points for Luna and plus 3.4 for Terra.

Four. The setting is narrow. The answers are short, and the judge sees only the final answer. One model wrote the answers for each task. All the models are closed commercial ones, and we did not set how random their output is.

Five. We proved, for a case with two answers, that a judge can rank answers better with more calls and still pick worse. We have not seen that clearly in real data.

## Slide 22: What should you do?

**Speaker:** Muttaqi Ahmad Alladin · **Time:** 25:19 to 26:08 · **Words:** 112 · **[skip for the short version]**

So what should you do if you build one of these systems? Four things.

One. Write down how often your top score is tied, and how you break ties. We saw that it can move the result by several points.

Two. When scores tie, use the count rule. Take the tied answer that the most samples gave. It costs no extra calls.

Three. Before you pay for more judge calls, run the check. On about 100 problems with known answers, see whether one call to your judge beats a plain majority vote.

Four. If it does, spend the extra calls. If it does not, use the majority vote and save the money.

## Slide 23: What should you remember?

**Speaker:** Muttaqi Ahmad Alladin · **Time:** 26:08 to 27:09 · **Words:** 136

What should you remember? Three sentences.

A tie is a vote. When copies of an answer share a score and we draw a paper to break the tie, the popular answer usually wins.

Asking the judge again breaks ties, and takes that vote away.

So extra calls pay only if the judge is better than the vote. In our math experiment, five calls cost the weakest judge 3.5 points, and gained the three better judges between 2.8 and 7.3.

Think of the ten papers one last time. Nine say one thing, one says another, and the teacher gives them the same score. Before you ask the teacher again, ask yourself: is this teacher right more than nine times in ten?

Thank you. We are Nalin, Muttaqi and Sai Dhanush, and we are happy to take questions.

---

## The one sentence per slide

If you lose your place, say this sentence and move on.

| Slide | The one sentence |
|---|---|
| 1 | Asking the judge more often does not always help. |
| 2 | Best-of-N keeps the sample the judge scores highest. |
| 3 | The usual fix for a judge that can be wrong is to ask it again. |
| 4 | Nine right papers and one wrong paper tie at 90, and drawing a paper is right 9 times in 10. |
| 5 | Drawing a paper lets the copies count, so a tie is a hidden majority vote. |
| 6 | Asking again breaks the tie, and then the judge has to beat 9 in 10. |
| 7 | Losing a tie hurts when the right answer is the popular one. |
| 8 | 417 MATH problems, 64 answers each, four judges, five calls each, same answers throughout. |
| 9 | The hidden vote adds accuracy for every judge in the experiment. |
| 10 | Judges mostly say 0 or 100, so ties are common, and five calls break many of them. |
| 11 | Five calls cost the weakest judge 3.5 points. |
| 12 | That loss is about what losing the vote alone would predict. |
| 13 | The three judges that beat the vote gained from five calls. |
| 14 | In the real data the vote fell where the right answer was popular and rose where it was rare. |
| 15 | Two judges with the same skill gained 0.15 and 29.3 points, so skill alone does not decide. |
| 16 | The count rule takes the tied answer on the most papers, and costs no calls. |
| 17 | With one call the count rule helped every judge. |
| 18 | The count rule does not rescue a weak judge from extra calls. |
| 19 | Check on 100 labelled problems whether one call beats a majority vote. |
| 20 | The check rejected the weak judge and kept the good ones. |
| 21 | One clear loss, one weak judge, one narrow setting. |
| 22 | Log ties, use the count rule, run the check, then decide on extra calls. |
| 23 | A tie is a vote, and extra calls pay only if the judge is better than the vote. |

## What we must not say

- That the count rule fixes or removes the loss. It does not: slide 18.
- That more calls always hurt weak judges. We have one clear case.
- That the gain follows how much the judge's ranking improves, or that the judge's skill alone decides it: slide 15.
- That the check on slide 20 was a test on new data. It used the same 417 problems, after the fact.

## Where the spoken numbers come from

`tie_rules.json` is `results/kaxis/tie_rules.json`, written by `python -m experiments.kaxis.tie_rules`.
`judge_map.json` is `results/kaxis/judge_map.json`, written by `python -m experiments.kaxis.judge_map`.
In both files the paper's names are used: `draw` is drawing a paper, `value` is drawing a slip,
`count` is the count rule, `plurality` is the majority vote, `one` is one call and `all` is five calls.

| Slide | Said | Exact value | Source |
|---|---|---|---|
| 3 | 90, 70, 80, average 80 | made-up example | none |
| 4 to 6, 16 | ten papers, nine right, one wrong, score 90, 9 in 10, 5 in 10, 88 and 91, 4 in 5 | the paper's running example, not a result | `preprint/main.tex`, introduction |
| 7 | 60, 50, 33 and 20, 25, 33 | worked example: 6/10; (6/8 + 6/8 + 0)/3; 1/3; and 2/10; (2/8 + 2/4 + 0)/3; 1/3 | arithmetic; Theorem 1 in `preprint/main.tex` |
| 8 | 900 problems, 64 answers, 417 mixed | same | `results/math_main_pools.json`, `README.md` |
| 9 | vote adds 9.7, 6.2, 2.4, 1.4 (MATH) | 9.69, 6.23, 2.37, 1.41 | `tie_rules.json`, `vote one` |
| 9 | vote adds 18.3, 10.4, 3.5 (multiplication) | 18.29, 10.44, 3.52 | `tie_rules.json`, `vote one`, task `mul_gemini` |
| 10 | 86 to 100 percent of scores are 0 or 100 | 86.1% to 99.9% over the GPT and Gemini judges; Jev 2.2% | `tie_rules.json`, `share at 0 or 100` |
| 10 | ties 83 to 41, 58 to 20 | 83.3% to 40.8%, 58.1% to 20.1% | `judge_map.json`, `top tie one`, `top tie all` |
| 11 | 34.2 to 30.7, loss 3.5, range 6.3 to 0.7 | 34.20, 30.72, -3.49 [-6.32, -0.66] | `tie_rules.json`, GPT Luna, `draw` |
| 11 | random paper 37.4, majority vote 43.9 | 37.37, 43.88 | `tie_rules.json`, `random sample`, `plurality` |
| 12 | shuffled scores would cost 4.65 | -4.65; measured minus shuffled +1.17 [-1.40, 3.77] | `preprint/appendix.tex`, "The random-assignment reference in more detail" |
| 13 | Terra 53.1 to 60.4, gain 7.3 | 53.09, 60.42, +7.33 [4.63, 10.13] | `tie_rules.json`, GPT Terra, `draw` |
| 13 | Terra thinking 94.4 to 99.1, gain 4.7 | 94.40, 99.12, +4.72 [3.55, 5.94] | `tie_rules.json`, `gpt-6.1-terra_effort-low`, `draw` |
| 13 | Sol thinking 96.4 to 99.2, gain 2.8 | 96.43, 99.19, +2.77 [1.95, 3.66] | `tie_rules.json`, `gpt-6.2-sol_effort-low`, `draw` |
| 14 | groups of 184, 159 and 74 problems | same | `tie_rules.json`, `by rank` |
| 14 | Luna's vote fell 13.3, rose 6.3 | -13.33 [-15.51, -11.24], +6.28 [4.19, 8.44] | `tie_rules.json`, `by rank`, `change vote` |
| 14 | chart: other judges | most popular: Terra -10.40, Terra thinking -4.05, Sol thinking -0.88; least popular: +5.98, +3.10, +1.45; in between: +0.49, -0.56, +0.65, -0.08 | same |
| 14 | Terra's accuracy in the first group did not fall | +2.13 [-1.37, 5.50] | `tie_rules.json`, `by rank`, `change draw` |
| 15 | skill 52 and 74 (MATH), 69 and 68 (multiplication) | AUROC with one call: 0.520, 0.741, 0.691, 0.683; a tie counts as half | `tie_rules.json`, `AUROC one` |
| 15 | Jev 0.15, Gemini 29.3 | +0.15 [-4.23, 4.69], +29.29 [22.07, 36.27] | `tie_rules.json`, `draw`, `change` |
| 15 | Gemini beat a majority vote with one call, Jev did not | 46.51 and 33.49 against 44.70 | `tie_rules.json`, `draw`, `plurality`, task `mul_gemini` |
| 15 | ties on 90 and 35 percent | 89.7%, 34.8% | `judge_map.json`, `top tie one` |
| 17 | Luna 34.2 to 37.9, gain 3.7 | 34.20, 37.87, +3.67 [2.20, 5.17] | `tie_rules.json`, `count minus draw, one` |
| 17 | Terra 53.1 to 56.4, gain 3.3 | 53.09, 56.41, +3.32 [2.18, 4.50] | same |
| 17 | Gemini 46.5 to 60.6, gain 14.1 | 46.51, 60.61, +14.10 [7.66, 20.89] | same |
| 17 | Luna on multiplication 5.2, Jev 2.0 | +5.20 [1.34, 9.59], +1.97 [0.18, 4.07] | same |
| 17 | thinking judges 0.7 and 0.3 | +0.66 [0.06, 1.27], +0.29 [-0.17, 0.75] | same |
| 18 | Luna with the count rule 37.9 to 31.9, loss 6.0 | 37.87, 31.89, -5.98 [-9.34, -2.66] | `tie_rules.json`, GPT Luna, `count` |
| 20 | 100 and 317 problems, 2,000 splits | same | `tie_rules.json`, `recipe` |
| 20 | Luna: rejected in 98 percent, 43.7, vote 43.9, old rule 30.7 | 98.4%, 43.66, 43.90, 30.69 | `tie_rules.json`, `recipe` |
| 20 | "about 13 points" | 43.66 - 30.69 = 12.97 | arithmetic on the row above |
| 20 | 61.3, 99.5, 99.3 | 61.31, 99.52, 99.28 | `tie_rules.json`, `recipe`, `recipe, all calls` |
| 21 | 8 samples: about plus 0.2 | +0.24 [-1.61, 2.03] | `tie_rules.json`, `sweep`, GPT Luna, `draw`, N = 8 |
| 21 | 20 comparisons, borderline | Holm-adjusted p = 0.076 at 64 samples | `tie_rules.json`, `sweep`, `p Holm` |
| 21 | all 900 problems: minus 1.6, plus 3.4 | -1.61, +3.40 | `preprint/appendix.tex`, "Full MATH results" |
| 23 | 3.5, and 2.8 to 7.3 | -3.49; +2.77, +4.72, +7.33 | as for slides 11 and 13 |

"Thinking" means the judge ran with reasoning effort low. GPT Luna and GPT Terra without the word
ran with no reasoning. The two thinking judges were added after the main analysis, under their own
addendum in `data/math/ANALYSIS_PLAN.md`. The count rule, the split check on slide 20 and the
groups on slide 14 are exploratory: they were computed from saved data after the main results.

## If someone asks during questions

`EXPLAINER_SCRIPT.md` in the repository root has a short answer, with its source file, for each
question we expect, including the hard ones.
