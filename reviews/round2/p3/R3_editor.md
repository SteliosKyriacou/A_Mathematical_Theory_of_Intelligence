# TMLR — Round 2, Action Editor Report (R3): P3

**Manuscript:** "Human and Agentic Intelligence Measured in Bits of Control: Humans and a Language-Model Agent on the Same Wordle and Battleship Instances". Two builds were reviewed: `main_submission.pdf` (26 pp., anonymous TMLR build) and `main.pdf` (34 pp., JMLR style, human author plus four "Claude (Anthropic)" author roles).
**Files read:** all `*.tex`, `refs.bib`, `companions_*.bib`, `VENUE.md`, `NUMBERS.md` (spot), the text layers of both PDFs, round-1 reports (`reviews/round1/R2_empirical.md`, `R4_novelty_editor.md`, `RESPONSE.md`), and the P1/P2 companion bibs. Read-only checks of the git repository.
**Date:** 28 December 2026. Every web check below was made on this date.

---

## 1. Summary

P3 measures humans and one LLM agent (`claude-opus-5-5`) in a common unit on identical instances of two games whose priors are known exactly. The unit is *control*, Γ = log₂(s/s₀) bits. It is bounded by maximal leakage (Alvim et al. 2012) and compared with a reference "attainable control" Γ\*.

- **Wordle.** The human data are NYT WordleBot aggregates (outcome-inclusive), with two tweet datasets used to quantify selective sharing.
  - The first-try rate certifies ≥2.66 worst-case bits of outside information (one-sided 95%; 1.61 bits distribution-free).
  - Humans reach 75% of the exact guess-2 ceiling (150/2315).
  - The agent needed 0.26–0.56 fewer guesses than humans on the same 40 answers and was indistinguishable from an information-greedy solver.
  - There are three contamination defenses: post-cutoff puzzles, a language-free code game, and a memorization probe that certifies 7.29 bits for one transcript.
- **Battleship.** The human data are BattleshipQA (Grand et al., ICLR 2026): 126 human games on 18 boards. The paper adds an exact factored posterior, a referee and five board/channel sets (H, T, F, N, Q).
  - With exact formal questions the agent reaches 1.40–1.69 bits/shot against the humans' 0.76.
  - Without questions it is indistinguishable from Bayes-greedy and from the humans.
  - With noisy answers (92.5% correct) it leads by 0.33–0.47 bits/shot.
  - A same-session transformed-vs-published board test finds no board-knowledge advantage.

The paper is careful, heavily caveated and unusually well instrumented: there is an exact posterior validated by chain-rule closure, an audited transcript for every session, and a NUMBERS.md that maps every number to its source. Compared with the round-1 combined manuscript it is a large improvement. Most round-1 empirical issues on the Wordle material have been addressed: the "unbiased" claim, the certificate form, MCM rounding, clustering and multiplicity, Dilger 2023, the contamination literature, and per-account inferences.

## 2. Recommendation

**Major revision.** The paper is not acceptable as submitted, but it is within reach for TMLR without a change of design.

**Justification against TMLR's two criteria.**

*Audience interest.* There is clear interest. The protocol is a genuine methodological contribution for the human–AI comparison literature:
- success-based bits against exact blind baselines;
- an acquisition/conversion split computed with an exact posterior;
- channel-matched conditions;
- same-session fresh-twin contamination tests.

*Claims supported by evidence.* Mostly yes, with four exceptions that must be fixed:
- **(i)** The Battleship "how much of the gap is the channel" headline is worded more strongly than the design supports. In particular, "all of the gap disappears when questions are removed" compares agents *without* questions to humans *with* questions (M1).
- **(ii)** The claim that the agent's advantage lies in "asking more informative questions" rests on a human question channel the paper calls unobservable. The authors' data source (Grand et al.) does in fact translate human questions into executable programs and scores their EIG, so the claim can be tested and should be (M2).
- **(iii)** The Wordle claim that the agent–human difference is "in efficiency at converting feedback, not in information available, since both received the same channel" ignores the prior. The agent knows, and in wave 1 was told, the 2315-word answer list (M3).
- **(iv)** The title and framing ("Human and Agentic Intelligence") generalize from one model, two to three player identities per condition and 18 boards (M4).

