# Round-3 report on P2: benchmark release, reproducibility and editorial readiness (Action Editor + R2)

**Paper.** *Hidden-World Engineering Design Tasks: Measuring How AI Agents Turn Experiments into Working Designs*
(`papers/p2_engineering/`, `main.pdf` 47 pp, `main_submission.pdf` 48 pp; repository HEAD `d9a4409`).
**Target venue:** TMLR. **Round:** third and final.

**What I did**
- Read every `.tex` source, both PDFs, `refs.bib`, the round-1 reports (R1–R4 plus RESPONSE) and the round-2 P2 reports (R1–R3 plus RESPONSE).
- Checked each previously raised major issue against the current text, not against the response letter.
- In a scratch `git clone` (since deleted) I ran the following:
  1. **Fresh-seed protocol, end to end, logic family.**
     - `fresh_set.py commit` ran, then a negative test: a second commit on the same tag was refused.
     - `generate` was refused on a dirty tracked file. With the tree clean, it wrote the key to the git-ignored private directory.
     - I issued tokens offline (`refauth.py issue`, including a per-token K and a task list) and created an admin token.
     - I started a test referee on **port 8795** (`MTI_TOKENS`, `MTI_RULES_VERSION=2`, `MTI_TASKS` pointing at the private set). A scripted test player ran 19 checks, all of which **passed**:
       - no token → 401; unknown token → 401; player/token mismatch → 403; unassigned task → 403;
       - the 17th query → 409; per-token K = 4 and K = 2 enforced; another player's `/state` → 403;
       - `/admin/issue` works only with the admin token; `test*` ids are refused;
       - a known-correct design is graded as a success and a wrong one as a failure (32 mismatching rows); a second submission → 409;
       - no raw token appears in the log.
     - `reveal`, then `verify --tasks-sha256` returned **commitment MATCH, answer key MATCH**, regenerated from a git worktree in 0.6 s. A tampered seed gave MISMATCH, and so did a wrong key hash.
  2. **`test_referees_r2.sh`**, all four families on test ports 8795–8798: **ALL REFEREE TESTS PASSED**.
     - Open-mode `/rules` are byte-identical to the live pilot referees on 8781–8784 (GET only).
     - Rules v2 contain no stale phrases, and token mode passes in every family.
  3. **XFOIL rebuild** (`build_xfoil.sh`) in a second fresh clone: source SHA OK, and the **binary SHA-256 `8961a814…bfdff` matches the paper's binary byte for byte**. The self-test gave **579/579 points identical on 8 polars**. Wall time **48 s**.
  4. **Rules v2 vs live rules.** I diffed the v2 rules against the live v1 rules in all four families:
     - control and fluids: only the two documented sentences change ("not published anywhere" → "not disclosed to players"; "worst-case information" → "nominal bits … NOT a bound");
     - logic: v2 is identical to v1;
     - airfoil: v2 is identical to v1, and the feasibility-conditioned and feedback-withheld wording is switched by set and environment variable.
     - The rules match the paper's §8 "Rules versions" paragraph.
  5. **Spot recomputation of reported numbers.**
     - All Table 4 split entries match.
     - The Newcombe CIs match: −0.11/+0.068, −0.126/+0.105, −0.13/+0.114 and −0.317/+0.226.
     - The Γ-per-dollar figures match.
     - **The Γ-per-minute statements do not match (MUST-FIX 3).**
- I verified **all 13** new related-work references on arXiv, and 7 venue or DOI claims on proceedings sites (§6).
- I checked the TMLR author guide and editorial policies (fetched 28 Dec 2026) for format, anonymity, licence and LLM policy.
- **One side effect to disclose.** My three allowed GETs to the live airfoil referee (`/rules`, `/health`) were appended by that referee to the **tracked** file `exp/eng/airfoil/data/referee_log.jsonl`. I truncated the file back to its committed size, in place (same inode), and `git status` is clean again. See OPTIONAL 5.

---

## 1. Summary

The revision has done what round 2 asked of the *artefact*. The four headline round-2 release items now work as claimed, and I confirmed each one by execution:
- the XFOIL build is byte-reproducible and self-tests;
- player authentication works;
- rules versioning works, and v1 is byte-identical to the live rules;
- the fresh-seed commit, generate, reveal and verify cycle works.

The science is also in good order. The decomposition is now posterior-expected with intervals, the "matched the references" claim is softened to "no detectable difference" with correct Newcombe intervals, airfoil is secondary, and the related work positions the benchmark against 13 recent, real benchmarks.

What remains is mostly **submission readiness**, plus a set of **new inconsistencies introduced by the revision**:
1. **The "submission" build cannot be submitted to TMLR as is.** TMLR is double-blind and requires its own style file. `main_submission.pdf` carries:
   - the author's name and affiliation;
   - a GitHub URL containing the name;
   - self-citations "Kyriacou (2026a/b)";
   - funding and competing-interest text naming Saisho.ai;
   - the JMLR style.
