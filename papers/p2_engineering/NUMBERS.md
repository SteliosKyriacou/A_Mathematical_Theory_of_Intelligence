# NUMBERS.md — provenance of every number in P2 (Hidden-World Engineering Design Tasks)

Paths relative to the repository root. This file keeps every number of the combined manuscript's engineering
section (inherited block below, verbatim from `paper/NUMBERS.md`) and adds the numbers that are new in P2.
Section references: §3 framework, §4 benchmark (Table 1 families, Fig. 1 refs vs K), §5 protocol, §6 results
(Table 2 results, Fig. 2 summary, Table 3 effort, Table 4 decomposition), §7 release, App. A proofs (Table 6 Lean map),
App. B–E families, App. F protocol.

Recompute: `for f in logic control fluids airfoil; do (cd exp/eng/$f && sh run_all.sh); done`, each family's
`analyze.py`, `exp/eng/fluids/player_conversion.py`, `exp/eng/summary_fig.py`, `exp/eng/analyze_r1.py`
(seed 2027, 10,000 cluster-bootstrap resamples; reads only committed outputs and `exp/transcripts/`).

## New or re-derived in P2
| number | where | source |
|---|---|---|
| R_max 16 / 115.5 / 17.3 / 7.8 bits; log2(1/s0) 9.48 / 6.07 / 3.51 / 3.45 | Abstract (7.8–115), Table 1 | `exp/eng/out/r1_analysis.json` (families.*.R_max_bits); s0 from `exp/eng/*/out/s0.json` |
| s0 range 0.0014–0.092 (abstract) | Abstract | logic 0.001397, airfoil family mean 0.0916 (Table 1) |
| hydraulics conditioned support ≈ 16.7 bits | App. D | derived: log2(0.6597 × 163,800) = 16.72 |
| feasible fraction 0.660 [0.648, 0.672] | App. D | `exp/eng/fluids/README.md` (Prior, feasibility and s0) |
| hydraulics blind design P2→350 mm, P13→200 mm, speed 1.00; catalogue 200–350 mm; budget 330,000 EUR; K=150/1200; eps 0.5/1.5/4 mm | App. D | `exp/eng/fluids/README.md` (rules §3, §5; s0 section) |
| hydraulics calibration table (random/greedy K=2..8: s, median consistent worlds, identified; calib greedy 0.250/0.375/0.775/0.975, random 0.075/0.188/0.338/0.375) | App. D Table | `exp/eng/fluids/README.md` (Calibration table), `exp/eng/fluids/out/analysis.json` |
| greedy pool ~120 configurations × 12 junctions; posterior design ≤800 worlds, screening on 80 | App. D | `exp/eng/fluids/README.md` (Calibration, Caveats) |
| successful designs per true world: a handful to ~1000 of 36,900 | App. D | `exp/eng/fluids/README.md` (Caveats) |
| control prior conditioned on T* ≤ 100 s, acceptance 0.991; 11,891 feasible of 12,000; blind design Kp 0.722, Ki 0.645, Kd 0.114, Tf 0.02; in-sample maxima 0.0169 / 0.0162 | App. C | `exp/eng/control/README.md` (Prior, s0) |
| control calibration table (official/calib/pooled: blind 0/20, 1/30; ZN, TL 0/20, 0/60; SIMC 2/20, 1/60, 0.037 [0.013,0.105], Γ 1.33; random 14/20, 43/60, 0.713 [0.605,0.800], 5.58; sweep 19/20, 56/60, 0.938 [0.862,0.973], 5.98; greedy 20/20, 57/60, 0.963 [0.895,0.987], 6.01; K=2/4/6 greedy 0.333/0.733/0.800, random 0.267/0.400/0.600) | App. C Table | `exp/eng/control/README.md` (Calibration table), `exp/eng/control/out/analysis.json` |
| control random experiments: type 50/50, ω logU[0.01,100], t U[0,100]; sweep [0.02,20] rad/s; step outputs clipped [−2,10] | App. C | `exp/eng/control/README.md` |
| airfoil: 80 sections (m 0–5, p 2/4/6, t 10–18 step 2) × 49 angles (−2..10 step 0.25) = 3920; 160 panels; 769 of 52,560 unconverged, 583 interpolated | App. E | `exp/eng/airfoil/README.md` (rules; Caveats 4) |
| airfoil validation: 0012 slope +9.4%/+8.8%, RMS ΔCl 0.063, mean |ΔCd|/Cd 8.8%; 2412 α_L0 −2.14 vs −2.0, cm −0.0527 vs −0.047, slope +7.0%, cd_min −14.5% | App. E | `exp/eng/airfoil/README.md` (Simulator validation) |
| airfoil specs: Cl* 0.30–1.00, cm_max 0.04–0.10, t_min 0.10–0.14, cd_max quantile 0.80 lowered by 0.05 until s0 ≤ 0.10 | App. E | `exp/eng/airfoil/README.md` (Task generation and s0) |
| airfoil family-average table (random 0.608/0.678/0.721/0.747/0.773; info 0.648/0.745/0.788/0.794/0.794; decision 0.658/0.780/0.794/0.794/0.794 at K=1/2/3/4/6) | App. E Table, Fig. 1 right | `exp/eng/airfoil/README.md` (Family averages), `exp/eng/airfoil/out/calibration.json` |
| live referee check greedy 14/20, blind 1/20 | App. E | `exp/eng/airfoil/README.md` |
| logic K=4 greedy Γ = log2(0.021/0.001397) = 3.91 bits | §4.6 | derived from `exp/eng/logic/out/calibration.json` |
| logic 917,340 singletons | App. B | `exp/eng/logic/README.md` (Caveats) |
| Circuit.lean 248 lines (current; the inherited 238 refers to the pre-revision file); theorem lines equiv_iff 199, equiv_iff_denote 222, length_allAssign 182, truthTable_eq_denote 239; axioms per theorem | App. B.1, Table 6 | `wc -l lean/MTI/MTI/Circuit.lean`; `lean/axioms_output.txt` lines 60–67 |
| decomposition table: Γ*(P_τ) 8.92/9.47 (logic A/B), 2.48/3.35 (hydraulics), 2.77/2.58 (airfoil); acquisition 0.49/−0.06, 0.96/0.09, 0.17/0.35; conversion 0.05/−0.02, 1.29/−0.17, 0.32/−0.25 bits | Table 4 | `exp/eng/out/r1_analysis.json` (posterior_expected_decomposition.per_condition: Gamma_star_tau, acq_loss_bits, conv_loss_bits) |
| effort ratios B/A active minutes: logic 2.5–10.2×, control 2.2×, hydraulics 2.3–3.0× | §6.3 | derived from effort (17.6, 72.5 vs 7.1; 25.4, 26.2 vs 11.6, 11.7; 79.0, 96.0 vs 32.4, 33.8) |
| batches: logic 16:40–17:53; control and airfoil dispatched 17:54 (airfoil ended by 18:03, control B by 18:21); hydraulics 18:21–19:58 PST, 27 Dec 2026 | §6.6 (i), App. F | `exp/transcripts/sessions.json` (started/ended) |
| hydraulics prompt contained "Do not create or edit any skills or memory entries"; no other batch did | App. F | `exp/transcripts/prompts.json` |
| /state requests only with own player ids | §5, App. F | grep of `exp/transcripts/{e,h,v,w}[1-4].jsonl` for `player=` (2026-12-27) |
| B instances' non-shell tools: write_file, patch, process_manage (own background scripts); h3/h4 skill_manage ×2 | §6.6, App. F | `exp/transcripts/AUDIT.md`, tool-call names in transcripts |
| A tool calls 68–171 (h2 68 … e1, e2 171) | App. F | `exp/transcripts/AUDIT.md` |
| skill-index line "research-paper-production: Use when asked to produce a full research paper."; system prompt sha256 f307b2… | App. F | `exp/transcripts/sessions.json` |

