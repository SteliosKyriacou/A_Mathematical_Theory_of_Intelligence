# Round 3 (final) report on P1, *A Mathematical Theory of Intelligence*: Lean fidelity, novelty and attribution, editorial readiness

Referee role: formal verification (Lean 4/Mathlib) and JMLR Action Editor.
Material examined: `papers/p1_theory/*.tex`, `refs.bib`, `main.pdf` (38 pp), `main_submission.pdf` (39 pp), `scripts/value_bits.py` with `scripts/out/value_bits.json`, `lean/MTI` (HEAD `d9a4409`), `lean/REPORT.md`, `lean/axioms_output.txt`, the round-1 and round-2 reports and both response letters.

## 0. What I re-ran and checked myself

- **Build.** `lake build` finished with "Build completed successfully (18503 jobs)". The only warnings are cosmetic and all in `Round2.lean`: an unused `[Fintype Y]` in `input_output_sharp`, a deprecated `if_neg` at l.144, and `show` used where `change` is meant at l.179.
- **Axiom audit.** `lake env lean Axioms.lean` prints 87 `#print axioms` lines, the same set as the `Axioms.lean` file. Every theorem depends on `[propext, Classical.choice, Quot.sound]` or a subset; three circuit lemmas use subsets. The output is byte-identical to the committed `lean/axioms_output.txt`.
- **Forbidden constructs.** `grep -E "sorry|admit|^\s*axiom|native_decide|unsafe|implemented_by|@[extern|opaque"` over `MTI/*.lean` and `*.lean` finds nothing. `card_realizable` (= 238) is proved by kernel `decide`, as claimed.
- **File:line map.** I checked all 75 file:line references in Table `tab:leanmap` (App. B) against the sources programmatically: 75 of 75 point to a `theorem`, `lemma` or `def` with the stated name.
- **`Budget.lean` and `Round2.lean`, statement by statement** (§2 below). I read every statement and compared it with the paper's claim.
- **Theorem 24 and Proposition 25.** I re-derived all parts of the paper proofs by hand: (i)–(iv), the rounding integral, the bound g(Y) ≥ c_k·min(1,Y), the binomial ratio identity in (b), and the numbers in (c): V(10/9) = 0.9111, R = 0.152 bits, Γ\* = 0.0177 bits. I also matched the numerical claims of §5 against `value_bits.json`: 2,973 systems; 14,865 channel checks with 0 violations and maximum excess 8.8e-11; corner test 838 + 2,120 = 2,958 non-borderline cases; 11,889 deterministic checks with 12 strict gaps.
- **Citations verified on the web** (primary PDF, publisher page or dblp):

| citation | what I checked | result |
|---|---|---|
| Saeidian–Cervia–Oechtering–Skoglund, ITW 2021 | DOI 10.1109/ITW48936.2021.9611424, pp. 1–6 | correct. "Theorem 6" is the theorem number in the arXiv full version (arXiv:2105.01033). It gives D_min = 1 − (π̃_[k] + (e^γ−k)π_[k+1]) for every prior, which supports Prop. 25(a). |
| Wu–Wagner–Suh, CNS 2020 | DOI 10.1109/CNS48642.2020.9162276; full text via NSF PAR 10237298 | the bibliographic data are correct. The paper's description is **incomplete**; see MUST-FIX 1. |
| Cornuéjols–Fisher–Nemhauser, Mgmt Sci 23(8):789–810, 1977 | publisher abstract | correct: the relative error of the greedy heuristic and of the LP/Lagrangian dual bound is ≤ ((K−1)/K)^K, so greedy ≥ (1−(1−1/K)^K)·LP, as used. |
| Nemhauser–Wolsey–Fisher 1978 | bibliographic data | correct. |
| Rosas–Mediano–Gastpar, ITW 2020 (held 2021) | DOI 10.1109/ITW46852.2021.9457579, pp. 1–5; arXiv 2010.07382 | correct. The paper notes the "remarkable similarity" of stochastic complexity and maximal leakage and proves L(φ→Y) = log Z under full support, which supports the attribution. |
| Köpf–Smith, CSF 2010 | DOI 10.1109/CSF.2010.11, pp. 44–56 | correct. |
| Chen–Guntuboyina–Zhang, JMLR 17(218), 2016 | text of the JMLR PDF | correct: Theorem 2, with inequality (5) as the KL special case ("generalized Fano"); Gushchin 2003 is credited there for the data-processing proof. |
| Han–Verdú, IEEE TIT 40(4):1247–1251, 1994 | bibliographic data | correct. |

