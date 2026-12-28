# Airfoil family — AI player analysis

|O| = 62 per experiment (log2 = 5.95 bits). test* players excluded: True.

| player | tasks | s | s (all 20) | mean s0 | Gamma | mean L_used | eta | E[p_post] | Gamma_exp | p_bayes(own data) | I_acq | mean q | fails cl/cd/cm/t/nc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| w1 | 10 | 0.500 | 0.250 | 0.092 | 2.44 | 19.1 | 0.128 | 0.464 | 2.34 | 0.564 | 5.40 | 3.2 | 0/5/1/0/0 |
| w2 | 10 | 0.500 | 0.250 | 0.091 | 2.46 | 12.5 | 0.196 | 0.454 | 2.32 | 0.682 | 4.71 | 2.1 | 0/5/0/0/0 |
| w3 | 10 | 0.700 | 0.350 | 0.092 | 2.93 | 14.9 | 0.197 | 0.418 | 2.18 | 0.474 | 5.32 | 2.5 | 0/3/0/0/0 |
| w4 | 10 | 0.600 | 0.300 | 0.091 | 2.72 | 11.9 | 0.228 | 0.576 | 2.66 | 0.623 | 4.28 | 2.0 | 0/4/0/0/0 |

Gamma = log2(s / mean s0); L_used = n_queries * log2|O| (nominal bits of the experiments run; not a bound on adaptive strategies); eta = Gamma / L_used. E[p_post] = posterior success probability of the submitted design given the player's own observations (uniform prior, exact); p_bayes = the same for the Bayes-optimal design (gap = conversion loss). I_acq = log2(225 / #consistent worlds).

