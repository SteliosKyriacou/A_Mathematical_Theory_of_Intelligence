# P3 — target venue and anonymity rules for `main_submission.pdf`

**Choice: Transactions on Machine Learning Research (TMLR).**

Why TMLR:
* The paper's contribution is an evaluation methodology for AI agents with a human baseline (control in bits against
  exact blind baselines, efficiency against attainable control, acquisition/conversion, certificates of outside
  information), applied to one model. TMLR reviews for correctness of claims and evidence rather than for
  significance thresholds, which suits a pilot-scale study whose claims are deliberately scoped (one model, 18 boards,
  few instances).
* No page limit (main body here ≈ 19 pages in JMLR format, 26 pages total in the TMLR submission build), so the
  forensic, protocol and audit material can stay in appendices of the same document.
* Consistency with the companion engineering paper (P2), which also targets TMLR and uses the same build template.

Alternatives considered:
* *Cognitive Science* / *Computational Brain & Behavior*: natural home for the human question-asking literature, but
  the human data here are secondary (third-party) and the novelty is on the measurement of AI agents.
* *Nature Human Behaviour*: would expect several model families, larger samples and a pre-registered design; the
  present evidence (one model, post hoc analyses) does not meet that bar.

TMLR anonymity rules applied in `main_submission.tex` (official `tmlr.sty`, anonymous submission mode, i.e. without
`[accepted]`/`[preprint]`):
* no author names or affiliations; acknowledgments and competing-interest statement omitted;
* repository URL replaced by "anonymized supplementary archive";
* companion papers P1/P2 cited as *Anonymous* (`companions_anon.bib`); in `main.pdf` they are cited as
  "Kyriacou and Claude (Anthropic) agents" (`companions_full.bib`);
* AI-use statement kept (TMLR LLM policy: LLMs are not authors; the author(s) take full responsibility).

Pending author decisions (not rendered): contact e-mail (TODO comment in `main.tex`); code/data licence ("will be
stated at publication").
