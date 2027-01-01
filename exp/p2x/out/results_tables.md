### P2a logic tier a (K = 9; s0 = 0.001397; reference info-greedy + MAP: set 0.25, prior 0.32; ceiling 0.715)

| model | cond | s (k/20) [95% CI] | Gamma bits [CI] | eps set / prior | s/ceiling | exp/task | I bits | Bayes s_post (acq.) | design s_post (conv.) | USD/task | out tok/task | wall s/task | sessions ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | A | 0.05 (1/20) [0.01, 0.24] | 5.16 [2.67, 7.40] | 0.20 / 0.27 | 0.07 | 9.00 | 7.16 | 0.17 | 0.04 | 0.030 | 2128 | 22 | 4/4 |
| claude-haiku-5-5 | A | 0.15 (3/20) [0.05, 0.36] | 6.75 [5.23, 8.01] | 0.10 / 0.17 | 0.21 | 9.00 | 6.90 | 0.17 | 0.15 | 0.025 | 4277 | 27 | 4/4 |
| claude-sonnet-5-6 | A | 0.05 (1/20) [0.01, 0.24] | 5.16 [2.67, 7.40] | 0.20 / 0.27 | 0.07 | 9.00 | 8.14 | 0.23 | 0.14 | 0.041 | 2321 | 20 | 4/4 |
| claude-opus-5-6 | A | 0.35 (7/20) [0.18, 0.57] | 7.97 [7.02, 8.67] | -0.10 / -0.03 | 0.49 | 9.00 | 8.23 | 0.28 | 0.27 | 0.130 | 3775 | 43 | 4/4 |
| claude-opus-5-5 | A | 0.15 (3/20) [0.05, 0.36] | 6.75 [5.23, 8.01] | 0.10 / 0.17 | 0.21 | 9.00 | 7.75 | 0.18 | 0.13 | 0.107 | 3064 | 37 | 4/4 |
| claude-haiku-4-5 | B | 0.05 (1/20) [0.01, 0.24] | 5.16 [2.67, 7.40] | 0.20 / 0.27 | 0.07 | 8.55 | 5.94 | 0.13 | 0.10 | 0.030 | 3226 | 39 | 2/2 |
| claude-haiku-5-5 | B | 0.40 (8/20) [0.22, 0.61] | 8.16 [7.29, 8.78] | -0.15 / -0.08 | 0.56 | 9.00 | 8.80 | 0.35 | 0.35 | 0.048 | 3961 | 171 | 2/2 |
| claude-sonnet-5-6 | B | 0.35 (7/20) [0.18, 0.57] | 7.97 [7.02, 8.67] | -0.10 / -0.03 | 0.49 | 9.00 | 8.72 | 0.33 | 0.33 | 0.042 | 1432 | 297 | 2/2 |
| claude-opus-5-6 | B | 0.35 (7/20) [0.18, 0.57] | 7.97 [7.02, 8.67] | -0.10 / -0.03 | 0.49 | 9.00 | 8.72 | 0.34 | 0.34 | 0.073 | 1419 | 186 | 2/2 |
| claude-opus-5-5 | B | 0.40 (8/20) [0.22, 0.61] | 8.16 [7.29, 8.78] | -0.15 / -0.08 | 0.56 | 9.00 | 9.02 | 0.37 | 0.37 | 0.099 | 1563 | 295 | 2/2 |

Holm-adjusted pairwise model contrasts with p_holm < 0.05: none
A vs B (exact McNemar, Holm over models): claude-haiku-4-5 0.05/0.05 (p_holm 1); claude-haiku-5-5 0.15/0.40 (p_holm 0.5); claude-sonnet-5-6 0.05/0.35 (p_holm 0.35); claude-opus-5-6 0.35/0.35 (p_holm 1); claude-opus-5-5 0.15/0.40 (p_holm 0.5)

### P2a logic tier b (K = 10; s0 = 0.001397; reference info-greedy + MAP: set 0.45, prior 0.49; ceiling 1.000)

