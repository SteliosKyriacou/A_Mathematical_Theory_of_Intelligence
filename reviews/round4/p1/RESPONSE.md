# Response to the round-4 reports on P1, *A Mathematical Theory of Intelligence*

Reports: `R1_theory.md` (minor revision; 4 major, 15 minor) and `R2_lean_editor.md` (major revision; 10 major items),
plus item 3 of `reviews/round4/p2/R1_final.md` (P1's "info-max" label). Section numbers below are those of the
revised `main_submission.pdf` (42 pp, down from 53; supplement 26 pp, up from 14).

New order of the main text: 1 Introduction, 2 Related Work, 3 Agent–World System, 4 One-Shot Bounds (with the
Battleship ceiling, 4.4), 5 Why Revealable Information? The α-Family, 6 The Value of r Worst-Case Bits (strip
instance, 6.1), 7 Rates in an Uncooperative World, 8 Consistency Checks and Illustrations on Engineering Families,
9 Pricing Computation, 10 Machine-Checked Formalization, 11 Discussion, 12 Conclusion. Supplement: S1 Lean map
(now also the complete not-machine-checked list), S2 synthetic checks, S3 α-family proofs, S4 value proofs and
numerical checks, S5 rates proofs (now including the exponent theorem), **S6** further known bounds, small
extensions and certificates (moved from the main text), **S7** why computation is the open question / P vs NP
(moved), **S8** proofs for Sections 3–4 (the former Appendix A).

## R1 (theory referee)

**Major 1 (attribution of the α-control bound and the two levels).** Fixed.
- Thm `alphacontrol` is now labelled "known: Esposito–Gastpar–Issa (2021), Cor. 1"; the remark after it states their
  bound and the instantiation (X = θ, Y = (o, a), success event via an auxiliary uniform variable, P_X(E_y) ≤ s₀).
  Checked in arXiv 1912.01439v3: Corollary 1, Eqs. (51)–(54); we cite "Corollary 1" only, which holds in both versions.
- Thm `twolevel` is labelled "(a)–(b) known for guessing goals: Issa–Wagner–Kamath, Sec. VI-A". **Verified in the
  journal version** (IEEE TIT 66(3), 2020, pp. 1625–1657, author copy at par.nsf.gov/servlets/purl/10164324):
  Section VI-A "Shannon Capacity", Definition 7 (recoverable leakage, eq. (78)), Theorem 12, Example 12 (BEC,
  L = log(2 − ε) > C), Theorem 4 (several guesses), Theorem 5 (maximal gain leakage). Note: in the journal version
  Theorem 12 already holds **for every fixed 0 < ε < 1** (via the strong converse), not only as ε → 0 as in arXiv v1.
  So the fixed-reliability statement itself is IWK's for guessing goals; we claim as new only the extension to
  [0,1]-valued gains with blind value s₀, the non-asymptotic converse Γ* ≤ nC_α + (α−1)⁻¹ log(1/σ) at every n,
  and the interpolation (c). Stated at the theorem, in Related Work ("Known results used here"), in the
  introduction (first bullet) and at the start of Section 7, which now quotes IWK's "coding, of which there is
  generally none" observation.
- IWK Thm 5 is cited at Thm `charR`(i) next to Alvim et al. (2014).
- Introduction: the old "What is and is not new" list and contribution 4 are replaced; "the two-level statement" is
  no longer claimed.

**Major 2 (anatomy is an identity; GRV description).** Fixed. The theorem is renamed "Decomposition of the price";
the sentence before it now says the split is an identity and that the content is the identification of the adaptive
drift term and the corollaries (strict gap, isolated matched points, erasures, noisy probes). The paragraph after it
states that for a single uncoded use all three conditions are GRV's (capacity-achieving source, information-lossless
decoder, test-channel end-to-end law); Related Work says the same.

