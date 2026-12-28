# Round-2 Wordle: same 40 answers — humans by mode, two-stage bootstrap, solvers under both priors

## all40 (40 words)

Humans, mean guesses (failure = 7), day-mean over words: all 3.937, normal 3.941, hard 3.913 (hard-mode share of plays 0.200; plays 4,689,683).

Solvers on the same words (guesses from the 12,972 allowed words): bayes_a 3.500, bayes_b 3.975, consrand_a 4.150, consrand_b 4.821 (a = 2,315-answer-list prior, b = 12,972 allowed-word prior; consrand = mean of 20 seeds).

| agent set | games | agent mean | contrast | est | CI instance-boot | CI two-stage boot |
|---|---|---|---|---|---|---|
| wave1 | 40 | 3.375 | agent − humans_all | -0.562 | [-0.714, -0.402] | [-0.801, -0.314] |
| wave1 | 40 | 3.375 | agent − humans_normal | -0.566 | [-0.721, -0.406] | [-0.803, -0.319] |
| wave1 | 40 | 3.375 | agent − humans_hard | -0.538 | [-0.679, -0.376] | [-0.789, -0.275] |
| wave1 | 40 | 3.375 | agent − bayes_a | -0.125 | [-0.325, +0.075] | [-0.400, +0.150] |
| wave1 | 40 | 3.375 | agent − bayes_b | -0.600 | [-0.950, -0.250] | [-0.950, -0.225] |
| wave1 | 40 | 3.375 | agent − consrand_a | -0.775 | [-0.930, -0.630] | [-1.024, -0.522] |
| wave1 | 40 | 3.375 | agent − consrand_b | -1.446 | [-1.636, -1.280] | [-1.728, -1.165] |
| O | 40 | 3.675 | agent − humans_all | -0.262 | [-0.428, -0.097] | [-0.551, +0.006] |
| O | 40 | 3.675 | agent − humans_normal | -0.266 | [-0.424, -0.107] | [-0.549, -0.000] |
| O | 40 | 3.675 | agent − humans_hard | -0.238 | [-0.421, -0.055] | [-0.544, +0.040] |
| O | 40 | 3.675 | agent − bayes_a | +0.175 | [-0.025, +0.350] | [-0.125, +0.500] |
| O | 40 | 3.675 | agent − bayes_b | -0.300 | [-0.400, -0.200] | [-0.600, +0.000] |
| O | 40 | 3.675 | agent − consrand_a | -0.475 | [-0.597, -0.283] | [-0.766, -0.171] |
| O | 40 | 3.675 | agent − consrand_b | -1.146 | [-1.275, -1.004] | [-1.469, -0.825] |

## post_launch (29 words)

Humans, mean guesses (failure = 7), day-mean over words: all 4.001, normal 4.010, hard 3.964 (hard-mode share of plays 0.200; plays 4,675,755).

Solvers on the same words (guesses from the 12,972 allowed words): bayes_a 3.552, bayes_b 3.931, consrand_a 4.162, consrand_b 4.790 (a = 2,315-answer-list prior, b = 12,972 allowed-word prior; consrand = mean of 20 seeds).

| agent set | games | agent mean | contrast | est | CI instance-boot | CI two-stage boot |
|---|---|---|---|---|---|---|
| wave1 | 29 | 3.483 | agent − humans_all | -0.518 | [-0.689, -0.345] | [-0.806, -0.216] |
| wave1 | 29 | 3.483 | agent − humans_normal | -0.527 | [-0.696, -0.357] | [-0.809, -0.230] |
| wave1 | 29 | 3.483 | agent − humans_hard | -0.481 | [-0.661, -0.292] | [-0.799, -0.154] |
| wave1 | 29 | 3.483 | agent − bayes_a | -0.069 | [-0.296, +0.167] | [-0.393, +0.281] |
| wave1 | 29 | 3.483 | agent − bayes_b | -0.448 | [-0.786, -0.138] | [-0.826, -0.097] |
| wave1 | 29 | 3.483 | agent − consrand_a | -0.679 | [-0.857, -0.523] | [-0.980, -0.375] |
| wave1 | 29 | 3.483 | agent − consrand_b | -1.307 | [-1.448, -1.179] | [-1.598, -0.997] |
| O | 29 | 3.759 | agent − humans_all | -0.242 | [-0.443, -0.107] | [-0.535, +0.038] |
| O | 29 | 3.759 | agent − humans_normal | -0.251 | [-0.442, -0.123] | [-0.537, +0.023] |
| O | 29 | 3.759 | agent − humans_hard | -0.205 | [-0.442, -0.042] | [-0.533, +0.105] |
| O | 29 | 3.759 | agent − bayes_a | +0.207 | [+0.069, +0.357] | [-0.107, +0.567] |
| O | 29 | 3.759 | agent − bayes_b | -0.172 | [-0.464, +0.065] | [-0.536, +0.167] |
| O | 29 | 3.759 | agent − consrand_a | -0.403 | [-0.588, -0.283] | [-0.720, -0.097] |
| O | 29 | 3.759 | agent − consrand_b | -1.031 | [-1.202, -0.900] | [-1.352, -0.688] |

Reading: list knowledge is worth bayes_b − bayes_a = 0.475 guesses per game to an information-greedy solver on these 40 words (consrand: 0.671). Humans (3.937; normal 3.941) are close to the solver WITHOUT list knowledge (bayes_b 3.975); the wave-1 agent (3.375) is close to the solver WITH it (bayes_a 3.500). The agent-minus-human difference is therefore of the size of the value of the prior, and the comparison cannot separate conversion from prior information (feedback channel identical, prior not).

Notes: the human value per word is treated as fixed (≈93k plays per word); both bootstraps are therefore conditional on these 40 words. The two-stage bootstrap additionally resamples the words (games) within each resampled agent instance. Prior knowledge: the wave-1 agent was told the answers come from the original 2021–22 list; bayes_a has that knowledge, bayes_b does not, so bayes_b − bayes_a bounds what list knowledge is worth to an information-greedy solver on these words.
