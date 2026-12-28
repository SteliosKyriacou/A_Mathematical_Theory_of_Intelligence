# Response to the round-3 (final) reports on P3

"Bits of Control: Humans and a Language-Model Agent on Identical Wordle and Battleship Instances"

Reports answered: `R1_stats_theory.md` (minor revision; MF-1–MF-8, O-1–O-9) and `R2_editor.md` (accept with minor
revisions; MUST-FIX 1–7, O1–O8). Every must-fix item has been made, except editor MUST-FIX 6–7. Those are author actions
and are listed as **PENDING** below and in `papers/p3_human_vs_agent/VENUE.md`.

**Builds** (all clean: no undefined references, no overfull boxes):
- `main_submission.pdf` (TMLR, anonymous): 36 pp. Main text pp. 1–21, statements pp. 21–22, references pp. 23–26,
  appendices pp. 27–36.
- `main.pdf` (named): 46 pp.
- New: `papers/p1_theory/main_anon.pdf` (35 pp.) and `supplement_anon.pdf` (4 pp.).
- Rebuilt: P1 `main.pdf`, `main_submission.pdf`, `supplement.pdf`; P2 `main.pdf` (49 pp.) and `main_submission.pdf`
  (37 pp.).

**Re-runs.**
- After the renames, `bs_analysis.py --procs 14` reproduces the previous output in every leaf except two:
  - the new 659/665 field;
  - the set-Q repeat counts that R1's re-run had added.
- `bs_translate.py`, `bs_set_p_noise.py` and `wordle_modes.py` reproduce their outputs.
- `make_tables_p3.py` regenerates the tables; the only changes are file names and the new caption text.
- New scripts:
  - `exp/p3/battleship/bs_checks.py` → `out/bs_checks.json`;
  - `exp/p3/wordle/wordle_freq_prior.py` → `out/wordle_freq_prior.json`.

---

## R1 (statistics and behavioural data; theory and cognitive science)

**MF-1: contamination via the question channel; "in any respect".** Done.
- The sentence in §5.5 now reads: no detectable advantage in control (H−T +0.06, CI −0.06 to 0.20) or in the shot
  residual; question gain was higher on H (+0.11, CI 0.04–0.18, p = 0.006), offset by lower shot information (−0.10,
  p = 0.09).
- The zero-mean test on the answers is now run (`bs_checks.py`) and reported in the new App. C.5 "Contamination test on
  the question channel", with a summary in §5.5. My numbers reproduce yours exactly:
  - A/H yes-rate − P(yes) +0.088 (z 2.9), surprisal +0.028;
  - A/T +0.016 (z 0.5), +0.003;
  - H−T +0.071 [−0.025, 0.166], p 0.15, and +0.024 [−0.030, 0.081], p 0.39;
  - b1 +0.082 (z 2.6), noted as pointing to board luck;
  - tB1/H +0.004; references +0.004 / +0.006.
- Abstract, intro (v) and Discussion now say "no detectable advantage in control".

**MF-2: residual bound and ε_conv.** Done.
- (a) The 0.13 limit is labelled as coming from board resampling only. §5.5 now states that the two programs on the
  same H boards differ by 0.14 in residual (b1 +0.09, tB1 −0.05). It also gives the session-adjusted interval: residual
  session SD 0.09 by the method of moments (1 df), H−T about −0.11 to 0.21. The same interval is in intro (v) and the
  contamination-table caption.
- (b) b1's ε_conv = 1.055 is now "slightly above the range of the question-asking references (1.015–1.048) and inside
  the CI of the closest one (1.02–1.08)". The text adds that b1 is a program without model memory and that its residual
  (+0.09) exceeds the references' (+0.02 to +0.06), which illustrates board luck. The Discussion sentence is amended in
  the same way.

**MF-3: equivalence with session variance.** Done.
- Normal approximation, σ²/k added: A/N 90% CI −0.30 to 0.27 and B/N −0.34 to 0.39, so equivalence holds only at about
  ±0.3 (A) and ±0.4 (B).
