# Round 4 — Referee R1 (statistics, validity of agent evaluation, cognitive science of search)

**Paper:** "Bits of Control: Humans and Language-Model Agents on Identical Battleship Games" (P3, TMLR submission build,
30 pp.). Revision under review: commit `5e3a24a`. Wordle has been removed. New Section 5, "Many Models on the Human
Channel", adds five model configurations run in a clean Hermes CLI harness on sets P and T.

**Recommendation: major revision. The required changes are confined to Section 5 and to the claims about it in the
abstract, introduction, Discussion and VENUE key claim 5.** Section 4 (humans vs `claude-opus-5-5`) is in good shape,
and the round-2/3 corrections survived the rewrite (§4 below). The new section is carefully executed: harness, audit and
provenance are exemplary, and every number I checked reproduces. But several of its headline readings are not supported
by its own data:

- the noisy-answer channel adds a per-model "answer luck" term that does not cancel;
- the "models cannot be told apart" claim holds in one cell and fails in another;
- the effort claim is confounded with the harness;
- "the shortfall lies in acquisition" is contradicted, on P, by the only benchmark the paper computes.

All of these can be fixed with cheap re-analyses, plus one or two small additional runs.

---

## 1. What I re-ran

- **Clone and re-run.** I made a fresh `git clone` under `~/.hermes/cache/scratch/` (deleted afterwards) and ran
  `analyze_mm.py` and then `paper_mm.py` with the repository venv. `mm_summary.json`, `paper_mm.json`, `mm_tables.md`,
  `tab_mm*.tex` and `sessions_table.md` came out **identical** to the committed files. Only the binary
  `figs/mm_scaling.pdf` differed, as expected from embedded timestamps.
- **Independent recomputation.** Working from `multimodel/out/ai_games.csv` alone (pooled
  Γ = log2(Σhits/Σ s0·shots), residual = log2(Σhits/Σ s_pred_full·shots), Γ*_conv = log2(Σ s_conv_full·shots / Σ s0·shots)),
  I reproduced Γ, residual and Γ*_conv for all 21 groups in `mm_summary.json` to 4 decimals.
- **Spot checks against NUMBERS.md: 42 numbers, all match the JSON sources.**
  - humans 0.76 [0.62, 0.89]; σ plug-in 0.203.
  - Haiku 4.5 A/P:
    - Γ 0.41, 12/18 games won, 0.1 questions per game;
    - −0.35 [−0.58, −0.12] against the humans, and [−0.65, −0.05] with session variance;
    - greedy-hit deficit −0.53, ε_conv 0.47, Γ*_conv 0.87.
  - Haiku 4.5 on T: 0.8 questions per game. Haiku 4.5 B/P: 1/18 won, 0.08.
  - Haiku 5.5 A/P: 0.97, 11.3 questions per game at 0.40 bits, +0.21 [0.01, 0.44], [−0.08, 0.51] with session variance.
  - Session-variance lower limits 0.128 / 0.039 / 0.036 / 0.025 (quoted as 0.03–0.13). B/P with session variance:
    Opus 5.6 [0.14, 1.03], earlier Opus 5.5 [0.06, 0.94].
  - Ranges:
    - Γ: A/P 0.97–1.18, B/P 1.01–1.34; top A/P 1.08–1.18, top B/P 1.19–1.34;
    - ε_conv: A/P 0.85–0.93, B/P 0.90–0.98, A/T 0.92–1.00;
    - greedy-hit deficits 0.00–0.18 (P) and 0.01–0.11 (T);
    - A/T: Γ 1.16–1.55, Γ*_conv 1.26–1.60;
    - ε_ref: A/P 0.76–0.93, B/P 0.79–1.06;
    - leads over the humans: A/P 0.21–0.42, B/P 0.25–0.58.
  - Harness check +0.31 [0.06, 0.54], and [−0.19, 0.82] with session variance.
  - B−A: Opus 5.6 +0.23 [0.09, 0.39], [−0.24, 0.71] with session variance; Haiku 4.5 −0.34 [−0.52, −0.15].
  - Contamination: max |Δresidual| 0.113; earlier-session P−T −0.36 [−0.54, −0.19]; H−T 0.06 [−0.06, 0.20]; residual
    H−T 0.05 [−0.02, 0.13].
  - Step +0.56.
