# NUMBERS.md — provenance of every number in P1 (A Mathematical Theory of Intelligence)

Paths relative to the repository root. "RESULTS" = `exp/RESULTS.md`. These are the subset of the numbers of
the combined manuscript (`paper/NUMBERS.md`, archived) that P1 still contains, plus a few derived by arithmetic
(marked *derived*; one-line Python given). Recompute the Battleship numbers with
`.venv/bin/python papers/p1_theory/scripts/battleship_example.py` (→ `papers/p1_theory/scripts/out/battleship_example.json`,
"BE" below) and the synthetic outputs with `bash exp/run_all.sh`.

## Formalization (Sec. 7; supplement S1)
| number | source |
|---|---|
| Lean v4.38.0-rc2 | `lean/MTI/lean-toolchain` |
| eight Lean files (Theory, Extensions, Adaptive, Guessing, Budget, Additions, Battleship, Circuit) | `lean/MTI/MTI.lean` imports (Basic.lean is an empty stub) |
| 91 audited theorems; 83 for P1 (65 general + 18 `MTI.Battleship.*`), 8 `MTI.Circuit.*` (companion P2) | `lean/axioms_output.txt` (`grep -c 'depends on axioms'` = 91; `grep -c Battleship` = 18; `grep 'depends on axioms' \| grep -c Circuit` = 8) |
| axioms propext / Classical.choice / Quot.sound or a subset | `lean/axioms_output.txt`, `lean/REPORT.md` |
| Lean names and file:line in Table S1 (supplement.pdf) | `lean/REPORT.md`; checked against `lean/MTI/MTI/*.lean` (unchanged from combined paper) |
| counterexample O=∅, B0=1, B1=−1 | `lean/REPORT.md` (T3) |

## Synthetic checks (supplement S2; quoted in Sec. 3, Sec. 4.1 "median channel relevance about 4%" and Sec. 9.3)
| number | source |
|---|---|
| 100,000 systems; sizes 1..12; Dirichlet 10^U(−1,1); 20% deterministic | RESULTS §5, `exp/synth.py` |
| max ratios 1+2e−16, 1+4e−16, 1, 1+4e−16, 1+4e−16/1+7e−16, 1, 1; 0 violations | `exp/out/synth_checks.json` |
| T2 equality k=0..10 | `exp/out/synth_checks.json` ("T2") |
| 83,564 systems with R>0; Γ*/R max 0.9985, median 0.041 (≈4%), 34% zero | `exp/out/synth_checks.json` ("Gamma_over_L_optimal_policy": n, max, median, frac_zero) |

