# Preregistration for experiment 5 (fill in and commit before generating)

Commit this file, filled in, before `replicate.py generate` runs. The commit time is the record that
the analysis was fixed before any answer existed. Change nothing below after generation starts.
If a change is unavoidable, add it under "Deviations" with the date and the reason.

## Data

- Problems: MATH test, levels 3 to 5, excluding every problem used in the main run, the pilot and
  the MATH-500 probe. Drawn with `replicate.py select --n 1500` (seed 579, stratified by level and
  subject). File: `data/math/replication/problems.json`.
- Generator: ______ (model, provider, temperature ______, max tokens ______).
- Answers per problem: 64.
- Judges: ______ (one line each: model, backend, calls per candidate, temperature).
- Grading: the MATH grader (`math-verify==0.9.0`) on the last boxed answer.

## Exclusions, decided now

- A problem is excluded if its gold answer fails the grader's self-check (done by `select`).
- A pool is analysed only if it is mixed: at least one correct and one wrong answer.
- A candidate whose verifier reply cannot be parsed after the retries gets score -1 and is never
  selected. Report how many there were per judge.
- A judge is analysed on the problems where it finished every call. Report how many were dropped.

## Hypotheses and primary endpoints

All on mixed pools, whole-pool accuracy (all 64 answers), paired by problem.

| # | Hypothesis | Endpoint | Refuted if |
|---|---|---|---|
| H1 (P2) | With ties broken over distinct answers, 5 calls do not hurt | A_5 - A_1, distinct tie-break | below 0 with the Holm-adjusted interval excluding 0 |
| H2 (P3) | The combined selector does not fall below plurality | combined at k = 5 minus plurality | below -2 points |
| H3 (P3) | The combined selector does not get worse with more calls | worst drop from k to k + 1 | below 0 with the interval excluding 0 |
| H4 (P1) | Two calls forecast the sign of A_5 - A_1 | sign and mean absolute error | wrong sign in a cell whose interval excludes 0, or error above 3 points |

- Alpha: 0.05, two-sided, Holm correction over ______ tests (one per judge for each of H1 to H3).
- Intervals: paired bootstrap over problems, 2,000 resamples, seed 0.
- Smallest effect of interest: ______ points. Required mixed pools at 80% power (from
  `replicate.py power`): ______.

## Secondary analyses (reported, not tested)

- The tie-rate dial (experiment 3) for each judge.
- The decomposition W, tau, V at k = 1 and k = 5.
- Total calls for every selector, and the plurality that spends the verifier calls on samples.

## Stopping rule

Generate all selected problems once. Do not add problems after seeing results. If the budget runs
out first, analyse every completed problem and report the shortfall.

## Deviations

(None yet.)
