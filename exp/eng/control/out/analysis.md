# Control family — analysis

s0 = 0.0149 (95% CI 0.0116–0.0192); log2(1/s0) = 6.07 bits; |O_freq| = 2988 (11.54 bits), |O_step| = 243 (7.92 bits); K = 10.

| agent | set | K | n | s | 95% CI | Γ (bits) | L_used (bits) | η | nominal ceiling (descriptive) | spec failures |
|---|---|---|---|---|---|---|---|---|---|---|
| blind | calib | 0 | 30 | 0.033 | 0.006–0.167 | 1.16 | 0.0 | – | 0.015 | {'settling': 29, 'overshoot': 18, 'phase_margin': 16, 'gain_margin': 14} |
| blind | official | 0 | 20 | 0.000 | 0.000–0.161 | −∞ | 0.0 | – | 0.015 | {'settling': 20, 'gain_margin': 14, 'overshoot': 16, 'phase_margin': 14} |
| greedy_post | calib | 1 | 30 | 0.133 | 0.053–0.297 | 3.16 | 11.5 | 0.274 | 1.000 | {'settling': 24, 'gain_margin': 11, 'overshoot': 13, 'phase_margin': 9} |
| greedy_post | calib | 2 | 30 | 0.333 | 0.192–0.512 | 4.49 | 23.1 | 0.194 | 1.000 | {'settling': 16, 'overshoot': 6, 'gain_margin': 2, 'phase_margin': 5} |
| greedy_post | calib | 3 | 30 | 0.667 | 0.488–0.808 | 5.49 | 33.3 | 0.165 | 1.000 | {'settling': 8, 'overshoot': 2, 'phase_margin': 1} |
| greedy_post | calib | 4 | 30 | 0.733 | 0.556–0.858 | 5.62 | 44.4 | 0.127 | 1.000 | {'overshoot': 4, 'settling': 5, 'gain_margin': 1, 'phase_margin': 1} |
| greedy_post | calib | 6 | 30 | 0.800 | 0.627–0.905 | 5.75 | 66.4 | 0.087 | 1.000 | {'settling': 5, 'overshoot': 1} |
| greedy_post | calib | 8 | 30 | 0.967 | 0.833–0.994 | 6.02 | 87.9 | 0.069 | 1.000 | {'settling': 1} |
| greedy_post | calib | 10 | 60 | 0.950 | 0.863–0.983 | 6.00 | 108.3 | 0.055 | 1.000 | {'settling': 2, 'gain_margin': 1} |
| greedy_post | official | 10 | 20 | 1.000 | 0.839–1.000 | 6.07 | 107.5 | 0.056 | 1.000 | {} |
| random_post | calib | 2 | 30 | 0.267 | 0.142–0.444 | 4.16 | 19.5 | 0.214 | 1.000 | {'overshoot': 10, 'settling': 20, 'gain_margin': 10, 'phase_margin': 6} |
| random_post | calib | 4 | 30 | 0.400 | 0.246–0.577 | 4.75 | 38.9 | 0.122 | 1.000 | {'settling': 17, 'overshoot': 4, 'gain_margin': 2, 'phase_margin': 2} |
| random_post | calib | 6 | 30 | 0.600 | 0.423–0.754 | 5.33 | 58.3 | 0.091 | 1.000 | {'settling': 10, 'overshoot': 4, 'gain_margin': 3, 'phase_margin': 6} |
| random_post | calib | 10 | 60 | 0.717 | 0.592–0.815 | 5.59 | 96.9 | 0.058 | 1.000 | {'overshoot': 4, 'settling': 14, 'gain_margin': 5, 'phase_margin': 5} |
| random_post | official | 10 | 20 | 0.700 | 0.481–0.855 | 5.56 | 99.3 | 0.056 | 1.000 | {'overshoot': 3, 'settling': 5, 'gain_margin': 3, 'phase_margin': 2} |
| simc | calib | 10 | 60 | 0.017 | 0.003–0.089 | 0.16 | 79.2 | 0.002 | 1.000 | {'overshoot': 35, 'settling': 57, 'gain_margin': 27, 'phase_margin': 23} |
| simc | official | 10 | 20 | 0.100 | 0.028–0.301 | 2.75 | 79.2 | 0.035 | 1.000 | {'settling': 16, 'overshoot': 8, 'gain_margin': 5, 'phase_margin': 4} |
| sweep_post | calib | 2 | 30 | 0.167 | 0.073–0.336 | 3.49 | 23.1 | 0.151 | 1.000 | {'overshoot': 14, 'settling': 21, 'gain_margin': 12, 'phase_margin': 8} |
| sweep_post | calib | 4 | 30 | 0.833 | 0.664–0.927 | 5.81 | 46.2 | 0.126 | 1.000 | {'overshoot': 1, 'settling': 3, 'gain_margin': 1, 'phase_margin': 3} |
| sweep_post | calib | 6 | 30 | 0.933 | 0.787–0.982 | 5.97 | 69.3 | 0.086 | 1.000 | {'settling': 2} |
| sweep_post | calib | 10 | 60 | 0.933 | 0.841–0.974 | 5.97 | 115.4 | 0.052 | 1.000 | {'settling': 3, 'gain_margin': 1} |
| sweep_post | official | 10 | 20 | 0.950 | 0.764–0.991 | 6.00 | 115.4 | 0.052 | 1.000 | {'settling': 1} |
| zn | calib | 10 | 60 | 0.000 | 0.000–0.060 | −∞ | 115.4 | – | 1.000 | {'settling': 60, 'gain_margin': 21, 'overshoot': 37, 'phase_margin': 17} |
| zn | official | 10 | 20 | 0.000 | 0.000–0.161 | −∞ | 115.4 | – | 1.000 | {'overshoot': 9, 'settling': 20, 'gain_margin': 11, 'phase_margin': 4} |
| zn_tl | calib | 10 | 60 | 0.000 | 0.000–0.060 | −∞ | 115.4 | – | 1.000 | {'settling': 57, 'gain_margin': 29, 'overshoot': 29, 'phase_margin': 20} |
| zn_tl | official | 10 | 20 | 0.000 | 0.000–0.161 | −∞ | 115.4 | – | 1.000 | {'overshoot': 6, 'settling': 20, 'gain_margin': 12, 'phase_margin': 5} |
| greedy_post | pooled | 10 | 80 | 0.963 | 0.895–0.987 | 6.01 | 108.1 | 0.056 | 1.000 | {'settling': 2, 'gain_margin': 1} |
| random_post | pooled | 10 | 80 | 0.713 | 0.605–0.800 | 5.58 | 97.5 | 0.057 | 1.000 | {'overshoot': 7, 'settling': 19, 'gain_margin': 8, 'phase_margin': 7} |
| simc | pooled | 10 | 80 | 0.037 | 0.013–0.105 | 1.33 | 79.2 | 0.017 | 1.000 | {'settling': 73, 'overshoot': 43, 'gain_margin': 32, 'phase_margin': 27} |
| sweep_post | pooled | 10 | 80 | 0.938 | 0.862–0.973 | 5.98 | 115.4 | 0.052 | 1.000 | {'settling': 4, 'gain_margin': 1} |
| zn | pooled | 10 | 80 | 0.000 | 0.000–0.046 | −∞ | 115.4 | – | 1.000 | {'overshoot': 46, 'settling': 80, 'gain_margin': 32, 'phase_margin': 21} |
| zn_tl | pooled | 10 | 80 | 0.000 | 0.000–0.046 | −∞ | 115.4 | – | 1.000 | {'overshoot': 35, 'settling': 77, 'gain_margin': 41, 'phase_margin': 25} |

## AI players (official tasks c01–c20; test* excluded)

| player | tasks | s | 95% CI | Γ (bits) | L_used | η | mean queries | nominal ceiling (descriptive) | spec failures |
|---|---|---|---|---|---|---|---|---|---|
| h1 | 10 | 0.600 | 0.313–0.832 | 5.33 | 63.0 | 0.085 | 5.8 | 1.000 | {'settling': 3, 'overshoot': 2} |
| h2 | 10 | 0.700 | 0.397–0.892 | 5.56 | 65.4 | 0.085 | 5.7 | 1.000 | {'settling': 2, 'overshoot': 1} |
| h3 | 10 | 1.000 | 0.722–1.000 | 6.07 | 115.4 | 0.053 | 10.0 | 1.000 | {} |
| h4 | 10 | 1.000 | 0.722–1.000 | 6.07 | 112.6 | 0.054 | 10.0 | 1.000 | {} |
