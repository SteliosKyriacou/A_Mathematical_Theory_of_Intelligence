# NUMBERS.md — provenance of every number in P1 (A Mathematical Theory of Intelligence)

Paths relative to the repository root. "RESULTS" = `exp/RESULTS.md`. These are the subset of the numbers of
the combined manuscript (`paper/NUMBERS.md`, archived) that P1 still contains, plus a few derived by arithmetic
(marked *derived*; one-line Python given). Recompute the Wordle/synthetic outputs with `bash exp/run_all.sh`.

## Formalization (Sec. 7; supplement S1)
| number | source |
|---|---|
| Lean v4.38.0-rc2 | `lean/MTI/lean-toolchain` |
| eight Lean files (Theory, Extensions, Adaptive, Guessing, Wordle, Budget, Additions, Circuit) | `ls lean/MTI/MTI/*.lean` (Basic.lean is an empty stub) |
| 87 audited theorems; 79 for P1 results + Wordle kernel, 8 `MTI.Circuit.*` (companion P2) | `lean/axioms_output.txt` (`grep -c 'depends on axioms'` = 87; `grep 'depends on axioms' \| grep -c Circuit` = 8) |
| axioms propext / Classical.choice / Quot.sound or a subset | `lean/axioms_output.txt`, `lean/REPORT.md` |
| Lean names and file:line in Table S1 (supplement.pdf) | `lean/REPORT.md`; checked against `lean/MTI/MTI/*.lean` (unchanged from combined paper) |
| 5,459,241 vectors, 0 mismatches; 2315² pairs + 100,000 random + 16 hand cases | `lean/REPORT.md`, RESULTS §2 |
| counterexample O=∅, B0=1, B1=−1 | `lean/REPORT.md` (T3) |

## Synthetic checks (supplement S2; quoted in Sec. 3, Sec. 4.1 "median channel relevance about 4%" and Sec. 9.3)
| number | source |
|---|---|
| 100,000 systems; sizes 1..12; Dirichlet 10^U(−1,1); 20% deterministic | RESULTS §5, `exp/synth.py` |
| max ratios 1+2e−16, 1+4e−16, 1, 1+4e−16, 1+4e−16/1+7e−16, 1, 1; 0 violations | `exp/out/synth_checks.json` |
| T2 equality k=0..10 | `exp/out/synth_checks.json` ("T2") |
| 83,564 systems with R>0; Γ*/R max 0.9985, median 0.041 (≈4%), 34% zero | `exp/out/synth_checks.json` ("Gamma_over_L_optimal_policy": n, max, median, frac_zero) |

## Wordle (Abstract; Sec. 1; Cor. "Wordle ceiling"; Sec. 4.5; Sec. 6.1)
| number | source |
|---|---|
| 2315 answers, 12,972 allowed | `exp/data/answers.txt`, `allowed.txt`, `exp/data/SOURCES.md` |
| s0=1/2315, log2(1/s0)=11.177, log2 243=7.925 | RESULTS header |
| 238 of 243 patterns occur | RESULTS §2 |
| 243/2315 = 0.105; 238/2315 = 0.103; 243² = 59049 > 2315 | *derived* `print(243/2315, 238/2315, 243**2)` |
| n(trace)=150, n(slate)=147, n(crane)=142, n(soare)=127 | `exp/out/ai_pooled.json` ("ceiling"); trace=150 also RESULTS §4 |
| 150/2315 = 0.0648 (6.48%); log2 150 = 7.23 | `exp/out/ai_pooled.json` (guess2_exact_any_opener, Gamma_guess2_exact_bits) |
| soare 5.886 bits expected feedback entropy | RESULTS §3; `exp/out/agent_metrics.csv` (bayes, t=1, I) |
| Bayes-greedy Λ1=127, s2=0.0190 (44 answers), ρ1=0.346; ρ2=0.940, ρ3=0.997 ("ρ_t ≥ 0.94 for t ≥ 2") | `exp/out/agent_metrics.csv` (agent=bayes, t=1..3: s, Lambda, ratio_mixture); distribution {2:44,…} RESULTS §3 |
| consistent-random ρ_t = 1 in every seed × t; max(solved − Λ_t) = 0 over all agents/seeds/t | RESULTS §3 ("integer T1 check max excess = 0; cons-rand equality 100%"), `exp/out/agent_metrics_by_seed.csv` |
| optimal policy salet, 3.421 guesses (Related Work) | Bertsimas & Paskov, Operations Research, abstract |
| log2(12972/2315) = 2.49 bits (innate-knowledge example, hierarchical prior) | *derived* `math.log2(12972/2315)` = 2.486 |
| R(P0) = log2 C(12972,2315) ≈ 8,771 bits; κ ≈ 0.03% | *derived* `(lgamma(12973)-lgamma(2316)-lgamma(10658))/log(2)` = 8771.37; `2.4863/8771.37` = 0.000283 |
| 238^{k-1}/M; 238/2315 = 0.103; 238² = 56644 > 2315 | 238 machine-checked (`card_realizable`, Additions.lean); arithmetic *derived* |
| χ = log2 44 / log2 127 = 0.781 (soare, t=1) | *derived* `math.log2(44)/math.log2(127)` = 0.7811 |

## Worst-case vs Shannon bits (Sec. 3.2 example; Sec. 6.2 certificate example)
| number | source |
|---|---|
| M=2315, β=0.003: R = log2(1+ε(M−1)) = 2.99; I = ε log2 M = 0.034 | *derived* `log2(1+0.003*2314)`=2.9895; `0.003*log2(2315)`=0.0335 |
| s1 = β+(1−β)/M = 0.343%; certificate log2(s1 M) = 2.99 | *derived* `s=0.003+0.997/2315` = 0.003431; `log2(s*2315)` = 2.9895 |
| d(s1‖s0) = 0.0059 bits | *derived* binary KL in bits, `s*log2(s*2315)+(1-s)*log2((1-s)/(1-1/2315))` = 0.00594 |

## Companion papers
P1 quotes no numbers from the companion papers; Sec. 8 ("Why it matters for evaluation") and Sec. 9.2 give only qualitative pointers.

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
