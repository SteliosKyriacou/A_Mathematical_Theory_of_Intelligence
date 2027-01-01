# NUMBERS.md — P2b (control, hard tiers): every number in the paper and its source

Sources (paths relative to the repository root):

* **RF** = `exp/p2x/out/results_final.json` (campaign analysis, `exp/p2x/analyze_p2x.py`); human-readable copy `exp/p2x/RESULTS.md` § "P2b control".
* **PN** = `exp/p2x/out/analysis/control/p2b_numbers.json` (this paper, `exp/p2x/p2b_figs.py`; keys given below).
* **AC** = `exp/p2x/out/analysis/control/acq_conv.jsonl` (first version, in-sample; superseded by CF below, kept for the bias comparison).
* **LD** = `exp/p2x/out/ladders.json` (reference ladders, `exp/p2x/ladders.py`), per-task reference runs `exp/p2x/revealed/p2b/p2x_ref_runs.jsonl`.
* **P2C** = `exp/eng/control/README.md`, `exp/eng/control/out/analysis.json`, `papers/p2_engineering/app_control.tex` (companion benchmark: prior, s0, classical engineers at K = 10).
* **AU** = `exp/p2x/out/AUDIT.md`, `exp/p2x/out/INCIDENTS.md`; **SJ** = `exp/p2x/sessions.jsonl`; **TR** = `exp/p2x/transcripts/`.
* **RV** = `exp/p2x/revealed/p2b/{tasks.json,referee_log.jsonl}`, `exp/p2x/revealed/VERIFY.log`, `exp/p2x/COMMITMENTS.md`.

Table rows `tab_cells_rows.tex`, `tab_pooled_rows.tex`, `tab_tasks_rows.tex` and all figures in `figs/` are written by `exp/p2x/p2b_figs.py` (no hand transcription).

## Family, prior, information (Sections 1–2)

| number | value | source |
|---|---|---|
| frequency-test outcomes | 83 × 36 = 2988 (11.54 bits) | P2C rules; `exp/eng/control/plant.py` O_SIZE |
| step-test outcomes | 243 (7.92 bits) | same |
| s0 | 0.0149 (95% CI 0.0116–0.0192); analysis uses 0.015 | P2C `out/s0.json`; RF `references.control/a.s0` |
| log2(1/s0) | 6.07 bits | P2C |
| R_max | 34.6 bits (K = 3), 23.1 bits (K = 2) | 3·11.545, 2·11.545; PLAN.md §1 |
| ceiling | 1 at every K ≥ 1 | RF `references.control/*.ceiling` |
| K = 10 references (calibration 60 plants; P2 set 20) | greedy 57/60 (20/20), random 43/60 (14/20), SIMC 1/60 (2/20), ZN/TL 0/60 (0/20); pooled Γ 6.01, 5.58, 1.33 | P2C `app_control.tex` Table `control-calib` |

## Reference ladder (Table 1)

| number | value | source |
|---|---|---|
| greedy+posterior, set p2b, K = 1/2/3 | 2/20, 8/20, 13/20 | LD `control_set_p2b.rows`; PN `ref_set` |
| greedy+posterior, calibration 60 plants, K = 1/2/3 | 6/60, 22/60, 42/60 | LD `control_calib.rows` |
| Γ_ref set | 2.74, 4.74, 5.44 bits | log2(s/0.015); PN `gamma_ref` (a: 5.437, b: 4.737) |
| reference pooled over K = 3, 2 | 21/40 = 0.525 [0.37, 0.67] | PN `ref_pooled_K3K2` |

## Protocol (Section 3)

