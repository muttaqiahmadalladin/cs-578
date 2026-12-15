# Limit check with disjoint calls

Margin D_inf - D_1 from calls 1-2 only; measured change from calls 3..K only. `python -m experiments.kaxis.limit_disjoint`.

## GPT Luna (417 problems, calls 3..5 measured)

Sign agrees at 12 of 14 points; 3 of 3 with intervals excluding zero. Problem-level correlation of margin and measured change at N = 64: 0.159.

| Point | N | Problems | Margin | Measured [95% CI] | Agrees |
|---|---|---|---|---|---|
| all problems | 64 | 417 | -4.4 | -2.5 [-5.2, -0.0] | yes |
| level = 3 | 64 | 134 | -5.8 | -5.2 [-9.1, -1.3] | yes |
| level = 4 | 64 | 137 | -4.7 | -1.2 [-5.3, +3.1] | yes |
| level = 5 | 64 | 146 | -2.8 | -1.3 [-5.9, +3.2] | yes |
| subject = Algebra | 64 | 95 | -4.2 | -3.5 [-8.6, +1.9] | yes |
| subject = Counting & Probability | 64 | 45 | -6.2 | +3.5 [-5.1, +13.1] | no |
| subject = Geometry | 64 | 47 | -7.9 | -0.9 [-6.7, +4.5] | yes |
| subject = Intermediate Algebra | 64 | 75 | -0.5 | -3.9 [-9.7, +2.3] | yes |
| subject = Number Theory | 64 | 56 | -4.5 | -8.5 [-15.1, -2.3] | yes |
| subject = Prealgebra | 64 | 60 | -7.9 | -0.5 [-6.9, +5.9] | yes |
| subject = Precalculus | 64 | 39 | -0.4 | -1.2 [-8.7, +6.6] | yes |
| all problems | 8 | 417 | +0.9 | -0.2 [-1.7, +1.2] | no |
| all problems | 16 | 417 | -0.4 | -0.9 [-2.8, +0.8] | yes |
| all problems | 32 | 417 | -2.6 | -1.8 [-4.1, +0.3] | yes |

## GPT Terra (417 problems, calls 3..5 measured)

Sign agrees at 14 of 14 points; 8 of 8 with intervals excluding zero. Problem-level correlation of margin and measured change at N = 64: 0.301.

| Point | N | Problems | Margin | Measured [95% CI] | Agrees |
|---|---|---|---|---|---|
| all problems | 64 | 417 | +13.1 | +4.4 [+2.1, +6.7] | yes |
| level = 3 | 64 | 134 | +12.4 | +5.0 [+1.0, +8.8] | yes |
| level = 4 | 64 | 137 | +12.6 | +5.5 [+1.6, +9.4] | yes |
| level = 5 | 64 | 146 | +14.3 | +2.8 [-1.3, +6.7] | yes |
| subject = Algebra | 64 | 95 | +13.1 | +4.7 [-0.1, +9.7] | yes |
| subject = Counting & Probability | 64 | 45 | +17.4 | +4.8 [-4.1, +13.6] | yes |
| subject = Geometry | 64 | 47 | +14.3 | +7.2 [+2.5, +12.4] | yes |
| subject = Intermediate Algebra | 64 | 75 | +13.7 | +4.2 [-0.4, +9.1] | yes |
| subject = Number Theory | 64 | 56 | +9.1 | +0.9 [-5.2, +7.0] | yes |
| subject = Prealgebra | 64 | 60 | +10.9 | +3.4 [-3.6, +10.4] | yes |
| subject = Precalculus | 64 | 39 | +14.9 | +6.6 [+0.3, +13.6] | yes |
| all problems | 8 | 417 | +8.3 | +3.3 [+2.1, +4.5] | yes |
| all problems | 16 | 417 | +10.2 | +4.0 [+2.4, +5.6] | yes |
| all problems | 32 | 417 | +11.8 | +4.4 [+2.5, +6.4] | yes |

## gpt-6.1-terra_effort-low (417 problems, calls 3..5 measured)

Sign agrees at 14 of 14 points; 13 of 13 with intervals excluding zero. Problem-level correlation of margin and measured change at N = 64: 0.509.