---

## 1. Summary

P1 now presents itself accurately. It is a careful restatement, with attribution, of known quantitative-information-flow (QIF) bounds: the "miracle" theorem Γ ≤ R, multiplicative g-leakage as attainable control Γ\*, maximal leakage and the Shtarkov sum, and adaptive composition. To these it adds:

- an evaluation vocabulary (ε, κ, the acquisition–conversion split);
- small extensions;
- a cleanly reported Lean formalization;
- exactly solvable Wordle instances;
- a well-posed open problem on pricing computation;
- one new standalone section (§5, Theorem 24 / Proposition 25), the value of r worst-case bits for a fixed goal.

**Correctness.** All mathematics I checked is correct, including the new §5. The Lean development builds cleanly, uses no non-standard axioms, and the file:line map is exact.

**Lean claims.** The "machine-checked"/"not machine-checked" lists in §7 are, with one exception, exact. The exception: the K₄ item claims the whole instance of Prop. 25(b), but Lean covers only *deterministic* two-outcome experiments. The abstract's enumeration of the paper-proof parts is also incomplete.

**Main editorial problems.**

1. **Novelty of §5 is overstated.** Wu, Wagner and Suh (CNS 2020) already contains:
   - the recommendation-form LP with auxiliary column-maximum variables;
   - the deterministic scheme induced by a subset of outputs, i.e. a "menu";
   - a greedy subset algorithm with a submodularity (Nemhauser–Wolsey–Fisher) guarantee.

   The "revelation principle" is the standard post-processing (data-processing) property of maximal leakage. The intro's list of what is new must shrink accordingly. What genuinely remains new is modest but real:
   - the fixed-goal reading;
   - the one-point corner test;
   - the tight LP-versus-menu constant c_k, obtained by transferring CFN's LP bound, together with the extension to stochastic channels with ≤ k outputs;
   - the hidden-set family and the K₄ gap showing that the best budget-r experiment can need noise.
2. **Length.** The submission version is 39 pp. JMLR counts appendices; references take about 5.3 pp.
3. **Title-page and reproducibility compliance.** There is no e-mail or postal address, and the "one public repository" is never identified by URL.
4. **Authorship consistency.** Since commit `d9a4409` the companion citations list only the human author. That matches the submission build, but not the multi-author `main.pdf` build, and it contradicts the round-2 response letter (R3-M6.5).
5. **Small regressions.** Revision-history wording ("previous version") is back in the responsibility statement.

None of these requires new mathematics.

## 2. Recommendation: **Minor revision** (ready to submit once the must-fix items are done)

Justification:

- Every prior major issue that concerns correctness, attribution of the pre-existing results, scope and Lean fidelity is genuinely resolved in the text (table in §5).
- The new theorem is correct, honestly scoped ("not a coding theorem") and partly machine-checked.
- The remaining must-fix items are textual: one attribution recalibration, two precision fixes on machine-checking claims, compliance items and length.

As editor I must also record a risk that is not a defect. With the corrected attribution, the paper's new mathematical content is thin by JMLR standards: §5 is largely an assembly of Wu–Wagner–Suh, Saeidian et al. and CFN under a new reading. The paper's value lies in the synthesis, the evaluation vocabulary, the exact instances, the open problem and the formalization. Two choices will make external reviewers judge it more harshly than its content deserves:

- the title (O1);
- burying the "main result" at Theorem 24 on p. 16 (O2).

---

## 3. MUST-FIX issues

**1. Attribution of §5 to Wu–Wagner–Suh (2020) is incomplete, and the "new" list is overstated.**
Locations: `sec_intro.tex:20` ("its formulation as the value of revealable information for a goal, the revelation principle that connects these, the corner test and the deterministic–noisy gap are new"); `sec_value.tex:37` ("Prior work and what is new"); contribution item 1 (`sec_intro.tex:25`); abstract ("Our main result …").

