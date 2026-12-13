# Experiment 2: two-call forecast

## MATH main (417 mixed pools), GPT Luna's answers

### GPT Luna (417 problems, 5 calls)

Ties over drawn: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 34.7 | 32.5 | 31.9 | 31.6 | 31.5 | 30.6 |
| actual | 35.0 | 33.4 | 32.5 | 31.8 | 31.9 |  |

- P1 refuted: False; mean abs error k=3..K: 0.0039
- Crossover: {"rho": 0.3016, "W_1": 0.0547, "tau_1": 0.6547, "tau_1_V_1": 0.2949, "predicts_more_calls_help_in_the_limit": false}

Ties over distinct: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 24.2 | 23.6 | 24.8 | 25.7 | 26.3 | 27.8 |
| actual | 24.3 | 24.7 | 24.9 | 25.2 | 25.5 |  |

- P1 refuted: False; mean abs error k=3..K: 0.0045

Independence checks: `{"share_of_calls_at_0_or_100": 0.8961, "pass_rate_by_call_index": {"0": {"mean": 0.6368, "ci95": [0.6098, 0.6633]}, "1": {"mean": 0.6499, "ci95": [0.6211, 0.6773]}, "2": {"mean": 0.6234, "ci95": [0.5947, 0.6517]}, "3": {"mean": 0.6235, "ci95": [0.5951, 0.6503]}, "4": {"mean": 0.6458, "ci95": [0.6163, 0.6745]}}, "last_minus_first_call": {"mean": 0.009, "ci95": [-0.0152, 0.0344]}, "beta_binomial_fit_of_K_call_pass_counts": {"correct answers": {"candidates": 417, "prior_alpha_beta": [1.325, 0.6589], "observed_counts": [34, 45, 43, 62, 90, 143], "expected_counts": [29.3745, 41.7702, 53.084, 66.3815, 86.5317, 139.8582], "chi_square": 3.3924, "bootstrap_p": 0.633}, "wrong answers": {"candidates": 3128, "prior_alpha_beta": [1.1793, 0.9095], "observed_counts": [380, 433, 506, 551, 621, 637], "expected_counts": [371.1566, 445.7567, 496.9539, 543.0324, 594.2639, 676.8366], "chi_square": 4.4049, "bootstrap_p": 0.491}}}`

### GPT Terra (417 problems, 5 calls)

Ties over drawn: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 54.2 | 58.5 | 60.0 | 61.1 | 61.9 | 63.7 |
| actual | 54.0 | 58.2 | 60.3 | 61.4 | 62.1 |  |

- P1 refuted: False; mean abs error k=3..K: 0.0028
- Crossover: {"rho": 0.6722, "W_1": 0.2873, "tau_1": 0.5741, "tau_1_V_1": 0.2525, "predicts_more_calls_help_in_the_limit": true}

Ties over distinct: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 46.9 | 52.6 | 55.1 | 56.8 | 57.9 | 60.9 |
| actual | 46.6 | 52.0 | 55.1 | 57.0 | 58.2 |  |

- P1 refuted: False; mean abs error k=3..K: 0.002

Independence checks: `{"share_of_calls_at_0_or_100": 0.8613, "pass_rate_by_call_index": {"0": {"mean": 0.4472, "ci95": [0.4229, 0.4703]}, "1": {"mean": 0.4595, "ci95": [0.4353, 0.4828]}, "2": {"mean": 0.4615, "ci95": [0.4384, 0.4845]}, "3": {"mean": 0.4458, "ci95": [0.422, 0.47]}, "4": {"mean": 0.4571, "ci95": [0.4336, 0.4802]}}, "last_minus_first_call": {"mean": 0.0099, "ci95": [-0.0081, 0.029]}, "beta_binomial_fit_of_K_call_pass_counts": {"correct answers": {"candidates": 417, "prior_alpha_beta": [0.9684, 0.2141], "observed_counts": [15, 22, 23, 46, 52, 259], "expected_counts": [18.2588, 20.979, 25.6961, 34.4501, 56.3018, 261.3143], "chi_square": 5.1356, "bootstrap_p": 0.4145}, "wrong answers": {"candidates": 3128, "prior_alpha_beta": [0.3933, 0.683], "observed_counts": [1222, 414, 359, 373, 388, 372], "expected_counts": [1169.6662, 491.1655, 371.6185, 331.4893, 334.1727, 429.8877], "chi_square": 36.5567, "bootstrap_p": 0.0}}}`
## MATH main, 100 pools with a second batch of five GPT Luna calls