| Point | N | Problems | Margin | Measured [95% CI] | Agrees |
|---|---|---|---|---|---|
| all problems | 64 | 417 | +6.5 | +3.8 [+2.8, +5.0] | yes |
| level = 3 | 64 | 134 | +5.7 | +3.5 [+1.8, +5.3] | yes |
| level = 4 | 64 | 137 | +7.4 | +3.6 [+1.8, +5.9] | yes |
| level = 5 | 64 | 146 | +6.4 | +4.4 [+2.5, +6.6] | yes |
| subject = Algebra | 64 | 95 | +5.5 | +4.2 [+1.9, +7.1] | yes |
| subject = Counting & Probability | 64 | 45 | +7.6 | +3.8 [+0.4, +8.0] | yes |
| subject = Geometry | 64 | 47 | +7.8 | +4.0 [+1.4, +7.1] | yes |
| subject = Intermediate Algebra | 64 | 75 | +8.8 | +4.4 [+1.6, +7.6] | yes |
| subject = Number Theory | 64 | 56 | +3.7 | +4.3 [+1.6, +7.6] | yes |
| subject = Prealgebra | 64 | 60 | +8.5 | +3.4 [+1.3, +5.9] | yes |
| subject = Precalculus | 64 | 39 | +2.6 | +1.7 [+0.0, +3.9] | yes |
| all problems | 8 | 417 | +2.8 | +1.5 [+1.0, +2.1] | yes |
| all problems | 16 | 417 | +3.9 | +2.2 [+1.5, +2.9] | yes |
| all problems | 32 | 417 | +5.1 | +2.9 [+2.1, +3.9] | yes |

## gpt-6.2-sol_effort-low (417 problems, calls 3..5 measured)

Sign agrees at 14 of 14 points; 13 of 13 with intervals excluding zero. Problem-level correlation of margin and measured change at N = 64: 0.461.

| Point | N | Problems | Margin | Measured [95% CI] | Agrees |
|---|---|---|---|---|---|
| all problems | 64 | 417 | +3.5 | +2.8 [+1.9, +3.8] | yes |
| level = 3 | 64 | 134 | +2.2 | +0.9 [+0.2, +1.7] | yes |
| level = 4 | 64 | 137 | +3.6 | +3.4 [+1.9, +5.1] | yes |
| level = 5 | 64 | 146 | +4.5 | +4.1 [+2.1, +6.3] | yes |
| subject = Algebra | 64 | 95 | +2.9 | +2.9 [+1.1, +5.0] | yes |
| subject = Counting & Probability | 64 | 45 | +5.3 | +2.4 [+0.3, +5.1] | yes |
| subject = Geometry | 64 | 47 | +7.1 | +6.4 [+1.9, +12.0] | yes |
| subject = Intermediate Algebra | 64 | 75 | +2.5 | +2.3 [+0.5, +4.5] | yes |
| subject = Number Theory | 64 | 56 | +3.4 | +3.7 [+1.5, +6.4] | yes |
| subject = Prealgebra | 64 | 60 | +2.7 | +1.5 [+0.3, +3.0] | yes |
| subject = Precalculus | 64 | 39 | +1.3 | +0.4 [+0.0, +1.3] | yes |
| all problems | 8 | 417 | +1.4 | +1.0 [+0.6, +1.4] | yes |
| all problems | 16 | 417 | +1.9 | +1.4 [+0.9, +1.9] | yes |
| all problems | 32 | 417 | +2.7 | +2.0 [+1.4, +2.6] | yes |

## GPT Luna, 10 calls (100 problems, calls 3..10 measured)

Sign agrees at 8 of 11 points; 2 of 2 with intervals excluding zero. Problem-level correlation of margin and measured change at N = 64: -0.059.

| Point | N | Problems | Margin | Measured [95% CI] | Agrees |
|---|---|---|---|---|---|
| all problems | 64 | 100 | -9.3 | -3.6 [-8.6, +1.5] | yes |
| level = 3 | 64 | 35 | -11.2 | -3.1 [-13.8, +7.7] | yes |
| level = 4 | 64 | 27 | -7.6 | -4.4 [-12.5, +4.1] | yes |
| level = 5 | 64 | 38 | -8.7 | -3.6 [-10.2, +3.4] | yes |
| subject = Algebra | 64 | 20 | -9.0 | -8.2 [-17.0, -0.2] | yes |
| subject = Geometry | 64 | 19 | -14.5 | -0.9 [-16.0, +14.5] | yes |
| subject = Intermediate Algebra | 64 | 17 | -0.7 | -10.0 [-16.9, -2.3] | yes |
| subject = Number Theory | 64 | 18 | -14.1 | +0.7 [-12.3, +14.1] | no |
| all problems | 8 | 100 | -3.7 | +1.8 [-2.4, +5.9] | no |
| all problems | 16 | 100 | -5.4 | +1.2 [-3.4, +5.7] | no |
| all problems | 32 | 100 | -7.5 | -0.5 [-5.2, +4.2] | yes |

