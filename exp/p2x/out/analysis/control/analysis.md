# Control family — analysis

s0 = 0.0149 (95% CI 0.0116–0.0192); log2(1/s0) = 6.07 bits; |O_freq| = 2988 (11.54 bits), |O_step| = 243 (7.92 bits); K = 10.

| agent | set | K | n | s | 95% CI | Γ (bits) | L_used (bits) | η | nominal ceiling (descriptive) | spec failures |
|---|---|---|---|---|---|---|---|---|---|---|

## AI players (official tasks c01–c20; test* excluded)

| player | tasks | s | 95% CI | Γ (bits) | L_used | η | mean queries | nominal ceiling (descriptive) | spec failures |
|---|---|---|---|---|---|---|---|---|---|
| c1aA1 | 5 | 0.000 | 0.000–0.434 | −∞ | 31.0 | – | 3.0 | 1.000 | {'overshoot': 3, 'settling': 5, 'gain_margin': 2, 'phase_margin': 2} |
| c1aA2 | 5 | 0.000 | 0.000–0.434 | −∞ | 34.6 | – | 3.0 | 1.000 | {'overshoot': 5, 'settling': 5, 'gain_margin': 3, 'phase_margin': 4} |
| c1aA3 | 5 | 0.000 | 0.000–0.434 | −∞ | 31.0 | – | 3.0 | 1.000 | {'settling': 5, 'overshoot': 2, 'gain_margin': 1, 'phase_margin': 1} |
| c1aA4 | 5 | 0.000 | 0.000–0.434 | −∞ | 31.0 | – | 3.0 | 1.000 | {'overshoot': 4, 'settling': 5, 'phase_margin': 2, 'gain_margin': 1} |
| c1aB1 | 10 | 0.000 | 0.000–0.278 | −∞ | 34.6 | – | 3.0 | 1.000 | {'settling': 10, 'overshoot': 6, 'gain_margin': 3, 'phase_margin': 4} |
| c1aB2 | 10 | 0.000 | 0.000–0.278 | −∞ | 34.6 | – | 3.0 | 1.000 | {'settling': 10, 'overshoot': 7, 'gain_margin': 4, 'phase_margin': 4} |
| c1bA1 | 5 | 0.000 | 0.000–0.434 | −∞ | 23.1 | – | 2.0 | 1.000 | {'overshoot': 3, 'settling': 5, 'gain_margin': 2, 'phase_margin': 3} |
| c1bA2 | 5 | 0.000 | 0.000–0.434 | −∞ | 23.1 | – | 2.0 | 1.000 | {'overshoot': 4, 'settling': 5, 'gain_margin': 3, 'phase_margin': 4} |
| c1bA3 | 5 | 0.000 | 0.000–0.434 | −∞ | 23.1 | – | 2.0 | 1.000 | {'settling': 5, 'overshoot': 3, 'gain_margin': 3, 'phase_margin': 2} |
| c1bA4 | 5 | 0.000 | 0.000–0.434 | −∞ | 19.5 | – | 2.0 | 1.000 | {'overshoot': 4, 'settling': 5, 'phase_margin': 2, 'gain_margin': 1} |
| c1bB1 | 10 | 0.000 | 0.000–0.278 | −∞ | 23.1 | – | 2.0 | 1.000 | {'overshoot': 9, 'settling': 10, 'gain_margin': 6, 'phase_margin': 9} |
| c1bB2 | 10 | 0.000 | 0.000–0.278 | −∞ | 23.1 | – | 2.0 | 1.000 | {'settling': 10, 'overshoot': 7, 'gain_margin': 4, 'phase_margin': 4} |
| c2aA1 | 5 | 0.000 | 0.000–0.434 | −∞ | 32.5 | – | 3.0 | 1.000 | {'settling': 5, 'gain_margin': 1} |
| c2aA2 | 5 | 0.000 | 0.000–0.434 | −∞ | 34.6 | – | 3.0 | 1.000 | {'settling': 5, 'overshoot': 2, 'gain_margin': 1, 'phase_margin': 1} |
| c2aA3 | 5 | 0.000 | 0.000–0.434 | −∞ | 34.6 | – | 3.0 | 1.000 | {'settling': 5, 'overshoot': 1} |
| c2aA4 | 5 | 0.400 | 0.118–0.769 | 4.75 | 33.9 | 0.140 | 3.0 | 1.000 | {'settling': 3} |
| c2aB1 | 10 | 0.600 | 0.313–0.832 | 5.33 | 34.6 | 0.154 | 3.0 | 1.000 | {'settling': 4} |
| c2aB2 | 10 | 0.700 | 0.397–0.892 | 5.56 | 34.3 | 0.162 | 3.0 | 1.000 | {'settling': 3} |
| c2bA1 | 5 | 0.000 | 0.000–0.434 | −∞ | 23.1 | – | 2.0 | 1.000 | {'settling': 5, 'gain_margin': 1, 'overshoot': 1} |
| c2bA2 | 5 | 0.200 | 0.036–0.624 | 3.75 | 23.1 | 0.162 | 2.0 | 1.000 | {'settling': 4, 'overshoot': 1, 'gain_margin': 1, 'phase_margin': 1} |
| c2bA3 | 5 | 0.200 | 0.036–0.624 | 3.75 | 20.2 | 0.186 | 2.0 | 1.000 | {'settling': 4, 'overshoot': 2, 'gain_margin': 1, 'phase_margin': 1} |
| c2bA4 | 5 | 0.000 | 0.000–0.434 | −∞ | 23.1 | – | 2.0 | 1.000 | {'settling': 4, 'overshoot': 1} |
| c2bB1 | 10 | 0.200 | 0.057–0.510 | 3.75 | 23.1 | 0.162 | 2.0 | 1.000 | {'settling': 8, 'overshoot': 1, 'phase_margin': 1} |
| c2bB2 | 10 | 0.100 | 0.018–0.404 | 2.75 | 23.1 | 0.119 | 2.0 | 1.000 | {'settling': 9, 'overshoot': 4, 'gain_margin': 5, 'phase_margin': 3} |
| c3aA1 | 5 | 0.800 | 0.376–0.964 | 5.75 | 34.6 | 0.166 | 3.0 | 1.000 | {'settling': 1} |
| c3aA2 | 5 | 0.600 | 0.231–0.882 | 5.33 | 34.6 | 0.154 | 3.0 | 1.000 | {'settling': 2, 'phase_margin': 1} |
| c3aA3 | 5 | 0.600 | 0.231–0.882 | 5.33 | 34.6 | 0.154 | 3.0 | 1.000 | {'settling': 1, 'overshoot': 1} |
| c3aA4 | 5 | 0.600 | 0.231–0.882 | 5.33 | 34.6 | 0.154 | 3.0 | 1.000 | {'phase_margin': 1, 'settling': 1} |
| c3aB1 | 10 | 0.900 | 0.596–0.982 | 5.92 | 34.6 | 0.171 | 3.0 | 1.000 | {'settling': 1} |
| c3aB2 | 10 | 0.800 | 0.490–0.943 | 5.75 | 33.2 | 0.173 | 3.0 | 1.000 | {'overshoot': 1, 'settling': 1} |
| c3bA1 | 5 | 0.200 | 0.036–0.624 | 3.75 | 23.1 | 0.162 | 2.0 | 1.000 | {'settling': 4} |
| c3bA2 | 5 | 0.400 | 0.118–0.769 | 4.75 | 23.1 | 0.206 | 2.0 | 1.000 | {'settling': 3, 'overshoot': 2, 'gain_margin': 1, 'phase_margin': 2} |
| c3bA3 | 5 | 0.400 | 0.118–0.769 | 4.75 | 23.1 | 0.206 | 2.0 | 1.000 | {'gain_margin': 2, 'overshoot': 2, 'settling': 1, 'phase_margin': 1} |
| c3bA4 | 5 | 0.600 | 0.231–0.882 | 5.33 | 23.1 | 0.231 | 2.0 | 1.000 | {'overshoot': 2, 'settling': 2, 'gain_margin': 2, 'phase_margin': 1} |
| c3bB1 | 10 | 0.800 | 0.490–0.943 | 5.75 | 23.1 | 0.249 | 2.0 | 1.000 | {'settling': 1, 'overshoot': 1, 'phase_margin': 1} |
| c3bB2 | 10 | 0.700 | 0.397–0.892 | 5.56 | 23.1 | 0.241 | 2.0 | 1.000 | {'overshoot': 1, 'settling': 2, 'gain_margin': 1, 'phase_margin': 1} |
| c4aA1 | 5 | 0.600 | 0.231–0.882 | 5.33 | 34.6 | 0.154 | 3.0 | 1.000 | {'settling': 2} |
| c4aA2 | 5 | 0.800 | 0.376–0.964 | 5.75 | 34.6 | 0.166 | 3.0 | 1.000 | {'phase_margin': 1} |
| c4aA3 | 5 | 0.800 | 0.376–0.964 | 5.75 | 32.5 | 0.177 | 3.0 | 1.000 | {'settling': 1} |
| c4aA4 | 5 | 0.600 | 0.231–0.882 | 5.33 | 33.2 | 0.161 | 3.0 | 1.000 | {'gain_margin': 1, 'settling': 1} |
| c4aB1 | 10 | 0.900 | 0.596–0.982 | 5.92 | 34.3 | 0.173 | 3.0 | 1.000 | {'phase_margin': 1} |
| c4aB2 | 10 | 1.000 | 0.722–1.000 | 6.07 | 34.6 | 0.175 | 3.0 | 1.000 | {} |
| c4bA1 | 5 | 0.200 | 0.036–0.624 | 3.75 | 23.1 | 0.162 | 2.0 | 1.000 | {'settling': 4} |
| c4bA2 | 5 | 0.800 | 0.376–0.964 | 5.75 | 23.1 | 0.249 | 2.0 | 1.000 | {'phase_margin': 1} |
| c4bA3 | 5 | 0.800 | 0.376–0.964 | 5.75 | 23.1 | 0.249 | 2.0 | 1.000 | {'settling': 1} |
| c4bA4 | 5 | 0.400 | 0.118–0.769 | 4.75 | 23.1 | 0.206 | 2.0 | 1.000 | {'overshoot': 1, 'settling': 3, 'gain_margin': 1} |
| c4bB1 | 10 | 0.900 | 0.596–0.982 | 5.92 | 23.1 | 0.256 | 2.0 | 1.000 | {'phase_margin': 1} |
| c4bB2 | 10 | 0.600 | 0.313–0.832 | 5.33 | 23.1 | 0.231 | 2.0 | 1.000 | {'settling': 3, 'overshoot': 1, 'gain_margin': 1, 'phase_margin': 1} |
| c5aA1 | 5 | 0.800 | 0.376–0.964 | 5.75 | 34.6 | 0.166 | 3.0 | 1.000 | {'settling': 1} |
| c5aA2 | 5 | 0.600 | 0.231–0.882 | 5.33 | 34.6 | 0.154 | 3.0 | 1.000 | {'settling': 1, 'overshoot': 1} |
| c5aA3 | 5 | 0.800 | 0.376–0.964 | 5.75 | 34.6 | 0.166 | 3.0 | 1.000 | {'overshoot': 1, 'settling': 1} |
| c5aA4 | 5 | 0.200 | 0.036–0.624 | 3.75 | 34.6 | 0.108 | 3.0 | 1.000 | {'overshoot': 2, 'settling': 3} |
| c5aB1 | 10 | 1.000 | 0.722–1.000 | 6.07 | 34.6 | 0.175 | 3.0 | 1.000 | {} |
| c5aB2 | 10 | 0.900 | 0.596–0.982 | 5.92 | 33.2 | 0.178 | 3.0 | 1.000 | {'overshoot': 1} |
| c5bA1 | 5 | 0.400 | 0.118–0.769 | 4.75 | 23.1 | 0.206 | 2.0 | 1.000 | {'settling': 1, 'overshoot': 2} |
| c5bA2 | 5 | 0.400 | 0.118–0.769 | 4.75 | 23.1 | 0.206 | 2.0 | 1.000 | {'overshoot': 2, 'settling': 2} |
| c5bA3 | 5 | 0.400 | 0.118–0.769 | 4.75 | 23.1 | 0.206 | 2.0 | 1.000 | {'overshoot': 2, 'settling': 2} |
| c5bA4 | 5 | 0.400 | 0.118–0.769 | 4.75 | 20.2 | 0.235 | 2.0 | 1.000 | {'settling': 3, 'overshoot': 1} |
| c5bB1 | 10 | 0.600 | 0.313–0.832 | 5.33 | 23.1 | 0.231 | 2.0 | 1.000 | {'settling': 3, 'overshoot': 1, 'phase_margin': 1} |
| c5bB2 | 10 | 0.700 | 0.397–0.892 | 5.56 | 23.1 | 0.241 | 2.0 | 1.000 | {'settling': 1, 'overshoot': 1, 'gain_margin': 1, 'phase_margin': 1} |