From the full text (NSF PAR 10237298), Wu–Wagner–Suh already have:
- (a) the LP over channels P(y|x) with auxiliary variables q_y ≥ p_xy, exactly the "introduce y(a) ≥ x(a|θ)" step in the proof of Thm 24(i), together with convexity of C\*(L);
- (b) Definition 8, "the deterministic protection scheme induced by the subset S" (each x is mapped to its best y ∈ S), which is the paper's menu;
- (c) a greedy algorithm over subsets, with f(A) proved submodular (their Lemma 7) and bounded by Nemhauser–Wolsey–Fisher Thm 4.1;
- (d) the result that the whole curve follows from the LP at ≤ min(|X|,|Y|) points.

Their cost c(x,y) is −S(θ,a), with outputs taken to be actions, so the recommendation form is their standing formulation. The reduction from arbitrary O to recommendation channels is the post-processing inequality for maximal leakage (Issa–Wagner–Kamath 2020), which is already in the bibliography.

*Fix:*
- In `sec_value.tex:37` credit Wu et al. for (a)–(c) explicitly. Example wording: "the LP with column-maximum variables, its convexity, the deterministic scheme induced by a subset of outputs (our menus) and a greedy subset heuristic with a submodularity guarantee are in Wu et al. (2020); that post-processing does not increase Λ is the data-processing property of maximal leakage (Issa et al. 2020)".
- Remove "the revelation principle" from the intro's list of what is new (`sec_intro.tex:20`), or call it "standard".
- State what is new precisely:
  - the reading of V as the fixed-goal value of revealable information;
  - the corner test (iii);
  - that the LP relaxation of the k-location problem *equals* V(k), so CFN's constant gives D(k) ≥ c_k V(k) against the randomized optimum (Wu et al. compare greedy only with the best deterministic scheme);
  - that stochastic channels with ≤ k outputs are no better than menus;
  - the tight family (b) and the K₄ gap.
- Adjust contribution item 1 and the abstract's "Our main result" sentence to the same calibration. Example: "Our main new result assembles … into …"; or keep "main result" and add "building on Wu et al. (2020) and Cornuéjols et al. (1977)".

**2. The K₄ claim in §7 overstates what Lean proves.**
Location: `sec_formal.tex:6` ("… and the $K_4$ instance ($n=4$, $k=2$) of Proposition 25(b)").

`subset_gap` (Budget.lean:285) proves:
- the noisy probe facts: Σ = 1, Λ = 2, s₀ = 1/2, s\* = 1;
- `bayesValue … (detCh f) ≤ 5/6` for **deterministic** f with |image| ≤ 2.

Prop. 25(b) claims the bound for *every* experiment with at most k outcomes. The step from deterministic to stochastic (a channel with ≤ k outputs is a row-wise mixture of deterministic ones, and s\* is convex in P) appears in neither the checked list nor the not-checked list. Likewise `det_channel_menu` proves only the direction "deterministic channel ≤ some menu"; the converse realization (menu ⇒ deterministic channel) is on paper. `lean/REPORT.md:28` already states this correctly ("every deterministic channel with ≤ 2 outputs"). The round-2 response letter ("every 2-outcome experiment has s\* ≤ 5/6. The claim is machine-checked") overstated it.

*Fix:*
- Change the item to "the $K_4$ instance of Proposition 25(b) for deterministic two-outcome experiments".
- Add to the not-checked list: "in (iv), the extension from deterministic to stochastic channels with at most $k$ outputs (convexity of $s^*$) and the realization of a menu by a deterministic channel".
- In App. B deviation 8 add one clause to the same effect.

**3. The abstract's list of paper-proof parts is incomplete for the main theorem.**
Location: `main.tex:84` ("The finite-set statements listed in the paper are machine-checked in Lean 4; the measurable-space extension, a Fano-type bound, the statistical certificate and the complexity and rounding statements have paper proofs.").