### GPT Luna, 10 calls (100 problems, 10 calls)

Ties over drawn: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| forecast | 26.4 | 23.9 | 22.6 | 21.6 | 20.8 | 20.1 | 19.9 | 19.6 | 19.2 | 19.2 |
| actual | 29.5 | 29.5 | 27.4 | 26.1 | 26.5 | 27.2 | 27.3 | 27.8 | 27.5 | 27.7 |

- P1 refuted: True; mean abs error k=3..K: 0.068
- Crossover: {"rho": 0.1719, "W_1": 0.046, "tau_1": 0.605, "tau_1_V_1": 0.2494, "predicts_more_calls_help_in_the_limit": false}

Ties over distinct: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| forecast | 18.2 | 18.3 | 17.8 | 17.3 | 17.4 | 17.0 | 17.2 | 17.1 | 17.1 | 16.8 |
| actual | 19.8 | 20.7 | 21.0 | 20.2 | 21.4 | 22.5 | 23.0 | 23.8 | 23.3 | 23.1 |

- P1 refuted: True; mean abs error k=3..K: 0.0507

Independence checks: `{"share_of_calls_at_0_or_100": 0.8857, "pass_rate_by_call_index": {"0": {"mean": 0.6166, "ci95": [0.5672, 0.6669]}, "1": {"mean": 0.64, "ci95": [0.583, 0.6958]}, "2": {"mean": 0.6014, "ci95": [0.5448, 0.6564]}, "3": {"mean": 0.6093, "ci95": [0.5575, 0.6611]}, "4": {"mean": 0.6401, "ci95": [0.583, 0.6971]}, "5": {"mean": 0.6156, "ci95": [0.561, 0.6687]}, "6": {"mean": 0.6283, "ci95": [0.5757, 0.6812]}, "7": {"mean": 0.6186, "ci95": [0.5636, 0.6707]}, "8": {"mean": 0.6205, "ci95": [0.5711, 0.6697]}, "9": {"mean": 0.6089, "ci95": [0.5564, 0.6601]}}, "last_minus_first_call": {"mean": -0.0076, "ci95": [-0.0583, 0.0404]}, "beta_binomial_fit_of_K_call_pass_counts": {"correct answers": {"candidates": 100, "prior_alpha_beta": [1.2529, 0.801], "observed_counts": [5, 2, 6, 9, 10, 6, 9, 8, 14, 13, 18], "expected_counts": [4.402, 5.6272, 6.482, 7.2077, 7.8876, 8.5708, 9.3022, 10.1428, 11.2067, 12.7945, 16.3765], "chi_square": 5.5606, "bootstrap_p": 0.8655}, "wrong answers": {"candidates": 910, "prior_alpha_beta": [1.0319, 0.8461], "observed_counts": [69, 54, 89, 61, 59, 76, 106, 105, 100, 101, 90], "expected_counts": [66.3939, 69.5804, 71.9186, 74.108, 76.3772, 78.8871, 81.8241, 85.485, 90.4654, 98.3524, 116.608], "chi_square": 32.7716, "bootstrap_p": 0.0}}, "batch_effect_two_call_mean_correlations": {"within batch 1": 0.4854, "within batch 2": 0.4913, "across batches": [0.4885, 0.4962], "within minus across (mean)": -0.004}}`
## Multiplication, Gemini's answers

