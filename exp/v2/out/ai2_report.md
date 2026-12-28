# AI-agent games, referee 2 (sets R, O, M): analysis

log `/home/stelios/repos/mti/exp/v2/data/ai_games2.jsonl` (1128 requests); include_test=False; 100 (player, game) pairs; sets present: ['M', 'O', 'R'].

## Set M  (n=30 finished games, 3 players, s0 = 1/7776)

|   guess k |   AI s_k | 95% CI         |   AI Γ (bits) |   Bayes s_k |   cons-rand s_k |   card. ceiling |
|----------:|---------:|:---------------|--------------:|------------:|----------------:|----------------:|
|         1 |   0      | [0.000, 0.000] |     -inf      |      0      |          0      |          0.0001 |
|         2 |   0.0333 | [0.000, 0.100] |        8.0179 |      0      |          0.025  |          0.0306 |
|         3 |   0.5667 | [0.400, 0.733] |       12.1054 |      0.5333 |          0.3717 |          1      |
|         4 |   0.9667 | [0.900, 1.000] |       12.8759 |      1      |          0.9    |          1      |
|         5 |   1      | [1.000, 1.000] |       12.9248 |      1      |          0.9967 |          1      |
|         6 |   1      | [1.000, 1.000] |       12.9248 |      1      |          1      |          1      |
|         7 |   1      | [1.000, 1.000] |       12.9248 |      1      |          1      |          1      |
|         8 |   1      | [1.000, 1.000] |       12.9248 |      1      |          1      |          1      |
|         9 |   1      | [1.000, 1.000] |       12.9248 |      1      |          1      |          1      |
|        10 |   1      | [1.000, 1.000] |       12.9248 |      1      |          1      |          1      |

Exact guess-2 ceiling: 238/7776 = 0.0306.
Mean guesses (fail = K+1): AI 3.433 [3.2, 3.667], Bayes 3.467, cons-rand 3.707; AI−Bayes -0.033 [-0.3, 0.233]; solved 1.000.
Conversion: consistent-with-history after guess 1 = 0.9452054794520548; in C_t = 0.9452054794520548; sure wins {'n_positions_C1': 24, 'n_converted': 24}.
Acquisition: eff (|C|>1) = 0.9578232726205961; realised bits/guess 3.764508496195858 vs Bayes 3.806.
I_t AI vs Bayes: t=1: 7.32 vs 7.32; t=2: 11.81 vs 12.02; t=3: 12.89 vs 12.92
First-guess hits: 0/30 (s0 = 1.29e-04).
Openers: 1 distinct, entropy -0.00 bits, top 'ABCDE' 1.00.

## Set O  (n=40 finished games, 4 players, s0 = 1/2315)

|   guess k |   AI s_k | 95% CI         |   AI Γ (bits) |   Bayes s_k |   cons-rand s_k |   card. ceiling |
|----------:|---------:|:---------------|--------------:|------------:|----------------:|----------------:|
|         1 |    0     | [0.000, 0.000] |     -inf      |       0     |          0.0012 |          0.0004 |
|         2 |    0.05  | [0.000, 0.125] |        6.8549 |       0.05  |          0.0338 |          0.105  |
|         3 |    0.45  | [0.300, 0.600] |       10.0248 |       0.475 |          0.2738 |          1      |
|         4 |    0.825 | [0.700, 0.925] |       10.8993 |       0.975 |          0.6638 |          1      |
|         5 |    1     | [1.000, 1.000] |       11.1768 |       1     |          0.9062 |          1      |
|         6 |    1     | [1.000, 1.000] |       11.1768 |       1     |          0.98   |          1      |

Exact guess-2 ceiling: 150/2315 = 0.0648.
Mean guesses (fail = K+1): AI 3.675 [3.425, 3.925], Bayes 3.500, cons-rand 4.150; AI−Bayes +0.175 [-0.075, 0.425]; solved 1.000.
Conversion: consistent-with-history after guess 1 = 0.794392523364486; in C_t = 0.7476635514018691; sure wins {'n_positions_C1': 28, 'n_converted': 27}.
Acquisition: eff (|C|>1) = 0.9226816744002719; realised bits/guess 3.0413051641217956 vs Bayes 3.316.
I_t AI vs Bayes: t=1: 5.53 vs 5.92; t=2: 9.52 vs 9.83; t=3: 10.88 vs 11.15
First-guess hits: 0/40 (s0 = 4.32e-04).
Openers: 2 distinct, entropy 1.00 bits, top 'salet' 0.50.