## Inherited from the combined manuscript (paper/NUMBERS.md, engineering section; unchanged)
All per-family numbers re-computed on 2026-12-27 by `exp/eng/<family>/analyze.py` (outputs unchanged by the re-run);
cross-family/condition numbers by `exp/eng/summary_fig.py` → `exp/eng/out/summary.{json,md}`.
| number | source |
|---|---|
| spec: 20 tasks/family, seeds 2027 + 600/300/400/500 + i (logic/control/fluids/airfoil), referee ports 8781–8784 | `exp/eng/ENG_SPEC.md`, family READMEs |
| logic: K=16, |O|=2, G=8; prior 10^9 draws, 374,143,642 accepted, 1,720,248 distinct, plug-in entropy estimate 12.85 bits (biased low); s0=0.001397 [0.001396,0.001398]; log2 1/s0 = 9.48; ceiling binds K≤9; 720 relabellings | `exp/eng/logic/README.md`, `out/s0.json` |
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
| condition table (η = Γ/L_used here is the superseded mean-L ratio, appendix-only now): logic A 13/20 s 0.65 [0.43,0.82] Γ 8.86 [8.28,9.20] η 0.554, B 20/20 Γ 9.48 [9.23,9.48] η 0.593; control A 13/20 Γ 5.45 [4.86,5.78] L 64.2 η 0.085, B 20/20 Γ 6.07 [5.82,6.07] L 114.0 η 0.053; hydraulics A 4/20 Γ 1.19 [−0.12,2.25] L 31.4 η 0.038, B 20/20 Γ 3.51 [3.26,3.51] L 27.6 η 0.127; airfoil A 10/20 Γ 2.45 [1.71,2.94] L 15.8 η 0.155, B 13/20 Γ 2.83 [2.24,3.16] L 13.4 η 0.211 | `exp/eng/out/summary.json`, `summary.md` |
| pooled A 40/80 (50 %), B 73/80 (91 %); discordant B-only 34, A-only 1, McNemar p = 2.1e−9; per family p 0.0156/0.0156/3.05e−5/0.375; airfoil share of winnable A 0.714, B 0.929 | `exp/eng/out/summary.json` |
| airfoil reference Γ = log2(0.70/0.0916) = 2.93; blind −0.87; η ref 2.93/35.7 = 0.08 | derived from README values |
| 16 engineering instances (2 per condition × family); 36 subject instances total = 8 + 10 + 16 + 2 | player logs (`exp/eng/*/data/*log*.jsonl`, non-test players) |

