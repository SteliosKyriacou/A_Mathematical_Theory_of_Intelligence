# P3 — target venue, submission requirements and anonymity for `main_submission.pdf`

**Choice: Transactions on Machine Learning Research (TMLR).**

Why TMLR:
* The contribution is an evaluation methodology for AI agents with a human baseline (control in bits against exact
  blind baselines, an exact split of per-shot control, question quality under one posterior, certificates of outside
  information), applied to one model in depth and to six model configurations on the human channel. TMLR reviews for correctness of claims and evidence rather than significance
  thresholds, which suits a pilot-scale study whose claims are deliberately scoped (one developer's models, 18 boards,
  few sessions).
* No page limit; appendices follow the references, as the TMLR author guide requires, so the protocol, harness, proof
  and audit material stays in the same document (page counts: see the end of this file).
* Consistency with the companion engineering paper (P2), which also targets TMLR.

Alternatives considered: *Cognitive Science* / *Computational Brain & Behavior* (natural home for the human
question-asking literature, but the human data are third-party and the novelty is the measurement of AI agents);
*Nature Human Behaviour* (would expect models from several developers, larger samples and a pre-registered design).

## TMLR policies from January 2027 (blog "A Few More Policy Updates for 2027", 15 Dec 2026, read 28 Dec 2026)
* **US$20 submission fee** paid to OpenReview with every submission (also charged on desk rejection).
* **Rolling annual author quotas**: each submission counts against every author's quota for the following 365 days
  (generalized harmonic quota rule; doubled for active TMLR reviewers/AEs). P2 also goes to TMLR, so the human author's
  quota must cover both submissions in the same 365-day window.
* **Required declaration of key claims** in the submission form; the list must match the major claims of the paper
  ("discrepancy … may be grounds for rejection") and is public. Draft below.
* **Contextual relaxation of anonymity**: author identities of rejected or withdrawn 2027 submissions are revealed
  after review; submissions must still use the anonymous template unless anonymity would hamper the contribution.
* LLM policy (editorial policies page): LLMs are not eligible for authorship; authors are fully responsible.

### Draft declaration of key claims (must match the abstract and Section 1; checked line by line after the round-4 revision)
1. Humans and language-model agents can be compared in one unit, control Γ = log2(s/s0) bits per shot, on identical
   Battleship boards with an exact blind baseline; an exact posterior splits per-shot control exactly into shot
   information, question gain and a residual with mean zero.
2. On the 18 BattleshipQA boards (humans: 0.76 bits per shot), claude-opus-5-5 without questions is close to humans with
   questions: differences beyond ±0.2 bits per shot are excluded on board and captain resampling, and beyond about ±0.2
   (reasoning only, direct session-variance estimate) or ±0.4 (scratchpad program, one-df estimate) once between-session
   variance is added; it exceeds the humans' shots-only proxy by 0.24–0.29. With formal questions answered at 92.5 %
   accuracy (independent or persistent errors) it leads by 0.32–0.50, with exact answers by 0.64–0.93.
3. Under the same posterior, its questions carry 1.32× the expected information and 1.68× the probability gain of the
   humans' translatable questions; its greedy-hit deficit is at most 0.07 bits per shot, the humans' about 0.5
   (0.48–0.52 depending on their unobserved board luck).
4. Making question errors persistent instead of independent did not detectably change its control.
5. Six Anthropic model configurations, reasoning only on the noisy persistent-error channel (set P): Haiku 4.5, run
   without extended thinking because of a harness limitation, is below the humans (0.41 bits per shot); the five
   configurations with extended thinking reach 0.97–1.18 (1.01–1.34 for the single scratchpad programs). After adjusting
   for each model's realised wrong answers, the four configurations above Haiku 5.5 are not distinguishable on P
   (1.14–1.22, every pairwise interval including zero); on exact answers (set T) Opus 5.6 and Opus 5.5 at medium effort
   lead Sonnet 5.6 by 0.24–0.26 (Holm-adjusted over 57 model contrasts). Within one harness, medium and low effort for
   claude-opus-5-5 are equivalent within ±0.2 on P; with exact answers medium effort gained 0.15 (CI 0.06–0.23).
6. On exact answers (T), the differences between the thinking configurations are differences in acquisition (attainable
   control of their own observations), with near-complete conversion (greedy-hit deficits 0.01–0.11 bits per shot); on
   the noisy channel the between-model differences are not resolved into acquisition and conversion.
7. For every model, the residual of hits against the exact posterior did not differ detectably between the published
   boards and symmetry-transformed copies (raw or adjusted for answer luck; mean over the thinking configurations +0.01,
   equivalent to zero within ±0.1); by a planted-knowledge simulation each per-model test has 80 % power when board
   knowledge is used on about 4–7 % of shots. The boards have been public since November 2024, before every model's
   training-data cutoff, so no model serves as a negative control.
