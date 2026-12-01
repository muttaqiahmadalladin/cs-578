# Trivia task: SimpleQA, number and date answers

A second Best-of-N task next to mental multiplication.

- **File:** `simpleqa_numeric.jsonl`, 1,733 questions. One JSON object per line with `qid`, `kind`,
  `topic`, `question`, `gold` (canonical answer) and `gold_raw` (the answer as written in SimpleQA).
- **Source:** SimpleQA, 4,326 short fact questions with one indisputable answer each (Wei et al.,
  "Measuring short-form factuality in large language models", 2024), from OpenAI's `simple-evals`.
  MIT licence, reproduced in `LICENSE-simple-evals`. The CSV used has SHA-256 starting `feee3f7e7db3617e`.
- **Why a subset:** SimpleQA's own grading needs an LLM judge. We keep only questions whose answer is
  a pure number, a year, a month and year, or a full date, so that correctness is an exact comparison
  done in code, and wrong answers are many and distinct. 348 number or date questions were dropped
  because the answer has units or does not parse as one unambiguous date.
- **Rebuild:** `python -m llm.trivia /path/to/simple_qa_test_set.csv`

| Kind | Questions | Reply format asked for | GPT Luna accuracy (probe) |
|---|---|---|---|
| year | 657 | `1987` | 0.30 |
| month-year | 150 | `1987-04` | 0.40 |
| date | 532 | `1987-04-23` | 0.33 |
| number | 394 | digits only | 0.33 |

The probe is 10 questions per kind with 4 answers each from `gpt-6-luna`, no reasoning and no tools:
0.34 overall, 2.6 distinct answers per question out of 4, and 13 of 40 questions with both right and
wrong answers. That is the range Best-of-N needs. It is a small probe, so treat it as a rough guide.

## Run it

Questions are sampled per kind with a fixed seed, so everyone gets the same questions for the same
`--per-stratum`. 25 per kind is 100 questions.

Gemini Flash through the Antigravity CLI (generator and verifier votes; see `CONTINUE.md` for setup):

```bash
python -m experiments.llm_run --tag trivia_flash --task trivia --per-stratum 25 --responses 64 --votes 5
```

A GPT model through the Codex CLI (generation only):

```bash
python -m experiments.gpt_run --task trivia --tag gpt_luna_trivia --model gpt-6-luna --per-stratum 25 --responses 64
```

Both save every call under `data/<tag>/` and skip saved calls on rerun. Use a new `--tag` for each
generator or model; never mix two models' answers in one folder.

## Grading rules

- Number: the last number in the reply, commas removed; `200.00` equals `200`.
- Year: a fuller date still counts if its year is right.
- Month-year and date: the reply must give that much detail; `1987` alone is unparsed for a date question.
- A reply that does not parse is wrong and gets the lowest verifier score.

Jev and GPT Luna have scored all 100 questions. Run `python -m experiments.trivia_checks`
to reproduce the [results](../../results/trivia_checks.json) from the saved scores.
The two directional tests are specified in the [preregistration](PREREGISTRATION.md).
