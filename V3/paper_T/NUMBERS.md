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
* **BN:row** = the row of `papers/p1_theory/NUMBERS.md` that traces the number to its script/output
  (Battleship enumeration `papers/p1_theory/scripts/battleship_example.py`; value LP `papers/p1_theory/scripts/value_bits.py`;
  α-family `papers/p1_theory/scripts/alpha_family.py`; rates `papers/p1_theory/scripts/rates/e1–e8*.py`, logs in
  `papers/p1_theory/scripts/rates/results/`)
* **CN:row** = the row of `papers/p4_compute/NUMBERS.md` (scripts in `papers/p4_compute/scripts/`, outputs in
  `papers/p4_compute/results/`)
* *arith* = closed-form arithmetic shown inline.

<!-- repo-only -->
**Self-containment (anonymous build).** In the anonymized archive (`anon_archive/`, built by
`scripts/make_anon_archive.py`) every path in this file is rewritten to the archive layout printed in the anonymous
PDFs: `V3/theory/scripts/` and `V3/paper_T/scripts/` → `scripts/`, `papers/p1_theory/scripts/` → `aux/bounds/`,
`papers/p4_compute/scripts/` and `papers/p4_compute/results/` → `aux/compute/` and `aux/compute/results/`,
`theory/interp/` → `aux/interp/`, `lean/MTI/` → `lean/`. The rows behind BN and CN citations are packed as extracts
`aux/bounds/NUMBERS.md` and `aux/compute/NUMBERS.md` (cited rows only, with their original row numbers) together
with the scripts and outputs they cite, so every number can be traced inside the archive; this paragraph is replaced
there by a short note.
<!-- /repo-only -->

Tables 2 (mini-Battleship), 3 (engineering), 4 (coverage) and S1 (Lean, in the supplement) are rendered by
`scripts/make_tables.py` / `scripts/lean_coverage.py` directly from BX, EE, MS and LC; no hand-typed numbers.

## Front matter, §1–§2
| number | source |
|---|---|
| title, author block, competing interest (Saisho.ai) | author instructions |
| §1 headline sentence | author decision (verbatim) |

## §4 Control and its ceiling (was §3)
| number | source |
|---|---|
| log2 9 = 3.17, log2 5 = 2.32, 40·log2 9 + 15 = 141.8 | BN:34; *arith* 40·3.1699+15 = 141.80 |
| board uncertainty 21.5–29.2 bits | BN:35 |
| s0 = 0.146–0.371; ceiling log2(1/s0) = 1.43–2.78 | BN:36, BN:37 |
| M = 512,497,728 boards, β = 0.01: R = 22.3, I ≤ 0.29 | BN:46 |

## §4.5 Why R, and supplement S2 (was §4)
| number | source |
|---|---|
| Theorem 4.1 necessity examples | CC `uniq_*` (F(1,½)=1; ratio−1 violates A1; a·log s − log s0 fails A3; failure measure infinite at s=1, s0=½, R=1) |
| C1(BSC0.1)=0.531, C∞(BSC0.1)=0.848; C1(BEC0.6)=0.600, C2=0.640, C∞=0.678 | BN:106, BN:108 |
| α* ≈ 1.354 | BN:109 |
| three-world channel Λ = 1.5, flagged mixtures ≥ 1.75 | `theory/alpha_family.md` §7 (TV count); *arith* Λ = 3·½ = 1.5 |
| fogged shot s* = (1+β)/2, Γ* = log2 1.6 = 0.678 | *arith* |
| supplement S2: C∞/C1 = 2.25, 5.04, 12.0, 27.0; 34,332 instances, max violation 5e−32; n-sequence 0.678…0.601 | BN:113 and `papers/p1_theory/scripts/out/alpha_family.json` (28 checks) |

