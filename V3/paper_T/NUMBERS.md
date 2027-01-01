# Paper T — provenance of every number

Every number in `main.tex` (all `sec_*.tex`, `tab_*.tex`) and `supplement.tex` is listed with its source.
Abbreviations:
* **CC** = `V3/theory/scripts/out/core_checks.json` (script `core_checks.py`)
* **DR** = `V3/theory/scripts/out/dual_role.json` (`dual_role.py`)
* **AC** = `V3/theory/scripts/out/anatomy_compute.json` (`anatomy_compute.py`)
* **MS** = `V3/theory/scripts/out/measurement.json` (`measurement.py`; 4×4 Battleship testbed, ships 3+2, K = 2, ε = 0.2)
* **BX** = `theory/interp/out/battleship_exact.json` (`theory/interp/battleship_interp.py`; mini-Battleship 5×5)
* **RC** = `theory/interp/out/random_checks.json` (`theory/interp/random_checks.py`)
* **EE** = `V3/paper_T/scripts/out/engineering_example.json` (`V3/paper_T/scripts/engineering_example.py`, exact)
* **LC** = `V3/paper_T/scripts/out/lean_coverage.json` (`lean_coverage.py`) and `lean/axioms_output.txt`
* **P1N:row** = the row of `papers/p1_theory/NUMBERS.md` that traces the number to its script/output
  (Battleship enumeration `papers/p1_theory/scripts/battleship_example.py`; value LP `scripts/value_bits.py`;
  α-family `scripts/alpha_family.py`; rates `scripts/rates/e1–e8*.py`, logs in `scripts/rates/results/`)
* **P4N:row** = the row of `papers/p4_compute/NUMBERS.md` (scripts in `papers/p4_compute/scripts/`, outputs in `results/`)
* *arith* = closed-form arithmetic shown inline.

Tables 2 (mini-Battleship), 3 (engineering), 4 (coverage) and 5 (Lean) are rendered by
`scripts/make_tables.py` / `scripts/lean_coverage.py` directly from BX, EE, MS and LC; no hand-typed numbers.

## Front matter, §1–§2
| number | source |
|---|---|
| title, author block, competing interest (Saisho.ai) | author instructions |
| §1 headline sentence | author decision (verbatim) |

## §3 Control and its ceiling
| number | source |
|---|---|
| log2 9 = 3.17, log2 5 = 2.32, 40·log2 9 + 15 = 141.8 | P1N:34; *arith* 40·3.1699+15 = 141.80 |
| board uncertainty 21.5–29.2 bits | P1N:35 |
| s0 = 0.146–0.371; ceiling log2(1/s0) = 1.43–2.78 | P1N:36, P1N:37 |
| M = 512,497,728 boards, β = 0.01: R = 22.3, I ≤ 0.29 | P1N:46 |

## §4 Why these quantities
| number | source |
|---|---|
| Theorem 4.1 necessity examples | CC `uniq_*` (F(1,½)=1; ratio−1 violates A1; a·log s − log s0 fails A3; failure measure infinite at s=1, s0=½, R=1) |
| C1(BSC0.1)=0.531, C∞(BSC0.1)=0.848; C1(BEC0.6)=0.600, C2=0.640, C∞=0.678 | P1N:106, P1N:108 |
| α* ≈ 1.354 | P1N:109 |
| three-world channel Λ = 1.5, flagged mixtures ≥ 1.75 | `theory/alpha_family.md` §7 (TV count); *arith* Λ = 3·½ = 1.5 |
| fogged shot s* = (1+β)/2, Γ* = log2 1.6 = 0.678 | *arith* |
| supplement S2: C∞/C1 = 2.25, 5.04, 12.0, 27.0; 34,332 instances, max violation 5e−32; n-sequence 0.678…0.601 | P1N:113 and `papers/p1_theory/scripts/out/alpha_family.json` (28 checks) |

