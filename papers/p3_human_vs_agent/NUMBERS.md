# NUMBERS.md — provenance of every number in Paper 3

Paths relative to the repository root. Battleship outputs: `exp/p3/battleship/out/` (abbrev. **BS/**); the main
summary is **BS/ai_summary.json** (written by `exp/p3/battleship/analyze_ai.py`, re-run 2026-12-28 on the full
referee log `exp/p3/battleship/data/ai_games.jsonl`; deterministic, seeds fixed), human Battleship metrics
**BS/human_summary.json**, **BS/human_report.md** (`human_metrics.py`). Battleship tables in the paper are generated
by `exp/p3/battleship/make_tables_p3.py` (tab_bs_*.tex) and the figure by `fig_p3.py`, both from BS/ai_summary.json
(and `exp/p3/transcripts/{sessions,audit}.json` for the audit table). Wordle numbers come from the archived combined
pipeline (`exp/`, `exp/v2/`; see `paper/NUMBERS.md` for the full mapping, re-used here) and the new
`exp/p3/wordle/same_words.py` → `exp/p3/wordle/out/same_words.{json,md}`.

## Abstract and Introduction
| number | source |
|---|---|
| WordleBot s2 4.9% = 75% of 150/2315; s1 0.36%; 2.66 bits one-sided; 1.61 distribution-free | `exp/v2/out/v2_forensics_r1.json` (wordlebot_all.*), `exp/v2/out/v2_forensics.json` (2022post_wordlebot_all) |
| agent 3.38 / 3.68 guesses vs humans 3.94 on the same 40 answers; −0.56 [−0.71,−0.40], −0.26 [−0.43,−0.10]; 33/40, 27/40 | `exp/p3/wordle/out/same_words.json` (groups.all40) |
| no detectable difference from the solver (Holm p ≥ 0.19) | `exp/out/ai_r1_clustered.json` (holm_instance_level) |
| probe 7.29 worst-case bits; Shannon ≥ 0.40 | `exp/v2/out/memorization_probe.md` (6/40); CP lower 0.0674 (`scipy.stats.beta.ppf(0.05,6,35)`); `paper/NUMBERS.md` |
| BattleshipQA 126 games, 18 boards, 42 participants | BS/parse_report.json, BS/human_summary.json |
| humans Γ = 0.76 [0.67, 0.86] | BS/ai_summary.json groups["Human/H(free-text, 92.5%)"].pooled.Gamma |
| agent exact-question Γ 1.40–1.69 (AI-Bss/H 1.397, AI-B/F 1.487, AI-A/H 1.499, AI-Bss/T 1.470, AI-B/H 1.692) | BS/ai_summary.json groups[*].pooled.Gamma |
| ~1.00 bit/question | groups[*].bits_per_question, exp_bits_per_question (0.97–1.00) |
| N: 0.74–0.79 (AI-A/N 0.742, AI-B/N 0.785); greedy 0.79 | groups["AI-A/N"], ["AI-B/N"], ["REF-greedy/H"] |
| Q lead 0.33 / 0.47 bits per shot | paired_board_bootstrap_vs_humans["AI-A/Q"/"AI-B/Q"].Gamma.diff |
| unmatched gap 0.74 (A), 0.64–0.93 (B) | paired_board_bootstrap_vs_humans["AI-A/H"], ["AI-Bss/H"], ["AI-B/H"] (0.738, 0.636, 0.931; T 0.709) |
| same-session −0.07 [−0.17, 0.02] | same_session_TH_test.Gamma.diff_H_minus_T |
| conversion loss humans 0.59; agent ≤ 0.012 (B), up to 0.074 (A) | groups[*].pooled.conv_loss_full |
| A vs B: +0.19 [0.02, 0.38] (b1 − A on H); −0.10 [−0.26, 0.05] (tB1 − A on H); N +0.04; Q +0.14 | condition_differences["AI-B/H - AI-A/H"], ["AI-Bss/H - AI-A/H"], ["AI-B/N - AI-A/N"], ["AI-B/Q - AI-A/Q"] |
| tweets 1.55× WordleBot (matched rounding) | v2_forensics_r1.json mcm_rounding.multiplier_k_* |
| 0.3% of plays | derived ε = (2^3.0519 − 1)/2314 = 0.00315 (`paper/NUMBERS.md`) |

## Section 3 (framework)
| number | source |
|---|---|
| noisy-question capacity 1 − h2(0.075) = 0.62 | derived (h2(0.075) = 0.3843) |
| B = 10,000 bootstrap | `analyze_ai.py` (BOOT), `exp/v2/forensics_r1.py`, `human_metrics.py` |

## Section 4 (Wordle)
| number | source |
|---|---|
| M = 2315, 12,972 allowed, s0, 11.177 bits, 243 / 238 patterns, 7.925 bits | `paper/NUMBERS.md` §Wordle setup (exp/data, RESULTS §2) |
| n(trace)=150, slate 147, crane 142, soare 127; 0.0648; 7.23 bits | `exp/out/ai_pooled.json` ("ceiling") |
| greedy 3.464, soare; optimal 3.421 salet; consistent-random 4.024 | RESULTS §3; Bertsimas & Paskov |
| Table 1 (agent metrics) | `exp/out/agent_metrics.csv` |
| Table 2 (humans) and all §4.2 forensic numbers (268 days, 98,164 plays/day, 20% hard, 0.358%, CIs, 3.05/2.66/2.68/1.61, p<1e−80, 2.74/2.55/2.97, 0.3 bits, 0.006 bits, 3.22/2.03/3.45/2.39, MCM 206/49 days, 0.22–0.84%, 0.146% vs 0.336%, 56/4, p<1e−12, 1.55 [1.10,1.91], 0.94, 94% (78–109), +1.19 [0.88,1.47], Kaggle 6,877,012 / 977,501, 10.1%, 36.6%, 5.7×, 1,528 users, 3.5%, 85%, 1.24 bits) | `exp/v2/out/v2_forensics_r1.json`, `v2_forensics.json`, `v2_compare_2022.csv`, `kaggle_selection.csv`, `kaggle_cohorts.json`, `v2_robustness.json` — row-by-row mapping in `paper/NUMBERS.md` §Humans and §Round-1 forensic statistics |
| s2 4.89% (4.30–5.53), 75%; Γ1 = log2(0.0489·2315) = 6.82 bits; net 0.0457 → 71%, 6.72 bits | `v2_forensics.json` (s2_daymean), `v2_forensics_r1.json` (s2_net); derived logs |
| information-greedy s2 = 0.019 (44/2315) | `exp/out/agent_metrics.csv` |
| Table 3 (agents) and all §4.3 numbers (protocol, 8×5, 10×10, O/R/M, openers, 3.375/3.675/3.933/3.433, CIs, Holm, TOST p=0.17, 720 openers, 24/24, 89/90, 83–96%, Fisher 0.09/0.026, 0.08–0.53, Holm 0.19, R 0.10/0.27, 21/30, probe 6/40, 0.017, 0.0674, 7.29, 0.40, 0/30) | `exp/out/ai_pooled.json`, `exp/v2/out/ai2_summary.json`, `exp/out/ai_r1_clustered.json`, `exp/v2/REFEREE2.md`, `exp/v2/out/memorization_probe.md` — mapping in `paper/NUMBERS.md` §LLM agents |
| 0 of 80 first-guess wins on the 40 answers (wave 1 + O) | `exp/out/ai_pooled.json`, `ai2_summary.json` (no first-guess wins) |
| Table 4 (same 40 answers): humans s2 0.063, s3 0.373, s4 0.727, mean 3.937, Γ1 7.19, Γ2 9.75; wave 1 0.050/0.600/0.975, 3.375, 6.85, 10.44; O 0.050/0.450/0.825, 3.675, 6.85, 10.02; median 93,379 plays; post-launch 29 words, −0.52 / −0.24 | `exp/p3/wordle/out/same_words.json` |
| solver on the 40 answers: 0.050/0.475/0.975, 3.500; Γ2 = log2(0.475·2315) = 10.10 | `exp/out/ai_pooled.json`; derived |
| Wordle subject sessions: 20 (8 + 10 players, 2 probes), 27 Dec 2026 | `exp/transcripts/sessions.json` (non-engineering entries) |

## Section 5 (Battleship)
| number | source |
|---|---|
| commit b98a4ba, MIT, 42 participants, 21 pairs, 126 games, 18 boards × 7, 89 won / 37 lost, 3,470 shots, 1,033 questions, 0 mismatches, 21/21 design rows | BS/parse_report.json; `exp/p3/README.md` §1 |
| F1 0.615 / precision 0.467 / 8.198 (authors) vs 0.612 / 0.468 / 8.198 (ours) | BS/human_report.md (F1 0.612, questions 8.198), BS/human_summary.json (precision 0.468); authors' Table D.2 (`exp/p3/raw/grand2025.txt`, not redistributed) |
| +$0.20/−$0.10; 92.5% Spotter gold accuracy | Grand et al. (2026) paper (`exp/p3/README.md` §6) |
| 18 timed-out moves in 8 games | BS/human_games.csv (n_move_timeouts: sum 18, 8 games > 0) |
| 352 spans; 35 multisets; Σπ(L) = 1; seed 456, 18/18 | `exp/p3/README.md` §2; BS/generator_verify.json; BS/s0_by_L.json |
| s0 0.146–0.371 by L; 0.256 shot-weighted (humans); ceiling log2(1/s0) ≈ 1.95 (Γ_max 1.93–1.99 per group) | BS/s0_by_L.json; BS/ai_summary.json (pooled.s0, Gamma_ceiling) |
| log2 9 = 3.17 bits; 27.7 bits identification | derived; BS/ai_summary.json groups[*].R_bits / info_split_won.R_bits (27.67) |
| IS for 12% human / 9% agent shot evaluations (402/3470; 305/3394) | BS/ai_summary.json posterior_methods |
| validation 1e−15 / 38 states / 5e−14; chain rule ≤ 0.06 (agents), 0.09 (refs); IS 1 + 33 degenerate of 216; median 0.004; 88% exact, ±0.001 | BS/posterior_validation_exact.json; BS/ai_tables.md Table 6; `exp/p3/README.md` §2 |
| referee tests: 270 questions, 20/270 flips, 18/18 trajectories | BS/test_client.log, BS/test_client_nq.log |
| 12 player identities, 162 games, all won, 0 incomplete; 16 sessions incl. 4 resumed | BS/ai_summary.json (n_ai_games, incomplete_excluded, per_player); `exp/p3/transcripts/sessions.json` (n_sessions 16, n_player_ids 12) |
| 58 turns with parallel shot requests (9+6+7+7+3+2+22+1+1); one /state piped through head (qA1); nB1 ≈ 1 minute (1.3 min session); 0 external hosts / 0 paths outside scratch / 0 repo-key-source refs; skill index lists the study skill | `exp/p3/transcripts/audit.json`, `AUDIT.md`, `sessions.json` (skills_index_lists_research_paper_production) |
| Table 5–6 (all entries) | BS/ai_summary.json via `make_tables_p3.py` (tab_bs_control.tex, tab_bs_outcomes.tex) |
| humans: s 0.434, s0 0.256, Γ 0.76, 0.39 of ceiling, acquisition 0.68, 29% at argmax, conv. loss 0.59 [0.45,0.73], s_conv 0.543, residual 0.26 [0.20,0.32], greedy residual 0.04, win 0.71, misses 15.6 | groups["Human/…"].pooled (s, s0, Gamma, acq_ratio_full, conv_loss_full, s_conv_full, luck_full), eps_ceiling, frac_argmax_p, won, misses; REF-greedy/H pooled.luck_full = 0.037 |
| exact-question agent: ratio 1.84–2.22, misses 2.2–5.9, questions 14.2–15.0, bits/q 1.00 (expected 0.97–1.00), question bits 14.2–15.0 of 27.7, Γq 0.62–0.81, conv. loss ≤ 0.012, Γshots 0.70–0.84 vs 0.75, εref 0.98–1.18 | paired_board_bootstrap_vs_humans[*].Gamma_ratio_AI_over_human; groups[*].misses, n_questions, bits_per_question, exp_bits_per_question, info_split_won.question_bits; pooled.Gamma_q, conv_loss_full, Gamma_shots; eps_ref.own_channel |
| N: εref 0.94 / 0.99; diff vs humans −0.02 / +0.02 (CIs within ±0.17); vs human Γshots 0.50: +0.24 [0.10,0.40] / +0.29 [0.20,0.38] | groups["AI-A/N"/"AI-B/N"].eps_ref; paired_board_bootstrap_vs_humans[*].Gamma.diff, Gamma_minus_human_Gamma_shots |
| Q: 1.09 / 1.23, εref 0.86 / 0.96 vs 1.27; expected bits/q 0.56 / 0.54; 14.8 questions; noise cost 0.41 [0.19,0.63] (A), 0.47 [0.22,0.70] (B); qB1 single-tile 75% | groups["AI-A/Q"/"AI-B/Q"]; condition_differences["AI-A/H - AI-A/Q"], ["AI-B/H - AI-B/Q"]; groups["AI-B/Q"].q_single_tile_frac = 0.748 |
| Γq difference B − A in Q 0.15 [0.04, 0.27] | condition_differences["AI-B/Q - AI-A/Q"].Gamma_q |
| per-player range 0.70–1.57 (reasoning only) | per_player (nA2/N 0.697, a3/H 1.566); Table tab_bs_perplayer.tex |
| Table 7 (matched) | paired_board_bootstrap_vs_humans, paired_vs_humans_log2_s_ratio |
| Table 8 / same-session test: T 1.470 vs H 1.397; −0.073 [−0.174, 0.019], p 0.13; shots 316 vs 334, +1.0 [−0.33, 2.39], sign-flip p 0.215; residual 0.010 vs −0.051, diff −0.061 [−0.148, 0.027]; 270 questions each | same_session_TH_test |
| across sessions: b1 − b2 +0.21 [0.04,0.38], residual 0.09 [0.02,0.16]; b1 − tB1 (H) 0.30 [0.14,0.47]; tB1(T) − b2 −0.02 [−0.16,0.12] | condition_differences["AI-B/H - AI-B/F"], ["AI-Bss/H - AI-B/H"] (sign reversed), ["AI-Bss/T - AI-B/F"]; groups["AI-B/H"].pooled.luck_full |
| εconv b1 1.055 [1.01,1.10]; references on H 1.015–1.048 (qa_exact 1.048 [1.02,1.08]); on F 1.00 | groups[*].pooled.eps_conv_full |
| Figure 1 | `exp/p3/battleship/fig_p3.py` → `figs/bs_gamma_by_channel.pdf` |

## Section 6, appendices, statements
| number | source |
|---|---|
| 36 subject sessions = 20 Wordle + 16 Battleship; 12 Battleship player ids; 3 players resumed in 4 sessions | `exp/transcripts/sessions.json`; `exp/p3/transcripts/sessions.json` |
| 300 fresh boards (seed 90210): greedy 45.3% hits, 98% wins; 43.8% (H, exact engine), 40.4% (F) | BS/ref_summary.json (greedy_hit/population); BS/ai_summary.json (REF-greedy/H, /F pooled.s) |
| Table 10 (per player), Table 11 (audit: minutes, output tokens, tool calls) | BS/ai_summary.json per_player; `exp/p3/transcripts/sessions.json`, `audit.json` |
| rules texts | `exp/p3/README.md` §5 (verbatim `GET /rules`, `?set=N`, `?set=Q`), `exp/p3/battleship/referee.py` |
| Wordle appendix (cleaning table, WordleBot/Kaggle details, forensic statistics, late-2026 priors, protocols, figures) | as in `paper/NUMBERS.md` (§Humans, §Round-1, §LLM agents); figures `exp/v2/fig_gamma_v2.py`, `wordlebot_analysis.py`, `kaggle_selection.py` |

## Not computed by the repository (literature)
- 3.421 guesses, salet (Bertsimas & Paskov); Dilger (2023) 0.2–0.5%; BattleshipQA design, incentives, 92.5% Spotter accuracy and Table D.2 (Grand et al., ICLR 2026).
