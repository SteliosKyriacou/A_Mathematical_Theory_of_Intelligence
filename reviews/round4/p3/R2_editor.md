# TMLR — Round 4, Action Editor Report: P3

**Manuscript:** "Bits of Control: Humans and Language-Model Agents on Identical Battleship Games" (rewritten to cover only Battleship, with a new multi-model section).
**Builds reviewed:** `main_submission.pdf` (30 pp., official `tmlr.sty`, anonymous mode) and `main.pdf` (39 pp., named JMLR-style build). Both were built at 14:05 on 28 Dec 2026, which matches the sources.
**Files read:** all `*.tex`, `refs.bib`, `companions_*.bib`, `VENUE.md`, `NUMBERS.md`, both `.log`/`.blg` files, the text layers, metadata and decompressed streams of both PDFs, the P1/P2 bibs and PDFs, the local copy of Grand et al. (`exp/p3/raw/grand2025.txt`), and the round-3 editor report. I also ran read-only GitHub API queries on `gabegrand/battleship` and web checks on 28 Dec 2026.

---

## 1. Summary

The paper puts 42 BattleshipQA humans (126 games, 18 boards) and Anthropic LM agents on the same boards. It measures both in control Γ = log2(s/s0) bits per shot against an exact blind baseline. An exact posterior splits Γ into shot information, question gain and a zero-mean residual. Section 4 varies the question channel for one model (none, noisy independent, noisy persistent, exact). Section 5 (new) holds the channel at P (noisy, persistent errors, the closest match to the humans) and compares five configurations: Haiku 4.5 without thinking, Haiku 5.5, Sonnet 5.6, Opus 5.6, and Opus 5.5 at low effort. A contamination test compares the residual on published boards with that on symmetry-transformed copies.

The Battleship-only rewrite is clean. There are no Wordle leftovers in either PDF, the subject counts (77 = 25 + 52) agree everywhere, and the CRediT rows match the author block. Section 4 is careful and well hedged.

The new Section 5 adds three headline claims that the evidence does not support as stated:
- the Haiku 4.5 "negative control";
- "low effort matched medium";
- "the differences between models lie in acquisition".

All three appear in the abstract, the conclusion or the key-claims declaration. Under TMLR's claims-and-evidence criterion, and the new 2027 rule that a mismatched key-claims declaration can be grounds for rejection, they must be fixed before upload. Most of the fixes are rewording; one optional run would make the effort claim usable.

## 2. Recommendation

**Major revision before submission.** The changes are mostly to the text: three headline claims need rewording or removal and the key-claims declaration must be redrafted. The companion P1 PDFs also need rebuilding. Once those are done I expect the paper to be acceptable to TMLR: the Section 4 methodology is sound and well documented, and the claims are scoped honestly elsewhere.

---

## 3. MAJOR issues

### M1. The Haiku 4.5 "negative control" rests on a false premise (abstract, §1(v), §2, §5.1, §5.3, Table 7, §6, key claim 6)

The paper says Haiku 4.5's knowledge cutoff (Feb 2025) "precedes the human study" (abstract: "a model whose training data predate the human study"). Table 7 says instead that it "precedes the release of BattleshipQA (October 2025)". Three facts break the control:

1. **The boards were public long before Oct 2025.** The GitHub API shows that `gabegrand/battleship` was created on 2023-11-01. It was public by 2024, since the CogSci 2024 LIPS paper links it. The board file `experiments/collaborative/battleship-full-v1-boards.json` was added in commit `bec4f5b` on **2024-11-21** ("Update board generation for full experiment"). The per-board `board_B01..B18.txt` files were moved into `experiments/collaborative/contexts/` on 2025-02-20 (`d9e7020`). A model can exploit memory only through the boards, not through the human game file (released Oct 2025).
2. **Haiku 4.5's training-data cutoff is July 2025.** Anthropic's model page lists a reliable knowledge cutoff of Feb 2025 and a training-data cutoff of Jul 2025. The paper uses only the former. Boards public since Nov 2024 fall inside both windows.
3. **The date of the human study is not established.** The board-generation commit suggests the experiment was run in late 2024 or early 2025, so "training data predate the human study" is very likely false as well.