The enumeration omits finite-set statements of Theorem 24 that are *not* checked:
- the LP form;
- piecewise linearity;
- monotonicity of V(L)/L;
- V(1) = s₀ and saturation;
- the corner test (iii), which the abstract advertises in the previous sentence;
- the stochastic part of (iv);
- Prop. 25(b) in general, and (c).

A reader will infer that the corner test is machine-checked.

*Fix (either):*
- (a) Replace the enumeration with "Section 7 lists exactly which statements are machine-checked: the main bounds, the revelation principle and upper bound of the new theorem, and the Wordle ceilings; the rest, including the corner test, the measurable-space extension, a Fano-type bound and the statistical certificate, have paper proofs"; or
- (b) Append "and most of the fixed-goal theorem beyond its revelation principle and upper bound".

**4. Companion-paper citations are inconsistent with the bylines of the build in which they appear, and the round-2 response letter no longer describes the text.**
Locations: `refs.bib:1111–1123` (`companionP2`, `companionP3`: `author = {Kyriacou, Stylianos}` since commit `d9a4409`); `main.tex` non-submission author block (human author plus three Claude roles); P2's `main.tex` (human author plus five Claude roles) and P2's `refs.bib` entry for P1 (sole author).

My judgement:
- In `main_submission.pdf` everything is consistent: sole human author on all three papers, AI contributions in the statement.
- In `main.pdf` it is not. P1 lists Claude agents as its own authors but cites P2 as sole-authored, while P2's own main build lists Claude agents; P2 cites P1 the same way.
- The round-2 response (R3-M6.5) says P1's bibliography lists "Kyriacou, Stylianos and Claude (Anthropic) agents". The current text says the opposite.

*Fix:* pick one rule and apply it symmetrically. The cleanest is to make the bibliography follow the build: in `main.tex`, choose between two bib keys under `\ifsubmission` (e.g. `companionP2` vs `companionP2ai`), or use `\ifsubmission` inside a `note`/`author` macro. Apply the same switch in P2. Correct the record in the cover letter or response.

Editorially, I also advise that only `main_submission.pdf` circulate publicly while the paper is under review. JMLR treats the author list at submission as final. The paper's own AI Contribution Statement cites arXiv, COPE and TMLR policies that forbid AI authors, so `main.pdf` could not be posted to arXiv as it stands. Two public bylines for one work would invite an authorship query. This is the author's decision, but it must be disclosed in the cover letter.

**5. JMLR title-page requirements are not met.**
Location: `main.tex:60–62` (author block, both builds).

JMLR's author information requires the title page to contain "complete name, post and e-mail address of the corresponding author". Only "Saisho.ai, Palo Alto, CA, USA" is given; the round-2 response deferred this to the author. The other requirements are already met: running title ≤ 50 characters (37) and five keywords.

*Fix:* add `\email{…}` and a full postal address in `main.tex` (at least in the submission build).

**6. The code repository is never identified.**
Locations: `sec_repro.tex:4` ("All proofs, code and outputs are in one public repository"); `sec_formal.tex`, `sec_examples.tex:4`, App. B and `NUMBERS.md` references by path only.

There is no URL, DOI or archive anywhere in the paper (`grep http|github|zenodo` finds only the comment in `main.tex:3`). All machine-checking and reproducibility claims depend on this artefact.

*Fix:* give a URL plus a commit hash or tag (or a Zenodo DOI). Alternatively, if it cannot be public yet, state that the archive is supplied as supplementary material and include it in the upload. Update `lean/REPORT.md` and the cover letter accordingly.

**7. Length: 39 pp (submission) exceeds JMLR's 35-page threshold.**
Locations: whole paper. Page map of `main_submission.pdf`:

| section | pages |
|---|---|
| §1–2 | 1–5 |
| §3 | 5–9 |
| §4 | 9–16 |
| §5 | 16–18 |
| §6 | 18–20 |
| §7 | 20–21 |
| §8 | 21–23 |
| §9 + statements | 23–27 (p. 27 about half empty around the contribution table) |
| App. A | 28–31 |
| App. B | 31–33 |
| App. C | 33 |
| references (86 entries) | 34–39 |

