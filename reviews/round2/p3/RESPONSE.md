# P3 round-2 response (point by point)

Paper: `papers/p3_human_vs_agent/` (new title **"Bits of Control: Humans and a Language-Model Agent on Identical Wordle
and Battleship Instances"**). Builds: `main_submission.pdf` (TMLR, anonymous, 33 pp.), `main.pdf` (named, 44 pp.).
All numbers are traced in `NUMBERS.md`.

New data and analyses:
* **Set P** (persistent question noise): fresh blind players pA1–pA4 (reasoning only) and pB1 (scratchpad), 36 games,
  all won.
* **Reasoning-only T run** (tA1–tA4), 18 games.
* **Answer-conditioned human posterior**: formal translations of the human questions.
* **Question measures** EIG / probability gain / L∞ / worst-case bits for humans and agents.
* **Sink-all goal**; two-way bootstrap; paired same-board bootstrap; TOST; session variance.
* **Phase re-weighting**, parallel-shot exclusion, F1.
* **Wordle**: mode split, two-stage bootstrap, solvers under both priors.

Scripts: `exp/p3/battleship/r2_*.py`, `analyze_ai.py` (re-run; all pre-existing groups reproduced exactly),
`exp/p3/wordle/r2_wordle.py`.

## Set P — headline results
**Realised answer-error rate** (truth is logged):
* Overall 45/495 = 9.1 % (exact CI 6.7–12.0 %; p = 0.17 against 7.5 %).
* Per player: pA1 9.3 %, pA2 4.0 %, pA3 11.7 % (7/60, CI 4.8–22.6 %), pA4 13.6 %, pB1 8.8 %. Each is consistent with
  7.5 % (p ≥ 0.08).
* pA3's impression that errors were frequent fits its realised 11.7 %, which is within sampling error of 7.5 %.
* The salt flips 7.6 % of 200k random questions.
* No player repeated a question in P. In Q only 5 of 533 questions were repeats.

**P vs Q** (paired by board):

| | P | Q | P − Q [95 % CI] | with session variance |
|---|---|---|---|---|
| A (reasoning only) | 1.077 | 1.091 | −0.01 [−0.28, 0.26] | [−0.45, 0.42] |
| B (scratchpad program) | 1.266 | 1.227 | +0.04 [−0.19, 0.25] | [−0.56, 0.64] |

* B asked fewer questions in P (12.6 vs 14.8 per game). Its Γ_q was 0.17 lower and its Γ_shots 0.26 higher.
* Every game was won in both sets; per-board shots differ by −0.17 (A) and −0.33 (B).

**Agent on P vs humans with questions** (two-way CI; this is the closest match to the human channel):

| | difference | with session variance | ratio |
|---|---|---|---|
| A | +0.32 [0.09, 0.54] | [0.02, 0.62] | 1.42 |
| B | +0.50 [0.32, 0.70] | [0.07, 0.94] | 1.66 |

---

## R1 (statistics)

**M1 — contamination test. Done.**
* The ordering statement is corrected everywhere:
  - T came first for 9 of 18 boards, so the design was counterbalanced.
  - Order analysis: second-played minus first-played copy −0.44 shots (sign-flip p = 0.62).
  - Board fixed-effects regression: H +1.03 shots; position −0.03 shots per game.
  - 6/18 boards have identical shot counts. R1 counted 7; we count 6 (`r2_analysis.json`).
* tB1 is now described as a symmetry-invariance check of an agent-written deterministic program. It is not a test of
  the model's board knowledge (§5.5, Table `tab:bs-contam`).
* The decisive test is new: reasoning-only tA1–tA4 on T against a1–a3 on H.
  - Γ H − T 0.06 [−0.06, 0.20].
  - Residual H − T 0.05 [−0.02, 0.13], with the upper limit stated.
  - With session variance [−0.26, 0.39].
  - Limits stated: different sessions, and the null is shifted on fixed boards.
* Abstract and intro now say "reasoning-only play showed no advantage on the published boards over transformed copies".
* `ai_summary.json` `order_note` is fixed.

**M2 — condition B is program play; session variance. Done** (no new B sessions were run).
* §5.2 and the tables (‡) state that every B game was played by an agent-written program, one session per cell.
* σ_session = 0.20 is estimated from b1 vs tB1 (one df). It is added to every B contrast; the text says which
  conclusions survive:
  - all B-vs-A intervals then span 0;
  - the P leads over humans survive.
* Both B baselines (b1 and tB1) are reported for the noise cost and the share of the gap.
* "About half" is deleted. It is replaced by "a fifth to three fifths depending on arm and session, intervals too wide":
  - shares A 0.55 / 0.57;
  - b1 0.50 / 0.46;
  - tB1 0.27 / 0.21;
  - with session variance ≈ 0 to 1.

**M3 — human conversion estimand. Done, and stronger than the requested bound.**
* We built an answer-conditioned human posterior from formal translations of the 686 translatable answered questions.
  - Gold agreement: 99.1 %.
  - Spotter agreement: 91.1 %.
* Result: Γ_q 0.16, residual 0.11. The greedy-hit deficit is unchanged at −0.59, because s_conv rises as much as s_pred.
* A bound holds for any refining posterior: ≤ −0.52, i.e. a shortfall of at least 0.52 bits/shot. R1's bound was −0.36.
* The agent–human comparison uses the same estimand.
* "Twice as much decision-relevant information" is deleted. In its place, under one posterior:
  - EIG 1.32×, probability gain 1.68×, L∞ 1.50× per question;
  - 2.4–3.6× per game;
  - human EIG at ε = 0.1 is 0.388, against Grand et al.'s 0.351.

**M4 — "channel-matched" overreach. Done.**
* "Matched channels" is removed. N is renamed "agent without questions vs humans with questions":
  - equivalent within ±0.2 by TOST (90 % two-way CIs given);
  - main like-for-like contrast: against the human shots-only proxy, +0.24 / +0.29;
  - against the luck-adjusted proxy (0.535), +0.21 / +0.25;
  - an upper bracket (1.08) is given.
* Gold-set filtering is stated, and the human error over all questions is probably above 7.5 %.
* Instructions are quoted ("fewer moves", "low-effort questions … no bonus").
* The time limit is stated: 60 s per stage.
* Question form is discussed in both directions.
* The upper-bound sentence is dropped ("we do not attribute the remaining lead to better inference alone").
* Abstract and Conclusion are rewritten.
* The persistent-noise set P answers the repeat/averaging objection.

**M5 — Wordle prior. Done.**
* "Not in information available" is deleted.
* The two priors are compared on the same 40 words:
  - list knowledge is worth 0.475 guesses to the greedy solver (0.671 to consistent-random);
  - humans (3.94) ≈ solver without the list (3.975);
  - agent (3.38) ≈ solver with the list (3.500).
* Normal- vs hard-mode human means are given (3.941 / 3.913).
* The `same_words.py` docstring is fixed. A two-stage bootstrap is added and both bootstraps are reported.
* The comparison is stated as conditional on the 40 words.

**M6 — clustering, pairing, multiplicity. Done.**
* Two-way (captain × board) bootstrap for every human quantity and every human–agent contrast (Table `tab:bs-matched`;
  control-table human row).
* Paired same-board bootstraps for agent contrasts.
* Captain identity is noted as a proxy in §3.
* The Battleship contrasts are labelled exploratory with unadjusted intervals. Holm is kept for the Wordle family.

**Minor items**
1. Easier-boards claim: removed. The appendix now explains that the engine and estimand shift greedy values by ≈ 0.09.
   Population greedy was not re-run with the exact engine; no claim depends on it.
2. 2.66 → 2.65 everywhere.
3. Holm sentence corrected: agent-vs-solver ≥ 0.38; 0.19 is the O-vs-wave-1 contrast.
4. "Consistent", not "unbiased". The estimand is stated, with the per-game mean 0.81. The monotone transform of
   shots-to-win is noted.
5. The conservative blind baseline is stated.
6. Parallel shots: 95 later shots in 70 turns. Excluding them moves control by at most 0.06 (appendix).
7. "≈ 0.2 bits from questions" is replaced by the measured Γ_q 0.16 [0.11, 0.21]. Reference residuals are given as a
   range (0.02–0.06).
8. README §3 and human_report were updated in part 1.
9. Time limit: 60 s per stage. Timed-out moves use the budget and are not shots.
10. Instructions are quoted.
11. ε_conv is presented descriptively.
12. The CI scheme is footnoted in each table; humans are two-way where they are compared with agents.
13. Expected bits are given, with the note that realised ≈ 1 bit is guaranteed.
14. The abstract states "one to four sessions per condition".
15. The contamination table is labelled descriptive.
16. Carry-over: the open round-1 items are listed as limitations: instances, one-factor priming, set-membership probe,
    sandbox.

## R2 (theory / cognitive science)

**M1 — human conversion against the wrong posterior. Done** (as R1-M3). The human p^full is built from translated
questions, with an ε = 0.15 sensitivity check. The bound and the comparable estimand are reported. "Converts losslessly"
is removed.

**M2 — G1 is myopic; the acquisition/conversion split. Done in part.**
* "Conversion loss" is renamed **greedy-hit deficit** and defined as a per-shot variant of P1's χ that charges
  exploration.
* The game goal G2 is reported:
  - the agent never loses; humans lose 29 %;
  - medians with losses counted as ∞: N 30.0–30.5, humans 29, greedy 28.5;
  - s_30.
* Not done: a non-myopic rollout reference and a per-captain softmax/mixture fit. Both are listed as limitations
  ("no non-myopic reference … was run").

**M3 — "removing questions removes all of the gap". Done** (as R1-M4): rewritten everywhere, with the proxy as the main
contrast and an upper bracket.

**M4 — Grand et al. results and human question EIG. Done.**
* Related work now covers:
  - 15 LMs as captains and spotters;
  - F1 0.37–0.72;
  - Bayes-QMD 8 % → 82 % win rate against humans;
  - GPT-5 gaining little;
  - human EIG 0.351.
* Human question information is measured under our posterior (0.388 at ε = 0.1).
* Per-game comparison: 3.6× (translated) or 2.4× (all answered).
* Novelty is positioned as: exact posterior, success-based normalization, varied agent channel, contamination design.
* F1 is reported for placement.

**M5 — what the framework adds. Done.**
* Intro and §3 have an explicit "What the framework adds" paragraph:
  - R is not binding;
  - worst-case bits do not separate players;
  - Γ*_K is not computed;
  - the contribution is the s0 normalization, the exact identity, the residual test and the order-∞ reading;
  - credited as an ideal-observer analysis (Najemnik & Geisler 2005).
* §3 has a "Which bits" paragraph, and numbers are tagged by currency.
* F1 and median shots-to-win sit next to Γ in the outcomes table.

**M6 — question utility (board bits vs goal). Done.**
* Probability gain and L∞ (order-∞ g-leakage) are reported per question for humans and agents.
* Crupi et al. 2018, Nelson et al. 2010, Meder & Nelson 2012 and Markant et al. 2016 are cited.
* The order-∞ ↔ P1 currency bridge is stated.
* The example "high EIG is not high goal value" (tB1/b2 vs b1) is included.

**M7 — noise model. Done** (new set P, persistent errors).
* P ≈ Q in both conditions.
* Repeats were counted: P 0; Q 5/533 (qB1 1/266), so repeats did not drive qB1's Γ_q.
* Not done: calibration by question type, and ≥ 3 seeds for the noisy reference. The reference is used only as a
  lower-bound denominator.

**M8 — Wordle "conversion, not information" contradicts P1. Done.**
* Replaced with the P1-consistent statement: consistent guessing converts perfectly (Lemma `lem:ident`, proved in the
  appendix), so differences are acquisition or prior.
* Prior knowledge is quantified (0.475 guesses).
* The normal-mode comparison is given.
* Human Λ_t is not computable because WordleBot publishes only outcome counts (stated).

**Minor items**
1. Sign convention: defined explicitly against P1's χ ≥ 0, with magnitudes reported.
2. "Consistent" (fixed).
3. The blind baseline is noted as conservative; the fraction-of-ceiling is qualified.
4. Per-game means reported (0.81 vs 0.76).
5. ε_ref relabelled "against the noisy formal reference, not the humans' channel".
6. The claim that Γsh shows shots as good as Bayes-greedy's is removed.
7. Probe: a martingale caveat is added (sequential items, carried state).
8. Γ*_1 = 7.23: padding convention made explicit (text and appendix).
9. Ranking depends on k (s2 vs s3/s4): stated.
10. Question budget: the first-8-question quality is reported. A truncated replay is impossible (stated).
11. Per-captain heterogeneity: median 0.80, 90th percentile 1.15, max 1.33, 28/42 ≥ 0.70, none ≥ 1.40.
12. Abstract shortened (about 250 words, fewer numbers).
13. G1 vs payment rule and lost games: stated.
14. Literature:
    - added: Crupi 2018, Nelson 2010, Meder & Nelson 2012, Markant/Settles/Gureckis 2016, Rothe/Lake/Gureckis 2016,
      Najemnik & Geisler 2005, Grand et al. 2024 (LIPS);
    - already cited: Gureckis & Markant 2012, Nelson 2005, Rothe et al. 2017/2018, Coenen et al. 2019;
    - not added for space: Gureckis & Markant 2009, Markant & Gureckis 2012, Ruggeri et al., Wang & Lake, Hu et al.
      2024, Piriyakulkij et al. 2023, Anderson & Meyer 2022, Geisler 2011.
15. Title and framing narrowed. "Agentic intelligence" is dropped; "not intelligence in a broad sense" is kept.
16. Human Shannon acquisition in Wordle: not computable from WordleBot aggregates (stated).

## R3 (action editor)

**M1 — channel-matched wording; phase.** Done.
* Rewritten as for R1-M4.
* Phase-matched analysis: re-weighted to the human shot-index distribution, A/H 1.52, P 1.04 / 1.21, N 0.75 / 0.79.
  Conclusions are unchanged.

**M2 — human question channel measurable.** Done (translations, Γ_q, per-question and per-game measures). "Twice" is
removed.

**M3 — Wordle prior.** Done (as R1-M5): solver under both priors, normal-mode split, list knowledge stated as an
uncontrolled advantage.

**M4 — title and framing.** Title changed to the editor's option 1. No other model family was added; the claims are
narrowed to one model throughout.

**M5 — anonymity.**
* The PDF is re-checked; it contains no name, path or project repository.
* "A public repository will be linked on acceptance" is removed.
* "Acknowledged separately" is removed from the anonymous build.
* The P3 transcripts are scrubbed (`<HOME>`).
* **AUTHOR DECISION PENDING** (recorded in VENUE.md; repository visibility not changed):
  - make the repository private, or use an anonymized mirror (anonymous.4open.science);
  - stop public circulation of the AI-author `main.pdf`;
  - scrub the remaining trees when the archive is cut.

**M6 — positioning.**
* (a) Grand et al. fully described. Formal vs natural-language questions discussed. F1 reported (agent 0.61 with no
  questions, 0.72–0.77 with noisy questions, 0.81–0.92 with exact ones).
* (b) Added: Grand et al. 2024 (LIPS), Xiao & Yang 2024, Rikters & Reinsone 2024, BALROG (arXiv 2024). GuessingGame
  (EMNLP 2025) is not cited because it was not verified in this pass.
* (c) DiSilvio et al. 2023 is now cited in the Wordle paragraph (modelling of the MCM tweet data).

**Minor items**
1. Self-contained proofs: new Appendix A, with Lemmas `T1`, `cert` (both orders, plus the Bayes-value form),
   `ident` (Γ* = R), the padding convention, the statistical and distribution-free forms, and the chain rule.
2. Companion citations harmonized:
   - P1 and P2 now cite P3 by its new title, note "Companion paper, forthcoming";
   - authors per build: P1 main = Kyriacou and Claude (Anthropic) agents; P1 submission = Kyriacou; P2 main =
     Kyriacou and Claude agents; P2 submission = Anonymous;
   - P1 and P2 recompiled.
3. Appendices after the references, with `\clearpage`. The contributions table no longer floats into the references.
4. VENUE.md now records the Jan-2027 policies: US$20 fee, rolling 365-day quotas (P2 shares the author's quota),
   required key-claims declaration (draft list included), contextual anonymity relaxation.
5. No citation in the abstract; fewer numbers.
6. Holm sentence fixed.
7. "Consistent" (fixed).
8. Post-launch (29 answers) is reported alongside, with two-stage CIs and the reason (no archive-play dependence).
9. Priming ablation is in Limitations and not in the contributions.
10. List-membership probe: not run (limitation; its relevance to the Wordle prior is stated).
11. Sandboxing is a limitation for both games. The prompts' mention of the code directory is noted (never accessed).
12. NYT statement made honest in the paper: automated fetch, permission not sought, no legal advice, aggregates only,
    removal on request.
13. Kaggle licence verified as CC BY-SA 4.0 (Kaggle record). Released aggregates are CC BY-SA. The code licence is
    pending an author decision (VENUE.md).
14. AI-ethics items: same model as subjects and authoring agents, and skill-index exposure, both kept in the ethics
    statement and Limitations.
15. Human-verification artefacts: only the human author can supply this (VENUE.md pending item).
16. Bibliography fixes:
    - Dilger capitalisation protected;
    - Cunanan & Thielscher cited as IJCAI 2023, pp. 5541–5548, doi 10.24963/ijcai.2023/615;
    - Grand et al. author order in the acknowledgments corrected.
    Uncited entries in `refs.bib` are harmless with BibTeX and were not pruned.
17. Keywords appear only in the named build (the TMLR template has none). The audit table was not split; it is
    generated and fits the page.
18. Figure markers and colours are explained in the caption; "1 (def.)" → "1 (denominator)".
19. Scripted play is marked ‡ in every table.

## Not done (summary)
* No new B sessions or other model families.
* No non-myopic reference.
* No softmax fit.
* No list-membership probe.
* No noise calibration by question type.
* Population greedy not re-run with the exact engine.
* Some optional references not added.
* Pending author decisions: repository visibility / anonymized mirror; AI-author build circulation; code licence;
  human-verification statement; NYT permission; contact e-mail.