## §3 Decomposition (was §5)
| number | source |
|---|---|
| L_dec example (0.6,0.4)/(0.4,0.6): log2 1.5 = 0.585 | *arith*; Lean `Decomp.negative_decision_loss` |
| refuted "iff" example s_q = s = 0.5 | *arith* ½(0.4+0.6) = ½(0.6+0.4) = 0.5 |
| κ < 0 in 55% of instances; L_int(K) > L_int(0) in 59% | CC `zero_budget_kappa_can_be_negative` frac 0.5508 (20,000 trials); CC `wrong_prior_Lint_not_monotone_in_K` frac 0.5937 (3,000 trials) |
| S3: example L_int(K) = 0, 0.026, 0.005, 0.018, 0.005, 0.009 | CC `wrong_prior_Lint_not_monotone_in_K.example.L_int` |
| strip per-shot charge 0.415 bits, s = s* = 0.75 | DR `dual_G1_per_shot_split_is_not_a_decomposition` (0.41504 = log2 4/3) |
| 3×3: s* = 0.637; δ = (0.496, 0.961, 0); decision noise 0.648; s0^OL = 0.546, Λ = 7 | DR `dual_identity_sum_delta_eq_log_sstar_over_s` rows wrong_prior, bayes+noise; DR `dual_sequential_ceiling…` |
| 3×3 per-shot charge 0.81 bits; identity error < 1e−9; static reduction 3e−16; 8 agents; 6 static rows | `V3/theory/THEOREMS.md` §5.6 (dual_role.py run log); DR rows (8 agents), `dual_static_reduction…` max_err 2.98e−16, 6 rows |

## §5 Knowledge (was §6)
| number | source |
|---|---|
| innate counterexample κ = log2(0.81/0.1) = 3.02 | CC `knowledge_counterexample_maxent_reference_needs_innate_term` (3.0179) |
| 4,000 instances; max ratios 0.996, 0.9985, 0.836 | CC `knowledge_theorem_*` (0.99609, 0.99853, 0.83587) |
| ship-length multisets: log2 35 = 5.13 bits, worth 0 for first shot | BN:40 |
| certificate: s0 = 0.292, s1 = 0.299, 0.035 bits, kl = 0.00017, R = 22.3 | BN:45, BN:46 |

## §6 Acquisition (was §7)
| number | source |
|---|---|
| 2,973 systems, 14,865 channels | BN:82 (value_bits.json) |
| hedge: V(Λc)=0.911, R = 0.152, Γ* = 0.018 | BN:90 |
| K4 gap 1/6 | Lean `subset_gap` (s* ≤ 5/6); BN:88 |
| strip: 1, 0.585, 0 bits | Lean `Battleship.strip_*`; *arith* log2 1.5 |
| 1×12 strip "name a ship tile" at k = 1.5: 0.047 / 0.125 / 0.377 | BN:141 |
| greedy counterexample 2/(j+2) | *arith* (proof in text) |

## §7 Interpretation (was §8)
| number | source |
|---|---|
| one-sided examples: D∞ = 1.000; losses 9.97, 19.9 | *arith* (S5): log2(1000) = 9.966; log2(0.999/1e−6) = 19.93; RC (prop2 checks) |
| trusting agent: KL and d_H infinite (belief has zeros where the posterior does not; 15.2/83.7 are the smoothed 1e−9 values, shown only in the Table 2 caption), 0.0013 bits L_int | BX agents.trusting (EKL_boards 15.22, dH_max 83.7 after smoothing; L_int 0.00126) |
| α-interpretation: 30,000 instances, max excess −8e−8; 300,000 further checks | CC `alpha_interpretation_bound` (−7.99e−8); RC / `theory/interpretation.md` §3.2 |
| TV-ratio range 1.0003–1.9999; Hilbert tightness gap 1.4e−9 over 5,000 | RC (`theory/interpretation.md` Prop 6, Thm 3) |

## §8 Decision (was §9)
| number | source |
|---|---|
| engineering decision noise L_dec = 0.211 | EE agents.decision_noise_0.2.L_dec (0.2107) |
| mini-Battleship 30% random shots 0.269 | BX agents.noisychoice.L_dec (0.2689) |

