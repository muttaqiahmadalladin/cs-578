# Best-of-N with Qwen in LM Studio

This run complements the repository's Gemini Antigravity study with a different generator, benchmark, and verifier design. Qwen 3.5 9B answered 240 integer-answer questions across inventory arithmetic, blocked-grid paths, bounded coin counting, and modular updates. Each family includes 20 easy, 20 medium, and 20 hard questions. We collected 64 completions per question.

## Findings

Both heuristic verifiers improved from 4.2% at one try to 27.9% at 64 tries. At 64 tries, at least one correct answer was available on 78 of 240 questions (32.5%). Each verifier selected a correct answer on 67 questions. From 32 to 64 tries, the plausibility verifier gained 12 correct selections and lost 3 when a higher-scoring wrong answer displaced the earlier winner.

In the controlled simulation, two verifiers matched on their score distribution, single-answer accuracy, threshold accuracy, Brier score, and expected calibration error. The verifier with less reliable top scores peaked at 82.1% at nine tries and dropped to 67.7% by 64 tries. The other reached 94.0% at 64 tries. The Qwen experiment used two different heuristics on the same completions, so the matching-metrics comparison applies to the simulation.

- [Qwen accuracy plot](results/qwen/accuracy.png) and [synthetic accuracy plot](results/synthetic/accuracy.png)
- [Remainder-check curve](results/qwen/modular_control/curve.csv) and [plausibility curve](results/qwen/plausibility/curve.csv)
- [Full raw Qwen data (SQLite)](results/qwen/samples.sqlite3) and [hard-only pilot data (SQLite)](results/qwen-pilot/samples.sqlite3)

## Reproduce and inspect

Run from this folder using Python 3.10 or later. The experiment and analysis use the standard library.

```sh
cd lm_studio_qwen_experiments
python -B -m bon.synthetic --output reproduced/synthetic
```

For offline analysis, copy the bundled SQLite files to scratch directories and recompute the reports. These commands do not contact LM Studio.

```sh
mkdir -p reproduced/qwen reproduced/qwen-pilot
cp results/qwen/samples.sqlite3 reproduced/qwen/
cp results/qwen-pilot/samples.sqlite3 reproduced/qwen-pilot/
python -B -m bon.real --report-only --prompts 240 --max-n 64 --output reproduced/qwen
python -B -m bon.real --report-only --profile hard --prompts 8 --max-n 64 --output reproduced/qwen-pilot
```

To collect new responses, run the following with LM Studio serving `qwen/qwen3.5-9b` at `http://127.0.0.1:1234/v1`. Use `--base-url` or `--model` for a different server setup. Rerun the same command to resume a partial checkpoint.

```sh
python -B -m bon.real --prompts 240 --max-n 64 --output reproduced/qwen-new
```

Qwen used temperature 0.85 and top-p 0.95, with thinking disabled and a distinct request seed per response. Replaying generation can differ across model builds, engines, and parallel execution schedules. The exact grader compares the parsed integer to a programmatically computed answer. The remainder verifier uses congruence checks and bounds, and the plausibility verifier adds closeness to a rough estimate. Each budget uses the first N candidates and keeps the earlier candidate on ties.

## Data files

- Each SQLite checkpoint has `tasks` (question text, task family, and exact answer), `samples` (raw response, sample index and seed, stop reason, token count, and model fingerprint), and `run_config`. The full checkpoint contains 15,360 samples. The hard-only pilot checkpoint contains 512 samples.
- `curve.csv` reports accuracy, coverage, and paired differences from one try. Coverage counts questions with a correct candidate in the sample. The 95% intervals resample whole questions. The within-question finite-score diagnostic uses resampling from the observed candidates.
- `score_reliability.csv` records score frequencies and correctness. `summary.json` records settings, global metrics, and results. The heuristic scores rank candidates. Calibration metrics describe what happens when those scores are treated as probabilities.
- For new plots, install Matplotlib and run `python -B -m bon.plot reproduced/qwen` or point it at one of the bundled result directories.
