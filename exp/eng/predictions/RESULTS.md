# Predictions tested on the engineering families: diminishing returns and goal-directed vs info-max exploration

ROADMAP Phase A item 4 and Phase B item 3. Offline only: reference agents on the families' own simulators, plus
re-analysis of the existing AI-player logs (no new AI subjects, no requests to live referees). Code, data and
figures are in this directory (`report.py` regenerates everything from `out/*.json`).

**Predictions.**
(1) *Diminishing returns* (P1, Theorem `thm:value`): with experience revealing r worst-case bits, the best
attainable success is V(2^r), the value of a linear program, concave and piecewise linear in L = 2^r, with
V(1) = s0, V(L)/L non-increasing ("one more bit at most doubles success") and V(L) <= min(L s0, s_full); every
policy whose transcript takes Λ values satisfies s <= V(Λ).
(2) *Separation* (P4, THEORY_P4.md Prop. 8(iii)): when only the final design is scored, goal-dependent experiment
selection beats goal-agnostic "learn the world" exploration; info-max can be strictly worse.

## Verdicts

| family | (1) diminishing returns | (2) info-max strictly worse than goal-directed |
|---|---|---|
| logic (exact) | **held**: s_K <= V(Λ_K) in 80/80 checks; V = 2^K s0 only up to K = 4, after which the ceiling min(1, 2^K s0) overstates attainable success by up to 1.06 bits (K = 10); the goal-directed lookahead tracks V within 0.01 bits (K <= 6) and 0.10 bits (all K <= 16) | **held**: at every K = 3..16 info-max is below the goal-directed V-lookahead (by 0.017-0.47 bits; max at K = 6: 0.063 vs 0.087) and at K = 3 below the exact optimum |
| airfoil (exact, 20 tasks) | **held**: 840/840 checks; V(L) = L s0 up to L* ~ 6, then concave, V(62) = s_full; the best single experiment gets 94% of V(Λ_1) (0.668 vs 0.711, Λ_1 ~ 16.5 outcomes) | **held at K = 1-3** (+0.020, +0.046, +0.005; CIs exclude 0; goal >= info on every task under the uniform prior, one task worse at K = 3 under the conditioned prior); tie at K >= 4 (both reach s_full) |
| hydraulics (exact on a 7,929-world surrogate) | **held** (bound 19/19, shape checks pass); large gap between real experiments and V: one gauge reading converts 27% (info) / 39% (goal) of V(Λ_1) and lies 1.5-1.9 bits below V(16) | **held at K = 1-3** (+0.049, +0.091, +0.036; paired CIs exclude 0); reversed at K = 4-5, where leaves hold <= 2 sampled worlds (finite-sample identification regime) and the myopic goal policy loses to info-max |
| control (held-out MC, approximate posterior) | **not testable quantitatively offline**: nominal r = 11.5 bits/test makes the ceiling vacuous (= 1 from K = 1) and Λ is effectively continuous; successes grow with diminishing marginal gains, far below the ceiling (Γ = 4.3 bits after 57 nominal bits) | **held at K = 2-5** (+0.070, +0.115, +0.055, +0.095; CIs exclude 0), not at K = 1 (+0.015 [-0.025, 0.055]) |

Caveat on (2): the theorem compares info-max with the *optimal* goal-directed policy. Our goal-directed agents are
one-step-lookahead heuristics (and, for logic, a lookahead whose value-to-go is the P1 value V). The myopic goal
heuristic is beaten by info-max at larger budgets in logic (K >= 7) and in the saturated surrogate regime of
hydraulics (K >= 4); the theory-guided lookahead (logic) is never beaten. Where computable, the exact optimum
coincides with the goal-directed agent (logic K <= 3 up to 1e-5; airfoil K = 1 exactly and K = 2 up to 0.005; hydraulics K = 1, and K = 2
over the 30 best first experiments).

## Methods

*Policies* (same posterior machinery, same experiment menu, design = posterior-optimal):
info-max = maximise the Shannon entropy of the outcome (= expected information gain about θ for deterministic
experiments; this is the P2 "greedy" reference); goal = maximise the expected posterior-optimal success after the
experiment (ties -> entropy); goal (pure) = same, ties -> lowest index; logic only: goal-V = maximise
Σ_answers (top-2^j posterior mass), j = experiments left, i.e. the identification value V(2^j) as value-to-go;
random = uniformly random distinct experiments. Optimum = exact best adaptive policy (logic K <= 3 by recursion;
airfoil K <= 2 over all 3,920 experiments; hydraulics K = 1 exact, K = 2 over the 30 best first experiments).

