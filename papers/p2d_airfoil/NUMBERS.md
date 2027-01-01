# P2d paper: number → source map

All paths relative to the repository root. `numbers.json` = `papers/p2d_airfoil/numbers.json`, written by
`papers/p2d_airfoil/scripts/p2d_paper.py stats` from `exp/p2x/out/results_final.json` (R),
`exp/p2x/out/analysis/airfoil/per_game.json` (G), `exp/p2x/revealed/p2d/{tasks.json,set_refs.json,referee_log.jsonl}`.
Family constants: `exp/eng/airfoil_bez/README.md` (README), `exp/eng/airfoil_bez/out/references.json` (REF),
`exp/eng/airfoil_bez/out/live_check.json` (LIVE), `exp/eng/airfoil_bez/out/blind_opt.json` (BO).

## Family (Sections 1–3, Appendix A)

| number | value | source |
|---|---|---|
| worlds; bits | 108 = 3·2·2·9; log2 108 = 6.75 | README "hidden world" |
| alphabet; bits per experiment | 5; log2 5 = 2.32 | README "experiments" |
| bin edges cl / cd / cm / xtr | 0.45/0.65/0.85; 0.007/0.009/0.012; −0.09/−0.06/−0.03; 0.15/0.35/0.55 | README |
| design ranges, validity | see Section 3.1 | README "design vector", "validity"; `bez.py` BOUNDS |
| NACA 2412 fit max error | 3e-4 c | README "spec" |
| spec prior (cl*, cm cap, t_min, τ, ρ) | README "spec prior" | `world.py draw_spec_raw` |
| spec acceptance 5.8 % hard, 51 % medium | README "spec prior" |
| library 325 shapes × 45 angles = 14 625 designs; 3 900 polars; 22.5 CPU-s/polar | README "Candidate library" |
| XFOIL pass fractions 89.4/6.5/2.6/1.6 %; 1.1 % ≤ 11.5°; 5.7 % Re 3e5 N 9; ≤ 2.4 % elsewhere | README "XFOIL robustness"; LIVE |
| 60/60 bit-identical; 30/30 off-grid (28/1/1); 2.0 s mean, 2.6 s p90 | README; LIVE |
| polar CPU 12 / 38 / 325 s (median/p90/p99) | README |
| campaign CPU 0.8 s per experiment, 2.3 s per submission | referee log, non-cache-hit counted calls (computed in the session with `p2d_paper.load()`; 578 experiments, 399 submissions) |
| blind_opt 0.0926 → 0.1019 (+1/108), 12 240 CPU-s | README; BO |

## Tiers and references (Section 4, Tables 1, 5)

| number | value | source |
|---|---|---|
| prior s0 hard / medium | 0.106 / 0.180 (0.1797) | README; R references airfoil/a,b `s0_prior` |
| log2(1/s0) prior | 3.24 / 2.47 | computed |
| prior ceilings K=1 | 0.530 / 0.886 | README; R `ceiling_prior` (hard) |
| ladders (Table 5) | README tables; REF |
| decision-greedy prior 0.420 [0.37,0.48] / 0.910 [0.87,0.94] | README |
| info revealed 1.95 bits (dec.), 2.27 (info); 2^1.95 s0 = 0.41 | README |
| set s0 0.1093 / 0.1796 | R references `s0`; numbers.json hard.s0, medium.s0 |
| set s0 per task min–max 0.093–0.148 / 0.130–0.222 | numbers.json `s0_task_min/max` |
| set ceiling hard 0.546 (0.5463) | R references airfoil/a `ceiling`; numbers.json `ceiling_K1_set` |
| medium ceiling at K=2: 1; 0.881 = K=1 rung | numbers.json medium `ceiling_K2_set`=1, `ceiling_K1_set`=0.8810; RESULTS.md §2 |
| 25 s0 ≥ 3.2 on every medium task | 25 × 0.1296 = 3.24 (numbers.json medium `s0_task_min`) |
| blind realised on set 2/20, 3/20 | numbers.json `blind_true_set` |
| median library successes 39.5 / 58.5 | numbers.json `lib_succ_median` |
| Bayes dec. on set 9/20, 18/20; info 2/20, 11/20; random 5/20, 6/20 | numbers.json `bayes_*_set_k` |
| GP-BO tat 5/20, 10/20; const 0/20, 6/20 | numbers.json `gpbo_*_set_k` (R `gpbo_tat_set` 0.25/0.50) |
| Γ of reference 2.04 / 2.33 bits | log2(0.45/0.1093), log2(0.90/0.1796) |
| ceiling in bits 2.32 | log2(0.5463/0.1093) |

## Protocol (Section 5)

| number | value | source |
|---|---|---|
| commitment pushed 21:00:23 UTC; round 35287126; generated 21:06 | `exp/p2x/COMMITMENTS.md` P2d section |
| reveal verified MATCH | `exp/p2x/revealed/VERIFY.log` |
| 60 sessions, 400 designs, all submitted | R cells (airfoil: `sessions_ran`, `submitted`); `exp/p2x/sessions.jsonl` (60 airfoil records, all exited) |
| timeouts 150 / 240 min | `exp/p2x/run.py` HARD_TIMEOUT |
| B rule text | `exp/p2x/run.py` NO_SIM["airfoil"], `_b_rules` |
| audit findings (which xfoil blocked; a3bB2 numpy; no cross-player GET) | `exp/p2x/out/AUDIT.md` §2–3 |
| 0 symbol / grade mismatches | numbers.json `sym_mismatch`, `grade_mismatch` |

