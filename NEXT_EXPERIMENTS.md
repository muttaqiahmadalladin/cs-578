# Next experiments for the ICML 2027 submission

Written 13 December 2026, after two rounds of three mock ICML reviews of the 8-page draft
(`preprint/`). Deadlines: abstract 14 January 2027, paper 22 January 2027 (AoE). Experiments must
finish by about 3 January so that the last two weeks go to writing.

## Where the paper stands

All six mock reviews gave the main track 4 out of 10 (weak reject, about 12 to 15%) and a workshop
6 to 7 out of 10 (about 70%). They agreed the proofs and numbers are correct and the design is
clean. They gave the same four reasons for the low main-track score:

1. **The loss comes from a verifier at chance.** GPT Luna's AUROC is 0.52, and its one-call
   accuracy (34.2%) is below a random sample (about 37.4%). "Better ranking, worse selection" is
   shown only in theory and in a replay with an imposed 9 to 1 share.
2. **The setup is narrow and closed.** There is one generator, answers come without working,
   verifiers run at reasoning effort "none", and almost all scores are exactly 0 or 100. No open
   verifier worked.
3. **The theory is light.** Theorem 1 covers a verifier with no signal. Proposition 3 covers two
   answers with independent pass or fail calls.
4. **The positioning is thin.** Chen et al. 2024 ("Are More LLM Calls All You Need?") is missing,
   and so are weighted voting, GenRM, Majority of the Bests and Landesberg 2026.

## The focus: one question, three answers

Keep the paper on one question: **when answers repeat, when do extra verifier calls help Best-of-N,
and can you tell before paying for them?** Every experiment below serves one of three answers.
Anything that does not is cut or stays in the appendix.

- **A. A general theory that predicts the sign.** For any number of distinct answers, accuracy
  splits exactly as A_k = W_k + tau_k V_k. W_k is the chance the correct answer wins alone, tau_k
  the chance it ties at the top, and V_k its share of the tied samples. A_k tends to rho, with
  AUROC^(M-1) <= rho <= AUROC. So extra calls help in the limit exactly when rho - W_1 > tau_1 V_1:
  the outright wins gained must outweigh the vote lost. This is the result the reviewers asked for
  in point 3. It is sketched in the k-axis plan (branch `kaxis-experiments`,
  `experiments/kaxis/PLAN.md`), and it needs a written proof and a test on many points, not two.
- **B. Real verifiers that rank better yet select worse.** These must be informative verifiers,
  including at least one that reasons and one open-weight verifier, tested at natural answer
  frequencies. This answers points 1 and 2.
- **C. A selector that does not get worse with more calls.** Use counts and scores together: the
  argmax of log count + lambda times the log likelihood ratio of the score. Under the model it never
  gets worse as k grows (a Blackwell argument). This turns the diagnosis into a method. The current
  cross-fitted version still drops for Luna at five calls, so the estimation needs fixing.

## Experiments, in order

Each experiment gets its analysis plan, with its predictions, committed **before** any new model
call, as the rules in `CONFERENCE_PLAN.md` require. The open-judge plan says "No further model is
added", so every new verifier below needs a new addendum, labelled as added after the 4B and 8B
pilots.

### 1. Free reanalyses of saved data (14 to 17 December, Claude)

No model calls. These are F1 to F7 in the k-axis plan. Only the ones that serve A and C are kept.

| # | What | Serves | Done means |
|---|---|---|---|
| 1a | Write the proof of the general identity, the limit rho and its AUROC bounds, and the crossover condition. Check every step numerically on the saved pools. | A | A theorem and proof in `THEORY.md`, ready for the paper |
| 1b | Test the crossover condition on many points: split the 417 pools by level and subject (F5) and by N = 8, 16, 32, 64 (F6). Predict the sign of A_5 - A_1 from one-call quantities and compare it with the measured sign. | A | A crossover plot with dozens of points and a hit rate |
| 1c | Forecast against simple baselines (F3): A_2 carried flat, a line in 1/k, and the curve from the fitting half. Also try a two-component prior for wrong answers to fix the miss on the ten-call pools. | A | The forecast's added value over baselines, or a decision to drop it |
| 1d | Fix the count-aware selector: a monotone score table, shrinkage, and lambda chosen on the fitting half. Prove that it never gets worse as k grows under the model, and evaluate it on every verifier. | C | One selector that is at least as good as plurality and as the draw rule for both GPT verifiers at every k, or a clear statement of why not |
| 1e | Compare calls with samples at equal compute (F7), for example N = 32 with two calls against N = 64 with one, with total calls on every row. | B, C | One compute-matched table |
| 1f | Add the random-sample baseline (about 37.4% on mixed pools) to every table. | B | Baseline rows in Tables 1 and 2 |

### 2. An open-weight verifier that passes the gate (14 to 28 December, local GPU)

The 4B models carried no signal, and Qwen3-8B ignored the format with thinking off. Two larger
models are already downloaded.

- **Models:** Qwen3.5-9B (6.6 GB) and Qwen3.6-27B (17 GB), thinking off, same prompt, same
  protocol (`experiments/open_judge.py`).
- **Hardware limit:** the GTX 1660 Ti has 6 GB, so both models run partly on the CPU. Time 20 calls
  first and write the measured speed into the addendum. The 27B model may take several days on
  the 417 pools. Run it unattended overnight with the pipeline script, and check the 9B model first.
