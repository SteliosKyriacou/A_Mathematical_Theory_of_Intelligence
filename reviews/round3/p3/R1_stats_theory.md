# Round-3 (final) referee report: P3 "Bits of Control: Humans and a Language-Model Agent on Identical Wordle and Battleship Instances"

**Referee R1+R2 (merged): statistics and behavioural data, together with theory and cognitive science.** Venue: TMLR.

**Material read**
- Paper: `papers/p3_human_vs_agent/*.tex`, `main_submission.pdf` (33 pp.; its text agrees with the .tex), `NUMBERS.md`.
- Outputs: `exp/p3/battleship/out/{ai_summary,r2_analysis,r2_extra,r2_set_p_noise}.json`, `out/r2/*`, `exp/p3/wordle/out/*`.
- Round-2 reports R1_stats, R2_theory_cogsci and R3_editor, and `RESPONSE.md`.

**What I re-ran.** I worked in a fresh `git clone` of commit `f01bcf5` in the scratch directory, using `.venv/bin/python`. The clone has been deleted.
- `r2_analysis.py --procs 14`: every one of the 3,369 leaves of the committed `r2_analysis.json` was reproduced exactly. The re-run adds 15 extra keys (Q-repeat counts) that the committed file lacks.
- `r2_set_p_noise.py`, `wordle/same_words.py` and `wordle/r2_wordle.py`: outputs identical to the committed files.
- `r2_translate.py`: prints "gold agreement 659 disagree 6", which matches the paper's 659/665.
- My own analyses from `ai_questions.csv`, `ai_moves.csv`, `human_moves.csv`, `ref_nq_*` and `r2/human_full_moves_eps0.075.csv`:
  - a residual on the question answers (contamination);
  - a test of whether human shots that miss the argmax are exploration (shot-dominance);
  - the tipping-point session SD for the session-variance claims;
  - TOST with session variance added.

No repository files were modified apart from this report.

---

## 1. Summary

This revision answers the round-2 reviews substantively:
- New set P (persistent noise) with a logged realized error rate.
- Reasoning-only players on the transformed boards (tA1–tA4).
- A human posterior that includes the humans' answers, from formal translations of 686 questions.
- Question quality under one posterior in Shannon, probability-gain, L∞ and worst-case bits.
- Two-way bootstrap, paired bootstrap, TOST and a session-variance term.
- Solvers under both priors in Wordle.
- The "channel-matched" framing removed; the human conversion estimand fixed; the false tB1 ordering statement corrected.

All numbers I checked reproduce. The claims are now mostly worded to match the evidence.

What remains is a small set of **claims stated more strongly than the statistics allow**, mostly in the new analyses:
- **(a) Contamination.** "Not better in any respect that board knowledge would produce" ignores a significant H>T difference in question gain Γ_q (p = 0.006). The "upper limit 0.13" on the residual omits session variance in the residual. The same-boards b1/tB1 pair shows that variance is about as large as the limit.
- **(b) Session variance.** It is added only to the P leads and the B-vs-A contrasts. The headline equivalence "within ±0.2 bits" (abstract, intro) fails once it is added. The surviving P leads survive only for σ_session ≤ 0.22–0.24, against a one-df point estimate of 0.20.
- **(c) False descriptive statement.** b1's ε_conv = 1.055 is said to lie "within the range" of the references (1.015–1.048). It is above that range.
- **(d) Approximate human bound stated as exact.** The human "at least 0.52 bits" shortfall is a bound only under an assumption about the humans' board luck.
- **(e) Two theory wordings are inexact:**
  - the Wordle "consistent ⇒ acquisition" premise, which neither player satisfies (the agent is consistent on only 79–84% of guesses);
  - the description of the hit-goal L∞ as the "order-∞ Sharma–Mittal" measure.

All of these are text-level fixes. One cheap re-analysis is optional.

## 2. Recommendation: **Minor revision (accept once the must-fix items are made)**

