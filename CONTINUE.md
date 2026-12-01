# Continuing the Gemini run

For Dhanush, Nalin, or any coding agent working for them. Everything here runs from the
repository root. Status as of 30 Nov 2026.

## What this experiment is

Best-of-N (BoN) with an imperfect verifier. For each problem we sample N answers from a
generator, score each answer with a verifier, keep the top-scored answer, and measure how
often it is correct as N grows from 1 to 64. The question is whether more sampling ever hurts.

- **Problems:** multiply two integers mentally; 34 problems each at 5, 6 and 7 digits (102
  total). The true product is computed in code, so grading is exact. Defined in `llm/tasks.py`.
- **Generator:** `gemini-3.8-flash-low` through the Antigravity CLI (`agy`), 64 independent
  answers per problem.
- **Verifier:** the same model, asked for a 0-100 probability that a proposed answer is
  correct. One call returns almost only 0 or 100, so each distinct answer gets k independent
  votes and its score is their mean. More votes make a better verifier.

Results so far are in the main `README.md`; raw calls are in `data/full_mul/`.

## What is left, in priority order

| # | Work | Calls | Why |
|---|---|---|---|
| 1 | Finish vote 3 | 59 | Gives a 3-vote score for all 85 complete problems |
| 2 | Votes 4 and 5 | 1,460 | The 5-vote verifier used in the pilot |
| 3 | Generate the missing answers | 1,066 | 16 seven-digit problems have none, 1 is partial |
| 4 | Votes for the new problems | about 2,000 | So all 102 problems are scored |

Each call uses about 10,600 tokens. Step 1 alone is worth doing: it takes a few minutes.
Steps 1 and 2 are one command. Stop whenever quota runs out; nothing is lost.

## Setup

1. Python 3.9 or later with `pip install -r requirements.txt`.
2. Install Google Antigravity and its `agy` command-line tool, then run `agy` once in a
   terminal and sign in with your own Google account. Check it works:

   ```bash
   agy -p "Reply with only the word ready." --model gemini-3.8-flash-low --output-format json
   ```

   The reply should contain `"status":"SUCCESS"`. If the model name is rejected, run
   `agy models` and see the note on model names below.
3. `git pull` before you start, so you have the latest saved calls.

## Run it

Votes for the 85 problems that already have all 64 answers (steps 1 and 2):

```bash
python -m experiments.score_priority --votes 5
```

Use `--votes 3` to stop after step 1. It collects vote 1 for every answer, then vote 2, and
so on, hardest problems first, so stopping early still leaves a usable verifier.

Missing answers, then votes for everything (steps 3 and 4). This runs detached and survives
closing the terminal:

```bash
scripts/queue.sh start
```

```bash
scripts/queue.sh status
```

```bash
scripts/queue.sh stop
```

Recompute the curves and the figure from whatever is saved (no model calls):

```bash
python -m experiments.score_priority --analyse --k 1 2 3 5
```

```bash
python -m experiments.plot_full --k 1
```

`--k` lists the vote counts to report. A problem is included for a given k only when every
one of its distinct answers has k votes, so the problem counts differ between rows.

## How the runner behaves

- **Resumable.** Every finished call is appended to `data/full_mul/generations.jsonl` or
  `data/full_mul/verifications_votes.jsonl`. Rerunning any command skips saved calls.
- **Quota.** On a quota error all workers pause until the reset time the CLI reports, then
  continue. If the reset is days away, stop the run and hand over to someone else.
- **Disk.** `agy` stores about 0.5 MB per call under `~/.gemini/antigravity-cli/`. The runner
  deletes the record of each call it makes and stops if free disk falls below 2 GB. Without
  that cleanup, 9,000 calls filled a laptop disk.
- **Rate.** `score_priority` starts up to 120 calls a minute on 16 workers; `queue.sh` is set
  to 45 a minute on 6 workers. Change with `--rate` and `--workers`.

## Extending the multiplication run to N=128

The extension uses the same 102 problems, prompts, and `gemini-3.8-flash-low` model.
For API-key access through Antigravity, set `AGY_MODEL_PROVIDER=gemini` and put your key
in the process environment as `GEMINI_API_KEY`. The runner uses this provider for the new
calls. Start one runner at a time after pulling the latest data.

```bash
python -m experiments.llm_run --tag full_mul --task mul --per-stratum 34 --responses 128 --generate-only --workers 6 --rate 45
python -m experiments.score_priority --responses 128 --votes 5 --workers 6 --rate 45
python -m experiments.score_priority --responses 128 --analyse --k 1 2 3 5
python -m experiments.plot_full --responses 128 --k 5
```

The two collectors reuse the existing generation and vote IDs in `data/full_mul/`.
Generation is complete at 13,056 successful calls. If Gemini returns HTTP 402, resume after
the API project has credits again. Analysis includes a problem when its
128 responses and all requested votes are saved, then computes exact accuracy over
subsets drawn without replacement with uniform ties. The results go to
`results/llm_full_mul_n128.json` and `figures/fig6_llm_full_mul_n128.png`.
Use `change_64_to_128_ci95` to check the paired accuracy change on the same problems.

## Things that went wrong before

- **Sign-in over SSH.** On macOS `agy` keeps its login in the keychain, which an SSH session
  cannot read. Start runs from a terminal on the machine itself, or sign in to `agy` from
  inside the SSH session.
- **Sign-in expiring.** A run on a second machine stopped after a few hours with "not signed
  in". The runner stops cleanly when that happens; sign in again and restart.
- **Tool use.** `agy` is an agent with tools, so it could compute the product with code. The
  prompts forbid it and every saved call has `num_turns` equal to 1. After a run, check that
  `calls_with_extra_turns` is 0, or count rows where `num_turns` is not 1.
- **Model names.** One CLI version rejected `gemini-3.8-flash-low` for some calls ("invalid
  model selection"). Those calls are saved as errors and retried on the next run.

## Rules that keep the data valid

- **Keep the same generator and verifier model.** Answers or votes from another model must
  not go into `data/full_mul/`. To try another model, pass `--generator`, `--verifier` and a
  new `--tag` to `experiments.llm_run`, which writes to its own folder under `data/`.
- **Do not edit the prompts in `llm/tasks.py` or the seed.** Saved calls are matched to
  problems by id; changing either silently mixes different problems or prompts.
- **One person runs at a time**, then commits and pushes the two `.jsonl` files and the
  regenerated `results/llm_full_mul.json` and `figures/fig6_llm_full_mul.png`. The data files
  are append-only: if Git reports a conflict in one, keep the lines from both sides.
- **Do not report a decline unless the interval excludes zero.** `change_8_to_64_ci95` in
  `results/llm_full_mul.json` is the paired 95% interval over problems.

## Done looks like

- `scripts/queue.sh status` shows 6,528 generation calls saved.
- `python -m experiments.score_priority --analyse --k 5` reports 102 problems in the "all" row.
- The table in `README.md` under "Full run: results so far" is updated from
  `results/llm_full_mul.json`, and the figure is regenerated.

## Not done at all

- **MATH-500 as a second task.** A probe showed Gemini Flash is 88% correct, so only levels
  4-5 (97 problems) are useful. Its grader needs the CS 577 HW2 folder at `~/cs-577/HW2`.
- **The proof** that a single-peaked conditional correctness gives a single-peaked accuracy
  curve (result 3 in the README) is checked numerically but not written out.
- **Final report, AI-use statement and presentation.**
