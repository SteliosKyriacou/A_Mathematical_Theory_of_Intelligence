# NUMBERS.md — provenance of every number in the paper

Paths relative to repo root `/home/stelios/repos/mti`. "RESULTS" = `exp/RESULTS.md`. Recompute with `bash exp/run_all.sh`
then `exp/analyze_ai.py`, `exp/analyze_ai_pooled.py`; second wave: `bash exp/v2/run_v2.sh`, `exp/v2/fig_gamma_v2.py`,
`cd exp/v2 && ../../.venv/bin/python analyze_ai2.py` (re-run 2026-12-27 for this version; outputs unchanged).

## Formalization (Sec. 4, App. A)
| number | source |
|---|---|
| Lean v4.38.0-rc2 | `lean/MTI/lean-toolchain` |
| Theory.lean 372 lines, Wordle.lean 220 lines | `wc -l lean/MTI/MTI/*.lean` |
| 24 main theorems, axioms propext/Classical.choice/Quot.sound | `lean/axioms_output.txt`, `lake env lean Axioms.lean`, `lean/REPORT.md` |
| file:line numbers in Table (App. A) | `lean/REPORT.md` (verified against `Theory.lean`) |
| 5,459,241 vectors, 0 mismatches; 2315² pairs + 100,000 random + 16 hand cases | `lean/REPORT.md`, RESULTS §2 |
| counterexample O=∅, B0=1, B1=−1 | `lean/REPORT.md` (T3) |

## Synthetic checks (App. B.4, Table 7; quoted in Sec. 3.1 and Sec. 5 intro)
| number | source |
|---|---|
| 100,000 systems; sizes 1..12; Dirichlet 10^U(−1,1); 20% deterministic | RESULTS §5, `exp/synth.py` |
| max ratios 1+2e−16, 1+4e−16, 1, 1+4e−16, 1+4e−16/1+7e−16, 1, 1; 0 violations | `exp/out/synth_checks.json` |
| T2 equality k=0..10 | `exp/out/synth_checks.json` ("T2") |
| 83,564 systems with L>0; η max 0.9985, median 0.041, 34% zero | `exp/out/synth_checks.json` ("Gamma_over_L_optimal_policy") |
| "median agent converts 4%" (Sec. 3) | same (median 0.041) |

## Wordle setup and reference agents (Sec. 5.1, Table 2)
| number | source |
|---|---|
| 2315 answers, 12,972 allowed, 10,657 extra | `exp/data/answers.txt`, `allowed.txt`, `exp/data/SOURCES.md` |
| s0=1/2315, log2(1/s0)=11.177, log2 243=7.925 | RESULTS header |
| 238 of 243 patterns occur | RESULTS §2 |
| soare 5.886 bits; distribution {2:44,3:1217,4:990,5:63,6:1}; mean 3.464 | RESULTS §3 |
| cons-random mean 4.024, 1.55% >6 | RESULTS §3 |
| blind s_k = k/2315 | RESULTS §3 |
| all Table 2 entries | `exp/out/agent_metrics.csv`, RESULTS §3 table |
| integer T1 check max excess = 0; cons-rand equality 100% | RESULTS §3 |
| optimal 3.421, salet | Bertsimas & Paskov (Operations Research), abstract |
| n(trace)=150, n(slate)=147, n(crane)=142, n(soare)=127; crane rank 11 | `exp/out/ai_pooled.json` ("ceiling") ; trace=150 also RESULTS §4 |
| 150/2315=0.0648; log2 150 = 7.23 | `exp/out/ai_pooled.json` (guess2_exact_any_opener, Gamma_guess2_exact_bits) |

