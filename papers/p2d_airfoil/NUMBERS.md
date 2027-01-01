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

## Round-1 revision (reviews/p2d/round1/R1.md)

`numbers_r1.json` = `papers/p2d_airfoil/numbers_r1.json`, written by `papers/p2d_airfoil/scripts/p2d_r1.py` (no XFOIL;
reads G, the revealed set, `exp/eng/airfoil_bez/out/references_tasks.json` (RT) and, when present,
`exp/p2x/out/analysis/airfoil/r1_prior.json` (PRIOR; `exp/eng/airfoil_bez/r1_prior.py --bound-only`) and
`exp/p2x/out/analysis/airfoil/r1_regrade.json` (RG; `exp/eng/airfoil_bez/r1_regrade.py`)).

| number | value | source (key in numbers_r1.json unless stated) |
|---|---|---|
| posterior-expected success per cell, t-CI, ratio to ceiling, diff vs reference, sign-flip p | Table 2 | `cells.<tier>_<model>_<cond>.{s_post,ci,ratio,vs_ref_diff,vs_ref_p}` |
| headline: opus-5-6 hard B 0.39 [0.28, 0.50], 0.71 of 0.546; vs ref −0.046, p = 0.29 | | `cells.hard_opus-5-6_B` |
| opus-5-6 medium B 0.86 [0.81, 0.91]; vs ref −0.03, p = 0.36 | | `cells.medium_opus-5-6_B` |
| reference posterior-expected 0.435 (0.80 of ceiling) / 0.891 | | `hard_ref_post_mean`, `hard_ref_post_ratio`, `medium_ref_post_mean` |
| SE ratio posterior/realised: median variance ratio 0.19 → 0.44 | | `var_ratio_median` (sqrt) |
| A–B sign-flip (Holm): opus-5-6 hard +0.16 (0.023), medium +0.29 (<0.001); opus-5-5 hard +0.14 (0.030); haiku-5-5 hard +0.06 (0.047) | | `a_vs_b_spost` |
| model contrasts on s_post: 29 of 40 significant, 27 involve Haiku, 2 opus-5-6 > opus-5-5 (hard A +0.10, p_Holm 0.02; medium B +0.19, <0.001) | | `contrasts_spost_sig`, `n_contrasts_spost_sig`, `contrasts_spost_sig_nonhaiku` |
| McNemar: 11 significant contrasts (all Haiku) | | numbers.json `contrasts_sig` |
| S1/S2: McNemar 12 / 10 contrasts (all Haiku; no A–B); s_post: S1 adds sonnet-5-6 medium B > opus-5-6 B (+0.10), > opus-5-5 B (+0.22), > own A (+0.26); a3bB1 0.87 vs a3bB2 0.57 | | `sens_contrasts`; session means computed in session with `p2d_paper.load()` |
| pooled acq./conv. hard 0.34/0.38 and 0.13/0.19; medium 0.69/0.71 and 0.39/0.51 | | `pool_<tier>_<cond>` |
| 55/400 games s_post > s_post_lib (16 hard, 39 medium; 37 successes; max 0.33) | | `n_beat_lib_bayes*`, `max_beat_lib_bayes` |
| ceiling comparison: 16 successes needed; P(flag) 0.017 at the ceiling, 0.13 at 1.2× | | `ceiling_k_needed`, `ceiling_power_at_ceiling`, `ceiling_power_at_1p2` |
| submitted designs beat library blind value: ≥ 14/200 hard, ≥ 7/200 medium (lower bounds; 50 games exact), by ≤ 5 worlds; 8/20 hard tasks; set s0 0.109 → ≥ 0.118; ceiling 0.546 → ≥ 0.588 | | `prior.*`, `prior_hard_max_excess_worlds` (PRIOR) |
| reference information on the set: hard realised 1.99, Shannon 1.95, min-entropy 2.32 (5 outcomes); medium 4.24 / 3.76 / 4.26 (19.2 outcome sequences) | | `<tier>_ref_I_{realised,shannon,minentropy}`, `<tier>_ref_n_outcomes_mean` |
| player information pooled: hard 1.64 (A), 1.84 (B); medium 2.55, 2.53 | | `pool_<tier>_<cond>.I` |
| medium: 175/197 two-experiment games measured the same shape twice; 178 measured Cl twice | | `medium_two_exp_same_shape`, `medium_two_exp_both_cl` |
| accepted specs: hard Cl* ≥ 0.73 64 % (prior accepted) vs 31 % stated, 19/20 eval; ρ ≥ 0.90 96 % vs 56 % stated, 20/20 eval; medium ρ ≥ 0.98 65 % of eval | | `spec_hard`, `spec_medium` (stated-prior shares computed analytically from `world.draw_spec_raw`) |
| ladder K = 0: 44/300 = 0.147 vs 0.106; Poisson-binomial P = 0.017 (one-sided), 0.034 (two-sided); medium 0.173 vs 0.180; K = 1 realised 0.420 vs posterior 0.409 | | `ladder0_<tier>` |
| lift-margin failures 40 (hard 28, medium 12), 32 below window, 8 in window | | `liftmargin_<tier>` |
| failure attribution (Table 3) | | numbers.json `<tier>.pool_<cond>.{fail_checks,n_cl_low,n_inwin,inwin_checks,lm_below}` |
| success by session position: B first five 0.39 / 0.36 (post), last five 0.37 / 0.34 | | `position_B` |
| NC observed 3 times (a4aA1 bh02, a4aB1 bh05, a4aB2 bh13; all failed) | | `nc_observed` |
| off-design lift of submissions 0.82 / 1.03 / 1.13 (p10/50/90) | referee log (computed in session) |
| pass 3 in campaign: 7 experiments, 7 design points, 12 off-design points | referee log `xfoil_pass`, `detail.*.pass` |
| slices: failing criteria in light-blue cells; NC cells | `exp/p2x/figs/fig_p2d_slices_bh10_cells.json` |
| Re-verified references (31 Dec 2026): Huyse et al. 2002 AIAAJ 40(9) 1764–1772, 10.2514/2.1881; Li, Huyse & Padula 2002 SMO 24(1) 38–50, 10.1007/s00158-002-0212-4; Sharpe & Hansman 2025 arXiv 2503.16323; Bonnet et al. NeurIPS 2022 D&B, 10.52202/068431-1705; Drela MSES 3.05 user guide 2007; Chen et al. 2024 arXiv 2407.21320; Pandey et al. 2025 arXiv 2501.06327; Yue et al. 2025 arXiv 2505.04997; Selig et al. 1995 SoarTech | | web |
| grade stability: 139 near-threshold submissions (cd 32, cl 84, cm 21, off 20); |ΔCd| 0.19 % / 0.62 % / 1.9 %; |ΔCl| 0.0012 / 0.0054 / 0.014 (median/p90/max) | | `regrade.n_near`, `regrade_dcd`, `regrade_dcl` (RG) |
| grades changed 8 (200 panels) / 7 (240); 11 either, 4 both; 7 success→fail, 4 fail→success; 3 via non-convergence | | `regrade.n_flip_200`, `regrade.n_flip_240`, `regrade_n_flip_either`, `regrade_n_flip_both`, `regrade_n_s2f`, `regrade_n_f2s`, `regrade_flip_details` |
| max cell change 2 (opus-5-6 medium A at 200); tier totals hard 34/32/33, medium 94/94/94 | | `regrade_max_cell_change`, `regrade_cell_changes`, `regrade_total_<tier>` |

