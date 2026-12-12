# When More Verification Hurts Best-of-N Selection with Repeated Answers

[Read the revised preprint](preprint/preprint.pdf) · [arXiv source archive](preprint/arxiv-source.zip) · [Reproduce the results](preprint/README.md)

The revision leads with the theory of score ties and repeated answers. On 417 mixed MATH pools, averaging five ratings changes Best-of-64 accuracy by −3.49 points for Luna and +7.33 for Terra. Across all 900 problems the corresponding changes are −1.61 and +3.40 points. See the paper for intervals, grouping assumptions and alternative tie policies.

## Earlier project materials

CS 578 final project (Nalin Rajput, Muttaqi Ahmad Alladin, Sai Dhanush Bharata).

Archived snapshot (paper, code and data as of 1 Dec 2026): [doi:10.5281/zenodo.24727509](https://doi.org/10.5281/zenodo.24727509) (v2; [all versions](https://doi.org/10.5281/zenodo.24727222)).

The [earlier workshop paper](paper/main.pdf) compares one through five verifier calls on the same
85 multiplication problems. Five calls improve the accuracy change from 8 to 64 candidates by
3.48 percentage points for Gemini and worsen it by 4.49 points for GPT Luna. The paired
difference is 7.97 points (95% CI 2.54 to 13.33). Jev's estimate is −1.05 points (−3.53 to 1.43).
On trivia, Best-of-64 scores below a single draw for both tested verifiers. Neither planned
prediction about changing the scores was confirmed.

**Continuing the Gemini run with your own quota? Read [CONTINUE.md](CONTINUE.md).**

The [LM Studio Qwen experiments](lm_studio_qwen_experiments/README.md) contain a separate completed run with 240 integer-answer prompts, raw responses, and results.

## Status (1 Dec 2026)

| Part of the proposal | State |
|---|---|
| Finite-score theory | Done: proofs in [THEORY.md](THEORY.md), numerically verified (`bon/core.py`, `experiments/verify.py`) |
| Synthetic verifiers with matched global metrics | Done (`experiments/synthetic.py`, `figures/`) |
| Real LLM pilot (24 problems x 16 answers, 5 verifier votes) | Done (`results/llm_pilot.json`) |
| Real LLM full run (102 problems x 64 answers) | **Partly done.** 96 of 102 problems have all 64 answers, and 85 have complete five-vote scores. |
| MATH-500 feasibility probe | Gemini Flash is 88% correct and only 37 of 200 problems have both correct and incorrect answers (`results/llm_math_probe.json`). |
| SimpleQA number and date questions | 100 questions, 64 answers each, scored by Jev and GPT Luna. [Analysis plan](data/trivia/ANALYSIS_PLAN.md) and [results](results/trivia_checks.json) |
| Final report, AI-use statement, presentation | [Workshop paper](paper/main.pdf) and [slides](slides/). To rebuild the paper, run `python paper/make_figures.py` and `python paper/make_votes_figure.py`, then `latexmk -pdf main.tex` in `paper/`. |

### Gemini Flash extension to N=128

The December 1, 2026 run added 840 single-turn generations using `gemini-3.8-flash-low`
through Antigravity's Gemini API provider. The project exhausted its prepaid API credits
at 7,042 of 13,056 generations. Thirteen five-digit problems have 128 answers and ten
have all five verifier votes available from the earlier run.

On those ten problems, five-vote Best-of-N accuracy was 90.85% at N=64 and 89.18% at
N=128. The paired change was −1.67 percentage points, and the 95% interval includes
zero (−5.02 to 0.00). The remaining five-, six-, and seven-digit pools are incomplete.
See the [N=128 results](results/llm_full_mul_n128.json) and
[figure](figures/fig6_llm_full_mul_n128.png). Resume steps are in [CONTINUE.md](CONTINUE.md).

### Full run: results so far (`results/llm_full_mul.json`, `figures/fig6_llm_full_mul.png`)

Gemini 3.8 Flash (low) answers each multiplication 64 times; Gemini 3.8 Flash scores each
distinct answer 0-100, and the score is the mean of k independent votes. BoN accuracy for
N < 64 averages over random subsets of the 64 answers; intervals resample problems.

| Verifier | Problems | N=1 | 2 | 4 | 8 | 16 | 32 | 64 | Change 8 to 64 (95% CI) |
|---|---|---|---|---|---|---|---|---|---|
| 1 vote, all | 85 | 0.503 | 0.551 | 0.578 | 0.589 | 0.590 | 0.588 | 0.581 | -0.007 (-0.0304, +0.0070) |
| 1 vote, 5 digits | 34 | 0.783 | 0.817 | 0.834 | 0.836 | 0.833 | 0.826 | 0.811 | -0.025 (-0.0772, +0.0013) |
| 1 vote, 6 digits | 34 | 0.399 | 0.467 | 0.510 | 0.530 | 0.537 | 0.538 | 0.538 | +0.008 (-0.0010, +0.0213) |
| 1 vote, 7 digits | 17 | 0.150 | 0.185 | 0.202 | 0.212 | 0.210 | 0.211 | 0.210 | -0.002 (-0.0065, +0.0021) |
| 2 votes, all | 85 | 0.502 | 0.571 | 0.623 | 0.651 | 0.660 | 0.661 | 0.660 | +0.009 (+0.0022, +0.0184) |
| 3 votes, all | 85 | 0.502 | 0.581 | 0.650 | 0.696 | 0.716 | 0.718 | 0.718 | +0.023 (+0.0099, +0.0378) |
| 3 votes, 5 digits | 34 | 0.782 | 0.825 | 0.854 | 0.870 | 0.875 | 0.875 | 0.875 | +0.005 (-0.0010, +0.0165) |
| 3 votes, 6 digits | 34 | 0.398 | 0.523 | 0.630 | 0.696 | 0.718 | 0.718 | 0.719 | +0.022 (+0.0071, +0.0406) |
| 3 votes, 7 digits | 17 | 0.151 | 0.210 | 0.281 | 0.346 | 0.392 | 0.404 | 0.404 | +0.058 (+0.0087, +0.1180) |
| 5 votes, all | 85 | 0.503 | 0.599 | 0.697 | 0.777 | 0.816 | 0.823 | 0.812 | +0.036 (-0.0004, +0.0694) |
| 5 votes, 5 digits | 34 | 0.783 | 0.843 | 0.891 | 0.923 | 0.935 | 0.935 | 0.928 | +0.005 (-0.0265, +0.0320) |
| 5 votes, 6 digits | 34 | 0.399 | 0.541 | 0.684 | 0.786 | 0.824 | 0.824 | 0.813 | +0.028 (-0.0219, +0.0711) |
| 5 votes, 7 digits | 17 | 0.151 | 0.225 | 0.331 | 0.465 | 0.562 | 0.598 | 0.578 | +0.113 (-0.0293, +0.2353) |
| Jev, Gemini's 85 | 85 | 0.502 | 0.543 | 0.569 | 0.571 | 0.544 | 0.509 | 0.486 | -0.085 (-0.1318, -0.0405) |
| Jev, all | 96 | 0.463 | 0.499 | 0.522 | 0.521 | 0.493 | 0.460 | 0.440 | -0.081 (-0.1235, -0.0426) |
| Jev, 5 digits | 34 | 0.783 | 0.806 | 0.815 | 0.817 | 0.806 | 0.793 | 0.790 | -0.027 (-0.0812, +0.0136) |
| Jev, 6 digits | 34 | 0.399 | 0.453 | 0.490 | 0.485 | 0.444 | 0.406 | 0.395 | -0.091 (-0.1696, -0.0172) |
| Jev, 7 digits | 28 | 0.152 | 0.182 | 0.205 | 0.205 | 0.172 | 0.120 | 0.070 | -0.135 (-0.2210, -0.0599) |

**Jev verifier** (`experiments/jev_verify.py`, `results/llm_full_mul_jev_single.json`): TypeSafe's
Jev (`jev-1.14.0`) scores each distinct answer once with a probability that the claimed
product is exact, one request per answer (1,171 requests), so scores are independent across a
problem's answers. It covers all 96 complete problems; the "Gemini's 85" row uses the same
problems as the Gemini rows.

- On all 96 problems, Jev peaks at N = 6 when every integer budget is evaluated. Accuracy
  falls by 8.1 points from N = 8 to 64. The separate comparison of N = 64 with a single draw is
  −2.4 points (95% CI −9.2 to +4.8).
- Jev's within-problem AUROC is 0.68, so it does separate right from wrong on average, yet the
  top score is a wrong answer on 53 of 96 problems. This is result 1 above: large-N BoN follows
  `m_K`, the correctness at the top score, not AUROC.
- Scores are graded (85 distinct values). The pooled plug-in prediction rises to 0.80 at
  N = 64 while the measured curve falls to 0.44, the gap that result 8 predicts.
- **The theory explains it problem by problem** (`python -m experiments.jev_theory`,
  [THEORY.md](THEORY.md) section 8). On the 48 problems where Jev's top score level is its
  most often correct, none declines. On the other 48, every answer at Jev's top score is wrong,
  and 47 decline (the last is at zero by N = 8).

- With one vote, overall accuracy changes by -0.8 percentage points from N = 8 to N = 64. The confidence interval includes zero.
- Across the same 85 problems at N = 64, accuracy is 58.1% with one vote and 81.2% with five votes.
- Generation has saved 6,202 of 6,528 answers. 6 problems still need candidates.
- 11 complete candidate pools still need five usable votes for every distinct answer.

## Generator by verifier results (1 Dec 2026)

Mental multiplication. The peak column searches powers of two. Change is from N = 8 to the
largest N, with a 95% interval over problems.
Details, tables and figures are in the paper draft, [paper/main.pdf](paper/main.pdf).

| Generator | Verifier | Problems | A(1) | Peak | A(largest N) | Change | Reading |
|---|---|---|---|---|---|---|---|
| Gemini Flash | Gemini, 5 votes | 85 | 0.503 | 0.823 at N=32 | 0.812 at 64 | +0.036 (+0.002, +0.070) | plateau |
| Gemini Flash | Jev, one call | 96 | 0.463 | 0.522 at N=4 | 0.440 at 64 | -0.081 (-0.124, -0.043) | decline |
| Gemini Flash | GPT Luna, 5 votes | 96 | 0.463 | 0.496 at N=4 | 0.382 at 64 | -0.101 (-0.151, -0.059) | decline |
| GPT Luna | Jev, one call | 50 | 0.276 | 0.362 at N=16 | 0.341 at 128 | -0.015 (-0.075, +0.038) | not significant |
| GPT Luna | GPT Luna, 5 votes | 50 | 0.276 | 0.312 at N=4 | 0.279 at 128 | -0.032 (-0.068, -0.005) | decline |

- When Luna verifies its own answers, accuracy at N = 128 is 27.86% with the average single
  call and 27.90% with five calls. The paired difference is +0.035 points (95% CI −3.44 to +3.74).
- Coarsening a weak verifier's score reduces its decline: rounding Jev's score from two decimals
  to one raises accuracy at N = 64 from 0.440 to 0.519 on the same answers
  (`experiments/revision_checks.py`).
- Fitting on one half of each problem's answers and measuring on the other gives correlations
  of 0.32 to 0.98 across multiplication settings and 0.23 to 0.98 including trivia. Repeated
  answers share a cached score across halves.
- The shape theorem is the finite-score case of Gui et al. (arXiv:2610.34375), not a new result.
  Jev's peak over every budget is N = 6 (0.525); its accuracy at N = 64 is not significantly
  below the single-sample accuracy.
- GPT Luna ran through the Codex CLI with tools disabled (`llm/codex.py`, `experiments/gpt_run.py`,
  `experiments/gpt_verify.py`, `experiments/gpt_jev.py`). Its problems use 4- and 5-digit factors
  and 128 answers each, because it is much weaker at this task than Gemini Flash.

## Second task: trivia (1 Dec 2026)

GPT Luna's 64 answers to 100 SimpleQA number and date questions, scored by Jev and by five GPT Luna
votes. The analysis and two predictions were written before any scoring
([data/trivia/ANALYSIS_PLAN.md](data/trivia/ANALYSIS_PLAN.md)); results are in
`results/trivia_checks.json`.

| Verifier | A(1) | A(8) | A(64) | Change 1 to 64 (95% CI) |
|---|---|---|---|---|
| Jev | 0.297 | 0.260 | 0.239 | -0.058 (-0.113, -0.004) |
| GPT Luna, 5 votes | 0.297 | 0.282 | 0.233 | -0.065 (-0.121, -0.009) |

- The descriptive comparison puts Best-of-64 below a single draw for both verifiers. Mean
  within-question AUROC is 0.50 and 0.51 on questions with correct and incorrect answers.
- Neither prediction was confirmed: rounding Jev's score to one decimal changes A(64) by -0.001
  (-0.026, +0.019), and five Luna votes shift the 8-to-64 change by -0.016 (-0.048, +0.013).
- So the vote and score-resolution effects are established on multiplication only.

[Figure 1](paper/fig_votes.pdf) averages selection accuracy over all subsets of each size from
the five saved passes. The [curve data and paired intervals](results/votes_1_to_5.json) can
be regenerated with `python paper/make_votes_figure.py`. The descriptive trivia comparisons
and planned tests can be regenerated with `python -m experiments.trivia_checks`.

## Third task: choosing the accepted answer on Math Stack Exchange (2 Dec 2026)

No generator: the candidates are the 8 to 23 human answers to each of 200 questions, and
Best-of-N draws N of them. Jev scores each answer on its own ("was this answer accepted?").
Predictions and analysis were written before scoring
([data/mse/ANALYSIS_PLAN.md](data/mse/ANALYSIS_PLAN.md)); results are in `results/mse_checks.json`.

| Chooser | N=1 | N=4 | N=8 | Whole pool |
|---|---|---|---|---|
| Random | 0.110 | 0.110 | 0.110 | 0.110 |
| Longest answer | 0.110 | 0.126 | 0.142 | 0.140 |
| Jev, timing hidden | 0.110 | 0.197 | 0.250 | 0.263 |
| Earliest answer | 0.110 | 0.227 | 0.294 | 0.300 |
| Jev, timing shown | 0.110 | 0.239 | 0.339 | 0.355 |
| Most upvoted | 0.110 | 0.344 | 0.564 | 0.628 |

- No decline: every curve rises to the whole pool. Jev has real signal here (P1 confirmed:
  +0.140 over random at N = 8, CI +0.089 to +0.197).
- Showing when each answer was posted raises Jev's accuracy by 0.090 (P2 confirmed, CI +0.043 to
  +0.138). With timing hidden Jev is below the "pick the earliest answer" rule.
