# P3 round-2 — handoff from the referee + re-analysis pass (part 1) to the writer

Date: 2026-12-28. Nothing committed. Full tables: `exp/p3/battleship/out/r2_analysis.md` (+ `.json`),
`exp/p3/wordle/out/r2_wordle.md` (+ `.json`). Provenance rows added to `papers/p3_human_vs_agent/NUMBERS.md`
("Round-2 re-analyses"). All CIs 95 %, B = 10,000, seed 2027.

## 1. Set P (persistent question noise) — live
- Ids p01–p18 = the 18 BattleshipQA boards, new order (seed 2030: B13, B03, B07, B06, B15, B16, B10, B04, B09, B08, B17, B12, B05, B11, B02, B01, B14, B18).
- Noise model: each distinct question on a game has one fixed answer, wrong with probability 0.075. Canonical question = kind + ship + sorted tile set / length. Flip = HMAC-SHA256(secret P salt, "P|game|canonical") ≥ 0.925. The answer is identical on repeats and for every player.
- Rules text (verbatim in `exp/p3/README.md` §5 "Set P"): "Each answer is correct with probability 0.925 and wrong … with probability 0.075. Errors are persistent: every distinct question on a game has one fixed answer, so asking the same question again returns the same answer …".
- Code:
  - `referee.py`: `QMODE["P"]`, `canonical_question`, `persistent_flip`; truth is logged for P.
  - `add_set_p.py`: the non-P entries are unchanged (canonical hash `66d59ebb…`).
  - Salt `secrets/noise_salt_P.txt` is git-ignored. Publish it when the P study ends.
  - `analyze_ai.py` accepts P: ε = 0.075 likelihood, and a repeated canonical question adds no factor. tA1–tA4 are labelled AI-A.
- Verification:
  - Test instance on port 8791, run on a log copy: 42/42 checks pass (`out/test_set_p.log`).
  - Live restart at 05:02 PST, done only after tA1–tA4 had finished all 18 T games and made no request for more than 10 min.
  - Before vs after the restart: all 564 /state snapshots are byte-identical, and so are /rules, /rules?set=N|Q, /games and /games?set=N|Q.
  - Live test after the restart: 42/42 (`out/test_set_p_live.log`). A second restart reproduced all 585 states, including the P test games.
- Prompt for P runs: "Read GET /rules?set=P, then play games … with player id …". No P subject has played yet.

## 2. Exact numbers for the revision

### (a) Human conversion with the answer-conditioned posterior (R1-M3, R2-M1)
**Translation of human questions (gold programs are NOT in the BattleshipQA release; only LM-captain samples are):**
- I hand-translated the 1,033 human questions into the referee's three formal forms (`r2_translations_manual.json` + automatic rules in `r2_translate.py`).
- Coverage: 686 of 1,011 answered questions are expressible (67.9 %); Grand et al. report ≈73 % codeable.
- Validity: 659/665 gold-labelled translations (99.1 %) agree with the gold answer on the true board.
- The Spotter's answer equals the program's truth in 91.1 % of cases, in line with the 92.5 % gold accuracy.
- Answers enter with ε = 0.075.

**Humans, pooled (two-way CI):**
- Γ_q = 0.157 [0.107, 0.213]
- residual = 0.107 [0.029, 0.191]
- Γ_shots = 0.498 [0.389, 0.605]
- **conversion loss (full posterior) = −0.591 [−0.794, −0.406]** (captain CI [−0.729, −0.461]). It is unchanged from −0.586 on the board posterior, because s_conv rises 0.543 → 0.607 as s_pred rises 0.362 → 0.403.
- Sensitivity at ε = 0.15: Γ_q 0.124, conversion loss −0.580.

**Bound replacing R1's:**
- For any posterior that refines this one, E max p cannot fall, so s_conv ≥ 0.607.
- With s_pred ≤ s·2^−0.037, conversion loss ≤ log2(0.434·2^−0.037/0.607) = **−0.52**, i.e. a magnitude of at least 0.52 bits/shot. R1's bound was −0.36.