| model | cond | s (k/20) [95% CI] | Gamma bits [CI] | eps set / prior | s/ceiling | exp/task | I bits | Bayes s_post (acq.) | design s_post (conv.) | USD/task | out tok/task | wall s/task | sessions ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | A | 0.05 (1/20) [0.01, 0.24] | 5.16 [2.67, 7.40] | 0.40 / 0.44 | 0.05 | 9.75 | 7.45 | 0.20 | 0.06 | 0.035 | 2413 | 25 | 4/4 |
| claude-haiku-5-5 | A | 0.15 (3/20) [0.05, 0.36] | 6.75 [5.23, 8.01] | 0.30 / 0.34 | 0.15 | 10.00 | 7.86 | 0.20 | 0.15 | 0.022 | 4707 | 24 | 4/4 |
| claude-sonnet-5-6 | A | 0.15 (3/20) [0.05, 0.36] | 6.75 [5.23, 8.01] | 0.30 / 0.34 | 0.15 | 10.00 | 8.61 | 0.27 | 0.17 | 0.043 | 2507 | 21 | 4/4 |
| claude-opus-5-6 | A | 0.30 (6/20) [0.15, 0.52] | 7.75 [6.70, 8.54] | 0.15 / 0.19 | 0.30 | 10.00 | 9.04 | 0.35 | 0.34 | 0.127 | 3653 | 41 | 4/4 |
| claude-opus-5-5 | A | 0.45 (9/20) [0.26, 0.66] | 8.33 [7.53, 8.88] | 0.00 / 0.04 | 0.45 | 10.00 | 9.08 | 0.41 | 0.40 | 0.114 | 3185 | 38 | 4/4 |
| claude-haiku-4-5 | B | 0.15 (3/20) [0.05, 0.36] | 6.75 [5.23, 8.01] | 0.30 / 0.34 | 0.15 | 9.60 | 7.45 | 0.24 | 0.17 | 0.028 | 2866 | 38 | 2/2 |
| claude-haiku-5-5 | B | 0.65 (13/20) [0.43, 0.82] | 8.86 [8.28, 9.20] | -0.20 / -0.16 | 0.65 | 10.00 | 10.13 | 0.54 | 0.54 | 0.045 | 3322 | 111 | 2/2 |
| claude-sonnet-5-6 | B | 0.75 (15/20) [0.53, 0.89] | 9.07 [8.57, 9.31] | -0.30 / -0.26 | 0.75 | 10.00 | 9.73 | 0.49 | 0.49 | 0.048 | 1288 | 285 | 2/2 |
| claude-opus-5-6 | B | 0.60 (12/20) [0.39, 0.78] | 8.75 [8.11, 9.13] | -0.15 / -0.11 | 0.60 | 10.00 | 9.96 | 0.54 | 0.54 | 0.100 | 1356 | 285 | 2/2 |
| claude-opus-5-5 | B | 0.50 (10/20) [0.30, 0.70] | 8.48 [7.74, 8.97] | -0.05 / -0.01 | 0.50 | 10.00 | 9.78 | 0.49 | 0.49 | 0.070 | 2077 | 62 | 2/2 |

Holm-adjusted pairwise model contrasts with p_holm < 0.05: B: claude-haiku-4-5 0.15 vs claude-sonnet-5-6 0.75 (p_holm 0.0183)
A vs B (exact McNemar, Holm over models): claude-haiku-4-5 0.05/0.15 (p_holm 1); claude-haiku-5-5 0.15/0.65 (p_holm 0.0078); claude-sonnet-5-6 0.15/0.75 (p_holm 0.0024); claude-opus-5-6 0.30/0.60 (p_holm 0.21); claude-opus-5-5 0.45/0.50 (p_holm 1)

### P2a noisy tier a (K = 24; s0 = 0.001397; reference noisy info-greedy + MAP: set 0.81, prior 0.66; ceiling 1.000)

| model | cond | s (k/20) [95% CI] | Gamma bits [CI] | eps set / prior | s/ceiling | exp/task | I bits | Bayes s_post (acq.) | design s_post (conv.) | USD/task | out tok/task | wall s/task | sessions ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | A | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 6.85] | 0.81 / 0.66 | 0.00 | 15.90 | - | 0.23 | 0.04 | 0.075 | 5763 | 54 | 4/4 |
| claude-haiku-5-5 | A | 0.20 (4/20) [0.08, 0.42] | 7.16 [5.85, 8.22] | 0.61 / 0.46 | 0.20 | 22.90 | - | 0.52 | 0.16 | 0.066 | 15191 | 67 | 4/4 |
| claude-sonnet-5-6 | A | 0.40 (8/20) [0.22, 0.61] | 8.16 [7.29, 8.78] | 0.41 / 0.26 | 0.40 | 23.75 | - | 0.61 | 0.30 | 0.080 | 4684 | 35 | 4/4 |
| claude-opus-5-6 | A | 0.35 (7/20) [0.18, 0.57] | 7.97 [7.02, 8.67] | 0.46 / 0.31 | 0.35 | 23.60 | - | 0.56 | 0.37 | 0.206 | 5967 | 54 | 4/4 |
| claude-opus-5-5 | A | 0.25 (5/20) [0.11, 0.47] | 7.48 [6.32, 8.39] | 0.56 / 0.41 | 0.25 | 23.80 | - | 0.47 | 0.23 | 0.317 | 9625 | 107 | 4/4 |
| claude-haiku-4-5 | B | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 6.85] | 0.81 / 0.66 | 0.00 | 21.00 | - | 0.41 | 0.00 | 0.022 | 2200 | 39 | 2/2 |
| claude-haiku-5-5 | B | 0.35 (7/20) [0.18, 0.57] | 7.97 [7.02, 8.67] | 0.46 / 0.31 | 0.35 | 23.40 | - | 0.73 | 0.45 | 0.090 | 8276 | 209 | 2/2 |
| claude-sonnet-5-6 | B | 0.90 (18/20) [0.70, 0.97] | 9.33 [8.97, 9.44] | -0.09 / -0.24 | 0.90 | 24.00 | - | 0.84 | 0.84 | 0.021 | 712 | 118 | 2/2 |
| claude-opus-5-6 | B | 0.85 (17/20) [0.64, 0.95] | 9.25 [8.84, 9.41] | -0.04 / -0.19 | 0.85 | 24.00 | - | 0.73 | 0.73 | 0.034 | 1050 | 57 | 2/2 |
| claude-opus-5-5 | B | 0.75 (15/20) [0.53, 0.89] | 9.07 [8.57, 9.31] | 0.06 / -0.09 | 0.75 | 24.00 | - | 0.72 | 0.67 | 0.099 | 2213 | 220 | 2/2 |

