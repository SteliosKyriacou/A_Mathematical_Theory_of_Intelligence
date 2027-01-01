# P2a — number provenance

Abbreviations: **RF** = `exp/p2x/out/results_final.json` (written by `exp/p2x/analyze_p2x.py`; rendered in
`exp/p2x/RESULTS.md`); **DJ** = `papers/p2a_logic/results/p2a_derived.json` (written by
`papers/p2a_logic/scripts/p2a_numbers.py`, which also writes `tab_results_rows.tex`, `tab_ceiling_rows.tex` and
`figs/*.pdf`); **PG** = `exp/p2x/out/analysis/{logic,noisy}/ai_per_game.csv`; **AU** = `exp/p2x/out/AUDIT.md`;
**IN** = `exp/p2x/out/INCIDENTS.md`; **CM** = `exp/p2x/COMMITMENTS.md`; **PL** = `exp/p2x/PLAN.md`;
**P2** = `papers/p2_engineering/` (companion). Regenerate: `.venv/bin/python papers/p2a_logic/scripts/p2a_numbers.py`.

## Family, bounds (Sections 2–3)
| number | source |
|---|---|
| generator (sizes 5–7, gate library, rejection), G = 8, 64 rows | P2 `app_logic.tex`; `exp/eng/logic/README.md` |
| 10^9 draws, 1,720,248 distinct functions | P2 `app_logic.tex` (`exp/eng/logic/out/prior_table.log`); DJ `n_functions_table` = 1720248 |
| s0 = 0.001397 (0.001396–0.001398), 9.48 bits, orbit of 20 | P2 `app_logic.tex`; `exp/eng/logic/out/s0.json`; RF `references.logic/a.s0` |
| V(16)=0.0224, V(64)=0.0877, V(256)=0.2226, V(512)=0.3474, V(1024)=0.5485, V(2048)=0.7130, V(4096)=0.7967 | DJ `V` (from `exp/eng/logic/out/prior_table.npz`); V(512)=0.347 and V(1024)=0.548 also in P1 `sec_predictions.tex` |
| ceiling 2^K s0: 0.0224 (K=4), 0.0894, 0.358, 0.715 (K=9), 1 | computed min(1, 2^K · 0.001397); 0.715 = RF `references.logic/a.ceiling` |
| 1.04-bit gap at K=9 | log2(0.715/0.347); P1 `sec_predictions.tex` |
| Γ ≤ 7.96 (K=9), 8.62 (K=10) | log2(V/s0) with DJ `V` |
| reference prior K=9 0.318 [0.311, 0.325], realized 0.326, n=2000; K=10 0.489 [0.480, 0.499] | PL §1 table; RF `references.logic/a|b.ref_prior` |
| Γ*_9 in [7.83, 7.96] | PL §1; P2 `sec_tiers.tex` |
| noisy: 0.848 bits/answer, Rmax 20.4 (K=24), 13.6 (K=16) | PL §1; log2(2·0.9) |
| noisy reference prior 0.664 [0.621, 0.704], 0.420 [0.378, 0.464], n=500 | PL §1; P2 `sec_tiers.tex` |
| 7683 queries, 763 flips, rate 0.0993, 562 repeats (7.3%); A 246/3766, B 316/3917 | DJ `noise_realized` (from `exp/p2x/revealed/p2an/referee_log.jsonl` + `tasks.json`) |

## Protocol, harness (Sections 4–5)
| number | source |
|---|---|
| commitments 17:19:37 UTC, pushed 17:19:53, drand round 35282704 at ~17:24:39, generated 17:25 | CM |
| both sets MATCH on reveal | CM "Reveal"; `exp/p2x/revealed/VERIFY.log` |
| models, reasoning medium, haiku-4-5 without thinking; A 5 tasks × 4 sessions, B 10 × 2 | PL §4; `exp/p2x/run.py` |
| 250 turns; timeouts 150 / 240 min; 6 concurrent; ≤3 attempts | `exp/p2x/run.py` (MAX_TURNS, HARD_TIMEOUT), PL §4 |
| blocked `python3 -c`, heredoc, nohup | AU §4 |
| prompt wording (A, B) | `exp/p2x/sessions/l3aA1/l3aA1.prompt.txt`, `l3bB1.prompt.txt` (git-ignored; token scrubbed when quoted) |