## Set R  (n=30 finished games, 3 players, s0 = 1/12972)

|   guess k |   AI s_k | 95% CI         |   AI Γ (bits) |   Bayes s_k |   cons-rand s_k |   card. ceiling |
|----------:|---------:|:---------------|--------------:|------------:|----------------:|----------------:|
|         1 |   0      | [0.000, 0.000] |     -inf      |      0      |          0      |          0.0001 |
|         2 |   0.0333 | [0.000, 0.100] |        8.7562 |      0      |          0.0133 |          0.0187 |
|         3 |   0.2667 | [0.133, 0.433] |       11.7562 |      0.1    |          0.1217 |          1      |
|         4 |   0.8    | [0.667, 0.933] |       13.3412 |      0.7333 |          0.41   |          1      |
|         5 |   0.9667 | [0.900, 1.000] |       13.6142 |      0.9667 |          0.7167 |          1      |
|         6 |   1      | [1.000, 1.000] |       13.6631 |      1      |          0.9067 |          1      |

Exact guess-2 ceiling: 212/12972 = 0.0163.
Mean guesses (fail = K+1): AI 3.933 [3.633, 4.233], Bayes 4.200, cons-rand 4.887; AI−Bayes -0.267 [-0.5, -0.033]; solved 1.000.
Conversion: consistent-with-history after guess 1 = 0.8181818181818182; in C_t = 0.8181818181818182; sure wins {'n_positions_C1': 11, 'n_converted': 11}.
Acquisition: eff (|C|>1) = 0.8293983443791155; realised bits/guess 3.473672875031138 vs Bayes 3.332.
I_t AI vs Bayes: t=1: 5.59 vs 6.34; t=2: 9.98 vs 10.65; t=3: 12.55 vs 13.14
First-guess hits: 0/30 (s0 = 7.71e-05).
Openers: 2 distinct, entropy 0.92 bits, top 'slate' 0.67.

## Comparisons

```
{
 "O_minus_old40_excess_guesses_over_bayes": {
  "diff": 0.3,
  "ci": [
   -0.02500000000000001,
   0.65
  ]
 },
 "R_minus_old40_excess_guesses_over_bayes": {
  "diff": -0.14166666666666666,
  "ci": [
   -0.45833333333333337,
   0.175
  ]
 },
 "O_vs_old40_same_words": {
  "n_words": 40,
  "mean_guesses_O": 3.675,
  "mean_guesses_old": 3.375,
  "diff": 0.3,
  "diff_ci": [
   0.1,
   0.5
  ],
  "s_k": {
   "1": {
    "O": 0.0,
    "old": 0.0,
    "diff": 0.0,
    "ci": [
     0.0,
     0.0
    ]
   },
   "2": {
    "O": 0.05,
    "old": 0.05,
    "diff": 0.0,
    "ci": [
     0.0,
     0.0
    ]
   },
   "3": {
    "O": 0.45,
    "old": 0.6,
    "diff": -0.15,
    "ci": [
     -0.3,
     0.0
    ]
   },
   "4": {
    "O": 0.825,
    "old": 0.975,
    "diff": -0.15,
    "ci": [
     -0.275,
     -0.05
    ]
   },
   "5": {
    "O": 1.0,
    "old": 1.0,
    "diff": 0.0,
    "ci": [
     0.0,
     0.0
    ]
   },
   "6": {
    "O": 1.0,
    "old": 1.0,
    "diff": 0.0,
    "ci": [
     0.0,
     0.0
    ]
   }
  },
  "opener_O": {
   "n": 40,
   "distinct": 2,
   "entropy_bits": 1.0,
   "top": "salet",
   "top_share": 0.5,
   "counts": {
    "salet": 20,
    "crane": 20
   }
  },
  "opener_old": {
   "n": 40,
   "distinct": 1,
   "entropy_bits": -0.0,
   "top": "crane",
   "top_share": 1.0,
   "counts": {
    "crane": 40
   }
  },
  "crane_share_O": 0.5,
  "crane_share_old": 1.0
 }
}
```

Old 40 games (referee 1): mean guesses 3.375, AI−Bayes -0.125, openers {'crane': 40}.