## §5 Decomposition
| number | source |
|---|---|
| L_dec example (0.6,0.4)/(0.4,0.6): log2 1.5 = 0.585 | *arith*; Lean `Decomp.negative_decision_loss` |
| refuted "iff" example s_q = s = 0.5 | *arith* ½(0.4+0.6) = ½(0.6+0.4) = 0.5 |
| κ < 0 in 55% of instances; L_int(K) > L_int(0) in 59% | CC `zero_budget_kappa_can_be_negative` frac 0.5508 (20,000 trials); CC `wrong_prior_Lint_not_monotone_in_K` frac 0.5937 (3,000 trials) |
| S3: example L_int(K) = 0, 0.026, 0.005, 0.018, 0.005, 0.009 | CC `wrong_prior_Lint_not_monotone_in_K.example.L_int` |
| strip per-shot charge 0.415 bits, s = s* = 0.75 | DR `dual_G1_per_shot_split_is_not_a_decomposition` (0.41504 = log2 4/3) |
| 3×3: s* = 0.637; δ = (0.496, 0.961, 0); decision noise 0.648; s0^OL = 0.546, Λ = 7 | DR `dual_identity_sum_delta_eq_log_sstar_over_s` rows wrong_prior, bayes+noise; DR `dual_sequential_ceiling…` |
| 3×3 per-shot charge 0.81 bits; identity error < 1e−9; static reduction 3e−16; 8 agents; 6 static rows | `V3/theory/THEOREMS.md` §5.6 (dual_role.py run log); DR rows (8 agents), `dual_static_reduction…` max_err 2.98e−16, 6 rows |

## §6 Knowledge
| number | source |
|---|---|
| innate counterexample κ = log2(0.81/0.1) = 3.02 | CC `knowledge_counterexample_maxent_reference_needs_innate_term` (3.0179) |
| 4,000 instances; max ratios 0.996, 0.9985, 0.836 | CC `knowledge_theorem_*` (0.99609, 0.99853, 0.83587) |
| ship-length multisets: log2 35 = 5.13 bits, worth 0 for first shot | P1N:40 |
| certificate: s0 = 0.292, s1 = 0.299, 0.035 bits, kl = 0.00017, R = 22.3 | P1N:45, P1N:46 |

## §7 Acquisition
| number | source |
|---|---|
| 2,973 systems, 14,865 channels | P1N:82 (value_bits.json) |
| hedge: V(Λc)=0.911, R = 0.152, Γ* = 0.018 | P1N:90 |
| K4 gap 1/6 | Lean `subset_gap` (s* ≤ 5/6); P1 |
| strip: 1, 0.585, 0 bits | Lean `Battleship.strip_*`; *arith* log2 1.5 |
| 1×12 strip "name a ship tile" at k = 1.5: 0.047 / 0.125 / 0.377 | P1N:141 |
| greedy counterexample 2/(j+2) | *arith* (proof in text) |

## §8 Interpretation
| number | source |
|---|---|
| one-sided examples: D∞ = 1.000; losses 9.97, 19.9 | *arith* (S5): log2(1000) = 9.966; log2(0.999/1e−6) = 19.93; RC (prop2 checks) |
| trusting agent 15.2 bits KL, 0.0013 bits L_int | BX agents.trusting (EKL_boards 15.22, L_int 0.00126) |
| α-interpretation: 30,000 instances, max excess −8e−8; 300,000 further checks | CC `alpha_interpretation_bound` (−7.99e−8); RC / `theory/interpretation.md` §3.2 |
| TV-ratio range 1.0003–1.9999; Hilbert tightness gap 1.4e−9 over 5,000 | RC (`theory/interpretation.md` Prop 6, Thm 3) |

## §9 Decision
| number | source |
|---|---|
| engineering decision noise L_dec = 0.211 | EE agents.decision_noise_0.2.L_dec (0.2107) |
| mini-Battleship 30% random shots 0.269 | BX agents.noisychoice.L_dec (0.2689) |

