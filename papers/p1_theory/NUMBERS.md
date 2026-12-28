# NUMBERS.md — provenance of every number in P1 (A Mathematical Theory of Intelligence)

Paths relative to the repository root. "RESULTS" = `exp/RESULTS.md`. These are the subset of the numbers of
the combined manuscript (`paper/NUMBERS.md`, archived) that P1 still contains, plus a few derived by arithmetic
(marked *derived*; one-line Python given). Recompute the Battleship numbers with
`.venv/bin/python papers/p1_theory/scripts/battleship_example.py` (→ `papers/p1_theory/scripts/out/battleship_example.json`,
"BE" below) and the synthetic outputs with `bash exp/run_all.sh`.

## Formalization (Sec. 10; supplement S1)
| number | source |
|---|---|
| Lean v4.38.0-rc2 | `lean/MTI/lean-toolchain` |
| ten Lean files (Theory, Extensions, Adaptive, Guessing, Budget, Additions, Battleship, Alpha, Coding, Circuit) | `lean/MTI/MTI.lean` imports (Basic.lean is an empty stub) |
| 132 audited theorems; 124 for P1 (65 general + 18 `MTI.Battleship.*` + 18 from `Alpha.lean` + 23 `MTI.Coding.*`), 8 `MTI.Circuit.*` (companion P2) | `lean/axioms_output.txt` (`grep -c 'depends on axioms'` = 132; `grep -c Battleship` = 18; `grep -c 'MTI.Coding'` = 23; `grep 'depends on axioms' \| grep -c Circuit` = 8); the 18 Alpha names are the block after `-- Alpha.lean` and the 23 Coding names the block after `-- Coding.lean` in `lean/MTI/Axioms.lean` |
| axioms propext / Classical.choice / Quot.sound or a subset | `lean/axioms_output.txt`, `lean/REPORT.md` |
| Lean names and file:line in Table S1 (supplement.pdf) | `lean/REPORT.md`; checked against `lean/MTI/MTI/*.lean` (Alpha rows: `grep -n '^theorem\|^lemma' lean/MTI/MTI/Alpha.lean`; Coding rows (letter K): `grep -nE '^(theorem\|lemma) ' lean/MTI/MTI/Coding.lean`) |
| counterexample O=∅, B0=1, B1=−1 | `lean/REPORT.md` (T3) |

## Synthetic checks (supplement S2; quoted in Sec. 3, Sec. 4.1 "median channel relevance about 4%" and Sec. 11 "Limitations")
| number | source |
|---|---|
| 100,000 systems; sizes 1..12; Dirichlet 10^U(−1,1); 20% deterministic | RESULTS §5, `exp/synth.py` |
| max ratios 1+2e−16, 1+4e−16, 1, 1+4e−16, 1+4e−16/1+7e−16, 1, 1; 0 violations | `exp/out/synth_checks.json` |
| T2 equality k=0..10 | `exp/out/synth_checks.json` ("T2") |
| 83,564 systems with R>0; Γ*/R max 0.9985, median 0.041 (≈4%), 34% zero | `exp/out/synth_checks.json` ("Gamma_over_L_optimal_policy": n, max, median, frac_zero) |

## Battleship (Sec. 1; Cor. "Battleship ceiling" and Sec. 4.4; Sec. 3.2 (Shannon bits); Sec. 6.1 (strip); supplement S6 (innate knowledge, certificate example))

