# Response to the round-3 reports on P2 (final revision)

Paper: *Hidden-World Engineering Design Tasks: Measuring How AI Agents Turn Experiments into Working Designs*
(`papers/p2_engineering/`). Builds: `main.pdf` (full, non-anonymous, JMLR style, 49 pp) and `main_submission.pdf`
(anonymized TMLR build, official `tmlr.sty` in submission mode, 37 pp; main body pp. 1–19, statements pp. 19–20,
appendices pp. 20–33, references pp. 33–37). Both compile without errors, undefined references or overfull boxes.

Every must-fix item of both reports is addressed below. "Verified" means checked by running code.

---

## R1 (statistics, AI-agent evaluation, numerical verification)

**MF1 Airfoil feedback analysis.** Fixed in code and text.
- `exp/eng/airfoil/feedback_r2.py` now locates each player's first graded submission in its transcript as the
  first tool result that carries a revealed world (`true_alpha` and `counted`), so scripted submissions
  (`./q.sh submit …`) are found. Re-run: hits after the first submission w1 4, w2 5, w3 8, w4 5 (previously 0 for
  w3 and w4).
- We read the w4 matches. Msg 19 (directly after the af11 submission) compares its model with the revealed XFOIL
  values (Cd 0.0071 vs model 0.0084, ~18 % high) and adopts a 0.90 factor on Cm. Msgs 25 and 33 recalibrate
  again (drag ratios 0.81 and 0.76, camber term 0.90). `CONFIRMED` and `out/airfoil_feedback.json` updated.
- Text (§6 summary paragraph; new App. "Airfoil: the Cross-Task Feedback Channel"): three of four players used
  the revealed values (w1 A; w3, w4 B), none of them w2. Per-player halves are reported: w1 2/5→3/5, w2 4/5→1/5,
  w3 4/5→3/5, w4 4/5→2/5, pooled A 6/10→4/10, B 8/10→5/10. The false "not higher for any player" is gone.
- Limitations bullet, App. E and `NUMBERS.md` are aligned.

**MF2 Per-minute claim.** Corrected in §6.2 and §7. A delivered more control per minute in logic, control and
airfoil (12.5 vs 2.1, 4.7 vs 2.35, 6.4 vs 4.6 bits/min); B delivered slightly more in hydraulics (0.40 vs 0.36).
§7 now states that the two normalizations rank the conditions differently in logic and control only. The ranges
are fixed: foreground time 0.4–90 min, logic A input tokens 2.2–2.8 M vs 0.5 M.

**MF3 Core-hour bound.** The text now uses 16 × session wall time: at most 88 core-hours (5263 core-minutes,
the sum of `core_minutes_upper_bound_16cores` in `effort_r2.json`). It says why 16 × foreground time is not a
bound (background processes ran between tool calls). `NUMBERS.md` is corrected.

**MF4 "All eight pairs on mean posterior success".** Deleted. §6.2 now says B solved more tasks in all eight
pairs. On mean posterior success, B was ahead in the four logic and hydraulics pairs and in one of the two
airfoil pairs; control has no posterior.

**MF5 Hydraulics reference identity.**
- Table 2 note now reads: with the exact design, the experiments of the official greedy run still leave fn02
  with a two-world posterior (p_Bayes = 0.5), i.e. 19/20 (19.5 expected). A re-run of the greedy reference with
  the exact design, whose experiments differ, solves 20/20.
- §4.5 and §6.3 state that p̄_ref in Table 5 comes from the official-tier greedy run's K = 8 posteriors.
- The Table 5 caption gives the sensitivity: with the re-run reference (p̄_ref = 1), A's acquisition is 0.77
  bits instead of 0.73.
- §7 also attributes the 20/20 to the re-run.

**MF6 Tiers.**
- (a) Noisy logic is now **implemented and served** (details under Editor M5).
- (b) Airfoil K = 1 has moved to a "binding or exact-Γ\* tier". At K = 1 the ceiling is 1, but s\*₁ = 0.668 is
  exact, so efficiency is measured against the exact Γ\*₁. The certificate is said to be informative only where
  the ceiling binds.