No new data are required. Every must-fix item is a rewording, or a re-computation from files already in the repository; I estimate a day of work. The empirical core is now well supported:
- the exact posterior and identity;
- the channel-dependent Battleship lead, including set P;
- the question-quality comparison;
- the Wordle prior bracket;
- outcome-inclusive certificates.

---

## 3. Status of the round-2 major issues (checked in the text, not in RESPONSE.md)

| # | Round-2 issue | Status | Evidence in the text / remaining gap |
|---|---|---|---|
| R1-M1a | False T-before-H ordering for tB1 | **Resolved** | §5.5 and Table 9 now say: counterbalanced, 9/18 T first; order analysis given (−0.44 shots, p = 0.62; FE +1.03, −0.03/game). Reproduced. |
| R1-M1b | Contamination test cannot reach model memory | **Partly** | tB1 is relabelled as a symmetry check of the program (good). New tA-vs-a1–a3 test added. Remaining gaps: Γ_q H>T (p = 0.006) is not discussed; residual CI excludes session variance; "not better in any respect" overclaims (MF-1, MF-2). |
| R1-M2 | B = program play; session variance | **Partly** | Disclosure ‡ is everywhere and good. σ_session = 0.20 (1 df) is added to the P leads, B−A contrasts and gap shares. Not added to the TOST equivalence or the residual bound. σ is treated as known (MF-3, MF-4). |
| R1-M3 / R2-M1 | Human conversion against the board-only posterior | **Resolved** (wording fix) | Translated-answer posterior: Γ_q 0.16, residual 0.11, deficit −0.59 (two-way −0.79 to −0.41). The "≥ 0.52" bound depends on an assumed luck term (MF-5). |
| R1-M4 / R2-M3 | "Channel-matched" overreach, N not matched | **Resolved** (one residual) | N is now "agent without questions vs humans with questions". Proxy contrast +0.24/+0.29, luck-adjusted +0.21/+0.25, upper bracket 1.08. Gold-set filtering, instructions and 60-s limit stated; "upper bound on inference" dropped. Remaining: the ±0.2 equivalence ignores session variance (MF-3). |
| R1-M5 | Wordle prior differed; docstring; two-stage | **Resolved** | Solver under both priors (0.475 guesses), mode split, two-stage CIs, conditional-on-40 statement. Caveats: optional O-2 (allowed-word prior understates human knowledge); abstract wording (MF-8). |
| R1-M6 | Clustering, pairing, multiplicity | **Resolved** | Two-way for every human contrast, paired same-board for agent contrasts, Battleship labelled exploratory. Fig. 1 caption still says "humans by captain" (O-6). |
| R2-M2 | G1 myopic; conversion penalizes exploration | **Partly** (acceptable) | Renamed "greedy-hit deficit" and defined as a per-shot variant of χ that charges exploration; G2 reported. No non-myopic reference or softmax fit (listed as limitation). The cheap check in O-1 supports the authors: human off-argmax shots are *also* less informative. |
| R2-M4 | Grand et al. human EIG and LLM results ignored | **Resolved** | Related work covers F1 0.37–0.72, Bayes-QMD 8%→82% and GPT-5. Human EIG_0.1 = 0.388 under P3's posterior vs 0.351 reported by Grand et al. "Twice" deleted. |
| R2-M5 | What the framework adds | **Resolved** | Explicit paragraphs in §1 and §3: R not binding, worst-case bits do not separate players, Γ*_K not computed, ideal-observer credit. Precision, F1 and shots-to-win shown next to Γ. |
| R2-M6 | Board bits vs goal utility | **Resolved** (wording fix) | PG, L∞ and worst-case bits added with Nelson and Crupi references. The order-∞ / Sharma–Mittal identification is inexact (MF-7). |
| R2-M7 | i.i.d. noise with repeats is optimistic | **Resolved** (one caveat) | Set P: persistent per question key; 0 repeats in P and 5/533 in Q; realized 9.1% (p = 0.17 vs 7.5%). Persistence is per exact key only, not across overlapping tile sets (O-4). The noisy reference still has 1 seed. |
| R2-M8 | Wordle "conversion, not information" contradicts P1 | **Partly** (wording) | Sentence replaced with Lemma `ident`. The new premise "whatever separates two players beyond their priors is acquisition" needs consistent players; the agent is consistent on only 84%/79% of guesses after the opener, and normal-mode humans need not be (MF-6). |
| R1 minors 1–7 | Easier boards, 2.65, Holm, "consistent", blind baseline, parallel shots, Γ_q | **Resolved** | All present. New rounding slips in O-5. |
| R2 minors | Sign convention, martingale caveat for probe, padding, ranking by k, heterogeneity, title, literature | **Resolved** | All present. Some optional literature not added, which is acceptable. |

