# P3 — Response to the round-4 reports (R1 statistics, R2 action editor)

Revision of "Bits of Control: Humans and Language-Model Agents on Identical Battleship **Boards**" (title changed, R2 minor 3).
Builds: `main_submission.pdf` (TMLR, anonymous) 33 pp.; `main.pdf` (named) 44 pp. Both compile without undefined
references or BibTeX warnings. All new numbers are traced in `NUMBERS.md`.

## New runs (R1-M4, R2-M2 option a)

`claude-opus-5-5` at **medium** effort (`--reasoning medium`; recorded `{"enabled": true, "effort": "medium"}` in all 8
session records) was run in the **same clean harness, profile, prompts and driver** (`exp/p3/multimodel/run.py`, new
config 7, new player ids m7pA1–4, m7tA1–4): four reasoning-only sessions on all 18 P boards (5/5/4/4 games) and four on
all 18 T boards. ≤ 6 concurrent sessions; all 8 completed at the first attempt (15:14–15:49 PST, exit code 0). Transcripts
were exported and audited like the others (`export_audit.py`): no findings except parallel-shot turns; home directory →
`<HOME>`, and the account name (it appeared in `ls -l` owner columns of one earlier transcript, m2pB1) → `<user>`;
the new `sessions/m7*` files were scrubbed too. We did not run a scratchpad session for this configuration (the
request was the A design on P and T); the B-cell effort contrast therefore remains the cross-harness one and is not
claimed.

Results: A/P Γ = 1.13 [0.98, 1.30] (18/18 won; 14.5 questions per game; realised answer-error rate 7.7 %);
A/T Γ = 1.56 [1.47, 1.68]. Totals: 54 analysed multi-model sessions (60 with pilots), 419 games; 85 subject sessions overall.

## R1 (statistics)

**M1 — answer luck on P.** Done (`mm_r4.py`, §5.2 "Answer luck on P", Table 6 column err.%).
* Realised error rates per configuration and session with exact binomial tests: Opus 5.6 30/267 = 11.2 % (p = 0.027),
  Opus 5.5 low 29/232 = 12.5 % (p = 0.008); Haiku 5.5, Sonnet 5.6, Opus 5.5 medium (new: 20/261 = 7.7 %) and the earlier
  sessions p ≥ 0.25. (Per-session counts in `out/r4_tables.md`.)
* Within-board regression (board and configuration×condition fixed effects; number of questions and game position as
  covariates; 234 P games): per wrong answer Γ −0.19 [−0.25, −0.14], residual −0.12 [−0.17, −0.08] (your −0.16/−0.11).
* Luck-adjusted values X − β·(wrong − 0.075·questions), β re-estimated in every bootstrap replicate, are reported for every
  P cell, used for the P model contrasts and for the contamination test. Consequence: the Sonnet 5.6 > Opus 5.6 ordering
  on P was answer luck (+0.07 raw, −0.01 adjusted); after adjustment the four configurations above Haiku 5.5 lie within
  1.14–1.22 and no pair differs. Limits paragraph now says that drawing the noise key per session would remove the
  problem in future runs.

**M2 / M7 — pairwise contrasts, Holm, the noise argument, null claims.** Done (§5.2 "Multiplicity", §5.3, new appendix
Table 12 `tab_mm_pairs.tex`; intervals and session-variance versions in `out/r4_tables.md`).
* One family of 57 contrasts (A/P luck-adjusted 21, A/T 21, B/P 15), Holm-adjusted; the unadjusted A/P panel is
  adjusted within its own family.
* Findings: A/P — only Haiku 5.5 − Sonnet 5.6 (−0.21 [−0.34, −0.08], Holm 0.04; not with session variance) survives
  among thinking models. A/T — Opus 5.6 and Opus 5.5 medium lead Sonnet 5.6 by 0.24 / 0.26 (Holm 0.006; with session
  variance Holm 0.09 / 0.03) and Haiku 5.5 by 0.39 / 0.40; Opus 5.5 medium − low +0.15 (Holm 0.03). "Cannot be told apart"
  is now restricted to P (abstract, intro, §5, Discussion, VENUE claim 5).
* Noise argument corrected to σ·√(2/4): 0.05 with the direct A estimate (0.14 with the plug-in).
* The Haiku step is printed with its CI: +0.55 [0.33, 0.78] (A/P), +0.88 [0.70, 1.09] (A/T).
* Null claims now carry TOST / largest excluded effect: effort (below), harness (below), contamination (below).
* Singles outside the family flagged: Opus 5.6 B − A (p = 0.02, one program per arm) "would not survive a multiplicity
  adjustment"; the five-board harness check is superseded by the full run.