- (c) "0.01" is replaced by 0.025 bits (as a Monte Carlo estimate, MF7). The framework sentence is restricted:
  the ceiling binds only in logic K ≤ 9 (and trivially at K = 0), and only at logic K ≤ 4 does a reference come
  within a few hundredths of a bit.
- (d) The decision-greedy reference is now described as optimal at K ≥ 3, at the lower end of the bracket at
  K = 2, and 0.010 below s\*₁ (0.02 bits) at K = 1.
- Contribution 2 now reads "In logic at K ≤ 4 … about 0.03 bits (a Monte Carlo estimate)".

**MF7 Logic Γ\*_K is an estimate.**
- New script `exp/eng/logic/gamma_star_se.py` re-runs the greedy reference on exactly the ladder and
  calibration seeds. It reproduces the published means exactly and keeps the per-function values
  (`logic/out/gamma_star_se.json`).
- K = 4: s_post = 0.02197 ± 0.00020 (MC SE, n = 1000), Γ_G = 3.975 ± 0.013 bits. The gap to the ceiling is 1.8 SE.
- K = 2: the estimate exceeds the ceiling by 0.004 bits (2.7 SE). The text reports this as a measure of the
  plug-in bias.
- Text (§7, Table 6 caption, Limitations) now says "estimate … consistent with the ceiling within Monte Carlo
  error". The words "pinned" and "bound" are gone.

**MF8 e2 near-ties.**
- §6.3: A submitted the posterior mode or a near-tie. e2 did so on four tasks, within 0.004 posterior
  probability, so the posterior-expected conversion loss is ≈0.001 bits.
- These four tasks are exactly e2's failures, so a realized-outcome accounting would have called them conversion
  failures. The text says so.

**MF9 Captions and small numbers.**
- `control/out/s0.json` note is corrected, and so is its generator `control/s0.py`.
- Table 6 caption: the hydraulics design is exact only where the posterior has ≤300 worlds (0 % of tasks at
  K ≤ 2, 50 % at K = 3, 95 % at K = 4, 100 % at K ≥ 5).
- Fig. 3 caption now says "(screened) blind value".
- Compiled-code list: every B instance except w3 compiled code and queried the core count.
- "Γ per experiment" has been dropped.

**Optional items adopted.**
- 1: "no detectable difference"; "the CIs exclude a deficit larger than 11–13 pp" replaces the margin wording.
- 2: per-instance terms are given, plus a paired bootstrap of acquisition − conversion for hydraulics A: 0.31
  bits, CI 0.07–0.57, positive in 99.5 % of resamples. It was added to `analyze_r2.py` with a separate RNG, so the
  existing intervals are unchanged.
- 3: "no less informative, within the intervals".
- 4: "less in airfoil (21 vs 26)"; successes per dollar are recommended.
- 5: a cache-write estimate is given (about $0.5 per session; comparisons unchanged).
- 6: one line on cross-task adaptation and Prop. `prop:unbiased`.
- 7: Wilson intervals for the noisy tier; the reference is described as myopic under noise.
- 9: `decomp_exact.json` is now the direct output of `decomp_exact.py players`, numerically identical
  (≤1.1e-16). It adds `bayes_design_success_on_truth` (A 11/20, B 20/20), which App. D now quotes.

**Not done.**
- Opt. 8 (exact hydraulics s₀ via `feasibility_all.py`, several CPU-hours) is still disclosed as not completed.
- Opt. 10 (licence) is pending the author (see Editor M8).

---

## R2 / Action Editor (release, reproducibility, editorial readiness)

**M1 TMLR anonymized build.** `main_submission.pdf` is now built with the official TMLR style file.
- Source: `tmlr.sty` and `tmlr.bst` from github.com/JmlrOrg/tmlr-style-file, commit 7bf90ef, copied into the
  paper directory. It is used without `[accepted]`/`[preprint]`, i.e. in its anonymous mode: header "Under
  review as submission to TMLR", byline "Anonymous authors / Paper under double-blind review".
- Removed in this build: names, affiliation, running heads, AI-author footnote, acknowledgments, funding and
  competing interests, keywords, and the GitHub URL. The URL is replaced by "the anonymized code and data archive
  supplied as supplementary material".