| number | value | source |
|---|---|---|
| plants with resonance / RHP / plain | 6 / 1 (c10, also resonant) / 14 | RV tasks.json; PN `features` |
| Ts range | 0.9–47.9 s | RV; Table `tab:tasks` |
| control player-sessions / model sessions | 60 / 61 (c2bB1 resumed) | SJ (62 records: 60 exited, 1 timeout, 1 driver_lost) |
| tasks submitted | 400 / 400 | RF cells `submitted`; PN `regrade_n` |
| control cost | $58.06 | PN `cost_control_total` (sum of RF cell `cost_usd`); AU §1 ($58.1) |
| timeouts A / B | 150 / 240 min | `exp/p2x/run.py` HARD_TIMEOUT |
| campaign sessions / tool calls | 321 / 14,743 | AU §1 |

## Results (Section 4, Table 2, Figure 1, Table 4)

| number | value | source |
|---|---|---|
| per-cell k/20, s, CI, Γ, cost/task, wall/task | Table 4 | RF `cells` (family = control); PN `campaign_cells` |
| ε_ref = Γ/Γ_ref | e.g. B K=3: sonnet 1.07, opus-5-6 1.10, opus-5-5 1.10; B K=2: 1.19, 1.19, 1.15 | PN `cells.<tier>/<model>/<cond>.eps_ref` (NB: the column "ε set" in RESULTS.md is the success gap s_ref − s, not this ratio) |
| pooled over tiers (k/40, s, CI) | Table 2 | PN `pooled_tiers` |
| model vs reference, pooled (won/lost, p_holm) | sonnet B 12/1 0.010; opus-5-6 B 13/0 0.00098; opus-5-5 B 14/3 0.025; A: 6/6, 7/3, 7/8 (p_holm 1); haiku-4-5 0/21 (4.8e-6), haiku-5-5 A 1/18 (3.1e-4), B 4/9 (0.27) | PN `vs_ref_pooled` |
| model vs reference per tier, smallest p_holm among strong B | 0.0625 (sonnet, opus-5-6 at K = 2; 7/0) | PN `vs_ref_tier` |
| A vs B pooled over tiers | haiku-5-5 1/13 p_holm 0.0092; sonnet 2/13 0.030; opus-5-5 3/15 0.030; opus-5-6 2/11 0.045; haiku-4-5 0/0 | PN `A_vs_B_pooled_tiers` |
| A vs B per cell | haiku-5-5 K=3 0/11 p_holm 0.0049; opus-5-5 K=3 0/7 0.062 | RF `a_vs_b`; RESULTS.md |
| per-cell model contrasts | as listed in Section 4 | RF `contrasts`; RESULTS.md "Model contrasts with p_holm < 0.05" |
| best Γ | 5.98 bits (K = 3), 5.64 bits (K = 2) | RF cells |
| haiku-5-5 B K=2 wall time | 2214 s/task | RF cells `wall_per_task_s` |
| cell costs (40 tasks): sonnet B $1.53, A $1.88; opus-5-5 B $30.41, A $7.39; opus-5-6 B $6.81, A $3.91; haiku-5-5 B $3.40, A $1.06; haiku-4-5 B $1.10, A $0.56 | | PN `campaign_cells.*.cost_usd` (sum of tiers); Table 2 |
| opus-5-5 B cost per task | $0.508 (K = 3), $1.012 (K = 2) | RF cells |

## Anatomy (Section 5, Figures 2–4, 6–7)