Holm-adjusted pairwise model contrasts with p_holm < 0.05: B: claude-haiku-4-5 0.00 vs claude-sonnet-5-6 0.90 (p_holm 7.63e-05); B: claude-haiku-4-5 0.00 vs claude-opus-5-6 0.85 (p_holm 0.000137); B: claude-haiku-4-5 0.00 vs claude-opus-5-5 0.75 (p_holm 0.000488); B: claude-haiku-5-5 0.35 vs claude-sonnet-5-6 0.90 (p_holm 0.0205); B: claude-haiku-5-5 0.35 vs claude-opus-5-6 0.85 (p_holm 0.0137)
A vs B (exact McNemar, Holm over models): claude-haiku-4-5 0.00/0.00 (p_holm 1); claude-haiku-5-5 0.20/0.35 (p_holm 1); claude-sonnet-5-6 0.40/0.90 (p_holm 0.0098); claude-opus-5-6 0.35/0.85 (p_holm 0.025); claude-opus-5-5 0.25/0.75 (p_holm 0.039)

### P2a noisy tier b (K = 16; s0 = 0.001397; reference noisy info-greedy + MAP: set 0.51, prior 0.42; ceiling 1.000)

| model | cond | s (k/20) [95% CI] | Gamma bits [CI] | eps set / prior | s/ceiling | exp/task | I bits | Bayes s_post (acq.) | design s_post (conv.) | USD/task | out tok/task | wall s/task | sessions ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | A | 0.05 (1/20) [0.01, 0.24] | 5.16 [2.67, 7.40] | 0.46 / 0.37 | 0.05 | 14.60 | - | 0.23 | 0.06 | 0.057 | 3861 | 38 | 4/4 |
| claude-haiku-5-5 | A | 0.20 (4/20) [0.08, 0.42] | 7.16 [5.85, 8.22] | 0.31 / 0.22 | 0.20 | 15.80 | - | 0.28 | 0.20 | 0.035 | 7981 | 37 | 4/4 |
| claude-sonnet-5-6 | A | 0.30 (6/20) [0.15, 0.52] | 7.75 [6.70, 8.54] | 0.21 / 0.12 | 0.30 | 16.00 | - | 0.28 | 0.20 | 0.064 | 3824 | 29 | 4/4 |
| claude-opus-5-6 | A | 0.60 (12/20) [0.39, 0.78] | 8.75 [8.11, 9.13] | -0.09 / -0.18 | 0.60 | 16.00 | - | 0.45 | 0.39 | 0.149 | 4203 | 44 | 4/4 |
| claude-opus-5-5 | A | 0.40 (8/20) [0.22, 0.61] | 8.16 [7.29, 8.78] | 0.11 / 0.02 | 0.40 | 15.95 | - | 0.39 | 0.35 | 0.138 | 4005 | 47 | 4/4 |
| claude-haiku-4-5 | B | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 6.85] | 0.51 / 0.42 | 0.00 | 15.45 | - | 0.18 | 0.01 | 0.048 | 4991 | 68 | 2/2 |
| claude-haiku-5-5 | B | 0.60 (12/20) [0.39, 0.78] | 8.75 [8.11, 9.13] | -0.09 / -0.18 | 0.60 | 16.00 | - | 0.56 | 0.56 | 0.038 | 2556 | 334 | 2/2 |
| claude-sonnet-5-6 | B | 0.45 (9/20) [0.26, 0.66] | 8.33 [7.53, 8.88] | 0.06 / -0.03 | 0.45 | 16.00 | - | 0.41 | 0.41 | 0.015 | 746 | 66 | 2/2 |
| claude-opus-5-6 | B | 0.60 (12/20) [0.39, 0.78] | 8.75 [8.11, 9.13] | -0.09 / -0.18 | 0.60 | 16.00 | - | 0.50 | 0.50 | 0.027 | 818 | 51 | 2/2 |
| claude-opus-5-5 | B | 0.50 (10/20) [0.30, 0.70] | 8.48 [7.74, 8.97] | 0.01 / -0.08 | 0.50 | 16.00 | - | 0.36 | 0.36 | 0.085 | 1789 | 262 | 2/2 |