---

## 4. Spot checks (35 items; all re-derived from re-run outputs or by hand)

| # | Paper value (location) | Source / recomputation | OK? |
|---|---|---|---|
| 1 | Humans s 0.434, s0 0.256, Γ 0.76 two-way [0.62, 0.89] (Tab. control) | r2 `human_Gamma_CI.two-way` 0.761 [0.621, 0.894] | ✓ |
| 2 | Γ_sh 0.50 [0.39, 0.61] | two-way 0.498 [0.389, 0.605] | ✓ |
| 3 | Human Γ_q 0.16 [0.11, 0.21]; residual 0.11 [0.03, 0.19] | 0.157 [0.107, 0.213]; 0.107 [0.029, 0.191] | ✓ |
| 4 | s_pred 0.362→0.403; s_conv 0.543→0.607; deficit −0.59 [−0.79, −0.41] | 0.3617/0.4031; 0.5427/0.6071; −0.591 [−0.794, −0.406] | ✓ |
| 5 | Bound log2(0.434·2^−0.037/0.607) = −0.52 | −0.521 (with zero luck −0.484: MF-5) | ✓ (arithmetic) |
| 6 | 61% of shots changed by answers | 0.610 | ✓ |
| 7 | Translations 686/1,011 (67.9%); gold 659/665 (99.1%); Spotter 91.1% | r2 `translation`; re-run `r2_translate.py` prints 659/6. `gold_answer_eq_program_truth` is **null** in JSON; the 659/665 is hard-coded in `r2_report.py` l.41 | ✓ (provenance gap, O-7) |
| 8 | Human EIG_0.1 0.388 [0.367, 0.409]; EIG_0.075 0.452; PG 0.074 [0.063, 0.085]; L∞ 0.295; WC 0.868; redundant 2.2% | `humans_translated` | ✓ (CIs cluster on 38 captains, not 42) |
| 9 | Ratios 1.32 / 1.68 / 1.50 (A/H 0.595, 0.124, 0.443) | 0.595/0.452 = 1.32; 0.124/0.074 = 1.68; 0.443/0.295 = 1.50 | ✓ |
| 10 | Per game 8.73 vs 2.46 → 3.6×; 2.4× | 3.55; 0.452·8.02 = 3.63 → 2.41 | ✓ |
| 11 | N: 0.74/0.78; diffs −0.02 [−0.20, 0.17], 0.02 [−0.14, 0.19]; 90% [−0.17, 0.14], [−0.12, 0.16]; TOST yes | −0.019 [−0.204, 0.174], 0.024 [−0.143, 0.189]; [−0.174, 0.140], [−0.116, 0.160]; True | ✓ |
| 12 | Proxy leads 0.24 [0.08, 0.42], 0.29 [0.16, 0.42]; luck-adjusted 0.535 | 0.244 [0.079, 0.417], 0.287 [0.164, 0.416]; 0.5347 | ✓ |
| 13 | Q leads 0.33 [0.09, 0.57], 0.47 [0.22, 0.73]; P 0.32 [0.09, 0.54], 0.50 [0.32, 0.70] | 0.330 [0.088, 0.570]; 0.466 [0.223, 0.728]; 0.316 [0.089, 0.544]; 0.505 [0.316, 0.698] | ✓ |
| 14 | P with session variance [0.02, 0.62], [0.07, 0.94] | [0.024, 0.624], [0.071, 0.939] | ✓ |
| 15 | P−Q: A −0.01 [−0.28, 0.26], B +0.04 [−0.19, 0.25]; shots −0.17/−0.33; B Γ_q −0.17, Γ_sh +0.26 | −0.014 [−0.284, 0.260]; 0.039 [−0.186, 0.246]; −0.167/−0.333; −0.174; +0.256 | ✓ |
| 16 | Realized P error 45/495 = 9.1% [6.7, 12.0], p = 0.17; pA3 7/60 [4.8, 22.6]; per player p ≥ 0.08; salt 7.6% | `r2_set_p_noise.json` (re-run identical): 0.0909 [0.067, 0.120], p 0.172; pA3 [0.048, 0.226]; min p 0.083 (pA4); 0.07600 | ✓ |
| 17 | Exact: 1.40–1.69; misses 2.2–5.9; deficit ≤ 0.012 | groups: 1.397–1.692; 2.2–5.9; max −0.0121 (b2) | ✓ |
| 18 | Gap shares A 0.55 [0.26, 0.87]; b1 0.50; tB1 0.27 | `e_gap_share` 0.553 [0.256, 0.873]; 0.500; 0.267 | ✓ |
| 19 | B−A: N +0.04 [−0.10, 0.18]; Q +0.14 [−0.16, 0.43]; P +0.19 [−0.01, 0.41]; b1 +0.19 [0.10, 0.32]; tB1 −0.10 [−0.26, 0.04]; b1 with session variance [−0.28, 0.68] | 0.043 [−0.097, 0.177]; 0.135 [−0.160, 0.431]; 0.189 [−0.013, 0.412]; 0.193 [0.097, 0.315]; −0.102 [−0.256, 0.039]; [−0.282, 0.680] | ✓ |
| 20 | σ_session 0.20; b1−tB1 0.30 [0.17, 0.44] | 0.2032; 0.296 [0.166, 0.442] | ✓ |
| 21 | tA vs a1–a3: Γ 1.436/1.499, H−T 0.06 [−0.06, 0.20]; session variance [−0.26, 0.39] | 0.0624 [−0.058, 0.202]; [−0.262, 0.396] | ✓ |
| 22 | Residual T −0.02 [−0.08, 0.04], H 0.03 [−0.04, 0.10], diff 0.05 [−0.02, 0.13] | −0.020 [−0.077, 0.040]; 0.029 [−0.036, 0.097]; 0.050 [−0.019, 0.127] | ✓ |
| 23 | Γ_q H−T 0.111 [0.036, 0.184], p 0.01 (Tab. 9) | 0.1111 [0.0359, 0.1842], p = 0.0064 | ✓ (but not discussed: MF-1) |
| 24 | Shots 311/327, −0.89/board, sign-flip p 0.39 | 311/327, −0.889, 0.392 | ✓ |
| 25 | tB1: 9/18 T first; −0.44, p 0.62; FE +1.03, −0.03; 6/18 identical | 9; −0.444, 0.619; 1.025, −0.025; 6 | ✓ |
| 26 | b1 ε_conv 1.055 "within the range" of references 1.015–1.048 | b1 1.0549; refs on H with questions: 1.0150, 1.0179, 1.0334, 1.0481 → **above** the range | **✗** (MF-2) |
| 27 | Captains: median 0.80, P90 1.15, max 1.33, min 0.03; 28/42 ≥ 0.70 | 0.802, 1.155, 1.334, 0.029; 28 | ✓ |
| 28 | G2 medians 30.5/30.0/29/28.5; humans win 0.71; s_30 0.53 | `c_sink_all` 29.0, 0.706, 0.532 (agent values as stated) | ✓ |
| 29 | Phase-weighted A/H 1.52, **CI 1.44–1.62** | 1.522 [**1.4345**, 1.619] → 1.43–1.62 | ✗ rounding (O-5) |
| 30 | Parallel excluded: 1.44 (H), **0.71 (N)**; ≤ 0.06 | 1.4444; **0.7047** → 0.70; max change 0.054 | ✗ rounding (O-5) |
| 31 | Wordle same-40: −0.56 [−0.71, −0.40] / two-stage [−0.80, −0.31]; O −0.26 [−0.43, −0.10] / [−0.55, +0.01]; 33/40, 27/40 | re-run: −0.562 [−0.714, −0.402] / [−0.801, −0.314]; −0.262 [−0.428, −0.097] / [−0.551, +0.006]; 33/7, 27/13 | ✓ |
| 32 | Normal/hard 3.941/3.913; differences −0.57/−0.27; post-launch −0.52/−0.24 (two-stage [−0.81, −0.22], [−0.54, +0.04]) | re-run identical | ✓ |
| 33 | List worth 0.475 (bayes_b 3.975 − bayes_a 3.500); consistent-random 0.671; agent − bayes_b −0.60 [−0.95, −0.25] | 0.475; 4.821 − 4.150 = 0.671; −0.600 [−0.950, −0.250] | ✓ |
| 34 | Humans on 40: s2 0.063, Γ1 7.19, Γ2 9.75; agent Γ2 10.44 | log2(0.0630·2315) = 7.19; log2(0.3731·2315) = 9.75; log2(0.6·2315) = 10.44 | ✓ |
| 35 | WordleBot 2.65 (2.6545), Γ1 6.82, 75%; probe 0.0674 → 7.29; capacity 0.62; WC 0.888 | log2(0.0489·2315) = 6.82; 0.0489/0.0648 = 0.754; log2(0.0674·2315) = 7.286; 1 − h2(0.075) = 0.616; log2 1.85 = 0.888 | ✓ |