- **New analyses** (script and output were in scratch and are reproducible from the committed CSVs and
  `battleship/data/ai_games.jsonl`):
  - paired between-model board bootstraps with Holm;
  - realised answer-error rates per model on P;
  - per-game residual against wrong answers;
  - a direct estimate of reasoning-only (A) session variance;
  - an acquisition/conversion split against the reference.
  The results appear in §2.

---

## 2. Major issues

### M1. On set P, per-model answer luck does not cancel. It biases model rankings and the contamination test.

The persistent-error channel uses one fixed, public salt. Whether a given (board, question) is answered wrongly is
therefore fixed in advance. Models ask different questions, so each model receives its own realisation of errors.
The posterior models errors at the nominal 7.5%. From the referee log (field `truth`), the realised error rates in the
P sessions are:

| config (P) | A: wrong / asked | rate [95% CI] | p vs 0.075 | residual A/P |
|---|---|---|---|---|
| Haiku 5.5 | 18/203 | 8.9% [5.3, 13.7] | 0.42 | +0.025 |
| Sonnet 5.6 | 18/207 | 8.7% [5.2, 13.4] | 0.51 | +0.038 |
| Opus 5.6 | 30/267 | **11.2%** [7.7, 15.7] | **0.027** | **−0.127** |
| Opus 5.5 low | 29/232 | **12.5%** [8.5, 17.5] | **0.008** | −0.038 |
| Opus 5.5 earlier (pA) | 25/269 | 9.3% [6.1, 13.4] | 0.25 | −0.073 |
| Haiku 4.5 | 0/2 | – | – | +0.075 |

The scratchpad (B) rates are 5.6–8.1%. Overall the rate is 8.9% (210/2,364).

Per game, each wrong answer lowers the residual by about **0.11 bits per shot and Γ by about 0.16**. These slopes are
estimated after centring by board (Spearman −0.46 and −0.47, n = 183, p < 1e−4). The mean residual by number of wrong
answers in a game is:

| wrong answers | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| mean residual | +0.10 | +0.04 | −0.12 | −0.29 | −0.32 |

The residual has mean zero over noise realisations. It does not have mean zero conditional on the one fixed
realisation that each model happened to draw. Consequences:

1. **Rankings on P.** Opus 5.6 drew about 0.67 more wrong answers per game than Sonnet 5.6. At about 0.16 bits per shot
   per wrong answer, that is about 0.10 bits per shot, which is enough to explain why Sonnet leads Opus 5.6 on P
   (+0.07) while Opus 5.6 leads Sonnet on T (+0.25, below). The P cells, which the paper treats as the headline
   channel, rank answer luck as much as models.
2. **Contamination test (§5.3).** P−T residual differences contain an answer-luck term with no counterpart on T, which
   has exact answers. The term is negative for exactly the question-heavy models with high error draws (Opus 5.6
   −0.11, Opus 5.5 −0.05). The bias is in the direction that masks an excess of hits on the published boards, and its
   size (about 0.1) equals the intervals' half-width. "No model showed a detectable excess" is therefore weaker than
   stated for these models.
3. **Negative control.** Haiku 4.5 asked 2 questions on P, so it is not exposed to this term at all. It cannot calibrate
   a test whose bias depends on question use.
4. **ε_conv on P** includes the residual. For example, Opus 5.6's conversion gap Γ*_conv − Γ = 0.19 consists of a deficit
   of 0.07 and 0.13 of negative residual, which is largely answer luck. See M5.