### Gemini (66 problems, 5 calls)

Ties over drawn: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 45.6 | 56.2 | 63.1 | 68.7 | 72.5 | 83.0 |
| actual | 46.8 | 56.8 | 64.7 | 71.2 | 77.2 |  |

- P1 refuted: False; mean abs error k=3..K: 0.0291
- Crossover: {"rho": 0.9686, "W_1": 0.0909, "tau_1": 0.8424, "tau_1_V_1": 0.3766, "predicts_more_calls_help_in_the_limit": true}

Ties over distinct: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 28.9 | 39.1 | 47.5 | 54.6 | 60.6 | 77.6 |
| actual | 28.3 | 38.8 | 48.6 | 57.6 | 66.1 |  |

- P1 refuted: True; mean abs error k=3..K: 0.032

Independence checks: `{"share_of_calls_at_0_or_100": 0.9988, "pass_rate_by_call_index": {"0": {"mean": 0.5828, "ci95": [0.5359, 0.6283]}, "1": {"mean": 0.6464, "ci95": [0.5994, 0.6927]}, "2": {"mean": 0.5988, "ci95": [0.5496, 0.6503]}, "3": {"mean": 0.6066, "ci95": [0.5579, 0.6571]}, "4": {"mean": 0.6383, "ci95": [0.5904, 0.6884]}}, "last_minus_first_call": {"mean": 0.0555, "ci95": [-0.0046, 0.1184]}, "beta_binomial_fit_of_K_call_pass_counts": {"correct answers": {"candidates": 66, "prior_alpha_beta": [1.7103, 0.1402], "observed_counts": [0, 0, 3, 2, 9, 52], "expected_counts": [0.5093, 1.0519, 1.8158, 3.148, 6.5024, 52.9726], "chi_square": 3.7293, "bootstrap_p": 0.5555}, "wrong answers": {"candidates": 782, "prior_alpha_beta": [9.1567, 7.1729], "observed_counts": [32, 104, 204, 213, 174, 55], "expected_counts": [23.4493, 96.0885, 191.8705, 233.3652, 173.558, 63.6686], "chi_square": 7.4948, "bootstrap_p": 0.183}}}`

### GPT Luna (66 problems, 5 calls)

Ties over drawn: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 33.3 | 34.4 | 31.1 | 29.3 | 28.8 | 26.9 |
| actual | 32.8 | 31.2 | 29.9 | 29.9 | 30.9 |  |

- P1 refuted: False; mean abs error k=3..K: 0.0131
- Crossover: {"rho": 0.2399, "W_1": 0.0788, "tau_1": 0.497, "tau_1_V_1": 0.2491, "predicts_more_calls_help_in_the_limit": false}

Ties over distinct: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 22.4 | 25.2 | 24.6 | 24.3 | 24.4 | 24.3 |
| actual | 21.3 | 22.9 | 23.5 | 24.0 | 24.0 |  |

- P1 refuted: False; mean abs error k=3..K: 0.0055

Independence checks: `{"share_of_calls_at_0_or_100": 0.9781, "pass_rate_by_call_index": {"0": {"mean": 0.2966, "ci95": [0.2435, 0.3513]}, "1": {"mean": 0.3161, "ci95": [0.2574, 0.3735]}, "2": {"mean": 0.3604, "ci95": [0.2951, 0.4301]}, "3": {"mean": 0.3095, "ci95": [0.2558, 0.3645]}, "4": {"mean": 0.2977, "ci95": [0.2334, 0.3638]}}, "last_minus_first_call": {"mean": 0.0012, "ci95": [-0.058, 0.0623]}, "beta_binomial_fit_of_K_call_pass_counts": {"correct answers": {"candidates": 66, "prior_alpha_beta": [3.1379, 4.8276], "observed_counts": [13, 18, 12, 11, 8, 4], "expected_counts": [9.381, 16.6733, 17.6282, 13.2656, 6.986, 2.0659], "chi_square": 5.6435, "bootstrap_p": 0.348}, "wrong answers": {"candidates": 782, "prior_alpha_beta": [1.1709, 2.7505], "observed_counts": [232, 200, 185, 101, 51, 13], "expected_counts": [237.4293, 205.9177, 155.4745, 103.7772, 57.7046, 21.6966], "chi_square": 10.2404, "bootstrap_p": 0.068}}}`