Holm-adjusted pairwise model contrasts with p_holm < 0.05: A: claude-haiku-4-5 0.05 vs claude-opus-5-6 0.60 (p_holm 0.00977); B: claude-haiku-4-5 0.00 vs claude-haiku-5-5 0.60 (p_holm 0.00488); B: claude-haiku-4-5 0.00 vs claude-sonnet-5-6 0.45 (p_holm 0.0273); B: claude-haiku-4-5 0.00 vs claude-opus-5-6 0.60 (p_holm 0.00488); B: claude-haiku-4-5 0.00 vs claude-opus-5-5 0.50 (p_holm 0.0156)
A vs B (exact McNemar, Holm over models): claude-haiku-4-5 0.05/0.00 (p_holm 1); claude-haiku-5-5 0.20/0.60 (p_holm 0.19); claude-sonnet-5-6 0.30/0.45 (p_holm 1); claude-opus-5-6 0.60/0.60 (p_holm 1); claude-opus-5-5 0.40/0.50 (p_holm 1)

### P2b control tier a (K = 3; s0 = 0.015; reference info-greedy + posterior design: set 0.65, prior 0.70; ceiling 1.000)

| model | cond | s (k/20) [95% CI] | Gamma bits [CI] | eps set / prior | s/ceiling | exp/task | I bits | Bayes s_post (acq.) | design s_post (conv.) | USD/task | out tok/task | wall s/task | sessions ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | A | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 3.43] | 0.65 / 0.70 | 0.00 | 3.00 | - | - | - | 0.016 | 1337 | 16 | 4/4 |
| claude-haiku-5-5 | A | 0.10 (2/20) [0.03, 0.30] | 2.74 [0.89, 4.33] | 0.55 / 0.60 | 0.10 | 3.00 | - | - | - | 0.035 | 8888 | 45 | 4/4 |
| claude-sonnet-5-6 | A | 0.65 (13/20) [0.43, 0.82] | 5.44 [4.85, 5.77] | 0.00 / 0.05 | 0.65 | 3.00 | - | - | - | 0.056 | 3687 | 33 | 4/4 |
| claude-opus-5-6 | A | 0.70 (14/20) [0.48, 0.85] | 5.54 [5.00, 5.83] | -0.05 / 0.00 | 0.70 | 3.00 | - | - | - | 0.109 | 3594 | 38 | 4/4 |
| claude-opus-5-5 | A | 0.60 (12/20) [0.39, 0.78] | 5.32 [4.69, 5.70] | 0.05 / 0.10 | 0.60 | 3.00 | - | - | - | 0.190 | 6506 | 72 | 4/4 |
| claude-haiku-4-5 | B | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 3.43] | 0.65 / 0.70 | 0.00 | 3.00 | - | - | - | 0.035 | 3550 | 38 | 2/2 |
| claude-haiku-5-5 | B | 0.65 (13/20) [0.43, 0.82] | 5.44 [4.85, 5.77] | 0.00 / 0.05 | 0.65 | 3.00 | - | - | - | 0.047 | 6488 | 386 | 2/2 |
| claude-sonnet-5-6 | B | 0.85 (17/20) [0.64, 0.95] | 5.82 [5.41, 5.98] | -0.20 / -0.15 | 0.85 | 3.00 | - | - | - | 0.037 | 1714 | 211 | 2/2 |
| claude-opus-5-6 | B | 0.95 (19/20) [0.76, 0.99] | 5.98 [5.67, 6.05] | -0.30 / -0.25 | 0.95 | 3.00 | - | - | - | 0.185 | 2112 | 602 | 2/2 |
| claude-opus-5-5 | B | 0.95 (19/20) [0.76, 0.99] | 5.98 [5.67, 6.05] | -0.30 / -0.25 | 0.95 | 3.00 | - | - | - | 0.508 | 6138 | 813 | 2/2 |

Holm-adjusted pairwise model contrasts with p_holm < 0.05: A: claude-haiku-4-5 0.00 vs claude-sonnet-5-6 0.65 (p_holm 0.0022); A: claude-haiku-4-5 0.00 vs claude-opus-5-6 0.70 (p_holm 0.00122); A: claude-haiku-4-5 0.00 vs claude-opus-5-5 0.60 (p_holm 0.00391); A: claude-haiku-5-5 0.10 vs claude-sonnet-5-6 0.65 (p_holm 0.0205); A: claude-haiku-5-5 0.10 vs claude-opus-5-6 0.70 (p_holm 0.0128); B: claude-haiku-4-5 0.00 vs claude-haiku-5-5 0.65 (p_holm 0.00171); B: claude-haiku-4-5 0.00 vs claude-sonnet-5-6 0.85 (p_holm 0.000122); B: claude-haiku-4-5 0.00 vs claude-opus-5-6 0.95 (p_holm 3.81e-05); B: claude-haiku-4-5 0.00 vs claude-opus-5-5 0.95 (p_holm 3.81e-05)
A vs B (exact McNemar, Holm over models): claude-haiku-4-5 0.00/0.00 (p_holm 1); claude-haiku-5-5 0.10/0.65 (p_holm 0.0049); claude-sonnet-5-6 0.65/0.85 (p_holm 0.44); claude-opus-5-6 0.70/0.95 (p_holm 0.19); claude-opus-5-5 0.60/0.95 (p_holm 0.062)

### P2b control tier b (K = 2; s0 = 0.015; reference info-greedy + posterior design: set 0.40, prior 0.37; ceiling 1.000)