- Old questions score higher than recent ones (0.302 against 0.198), the direction predicted if
  the model had seen famous threads, but not significant (P3: CI -0.006 to +0.211).

## Baselines: majority vote and a no-signal selector (2 Dec 2026, exploratory)

**Exploratory.** Added after every verifier result above was known, with no analysis plan
before it. It uses the saved answers only (no new calls). `python -m experiments.baselines`
writes `results/baselines.json`.

- **Majority vote:** return the most frequent parsed answer among the N drawn, ties broken
  uniformly.
- **No-signal selector:** return a random distinct answer from the draw. Scores are cached per
  distinct answer, so this is where Best-of-N ends up with a verifier whose scores carry no
  information about correctness. Unlike majority vote, it ignores how often an answer was drawn.

Both are Monte Carlo estimates (2,000 draws per problem and budget) below the full pool and
exact at it. Verifier values are the paper's exact curves on the same problems. Brackets are
paired 95% bootstrap intervals over problems for the verifier minus majority vote.

| Task (problems), largest N | Majority vote | No signal | Verifiers (minus majority vote) |
|---|---|---|---|
| Gemini multiplication (85), N=64 | 0.571 | 0.359 | Gemini 5 calls 0.812 (+0.241 [+0.150, +0.341]); Gemini 1 call 0.585 (+0.014 [−0.060, +0.085]); Jev 0.486 (−0.085 [−0.198, +0.028]); Luna 5 calls 0.432 (−0.139 [−0.257, −0.025]) |
| Gemini multiplication (96), N=64 | 0.547 | 0.322 | Jev 0.440 (−0.107 [−0.214, −0.002]); Luna 5 calls 0.382 (−0.165 [−0.275, −0.056]) |
| Luna trivia (100), N=64 | 0.355 | 0.246 | Jev 0.239 (−0.116 [−0.195, −0.041]); Luna 5 calls 0.233 (−0.122 [−0.203, −0.046]) |
| Luna multiplication (50), N=128 | 0.350 | 0.152 | Jev 0.341 (−0.009 [−0.111, +0.095]); Luna 5 calls 0.279 (−0.071 [−0.149, −0.012]) |

