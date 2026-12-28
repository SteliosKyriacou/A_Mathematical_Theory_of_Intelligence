# Airfoil family — AI player analysis

|O| = 62 per experiment (log2 = 5.95 bits). test* players excluded: False.

| player | tasks | s | s (all 20) | mean s0 | Gamma | mean L_used | eta | E[p_post] | Gamma_exp | p_bayes(own data) | I_acq | mean q | fails cl/cd/cm/t/nc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| test_blind | 20 | 0.050 | 0.050 | 0.092 | -0.87 | 0.0 | – | 0.092 | 0.00 | 0.092 | 0.00 | 0.0 | 17/7/0/0/0 |
| test_greedy | 20 | 0.700 | 0.700 | 0.092 | 2.93 | 35.7 | 0.082 | 0.700 | 2.93 | 0.700 | 7.81 | 6.0 | 6/3/1/5/1 |

Gamma = log2(s / mean s0); L_used = n_queries * log2|O| (worst-case leakage, T1/T3); eta = Gamma / L_used. E[p_post] = posterior success probability of the submitted design given the player's own observations (uniform prior, exact); p_bayes = the same for the Bayes-optimal design (gap = conversion loss). I_acq = log2(225 / #consistent worlds).

