# MATH, open-weight judge: analysis plan (addendum to ANALYSIS_PLAN.md)

Part 3 of `CONFERENCE_PLAN.md`. Written on 13 December 2026, **after** the GPT Luna and GPT Terra
results on the main pools were known (`results/story.json`, paper Table 1) and before any open
judge scored a main pool. The pilot section below is filled in from the pilot pools only, and the
file is committed before the main run starts. Rules, analysis set, bootstrap and the meaning of
*confirmed / not confirmed / contradicted* are those of `ANALYSIS_PLAN.md`.

## Why

Reviewers cannot rerun GPT Luna, GPT Terra or Jev, and a judge's score can be read from its token
probabilities instead of from sampled replies (Kwok et al. 2026). An open judge run locally answers
both, and it separates two things that averaging calls changes at once: **noise** (one sampled call
against many) and **resolution** (a coarse integer grid against a continuous score).

## Judge and protocol

- Model: first Qwen3-4B-Instruct-2507 (Apache-2.0, Q8_0), non-thinking, served by Ollama 0.40.22
  on a GTX 1660 Ti. It failed the pilot gate below, so the main pools are judged by **Qwen3.5-4B**
  (`qwen3.5:4b`, digest d8b0f5e9…, Apache-2.0) with thinking off, as this plan allowed. The model
  tag, digest and Ollama version are on every row (`experiments/open_judge.py`, `llm/ollama.py`).
- Prompt: `Math500.verify_prompt`, the GPT judges' prompt, as the only user turn, no system turn.
- Candidates: the same 3,545 candidates of the 417 mixed pools (pools in increasing SHA-1 of the
  problem id). Pilot: the 381 candidates of the 60 pilot problems, never part of the main numbers.
- Sampling: temperature 1, no top-k/top-p/min-p truncation, no repetition penalty, replies capped
  at 64 tokens, so that the sampled replies and the token probabilities describe the same
  distribution. Seed per call from the SHA-1 of the call id. A reply with no integer is asked
  again, up to three times, with a new recorded seed (as in `ANALYSIS_PLAN.md`).
