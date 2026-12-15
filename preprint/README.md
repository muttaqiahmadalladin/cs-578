# When More Verification Hurts Best-of-N Selection with Repeated Answers

Muttaqi Ahmad Alladin, Sai Dhanush Bharata, Nalin Rajput

[Read the preprint](preprint.pdf) · [Download the arXiv source archive](arxiv-source.zip) · [Earlier Zenodo version](https://doi.org/10.5281/zenodo.24727509)

This revision asks whether asking the verifier more often always helps Best-of-N selection. It does not: a tie at the top acts as a vote among repeated answers, and extra calls remove it. The paper includes the fixed-pool theorem, a break-even result for independent binary ratings, a limit result for many answers, the MATH experiment with four GPT verifier settings, one figure with every verifier tested, and a short recipe. The measured loss is for a verifier close to guessing. Better ranking with worse selection is proved in a model and not shown on natural data. The original workshop manuscript remains in [paper](../paper).

## Comparing verifiers

On 85 multiplication problems with identical Gemini-generated answers, the change from one to five ratings is +22.74 points for Gemini, −3.51 for Luna and +0.11 for Jev. The paired difference between the Gemini and Luna gains is +26.25 points [18.33, 34.36]. Appendix D shows the matched experiment and reports the sensitivity check on all 96 pools, since eleven harder pools have complete Luna and Jev ratings only. Figure 2 of the paper instead uses the 66 mixed pools, where the changes are +29.29, −4.52 and +0.15.

[Cross-judge estimates](../results/cross_judges.json) include all five budgets on the 85 shared pools, first-maximum comparisons in numeric sample order, the 200-question Gemini MATH-500 probe and six one-rating Jev comparisons. [Qwen checks](../results/qwen_cache.json) use fixed heuristic scores on 15,360 archived samples. Neither fixed scoring nor the one-rating checks measure changes in verification effort. [Two-answer replay](../results/pair_replay.json) compares observed relative counts to an imposed 9-to-1 ratio on identical pairs. All three analyses reuse saved outputs and are exploratory.

## Rebuild

From the repository root, use Python 3.10+ and a standard TeX Live installation with pdfLaTeX, BibTeX, Times, microtype, natbib, caption, eso-pic and forloop. The conference style and all six vector figures are included.

```sh
python3 preprint/build.py --blind
```

This builds the named preprint, packages only the required TeX, bibliography, styles and figures, and recompiles the extracted archive with its included bibliography. The optional flag builds a local anonymous preview for checking the conference layout. The review-mode footer is standard template text. No conference submission is implied.

## Recompute

The following commands use saved data and require no model calls. Install NumPy for the empirical checks and ReportLab for the figures in your Python environment.

```sh
python3 -m experiments.check_tie_theory
python3 -m experiments.check_binary_ratings
python3 -m experiments.half_panels > results/half_panels.json
python3 -m experiments.tie_audit > results/tie_audit.txt
python3 -m experiments.tied_budget
python3 -m experiments.verification_controls
python3 -m experiments.story
python3 -m experiments.cross_judges
python3 -m experiments.pair_replay
python3 -m experiments.qwen_cache > results/qwen_cache.json
python3 preprint/figures.py
python3 preprint/build.py
```

The [grouping check](../results/grouping_check.json) is included, so the analysis above needs no symbolic grader. To reproduce that check separately, use a Python environment with math-verify 0.9.0 and run `python3 -m experiments.grouping_check` before the verification controls. The check holds the original wrong-answer decisions fixed and tests the remaining comparisons needed for agreement. [Verification controls](../results/verification_controls.json) report the transition contributions, paired policy contrasts and worst-case bounds on the fixed sample. Costs are matched in expectation conditional on the first pass.

The [audit](../results/tie_audit.txt) contains exact subset and permutation checks, paired contrasts, sensitivity estimates and auxiliary tasks. [Budget results](../results/tied_budget.json) contain the frequency groups, competing policies and calibration split. [Ranking and error rates](../results/story.json) use the mean of per-pass top-tie indicators for the one-call probability. The [MATH plan](../data/math/ANALYSIS_PLAN.md) predates the main verifier ratings. The later diagnostics are exploratory.

## Proposed arXiv metadata

- **Primary category** cs.LG
- **License selection** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for the manuscript. Third-party styles and data retain their own terms.
- **Comments** 23 pages, 6 figures, 12 tables. Extends the earlier version at doi:10.5281/zenodo.24727509.
- **Compiler** pdfLaTeX with main.tex as the entry point
- **Title, authors and abstract** [Plain text for the submission form](metadata.txt)