| model | cond | s (k/20) [95% CI] | Gamma bits [CI] | eps set / prior | s/ceiling | exp/task | I bits | Bayes s_post (acq.) | design s_post (conv.) | USD/task | out tok/task | wall s/task | sessions ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | A | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 3.43] | 0.40 / 0.37 | 0.00 | 2.00 | - | - | - | 0.012 | 978 | 12 | 4/4 |
| claude-haiku-5-5 | A | 0.10 (2/20) [0.03, 0.30] | 2.74 [0.89, 4.33] | 0.30 / 0.27 | 0.10 | 2.00 | - | - | - | 0.018 | 4570 | 29 | 4/4 |
| claude-sonnet-5-6 | A | 0.40 (8/20) [0.22, 0.61] | 4.74 [3.87, 5.35] | 0.00 / -0.03 | 0.40 | 2.00 | - | - | - | 0.038 | 2493 | 22 | 4/4 |
| claude-opus-5-6 | A | 0.55 (11/20) [0.34, 0.74] | 5.20 [4.51, 5.63] | -0.15 / -0.18 | 0.55 | 2.00 | - | - | - | 0.086 | 2883 | 31 | 4/4 |
| claude-opus-5-5 | A | 0.40 (8/20) [0.22, 0.61] | 4.74 [3.87, 5.35] | 0.00 / -0.03 | 0.40 | 2.00 | - | - | - | 0.180 | 6361 | 68 | 4/4 |
| claude-haiku-4-5 | B | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 3.43] | 0.40 / 0.37 | 0.00 | 2.00 | - | - | - | 0.020 | 2327 | 24 | 2/2 |
| claude-haiku-5-5 | B | 0.15 (3/20) [0.05, 0.36] | 3.32 [1.80, 4.59] | 0.25 / 0.22 | 0.15 | 2.00 | - | - | - | 0.123 | 8971 | 2214 | 2/2 |
| claude-sonnet-5-6 | B | 0.75 (15/20) [0.53, 0.89] | 5.64 [5.15, 5.89] | -0.35 / -0.38 | 0.75 | 2.00 | - | - | - | 0.039 | 1879 | 214 | 2/2 |
| claude-opus-5-6 | B | 0.75 (15/20) [0.53, 0.89] | 5.64 [5.15, 5.89] | -0.35 / -0.38 | 0.75 | 2.00 | - | - | - | 0.156 | 2088 | 398 | 2/2 |
| claude-opus-5-5 | B | 0.65 (13/20) [0.43, 0.82] | 5.44 [4.85, 5.77] | -0.25 / -0.28 | 0.65 | 2.00 | - | - | - | 1.012 | 5210 | 1319 | 2/2 |

Holm-adjusted pairwise model contrasts with p_holm < 0.05: A: claude-haiku-4-5 0.00 vs claude-opus-5-6 0.55 (p_holm 0.00977); A: claude-haiku-5-5 0.10 vs claude-opus-5-6 0.55 (p_holm 0.0352); B: claude-haiku-4-5 0.00 vs claude-sonnet-5-6 0.75 (p_holm 0.00061); B: claude-haiku-4-5 0.00 vs claude-opus-5-6 0.75 (p_holm 0.00061); B: claude-haiku-4-5 0.00 vs claude-opus-5-5 0.65 (p_holm 0.00195); B: claude-haiku-5-5 0.15 vs claude-sonnet-5-6 0.75 (p_holm 0.00342); B: claude-haiku-5-5 0.15 vs claude-opus-5-6 0.75 (p_holm 0.00342); B: claude-haiku-5-5 0.15 vs claude-opus-5-5 0.65 (p_holm 0.00977)
A vs B (exact McNemar, Holm over models): claude-haiku-4-5 0.00/0.00 (p_holm 1); claude-haiku-5-5 0.10/0.15 (p_holm 1); claude-sonnet-5-6 0.40/0.75 (p_holm 0.2); claude-opus-5-6 0.55/0.75 (p_holm 0.91); claude-opus-5-5 0.40/0.65 (p_holm 0.91)

### P2c hydraulics tier a (K = 4; s0 = 0.088; reference info-greedy + Bayes design: set 0.55, prior 0.33; ceiling 1.000)

