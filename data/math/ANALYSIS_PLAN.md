# MATH replication: analysis plan

The hypotheses and the analysis for the MATH experiment, written before the main pools were
scored by any verifier. It is a working plan. Part 2 of
`CONFERENCE_PLAN.md`.

## Question

On multiplication, averaging five verifier calls improved the verifier's ranking of answers and
removed most top-score ties, yet for GPT Luna it did not improve the answer Best-of-N selects,
because wrong answers then won outright more often (`results/decompose.json`).
Does this hold on MATH?

## What exists as of this plan

- Pilot, 60 MATH-500 problems, never part of the main run: generation with two models and two
  prompts, and GPT Luna's five calls on one pilot pool (`results/math_pilot.json`,
  `results/math_pilot_scores_gpt-6-luna.json`), and GPT Terra's five calls on the same pool
  (`results/math_pilot_scores_gpt-6.1-terra.json`). No Gemini or Jev score exists on the pilot or
  main pools. The only earlier verifier scores on MATH come from the 200-problem MATH-500
  feasibility probe, where Gemini Flash generated and judged its own answers
  (`results/llm_math_probe.json`); the main run shares no problem with it.
- Main run: 900 problems in `data/math/main_problems.json` (MATH test, levels 3 to 5, no
  MATH-500 problem, stratified by level and subject, seed 578), and GPT Luna's 64 answers to
  each (`data/math/main_luna/generations.jsonl`), boxed answer only, effort none. These answers
  are graded and merged into candidates (`python -m experiments.math_main analyse`:
  `results/math_main_pools.json`, `data/math/main_luna/answers.json`): accuracy 39.4%, 417
  mixed pools holding 3,545 candidates. The grading audit below is done. No selector has been
  computed on the main pools. **None has a verifier score.** The gold answer is the last `\boxed{}`
  of the reference solution; on the 500 MATH-500 problems, where a separate answer field
  exists, this extraction agreed with it 500 times out of 500.

## Pilot numbers (26 mixed pools; pilot problems are not part of the main run)

Five calls against one, GPT Luna's answers, N = 64 unless stated. Brackets are 95% intervals.

| | GPT Luna as judge | GPT Terra as judge |
|---|---|---|
| Distinct single-call score values | 32 | 9 |
| Within-problem AUROC, one → five | 0.58 → 0.65, +6.9 [−3.2, +16.4] | 0.82 → 0.88, +6.0 [+0.4, +11.2] |
| Tie loss, one → five | 35.2% → 7.3%, −27.9 [−38.3, −17.4] | 24.6% → 11.5%, −13.1 [−22.8, −4.4] |
| Outright loss, one → five | 26.2% → 50.0%, +23.9 [+6.9, +40.8] | 12.3% → 15.4%, +3.1 [−3.9, +11.5] |
| Accuracy A(64), one → five | 38.6% → 42.7%, +4.1 [−9.5, +17.0] | 63.1% → 73.1%, +10.0 [+1.0, +19.9] |
| Effect of five calls on A(64) − A(8) | −2.6 | +5.2 |
| One call, ties over distinct candidates | −8.9 [−17.1, −1.8] | −5.2 [−11.9, +0.7] |
| Plurality vote, A(64) | 34.6% | 34.6% |

GPT Terra is the stronger judge here and resembles Gemini Flash on multiplication: five calls
help, and its accuracy rises with N under both conditions (Gemini Flash's levelled off after
N = 16 to 32). GPT Luna's accuracy peaks near
N = 16 and falls back by N = 64 under both conditions.

## Candidates and grading

- Grader: `llm/math500_grader.py` (math-verify 0.9.0, run from `.grader/`): the
  answer is the content of the last `\boxed{}`; two corrections to math-verify found by the
  audit (matrices with `\\[2pt]` row spacing; numbers smaller than 1e-6, such as 1/2004!). An
  answer with no `\boxed{}` is unparsed: incorrect, score −1. There are 103 such answers, 98 of
  them in two pick-the-letters problems; reading them as answers instead would change no pool's
  mixed status.