### Jev (66 problems, 5 calls)

Ties over drawn: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 39.9 | 40.2 | 40.4 | 40.5 | 40.5 | 40.7 |
| actual | 40.1 | 40.7 | 41.0 | 41.2 | 41.3 |  |

- P1 refuted: False; mean abs error k=3..K: 0.0073
- Crossover: {"rho": 0.7564, "W_1": 0.0333, "tau_1": 0.9667, "tau_1_V_1": 0.3672, "predicts_more_calls_help_in_the_limit": true}

Ties over distinct: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 21.3 | 21.9 | 22.0 | 22.0 | 22.1 | 22.2 |
| actual | 21.5 | 22.2 | 22.6 | 23.0 | 23.3 |  |

- P1 refuted: False; mean abs error k=3..K: 0.0094

Independence checks: `{"share_of_calls_at_0_or_100": 0.0222, "pass_rate_by_call_index": {"0": {"mean": 0.8991, "ci95": [0.8536, 0.9402]}, "1": {"mean": 0.8998, "ci95": [0.8538, 0.9405]}, "2": {"mean": 0.9005, "ci95": [0.8505, 0.9451]}, "3": {"mean": 0.8928, "ci95": [0.848, 0.9343]}, "4": {"mean": 0.8972, "ci95": [0.8501, 0.9389]}}, "last_minus_first_call": {"mean": -0.0019, "ci95": [-0.0223, 0.0182]}, "beta_binomial_fit_of_K_call_pass_counts": {"correct answers": {"candidates": 66, "prior_alpha_beta": [8.981, 0.009], "observed_counts": [0, 0, 0, 0, 0, 66], "expected_counts": [0.0001, 0.0011, 0.007, 0.0383, 0.2276, 65.7259], "chi_square": 0.2752, "bootstrap_p": 1.0}, "wrong answers": {"candidates": 782, "prior_alpha_beta": [0.1755, 0.0158], "observed_counts": [41, 14, 10, 8, 15, 694], "expected_counts": [45.8128, 10.0079, 7.8016, 8.4196, 13.1604, 696.7977], "chi_square": 3.0068, "bootstrap_p": 0.6965}}}`
## Multiplication, GPT Luna's answers (128 per problem)

### GPT Luna (27 problems, 5 calls)

Ties over drawn: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 34.3 | 34.0 | 32.4 | 32.4 | 32.9 | 33.1 |
| actual | 34.0 | 32.3 | 31.7 | 31.8 | 35.9 |  |

- P1 refuted: False; mean abs error k=3..K: 0.0143
- Crossover: {"rho": 0.3412, "W_1": 0.0667, "tau_1": 0.5852, "tau_1_V_1": 0.2731, "predicts_more_calls_help_in_the_limit": true}

Ties over distinct: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 17.5 | 18.3 | 21.3 | 23.5 | 25.1 | 28.5 |
| actual | 15.3 | 17.8 | 18.7 | 19.2 | 19.1 |  |

- P1 refuted: True; mean abs error k=3..K: 0.0428