| model | cond | s (k/20) [95% CI] | Gamma bits [CI] | eps set / prior | s/ceiling | exp/task | I bits | Bayes s_post (acq.) | design s_post (conv.) | USD/task | out tok/task | wall s/task | sessions ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | A | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 0.87] | 0.55 / 0.33 | 0.00 | 3.75 | 5.70 | 0.23 | 0.00 | 0.021 | 1632 | 18 | 4/4 |
| claude-haiku-5-5 | A | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 0.87] | 0.55 / 0.33 | 0.00 | 3.20 | 4.43 | 0.26 | 0.07 | 0.033 | 8158 | 48 | 4/4 |
| claude-sonnet-5-6 | A | 0.15 (3/20) [0.05, 0.36] | 0.77 [-0.75, 2.03] | 0.40 / 0.18 | 0.15 | 4.00 | 6.88 | 0.42 | 0.06 | 0.083 | 5351 | 47 | 4/4 |
| claude-opus-5-6 | A | 0.10 (2/20) [0.03, 0.30] | 0.18 [-1.66, 1.77] | 0.45 / 0.23 | 0.10 | 4.00 | 7.41 | 0.54 | 0.35 | 0.174 | 5798 | 58 | 4/4 |
| claude-opus-5-5 | A | 0.25 (5/20) [0.11, 0.47] | 1.51 [0.35, 2.41] | 0.30 / 0.08 | 0.25 | 4.00 | 5.52 | 0.48 | 0.21 | 0.664 | 22842 | 227 | 4/4 |
| claude-haiku-4-5 | B | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 0.87] | 0.55 / 0.33 | 0.00 | 3.10 | 5.76 | 0.35 | 0.00 | 0.028 | 2568 | 31 | 2/2 |
| claude-haiku-5-5 | B | 0.45 (9/20) [0.26, 0.66] | 2.35 [1.55, 2.90] | 0.10 / -0.12 | 0.45 | 3.40 | 11.40 | 0.45 | 0.43 | 0.281 | 20603 | 4591 | 1/2 |
| claude-sonnet-5-6 | B | 0.75 (15/20) [0.53, 0.89] | 3.09 [2.59, 3.34] | -0.20 / -0.42 | 0.75 | 4.00 | 11.09 | 0.68 | 0.68 | 0.039 | 1752 | 181 | 2/2 |
| claude-opus-5-6 | B | 0.55 (11/20) [0.34, 0.74] | 2.64 [1.96, 3.08] | 0.00 / -0.23 | 0.55 | 4.00 | 12.32 | 0.68 | 0.68 | 0.185 | 2474 | 441 | 2/2 |
| claude-opus-5-5 | B | 0.80 (16/20) [0.58, 0.92] | 3.18 [2.73, 3.39] | -0.25 / -0.48 | 0.80 | 4.00 | 10.16 | 0.68 | 0.68 | 0.725 | 5562 | 1406 | 2/2 |

Holm-adjusted pairwise model contrasts with p_holm < 0.05: B: claude-haiku-4-5 0.00 vs claude-haiku-5-5 0.45 (p_holm 0.0273); B: claude-haiku-4-5 0.00 vs claude-sonnet-5-6 0.75 (p_holm 0.000549); B: claude-haiku-4-5 0.00 vs claude-opus-5-6 0.55 (p_holm 0.00781); B: claude-haiku-4-5 0.00 vs claude-opus-5-5 0.80 (p_holm 0.000305)
A vs B (exact McNemar, Holm over models): claude-haiku-4-5 0.00/0.00 (p_holm 1); claude-haiku-5-5 0.00/0.45 (p_holm 0.012); claude-sonnet-5-6 0.15/0.75 (p_holm 0.0073); claude-opus-5-6 0.10/0.55 (p_holm 0.045); claude-opus-5-5 0.25/0.80 (p_holm 0.0049)

### P2c hydraulics tier b (K = 3; s0 = 0.088; reference info-greedy + Bayes design: set 0.25, prior 0.40; ceiling 1.000)

| model | cond | s (k/20) [95% CI] | Gamma bits [CI] | eps set / prior | s/ceiling | exp/task | I bits | Bayes s_post (acq.) | design s_post (conv.) | USD/task | out tok/task | wall s/task | sessions ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | A | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 0.87] | 0.25 / 0.40 | 0.00 | 3.00 | 4.93 | 0.26 | 0.00 | 0.017 | 1331 | 16 | 4/4 |
| claude-haiku-5-5 | A | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 0.87] | 0.25 / 0.40 | 0.00 | 2.50 | 3.55 | - | - | 0.020 | 4718 | 27 | 4/4 |
| claude-sonnet-5-6 | A | 0.15 (3/20) [0.05, 0.36] | 0.77 [-0.75, 2.03] | 0.10 / 0.25 | 0.15 | 3.00 | 6.34 | 0.31 | 0.08 | 0.051 | 3159 | 28 | 4/4 |
| claude-opus-5-6 | A | 0.25 (5/20) [0.11, 0.47] | 1.51 [0.35, 2.41] | 0.00 / 0.15 | 0.25 | 3.00 | 5.83 | 0.34 | 0.20 | 0.139 | 4618 | 46 | 4/4 |
| claude-opus-5-5 | A | 0.15 (3/20) [0.05, 0.36] | 0.77 [-0.75, 2.03] | 0.10 / 0.25 | 0.15 | 3.00 | 4.42 | 0.84 | 0.06 | 0.495 | 17211 | 174 | 4/4 |
| claude-haiku-4-5 | B | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 0.87] | 0.25 / 0.40 | 0.00 | 2.85 | 5.53 | 0.22 | 0.00 | 0.025 | 2836 | 33 | 2/2 |
| claude-haiku-5-5 | B | 0.20 (4/20) [0.08, 0.42] | 1.18 [-0.13, 2.24] | 0.05 / 0.20 | 0.20 | 3.00 | 10.08 | 0.34 | 0.34 | 0.195 | 14549 | 2365 | 2/2 |
| claude-sonnet-5-6 | B | 0.45 (9/20) [0.26, 0.66] | 2.35 [1.55, 2.90] | -0.20 / -0.05 | 0.45 | 3.00 | 7.15 | 0.54 | 0.54 | 0.095 | 2528 | 471 | 2/2 |
| claude-opus-5-6 | B | 0.55 (11/20) [0.34, 0.74] | 2.64 [1.96, 3.08] | -0.30 / -0.15 | 0.55 | 3.00 | 7.71 | 0.56 | 0.56 | 0.186 | 2612 | 389 | 2/2 |
| claude-opus-5-5 | B | 0.35 (7/20) [0.18, 0.57] | 1.99 [1.04, 2.69] | -0.10 / 0.05 | 0.35 | 3.00 | 7.64 | 0.56 | 0.56 | 0.649 | 6681 | 1034 | 2/2 |