- Spellings of the same value are one candidate. All answers graded correct form one
  candidate; wrong answers are grouped by `llm/merge_math500.py`. The verifier sees a
  candidate's most frequent spelling. One score per candidate per call, reused for every
  sample of that candidate.
- Audit before scoring: 200 graded answers and 100 merged groups, drawn with seed 578, are
  read one by one, and the error rates are reported. If more than 4 of the 200 grades or more
  than 5 of the 100 groups are wrong, the grading or merging rule is fixed and the audit is
  repeated on a fresh draw, before any verifier scores the pools. A problem whose gold answer
  is found to be wrong is dropped.
- Audit result (`results/math_main_audit.md`; `experiments/math_audit_sample.py`;
  `data/math/main_luna/audit_sample.json`, `audit_merges.json`; read by Claude, not by a
  person, and accepted as the audit without a second reader): 0 of 200 grades wrong; 1 of 100 merged groups wrong and 2 borderline,
  all three groups of wrong answers. Both are under the thresholds, so the rules stand.

## Analysis set

A pool is **mixed** if its 64 answers include at least one correct and one incorrect answer.
The analysis set is every mixed pool among the 900. Mixed status depends on grading only. Only
mixed pools are scored; a pool that is all correct or all wrong has the same accuracy under
every selector, and accuracy over all 900 problems is reported from that fact.

A judge's analysis uses the mixed pools in which every candidate has all five of its calls. A
call whose reply has no integer is asked again, up to three times. The number of pools dropped
per judge is reported.

Size. There are 417 mixed pools (the pilot suggested about 500). Per-pool standard deviations,
GPT Luna, mixed pools: for the effect of five calls on A(64) − A(8), 0.235 on the pilot (26
pools) and 0.232 on multiplication (66 pools); for the effect on A(64), 0.355 and 0.294. With
417 pools that gives 80% power for a contrast of about 3.2 points (observed: −2.6 on the 26
mixed pilot pools, −5.8 on the 66 mixed multiplication pools) and for an A(64) effect of 4 to 5 points. The interval for the A(64)
effect will be about ±3 points wide, so H5b below can only be confirmed if the estimate is
under about +2. No problem is added once scoring starts. Had there been
fewer than 330 mixed pools the study would be reported as underpowered.

## Judges and conditions

- Judges, each with five independent calls per candidate, collected in rounds:
  - GPT Luna, `gpt-6-luna`, effort none, through the Codex CLI (`llm/codex.py`).
  - GPT Terra, `gpt-6.1-terra`, effort none, same route.
  - Gemini Flash, the Gemini judge of the multiplication experiment (`gemini-3.8-flash-low`
    through the Antigravity CLI), if funded. Antigravity withdrew it on 30 November 2026 (on
    4 December `agy models` lists only `gemini-4-hydrogen-low`, `-medium`, `-high` and
    `-xhigh`), so it would run through Google's Gemini API: the same Flash model at the low
    thinking setting, with the exact API model id and settings saved with every reply. The
    route differs from multiplication's and is reported as such. If it is run, it scores the
    mixed pools in increasing SHA-1 of the problem id, five calls per candidate, and its
    analysis set is the pools completed with all five calls, reported with their number.
  - Gemini 4 Hydrogen, `gemini-4-hydrogen-low`, through the Antigravity CLI (`llm/agy.py`),
    optional: it is a different, stronger model with no pilot or multiplication evidence, and
    its quota is uncertain. If run, it scores the mixed pools in increasing SHA-1 of the problem
    id, five calls per candidate, and its analysis set is the pools completed with all five
    calls when it stops, reported with their number. It is not run on any pool before GPT Luna
    and GPT Terra have finished.
  - Jev, requested as `jev-latest` through `call` in `experiments/jev_verify.py` (every
    earlier Jev reply in the repository resolved to `jev-1.14.0`; the service saves the
    resolved version with every reply, and a different resolved version is reported and
    analysed separately). One request per candidate, in the layout of the trivia requests in
    `experiments/gpt_jev.py`: state `{"setting": "A proposed final answer to a competition
    mathematics problem. The answer may be wrong.", "problem": <problem text>,
    "proposed_answer": <candidate's most frequent spelling>}`, one question `correct` of type
    `noul` with instructions "Is `proposed_answer` exactly the correct final answer to
    `problem`?".