### Round-1 revision: engineering inference, worst-case R, ε (`exp/eng/analyze_r1.py` → `exp/eng/out/r1_analysis.json`; seed 2027)
| number | source key |
|---|---|
| R_max = min(K log2 max|O|, log2 |supp π|): logic 16.00; control 10·log2 2988 = 115.45; hydraulics min(32, log2 163800 = 17.32) = 17.32; airfoil min(35.73, log2 225 = 7.81) = 7.81 | families.*.R_max_bits (theory handoff A1) |
| Γ/R_max: logic A 0.554 B 0.593 ref 0.588; control 0.047 / 0.053 / 0.053; hydraulics 0.069 / 0.203 / 0.198; airfoil 0.313 / 0.362 / 0.376 | families.*.conditions.*.eta_max, reference.eta_max |
| Γ_ref = log2(s_ref/s0) with s_ref = greedy official 19/20, 20/20, 19/20, 14/20: 9.41, 6.07, 3.44, 2.93 | families.*.Gamma_star_ref |
| ε_ref = Γ/Γ_ref: logic A 0.942 [0.88,0.98] B 1.008; control A 0.898 [0.80,0.95] B 1.000; hydraulics A 0.346 [−0.04,0.65] B 1.022; airfoil A 0.835 [0.58,1.00] B 0.964 [0.76,1.08]; refs: logic random 0.983 (MC 0.913), control SIMC 0.453 random 0.916, hydraulics blind 0.224 random 0.439, airfoil blind −0.296 random 0.998 | families.*.conditions.*.eps_ref; derived Γ/Γ_ref |
| instance pairs A 7,6,6,7,3,1,5,5 vs B 10,10,10,10,10,10,7,6: sign 8/0 p = 0.0078; Wilcoxon exact 0.0078; Mann–Whitney exact 0.0019; paired t 0.0031; pooled diff 0.4125, cluster CI [0.25, 0.60] | instance_level |
| excluding airfoil: 6/6 pairs, p = 0.031; A 30/60, B 60/60 | instance_level_excl_airfoil |
| McNemar Holm: logic 0.047, control 0.047, hydraulics 1.2e−4, airfoil 0.375 | mcnemar_family_holm |
| posterior-expected decomposition: logic A p_bayes 0.674 p_sub 0.674 (acq 0.49 bits, conv 0.05 bits), B 0.989/0.989; hydraulics A 0.489/0.377 (0.96 / 1.29 bits), B 0.892/0.942 (Bayes routine restricted → lower bound); airfoil A 0.623/0.459 (0.17 / 0.32 bits), B 0.549/0.497; control not computed | posterior_expected_decomposition.per_condition |
| e2 failures near-ties: post_map vs design_post_prob differ by ≤ 0.004 (0.2276/0.2269, 0.2104/0.2099, 0.2949/0.2943, 0.2746/0.2708) | `exp/eng/logic/out/ai_per_game.csv` |
| active minutes (transcript first→last message) A/B: logic 7.1, 7.1 / 17.6, 72.5; control 11.6, 11.7 / 25.4, 26.2; hydraulics 32.4, 33.8 / 96.0, 79.0; airfoil 4.5, 3.2 / 8.0, 4.4; output tokens in sessions.json | effort; `exp/transcripts/sessions.json` |
| control s0 upper CI 0.0192 lowers Γ by log2(0.0192/0.01488) = 0.37 bits; hydraulics best excluded set 0.0579 (Wilson upper 0.0656) | derived; `exp/eng/fluids/out/s0.json` |
| v3 first request 03:49:49 UTC after v4 last 03:40:20 UTC | `exp/eng/fluids/data/referee_log.jsonl` |
| airfoil winnable: A 10/14, B 13/14 | `exp/eng/out/summary.json` |

