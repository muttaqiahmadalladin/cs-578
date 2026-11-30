# Plan: Jev as a second verifier

For whoever picks this up (person or coding agent). Run everything from the repository root.

## Goal

Score the saved Gemini answers with TypeSafe's Jev (System One) model and measure Best-of-N
accuracy for N = 1 to 64 with Jev as the verifier. Jev returns a graded probability from one
call and does not work the product out, so it should be a weak verifier with a fine-grained
score: the setting where accuracy is most likely to fall as N grows.

## State

- **Done 30 Nov 2026:** steps 1-4 and 6. All 1,171 answers scored by `jev-1.14.0`; results in
  `results/llm_full_mul_jev_single.json` and the README table. Step 5 (batch mode) not run.

- `experiments/jev_verify.py` is written and tested on one problem. It collects scores, resumes
  from saved calls, and computes the curves.
- A full run was started and stopped partway. Whatever it saved is in
  `data/full_mul/jev_scores_single.jsonl`; rerunning skips those.
- Probe on one 7-digit problem (40 distinct answers): scores ranged 0.74 to 0.99; the correct
  answer got 0.97 and five wrong answers got 0.97 or more.
- No Gemini quota is needed. This only reads `data/full_mul/generations.jsonl`.

## Steps

1. Get a TypeSafe API key from Muttaqi and export it, or put `typesafe_api_key: "..."` in
   `secrets.yaml` at the repository root (git-ignored). Never commit it.

   ```bash
   export TYPESAFE_API_KEY=...
   ```

2. Check the size of the job (no API call): 1,171 requests, about 91,000 input tokens.

   ```bash
   python -m experiments.jev_verify --dry-run
   ```

3. Score every answer, one request per answer. Takes a while; safe to interrupt and rerun.

   ```bash
   python -m experiments.jev_verify
   ```

4. Compute the curves. Writes `results/llm_full_mul_jev_single.json`.

   ```bash
   python -m experiments.jev_verify --analyse
   ```

5. Optional comparison: one request per problem with all its answers as separate questions
   (96 requests). Jev sees the rival answers here, so the scores are not independent; report it
   as a variant, not the main result.

   ```bash
   python -m experiments.jev_verify --mode batch
   ```

   ```bash
   python -m experiments.jev_verify --analyse --mode batch
   ```

6. Add a "Jev verifier" row group to the results table in `README.md`, next to the Gemini
   1-5 vote rows, and commit the two data files and the results JSON.

## What to look for

- `bon_accuracy`: does it rise, plateau, or fall? `best_N` below 64 with a negative
  `change_8_to_64` whose interval excludes zero would be the first established decline on
  real data.
- `within_problem_auroc_mean`: near 0.5 means Jev barely separates right from wrong within a
  problem; then Best-of-N should stay near base accuracy.
- `problems_where_top_score_is_wrong`: how many problems have a wrong answer on top.
- `distinct_score_values`: confirms the score is graded, not 0/1.
- Compare with Gemini at the same N (`results/llm_full_mul.json`). Note Jev covers 96
  problems and Gemini 85, so compare on the shared 85 or say which set each uses.

## Rules

- Do not change `SETTING`, `QUESTION` or the state layout in `jev_verify.py` after scores are
  saved; saved scores are matched to answers by problem id and answer.
- A failed call stops the run and is never recorded as a score.
- Report a decline only if its interval excludes zero.
- Record the Jev version from the saved responses (`model` field; the probe returned
  `jev-1.14.0`).
