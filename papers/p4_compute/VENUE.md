# P4 — target venue, anonymity and page counts

**Choice: Transactions on Machine Learning Research (TMLR), anonymized submission** (`main_submission.tex` →
`main_submission.pdf`, official `tmlr.sty` in its anonymous mode, copied from `papers/p3_human_vs_agent`).
The named build `main.tex` → `main.pdf` uses the JMLR style and lists the four Claude agent roles as authors at the
human author's direction (not submittable to TMLR or JMLR, whose policies exclude LLM authors).

## Why TMLR rather than JMLR
* **Mixed contribution.** P4 combines theory (simulator-priced control, resource chain rule, Γ*_T axioms, memory
  corollary), a Lean-checked core, and pilot-scale agent experiments whose claims are deliberately scoped (one model,
  18–24 tasks per cell) and include a failed prediction. TMLR reviews for correctness of claims and evidence rather than
  significance thresholds, which suits a paper whose empirical half is honest but small; JMLR would expect either a
  larger theory contribution or a much larger empirical study.
* **Length.** TMLR has no page limit and requires appendices after the references, so full proofs and the experimental
  protocol stay in one document; the main text (to the Discussion) is 17 pages in the TMLR build. JMLR's
  ~35-page soft limit would also be met, but its format would add ~35 % (named build: 34 pages).
* **Consistency with companions.** P2 and P3 target TMLR; P1 targets JMLR. P4 is closer to P2/P3 in evidence
  standard and to P1 in theory; the deciding factor was the empirical half.
* **Novelty claims are modest by design.** Several results are restatements of known theorems in control units
  (adaptive Sauer–Shelah, the Lipschitz lower bound, Raz); TMLR's criterion ("claims supported, of interest to some of
  the community") fits better than JMLR's emphasis on significance.

Alternative considered: JMLR (non-anonymous, consistent with P1). Recommended default if the author prefers a single
venue for all theory: submit P4 to JMLR after a larger multi-model study (≥ 3 developers, ≥ 100 tasks per cell).

## TMLR 2027 policies (summarized from `papers/p3_human_vs_agent/VENUE.md`)
US$20 submission fee; rolling 365-day author quotas (P2, P3 and P4 would all count against the human author's quota);
mandatory declaration of key claims (draft below); LLMs not eligible for authorship.

### Draft declaration of key claims
1. Modelling a simulator as an unknown determined function in a class F, k adaptive calls add at most log2 N_F(k) bits
   to the revealable information of real experiments (Γ ≤ R_exp + R_sim(k)), with R_sim(k) ≤ log2 Σ_{i≤d} C(k,i)(m−1)^i
   for Littlestone dimension d (the count is known; the control statement is ours); k exact evaluations of a Lipschitz
   function give Γ ≤ log2(k+1) for every goal (classical lower bound restated).
2. A resource chain rule Γ*(m,k) ≤ min{Γ*_sim(k) + R_exp(m), Γ*_exp(m) + R_sim(k)} implies experiments that no number
   of simulator calls can replace when the simulator is wrong, and lower bounds on exchange rates.
3. Computation-bounded control Γ*_T under four axioms satisfies a chain rule with experiments; Blackwell-equivalent
   channels can have different Γ*_T; Raz's parity theorem implies vanishing prediction control for memory below cn².
4. The finite deterministic core (12 statements) is machine-checked in Lean 4.
5. For claude-opus-5-5, raising thinking effort from medium to maximum (≈7× output tokens) did not raise control in
   Battleship or digital logic; low→medium raised Battleship control by 0.23 bits per shot (acquisition).
6. The pre-specified prediction that digital logic is computation-limited failed: success was below the Bayes-query
   ceiling at every effort and flat in effort; the deficit is in query choice.
7. On a fresh, beacon-committed set of 24 airfoil tasks, XFOIL calls were worth 0.22–0.60 bits each relative to the
   same condition without calls, and success without calls certifies ≥ 2.82 bits of knowledge beyond the textbook model.
8. All results use one model and 18–24 tasks per cell.

## Anonymity rules applied in `main_submission.tex`
* No author names, affiliations, acknowledgments, competing-interest statement or repository URL; code and data are
  "the anonymized code and data archive supplied as supplementary material".
* Companions P1–P3 cited as *Anonymous* (`companions_anon.bib`); named in `main.pdf` (`companions_full.bib`).
* AI-use statement kept (TMLR LLM policy); CRediT table with "Human author(s)".
* Checked on the draft v0 build (`pdftotext main_submission.pdf - | grep -i 'kyriacou|stylianos|saisho|palo alto|/home'`):
  no hits; the only GitHub URL is the third-party BattleshipQA code in the bibliography; PDF metadata has no author.

## AUTHOR DECISIONS PENDING
1. Venue (recommended: TMLR, as above).
2. Public repository visibility during double-blind review (same issue as P2/P3: the repository name equals P1's title
   and tracks named PDFs).
3. Reveal of the fresh sets p4e and p4a after review (commands in `exp/p4/COMMITMENTS.md`).
4. Contact e-mail (TODO comment in `main.tex`); code licence.

## Page counts (draft v0 build)
* `main_submission.pdf` (TMLR, anonymous): 25 pages — main text pp. 1–17 (Section 9 experiments pp. 11–16, Discussion
  pp. 16–17), Ethics/AI, AI-contribution and reproducibility statements pp. 18, references pp. 19–21, appendices
  (A proofs pp. 22–23, B experimental details p. 24, C contributions p. 25).
* `main.pdf` (JMLR style, named, AI-author build): 34 pages — experiments from p. 14, Discussion p. 22, references
  from p. 25, appendices after.
* Commit hashes and commitment SHA prefixes are rendered as "[withheld for review]" in the anonymous build
  (`\githash` macro), because they are searchable in the public repository.
