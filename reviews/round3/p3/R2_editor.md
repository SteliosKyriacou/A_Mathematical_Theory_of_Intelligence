# TMLR — Round 3 (final), Action Editor Report: P3

**Manuscript:** "Bits of Control: Humans and a Language-Model Agent on Identical Wordle and Battleship Instances".
**Builds reviewed:** `main_submission.pdf` (33 pp., official `tmlr.sty`, anonymous mode; main text pp. 1–20, references pp. 21–24, appendices A–D pp. 25–33) and `main.pdf` (44 pp., named JMLR-style build).
**Files read:** all `*.tex`, `refs.bib`, `companions_*.bib`, `VENUE.md`, `NUMBERS.md` (spot checks), `main_submission.log`, the text layers and metadata of both PDFs and the figure PDFs, round-2 reports (`R3_editor.md` in particular) and `RESPONSE.md`, the P1/P2 companion bibs and PDFs, and the local copy of Grand et al. (`exp/p3/raw/grand2025.txt`). Read-only checks of git and the GitHub API.
**Date:** 28 December 2026. All web checks were made on this date.

---

## 1. Summary

The revision deals with every substantive point from my round-2 report.

- **Battleship framing.** The headline is now worded correctly. "Without questions the agent is equivalent to humans *with* questions (TOST ±0.2) and beats their shots-only proxy by 0.24–0.29" replaces "all of the gap disappears". The word "matched" is gone. The new persistent-error set P answers the question of whether repeated questions with independent errors inflate the agent's score: P ≈ Q.
- **Human questions.** These are now measured rather than inferred. Translations of 686 human questions are checked against gold answers (99.1% agreement), and both players' questions are scored under one posterior: EIG ×1.32, probability gain ×1.68, L∞ ×1.50.
- **Wordle prior.** It is now quantified. Knowing the answer list is worth 0.475 guesses to the greedy solver. Humans perform like the list-free solver and the agent like the list solver. The paper now says plainly that the comparison does not separate inference from prior knowledge.
- **Title and claims.** Both are narrowed to one model, and the Limitations paragraph is candid.
- **Format.** Appendices follow the references, proofs are self-contained (App. A) and the build is clean (no undefined references or overfull warnings).

What remains is small:

- **One factual error about the closest prior work.** Grand et al. evaluated **three** LMs as Captains, not about fifteen.
- **One number attributed to Grand et al. that I could not find in their paper** ("≈73% codeable").
- **A broken cross-reference.**
- **Revision-history traces.** `r1`/`r2`/`v2` script names and "earlier analysis" wording are visible to reviewers.
- **A supplementary-material claim that is not yet true.** No anonymized copy of P1 exists.
- **Author decisions still open** (repository visibility, AI-author build, code licence). These block a double-blind submission but are not editorial defects of the manuscript.

## 2. Recommendation

**Accept with minor revisions.**

- The scientific content is ready.
- MUST-FIX items 1–5 below are text edits of under an hour in total.
- MUST-FIX 6–7 are author actions. They must be completed **before** the OpenReview submission, because TMLR desk-checks anonymity, and the paper's own supplementary-material statements depend on them.

Against TMLR's two criteria:

- **Claims supported by evidence.** Yes. Every headline number I checked matches its table: Table 5 ratios, Table 8 leads, the Wordle differences, the 1.84–2.22× exact-question ratio, the 0.55–0.57 shares and the 7.29-bit probe bound. The scoping (one model, one to four sessions, 18 boards, post hoc analyses) is stated where it applies.
- **Interest to the TMLR audience.** Yes. The paper offers a reusable human–AI comparison protocol: exact blind baselines, an exact decomposition with a zero-mean residual test, question quality under one posterior, and fresh-twin contamination tests.

---

## 3. Status of round-2 editor issues

✔ resolved · ◐ partly resolved / accepted as a limitation · ✘ open