- Cache. The first, uncached evaluation of a prompt gives probabilities up to about 0.03 different
  from later, cached requests on this GPU. For every candidate, a fixed unrelated prompt is
  evaluated first, then the candidate's prompt (`ollama.warm`), and only then are the measured
  requests made; a candidate's numbers are therefore identical whatever ran before it (checked:
  bit-identical after three different predecessors, both models). A candidate is saved only if the
  model stayed loaded while it was computed (Ollama's `load_duration`); otherwise it is recomputed.
  Nothing else uses the Ollama server during a run.
- Per candidate:
  - **five sampled calls** (`votes_<slug>.jsonl`, scored by `parse_int` and clipped to 0-100 like
    every judge);
  - **the exact score distribution of one call** (`logits_<slug>.jsonl`): every reply whose
    probability is at least 1e-4 is followed token by token to its end and scored exactly as a
    sampled reply is (`ollama.score_tree`). From it: the **expected score** *E* (over replies that
    contain an integer), the **greedy** reply (temperature 0) and the mode. Mass outside the 20
    reported alternatives or below 1e-4 (unseen), on replies with no integer (invalid), or on
    replies still open after 64 tokens (truncated) is reported, not redistributed silently. A
    greedy reply with no integer ranks below every scored candidate, like an unparsed answer.

## Conditions

| | coarse (integer grid) | fine (continuous) |
|---|---|---|
| **noisy** | one sampled call (average over the five) | mean of five sampled calls |
| **noise-free** | greedy reply; *E* snapped to the nearest value one sampled call produced | expected score *E* |

Also *k* = 2, 3, 4 sampled calls (all subsets, averaged), *E* rounded to multiples of 10, and *E*
rounded to the nearest integer. The snapping grid is the set of values single sampled calls took on
the analysed candidates. Accuracy at N = 8 is *A*(8) with ties over drawn answers; *D*, *V*,
*B* = *D* − *V*, outright and tie loss are computed on the whole pool (N = 64), where they are exact.
(Changed before the main run: an earlier draft named *E* rounded to 0.01, which on the pilot equals
*E* exactly, and asked for *V* and *B* at N = 8 as well.)

## Pilot (26 mixed pilot pools, 182 candidates; `results/open_judge_pilot_<slug>.json`)

- Gate: if one-call AUROC on the mixed pilot pools is below 0.55 the judge carries no signal
  (as on trivia); the main run then uses Qwen3.5-4B instead (already installed), and this is
  reported. No other model switch is allowed.
- **Qwen3-4B-Instruct-2507: gate failed.** One-call AUROC 0.544 (five calls 0.551, *E* 0.524);
  15 distinct single-call values; *D*(64) 32.8% with one call, 30.9% with five, 30.8% with *E*,
  plurality 34.6%. Tree checks: all 910 sampled values have tree probability ≥ 1e-4, *E*
  correlates 0.98 with the mean of the five samples. These data are kept and reported, but this
  judge is not run on the main pools. (Collected with an earlier version of the tree, which read
  only the leading digits of a reply; every one of its 910 sampled replies was a bare integer or an
  integer followed by "%", for which the two versions agree.)
- **Qwen3.5-4B: gate failed.** One-call AUROC 0.502 (five calls 0.432, *E* 0.470); 75 distinct
  single-call values; *D*(64) 25.4% with one call, 23.1% with five, 23.1% with *E*, greedy
  29.7%, plurality 34.6%. Its replies are very spread: *E* correlates only 0.75 with the mean of
  its own five samples. Tree checks: 909 of 910 sampled values have tree probability ≥ 1e-4;
  mean unseen mass 0.8% (max 3.6%), invalid 0.25%; 4 calls retried for a missing integer, 3
  replies hit the 64-token cap, none left without an integer. (Collected in two parts, 353 then
  28 candidates, around a restart of the machine; results do not depend on the split.) Under the
  plan as first written, no open judge would now be run on the main pools; see the addendum.

## Addendum: a larger open judge, Qwen3-8B (added 13 December 2026, after the 4B pilots)

Written before any Qwen3-8B call was made, while the Qwen3.5-4B pilot was running and looked
likely to fail the gate (7 of 26 pools done, one-call AUROC 0.44). It goes beyond the single model
switch the plan allowed, so everything from this judge is reported as a separate, added analysis,
labelled as decided after the 4B pilots were seen.

- Model: Qwen3-8B (`qwen3:8b` in Ollama, Q4_K_M, Apache-2.0), thinking off, same prompt, same
  candidates, same protocol and analysis as above (`experiments/open_judge.py`,
  `experiments/open_judge_analysis.py`).
- Pilot: the same 26 mixed pilot pools and the same 0.55 gate. If it passes, it judges the 417 mixed
  main pools and O1-O9 are tested for it, with the O7 direction set by its own pilot AUROC. If it
  fails, it is reported with the 4B pilots and no open judge is run on the main pools.
- If Qwen3.5-4B passes its gate, both Qwen3.5-4B (as planned) and Qwen3-8B (if it also passes) are
  run on the main pools; Qwen3.5-4B's results are the planned ones and Qwen3-8B's the added ones.
  No further model is added.
- **Outcome: Qwen3-8B cannot be used with this prompt.** With thinking off it mostly ignores the
  instruction to reply with only an integer and starts a worked solution: across the 381 pilot
  candidates the probability that its reply begins with a digit has mean 0.33 and median 0.13, and
  is below 0.5 for 69% of candidates (`results/open_judge_compliance_qwen3-8b.json`). Its sampled
  "scores" would be the last number of a solution cut at 64 tokens, and its score tree does not
  terminate in reasonable time (on the fifth pilot candidate, 97% of the first-token mass is on
  prose). The pilot was stopped after 4 complete candidates, which are kept; no correctness of any
  8B score was looked at. The prompt is fixed by the project rules, so it was not changed for this
  model. Qwen3-8B is reported as a judge that does not follow the scoring format.

## Addendum: Qwen3.5-9B (added 13 December 2026, after the 4B and 8B results)

Written after the Qwen3-4B, Qwen3.5-4B and Qwen3-8B outcomes above, so it is an added analysis,
labelled as decided after those results. It breaks the rule above that no further model is added;
the reason is that no open judge has yet produced informative scores, and the paper's main gap is
that every informative judge is a GPT model.

- Model: Qwen3.5-9B (`qwen3.5:9b` in Ollama, digest 56671c2ab938), thinking off, same prompt,
  candidates, protocol and analysis (`experiments/open_judge.py`,
  `experiments/open_judge_analysis.py`). The raw render matches the chat template exactly on the
  5 check prompts.
- Before this addendum, 3 pilot candidates were collected as a speed and format test: about 24 s
  per candidate, valid mass above 0.998, every sampled reply an integer. They are kept. No
  correctness of any score was looked at.
- Pilot: the same 26 mixed pilot pools and the same 0.55 gate. If it passes, it judges the 417
  mixed main pools in the collection order of `open_judge.py`, and O1-O9 are tested with the O7
  direction set by its own pilot AUROC. At about 24 s per candidate the main run takes about a day;
  if it is stopped before the end, the analysis set is the pools completed with every candidate,
  reported with their number. If it fails the gate, it is reported with the other open judges.
- The main run's calls are also analysed with `experiments.kaxis.reanalysis` (limit condition,
  Bayes selector), as for the added GPT judges (`ANALYSIS_PLAN.md`, last addendum).

