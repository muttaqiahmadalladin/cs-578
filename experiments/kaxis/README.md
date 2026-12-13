# New experiments: when do more verifier calls help Best-of-N?

These five experiments test the tie-vote theory in [PLAN.md](PLAN.md). The first three are free:
they reanalyse the answer pools and verifier calls already saved in `data/`, with no model calls.
The last two need new verifier or generator calls.

Run everything from the repository root. Experiments 1 to 3 need only numpy. Each writes a JSON
file and a Markdown summary to `results/kaxis/`. Add `--max-problems 20` to any of them for a
quick check before the full run.

| # | Script | Tests | Cost | Time |
|---|---|---|---|---|
| 1 | `selector_suite.py` | P2, P3, theorem part (a) | Free | about 5 minutes |
| 2 | `forecast.py` | P1, the independence assumption | Free | a few minutes |
| 3 | `tie_dial.py` | P4 | Free | a few minutes |
| 4 | `judge.py` | Same-family judges; probabilities against more calls | About 21k local calls, plus about 20k API calls for an optional extra judge | Hours |
| 5 | `replicate.py` | Everything, on new data | About 96k generator calls and 100k to 140k verifier calls | Days |

Run 1 to 3 first. Their results decide how the paper is framed, and whether 4 and 5 are worth paying for.

## The idea in one paragraph

When a verifier gives tied top scores, the paper's Best-of-N breaks the tie uniformly over the
drawn copies. An answer drawn 20 times is then 20 times as likely to be picked as an answer drawn
once, so a tie acts as a vote weighted by how often each answer was drawn. Averaging more calls
breaks ties, which removes that vote. More calls therefore help only when the outright wins they
add are worth more than the vote they remove. The theorem writes accuracy as
A_k = W_k + tau_k * V_k (outright wins, plus ties times the tie-break's chance of picking the
correct answer), gives the limit as k grows, and says when more calls help. A selector that
combines the score with how often each answer appears should never get worse as calls are added.

## Experiment 1: every selector at every number of calls

```bash
python -m experiments.kaxis.selector_suite                    # every saved pool
python -m experiments.kaxis.selector_suite --cells math_main  # MATH only
python -m experiments.kaxis.selector_suite --no-curves        # whole pool only, faster
```

**What it shows.** Whether the harm from more calls belongs to the default tie-break or to the
verifier. For each pool and judge, at k = 1 to K calls, it computes on the whole pool:

- plurality vote and a uniformly chosen distinct answer;
- Best-of-N with three tie-breaks: over drawn copies (the paper's rule), over distinct answers
  (no vote), and to the most frequent answer in the top tier;
- a score-weighted vote (copies times score);
- the combined selector: log(copies) + lambda times the score's log likelihood ratio, fitted on
  half the problems and applied to the other half. lambda = 0 is plurality, and lambda = infinity
  ranks by score and breaks ties by frequency;
- pass@N, the ceiling.

It also gives A(N) curves at k = 1 and k = K for N = 1, 2, 4, ... up to the pool size, the total
calls behind every point, a plurality that spends the extra verifier calls on more samples instead,
and the decomposition W, tau, V. It checks that A = W + tau * V holds exactly on every pool.

**Predictions it tests.**

- **P2, remove the vote.** With ties broken over distinct answers, five calls no longer hurt:
  A_5 - A_1 is at least -1 point. It is refuted if the difference is below zero with a 95% interval
  that excludes zero.
- **P3, the repaired selector does not get worse.** The combined selector never falls as calls are
  added, and it stays at or above plurality minus 2 points. For GPT Luna on MATH that floor is
  41.9 (plurality 43.9 minus 2).

**Added after the first run (post hoc).** The first run refuted P3. The cause was the combined
selector's score table: fitted on 11 score bins, it was noisy and could run backwards where few
answers fell (for Jev, a score near 0 counted as strong evidence of a correct answer), and lambda was
picked from that noise. The suite now also reports a second combined selector whose table can only
rise with the score and whose lambda is fixed at 1, the value theorem part (c) gives. Its P3 check is
reported separately and labeled post hoc. The original selector and its P3 check are unchanged.

**Check.** On MATH with the paper's tie-break, the script reproduces the paper's numbers: GPT Luna
34.2 at one call and 30.7 at five, GPT Terra 53.1 and 60.4, plurality 43.9.

## Experiment 2: forecast from two calls, before paying for more

```bash
python -m experiments.kaxis.forecast
python -m experiments.kaxis.forecast --cells math_main math_repeat
```

**What it shows.** Whether two verifier calls are enough to predict if more calls will help. This
is the most useful practical claim the theory makes.

The model treats each call as pass/fail (score at least 50) and gives each answer its own pass rate.
Correct answers share one prior over pass rates and wrong answers another. Both priors are fitted
on the first two calls of half the problems. For each problem in the other half, the script uses
its first two calls to predict A_3, A_4 and A_5 (and A_10 on the 100 MATH pools with ten calls),
plus the limit as k grows. It then compares these predictions with what the saved calls show.

**Prediction it tests.**

- **P1.** The sign of A_5 - A_1 is right in every cell where the real difference is clear, and the
  mean absolute error over k = 3 to 5 is at most 3 points. A wrong sign in a cell whose interval
  excludes zero refutes it.

**Assumption checks.** The model assumes calls are independent given the answer. The script tests
this three ways:

- whether the pass rate drifts with the call's position;
- whether five-call pass counts match what the two-call fit predicts (a bootstrap p-value);
- on the ten-call MATH pools, whether calls from the two batches, collected on different days,
  agree as well as calls from the same batch.

## Post hoc: let the forecast choose the selector

```bash
python -m experiments.kaxis.gated
```

Added after the first results, and labeled post hoc. For each judge and k, half the problems act as
a labelled development set on which only two verifier calls are used. The script forecasts Best-of-N
at k calls there and compares it with plurality on the same problems. It then uses whichever wins
on the other half. It also reports the same choice made with all K calls on the development set,
and the better of the two selectors in hindsight. The method needs correctness labels on the
development problems.

## Experiment 3: the tie-rate dial

```bash
python -m experiments.kaxis.tie_dial
python -m experiments.kaxis.tie_dial --levels 2 3 5 11 101
```

**What it shows.** That ties drive the effect. The script rounds every call to 2, 3, 5, 11 or 101
levels. Fewer levels produce more ties at one call. The theory says that as ties grow, the
one-call accuracy moves toward the random-ballot vote, the correct answer's share of the draws.
It also says the distinct tie-break should take most of the dial's effect away. The grid of levels
is fixed in advance and applied to every judge. This replaces the paper's Jev rounding result,
whose rule was picked after seeing the scores.

**Prediction it tests.** P4, written out in the script's docstring as three checks (P4a to P4c),
each needing a Spearman correlation of at least 0.5 in the predicted direction. Change them in the
docstring before running if you want a different test.

**Limitation.** Most GPT Luna calls are exactly 0 or 100, so rounding barely changes them. The
dial has most room on judges with many score levels, such as Jev and GPT Terra. Experiment 2
reports the share of calls at 0 or 100 for each judge.

## Experiment 4: new judges on the existing MATH pools

```bash
# Local Qwen in LM Studio: dry run first, then five sampled calls, then one yes/no probability
python -m experiments.kaxis.judge --pools math_main --backend lmstudio --model qwen/qwen3.5-9b \
    --name qwen3.5-9b --calls 5 --temperature 0.7 --max-tokens 8 --no-thinking --dry-run
python -m experiments.kaxis.judge --pools math_main --backend lmstudio --model qwen/qwen3.5-9b \
    --name qwen3.5-9b --calls 5 --temperature 0.7 --max-tokens 8 --no-thinking
python -m experiments.kaxis.judge --pools math_main --backend lmstudio --model qwen/qwen3.5-9b \
    --name qwen3.5-9b --yes-no --no-thinking

# Optional: an API judge from another family (any OpenAI-compatible endpoint)
python -m experiments.kaxis.judge --pools math_main --backend openai \
    --base-url https://openrouter.ai/api/v1 --api-key-env OPENROUTER_API_KEY \
    --model <provider/model> --name <short-name> --calls 5
```

**What it shows.** Two objections the reviewers raised.

- **Same family.** Both MATH judges are GPT models, like the generator. A Qwen judge and a judge
  from another family test whether the effect holds outside that family.
- **Probabilities instead of more calls.** The yes/no run reads the probability of "Yes" from the
  first token's log-probabilities. That gives a continuous score from one call, which breaks ties
  without extra calls. If it beats five sampled calls, the cheap fix is to read probabilities.

**Cost.** The 417 mixed pools hold 3,545 candidates. Five calls are 17,725 requests, and the yes/no
run adds 3,545. Use `--limit-pools 20` for a pilot. A rerun resumes where it stopped. Calls are
saved to `data/math/main_luna/votes_<name>.jsonl` and `scores_<name>_yesno.jsonl`, in the same
format as the GPT files. Experiments 1 to 3 then include the new judge automatically.

**Before the full run.** Check that LM Studio returns log-probabilities. If it doesn't, the yes/no
rows are saved with an error and no score. The five sampled calls still work.

## Experiment 5: a preregistered replication

```bash
python -m experiments.kaxis.replicate power        # mixed pools needed for 80% power
python -m experiments.kaxis.replicate select --n 1500
# Fill in and commit PREREGISTRATION.md now, before any answer exists.
python -m experiments.kaxis.replicate generate --tag <gen> --backend openai --base-url <url> \
    --api-key-env <VAR> --model <generator> --dry-run
python -m experiments.kaxis.replicate generate --tag <gen> --backend openai --base-url <url> \
    --api-key-env <VAR> --model <generator>
python -m experiments.kaxis.replicate analyse --tag <gen>
python -m experiments.kaxis.judge --pools replication:<gen> --name <judge> ...   # for each judge
python -m experiments.kaxis.selector_suite --cells replication
python -m experiments.kaxis.forecast --cells replication
python -m experiments.kaxis.tie_dial --cells replication
```

**What it shows.** Whether everything above holds on data nobody has looked at, with a generator
from another family.

`select` takes MATH test problems at levels 3 to 5 that are not in the main run, the pilot or the
earlier probe. That leaves 2,624 eligible problems. It draws 1,500, stratified by level and
subject. `select` and `analyse` need the MATH grader environment:

```bash
python3 -m venv .grader && .grader/bin/pip install math-verify==0.9.0
```

**Power.** The paired standard deviation per problem is about 29 points. With Holm correction over
four judges, `power` gives about 590 mixed pools for a 4-point effect and about 770 for a
3.5-point effect. The main run had 46% mixed pools, so 1,500 problems give roughly 690 mixed pools
if the new generator behaves similarly.

**Cost.** 1,500 problems with 64 answers each is 96,000 short generator calls. Each judge then costs
five calls per candidate, about 30,000 if the pools look like the main run's.

## Files

- `PLAN.md`: the theory, the four predictions, the baselines and the main risk.
- `PREREGISTRATION.md`: the template to fill in and commit before experiment 5 generates anything.
- `data.py`: loads every saved pool and judge into one format.
- `selectors.py`: the selectors, the decomposition and the bootstrap.
- `gated.py`: post hoc, the selector chosen by the two-call forecast.
- `backends.py`: model calls through the Codex CLI, LM Studio or any OpenAI-compatible API.
  API keys are read from environment variables and never written to disk.