| Round-2 item | Status | Where / evidence |
|---|---|---|
| M1 "channel-matched" wording; "all of the gap disappears" | ✔ | Abstract, §1 (ii), §5.4 "The agent without questions", §6 "How much of the gap is the channel", Conclusion. TOST, proxy and upper bracket (1.08) are reported, "not a matched comparison" is stated, and the "upper bound on inference" sentence is dropped. |
| M1 phase-composition check | ✔ | §5.4 "Game phase…": re-weighting to the human shot-index distribution gives A/H 1.52, P 1.04/1.21, N 0.75/0.79. |
| M2 human question channel measurable; "twice" claim | ✔ | §5.3 and Table 5 (686 translated questions, 99.1% gold agreement, human Γ_q = 0.16 [0.11, 0.21]). "Twice" is removed, and per-question and per-game ratios are given. |
| M3 Wordle prior ≠ same information | ✔ | §4.4 second paragraph and Table 4 solver rows (3.500 vs 3.975). Normal-mode split given. "Not evidence of better inference." |
| M4 title / framing / one model | ✔ (◐ no second model) | Title is my option 1. "Not intelligence in a broad sense" (§6); Limitations "One model". No other model family was added, which is acceptable given the narrowed claims. |
| M5 PDF anonymity | ✔ | §4 below. |
| M5 "public repository will be linked" | ✔ | Removed; the paper now refers to "the anonymized code and data archive supplied as supplementary material". |
| M5 "acknowledged separately" | ✔ | Removed from the anonymous build. |
| M5(a) public repository with the identical title | ✘ (author decision) | GitHub API today: `SteliosKyriacou/A_Mathematical_Theory_of_Intelligence` has `"visibility": "public"`, pushed 2026-12-28T14:46Z, and tracks both P3 PDFs. → MUST-FIX 6 |
| M5(b) supplementary scrub | ◐ | The P3 transcripts are scrubbed (`<HOME>`, App. C.6). The Wordle transcripts and fetch logs are still unscrubbed (VENUE.md pending item 3). → MUST-FIX 6 |
| M5(d) AI-author build public | ✘ (author decision) | The named `main.pdf` (four Claude author roles) is tracked and pushed. → MUST-FIX 6 |
| M6(a) Grand et al. described; formal vs natural-language questions; F1 | ◐ | §2 and §5.4 are much improved, but "evaluates about fifteen language models as Captains and Spotters" is wrong (3 Captain LMs, 15 Spotter LMs), and "≈73% codeable" is unsourced. → MUST-FIX 1, 2 |
| M6(b) missing related work | ✔ | LIPS 2024, Xiao & Yang 2024, Rikters & Reinsone 2024 and BALROG added (GuessingGame omitted; acceptable). |
| M6(c) DiSilvio et al. uncited | ✔ | §2 "Wordle". |
| m1 self-containedness (proofs) | ✔ | App. A: Lemmas 1–3, chain rule, padding convention, statistical form. |
| m2 companion citations harmonized | ◐ | Titles and author lists now agree across P1/P2/P3. Status notes differ: P3 calls P1/P2 "under review", while P1/P2 call P3 "forthcoming". P3 claims an anonymized P1 copy is supplied, but no anonymized P1 build exists. → MUST-FIX 5, optional O5 |
| m3 appendices after references | ✔ | `\clearpage\appendix` after `\bibliography`; nothing floats into the references. |
| m4 TMLR 2027 policies; key-claims draft | ✔ | VENUE.md records the fee, quotas, anonymity relaxation and an 8-item key-claims draft. Small alignment suggestion in O6. |
| m5 abstract (no citation, fewer numbers) | ✔ | 262 words, no citation. |
| m6 Holm sentence | ✔ | §4.3: agent vs solver adjusted p ≥ 0.38; O vs wave 1 p = 0.19 is named. |
| m7 "unbiased" → "consistent" | ✔ | §3, "consistent (not unbiased)". |
| m8 pre-launch days | ✔ | Post-launch 29-answer result given alongside, with two-stage CIs and a reason. |
| m9 priming ablation in Limitations | ✔ | §4.3 and Limitations; not in the contributions list. |
| m10 list-membership probe | ◐ | Not run; stated as a limitation in §4.3, §6 and App. B.4. |
| m11 sandboxing, both games | ✔ | Limitations "Enforcement"; App. B.4. |
| m12 NYT ethics in the paper | ✔ | Ethics statement: automated fetch, permission not sought, no legal advice, aggregates only, removal on request. |
| m13 Kaggle licence | ✔ | CC BY-SA 4.0 (verified today via the Kaggle API), and released aggregates are CC BY-SA. The code licence is still pending (MUST-FIX 7). |
| m14 AI-subject ethics | ✔ | Same-model conflict and skill-index exposure both covered (Ethics, Limitations). |
| m15 human verification artefacts | ✘ (author) | Still "reviewed the agents' outputs but did not re-derive the numbers". Only the human author can supply this. → MUST-FIX 7 |
| m16 bibliography hygiene | ✔ (◐) | Dilger capitalization, Cunanan IJCAI and Grand author order are fixed. Uncited entries remain (harmless). BALROG is now archival at ICLR 2025 (O3). |
| m17 keywords / audit table | ✔ | Accepted as is. |
| m18 Figure 1 / Table 6 legibility | ✔ | Colour legend in the caption; "1 (denominator)". |
| m19 scripted play marked | ✔ | ‡ in every table; §5.2 says B results are "properties of one agent-written program per session". |