JMLR says papers over 35 pp (appendices included) "will take a longer time to review and may be rejected if an AE and reviewers cannot be found". Given the novelty risk noted in §2, the paper should not add this handicap.

*Fix:* cut at least 4 pp without losing results. Concrete plan:

| cut | how | saving |
|---|---|---|
| (a) App. B | Move the Lean map table and deviations to supplementary material (they are duplicated in `lean/REPORT.md`). Keep in §7 a 6-line paragraph: theorem count, axioms, the two lists, a pointer. | ≈ 2.0 pp |
| (b) App. C | Move the synthetic checks to the supplement. Keep the two numbers used in the text (median κ ≈ 4%; 34% with Γ\* = 0) with a pointer. | ≈ 0.6 pp |
| (c) §8 | Keep Def. 26, the "what Δ_T does not price" paragraph (shortened), Remark 27 and Open Problem 1. Compress Examples 1–3 to one paragraph stating the three results, with proofs in the supplement. | ≈ 1.0 pp |
| (d) References | Prune decorative entries that carry no claim. Candidates: Shannon 1956 "bandwagon"; Legg–Hutter; Kelly/Barron (keep one); Touchette ×2 (keep one); Conant–Ashby; Tatikonda–Mitter; Klyubin; Tishby ×2 (keep the IB); Kuhn can stay. Each removal saves about 2 lines. | ≈ 0.7 pp |
| (e) Contribution table | Set it as a paragraph or a `table*` placed at the top of a page, which removes the half-empty p. 27. Merge the Ethics/AI-use paragraph into the AI Contribution Statement; the two currently repeat each other. | ≈ 0.6 pp |
| (f) §6.2 | Duplicates §4.5 (the 2.49-bit example) almost verbatim. Delete §6.2 and keep one sentence in §6. | ≈ 0.3 pp |

Total ≈ 5 pp, i.e. 34 pp for the submission build.

**8. Revision-history wording is back (regression of R4-M11 / round-2 R3 minor 3).**
Location: `sec_contrib.tex:13` ("those of the previous version were checked line by line by an independent AI reviewer instance; those of Section 5 are new and were checked numerically").

Besides exposing the revision history, the sentence tells the reader that the proofs of the paper's *main* result were checked only numerically, which undercuts it.

*Fix:* replace with a version-neutral statement, e.g. "the paper proofs are given in full in Appendix A; those of Section 5 are in addition checked numerically on 2,973 random systems (`scripts/value_bits.py`), and their key steps are machine-checked (Section 7)". I have hand-checked them in this round and found them correct.

---

## 4. OPTIONAL issues (recommended, not blocking)

**O1. Title (strongly recommended).** The text itself says "the title should be read with this scope" (`sec_intro.tex:15`); a title that needs a disclaimer is the wrong title. After the attribution corrections, the paper's content is "information-theoretic ceilings and certificates for evaluating agents, with a fixed-goal value of maximal leakage". The human author has twice declined a change, which is his prerogative, and the abstract's first sentence now carries the scope. I still expect the title to be the single largest cause of a negative first reaction or desk rejection. Two minimal options:
- add a subtitle, e.g. "…: No Control without Information, and What r Worst-Case Bits Buy for a Goal";
- move the scope sentence into the abstract's first line and drop the epigraph.

**O2. Put the main result where readers look.** Theorem 24 appears on p. 16, after 15 pages of known material. Possible moves:
- §5 directly after Theorem 8, before the tightness and chain-rule material;
- or a one-paragraph preview of Thm 24 (with the K₄ example) at the end of §1.

**O3. Abstract wording.**
- "so they can lose a factor $1-(1-2^{-r})^{2^r}$, no more" reads as if they lose that fraction. Write "so they retain at least a fraction $1-(1-2^{-r})^{2^r}$ of the optimum, and this constant is tight".
- The abstract is long (≈ 300 words); cutting the extensions list to one clause would help.