2. **The text still narrates the review history** ("round-1", "round-2", "this revision", "Correction of the round-1 hydraulics split"). That history means nothing to a TMLR reader and should go.
3. **Several new claims are false or overstated:**
   - "per wall-clock minute, A delivered more in every family" is false for hydraulics (B 0.40 vs A 0.36 bits/min);
   - the binding-budget tier includes airfoil K = 1, where the ceiling equals 1 and the certificate cannot fire;
   - "within 0.01/0.03 bits of the ceiling at the binding budgets" holds only for logic K ≤ 4;
   - the noisy-logic tier is said to be "served by the released referees", but the logic referee has no noise and caps every budget at K = 16.
4. **The release workflow for new evaluations is broken at the analysis step.** `logic/analyze.py` and `airfoil/analyze.py` hard-code the pilot answer key, and `analyze_r2.py` hard-codes the pilot reference outputs. Fresh sets reuse the ids `lg01…lg20`. Running the documented step 5 on a fresh log therefore *silently* analyses against the pilot key, labels the pilot references "on the same 20 tasks", and **overwrites the tracked pilot outputs and the paper's figure**. I reproduced this.
5. **Stale paragraphs contradict the corrected analysis.** App. D still carries the exact Table 4 footnote b text that round 2 declared wrong, plus superseded posterior values; §6.3 contradicts §4.4 on whether all hydraulics worlds were checked for feasibility; App. A contradicts §4.4 on the logic s₀.
6. **The main body has grown** from about 21.5 pp (round 2) to about 27 pp (pp. 1–27, plus 3 pp of statements before the appendices). TMLR warns that unusually long main texts delay review.
7. **The licence is still "to be stated at release".** The paper claims a "reusable release".

None of these needs new experiments or model runs. All are text, packaging, or small tooling fixes.

## 2. Recommendation: **Minor revision** (ready to submit once the must-fix items below are done)

**Justification.**
- **The core claims are now supported and the artefact reproduces.** I re-ran the three round-2 release blockers (XFOIL, authentication, fresh seeds) and the referee test suite, and all pass. The quantitative claims I recomputed match, with one exception.
- **Nothing remaining touches the paper's validity:**
  - the anonymity and format violation is procedural and would cause a desk reject;
  - the review-history language is presentation;
  - the false or overstated sentences (MUST-FIX 3–5) are local corrections;
  - the analysis tooling (MUST-FIX 6) is either a small code fix or a one-sentence scope restriction;
  - the stale appendix text (MUST-FIX 7) is deletion.
- **This would be "major" only if** the authors chose to make noisy logic servable, or to make analysis generic, rather than to restrict the claims. Either route is acceptable.
- **The single-model, two-instances-per-arm pilot remains the paper's main scientific weakness.** It is honestly disclosed and is acceptable under TMLR's criteria: claims supported by evidence, and of interest to some readers. It is not a must-fix.

---

## 3. MUST-FIX issues

**M1. The submission build violates TMLR's double-blind and format rules; a desk reject is likely.**
- *Locations:*
  - `main.tex` l.53–71: author block; `\ShortHeadings{…}{Kyriacou}`;
  - `main.tex` l.105: `\acks`, which names Saisho.ai, the funding and the competing interests;
  - `sec_release.tex` l.4 and `sec_repro.tex` l.4: `github.com/SteliosKyriacou/…`;
  - `refs.bib` `companionP1`/`companionP3`, rendered "Kyriacou (2026a/b)" five times in the PDF;
  - `sec_contrib.tex`: the human-author row "Stylianos Kyriacou (Saisho.ai)";
  - `\usepackage[preprint]{jmlr2e}`.
- *Policy:* TMLR "uses a double blind review process and submissions must be anonymized"; supplementary material "must be anonymized"; "Submissions must be PDF files generated using the TMLR LaTeX stylefile". Funding, competing interests and IRB information go into the OpenReview form, not the PDF.
- *Fix:* build `main_submission` with `tmlr.sty` in anonymous mode.
  - Replace author, affiliation and running heads.
  - Cite the companion as "Anonymous (2026)" and upload an anonymized P1 as supplementary material. Keep the "supplied to the editor" note in anonymized form.
  - Replace the GitHub URL with an anonymized mirror (e.g. anonymous.4open.science) or a ZIP supplement.
  - Move funding and competing interests to the OpenReview form, and restore them in the camera-ready version.
  - Keep the AI contribution statement, but write "the author(s)" instead of the name and drop "Saisho.ai".
  - Do not post or link `main.pdf` (which lists AI agents as authors) anywhere reachable from the submission while it is under review.

**M2. Remove the review-history narration; a TMLR reader has not seen rounds 1 and 2.**
- *Locations (all of them):*
  - `sec_benchmark.tex` l.56 ("The round-1 build script omitted…"), l.64 ("not completed for this revision"), l.72 ("the round-1 design routine…");
  - `sec_results.tex` l.33 (Table 2 footnote "round-1 design routine"), l.84 (the paragraph "Correction of the round-1 hydraulics split"), l.109 ("this is why the round-1 conclusion … changes");
  - `sec_protocol.tex` l.17 and `sec_discussion.tex` l.10 ("in response to review");
  - `sec_discussion.tex` l.6 ("No new subject runs were made for this revision");
  - `sec_repro.tex` l.5 ("for this revision");
  - `app_airfoil.tex` l.4 ("the round-1 script … round-1 wrapper");
  - `app_hydraulics.tex` l.18, l.20 ("In round 1 …", "round-1 calibration", "round-2 ladder", "round-1 routine");
  - `sec_contrib.tex` l.25 ("round-1 statistical analyses").
