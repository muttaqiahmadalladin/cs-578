# Plan: from workshop paper to conference paper

> **13 December 2026:** the focused experiment plan for the ICML deadline, written after six mock
> reviews, is [NEXT_EXPERIMENTS.md](NEXT_EXPERIMENTS.md). Where the two differ, it takes precedence.

## Where we stand on 4 December 2026, and the road to ICML 2027

**The claim.** Spending more verifier calls can make an LLM judge rank answers better and still
not make Best-of-N pick better answers. The reason is ties. With a single coarse score, many
answers tie at the top, and a tie broken uniformly over the *drawn* answers acts as a vote
weighted by how often each answer was sampled. Averaging calls breaks the ties and throws that
vote away. Whether that helps depends on whether the finer ranking beats the vote.

**What is in hand.**
- Theory: exact Best-of-N accuracy for a finite score set and a finite pool without replacement;
  A(2) from AUROC (prior: Dorner et al.); the shape and sign-change result (prior: Gui et al.,
  via Laguerre's rule of signs); our split of losses into "lost outright" and "lost in a top tie".
- Experiments, all saved and reproducible: mental multiplication (Gemini's pools scored by
  Gemini, GPT Luna and Jev; Luna's own pools), trivia (a judge with no signal: no gain, nothing
  to explain), Math Stack Exchange (human answers; the judge has signal and timing matters),
  transfer across generators, majority-vote and no-signal baselines.
- The pattern on two pools: averaging five calls raises AUROC (e.g. 0.68 → 0.90 for Gemini,
  0.60 → 0.67 for Luna) but only Gemini's accuracy rises (58.5 → 81.2%); Luna's does not.
- MATH, the standard benchmark the current paper lacks: 900 problems × 64 Luna answers graded
  and audited; **417 mixed pools**, above the 330 the power analysis needs. Pilot on 26 pools
  shows the same shape. **Scored on 4 December** (GPT Luna and GPT Terra, five calls each,
  `results/story.json`): on the 417 pools five calls raise Terra's A(64) by 7.3 points [4.6, 10.1]
  and lower Luna's by 3.5 [0.7, 6.3]; the effect on A(64) − A(8) differs by 6.2 points [3.4, 9.0].
  Luna's ranking is near chance (AUROC 0.52 → 0.53, change +0.9 [−1.6, +3.2]); breaking Luna's
  one-call ties over distinct answers costs 9.7 points [7.8, 11.6], Terra's 6.2 [4.7, 7.9].

**Steps, in order.**

| When | What | Who |
|---|---|---|
| done 4 Dec | Analysis plan for MATH: `data/math/ANALYSIS_PLAN.md` (hypotheses, grading, judges, quantities) | Muttaqi, Claude |
| 5 Dec | Decide on Gemini: Flash left Antigravity on 30 Nov; through Google's Gemini API it costs about $100. Without it, H6 is not tested and Terra against Luna (H6b) is the judge contrast | Muttaqi |
| done 4 Dec | Scored the 417 mixed pools (3,545 candidates): GPT Luna and GPT Terra, five calls each (17,725 calls per judge), and GPT Luna's second batch of five calls on 100 pools for repeatability (`data/math/main_luna/votes_*.jsonl`, `results/story.json`) | Claude, on the Mac Mini |
| open | Gemini Flash the same way if funded; Jev, one request per candidate; Gemini 4 Hydrogen optionally | Muttaqi decides |
| 12–16 Dec | Analysis as in the plan: loss split, AUROC, A(64) − A(8), plurality-vote and random-distinct-answer baselines, paired bootstrap; one table, one figure; every hypothesis reported as confirmed, not confirmed or contradicted | Claude |
| 8–20 Dec | Theory (asking the professor): state and prove the tie-as-vote result (below) | Professor, Muttaqi |
| by 20 Dec | Part 6: read and check the related work; confirm no one already reports "better ranking, no better selection" | a person |
| 20 Dec – 10 Jan | Rewrite in the ICML template around the claim; rewording result to the appendix | all |
| 14 Jan / 22 Jan | ICML abstract / full paper | |
| if time | Open judge with log-probabilities (Part 3); rewording control (Part 4); GSM8K or code as a second benchmark | |

**Theory we would like to add (where the professor can help most).**
1. *Ties as a vote.* With scores cached per distinct answer and ties broken uniformly over the
   drawn answers, write Best-of-N as a mixture: the top score tier decides which answers compete,
   and inside the tier the sample frequencies decide. Give A(N) in that form and its limit as
   N grows (plurality within the top tier).
2. *When averaging helps.* Averaging k calls refines the score partition. Give a condition
   comparing the ranking gained inside the old top tier with the vote lost, under which A(N)
   rises or falls; check it against the loss split we already measure.
3. *A noise model.* Score = per-answer signal + per-call noise on a coarse grid. Averaging lowers
   the noise and the ties together; derive the break-even signal strength and test it on the
   judges we have (Gemini above it, Luna below).

**What would make it a main-conference paper.** The MATH result confirmed (or cleanly refuted)
on the 417 mixed pools, the tie-as-vote mechanism stated as a result rather than an observation,
and a related-work check. The experiments for the first are days of compute; the second needs
the theory work above.

---

Written 2 December 2026. **Revised 3 December 2026** after an outside review of the draft and a
set of checks on the saved data (`experiments/decompose.py`, `results/decompose.json`). The
revision changes what the paper is about and replaces Parts 2 to 4. Part 1 is unchanged and done.

**Before you start a part, put your name and the date in its "Owner" line and push that edit.
One owner per part.**

## What changed on 3 December, and why

The old plan tried to strengthen "the top of the score distribution decides Best-of-N" and the
break-even rule. The first is prior work (Dorner et al.; Gui et al.) and the second was only
half confirmed in Part 1. The review proposed a different headline, and the saved data supports it:

> **Spending more verifier calls can improve the verifier's pairwise ranking and still not
> improve, or even worsen, the answer that Best-of-N selects.**

What the saved data shows (all exploratory, no new calls; whole pool drawn, five calls against one):

| Pool, verifier | Within-problem AUROC | Lost outright | Lost in a top tie | Accuracy | Five-call mean rounded to the one-call score grid |
|---|---|---|---|---|---|
| Gemini mult. (85), Gemini | 0.68 → 0.90 | 5.9 → 9.4% | 35.6 → 9.4% | 58.5 → 81.2% | 81.2% |
| Gemini mult. (85), Luna | 0.55 → 0.61 | 36.0 → 52.9% | 17.3 → 3.9% | 46.7 → 43.2% | 47.6% |
| Luna mult. (50, N = 128), Luna | 0.60 → 0.67 | 21.2 → 34.0% | 14.9 → 2.1% | 27.9 → 27.9% | 31.0% |
| Luna trivia (100), Luna | 0.50 → 0.51 | 38.8 → 43.0% | 4.5 → 1.7% | 24.7 → 23.3% | 23.7% |

Three things follow, and they set the design of the new Part 2.

1. **The pattern repeats on a second pool.** On Luna's own multiplication answers, averaging
   raised AUROC by 7.7 points [2.0, 13.4] and changed accuracy by 0.0 [−3.4, +3.7]: outright
   losses rose 12.8 points and tie losses fell 12.8.
2. **For Luna the data is consistent with a tie effect, not a ranking effect.** A tie is
   broken uniformly over the *drawn* answers, so a tie works as a vote weighted by how often
   each answer was sampled. Averaging breaks the ties and discards that vote. Two checks:
   - Rounding the same five-call mean back to the scores a single call produces beats the
     unrounded mean by 4.4 points [1.1, 8.4] on Gemini's pools and 3.2 [−0.4, 8.2] on Luna's
     own. For Gemini as judge rounding changes nothing (0.0 [−2.5, 2.5]).
   - Breaking one-call ties over *distinct* answers, which removes the frequency weight and
     nothing else, costs 14.2 points [10.5, 18.1] for Gemini, 8.1 [5.7, 10.6] for Luna on
     Gemini's pools and 9.7 [4.9, 15.2] on Luna's own. For Luna that lands at or below the
     five-call accuracy.
   So for Gemini the ranking that replaces the vote is better than the vote; for Luna it is
   not. This is the hypothesis Part 2 tests. Note the harm itself (Luna, five calls against
   one at N = 64) is −3.5 [−8.8, +2.2]; the supported statement is "better ranking, no better
   selection", and the paired result on A(64) − A(8) is the confirmed one.
3. **Wrong winners are only weakly stable across single calls.** A wrong answer that strictly
   outscored the correct one in one Luna call does so in another call 21% of the time, against
   17% overall. Single calls tie often, so this understates stability; the second batch in
   Part 2 measures it properly on five-call means. We should not predict that fresh calls
   identify persistent errors.

What this evidence does not have: a standard benchmark, more than 85 problems, a judge that
reads the solution, or any open model. On trivia the judge has no signal and nothing happens.
That is the gap the plan closes.

## Venue and dates

- ICML 2027: abstract 14 January 2027, full paper 22 January 2027, 11:59 PM AoE, 8 pages plus
  appendices, no extensions. Read from icml.cc/Conferences/2027/CallForPapers on 3 December 2026;
  the page says the submission process may be updated by 15 December.
- The experiments in Part 2 are days of compute, not weeks. The time risk is writing the paper
  in the new framing with three authors, and Part 6.
- ICLR 2027 main track has passed. Workshop, TMLR and NeurIPS 2027 dates are still unchecked.

## Rules for every part

- Write the analysis and the directional predictions down (for MATH: `data/math/ANALYSIS_PLAN.md`)
  before scoring, and report the analysis as written.
- Never change a saved prompt, seed or problem set. New conditions go in new files.
- Do not re-score an answer under a condition that already has its score.
- Report failed predictions.
- `git pull` before you commit; commit data and results together; push.
- Keys stay in the environment or in the git-ignored `secrets.yaml`.

## Part 1. Test the break-even rule across real generators

**Owner: Muttaqi (with Claude). Done 2 December 2026: `results/transfer.json`, paper Table "Predicting a target generator".**

Mixed: confirmed on trivia for Terra and Sol, not confirmed on multiplication. In the rewrite
this becomes a short section or an appendix. Nothing further is planned here.

## Part 2. Replication on a standard benchmark (the main experiment)

**Owner: Muttaqi (with Claude), claimed 3 December 2026. Step A (pilot) is done for GPT Luna and GPT Terra as judges; Gemini depends on the 5 December decision (Flash left Antigravity on 30 November): `experiments/math_pilot.py`, 60 problems from the local MATH-500 file (12 per level),
Luna and Terra, 64 answers each, with and without shown working.**

Question: on MATH, does averaging five verifier calls raise within-problem AUROC for every
judge, cut tie losses for every judge, and still leave Best-of-64 no better (or worse) for the
judges whose ranking is weak?

**Pilot results, 3 December (`results/math_pilot.json`, `results/math_pilot_scores_gpt-6-luna.json`).**
- Generator: only Luna answering without working gives enough mixed pools (43% of 60; 20 of
  36 at levels 3 to 5). With working shown Luna is 92% correct and Terra 98%. Main run: Luna,
  answer only, levels 3 to 5. A full-solution condition would have to use level 5 only.
- Spellings: 474 answer strings merged to 381 candidates with the grader's equivalence test
  (`math_pilot merge`). The main run must use the same rule.
- Luna as judge on the 26 mixed pilot pools, five calls against one at N = 64: tie losses
  −27.9 points [−38.3, −17.4], outright losses +23.9 [6.9, 40.8], accuracy +4.1 [−9.5, +17.0];
  AUROC 0.58 → 0.65 (+6.9 [−3.2, 16.4]). Same shape as multiplication, far too few problems to
  say more. Breaking one-call ties over distinct answers costs 8.9 points [1.8, 17.1].
- What the pilot changed in the analysis plan (all made in `data/math/ANALYSIS_PLAN.md`):
  - Power. The pilot interval implies a per-problem SD near 0.34 for the five-against-one
    effect at N = 64 on mixed pools, so 330 mixed pools detects about 5 points, not 4. The plan
    states the power for the 417 mixed pools actually drawn.
  - P4 (rounding) is empty on MATH: Luna's single calls already use 32 score values, dense
    near 100, and rounding to them changes nothing. The plan rounds to multiples of 10 instead,
    as a descriptive quantity.
  - Luna beat plurality on mixed pilot pools at N = 64 (42.7% against 34.6%), the opposite of
    multiplication. The plan makes no prediction against plurality.
- Step B done 4 December: `experiments/math_main.py`. 900 problems from the full MATH test set
  (EleutherAI/hendrycks_math, 5,000 problems) in `data/math/main_problems.json`: levels 3 to 5,
  no MATH-500 problem, stratified by level and subject, seed 578. GPT Luna gave 64 boxed
  answers to each (57,600, `data/math/main_luna/generations.jsonl`). Graded and merged by
  `math_main analyse` (`results/math_main_pools.json`, candidates in
  `data/math/main_luna/answers.json`): accuracy 39.4% (level 3: 55.8%, 4: 40.2%, 5: 24.6%);
  **417 mixed pools** (46%), above the 330 minimum and below the pilot's 500 estimate;
  3,545 candidates in the mixed pools, so five calls per judge is about 17,700 calls.
  Grading audit in `results/math_main_audit.md`: two math-verify errors found and fixed
  (matrices with `\\[2pt]` row spacing; numbers like 1/2004!), 0 of 200 random labels wrong,
  1 of 100 merged groups wrong. Analysis plan: `data/math/ANALYSIS_PLAN.md`. No verifier has
  scored these pools yet.
- Gemini on the pilot: not run. Gemini Flash left Antigravity on 30 November; whether to run it
  through Google's Gemini API is decided on 5 December (Steps table). GPT Terra's five calls on
  the same 381 candidates are done (`results/math_pilot_scores_gpt-6.1-terra.json`).

Steps, in order. Steps A and B use no verifier and can start at once.

**A. Pilot, on 60 problems that will never be in the main set.** The earlier probe had Gemini
Flash at 88% on MATH-500 with 1.29 distinct answers per problem, which is useless: almost every
pool is all-correct. First check that the full MATH test set can still be downloaded. Then
sample 64 answers per pilot problem from Luna and Terra at effort none and keep the generator
with the **largest share of mixed pools** (pools holding both a correct and a wrong answer),
not the one with the nicest mean accuracy. That share also says how many problems Step B must
sample to reach 330. Use levels 4 and 5 only if the share is too low otherwise. The pilot
pools are then scored by every judge, five calls, so that the analysis plan can state each
judge's predicted direction and the power estimate. Pilot problems are excluded from every
number of the main analysis.

**B. Answer pools.** At least 330 problems that have both a correct and a wrong answer among 64
samples. MATH-500 probably cannot supply 330 mixed pools; draw from the full MATH test set (5,000
problems) if the pilot's mixed share says so, stratified by level and subject, sample until 330 qualify, and report how many were
discarded and why. Grading needs an answer-equivalence checker (fractions, radicals, units,
intervals) and an audit of 200 graded answers, with the error rate reported. A grading
error looks exactly like a wrong answer winning.

The 330 comes from the paired interval we already have (per-problem SD near 25 points, 80%
power for a 4-point paired interaction). Re-estimate it from the pilot before drawing the problems.

**C. Analysis plan** in `data/math/ANALYSIS_PLAN.md`, written before scoring. The predictions
below are the design of 3 December. After the pilot the plan replaced them with hypotheses H1 to
H6b: H1 to H4 for ranking, ties, outright losses and ties as a vote; H5 and H5b for GPT Luna
(primary); H6 (Gemini Flash against GPT Luna) and H6b (GPT Terra against GPT Luna) as the judge
contrasts. The rounded mean and plurality vote are descriptive only, and Jev is not tested. Where
the two differ, the plan is the one used. The 3 December predictions:
- P1: five-call mean has higher within-problem AUROC than one call, for each judge.
- P2: tie losses at N = 64 fall for each judge.
- P3: named judge by judge from its pilot scores (two or three judges cannot support a fitted
  threshold): for each judge, whether five calls improve accuracy at N = 64 or not. Expected
  from the saved data: Gemini improves, Luna does not.
- P4: for the judges predicted not to improve, the rounded five-call mean does at least as
  well as the unrounded mean.
- P5: for every judge, breaking one-call ties over distinct answers lowers accuracy.
- P6: plurality vote beats the judges predicted not to improve at N = 64, and loses to the others.
Primary contrast, as in the paper: the effect of five calls on A(64) − A(8), by judge.

**D. Scoring.** Judges as in `data/math/ANALYSIS_PLAN.md`: GPT Luna and GPT Terra; Gemini Flash
through Google's Gemini API if funded; Gemini 4 Hydrogen optional, only after Luna and Terra have
finished; Jev, descriptive only; the open judge from Part 3 as a separate addendum if it exists.
- *Answer only, one score per distinct answer* (the paper's design, and where the tie-as-vote
  mechanism lives). 417 mixed pools, 3,545 candidates × 5 calls ≈ 17,700 calls per judge.
- *Full solution shown, judge may reason, one score per sample* (answers the objection "your
  judges never saw the work"). Not in the analysis plan: with working shown GPT Luna is 92%
  correct, so this condition needs its own level-5 problems and its own plan. At 64 × 5 calls
  per problem it is about 320 calls per problem per judge.
- A second, independent batch of five calls from GPT Luna on 100 mixed pools (smallest SHA-1 of
  the problem id), to measure how repeatable outright losses are (item 3 above predicts: weakly).

**E. Analysis.** `experiments/decompose.py` and the paired table, rerun unchanged: coverage,
outright and tie losses at each N; AUROC; rounded mean; plurality vote and a uniformly chosen
distinct answer as baselines; all with paired bootstrap intervals over problems.

Done means: `results/math_*.json`, one table and one figure, every hypothesis reported as
confirmed, not confirmed or contradicted.

## Part 3. An open judge with token probabilities

**Owner: unclaimed. Blocked on hardware; does not block Part 2.**

Reviewers cannot rerun Jev or Luna, and Kwok et al. change how scores are read from logits, so
one open judge matters. Neither of Muttaqi's machines has a model server (Mac Mini 8 GB, laptop
16 GB), so this needs either a small model (4B parameters or less, quantised) downloaded with
Muttaqi's approval, or a collaborator with a GPU. Whoever takes it must first check that the
server returns log-probabilities for the score token. Then, on the Part 2 pools: one sampled
score, five sampled scores, and the expected score from the logits of one call. The last
comparison separates "more calls" from "finer scores" directly.

## Part 4. Repair the rewording result

**Owner: unclaimed.** Small.

The 10.3-point gap compares rewrites, each scored with a fresh Jev call, against a reference
that reuses the source's single cached score. Fresh calls to a noisy judge alone could produce
part of the gap. Control: re-score the *unchanged* human answers with fresh Jev calls, as many
times as each has rewrites, and rebuild the field from those. About 15,000 Jev calls. Also audit
100 rewrites by hand for changed meaning. Until this is done the rewording result belongs in
the appendix with a narrower claim.

## Part 5. A held-out consequence (only if Part 2 confirms)

**Owner: unclaimed.**

Split the Part 2 problems in two. On one half, fit the rule "average the judge's calls if its
one-call AUROC is above t, otherwise use plurality (or the rounded mean)". Test it on the other
half at matched total cost against plurality, score-weighted voting, plain Best-of-N and
Majority of the Bests. A clean replication with a mechanism can stand as an evaluation paper
without this; with it the paper has something a practitioner can use.

## Part 6. Reading and positioning (needs a human)

**Owner: unclaimed. Can start today.**

- Read in full: Dorner et al. (ROC-n-reroll, arXiv 2507.12399), Gui et al. (arXiv 2610.34375),
  "Sample, Mix, or Verify?" (arXiv 2610.23255).
- Named by the outside review and **not checked by anyone on the team**: Kwok et al.,
  "LLM-as-a-Verifier" (arXiv 2607.05391); Singhi et al. (arXiv 2504.01005); Yano; Landesberg;
  Iyengar; Wu et al., reWordBench (EMNLP 2025); Majority of the Bests (NeurIPS 2025). Confirm
  each exists and says what the review says before it is cited. The closest threat is anything
  that already reports "averaging improves ranking but not selection".
- Verify the two citations added from memory: Ord 2025 and Sinha et al. 2025.
- Move the paper into the ICML template.

## Dropped or deferred

- GSM8K and a code task with hidden tests (in the old Part 2): the follow-on if Part 2
  confirms, as a second benchmark. One benchmark done properly comes first; a main-track
  reviewer will still ask for the second.
- More generators of different strength (old Part 3): adds data points to a claim we are no
  longer leading with.
- The multi-step experiment (old Part 4), and the multi-step paragraph in the paper: cut.
- Larger N on arithmetic.

## Paper changes waiting for the rewrite (not now)

Lead with the ranking-versus-selection result and the loss split; promote plurality and
random-distinct baselines to the main text (on trivia plurality gets 35.5% against 23 to 25% for
every judge); shorten the transfer section; move rewording to the appendix until Part 4; cut the
multi-step paragraph.

## Order

Part 2 steps A and B now. Part 6 in parallel, by a human. Part 4 any time. Part 3 when hardware
is settled. Part 5 last.