---

## 4. Anonymization check of `main_submission.pdf`

**Pass for the PDF itself.**

- **Text layer** (`pdftotext`). It contains no "Kyriacou", "Stylianos", "Stelios", "Saisho", "Palo Alto" or "/home", no GitHub URL other than the third-party `gabegrand/battleship`, and no "acknowledg…". The byline reads "Anonymous authors / Paper under double-blind review". Companions are cited as "Anonymous 2026a/b".
- **Metadata** (`pdfinfo`). Creator `tectonic`, Producer `xdvipdfmx`, no Author/Title/Subject fields. The 4 figure PDFs carry only Matplotlib Creator/Producer. `strings` finds no user name or path.

**Residual pointers.** None of these identifies an author, but several show that this is a revised, multi-paper project (see MUST-FIX 4):

- **Script and output names:** `forensics_r1.py`, `v2_forensics_r1.json`, `analyze_r1_llm.py`, `ai_r1_clustered.json`, `r2_wordle.py`, `r2_translate.py`, `r2_analysis.py`, `r2_extra.py`, `r2_set_p_noise.py`, `out/r2/…` and the `exp/v2/` tree. These appear in table captions (Tables 2–9), the Reproducibility Statement and App. B.3/C.
- **Paths and labels:** `exp/p3/…` paths and "Claude, P3 groundwork agent" in Table 13.
- **Wording:** App. C.3 "importance sampling (the engine of an earlier analysis)" and App. C.4 "with the earlier importance-sampling engine"; Table 13 "Re-analysis of all logged Battleship agent games".
- **Disclosed harness exposure:** §5.2 and the Ethics statement say the harness's skill index listed "the skill that describes this research program". This is a disclosure and should stay.

**Outside the PDF (blocking; author action).**

- The public repository's name equals the title cited as "Anonymous (2026a)". It hosts both P3 builds and has a public commit message "P3 round-2 revision (+set P, re-analyses)".
- P1, a named JMLR submission in the same repository, cites P3 by its exact title as "Stylianos Kyriacou. Bits of control … Companion paper, forthcoming" (P1 `main_submission.pdf`, ref. list). A single title search therefore links the TMLR submission to the author.
- The TMLR author guide (read today) says: "double blind of the TMLR submission itself must be maintained by not linking to another version that includes the authors' names", and "Like submissions, supplementary material must be anonymized."

## 5. TMLR format and author-guide compliance

| Requirement (author guide / editorial policies, read 28 Dec 2026) | Status |
|---|---|
| Official TMLR style, anonymous mode | ✔ `tmlr.sty`, "Under review as submission to TMLR" header |
| Appendix after the references | ✔ |
| Length "justified by content"; unusually long main text may delay review | ◐ Main text ≈ 20 pp. (to the Conclusion on p. 20) plus 1.5 pp. of statements. Acceptable, but see O1 |
| Reviewers may ignore appendices, so the main text must carry the claims | ✔ All claims are in §§3–6; App. A only supplies proofs of cited lemmas |
| Supplementary material anonymized and author-created | ✘ The paper promises anonymized copies of both companions; no anonymized P1 exists (MUST-FIX 5). Archive scrub pending (MUST-FIX 6) |
| Broader impact if significant risk of harm | ✔ Not required; the Ethics and AI Statement covers data terms and AI subjects |
| LLM policy (LLMs not authors; authors responsible) | ✔ AI Contribution Statement quotes it; the anonymous build has no AI byline |
| CC BY 4.0 licensing of submissions | ✔ Noted in VENUE.md. Code licence still to choose (MUST-FIX 7) |
| 2027: key-claims declaration matches abstract/§1 | ✔ Draft in VENUE.md matches the abstract and §1 (i)–(v). One wording issue in O6 |
| 2027: US$20 fee; rolling quotas (P2 also at TMLR) | ✔ Recorded in VENUE.md |