**Result.** 35 checks covering about 110 numbers:
- 1 false descriptive statement (#26);
- 2 rounding slips (#29, #30);
- 1 provenance gap (#7);
- no computational discrepancy: every re-run output is bit-identical.

---

## 5. MUST-FIX

**MF-1. The contamination test must report the question channel, and the "in any respect" claim must go.**
*Location:* §5.5 "Reasoning-only players on transformed boards" ("On the published boards they were not better in any respect that board knowledge would produce"); Table 9; abstract; intro (v).

Board knowledge need not appear in the shot residual. A player who knows the board can launder it through questions, for example by asking about the tiles it believes hold a ship and then shooting them. The gain then appears in Γ_q, not in log(s/s_pred^full). Table 9 itself shows the signature:
- Γ_q is higher on H by 0.111 bits per shot (CI 0.036–0.184, p = 0.006);
- this is offset by a lower Γ_sh (−0.099, p = 0.09).

I ran the zero-mean test that applies to questions. With exact answers, (1[yes] − P(yes)) and (realized − expected surprisal) are martingale differences under the posterior. Per question:

| statistic | A/H (a1–a3) | A/T (tA1–tA4) | H − T [board bootstrap] |
|---|---|---|---|
| yes-rate − P(yes) | +0.088 (z = 2.9) | +0.017 (z = 0.6) | +0.071 [−0.03, 0.16], p = 0.15 |
| realized − expected surprisal | +0.028 | +0.003 | +0.024 [−0.03, 0.08], p = 0.39 |

Comparators:
- The b1 **program** on H also shows a yes-excess (+0.082, z = 2.6). A program cannot use model memory, so board luck on the fixed H boards is the likely cause.
- tB1/H shows +0.004, and the reference askers on H show +0.004/+0.006.

So the evidence does not indicate laundering. The H−T differences are not significant, and the b1 program has the same H yes-excess. But the claim "not better in any respect" is contradicted by the significant Γ_q difference.

*Fix:*
1. Replace the sentence with: "no detectable advantage in control (H−T +0.06, CI −0.06 to 0.20) or in the shot residual; question gain was higher on H (+0.11, p = 0.006), offset by lower shot information."
2. Report the question-answer residual (yes-rate and surprisal, H vs T) as part of the test. Note that the b1 program shows a similar H yes-excess, which points to board luck.
3. In the abstract and intro (v), write "no detectable advantage in control", not "no advantage".

**MF-2. The residual bound for the contamination test omits session variance in the residual, and the ε_conv statement is false.**
*Location:* §5.5 ("the data exclude a residual advantage larger than 0.13 bits per shot"); intro (v) ("upper 95% limit 0.13"); §5.5 "Across sessions" ("b1's ε_conv = 1.055 lies within the range … (1.015–1.048)"); Discussion ("no agent exceeded the Bayes value of its own experience by more than reference agents … did").

- **(a) The 0.13 limit is too narrow.** On the *same* H boards, under the same condition, the two program sessions have residuals +0.090 (b1) and −0.051 (tB1), a gap of 0.14. Neither program can carry board memory. The residual is policy-dependent luck on fixed boards, and it varies between sessions by about as much as the claimed 0.13 limit. Adding a residual session SD estimated from this pair (≈0.10, again one df) to the 3-vs-4-session comparison widens the H−T residual interval to roughly [−0.11, 0.21].
  *Fix:* state the 0.13 limit as board-bootstrap only. Give the session-adjusted interval, or say plainly that session-to-session residual variation (0.14 on the same boards) is as large as the limit.
- **(b) 1.055 > 1.048.**
  *Fix:* write "slightly above the range of the question-asking references (1.015–1.048) and inside the CI of the closest one (1.02–1.08); b1 is a program without access to model memory, and its residual (+0.09) exceeds the references' 0.02–0.06, illustrating board luck." Amend the Discussion sentence the same way.

**MF-3. The "equivalent within ±0.2 bits" claim does not survive the paper's own session variance.**
*Location:* abstract ("Without questions the agent is equivalent to the humans with questions (within ±0.2 bits per shot)"); intro (ii); §5.4 "The agent without questions"; Table 6.

TOST uses board-only and two-way intervals. The N arm has 2 (A) and 1 (B) sessions. Adding σ_session = 0.20 as the paper does elsewhere (σ²/2 for A, σ² for B) gives:
- A/N 90% CI ≈ [−0.30, 0.26];
- B/N ≈ [−0.38, 0.35].

Neither is equivalent at ±0.2. Equivalence holds at about ±0.30 (A) and ±0.39 (B). The margin of 0.2 (26% of human Γ) is also chosen post hoc and not justified.

*Fix:* say "equivalent within ±0.2 on board-and-captain resampling; with the session variance estimated from the scratchpad pair, differences beyond about ±0.3 (A) / ±0.4 (B) are excluded." Justify the margin, or present the excluded range only. Move the qualifier into the abstract and intro (ii).

**MF-4. σ_session (one df) is treated as known; report the tipping point.**
*Location:* §3 "Statistics"; §5.4 ("adding the session variance, the P leads remain above zero"); RESPONSE ("the P leads over humans survive").

With one df, the 95% upper confidence limit for σ is about 30× the point estimate, so "survives" is conditional on σ ≈ 0.20. By normal approximation from the reported intervals:
- the A/P lead loses significance at σ ≈ 0.22;
- the B/P lead at σ ≈ 0.24.

Both are barely above 0.20. Also, σ comes from *program* sessions (B) but is applied to reasoning-only sessions (A), whose between-session variation has not been estimated.

*Fix:*
1. Report the tipping-point σ for each "survives" statement: "the P leads remain above zero for σ_session ≤ 0.22 (A) and ≤ 0.24 (B); the one-df estimate is 0.20 and could be considerably larger."
2. State that σ is from B sessions and is applied to A by assumption.

**MF-5. The human "at least 0.52 bits per shot" is an approximation, not a bound.**
*Location:* abstract; intro (iii); §5.3 "Human conversion"; Discussion; NUMBERS.md.

The derivation is sound only up to one step. s_conv ≥ 0.607 holds for any refinement of the translated-answer posterior under the same model. The step s_pred ≤ s·2^−0.037 assumes the humans' board luck on these 18 boards equals Bayes-greedy's (0.037). Luck is policy-dependent, and it can be zero or negative for the human policy:
- with zero luck the figure is log2(0.434/0.607) = **−0.48**;
- in general it is −0.48 − luck.

*Fix:* write "about 0.5 bits per shot (0.48 assuming no board luck; 0.52 with the Bayes-greedy luck of 0.037)". Call it a bound only on s_conv. Use "about 0.5" in the abstract.

**MF-6. The Wordle premise "consistent ⇒ all differences are acquisition" is applied to players who are not consistent.**
*Location:* §3 "Attainable control and efficiency" (last sentence); §4.4 ("Because consistent guessing converts perfectly in Wordle (Lemma ident), whatever separates two players beyond their priors is acquisition").

Lemma `ident` gives zero conversion loss only for guesses consistent with the feedback, scored as terminal actions under the 2315 prior.
- Table 3 shows the agent's later guesses were consistent only 84% (wave 1) and 79% (O) of the time.
- Normal-mode humans (80% of plays) are not constrained to be consistent.
- For mean guesses, each guess is both experiment and terminal action, which is the same myopia issue as Battleship's G1.

So separation can also come from conversion (inconsistent terminal guesses).

*Fix:* "For players whose guesses are consistent with the feedback, conversion is perfect and differences are acquisition or prior. Neither population is fully consistent (agent 79–84% of post-opener guesses; normal-mode humans unconstrained), so for mean guesses the difference mixes acquisition, conversion and prior." The conclusion (the comparison cannot isolate inference) stands.

**MF-7. Describe the hit-goal L∞ accurately.**
*Location:* §3 "Which bits" ("for the hit goal it is the logarithmic form of the probability gain of Nelson (2005), and it is the order-∞ member of the Sharma–Mittal family of Crupi et al. (2018)"); §2; Table 8 caption ("order-∞ (min-entropy) leakage").

The Sharma–Mittal and Rényi-∞ measures in Crupi et al., and Nelson's probability gain, are defined on a probability distribution over a partition of hypotheses: max_h P(h). Here max_x p(x) is taken over *tile occupancy marginals*, which do not sum to 1. The quantity is the multiplicative g-leakage for the gain function g(θ,x) = 1[x∈θ], a correct and natural generalization, but it is not a member of the Sharma–Mittal family and not min-entropy.

*Fix:* "the multiplicative g-leakage for the hit gain function, a goal-specific generalization of probability gain; it reduces to the order-∞ (min-entropy) Sharma–Mittal measure when the goal is to identify the hypothesis." Change "(min-entropy)" in the Table 8 caption accordingly.

**MF-8. Abstract: qualify the de-primed Wordle difference.**
*Location:* abstract and intro (iv) ("the agent needed 0.26–0.56 fewer guesses").

The 0.26 (de-primed O) difference is not robust to resampling games:
- the two-stage CI is −0.55 to +0.01 on all 40 answers;
- and −0.54 to +0.04 post-launch.

*Fix:* "0.56 fewer guesses when told the answer list (two-stage CI 0.31–0.80) and 0.26 without that statement (CI includes 0)", or equivalent.

---

## 6. Optional (recommended) items

**O-1. Settle part of R2-M2 cheaply: human off-argmax shots are not myopic exploration.** I computed this from `human_moves.csv`, `r2/human_full_moves_eps0.075.csv`, `ai_moves.csv` and `ref_nq_moves.csv`. Measures: the share of shots at the argmax tile, and the mean ratio of the chosen shot's expected information to the maximum available.

| player | argmax share | EIG ratio (chosen / max) |
|---|---|---|
| Humans, translated-answer posterior | 0.29 | 0.65 |
| Humans, board posterior | 0.26 | 0.66 |
| Bayes-greedy on H | 0.94 | 0.88 |
| Agent N | 0.51–0.63 | 0.84–0.88 |
| Question-asking references | 0.37–0.47 | 0.76–0.84 |

Among human off-argmax shots, only 6.8% are at the maximum-information tile. On average, human shots are both less likely to hit and less informative (Shannon) than the reference shots. So the greedy-hit deficit is not explained by myopic information-seeking. Non-myopic exploration is still possible, but much less plausible. One sentence and one table row would strengthen §5.3 considerably and partly answer the missing softmax/rollout analysis.

**O-2. Wordle prior bracket.** The allowed-word uniform prior understates what 2022 humans knew. The answer list leaked in January 2022, and people know that answers are common words; §4.3 itself calls this prior mis-specified for R. "Humans perform like the solver without the list" is therefore a lower-bracket comparison. Add a frequency-weighted prior solver (e.g. a word-frequency prior over the 12,972 allowed words) as a middle bracket, or say that 0.475 is an upper bound on the prior advantage the agent had over humans.

**O-3. State dependence of per-question quality.** The agent front-loads its questions and humans spread theirs. PG and L∞ depend on the posterior state. The first-8 analysis helps but does not condition on state. Report the per-question ratio to the best question in a fixed menu at the same state (as is done for shots), at least for PG.

**O-4. Limits of set P.** Errors are persistent per exact question key (kind, ship, sorted tile set) but independent across *overlapping* tile sets. A player can still average noise with near-duplicate questions, whereas a human partner's misreading (e.g. of which ship is "red") would correlate across related questions. Report how often P players asked overlapping questions about the same ship, or add this to the "what P does not match" sentence. The noisy max-information reference still uses one seed.

**O-5. Rounding.**
- Phase-weighted A/H CI: 1.43–1.62, not 1.44–1.62 (lo = 1.4345). Fix in §5.4 and NUMBERS.md.
- Parallel-shot exclusion on N: 0.70, not 0.71 (0.7047).

**O-6. Fig. 1 caption.** It says "humans by captain"; the tables use two-way for humans (0.62–0.89 vs the figure's 0.67–0.86). Use the two-way interval, or state the difference.

**O-7. Provenance of 659/665.** `r2_analysis.json` has `gold_answer_eq_program_truth: null`, and the 659/665 figure is hard-coded in `r2_report.py`. `NUMBERS.md` points to the JSON. Write the count into `translation_status.json` or `r2_analysis.json`.

Separately, 847 of the 1,033 translations are manual, "produced by an agent and checked against the gold answers". If any translation was revised after a gold disagreement, the 99.1% is not an independent validation. Say whether it was, or report agreement before checking.

**O-8. Session variance for A arms.** The A sessions play disjoint board subsets, so the board bootstrap already absorbs part of the session variance. Adding σ²/k on top is conservative for A and exact only for single-session B cells. One sentence would make the direction clear.

**O-9. G2 argument in the Discussion.** "The humans' 29% of lost games and the agent's none point the same way" uses losses as support for the conversion reading. Losses reflect overall efficiency. Some are partly due to time-outs (18 timed-out moves) and the 40-move cap. The agent *without* questions also never lost, while matching the humans' G2 median. Soften to "is consistent with".

---

## 7. Strengths (brief)

- Exact reproducibility: every re-run output is bit-identical, and NUMBERS.md maps almost every number to a source.
- Set P is well designed and honestly reported: realized error logged against truth, per-player rates, persistence verified, P≈Q stated as "not detectably different" with wide CIs.
- The human posterior built from translated answers is a real advance. It turns an inference that was previously confounded into a measured Γ_q (0.16) and a comparable deficit.
- Question quality is placed in one posterior and four currencies, with the human EIG validated against Grand et al. (0.388 vs 0.351). The cog-sci framing (probability gain vs information gain) is now appropriate.
- The text now states which comparisons are like for like and which are not. The "what the framework adds" paragraph is candid.

With MF-1 to MF-8 made, I would support acceptance.
