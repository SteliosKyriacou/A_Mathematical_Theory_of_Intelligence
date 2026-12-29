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

### Declaration of key claims (matches the revised text; TMLR Jan-2027 field)
1. Modelling a simulator as an unknown determined function in a class F, k adaptive calls add at most log2 N_F(k)
   bits to the revealable information of real experiments (Γ ≤ R_exp + R_sim(k)), with
   R_sim(k) ≤ log2 Σ_{i≤d} C(k,i)(ℓ−1)^i for Littlestone dimension d and ℓ answer levels. The count is known
   (Ben-David–Pál–Shalev-Shwartz; Rakhlin–Sridharan–Tewari), and bounding adaptive deterministic leakage by the number
   of transcripts is known in QIF (Köpf–Basin 2007); the Littlestone refinement as a bound for every goal is ours.
   On the bump (needle) priors behind the classical Lipschitz lower bound, k exact evaluations give Γ ≤ log2(k+1) for
   every goal; on general Lipschitz priors one exact evaluation can reveal unboundedly many bits.
2. A resource chain rule Γ*(m,k) ≤ min{Γ*_sim(k) + R_exp(m), Γ*_exp(m) + R_sim(k)} gives a lower bound on the number
   of real experiments that no number of calls to a wrong simulator can replace and on call–experiment exchange
   rates; the bounds are tight on an erasure-experiment instance and loose for single goals that use little of what
   an experiment reveals.
3. Computation-bounded control Γ*_T under four axioms satisfies Γ*_T ≤ Γ* ≤ R, a chain rule with experiments under
   hard-wiring, and computational garbling; Blackwell-equivalent channels can have different Γ*_T (an exact instance
   of a phenomenon known from usable information); an exact identity splits the distance to full information into
   information shortfall, computation shortfall and agent residual.
4. Raz's parity theorem restated in control units: below about n²/20 bits of memory the memory state's revealable
   information is at most (1−α)n + O(1), and control over predicting a fresh parity label vanishes although Γ* → 1
   bit (prediction form known from Garg–Raz–Tal 2018 §4.4; we give a short Fourier-sampling derivation).
5. A diagnostic with margin ε (non-inferiority and below-ceiling tests, effort-gain test, conversion test) labels an
   agent information-limited, computation-limited (effort-responsive or flat) or unresolved; in simulation at
   n = 20 per cell it returns "unresolved" for 86–91 % of cells and a wrong-side label in ≤ 2.3 %; reliable labels
   need n ≈ 400–3,200.
6. The finite deterministic core (12 statements) is machine-checked in Lean 4 (standard axioms only).
7. For claude-opus-5-5 (one model, 18–24 tasks per cell), thinking effort above medium produced no detectable gain
   in Battleship (medium→max +0.02 bits/shot, 95 % CI [−0.04, 0.08]), digital logic or airfoil design (maximum effort
   censored by refusals); low→medium raised Battleship control by 0.23 bits per shot [0.07, 0.44] through better
   question and shot choice (acquisition), with near-zero conversion loss.
8. With the references available, the diagnostic leaves all Battleship and logic cells unresolved at ε = 0.25 bits;
   the pre-specified prediction that logic is computation-limited is not supported, and on the evaluation tasks the
   agent matches a greedy Bayes reference (it ran against P2's earlier acquisition finding; external computation was
   not tested for logic in this paper).
9. On a fresh, beacon-committed and since revealed set of 24 airfoil tasks, XFOIL calls and the agent's own code
   raised success (A0 10/24 → A4 23/24; B0 16/24 → C8 24/24); without calls the agent beats an untuned thin-airfoil
   design rule by 0.56 bits (1.51 bits with its own code), attributable to knowledge or internal computation beyond
   that rule, not a certified outside channel.
10. All results use one model and 18–24 tasks per cell; verdicts are screens, not classifications.

## Anonymity rules applied in `main_submission.tex`
* No author names, affiliations, acknowledgments, competing-interest statement or repository URL; code and data are
  "the anonymized code and data archive supplied as supplementary material".
* Companions P1–P3 cited as *Anonymous* (`companions_anon.bib`); named in `main.pdf` (`companions_full.bib`).
* AI-use statement kept (TMLR LLM policy); CRediT table with "Human author(s)".
* Searchable identifiers withheld in the submission build: commit hashes and commitment SHA prefixes (`\githash`),
  drand round numbers (`\withheld`), repository paths (`\anonpath` → neutral archive paths `experiments/…`,
  `scripts/…`, `lean/Compute.lean`), Lean identifiers (`\leanref` → L1–L12), and the existence of the public
  repository (`\publicrepo` → "a public timestamped repository (link withheld for review)"). This is option (a) of
  the action editor's report; option (b) (declaring TMLR's contextual anonymity relaxation) remains an author
  decision. The anonymized supplementary archive must use the same neutral paths and a label→identifier map.
* Checked on the revised build (`pdftotext main_submission.pdf - | grep -iE 'kyriacou|stylianos|saisho|palo alto|/home|
  github.com/Stelios|35236057|35235007|MTI|chain_value|sim_priced_control|lean/MTI|exp/p4|p4_compute|public repository'`):
  see page counts below; the only GitHub URL is the third-party BattleshipQA code in the bibliography.

## AUTHOR DECISIONS PENDING
1. Venue (recommended: TMLR, as above).
2. Public repository visibility during double-blind review (same issue as P2/P3: the repository name equals P1's title
   and tracks named PDFs).
3. (Resolved) The fresh sets p4e and p4a have been revealed and verify (`exp/p4/COMMITMENTS.md`).
4. Contact e-mail (TODO comment in `main.tex`); code licence.

## Page counts (round-1 revision build)
* `main_submission.pdf` (TMLR, anonymous): 36 pages — main text pp. 1–23 (Section 7 diagnostic pp. 11–13,
  Section 9 experiments pp. 13–21, Related work pp. 21–22, Discussion pp. 22–23), Ethics/AI, AI-contribution and
  reproducibility statements pp. 24–25, references pp. 25–28, appendices (A results used from the companion theory
  p. 29, B proofs pp. 30–31, C experimental details pp. 32–35, D contributions p. 36).
* `main.pdf` (JMLR style, named, AI-author build): 48 pages — experiments from p. 18, Related work p. 28, Discussion
  p. 30, appendices from p. 39.
* Withheld in the anonymous build: see "Anonymity rules applied" above.
* anonymized archive: reanalysis_r1.py is shown as experiments/reanalysis.py in the submission build (avoid a revision hint).
