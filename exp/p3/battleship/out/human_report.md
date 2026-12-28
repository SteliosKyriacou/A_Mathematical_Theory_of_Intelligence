> **LEGACY (round 2):** this report was produced with the old importance-sampling engine and trial-level estimands. Several values
> (Bayes-greedy Γ 0.876, residual null +0.109, extra-information term 0.312, ε_conv 0.70) are superseded by the exact-engine,
> shot-pooled values in `out/ai_summary.json` / paper Table 5 (greedy 0.79, null residual +0.037, extra-information 0.263) and
> by `out/r2_analysis.md`. F1 0.612 and 8.198 questions/game remain valid.

# BattleshipQA — human information-to-control metrics

126 complete games, 42 captains (participants), 21 pairs, 3470 shots, 1033 questions. CIs: 95% cluster bootstrap over captains.

## Goal G1: hit with each shot — trial-level (per-game ratios; see pooled table for headline)

| quantity | value |
|---|---|
| s (precision) | 0.468 [0.434, 0.503] |
| s0 = max_x pi_L(x) (exact) | 0.256 [0.249, 0.263] |
| Gamma = log2(s/s0) bits | 0.807 [0.704, 0.907] |
| Gamma_pred = log2(mean p(chosen)/s0) (board-state Bayes prediction) | 0.495 [0.428, 0.561] |
| Gamma*_conv = log2(mean max_x p/s0) (best conversion of own experience) | 1.002 [0.933, 1.078] |
| extra-information term log2(s/s_pred) (questions etc.) | 0.312 [0.241, 0.379] |
| conversion loss log2(s_pred/s_conv) | -0.507 [-0.630, -0.399] |
| efficiency eps_conv = Gamma/Gamma*_conv (trial mean) | 1.038 [0.841, 1.271] |
| Gamma* (Bayes-greedy agent, same board) | 0.897 [0.853, 0.939] |
| efficiency eps = Gamma/Gamma*_greedy (trial mean) | 0.972 [0.823, 1.126] |
| control deficit log2(s*_greedy/s) bits/shot | 0.090 [-0.030, 0.212] |
| acquisition efficiency mean EIG(chosen)/mean max EIG | 0.698 [0.676, 0.718] |
| EIG of chosen shot (bits) | 0.767 [0.739, 0.795] |
| max EIG available (bits) | 1.114 [1.077, 1.153] |
| fraction of shots at argmax p | 0.288 [0.263, 0.313] |
| shots per game | 27.540 [25.968, 29.127] |
| questions per game | 8.198 [6.817, 9.532] |
| F1 (paper's targeting score) | 0.612 [0.579, 0.644] |
| all ships sunk (win) | 0.706 [0.611, 0.802] |
| **eps_conv ratio of means** (headline; trial-mean ratios are unstable when Gamma* is small) | 0.805 [0.670, 0.943] |
| **eps_greedy ratio of means** (headline) | 0.900 [0.769, 1.035] |
| shots to win (won games) | 26.0 [24.5, 27.5] |

## Shot-pooled decomposition (headline; ratio of sums over all 3,470 shots; CIs clustered by captain)

Gamma = extra-information term + conversion loss + Gamma*_conv (exact identity).

| quantity | value |
|---|---|
| s = hits/shots | 0.434 [0.402, 0.468] |
| s0 (shot-weighted) | 0.256 [0.249, 0.263] |
| s_pred = mean p(chosen) | 0.362 [0.341, 0.384] |
| s_conv = mean max p | 0.543 [0.508, 0.579] |
| Gamma | 0.761 [0.666, 0.856] |
| Gamma_pred | 0.498 [0.429, 0.564] |
| Gamma*_conv | 1.083 [0.986, 1.181] |
| extra-information term log2(s/s_pred) | 0.263 [0.200, 0.324] |
| conversion loss log2(s_pred/s_conv) | -0.586 [-0.731, -0.448] |
| eps_conv = Gamma/Gamma*_conv | 0.702 [0.579, 0.842] |
| eps_conv without question info = Gamma_pred/Gamma*_conv | 0.460 [0.372, 0.552] |
| acquisition ratio mean EIG(chosen)/mean max EIG | 0.677 [0.651, 0.701] |
| excess hit rate s - s_pred | 0.072 [0.053, 0.092] |

Null for the excess/extra-information term on the same 18 boards (question-free agents, same posterior):

* greedy_hit: 2492 shots, hit 0.455 vs predicted 0.422, excess 0.033 [0.012, 0.056] (board-clustered CI), = 0.109 bits
* random: 14400 shots, hit 0.197 vs predicted 0.200, excess -0.003 [-0.008, 0.002] (board-clustered CI), = -0.021 bits

## Per-move: actual hit vs board-state Bayes prediction

| subset | n | hit rate | mean p(chosen) | excess | conv ratio p/pmax | acq ratio EIG/maxEIG | frac argmax |
|---|---|---|---|---|---|---|---|
| no_question | 2914 | 0.434 [0.400, 0.473] | 0.384 [0.357, 0.414] | 0.051 [0.034, 0.068] | 0.669 [0.599, 0.741] | 0.654 [0.625, 0.680] | 0.299 |
| after_question | 556 | 0.432 [0.384, 0.475] | 0.246 [0.224, 0.266] | 0.186 [0.144, 0.225] | 0.643 [0.584, 0.703] | 0.792 [0.768, 0.815] | 0.129 |
| hunting | 1557 | 0.247 [0.224, 0.274] | 0.146 [0.135, 0.157] | 0.102 [0.075, 0.131] | 0.617 [0.588, 0.645] | 0.719 [0.697, 0.739] | 0.062 |
| targeting | 1913 | 0.586 [0.519, 0.657] | 0.537 [0.479, 0.599] | 0.049 [0.028, 0.069] | 0.678 [0.597, 0.766] | 0.648 [0.607, 0.685] | 0.443 |

## Goal G2: all ships sunk within 40 moves

human s = 0.706 [0.611, 0.802]; Bayes-greedy (hit) on same boards 1.000; EIG-greedy 1.000; random 0.000; blind s0_40 (lower bound) mean 0.0571 -> Gamma <= ~3.63 bits.

## Reference agents

| agent/boards | n | win | mean shots (won) | precision | Gamma_G1 |
|---|---|---|---|---|---|
| greedy_hit/human_boards | 90 | 1.000 | 27.69 | 0.481 | 0.876 |
| greedy_hit/population | 300 | 0.980 | 29.03 | 0.453 | 0.762 |
| greedy_eig/human_boards | 90 | 1.000 | 27.68 | 0.475 | 0.870 |
| greedy_eig/population | 300 | 0.970 | 29.08 | 0.449 | 0.748 |
| random/human_boards | 360 | 0.000 | None | 0.197 | -0.406 |
| random/population | 300 | 0.000 | None | 0.201 | -0.409 |

Posterior: exact enumeration at 88.4% of decision points, importance sampling (min ESS 39124.5) elsewhere.