- Majority vote rises with N on every task, while the no-signal selector falls below single-draw
  accuracy (0.297 on trivia, 0.463 on the 96 multiplication problems).
- On trivia, Jev and five-call Luna end at or below the no-signal selector. Their decline below
  one draw is what a verifier without ranking signal does when it selects among distinct answers.
- On multiplication, Jev and Luna are well above the no-signal selector, so they carry signal. Most
  are still below majority vote at the largest N. Jev on Luna's answers is level with it, and Jev
  peaks at 0.362 at N=16, above majority vote at the same N (0.341).
- Five-call Gemini is the only verifier clearly above majority vote, by 24 points at N=64.

## MATH: answer pools for the main experiment (4 Dec 2026)

900 problems from the MATH test set (levels 3 to 5, no MATH-500 problem, stratified by level and
subject), 64 boxed answers each from GPT Luna (effort none, no working shown).
`python -m experiments.math_main analyse` grades and merges them: `results/math_main_pools.json`.
GPT Luna and GPT Terra have scored every candidate of the 417 mixed pools, five calls each
(`python -m experiments.math_main votes`, `data/math/main_luna/votes_*.jsonl`); the numbers below
are in `results/story.json` (`python -m experiments.story`). The analysis plan is
`data/math/ANALYSIS_PLAN.md`.