**Agent conversion loss:** A/H −0.005, B/H −0.002, A/Q −0.040, B/Q −0.002, A/T −0.007. Agent − human: +0.55 to +0.59 bits/shot (two-way CI, e.g. A/H 0.586 [0.402, 0.789]).

**Wording:** conversion loss = per-shot greedy-hit deficit, and part of it may be exploration (R2-M2). See (c).

### (b) Question information, same measures (R1-M3, R2-M4/M6, R3-M2)
**Measures, per question:**

| measure | humans (686 translated) | agent A/H | agent A/Q |
|---|---|---|---|
| EIG at ε = 0.1 | 0.388 [0.367, 0.409] (Grand et al.: 0.351) | 0.513 | 0.484 |
| EIG at ε = 0.075 | 0.452 | 0.595 | 0.563 |
| probability gain (Nelson) | 0.074 [0.063, 0.085] | 0.124 | 0.116 |
| L∞ = order-∞ g-leakage for the hit goal (Γ currency) | 0.295 [0.253, 0.336] | 0.443 | 0.406 |

- Humans: redundant questions 2.2 % (Grand et al.: 2.8 %).
- Other agent arms:
  - B/H: EIG_0.075 0.613, PG 0.201, L∞ 0.638.
  - B/Q: 0.535 / 0.188 / 0.654.
  - A/T: 0.603 / 0.115 / 0.419.
  - The scripted tB1 asked maximal-EIG questions with low goal value: PG 0.044, L∞ 0.128.

**Worst-case (P1) bits per question are ≈ the maximum for everyone.** Humans 0.868 of 0.888 at ε = 0.075; agents 1.000 (exact) or 0.884–0.888 (noisy). So the worst-case currency does not separate players. L∞ does.

**Ratios, agent A/H vs humans:**
- Per question: EIG 1.32×, PG 1.68×, L∞ 1.50×.
- Per game, EIG_0.075: 8.73 vs 2.46 → 3.6× (translated questions only), or 2.4× if every answered human question were as informative as the translated ones.
- **Replace "about twice as much decision-relevant information" with these numbers.**

**Questions per game:** humans asked 8.2 (1,033/126; 8.0 answered); 5.4 were translated and answered; agents asked 14.2–15.0.

### (c) Sink-all goal (R2-M2)
- Medians below count losses as ∞.
- Without questions the agent's sink-all performance matches humans with questions, and the agent never loses:
  - Humans: win rate 0.71, mean 26.0 shots on won games, median 29.
  - A/N: median 30.5; B/N: 30.0. Bayes-greedy: 28.5, win 0.98.
  - s_30 (sunk within 30 shots): humans 0.53, A/N 0.50, B/N 0.61, greedy 0.60.
- With exact questions the agent finishes in a median of 15.5–18.5 shots (A/H 18.5, A/T 18.0, B/H 15.5); with noisy questions in 19–21.
- Γ_G2(k) is in the table as an upper estimate (blind s0 is a lower bound).
- For all-won groups, per-shot Γ is a monotone transform of shots-to-win.

### (d) Two-way (captain × board) CIs (R1-M6)
- Human Γ 0.761: captain CI [0.666, 0.856], board CI [0.698, 0.829], two-way [0.621, 0.894].

| contrast | board-only CI | two-way CI |
|---|---|---|
| A/N − humans | — | −0.019 [−0.204, 0.174] |
| B/N − humans | — | +0.024 [−0.143, 0.189] |
| A/Q − humans | — | +0.330 [0.088, 0.570] |
| B/Q − humans | — | +0.466 [0.223, 0.728] |
| A/H − humans | [0.613, 0.878] | 0.738 [0.566, 0.923] |
| B/H − humans | — | 0.931 [0.761, 1.119] |
| tB1/H − humans | — | 0.636 [0.481, 0.802] |
| A/T − humans | — | 0.675 [0.519, 0.842] |