Independence checks: `{"share_of_calls_at_0_or_100": 0.9739, "pass_rate_by_call_index": {"0": {"mean": 0.3608, "ci95": [0.2804, 0.4418]}, "1": {"mean": 0.3639, "ci95": [0.2813, 0.4533]}, "2": {"mean": 0.3651, "ci95": [0.2733, 0.4591]}, "3": {"mean": 0.3374, "ci95": [0.2546, 0.4218]}, "4": {"mean": 0.2886, "ci95": [0.2039, 0.3773]}}, "last_minus_first_call": {"mean": -0.0722, "ci95": [-0.1334, -0.015]}, "beta_binomial_fit_of_K_call_pass_counts": {"correct answers": {"candidates": 27, "prior_alpha_beta": [0.4545, 0.3636], "observed_counts": [5, 1, 7, 5, 6, 3], "expected_counts": [6.0224, 3.1367, 2.7128, 2.8171, 3.5684, 8.7425], "chi_square": 15.5247, "bootstrap_p": 0.0125}, "wrong answers": {"candidates": 832, "prior_alpha_beta": [0.6557, 1.3648], "observed_counts": [294, 155, 145, 105, 86, 47], "expected_counts": [285.2795, 174.3381, 132.2627, 104.3886, 80.685, 55.0462], "chi_square": 5.1681, "bootstrap_p": 0.397}}}`
## Trivia, GPT Luna's answers

### GPT Luna (52 problems, 5 calls)

Ties over drawn: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 26.8 | 26.9 | 26.6 | 26.4 | 25.9 | 25.4 |
| actual | 27.6 | 27.9 | 27.9 | 27.8 | 27.2 |  |

- P1 refuted: False; mean abs error k=3..K: 0.0134
- Crossover: {"rho": 0.2333, "W_1": 0.0192, "tau_1": 0.9077, "tau_1_V_1": 0.2568, "predicts_more_calls_help_in_the_limit": false}

Ties over distinct: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 17.6 | 17.6 | 17.7 | 17.9 | 17.9 | 18.3 |
| actual | 17.8 | 18.3 | 18.5 | 18.4 | 18.3 |  |

- P1 refuted: False; mean abs error k=3..K: 0.0052

Independence checks: `{"share_of_calls_at_0_or_100": 0.1485, "pass_rate_by_call_index": {"0": {"mean": 0.8667, "ci95": [0.8082, 0.9178]}, "1": {"mean": 0.8621, "ci95": [0.8002, 0.9155]}, "2": {"mean": 0.8644, "ci95": [0.8027, 0.9185]}, "3": {"mean": 0.8757, "ci95": [0.8173, 0.9275]}, "4": {"mean": 0.9018, "ci95": [0.8468, 0.9481]}}, "last_minus_first_call": {"mean": 0.0351, "ci95": [-0.0061, 0.0761]}, "beta_binomial_fit_of_K_call_pass_counts": {"correct answers": {"candidates": 52, "prior_alpha_beta": [1.15, 0.15], "observed_counts": [1, 0, 1, 4, 7, 39], "expected_counts": [1.1211, 1.5534, 2.1205, 3.1068, 5.6057, 38.4925], "chi_square": 2.7689, "bootstrap_p": 0.731}, "wrong answers": {"candidates": 616, "prior_alpha_beta": [1.4962, 0.2043], "observed_counts": [18, 12, 22, 26, 91, 447], "expected_counts": [9.8829, 17.5857, 27.3995, 43.4586, 81.1271, 436.5462], "chi_square": 17.9706, "bootstrap_p": 0.0045}}}`
## MATH pilot (60 MATH-500 problems), GPT Luna's answers

### GPT Luna (26 problems, 5 calls)

Ties over drawn: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 44.3 | 52.5 | 52.3 | 52.0 | 51.9 | 52.7 |
| actual | 39.6 | 42.2 | 43.1 | 43.1 | 43.0 |  |

- P1 refuted: True; mean abs error k=3..K: 0.0901
- Crossover: {"rho": 0.5315, "W_1": 0.1077, "tau_1": 0.6615, "tau_1_V_1": 0.2884, "predicts_more_calls_help_in_the_limit": true}

