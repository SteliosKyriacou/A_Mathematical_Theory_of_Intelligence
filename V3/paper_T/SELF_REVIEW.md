# Paper T — internal self-review (one pass)

Scope: correctness of each theorem statement against `V3/theory/THEOREMS.md` and the Lean development,
consistency across sections, frozen notation (`V3/NOTATION.md`), build cleanliness, anonymity.

## Checks run
* Lean: `lake build` (18,513 jobs, success) and `lake env lean Axioms.lean` re-run in the worktree; output
  identical to `lean/axioms_output.txt` (176 theorems; only propext / Classical.choice / Quot.sound).
* `scripts/lean_coverage.py`: all 57 numbered results have a label in the sources; every Lean name cited in
  Table 5 occurs in the axiom audit; 41 results with a machine-checked part, 16 paper-only.
* Statements compared with Lean hypotheses: `gamma_unique` (A1–A4 on (0,1]², matches Thm 4.1),
  `five_term_identity` (needs s, s_q, s₀, s_∅ > 0 — statement of Thm 5.2 corrected to include s_∅ > 0),
  `knowledge_theorem` (S ≥ 0, Q stochastic — matches Thm 6.1(a)), `wrong_prior_bound` (matches Thm 5.4(iii),
  Cor. 6.3).
* Statements compared with THEOREMS.md: 4.1, 5.2, 5.3 (refuted "iff" stated as refuted, with the correct
  per-history and correct-belief versions), 5.4 (i)–(iv), 5.6 (a)–(f), 6.1 (a)–(f), 8.2–8.6, 10.11 (a)–(e),
  11.5 (i)–(v), 12.2–12.5.
* Numbers: every number traced in `NUMBERS.md`; tables rendered from JSON by script.
* Builds: main, main_anon, supplement, supplement_anon compile with no undefined references or citations and
  no multiply defined labels (supplement reads main labels from filtered `.aux` files).
* Anonymity: the anonymous PDFs contain no author name, affiliation, company, repository URL or commit hash
  (the only URL match is the third-party BattleshipQA repository in the bibliography).
* Wording: no revision-history wording in the paper sources.

## Fixes made in this pass
1. Thm 5.2: added the hypothesis s_∅ > 0 (required by the identity and by Lean).
2. Thm 6.1(b) innate counterexample: goal and numbers corrected to the script's instance
   (s₀ = 0.81, ignorant action's π-success 0.1, κ = 3.02).
3. Prop 7.5 (greedy): probability of success of tie-randomized greedy corrected to 2/(j+2) (greedy takes the
   partner bit after a relevant first bit).
4. Thm 10.3 proof in S6: description of the computation-price example aligned with `anatomy_compute.py`
   (5 worlds, 4 actions, 3 outcomes; belief class = posterior restricted to ≤ T_i worlds; decision class =
   best of ≤ T_d candidate actions).
5. Notation clashes removed: ε-maximizer → ϵ (ε is reserved for answer noise); η in Prop. noisy probes → ζ and
   prediction advantage → ι (η is the diagnostic margin); binary entropy in §11 written h₂.
6. Engineering example: ignorant agent's control from new experience 0.429 → 0.430 (0.4297).
7. Measurement: "matches E v(1−v) to three decimals" → "to within 10⁻³" (0.2310 vs 0.2304).
8. Supplement coverage table caption: testbed is the 4×4 board of `measurement.py`, not mini-Battleship.
9. Abstract: the wrong-prior sentence now states the bound as an interpretation-loss bound for a Bayesian.

## Known limitations (not fixed)
* Main text is 53 pages (plan target ~70); the supplement is 21 pages. Content of every plan section is present.
* The posterior-scored power analysis of the binding-resource diagnostic (ledger 12.7) is not computed; §12
  states the diagnostic rule and the sample-size formulas only.
* Lean for the sequential decomposition on explicit strategy trees (5.6(c)–(f)) and for 12.2(c) is not written.