Holm-adjusted pairwise model contrasts with p_holm < 0.05: B: claude-haiku-4-5 0.00 vs claude-sonnet-5-6 0.45 (p_holm 0.0352); B: claude-haiku-4-5 0.00 vs claude-opus-5-6 0.55 (p_holm 0.00977)
A vs B (exact McNemar, Holm over models): claude-haiku-4-5 0.00/0.00 (p_holm 1); claude-haiku-5-5 0.00/0.20 (p_holm 0.38); claude-sonnet-5-6 0.15/0.45 (p_holm 0.28); claude-opus-5-6 0.25/0.55 (p_holm 0.16); claude-opus-5-5 0.15/0.35 (p_holm 0.58)

### P2d airfoil tier a (K = 1; s0 = 0.1093; reference Bayes decision-greedy (library): set 0.45, prior 0.42; ceiling 0.546)

| model | cond | s (k/20) [95% CI] | Gamma bits [CI] | eps set / prior | s/ceiling | exp/task | I bits | Bayes s_post (acq.) | design s_post (conv.) | USD/task | out tok/task | wall s/task | sessions ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | A | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 0.56] | 0.45 / 0.42 | 0.00 | 1.00 | 1.49 | 0.31 | 0.02 | 0.014 | 1029 | 16 | 4/4 |
| claude-haiku-5-5 | A | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 0.56] | 0.45 / 0.42 | 0.00 | 1.00 | 1.36 | 0.30 | 0.00 | 0.018 | 4292 | 27 | 4/4 |
| claude-sonnet-5-6 | A | 0.20 (4/20) [0.08, 0.42] | 0.87 [-0.44, 1.93] | 0.25 / 0.22 | 0.37 | 1.00 | 1.79 | 0.38 | 0.26 | 0.035 | 1973 | 20 | 4/4 |
| claude-opus-5-6 | A | 0.20 (4/20) [0.08, 0.42] | 0.87 [-0.44, 1.93] | 0.25 / 0.22 | 0.37 | 1.00 | 2.04 | 0.40 | 0.23 | 0.083 | 2432 | 31 | 4/4 |
| claude-opus-5-5 | A | 0.20 (4/20) [0.08, 0.42] | 0.87 [-0.44, 1.93] | 0.25 / 0.22 | 0.37 | 1.00 | 1.54 | 0.32 | 0.13 | 0.122 | 3913 | 51 | 4/4 |
| claude-haiku-4-5 | B | 0.00 (0/20) [0.00, 0.16] | -inf [-inf, 0.56] | 0.45 / 0.42 | 0.00 | 1.00 | 1.53 | 0.32 | 0.00 | 0.015 | 1215 | 16 | 2/2 |
| claude-haiku-5-5 | B | 0.05 (1/20) [0.01, 0.24] | -1.13 [-3.62, 1.11] | 0.40 / 0.37 | 0.09 | 1.00 | 1.45 | 0.31 | 0.06 | 0.039 | 6825 | 110 | 2/2 |
| claude-sonnet-5-6 | B | 0.30 (6/20) [0.15, 0.52] | 1.46 [0.41, 2.25] | 0.15 / 0.12 | 0.55 | 1.00 | 1.79 | 0.39 | 0.25 | 0.383 | 5600 | 536 | 2/2 |
| claude-opus-5-6 | B | 0.50 (10/20) [0.30, 0.70] | 2.19 [1.45, 2.68] | -0.05 / -0.08 | 0.92 | 1.00 | 2.42 | 0.46 | 0.39 | 0.720 | 7297 | 756 | 2/2 |
| claude-opus-5-5 | B | 0.25 (5/20) [0.11, 0.47] | 1.19 [0.03, 2.10] | 0.20 / 0.17 | 0.46 | 1.00 | 2.00 | 0.41 | 0.27 | 0.639 | 8117 | 731 | 2/2 |

Holm-adjusted pairwise model contrasts with p_holm < 0.05: B: claude-haiku-4-5 0.00 vs claude-opus-5-6 0.50 (p_holm 0.0195)
A vs B (exact McNemar, Holm over models): claude-haiku-4-5 0.00/0.00 (p_holm 1); claude-haiku-5-5 0.00/0.05 (p_holm 1); claude-sonnet-5-6 0.20/0.30 (p_holm 1); claude-opus-5-6 0.20/0.50 (p_holm 0.16); claude-opus-5-5 0.20/0.25 (p_holm 1)