- **Gate:** the same as before. Use one-call AUROC on the 26 mixed pilot pools, require at least
  0.55, and check that replies follow the integer format.
- **If a model passes:** five sampled calls plus the expected score from token probabilities on all
  417 mixed pools (3,545 answers, 17,725 calls).
- **What it shows:** a verifier anyone can rerun, from a second model family, with a continuous
  score. That tests whether the effect survives without ties.

### 3. New GPT verifiers, including one that reasons (16 to 30 December, Codex)

This adds verifiers of different quality, including one that reasons, so the theory is tested on
more than two GPT verifiers. There is no forecast committed in advance: a forecast written before
the data exist cannot be enforced, so it is not part of the plan. Forecasts and the crossover test
are judged only by cross-fitting on saved data (fit on one half of the problems, score on the other).

- **Verifiers, in priority order:**
  1. GPT Terra at reasoning effort "low", a verifier that reasons. This answers "effort none".
  2. GPT Sol.
  3. GPT Astra.
- **Protocol:** five calls on all 3,545 answers, the same prompt and analysis as Luna and Terra.
- **Cost:** about 17,700 calls per verifier, roughly 210M input tokens each through the Codex client.
  Check the usage allowance before starting. Run Terra-low first, and stop after it if the
  allowance is short.
- **What it shows:** three to five more points on the crossover plot at different verifier quality,
  and whether a verifier that reasons still loses the vote.

### 4. A second generator on new problems (27 December to 3 January, only if 2 and 3 are on time)

- **Generator:** a local Qwen model, answering only, on about 600 fresh MATH problems at levels 3
  to 5 (seed 579, excluding every problem used so far), 64 samples each. This is cheap on the
  local GPU because the replies are short.
- **Verifiers:** GPT Luna and GPT Terra, five calls each, plus any open verifier that passed in 2.
- **Analysis:** preregistered, using `experiments/kaxis/PREREGISTRATION.md`, filled in and
  committed before generation.
- **What it shows:** a second generator from another family on problems never seen, which answers
  "one generator".

### 5. Per-sample scoring (optional, only if time remains)

Reviewers asked what happens when every sample gets its own score. Ties among samples still weight
answers by how many of their samples tie, so part of the vote may survive.

- **Run:** two fresh Luna calls per sample (not per distinct answer) on the 100 pools that already
  have two batches, about 12,800 calls.
- **What it shows:** whether the effect is only an artifact of score sharing.

## Not doing before the deadline

- A third, non-GPT model family as verifier. Gemini through the API costs about $100, so it needs
  Muttaqi's decision, and it is not required if an open verifier passes in 2.
- The rewording control (Part 4 of `CONFERENCE_PLAN.md`), SimpleQA, Jev, more partial-sharing
  analysis, and the forecast-chosen selector beyond one appendix paragraph.
- Long solutions that a verifier reads in full. With working shown, Luna is 92% correct, so this
  needs its own problems and plan. It goes to future work.

## Reading and writing (people, in parallel)

- **Related work (a person, by 3 January):** read and position against
  - Chen et al. 2024 (arXiv 2403.02419)
  - Landesberg 2026 (arXiv 2603.12520)
  - Majority of the Bests (arXiv 2511.18630)
  - Wang et al. 2025, judgment distribution (arXiv 2503.03064)
  - GenRM (Zhang et al. 2024)
  - Snell et al. 2024
  - Brown et al. 2024
  - Singhi et al. 2025 (arXiv 2504.01005)
  - Zhao et al. 2025, Sample, Scrutinize and Scale
  - Kwok et al. (arXiv 2607.05391)

  Confirm that each exists and says what we cite it for.
- **Paper rewrite (3 to 12 January):** lead with the question and theory A, then evidence B, then
  selector C.
  - State plainly that Luna is below a random sample.
  - Move the forecast to a short paragraph unless 1c shows that it beats the baselines.
  - Keep the 4-page workshop cut in mind: it should be the first four pages.

## Decisions and what each outcome means

| Outcome | What the paper says |
|---|---|
| An informative verifier (Terra-low, Sol, Astra or open) loses with more calls at natural frequencies | Lead with it. This is the result the reviewers asked for. |
| Every informative verifier gains, and only Luna loses | "The harm is confined to weak verifiers, and the crossover test tells you in advance which kind you have." The theory and the test carry the paper. |
| The crossover test (1b, 3), judged by cross-fitting, predicts the sign in most cells | The two-call test becomes the practical contribution. |
| The crossover test fails | Report it. The paper becomes an evaluation of the size of the tie-break artifact across verifiers, closer to TMLR. |
| The selector (1d) beats both baselines for every verifier | It becomes the method contribution in the abstract. |
| No open verifier passes the gate | Appendix only. Reproducibility rests on the released ratings and code. |

## Schedule

| Dates | Work |
|---|---|
| 14 to 17 Dec | Addenda for 2 and 3 committed. Free reanalyses 1a to 1f. Speed test and pilot for the 9B open verifier. |
| 17 to 28 Dec | Experiment 3 (five calls per new verifier). Experiment 2 main run, if the gate passes, overnight. |
| 27 Dec to 3 Jan | Experiment 4 if on time. Analysis of everything. Related-work reading done. |
| 3 to 12 Jan | Rewrite around A, B and C, with the body at 8 pages. |
| 14 Jan | Abstract. |
| 22 Jan | Paper. Then a 4-page workshop version after the May decisions, and TMLR if needed. |