## Round-2 revision (new numbers)
Recompute: `exp/eng/fluids/decomp_exact.py players` (or `players_from_log logs/decomp_exact_players.log`), `exp/eng/analyze_r2.py`,
`exp/eng/effort_r2.py`, `exp/eng/airfoil/feedback_r2.py`, the family `ladder.py` scripts, `exp/eng/ladders_r2.py`,
`exp/eng/control/s0_continuous.py`, `exp/eng/airfoil/selftest_xfoil.py`.

| number | where | source |
|---|---|---|
| instance tests: 8/8 pairs, sign p = 0.0078 (floor), Wilcoxon 0.0078, paired t 0.0031, mean diff 0.41 (t CI 0.19–0.63; sign-flip 0.20–0.65) | §6.2, abstract | `exp/eng/out/r2_analysis.json` (`instance_tests.all_families`) |
| without airfoil: 6/6, p = 0.031 (floor), 60/60 vs 30/60, diff 0.50 (t CI 0.24–0.76; sign-flip 0.30–0.90) | §6.2, abstract | `r2_analysis.json` (`instance_tests.excl_airfoil`) |
| McNemar p 0.016, 0.016, 3e-5, 0.38 (descriptive) | §6.2 | `exp/eng/out/r1_analysis.json` (`mcnemar_family_holm.*.p`) |
| B − reference CIs: logic −0.11..0.07, control −0.13..0.10, hydraulics −0.13..0.11, airfoil −0.32..0.23 | §6.2 | `r2_analysis.json` (`B_vs_reference`) |
| Table effort (wall, tool calls, fg. tool, tokens, USD) | Table `tab:effort` | `exp/eng/out/effort_r2.json` (sums over the two instances) |
| B CPU upper bound 88 core-hours = 16 × session wall time (Σ `core_minutes_upper_bound_16cores` over e3,e4,h3,h4,v3,v4,w3,w4 = 5263 core-min); 16 × foreground time (78) is NOT a bound (background processes ran between tool calls) | §6.2 | `effort_r2.json` |
| B foreground tool minutes 0.4 (w4) – 89.9 (v3); A logic input tokens 2.2 (e1) / 2.8 (e2) M vs B 0.5 M; compile commands in every B instance except w3 | §6.2 | `effort_r2.json` (`foreground_tool_minutes`, `context_tokens_total`, `compile_commands`) |
| Γ per USD (B/A) 208/54, 43/22, 24/1.3, airfoil 21/26; per wall-minute (B/A) logic 2.1/12.5, control 2.35/4.7, hydraulics 0.40/0.36 (B higher), airfoil 4.6/6.4 | §6.2, §7 | `r2_analysis.json` (`cost_normalized`) |
| decomposition Table `tab:decomp` (p̄, acq, conv, luck, CIs) | §6.3 | `r2_analysis.json` (`decomposition`) |
| hydraulics mean f_C 0.88 (min 0.07) A, 0.94 B; approximate routine 0.489 → exact 0.506 (0.586 conditioned) | §6.3, App. D | `r2_analysis.json` (`decomposition.fluids.*.extra`), `exp/eng/fluids/out/decomp_exact.json` |
| Poisson-binomial: hydraulics A Σp_sub 8.74 vs 4 (P = 0.015); logic A 13.5 vs 13 | §6.3 | `r2_analysis.json` |
| airfoil feedback used by w1 (A), w3 (B), w4 (B; msgs 19, 25, 33); not w2. Halves w1 2/5→3/5, w2 4/5→1/5, w3 4/5→3/5, w4 4/5→2/5; pooled A 6/10→4/10, B 8/10→5/10 | §6, App. airfoil feedback | `exp/eng/out/airfoil_feedback.json` (`confirmed_use`, `first_half`, `second_half`; first submission located from the first tool result with a revealed θ) |
| control continuous s0 check: in-sample 0.0174 vs 0.0169, held-out 0.0146 (0.0113–0.0189), 8638 designs | §4.4, App. C | `exp/eng/control/out/s0_continuous.json` |
| XFOIL rebuild: SHA-256 8961a814…, 579/579 points identical on 8 polars | §4.3, App. E | `exp/eng/airfoil/out/xfoil_selftest.json`, `build_xfoil.sh` |
| ladders Table `tab:ladders` (logic, control, hydraulics, airfoil) | §8 | `exp/eng/out/ladder_summary.json` ← `logic/out/ladder.json`, `logic/out/calibration.json`, `control/out/analysis.json`, `fluids/out/ladder.json`, `airfoil/out/ladder.json` |
| noisy logic tier: greedy s 0.65/0.88/0.97 (ε=0.05) and 0.42/0.66/0.84 (ε=0.1) at K=16/24/32, n=500 each (seeds 70,000,000–70,000,499); R_max 14.8/13.6 at K=16; ceiling 1; noiseless K=16 0.95 | §8 | `exp/eng/logic/out/ladder.json` (`noisy`), `python ladder.py noisy --n 500 --workers 12` |
| conditioned airfoil fresh test set: s0 0.108, decision-greedy 0.80/0.97/1.00 (K=1,2,6) | §8 | `exp/eng/airfoil/secrets/private/test-r2/calibration.json` (git-ignored; regenerate with `fresh_set.py`) |

