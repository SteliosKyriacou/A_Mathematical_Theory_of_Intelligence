# NUMBERS.md — provenance of every number in P1 (A Mathematical Theory of Intelligence)

Paths relative to the repository root. "RESULTS" = `exp/RESULTS.md`. These are the subset of the numbers of
the combined manuscript (`paper/NUMBERS.md`, archived) that P1 still contains, plus a few derived by arithmetic
(marked *derived*; one-line Python given). Recompute the Wordle/synthetic outputs with `bash exp/run_all.sh`.

## Formalization (Sec. 6, App. B)
| number | source |
|---|---|
| Lean v4.38.0-rc2 | `lean/MTI/lean-toolchain` |
| six Lean files (Theory, Extensions, Adaptive, Guessing, Wordle, Circuit) | `ls lean/MTI/MTI/*.lean` (Basic.lean is an empty stub) |
| 67 audited theorems; 59 for P1 results + Wordle kernel, 8 `MTI.Circuit.*` (companion P2) | `lean/axioms_output.txt` (`grep -c 'depends on axioms'` = 67; `grep 'depends on axioms' \| grep -c Circuit` = 8) |
| axioms propext / Classical.choice / Quot.sound or a subset | `lean/axioms_output.txt`, `lean/REPORT.md` |
| Lean names and file:line in Table (App. B) | `lean/REPORT.md`; checked against `lean/MTI/MTI/*.lean` (unchanged from combined paper) |
| 5,459,241 vectors, 0 mismatches; 2315² pairs + 100,000 random + 16 hand cases | `lean/REPORT.md`, RESULTS §2 |
| counterexample O=∅, B0=1, B1=−1 | `lean/REPORT.md` (T3) |

## Synthetic checks (App. C, Table; quoted in Sec. 4.1 "median channel relevance about 4%" and Sec. 8.3)
| number | source |
|---|---|
| 100,000 systems; sizes 1..12; Dirichlet 10^U(−1,1); 20% deterministic | RESULTS §5, `exp/synth.py` |
| max ratios 1+2e−16, 1+4e−16, 1, 1+4e−16, 1+4e−16/1+7e−16, 1, 1; 0 violations | `exp/out/synth_checks.json` |
| T2 equality k=0..10 | `exp/out/synth_checks.json` ("T2") |
| 83,564 systems with R>0; Γ*/R max 0.9985, median 0.041 (≈4%), 34% zero | `exp/out/synth_checks.json` ("Gamma_over_L_optimal_policy": n, max, median, frac_zero) |

## Wordle (Abstract; Sec. 1; Cor. "Wordle ceiling"; Sec. 4.5; Sec. 5.1–5.2)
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
| log2(12972/2315) = 2.49 bits (innate-knowledge example) | *derived* `math.log2(12972/2315)` = 2.486 |

## Worst-case vs Shannon bits (Sec. 3.2 example; Sec. 5.3 certificate example)
| number | source |
|---|---|
| M=2315, ε=0.003: R = log2(1+ε(M−1)) = 2.99; I = ε log2 M = 0.034 | *derived* `log2(1+0.003*2314)`=2.9895; `0.003*log2(2315)`=0.0335 |
| s1 = ε+(1−ε)/M = 0.343%; certificate log2(s1 M) = 2.99 | *derived* `s=0.003+0.997/2315` = 0.003431; `log2(s*2315)` = 2.9895 |
| d(s1‖s0) = 0.0059 bits | *derived* binary KL in bits, `s*log2(s*2315)+(1-s)*log2((1-s)/(1-1/2315))` = 0.00594 |

## Companion-paper numbers quoted in Sec. 8.2 and in Sec. 7 (not results of P1)
| number | source |
|---|---|
| engineering: 4 families; 40/80 reasoning-only vs 73/80 with code scratchpad | `exp/eng/out/summary.json` (pooled A 40/80, B 73/80); `paper/NUMBERS.md` line "pooled A 40/80" |
| WordleBot first-try certificate "about 3 worst-case bits" (3.05, CI 2.63–3.58) | `exp/v2/out/v2_forensics.json` (2022post_wordlebot_all, bits_static) |
| "about 0.3% of plays" (ε = 0.00315) | `paper/NUMBERS.md` (derived ε = (2^3.0519 − 1)/2314) |

## Environment (Reproducibility statement)
| number | source |
|---|---|
| CPython 3.11.18 | `requirements.txt` header / README |
