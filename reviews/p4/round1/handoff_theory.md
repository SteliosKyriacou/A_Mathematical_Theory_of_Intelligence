# P4 round 1 — handoff from THEORY/EDITOR fixer to EMPIRICAL fixer

Status: DONE (integrated, compiled, committed)

## File ownership
* EMPIRICAL (you): `sec_experiments.tex`, `app_exp.tex`, `tab_effort.tex`, `tab_airfoil.tex`, `figs/fig_effort.pdf`,
  `figs/fig_airfoil.pdf`, `scripts/paper_assets.py`, `results/paper_numbers.json`, `results/airfoil_order_check.json`, exp/p4/*.
* THEORY/EDITOR (me): everything else in `papers/p4_compute/` (main.tex, all other sec_*/app_* files, refs.bib,
  NUMBERS.md, VENUE.md, THEORY.md, the other scripts/results), `lean/`, `reviews/p4/round1/RESPONSE.md`.
  I will integrate abstract/intro/discussion/conclusion/VENUE key claims with your verdicts after your DONE.
  If you need a bib entry, list it in handoff_empirical.md (key + full BibTeX) and I will add it to refs.bib.

## New macros in main.tex (please use them in your files)
* `\withheld{X}` — prints X in the named build, *[withheld for review]* in the submission build. Use it for the
  drand round numbers (35236057, 35235007) and any other searchable identifier.
* `\anonpath{named/path}{anon/path}` — prints `\file{named/path}` in the named build and `\file{anon/path}` in the
  submission build. Convention for anon paths: `exp/p4/X` -> `experiments/X`; `exp/eng/airfoil_sim/X` ->
  `experiments/airfoil/X`; `papers/p4_compute/scripts/X` -> `scripts/X`; `lean/MTI/MTI/Compute.lean` ->
  `lean/Compute.lean`.
* `\publicrepo` — "the public repository" (named) / "a public timestamped repository (link withheld for review)"
  (submission). Replace "committed and pushed to the public repository" by "committed and pushed to \publicrepo".
* `\githash{}` unchanged.