There is also a power problem. Haiku 4.5 asks almost no questions, converts only 47 % of its own information and wins 12/18 games. Its CI on the residual difference is 0.39 bits wide. A null result from a weak player says little about whether the test can detect memorization. The test has no **positive control**, for example an agent given the board for a known fraction of games, or a planted-knowledge simulation through the referee. Without one, the power of the residual test is unknown.

**Required:**
- Drop the "negative control" framing everywhere: abstract, §1(iv–v), §2 Contamination ("post-cutoff logic applied to the model"), §5.1, §5.3, Table 7 caption, §6, and key claim 6. Either state the dates correctly (boards public since Nov 2024; Haiku 4.5 training data to Jul 2025), or delete the claim.
- Add a positive control or a simulated power analysis showing what residual a player with partial board knowledge would produce. A cheap version: run the Bayes-greedy reference with board knowledge in a fraction β of shots, through the same analysis.

### M2. "Low reasoning effort matched medium effort" is confounded with the harness change (abstract, §1(iv), §5.2, §6, key claim 5)

Low effort was run in the new clean harness; medium effort was run in the earlier subagent harness. The paper's own harness check (medium effort in the new harness, 5 P boards) scored **+0.31** bits per shot above the earlier medium sessions (board CI 0.06–0.54). Against low effort in the new harness, medium effort scored **+0.14** (CI −0.17 to 0.31). If the new harness raises control by roughly 0.3, then a +0.01 difference across harnesses is consistent with low effort costing roughly 0.3. The text acknowledges that "the comparison also changes the harness". The abstract, introduction, discussion ("lowering the reasoning effort … did not change its control"; "did not cost control" in §5.2) and key claim 5 still state the effect as if it were established.

**Required:** do one of the following.
- (a) Run claude-opus-5-5 at medium effort in the new harness on all 18 P boards (4 reasoning-only sessions, plus T and B to match the other configurations).
- (b) Rewrite every occurrence as "no detectable difference between low effort (new harness) and medium effort (earlier harness); the contrast is confounded with a harness change whose own effect (+0.31, five games) is of the same size as the effects of interest". Then remove the claim from the abstract and from key claim 5, or qualify it there in the same words.

### M3. "Differences between thinking models lie mostly in acquisition" is not supported on the human-matched channel (§1(iv), §5.2 heading and text, §6, Conclusion)

The paper bases this claim on ε_conv = 0.85–0.93 on P. Back-computing Γ*_conv = Γ/ε_conv from Table 6 (A/P) gives:

| model | Γ | ε_conv | Γ*_conv (acquisition) | conversion loss |
|---|---|---|---|---|
| Haiku 5.5 | 0.97 | 0.86 | 1.13 | 0.16 |
| Sonnet 5.6 | 1.18 | 0.93 | 1.27 | 0.09 |
| Opus 5.6 | 1.11 | 0.85 | 1.31 | 0.20 |
| Opus 5.5 low | 1.09 | 0.87 | 1.25 | 0.16 |

On P, the spread in acquisition (0.18) and the spread in conversion loss (0.11) are of the same order. The Sonnet 5.6 versus Opus 5.6 ordering comes entirely from conversion, because Opus 5.6 acquires more but converts worse. On T the claim is more defensible (Γ*_conv spread 0.34). In any case, no interval is given for the decomposition differences, and the paper itself says the models above Haiku 5.5 "are not separable". A 15 % conversion loss is also hard to call "near-complete conversion", which is the Conclusion's wording.

**Required:**
- Report Γ*_conv and the conversion loss per model in Table 6, with paired-board CIs for the between-model contrasts in each component.
- Restrict the claim to T, or soften it to "most of each model's shortfall from the reference is acquisition; the between-model differences are not resolved into components".
- Fix the Conclusion sentence ("conversion was nearly complete and the differences lay in what the models chose to find out").

### M4. The key-claims declaration (VENUE.md) does not match the paper