**O4. Theorem 24(ii).** The saturation point min(|A|,|Θ|) can be sharpened to |a\*(Θ)| (the number of distinct full-information optimal actions), which the proof already shows. "V nondecreasing" is neither on the checked nor on the not-checked list (trivial, but the lists claim to be exact). The same holds for the partition attainment in Prop. 25(a) for integer L, and for V(L) = 1 when L > M.

**O5. Saeidian et al. pin-cite.** "Theorem 6" is the numbering of the arXiv full version. Cite "(arXiv full version, Theorem 6)" or check the ITW numbering.

**O6. Lean hygiene.**
- Remove the unused `[Fintype Y]` from `input_output_sharp`; replace the deprecated `if_neg` at Round2.lean:144 as the linter suggests; use `change` at Round2.lean:179.
- Rename `Round2.lean`, a revision-history name inside a published artefact, to something descriptive (`Additions.lean`, `Certificates.lean`). Update §7, App. B, README and REPORT. Its docstring also says "due to the round-2 formal-verification referee"; consider rewording it to "suggested during review".

**O7. Optional Lean extensions that would shorten the not-checked list:**
- (a) the stochastic ≤ k-output step of Thm 24(iv) (convexity of `bayesValue` in P plus decomposition into deterministic rows), about 60 lines;
- (b) the corner test (iii) stated for recommendation channels: if some x has Λ(x) ≤ L_c and recValue = s_full, then for each L ∈ [1, L_c] the mixture with a blind channel attains L·s₀. This follows from `budget_mix` and a blind recommendation channel;
- (c) the randomized Wordle ceiling (round-2 R2 minor 9).

**O8. Statement duplication.** The Ethics statement and the AI Contribution Statement both describe AI use; merge them (see 7(e)). In the main build the footnote omits the model identifier that P2's footnote gives; align the two.

**O9. Companion numbers.** §8 now quotes P2's 40/80 → 73/80. That matches P2's current text (abstract, §1, §results) and is correctly hedged ("computation was not controlled"). §9.2, however, says the companions are described "without relying on their results". Either drop the numbers in §8 or soften §9.2 to "without relying on their results for any claim of this paper".

**O10. `sec_formal.tex:3`** lists `Circuit.lean` among "the development" while saying it is not used by P1. Keep the explicit 87 = 79 + 8 split (acceptable), but make sure "87" does not appear alone in the cover letter.

---

## 5. Status of all prior major issues (verified against the current text, not the response letters)

Round 1 (combined manuscript; P2/P3-only items marked N/A for P1):