Ties over distinct: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 30.5 | 37.8 | 40.4 | 41.8 | 44.0 | 46.4 |
| actual | 29.7 | 32.3 | 33.7 | 35.0 | 35.9 |  |

- P1 refuted: True; mean abs error k=3..K: 0.0723

Independence checks: `{"share_of_calls_at_0_or_100": 0.9615, "pass_rate_by_call_index": {"0": {"mean": 0.6065, "ci95": [0.4945, 0.7166]}, "1": {"mean": 0.5753, "ci95": [0.461, 0.6878]}, "2": {"mean": 0.6747, "ci95": [0.5619, 0.7786]}, "3": {"mean": 0.5409, "ci95": [0.4299, 0.6475]}, "4": {"mean": 0.6094, "ci95": [0.5106, 0.709]}}, "last_minus_first_call": {"mean": 0.0029, "ci95": [-0.0664, 0.0687]}, "beta_binomial_fit_of_K_call_pass_counts": {"correct answers": {"candidates": 26, "prior_alpha_beta": [1.0364, 0.3818], "observed_counts": [1, 1, 4, 5, 5, 10], "expected_counts": [1.7254, 2.0404, 2.4572, 3.1325, 4.5751, 12.0695], "chi_square": 3.3118, "bootstrap_p": 0.664}, "wrong answers": {"candidates": 156, "prior_alpha_beta": [1.2202, 1.1741], "observed_counts": [20, 24, 30, 22, 30, 30], "expected_counts": [22.1618, 26.1312, 27.7978, 28.2011, 27.3704, 24.3377], "chi_square": 3.4927, "bootstrap_p": 0.631}}}`

### GPT Terra (26 problems, 5 calls)

Ties over drawn: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 58.0 | 63.3 | 64.6 | 65.6 | 66.7 | 67.2 |
| actual | 60.3 | 62.3 | 63.2 | 64.4 | 67.0 |  |

- P1 refuted: False; mean abs error k=3..K: 0.0098
- Crossover: {"rho": 0.6956, "W_1": 0.4154, "tau_1": 0.4923, "tau_1_V_1": 0.1877, "predicts_more_calls_help_in_the_limit": true}

Ties over distinct: forecast vs actual A_k (pass/fail scale)

| k | 1 | 2 | 3 | 4 | 5 | 10 |
|---|---|---|---|---|---|---|
| forecast | 57.2 | 62.4 | 63.6 | 64.6 | 65.1 | 67.1 |
| actual | 57.1 | 60.4 | 61.8 | 63.0 | 64.6 |  |

- P1 refuted: False; mean abs error k=3..K: 0.013

Independence checks: `{"share_of_calls_at_0_or_100": 0.9242, "pass_rate_by_call_index": {"0": {"mean": 0.3979, "ci95": [0.3143, 0.4807]}, "1": {"mean": 0.3786, "ci95": [0.2976, 0.4653]}, "2": {"mean": 0.407, "ci95": [0.3212, 0.4971]}, "3": {"mean": 0.4144, "ci95": [0.3302, 0.5011]}, "4": {"mean": 0.4047, "ci95": [0.3098, 0.504]}}, "last_minus_first_call": {"mean": 0.0068, "ci95": [-0.0302, 0.0432]}, "beta_binomial_fit_of_K_call_pass_counts": {"correct answers": {"candidates": 26, "prior_alpha_beta": [1.6929, 0.3543], "observed_counts": [1, 0, 2, 3, 2, 18], "expected_counts": [0.5567, 1.0823, 1.7377, 2.7257, 4.7225, 15.175], "chi_square": 3.5978, "bootstrap_p": 0.59}, "wrong answers": {"candidates": 156, "prior_alpha_beta": [0.2871, 0.6864], "observed_counts": [82, 13, 13, 13, 15, 20], "expected_counts": [74.2428, 22.7375, 15.8768, 13.5165, 13.1726, 16.4538], "chi_square": 6.5394, "bootstrap_p": 0.2555}}}`