| | Problems | Accuracy | Mixed pools | All correct | All wrong | Candidates per pool |
|---|---|---|---|---|---|---|
| All | 900 | 39.4% | 417 | 22.1% | 31.6% | 9.5 |
| Level 3 | 279 | 55.8% | 134 | 34.1% | 17.9% | 6.2 |
| Level 4 | 296 | 40.2% | 137 | 23.3% | 30.4% | 9.4 |
| Level 5 | 325 | 24.6% | 146 | 10.8% | 44.3% | 12.4 |

Judges on the 417 mixed pools (whole pool drawn, N = 64; paired 95% bootstrap intervals over
pools). A single answer is correct 37.4% of the time; plurality vote picks a correct answer in
43.9% of pools, a uniformly chosen distinct answer in 22.6%.

| Judge | AUROC, one → five calls | A(64), one → five calls | Five minus one on A(64) − A(8) | Tie loss change | Outright loss change | Ties broken over distinct answers (one call) |
|---|---|---|---|---|---|---|
| GPT Luna | 0.520 → 0.529 (+0.9 [−1.6, +3.2]) | 34.2% → 30.7% (−3.5 [−6.3, −0.7]) | −3.8 [−5.8, −1.8] | −22.8 | +26.3 | −9.7 [−11.6, −7.8] |
| GPT Terra | 0.741 → 0.817 (+7.6 [6.0, 9.2]) | 53.1% → 60.4% (+7.3 [4.6, 10.1]) | +2.5 [+0.4, +4.5] | −18.9 | +11.6 | −6.2 [−7.9, −4.7] |