**M3 — session variance.** Done (`session_var.py`; §5.2 "Session variance"; framework §3 "Statistics").
REML linear mixed model on per-game Γ, configuration and board fixed and crossed, session random (nested in
configuration), 41 reasoning-only sessions of the five thinking configurations in the clean harness (P and T jointly):
σ_session = 0.00, 95 % upper limit 0.068 (one-sided profile likelihood); residual 0.00 / 0.069; F = 0.61 on (25, 116).
Including the earlier-harness sessions: UL 0.085. (statsmodels MixedLM fails at this boundary with a singular
random-effects covariance, so REML is implemented directly via error contrasts.) The upper limit replaces the 0.20 plug-in
for **all A cells** (Table 6 "+ session var." column, `analyze_mm.py`); the plug-in stays for B only; "applied to A by
assumption" was removed. Section-4 statements re-run with the direct estimate (0.085 version, since those sessions ran
in the earlier harness): P-A lead with session variance [0.07, 0.56] (was [0.01, 0.62]); its tipping point 0.22 is ≈3× the
direct upper limit; the no-question A arm is now equivalent at about ±0.2 with session variance (90 % [−0.20, 0.17],
largest excluded 0.20; was ±0.3); B statements unchanged (plug-in).

**M4 — effort vs harness.** Resolved with the new runs (§5.3 "Reasoning effort and the harness").
* Within harness, medium − low: P +0.04 [−0.11, 0.18], 90 % [−0.08, 0.16] → equivalent within ±0.2 (also with session
  variance); luck-adjusted −0.08, 90 % [−0.19, 0.03]; T +0.15 [0.06, 0.23] (Holm 0.03; not with session variance).
* Harness, new − old at medium effort: P +0.05 [−0.14, 0.26]; luck-adjusted +0.01, 90 % [−0.11, 0.13] (equivalent within
  ±0.2); T +0.12 [0.03, 0.23] (Holm 0.17).
* The five-board +0.31 was replicated on the same boards by the full-design session (m6pA1 − m7pA1 +0.04 [−0.18, 0.15]):
  it is a property of boards p01–p05, not of the harness overall.
* "Low effort matched medium" was removed everywhere; the old-harness Opus 5.5 no longer enters the "top" ranges (all
  ranges now refer to clean-harness configurations; the earlier harness is reported separately).

**M5 — acquisition vs conversion.** Done (new Table 7 `tab_mm_acq.tex`, §5.3 "Acquisition and conversion").
Per configuration: Γ*_conv, acquisition shortfall Γ_ref − Γ*_conv against the reference with the **same channel**
(noisy max-information reference on P, exact on T; resampled jointly with the reference games), conversion gap
(= deficit − residual) and the luck-free greedy-hit deficit, each with CIs; between-model contrasts of each component in
`out/r4_tables.md`. Reading: on T the differences are acquisition (SD of Γ*_conv 0.12 vs 0.04 for the deficit;
Opus 5.6 − Sonnet 5.6 ΔΓ*_conv +0.23 [0.10, 0.38], Δdeficit ≈ 0); on P the stronger models gathered as much as the
noisy reference (shortfalls −0.03 to +0.09, all CIs include 0) and the components of between-model differences are not
resolved. "Differences are acquisition" now applies to T only; "conversion nearly complete" is limited to T (deficits
0.01–0.11). The 85–93 / 85–98 % inconsistency is gone: the abstract no longer quotes ε_conv; the text gives ε_conv
0.85–0.96 (A/P) and 0.92–1.01 (A/T) and points to the deficit as the clean measure.

**M6 — Haiku 4.5.** Relabelled "no extended thinking (harness limitation; the model supports it)" everywhere; the
negative-control framing was removed (abstract, intro, related work, §5, Table 8 caption, Discussion, VENUE). Verified
on the web (28 Dec 2026): `battleship-full-v1-boards.json` was added to the public repository `gabegrand/battleship`
(created 2023-11-01, public) in commit `bec4f5b` on **2024-11-21** (GitHub API); Anthropic's support article
"How up-to-date is Claude's training data?" states Haiku 4.5 "was trained on data up until **July 2025**" (reliable
knowledge cutoff Feb 2025). Table 8 now lists training-data cutoffs. Haiku 4.5 was **not** re-run with thinking (the harness
adapter sends no thinking parameter to it; a direct-API run would leave the harness); instead the "one step, then a
plateau" interpretation was dropped and the step is described as mixing size, generation and thinking.
Power analysis / positive control added (`power_sim.py`, §5.4 "Power of the test"): a Bayes-greedy reference with board
knowledge on a random fraction β of shots, scored exactly like the models, 18 boards × 20 games × β. Knowledge on 6 % of
shots → residual +0.14, detected 50 %; 11 % → +0.20, 82 %; 19 % → +0.33, 99 %. At the observed interval widths each
per-model test has 80 % power at shifts 0.12–0.16 (β ≈ 0.04–0.07); Haiku 4.5's at 0.28; the pooled test at β ≈ 0.03.

**M7 — contamination with luck and equivalence.** Table 8 now has raw and luck-adjusted P − T residuals and 90 % CIs, plus
the mean over the six thinking configurations resampled with shared boards: +0.01 [−0.04, 0.07], 90 % [−0.03, 0.06],
equivalent to zero within ±0.1. Per model, the 90 % intervals exclude effects beyond 0.08–0.20 (0.26 for Haiku 4.5).
Note: after adjustment Sonnet 5.6's difference is +0.10 [−0.00, 0.22] (unadjusted p = 0.05; Holm 0.37 over seven
configurations); this is stated in §5.4.