| number | value | source |
|---|---|---|
| regrade mismatches | 0 of 400 | PN `regrade_mismatch`, `regrade_n` |
| failures total / meeting both margins / settling only | 216 / 137 / 104 | PN `fail_total`, `fail_margins_met`, `fail_settling_only` |
| failures by condition: A 130 (settling-only 67, margin 40, overshoot 55); B 86 (37, 39, 41) | | PN `fail_A*`, `fail_B*` |
| median settle ratio of settling-only failures | sonnet A 1.28, opus-5-5 A 1.30, opus-5-6 A 1.40; opus-5-5 B 1.36, sonnet B 1.37; haiku-5-5 2.39–2.40; haiku-4-5 7.1/8.1 | PN `failure_modes.*.settle_ratio_median_settling_only` |
| haiku-4-5 failing specs (80 tasks) | settling 80, overshoot 57, a margin 46, all four 28 | PN `failure_modes.haiku-4-5/{A,B}.combos/spec` |
| haiku-5-5 settling-only | 26/36 (A), 18/24 (B) | PN `failure_modes` |
| PI designs (Kd = 0) | haiku-5-5 A 37/40; sonnet 0/80; opus-5-6 2/80; opus-5-5 A 17/40 (9 successes), B 0 | PN `experiments.*.pi_frac, pi_success` |
| frequency-test share | ≥ 0.92 except haiku-4-5 A 0.80 | PN `experiments.*.freq_frac` |
| repeats | 1 of 1000 (haiku-4-5 B) | PN `experiments.*.repeated` |
| tests within ±0.5 decade of ω180 | strong 0.51–0.60; Haiku 0.34–0.42 | PN `experiments.*.within_half_decade` |
| decade-frequency share | Haiku 0.60–1.00; strong 0.01–0.15, opus-5-5 A 0.33 | PN `experiments.*.decade_frac` |
| haiku-4-5 B first query / distinct designs | ω = 0.1 in 40/40; 13 distinct designs | PN `experiments.haiku-4-5/B.top_first_query, distinct_designs` |
| c1aB1 batch submission; 20–70× too slow | | TR `c1aB1.jsonl` (its final table: c01 88.6 s vs 4.1 s; c02 63.0 s vs 0.9 s) |
| gcc in B sessions | strong models 8 of 12 (3, 3, 2); Haiku 0 of 9 | PN `gcc_scan_B_transcripts` (keyword scan of TR tool-call arguments) |
| within-session halves | A 0.34 / 0.36; B 0.63 / 0.51 | PN `session_order` |
| featured designs, crossovers | c03: oracle 0.172, success 0.180, slow 0.158, OS 0.249 rad/s; c06: 0.378, 0.222, 0.182, 0.293; c10: 0.159, 0.159, 0.103, 0.242 | PN `task_figs.<task>[*].crossover` (first gain crossover on a 20,000-point grid) |
| featured designs' grades | figure captions | PN `task_figs.<task>[*].grade` |
| per-task successes, reference per task | Table 5 | PN `per_task` |

## Audit (Section 7)

| number | value | source |
|---|---|---|
| driver records vs referee log | 416 submitted-task records, 0 mismatches | one-off check (SJ vs RV referee_log) |
| S2 effect on opus-5-5 B | K=3 19/20 → 10/10; K=2 13/20 → 0/0; remaining session c5aB1 solved c01–c10, reference (K = 3) solved 6 of them | RF `sensitivity.S2`; RV `p2x_ref_runs.jsonl` |
| S2-excluded control players | c5aB2, c5bB1, c5bB2 | RF `sensitivity.S2_excluded` |
| commitment / answer key | MATCH / MATCH | RV VERIFY.log |

## Acquisition and conversion (Section 6, Figure 5) — cross-fitted (review rounds 1–2)

Source **CF** = `exp/p2x/out/analysis/control/crossfit256.jsonl` (`exp/p2x/control_crossfit.py`, driver `control_crossfit_r2.sh`: 80 player games from the balanced random subsample `stratified_keys(4)` (4 per tier cell, every plant exactly 4 times, A and B of a model on the same plants, seed 20261231), the 40 recorded-reference games and the 200 seed-run games (reps 1–5); 2 independent 256-particle posteriors per game; 31.7 worker-hours). The round-1 file `crossfit.jsonl` (64 particles, non-random subsample) is superseded and kept for provenance. PN `split` (acquisition against the mean over all 6 reference runs), `split_recorded` (against the recorded run), `acq`, `ref_acq.K*_crossfit(_allruns)` are computed from CF by `p2b_figs.py` (`acq_source`, `split_ref`). Macros in `rev_numbers.tex` (written by `p2b_revision.py`); **RJ** = `exp/p2x/out/analysis/control/p2b_revision.json`.