## 6. Clarity, title, abstract

- **Title.** Accurate, specific, 15 words. Keep it.
- **Abstract.** 262 words, one number per finding, scoped to one model. Two optional improvements:
  - Add "(one-sided 95%)" after "2.65 worst-case bits", to match the key-claims declaration.
  - Note that the de-primed Wordle difference (−0.26) has a two-stage interval touching zero (−0.55 to +0.01). See O6.
- **Body.**
  - The "Which bits" paragraph (§3) and the per-number currency tags make the three kinds of bits readable.
  - §5.4 is dense but correct.
  - The Discussion is the right length and does not overclaim.

## 7. Consistency with P1 and P2

| Item | P3 says | P1 / P2 say | Verdict |
|---|---|---|---|
| P1 title | "A mathematical theory of intelligence" | P1 `\title{A Mathematical Theory of Intelligence}` | ✔ |
| P2 title | "Hidden-World Engineering Design Tasks: Measuring How AI Agents Turn Experiments into Working Designs" | P2 `\title` identical | ✔ |
| P3 title as cited by P1, P2 | — | Both use the exact new title | ✔ |
| Authors (named builds) | P1/P2 = "Kyriacou and Claude (Anthropic) agents" | P1 `companionP3ai` and P2 `companions_full` = same; P1 `main_submission` (JMLR, sole author) cites P3 as "Kyriacou" | ✔ consistent with each build's byline rule |
| Status notes | P1/P2 "under review; an anonymized copy is supplied as supplementary material" | P1 and P2 call P3 "Companion paper, forthcoming" | ◐ If all three are submitted together, P1/P2 should say "under review (TMLR)" (O5) |
| Content P3 attributes to P1 | certificate lemma; padding convention; martingale confidence sequence "as Anonymous (2026a) recommends" | P1 `sec_theorems.tex` defines `def:padding`, `lem:certificate` and the "martingale (betting) lower confidence bound" for stateful agents | ✔ |
| Content P1 attributes to P3 | — | "compares humans and a language-model agent on identical Wordle and Battleship instances … certificates of outside information" | ✔ |
| Anonymized P1 copy | Promised in P3 (and in P2) | No anonymous P1 build exists (`p1_theory/main_submission.pdf` is named: Kyriacou, Saisho.ai) | ✘ MUST-FIX 5 |

## 8. Ethics statements (data licences)

- **NYT WordleBot.** Honest and adequate for TMLR:
  - it states the automated fetch, the terms, that no permission was sought and no legal advice taken, that only derived aggregates are released with raw files hash-pinned, and that data will be removed on request;
  - `exp/v2/DATA_ETHICS.md` agrees ("fetched once … about two requests per second");
  - asking NYT for permission before submission remains the author's choice (VENUE.md item 6).
- **Kaggle.** The CC BY-SA 4.0 licence is verified today. The Kaggle API returns `"licenseNameNullable":"CC BY-SA 4.0"` and creator "Óscar Calvet Sisó". Share-alike applies to the released aggregates, and the HF-mirror identity caveat is stated. ✔
- **BattleshipQA.** MIT licence is verified today (GitHub API `spdx_id: MIT`). Commit `b98a4ba` exists (2026-04-23). IRB, consent and the absence of Prolific IDs are stated, and the paper redistributes only derived data with attribution. ✔
- **MCM / COMAP.** There is a small inconsistency. The Ethics statement says "the public COMAP problem file", but App. B.2 says the data came from "a public mirror of the COMAP 2023 Problem C spreadsheet" (O4).
- **AI subjects.** Adequate: blindness, deposited prompts, the same-model conflict and the skill-index exposure are all covered.

---

## 9. MUST-FIX (before submission)