**M8 — parallel shots.** Extended to §5 (`mm_r4.py` parallel_shots): excluding later shots of multi-shot turns changes Γ
by ≤ 0.05, the deficit by ≤ 0.03 (largest: Opus 5.6 on P, 0.067 → 0.036) and ε_conv by ≤ 0.02; no conclusion changes.

**Minors.** (1) Fixed order: the residual shows no position trend on P (+0.001 per game [−0.008, 0.011]; position is a
covariate in the luck regression); stated in §5.4. (2) RESULTS.md rounding fixed (0.58, +0.07, −0.68, 0.68, 0.94) and
its session-variance column flagged as the round-3 version. (3) "EIG 0.54–0.60". (4) "Opus 5.5 low/medium" naming defined
once in §5.1. (5) Table 6 now has realised error rate, Γ*_conv and deficit. (6) Caption: reference myopic, ε_ref > 1 says
nothing about Γ*_K. (7) Haiku 4.5 replay note added ("its program had seen those games' outcomes only after playing
them"). (8) "program" for B cells throughout §5.

## R2 (action editor)

* **M1** negative control — removed; dates verified and stated (see R1-M6); positive control by simulation added.
* **M2** effort — option (a) run; claims rewritten (see R1-M4).
* **M3** acquisition — Table 7 with per-model components and CIs; claim restricted to T; Conclusion sentence rewritten.
* **M4** key claims — VENUE.md declaration redrafted (8 claims) and checked against abstract and §1; acquisition/conversion
  declared in its supported form (claim 6).
* **M5** stale P1 PDFs — outside this agent's commit scope (P1 is edited by another agent); P1's `refs.bib` and P2's
  `companions_*.bib` now carry the new P3 title; VENUE.md records that the P1 PDFs (incl. `main_anon.pdf`) must be rebuilt
  before the supplementary archive is cut.
* **M6** related work — new paragraph with Pedrozo, Soares & de Oliveira (2026, arXiv:2601.17716), BED-LLM (Choudhury et
  al., ICLR 2026, pp. 84375–84405) and BoxingGym (Gandhi et al., arXiv:2501.01540), stating what is new (exact posterior,
  human baseline on identical instances, channel matched to the human partner, acquisition/conversion split, residual
  test). Snell et al. updated to ICLR 2025 ("…than Scaling Parameters for Reasoning", pp. 10131–10165). All verified on
  the web (ICLR proceedings BibTeX, arXiv). GuessingGame / EMNLP items and the B³ blog were not added (not verified in the
  time available; not needed for the novelty statement).
* **Minors.** (1) ε_conv = 1.03 of the harness check explained (positive residual on five games, board luck; replicate
  1.06). (2) Haiku 4.5 omission attributed to the harness. (3) Title adopted: "…on Identical Battleship Boards"
  (recorded in VENUE.md). (4) Abstract 250 words, one headline number per finding. (5) Anonymity: "the author's home
  directory" → "the home directory of the account that ran the sessions"; "with the human author" → "(with the human
  author(s))" in the submission build; checked: no Kyriacou / Stylianos / stelios / Saisho / Palo Alto / /home / repo URL in
  the text layer or decompressed streams of `main_submission.pdf`; metadata has no Author/Title. (6) Model naming
  defined once. (7–8) Figure 2 redrawn with horizontal, larger tick labels and y-limit raised above the largest upper
  limit. (9) `refs.bib` pruned to the 45 cited entries (all Wordle entries removed). (10) Grand et al. author order now
  Grand, Pepe, Tenenbaum, Andreas (ICLR 2026 poster page and camera-ready), also in the acknowledgments. (12) Session
  variance in the abstract now "±0.2 including between-session variance" (reasoning only, direct estimate).

## What changed in the claims

| claim (round 3) | now |
|---|---|
| "above Haiku 5.5 the models cannot be told apart" | holds on the noisy channel only, after the answer-luck adjustment; on exact answers Opus 5.6 and Opus 5.5 medium lead Sonnet 5.6 (Holm-adjusted) |
| "low effort matched medium" (cross-harness) | within one harness: equivalent within ±0.2 on P; medium +0.15 on T |
| "the new harness did not play worse" (+0.31, 5 games) | harness effect +0.05 (P, equivalent within ±0.2 after adjustment) and +0.12 (T); the five-board +0.31 replicated as a board effect |
| "differences lie mostly in acquisition"; "conversion nearly complete" | on T only; on P not resolved; P shortfall from the reference is conversion |
| "converting 85–93 % / 85–98 %" | dropped from abstract; deficits reported |
| Haiku 4.5 "negative control" | removed; boards public since Nov 2024; power by simulation instead |
| "one step, then a plateau" | the Haiku step (+0.55) mixes size, generation and thinking; no plateau claim |
| N-arm equivalence ±0.3 (A) with session variance | ±0.2 with the direct A estimate; B still ±0.4 |
| P-A lead survives only if σ ≤ 0.22 vs estimate 0.20 | direct UL 0.07–0.08, ≈ 1/3 of the tipping point |