| number (macro) | source |
|---|---|
| subsampled player games `\PlN` | RJ `players_crossfit_bias.n_games` |
| in-sample (legacy 64) / in-sample (256) / cross-fitted / realized Bayes design, players `\PlLegacy`, `\PlPin`, `\PlPcf`, `\PlBayesReal` | RJ `players_crossfit_bias.{legacy_in_sample_64,p_in,p_cf,bayes_realized}` |
| MC sd of p_sub between posteriors `\PlMCsd` | RJ `players_crossfit_bias.mc_sd_sub` |
| reference in-sample / cross-fitted / actual design on fresh posteriors `\RefPin*`, `\RefPcf*`, `\RefAct*` | RJ `ref_crossfit.{K3,K2,pooled}.{p_in,p_cf,actual_design_fresh}` |
| ref* realized (mean over posteriors, out of 20) `\RefStarKthree`, `\RefStarKtwo` | RJ `ref_crossfit.K*.refstar_realized_mean` |
| matched p_ref of Table 3 (6-run mean) `\SpPref`; recorded run only `\SpPrefRec` | PN `split.*.p_ref`, `split_recorded.*.p_ref` (mean) |
| acquisition vs the recorded run only (`\SpR<model><cond>{a,alo,ahi}`) | PN `split_recorded.*` |
| reference p_cf over all 6 runs, per K / pooled (`\RefAllPcf*`), per-run pooled range and recorded run's rank (`\RefAllRunMin`, `\RefAllRunMax`, `\RefAllRec`, `\RefAllRank`) | RJ `ref_crossfit.allruns.{K3,K2,pooled,per_run_pooled,recorded_rank}` |
| reference games with an inconsistent posterior `\RefAllBad`, p_ref without them `\RefAllPcfCons`, posteriors with < 32 distinct particles `\RefAllLowU` | RJ `ref_crossfit.allruns.{n_games_inconsistent_posterior,pooled_consistent_only,n_posteriors_lt32_unique}` |
| ref* over all 6 runs (out of 40) `\RefStarAll` | RJ `ref_crossfit.allruns.refstar_allruns_realized_mean` |
| particles per posterior `\CFnpart` | RJ `ref_crossfit.n_part` |
| per-model p_Bayes, p_sub, s, acq/conv bits with CIs (Table 3; macros `\Sp<model><cond>{a,c,alo,ahi,clo,chi,pb,ps}`) | PN `split.*` (`tab_split_rows.tex`) |
| pooled Bayes-only vs player-only, McNemar (`\AllBayesOnly*`, `\AllPlayerOnly*`, `\AllMcN*`) | PN `acq.all/*` |
| pooled p_Bayes, p_sub, realized (`\AllPb*`, `\AllPs*`, `\AllS*`) | PN `acq.all/*` |
| reference test placement (recorded run) | median +0.25 decades; first test 2.37 rad/s in 21/40 — PN `ref_acq.placement` |
| reference test placement over all seeds `\RefPlaceMed` | RJ `ref_seeds.placement_median_log10` |
| model test placement medians | strong −0.11 to −0.43; Haiku −0.51 to −0.81 — PN `experiments.*.median_log10` |
| withdrawn (first version): p_ref 0.652 "posterior-expected success", re-converted reference 28/40, in-sample per-cell acq/conv columns | legacy `acq_conv.jsonl`, `ref_acq.jsonl`; PN `ref_acq.K*_insample`, `ref_acq.pooled_refstar` |

## Reference seed distribution, stronger references, cluster-aware tests (Sections 2.4, 3, 4; Tables refs, vsref) — review round 1

