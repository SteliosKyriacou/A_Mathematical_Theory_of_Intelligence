# DIGITAL LOGIC — AI player report

K = 16 queries (1 bit each), G = 8 gates, s0 = 0.001397 (log2 1/s0 = 9.48 bits)
T1 ceiling at full budget: min(1, 2^K s0) = 1.000

| player | games | succ | s [95% CI] | Γ bits | L_used | η | I bits | truth=MAP | design=MAP | consistent | query eff | gates |
|---|---|---|---|---|---|---|---|---|---|---|---|---|

## Reference agents on the same 20 tasks

| agent | K | succ/n | s | Γ | η |
|---|---|---|---|---|---|
| blind | 0 | 0/20 | 0.000 | — | — |
| random | 16 | 17/20 | 0.850 | 9.25 | 0.578 |
| greedy | 16 | 19/20 | 0.950 | 9.41 | 0.588 |

## Reference agents, Monte Carlo over the prior (same K)

| agent | K | n | s [95% CI] | Γ | η |
|---|---|---|---|---|---|
| blind | 0 | 1000 | 0.002 [0.001, 0.007] | 0.52 | — |
| greedy | 16 | 1000 | 0.948 [0.932, 0.960] | 9.41 | 0.588 |
| random | 16 | 1000 | 0.537 [0.506, 0.568] | 8.59 | 0.537 |