- These figures are in §5.4, the matched-table caption, the abstract, intro (ii), the Discussion and Limitations.
- §3 "Statistics" now says the margin was chosen post hoc. It also gives the justification: ±0.2 is about a quarter of
  human Γ and the size of the proxy lead, so a difference within it would not change which player is the better
  shooter. The excluded ranges are reported as well.

**MF-4: σ_session tipping points and where the estimate comes from.** Done.
- Normal approximation (`bs_checks.json`): the P leads remain above zero for σ ≤ 0.224 (A) and ≤ 0.239 (B). These are
  stated in §5.4, intro (ii), Limitations and the key-claims draft.
- §3 now says:
  - the one-df 95% upper limit is about 30 times the estimate (√(1/χ²₁,0.025) = 31.9);
  - σ is estimated from B sessions and applied to A sessions by assumption;
  - adding σ²/k is conservative for A (O-8).

**MF-5: "about 0.5".** Done. §5.3 now writes the deficit as ≤ log(0.434/0.607) − ℓ = −0.48 − ℓ, with ℓ the unobserved
human board luck. Only s_conv ≥ 0.607 is called a bound. The result is given as "about 0.5 (0.48 with zero luck, 0.52
with the Bayes-greedy luck)" in the abstract, intro (iii), Discussion, NUMBERS.md and VENUE.md.

**MF-6: conditional Wordle premise.** Done.
- §3 adds that for players who are not fully consistent, and for mean guesses, the differences also include conversion.
- §4.4 now reads: for players whose guesses are all consistent with the feedback, conversion is perfect and differences
  are acquisition or prior. Neither population is fully consistent (agent 79–84% after the opener; normal-mode humans
  unconstrained), so for mean guesses the difference mixes acquisition, conversion and prior.

**MF-7: L∞ as g-leakage.** Done. §3 "Which bits" now describes L∞ as the multiplicative g-leakage for the hit gain
function g(θ,x) = [x∈θ]: a goal-specific generalization of probability gain. It is not a min-entropy measure, because
tile marginals do not sum to one, and it reduces to the order-∞ Sharma–Mittal measure when the goal is to identify the
hypothesis. The wording is also changed in:
- the question-quality table (Table 5 in this build; Table 8 in the report): caption and header ("hit g-leakage"; "min-entropy" removed);
- §2;
- intro (iii);
- §5.3;
- the Conclusion.

**MF-8: de-primed difference.** Done. Abstract and intro (iv) now say: "0.56 fewer guesses when told the answer list
(two-stage CI 0.31–0.80) and 0.26 without that statement (CI includes 0)". VENUE key claim 3 is changed to match
(editor O6).

**Optional items**
- **O-1: off-argmax shots.** Done (`bs_checks.py`; §5.3, intro (iii), Discussion). All figures use the
  translated-answer posterior.
  - Argmax share: humans 0.30 (Bayes-greedy 0.94; agent without questions 0.54–0.64).
  - Mean EIG ratio: humans 0.66 (captain CI 0.63–0.68).
  - Human off-argmax shots carry 0.68 of the maximum expected information (agent 0.92–0.97; Bayes-greedy 0.99), and
    8.7% of them are at a maximum-information tile.
  - These are close to your figures (0.29 / 0.65 / 6.8%); the small differences come from a tie tolerance of 1e-12 on
    p_max and 1e-9 on EIG.
  - The text says non-myopic exploration is not excluded but is not what the shots look like.
- **O-2: frequency-prior Wordle solver.** Done.
  - The information-greedy solver was run with word-frequency priors over the 12,972 allowed words. Frequencies come
    from wordfreq 3.1.1, whose data are frozen in 2021; they are tabulated once in
    `exp/p3/wordle/data/allowed_wordfreq.csv`, so a re-run does not need the package.
  - Two priors, fixed before running: weights proportional to frequency, and a sigmoid at rank 3000.
  - Results: 3.775 and 3.725 guesses, against 3.500 with the list and 3.975 with the uniform prior. A frequency prior
    therefore recovers 0.20–0.25 of the 0.475 guesses the list is worth.
  - Humans (3.94) are below both frequency-prior solvers. The de-primed agent is indistinguishable from them (−0.05 /
    −0.10; CIs include 0). The wave-1 agent is 0.35–0.40 faster (two-stage CIs exclude 0).
  - These results are in §4.4, Table 4, intro (iv) and Limitations.