1. **Grand et al.'s Captain evaluation is misdescribed.**
   - *Location:* §2 "Battleship with language models": "evaluates about fifteen language models as Captains and Spotters".
   - *Problem:* Grand et al. (§4.3) "restrict CaptainQA evaluation to three representative LMs: Llama-4-Scout, GPT-4o, and GPT-5". The 15 LMs are SpotterQA only.
   - *Fix:* "evaluates fifteen language models as Spotters and three (Llama-4-Scout, GPT-4o, GPT-5) as Captains". The following sentence ("F1 from 0.37 to 0.72") is then correct as written: Llama-4-Scout 0.367, GPT-5 0.716 (their Table 4).

2. **Unsourced figure attributed to Grand et al.**
   - *Location:* §5.3: "Grand et al. (2026) report about 73% as codeable into programs". NUMBERS.md l.43 cites `grand2025.txt` "Table 2".
   - *Problem:* Their Table 2 lists gold-label attributes (Simple 58.6%, Discourse 22.8%, Stateful 22.0%, Vague 5.3%, Ambiguous 4.0%). I found no 73% "codeable" figure in the arXiv v2 HTML or in the local text.
   - *Fix:* Give the exact page, table or figure in Grand et al. that supports the number, or delete the clause. If 73% is your own derivation from their labels, say so and show the arithmetic.

3. **Broken cross-reference.**
   - *Location:* §6 Limitations, "Shared developer … Section 6 discusses this conflict".
   - *Problem:* `\ref{sec:ethics}` points to an unnumbered section, so it resolves to the last numbered section, §6 (the Discussion itself).
   - *Fix:* "the Ethics and AI Statement discusses this conflict" (plain text, or give the statement a `\label` on a numbered or `\phantomsection` anchor).

4. **Remove revision-history traces visible to reviewers.**
   - *Locations:* captions of Tables 2–9; Reproducibility Statement; App. B.3, B.4, C.1, C.3, C.4, C.6; Table 13. Specifically: the `_r1`/`r2_`/`out/r2/` file names; "the engine of an earlier analysis" (C.3); "with the earlier importance-sampling engine" (C.4); "Re-analysis of all logged Battleship agent games" and "P3 groundwork agent" (Table 13).
   - *Problem:* A first submission should not show review rounds. `r1`/`r2` read as "round 1/2".
   - *Fix:*
     - Rename the scripts and outputs in the archive to neutral names (e.g. `forensics.py`, `clustered_llm.py`, `bs_translate.py`, `bs_analysis.py`, `bs_extra.py`, `wordle_modes.py`), and update the captions, the Reproducibility Statement and NUMBERS.md in one pass.
     - Change "earlier analysis/engine" to "an importance-sampling engine (used before the exact engine was available)" or simply "an importance-sampling engine".
     - In Table 13, use "Battleship data and posterior agent" and "Analysis of all logged Battleship agent games".
     - `exp/v2/` and `exp/p3/` may stay if renaming is costly, but `p3` combined with "Anonymous 2026a/b" signals a three-paper series. Prefer `exp/wordle_humans/` and `exp/battleship/`.