8. All agents are Anthropic models; one to four sessions per condition, one scratchpad session per model, 18 boards.

## Author decisions recorded by the agents in round 4
* Title changed, as the action editor suggested, from "…on Identical Battleship Games" to "Bits of Control: Humans and
  Language-Model Agents on Identical Battleship Boards" (the boards are identical; the channels differ). The P1 and P2
  bibliographies (`papers/p1_theory/refs.bib`, `papers/p2_engineering/companions_*.bib`) were updated to the new title;
  their PDFs must be rebuilt by the agents/authors responsible for them before any supplementary archive is cut.

## Anonymity rules applied in `main_submission.tex`
* Official `tmlr.sty` in anonymous submission mode (no `[accepted]`/`[preprint]`).
* No author names or affiliations; acknowledgments and competing-interest statement omitted; the contributions table
  caption no longer refers to acknowledgments in the anonymous build.
* No repository URL and no mention of the project's repository: code and data are "the anonymized code and data
  archive supplied as supplementary material" (the former clause "a public repository will be linked on acceptance"
  was removed because it was false).
* Companion papers P1/P2 cited as *Anonymous* (`companions_anon.bib`); in `main.pdf` they are cited as
  "Kyriacou and Claude (Anthropic) agents" (`companions_full.bib`).
* AI-use statement kept (TMLR LLM policy).
* Checked on the final build: the text layer of `main_submission.pdf` contains no "Kyriacou", "Stylianos", "Saisho",
  "Palo Alto", "/home", author GitHub URL or reference to the project's repository; PDF metadata has no Author/Title.

## AUTHOR DECISIONS PENDING (not changed by the agents; blocking items must be done before the OpenReview upload)
1. **PENDING — Public repository (blocking for double-blind).** `SteliosKyriacou/A_Mathematical_Theory_of_Intelligence`
   is public, tracks `main.pdf` (named, AI-author build) and `main_submission.pdf` with the same title, its name equals
   the title of the companion paper cited as "Anonymous", and its commit messages describe review rounds. TMLR requires
   that the submission not link to an identified version. Options: make the repository private for the review period,
   or remove the paper PDFs and serve the code to reviewers from an anonymized mirror built from a scrubbed copy.
   Repository visibility was **not** changed.
2. **PENDING — AI-author build.** `main.pdf` (human + four Claude roles as authors) should not be circulated publicly
   while the anonymous submission is under review.
3. **PENDING — Supplementary archive scrub.** Cut the ZIP with a scrub step (home path → `<HOME>`, user name → `<user>`)
   over *all* trees, including `exp/p3/transcripts/` and `exp/p3/multimodel/transcripts/` (and `sessions/`, whose CLI
   logs carry paths), then grep the ZIP for the user name and affiliation. Include `papers/p1_theory/main_anon.pdf` and `supplement_anon.pdf` (now built) and the anonymous P2
   build. Optional: rename `exp/p3/` → `exp/battleship/` in the archive (the paper's paths would then need the same
   change).
4. **PENDING — Named P1 preprint.** P1 (`main_submission.pdf`, named, JMLR) cites P3 by exact title and author. Either
   keep P1 from being publicly posted during TMLR review, or accept and record that a public named preprint will
   exist (TMLR allows it; P3 must not link to it).
5. **PENDING — Code/data licence.** The paper says the licence "will be stated in the supplementary archive"; no LICENSE
   file exists yet.
   TMLR publishes papers under CC BY 4.0. Choose a code licence (e.g. MIT), add LICENSE, and name it in
   the Ethics "Licence" paragraph.
6. **PENDING — Human verification statement.** Add to the Verification sentence of the AI Contribution Statement which
   artefacts the human author personally inspected (e.g. a sample of N transcripts, the referee rules, the translation
   table). Only the human author can supply this.
7. Contact e-mail (TODO comment in `main.tex`).

## Page counts (final build)
* `main_submission.pdf` (TMLR, anonymous): 33 pages — main text to the Conclusion pp. 1–22 (multi-model section
  pp. 15–21), Ethics/AI, AI-contribution and reproducibility statements pp. 22–24, references pp. 24–26, appendices
  (proofs, Battleship incl. multi-model harness and pairwise-contrast table, contributions) pp. 27–33.
* `main.pdf` (JMLR style, named build): 44 pages — multi-model section from p. 20, Conclusion p. 29, references from
  p. 32, appendices from p. 36.
* Anonymized companion supplement: `papers/p1_theory/main_anon.pdf` and `supplement_anon.pdf` (built from P1; must be
  rebuilt after the title change of P3 in P1's bibliography).
