# Plan: from workshop paper to conference paper

Written 2 December 2026. The current draft (`paper/main.pdf`) is a workshop paper. This file
lists what is missing for a main-track submission, split into parts that different people (or
their agents) can run without stepping on each other.

**Before you start a part, put your name and the date in its "Owner" line and push that edit.
One owner per part.**

## Where we stand

What the paper has: the finite-score formula applied to saved pools; three tasks
(multiplication, SimpleQA numbers and dates, Math Stack Exchange accepted answers); three
verifiers; one to five verifier calls crossed with the sampling budget; a simulation that
holds each verifier's scores fixed and varies the generator's accuracy.

What a main-track reviewer will object to:

1. The theory is prior work (Dorner et al.; Gui et al.). The experiments have to carry the paper.
2. The break-even claim ("sampling helps a generator whose accuracy is below the verifier's
   top-score reliability, and hurts one above it") is shown only by simulation.
3. Small, non-standard tasks (85 to 100 problems; mental multiplication) and verifiers that
   reviewers do not know (Jev, GPT Luna). Gui et al. already use MATH-500 and GSM8K.
4. One generator per problem set, so base accuracy varies only across problems.
5. Close concurrent work nobody on the team has read in full (see Part 5).

## Venue and dates

- ICLR 2027 main track: the paper deadline was 25 September 2026. It has passed.
- Realistic targets, in order of time: an ICLR 2027 workshop, ICML 2027, TMLR (rolling),
  NeurIPS 2027. **None of these dates has been checked. Whoever owns Part 5 should confirm them.**

## Rules for every part

- Commit the analysis and the directional predictions to the pre-registration file **before**
  any verifier score for that part exists. Git history is the evidence.
- Never change a saved prompt, seed or problem set. New conditions go in new files.
- Scores are cached per distinct answer. Do not re-score an answer that already has a score.
- Report failed predictions.
- `git pull` before you commit; commit data and results together; push.
- Keys stay in the environment or in the git-ignored `secrets.yaml`.

## Part 1. Test the break-even rule across real generators

**Owner: Muttaqi (with Claude). Done 2 December 2026: `results/transfer.json`, paper Table "Predicting a target generator".**

Result, mixed: on trivia both pre-specified tests were confirmed for Terra and Sol; on multiplication neither was
for Terra, and Sol was 99.9% correct there, so that cell is uninformative. This narrows the simulation claim: it
holds where generators share errors. The paper's abstract, conclusion and multi-step paragraph say so. No figure was made; the paper has a table.
Open follow-up for Part 3: a generator between Terra and Sol on multiplication (or 6- and 7-digit problems for Sol).

Question: can one generator's scored answers predict what Best-of-N does for a different,
stronger or weaker generator on the same problems?

- Problems: the 50 multiplication problems and 100 trivia questions GPT Luna already answered.
- New generators on those same problems: GPT Terra (effort none) and GPT Sol (effort low; it
  rejects effort none), 64 answers each. Generation is running on the Mac Mini in `~/cs-578-mse`.
- Verifier: Jev, one call per distinct new answer, plus one call for each problem's true answer
  so that problems a generator never got right can still be used.
- Prediction: for a target generator, take its per-problem base accuracy (needs grading only,
  no verifier) and the *source* generator's correct and incorrect score distributions, and
  compute the curve with the formula, as in `experiments/simulate_base.py`.
- Measured: the target generator's own exact finite-pool curve.
- Tests, fixed in `data/transfer/PREREGISTRATION.md` before scoring: sign of the change from
  one to 64 answers in each generator-by-difficulty cell; error of the prediction at N = 64
  against a no-change baseline; agreement of the simple rule "base accuracy below the source's
  top-score reliability".
- Output: `experiments/transfer.py`, `results/transfer.json`, one figure, one paper section.

Cost: about 19,000 generation calls and a few thousand Jev calls. Under a day on the Mac Mini.

## Part 2. Standard benchmarks and an open verifier

**Owner: unclaimed.**

Goal: the main effects on tasks reviewers recognise, with a verifier anyone can run.

- Tasks: MATH-500 and GSM8K (exact answers), and one code task with hidden tests (for example
  HumanEval+ or MBPP+). At least 300 problems per task.
- Generators: two of different strength, 32 to 64 answers per problem.
- Verifiers: one open-weights model served locally (Ollama on the Mac Mini works) and one API
  model, each with one and five calls.
- Analysis: the paired calls-by-budget table (`paper/tab_votes_paired.tex`) and the
  base-accuracy simulation, rerun unchanged on the new data.
- Note: an earlier probe found Gemini Flash 88% correct on MATH-500, so use the hard levels or a
  weaker generator, otherwise almost every pool is all-correct and carries no information.

Cost: the largest part. Roughly 60,000 to 100,000 generation calls plus verifier calls.

## Part 3. Generators of naturally different strength

**Owner: unclaimed. Partly covered by Part 1; do after it.**

Extend Part 1 beyond one model family: add an open model and Gemini Flash (its quota resets
around 5 December) on the same problems, so the base-accuracy story does not rest on the
simulated high end.

## Part 4. A small multi-step experiment (optional)

**Owner: unclaimed.**

The paper's paragraph on multi-step tasks is an illustration under an independence assumption.
To claim more: chained arithmetic with T steps, each step chosen by Best-of-N with a verifier,
measuring task success against T and N. Only worth doing if Parts 1 and 2 land.

## Part 5. Reading and positioning (needs a human)

**Owner: unclaimed.**

- Read in full: Dorner et al. (ROC-n-reroll), Gui et al. (arXiv 2610.34375), and "Sample, Mix,
  or Verify? Allocating Test-Time Compute under Imperfect Verifiers" (arXiv 2610.23255, found by
  search, not yet read or cited).
- Verify the two citations added from memory: Ord 2025 and Sinha et al. 2025.
- Confirm venue deadlines and move the paper into the venue's template.

## Order

Part 1 first. When it is done and pushed, claim Part 2 or 3. Part 5 can start any time.
