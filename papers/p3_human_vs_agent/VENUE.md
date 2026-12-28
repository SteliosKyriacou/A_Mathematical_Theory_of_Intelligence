# P3 — target venue, submission requirements and anonymity for `main_submission.pdf`

**Choice: Transactions on Machine Learning Research (TMLR).**

Why TMLR:
* The contribution is an evaluation methodology for AI agents with a human baseline (control in bits against exact
  blind baselines, an exact split of per-shot control, question quality under one posterior, certificates of outside
  information), applied to one model. TMLR reviews for correctness of claims and evidence rather than significance
  thresholds, which suits a pilot-scale study whose claims are deliberately scoped (one model, 18 boards, few sessions).
* No page limit; appendices follow the references, as the TMLR author guide requires, so the forensic, protocol, proof
  and audit material stays in the same document (page counts: see the end of this file).
* Consistency with the companion engineering paper (P2), which also targets TMLR.

Alternatives considered: *Cognitive Science* / *Computational Brain & Behavior* (natural home for the human
question-asking literature, but the human data are third-party and the novelty is the measurement of AI agents);
*Nature Human Behaviour* (would expect several model families, larger samples and a pre-registered design).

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
1. Humans and a language-model agent can be compared in one unit, control Γ = log2(s/s0) bits, on identical instances
   of Wordle and Battleship with exact blind baselines; for Battleship an exact posterior splits per-shot control
   exactly into shot information, question gain and a residual with mean zero.
2. In WordleBot's outcome-inclusive 2022 plays, first-guess wins certify at least 2.65 worst-case bits of outside
   information (one-sided 95 %; 1.61 distribution-free), and humans reach 75 % of the exact two-guess ceiling.
3. On the same 40 Wordle answers the agent (claude-opus-5-5) needed 0.56 fewer guesses than the human sample when told
   the answer list (two-stage 95 % CI 0.31–0.80) and 0.26 without that statement (two-stage interval reaches +0.01, i.e.
   includes 0), a difference of the size of the value of knowing the answer list (0.48 guesses for an
   information-greedy solver; a word-frequency prior recovers 0.20–0.25 of it); the comparison does not separate
   inference from prior knowledge.
4. On the 18 BattleshipQA boards (humans: 0.76 bits per shot), the agent without questions is close to humans with
   questions (differences beyond ±0.2 bits per shot excluded on board and captain resampling, beyond about ±0.3–0.4 once
   between-session variance is added) and exceeds the humans' shots-only proxy by 0.24–0.29; with formal questions
   answered at 92.5 % accuracy (independent or persistent errors) it leads by 0.32–0.50 (above zero with session
   variance only if the session SD is at most 0.22–0.24), with exact answers by 0.64–0.93.
5. Under the same posterior, the agent's questions carry 1.32× the expected information and 1.68× the probability gain
   of the humans' translatable questions; its greedy-hit deficit is at most 0.07 bits per shot, the humans' about 0.5
   (0.48–0.52 depending on their unobserved board luck).
6. Making question errors persistent instead of independent did not detectably change the agent's control.
7. Reasoning-only play showed no detectable advantage in control or in the shot residual on the published boards over
   symmetry-transformed copies.
8a. Self-reporting is a measured channel: tweeted first-try rates are about 1.55 times WordleBot's at matched rounding,
   and single-tweet users exceed the guess-2 ceiling 5.7-fold.
8b. A date-cued memorization probe certifies 7.29 worst-case bits of recall per item for the model (one transcript).
8. All agent results concern one model, one to four sessions per Battleship condition and 3–8 instances per Wordle set.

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
   over *all* trees, including `exp/transcripts/` (Wordle) and the fetch logs, then grep the ZIP for the user name and
   affiliation. Include `papers/p1_theory/main_anon.pdf` and `supplement_anon.pdf` (now built) and the anonymous P2
   build. Optional: rename `exp/p3/` → `exp/battleship/` and `exp/v2/` → `exp/wordle/` in the archive (the paper's paths
   would then need the same change); script/output names with `r1`/`r2` have already been neutralized in the repository.
4. **PENDING — Named P1 preprint.** P1 (`main_submission.pdf`, named, JMLR) cites P3 by exact title and author. Either
   keep P1 from being publicly posted during TMLR review, or accept and record that a public named preprint will
   exist (TMLR allows it; P3 must not link to it).
5. **PENDING — Code/data licence.** The paper says the licence "will be stated in the supplementary archive"; no LICENSE
   file exists yet. Derived Kaggle aggregates must be CC BY-SA 4.0 (share-alike; licence verified on the Kaggle record
   on 28 Dec 2026). TMLR publishes papers under CC BY 4.0. Choose a code licence (e.g. MIT), add LICENSE, and name it in
   the Ethics "Licence" paragraph.
6. **PENDING — Human verification statement.** Add to the Verification sentence of the AI Contribution Statement which
   artefacts the human author personally inspected (e.g. a sample of N transcripts, the referee rules, the translation
   table). Only the human author can supply this.
7. **PENDING — NYT data.** The ethics statement says permission was not sought, no legal advice was taken, and the
   aggregates will be removed on request; the author may prefer to request permission before submission. Also decide
   whether to add "(raw files briefly present in a public repository were purged)" to the statement (editor O8).
8. Contact e-mail (TODO comment in `main.tex`).

## Page counts (final build)
* `main_submission.pdf` (TMLR, anonymous): 36 pages — main text to the Conclusion pp. 1–21, Ethics/AI,
  AI-contribution and reproducibility statements pp. 21–22, references pp. 23–26, appendices (proofs, Wordle,
  Battleship, contributions) pp. 27–36.
* `main.pdf` (JMLR style, named build): 46 pages — references from p. 30, appendices from p. 35.
* Anonymized companion supplement: `papers/p1_theory/main_anon.pdf` (35 pp.) and `supplement_anon.pdf` (4 pp.);
  text layer and metadata checked (no name, affiliation, URL, acknowledgments; companions cited as Anonymous).