## Battleship (Abstract; Sec. 1; Cor. "Battleship ceiling"; Sec. 3 (Shannon bits); Sec. 4 (innate knowledge); Sec. 6.1–6.2)
| number | source |
|---|---|
| 8×8, four ships of length 2–5, 40 shots / 15 questions; generator prior | BattleshipQA rules (Grand et al. 2026); `exp/p3/README.md` §2; `exp/p3/battleship/bs_core.py` |
| question Λ ≤ 2 (= 2 iff both answers occur); shot Λ ≤ 2k+1 = 9; first shot Λ ≤ k+1 = 5 | machine-checked: `question_revelation_le_two`, `question_revelation_eq_two`, `shot_revelation_le`, `card_outcome`, `first_shot_revelation_le` (Battleship.lean) |
| log2 9 = 3.17, log2 5 = 2.32, 40 log2 9 + 15 = 141.8 | BE game.log2_9, log2_5, budget_bits |
| 35 multisets L; log2 #boards 21.5–29.2 | BE game.n_multisets, log2_boards_min/max (from `exp/p3/battleship/out/s0_by_L.json` n_configs) |
| s0 = 0.146–0.371, always a central tile (D4/D5/E4/E5) | BE game.s0_min/max; s0_by_L.json argmax |
| control ceiling log2(1/s0) = 1.43–2.78 bits | BE game.ceiling_bits_min/max |
| 9 s0 > 1 for every L (min 9·0.146 = 1.31) | BE game.nine_s0_min |
| (2k+1)^t 2^q s0 ceiling | machine-checked `battleship_ceiling`, `battleship_ceiling_pow` (fixed schedule); adaptive order on paper (Thm tree) |
| innate knowledge of L: R(P0) = log2 35 = 5.13; Γ* = 0, κ = 0 | BE game.innate (R_bits; Gamma_star_bits = −7e−7, i.e. 0 up to the 6-decimal rounding of the stored marginals; exactly 0 because every L's best tile is central and the four central tiles are equivalent under the board symmetries, which leave the generator invariant) |
| strip 1×5, one ship of length 2: s0 = 1/2, s_full = 1, L_c = 2, ceiling 1 bit | BE strip; machine-checked `strip_blind`, `strip_full` |
| question "covers tile 2?": Λ = 2, s* = 1, Γ* = R = 1 | BE strip.question; machine-checked `strip_question` |
| V(L) = min(L/2, 1); D(2) = 1 (menu {2,4}) | BE strip.V (LP, max deviation 0), D2; upper bound machine-checked `strip_value_le`; equality by corner test (paper) |
| first shot: Λ = 2; blind value 1/2; s* = 3/4 (tiles 1,2,4,5), 1/2 (tile 3); Γ* = log2(3/2) = 0.585, 0; κ = 0.585 | BE strip.first_shot; machine-checked `strip_shot` |
| certificate example L = {2,3,4,5}: s0 = 0.292 (E4), N = 512,497,728 boards, β = 0.01, s1 = 0.299, certificate 0.035 bits | BE game.cert (s0, N, s1, certificate_bits) |
| peeking channel R = log2(1+β(N−1)) = 22.3 bits; I ≤ β log2 N = 0.29 bits; d(s1‖s0) = 0.00017 bits; log2(1/s0) = 1.78 | BE game.cert (R_peek_bits, I_peek_upper_bits, fano_kl_bits); *derived* `math.log2(1/0.291676)` = 1.777 |

## Companion papers
P1 quotes no results from the companion papers (the Battleship prior marginals in `exp/p3/battleship/out/s0_by_L.json` are an exact enumeration of the published generator, not an empirical result); Sec. 8 ("Why it matters for evaluation") and Sec. 9.2 give only qualitative pointers.

## Value of r bits (Sec. 5; Prop. "exact cases and a gap"; App. A)
| number | source |
|---|---|
| 2,973 random systems (3,000 drawn; 27 with s0 < 1e-6 skipped); |Θ|,|A| ≤ 7 | `papers/p1_theory/scripts/out/value_bits.json` (stats.instances); script `scripts/value_bits.py`, seed 20261227 |
| 14,865 random channels, 0 violations, largest excess 9e-11 | value_bits.json (channel_checks, channel_violations, channel_max_excess = 8.8e-11) |
| corner test: 2,958 non-borderline cases (838 full, 2,120 not full), 0 disagreements in the "not full ⇒ deviation" direction; in the 838 full cases max deviation 8e-9 (7.8e-9); 15 borderline skipped | value_bits.json (corner_full_cases, corner_notfull_cases, corner_violations, corner_full_maxdev = 7.81e-9, corner_borderline) |
| LP solver tolerances 1e-10 (HiGHS primal/dual feasibility); violations counted above 1e-6 | `scripts/value_bits.py` lines 17, 38 (TOL, linprog options) |
| 12 strict gaps D(k) < V(k) in 11,889 (system, k) pairs; rounding/greedy bound 0 violations | value_bits.json (det_strict_gap, det_checks, rounding_bound_violations, greedy_bound_violations) |
| identification formula error ≤ 1e-15 (uniform and random priors) | value_bits.json (identification_maxerr = 2.2e-16, saeidian_maxerr = 1.1e-16) |
| K4: V(2) = 1, D(2) = 5/6 (fails w.p. ≥ 1/6) | value_bits.json subset_family (n=4,k=2); machine-checked `subset_gap` |
| D(k) = 1 − C(n−k,m)/C(n,m) → 1−(1−1/k)^k | value_bits.json subset_family (D vs D_closed); limit: App. A proof |
| hedge example: s0 = 0.9, V(10/9) = 0.911, R = log2(10/9) = 0.152, Γ* = log2(0.9111/0.9) = 0.018 | value_bits.json hedge; *derived* `math.log2(10/9)`=0.152, `math.log2(0.91111/0.9)`=0.0177 |
| Gaussian location Λ = 1 + 2B/(σ√(2π)) | App. A proof (closed form) |

## Environment (Reproducibility statement)
| number | source |
|---|---|
| CPython 3.11.18 | `requirements.txt` header / README |