- TOST at ±0.2 bits: A/N and B/N are equivalent to humans-with-questions (90 % two-way CIs [−0.17, 0.14] and [−0.12, 0.16]). The 95 % CIs exclude differences larger than 0.20 / 0.19.
- Paired same-board agent contrasts are in the md table. Examples:
  - A/H − A/Q 0.408 [0.180, 0.658]
  - B/H − A/H 0.193 [0.097, 0.315]
  - A/T − A/H −0.062 [−0.202, 0.058]

### (e) Session variance for B (R1-M2)
- Only one same-cell pair of sessions exists: b1 − tB1 on H = 0.296 [0.166, 0.442].
- σ_session = 0.203 bits/shot (method of moments, 1 df).
- With this σ added, every B contrast CI spans 0, e.g.:
  - B/H − B/Q 0.466 [−0.12, 1.06]
  - B/H − A/H 0.193 [−0.28, 0.68]
- **"Q closes about half the gap"**, share = noise cost / exact gap:

| arm (exact-question baseline) | share | with session variance |
|---|---|---|
| A | 0.55 [0.26, 0.87] | [−0.05, 1.06] |
| B, b1 | 0.50 [0.29, 0.74] | [−0.21, 1.01] |
| B, tB1 | 0.27 [−0.11, 0.61] | — |
| B, mean of b1 and tB1 | 0.40 [0.13, 0.68] | [−0.36, 1.01] |

- Matching noise cost: A 0.408 [0.180, 0.658]; B with b1 0.466; B with tB1 0.170 [−0.065, 0.389]; B with both 0.310 [0.107, 0.514].
- Suggested wording: "matching answer accuracy removed 0.27–0.55 of the gap depending on arm and session; with session variance the share is not resolved".

### (f) Like-for-like readings (R1-M4, R2-M3, R3-M1)
- **Agent without questions vs the human shots-only proxy (Γ_shots 0.498 [0.389, 0.605]):**
  - A/N +0.24 [0.08, 0.42]
  - B/N +0.29 [0.16, 0.42]
  - Against the luck-adjusted proxy 0.535: +0.21 / +0.25.
- **Agent with noisy questions vs humans with questions:** A/Q +0.33 [0.09, 0.57], B/Q +0.47 [0.22, 0.73].
- **Agent without questions vs humans with questions:** equivalent within ±0.2.

### (g) Contamination (R1-M1)
**tB1 order:**
- The T copy preceded its H twin for **9 of 18** boards. R1's 9/18 is confirmed; the design was counterbalanced, not "T always first".
- Order effect (second-played minus first-played copy): −0.44 shots (exact sign-flip p = 0.62).
- Board fixed-effects regression: H effect +1.03 shots; position slope −0.025 shots/game.
- 6/18 boards have identical shot counts (R1 said 7; my count is 6).
- tB1 played through an unattended program, so model memory could not reach its moves. This is a symmetry check of the agent's program, not a contamination test.

**Reasoning-only T run:**
- tA1–tA4 (A, curl only) played t01–t05, t06–t10, t11–t14 and t15–t18: all 18 T boards, all won. Compared with a1–a3 on the same 18 boards in H.

| quantity | T | H | H − T, paired board CI |
|---|---|---|---|
| Γ | 1.436 | 1.499 | 0.062 [−0.058, 0.202], p = 0.33 |
| residual vs exact posterior | −0.020 [−0.077, 0.040] | +0.029 [−0.036, 0.097] | 0.050 [−0.019, 0.127], p = 0.17 |
| Γ_q | 0.655 | 0.766 | 0.111 [0.036, 0.184] |
| Γ_shots | 0.802 | 0.703 | −0.099 [−0.207, 0.016] |

- With session variance (σ 0.20; 3 vs 4 sessions), Γ H − T = 0.062 [−0.262, 0.390].
- Shots per board, H − T: −0.89 (sign-flip p = 0.39); totals H 311 vs T 327.
- Within-session position slope: +0.024 bits/game.
- **Conclusion: no detectable advantage of the reasoning-only agent on the published boards; the upper 95 % limit for the residual difference is 0.13 bits/shot.**
- A/T − humans (two-way): 0.675 [0.519, 0.842]. The A/T ratio to humans is 1.89.