- *Fix:*
  - Describe each item as a property of the method, e.g. "an earlier approximate design routine (subsample of ≤800 worlds) is superseded by exhaustive search; Table 2 keeps its numbers for the official-tier reference, footnoted".
  - Keep the post-hoc disclosure as "all of these analyses were specified after the runs (post hoc)".
  - Keep the XFOIL `-std=legacy` warning as a build note, without the history.
  - The results do not need the "Correction" paragraph: Table 4 is simply *the* analysis. If a pointer to the earlier error is wanted, use a one-line footnote linking the repository changelog.
  - This also saves about 0.7 pp.

**M3. The cost-per-minute claim is false (a new error).**
- *Locations:*
  - `sec_results.tex`, "Effort and cost" paragraph: "per wall-clock minute, A delivered more in every family";
  - `sec_tiers.tex`, "Cost-normalized efficiency": "less per minute in every family (for example 0.40 against 0.36 bits per minute in hydraulics…)".
- *Facts* (Table `tab:effort`, Table 2; `NUMBERS.md` l.104):

  | family | A Γ/min | B Γ/min |
  |---|---|---|
  | logic | 12.5 | 2.1 |
  | control | 4.7 | 2.35 |
  | hydraulics | 0.36 | **0.40** |
  | airfoil | 6.4 | 4.6 |

  In hydraulics B delivered *more* per minute. The paper's own example contradicts the sentence it illustrates.
- *Fix:* "per wall-clock minute, A delivered more in logic, control and airfoil, and B slightly more in hydraulics (0.40 vs 0.36)". The conclusion that the two normalizations rank the conditions differently still holds.
- *Also correct these smaller errors in the same paragraph:*
  - "B's tool calls ran for 2.5–90 minutes of foreground time per instance": the actual range is 0.4–90 (w4 0.4, w3 2.5; `out/effort_r2.json`);
  - "2.2 against 0.5 M per logic instance": the A instances are 2.2 and 2.8 M; write "2.2–2.8 against 0.5".
  - Airfoil Γ per dollar is 21 (B) vs 26 (A), about 20% lower; "slightly less" understates this.

**M4. The claims about where the ceiling binds, and how close the references come to it, are overstated or wrong.**
- *(a) Contribution 2* (`sec_intro.tex` l.15): "at the binding budgets of logic the reference comes within 0.03 bits of the ceiling". The binding budgets of logic are K ≤ 9. At K = 9 the reference is 1.17 bits below the ceiling (7.83 vs 9, Table `tab:ladders`), and at K = 7 it is 0.70 bits below. The 0.03-bit statement holds only for K ≤ 4. *Fix:* "at K ≤ 4".
- *(b) "Within 0.01 bits"* (`sec_tiers.tex`, Results): "within 0.01 bits of the ceiling for K ≤ 4, so Γ*₄ is pinned to [3.97, 4]". The table gives Γ_G = 3.98 at K = 4 and the posterior-expected value is 3.975 (§4.6), i.e. 0.02–0.03 bits below. *Fix:* "within 0.03 bits".
- *(c) Framework* (`sec_framework.tex`, "What the ceiling does and does not do"): "Section 7 defines such budgets for every family and shows that there the reference agents come within a few hundredths of a bit of it". In control, hydraulics and airfoil the ceiling binds only at K = 0, where every agent equals s₀; the "few hundredths" holds only for logic K ≤ 4. *Fix:* rewrite to say exactly this.
- *(d) Binding-budget tier* (`sec_tiers.tex`, Harder tiers): "logic K = 4 and K = 7; airfoil K = 1 … Here the certificate lemma is informative". At airfoil K = 1 the ceiling is min(1, 62 × 0.0916) = 1, so the certificate cannot fire. This contradicts the same section ("the ceiling binds only at K = 0") and §3.4. Airfoil K = 1 is a good tier for *exact attainable control* (s*₁ = 0.668 exact), not for certificates.
  - *Fix:* rename it "binding or exact-Γ* tier".
  - Say the certificate is informative only at logic K ≤ 9 and at K = 0.
  - Say that at airfoil K = 1, efficiency against the exact Γ*₁ is what is measured.
- *(e) Minor, same paragraph:* "the decision-greedy reference is optimal at K ≥ 2 and within 0.01 at K = 1".
  - At K = 2, s*₂ is only bracketed ([0.780, 0.794]), so optimality there is not established.
  - "0.01" is in success units (0.658 vs 0.668), which is 0.02 bits.
  - *Fix:* "optimal at K ≥ 3, at the lower end of the bracket at K = 2, and 0.010 below s*₁ (0.02 bits) at K = 1".

