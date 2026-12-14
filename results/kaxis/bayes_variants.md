# Count-aware Bayes selector: three likelihoods (N = 64, exploratory)

`python -m experiments.kaxis.bayes_variants`. All three share the cross-fitted count prior
(logistic in log count and log share). Accuracy (%) by number of calls k; worst step in k with
its 95% bootstrap interval.

| Judge | Likelihood | k = 1 ... K | Worst step |
|---|---|---|---|
| GPT Luna (417) | beta-binomial pass count | 43.9 43.8 43.8 44.2 44.2 | -0.1 [-0.6, +0.5] |
| | isotonic LR of the k-call mean score | 43.8 43.5 44.2 44.0 43.3 | -0.7 [-1.8, +0.1] |
| | per-call LR, calls independent | 43.8 44.1 44.1 44.1 44.0 | -0.1 [-1.0, +0.7] |
| GPT Terra (417) | beta-binomial pass count | 56.1 58.4 58.9 59.2 59.0 | -0.2 [-1.2, +0.7] |
| | isotonic LR of the k-call mean score | 56.3 58.4 58.7 59.5 59.7 | +0.3 [-1.0, +1.6] |
| | per-call LR, calls independent | 56.3 60.5 61.8 62.5 62.7 | +0.2 [-0.7, +1.2] |
| GPT Luna, 10 calls (100) | beta-binomial pass count | 39.9 39.9 39.7 40.9 40.2 40.2 39.8 39.6 40.1 40.0 | -0.8 [-2.3, +0.7] |
| | isotonic LR of the k-call mean score | 39.8 40.1 38.7 39.6 38.2 37.8 37.8 39.3 37.4 37.5 | -2.0 [-5.1, +0.3] |
| | per-call LR, calls independent | 39.8 39.7 38.6 38.7 38.0 37.0 35.8 35.9 35.4 35.0 | -1.3 [-3.0, +0.3] |

The per-call likelihood is best for Terra but loses 4.8 points over ten Luna calls, whose calls
are correlated within an answer. The beta-binomial likelihood gives each answer its own pass
rate, which absorbs that correlation, and stays flat on all three sets.