## Humans (Sec. 5.2, Table 3, Figs. 2-3, App. B.3, Fig. 4) — v2 data
| number | source |
|---|---|
| WordleBot: 2017 days 2021-06-19..2026-12-26, 0 missing; endpoints; fetched 2026-12-27 | `exp/v2/RESULTS_v2.md` §1a, `exp/v2/data/raw_wordlebot/` |
| 268 post-launch 2022 days (2022-09-24 dropped, 40 plays); median 98,164 plays/day; hard share 20% | `exp/v2/out/v2_summary.json` ("population"), RESULTS_v2 §1b |
| pre-launch median 1,127 plays/day (600–1,600); 89 pre-launch MCM days | `v2_summary.json`, `v2_compare_2022.csv` (pre_launch) |
| offset fix: 162 normal / 217 hard lists; bogus 19% on 2022-02-01 without fix | RESULTS_v2 §1a |
| files ≤ 2026-02-10 regenerated 2026-02-10/11; < 0.01 pp effect of archive plays | RESULTS_v2 §1b |
| general vs WordleBot-user field, mean tries 4.28 vs 3.93 (Nov–Dec 2026) | RESULTS_v2 §4 table, `v2_forensics.json` |
| Table 3, WordleBot: s1 0.358% [0.268,0.516]; 3.05 bits [2.63,3.58]; no-repeat 2.75 [2.35,3.25]; s2 0.0489 [0.043,0.055] (75% of 0.0648); mean 4.01 | `exp/v2/out/v2_forensics.json` (label 2022post_wordlebot_all: s1_daymean, bits_static, bits_dayprior, s2_daymean, s2_over_ceiling_static, mean_tries), `v2_compare_2022.csv` |
| Table 3, MCM tweets post-launch: s1 0.336% [0.242,0.441]; 2.96 [2.49,3.35]; no-repeat 2.66; s2 0.0607 (94%); mean 4.19 | `v2_forensics.json` / `v2_compare_2022.csv` (mcm_tweets), RESULTS_v2 §0 |
| Table 3, Kaggle all: 0.94% [0.73,1.19]; 4.44; 4.04; s2 0.0999 (154%); 4.20; 223 days | `v2_compare_2022.csv` (kaggle_all), RESULTS_v2 §0 |
| Table 3, Kaggle regular (≥70%, ≥60 d, screened): 0.092% [0.072,0.115]; 1.09; 0.98; s2 0.0405 (63%); 4.24 | `v2_compare_2022.csv` (kaggle_reg70_screened), RESULTS_v2 §0 |
| Table 3, MCM pre-launch: 0.864% → 4.32 bits; s2 0.0698 (108%, CI 0.062–0.078); mean 4.21 | `v2_compare_2022.csv` (pre_launch), RESULTS_v2 §2 |
| s1 > s0 on all 268 days | `v2_forensics.json` (days_s1_gt_s0_static = 268) |
| slate 2022-12-19 19%; drop top1 2.74, top10 2.55; median day 0.23% → 2.41 bits, 2.10 no-repeat; excl. launch week 2.97 | `exp/v2/out/v2_robustness.json` |
| ratio tweets/WB 0.94 [0.68,1.28]; s2 diff +1.19 pp [0.88,1.47]; guesses 3–6 −4.0, −8.5, −5.2, −0.8 pp | `v2_compare_2022.csv` (diff_*, ratio_*) |
| "3.44 bits" and "97.6% of ceiling" = superseded v0 values (all 358 MCM days) | `exp/out/human_forensics.json`, `exp/out/human_summary.csv` |
| ~0.3 bits from no-repeat prior | 3.05 − 2.75 (`v2_forensics.json`) |
| ε ≈ 0.32%, MI ≈ 0.035 bits | derived: ε = (2^3.0519 − 1)/2314 = 0.00315; MI = ε·log2 2315 = 0.0352 |
| Kaggle: 6,877,012 games, 977,501 users, 34 rows dropped, 320 days (#196–#515), 46% one-time users, sha256 1b476b08…d7c737 | RESULTS_v2 §1c, `exp/v2/data/kaggle_prep_log.json` |
| one-time posters 10.1% first-try (234× s0), 36.6% ≤2 (5.7× ceiling); 101–400 tweets 0.32% (screened 0.15%) | `exp/v2/out/kaggle_selection.csv` (view=posts) |
| 3 accounts with 262, 268, 272 first-try wins | `exp/v2/out/kaggle_cohorts.json` (users_ones_hist) |
| ≥70% cohort: 1,528 users; 53 (3.5%) with ≥3 wins = 85% of first-try wins; other 1,475: 0.120% [0.107,0.135] → 1.48 bits | RESULTS_v2 §3, `kaggle_cohorts.json` |
| ≥90% cohort: 85 users, 6 with ≥3 wins; screened 0.111% [0.058,0.195]; missing-as-failure 0.104% | `kaggle_cohorts.json` (cohort90_60*), RESULTS_v2 §3 |
| 2026: 56 days, ≈660k plays/day; 3.45 [3.30,3.62] vs 1/2406; 1.23 [1.07,1.40] policy-aware; WB users 2.39, 0.16 [−0.15,0.49]; s1 0.455%/0.217%; repeat ≈10%, new ≈4%, ≈440 unused; s0 0.19–0.20%; 91 answers outside list | RESULTS_v2 §4, `v2_forensics.json`, `v2_summary.json` (w2026_prior_params, priors_static) |
| Fig. 2 (v2_wordle_gamma) | `exp/v2/fig_gamma_v2.py` (inputs `exp/out/agent_metrics.csv`, `exp/v2/out/v2_compare_2022.csv`); prints Γ0 = 3.052 |
| Figs. 3, 4 (v2_kaggle_selection, v2_first_try_timeseries) | `exp/v2/wordlebot_analysis.py` / `kaggle_selection.py` (via `run_v2.sh`) |
| MCM cleaning table (App. B.2) | `exp/data/CLEANING.md`, `cleaning_log.json`; all MCM labels match NYT endpoint: `v2_summary.json` (mcm_vs_nyt_answer_mismatches = []) |

## LLM agents (Sec. 5.3, Table 4, App. B.5)
| number | source |
|---|---|
| wave 1: 40 games, 8 instances × 5, stratified, seed 2026; mean 3.375 [3.175,3.575]; Bayes 3.500; cons-rand 4.150; diff −0.125 [−0.35,0.10]; s2/3/4 .05/.60/.975 vs Bayes .05/.475/.975; crane 40/40; consistent after opener 84.2%; acq. eff. 91.9% | `exp/out/ai_pooled.json`; also `exp/v2/out/ai2_summary.json` ("old40") |
| wave 1: 15 inconsistent guesses, ≥5 candidates (median 13), 3.26 vs 3.18 bits; lymph (7), sloth (134); per-instance 3.0–3.8, consistency 58–100%; sure wins 27/27 | `exp/out/ai_pooled.json` ("inconsistent_guesses","per_player","sure_wins"), `exp/out/ai_per_guess.csv` |
| wave-1 rules: example request "crane"; duplicates example speed/abide | `exp/referee.py` (RULES string) |
| wave 2: 10 instances (q1–q10): O 4, R 3, M 3; 1128 requests; 100 games | `exp/v2/out/ai2_report.md`, `ai2_per_game.csv` |
| O: mean 3.675 [3.425,3.925]; Bayes 3.500; cons-rand 4.150; diff +0.175 [−0.075,0.425]; s .05/.45/.825; openers salet 20, crane 20 (q1,q3 salet; q2,q4 crane); consistent 79.4%; acq 92.3%; sure wins 27/28; first-guess 0/40 | `exp/v2/out/ai2_summary.json` (sets.O), `ai2_report.md` |
| O vs wave 1 same words: +0.30 [0.10,0.50]; s3 0.45 vs 0.60 | `ai2_summary.json` (comparisons.O_vs_old40_same_words) |
| R: mean 3.933 [3.633,4.233]; Bayes(b, allowed prior) 4.200; Bayes(a, 2315 prior) 3.833; cons-rand(b) 4.887 (no limit, unsolved in 10 → 11); diff −0.267 [−0.50,−0.033]; s .033/.267/.80 vs Bayes(b) 0/.10/.733; paired s3 diff +0.167 [0.033,0.30]; openers slate 20, crane 10; consistent 81.8%; acq 82.9%; sure wins 11/11; 0/30 first-guess | `ai2_summary.json` (sets.R), `exp/v2/REFEREE2.md` (Set R table) |
| R: 9/30 outside 2315 list; 21/30 inside; guess-2 ceiling 212/12972 = 0.0163; P(≥1 of 30) ≤ 0.39 | `REFEREE2.md`; derived 1 − (1 − 212/12972)^30 = 0.390 |
| M: mean 3.433 [3.200,3.667] (NOTE: the integration brief said 3.367; the analysis output is 3.433 = Σ_k(1 − s_k) with s = 0, .033, .567, .967, 1); Bayes same secrets 3.467; Bayes all 7776 3.3156; cons-rand same 3.707, all 3.7254; diff −0.033 [−0.30,0.233]; s .033/.567/.967 vs Bayes same 0/.533/1.0; ABCDE 30/30; consistent 94.5%; acq 95.8%; sure wins 24/24 | `ai2_summary.json` (sets.M), `ai2_report.md`, `REFEREE2.md` (Set M) |
| M: 238 feasible patterns; 720 all-distinct openers attain 238; ceiling 238/7776 = 0.0306; P(≥1 of 30) ≤ 0.61 | `REFEREE2.md`, `exp/v2/out/M_ceilings.json`; derived 1 − (1 − 0.0306)^30 = 0.606 |
| single-candidate conversion 89/90 = 27 + 27 + 11 + 24 of 27 + 28 + 11 + 24 | `ai_pooled.json`, `ai2_summary.json` (sure_win_conversion) |
| feedback verification: 7776² M pairs, 12972×30 R pairs, 2×10⁶ random pairs, 0 mismatches | `exp/v2/out/fb_verify2.json`, `REFEREE2.md` |
| memorization probe: 6/40 exact (comma, frame, mount, shame, solar, tangy), +6 same-set wrong-day; chance 0.017; 8.4 bits = log2(0.15·2315); recent 0/30; memory "~2024–early 2025" | `exp/v2/out/memorization_probe.md` |
| 140 games = 40 + 40 + 30 + 30; 18 game-playing instances = 8 + 10; 2 probe instances | as above |

## Certified contamination detection (Sec. Discussion "Certified contamination detection"; Sec. 5.3 probe paragraph)
| number | source |
|---|---|
| 6/40 date-cued recall; one-sided 95% Clopper–Pearson lower bound 0.06740; log2(0.0674·2315) = 7.29 bits; point estimate log2(0.15·2315) = 8.44 bits | `exp/v2/out/memorization_probe.md` (6/40); recomputed `scipy.stats.beta.ppf(0.05, 6, 35)` = 0.067401 → 7.2857 bits |

## Hidden-world engineering tasks (Sec. 6 "Hard Tasks", Tables 6–7, Fig. eng_summary, App. D)
All per-family numbers re-computed on 2026-12-27 by `exp/eng/<family>/analyze.py` (outputs unchanged by the re-run);
cross-family/condition numbers by `exp/eng/summary_fig.py` → `exp/eng/out/summary.{json,md}`.
| number | source |
|---|---|
| spec: 20 tasks/family, seeds 2027 + 600/300/400/500 + i (logic/control/fluids/airfoil), referee ports 8781–8784 | `exp/eng/ENG_SPEC.md`, family READMEs |
| logic: K=16, |O|=2, G=8; prior 10^9 draws, 374,143,642 accepted, 1,720,248 distinct, entropy ≥12.85 bits; s0=0.001397 [0.001396,0.001398]; log2 1/s0 = 9.48; ceiling binds K≤9; 720 relabellings | `exp/eng/logic/README.md`, `out/s0.json` |
| logic MC calibration table (K=4..20, greedy/random s, η; greedy η=0.978 at K=4, random 0.856; blind 2/1000) | `exp/eng/logic/out/calibration.json`, README table |
| logic official tasks: blind 0/20, random 17/20 (Γ 9.25, η 0.578), greedy 19/20 (Γ 9.41, η 0.588); MC random 0.537 (Γ 8.59), greedy 0.948 (Γ 9.41); reseeded random 64/100; median surprisal 11.3 vs 11.5 | `exp/eng/logic/out/ai_summary.json`, `ref_tasks.json`, README |
| logic AI: e1 7/10, e2 6/10, e3 10/10, e4 10/10; I = 11.34/10.31/12.24/11.18 bits; query eff 0.81/0.81/1.00/1.00; gates 2.4/2.1/6.3/6.3 | `exp/eng/logic/out/ai_report.md`, `ai_per_game.csv` |
| logic decomposition: e1 failures lg05, lg06, lg10 truth≠MAP, design=MAP; e2 failures lg14, lg15, lg17, lg20 truth=MAP (post. MAP prob 0.21–0.29), design≠MAP | `exp/eng/logic/out/ai_per_game.csv` |
| Circuit.lean 238 lines; equiv_iff (C:199), equiv_iff_denote (222), length_allAssign (182), truthTable_length (235); axioms propext/Classical.choice/Quot.sound; lake build OK; no sorry | `lean/MTI/MTI/Circuit.lean`; `lake build` and `#print axioms MTI.Circuit.equiv_iff` run 2026-12-27 |
| difftest 100,000 truth tables + 100,000 pairs (33,334 rewrite / 33,333 mutate / 33,333 random), 0 mismatches | `exp/eng/logic/out/difftest.json` |
| control: K=10; |O_freq| = 83×36 = 2988 (11.54 bits), |O_step| = 243 (7.92 bits); s0 = 0.0149 [0.0116,0.0192] (12,000 plants, held-out third), log2 1/s0 = 6.07; reference grid 6364 designs | `exp/eng/control/README.md`, `out/s0.json` |
| control refs official: blind 0/20, ZN 0/20, TL 0/20, SIMC 2/20 (Γ 2.75, L 79), random 14/20 (Γ 5.56, L 99), greedy 20/20 (Γ 6.07, L 107); pooled 80: greedy 0.963 (77/80), sweep 0.938, random 0.713, SIMC 0.037 (3/80), ZN/TL 0; calib greedy 57/60 = 0.95; K=2/4/6 greedy 0.33/0.73/0.80 | `exp/eng/control/out/analysis.json`, `analysis.md` |
| control AI: h1 6/10, h2 7/10 (mean queries 5.8, 5.7), h3 10/10, h4 10/10 (10.0); η 0.085/0.085/0.053/0.054 | `exp/eng/control/out/analysis.md` |
| control A failures: overshoot misses 17.6/13.6/12.6 % (c03, c04, c15), settling 20.09 vs 17.9, 63.18 vs 51.9, 22.53 vs 21.1, 25.97 vs 19.8, 62.89 vs 45.2 s (+7…+39 %); all margins met | `exp/eng/control/out/analysis.json` (players.*.per_task.grade) |
| hydraulics: 163,800 worlds; feasible 0.6597; 36,900 designs; |O|=16; K=8; s0 = 0.0877 [0.0862,0.0894]; log2 1/s0 = 3.51; EPANET max 0.14 m, 3597/3600 readings identical | `exp/eng/fluids/README.md`, `out/s0.json`, `out/VALIDATION.md` |
| hydraulics refs official: blind 3/20 (Γ 0.77), random K=8 10/40 = 0.25 (Γ 1.51), greedy K=2/4/6/8 0.20/0.45/0.80/0.95 (Γ 3.44 at K=8), identified 0.90 (18/20); calib greedy K=8 0.975 | `exp/eng/fluids/out/analysis.json`, `ANALYSIS.md` |
| hydraulics AI: v1 3/10, v2 1/10, v3 10/10 (L 23.2 → 5.8 exps), v4 10/10 | `exp/eng/fluids/out/ANALYSIS.md` |
| hydraulics conversion: Bayes design from own data succeeds 4 (v1) + 5 (v2) = 9/20; p_post submitted 0.40/0.35 vs Bayes 0.50/0.48; median consistent worlds 537.5 (v1), 222 (v2), 2.5 (v3), 1 (v4) | `exp/eng/fluids/out/player_conversion.json` (`player_conversion.py`) |
| airfoil: 225 worlds; |O| = 62 (5.95 bits); K=6; 3920 designs; s0 mean 0.0916 (0.062–0.098), exact; log2(1/0.0916) = 3.45; 6/20 infeasible task worlds, max 14/20; prior full-information 0.794 | `exp/eng/airfoil/README.md`, `out/calibration.json`; winnable flags `exp/eng/out/summary.json` |
| airfoil refs: K=1 random/info/decision 0.608/0.648/0.658; K=6 random 0.773, info/decision 0.794; instance successes 14/20 for all three at K=6; blind 1/20 | `exp/eng/airfoil/README.md` (family averages table) |
| airfoil validation: 0012 slope +9 %, 2412 α_L0 −0.14°, cd_min −14.5 % | `exp/eng/airfoil/README.md` |
| airfoil AI: w1 5/10, w2 5/10, w3 7/10, w4 6/10; fails all include cd (w1 5 incl. 1 cm, w2 5, w3 3, w4 4); p_post 0.464/0.454/0.418/0.576; p_bayes 0.564/0.682/0.474/0.623 | `exp/eng/airfoil/out/ai_analysis.md` |
| condition table: logic A 13/20 s 0.65 [0.43,0.82] Γ 8.86 [8.28,9.20] η 0.554, B 20/20 Γ 9.48 [9.23,9.48] η 0.593; control A 13/20 Γ 5.45 [4.86,5.78] L 64.2 η 0.085, B 20/20 Γ 6.07 [5.82,6.07] L 114.0 η 0.053; hydraulics A 4/20 Γ 1.19 [−0.12,2.25] L 31.4 η 0.038, B 20/20 Γ 3.51 [3.26,3.51] L 27.6 η 0.127; airfoil A 10/20 Γ 2.45 [1.71,2.94] L 15.8 η 0.155, B 13/20 Γ 2.83 [2.24,3.16] L 13.4 η 0.211 | `exp/eng/out/summary.json`, `summary.md` |
| pooled A 40/80 (50 %), B 73/80 (91 %); discordant B-only 34, A-only 1, McNemar p = 2.1e−9; per family p 0.0156/0.0156/3.05e−5/0.375; airfoil share of winnable A 0.714, B 0.929 | `exp/eng/out/summary.json` |
| airfoil reference Γ = log2(0.70/0.0916) = 2.93; blind −0.87; η ref 2.93/35.7 = 0.08 | derived from README values |
| 16 engineering instances (2 per condition × family); 36 subject instances total = 8 + 10 + 16 + 2 | player logs (`exp/eng/*/data/*log*.jsonl`, non-test players) |

## Not computed by the repo (from literature)
- 3.421 average / salet (Bertsimas & Paskov).
- Shannon quotations (Shannon 1948).
- Mastermind (Knuth 1976): citation only.