## §9 Computation and supplement S6 (was §10)
| number | source |
|---|---|
| Blackwell curve Γ*_T = 0,0,0.32,0.32,0.58,0.58,0.58,0.81,0.81,1; parity formula size 10 | CN:54 |
| Δ_int = 0.140 = −Δ_dec (T_i = T_d = 2) | AC `compute_price_decision_stage_price_can_be_negative.example` |
| fixed algorithm non-monotone 17%; 2,286 strict splits in 300 instances; non-nested 0.7% | AC (frac 0.1667; strict_cases 2286; 0.0067) |
| tight instance: β = 0.25, r_exp = 0.322; targets 5.5/6/6.5/7 → 2/4/5/8 vs 2/4/5/7 | CN:40; *arith* log2 1.25 = 0.3219 |
| multi-fidelity: 324 worlds, s0 = 0.318, Γ_sim(∞) = 1.171, 0.731/1.165/1.488 | CN:35, CN:37 |
| parity n = 12: R = 11.29/11.82/11.99; Γ*_pred = 0.69/0.91/0.99 | CN:61 |
| menu gap log2(e/(e−1)) = 0.66 | *arith* 0.6617 |
| Raz constants c < 1/20 | Raz 2019, Thm 1 |

## §10 Rates and supplement S7 (was §11)
| number | source |
|---|---|
| sonar BSC0.2, k = 2: 0.200 / 0.152 / 0.127; hard budget DP to 0.136 at n = 6 | BN:133, BN:134 |
| tempered belief γ = 0.3: L_int = 0.193, Δ^Sh_int = 0 | AC `anatomy_blind_to_invertible_misreading` (0.1926) |
| Δ^Sh_dec = −1; forgetting belief Δ^Sh_int = 1, L_int = 0 | AC `anatomy_decision_term_can_be_negative`, `anatomy_garbling_without_interpretation_loss` |
| cells: density 0.17, h = 0.658; D* 0.085 vs 0.023; price 0.262 = 0.171 + 0.079 + 0.011; split decision/interpretation | BN:125, BN:127; AC `anatomy_components_identity_battleship_cell_k0.5` (posterior vs forget_coin) |
| BSC0.2: 0.350/0.284, 0.200, 0.127/0.092 | BN:129 |
| erasure M = 4, β = ½: D* = 0.375, D_π(1) = 0.189, slack 0.549 | BN:136 |
| D*(4) = 0.0347 vs D_na(4) = 0.0810; exponent factor 3.7 | BN:129, BN:131; BN:130; `papers/p1_theory/scripts/rates/results/e1_bsc.json` ["0.2"].rows k=4: D_adaptive 0.03468, D_nonadaptive 0.08096 |
| S7 numbers (e.g. 0.1286, 0.0031, 0.49/0.67/0.98; curtailed majority 2.32…6.20; slopes 0.8295/0.8318, 0.2279/0.2231; 0.880 vs 0.898; γ2 = 0.71/0.32/0.12; 900 strategies, −1.5e−4; 0.342, 0.451) | BN rows 125–147 and `papers/p1_theory/scripts/rates/results/e1–e8.log` (as cited inline in S7) |

## §11 Measurement (was §12)
| number | source |
|---|---|
| non-identification splits (0, log 1.5) vs (log 1.5, 0) | MS `ident_split_not_identified_without_beliefs`; Lean `Decomp.split_not_identified` |
| κ = 0.49 vs −0.74 | MS `ident_knowledge_needs_zero_budget_probe` (0.4854, −0.7370) |
| variance ratios 0.051, 0.116; Var Y − Var Z vs E v(1−v) within 1e−3 | MS `rb_unbiased_and_lower_variance` (0.0513, 0.1156; 0.2310 vs 0.2304, 0.2211 vs 0.2211) |
| fixed-set bias: 0.121 max per board, +0.093 atypical set, prior average 0 | MS `rb_fixed_evaluation_set_is_biased` |
| luck: corr −0.52; SD 0.046 → 0.040; posterior SD 0.0122 (almost 4× smaller); change < 3% | MS `luck_adjusted_unbiased_not_worse.rows.trusting` (corr_Y_M −0.517, sd_Y 0.0456, sd_Y_adj 0.0399, sd_Z 0.0122, sd_Z_adj 0.0119; 0.0456/0.0122 = 3.7) |
| coverage table (2,000 replications, 1,000 bootstrap draws, MC SE ≤ 0.009); Γ, L_dec coverage 0.93–0.96; Γ widths 0.04–0.16 bits; near-zero L_int: delta/pct 0.82–0.91 at n_s ≤ 100, BCa 0.80/0.91 at n_s = 50 and 0.93–0.95 from n_s = 100, all within 0.02 of 0.95 at n_s = 400; CP 4–7× wider | MS `ci_coverage_table_computed` (Table 4 and its caption rendered from it by `make_tables.py`; MC SE = max mc_se 0.0089; CP/delta width ratios 7.0, 6.8, 6.6, 4.8, 4.6, 4.5) |
| sample sizes 200 (s = 0.5) and 600 (s = 0.25) at ±0.2 bits | *arith* n = (1.96/(0.2·ln 2))²·(1−s)/s = 199.9 and 599.8 |

