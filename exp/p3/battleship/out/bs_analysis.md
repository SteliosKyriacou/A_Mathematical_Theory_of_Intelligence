# Battleship analyses

Source: `bs_analysis.py` → `out/bs_analysis.json` (rendered by `bs_report.py`); answer-conditioned human posterior and
question measures: `bs_human_full.py` → `out/answers/`; question translations: `bs_translate.py` + `bs_translations_manual.json`.
All CIs 95 %, B = 10,000, seed 2027. 'two-way' = captain × board product-weight bootstrap (humans) with the same board
weights for the agent (paired by source board). Agent-agent contrasts: paired same-board bootstrap. Bits are Shannon
unless tagged worst-case (WC) or order-∞ (L∞).

## (a) Human conversion with an answer-conditioned posterior

Translation of the 1,033 human questions into the referee's formal forms (tile-set question for any ship or a colour,
orientation, length): 686 of the 1011 answered questions are expressible (67.9%); the rest (touching, conjunctions such as 'horizontal ship in row G',
counts, 'which half has more', advice requests, unresolvable discourse) are left out. Regions read pragmatically as
'a not-yet-revealed ship tile' (the gold annotators' stateful reading). The program agrees with the gold answer on the
true board for 659 of 665 gold-labelled translated questions (99.1%; not blind: the translator saw the gold labels); the Spotter's answer equals the program's truth
for 91.1% of the 686 (≈ the 92.5 % gold accuracy). The Spotter's
answer enters as a likelihood factor with ε = 0.075 (sensitivity ε = 0.15).

| humans, pooled over 3,470 shots | estimate | captain CI | two-way CI | two-way, ε = 0.15 |
|---|---|---|---|---|
| Γ | 0.761 | [0.666, 0.856] | [0.621, 0.894] | 0.761 [0.621, 0.894] |
| Γ_shots (board posterior) | 0.498 | [0.429, 0.564] | [0.389, 0.605] | 0.498 [0.389, 0.605] |
| Γ_q (translated answers) | 0.157 | [0.121, 0.193] | [0.107, 0.213] | 0.124 [0.085, 0.170] |
| residual log2(s/s_pred,full) | 0.107 | [0.057, 0.154] | [0.029, 0.191] | 0.139 [0.060, 0.226] |
| conversion loss, full posterior | -0.591 | [-0.729, -0.461] | [-0.794, -0.406] | -0.580 [-0.786, -0.395] |
| conversion loss, board posterior (paper) | -0.586 | [-0.731, -0.448] | [-0.796, -0.397] | -0.586 [-0.796, -0.397] |
| Γ*_conv, full | 1.245 | [1.169, 1.321] | [1.131, 1.367] | 1.202 [1.084, 1.329] |
| ε_conv, full | 0.611 | [0.518, 0.709] | [0.479, 0.752] | 0.633 [0.492, 0.786] |
| s_pred, full | 0.403 | [0.376, 0.432] | [0.349, 0.465] | 0.394 [0.341, 0.455] |
| s_conv, full | 0.607 | [0.577, 0.639] | [0.533, 0.676] | 0.589 [0.515, 0.660] |

* Adding the answers moves 61% of the human shots' posteriors, raises the best attainable hit rate
  (s_conv 0.543 → 0.607) as much as the predicted rate (0.362 → 0.403), so the human conversion
  loss is unchanged: **-0.59 bits/shot  [-0.79, -0.41] (two-way)**, vs −0.59 on the board posterior.
* Bound for any posterior that refines this one (e.g. one that also used the untranslated questions): E max p can only
  increase, so s_conv ≥ 0.607; with s_pred ≤ s·2^−0.037 (the Bayes-greedy residual on the same boards),
  the human conversion loss is at most log2(0.434·2^−0.037/0.607) = **-0.52 bits/shot** (R1's bound with the
  board-posterior s_conv was -0.36). Magnitude ≥ 0.52 bits/shot.
* Residual after the translated answers: 0.107 [0.029, 0.191] (two-way); the untranslated third of the
  questions and pragmatic answers plausibly carry it (bayes-greedy null 0.037).
* Agent − human, two-way CIs (agent conversion loss in brackets):

| agent group | agent conv. loss | Δ conversion loss | Δ Γ_q | Δ residual |
|---|---|---|---|---|
| AI-A/H | -0.005 | 0.586 [0.402, 0.789] | 0.609 [0.520, 0.708] | -0.077 [-0.188, 0.023] |
| AI-B/H | -0.002 | 0.589 [0.405, 0.792] | 0.656 [0.530, 0.798] | -0.017 [-0.118, 0.080] |
| AI-Bss/H | -0.003 | 0.588 [0.403, 0.790] | 0.535 [0.421, 0.668] | -0.158 [-0.262, -0.064] |
| AI-A/Q | -0.040 | 0.551 [0.362, 0.754] | 0.334 [0.261, 0.414] | -0.162 [-0.288, -0.041] |
| AI-B/Q | -0.002 | 0.589 [0.404, 0.792] | 0.484 [0.395, 0.588] | -0.121 [-0.239, -0.006] |
| AI-A/T | -0.007 | 0.583 [0.399, 0.786] | 0.498 [0.406, 0.601] | -0.127 [-0.235, -0.026] |
| AI-A/P | -0.029 | 0.562 [0.378, 0.766] | 0.351 [0.277, 0.429] | -0.179 [-0.289, -0.067] |
| AI-B/P | -0.002 | 0.589 [0.404, 0.791] | 0.310 [0.206, 0.426] | -0.163 [-0.308, -0.036] |

Caveat (R2-M2): 'conversion loss' is the per-shot greedy-hit deficit (G1 is myopic); part of it can be deliberate
exploration that pays off later — see the sink-all goal in (c).

## (b) Question information: humans vs agent under the same measures

Per formal question, under the posterior just before it (all earlier shots and answers): EIG_ε = H2(p_yes(1−ε)+(1−p_yes)ε) − H2(ε)
(Shannon bits about the board; Grand et al. use ε = 0.1, max 0.531); probability gain PG_ε = Σ_a P(a) max_x p(x|a) − max_x p(x)
(Nelson 2005, hit goal); L∞_ε = log2(Σ_a P(a) max_x p(x|a) / max_x p(x)) = g-leakage of the answer for the hit gain function
(order-∞ / min-entropy family, Γ currency); WC_ε = maximal leakage of the question channel on the current support
(P1 worst-case bits: 1 bit for any non-redundant exact question, log2(2·0.925) = 0.888 for a noisy one, 0 if redundant).
Humans: the 686 translated, answered questions (posterior conditioned on earlier translated answers with ε = 0.075).

| group | n q | q/game | EIG_0.1 | EIG_0.075 | PG_0.075 | L∞_0.075 | WC (actual channel) | EIG / PG / L∞ actual channel |
|---|---|---|---|---|---|---|---|---|
| humans (translated) | 686 | 8.2 asked, 5.4 transl. | 0.388 [0.367, 0.409] | 0.452 [0.427, 0.476] | 0.074 [0.063, 0.085] | 0.295 [0.253, 0.336] | 0.868 [0.852, 0.881] | (= ε 0.075) |
| AI-A/H | 264 | 14.7 | 0.513 [0.505, 0.520] | 0.595 [0.586, 0.603] | 0.124 [0.108, 0.142] | 0.443 [0.406, 0.482] | 1.000 [1.000, 1.000] | 0.971 / 0.149 / 0.514 |
| AI-A/P | 269 | 14.9 | 0.498 [0.489, 0.507] | 0.578 [0.568, 0.588] | 0.111 [0.095, 0.129] | 0.399 [0.354, 0.447] | 0.888 [0.888, 0.888] | 0.578 / 0.111 / 0.399 |
| AI-A/Q | 267 | 14.8 | 0.484 [0.471, 0.497] | 0.563 [0.548, 0.577] | 0.116 [0.101, 0.132] | 0.406 [0.369, 0.443] | 0.884 [0.878, 0.888] | 0.563 / 0.116 / 0.406 |
| AI-A/T | 269 | 14.9 | 0.520 [0.516, 0.523] | 0.603 [0.599, 0.607] | 0.115 [0.104, 0.127] | 0.419 [0.396, 0.445] | 1.000 [1.000, 1.000] | 0.982 / 0.137 / 0.485 |
| AI-B/F | 264 | 14.7 | 0.530 [0.529, 0.530] | 0.614 [0.613, 0.615] | 0.055 [0.042, 0.070] | 0.150 [0.124, 0.179] | 1.000 [1.000, 1.000] | 0.998 / 0.068 / 0.182 |
| AI-B/H | 256 | 14.2 | 0.528 [0.527, 0.529] | 0.613 [0.612, 0.614] | 0.201 [0.193, 0.209] | 0.638 [0.609, 0.664] | 1.000 [1.000, 1.000] | 0.996 / 0.241 / 0.734 |
| AI-B/P | 226 | 12.6 | 0.530 [0.530, 0.531] | 0.615 [0.615, 0.615] | 0.104 [0.096, 0.114] | 0.428 [0.401, 0.453] | 0.888 [0.888, 0.888] | 0.615 / 0.104 / 0.428 |
| AI-B/Q | 266 | 14.8 | 0.460 [0.441, 0.477] | 0.535 [0.513, 0.555] | 0.188 [0.180, 0.196] | 0.654 [0.618, 0.688] | 0.888 [0.888, 0.888] | 0.535 / 0.188 / 0.654 |
| AI-Bss/H | 270 | 15.0 | 0.531 [0.530, 0.531] | 0.615 [0.615, 0.615] | 0.044 [0.037, 0.053] | 0.128 [0.107, 0.155] | 1.000 [1.000, 1.000] | 0.999 / 0.056 / 0.155 |
| AI-Bss/T | 270 | 15.0 | 0.531 [0.531, 0.531] | 0.615 [0.615, 0.615] | 0.040 [0.036, 0.044] | 0.117 [0.105, 0.128] | 1.000 [1.000, 1.000] | 0.999 / 0.051 / 0.143 |

* Human mean EIG at ε = 0.1: **0.388 [0.367, 0.409] bits/question** (translated questions, exact posterior) vs
  Grand et al.'s 0.351 (all questions, their SMC posterior and CodeSpotter translations); redundant (p_yes ∈ {0,1}): 2.2% (Grand: 2.8 %).
* Per game (translated questions only): humans EIG_0.075 2.46, PG 0.40, L∞ 1.61, WC 4.73; if the untranslated answered questions were as informative: EIG_0.1 3.11 bits/game.
  Agent per game: AI-A/H EIG_0.075 8.73, PG 1.82, L∞ 6.50; AI-A/Q EIG_0.075 8.35, PG 1.72, L∞ 6.02; AI-B/H EIG_0.075 8.71, PG 2.86, L∞ 9.07; AI-B/Q EIG_0.075 7.91, PG 2.77, L∞ 9.66.
* Same-measure ratios (agent A/H : humans): EIG_0.075 per question 1.32×, PG 1.68×, L∞ 1.50×; per game EIG_0.075 3.6× (translated only) or 2.4× (all answered questions at the human mean).
  The paper's 'about twice as much decision-relevant information' should be replaced by these numbers.
* First 8 questions only (human-like budget), EIG_0.075 / PG_0.075: AI-A/H 0.590 / 0.111; AI-A/P 0.572 / 0.097; AI-A/Q 0.568 / 0.104; AI-A/T 0.603 / 0.104; AI-B/F 0.615 / 0.018; AI-B/H 0.614 / 0.190; AI-B/P 0.615 / 0.089; AI-B/Q 0.527 / 0.200; AI-Bss/H 0.615 / 0.058; AI-Bss/T 0.615 / 0.051.
* Worst-case (P1) bits per question are ≈ the maximum for everyone (humans 0.868 of 0.888 at ε = 0.075; agents 1.000 exact /
  0.884–0.888 noisy): the worst-case currency does not separate players; the order-∞ goal measure L∞ does (humans 0.30,
  agents 0.12–0.65 at ε = 0.075). Note the scripted-B sessions tB1 and b2 ask max-EIG questions (EIG ≈ max) with low
  probability gain (0.04–0.06): high EIG is not high goal value (Grand et al.; Nelson et al. 2010).

## (c) Sink-all goal

s_k = P(all four ships sunk within k shots); s0_k = blind lower bound (greedy blind search, `blind_completion.json`), so
Γ_G2(k) = log2(s_k/s0_k) are upper estimates; the s0-free comparison on the same boards is s_k itself.

| group | games | win | mean shots (won) | median shots-to-win (loss = ∞) | mean misses | s_20 | s_25 | s_30 | s_35 | s_40 | Γ_G2(30) | Γ_G2(40) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| humans | 126 | 0.71 | 26.0 | 29.0 | 15.6 | 0.12 | 0.37 | 0.53 | 0.64 | 0.71 | 5.84 | 3.63 |
| AI-A/H | 18 | 1.00 | 17.3 | 18.5 | 4.7 | 0.83 | 1.00 | 1.00 | 1.00 | 1.00 | 6.76 | 4.13 |
| AI-A/N | 18 | 1.00 | 29.6 | 30.5 | 17.0 | 0.11 | 0.22 | 0.50 | 0.83 | 1.00 | 5.76 | 4.13 |
| AI-A/P | 18 | 1.00 | 23.3 | 23.0 | 10.7 | 0.39 | 0.72 | 0.89 | 0.94 | 1.00 | 6.59 | 4.13 |
| AI-A/Q | 18 | 1.00 | 23.5 | 21.0 | 10.9 | 0.44 | 0.67 | 0.83 | 0.83 | 1.00 | 6.49 | 4.13 |
| AI-A/T | 18 | 1.00 | 18.2 | 18.0 | 5.6 | 0.78 | 1.00 | 1.00 | 1.00 | 1.00 | 6.76 | 4.13 |
| AI-B/F | 18 | 1.00 | 17.1 | 17.0 | 4.5 | 0.89 | 1.00 | 1.00 | 1.00 | 1.00 | – | – |
| AI-B/H | 18 | 1.00 | 14.8 | 15.5 | 2.2 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 6.76 | 4.13 |
| AI-B/N | 18 | 1.00 | 29.1 | 30.0 | 16.5 | 0.06 | 0.28 | 0.61 | 0.89 | 1.00 | 6.04 | 4.13 |
| AI-B/P | 18 | 1.00 | 20.7 | 20.0 | 8.1 | 0.56 | 0.89 | 0.94 | 0.94 | 1.00 | 6.67 | 4.13 |
| AI-B/Q | 18 | 1.00 | 21.0 | 19.0 | 8.4 | 0.67 | 0.72 | 0.89 | 1.00 | 1.00 | 6.59 | 4.13 |
| AI-Bss/H | 18 | 1.00 | 18.6 | 18.0 | 5.9 | 0.83 | 1.00 | 1.00 | 1.00 | 1.00 | 6.76 | 4.13 |
| AI-Bss/T | 18 | 1.00 | 17.6 | 18.0 | 4.9 | 0.89 | 1.00 | 1.00 | 1.00 | 1.00 | 6.76 | 4.13 |
| REF-greedy/H | 90 | 0.98 | 28.4 | 28.5 | 16.1 | 0.04 | 0.37 | 0.60 | 0.84 | 0.98 | 6.02 | 4.10 |
| REF-qa_exact/H | 54 | 1.00 | 18.3 | 18.0 | 5.7 | 0.67 | 0.91 | 0.98 | 1.00 | 1.00 | 6.73 | 4.13 |
| REF-qa_exact_info/H | 54 | 1.00 | 18.1 | 17.0 | 5.4 | 0.76 | 0.96 | 1.00 | 1.00 | 1.00 | 6.76 | 4.13 |
| REF-qa_noisy/H | 54 | 1.00 | 20.8 | 21.0 | 8.2 | 0.48 | 0.76 | 0.93 | 0.98 | 1.00 | 6.64 | 4.13 |
| REF-qa_noisy_info/H | 18 | 1.00 | 20.2 | 20.0 | 7.6 | 0.56 | 0.83 | 1.00 | 1.00 | 1.00 | 6.76 | 4.13 |

Reading: for all-won groups per-shot Γ is a monotone transform of shots-to-win (s = Σ ship tiles / shots). Without
questions the agent (N) sinks all ships in a median 30–30.5 shots, like humans *with* questions (29, losses as ∞) and
Bayes-greedy (28.5); it never loses within 40 (humans lose 29 %). With exact questions (A/H, A/T, B/H) it finishes in
15.5–18.5 shots; with noisy questions (Q) in 19–21.

## (d, f) Human-vs-agent contrasts with two-way clustering

Human Γ = 0.761: captain CI [0.666, 0.856], board CI [0.698, 0.829], two-way [0.621, 0.894].
Human shots-only proxy Γ_shots (board-predicted) = 0.498 [0.389, 0.605] (two-way); luck-adjusted 0.535 (Γ_shots + greedy residual 0.037).

| agent group | agent Γ | Δ vs humans with questions: board-only | two-way | 90 % two-way | TOST ±0.2 | Δ vs human shots-only proxy (two-way) |
|---|---|---|---|---|---|---|
| AI-A/H | 1.499 | 0.738 [0.613, 0.878] | 0.738 [0.566, 0.923] | [0.593, 0.893] | no | 1.001 [0.832, 1.186] |
| AI-B/H | 1.692 | 0.931 [0.809, 1.078] | 0.931 [0.761, 1.119] | [0.789, 1.089] | no | 1.194 [1.026, 1.387] |
| AI-Bss/H | 1.397 | 0.636 [0.534, 0.743] | 0.636 [0.481, 0.802] | [0.505, 0.771] | no | 0.899 [0.748, 1.056] |
| AI-Bss/T | 1.470 | 0.709 [0.627, 0.805] | 0.709 [0.562, 0.863] | [0.587, 0.838] | no | 0.972 [0.829, 1.123] |
| AI-A/N | 0.742 | -0.019 [-0.163, 0.132] | -0.019 [-0.204, 0.174] | [-0.174, 0.140] | equivalent | 0.244 [0.079, 0.417] |
| AI-B/N | 0.785 | 0.024 [-0.091, 0.138] | 0.024 [-0.143, 0.189] | [-0.116, 0.160] | equivalent | 0.287 [0.164, 0.416] |
| AI-A/Q | 1.091 | 0.330 [0.119, 0.538] | 0.330 [0.088, 0.570] | [0.128, 0.533] | no | 0.593 [0.381, 0.814] |
| AI-B/Q | 1.227 | 0.466 [0.260, 0.702] | 0.466 [0.223, 0.728] | [0.261, 0.683] | no | 0.729 [0.510, 0.975] |
| AI-A/T | 1.436 | 0.675 [0.579, 0.795] | 0.675 [0.519, 0.842] | [0.543, 0.815] | no | 0.939 [0.795, 1.090] |
| AI-A/P | 1.077 | 0.316 [0.128, 0.509] | 0.316 [0.089, 0.544] | [0.130, 0.508] | no | 0.579 [0.379, 0.795] |
| AI-B/P | 1.266 | 0.505 [0.358, 0.656] | 0.505 [0.316, 0.698] | [0.346, 0.664] | no | 0.768 [0.589, 0.961] |
| AI-Bmean/H | 1.537 | 0.776 [0.687, 0.878] | 0.776 [0.628, 0.936] | [0.651, 0.910] | no | 1.039 [0.893, 1.196] |

(f) Reviewers' reading: agent *without* questions vs the human shots-only proxy — A/N +0.24 [0.08, 0.42], B/N +0.29 [0.16, 0.42] bits/shot (vs luck-adjusted proxy 0.535: +0.21 / +0.25); agent *with* noisy questions vs humans with questions — A/Q +0.33 [0.09, 0.57], B/Q +0.47 [0.22, 0.73].
Agent without questions vs humans with questions (A/N, B/N): equivalent within ±0.2 bits/shot by TOST (90 % two-way CIs
[-0.17, 0.14] and [-0.12, 0.16]); the 95 % two-way CIs exclude differences beyond 0.20 and 0.19.

## (d, e) Paired same-board agent contrasts and session variance

Session SD for condition B from the only same-cell pair (b1 vs tB1 on H): b1 − tB1 = 0.296 [0.166, 0.442] (paired);
method-of-moments σ_session = sqrt((d² − Var_board(d))/2) = **0.203** bits/shot (1 df; plug-in). 'with session' adds
N(0, σ²(1/k_a + 1/k_b)) to each replicate (k = sessions in the cell; A cells assumed to vary like B — conservative/sensitivity).

| contrast | Δ Γ paired board CI | Δ Γ with session variance | added SD | Δ residual | Δ Γ_q |
|---|---|---|---|---|---|
| AI-A/H - AI-A/Q | 0.408 [0.180, 0.658] (p < 1e-4) | 0.408 [-0.028, 0.842] | 0.186 | 0.085 [-0.041, 0.218] | 0.275 [0.192, 0.368] |
| AI-B/H - AI-B/Q | 0.466 [0.278, 0.675] (p < 1e-4) | 0.466 [-0.123, 1.059] | 0.287 | 0.104 [0.002, 0.200] | 0.172 [0.070, 0.295] |
| AI-Bss/H - AI-B/Q | 0.170 [-0.065, 0.389] (p = 0.14) | 0.170 [-0.435, 0.780] | 0.287 | -0.037 [-0.157, 0.086] | 0.051 [-0.072, 0.179] |
| AI-Bmean/H - AI-B/Q | 0.310 [0.107, 0.514] (p = 0.0026) | 0.310 [-0.230, 0.819] | 0.249 | 0.032 [-0.072, 0.133] | 0.107 [0.016, 0.212] |
| AI-A/Q - AI-A/N | 0.349 [0.193, 0.511] (p < 1e-4) | 0.349 [-0.075, 0.777] | 0.203 | -0.022 [-0.136, 0.083] | 0.491 [0.436, 0.557] |
| AI-B/Q - AI-B/N | 0.442 [0.282, 0.632] (p < 1e-4) | 0.442 [-0.159, 1.040] | 0.287 | -0.005 [-0.133, 0.116] | 0.641 [0.549, 0.743] |
| AI-B/H - AI-A/H | 0.193 [0.097, 0.315] (p < 1e-4) | 0.193 [-0.282, 0.680] | 0.235 | 0.060 [-0.034, 0.162] | 0.047 [-0.024, 0.139] |
| AI-Bss/H - AI-A/H | -0.102 [-0.256, 0.039] (p = 0.166) | -0.102 [-0.588, 0.387] | 0.235 | -0.081 [-0.180, 0.018] | -0.075 [-0.206, 0.061] |
| AI-Bmean/H - AI-A/H | 0.038 [-0.075, 0.153] (p = 0.528) | 0.038 [-0.352, 0.424] | 0.186 | -0.012 [-0.100, 0.077] | -0.018 [-0.102, 0.075] |
| AI-B/N - AI-A/N | 0.043 [-0.097, 0.177] (p = 0.55) | 0.043 [-0.470, 0.536] | 0.249 | 0.025 [-0.121, 0.173] | 0.000 [0.000, 0.000] |
| AI-B/Q - AI-A/Q | 0.135 [-0.160, 0.431] (p = 0.354) | 0.135 [-0.426, 0.704] | 0.249 | 0.041 [-0.087, 0.176] | 0.150 [0.070, 0.238] |
| AI-B/H - AI-Bss/H | 0.296 [0.166, 0.442] (p < 1e-4) | 0.296 [-0.280, 0.885] | 0.287 | 0.141 [0.053, 0.228] | 0.122 [-0.021, 0.260] |
| AI-A/T - AI-A/H | -0.062 [-0.202, 0.058] (p = 0.33) | -0.062 [-0.392, 0.266] | 0.155 | -0.050 [-0.127, 0.019] | -0.111 [-0.184, -0.036] |
| AI-Bss/T - AI-Bss/H | 0.073 [-0.020, 0.177] (p = 0.132) | same session | 0.000 | 0.061 [-0.026, 0.149] | -0.074 [-0.204, 0.047] |
| AI-A/P - AI-A/Q | -0.014 [-0.284, 0.260] (p = 0.919) | -0.014 [-0.452, 0.424] | 0.176 | -0.017 [-0.114, 0.082] | 0.016 [-0.055, 0.090] |
| AI-B/P - AI-B/Q | 0.039 [-0.186, 0.246] (p = 0.743) | 0.039 [-0.575, 0.643] | 0.287 | -0.042 [-0.173, 0.097] | -0.174 [-0.279, -0.062] |
| AI-A/H - AI-A/P | 0.422 [0.242, 0.635] (p < 1e-4) | 0.422 [0.068, 0.795] | 0.155 | 0.102 [-0.018, 0.214] | 0.259 [0.193, 0.326] |
| AI-B/H - AI-B/P | 0.426 [0.268, 0.618] (p < 1e-4) | 0.426 [-0.163, 1.021] | 0.287 | 0.146 [0.021, 0.280] | 0.346 [0.266, 0.441] |
| AI-Bss/H - AI-B/P | 0.131 [-0.042, 0.297] (p = 0.134) | 0.131 [-0.476, 0.724] | 0.287 | 0.005 [-0.122, 0.130] | 0.225 [0.089, 0.374] |
| AI-Bmean/H - AI-B/P | 0.271 [0.124, 0.436] (p = 0.0006) | 0.271 [-0.242, 0.789] | 0.249 | 0.074 [-0.044, 0.195] | 0.281 [0.191, 0.389] |
| AI-A/P - AI-A/N | 0.335 [0.138, 0.533] (p = 0.0012) | 0.335 [-0.065, 0.728] | 0.176 | -0.039 [-0.158, 0.088] | 0.507 [0.452, 0.572] |
| AI-B/P - AI-B/N | 0.481 [0.324, 0.660] (p < 1e-4) | 0.481 [-0.105, 1.080] | 0.287 | -0.047 [-0.179, 0.077] | 0.466 [0.365, 0.584] |
| AI-B/P - AI-A/P | 0.189 [-0.013, 0.412] (p = 0.0674) | 0.189 [-0.302, 0.687] | 0.227 | 0.017 [-0.117, 0.141] | -0.041 [-0.129, 0.054] |

Share of the exact-question gap removed by matching answer accuracy, share = (Γ_X/H − Γ_X/Q)/(Γ_X/H − Γ_humans), humans two-way:

| arm (exact-q baseline) | noise cost | exact gap | share | noise cost with session var | share with session var |
|---|---|---|---|---|---|
| A | 0.408 [0.180, 0.658] | 0.738 [0.566, 0.923] | 0.55 [0.26, 0.87] | 0.408 [-0.027, 0.852] | 0.55 [-0.05, 1.05] |
| B(b1) | 0.466 [0.278, 0.675] | 0.931 [0.761, 1.119] | 0.50 [0.29, 0.74] | 0.466 [-0.142, 1.057] | 0.50 [-0.22, 1.01] |
| B(tB1) | 0.170 [-0.065, 0.389] | 0.636 [0.481, 0.802] | 0.27 [-0.11, 0.61] | 0.170 [-0.435, 0.780] | 0.27 [-1.47, 1.01] |
| B(mean b1,tB1) | 0.310 [0.107, 0.514] | 0.776 [0.628, 0.936] | 0.40 [0.13, 0.68] | 0.310 [-0.203, 0.832] | 0.40 [-0.34, 0.99] |
| A, P | 0.422 [0.242, 0.635] | 0.738 [0.566, 0.923] | 0.57 [0.33, 0.86] | 0.422 [0.057, 0.785] | 0.57 [0.10, 0.98] |
| B(b1), P | 0.426 [0.268, 0.618] | 0.931 [0.761, 1.119] | 0.46 [0.30, 0.64] | 0.426 [-0.169, 1.014] | 0.46 [-0.30, 0.94] |
| B(tB1), P | 0.131 [-0.042, 0.297] | 0.636 [0.481, 0.802] | 0.21 [-0.07, 0.45] | 0.131 [-0.455, 0.715] | 0.21 [-1.53, 0.90] |
| B(mean b1,tB1), P | 0.271 [0.124, 0.436] | 0.776 [0.628, 0.936] | 0.35 [0.16, 0.56] | 0.271 [-0.247, 0.793] | 0.35 [-0.43, 0.91] |

Reading: 'Q closes about half the gap' holds for A (0.55) and for B with b1 (0.50) but not with tB1 (0.27); with both B
sessions as the baseline it is 0.40 [0.14, 0.68]; once session variance is included every share CI spans ≈ 0 to 1.
Recommended wording: 'matching answer accuracy removed 0.27–0.55 of the gap depending on arm and session (CIs wide)'.

## (g) Contamination test

**tB1 play order.** The T copy preceded the H copy for **9 of 18** source boards (ids t01,h01,… were
interleaved but H and T were permuted independently) — the design was effectively counterbalanced, not 'T always first'.
Second-played minus first-played copy: -0.44 shots per board (exact sign-flip p = 0.62);
board fixed-effects regression of shots on set and session position: H effect +1.03 shots, position slope
-0.025 shots/game. 6/18 boards have identical shot counts on T and H (deterministic
solver; tB1 ran a program unattended, so model memory could not reach its moves: this is a symmetry-invariance check of the
agent-written program, not a contamination test of the model).

**Reasoning-only players on T.** tA1–tA4 (condition A, curl only; 18 games, all 18 T boards,
5/5/4/4 games) vs a1–a3 on the same 18 source boards in H (different sessions). Paired by source board:

| quantity | A/T (tA1–4) | A/H (a1–3) | H − T, paired board CI |
|---|---|---|---|
| Gamma | 1.436 | 1.499 | 0.062 [-0.058, 0.202] (p = 0.33) |
| luck_full | -0.020 | 0.029 | 0.050 [-0.019, 0.127] (p = 0.174) |
| Gamma_q | 0.655 | 0.766 | 0.111 [0.036, 0.184] (p = 0.0064) |
| Gamma_shots | 0.802 | 0.703 | -0.099 [-0.207, 0.016] (p = 0.0858) |
| s | 0.694 | 0.730 | 0.036 [-0.030, 0.111] (p = 0.334) |
| conv_loss_full | -0.007 | -0.005 | 0.003 [-0.001, 0.008] (p = 0.234) |

* Γ H − T with session variance (σ = 0.20, 3 vs 4 sessions): 0.062 [-0.262, 0.396] (p = 0.708).
* Residual against the exact posterior (zero-mean without outside information): T -0.020 [-0.077, 0.040], H 0.029 [-0.036, 0.097];
  board knowledge would show as a positive H residual and a positive H − T difference; neither is detectable
  (upper 95 % limit of H − T: 0.127 bits/shot).
* Shots per board, H − T: -0.89 (exact sign-flip p = 0.39); totals H 311 vs T 327.
* Within-session order (tA players): slope of per-game Γ on position +0.024 bits/game.
* Limits: different sessions (session SD ≈ 0.2 bits/shot for B), 18 boards; the residual test is shifted on fixed boards
  (reference agents show +0.02 to +0.06 on H).

## (h) Set P: persistent question noise

Fresh blind instances: pA1–pA4 (condition A, 5/5/4/4 games) and pB1 (condition B, 18 games), p01–p18 = the 18 human
boards; every distinct question on a game has one fixed answer, wrong w.p. 0.075 (identical on repeats and across players).

**Realised error rate** (truth is logged; `bs_set_p_noise.py` → `out/bs_set_p_noise.json`):

| player | questions | wrong answers | rate | exact 95 % CI | binomial p vs 0.075 | repeats |
|---|---|---|---|---|---|---|
| pA1 | 75 | 7 | 0.093 | [0.038, 0.183] | 0.51 | 0 |
| pA2 | 75 | 3 | 0.040 | [0.008, 0.112] | 0.38 | 0 |
| pA3 | 60 | 7 | 0.117 | [0.048, 0.226] | 0.22 | 0 |
| pA4 | 59 | 8 | 0.136 | [0.060, 0.250] | 0.08 | 0 |
| pB1 | 226 | 20 | 0.088 | [0.055, 0.133] | 0.45 | 0 |
| all A | 269 | 25 | 0.093 | [0.061, 0.134] | 0.25 | |
| all | 495 | 45 | 0.091 | [0.067, 0.120] | 0.17 | |

No player repeated a question in P; 3 (game, question) pairs were asked by two players and got the same answer.
The salt flips 7.601% of 200,000 random tile questions. In set Q the players repeated qA1 2 of 132, qA2 2 of 135, qB1 1 of 266 questions, so independent re-draws on repeats
cannot have mattered there either.

| condition | quantity | P | Q | P − Q, paired board CI |
|---|---|---|---|---|
| AI-A | Gamma | 1.077 | 1.091 | -0.014 [-0.284, 0.260] (p = 0.919) |
| AI-A | Gamma_q | 0.507 | 0.491 | 0.016 [-0.055, 0.090] (p = 0.665) |
| AI-A | Gamma_shots | 0.643 | 0.656 | -0.013 [-0.177, 0.158] (p = 0.859) |
| AI-A | luck_full | -0.073 | -0.056 | -0.017 [-0.114, 0.082] (p = 0.733) |
| AI-A | conv_loss_full | -0.029 | -0.040 | 0.011 [-0.016, 0.038] (p = 0.463) |
| AI-A | acq_ratio_full | 0.810 | 0.789 | 0.021 [-0.010, 0.050] (p = 0.184) |
| AI-A | s | 0.540 | 0.537 | 0.004 [-0.113, 0.113] (p = 0.966) |
| AI-B | Gamma | 1.266 | 1.227 | 0.039 [-0.186, 0.246] (p = 0.743) |
| AI-B | Gamma_q | 0.466 | 0.641 | -0.174 [-0.279, -0.062] (p = 0.002) |
| AI-B | Gamma_shots | 0.856 | 0.600 | 0.256 [0.050, 0.451] (p = 0.013) |
| AI-B | luck_full | -0.056 | -0.014 | -0.042 [-0.173, 0.097] (p = 0.524) |
| AI-B | conv_loss_full | -0.002 | -0.002 | 0.000 [-0.001, 0.002] (p = 0.976) |
| AI-B | acq_ratio_full | 0.816 | 0.823 | -0.007 [-0.057, 0.042] (p = 0.797) |
| AI-B | s | 0.610 | 0.601 | 0.010 [-0.095, 0.105] (p = 0.875) |

* AI-A: Γ P − Q with session variance -0.014 [-0.448, 0.422]; per-board shots P − Q -0.17 (sign-flip p = 0.97); P: 18/18 won, 23.3 shots, 10.7 misses, 14.9 questions per game (Q: 23.5 / 10.9 / 14.8).
  Agent on P − humans with questions (two-way): 0.316 [0.089, 0.544], with session variance 0.316 [0.024, 0.624]; ratio 1.42 [1.10, 1.83]; minus the human shots-only proxy 0.579 [0.379, 0.795].
* AI-B: Γ P − Q with session variance 0.039 [-0.562, 0.636]; per-board shots P − Q -0.33 (sign-flip p = 0.88); P: 18/18 won, 20.7 shots, 8.1 misses, 12.6 questions per game (Q: 21.0 / 8.4 / 14.8).
  Agent on P − humans with questions (two-way): 0.505 [0.316, 0.698], with session variance 0.505 [0.071, 0.939]; ratio 1.66 [1.37, 2.08]; minus the human shots-only proxy 0.768 [0.589, 0.961].

Reading: making errors persistent (the human-partner-like channel) did not detectably lower the agent's control; P ≈ Q in
both conditions. The scratchpad player asked fewer questions on P (12.6 vs 14.8 per game; Γ_q −0.17) and shot better (Γ_shots +0.26).

## Other

* Per-captain Γ (42 captains, 3 games each): min 0.03, 10 % 0.35, quartiles 0.62 / 0.80 / 1.01, 90 % 1.15, max 1.33;
  28 captains ≥ 0.70 (the lowest agent per-player value) and 13 ≥ 1.0; none reaches the agent's exact-question range (1.40–1.69).
* Human per-move time limit: 60 s per stage (move, question or answer); released data `duration` = 60 for 10,444 of 10,475 stage
  rows (treatment file says maxTime 150; Grand et al. do not state it). Timed-out moves (18 in 8 games) use the 40-move budget
  but are not shots.