- Prompt for the language-model judges: `Math500.verify_prompt`, the one used in the pilot
  (problem, proposed answer, reply with an integer from 0 to 100). Jev returns a probability,
  multiplied by 100.
- **One call**: Best-of-N computed separately with each of the five calls, then averaged.
- **Five calls**: the mean of the five.
- Budgets N = 1, 2, 4, 8, 16, 32, 64, drawn without replacement from the 64 saved answers;
  top-score ties broken uniformly over the drawn answers. A(N) is accuracy at budget N.
- If a judge cannot be run (quota, service withdrawn), its hypotheses are reported as not
  tested.

## Quantities (as in `experiments/decompose.py`, unchanged)

For each judge, condition and N: accuracy; **coverage loss**; **outright loss** (a correct
answer was drawn and every top-scored answer is wrong); **tie loss** (the wrong share of a top
tie that includes a correct answer). Within-problem AUROC of the score, correct against wrong
samples, ties one half. Plurality vote and a uniformly chosen distinct answer as baselines.

Intervals: paired 95% percentile bootstrap over problems, 4,000 draws, seed 0. Budgets below
64 use 2,000 Monte Carlo draws per pool, seed 0. A directional hypothesis is **confirmed** if
the interval excludes zero in the stated direction, **contradicted** if it excludes zero in
the other direction, and otherwise **not confirmed**.

## Hypotheses

For each judge separately, five calls against one:

- **H1, ranking.** Within-problem AUROC is higher with five calls.
- **H2, ties.** Tie loss at N = 64 is lower with five calls.
- **H3, outright losses.** Outright loss at N = 64 is higher with five calls.
- **H4, a tie is a vote.** With one call, breaking top ties uniformly over distinct candidates
  instead of over drawn answers lowers accuracy at N = 64.

H1 to H4 are stated for GPT Luna and GPT Terra, and for Gemini Flash and Gemini 4 Hydrogen
if they are run. Jev is descriptive only and is
not tested under H1 to H4: on multiplication its repeated calls differ by a median of 0.02 (mean
0.037), and five calls changed its A(64) − A(8) by only −1.1 [−3.5, +1.4], so one call and five
are nearly the same judge.

**Primary hypothesis, GPT Luna:**

- **H5, ranking does not carry over to selection.** Five calls lower A(64) − A(8) for GPT
  Luna: the benefit of averaging shrinks as the pool grows. (Multiplication, GPT Luna judging
  Gemini's answers: −4.5 [−8.9, −0.3] over all 85 problems, about −5.8 on the 66 mixed pools.
  Pilot, 26 mixed pools: −2.6, interval not computed.)
- **H5b, no material gain.** The effect of five calls on GPT Luna's A(64), on mixed pools,
  has an interval wholly below +5 points.

**Judge contrast:**

- **H6.** The effect of five calls on A(64) − A(8) is larger for Gemini Flash than for GPT
  Luna. (Multiplication, both judges on Gemini's answers: +8.0 [+2.5, +13.3] over all 85
  problems, about +10.3 on the 66 mixed pools. No pilot evidence on MATH.) Tested only if
  Gemini Flash is run (see Judges); otherwise reported as not tested. Neither GPT Terra nor
  Gemini 4 Hydrogen is substituted into it.
- **H6b.** The effect of five calls on A(64) − A(8) is larger for GPT Terra than for GPT
  Luna. (Pilot, 26 pools: +5.2 against −2.6. No evidence from multiplication.) Stated
  separately because both judges can certainly be run.

H5, H5b and the A(64) effect are also reported for GPT Terra, and for Gemini Flash and Gemini 4
Hydrogen if they are run, without a prediction beyond H6 and H6b.

**What we will say about GPT Luna, given H1 is confirmed.** "Gain" means the effect of five
calls on A(64) is confirmed positive.