**Major 3 ("all of the price is drift").** Fixed. Recomputed with the new script
`papers/p1_theory/scripts/rates/e8_cells_strip.py` (closed forms I(θ;H) = k h(q), I(θ;a) = h(kq) − q h(k)):
at k = 0.5, q = 0.17 the price 0.262 = drift 0.171 + garbling 0.079 + mismatch 0.011 (R1's numbers reproduced);
at k = 1 all drift (0.342). The text now says "At k = 1 all of the price is drift", gives the k = 0.5 split, and adds
that time-sharing between vertices of D* creates garbling and mismatch; the sonar sentence says the same. S5 updated.

**Major 4 (predictions framing).** Fixed. Section 8 is retitled "Consistency Checks and Illustrations on Engineering
Families". The 939 checks are described as a pipeline validation that cannot fail except by a bug or a mis-specified
Λ; the informative content is the size of the V-versus-ceiling gap. The raw AI number (condition B, k = 16:
0.989 [0.976, 0.996], above V(2¹⁶) = 0.969) is reported next to the control-variate estimate 0.960 [0.937, 0.994],
with the reason (prior-average bound; the 20 tasks are easier, info-max 0.965 on them vs 0.937 over the prior).
Goal dependence is framed as an existence result illustrated, not tested; the evidence for the one-step heuristic is
stated as mixed. The intro no longer says "predictions tested"; the abstract says "check two consequences".

**Minor 1–15.** All addressed:
1. c = c(π, E, d, D, k). 2. Closing sentence of Thm `coding` rewritten (expected distortion under either budget;
excess distortion under a hard budget only); the R_π(D*(k)) sentence deleted. 3. "If d_max ≤ 1 (otherwise rescale)".
4. (G2) now says γ₂ is replaced by min(γ₂, γ′) for experiments of smaller capacity. 5. Prop. `adaptivity`(iii)
marked classical, credited to Chernoff (1952, 1959), Wald–Wolfowitz (1948), Tartakovsky–Nikiforov–Basseville (2014);
"new as stated" limited to (i)–(ii). 6. Added Cohen–Zhao (TIT 61(3) 2015; TSP 63(11) 2015), noisy twenty questions
(Jedynak–Frazier–Sznitman 2012; Chung–Sadler–Zheng–Hero 2018; Kaspi–Shayevitz–Javidi 2018) and Brown–Smith
(Management Science 66(7) 2020); all verified via Crossref. 7. α-section opening: "selects between the endpoints".
8. Zarrabian–Sadeghi (arXiv 2409.04108) cited next to Alvim et al. (2016); IWK Example 12 acknowledged for the rank
reversal. 9. Prior stated (uniform over the 64 occupancy patterns) and the generator's 72-placement value 6.042
added (e8 reproduces 6.0781 and 6.0417). 10. P vs NP (now S7): separate "Under one-way functions" heading;
Feige's threshold stated for uniform deterministic agents (randomized needs NP ⊄ BPP, circuits NP ⊄ P/poly); the
"price of thinking is polynomial" statement made precise (for every polynomial p a polynomial T with
Δ_T ≤ log(1 + 1/p(n)), rational poly-bit likelihoods and gains); the static-world remark narrowed (explicit worlds
and deterministic tests: decision trees with ≤ |Θ| leaves, in NP, NP-hard by Hyafil–Rivest 1976; open case =
succinct priors and noisy outcomes). 11. Thm `charR`(ii): column-maximum step "may be folklore", closed form new, and
the contrast with b guesses (IWK Thm 4; Kurri et al.) added. 12. Lemma `rates-basic`(ii): Fenchel–Moreau on [0, ∞)
with D* = +∞ for k < 0, λ ≥ 0 suffices. 13. Thm `exponent`(b) names the assumption (every experiment separates every
pair with positive divergence; weaker conditions of Naghshvar–Javidi); theorem numbers in Chernoff (1959) were not
checked and are not given. The theorem moved to S5 (known ingredients). 14. "with kn an integer" added to
Prop. `oneshot-rates`(a). 15. Menu value renamed 𝓜(b).

## R2 (Lean fidelity and Action Editor)

**L1** strip paragraph: "every value … is machine-checked except V(L) = L/2 for 1 < L < 2, the LP check and 𝓜(2) = 1".
**L2** Battleship corollary now says "Λ = 2 when both answers can occur"; the Lean docstring and REPORT row say "if";
the converse is noted as on paper. **L3** "the lower bound D*(k) ≥ ½ − (½ − p)k of Prop. `adaptivity`(i)".
**L4** "(d), with D*(½) ≥ ¼ for the instance". **L5** `price_split`/`zero_price_iff` removed from the
machine-checked list; Section 10, S1, REPORT.md and Coding.lean describe them as trivial (`by ring`) and counted in
the audit but carrying none of the theorem's content; the abstract no longer mentions them. **L6** erasure listing
reduced to the converse line and attainment at the discrete budgets k_L; the not-checked list names the
intermediate budgets, endpoint-only equality, zero drift/mismatch, Cor. `strictgap` and Prop. `grv` beyond the chord.
**L7** Coding.lean header and docstrings now refer to P1 (by LaTeX label, robust to renumbering); no Lean identifier
renamed. Rates scripts and results moved with `git mv` to `papers/p1_theory/scripts/rates/` (outputs written to
`results/` relative to the script directory; e7 re-run from the new location reproduces `e7.log` byte for byte,
31/31 PASS); `papers/p4_theory/README.md` points there; sec_repro, sec_contrib, S5 and NUMBERS.md updated.
**L8** Wordle sentence removed from `lean/REPORT.md` (README had none). **L9** all deprecated-lemma warnings fixed
(Theory, Extensions, Guessing, Budget: `ite_true`, `ite_eq_left`, `ite_eq_right`); unused-section-variable and style
linter warnings remain (cosmetic). **L10** `\repohash` = `dfdc4f8d86f3`, the content commit of this revision (recorded in a second commit);
`git ls-tree` of it lists all ten Lean files of Section 10 and `scripts/rates/` (NUMBERS.md, last table).

Build/audit: `lake build` (flock) succeeds, 18,507 jobs, 0 deprecation warnings; `lake env lean Axioms.lean` is
byte-identical to `lean/axioms_output.txt` (132 theorems: 124 P1 + 8 circuit; axioms ⊆ {propext, Classical.choice,
Quot.sound}); Table S1: 121/121 file:line references resolve to the named declaration (Coding rows re-pointed after
the header change).

**Major 2–4 (structure, narrative, abstract).** Restructured as above, 53 → 42 pp (main_submission; main_anon 41).
Known results not needed for the argument (sequential form, padding, innate knowledge, action theorem, input–output
bound, learning theorem and converse, Shtarkov identity, consistent agents, conversion ratio, certificate lemma with
its example and the contamination discussion) moved to S6; the P vs NP essay and the identification-entropy remark
to S7 with a one-paragraph summary in Section 9; Example "any fraction" moved to S7; Appendix A to S8; the exponent
theorem to S5; the full not-checked list to S1; the value section's numerical details to S4. The α-family now
precedes the value section (so S3/S4 follow the main order), and the strip instance sits next to the value theorem.
The intro opens with the uncooperative-world thesis and Battleship (a friend who knows the board vs shots), gives the
three levels of results, states the i.i.d. idealization of Battleship in Section 7, and replaces the contribution
list by a section-ordered organization paragraph. The abstract is new (≈200 words, from R2's draft), with the
punchline in its precise form: "without an encoder, long blocks buy no coding gain" (under an expected budget the
best expected distortion is D*(k) at every n; under a hard budget block length buys only pooling, cf. the
0.200 → 0.127 sonar example). Abstract, intro, Section 7 opening and conclusion now share one centre; no "main
result is §5" wording remains. "The title should be read with this scope" is removed; the scope statement is in the
Discussion together with the limitations R2 lists (operational, not axiomatic, uniqueness; algorithmic exactness;
checks that cannot fail).

**Major 5 (title).** Title unchanged (author decision). The undercutting sentence is gone; the honest scope is kept in
Section 11.

**Major 7 (notation).** Ship-length multiset 𝓛; ships m (shot Λ ≤ 2m + 1); menu size and number of actions b
(𝓜(b), G_b, Λ_b); experiments per component k (rates only); BSC crossover p; erasure experiment parametrized by its
reveal probability β (as BEC_β); one-way-function advantage ν(ℓ); prescribed fraction φ; acquisition efficiency ξ;
second Rényi order α′; binary divergence kl(·‖·) (and kl_α); Open Problem (iv) uses σ.

**Major 10 (stale items).** Section 11 describes P3 by its title, *Bits of Control: Humans and Language-Model Agents
on Identical Battleship Games*, comparing humans and five language-model configurations. Competing interests:
"the human author is a co-founder of Saisho.ai …" (AUTHOR_DECISIONS.md does not address this line). The JMLR
e-mail remains a non-rendered TODO in main.tex. Table 1 caption: "Revisions were carried out by further Claude
agents …". Grand et al. author order changed to the ICLR proceedings order.

## P2 R1_final item 3

Section 8 now says that P1's info-max breaks ties by the lowest index and is therefore not identical to P2's
information-greedy reference, which breaks ties at random; it quotes P1's own value at logic K = 4 (0.019, 3.76 bits,
against 2⁴s₀ = 0.022). NUMBERS.md notes that `exp/eng/predictions/RESULTS.md` ("this is the P2 greedy reference")
is inexact; RESULTS.md itself is outside this commit's scope.

## Not done / remaining
- main_submission is 42 pp, above the 35–40 pp target; further cuts would remove rates material (the centrepiece)
  or the required ethics/contribution statements. References take ~6 pp.
- Hu–Frazier (2017) not added (Brown–Smith covers the point). Theorem numbers for Chernoff (1959) and Gallager
  (1965, Thm 5 locator for additivity) not verified.
- Unused-section-variable linter warnings in Lean remain; refs.bib not pruned (only cited entries are printed);
  anonymous build still shows repository-relative paths (optional per R2 §3.7).
- The supplement shows natbib "multiply defined citation" warnings because xr imports the main paper's bibcites;
  the citations resolve identically.