*Requested:*
- Report the realised error rates per model and session.
- Adjust the P contrasts and the P−T residual for answer luck. Options:
  - regress on (observed − expected) wrong answers per game;
  - compute, for each game, the expected residual under the noise process given the questions actually asked, and
    subtract it;
  - simplest of all, condition the "luck-free" posterior on the realised error rate as a sensitivity analysis.
- Better, for future runs, draw the persistence salt per session.
- Restate the contamination conclusion with this caveat and with equivalence bounds (see M7).

### M2. "Above Haiku 5.5 the models cannot be told apart" is cell-specific, and the T cell contradicts it.

The paper computes no pairwise model contrasts. I ran paired board bootstraps (B = 10,000) for all 15 pairs per cell,
with Holm adjustment within each cell:

- **A/T (exact answers):**
  - Opus 5.6 − Sonnet 5.6 **+0.25 [0.11, 0.41]**, Holm p = 0.002;
  - Opus 5.6 − Opus 5.5 low **+0.14 [0.05, 0.23]**, Holm p = 0.024;
  - Opus 5.6 − earlier Opus 5.5 +0.11 [0.01, 0.22], Holm p = 0.13;
  - Haiku 5.5 is below every Opus configuration (−0.25 to −0.39, Holm p ≤ 0.005).
- **A/P:**
  - Haiku 5.5 − Sonnet 5.6 −0.21 [−0.39, −0.05] (raw p = 0.012, Holm p = 0.12);
  - all other pairs among the thinking models have intervals that include zero.
- **B/P:** Opus 5.6 − Haiku 5.5 +0.33 (Holm p = 0.002).
- **Haiku 4.5** is below every other configuration in every cell (Holm p = 0.002). The "+0.56" step has
  CI [0.33, 0.78]; please print it.

Whether the T separations survive session variance depends entirely on σ_session (M3). With the 0.20 plug-in the
standard deviation of a difference between two 4-session arms is 0.20·√(2/4) = 0.14, so Opus 5.6 vs Sonnet on T gives
z ≈ 1.5. With the data-based A estimate (≤ 0.11), z ≈ 2.4. The abstract, intro, Discussion and VENUE claim 5 should
say that the claim holds "on P, where answer noise and answer luck (M1) dominate". On exact answers, Opus 5.6 is ahead
of Sonnet 5.6 and of Opus 5.5 at board level.

Two smaller corrections:
- The text's "0.10 gap ≈ 0.20/√4" uses the SD of one arm rather than of a difference, which is 0.14.
- The text omits the T contrasts while highlighting the single-session Opus 5.6 B−A contrast.

### M3. Session variance: the A data can estimate it directly, and they disagree with the 0.20 plug-in.

Each model has 4 A sessions per set on the same board partition. Session effects are therefore identifiable as model ×
session-subset interaction, over and above the model × board interaction within subsets. I fitted additive board and
group effects to per-game Γ and ran an F-test of the residuals grouped by session:

| cell | F | df | 95% upper limit of per-game σ_session |
|---|---|---|---|
| P, thinking models | 0.49 | (15, 53) | ≈ 0.05 |
| T, thinking models | 0.91 | (15, 53) | ≈ 0.11 |
| P, all models | 0.62 | (18, 67) | 0.09 |
| T, all models | 1.61 | (18, 67) | 0.18 |

The one-df plug-in of 0.20, which comes from two scratchpad *programs* of Opus 5.5, lies at or above these upper limits
for reasoning-only play. This matters in three places:

- the T rankings (M2);
- every "+ session var." column for A cells;
- the Section-4 tipping-point statements (0.22–0.24). Those survive comfortably under a data-based σ_A, which helps the
  authors.

*Requested:*
- Fit a proper mixed model (REML: board and model fixed, session random; or a cluster bootstrap over sessions within
  model) and use the A estimate for A cells.