- Companion papers are cited "Anonymous (2026a/b)" from `companions_anon.bib`.
- The anonymized AI Contribution Statement is kept ("the author(s)"; TMLR's LLM policy is cited). The CRediT
  table's human row reads "Human author(s)".
- `main.pdf` remains the full multi-author version and cites P1/P3 as "Kyriacou and Claude (Anthropic) agents"
  (`companions_full.bib`).
- Checked by `pdftotext`: no "Kyriacou", "Saisho", "Stelios", "Palo Alto" or repository URL in the submission
  PDF.
- Still to do at upload (author): an anonymized code archive and an anonymized P1 PDF as supplementary material.
  The transcripts contain `/home/stelios/...` paths, which must be scrubbed in the archive.

**M2 Review-history wording.** All of it is removed: "round-1/2", "this revision", "in response to review", the
"Correction of the round-1 hydraulics split" paragraph, "round-1 routine/script/wrapper", and "reviewer
instances". Methods are described as properties: "approximate design routine (≤800 posterior worlds)" vs
"exhaustive search"; an XFOIL build note. A grep for `round-|round~|revision|reviewer|in response|this version|
correction of the|Holm` over `papers/p2_engineering/*.tex` returns nothing. (The only remaining "round" matches
are the beacon "round" and "background".)

**M3 Cost claims.** Fixed (see R1 MF2/MF9): per-minute ranking, 0.4–90 min, 2.2–2.8 M, and "less" (not
"slightly less") in airfoil.

**M4 Ceiling and attainability overstatements.** Fixed (see R1 MF6, MF7): K ≤ 4 only, 0.025 bits as an
estimate, airfoil K = 1 as exact-Γ\* tier, and optimality only at K ≥ 3.

**M5 Noisy tier servable: implemented (option i).**
- `logic/referee.py`:
  - `MTI_LOGIC_NOISE=ε` flips each answer with probability ε. The flip is a deterministic function of a secret
    key (`MTI_NOISE_SEED`, default from the OS CSPRNG) and (player, task, query number).
  - Repeats consume budget and are re-noised.
  - Rules state ε and the worst-case information per answer, log₂(2(1−ε)) and K·log₂(2(1−ε)). The rules text is
    unchanged when ε = 0, so v1/v2 stay byte-identical.
  - Answers are logged with `eps`, so state rebuilds without the key.
  - `/health` reports `noise_eps`.
- `refauth.py`:
  - Configurable budget cap `MTI_MAX_K` (default: the family K).
  - Token budgets are `min(K_token, cap)`.
  - `/admin/issue` refuses K above the cap (400) and returns `K_effective` (Opt. 3).
- `logic/analyze.py` uses the noisy likelihood when the log records `eps`.
- New end-to-end test `exp/eng/test_noisy_logic.py`, also called from `test_referees_r2.sh`.
- **Verified** on test port 8795 from a scratch `git clone` with the changes applied (live referees on
  8777–8794 untouched): ALL NOISY-TIER TESTS PASSED. The test covers:
  - rules text;
  - `/health`;
  - K = 40 refused;
  - K = 32 and K = 24 tokens get exactly 32 and 24 queries, and the 33rd → 409;
  - 32 repeats of one x return both answers;
  - state rebuilt after restart;
  - analysis written to a per-set directory with tracked outputs untouched.
- The full `test_referees_r2.sh` (all four families, ports 8795–8798) also passed in the clone.

**M6 Analysis scripts and fresh sets: implemented (option i).**
- New `exp/eng/setsel.py`, used by all four family `analyze.py` scripts.
  - The key is `--tasks` > `MTI_TASKS` > pilot key.
  - A fresh set's key must match the `tasks_sha256` in the `manifest.json` that `fresh_set.py` writes, otherwise
    the script refuses.
  - The set id is `<family>-<tag>` (fresh), `pilotkey-<logsha>`, or `custom-<keysha>-<logsha>`.
  - Non-pilot outputs go to `<family>/out/sets/<set id>/` (git-ignored). Writing a non-pilot analysis to
    `<family>/out` or `papers/` is refused.
  - No paper figure is written for non-pilot sets. Pilot reference results are used only for the pilot key or a
    per-set copy.
- `analyze_r2.py`:
  - `MTI_PAIRS` now requires `--set-dir DIR` with that set's own inputs; otherwise it refuses.
  - `--set-dir` may not be `exp/eng/out`.
  - Missing families are skipped, never filled from the pilot.
- The pilot outputs are byte-identical after the change (all four family analyses re-run; `git status` clean
  apart from figure timestamps, which were reverted).
- Verified in the clone with a fake fresh set and manifest: the output goes to `logic/out/sets/logic-t9/`, the
  reference section is omitted, `--out out` is refused, and a tampered key is refused.
- Also: `/health` of all four referees reports `tasks_sha256` (Opt. 1), and `fresh_set.py` now treats untracked
  files as dirty (Opt. 2).

**M7 Stale text.**
- (a) App. D's footnote-b sentence is deleted, and the superseded v1/v2 posterior values are replaced by the
  exact conditioned values: A 0.59 vs 0.44; per-instance acq/conv; exact Bayes design 11/20.
- (b) "exact feasibility of all 163,800 worlds" now reads "every world consistent with the player's readings".
- (c) App. B logic s₀ wording now matches §4.4.
- (d) "Holm" is gone (CRediT table moved to an appendix).
- (e) Hydraulics references: "58/60, the last with the approximate design routine". The Newcombe interval is
  computed on 58/60. The 20/20 exact-design re-run is reported separately and not mixed into 59/60.

**M8 Licence.** `reviews/AUTHOR_DECISIONS.md` does not exist, so no licence was chosen and no LICENSE file was
added. "Reusable" is dropped. Contribution 4 is now "A release (licence to be fixed at publication)". §8 and the
datasheet say the licence will be stated in the repository and camera-ready version, and commit to a Zenodo /
Software Heritage DOI snapshot at acceptance. **Pending author decision.**

**M9 Length.** Main body in the TMLR build is pp. 1–19 (≈19 pp, from ≈27). Moved to the new `app_details.tex`:
- certificate lemma (one-paragraph pointer kept);
- design principles;
- validation details (4-line summary kept);
- blind-value details (short §4.4 kept);
- airfoil feedback channel (two-sentence summary kept);
- release contents / commit–reveal steps / evaluation protocol / reporting checklist / maintenance / extension
  (§8 reduced to six short paragraphs);
- CRediT table.

Also cut:
- the "Ceiling ratio" paragraph is deleted;
- "Why the world must be hidden" is merged into one paragraph;
- §6.5 is folded into a short "Efficiency" paragraph;
- the related-work discovery paragraph is regrouped into three sentences (all citations kept for Table 2);
- inline paths are reduced.

**Optional items adopted.**
- 1: `tasks_sha256` in `/health`.
- 2: the untracked-file check.
- 3: K cap / `K_effective`.
- 4: "reduces" (pass/fail per criterion still returned).
- 5: GET requests and start-up markers in the released airfoil referee now go to an untracked side log
  (`<family>/logs/get_requests.jsonl`, `MTI_SIDE_LOG=off` disables). `test_referees_r2.sh` compares with the live
  referees only with `COMPARE_LIVE=1`. Live referees were **not** restarted; they keep running the pilot code
  until the author restarts them.
- 7: table column "Bayes-posterior design reference", with a footnote for this work.
- 8: Auto-Bench cited as v1; "Kevian" normalized.
- 9: the AI statement cites TMLR's LLM policy.
- 13: figure captions no longer name colours.
- 14: the system prompt is described (harness text plus skill index) as not deposited.

**Not done.**
- Opt. 6: exact hydraulics s₀ not run.
- Opt. 10: per-player K is not rendered into the rules; the rules note points to `/state`.
- Opt. 11: Table 1 R_max footnote not added; App. D states that the value is conservative.
- Opt. 12: title unchanged (author's call).

---

## Items pending the author
1. Licence for code and data (MIT/Apache-2.0 + CC BY 4.0 suggested by the editor) and LICENSE files; DOI
   snapshot at acceptance.
2. Supplementary material for the TMLR upload:
   - an anonymized code/data archive, with `/home/stelios` paths and names scrubbed from transcripts and logs;
   - an anonymized P1 PDF.
3. Restart the live pilot referees (8781–8784) on the released code if GET logging into the tracked airfoil log
   should stop. They were not restarted here, as instructed.
4. Optionally run `fluids/feasibility_all.py` (exact hydraulics s₀).
