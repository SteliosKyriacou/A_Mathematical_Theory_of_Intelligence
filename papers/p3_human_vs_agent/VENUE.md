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
3. On the same 40 Wordle answers the agent (claude-opus-5-5) needed 0.26–0.56 fewer guesses than the human sample, a
   difference of the size of the value of knowing the answer list (0.48 guesses for an information-greedy solver); the
   comparison does not separate inference from prior knowledge.
4. On the 18 BattleshipQA boards (humans: 0.76 bits per shot), the agent without questions is equivalent to humans with
   questions within ±0.2 bits per shot and exceeds the humans' shots-only proxy by 0.24–0.29; with formal questions
   answered at 92.5 % accuracy (independent or persistent errors) it leads by 0.32–0.50, with exact answers by 0.64–0.93.
5. Under the same posterior, the agent's questions carry 1.32× the expected information and 1.68× the probability gain
   of the humans' translatable questions; its greedy-hit deficit is at most 0.07 bits per shot, the humans' at least 0.52.
6. Making question errors persistent instead of independent did not detectably change the agent's control.
7. Reasoning-only play showed no detectable advantage on the published boards over symmetry-transformed copies.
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

## AUTHOR DECISIONS PENDING (not changed by the agents)
1. **Public repository (blocking for double-blind).** `SteliosKyriacou/A_Mathematical_Theory_of_Intelligence` is public,
   tracks `main.pdf` (named, AI-author build) and `main_submission.pdf` with the same title, and its name equals the
   title of the companion paper cited as "Anonymous". TMLR requires that the submission not link to an identified
   version. Options: make the repository private for the review period, or remove the paper PDFs and serve the code to
   reviewers from an anonymized mirror (e.g. anonymous.4open.science) built from a scrubbed copy. Repository visibility
   was **not** changed.
2. **AI-author build.** `main.pdf` (human + four Claude roles as authors) should not be circulated publicly while the
   anonymous submission is under review.
3. **Supplementary archive.** Build it with a scrub step (home path → `<HOME>`, user name → `<user>`). The P3 transcripts
   and prompts are already scrubbed (`exp/p3/transcripts/`); other trees (e.g. `exp/transcripts/` for Wordle, fetch
   logs) still contain the author's home path and must be scrubbed when the archive is cut.
4. **Code/data licence.** The paper says the licence "will be stated in the supplementary archive"; no LICENSE file
   exists yet. Derived Kaggle aggregates must be CC BY-SA 4.0 (share-alike; licence verified on the Kaggle record on
   28 Dec 2026). TMLR publishes papers under CC BY 4.0. Choose a code licence (e.g. MIT) and add LICENSE before submission.
5. **Human verification statement.** The statement could list the artefacts the human author personally inspected
   (e.g. a sample of transcripts, the referee rules). Only the human author can supply this.
6. **NYT data.** The ethics statement says plainly that permission was not sought, no legal advice was taken, and the
   aggregates will be removed on request; the author may prefer to request permission before submission.
7. Contact e-mail (TODO comment in `main.tex`).

## Page counts (round-2 build)
* `main_submission.pdf` (TMLR, anonymous): 33 pages — main text with Ethics/AI, AI-contribution and reproducibility
  statements pp. 1–20, references pp. 21–24, appendices (proofs, Wordle, Battleship, contributions) pp. 25–33.
* `main.pdf` (JMLR style, named build): 44 pages — references from p. 28, appendices from p. 33.