## Results (Section 6, Table 1, Figure 2)
| number | source |
|---|---|
| every k, s, Γ [CI], exp., acq., conv., USD/task in Table 1 | RF `cells` (family logic/noisy); Wilson CIs and s − s_ref recomputed in DJ `cells`; rows `tab_results_rows.tex` |
| set references 0.25, 0.45, 0.81, 0.51 | RF `references.*.ref_set` |
| set posterior-expected reference 0.286, 0.459, 0.793, 0.468 | DJ `reference_per_task_summary` (from `exp/p2x/revealed/p2a[n]/p2x_reference_per_task.json`) |
| A vs B per tier (e.g. 0/10 p_holm 0.0078; 0/12 0.0024; 0.0098, 0.025, 0.039) | RF `a_vs_b`; DJ `a_vs_b` |
| model contrasts (1/13 p_holm 0.018; 0.021, 0.014; <1e-3) | RF `contrasts`; DJ `contrasts_sig` |
| pooled per model/cond over 4 tiers (0.40, 0.31, 0.23, 0.18, 0.04; 0.61, 0.60, 0.54, 0.50, 0.05) | DJ `pooled_p2a` |
| A 92/400 = 0.23 [0.19, 0.27]; B 184/400 = 0.46 [0.41, 0.51] | DJ `pooled_all_models_A|B` |
| pooled A vs B: 2/3 p 1; 6/32 9.7e-5; 4/35 1.7e-6; 9/25 0.018; 10/28 0.015 | DJ `pooled_p2a_a_vs_b` |
| 5 of 20 per-tier A vs B significant | RF `a_vs_b` (logic b: haiku-5-5, sonnet-5-6; noisy a: sonnet-5-6, opus-5-6, opus-5-5) |
| haiku-4-5 7/160 | DJ `pooled_p2a` (3 + 4) |
| 120 sessions, 20/20 submitted in every P2a cell | RF `cells[].sessions_ran`, `submitted`; AU §1 |
| cost $58.41 = logic $25.13 + noisy $33.28 | DJ `cost_usd_list`; AU §1 ($25.1, $33.3) |
| wall s/task max 334 (B), 107 (A) | RF `cells[].wall_per_task_s` (haiku-5-5 B noisy K=16; opus-5-5 A noisy K=24) |

## Ceiling tests, set typicality (Section 7, Table 2)
| number | source |
|---|---|
| all p, Wilson lo, s/V, Holm over 20 | DJ `ceiling_tests`; rows `tab_ceiling_rows.tex` |
| p = 0.39 (8/20 vs 0.347); p = 0.054 (15/20 vs 0.548); 0.25; 0.41 | DJ `ceiling_tests.K9|K10` |
| 13 in top 1024 (P[≥13]=0.25), 5 in top 512 (P[≤5]=0.25), expected 11.0 / 6.9 | DJ `set_typicality.p2a` |
| B pooled 45/65 vs 8/35 (K=10); 17/25 vs 14/75 (K=9) | DJ `success_by_topL` |
| lowest-probability function: rank 22,625, 18.2 bits, never solved | DJ `set_typicality_per_task.p2a.lg20`, `solves_per_task` |
| 92% of V(512) | 0.318 / 0.3474 |
| Wilson lo 0.18–0.22 | DJ `ceiling_tests.K9[].wilson_lo` |
| ~780 tasks (equivalence, margin 0.05, 90% power); ~145 (excess 0.10, 80% power) | DJ `n_needed_equivalence_margin_0.05_K9` = 777, `n_needed_detect_excess_0.10_K9` = 145 |

## Sections 8–10
| number | source |
|---|---|
| query efficiency 0.87 (A) / 0.94 (B) | DJ `per_game_pooled.logic/*.query_eff` (from PG) |
| design = MAP 65/200, 150/200 (logic); 74/200, 144/200 (noisy) | DJ `per_game_pooled` |
| gates 2.5 / 4.7 (logic), 3.9 / 5.1 (noisy) | DJ `per_game_pooled.*.mean_gates` |
| queries used 18.8 (A) / 19.6 (B), noisy | DJ `per_game_pooled.noisy/*.mean_queries_used` |
| acq/conv pooled 0.244/0.184 (0.75), 0.382/0.372 (0.97), 0.403/0.230 (0.57), 0.543/0.453 (0.83) | DJ `acq_conv_pooled` (weighted from RF cells; match RESULTS.md finding 7) |
| noisy K=24 conversion gaps 0.31–0.36 (haiku-5-5 A, sonnet-5-6 A), 0.41 (haiku-4-5 B) | RF cells (acq − conv) |
| l1aB1 one gate on all ten tasks | PG logic (`l1aB1`, gates = 1 on every row); `exp/p2x/out/analysis/logic/ai_report.md` |

## Audit (Section 11)
| number | source |
|---|---|
| numpy 1.24.4 / scipy 1.10.1 into ~/.local/lib/python3.8 at 13:08; Ubuntu numpy 1.17.4; 15 players | AU §3; IN 4 |
| P2a S2 players l5aB1, n5aB2, n5bB1, n5bB2; S1 none | RF `sensitivity.S1_excluded`, `S2_excluded`; RESULTS.md §6 |
| S2 cells 8/20 → 3/10; 15/20 → 8/10; 10/20 → 0/0 | RF `sensitivity.S2`; RESULTS.md §6 |
| pkill l4bB1 22:03, l3bB2 05:39; six sessions; n5bB2 06:49, 26 processes, n5aB2 12 processes, ~6 min | AU §2; IN 2, 3, 5 |
| A loops l5bA4, n1aA3, n2bA4, n5aA3, n5bA1 (empty); n1aA3 jq/grep, /tmp | AU §2 |
| 87 of 305 scratch directories with tokens | AU §2 |