## Round 2 (reviews/p2d/round2)

Sources: `exp/p2x/out/analysis/airfoil/r1_prior.json` (PRIOR; re-run with `r1_prior.py --bound-only` reading only deposited caches, incl. `p2d_worldmap_cache.jsonl`), `exp/p2x/out/analysis/airfoil/r2_regrade.json` (R2; `exp/eng/airfoil_bez/r2_regrade.py`, MTI_XFOIL_TIMEOUT=3000, nice 10, 6 workers).

| number in paper | where | key |
|---|---|---|
| ceiling with submitted designs ≥ 0.588; set s0 ≥ 0.118; bh10 a4aB1 12/108 vs library 11/108 | §4, Table 1, Fig. 10 | PRIOR `set_ceiling_cont_lb_hard`, `set_s0_cont_lb_hard`, `per_task.bh10` |
| bound loose: 50/400 games exact; median hard game graded in 43 of 108 worlds | §4 | PRIOR `n_exact`; median of `games[tier=hard].n_graded` |
| best cell ≤ 0.66 of true ceiling (0.390/0.588); reference ≤ 0.74 (0.435/0.588) | abstract, §1, §6.2, §8 | numbers_r1 `cells.hard_opus-5-6_B.s_post`, `hard_ref_post_mean` / PRIOR |
| sign-flip p per cell (Table 2 "vs. ref. (p)") | Table 2 | numbers_r1 `cells.*.vs_ref_p` |
| A position: first 0.225 / 0.245 (post), later 0.269 / 0.262 | §6.4 | numbers_r1 `position_A` |
| headline s̄_post 0.390 / 0.364 / 0.384 (160/200/240) | §3.5, Table 6 | R2 `head_mean_{160,200,240}` |
| 31 (20 s→f) / 27 (14 s→f) of 547 world grades change; 13 / 12 games; max 0.17 | §3.5, Table 6 | R2 `head_flips_{200,240}`; per-game from `rows[kind=head]` |
| design points not converged 0 / 28 / 19 | §3.5, Table 6 | R2 `rows[kind=head][npan].n_nonconv` (sum), `head_flips_*.nonconv` |
| library s0 0.109 / 0.106 / 0.102; ceiling 0.546 / 0.528 / 0.509 | §3.5, Table 6 | R2 `blind_mean_*`, `ceiling_lib_*` |
| 14 (11 s→f) / 20 (18 s→f) of 2,160 blind world grades change | §3.5, Table 6 | R2 `blind_flips_{200,240}` |
| headline / library ceiling 0.71 / 0.69 / 0.75 | §3.5, Table 6 | R2 `head_mean_*` / `ceiling_lib_*` |