| number (macro) | source |
|---|---|
| further seeds `\RefSeeds` (reps 1–2 run by the round-1 referee, 3–5 by `control_ref_seeds.py`) | `exp/p2x/out/analysis/control/ref_seeds.jsonl`; RJ `ref_seeds.reps` |
| seed totals mean/min/max per K, pooled (`\RefSeedMean*`, `\RefSeedMin*`, `\RefSeedMax*`) | RJ `ref_seeds.K3/K2/pooled.seed_totals` |
| per-plant mean over all seeds incl. recorded (`\RefMeanKthree`, `\RefMeanKtwo`, `\RefMeanPooled`) | RJ `ref_seeds.K*.mean_all_seeds_per_task`, `ref_seeds.pooled.mean` |
| recorded run lowest of `\RefNRunsPooled` runs (rank `\RefRankOfPooled`); P(≤21) with smoothed (k+½)/(n+1) frequencies `\RefPpbSmPooled` (the raw plug-in value 0.006, `\RefPpbPooled`, is no longer quoted) | RJ `ref_seeds.pooled.{recorded_rank_of,n_runs,p_le_recorded_poibin_smoothed,p_le_recorded_poibin}` |
| simulated size of the sign-flip test at 0.05 / 0.01 (`\SFsize*`) | RJ `signflip_size` |
| within-stratum exchangeability test, Holm over 5 models / over all 10 tests; sign-flip Holm over 10 (`\VsG<model><cond>{pe,peh,peht,pht}`) | RJ `vs_greedy_multiseed.*.{p_exch,p_exch_holm,p_exch_holm10,p_holm10}` (exch. column of `tab_vsref_rows.tex`) |
| plants with mixed outcomes `\RefMixed*` | RJ `ref_seeds.K*.tasks_mixed` |
| calibration on p2b (predicted / realized / n / p) `\RefCalPred`, `\RefCalReal`, `\RefCalN`, `\RefCalP` | RJ `ref_seeds.calib_pooled` |
| companion calibration K = 1–8: 126.6 predicted vs 109 realized (180 runs) | `exp/eng/control/out/ref_runs.jsonl` (greedy_post, calib, sum of post_success vs success) |
| decision-aware reference seeds, totals, placement (`\KG*`) | `ref_kg.jsonl` (`control_ref_kg.py`); RJ `kg` |
| classical model-fit rules per K (Table refs), best `\ClassBestKthree`, `\ClassBestKtwo` | `classical.json` (`control_classical.py`); RJ `classical`, `classical_best` |
| fixed-sweep reference 12/20, 3/20 | `ref_sweep.jsonl` (round-1 referee run, copied) |
| reachable outcomes of one test: 115–2648 distinct, 6.28–10.99 bits (freq); 32–230, 0.20–6.55 bits (step); 11,891 plants | `outcomes.json` (`control_outcomes.py`) |
| model vs reference Δ, plant-cluster CI, Holm p (plant-clustered permutation), session CI (computed, no longer shown: 2 sessions per B tier cell) (macros `\Vs{G,S,KG,R}<model><cond>{d,p,lo,hi,slo,shi,dKthree,dKtwo}`) | RJ `vs_greedy_multiseed`, `vs_refstar`, `vs_kg`, `vs_greedy_recorded` (`tab_vsref_rows.tex`) |
| S2: opus-5-5 B remaining session vs recorded reference 4 won / 0 lost, p = 0.125 | exact binomial on RV (c5aB1 10/10; reference K=3 6/10) |
| gain window: median α-ratio `\GWmed`, quartiles, share < 2, featured (`\GW*`) | RJ `gain_window`; `gain_window.json` |
| fine-grid margin check: verdict changes `\MFchanges`, max |ΔPM| `\MFpm`, max |ΔGM| `\MFgm` | RJ `margins_fine`; `margins_fine.json` |
| VERIFY.log: commitment MATCH and answer key MATCH for all five sets | `exp/p2x/revealed/VERIFY.log` (re-run with the fixed `verify_all.sh`) |

## One-off checks not stored in PN

* driver records vs referee log (0 mismatches of 416): compare `results` in SJ (family = control) with submit records in RV referee_log.jsonl.
* c4aB2 strategy description: TR `c4aB2.jsonl` (the `bd.c` program: prior draws, consistency rejection on rounded readings, grid T*, closed-loop simulation).