**M5. The "harder tiers are served by the released referees" claim is false for noisy logic.**
- *Location:* `sec_tiers.tex`, "Harder tiers": "each is served by the released referees (per-player budgets through tokens)".
- *Facts:*
  - The logic referee has no noise option; its rules state "exact, noise-free", and `grep` finds no noise code in any referee.
  - The noisy-logic tier exists only as a reference-agent simulation inside the ladder scripts.
  - The tier's budgets K = 24 and K = 32 cannot be served even without noise: `refauth.Auth.budget` returns `min(K_token, family_K)`. I tested this: a token issued with K = 40 got exactly 16 queries, and `/admin/issue` echoed `"K": 40` without warning.
- *Fix:* either
  - (i) implement `MTI_LOGIC_NOISE=ε` in the logic referee, with a seeded per-(player, task, query) flip, repeats not free, and rules-v2 text giving ε and R_max, and allow token K above the official budget in tier mode; or
  - (ii) state that the noisy tier is defined and calibrated with reference agents, and that referee support is future work.
- The other tiers (logic K = 4/7, airfoil K = 1, control K = 2, hydraulics K = 4, conditioned airfoil) *are* servable; I verified per-token K and fresh conditioned airfoil sets.

**M6. The documented evaluation workflow mis-analyses fresh sets and overwrites the paper's outputs.**
- *Locations:* `sec_release.tex`, "Running an evaluation", step 5: "Run the family's analysis script and `analyze_r2.py` on the referee log". In code:
  - `exp/eng/logic/analyze.py` l.43 and `exp/eng/airfoil/analyze.py` l.36 read `secrets/tasks.json` (the pilot key) unconditionally; `MTI_TASKS` is ignored;
  - `analyze_r2.py` l.117 and l.143 read the pilot reference outputs and the pilot airfoil key.
- *Reproduced:* in the clone I ran `MTI_TASKS=<fresh>/tasks.json python logic/analyze.py --log <fresh log>`. The script:
  - computed "truth=MAP", "consistent" and the information columns against the **pilot** truth tables, with no error, because fresh sets reuse the ids lg01–lg20;
  - printed the pilot reference results (17/20, 19/20) as "Reference agents on the same 20 tasks";
  - **rewrote the tracked** `exp/eng/logic/out/ai_report.md`, `ai_summary.json` and `ai_per_game.csv`, and `papers/p2_engineering/figs/eng_logic_s_vs_K.{pdf,png}`.
- This also contradicts RESPONSE round 2 (R2 minor 12): "family `analyze.py` scripts work on any referee log".
- *Fix:* either
  - (i) add `--tasks/--out` flags, defaulting to `MTI_TASKS` and a run-specific output directory, never `out/` or `papers/`. Recompute references on the fresh set, or omit that section. Refuse to run when the tasks file's SHA differs from the manifest. Ideally give fresh-set task ids a tag prefix; or
  - (ii) change step 5 to say that the family scripts and `analyze_r2.py` reproduce the pilot analysis only, and that new evaluations need `MTI_PAIRS` plus the per-family posterior code.
- Option (i) is a few dozen lines and is what a benchmark release should offer.

**M7. Stale or contradictory passages left over from earlier versions.**
- (a) `app_hydraulics.tex`, last paragraph, "AI players":
  - "The posterior-optimal design of the reference routine (…subsampling…) is a lower bound on the best attainable, which is why the B instances' own designs score slightly higher in posterior expectation (0.94 against 0.89)". This is the Table 4 footnote b that round 2 (R1 minor 14) showed to be wrong; the response says it was replaced, but it survives here.
  - The same paragraph's "posterior success of their submitted designs averaged 0.40 and 0.35, against 0.50 and 0.48" uses the superseded unconditioned routine. It conflicts with Table 4 (A: p̄_sub 0.437, p̄_Bayes 0.586, conditioned, exact).
  - *Fix:* delete the last sentence. Replace the v1/v2 numbers with the exact conditioned per-instance values from `fluids/out/decomp_exact.json`, or label them "earlier approximate routine, unconditioned".
- (b) `sec_results.tex` l.84–85: "keep those in which some design succeeds (exact feasibility of all 163,800 worlds against all 36,900 designs)". `sec_benchmark.tex` l.64 and `sec_repro.tex` say the full `feasibility_all.py` run was **not** completed, and `decomp_exact.py` grades only the worlds consistent with each transcript. *Fix:* "exact feasibility of every world in each player's consistent set".
- (c) `app_logic.tex`, "Blind value": "chosen on one half … evaluated on the other …: s₀ = 0.001397 (CI 0.001396–0.001398)". This contradicts §4.4, which gives 0.001397 for the whole pooled sample and 0.001396 held out. Round 2 (R1 minor 8) asked for this to be harmonized. *Fix:* copy the §4.4 wording.
- (d) `sec_contrib.tex` l.25: the contribution row lists "Holm", which the paper no longer uses. *Fix:* delete it.
- (e) `sec_results.tex`, "Comparison with the references": the hydraulics references are given as "58/60", which uses the earlier routine. With the exact design (Table 2 footnote, §7) the figure is 59/60. *Fix:* use 59/60, or say which routine.