TMLR 2027 policy (blog, 15 Dec 2026, verified): "The listed claims must match major claims made in the main body … Discrepancy … may be grounds for rejection", and the list is public.
- Claim 6 carries the false negative-control premise (M1).
- Claim 5 states the effort result without the harness confound (M2).
- The acquisition-versus-conversion claim made in the Conclusion and §1(iv) (M3) is missing from the list. Either declare it in its supported form or remove it from the paper.
- Abstract and claim 2 agree. Claim 5's "85–98 %" versus the abstract's "85–93 %" is fine (A only versus A+B), but say "A on P" and "A or B on P" explicitly.

**Required:** redraft the list after M1–M3, and check it against the abstract and §1 line by line.

### M5. The companion P1 PDFs are stale and cite P3 under its old Wordle title (cross-paper consistency)

`papers/p1_theory/refs.bib` has the new title, but every built P1 PDF still prints the old one:
- `main.pdf`: "…Humans and a language-model agent on identical **Wordle** and Battleship instances";
- `main_anon.pdf`, the anonymized copy that P3's submission says is "supplied as supplementary material": same old title;
- `main_submission.pdf`: same old title.

P2's PDFs are correct. The supplementary P1 copy therefore contradicts the paper it accompanies, and puts "Wordle" back into the submission package.

**Required:** rebuild all P1 variants, then grep every PDF in the supplementary package for "Wordle".

### M6. The novelty positioning misses the closest recent work on reasoning models and information seeking (§2)

Related work covers Grand et al. (2024, 2026) well, along with the cognitive-science question-asking literature and contamination methods. For the new multi-model claim (thinking versus no thinking, size and effort), however, it cites only Kaplan et al. (2020) and Snell et al. (2024). Missing:
- Pedrozo, Soares & de Oliveira (2026), *Do Reasoning Models Ask Better Questions? A Formal Information-Theoretic Analysis on Multi-Turn LLM Games*, arXiv:2601.17716 (AAAI 2026 NeusymBridge workshop). This directly compares CoT/reasoning and non-reasoning models on information gain per yes/no question, and finds that reasoning models gain more per turn. That is the paper's Haiku 4.5 → Haiku 5.5 finding in another domain.
- Choudhury et al., *BED-LLM: Intelligent Information Gathering with LLMs and Bayesian Experimental Design* (arXiv:2508.21184; ICLR 2026).
- Gandhi et al., *BoxingGym: Benchmarking Progress in Automated Experimental Design and Model Discovery* (arXiv:2501.01540).
- *GuessingGame: Measuring the Informativeness of Open-Ended Questions in LLMs* (EMNLP 2025), and *How Far Can LLMs Improve from Experience? … with Human Comparison* (EMNLP 2025). Both are human–LLM comparisons on information-seeking games.
- Optional: the "Bayesian Battleship Benchmark (B³)" (blog, Apr 2026). It is not peer reviewed, but it is a Battleship LLM evaluation that a reviewer may raise.

**Required:** add a short paragraph and state what is new relative to these works: exact posterior, a human baseline on identical instances, a channel-matched noisy-persistent condition, and the residual contamination test. Snell et al. was published at ICLR 2025 under a slightly different title ("…than Scaling Parameters for Reasoning"); update the entry.

---

## 4. Minor issues