*Exactness and CIs.* Logic: exact over the tabulated prior (`logic/out/prior_table.npz`, 1.72 M functions,
s0 = 0.001399); every deterministic policy is evaluated by full recursion over its decision tree (up to 65,526
leaves); random over 200 row orders (MC CI). V(L) for identification = sum of the L largest prior masses.
Airfoil: exact over the 225 worlds per task (uniform and feasibility-conditioned prior); CIs bootstrap over the 20
tasks. Hydraulics: the 163,800-world family is replaced by a uniform sample of 12,000 worlds, conditioned on
feasibility (7,929 worlds, feasibility 0.661 as in `fluids/out/s0.json`), graded against all 36,900 designs, with
1,752 experiments (146 configurations x 12 gauges); exact over this surrogate prior; CIs paired over worlds with
the policy held fixed (Wilson for levels). K >= 3 has mean leaf sizes <= 7 worlds and is flagged. Control: the
in-sample surrogate (3,000 plants of the P2 prior sample, 6,364 grid designs, 86 experiments) is degenerate (one
frequency test splits the plants into 1,671 cells; every policy identifies the plant; s_2 = 1), so the separation
test uses a held-out Monte Carlo: the agents' prior is a pool of 8,000 sampled plants; the posterior weights each
pool plant by exp(-d²/2σ²), d = distance of its predicted quantized outcome to the observed one in quantization
cells, σ = 4 cells (chosen so that mean posterior success ≈ realized success for the random policy on 150 plants;
σ = 1.5 gives posterior 0.72 vs realized 0.26 at K = 6); planning partition 3 dB / 30° / 0.25; true plants = 200
held-out feasible plants; success read from the precomputed success matrix; paired bootstrap CIs.