**M8. Licence: decide before submission, or drop the "reusable" claim.**
- *Locations:* `sec_release.tex` l.4 and `app_datasheet.tex` ("The licence … will be stated at release; until then no licence is granted"); there is no `LICENSE` file.
- Contribution 4 is "A reusable release", and the datasheet lists intended uses. Without a licence, third parties may not legally run, modify or redistribute the code or task sets, so the central benchmark contribution cannot be used by TMLR reviewers or readers.
- The TMLR *paper* is CC BY 4.0 automatically from submission, but that does not cover the code.
- *Fix (author's decision):*
  - choose a licence now, e.g. MIT or Apache-2.0 for code and CC BY 4.0 for task sets, logs and transcripts;
  - add `LICENSE` and per-directory notes (XFOIL output: say only that the redistributed table is program output; WNTR BSD; Mathlib Apache-2.0 for the Lean part);
  - state it in §8 and the datasheet.
- If the author will not decide before submission, change contribution 4 to "a release whose licence will be fixed at publication" and remove "reusable" from the abstract and introduction. Reviewers will flag this either way.
- Also commit to a Zenodo or Software Heritage snapshot with a DOI at acceptance, as the response letter promises, and say so in §8.

**M9. Length: cut the main body from about 27 pp to about 20 pp in the TMLR template.**
- *Current layout* (`main_submission.pdf`):
  - main text pp. 1–27 (§1 p.1, §2 p.3, §3 p.6, §4 p.10, §5 p.15, §6 p.17, §7 p.22, §8 p.23, §9 p.27);
  - statements pp. 28–30;
  - appendices pp. 31–42;
  - references pp. 43–48.
  In round 2 the main body was about 21.5 pp; TMLR warns that "papers that are unusually long (not counting any Appendices) are likely to result in reviewing delays".
- *Concrete cuts (about 7–8 pp):*
  1. **§8 Release (pp. 23–27, ≈4 pp → 1.5 pp).**
     - Move "Running an evaluation", "What to report", "Extending the benchmark" and the four-step commit–reveal enumeration to a new Appendix "Release protocol", or to `exp/eng/README.md`.
     - Keep in the main text: location/licence/provenance (3 lines); authenticated mode (5 lines); commit–reveal in one paragraph; rules versions (3 lines); the contamination check (3 lines). (≈ −2.5 pp)
  2. **§3 Framework (pp. 6–10, ≈4.5 pp → 3 pp).**
     - Move the certificate lemma (§3.4) to App. A with a two-sentence pointer.
     - Shorten §3.5 "Why the world must be hidden" to one paragraph, and move the seven design principles to App. F as a list.
     - Delete the "Ceiling ratio" paragraph.
     - Merge "What the ceiling does and does not do" into one sentence after Eq. (1). (≈ −1.5 pp)
  3. **§4 Benchmark (pp. 10–15).**
     - Move §4.3 Validation to the family appendices, which already repeat it, leaving a 4-line summary.
     - Move the blind-value details of §4.4 (the logic orbit explanation, the control cross-entropy search, the hydraulics screen) to the appendices, keeping only Table 1's numbers and the direction of bias.
     - Cut the reference-agent paragraph to 5 lines. (≈ −1.5 pp)
  4. **§6 Results.**
     - Move §6.4 (the airfoil feedback channel) to App. E with a two-sentence summary in §6.
     - Delete the "Correction of the round-1 hydraulics split" paragraph (M2).
     - Fold §6.5 into §7. (≈ −1 pp)
  5. **§2 Related work (pp. 3–5, ≈3 pp → 2 pp).**
     - The interactive-discovery paragraph is one 14-citation sentence chain. Keep Table 2 and one sentence per group: discovery environments, information acquisition, control/engineering. (≈ −0.8 pp)
  6. **Statements (pp. 28–30).** Move the CRediT table to the appendix; TMLR does not require it in the body.
  7. **Inline `\file{…}` paths.** About 60 inline repository paths interrupt the prose. Keep them in captions and the Reproducibility Statement; NUMBERS.md already provides number-level provenance.

---

## 4. OPTIONAL issues

1. **Bind the served key at the referee.** `/health` reports the rules hash but not the task file's hash. Add `tasks_sha256` to `/health` and the log header, so that an auditor can check *during* the evaluation that the served key is the committed one. Fresh ids identical to the pilot ids (lg01…) make swapped files hard to notice (see M6).
2. **The `fresh_set.py` dirty check ignores untracked files.** `git status --untracked-files=no` let `generate` run with an untracked `exp/eng/logic/evil.py` present. An untracked `logic/taskseed.py` would shadow the shared module, because `sys.path` puts the family directory first. `verify` would catch the resulting key mismatch, so this is defence in depth. Generate from a clean `git worktree` at the committed hash, as `verify` already does.
3. **`/admin/issue` and `refauth.py issue` accept K above the family budget**, silently cap it, and echo the requested K. Reject it, or return the effective K. Related to M5.
4. **Airfoil `withhold` mode still returns pass/fail per criterion**, which is a small cross-task signal about the simulator (e.g. whether the drag bound was met). Say "reduces" rather than "removes" in §6.4 and §8, or add a mode that returns success only.
5. **The live pilot deployment logs GET requests into the tracked, deposited logs.**
   - The live referees run pre-revision code: there is no `rules_version` or hash in `/health`, so §8's "`/health` reports the version and the SHA-256" is true only of the released code.
   - They append even GET `/rules` and `/health` requests to `exp/eng/*/data/*log.jsonl`, which are tracked. My three GETs modified the deposited airfoil log; I restored it.
   - Archive the pilot logs read-only, for example with a hash in NUMBERS.md, and point the live services at an untracked log. Otherwise the deposited data keep changing, as round 1 already saw with the 354 vs 355 request counts.
6. **Exact hydraulics s₀.** `feasibility_all.py` (≈3.5 CPU-h by round-2 R1's estimate) has now been deferred twice. Running it removes the s₀ CI caveat and gives the conditioned R_max (≈16.7 bits) for Table 1.
7. **Comparison table (`tab:related`).** "Exact / Bayes reference ✓" for this work is generous: the references are greedy-experiment posterior agents, with exact Γ* only in airfoil and logic K ≤ 4. Use "◦", or rename the column "Bayes-posterior design reference". Otherwise the rows match the cited papers' own descriptions as far as I checked (BoxingGym, Gravity-Bench, CodeARC, QuestBench, EngDesign). Consider citing the LLM black-box query and guessing benchmarks that the companion P1 already cites (MastermindEval, LMRL-Gym, Bertolazzi et al. on 20 Questions), next to CodeARC for the logic family.
8. **Bibliography.**
   - `chen2025autobench`: arXiv v2 (29 May 2026) is retitled *Auto-Discovery-Bench: Diagnosing Structured State Tracking in Oracle-Guided Discovery*, and its author list changed (adds Zifeng Yuan and Qiran Zou; Lin precedes Anumasa). Cite v1 explicitly, or update.
   - `guo2024controlagent`: arXiv spells the name "Keivan", ControlBench spells it "Kevian"; the person is the same. Normalize to the author's preferred spelling.
9. **AI policy citation.** The AI contribution statement cites arXiv and COPE for "AI tools cannot be authors". TMLR's own LLM policy says it directly: "LLMs are not eligible for authorship". Quote TMLR. Also note that TMLR says "low-quality contributions … that appear to be largely LLM-generated will be closely examined". The paper's candid statement ("Most of the work … was carried out by agents of Claude") is the right response; keep it, and keep the human-verification sentence specific.
10. **Per-player budgets in the rules.** In token mode with a per-player K, the served rules still state the family K (e.g. "budget K = 16"), with a note to read `/state`. Since R_max is defined from the rules, render the player's K into the v2 rules (`/rules?token=`), or state the tier budgets in the rules.
11. **Table 1, hydraulics.** R_max = 17.3 uses the unconditioned support while the prior is conditioned; it is valid but conservative, which App. D says and Table 1 could footnote.
12. **Title.** The new title is accurate and descriptive. A reader searching for benchmarks might welcome "A Benchmark" in it (e.g. "Hidden-World Engineering Design: A Benchmark for How AI Agents Turn Experiments into Working Designs"). Optional.
13. **Figure 3 (`eng_summary`).** The legend says the ceiling line is red dashed, but in the logic and control panels it renders black dashed at screen resolution. Check the colours.
14. **Ethics.** "The harness's generic system prompt is not deposited (its hash is)." Say why: proprietary, or third-party. Otherwise the blindness audit cannot be fully replicated.

---

## 5. Status of all prior major issues (checked against the current text and code)

| # | Issue (round, report) | Status | Evidence in the current version |
|---|---|---|---|
| 1 | R1-M7 (round 1, theory): the engineering bound is not the T1+T3 bound; "information held fixed" | **Resolved** | Thm 3.2 + Eq. (1) R_max is the worst-case ceiling; the realized sum is "descriptive only"; §5 says "same channel and budget available, not information held fixed". |
| 2 | R3-M1 (round 1): L_used is not a bound | **Resolved** | As above. Rules v2 correct the served sentence; v1 is disclosed (I verified the diff). |
| 3 | R3-M2 (round 1): control world is continuous, outside finite-set theory/Lean | **Resolved** | Prop. A.2 (measurable Θ, countable O), marked "paper proof, not Lean". |
| 4 | R3-M3 (round 1): answer keys not secret | **Resolved** | Keys published; commit–reveal implemented. **I verified it end to end (MATCH/MATCH, tamper → MISMATCH).** |
| 5 | R2-M5 (round 1): unit of analysis / clustering | **Resolved** | Instance-level sign test, co-primary with and without airfoil; floor stated; t and sign-flip intervals; McNemar descriptive. |
| 6 | R2-M6 (round 1): blindness and tool restrictions unverifiable; model unspecified | **Mostly resolved** | Transcripts and audit deposited; model id given; skills timing evidence cited. Residual: system prompt not deposited (OPTIONAL 14). |
| 7 | R2-M7 (round 1): A–B gap read as "price of computation" | **Resolved** | Premise stated (§5, §9). P1 `sec_computation.tex` l.42 uses the same hedge (cross-paper consistency fixed). |
| 8 | R2-M8 (round 1): reference agents and s₀ bias | **Mostly resolved** | Direction of bias and structural advantages stated; control continuous check done. Residual: hydraulics exact s₀ not run (OPTIONAL 6). |
| 9 | R4-M10 (round 1): AI authorship | **Resolved for submission build only** | `main_submission` has the sole human author and an AI contribution statement; `main.pdf` keeps AI authors (author's decision). It must not be linked during review (M1). |
| 10 | P2-R1-M1 (round 2): hydraulics wrong prior; heuristic Bayes design | **Resolved in the main text; stale in App. D** | `decomp_exact.py`, §6.3 and Table 4 are correct. App. D's last paragraph retains the superseded values and the wrong footnote-b sentence (**M7a**). §6.3 overstates "all 163,800 worlds" (**M7b**). |
| 11 | P2-R1-M2 (round 2): decomposition inconsistent, no uncertainty | **Resolved** | Eq. (3), posterior-expected throughout; bootstrap CIs; luck term with Poisson-binomial check. I recomputed every Table 4 log-ratio. |
| 12 | P2-R1-M3 (round 2): equivalence without margin | **Resolved** | "No detectable difference"; Newcombe CIs (I reproduced all four); non-inferiority at 15 pp, not 10 pp. |
| 13 | P2-R1-M4 (round 2): computation and effort under-measured | **Resolved as far as data allow; new error introduced** | Table `tab:effort` and the cost paragraph are good, but the per-minute statement is false in hydraulics (**M3**), plus small range errors. |
| 14 | P2-R1-M5 (round 2): airfoil in headline; feedback channel | **Resolved** | Co-primary without airfoil; airfoil secondary everywhere; feedback channel quantified; `withhold` mode exists (OPTIONAL 4). |
| 15 | P2-R1-M6 (round 2): control s₀ "bound" | **Resolved** | §4.4: "sampling interval … not a bound on restriction bias"; continuous search; sensitivity line. |
| 16 | P2-R2-M1 (round 2): XFOIL rebuild broken | **Resolved; verified** | Fresh-clone build: SHA-256 `8961a814…` identical; 579/579 points; 48 s; `XfoilError` in `sim.py`. |
| 17 | P2-R2-M2 (round 2): no licence | **Not resolved** (author decision pending) | "To be stated at release; none granted before then"; no LICENSE (**M8**). |
| 18 | P2-R2-M3 (round 2): unauthenticated players | **Resolved; verified** | `refauth.py`; 19/19 checks of my own plus `test_referees_r2.sh` all pass; pilot limitation disclosed in §4.1. |
| 19 | P2-R2-M4 (round 2): saturation; inactive ceiling | **Partly resolved** | Reference ladders in all families, exact Γ*_K in airfoil, tiers defined. No AI results on tiers (disclosed). The noisy tier is not servable (**M5**). Binding claims overstated (**M4**). The ceiling binds only in logic, which is stated. |
| 20 | P2-R2-M5 (round 2): fresh-seed protocol fragile | **Resolved for generation; new gap in analysis** | The protocol works as described (verified). Analysis of a fresh set silently uses the pilot key and overwrites pilot outputs (**M6**). |
| 21 | P2-R3-M1 (round 2): ceiling vacuous at evaluated budgets | **Partly resolved** | Reframed as a guarantee and test (abstract, §3); binding budgets defined. No AI runs at binding budgets; overstatements (**M4**). |
| 22 | P2-R3-M2 (round 2): saturation / headroom | **Partly resolved** | As in row 19; Limitations and Conclusion say so honestly. |
| 23 | P2-R3-M3 (round 2): novelty vs interactive-discovery benchmarks | **Resolved** | §2 rewrite + Table 2; **all 13 new citations verified** (§6); BoxingGym characterization corrected. |
| 24 | P2-R3-M4 (round 2): luck mixed into conversion | **Resolved** | Separate luck term; hydraulics conversion 0.42 (CI 0.26–0.63) vs acquisition 0.73. |
| 25 | P2-R3-M5 (round 2): narrow evaluation; conflict of interest; no sandbox | **Partly resolved (disclosure only)** | §9 and Ethics state one model, same-family design and calibration, instruction-plus-audit; the release recommends a sandbox. Cannot be fixed without new runs; acceptable for TMLR as a disclosed limitation. |
| 26 | P2-R3-M6 (round 2): release not citable or licensable | **Partly resolved** | URL, datasheet, maintenance, XFOIL provenance and history purge disclosed. No licence and no DOI snapshot yet (**M8**); the URL de-anonymizes (**M1**). |
| 27 | P2-R3-M7 (round 2): venue fit and title | **Title resolved; venue compliance not** | Descriptive title adopted; TMLR targeted. The submission build is not anonymized and not in the TMLR style (**M1**); length grew (**M9**). |

---

## 6. Citation verification (round 3)

All 13 new related-work references resolve on arXiv, and titles and authors match `refs.bib`:

| Benchmark | arXiv | Verification and notes |
|---|---|---|
| PhysGym | 2507.15550 | Venue verified: NeurIPS 2025 D&B proceedings page and bibtex; DOI 10.52202/085713-1556 resolves at ACM DL and proceedings.com. |
| SciGym | 2507.02083 | Venue verified: NeurIPS 2025 D&B proceedings page. |
| QuestBench | 2503.22674 | Venue verified: NeurIPS 2025 D&B proceedings page. |
| Gravity-Bench-v1 | 2501.18411 | Venue verified: arXiv comment "Accepted at ICML 2025". |
| NewtonBench | 2510.07172 | Venue verified: ICLR 2026 poster and proceedings PDF. |
| BED-LLM | 2508.21184 | Venue verified: ICLR 2026 poster. |
| CodeARC | 2503.23145 | Venue verified: COLM 2025 proceedings and accepted-papers list. |
| ARC-AGI-3 | 2603.24621 | Authored by the ARC Prize Foundation, as the bib entry says. |
| Auto-Bench | 2502.15224 | Real, but v2 is retitled and its author list changed (OPTIONAL 8). |
| ControlAgent | 2410.19811 | Real. |
| ControlBench | 2404.03647 | Real. |
| FEABench | 2504.06260 | Real. |
| EngDesign | 2509.16204 | Real. |

No fabricated references were found.

---

## 7. Strengths

1. **The artefact reproduces.** I re-ran the three things a benchmark user would do first, in fresh clones, and all work as described:
   - build the simulator: XFOIL byte-identical in under a minute;
   - stand up an authenticated referee and play: 19/19 checks plus the full four-family referee suite;
   - make, serve and verify a private task set: commit, generate, reveal and verify all MATCH, with tampering detected.
   Few benchmark papers can say this.
2. **The task template is specified precisely.** The prior is exact, channels are quantized, the simulator is in the rules, success is binary on the true world, and rules contain no examples. Together these make s₀, R_max, Γ*_K and the posterior split computable. The comparison table makes this position clear against 9 benchmarks.
3. **Honest statistics after correction.** The instance-level test at its floor is labelled as such; there is no equivalence claim; the luck term is separated and checked; post-hoc status is disclosed; airfoil is secondary with a quantified feedback channel. The round-2 corrections changed a headline conclusion ("both steps about equally" → "mainly acquisition"), and the paper reports the change rather than hiding it (though the history narration should now go, M2).
4. **Exact or bracketed attainable control.** Exact Γ*_K in airfoil (Bayes-optimal decision trees) and Γ*₄ ∈ [3.97, 4] in logic are a real methodological contribution. They let efficiency be measured against an optimum rather than a reference.
5. **The release design is sound.** It has:
   - rules versioning with a byte-identical v1;
   - an opt-in authenticated mode that leaves pilot logs replayable;
   - a commitment that binds the git commit, with an optional beacon;
   - an anti-seed-shopping rule;
   - feasibility-conditioned fresh airfoil sets;
   - a datasheet.
6. **Transparency about AI involvement and conflict of interest.** The submission build follows the venue's policy, and the same-model-family conflict is stated in Limitations, Ethics and the Datasheet.

---

## Final answer

**Recommendation: Minor revision.** The science and the release artefact are sound and reproduce. The remaining items are packaging, consistency and scope fixes, and none needs new model runs.

**MUST-FIX (one line each)**
1. Make `main_submission` TMLR-compliant: `tmlr.sty`, anonymized; no name, affiliation, Saisho.ai, GitHub URL or "Kyriacou 2026a/b" self-citations; anonymized code and P1 supplement; do not link `main.pdf`.
2. Remove all review-history narration ("round-1/round-2", "this revision", "in response to review", the "Correction of the round-1 hydraulics split" paragraph), about 15 sites listed in M2.
3. Correct the false cost claim "per minute A delivered more in every family" (hydraulics: B 0.40 > A 0.36) in §6.2 and §7, and the "2.5–90 min" and "2.2 vs 0.5 M" ranges.
4. Correct the ceiling and attainability overstatements: logic is within 0.03 bits only at K ≤ 4, not "at the binding budgets"; "within 0.01" is wrong; airfoil K = 1 is not a binding or certificate budget; decision-greedy optimality at K = 2 is not established.
5. Implement noisy logic and K > 16 in the referee, or stop claiming that every tier is "served by the released referees".
6. Fix or scope the analysis tooling: logic and airfoil `analyze.py` and `analyze_r2.py` analyse fresh logs against the pilot key and overwrite tracked pilot outputs and figures.
7. Delete or replace stale text: App. D footnote-b sentence and superseded posterior values; §6.3 "all 163,800 worlds"; App. A logic s₀ wording; "Holm" in the contribution table; the hydraulics reference 58/60 vs 59/60.
8. Decide the code and data licence and add `LICENSE` (plus a DOI plan), or drop the "reusable release" claim.
9. Cut the main body from about 27 pp to about 20 pp, using the concrete moves in M9 (release protocol, certificate and principles, validation and s₀ details, airfoil feedback, related-work prose to appendices or README).