Terra minus Luna, effect of five calls on A(64) − A(8): +6.2 points [3.4, 9.0]. Luna's second,
independent batch of five calls on 100 pools: a pool lost outright in the first batch is lost
outright again 84% of the time (overall 66%); five-call means correlate at r = 0.71.

A mixed pool holds at least one correct and one wrong answer; only those can show a difference
between selectors. Grading audit (`results/math_main_audit.md`): 0 of 200 random labels wrong,
1 of 100 merged groups wrong, two math-verify errors found and fixed.

## Claude judges

The MATH experiment of `preprint/` has one generator (GPT Luna) and two judges (GPT Luna, GPT Terra).
The code can now repeat it with Claude Sonnet (`claude-sonnet-5-5`) and Claude Haiku
(`claude-haiku-5-5`) as judges of the same 417 mixed pools, and with Claude Haiku as a second
generator. **No Claude call has been made yet**: the `claude` CLI on the laptop is installed but
its sign-in has expired, and the checks made found no other route (no `ANTHROPIC_API_KEY` in the
shell environment, no Anthropic SDK, Gemini models only in the Antigravity CLI, no `claude` on the
Mac Mini's path; saved secrets files and the keychain were not read). Nothing below has results; see [results/claude_family.md](results/claude_family.md).

- [llm/claude.py](llm/claude.py): `run_jobs` with the interface of `llm/codex.py`, through
  `claude -p`. No tools, no MCP servers, a one-line system prompt, a clean environment, thinking
  switched off and checked on every reply (a reply that reports thinking tokens or a second turn
  is saved as an error). Each line records the model id the API resolved. A rating with no integer
  is asked again up to three times. The thinking-off setting has not been confirmed on a live call.
- `experiments.math_main` and `experiments.math_pilot` take the Claude model ids;
  `math_main generate|analyse|votes` take `--pool` (`main_luna`, or `main_haiku` for Haiku's answers).
- `experiments.story`, `tie_audit`, `tied_budget` and `verification_controls` include a Claude
  judge once its five ratings cover every candidate of the mixed pools; until then their outputs
  are the same as before.
- `experiments.claude_family` prints Table 1 of the manuscript for every (pool, judge) and writes
  `results/claude_family.json`, and checks its numbers against `results/story.json`. On the two
  GPT judges it reproduces the manuscript's Table 1.

After signing in (`claude auth login`), on the laptop:

```sh
# 56 test calls into a scratch file: speed, tokens, zero thinking tokens, share of replies that are not a bare integer
python -m experiments.math_main votes --model claude-haiku-5-5 --calls 2 --pools 5 --file test_claude-haiku-5-5.jsonl
python -m experiments.math_main votes --model claude-haiku-5-5
python -m experiments.math_main votes --model claude-sonnet-5-5
python -m experiments.story && python -m experiments.claude_family
python -m experiments.math_pilot generate --model claude-haiku-5-5 --mode answer   # 60 pilot problems
python -m experiments.math_main generate --model claude-haiku-5-5 --pool main_haiku
python -m experiments.math_main analyse --pool main_haiku                          # needs .grader
python -m experiments.math_main votes --model claude-haiku-5-5 --pool main_haiku
python -m experiments.math_main votes --model claude-sonnet-5-5 --pool main_haiku
```

## Run

```bash
python -m experiments.verify
```

```bash
python -m experiments.synthetic
```

Needs numpy, scipy, matplotlib. The second command rewrites `figures/` and `results/synthetic.json`.

The LLM experiments need the Antigravity CLI (`agy`) signed in. The MATH tasks also need the
grader's environment (`llm/math500_grader.py`, math-verify 0.9.0); the multiplication task does not.

```bash
python3 -m venv .grader && .grader/bin/pip install math-verify==0.9.0
```

```bash
python -m experiments.llm_run --tag pilot --task mul --per-stratum 8 --responses 16 --votes 5
```

## Model

One prompt, IID responses, score `S` in `{s_1 < ... < s_K}`, correctness `U`.
`p_j = P(S = s_j)`, `m_j = P(U = 1 | S = s_j)`, `F_j = P(S <= s_j)`.

    A(N)          = sum_j m_j (F_j^N - F_{j-1}^N)
    A(N+1) - A(N) = sum_{j<K} (m_{j+1} - m_j) F_j^N (1 - F_j)

## Results so far

Derivations are in [THEORY.md](THEORY.md). Each item is checked in `experiments/verify.py` unless marked otherwise.

1. **Endpoints.** `A(1)` is the generator's base accuracy and `A(N) -> m_K`. Large-N BoN is
   decided by one number, the conditional correctness at the top score level.
2. **AUROC only fixes N = 2.** `A(2) = pi^2 + 2 pi (1 - pi) AUROC` with `pi = A(1)`. Beyond
   N = 2 the curve is not a function of AUROC and base accuracy.
3. **Shape.** The number of sign changes of `A(N+1) - A(N)` in N is at most the number of sign
   changes of `m_{j+1} - m_j` (Descartes/Laguerre rule for sums of exponentials). So monotone
   `m` gives monotone `A`, and a single-peaked `m` gives a single-peaked `A` with one best
   budget. Proved in [THEORY.md](THEORY.md) (Theorem 3, via Laguerre's rule of signs) and
   verified on 2000 random verifiers.
4. **Best budget, K = 3** with `m_1 < m_2 > m_3`: `N* = max(1, ceil(t*))`,
   `t* = log[(m_2 - m_1)(1 - F_1) / ((m_2 - m_3)(1 - F_2))] / log(F_2 / F_1)`. (Fig. 3)
5. **Global metrics can match exactly while scaling differs.** Fig. 1 has two verifiers on
   the same score grid that agree on base accuracy, threshold accuracy, ECE, Brier score
   and AUROC to 1e-9. One has `m = 0.3` on the top 2% of score mass, the other is monotone.

   | N | 1 | 2 | 4 | 8 | 16 | 32 | 64 |
   |---|---|---|---|---|---|---|---|
   | tail-flawed | 0.495 | 0.575 | 0.630 | 0.653 | 0.633 | 0.560 | 0.444 |
   | monotone    | 0.495 | 0.575 | 0.636 | 0.666 | 0.674 | 0.675 | 0.675 |

   The tail-flawed verifier peaks at N = 9 and falls below its own N = 1 accuracy by N = 64.
6. **Sampling horizon.** Lowering `m` by `delta` on a top level of mass `eps` moves ECE and
   base accuracy by `eps * delta` but costs exactly `delta (1 - (1 - eps)^N)` in BoN accuracy.
   The flaw is invisible for `N << 1/eps` and fully paid for `N >> 1/eps`. (Fig. 2)
7. **Predicting the curve from N = 1 data.** The plug-in estimate of `A(N)` from n scored
   single responses has RMSE at N = 64 of 0.16 (n = 300), 0.045 (n = 3000) and 0.016
   (n = 30000) on the Fig. 1 verifier; error grows roughly like `sqrt(N / n)`. (Fig. 4,
   simulation with 400 repetitions)
8. **Pooling across prompts breaks the prediction.** BoN maximises within a prompt, so the
   pooled `m(s)` does not determine `A(N)`. Fig. 5 has a population whose pooled `m` is
   monotone with AUROC 0.69, yet BoN gives no gain at all because the score only tracks
   prompt difficulty, and another whose pooled `m` is monotone while BoN falls from 0.50 to
   0.35. The real experiment must estimate `m` within prompt (or within difficulty strata).

## What the real-LLM experiment needs to test

- Does the measured `A(N)` match the plug-in prediction built from per-prompt score/correctness data?
- Does tail conditional correctness (top 1/N of scores within a prompt) predict the change
  from `A(8)` to `A(64)` better than AUROC, ECE or pooled calibration do?
- Is any gap to the prediction explained by result 8 (prompt heterogeneity)?

## Pilot on real LLM output

24 multiplication problems, 16 Gemini Flash answers each, every distinct answer scored by 5
independent Gemini Flash verifier calls (score = mean). Wide intervals: 24 problems.

| N | 1 | 2 | 4 | 8 | 16 |
|---|---|---|---|---|---|
| Measured BoN accuracy | 0.476 | 0.569 | 0.666 | 0.761 | 0.836 |
| Predicted, within-problem scores | 0.474 | 0.563 | 0.649 | 0.729 | 0.790 |
| Predicted, pooled scores | 0.474 | 0.701 | 0.878 | 0.936 | 0.941 |

- A single verifier call returns almost only 0 or 100 and says 100 to most wrong answers.
  Accuracy at N = 16 is 0.54 with 1 vote, 0.67 with 3 and 0.84 with 5.
- The pooled prediction overshoots, as result 8 predicts.
- No decline with N yet. On 5 of 24 problems a wrong answer was scored 100 by all five votes.