## Final version (new or corrected numbers)
Recompute: `exp/eng/analyze_r2.py`, `exp/eng/airfoil/feedback_r2.py`, `exp/eng/logic/gamma_star_se.py`, `exp/eng/test_noisy_logic.py`.

| number | where | source |
|---|---|---|
| logic Γ*_K estimate: K=4 s_post 0.02197 ± 0.00020 (MC SE, n=1000), Γ_G 3.975 ± 0.013 bits (95% 3.95–4.00), gap to ceiling 0.025 bits = 1.8 SE; K=2 estimate 2.004 exceeds ceiling 2 by 0.004 bits (2.7 SE); K=3 2.995 ± 0.011 | §7, Table `tab:ladders` | `exp/eng/logic/out/gamma_star_se.json` |
| hydraulics A acquisition − conversion 0.31 bits (paired task bootstrap 95% CI 0.07–0.57; positive in 99.5% of resamples); per instance acq/conv v1 0.55/0.37, v2 0.93/0.50; logic acq e1 0.41, e2 0.61 (conv 0.000, 0.001) | §6.3, App. D | `r2_analysis.json` (`A_acquisition_minus_conversion`) |
| hydraulics exact Bayes design given the player's own data succeeds on the true world: A 11/20, B 20/20 | App. D | `exp/eng/fluids/out/decomp_exact.json` (direct output of `decomp_exact.py players`; field `bayes_design_success_on_truth`), `r2_analysis.json` |
| hydraulics reference identity: p̄_ref 0.975 = official greedy run (approximate routine experiments), fn02 K=8 posterior 2 worlds, p_Bayes 0.5, exact design fails on truth → 19/20 (19.5 expected); re-run greedy with exact design 20/20; sensitivity A acquisition log2(1/0.586) = 0.77 bits | Table `tab:results` note, Table `tab:decomp` | `exp/eng/fluids/out/decomp_exact.json` (`greedy_official`, fn02, K=8), `exp/eng/fluids/out/ladder.json` |
| posterior-success pairs: B > A in the 4 logic/hydraulics pairs and the w2/w4 pair; w1/w3 reversed (p̄_sub 0.464 vs 0.418); control n/a | §6.2 | `r2_analysis.json` (`decomposition.*.per_instance`) |
| B vs reference "no detectable difference": CIs exclude a B deficit larger than 11–13 pp (lower limits −0.110, −0.126, −0.130) | §6.2 | `r2_analysis.json` (`B_vs_reference`) |
| noisy tier Wilson 95%: ε=0.05 K=16/24/32 0.60–0.69, 0.84–0.90, 0.95–0.98; ε=0.1 0.38–0.46, 0.62–0.70, 0.80–0.87 | §7 | `exp/eng/logic/out/ladder.json` (`noisy.rows[*].s_ci95`) |
| noisy referee check: ε=0.1 rules state 0.8480 bits/answer; K=32 token 32 queries then 409; K=40 refused (cap 32); state rebuilt after restart | §7, §8 | `exp/eng/test_noisy_logic.py` (run on test port 8795 from a scratch clone: ALL NOISY-TIER TESTS PASSED) |
| airfoil decision-greedy vs s*: K=1 0.658 vs 0.668 (0.010, 0.02 bits); K=2 0.780 vs exact s*_2 0.794 (0.014, log2(0.794/0.780) = 0.03 bits); optimal K≥3; candidate pool = 48 highest-entropy experiments per step | §7 | `ladder_summary.json` (`airfoil.uniform.ladder`); pool: `exp/eng/airfoil/world.py` (`greedy_chooser`, `topn=48`) |
| hydraulics ladder exact-design fraction 0 (K≤2), 0.5 (K=3), 0.95 (K=4), 1 (K≥5) | Table `tab:ladders` caption | `ladder_summary.json` (`fluids.ladder_official[*].exact_fraction`) |