- **O-3: state-matched question quality.** Not done. It needs a fixed question menu evaluated at every human state,
  which is a new posterior computation. The first-8 analysis and the per-question measures remain as they were.
- **O-4: limits of set P.** Not added to the text, to save space. The existing sentence on what P does not match still
  covers the human interpretation step. Left as a known limitation.
- **O-5: rounding.** Done: phase-weighted CI 1.43–1.62 (§5.4, NUMBERS.md); parallel-shot exclusion on N 0.70 (§5.2,
  NUMBERS.md).
- **O-6: Fig. 1 caption.** Done. The caption now gives the captain interval (0.67–0.86) and the two-way interval used in
  the tables (0.62–0.89).
- **O-7: provenance of 659/665.** Done.
  - `bs_translate.py` writes `gold_check` (659 agree / 6 disagree / 665) into `out/answers/translation_status.json`.
  - `bs_analysis.py` copies it into `bs_analysis.json` (`translation.gold_answer_eq_program_truth`, previously null).
  - `bs_report.py` reads it, so the figure is no longer hard-coded.
  - On independence: the translator worked from a table that showed the gold labels. §5.3 now says the 99.1% is a
    consistency check rather than a blind validation, and that the six disagreeing translations were left as they were.
- **O-8: session variance for A is conservative.** Done (§3 "Statistics").
- **O-9: G2 argument.** Done. The Discussion now says the losses "are consistent with this reading". It adds that losses
  reflect overall efficiency, time-outs and the 40-move cap, and that the agent without questions also never lost.

---

## Editor

1. **Grand et al.: Captain and Spotter roles.** Done (§2): "evaluates fifteen language models as Spotters and three
   (Llama-4-Scout, GPT-4o, GPT-5) as Captains". This was checked against the local copy of the paper
   (`exp/p3/raw/grand2025.txt` l.494–495: "we restrict CaptainQA evaluation to three representative LMs";
   l.99 and l.412: 15 LMs for SpotterQA).
2. **"≈73% codeable".** Deleted. The figure is not in the source, and NUMBERS.md now records the removal.
3. **Broken cross-reference.** Done. Limitations now reads "the Ethics and AI Statement discusses this conflict" (plain
   text; the statement is unnumbered).
4. **Revision-history traces.** Done. Renamed with `git mv`, so history is kept, and every reference was updated in
   code, the README, NUMBERS.md, captions, the Reproducibility Statement and the appendices:
   - Battleship scripts: `r2_{analysis,extra,human_full,human_questions,report,set_p_noise,translate}.py` →
     `bs_*.py`; `r2_translations_manual.json` → `bs_translations_manual.json`.
   - Battleship outputs: `out/r2_*.json|md` → `out/bs_*`; `out/r2/` → `out/answers/`; `out/prev_IS_engine/` →
     `out/is_engine/`.
   - Wordle: `wordle/r2_wordle.py` → `wordle_modes.py`, and its outputs.
   - `exp/v2/forensics_r1.py` → `forensics_bounds.py` (output `out/forensics_bounds.json`).
   - `exp/analyze_r1_llm.py` → `analyze_llm_clustered.py` (output `exp/out/ai_clustered.json`).
   - Resumed-session labels: `qA1_r1/_r2`, `nA2_r`, `qA2_r` → `qA1_res1/_res2`, `nA2_res`, `qA2_res` (transcript files,
     sessions/audit/prompts JSON, AUDIT.md, the audit table).

   Wording and other traces:
   - "earlier analysis / earlier importance-sampling engine" → "importance sampling (used before the exact engine was
     available)" / "the importance-sampling engine";
   - "P3 groundwork agent" → "Battleship data and posterior agent";
   - "Re-analysis" → "Analysis";
   - "earlier manuscripts" → "drafts" (O7);
   - "round 2" docstrings and headings removed from code, outputs and the README.

   The anonymous PDF's text layer has no `r1`/`r2`/`round`/`groundwork`/`earlier analysis` strings. The `exp/p3/` and
   `exp/v2/` directory names are kept, as the editor allowed; renaming them in the archive is listed under pending
   item 3. The legacy combined manuscript (`paper/`) still refers to the old script names. It is not part of any
   submission.