| issue | content | status in P1 | evidence |
|---|---|---|---|
| R1-M1 | Open problem ill-posed (sup over goals) | **Resolved** | Def. 26 fixes the goal; Remark 27 (echo) shows the goal-uniform version is trivial; Open Problem 1(ii) asks for classes excluding goals that compute the channel |
| R1-M2 / R4-M5 | η = Γ/R as a measure of intelligence | **Resolved** | η removed; ε = Γ/Γ\*, κ, "ceiling ratio" reported only as a ratio; "we identify no single number with intelligence" (`sec_intro.tex:15`) |
| R1-M3 | Certificate bits vs Shannon/storage bits | **Resolved** | "worst-case bits" throughout; Shannon counterpart d(s‖s₀) and §6.3 |
| R1-M4 | Innate vs learned only relative to the reference prior | **Resolved** | §4.5 states it; the hierarchical-prior example is consistent with θ∼π |
| R1-M5 | Scope | **Resolved** | Scope paragraph; measurable spaces only for T1; sequential scope sentence corrected, with counterexample |
| R1-M6 / R3-M4 | "All theorems proved in Lean" overclaim | **Resolved, with two residual precision items** | Exact lists in §7. Residual: K₄ item (MUST-FIX 2) and abstract enumeration (MUST-FIX 3) |
| R1-M7, R3-M1/M2/M3, R2 (all) | Engineering tasks, answer keys, empirical claims | N/A (moved to P2) | P1 makes no empirical claim; §8 quotes one hedged P2 number (O9) |
| R1-M8 / R4-M2 | Shannon analogy asserted | **Resolved** | "How far the Shannon analogy goes" paragraph; "structural only" caption; bandwagon caveat |
| R4-M1 | Title and framing overclaim | **Partly resolved** | Framing fixed (abstract's first sentence, "We borrow this move"); title unchanged by author decision (O1) |
| R4-M3 | Known results presented as contributions | **Resolved** for §§3–4 | Headers say *known*; name map; contributions list split |
| R4-M4 | Value-of-information / control literature missing | **Resolved** | §2, "Value of information" and "Information and control" paragraphs |
| R4-M6, M8, M9 | Wordle forensics, NYT and Kaggle data | N/A (moved to P3) | P1 uses only the public answer and guess lists with hashes |
| R4-M7 | Contamination literature | **Resolved** | §9.1 "Relation to existing tests" (Oren et al.), probes condensed |
| R4-M10 | Authorship / AI statement | **Resolved for the submission build; partly for the main build** | Submission build: sole author plus AI Contribution Statement (TMLR, COPE, arXiv quoted). Main build: companion-citation inconsistency (MUST-FIX 4) |
| R4-M11 | Length, scope, revision artefacts | **Partly resolved / regressed** | Verbatim Lean removed, but 39 pp (MUST-FIX 7); "previous version" wording returns (MUST-FIX 8) |

Round 2 (P1):

| issue | content | status | evidence |
|---|---|---|---|
| R1-M1 / R3-M1 | Γ\* = multiplicative g-leakage; Thm 8 known | **Resolved** | Thm 8 header "known, Alvim et al. 2012, Def. 3.3, Thms 4.1, 5.1"; `sec_model.tex:64`; §2 name map |
| R1-M2 | Sequential scope sentence false | **Resolved** | `sec_theorems.tex:102`, with the coin-copy counterexample and the Kuhn citation |
| R1-M3 | 2.49-bit example violated θ∼π | **Resolved** | Hierarchical prior θ = (L,w); "certifies at least"; R = log₂C(12972,2315) ≈ 8,771 bits; i.i.d. caveat |
| R1-M4 | Price of computation; hard-wired baseline; echo goal | **Resolved** | "price of using the observation"; uniform-agent split; Δ_{T,K}; Example 3 (any fraction); Open Problem 1(ii) reworded |
| R1-M5 | Input–output = T1 per goal | **Resolved** | Corollary 19 with the sharper intermediate bound; cyclic-shift attainment; Lean `input_output_sharp` (statement checked: per-goal sum ≤ Λ·Σ rowMax(avgWorld)) |
| R2-M1 / R3-M5 | Abstract regression on machine-checking | **Mostly resolved** | Abstract separates checked from paper-proof parts; conclusion says "finite-set statements listed in Section 7". Residual: enumeration incomplete for Thm 24 (MUST-FIX 3) |
| R2-M2 | Certificate covered only outside-input-after | **Resolved** | Lemma 14(b); `certificate_pre` (R:53): if B·Bm·s₀ < s and every Λ(P(·\|·,o')) ≤ Bm then Λ(P') > B. This is exactly (b) in multiplicative form, and the modelled channel may depend on o' |
| R3-M2 | CGZ Fano, Köpf–Basin, Rosas et al., calibration | **Resolved** | All cited and pin-cited; I verified CGZ Thm 2/(5) and Rosas et al.; Thm 12's added content stated |
| R3-M3 | Standalone contribution | **Resolved in substance; attribution incomplete** | §5 added and correct; Wu et al. prior art under-credited (MUST-FIX 1) |
| R3-M4 | Title / subtitle | **Not adopted** (author decision); alternative scope measures implemented | O1 |
| R3-M6 | Companion handling | **Partly resolved** | P3 numbers gone; Sec. 8 says "consistent with"; but the companion bylines are inconsistent in the main build and the response letter is now inaccurate (MUST-FIX 4); cover-letter disclosure still the author's action |
| R3-M7 | Authorship / JMLR compliance | **Partly resolved** | TMLR quote, specific responsibility statement, credit consistency, five keywords done; e-mail/postal address still missing (MUST-FIX 5) |

Round-2 Lean minors: all verified as done (`consistent_attains_solved`, 238 bound with `decide`, extended not-checked list, support-restriction note, sequential = T1 instance noted, descriptive labels, REPORT.md stale sentence removed, `control_le_revelation_log'`, `chain_rule_rounds'`). The exception is minor 9 (randomized Wordle ceiling), which was optional and is correctly on the not-checked list.

## 6. Lean fidelity of the new files (statement by statement)

`Budget.lean`:
- `revelation_garble_le`: Λ(K∘P) ≤ Λ(P) for stochastic K. It needs no normalization of P, which is stronger than the paper's claim. ✔
- `bayes_recommendation`: there is a recommendation channel x with row sums preserved, nonnegative if P is, Λ(x) ≤ Λ(P), and recValue x = s\*(P). Together with `recValue_le_bayesValue` this gives s\*(x) ≥ s\*(P), exactly Thm 24(i)'s first sentence. The LP form and attainment by compactness are on paper and listed as such. ✔
- `bayesValue_le_full`, `budget_value_le`: V ≤ min(L s₀, s_full), pointwise for every feasible channel; the supremum V is not defined in Lean (App. B deviation 8 says so). ✔
- `revelation_mix_le`, `budget_mix`: the mixing step. Concavity of V is assembled on paper, as stated. ✔
- `revelation_leak`, `ident_value`: for real 1 ≤ L ≤ |Θ|, an explicit stochastic channel with Λ = L attains L/|Θ|, and every nonnegative channel (any finite O) with Λ ≤ L has s\* ≤ L/|Θ|. This matches Prop. 25(a) on [1, M]; L > M and the partition variant are on paper and in neither list (O4). ✔
- `det_channel_menu`: one direction only, deterministic channel ⇒ decision rule with ≤ k values (MUST-FIX 2). ✔ as stated in the file.
- `subset_gap`: deterministic channels only (MUST-FIX 2); the menu bound is proved by `decide` over all subsets of Fin 4. ✔

`Round2.lean`:
- `control_le_revelation_log'`: hypothesis s > 0 only; s₀ > 0 derived. ✔
- `certificate_pre`: see the table above. ✔
- `chain_rule_rounds'`. ✔
- `consistent_attains_solved`: the number solved within t+1 guesses equals the number of distinct t-round histories, under "padded guess after each occurring history is consistent". ✔
- `no_four_green_one_yellow` (any word length), `card_realizable` = 238 by `decide`, `feedback_mem_realizable`, `wordle_ceiling_238` (Pr ≤ 238^t/M for deterministic strategies over arbitrary 5-character guesses). ✔
- `input_output_sharp`. ✔

No informal statement is contradicted by its Lean counterpart, and no Lean statement is vacuous: hypotheses are satisfiable and the witnesses in `ident_value` and `subset_gap` are explicit.

## 7. Strengths

1. **Correct mathematics with minimal hypotheses.** Every proof I checked, including all of §5, is right. The rounding argument in Thm 24(iv) is clean, and the hidden-set family gives a tight constant.
2. **A model formalization report.** The build is clean; the axiom audit is reproducible and byte-identical to the committed output; the file:line map was 75/75 correct; the lists of what is and is not checked are exact up to MUST-FIX 2; App. B lists the deviations honestly (non-anticipation, `[Nonempty O]` vs B_t ≥ 0, x/0 = 0).
3. **Exemplary attribution for §§2–4.** "Known" headers with pin-cites, a name map, and a "What is and is not new" paragraph far above the norm. MUST-FIX 1 asks only that §5 meet the same standard.
4. **A useful fixed-goal complement to the miracle theorem.** The corner test and the K₄/hidden-set gap give an evaluator a concrete diagnostic: whether the goal-uniform ceiling is meaningful for the task's goal, and whether a budget-r experiment must be noisy.
5. **Scope discipline.** Reference-prior accounting, worst-case vs Shannon bits, the certificate's sampling assumptions, prior mismatch, stateful agents, and an honest "not a coding theorem".
6. **Exactly solvable instances** (Wordle: 150/2315, attained, with ρ_t = 1 for consistent agents) and a genuinely well-posed open problem (the echo remark).
7. **Reproducibility discipline.** NUMBERS.md traces each number; `value_bits.json` matches every §5 number I checked.