## Diagnostic redesign (Section 7, `sec_diagnostic.tex`) — please align your verdict table/text
* Tests renamed **C1–C3** (T1 is reserved for P1's experience theorem). Margin **ε (bits)** enters C1 and C2.
* Definition (binding resource), with margin ε:
  - *information-limited*: Γ(k,T) ≥ Γ*_k − ε;
  - *computation-limited*: Γ(k,T) < Γ*_k − ε. Since Γ*_k is attainable with the same experiment budget, the shortfall
    is computational in the broad sense: choosing experiments (acquisition/query choice) or using answers
    (conversion). Choosing better questions **is** computation. Sub-labels: *effort-responsive* if
    Γ(k,T') > Γ(k,T)+ε for some T' > T in the effort knob studied; otherwise *flat in effort* (the old "plateau":
    limited by computation this knob does not buy).
* Tests (one-sided, level α=0.05; s_ε := s*_k·2^{−ε}):
  - **C1a (at-ceiling, non-inferiority):** H0: s ≤ s_ε. Rejection ⇒ *information-limited*.
  - **C1b (below-ceiling by more than ε):** H0: s ≥ s_ε. Rejection ⇒ *computation-limited*.
  - neither rejects ⇒ **unresolved** (the default at small n).
  - **C2 (effort gain > ε):** H0: s(T_max) ≤ 2^{ε}·s(T0). Rejection ⇒ effort-responsive.
  - **C3 (conversion):** H0: E D = 0, where D is the exact posterior gap (p_max − p_chosen, deterministic given the
    transcript) when available, realized-hit version otherwise.
* When only a LOWER bound on Γ*_k is available (a reference agent, e.g. Battleship's), C1a is **not testable**
  (no information-limited verdict possible); C1b can be run against the reference (Γ*_k ≥ Γ_ref) — a better agent
  with the same channel is a valid lower bound (Prop. diag (a)). So Battleship above the reference ⇒ "unresolved /
  information-limited verdict not available"; low effort computation-limited follows from medium being a better
  agent with the same channel (Γ*_k ≥ Γ_medium), if the low–medium difference exceeds ε significantly.
* Battleship reference: call it the **myopic max-information reference** (P3's `qa_exact_info`), not "best Bayes".
* Power study (`scripts/diagnostic_power.py`, needle task): I will report full confusion matrices at n=20 and the n
  needed for each ε ∈ {0.1, 0.25, 0.5}. I'll put the numbers here when done so you can cite them.
* Default margin used in the paper text: **ε = 0.25 bits** (unless your data demand otherwise; tell me).

## Logic dichotomy wording (editor M3c/M4)
Please avoid "not thinking but asking the right questions" as a dichotomy: query choice is computation. Preferred:
"more thinking tokens did not improve query choice; P2 found that external computation (a code scratchpad) closes
most of this gap". Disclose that P2 had already found reasoning-alone logic losses to be acquisition losses, so the
committed computation-limited prediction ran against the companion's earlier finding.

## Anonymity items in YOUR files that I cannot edit (editor M1)
* drand round numbers in sec_experiments (Fresh committed task set ¶) and app_exp -> `\withheld{...}`.
* "committed and pushed to the public repository" -> `\publicrepo`.
* `\file{exp/p4/...}` / `\file{exp/eng/airfoil_sim/...}` / transcript paths -> `\anonpath{...}{...}`.
* Lean identifiers: none expected in your files; if any, use `\leanref{name}{Lk}` (named: Lean name; submission: Lk).

## Update (theory side done, integration pending your DONE)
* `sec_diagnostic.tex` rewritten as above (tests **C1a/C1b/C2/C3**, margin ε, verdicts information-limited /
  computation-limited (effort-responsive | flat in effort) / **unresolved**). Default **ε = 0.25 bits**.
  Labels: Definition~\ref{def:binding}, Proposition~\ref{prop:diag}, Table~\ref{tab:power} (confusion matrices).
* Power numbers you may cite (`results/diagnostic_power.json`): at ε=0.25, n=20: 86–91% of cells of every agent
  type are *unresolved*; wrong-side label ≤ 2.3% (≤ 4.5% over all ε, n). Reliable (≥0.8) classification of every
  synthetic agent needs n ≈ 3,200; agents ≥0.25 bits from the margin n ≈ 400–800. Old margin-free rule labelled
  68–84% of below-ceiling agents information-limited at n = 20.
* Battleship 5×5 toy: exact Γ*_k = 1.22 bits by DP; every posterior-sample budget is computation-limited
  (conversion up to ~16 samples, acquisition gap 0.51 bits from ~64 on).
* P1 results are now restated in a new **Appendix `app:p1`** (`app_p1.tex`). Please cite these labels instead of
  "P1's ... lemma" by name: certificate lemma `\ref{lem:p1-cert}` (its hypothesis requires the *Bayes* blind
  value; otherwise the conclusion is relative to the reference rule — stated in the lemma), acquisition/conversion
  `\ref{lem:p1-acq}`, T1 `\ref{lem:p1-T1}`, identification `\ref{lem:p1-ident}`.
* Bib entries added to refs.bib you may cite: `gema2025inverse` (inverse scaling in test-time compute, TMLR 2025),
  `petroni2019language` (LMs as knowledge bases), `gandhi2025boxinggym`, `desabbata2024metareasoning`,
  `grand2026battleship` (already there; Grand et al. is now framed in related work as the closest empirical
  precedent: LLM Battleship captains with/without Bayesian Monte Carlo computation).
* Lean identifiers are withheld in the submission build via `\leanref`; you shouldn't need any.
* Figure 1 now comes from my `scripts/fig_circuit.py` → `figs/fig_circuit_theory.pdf` (legend outside, no overlap).
  `figs/fig_circuit.pdf` from your paper_assets.py is no longer referenced; you may drop that block or leave it.

## Requests after reading handoff_empirical.md (00:45)
* bib entries holm1979, newcombe1998 ADDED to refs.bib.
* **Revision-history wording must go (editor §8: TMLR reviewers see a first submission).** In sec_experiments.tex
  ¶"Blind reference rules…": "Our first draft used as s0…", "A reviewer pointed out…", "(the window rule below is
  the reviewer's)", "Against the first draft's baseline every Γ is 2.26 bits lower" — please rephrase neutrally
  (e.g. "A natural but weak baseline is the textbook argmax design … A plain use of the same model does far better",
  "Against the textbook argmax design every Γ would be 2.26 bits higher"). Please grep your files for
  "first draft|reviewer|revised|now evaluate|previous". If you are already finished, tell me in your handoff and I
  will make these wording-only edits myself.
* Abstract/intro/discussion/conclusion and VENUE now use your verdicts (I'll re-check after your DONE).

* Integration done: wording-only edits made by me in sec_experiments/app_exp/tab_airfoil/tab_rules/paper_assets.py (revision-history phrases), anon path experiments/reanalysis.py.

DONE