## Hypotheses (Qwen judge, 417 mixed main pools)

Five sampled calls against one, as H1-H4 of the main plan:

- **O1** within-problem AUROC is higher; **O2** tie loss at N = 64 is lower; **O3** outright loss
  at N = 64 is higher; **O4** with one call, breaking top ties over distinct answers lowers
  accuracy (*B*₁ > 0).

From the token probabilities:

- **O5, ties and the vote.** The share of pools with a top tie at N = 64 is ordered greedy ≥ one
  call > five calls > *E*, and *B* under *E* is smaller than under five calls.
- **O6, ranking.** AUROC under *E* is at least that of five calls, and above one call.
- **O7, primary: the sign carries over.** The effect of *E* on *D*(64), against one sampled call,
  has the same sign as the effect of five calls. The predicted sign is set by the pilot AUROC:
  ≥ 0.70 (Terra-like) both positive; ≤ 0.60 (Luna-like) both negative; in between no direction,
  descriptive only. **Predicted direction: TBD from the pilot.**
- **O8, noise against resolution.** Snapping *E* back to the one-call grid restores part of the
  vote: *B*(snapped *E*) > *B*(*E*). For a Luna-like judge *D*(snapped *E*) ≥ *D*(*E*); for a
  Terra-like judge *D*(*E*) ≥ *D*(snapped *E*).
- **O9, interaction.** *I_D* = Δ*D*(64) − Δ*D*(8) has the same sign under *E* as under five calls.

## Descriptive, no decision rule

Greedy against one sampled call; agreement of sampled replies with the tree distribution (share of
sampled values with tree probability below 1e-4); valid, invalid and unseen mass; plurality
(43.88% on these pools); by level; paired contrasts of the Qwen five-call and *E* effects against
GPT Luna's and GPT Terra's five-call effects on the same 417 pools.

## What would count against the claim

- *E* improves *D*(64) while five sampled calls do not, for the same judge: then what averaging
  fixes is sampling noise, not the loss of the tie vote.
- O4 or O5 fails: ties do not act as a vote for this judge.