| | No gain at N = 64 | Gain at N = 64 |
|---|---|---|
| **H5 confirmed** | Better ranking without better selection, and the benefit shrinks with pool size. The full claim. | Averaging helps selection, but less as the pool grows. The weaker claim only; "without better selection" is not supported on MATH. |
| **H5 not confirmed or contradicted** | Better ranking without a detectable gain in selection; nothing about pool size. If H5b is also confirmed, any gain is under 5 points. | More verifier calls simply help on MATH. The claim fails here and is limited to arithmetic. |

If H1 is not confirmed or is contradicted for GPT Luna, none of these statements is made for it.

## Descriptive, no decision rule

- All quantities at every N, for every judge; the same on pools whose base accuracy is
  between 5% and 95%; and by level.
- The five-call mean rounded to the nearest multiple of 10, against the unrounded mean. (The
  rounding used on multiplication, to the values a single call produced, is nearly empty for
  GPT Luna here: its single calls already take 32 values. It is also reported, for every
  judge.)
- Each judge against plurality vote at N = 64. No prediction: on the pilot GPT Luna beat
  plurality, on multiplication it lost to it.
- Repeatability: for the 100 mixed pools with the smallest SHA-1 of the problem id, GPT Luna
  gives a second batch of five calls. Reported: how often a pool lost outright under batch
  one is lost outright under batch two, against the overall rate.

## Not covered here

A judge that reads the full worked solution. The pilot showed that with working shown GPT Luna
is 92% correct, so that condition needs its own problems (level 5) and its own plan. An
open-weights judge (Part 3) is added as a separate addendum if it becomes available;
anything it shows after other judges' scores are known is labelled as such.

## What would count against us

- H1 not confirmed or contradicted: averaging does not improve ranking on MATH, and the multiplication result is
  about that task.
- H5 not confirmed or contradicted, and five calls clearly raise A(64) for GPT Luna: on a standard benchmark
  more verifier calls simply help, and the paper's claim is limited to arithmetic.
- H4 not confirmed or contradicted: ties do not act as a vote here, and the mechanism we propose is wrong or
  task-specific.

## Addendum: two more GPT judges on the main pools (added 13 December 2026)

Written after the GPT Luna and GPT Terra results and the k-axis reanalysis
(`results/kaxis/reanalysis.md` on branch `kaxis-experiments`) were known, so everything here is an
added analysis, labelled as decided after those results. Its purpose is to test the paper's limit
condition (more calls help in the limit iff rho - W_1 > tau_1 V_1, THEORY.md section 9) and the
count-aware Bayes selector on judges that played no part in building them. No forecast is written
in advance: each new judge is evaluated only by cross-fitting on its own calls, as in the
reanalysis.

- Judges, five calls per candidate on all 3,545 candidates of the 417 mixed main pools, same
  prompt (`Math500.verify_prompt`), same route (`python -m experiments.math_main votes`):
  1. GPT Terra at effort low (`gpt-6.1-terra`, `--effort low`), saved to
     `votes_gpt-6.1-terra_effort-low.jsonl`. Same model as GPT Terra, more reasoning, so it is a
     judge with a different noise level on identical answers.
  2. GPT Sol (`gpt-6.2-sol`, effort low; Sol rejects effort none), run after Terra low finishes.
- Before this addendum, 32 Terra-low calls were made as a speed and format test (about 11 s for
  32 calls with 16 workers). They are kept. Only the first reply was looked at, to check that it
  is an integer; no correctness of any score was looked at.
- Analysis, per judge, unchanged code: `experiments.kaxis.reanalysis` (limit condition on the
  same 14 points as for Luna and Terra, forecast baselines, Bayes selector by N and k),
  `experiments.kaxis.selector_suite` and `experiments.kaxis.forecast`. Calls are made in rounds
  (call 1 on every candidate, then call 2, and so on). If a judge stops early (usage limits), the
  analysis uses the complete rounds only, with k up to their number, and says so.
- Reported for each judge: whether the sign of rho - W_1 - tau_1 V_1 agrees with the measured
  A_5 - A_1 at each point, and the Bayes selector's worst step in k and its difference from
  plurality and from the draw rule at k = 5. A judge whose sign disagrees at a point whose interval
  excludes zero counts against the limit condition, and is reported in the paper.