Anonymization of the PDF itself is good. The supplementary archive and public repository are not anonymous (M5). Positioning against Grand et al. and the recent LLM-Wordle/LLM-question-asking literature is incomplete (M6).

No new data collection is strictly required to fix M1, M3, M4 and M5. M2 needs a re-analysis of the existing human data. Additional model families (carried over from round 1, R4-M12) are strongly recommended but can be replaced by a narrowed title and claims.

---

## 3. MAJOR issues

**M1. The Battleship "channel-matched" conclusions are worded beyond the design.**
*Locations:* abstract ("When the channel is matched, the gap shrinks … about half of the unmatched gap"); §1 item (iii); §5.3 "Matched channels"; §6 "How much of the gap is the channel"; Conclusion ("about half of the Battleship gap disappears when the question channel is matched, and all of it when questions are removed").

- **"All of it when questions are removed" is not like for like.** Set N removes questions from the *agent* only. The humans still had them. The comparison shows that a question-less agent equals question-asking humans. Against the like-for-like proxy (humans' shot-only control Γ_sh = 0.50), the agent leads by 0.24–0.29 bits/shot (Table 4). The authors note this proxy is biased downward, but it is the only shots-vs-shots number available. The paper's own data therefore say the agent is the better *shooter*, which is the opposite of "the gap disappears".
- **Q matches only answer accuracy.** It does not match question form, question number (14.8 vs 8.2), the time limit or the interpretation step. Calling it "matched" in the abstract overstates the design. In §6 the authors concede that the remainder is "an upper bound on what better inference alone explains", which is correct but contradicts the abstract's framing.
- **Composition effect.** Per-shot pooled control mixes game phases. Agents with questions play far fewer, later-phase-heavy shots (14.8–18.6 per game vs 27.5 for humans). Report Γ by game phase, or by shot index matched to the human distribution, to show the comparison is not driven by phase mix.
- *Fix.*
  - Rewrite the abstract and conclusion as "accuracy-matched".
  - Replace "all of it when questions are removed" with the accurate statement: "without questions the agent equals humans who had questions, and exceeds the humans' shot-only proxy by 0.24–0.29 bits/shot".
  - Add the phase-matched analysis.

**M2. The human question channel is measurable. The "more informative questions" claim must be tested, not inferred.**
*Locations:* §3 ("For humans … Γ_q is not observable"); §5.3 "Humans" (questions "worth roughly 0.2 bits per shot" from the residual); §6 ("it acquired about twice as much decision-relevant information through questions"); §1 item (ii); Conclusion.

- Grand et al. (arXiv 2510.20886, ICLR 2026) state that "questions in Battleship are directly translatable to Python programs; executing these against a sampled 'hypothesis space' … provides a robust way to compare the utility of human and model-generated questions". BattleshipQA ships gold answers, and the paper's authors use them (the 92.5% figure). Human Γ_q and per-question information can therefore be estimated with the exact posterior:
  - use the authors' program translations where released, or
  - hand- or LLM-translate the 1,033 human questions, with an agreement check.
- **Inconsistent quantitative claim.** "About twice as much decision-relevant information" (§6) matches none of the reported numbers:
  - agent Γ_q is 0.62–0.81 bits/shot, against ≈0.2 for humans (residual minus the Bayes-greedy residual), a ratio of roughly 3–4;
  - the question count ratio is 15 vs 8.2, roughly 1.8.
- *Fix.* Compute human per-question information and human Γ_q from the existing BattleshipQA data, and report them next to the agent's (Tables 3 and 5). This would also directly separate "question choice" from "question form", the confound the paper currently leaves open. At minimum, cite and compare with Grand et al.'s reported human per-question EIG, and correct the "twice" statement.

**M3. Wordle: "same channel" is not "same information". The prior is outside information the agent has.**
*Locations:* §4.4 last sentences ("it shows a difference in efficiency at converting feedback into the answer, not in information available, since both received the same channel"); §6 ("where humans and the agent receive the same channel by construction"); §1 item (ii).

- In the companion theory, priors count as experience. The wave-1 rules told the agent that answers come from the original 2021–22 list, and the probe shows answer-level memory of 2022. The 2315-word candidate restriction is worth up to log₂(12972/2315) ≈ 2.5 worst-case bits relative to the allowed-word prior, and P1 cites a 2.49-bit frequency-prior value. The de-primed set O still uses 2022 answers the model has partly memorized.
- WordleBot humans, by contrast, are a mixture: hard mode (20%), people who do not know the list, and the ≈0.3% who know the answer.
- The agent–human difference therefore confounds conversion efficiency with prior knowledge. The R set (post-cutoff) avoids memorization of the sequence but not the list (21/30 answers are in the original list).
- *Fix.*
  - Delete "not in information available".
  - Use the normal-mode WordleBot split, which the paper already has (Table 2), for the 40-answer comparison.
  - Report the human–agent comparison against the solver under both priors (2315-list vs allowed words), the same way set R is treated.
  - State plainly that the agent's prior knowledge of the answer list is an uncontrolled advantage.

**M4. Title and framing overgeneralize from one model and pilot-scale samples.**
*Locations:* title; abstract's first sentence; §6 Conclusion ("for people and machines alike").

- The title promises a comparison of "Human and Agentic Intelligence". The evidence is one model at one reasoning setting, 2–3 player identities per Battleship condition, and 3–8 instances per Wordle set. Session-to-session variation (0.30 bits/shot between two scratchpad sessions on the same boards) is as large as several reported effects.
- Round-1 R4-M12 ("add at least one other model family") is carried over unaddressed. VENUE.md itself argues that the evidence is pilot-scale.
- The title is also 22 words long and spends its second line on what the abstract already says.
- *Fix.* Either add at least one other model family (strongly preferred, since the referees and posterior are already built), or narrow the title and claims. Suggested titles:
  1. *Bits of Control: Humans and a Language-Model Agent on Identical Wordle and Battleship Instances*
  2. *Where Does an LLM Agent's Advantage Come From? Acquisition and Conversion versus Humans in Wordle and Battleship*
  3. *Same Instances, Same Units: Comparing Humans and an LLM Agent in Bits of Control*
  4. *Measuring Humans and an LLM Agent Against Exact Information Ceilings in Hidden-World Games*

  Avoid "agentic intelligence" unless several models are evaluated.

**M5. Anonymity: the PDF is clean, but the double-blind state is not maintained around it.**
*PDF check (pass):* the `main_submission.pdf` text layer contains no "Kyriacou", "Stylianos", "Saisho", "Palo Alto", "/home/…" or author GitHub URL. The PDF metadata has no Author or Title fields, and figure PDFs carry only the Matplotlib creator. The companions are cited as "Anonymous" and the acknowledgments and competing interests are omitted. The only GitHub URL is the third-party `gabegrand/battleship`.

*Problems.*
- **(a) Public repository.** The public GitHub repository is `SteliosKyriacou/A_Mathematical_Theory_of_Intelligence` (API: `private: false`, pushed 28 Dec 2026; local `main` = `origin/main` at commit 348e20b). It tracks both `papers/p3_human_vs_agent/main.pdf` (named build) and `main_submission.pdf` with the identical title. Its name equals the title of the companion paper cited as "Anonymous. A mathematical theory of intelligence". One search de-anonymizes the submission.
  - TMLR permits identified preprints, but requires that "double blind of the TMLR submission itself must be maintained by not linking to another version that includes the authors' names" (author guide).
  - The submission's sentence "a public repository will be linked on acceptance" is factually wrong, because it is already public.
- **(b) Supplementary archive.** At least 36 files under `exp/` contain `/home/stelios/...` paths, including the verbatim subject prompts in `exp/p3/transcripts/prompts.json` and `exp/transcripts/prompts.json`, the transcripts, the audit scripts and the fetch logs. If the "anonymized supplementary archive" is cut from this tree, the user name will leak.
- **(c) Dangling and identifying text in the anonymous build.**
  - Table 12's caption says independent Claude readers "are acknowledged separately", but the acknowledgments are removed in the submission build.
  - "The harness's skill index … listed the skill that describes this research program" (§5.2) and "the split into three papers" (Table 12) are harmless but point to a findable project.
- **(d) AI-author build is public.** The public `main.pdf` lists four Claude roles as authors. TMLR's LLM policy, verified today, states "LLMs are not eligible for authorship". Round-1 R4-M10(b) asked that the AI-author build not be circulated publicly while under review. This is carried over.
- *Fix.*
  - Make the repository private (or rename it and remove the paper PDFs) for the review period.
  - Build the supplementary archive with a scrub step (paths → `$HOME`, user name → `<user>`), with a note in the README that the verbatim prompts were redacted only in paths.
  - Remove "acknowledged separately" in the submission build.
  - Fix the "will be linked" sentence.
  - Stop publishing the AI-author build.

**M6. Positioning against the closest prior work is incomplete.**
*Locations:* §2 "How people seek information", "Language models as experimental subjects", "Wordle".

- **(a) Grand et al. is under-described.** The paper says only that "many language-model captains ask less informative questions than people, which Monte Carlo inference … improves". It omits that Grand et al. already evaluated about 15 LMs as Captains and Spotters (including Claude 4 Opus), and that their BED-augmented LM captains *outperform humans* (8% → 82% win rate) and GPT-5.
  - The novelty claim "where the agent exceeds humans, and why" must be positioned against that result: what P3 adds is the success-based bits accounting, the exact posterior, conversion loss and channel matching.
  - P3 also uses formal questions, while Grand et al.'s Captain–Spotter loop uses natural language. Say how this changes comparability.
  - Report the agent's F1/precision and win rates in Grand et al.'s metrics (the paper reproduces the human F1 of 0.612), so readers can place `claude-opus-5-5` in their tables.
- **(b) Missing related work** (all verified to exist):
  - Grand, Pepe, Andreas & Tenenbaum, "Loose LIPS Sink Ships", CogSci 2024 (arXiv 2402.19471), on LLM question asking in Battleship;
  - Xiao et al. 2024, "LLMs May Not Be Human-Level Players, But They Can Be Testers" (arXiv 2410.02829), on LLM Wordle play compared with human play data;
  - Rikters & Reinsone 2024 (arXiv 2409.11112, Wordplay@ACL 2024), on human and LLM strategies in word-guessing games;
  - GuessingGame (EMNLP 2025), on informativeness of LLM questions measured by information gain;
  - BALROG (arXiv 2411.13543), on agentic game benchmarks.
- **(c) Round-1 carry-over.** R4-M6 asked for DiSilvio et al. 2023 (Twitter Wordle modelling). It is in `refs.bib` (`disilvio2023wordle`) but is still **not cited**.

---

## 4. MINOR issues

1. **Self-containedness (companion handling).**
   - The certificate lemma (eqs. 3–4), the identity Γ\* = R for uniform identification, and the "padding convention" are only cited to P1.
   - TMLR reviewers must judge correctness without the companion, so add the few-line proofs in an appendix.
   - The section is otherwise a good restatement, and P3 does stand alone on its data and results.
2. **Companion citations are inconsistent across the three papers.**
   - P3 cites P1 and P2 as "under review" (anonymous build) or "forthcoming; supplied to the editor" (full build).
   - P1's `refs.bib` cites P3 as "Kyriacou, Stylianos … in preparation (working title)" (sole author), with a second key `companionP3ai` listing Claude agents.
   - P2's bibs also say "in preparation (working title)", although P3 now exists with this exact title.
   - Harmonize the notes ("submitted to TMLR, 2026"), the titles and the author lists across P1, P2 and P3. Use the human-only author list in every policy-compliant build.
3. **TMLR format.** The author guide says the appendix comes *after* the references. P3 places appendices A–C before the bibliography. A side effect is that Table 12 (contributions) floats into the reference list on p. 24 of `main_submission.pdf`, between "Anonymous 2026b" and "Bertsimas". Move `\bibliography` before `\appendix` and add `\FloatBarrier`/`\clearpage`.
4. **TMLR 2027 submission changes** (blog, 15 Dec 2026). Submissions from January 2027 require:
   - a **declaration of key claims** that must match the manuscript ("discrepancy … may be grounds for rejection");
   - a US$20 OpenReview fee;
   - rolling author quotas, which matter because P2 also goes to TMLR.

   Update VENUE.md. Draft the key-claims list now, from the corrected abstract (M1–M3).
5. **Abstract.**
   - It contains a citation (`\citep{companionP1}`). Remove it.
   - At about 300 words it carries too many numbers. Drop the opener/CI detail and keep one number per finding.
6. **Wordle contrasts, Holm statement.** The text says "adjusted p ≥ 0.19". Table 4 shows p values of 0.38–0.87; the 0.19 is the wave-1-vs-O priming contrast. Add that contrast to the table, or name it in the sentence.
7. **"Pooling … ratios of sums, which are unbiased"** (§3). A ratio of sums is consistent, not unbiased. Reword.
8. **The 40-answer comparison includes 11 pre-launch days.** WordleBot pre-launch days have only about 600–1,600 archive plays, with an undocumented recomputation (App. A.3). The sensitivity restricted to the 29 post-launch days (−0.52/−0.24) is reported. Make it the primary analysis, or state why it is not.
9. **Priming ablation (carried over from R2-M4).** It still changes two factors (example word and source-list statement), and no re-run was done. The text now states this correctly. It belongs in Limitations, and it should be kept out of the contributions list.
10. **Memorization probe (carried over from R2-M9).** Each answer list was probed by a single instance. The certificate is correctly scoped to "one transcript", but set-level (list-membership) knowledge, the contamination that matters for M3, is still unquantified. A list-membership probe is cheap and directly addresses M3.
11. **Sandboxing (carried over from R2-M6).** Enforcement is still by instruction plus audit. A further problem is that the verbatim prompts reveal the repository location to subjects ("nothing under /home/stelios/repos"). This is a pointer to where the answers live, even though the audits show it was never accessed. Future runs should use a sandbox. Say so explicitly as a limitation for both games, not only for Wordle (A.4).
12. **NYT data (carried over from R4-M8, partly resolved).**
    - Raw files are purged from git history, and only hashes and derived aggregates are kept (good).
    - However, the 2,017 days were re-fetched automatically on 27 Dec 2026 from endpoints whose terms prohibit automated collection without written permission, and permission was "not obtained".
    - State the legal or ethical basis relied on (e.g. a non-commercial research/fair-use rationale), or seek permission. TMLR's Ethics Guidelines expect this to be addressed in the ethics statement, not only in `DATA_ETHICS.md`.
13. **Kaggle data.**
    - The data come from a Hugging Face mirror (`ExtraJeff/final_homework`) identified "by schema and content, not by checksum".
    - CC BY-SA share-alike applies to any redistributed derived aggregates. State the licence of the released aggregates accordingly; the licence is currently "will be stated at publication".
    - TMLR licenses submissions under CC BY 4.0, so pick the code and data licence now.
14. **Ethics of AI subjects.** This is fine as written. Also note that the evaluated model and the authoring agents are the same model, *and* that the evaluator's harness exposed a research-program skill to subjects. Both are disclosed; keep both in Limitations.
15. **Human verification statement.** "The human author(s) reviewed the agents' outputs but did not re-derive the numbers by hand" is honest and should stay. Given TMLR's stated scrutiny of "largely LLM-generated" submissions, add which artefacts the human author personally inspected, for example a sample of transcripts and the referee rules.
16. **Bibliography hygiene.**
    - `dilger2023wordle` renders as "…Microcosm of life. luck, skill…". Protect the capitals with braces.
    - `cunanan2023wordle` was published at IJCAI 2023 (pp. 5541–5548, doi 10.24963/ijcai.2023/615). Cite the archival version.
    - `refs.bib` carries about 80 uncited entries inherited from the combined paper. This is harmless with BibTeX, but prune them before releasing the source.
    - The acknowledgments (full build) list the BattleshipQA authors as "Grand, Pepe, Tenenbaum and Andreas". The paper's author order is Grand, Pepe, Andreas, Tenenbaum.
17. **Keywords and appendix.** Keywords appear only in the full build. Table 11 (audit) is very wide at `\tiny`, so consider splitting it.
18. **Figure 3 / Table 3 legibility.** Label which Battleship rows are references and which are agents with distinct markers. In Table 3, "1 (def.)" should explain that the reference is the denominator.
19. **Effort reporting.** Battleship scratchpad session nB1 played 18 games in about 1 minute with a written solver. Mark scripted play in the tables, since B results for N are then a solver's, not the model's online reasoning.

---

## 5. Citation check (web-verified 28 Dec 2026)

| # | Key (as rendered) | Checked against | Result |
|---|---|---|---|
| 1 | grand2026battleship — Grand, Pepe, Andreas, Tenenbaum, ICLR 2026, arXiv 2510.20886 | arXiv abs page (v2, 6 Mar 2026, "Comments: ICLR 2026"); GitHub API for `gabegrand/battleship` | ✔ Authors, order and venue are correct. Licence = **MIT** (GitHub API). Commit `b98a4ba` exists (23 Apr 2026). The content description in §2 is incomplete (M6a). |
| 2 | dilger2023wordle — arXiv 2309.02110 | arXiv PDF / dblp | ✔ It exists. Title capitalization is broken in the rendering (minor 16). |
| 3 | golde2025mastermindeval — ICLR 2025 workshop; arXiv 2503.05891 | arXiv; ICLR 2025 RP4LLM workshop schedule | ✔ |
| 4 | abdulhai2025lmrlgym — ICML 2025, PMLR 267:126–153 | proceedings.mlr.press/v267/abdulhai25a | ✔ Pages match. |
| 5 | bertolazzi2023twenty — INLG 2023, pp. 153–162, doi 10.18653/v1/2023.inlg-main.11 | ACL Anthology 2023.inlg-main.11 | ✔ First page 153 confirmed. |
| 6 | bertsimas2025wordle — Oper. Res. 73(3):1384–1394 | INFORMS / dblp | ✔ |
| 7 | cunanan2023wordle — arXiv 2305.09111 | arXiv; dblp | ⚠ Also published at **IJCAI 2023**, pp. 5541–5548. Cite the archival version. |
| 8 | zong2024fool — ICML 2024, PMLR 235:62892–62913 | proceedings.mlr.press/v235/zong24b | ✔ |
| 9 | zhang2024gsm1k — NeurIPS 2024 D&B, doi 10.52202/079017-1485 | NeurIPS proceedings; proceedings.com/079017-1485 | ✔ Venue and DOI consistent (pages not independently confirmed). |
| 10 | chen2016bayes — JMLR 17(218):1–58 | jmlr.org/papers/v17/16-185 | ✔ |
| 11 | issa2020operational — IEEE TIT 66(3):1625–1657 | IEEE Xplore / dblp | ✔ |
| 12 | esposito2021generalization — IEEE TIT 67(8):4986–5004, doi 10.1109/TIT.2021.3085190 | IEEE Xplore; EPFL LINX list | ✔ |
| 13 | rothe2017question — NIPS 2017, pp. 1046–1055 | dblp conf/nips/RotheLG17 | ✔ |
| 14 | rothe2018people — Comput. Brain Behav. 1(1), doi 10.1007/s42113-018-0005-5 | Springer (vol. 1, issue 1, 2018) | ✔ (pages 69–89 not independently confirmed) |
| 15 | alvim2012gain — CSF 2012, doi 10.1109/CSF.2012.26 | ACM DL / author PDF / dblp | ✔ (pages not re-checked) |
| 16 | kagglewordle — Calvet Sisó, Kaggle "Wordle games dataset" | Kaggle page | ✔ The dataset and author exist. The CC BY-SA 4.0 licence could not be read (JS page) and is carried from round 1. |
| 17 | tmlr2026llmpolicy — TMLR editorial policies | jmlr.org/tmlr/editorial-policies.html | ✔ The page states "authors are fully responsible" and "LLMs are not eligible for authorship", exactly as paraphrased. |
| — | *Missing:* Grand et al. 2024 (LIPS, CogSci; arXiv 2402.19471); Xiao et al. 2024 (arXiv 2410.02829); Rikters & Reinsone 2024 (arXiv 2409.11112); DiSilvio et al. 2023 (in the bib, uncited) | arXiv / dblp | Add (M6b–c). |

No fabricated or mis-attributed entries were found among the 17 checked.

## 6. Carry-over from round 1 (Wordle material)

| Round-1 item | Status in P3 |
|---|---|
| R2-M1 "unbiased" baseline | ✔ Fixed ("outcome-inclusive, not shown representative"; composition checks) |
| R2-M2 certificate form | ✔ Fixed (one-sided bootstrap, bootstrap-t, distribution-free) |
| R2-M3 MCM rounding | ✔ Fixed (interval bounds; matched-rounding 1.55×) |
| R2-M4 priming ablation two factors | ◐ Disclosed, not re-run (minor 9) |
| R2-M5 clustering / multiplicity / equivalence | ✔ Fixed (instance-level, Holm, TOST) |
| R2-M6 blindness / sandbox | ◐ Audit added; no sandbox; prompts reveal the repo path (minor 11) |
| R2-M9 probe n = 1 | ◐ Scoped correctly; list-membership probe not done (minor 10, M3) |
| R2 minor 3 share of ceiling mixed | ✔ 71% after removal reported |
| R4-M6 Dilger / Wordle literature | ✔ Dilger cited; ✘ DiSilvio still uncited (M6c) |
| R4-M7 contamination literature | ✔ |
| R4-M8 NYT terms | ◐ History purged; fresh automated fetch without permission (minor 12) |
| R4-M9 per-account inferences | ✔ Aggregates only |
| R4-M10(b) AI-author build circulating | ✘ `main.pdf` with AI authors is public on GitHub (M5d) |
| R4-M12 one model / unspecified | ◐ Model now specified; still one model (M4) |

## 7. Strengths

- **Exact instruments.** Both games have exact blind baselines. Wordle has an exact guess-2 ceiling. Battleship has an exact factored posterior validated against explicit enumeration (to 5·10⁻¹⁴) and by chain-rule closure on every won game.
- **Decomposition.** Control is split into shot information, question gain and residual, with a measurable conversion loss. This separates "better informed" from "better at using information", which win rates cannot.
- **Contamination design.** The same-session transformed-then-published board order is a clever design: within-session learning and board knowledge would both favour H, and neither appears. Wordle adds post-cutoff, language-free and memorization-probe defenses.
- **Human data handling.** The human data are outcome-inclusive WordleBot data plus a complete, unselected BattleshipQA replay (0 mismatches, 21/21 design rows) that reproduces the published human F1.
- **Transparency.** Every session has a transcript and audit, deviations are counted, and NUMBERS.md gives full provenance. Limitations are stated where they bite, and the AI-use and conflict-of-interest disclosure is candid.
- **Clear writing** for the amount of material. The main body is about 15 pp. in TMLR format, which is appropriate.
