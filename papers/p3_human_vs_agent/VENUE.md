# P3 — target venue, submission requirements and anonymity for `main_submission.pdf`

**Choice: Transactions on Machine Learning Research (TMLR).**

Why TMLR:
* The contribution is an evaluation methodology for AI agents with a human baseline (control in bits against exact
  blind baselines, an exact split of per-shot control, question quality under one posterior, certificates of outside
  information), applied to one model in depth and to five model configurations on the human channel. TMLR reviews for correctness of claims and evidence rather than significance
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

### Draft declaration of key claims (must match the abstract and Section 1; update if the paper changes)
1. Humans and language-model agents can be compared in one unit, control Γ = log2(s/s0) bits per shot, on identical
   Battleship boards with an exact blind baseline; an exact posterior splits per-shot control exactly into shot
   information, question gain and a residual with mean zero.
2. On the 18 BattleshipQA boards (humans: 0.76 bits per shot), claude-opus-5-5 without questions is close to humans with
   questions (differences beyond ±0.2 bits per shot excluded on board and captain resampling, beyond about ±0.3–0.4 once
   between-session variance is added) and exceeds the humans' shots-only proxy by 0.24–0.29; with formal questions
   answered at 92.5 % accuracy (independent or persistent errors) it leads by 0.32–0.50 (above zero with session
   variance only if the session SD is at most 0.22–0.24), with exact answers by 0.64–0.93.
3. Under the same posterior, its questions carry 1.32× the expected information and 1.68× the probability gain of the
   humans' translatable questions; its greedy-hit deficit is at most 0.07 bits per shot, the humans' about 0.5
   (0.48–0.52 depending on their unobserved board luck).
4. Making question errors persistent instead of independent did not detectably change its control.
5. Five Anthropic model configurations on the noisy persistent-error channel: Haiku 4.5 (no extended thinking) is below
   the humans (0.41 bits per shot, reasoning only); the four configurations with extended thinking reach 0.97–1.18
   (reasoning only) and 1.01–1.34 (scratchpad), converting 85–98 % of the control their own observations make attainable;
   above Haiku 5.5 the models are not separable with 18 boards; low reasoning effort matched medium for claude-opus-5-5
   (+0.01, CI −0.22 to 0.26).
6. For every model, the residual of hits against the exact posterior did not differ detectably between the published
   boards and symmetry-transformed copies (largest |difference| 0.11 bits per shot), including Haiku 4.5, whose knowledge
   cutoff precedes the human data (negative control).
7. All agents are Anthropic models; one to four sessions per condition, one scratchpad session per model, 18 boards.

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
* `main_submission.pdf` (TMLR, anonymous): 30 pages — main text to the Conclusion pp. 1–20 (multi-model section
  pp. 15–18), Ethics/AI, AI-contribution and reproducibility statements pp. 20–21, references pp. 21–24, appendices
  (proofs, Battleship incl. multi-model harness, contributions) pp. 25–30.
* `main.pdf` (JMLR style, named build): 39 pages — multi-model section from p. 19, Conclusion p. 26, references from
  p. 28, appendices from p. 32.
* Anonymized companion supplement: `papers/p1_theory/main_anon.pdf` and `supplement_anon.pdf` (built from P1).
