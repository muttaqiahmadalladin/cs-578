# Limit check with disjoint calls

D_inf from calls 1-2; W_1, H_1 nu_1 and the measured change from calls 3..K only. `python -m experiments.kaxis.limit_disjoint`.

## GPT Luna (417 problems, calls 3..5 measured)

Sign agrees at 12 of 14 points; 3 of 3 with intervals excluding zero. Problem-level correlation of margin and measured change at N = 64: 0.061.

| Point | N | Problems | Margin | Measured [95% CI] | Agrees |
|---|---|---|---|---|---|
| all problems | 64 | 417 | -4.9 | -2.5 [-5.2, -0.0] | yes |
| level = 3 | 64 | 134 | -5.2 | -5.2 [-9.1, -1.3] | yes |
| level = 4 | 64 | 137 | -5.9 | -1.2 [-5.3, +3.1] | yes |
| level = 5 | 64 | 146 | -3.7 | -1.3 [-5.9, +3.2] | yes |
| subject = Algebra | 64 | 95 | -2.0 | -3.5 [-8.6, +1.9] | yes |
| subject = Counting & Probability | 64 | 45 | -8.5 | +3.5 [-5.1, +13.1] | no |
| subject = Geometry | 64 | 47 | -8.0 | -0.9 [-6.7, +4.5] | yes |
| subject = Intermediate Algebra | 64 | 75 | -3.1 | -3.9 [-9.7, +2.3] | yes |
| subject = Number Theory | 64 | 56 | -6.2 | -8.5 [-15.1, -2.3] | yes |
| subject = Prealgebra | 64 | 60 | -5.6 | -0.5 [-6.9, +5.9] | yes |
| subject = Precalculus | 64 | 39 | -4.3 | -1.2 [-8.7, +6.6] | yes |
| all problems | 8 | 417 | +0.2 | -0.2 [-1.7, +1.2] | no |
| all problems | 16 | 417 | -1.1 | -0.9 [-2.8, +0.8] | yes |
| all problems | 32 | 417 | -3.3 | -1.8 [-4.1, +0.3] | yes |

## GPT Terra (417 problems, calls 3..5 measured)

Sign agrees at 14 of 14 points; 8 of 8 with intervals excluding zero. Problem-level correlation of margin and measured change at N = 64: 0.16.

| Point | N | Problems | Margin | Measured [95% CI] | Agrees |
|---|---|---|---|---|---|
| all problems | 64 | 417 | +13.4 | +4.4 [+2.1, +6.7] | yes |
| level = 3 | 64 | 134 | +11.9 | +5.0 [+1.0, +8.8] | yes |
| level = 4 | 64 | 137 | +14.3 | +5.5 [+1.6, +9.4] | yes |
| level = 5 | 64 | 146 | +14.0 | +2.8 [-1.3, +6.7] | yes |
| subject = Algebra | 64 | 95 | +12.9 | +4.7 [-0.1, +9.7] | yes |
| subject = Counting & Probability | 64 | 45 | +12.6 | +4.8 [-4.1, +13.6] | yes |
| subject = Geometry | 64 | 47 | +8.7 | +7.2 [+2.5, +12.4] | yes |
| subject = Intermediate Algebra | 64 | 75 | +16.9 | +4.2 [-0.4, +9.1] | yes |
| subject = Number Theory | 64 | 56 | +16.4 | +0.9 [-5.2, +7.0] | yes |
| subject = Prealgebra | 64 | 60 | +11.0 | +3.4 [-3.6, +10.4] | yes |
| subject = Precalculus | 64 | 39 | +14.1 | +6.6 [+0.3, +13.6] | yes |
| all problems | 8 | 417 | +8.3 | +3.3 [+2.1, +4.5] | yes |
| all problems | 16 | 417 | +10.4 | +4.0 [+2.4, +5.6] | yes |
| all problems | 32 | 417 | +12.3 | +4.4 [+2.5, +6.4] | yes |

## gpt-6.1-terra_effort-low (417 problems, calls 3..5 measured)

Sign agrees at 14 of 14 points; 13 of 13 with intervals excluding zero. Problem-level correlation of margin and measured change at N = 64: 0.787.

| Point | N | Problems | Margin | Measured [95% CI] | Agrees |
|---|---|---|---|---|---|
| all problems | 64 | 417 | +4.8 | +3.8 [+2.8, +5.0] | yes |
| level = 3 | 64 | 134 | +5.1 | +3.5 [+1.8, +5.3] | yes |
| level = 4 | 64 | 137 | +5.2 | +3.6 [+1.8, +5.9] | yes |
| level = 5 | 64 | 146 | +4.2 | +4.4 [+2.5, +6.6] | yes |
| subject = Algebra | 64 | 95 | +6.1 | +4.2 [+1.9, +7.1] | yes |
| subject = Counting & Probability | 64 | 45 | +6.3 | +3.8 [+0.4, +8.0] | yes |
| subject = Geometry | 64 | 47 | +3.9 | +4.0 [+1.4, +7.1] | yes |
| subject = Intermediate Algebra | 64 | 75 | +5.5 | +4.4 [+1.6, +7.6] | yes |
| subject = Number Theory | 64 | 56 | +5.0 | +4.3 [+1.6, +7.6] | yes |
| subject = Prealgebra | 64 | 60 | +3.2 | +3.4 [+1.3, +5.9] | yes |
| subject = Precalculus | 64 | 39 | +2.1 | +1.7 [+0.0, +3.9] | yes |
| all problems | 8 | 417 | +2.3 | +1.5 [+1.0, +2.1] | yes |
| all problems | 16 | 417 | +3.1 | +2.2 [+1.5, +2.9] | yes |
| all problems | 32 | 417 | +4.0 | +2.9 [+2.1, +3.9] | yes |

## GPT Luna, 10 calls (100 problems, calls 3..10 measured)

Sign agrees at 8 of 11 points; 2 of 2 with intervals excluding zero. Problem-level correlation of margin and measured change at N = 64: -0.065.

| Point | N | Problems | Margin | Measured [95% CI] | Agrees |
|---|---|---|---|---|---|
| all problems | 64 | 100 | -13.3 | -3.6 [-8.6, +1.5] | yes |
| level = 3 | 64 | 35 | -14.9 | -3.1 [-13.8, +7.7] | yes |
| level = 4 | 64 | 27 | -14.7 | -4.4 [-12.5, +4.1] | yes |
| level = 5 | 64 | 38 | -10.7 | -3.6 [-10.2, +3.4] | yes |
| subject = Algebra | 64 | 20 | -9.4 | -8.2 [-17.0, -0.2] | yes |
| subject = Geometry | 64 | 19 | -20.3 | -0.9 [-16.0, +14.5] | yes |
| subject = Intermediate Algebra | 64 | 17 | -5.7 | -10.0 [-16.9, -2.3] | yes |
| subject = Number Theory | 64 | 18 | -20.4 | +0.7 [-12.3, +14.1] | no |
| all problems | 8 | 100 | -6.0 | +1.8 [-2.4, +5.9] | no |
| all problems | 16 | 100 | -8.6 | +1.2 [-3.4, +5.7] | no |
| all problems | 32 | 100 | -11.3 | -0.5 [-5.2, +4.2] | yes |