## §12 Worked examples (was §13)
| number | source |
|---|---|
| Battleship full-size recap (141.8, 21.5–29.2, 1.43–2.78, 1/0.585/0) | as §3, §7 |
| mini-Battleship: 956 boards, ε = 0.2, s0 = 0.2803, s*_K = 0.5456, Γ*_K = 0.961, s*_τ = 0.4617, L_acq = 0.241; rows of Table 2 (trusting rows: ∞, ∞; smoothed 15.2, 83.7 in the caption); 0.0013, 0.90, −0.183, 0.269 | BX (Table 2 rendered from BX) |
| tempered max d_H = 3.0 (γ = 0.5), 12.0 (γ = 3) | BX dH_max; *arith* 0.5·log2(64) = 3, 2·6 = 12 |
| engineering: π = (1,2,4,5,4,2,1,1)/20, ε = 0.15, designs c = 0.50…8.00 | EE setup |
| s_∅ = 0.65, s0 = 0.75, κ* = 0.206, s*_K = 0.888, Γ*_K = 0.244, optimal strategy (3; 3 | 4) | EE (s_null, s0, kappa_star 0.2065, sK 0.88825, Gamma_star_K 0.2441, optimal_strategy [3,3,4]) |
| Λ = 1.7, 1.7² = 2.89, R_K = 1.531, log2(1/s0) = 0.415 | EE (test_Lambda, R_K); *arith* |
| profiles 0.008, 0.096, 0.021, 0.211, 0.015, −0.056; Table 3 | EE agents (Table 3 rendered from EE) |
| d_H(π, uniform) = 2.32; ignorant agent log(s/s_ρ) = 0.430 | EE dH_pi_uniform (2.3219); *arith* 0.2232 + 0.2065 − 0 = 0.4297 |
| decision-noise agent κ = 0.015, L_dec⁰ = 0.191 | EE agents.decision_noise_0.2.kappa (0.0154); *arith* 0.2065 − 0.0154 = 0.1911 |
| high-gain prior: κ = 0, L_int⁰ = 0.206, d_H = 4.32 | EE zero_budget |
| meta-world: Λ(P_Z) = 1.8, R = 0.848, E s_ρ = 0.7675, s0(π_μ) = 0.75, κ̄ = 0.082, κ_innate = 0.049, bound 0.897 | EE knowledge |

## §13–§16, supplement S1, S4, S6, S8, S9
| number | source |
|---|---|
| 59 entries (41 numbered results of the paper, 17 of the supplement, the Battleship strip), 42 with a machine-checked part, 17 paper only; twelve files plus Circuit; 181 audited theorems (173 for the theory, 8 circuit) | LC (n_results, n_main, n_supp, n_with_lean, n_paper_only); `lean/MTI/MTI.lean` imports; `lean/axioms_output.txt` (`grep -c 'depends on axioms'` = 181, 8 `MTI.Circuit.*`) |
| toolchain v4.38.0-rc2; commit of the described development | `lean/MTI/lean-toolchain`; `\repohash` in `main.tex` (named build only; withheld in the anonymous build) |
| S1 product facts: 2,000 pairs, 1.8e−15 | CC `uniq_product_task_multiplies_s0_sstar_Lambda` |
| S4 numerics (2,120 / 838 / 15 / 12 of 11,889 / 9e−11 / 8e−9) | BN:83, BN:84, BN:86 (value_bits.json) |
| S6 memory lemma check (900 channels) | CN:62 (parity_memory.py) |
| S9 Gaussian Λ = 1 + 2B/(σ√(2π)) | *arith* |