- Keep the B plug-in only for B.
- The caveat "applied to A by assumption" can then be dropped.

### M4. The effort claim is confounded with the harness, and the harness check itself shows a board-level difference.

"Low reasoning effort matched medium effort" (abstract, intro, Discussion, VENUE 5) rests on a comparison of low effort
in the new harness with medium effort in the old subagent harness. The paper's own harness check, medium effort in the
new harness on boards p01–p05, scored **+0.31 [0.06, 0.54]** above the old harness on the board bootstrap. The
session-variance interval includes zero, but this is still not evidence of equivalence. Within the new harness on the
same five boards, medium − low = +0.14 [−0.17, 0.31].

The data therefore allow two readings:
- no effect of effort or harness;
- a harness gain of about 0.3 offset by an effort loss of similar size.

They cannot distinguish them. The harness differences are prompt placement (context in the user message rather than the
system prompt), the system prompt (empty profile rather than a skills index), and a CLI single-shot call rather than
`delegate_task`. In addition, no equivalence test is reported: the CI [−0.22, 0.26] is wider than the paper's own
±0.2 margin, so "matched" is not licensed even on its own terms.

The old-harness Opus 5.5 also enters the "top" ranges (1.08–1.18, 1.19–1.34) and the figure as though it were one of
the clean-harness configurations.

*Requested:*
- Run `claude-opus-5-5` at medium effort on all 18 P boards (4 A sessions plus 1 B) and on T (4 A sessions) in the new
  harness. At the session times in the multi-model sessions table (tab_mm_sessions) this is about one hour of wall time.
- Until then, rewrite the claim as "low effort in the new harness and medium effort in the earlier harness did not
  differ detectably; effort and harness are confounded; the only within-harness comparison (5 boards) is +0.14 for
  medium (CI −0.17 to 0.31)".
- Report a TOST at ±0.2.

### M5. "The remaining shortfall lies mostly in acquisition" is not supported on P.

The decomposition in eq. (2) needs Γ*_K, which is not computed. The claim is therefore untestable as stated. Against the
only benchmark the paper does compute, the myopic noisy max-information reference (1.27 on P), the data point the
other way:

| A/P | Γ | Γ*_conv | acquisition shortfall vs ref (1.27 − Γ*_conv) | conversion gap (Γ*_conv − Γ) |
|---|---|---|---|---|
| Haiku 5.5 | 0.97 | 1.12 | +0.15 | +0.16 |
| Sonnet 5.6 | 1.18 | 1.27 | +0.01 | +0.08 |
| Opus 5.6 | 1.11 | 1.30 | −0.03 | +0.19 |
| Opus 5.5 low | 1.09 | 1.24 | +0.03 | +0.16 |
| Opus 5.5 earlier | 1.08 | 1.18 | +0.09 | +0.10 |

The Sonnet and Opus models gathered as much as the greedy reference. What separates them from it is conversion, partly
contaminated by answer luck (M1). Between models on P:

- the SD of Γ*_conv is 0.071 and the SD of the conversion gap 0.045, so differences are mixed;
- Haiku 5.5 vs Sonnet 5.6 is an acquisition difference: ΔΓ*_conv −0.14 [−0.24, −0.05];
- Sonnet 5.6 vs Opus 5.6 is a conversion difference, ΔΓ*_conv −0.04 against Δgap −0.11 [−0.26, +0.02], with acquisition
  slightly favouring Opus.

On **T** the claim does hold: SD of Γ*_conv 0.126 against 0.036 for the gap, and the intro's T-specific sentence is
correct.

Two further points:
- ε_conv mixes conversion with residual luck. Please use the greedy-hit deficit (luck-free) as the conversion measure.
- The abstract says "85–93%", while the intro, Discussion and VENUE say "85–98%".