### (h) Wordle (R1-M5, R2-M8, R3-M3)
- `same_words.py` docstring corrected: the bootstrap resamples instances only. `r2_wordle.py` adds a two-stage bootstrap, the mode split and both solver priors.
- **Humans on the 40 answers:** all 3.937, normal 3.941, hard 3.913 (hard mode = 20.0 % of plays).

**Solvers on the same 40 words:**

| solver | prior | mean guesses |
|---|---|---|
| bayes_a | 2,315-answer list | 3.500 (reproduces the archived value) |
| bayes_b | 12,972 allowed words | 3.975 |
| consrand_a | 2,315-answer list | 4.150 |
| consrand_b | 12,972 allowed words | 4.821 |

- **List knowledge is worth 0.475 guesses to the greedy solver** (0.671 to consistent-random).
- Humans (3.94) ≈ bayes_b (3.975); the wave-1 agent (3.375) ≈ bayes_a (3.500).

**Agent − humans:**

| contrast | instance bootstrap | two-stage bootstrap |
|---|---|---|
| wave 1 − all humans | −0.562 [−0.714, −0.402] | [−0.801, −0.314] |
| wave 1 − normal-mode humans | −0.566 [−0.721, −0.406] | — |
| O − all humans | −0.262 [−0.428, −0.097] | [−0.551, +0.006] |
| O − normal-mode humans | −0.266 [−0.424, −0.107] | [−0.549, −0.000] |

**Agent − solver:**

| contrast | estimate and CI |
|---|---|
| wave 1 − bayes_a | −0.125 [−0.325, +0.075] |
| wave 1 − bayes_b | −0.600 [−0.950, −0.250] |
| O − bayes_a | +0.175 [−0.025, +0.350] |
| O − bayes_b | −0.300 [−0.400, −0.200] (two-stage [−0.600, 0.000]) |

- Post-launch-only results are in the md file.
- **Reading:** the agent–human gap is the size of the value of the prior. Delete "not in information available".

### (i) Small fixes
- 2.6545 → **2.65** (NUMBERS.md fixed; the .tex still says 2.66).
- Holm: "agent-vs-solver Holm p ≥ 0.38; 0.19 is the O-vs-wave-1 priming contrast" (NUMBERS.md fixed).
- "Unbiased" → "consistent". The pooled estimand is shot-weighted; the per-game human mean Γ is 0.807.
- README §3 and human_report.md: stale IS-engine values (0.876, +0.109, 0.312) are marked legacy or replaced with exact-engine values (greedy 0.79, null residual +0.037).
- **Human per-move time limit: 60 s per stage** (move, question and answer are each a stage).
  - Source: BattleshipQA data, column `duration` = 60 in 10,444 of 10,475 rows.
  - The repository's treatment file says maxTime 150; Grand et al. do not state the value.
  - Timed-out moves (18 in 8 games) count against the 40-move budget but are not shots.
- Per-captain Γ: median 0.80, 90 % quantile 1.15, max 1.33. 28/42 captains are ≥ 0.70 and 13 are ≥ 1.0; none reaches 1.40.

## 3. Not done / caveats
- No new B sessions were run, so σ_session rests on one pair. The A-cell session inflation assumes A sessions vary like B sessions.
- Human question translations are mine (an LLM agent), checked against gold answers. The untranslatable third is excluded; that is a likely source of the remaining 0.107 residual.
- `analyze_ai.py` was not re-run. `ai_summary.json` is unchanged; the tA games are analysed in `r2_analysis.py` through the same `analyse()` cache. A full re-run would add an AI-A/T group and leave every existing group unchanged.
- R1 minor 1 (population greedy rerun with the exact engine) and minor 6 (parallel shots) were not addressed in this pass.

SET P LIVE
ANALYSIS DONE