*V(L).* For 0/1 gains V(L) = max Σ_θ π_θ z_θ s.t. z_θ <= Σ_{a: S(θ,a)=1} m_a, z <= 1, 0 <= m <= 1, Σ m <= L
(max-coverage LP relaxation; equal to P1 eq. (valuelp) to 2e-16 on 100 random systems, `core.check_lp`).
Dominated designs (success set strictly inside one of the 400 best designs') are removed (exact).

*AI players* (pilot logs, conditions A and B). Logic/airfoil: the AI's first k experiments form a valid k-experiment
policy, so the posterior-optimal success after k experiments, averaged over the 20 prior-drawn tasks, estimates its
success at budget k. Because the 20 tasks are easier than average for the reference (info-max posterior 0.965 on
these tasks vs 0.937 over the prior at K = 16), we report the control-variate estimate
AI_k - info_k(same tasks) + info_k(prior) with a paired task bootstrap. Hydraulics: plan values of the AI's
experiment sequences on the surrogate. Control AI curves are not reported (they would use the degenerate in-sample
surrogate).

## Key numbers

**Logic.** V(2^K) vs ceiling min(1, 2^K s0): equal to K = 4; 0.088 vs 0.090 (K = 6), 0.223 vs 0.358 (K = 8),
0.548 vs 1 (K = 10), 0.969 vs 1 (K = 16). Bits lost to V by info-max: 0.24, 0.48, 0.22, 0.19, 0.11, 0.05 at
K = 4, 6, 8, 10, 12, 16; by goal-V: 0.00, 0.01, 0.10, 0.06, 0.08, 0.03. Exact optimum = V(2^K) = 2^K s0 for K <= 3.
Shape: s_K/2^K non-increasing for every policy (0 violations); s concave in Λ for goal, goal-V and V, one 2%
violation for info-max. AI (control-variate, success at k = 16): A 0.646 [0.508, 0.776], B 0.960 [0.937, 0.994]
(<= V(2^16) = 0.969; the lower CI is <= V at every k for both conditions). Paired AI minus info-max on the same
tasks: B +0.065 [0.005, 0.144] at k = 12 and +0.023 [0.000, 0.058] at k = 16; A -0.29 [-0.43, -0.16] at k = 16.

**Airfoil.** Uniform prior: s0 = 0.092, s_full = 0.794 = V(62); min(1, 62 s0) = 1, so the ceiling overstates
attainable success by 0.33 bits at one experiment. Exact s*_1 = 0.668, s*_2 = 0.794 (= s_full).
AI (control-variate): A 0.591 / 0.703, B 0.582 / 0.631 after 1 / 2 experiments (info-max 0.648 / 0.745); the players
stop after 2.6 (A) and 2.2 (B) of the 6 allowed experiments, so their curves are flat thereafter.

**Hydraulics surrogate.** V(1, 2, 4, 8, 16, 256) = 0.089, 0.173, 0.303, 0.463, 0.616, 0.986 (nearly linear to L = 2,
then concave), while one gauge reading (Λ ≈ 11-15 realized outcomes) reaches 0.211 (goal, = exact optimum) and
0.162 (info). On the real 163,800-world family the P2 info-greedy ladder is 0.10, 0.20, 0.40, 0.55, 0.60, 0.90, 0.95,
1.00 at K = 1..8 (20 tasks, `fluids/out/ladder.json`).

**Control.** Held-out success info / goal / random at K = 1..5: 0.080/0.095/0.055, 0.130/0.200/0.095,
0.130/0.245/0.170, 0.195/0.250/0.210, 0.190/0.285/0.255. The approximate posterior is over-confident under
info-max (posterior-expected 0.56 vs realized 0.19 at K = 5; goal 0.51 vs 0.29), so the posterior-expected
comparison reverses at K = 5 (-0.055 [-0.085, -0.027]); we take realized held-out success as primary. P2's particle
agents (continuous prior, 30 plants): info-greedy 0.13, 0.33, 0.67, 0.73, 0.80 at K = 1, 2, 3, 4, 6.

## Files
`core.py` (finite-problem machinery, exact tree evaluation, V(L) LP + check), `run_logic.py`, `run_airfoil.py`,
`build_fluids.py` + `run_finite.py fluids`, `build_control.py` + `run_finite.py control` (in-sample surrogate),
`run_control_mc.py`, `ai_airfoil.py`, `ai_refs.py`, `report.py` -> `results.json`, `out/tables.md`,
`fig_diminishing.pdf`, `fig_separation.pdf`; LaTeX draft for P1: `predictions_draft.tex`. Surrogate matrices are
rebuilt into `cache/` (git-ignored) by the build scripts.

## Full tables
### Logic (exact over the tabulated prior; s0 = 0.00140; 1720248 functions)

| K | ceiling min(1,2^K s0) | V(2^K) (LP) | info-max | goal (myopic) | goal (V-lookahead) | random [95% CI] | optimum | log2(goalV/info) |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.0028 | 0.0028 | 0.0028 | 0.0028 | 0.0028 | 0.0028 [0.0028, 0.0028] | 0.0028 | +0.000 |
| 2 | 0.0056 | 0.0056 | 0.0056 | 0.0056 | 0.0056 | 0.0056 [0.0056, 0.0056] | 0.0056 | +0.001 |
| 3 | 0.011 | 0.011 | 0.011 | 0.011 | 0.011 | 0.011 [0.011, 0.011] | 0.011 | +0.019 |
| 4 | 0.022 | 0.022 | 0.019 | 0.022 | 0.022 | 0.020 [0.020, 0.020] | – | +0.236 |
| 5 | 0.045 | 0.045 | 0.035 | 0.040 | 0.045 | 0.033 [0.033, 0.033] | – | +0.337 |
| 6 | 0.090 | 0.088 | 0.063 | 0.067 | 0.087 | 0.053 [0.052, 0.053] | – | +0.469 |
| 7 | 0.179 | 0.143 | 0.111 | 0.109 | 0.142 | 0.081 [0.080, 0.082] | – | +0.365 |
| 8 | 0.358 | 0.223 | 0.191 | 0.178 | 0.208 | 0.120 [0.119, 0.122] | – | +0.122 |
| 9 | 0.716 | 0.347 | 0.307 | 0.293 | 0.321 | 0.170 [0.168, 0.172] | – | +0.063 |
| 10 | 1.000 | 0.548 | 0.480 | 0.462 | 0.525 | 0.227 [0.223, 0.230] | – | +0.129 |
| 11 | 1.000 | 0.713 | 0.655 | 0.619 | 0.676 | 0.286 [0.282, 0.290] | – | +0.044 |
| 12 | 1.000 | 0.797 | 0.736 | 0.717 | 0.756 | 0.346 [0.341, 0.351] | – | +0.037 |
| 13 | 1.000 | 0.859 | 0.805 | 0.790 | 0.826 | 0.402 [0.396, 0.408] | – | +0.037 |
| 14 | 1.000 | 0.911 | 0.864 | 0.854 | 0.887 | 0.456 [0.450, 0.462] | – | +0.037 |
| 15 | 1.000 | 0.954 | 0.907 | 0.898 | 0.926 | 0.509 [0.503, 0.515] | – | +0.031 |
| 16 | 1.000 | 0.969 | 0.937 | 0.929 | 0.948 | 0.557 [0.551, 0.564] | – | +0.017 |

AI condition A (20 games, 13 realized successes): truncated-posterior success after k queries: k=2: 0.004 [0.0029, 0.0044], k=4: 0.012 [0.008, 0.017], k=6: 0.044 [0.022, 0.076], k=8: 0.103 [0.059, 0.153], k=10: 0.273 [0.148, 0.413], k=12: 0.456 [0.306, 0.610], k=14: 0.557 [0.365, 0.742], k=16: 0.674 [0.523, 0.816]

AI condition B (20 games, 20 realized successes): truncated-posterior success after k queries: k=2: 0.006 [0.0056, 0.0056], k=4: 0.022 [0.018, 0.025], k=6: 0.069 [0.050, 0.089], k=8: 0.199 [0.148, 0.256], k=10: 0.544 [0.466, 0.624], k=12: 0.856 [0.771, 0.924], k=14: 0.941 [0.887, 0.983], k=16: 0.989 [0.976, 0.996]

### Airfoil, uniform prior (exact per task, mean of 20 tasks; s0 = 0.092, s_full = 0.794; bound checks s_K <= V(Lambda_K): 0 violations of 420)

| K | V(62^K) | info-max | goal | goal (pure) | random [task CI] | optimum | goal-info [95% CI] (tasks +/-) | info-random [95% CI] |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.794 | 0.648 | 0.668 | 0.668 | 0.608 [0.581, 0.631] | 0.668 | +0.020 [0.012, 0.030] (19/0) | +0.039 [0.032, 0.046] |
| 2 | 0.794 | 0.745 | 0.791 | 0.791 | 0.677 [0.647, 0.703] | 0.794 | +0.046 [0.032, 0.065] (20/0) | +0.068 [0.054, 0.081] |
| 3 | 0.794 | 0.789 | 0.794 | 0.794 | 0.718 [0.687, 0.748] | – | +0.005 [0.0031, 0.0067] (15/0) | +0.071 [0.059, 0.083] |
| 4 | 0.794 | 0.794 | 0.794 | 0.794 | 0.745 [0.712, 0.775] | – | +0.000 [0.0000, 0.0000] (0/0) | +0.049 [0.039, 0.060] |
| 5 | 0.794 | 0.794 | 0.794 | 0.794 | 0.762 [0.730, 0.792] | – | +0.000 [0.0000, 0.0000] (0/0) | +0.032 [0.024, 0.041] |
| 6 | 0.794 | 0.794 | 0.794 | 0.794 | 0.773 [0.741, 0.803] | – | +0.000 [0.0000, 0.0000] (0/0) | +0.021 [0.014, 0.028] |

### Airfoil, conditioned prior (exact per task, mean of 20 tasks; s0 = 0.115, s_full = 1.000; bound checks s_K <= V(Lambda_K): 0 violations of 420)

| K | V(62^K) | info-max | goal | goal (pure) | random [task CI] | optimum | goal-info [95% CI] (tasks +/-) | info-random [95% CI] |
|---|---|---|---|---|---|---|---|---|
| 1 | 1.000 | 0.816 | 0.842 | 0.842 | 0.764 [0.739, 0.790] | 0.842 | +0.026 [0.015, 0.040] (20/0) | +0.052 [0.041, 0.060] |
| 2 | 1.000 | 0.944 | 0.995 | 0.995 | 0.853 [0.831, 0.873] | 1.000 | +0.052 [0.034, 0.074] (20/0) | +0.091 [0.079, 0.102] |
| 3 | 1.000 | 0.996 | 1.000 | 1.000 | 0.903 [0.884, 0.920] | – | +0.004 [0.0008, 0.0069] (5/1) | +0.093 [0.078, 0.110] |
| 4 | 1.000 | 1.000 | 1.000 | 1.000 | 0.937 [0.921, 0.951] | – | +0.000 [0.0000, 0.0000] (2/0) | +0.063 [0.049, 0.079] |
| 5 | 1.000 | 1.000 | 1.000 | 1.000 | 0.959 [0.945, 0.970] | – | +0.000 [0.0000, 0.0000] (2/0) | +0.041 [0.030, 0.055] |
| 6 | 1.000 | 1.000 | 1.000 | 1.000 | 0.973 [0.962, 0.982] | – | +0.000 [0.0000, 0.0000] (0/0) | +0.027 [0.018, 0.038] |

Airfoil AI condition A (20 games, 10 successes, mean 2.6 queries): truncated-posterior success k=0: 0.092 [0.087, 0.095], k=1: 0.603 [0.526, 0.659], k=2: 0.658 [0.569, 0.735], k=3: 0.623 [0.532, 0.704], k=4: 0.623 [0.532, 0.704]

Airfoil AI condition B (20 games, 13 successes, mean 2.2 queries): truncated-posterior success k=0: 0.092 [0.087, 0.095], k=1: 0.594 [0.562, 0.626], k=2: 0.586 [0.525, 0.640], k=3: 0.549 [0.455, 0.625], k=4: 0.549 [0.455, 0.625]

### Hydraulics surrogate (exact over N = 7929 feasibility-conditioned worlds; s0 = 0.089)

| K | mean leaf size (info) | info-max [Wilson] | goal | goal (pure) | random [MC CI] | optimum | goal-info [paired 95% CI] |
|---|---|---|---|---|---|---|---|
| 1 | 529 | 0.162 [0.154, 0.170] | 0.211 | 0.211 | 0.118 [0.115, 0.121] | 0.211 | +0.049 [0.038, 0.061] |
| 2 | 47 | 0.242 [0.233, 0.251] | 0.333 | 0.333 | 0.149 [0.144, 0.153] | 0.333 (lower bd) | +0.091 [0.078, 0.104] |
| 3 | 7 | 0.445 [0.434, 0.456] | 0.482 | 0.481 | 0.183 [0.176, 0.190] | – | +0.036 [0.022, 0.051] |
| 4 | 2 | 0.738 [0.728, 0.748] | 0.646 | 0.644 | 0.227 [0.218, 0.236] | – | -0.092 [-0.106, -0.078] |
| 5 | 1 | 0.940 [0.934, 0.945] | 0.799 | 0.797 | 0.286 [0.272, 0.300] | – | -0.141 [-0.151, -0.131] |

V(L) on the surrogate: V(1) = 0.089, V(2) = 0.173, V(4) = 0.303, V(8) = 0.463, V(11) = 0.538, V(15) = 0.603, V(16) = 0.616, V(32) = 0.740, V(64) = 0.857, V(98) = 0.911, V(101) = 0.914, V(128) = 0.936, V(168) = 0.958, V(256) = 0.986, V(439) = 1.000, V(498) = 1.000, V(512) = 1.000, V(1024) = 1.000, V(1093) = 1.000, V(1206) = 1.000, V(1464) = 1.000, V(1997) = 1.000, V(2048) = 1.000, V(2954) = 1.000, V(3933) = 1.000, V(6682) = 1.000, V(7929) = 1.000

### Control, held-out Monte Carlo (200 true plants, pool 8000, kernel 4.0 cells)

| K | info-max s [Wilson] | goal s | random s | goal-info [95% CI] | info-random [95% CI] | posterior-expected: info / goal / random | goal-info (post.) [95% CI] |
|---|---|---|---|---|---|---|---|
| 1 | 0.080 [0.050, 0.126] | 0.095 | 0.055 | +0.015 [-0.025, 0.055] | +0.025 [-0.015, 0.065] | 0.060 / 0.067 / 0.039 | +0.007 [0.003, 0.011] |
| 2 | 0.130 [0.090, 0.184] | 0.200 | 0.095 | +0.070 [0.005, 0.135] | +0.035 [-0.020, 0.085] | 0.129 / 0.138 / 0.079 | +0.010 [0.000, 0.019] |
| 3 | 0.130 [0.090, 0.184] | 0.245 | 0.170 | +0.115 [0.055, 0.175] | -0.040 [-0.105, 0.025] | 0.236 / 0.260 / 0.125 | +0.024 [0.006, 0.042] |
| 4 | 0.195 [0.146, 0.255] | 0.250 | 0.210 | +0.055 [0.005, 0.105] | -0.015 [-0.085, 0.055] | 0.416 / 0.392 / 0.184 | -0.024 [-0.048, 0.001] |
| 5 | 0.190 [0.142, 0.250] | 0.285 | 0.255 | +0.095 [0.045, 0.150] | -0.065 [-0.140, 0.010] | 0.560 / 0.505 / 0.247 | -0.055 [-0.085, -0.027] |

Control in-sample surrogate (N = 3000 plants): info = goal = goal(pure) at every K (s_1 = 0.627, s_2 = 1.000); mean leaf size after one experiment 1.8 plants, i.e. the surrogate is identification-saturated and not used for the separation test.
