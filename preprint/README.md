# When More Verification Hurts Best-of-N Selection with Repeated Answers

Muttaqi Ahmad Alladin, Sai Dhanush Bharata, Nalin Rajput

[Read the preprint](preprint.pdf) · [Download the arXiv source archive](arxiv-source.zip) · [Earlier Zenodo version](https://doi.org/10.5281/zenodo.24727509)

This revision starts with the effect of answer multiplicity on tied verifier scores. It includes the fixed-pool theorem, an informative two-answer example, the MATH experiments, arithmetic and factual checks, and comparisons of verifier cost. The original workshop manuscript remains in [paper](../paper).

## Rebuild

From the repository root, use Python 3.10+ and a standard TeX Live installation with pdfLaTeX, BibTeX, Times, microtype, natbib, caption, eso-pic and forloop. The conference style and both vector figures are included.

```sh
python3 preprint/build.py --blind
```

This builds the named preprint, packages only the required TeX, bibliography, styles and figures, and recompiles the extracted archive with its included bibliography. The optional flag builds a local anonymous preview for checking the conference layout. The review-mode footer is standard template text. No conference submission is implied.

## Recompute

The following commands use saved data and require no model calls. Install NumPy for the empirical checks and ReportLab for the figures in your Python environment.

```sh
python3 -m experiments.check_tie_theory
python3 -m experiments.tie_audit > results/tie_audit.txt
python3 -m experiments.tied_budget
python3 -m experiments.verification_controls
python3 -m experiments.story
python3 preprint/figures.py
python3 preprint/build.py
```

The [grouping check](../results/grouping_check.json) is included, so the analysis above needs no symbolic grader. To reproduce that check separately, use a Python environment with math-verify 0.9.0 and run `python3 -m experiments.grouping_check` before the verification controls. The check holds the original wrong-answer decisions fixed and tests the remaining comparisons needed for agreement. [Verification controls](../results/verification_controls.json) report the transition contributions, paired policy contrasts and worst-case bounds on the fixed sample. Costs are matched in expectation conditional on the first pass.

The [audit](../results/tie_audit.txt) contains exact subset and permutation checks, paired contrasts, sensitivity estimates and auxiliary tasks. [Budget results](../results/tied_budget.json) contain the frequency groups, competing policies and calibration split. [Ranking and error rates](../results/story.json) use the mean of per-pass top-tie indicators for the one-call probability. The [MATH plan](../data/math/ANALYSIS_PLAN.md) predates the main verifier ratings. The later diagnostics are exploratory.

## Proposed arXiv metadata

- **Primary category** cs.LG
- **License selection** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for the manuscript. Third-party styles and data retain their own terms.
- **Comments** 12 pages, 4 figures, 3 tables. Extends the earlier version at doi:10.5281/zenodo.24727509.
- **Compiler** pdfLaTeX with main.tex as the entry point
- **Title, authors and abstract** [Plain text for the submission form](metadata.txt)