5. **The promised anonymized P1 copy does not exist.**
   - *Location:* references, "Anonymous. A mathematical theory of intelligence. … an anonymized copy is supplied as supplementary material" (P2's anonymous bib makes the same promise).
   - *Problem:* `p1_theory` has only named builds. TMLR requires supplementary material to be anonymized.
   - *Fix:* Add an anonymous build of P1 (author "Anonymous", no affiliation or acknowledgments, companion citations anonymized, no repository URL), check its text layer and metadata as was done for P3, and include it in the supplementary ZIP. Otherwise change the P3 note to something true.

6. **Double-blind state around the PDF (author action; carried over from round 2, blocking).** Before uploading to OpenReview:
   - (a) Make `SteliosKyriacou/A_Mathematical_Theory_of_Intelligence` private for the review period, or remove the paper PDFs and serve code from an anonymized mirror built from a scrubbed copy. Today it is public, tracks the named and AI-author `main.pdf` and `main_submission.pdf`, and its name is the title cited as "Anonymous (2026a)".
   - (b) Stop public circulation of the AI-author `main.pdf`.
   - (c) Cut the supplementary ZIP with the scrub step (home path → `<HOME>`, user name → `<user>`) over *all* trees, including `exp/transcripts/` (Wordle) and the fetch logs, and grep the ZIP for the user name and affiliation before upload.
   - (d) Either keep P1 (named, JMLR) from being publicly posted with P3's exact title and author during TMLR review, or accept and record that a public named preprint will exist. TMLR allows that, but P3 must not link to it.

7. **Open author statements (author action).**
   - (a) Choose a licence for the code and remaining derived data, and add a LICENSE file, so that the Ethics "Licence" paragraph can name it instead of "will be stated in the supplementary archive".
   - (b) Add which artefacts the human author personally inspected to the Verification sentence of the AI Contribution Statement (e.g. a sample of N transcripts, the referee rules, the translation table). Given TMLR's scrutiny of largely LLM-produced work, this matters.

## 10. Optional (recommended)

- **O1. Length.** The main text runs about 20 pp. TMLR warns that "unusually long" main texts delay review. Candidates to move to the appendix:
  - the late-2026 composition remark at the end of §4.2's certificate paragraph;
  - the parallel-shot and resumed-session details in §5.2;
  - most of §5.5 "Across sessions and certificates".
- **O2. Empty heading.** App. C.5 "Per-player results" has no text, and Table 11 floats under C.6. Add one sentence, or place the table with `[h]`/`\FloatBarrier`.
- **O3. Bibliography.**
  - BALROG (Paglieri et al.) appeared at **ICLR 2025** (dblp `conf/iclr/PaglieriCCPWKPK25`); cite the archival version.
  - The TMLR entry renders "editorial-policies.html,2026" with no space; add `\ ` or move the year.
  - The TMLR entry cites the editorial-policies page. Consider also citing the author guide (anonymity and supplementary rules) if you refer to it.
- **O4. MCM source.** Make the Ethics statement agree with App. B.2: "a public mirror of the COMAP 2023 Problem C data file". State that COMAP publishes the problem data for contest use, with no stated licence, and that only cleaned per-day shares are redistributed.
- **O5. Companion status notes.** If P1 (JMLR), P2 and P3 (TMLR) are submitted together, use "under review" in all three bibs (P1 `companionP3`/`companionP3ai`, P2 `companions_*`), instead of "forthcoming" in two and "under review" in one.
- **O6. Key-claims declaration (VENUE.md).**
  - Claim 3 states "0.26–0.56 fewer guesses". Add "(the de-primed difference's two-stage 95% interval reaches +0.01)" so that the public declaration is not stronger than §4.4.
  - Consider adding the selective-sharing result (contribution 2: tweeted first-try rates 1.55× WordleBot's at matched rounding; single-tweet users 5.7× the guess-2 ceiling) and the 7.29-bit probe certificate, since both appear in §1 (v).
- **O7. Named build acknowledgments.** "…independent Claude instances that critically read earlier manuscripts, including the combined manuscript from which the Wordle part of this paper was taken" is fine for transparency. If the named build is ever circulated, "earlier manuscripts" is revision history; "drafts" is neutral.
- **O8. NYT data, historical redistribution.** The Ethics statement says raw files "are not redistributed". They were committed to a public repository in an earlier state before being purged from history. Consider adding "(raw files briefly present in a public repository were purged)", or confirm with the author that this need not be stated.

## 11. Citation check (web-verified 28 Dec 2026)

| # | Entry (as rendered) | Checked against | Result |
|---|---|---|---|
| 1 | Grand, Pepe, Andreas, Tenenbaum, *Shoot first, ask questions later?* ICLR 2026, arXiv 2510.20886, code `gabegrand/battleship` (MIT) | arXiv abs v2 (6 Mar 2026), arXiv HTML (Table 4, §4.3), GitHub API | ✔ Authors, order, venue, licence and commit b98a4ba are correct. Human F1 0.615, precision 0.467, 8.198 questions, EIG 0.351, redundant 0.028, 92.5% gold accuracy on 931 questions, F1 0.367–0.716 alone, 0.782 with Bayes-QMD, 8%→82% win rate and "GPT-5 does not significantly benefit" all confirmed. ✘ "about fifteen LMs as Captains": only 3 Captain LMs (MUST-FIX 1). ✘ "≈73% codeable" not found (MUST-FIX 2). |
| 2 | Grand, Pepe, Andreas, Tenenbaum, *Loose LIPS sink ships*, CogSci 2024, arXiv 2402.19471 | arXiv; eScholarship (CogSci proceedings); dblp `conf/cogsci/GrandPA024` | ✔ |
| 3 | Xiao & Yang, *LLMs may not be human-level players, but they can be testers*, arXiv 2410.02829, 2024 | arXiv abs (Chang Xiao, Brenda Z. Yang; Wordle and Slay the Spire) | ✔ Description ("compared with human play data as measures of difficulty") is accurate. |
| 4 | Rikters & Reinsone, *Strategic insights in human and LLM tactics at word guessing games*, Wordplay @ ACL 2024, arXiv 2409.11112 | arXiv; Wordplay 2024 accepted-papers page and PDF | ✔ |
| 5 | Paglieri et al., *BALROG*, arXiv 2411.13543, 2024 | dblp; ICLR 2025 proceedings BibTeX | ⚠ Exists. Published at **ICLR 2025**; cite the archival version (O3). |
| 6 | DiSilvio, Ozerov, Zhou, *How many Wordle words…*, arXiv 2311.16777, 2023 | arXiv HTML v1 (stat.AP, 28 Nov 2023) | ✔ |
| 7 | Crupi, Nelson, Meder, Cevolani, Tentori, Cognitive Science 42(5):1410–1456, 2018, doi 10.1111/cogs.12613 | Wiley; dblp | ✔ |
| 8 | Nelson, McKenzie, Cottrell, Sejnowski, Psychological Science 21(7):960–969, 2010 | PubMed 20525915 | ✔ |
| 9 | Meder & Nelson, Judgment and Decision Making 7(2):119–148, 2012 | Cambridge Core PDF header ("Vol. 7, No. 2, March 2012, pp. 119–148") | ✔ |
| 10 | Markant, Settles, Gureckis, Cognitive Science 40(1):100–120, 2016 | Wiley; PubMed 25789918 | ✔ |
| 11 | Rothe, Lake, Gureckis, *Asking and evaluating natural language questions*, CogSci 2016 | eScholarship; dblp `conf/cogsci/RotheLG16` | ✔ |
| 12 | Rothe, Lake, Gureckis, *Do people ask good questions?* Comput. Brain Behav. 1(1):69–89, 2018 | Springer (vol. 1, issue 1, published 9 July 2018); NYU PDF | ✔ (pages not independently re-read) |
| 13 | Najemnik & Geisler, Nature 434(7031):387–391, 2005 | nature.com (letter, 17 Mar 2005) | ✔ |
| 14 | Cunanan & Thielscher, IJCAI 2023, pp. 5541–5548, doi 10.24963/ijcai.2023/615 | ijcai.org/proceedings/2023/615 | ✔ |
| 15 | Zhang et al., GSM1k, NeurIPS 2024 D&B, pp. 46819–46836, doi 10.52202/079017-1485 | NeurIPS proceedings BibTeX | ✔ Pages now confirmed. |
| 16 | Alvim, Chatzikokolakis, Palamidessi, Smith, CSF 2012, doi 10.1109/CSF.2012.26 | ACM DL; HAL; dblp | ✔ |
| 17 | Calvet Sisó, Kaggle *Wordle games dataset*, CC BY-SA 4.0 | Kaggle API `datasets/view/scarcalvetsis/wordle-games` | ✔ The licence string "CC BY-SA 4.0" and creator are confirmed (round 2 could not read it). |
| 18 | TMLR editorial policies (LLM policy) / author guide | jmlr.org/tmlr/author-guide.html (read today) | ✔ The appendix-after-references, anonymized supplementary and preprint-linking rules are quoted in §§4–5 above. |

No fabricated entries. One mis-description of a cited work (row 1, Captain count) and one unlocated figure (row 1, 73%) must be fixed. One entry should be updated to its archival version (row 5).

## 12. Strengths (for the record)

- Exact instruments in both games, with a validated exact posterior and a chain-rule closure check on every won game.
- Human questions are now scored under the same posterior and measures as the agent's. This turns the round-2 inference into a measurement and is the paper's most convincing addition.
- The persistent-noise control (P) and the reasoning-only T-vs-H contamination test answer the obvious objections directly.
- Exemplary provenance: every number is traced in NUMBERS.md, every session is audited, and deviations are counted.
- Conservative, consistent scoping throughout: one model, session variance stated, myopic references labelled as lower bounds.