| number | source |
|---|---|
| Sec. 1: 29 yes/no answers identify the board; 5.1×10^8 boards with lengths 2–5; log2 = 28.9 | BE game.cert N = 512,497,728; *derived* `math.log2(512497728)` = 28.93, ceil = 29 |
| 8×8, four ships of length 2–5, 40 shots / 15 questions; generator prior | BattleshipQA rules (Grand et al. 2026); `exp/p3/README.md` §2; `exp/p3/battleship/bs_core.py` |
| question Λ ≤ 2 (= 2 if both answers occur; Lean has this direction); shot Λ ≤ 2m+1 = 9; first shot Λ ≤ m+1 = 5 (m = 4 ships) | machine-checked: `question_revelation_le_two`, `question_revelation_eq_two`, `shot_revelation_le`, `card_outcome`, `first_shot_revelation_le` (Battleship.lean) |
| log2 9 = 3.17, log2 5 = 2.32, 40 log2 9 + 15 = 141.8 | BE game.log2_9, log2_5, budget_bits |
| 35 multisets L; log2 #boards 21.5–29.2 | BE game.n_multisets, log2_boards_min/max (from `exp/p3/battleship/out/s0_by_L.json` n_configs) |
| s0 = 0.146–0.371, always a central tile (D4/D5/E4/E5) | BE game.s0_min/max; s0_by_L.json argmax |
| control ceiling log2(1/s0) = 1.43–2.78 bits | BE game.ceiling_bits_min/max |
| 9 s0 > 1 for every L (min 9·0.146 = 1.31) | BE game.nine_s0_min |
| (2m+1)^t 2^q s0 ceiling | machine-checked `battleship_ceiling`, `battleship_ceiling_pow` (fixed schedule); adaptive order on paper (Thm tree) |
| innate knowledge of L: R(P0) = log2 35 = 5.13; Γ* = 0, κ = 0 | BE game.innate (R_bits; Gamma_star_bits = −7e−7, i.e. 0 up to the 6-decimal rounding of the stored marginals; exactly 0 because every L's best tile is central and the four central tiles are equivalent under the board symmetries, which leave the generator invariant) |
| strip 1×5, one ship of length 2: s0 = 1/2, s_full = 1, L_c = 2, ceiling 1 bit | BE strip; machine-checked `strip_blind`, `strip_full` |
| question "covers tile 2?": Λ = 2, s* = 1, Γ* = R = 1 | BE strip.question; machine-checked `strip_question` |
| V(L) = min(L/2, 1); 𝓜(2) = 1 (menu {2,4}; menu value, written D(2) in the script) | BE strip.V (LP, max deviation 0), D2; upper bound machine-checked `strip_value_le`; equality for 1 < L < 2 by corner test (paper); 𝓜(2) = 1 not in Lean |
| first shot: Λ = 2; blind value 1/2; s* = 3/4 (tiles 1,2,4,5), 1/2 (tile 3); Γ* = log2(3/2) = 0.585, 0; κ = 0.585 | BE strip.first_shot; machine-checked `strip_shot` |
| certificate example L = {2,3,4,5}: s0 = 0.292 (E4), N = 512,497,728 boards, β = 0.01, s1 = 0.299, certificate 0.035 bits | BE game.cert (s0, N, s1, certificate_bits) |
| peeking channel R = log2(1+β(N−1)) = 22.3 bits; I ≤ β log2 N = 0.29 bits; d(s1‖s0) = 0.00017 bits; log2(1/s0) = 1.78 | BE game.cert (R_peek_bits, I_peek_upper_bits, fano_kl_bits); *derived* `math.log2(1/0.291676)` = 1.777 |

## Companion papers
P1 quotes no results from the companion papers (the Battleship prior marginals in `exp/p3/battleship/out/s0_by_L.json` are an exact enumeration of the published generator, not an empirical result); Sec. 9 ("Why it matters for evaluation") and Sec. 11 give only qualitative pointers. The one exception is Sec. 8 ("Consistency checks and illustrations on engineering families"), which runs reference agents on the engineering families of companion P2 and re-analyses the P2 AI-agent logs; its numbers are traced in the next section. No theorem depends on them.

## Consistency checks and illustrations (Sec. 8; abstract; Fig. "eng-predictions")
All from `exp/eng/predictions/results.json` ("PR" below; regenerate with `.venv/bin/python exp/eng/predictions/report.py`,
which also writes `RESULTS.md`, `out/tables.md` and the two figures, copied unchanged to `papers/p1_theory/figs/`).

| number | source |
|---|---|
| families: logic 16 one-bit queries, airfoil 225 conditions / 62 outcomes / K ≤ 6, hydraulics 163,800 conditions / 16 bins / K ≤ 8, control frequency response 2,988 outcomes | P2 Table "The four families" (`papers/p2_engineering/sec_benchmark.tex`) |
| logic prior 1.72 million functions (1,720,248), s0 = 0.0014 | PR logic.n_table, logic.s0 = 0.001399 |
| airfoil 20 tasks; hydraulics surrogate 7,929 worlds; control 200 held-out plants | PR airfoil.uniform.n_tasks; fluids.N; control_mc.n_truth |
| bound s_K ≤ V(Λ_K): 939 checks = 80 + 840 + 19, 0 violations | PR bound_checks.logic (80/0), airfoil_uniform + airfoil_conditioned (420 + 420 / 0), fluids (19/0); *derived* 80+840+19 = 939 |
| logic V(2^K) = 2^K s0 up to K = 4 | PR logic.V_2K vs logic.ceiling (equal to 3 s.f. for K ≤ 4; 0.088 vs 0.090 at K = 6) |
| ceiling overstates V by up to 1.04 bits; K = 9: V = 0.347 vs 0.716; K = 10: 0.548 vs 1 | PR logic.V_2K[9] = 0.3470, ceiling[9] = 0.7164, V_2K[10] = 0.5485; *derived* `max(log2(ceiling[K]/V_2K[K]))` = 1.044 at K = 9 (K = 10: 0.866). RESULTS.md's "1.06 bits (K = 10)" is info-max's loss against the ceiling, log2(1/0.480), not the ceiling–V gap |
| V-guided agent within 0.01 bits of V for K ≤ 6, within 0.12 bits for K ≤ 16 | PR logic.dr rows policy = goalV, bits_lost_vs_V (max 0.009 for K ≤ 6; overall max 0.115 at K = 9). RESULTS.md's "0.10 bits (all K ≤ 16)" omits K = 9 |
| exact optimum = 2^K s0 for K ≤ 3 | PR logic.sep[K].opt = V for K = 1..3 |
| airfoil V(62) = s_full = 0.794; best single experiment 0.668 = 94% of V(Λ_1) (0.711), Λ_1 ≈ 16.5 | PR airfoil.uniform.s_full = 0.7938, opt1 = 0.6676, V_realized_mean.goal[1] = 0.7114, realized_log2L.goal[1] = 4.04 (2^4.04 = 16.5); *derived* 0.6676/0.7114 = 0.938 |
| hydraulics: one gauge reading converts 27% (info) / 39% (goal) of V(Λ_1) | PR fluids.dr rows K = 1, eff_vs_V_realized (info 0.269, goal 0.393) |
| logic AI condition B at k = 16, raw (posterior-optimal success on the 20 tasks): 0.989 [0.976, 0.996], above V(2^16) = 0.969 | PR logic.ai.B.post_mean[-1] = 0.9887, post_ci[-1] = [0.9759, 0.9960]; post_bound_ok False at k = 15, 16 |
| logic AI condition B at k = 16, control-variate: 0.960 [0.937, 0.994] vs V(2^16) = 0.969; lower CI ≤ V at every k (A and B) | PR logic.ai.B.cv_info[-1], cv_info_ci[-1]; logic.V_2K[16] = 0.9693; logic.ai.{A,B}.cv_bound_ok |
| info-max posterior on the 20 tasks 0.965 vs 0.937 over the prior (K = 16) | PR logic.ai.B.ref_info_tasks[-1] = 0.9653; RESULTS.md Methods ("0.965 on these tasks vs 0.937 over the prior") |
| P1 info-max (lowest-index ties) at logic K = 4: 0.019, Γ = 3.76 bits; 2^4 s0 = 0.022 | PR logic.sep[K=4].info = 0.018988, *derived* `log2(0.018988/0.0013992)` = 3.762; logic.V_2K[4] = 0.02236. RESULTS.md calls info-max "the P2 greedy reference": not exact, since P2's greedy reference breaks ties at random |
| control: r ≈ 11.5 nominal bits per experiment; surrogate 3,000 plants, 1,671 cells after one experiment, s_2 = 1; Γ = 4.3 bits after 57 nominal bits | PR control.rbits_per_K = 11.545, control.N, control.opt2 = 1.0; 1,671 cells: RESULTS.md Methods; control_mc.r_nominal.goal[5] = 56.8; *derived* `log2(0.285/0.014884)` = 4.26 (control_mc.s.goal at K = 5, control_mc.s0_family) |
| logic separation: info-max < V-guided for K = 3..16, by 0.017–0.47 bits; K = 6: 0.063 vs 0.087; info-max < optimum at K = 3 | PR logic.sep[K].goalV_gain_bits (0.019 at K = 3, 0.469 at K = 6, min 0.017 at K = 16), .info, .goalV, .info_strictly_worse_than_opt |
| airfoil goal − info: +0.020, +0.046, +0.005 (K = 1–3), CIs exclude 0, no task worse (uniform prior); tie from K = 4 | PR airfoil.uniform.sep (goal_minus_info, CI, task counts); RESULTS.md airfoil table |
| hydraulics goal − info: +0.049, +0.091, +0.036 (K = 1–3), −0.09, −0.14 (K = 4, 5); leaves ≤ 2 worlds at K ≥ 4 | PR fluids.sep[K].goal_minus_info, goal_minus_info_ci, mean_leaf_size_info |
| control goal − info: +0.015 [−0.025, 0.055] (K = 1); +0.070, +0.115, +0.055, +0.095 (K = 2–5), CIs exclude 0 | PR control_mc.sep[K].goal_minus_info, goal_minus_info_ci |
| myopic goal beaten by info-max at logic K ≥ 7, hydraulics K ≥ 4 | PR logic.sep[K].goal vs .info (K ≥ 7); fluids.sep |
| optimum = goal-directed: logic K ≤ 3 (1e-5), airfoil K = 1 exact, K = 2 within 0.005, hydraulics K = 1 | PR logic.sep.opt vs goal; airfoil.uniform.opt1 = goal (0.668), opt2 = 0.794 vs goal 0.791; fluids.opt1 = 0.2114 = goal |

## Value of r bits (Sec. 6; Prop. "exact cases and a gap"; proofs and numerical checks in supplement S4)
| number | source |
|---|---|
| 2,973 random systems (3,000 drawn; 27 with s0 < 1e-6 skipped); |Θ|,|A| ≤ 7 | `papers/p1_theory/scripts/out/value_bits.json` (stats.instances); script `scripts/value_bits.py`, seed 20261227 |
| 14,865 random channels, 0 violations, largest excess 9e-11 | value_bits.json (channel_checks, channel_violations, channel_max_excess = 8.8e-11) |
| corner test: 2,958 non-borderline cases (838 full, 2,120 not full), 0 disagreements in the "not full ⇒ deviation" direction; in the 838 full cases max deviation 8e-9 (7.8e-9); 15 borderline skipped | value_bits.json (corner_full_cases, corner_notfull_cases, corner_violations, corner_full_maxdev = 7.81e-9, corner_borderline) |
| LP solver tolerances 1e-10 (HiGHS primal/dual feasibility); violations counted above 1e-6 | `scripts/value_bits.py` lines 17, 38 (TOL, linprog options) |
| 12 strict gaps D(k) < V(k) in 11,889 (system, k) pairs; rounding/greedy bound 0 violations | value_bits.json (det_strict_gap, det_checks, rounding_bound_violations, greedy_bound_violations) |
| identification formula error ≤ 1e-15 (uniform and random priors) | value_bits.json (identification_maxerr = 2.2e-16, saeidian_maxerr = 1.1e-16) |
| K4: V(2) = 1, 𝓜(2) = 5/6 (fails w.p. ≥ 1/6) | value_bits.json subset_family (n=4,k=2); machine-checked `subset_gap` |
| 𝓜(b) = 1 − C(n−b,m)/C(n,m) → 1−(1−1/b)^b (menu size b; `k` in the script) | value_bits.json subset_family (D vs D_closed); limit: supplement S4 proof |
| hedge example: s0 = 0.9, V(10/9) = 0.911, R = log2(10/9) = 0.152, Γ* = log2(0.9111/0.9) = 0.018 | value_bits.json hedge; *derived* `math.log2(10/9)`=0.152, `math.log2(0.91111/0.9)`=0.0177 |
| Gaussian location Λ = 1 + 2B/(σ√(2π)) | supplement S8 proof (closed form; Prop. general-theta) |

## Pricing computation (Sec. 9 summary; supplement S7 "Why computation is the open question")
| number | source |
|---|---|
| greedy menu loses at most log2(e/(e−1)) ≈ 0.66 bits against 𝓜(b); under P ≠ NP worst-case loss ≥ log2(1/(1−1/e+δ)) for deterministic uniform agents (Feige 1998) | *derived* `math.log2(math.e/(math.e-1))` = 0.6617; greedy constant c_b ≥ 1−1/e (Thm. value (iv)) |
| turbo codes 1993, LDPC 1962 / rediscovery 1996, polar codes 2009: "four to six decades" after Shannon 1948 | refs.bib (berrou1993turbo, gallager1962ldpc, mackay1996ldpc, arikan2009polar); 1993−1948 = 45, 2009−1948 = 61 |

## α-family (Sec. 5 "Why revealable information? The α-family"; proofs in supplement S3)
Recompute with `.venv/bin/python papers/p1_theory/scripts/alpha_family.py` (seed 20261228, ~1 min; 28 checks, all PASS)
→ `papers/p1_theory/scripts/out/alpha_family.json` ("AF" below). Closed forms: C_α(BEC_β) = (α/(α−1)) log2(1−β+β·2^{(α−1)/α}),
C_α(BSC_p) = 1 + log2((1−p)^α+p^α)/(α−1).

| number | source |
|---|---|
| fogged shot BEC_0.6: C_1 = 0.600, C_2 = 0.640, C_∞ = 0.678 (C_α at α = 1.5, 4, 10: 0.627, 0.660, 0.671, not quoted) | AF battleship.fogged_shot_beta0.6 (closed_form; numeric optimiser agrees to 1e-5) |
| C_1(BEC_0.6) = β = 0.600; C_∞ = log2(1.6) = 0.678 | AF (same); *derived* `math.log2(1.6)` = 0.6781 |
| lying spotter BSC_0.1: C_1 = 0.531, C_∞ = 0.848 | AF battleship.lying_spotter_eps0.1 ("1.0", "inf"); *derived* `math.log2(1.8)` = 0.8480 |
| order reversal at α* ≈ 1.354 | AF battleship.crossover_alpha = 1.3537 |
| fogged shot, 50/50 prior, goal "ship there?": s* = (1+β)/2, Γ* = log2(1+β) = 0.678 > C_1 = 0.600 | AF battleship.fog_identification_gain; machine-checked `revelation_bec`, `bec_shannon_lt_R` |
| noiseless question C_α = 1; deterministic m-outcome experiment C_α = log m; shot ≤ log2 9 | closed form (supp. S3); script checks "noiseless yes/no question", "noiseless 3-outcome shot"; log2 9 from Battleship.lean |
| closed forms agree with numerical maximisation to 1e-5 | script checks "closed form C_alpha matches numeric" (tolerance 1e-5) |
| M-ary erasure, α = 1, β = 1/log2 M: C_∞/C_1 = 2.25, 5.04, 12.0, 27.0 for M = 2^4, 2^8, 2^16, 2^32 (supp. S3) | AF unbounded_family[α=1].rows (C_inf / C_alpha) |
| α-control bound: 34,332 random (system, policy, α) instances, largest violation 5e-32 (supp. S3) | script stdout "alpha-control bound on random systems … over 34332 cases"; AF alpha_bound_worst = 4.93e-32 |
| per-use converse bound (BEC_0.6, σ = 0.5): 0.678, 0.647, 0.617, 0.606, 0.601 at n = 10, 10², 10³, 10⁴, 10⁶ (supp. S3) | AF two_levels.converse_curve (sigma 0.5) |
| 28 checks, all passing (supp. S3) | script stdout (`grep -c '\[PASS\]'` = 28, "FAILS: none") |

## Rates in an uncooperative world (Sec. 7; proofs in supplement S5; abstract and Sec. 1 qualitative)
Scripts in `papers/p1_theory/scripts/rates/` (moved from the development notebook `papers/p4_theory/`), run from that
directory with `.venv/bin/python`; raw outputs in `papers/p1_theory/scripts/rates/results/`, abbreviated R/ below. D* curves are exact lower hulls of a
depth-capped Lagrangian DP (upper bounds up to the cap); D_π, C by Blahut–Arimoto or closed form.

| number | source |
|---|---|
| Battleship cells: q = 0.17 (17 ship tiles in 100); h(q) = 0.658; D*(0.5) = 0.085 vs D_π(0.5) = 0.023; ratio 1/h(q) = 1.52 | R/e3.log last line ("Bernoulli cells q=0.17": H = 0.6577, k=0.5 unc 0.085, coop 0.02295); *derived* `1/0.6577` = 1.520 |
| drift 1 − h(0.17) = 0.342 bits at k = 1; decomposition 1 = 0.342 + 0 + 0 + 0.658 | R/e4.log "(b) noiseless_shot_q0.17" (drift 0.3423, R(D) 0.6578); R/e8.log k=1.00 |
| cells at k = 0.5: price 0.262 = drift 0.171 + garbling 0.079 + mismatch 0.011 | R/e8.log "cells q=0.17 k=0.50" (`e8_cells_strip.py`; closed forms I(θ;H) = k h(q), I(θ;a) = h(kq) − q h(k)) |
| sonar BSC_0.2: C = 0.278, encoder lossless k ≥ 1/C = 3.60 | R/e1.log "p=0.2 C=0.2781 coop lossless needs k>=3.596" |
| BSC_0.2: D* = 0.350 / D_π(kC) = 0.284 at k = 0.5; 0.200 = 0.200 at k = 1; 0.127 / 0.092 at k = 2; D*(4) = 0.035 (0.0347) vs 0 | R/e1.log p=0.2 rows k=0.50, 1.00, 2.00, 4.00 |
| D_na(2) = 0.152, D_na(4) = 0.0810 (BSC_0.2) | R/e1.log p=0.2 D_nonadapt at k=2.00, 4.00 |
| exponents BSC_0.2: adaptive slope 0.8295 vs D(p‖1−p) = 0.8318 (≈0.832); non-adaptive 0.2279 vs Chernoff 0.2231 (≈0.223); factor 3.7 | R/e1.log p=0.2 exponents dict; *derived* `0.8318/0.2231` = 3.73 |
| garbling ≤ 0.011 bits on computed vertices (BSC_0.2) | R/e4_random_anatomy.json anatomy.BSC0.2_uniform.rows max garble = 0.01063 |
| pooling: δ_2 = 0.200 ≥ conv δ(2) = 0.152 ≥ D*(2) = 0.127 | R/e7.log check C |
| exact joint DP, hard budget 2n: V_n/n = 0.200, 0.152, 0.146, 0.141, 0.138, 0.136 (n = 1..6); D*(2) = 0.1273 | R/e2.log bsc0.2 k=2 rows |
| achievability sim (supp. S5): target D*(1.98) = 0.1287; mean 0.1286, sd 0.0031 at n = 10^4; P(d_n ≤ 0.135) = 0.49, 0.67, 0.98 | R/e5.log ("D*(k-eps)= 0.12872", sim n=100/1000/10000 P_le[0.135] = 0.4875, 0.6675, 0.98) |
| erasure M = 4, reveal probability β = ½, k = 1: D* = 0.375, D_π(1) = 0.189, R_π(0.375) = 0.451, slack 0.549 | *derived*: D* = (3/4)(1 − 1/2); `2 - h(0.375) - 0.375*log2(3)` = 0.451; D_π(1) solves `2 - h(D) - D*log2(3) = 1` → 0.1893 |
| boards: zero-error expected shots 3.125 (1×10, ship 3, M = 8), 4.375 (4×4, ship 3, M = 16), 6.078 (1×12, ships 2+3, M = 64 occupancy patterns, uniform); log2 M = 3, 4, 6 | R/e3.log headers ("zero-error expected shots=") |
| 1×12 strip under the generator's uniform prior on 72 labelled placements: 6.042 | R/e8.log (6.0417); `e8_cells_strip.py` |
| boards lossy: 0.315 vs 0.144 (1×10, k = 2); 0.295 vs 0.120 (4×4, k = 3); 0.337 vs 0.210 (1×12, k = 4) | R/e3.log "identify placement" rows |
| group testing: (3−√5)/2 ≈ 0.382 (Ungar 1960); > 0.95 bits/test below density ½ (Aldridge 2019); 1/0.95 ≈ 1.05 | cited abstracts; *derived* `(3-5**.5)/2` = 0.382, `1/0.95` = 1.053 |
| goal-dependent exploration, 1×12 strip (ships 2+3), goal "name a ship tile": k = 1.5: 0.047 / 0.125 / 0.377; k = 2: 0.000 / 0.063 / 0.336 (goal-optimal / greedy infomax / log-loss-optimal = sink-optimal) | R/e3.log strip1x12 rows (g2 opt, infomax, g1-policy); R/e7.log check F (optimal-infomax 0.3766, 0.3355) |
| 4×4 board (ship 3), k = 2: 0.192 / 0.340 / 0.407 | R/e7.log check F (board4x4_ship3 k=2) |
| per-tile map, strip k = 3: optimal 0.164, greedy infomax 0.193 | R/e3.log strip1x12 k=3 g3 (0.1640, 0.1926) |
| M-ary GRV (supp. S5): γ₂ = 0.71, 0.32, 0.12 bits for M = 3, q = 0.1, 0.2, 0.3 | R/e7.log check D |
| curtailed majority p = 0.2: E N = 2.32, 3.63, 4.93, 6.20 (m = 3,5,7,9); min gap D_na − D* on (1,8] = 1.2e−3 | R/e7.log check B |
| repetition channel Λ(P^(k)): noiseless bit 2,2,2,2; BSC_0.2 1.6, 1.6, 1.79, 1.79 | R/e7.log check G |
| erasure example M = 2^30, β = 0.01: R = 23.4 bits, C_1 = 0.3 bits, 100 uses | *derived* `math.log2(1+0.01*(2**30-1))` = 23.36; `0.01*30` = 0.3; `1/0.01` |
| asymmetric binary exponent (supp. S5): slope 0.880 on k ∈ [6,12] vs 0.898 | R/e6.log (slopes '6-12' 0.8797, predicted 0.8978) |
| 900 strategies, 150 random instances, 0 violations, min slack −1.5e−4 (supp. S5) | R/e4.log line (a); `scripts/e4_random_anatomy.py` (150 trials) |
| 31 targeted checks, all pass (AI contribution statement; supp. S5) | R/e7.log (`grep -c '^PASS'` = 31; "FAILS: []") |

## Environment (Reproducibility statement)
| number | source |
|---|---|
| CPython 3.11.18 | `requirements.txt` header / README |

## Reproducibility hash (Reproducibility statement)
| number | source |
|---|---|
| commit dfdc4f8d86f3 (`\repohash` in main.tex) | content commit of the round-4 revision; `git ls-tree -r --name-only dfdc4f8d86f3 lean/MTI/MTI` lists every Lean file named in Sec. 10 (Theory, Extensions, Adaptive, Guessing, Budget, Additions, Battleship, Alpha, Coding, Circuit) and `papers/p1_theory/scripts/rates/` |