*Requested:*
- Restrict the "acquisition, not conversion" reading to T, or state it relative to the reference with the table above.
- Reword the Discussion ("conversion was nearly complete and the differences lay in what the models chose to find
  out") accordingly.

### M6. The Haiku 4.5 configuration confounds three factors, and the negative control is weaker than presented.

- **Three confounds.** Haiku 4.5 ran without extended thinking only because the harness adapter sends no thinking
  parameter to Haiku ≤ 4.5. The model itself supports extended thinking. The largest effect in the section,
  +0.56 [0.33, 0.78] from Haiku 4.5 to Haiku 5.5, therefore mixes size, generation and thinking, and cannot be
  attributed to any of them. Two cheap fixes:
  - run Haiku 4.5 with thinking enabled (direct API call or adapter override) on the same 4+1+4 design;
  - or drop the interpretive "one step, then a plateau" framing.
- **The negative control.**
  - The "knowledge cutoff 2025-02-28" is the models.dev `knowledge` field. To my knowledge, Anthropic publishes a later
    *training-data* cutoff for Haiku 4.5 (mid-2025), separate from its reliable-knowledge date. Please verify.
  - Please also establish when the BattleshipQA boards and code first became public, since GitHub may predate the
    October 2025 arXiv posting. The local clone is shallow (single commit `b98a4ba`, April 2026), so it cannot answer
    this.
  - Even with clean dates, the control is uninformative: CI [−0.10, 0.29], second-largest point estimate (+0.09), and
    no exposure to the noise term (M1).
  - Present it as a weak sanity check, not as a calibration.

### M7. Multiplicity and selective emphasis.

Section 5 reports about 70 intervals:

- 11 contrasts against the humans;
- 6 B−A contrasts;
- 6 contamination contrasts;
- 4 anchor contrasts;
- implicit ranking claims, plus the 45 pairwise contrasts I computed.

The framework section says that all contrasts, including those between models, are exploratory and unadjusted. That
is acceptable for Section 4, but Section 5 draws *both* positive conclusions (Opus 5.6 B−A, "the new harness did not
play worse") and null conclusions (non-separability, effort equivalence, no contamination) from this family.

*Requested:*
- Add a pairwise-contrast table (Holm within cell, as above) to the appendix.
- Mark which single contrasts would not survive adjustment. Opus 5.6 B−A has bootstrap p = 0.019 from one session per
  arm; the harness check has p = 0.031.
- For the null claims (contamination, effort), report TOST or the largest excluded effect. For contamination, the
  per-model 90% CIs span roughly ±0.12, and the pooled thinking-model estimate is −0.02 ± 0.05 (optimistic, because the
  boards are shared).

### M8. The parallel-shot sensitivity analysis was not extended to the new section.

Section 4 checked that excluding shots sent before the previous outcome was known changes nothing (`bs_extra.py`). In
Section 5, Sonnet 5.6, Opus 5.6 and Opus 5.5 low sent 2–3 shots per turn in up to 16, 13 and 21 turns per session; the
Haiku models never did. Scoring a blind second shot with a posterior that includes the first shot's outcome inflates
the greedy-hit deficit, and it does so differentially by model, which is the quantity at stake in M5.

*Requested:* re-run the exclusion analysis per model and report the change in Γ, deficit and ε_conv.

---

## 3. Minor issues

1. **Fixed game order and session partition.** P and T differ in board order and in session partition. For example,
   B13 is game 1 of session 1 on P and game 13 of session 3 on T. Pairing by board in P−T therefore does not cancel
   position or session effects. An exploratory within-board check found a per-game residual trend of +0.026 per
   position (permutation p = 0.03; one of many tests). Please state this, or analyse with position as a covariate.
2. **RESULTS.md rounding differs from the paper tables.** The paper is correct to the JSON in every case:

   | quantity | JSON value | RESULTS.md |
   |---|---|---|
   | Haiku 4.5 A/P residual | 0.0748 | +0.08 |
   | Haiku 4.5 A/P CI upper limit | 0.585 | 0.59 |
   | Haiku 4.5 B/P vs humans | −0.685 | −0.69 |
   | Opus 5.6 A/P Γ_shots | 0.685 | 0.69 |
   | earlier B/P session-variance upper limit | 0.945 | 0.95 |

3. **"EIG 0.55–0.60" for the others** includes Opus 5.5 low at 0.545. Use "0.54–0.60" or three decimals.
4. **"Sonnet 5.6, Opus 5.6 and Opus 5.5 … up to 16, 13 and 21 turns".** Say "Opus 5.5 (low effort)".
5. **The main multi-model table (tab_mm)** gives A/T rows without a human contrast, which is right. Add the realised P error rate per row
   (M1) and the greedy-hit deficit, the luck-free conversion measure (M5).
6. **ε_ref > 1 for Opus 5.6 B/P (1.06) and Opus on T (up to 1.08).** Restate in the caption that the reference is myopic
   and that ε_ref > 1 says nothing about Γ*_K.
7. **Haiku 4.5's B session** replayed boards under invented IDs. Analysing only the first plays is correct. Note,
   however, that its program had seen the boards' outcomes before the replays, which is harmless here only because the
   analysed games come first.
8. **One scratchpad session per model** means every B cell is a single program. Say "program" rather than "model" in the
   B claims (e.g. "Opus 5.6's program reached 1.34").

---

## 4. Did the round-2/3 corrections survive the rewrite?

Yes for every Section-4 item I checked:

| item | status |
|---|---|
| Question-channel contamination (+0.11, CI 0.04–0.18, p = 0.006; App. C.5 z-tests) | present |
| Residual session SD 0.09 (one df); b1 ε_conv 1.055 vs refs 1.015–1.048; "board luck" reading | present |
| TOST ±0.2 labelled post hoc, with ±0.3 / ±0.4 under session variance (abstract, intro, Discussion) | present |
| Tipping points 0.22 / 0.24 and "≈30× upper limit" for the one-df σ | present |
| "About 0.5" (0.48 / 0.52) with the luck term ℓ | present |
| g-leakage wording (no "min-entropy" for L∞) | present |
| Off-argmax analysis (0.30 / 0.66 / 0.68 / 8.7%) | present |
| Phase-weighted CI 1.43–1.62 | present |
| Fig. 1 captain vs two-way CI | present |
| 659/665 described as a consistency check | present |
| Captain heterogeneity, per-game mean 0.81, consistent (not unbiased) estimator, conservative s0 | present |

Regressions and gaps introduced by the rewrite:

1. Holm adjustment disappeared together with Wordle, and no adjustment was introduced for the new model contrasts (M7).
2. The round-2 analyses of realised answer-error rate on P and of parallel-shot exclusion were not carried over to the
   new sessions (M1, M8).
3. The σ plug-in, previously confined to one model, is now applied to four further models and both arms (M3).

The build is clean apart from benign DejaVu font-shape warnings.

---

## 5. Summary of requested changes (in priority order)

1. Adjust all P-cell model contrasts and the P−T residual test for per-model answer luck. Report realised error rates
   (M1).
2. Estimate σ_session for A from the 20 thinking-model A sessions with a mixed model or session bootstrap, and use it
   (M3).
3. Add a pairwise model-contrast table with Holm adjustment. Revise "cannot be told apart" to cover P only, and report
   the T separations (M2, M7).
4. Run Opus 5.5 at medium effort for the full design in the new harness. Until then, describe effort and harness as
   confounded and add a TOST (M4).
5. Restrict or rewrite the "acquisition, not conversion" claim. Use the greedy-hit deficit. Fix 85–93 vs 85–98
   (M5).
6. Run Haiku 4.5 with thinking, or drop the interpretation of the scaling step. Verify the cutoff and board-publication
   dates, and downgrade the negative control (M6).
7. Extend the parallel-shot exclusion to Section 5 (M8).