## Further numbers (knowledge conversion, engineering example, luck)
| number | source |
|---|---|
| abstract: 200 words (math counted as one word) | word count of the abstract in `main.tex` |
| §5.2 / §12 knowledge-conversion example: BSC_0.1 reading of the generator, Λ = 1.8, R(P_Z) = 0.848; s*_Z = 0.7675; s0(π_μ) = 0.75; κ*_μ = 0.049; K*_Z = 0.033; κ^av = κ̄(Bayes) = 0.082; bound 0.848 + 0.049 = 0.897 | EE `knowledge_conversion` (s_star_Z, K_star_Z 0.03328, kappa_star_mu 0.04891, available 0.08219); *arith* 0.75/2^0.0333 check |
| §5.2 four agents: ignores data L^Z_int = 0.033 (d_H max 0.788); trusts data L^Z_int = 0 (d_H 0.212); uniformly random design with probability 0.2 (the intended one included; `noisy_policy`): L^Z_dec = 0.185, κ̄ = −0.103 | EE `knowledge_conversion.agents.*` (identity errors ≤ 1e−16) |
| knowledge-conversion random checks: 8,000 meta-worlds (half contaminated), 2,000 reduction instances, identity error < 1e−15; identification instance K*_Z = R(P_Z) = 2 | KCJ = `V3/theory/scripts/out/knowledge_conversion.json` (`knowledge_conversion.py`, 4/4 PASS) |
| §5.2 one trained agent (Thm 5.2(g)): 6,000 meta-worlds (half contaminated), 14,959 training sets; per-z identity/bounds to 1e−15; K*(z) from −1.18 to R + 0.49 bits; 0.19% of training sets above R, 46% negative; averaged and tail forms hold | KCJ `knowledge_conversion_single_training_set` (min_Kz −1.178, max_Kz_minus_R 0.493, frac_z_above_R 0.00187, frac_z_negative 0.463); rendered as macros in `derived_numbers.tex` by `make_tables.py` |
| §12 engineering: κ_q = κ* = 0.206, L_dec^0 = 0.191, κ = 0.015 (decision noise 0.2) | EE `agents.decision_noise_0.2` (kappa_q 0.20645, L_dec0 0.19110, kappa 0.01535) |
| §11 fixed-set luck test: 10 atypical boards × 10 plays, 400 sessions; set success 0.402; mean Y−χ̂Υ 0.400 (z = −0.9); Z, Z−χ̂Υ 0.494 (z > 100) | MS `luck_fixed_set_only_Y_adjusted_unbiased` (set_success 0.40168, mean_Y_adj 0.39962, z_Y_adj −0.87, mean_Z_adj 0.49386, z_Z_adj 114.5) |
| §9 / S6 prices of computation: 300 systems; C_dec < 0 in 218 of 6,000 cells (most negative C_dec = −Δ_int = −0.416); Δ_comp ≤ sum in 30,000 triples, strict in 15,171; fixed top-T algorithm non-monotone 11% | AC `compute_price_*` (negative_correction_cases 218; pairs 30000, strict 15171; frac 0.1133) |
| S2 α-control for [0,1] gains: 20,000 further instances incl. s = 1, α < 1 | CC `alpha_control_*` |
| §7 Birkhoff–Hopf contraction tanh(ln2·Δ/4): 20,000 random kernels, no violation | CC `birkhoff_hopf` |
| S3 innate example: uniform-prior action values 0.3, 1/3, 0.267 (unique ignorant action) | *arith* with S = diag(0.9, 1, 0.8); CC |
| §15 / S1: 181 audited theorems (173 + 8 circuit); coverage: 59 entries (41 main, 17 supplement, strip), 42 with Lean part, 17 paper only | `lean/axioms_output.txt`; LC |