1. **ε_conv > 1 not discussed.** Table 6's harness-check row (Opus 5.5 medium, new harness, 5 games) has ε_conv = 1.03, and Opus 5.5 low A/T has 1.00. §4.5 treats ε_conv > 1 as the trigger for the certificate (5) and discusses b1's 1.055 at length. Add one sentence saying that 5 games and board luck explain the value.
2. **Haiku 4.5 without thinking is a harness artefact, not a property of the model.** Haiku 4.5 supports extended thinking (Anthropic's model page). The confound is disclosed. Even so, the largest effect in Section 5 (+0.56) mixes generation and thinking. If any run is added, Haiku 4.5 with thinking (direct API) would separate them. If not, say in §5.1 that the omission is due to the harness and not the model.
3. **Title.** The games are not identical (the channels differ); the boards are. Suggest "…on Identical Battleship Boards". This is an author decision, so record it in `AUTHOR_DECISIONS.md`.
4. **Abstract.** It is 316 words and very number-dense. TMLR's 2026 "Increasing Emphasis on Clear Writing" update makes clarity part of acceptance. Suggest ≤ 220 words and one headline number per finding, leaving the session-variance qualifiers to §1.
5. **Anonymity, number of authors.** The submission says "the author's home directory" (§Ethics, App. B.7) and "with the human author" (Table 11), which reveals a single human author. Use "the authors'" or "a placeholder for the home directory".
6. **Model naming.** Both "claude-opus-5-5" and "Opus 5.5" are used, sometimes in the same paragraph (§5.2). Define the short names once (Table 6) and use them consistently.
7. **Figure 1.** Tick labels are rotated and very small at print size. Enlarge them or use horizontal grouped labels.
8. **Figure 2.** The open-circle error bar (upper limit 1.80) touches the y-axis maximum of 1.75 and may be clipped. Raise the y-limit.
9. **Unused Wordle bib entries.** `refs.bib` still has `bertsimas2025wordle`, `nytwordlebot`, `kagglewordle`, `dilger2023wordle`, `short2022wordle`, `cunanan2023wordle`, `lokshtanov2022wordle`, `rosenbaum2022wordle`, `disilvio2023wordle`, and the word-guessing-games entry (title l.1253). None is cited and none renders, but the file ships in the supplementary archive. Prune it to the 44 cited keys.
10. **Grand et al. (2026) author order.** The ICLR 2026 version (poster page and camera-ready PDF) lists Grand, Pepe, **Tenenbaum, Andreas**. arXiv's metadata lists Grand, Pepe, Andreas, Tenenbaum. The paper cites the ICLR version, so use the ICLR order in the bib and in the acknowledgments.
11. **"Set P was added after the other sets had been played"** (§4.2). Acceptable as a methods disclosure, since it records the design chronology rather than the manuscript's revision history. No revision-history wording was found in either PDF ("previous version", "revised", "reviewer", "round", "no longer" in a revision sense: none).
12. **Session variance in the abstract.** "beyond about ±0.4" is the B value; A is ±0.3. Write "±0.3–0.4", as in key claim 2.
13. **Contributions table in an anonymous TMLR build.** CRediT roles for Claude agents are fine as a disclosure, but TMLR says LLMs are not authors. Keep the caption wording "contributions" rather than "authors", as is done now.

---

## 5. Checks performed (pass/fail)

| check | result |
|---|---|
| "Wordle" in P3 sources (`*.tex`), both PDF text layers, VENUE.md, NUMBERS.md | **pass**: none rendered; only uncited bib entries remain (minor 9) |
| Undefined references or citations (`??`, log warnings) | **pass**: none; only font-shape warnings |
| Subject counts: 77 = 25 + 52 (46 analysed + 6 pilots); 21 player ids; 216 + 275 games | **pass**: consistent across acknowledgments, Ethics, Table 11, NUMBERS.md |
| CRediT roles versus author block (main.pdf): 4 Claude roles | **pass** |
| Anonymity of `main_submission.pdf`: text and decompressed streams for Kyriacou / Stylianos / stelios / Saisho / Palo Alto / /home / repo URL / stylianoskyriacou | **pass**: 0 hits. Metadata: no Author/Title (Creator tectonic). Residual: singular "author" (minor 5); companion title equals the public repo name (pending author decision 1 in VENUE.md, still blocking) |
| TMLR format: official `tmlr.sty`, anonymous mode, appendices after the references, AI-use statement, Ethics, Reproducibility | **pass** |
| 2027 TMLR policy facts in VENUE.md (fee, quotas, key claims, anonymity relaxation) | **pass**: verified against blog.tmlr.org, 15 Dec 2026 |
| Key-claims declaration matches the paper | **fail** (M4) |
| Page counts in VENUE.md (30 / 39; multi-model pp. 15–18; Conclusion p. 20) | **pass** |
| Consistency with P2 (title of P3, terminology: experience theorem, revealable information, attainable control, certificate lemma, εK = αχ) | **pass** |
| Consistency with P1 | **fail**: stale PDFs with the old Wordle title (M5); terminology consistent |
| Ethics / AI statements (licence of the human data, subject blindness, conflict with the developer, TMLR LLM policy) | **pass**; licence and human-verification sentence still pending author decisions 5–6 |
| Revision-history wording | **pass** |

## 6. Citation check (web-verified 28 Dec 2026)

| key | verified | notes |
|---|---|---|
| grand2026battleship | ICLR 2026 (oral/poster), arXiv:2510.20886 | author order differs from ICLR version (minor 10) |
| grand2024loose | CogSci 2024, arXiv:2402.19471; Grand, Pepe, Andreas, Tenenbaum | ✔ |
| abdulhai2025lmrlgym | ICML 2025, PMLR 267:126–153 | ✔ |
| golde2025mastermindeval | arXiv:2503.05891, ICLR 2025 Workshop on Reasoning and Planning for LLMs | ✔ |
| paglieri2025balrog | ICLR 2025 | ✔ |
| bertolazzi2023twenty | INLG 2023, pp. 153–162 | ✔ |
| snell2024scaling | arXiv:2408.03314; published ICLR 2025 with modified title | update (M6) |
| zong2024fool | ICML 2024, PMLR 235:62892–62913 | ✔ |
| zhang2024gsm1k | NeurIPS 2024 D&B, pp. 46819–46836, doi 10.52202/079017-1485 | ✔ |
| meder2012information | JDM 7(2):119–148 | ✔ |
| esposito2021generalization | IEEE TIT 67(8):4986–5004 | ✔ |
| chen2016bayes | JMLR 17(218):1–58 | ✔ |
| rothe2018people | Comput. Brain & Behav. 1(1):69–89 | ✔ |
| deng2024investigating | NAACL 2024, pp. 8706–8719 | ✔ |
| roberts2024cutoff | ICLR 2024 | ✔ |
| alvim2012gain | CSF 2012, pp. 265–279 | ✔ |
| rainforth2024modern | Stat. Sci. 39(1):100–114 (Crossref) | ✔ |
| nelson2005finding | Psych. Rev. 112(4):979–999 (Crossref) | ✔ |
| crupi2018generalized | Cogn. Sci. 42(5):1410–1456 (Crossref) | ✔ |

That is 19 entries checked: 17 fully correct, 1 with the wrong author order, 1 outdated venue. No fabricated entries were found.

## 7. Significance and novelty (for the AE's decision letter)

- **What is new relative to Grand et al.:**
  - an exact posterior in place of a sampled one, used for both humans and agents;
  - a success-based measure referred to an exact blind baseline, with an exact three-way split;
  - control of the agent's channel, including a persistent-error condition modelled on a human partner;
  - question quality for both populations scored under one posterior (1.32× EIG, 1.68× PG);
  - a transformed-board residual test for contamination.

  This is a solid evaluation-methodology contribution with a genuine human baseline. The paper honestly concedes that the worst-case (maximal-leakage) quantities of the theory are not binding in Battleship (§1, §3). Reviewers will therefore read the information-theoretic framing mainly as normalization and decomposition. That is acceptable for TMLR, but the framing should not be oversold.
- **Multi-model section:** an interesting addition, but small. It has 5 configurations from one developer, 18 boards and 1–4 sessions, and the largest effect is confounded with thinking. Its strongest finding is "one step, then a plateau within resolution", which the paper reports correctly. The three over-reaching sentences (M1–M3) are the problem, not the data.
- **Length and structure:** the main text is 20 pages and dense, but well organized (framework → one model × channels → many models × one channel → discussion). §4 could shed about one page by moving the phase re-weighting and F1 paragraphs to the appendix.

## 8. Blocking author decisions (unchanged from VENUE.md, still open)

Public repository visibility (decision 1), circulation of the AI-author build (2), supplementary-archive scrub (3), named P1 preprint (4), code licence (5), human-verification sentence (6), contact e-mail (7). Decision 3 should now also cover the stale P1 PDFs (M5).