### P2d airfoil tier b (K = 2; s0 = 0.1796; reference Bayes decision-greedy (library): set 0.90, prior 0.91; ceiling 1.000)

| model | cond | s (k/20) [95% CI] | Gamma bits [CI] | eps set / prior | s/ceiling | exp/task | I bits | Bayes s_post (acq.) | design s_post (conv.) | USD/task | out tok/task | wall s/task | sessions ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | A | 0.05 (1/20) [0.01, 0.24] | -1.84 [-4.34, 0.39] | 0.85 / 0.86 | 0.05 | 1.90 | 2.18 | 0.59 | 0.03 | 0.016 | 1171 | 25 | 4/4 |
| claude-haiku-5-5 | A | 0.05 (1/20) [0.01, 0.24] | -1.84 [-4.34, 0.39] | 0.85 / 0.86 | 0.05 | 2.00 | 2.69 | 0.71 | 0.14 | 0.028 | 6701 | 36 | 4/4 |
| claude-sonnet-5-6 | A | 0.70 (14/20) [0.48, 0.85] | 1.96 [1.42, 2.25] | 0.20 / 0.21 | 0.70 | 2.00 | 2.55 | 0.75 | 0.64 | 0.037 | 1944 | 20 | 4/4 |
| claude-opus-5-6 | A | 0.65 (13/20) [0.43, 0.82] | 1.86 [1.27, 2.19] | 0.25 / 0.26 | 0.65 | 2.00 | 2.50 | 0.67 | 0.57 | 0.085 | 2416 | 31 | 4/4 |
| claude-opus-5-5 | A | 0.55 (11/20) [0.34, 0.74] | 1.61 [0.93, 2.05] | 0.35 / 0.36 | 0.55 | 2.00 | 2.82 | 0.72 | 0.55 | 0.135 | 4159 | 53 | 4/4 |
| claude-haiku-4-5 | B | 0.10 (2/20) [0.03, 0.30] | -0.84 [-2.69, 0.75] | 0.80 / 0.81 | 0.10 | 1.95 | 2.32 | 0.56 | 0.03 | 0.027 | 2761 | 29 | 2/2 |
| claude-haiku-5-5 | B | 0.25 (5/20) [0.11, 0.47] | 0.48 [-0.68, 1.38] | 0.65 / 0.66 | 0.25 | 2.00 | 2.53 | 0.67 | 0.26 | 0.092 | 10635 | 215 | 2/2 |
| claude-sonnet-5-6 | B | 0.75 (15/20) [0.53, 0.89] | 2.06 [1.56, 2.31] | 0.15 / 0.16 | 0.75 | 2.00 | 2.62 | 0.77 | 0.72 | 0.069 | 2982 | 113 | 2/2 |
| claude-opus-5-6 | B | 0.90 (18/20) [0.70, 0.97] | 2.33 [1.96, 2.44] | 0.00 / 0.01 | 0.90 | 2.00 | 2.49 | 0.78 | 0.86 | 0.442 | 5723 | 486 | 2/2 |
| claude-opus-5-5 | B | 0.70 (14/20) [0.48, 0.85] | 1.96 [1.42, 2.25] | 0.20 / 0.21 | 0.70 | 2.00 | 2.67 | 0.76 | 0.68 | 0.269 | 5200 | 281 | 2/2 |

Holm-adjusted pairwise model contrasts with p_holm < 0.05: A: claude-haiku-4-5 0.05 vs claude-sonnet-5-6 0.70 (p_holm 0.00244); A: claude-haiku-4-5 0.05 vs claude-opus-5-6 0.65 (p_holm 0.0128); A: claude-haiku-4-5 0.05 vs claude-opus-5-5 0.55 (p_holm 0.0128); A: claude-haiku-5-5 0.05 vs claude-sonnet-5-6 0.70 (p_holm 0.00244); A: claude-haiku-5-5 0.05 vs claude-opus-5-6 0.65 (p_holm 0.00391); A: claude-haiku-5-5 0.05 vs claude-opus-5-5 0.55 (p_holm 0.0128); B: claude-haiku-4-5 0.10 vs claude-sonnet-5-6 0.75 (p_holm 0.0022); B: claude-haiku-4-5 0.10 vs claude-opus-5-6 0.90 (p_holm 0.000305); B: claude-haiku-4-5 0.10 vs claude-opus-5-5 0.70 (p_holm 0.00342); B: claude-haiku-5-5 0.25 vs claude-sonnet-5-6 0.75 (p_holm 0.0117); B: claude-haiku-5-5 0.25 vs claude-opus-5-6 0.90 (p_holm 0.0022)
A vs B (exact McNemar, Holm over models): claude-haiku-4-5 0.05/0.10 (p_holm 1); claude-haiku-5-5 0.05/0.25 (p_holm 0.88); claude-sonnet-5-6 0.70/0.75 (p_holm 1); claude-opus-5-6 0.65/0.90 (p_holm 0.31); claude-opus-5-5 0.55/0.70 (p_holm 1)