## §10 Computation
| number | source |
|---|---|
| Blackwell curve Γ*_T = 0,0,0.32,0.32,0.58,0.58,0.58,0.81,0.81,1; parity formula size 10 | P4N:54 |
| Δ_int = 0.140 = −Δ_dec (T_i = T_d = 2) | AC `compute_price_decision_stage_price_can_be_negative.example` |
| fixed algorithm non-monotone 17%; 2,286 strict splits in 300 instances; non-nested 0.7% | AC (frac 0.1667; strict_cases 2286; 0.0067) |
| tight instance: β = 0.25, r_exp = 0.322; targets 5.5/6/6.5/7 → 2/4/5/8 vs 2/4/5/7 | P4N:40; *arith* log2 1.25 = 0.3219 |
| multi-fidelity: 324 worlds, s0 = 0.318, Γ_sim(∞) = 1.171, 0.731/1.165/1.488 | P4N:35, P4N:37 |
| parity n = 12: R = 11.29/11.82/11.99; Γ*_pred = 0.69/0.91/0.99 | P4N:61 |
| menu gap log2(e/(e−1)) = 0.66 | *arith* 0.6617 |
| Raz constants c < 1/20 | Raz 2019, Thm 1 |

## §11 Rates
| number | source |
|---|---|
| sonar BSC0.2, k = 2: 0.200 / 0.152 / 0.127; hard budget DP to 0.136 at n = 6 | P1N:133, P1N:134 |
| tempered belief γ = 0.3: L_int = 0.193, Δ^Sh_int = 0 | AC `anatomy_blind_to_invertible_misreading` (0.1926) |
| Δ^Sh_dec = −1; forgetting belief Δ^Sh_int = 1, L_int = 0 | AC `anatomy_decision_term_can_be_negative`, `anatomy_garbling_without_interpretation_loss` |
| cells: density 0.17, h = 0.658; D* 0.085 vs 0.023; price 0.262 = 0.171 + 0.079 + 0.011; split decision/interpretation | P1N:125, P1N:127; AC `anatomy_components_identity_battleship_cell_k0.5` (posterior vs forget_coin) |
| BSC0.2: 0.350/0.284, 0.200, 0.127/0.092 | P1N:129 |
| erasure M = 4, β = ½: D* = 0.375, D_π(1) = 0.189, slack 0.549 | P1N:136 |
| D*(4) = 0.0347 vs D_na(4) = 0.0810; exponent factor 3.7 | P1N:129, P1N:131; P1N:130; `papers/p1_theory/scripts/rates/results/e1_bsc.json` ["0.2"].rows k=4: D_adaptive 0.03468, D_nonadaptive 0.08096 |
| S7 numbers (e.g. 0.1286, 0.0031, 0.49/0.67/0.98; curtailed majority 2.32…6.20; slopes 0.8295/0.8318, 0.2279/0.2231; 0.880 vs 0.898; γ2 = 0.71/0.32/0.12; 900 strategies, −1.5e−4; 0.342, 0.451) | P1N rows 125–147 and `scripts/rates/results/e1–e8.log` (as cited inline in S7) |

## §12 Measurement
| number | source |
|---|---|
| non-identification splits (0, log 1.5) vs (log 1.5, 0) | MS `ident_split_not_identified_without_beliefs`; Lean `Decomp.split_not_identified` |
| κ = 0.49 vs −0.74 | MS `ident_knowledge_needs_zero_budget_probe` (0.4854, −0.7370) |
| variance ratios 0.051, 0.116; Var Y − Var Z vs E v(1−v) within 1e−3 | MS `rb_unbiased_and_lower_variance` (0.0513, 0.1156; 0.2310 vs 0.2304, 0.2211 vs 0.2211) |
| fixed-set bias: 0.121 max per board, +0.093 atypical set, prior average 0 | MS `rb_fixed_evaluation_set_is_biased` |
| luck: corr −0.52; SD 0.048 → 0.041; posterior SD 0.0118; change < 2% | MS `luck_adjusted_unbiased_not_worse.trusting` (corr_Y_M −0.521, sd_Y 0.0478, sd_Y_adj 0.0408, sd_Z 0.01182, sd_Z_adj 0.01163) |
| coverage table, widths 0.04–0.15 bits, CP 5–7× wider | MS `ci_coverage_table_computed` (Table 4 rendered from it) |
| sample sizes 200 (s = 0.5) and 600 (s = 0.25) at ±0.2 bits | *arith* n = (1.96/(0.2·ln 2))²·(1−s)/s = 199.9 and 599.8 |

