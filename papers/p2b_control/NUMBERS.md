# NUMBERS.md — P2b (control, hard tiers): every number in the paper and its source

Sources (paths relative to the repository root):

* **RF** = `exp/p2x/out/results_final.json` (campaign analysis, `exp/p2x/analyze_p2x.py`); human-readable copy `exp/p2x/RESULTS.md` § "P2b control".
* **PN** = `exp/p2x/out/analysis/control/p2b_numbers.json` (this paper, `exp/p2x/p2b_figs.py`; keys given below).
* **AC** = `exp/p2x/out/analysis/control/acq_conv.jsonl` (this paper, `exp/p2x/control_acq.py`; summarized in PN `acq`, `cells.*.acq_post|conv_post|acq_true`).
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
| answer key | MATCH | RV VERIFY.log |

## Acquisition and conversion (Section 6, Figure 5)

| number | value | source |
|---|---|---|
| games with a split / all particles consistent | 400 / yes (consistent = 1.0 in every game) | AC; PN `acq_n_games`, `acq.*.consistent` |
| reference re-runs reproduce recorded outcomes | 20/20 at K = 2 and 3 (8 and 13 successes) | `exp/p2x/out/analysis/control/ref_acq.jsonl` (RA; `exp/p2x/control_ref_acq.py`); PN `ref_acq.K2/K3.ref_success` |
| p_ref (reference's posterior-expected success, fresh posterior) | 0.800 (K = 3), 0.505 (K = 2), 0.652 pooled | PN `ref_acq.K3.acq_post`, `ref_acq.K2.acq_post`; `split.*.p_ref` |
| reference's own final-posterior value | 0.796, 0.518 | PN `ref_acq.K*.ref_post_success_own` |
| re-converted reference realized | 18/20 (K = 3), 10/20 (K = 2), 28/40 | PN `ref_acq.K*.acq_true`, `ref_acq.pooled_refstar` |
| models vs re-converted reference | opus-5-6 B 6/0 (p_holm 0.094), sonnet B 6/2, opus-5-5 B 7/3 | PN `ref_acq.vs_refstar/*` |
| per-model p_Bayes, p_sub, s, acq/conv bits with CIs | Table 3 | PN `split.*` (`tab_split_rows.tex`) |
| strong models acq bits | −0.18 to −0.34 | PN `split.{sonnet-5-6,opus-5-6,opus-5-5}/{A,B}.acq_bits` |
| Haiku acq bits | −0.09 to +0.08 | PN `split.haiku-*/*.acq_bits` |
| A conversion bits | opus-5-6 0.19, sonnet 0.49, opus-5-5 0.80, haiku-5-5 3.01, haiku-4-5 7.04 | PN `split.*/A.conv_bits` |
| B strong conversion bits | −0.08 to −0.14 | PN `split.*/B.conv_bits` |
| haiku-4-5 Bayes-on-own-data solves | 25/40 (A), 28/40 (B) | PN `acq.haiku-4-5/*.player_vs_bayes_own.bayes_only` |
| per-tier p_Bayes | K = 3: A 0.83, B 0.85; K = 2: A 0.58, B 0.62 | PN `acq.tiera/*`, `acq.tierb/*` |
| pooled A: Bayes-only 82 vs player-only 16, p = 7e-12; B 43 vs 14 | | PN `acq.all/A`, `acq.all/B` |
| pooled p_Bayes A→B 0.70→0.74; p_sub 0.34→0.58; realized 0.35, 0.57 | | PN `acq.all/*` |
| reference test placement | median +0.25 decades vs ω180 (IQR −0.27…+0.69); 49% within ±0.5 decade; first test 2.37 rad/s in 21/40 | PN `ref_acq.placement` |
| model test placement medians | strong −0.11 to −0.43; Haiku −0.51 to −0.81 | PN `experiments.*.median_log10` |
| acquisition/conversion per cell (Table 4 columns) | | PN `cells.<tier>/<model>/<cond>.acq_post, conv_post` |


## One-off checks not stored in PN

* driver records vs referee log (0 mismatches of 416): compare `results` in SJ (family = control) with submit records in RV referee_log.jsonl.
* c4aB2 strategy description: TR `c4aB2.jsonl` (the `bd.c` program: prior draws, consistency rejection on rounded readings, grid T*, closed-loop simulation).