## Round-4 final (exact values from the companion paper's computation on P2's tasks)
Source: `exp/eng/predictions/` (P1 §Predictions; `run_airfoil.py`, `run_logic.py`, `report.py` → `results.json`, `out/airfoil.json`, `out/logic.json`; summary `RESULTS.md`). Values below re-read from `results.json`, not from RESULTS.md.

| number | where | source |
|---|---|---|
| airfoil exact s*_2 = 0.7938 (uniform prior; = full-information value on every task, `opt_better_tasks` 20) → Γ*_2 = log2(0.794/0.0916) = 3.12 bits; exhaustive over all 3920 first and second experiments | §7 text, Table `tab:ladders` (K=2 row) + caption, Fig. `fig:ladders` legend "exact", Limitations, intro | `results.json` (`airfoil.uniform.opt2` = 0.79378, `V_nominal[1]` = 0.79378); per task `out/airfoil.json` (`records[*].opt2`) |
| airfoil exact s*_1 = 0.668 (unchanged; agrees with P2's ladder) | §7 | `results.json` (`airfoil.uniform.opt1` = 0.66756) |
| conditioned airfoil (official specs, feasibility-conditioned prior): s*_1 = 0.842, s*_2 = 1 | §7 conditioned tier | `results.json` (`airfoil.conditioned.opt1` = 0.84179, `opt2` = 1.0000) |
| logic exact: s*_K = 2^K s0 for K ≤ 3; goal-V lookahead attains V(16) = 0.02236 at K=4 (upper bound for any 4 queries) → Γ*_4 = log2(0.022363/0.001399) = 3.998 bits (P1's unpooled s0 = 0.001399) | §7, Table caption, tiers, intro, Limitations | `results.json` (`logic.curves.goalV[4]` = 0.022363, `logic.V_2K[4]` = 0.022363, `logic.sep[0..2].opt`) |
| logic V(2^K) upper bound: 0.0447 (K=5), 0.1433 (K=7), 0.3474 (K=9); ceiling min(1,2^K s0) 0.045/0.179/0.716 | Table `tab:ladders` caption, §7 | `results.json` (`logic.V_2K`) |
| logic K=9: reference s_G 0.317 within log2(0.347/0.317) = 0.13 bits of V(512); Γ*_9 ∈ [7.83, 7.96] bits (log2(0.317/0.001397), log2(0.3474/0.001397)) | §7 | derived: `ladder_summary.json` + `results.json` |
| deterministic (lowest-row) info-max at K=4: 0.01899, log2(0.02236/0.01899) = 0.24 bits below V(16); P2 greedy breaks ties uniformly at random (0.02197) | §4.5, Table caption, §7, Limitations | `results.json` (`logic.curves.info[4]`); tie rules: `exp/eng/logic/agents.py` l.94–95, `logic/ladder.py` l.66 (random); `predictions/run_logic.py` l.2, 96 (argmax = lowest row) |
| logic 20 official tasks slightly easier for the reference: p̄_ref 0.961 (Table `tab:decomp`) vs prior 0.9448 posterior-expected → "0.94" (Table `tab:ladders`, K=16; realized 948/1000) | App. B | `r2_analysis.json` (decomposition), `logic/out/calibration.json` (`successes` 948) |
| airfoil conversion: B 0.14 bits vs 0.00 (logic, hydraulics B); A 0.44 vs hydraulics A 0.42 | §6.3 | Table `tab:decomp` (`r2_analysis.json`) |

## From the literature (not computed by the repo)
- PID tuning rules (Ziegler–Nichols 1942; Tyreus–Luyben PID settings as tabulated in Luyben & Luyben 1997; SIMC, Skogestad 2003): citations only.
- NACA 0012 data (Ladson 1988), NACA 2412 summary (Abbott & von Doenhoff 1959): validation targets.