## Results (Section 6, Tables 2–3, Figures 5–8)

| number | source |
|---|---|
| every k/20, s, CI, Γ, s/c̄, s_ref − s, Ī, acq., conv., USD/task (Table 2) | numbers.json hard/medium.cells (from R cells) → `tab_results.tex` |
| ceiling-test P (0.74 opus-5-6 B; ≥ 0.99 others) | R ceiling_tests; numbers.json `ceiling_tests` |
| 16 successes needed for P < 0.05 (15: 0.0504) | Poisson-binomial tail over per-task min(1, 5 s0_task), computed in session (same as R's test) |
| model contrasts (11 significant, all Haiku vs larger) | numbers.json `contrasts_sig` (R contrasts) |
| A vs B McNemar (opus-5-6 hard 0/6, p 0.031, p_holm 0.16; medium 0/5, p 0.063, p_holm 0.31) | numbers.json `a_vs_b` |
| pooled B successes 28, 21, 19, 6, 2 of 40 | sums of numbers.json cells |
| failure-mode percentages (Table 3) | numbers.json pool_A/pool_B `fail_checks` → `tab_failmodes.tex` |
| median |ΔCl| hard 0.046; 52 % of hard designs meet Cd cap | numbers.json `outcomes` |
| single-criterion failures: haiku-4-5 14/77 (63 multi); others 40/73, 25/41, 19/35, 23/46 | computed in session from referee log (`p2d_paper.load()` subs) |
| opus-5-6 B hard: 9 of 10 failures miss Cl window | numbers.json hard.cells.opus-5-6_B.fail_checks.cl_ok = 9 |
| 597 experiments, 577 Cl; haiku-4-5 cd 9, cm 11 | numbers.json `quantities_by_model`, `quantities_all` |
| experiment on submitted shape 84/70/96/93 % | numbers.json `exp_vs_submit` |
| median |α_exp − α_sub| 0.74° / 0.55° | computed in session (last experiment vs submission) |
| Ī ranges 1.4–2.4 / 2.2–2.8; opus-5-6 B 2.42 | numbers.json cells `I_bits` |
| pooled acq./conv. 0.34/0.38, 0.69/0.71; 0.13/0.19, 0.39/0.51 | numbers.json pool_A/pool_B `acq`, `conv` |
| reference posterior 0.44 / 0.89 | numbers.json `bayes_dec_post_mean` |
| S1 sonnet-5-6 medium B 15/20 → 10/10; S2 opus-5-5 medium B 14/20 → 8/10 | `exp/p2x/RESULTS.md` §6 |
| cost 65.38 total; per model 1.45, 3.54, 10.48, 26.61, 23.30 | numbers.json `cost_total`, `cost_by_model` |
| B/A cost ratio 2–11 (larger models) | Table 2 USD/task |

## Designs (Section 7, Figures 9–12)

| number | source |
|---|---|
| task selection rule, typical failures | `exp/p2x/cfd_figs.py select` |
| bh10 spec, world; submissions' Cl, Cd, cap, α, experiments | `exp/p2x/revealed/p2d/tasks.json`, referee log (printed in session) |
| opus-5-6 B bh10 geometry t/c 0.115 @ 0.26, camber 0.039 @ 0.44 | figure title, `exp/p2x/figs/cfd/fig_cfd_bh10_opus-5-6.pdf` |
| blind bh10: camber 4.2 % @ 38 %, α 2.5° | `bez.props` of tasks.json blind_design |
| worldmap counts bh10 11 / 11 / 12 / 0; bm02 24 / 24 / 23 / 0 | `figs/worldmap_bh10.json`, `figs/worldmap_bm02.json` |
| slices: base design, 33 polars, band widths/shifts | `exp/p2x/figs/fig_p2d_slices_bh10.{pdf,json}` (read off the figure) |
| bm02 typical failure drag within 2 % of cap (0.00674 vs 0.00684) | referee log |
| successful-design geometry percentiles (128 designs) | computed in session with `bez.props` over referee-log submissions |
| bm01 drag 0.0086–0.0104, cap 0.0105 | referee log |

## Verified references

New entries verified by web search on 31 Dec 2026 (title, venue, volume, pages, DOI): Kulfan 2008 (JAircraft 45(1)
142–158, 10.2514/1.29958); Sobieczky 1999 (NNFM 68, 71–87); Derksen & Rogalsky 2010 (AES 41(7–8) 923–930);
Masters et al. 2017 (AIAAJ 55(5) 1575–1589); Samareh 2001 (AIAAJ 39(5) 877–884, 10.2514/2.1391); Hicks & Henne 1978
(JAircraft 15(7) 407–412, 10.2514/3.58379); Drela & Giles 1987 (AIAAJ 25(10) 1347–1355); van Ingen 2008 (AIAA
2008-3830); Drela 1998 (Frontiers of CFD 1998, 363–381); Jones, Schonlau & Welch 1998 (JGO 13, 455–492); Farin 2002
(CAGD 5th ed.). Holm 1979, McNemar 1947, Wilson 1927 are standard. Entries copied from `papers/p2_engineering/refs.bib`
were verified for that paper.