5. **Anonymized P1 copy.** Done.
   - `papers/p1_theory/main.tex` now has an `\ifanonymous` switch. `main_anon.tex` → `main_anon.pdf` (35 pp.) contains:
     - author "Anonymous", with no affiliation, acknowledgments, repository URL or commit hash;
     - the Reproducibility Statement pointing to the anonymized archive;
     - the human author in the contributions table and in the gender-neutral responsibility text.
   - Companions are cited as "Anonymous … Companion manuscript, 2026a/b".
   - `supplement_anon.tex` → `supplement_anon.pdf` (4 pp.) uses `main_anon.aux`.
   - Checked: the text layer has no Kyriacou/Stylianos/Stelios/Saisho/Palo Alto/author GitHub URL/acknowledg/`/home`,
     and the PDF metadata has no Author or Title.
   - The named builds are unchanged apart from two small overfull-box fixes, the neutral responsibility wording and the
     companion notes.
6. **Double-blind state outside the PDF.** **PENDING (author).** Repository visibility, the public AI-author build,
   the archive scrub over all trees, and the named P1 preprint: VENUE.md items 1–4.
7. **Author statements.** **PENDING (author).** Code licence and LICENSE file; which artefacts the human author
   personally inspected for the Verification sentence: VENUE.md items 5–6.

**Optional**
- **O1: length.** Not shortened. The new MF material made the main text about 1 page longer (to p. 21). To limit the
  growth, the question-channel test was put in App. C.5, with a one-sentence summary in §5.5.
- **O2: empty heading.** Done. App. C.6 "Per-player results" now has an introductory sentence, and `\FloatBarrier`
  keeps the table in place.
- **O3: bibliography.**
  - BALROG is now `@inproceedings`, ICLR 2025.
  - The TMLR entry now renders "editorial-policies.html, 2026" with a space.
  - The author guide is not cited separately, because the paper does not quote it.
- **O4: MCM source.** Done (Ethics): "a public mirror of the COMAP 2023 Problem C data file; COMAP publishes the problem
  data for contest use, with no stated licence, and only cleaned per-day shares are redistributed".
- **O5: companion status notes.** Unified across P1, P2 and P3 as "Companion manuscript" with year 2026. They render as
  "… Companion manuscript[; an anonymized copy is supplied as supplementary material], 2026". All "under review" and
  "forthcoming" notes are gone:
  - P1 `refs.bib`: `companionP2`, `companionP3` and their `ai` variants, plus the new `*anon` entries;
  - P2 `companions_{anon,full}.bib`;
  - P3 `companions_{anon,full}.bib`.
- **O6: key-claims declaration.** Done (VENUE.md):
  - claim 3 carries the two-stage interval;
  - claim 4 carries the session-variance qualifiers;
  - claim 5 says "about 0.5";
  - claim 7 says "no detectable advantage in control or in the shot residual";
  - added 8a (selective sharing, 1.55×, 5.7×) and 8b (7.29-bit probe).
- **O7: "earlier manuscripts".** Changed to "drafts".
- **O8: historical NYT redistribution.** **PENDING (author).** Whether to state it is a disclosure choice; recorded in
  VENUE.md item 7.

---

## PENDING author decisions (also in VENUE.md)
1. Repository visibility: make it private, or serve an anonymized mirror without the PDFs, for the review period.
2. Stop public circulation of the AI-author `main.pdf`.
3. Cut the supplementary ZIP with a scrub step over all trees (including Wordle transcripts and fetch logs), and grep
   it. Include P1 `main_anon.pdf` and `supplement_anon.pdf` and the anonymous P2 build. Optionally rename `exp/p3`
   and `exp/v2` in the archive.
4. Named P1 preprint: keep it unposted during review, or accept that it will exist (P3 must not link to it).
5. Code/data licence: add LICENSE and name it in the Ethics "Licence" paragraph.
6. Human verification statement: which artefacts were personally inspected.
7. NYT: request permission or not; whether to disclose the purged historical raw files (editor O8).
8. Contact e-mail.