## §13 Worked examples
| number | source |
|---|---|
| Battleship full-size recap (141.8, 21.5–29.2, 1.43–2.78, 1/0.585/0) | as §3, §7 |
| mini-Battleship: 956 boards, ε = 0.2, s0 = 0.2803, s*_K = 0.5456, Γ*_K = 0.961, s*_τ = 0.4617, L_acq = 0.241; rows of Table 2; 0.0013, 15.2, 83.7, 0.90, −0.183, 0.269 | BX (Table 2 rendered from BX) |
| tempered max d_H = 3.0 (γ = 0.5), 12.0 (γ = 3) | BX dH_max; *arith* 0.5·log2(64) = 3, 2·6 = 12 |
| engineering: π = (1,2,4,5,4,2,1,1)/20, ε = 0.15, designs c = 0.50…8.00 | EE setup |
| s_∅ = 0.65, s0 = 0.75, κ* = 0.206, s*_K = 0.888, Γ*_K = 0.244, optimal strategy (3; 3 | 4) | EE (s_null, s0, kappa_star 0.2065, sK 0.88825, Gamma_star_K 0.2441, optimal_strategy [3,3,4]) |
| Λ = 1.7, 1.7² = 2.89, R_K = 1.531, log2(1/s0) = 0.415 | EE (test_Lambda, R_K); *arith* |
| profiles 0.008, 0.096, 0.021, 0.211, 0.015, −0.056; Table 3 | EE agents (Table 3 rendered from EE) |
| d_H(π, uniform) = 2.32; ignorant agent log(s/s_ρ) = 0.430 | EE dH_pi_uniform (2.3219); *arith* 0.2232 + 0.2065 − 0 = 0.4297 |
| decision-noise agent κ = 0.015, L_dec⁰ = 0.191 | EE agents.decision_noise_0.2.kappa (0.0154); *arith* 0.2065 − 0.0154 = 0.1911 |
| high-gain prior: κ = 0, L_int⁰ = 0.206, d_H = 4.32 | EE zero_budget |
| meta-world: Λ(P_Z) = 1.8, R = 0.848, E s_ρ = 0.7675, s0(π_μ) = 0.75, κ̄ = 0.082, κ_innate = 0.049, bound 0.897 | EE knowledge |

## §14–§16, supplement S1, S4, S6, S8, S9
| number | source |
|---|---|
| 57 numbered results, 41 with Lean, 16 paper only; 176 audited theorems (168 for this paper, 8 circuit) | LC (n_results, n_with_lean, n_paper_only); `lean/axioms_output.txt` 176 lines, 8 `MTI.Circuit.*` |
| toolchain v4.38.0-rc2; commit f97f8c1 | `lean/MTI/lean-toolchain`; V3 commit containing the Lean development (Lean files unchanged since e20790f; `lake build` and `lake env lean Axioms.lean` re-run for this paper: output identical to `lean/axioms_output.txt`) |
| S1 product facts: 2,000 pairs, 1.8e−15 | CC `uniq_product_task_multiplies_s0_sstar_Lambda` |
| S4 numerics (2,120 / 838 / 15 / 12 of 11,889 / 9e−11 / 8e−9) | P1N rows 82–92 (value_bits.json) |
| S6 memory lemma check (900 channels) | P4N (parity_memory.py) |
| S9 Gaussian Λ = 1 + 2B/(σ√(2π)) | *arith* |
