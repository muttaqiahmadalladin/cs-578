# Claude Sonnet and Claude Haiku on the MATH pools

**Not run yet.** No Claude rating or answer has been collected. The `claude` CLI on the laptop
answers every call with "Failed to authenticate: OAuth session expired and could not be
refreshed". The other checks made found no route: no `ANTHROPIC_API_KEY` in the shell
environment, no Anthropic SDK, Gemini models only in the Antigravity CLI, no `claude` on the Mac
Mini's path. Saved secrets files and the keychain were not read. The runner, the commands and
the report are in place (README, section "Claude judges").

Not yet looked at, for either Claude judge or for Haiku as generator: every quantity of Table 1,
tie and outright loss, AUROC, plurality, the 8-to-64 interaction, and all-problems accuracy.

For reference, `python -m experiments.claude_family` on the two existing judges (GPT Luna's
answers, 900 problems, 417 mixed pools, N = 64; percentages, changes in points with paired 95%
bootstrap intervals over problems, 4,000 draws, seed 0). These equal Table 1 of the manuscript.

| Judge | Quantity | One | Five | Change [95% CI] |
|---|---|---:|---:|---|
| GPT Luna | Draw D | 34.20 | 30.72 | -3.49 [-6.32, -0.66] |
| | Value V | 24.52 | 25.61 | +1.10 [-1.31, 3.60] |
| | B = D - V | 9.69 | 5.10 | -4.58 [-5.99, -3.15] |
| | Tie loss | 31.17 | 8.37 | -22.80 [-25.32, -20.31] |
| | Outright loss | 34.63 | 60.91 | +26.28 [22.83, 29.74] |
| | Draw D, all 900 | 37.96 | 36.34 | -1.61 [-2.91, -0.30] |
| GPT Terra | Draw D | 53.09 | 60.42 | +7.33 [4.63, 10.13] |
| | Value V | 46.86 | 57.93 | +11.07 [8.47, 13.86] |
| | B = D - V | 6.23 | 2.49 | -3.74 [-5.12, -2.33] |
| | Tie loss | 23.70 | 4.80 | -18.89 [-21.07, -16.74] |
| | Outright loss | 23.21 | 34.77 | +11.56 [8.49, 14.68] |
| | Draw D, all 900 | 46.71 | 50.11 | +3.40 [2.10, 4.75] |

Within-problem AUROC: Luna 0.520 to 0.529 (+0.009 [-0.0155, 0.0324]); Terra 0.741 to 0.817
(+0.076 [0.060, 0.092]). 8-to-64 interaction of D: Luna -3.75 [-5.75, -1.80], Terra +2.45
[0.41, 4.52]. Plurality vote: 43.88 on mixed pools, 42.44 on all 900.
