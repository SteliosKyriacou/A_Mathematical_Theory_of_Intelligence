# Round 4 report on P1, *A Mathematical Theory of Intelligence*: Lean fidelity and reproducibility; Action Editor assessment

Referee roles: formal verification (Lean 4/Mathlib) and JMLR Action Editor.
Material examined (HEAD `5e3a24a`):
- `papers/p1_theory/`: `main.pdf`, `main_submission.pdf`, `main_anon.pdf` (53 pp each), `supplement*.pdf` (14 pp), all `.tex`, `refs.bib`, `NUMBERS.md`, `mtititle.tex`;
- `lean/MTI` (11 files, 3,471 lines), `lean/axioms_output.txt`, `lean/REPORT.md`;
- `ROADMAP.md`, `reviews/AUTHOR_DECISIONS.md` and the round-3 report and response.

---

## 0. What I re-ran myself

| check | method | result |
|---|---|---|
| Build | fresh `git clone` of HEAD under `~/.hermes/cache/scratch`, `.lake/packages` symlinked, `flock`ed `lake build` | **Build completed successfully (18,507 jobs)**, exit 0. No errors. 107 linter warnings, none semantic: unused section hypotheses, line length, the module-system hint, and the deprecated `if_true`/`if_pos`/`if_neg` at Theory.lean:153, Extensions.lean:197, Guessing.lean:56/67/69. |
| Forbidden constructs | grep for `sorry`, `admit`, `axiom`, `opaque`, `native_decide`, `implemented_by`, `extern`, `unsafe`, `partial`, `macro`, `elab`, `syntax` and `set_option` over all `.lean` files | None. The only hits are a docstring ("No `sorry`, no `native_decide`", Alpha.lean:32) and `set_option linter.unusedSectionVars false` (Coding.lean:44), which is harmless. |
| Axiom audit | `lake env lean Axioms.lean` in the clone, diffed against the committed `lean/axioms_output.txt` | **Byte-identical**, 132 lines. 129 theorems use `[propext, Classical.choice, Quot.sound]` and 3 circuit lemmas use subsets. The counts match `sec_formal.tex` (132 = 124 + 8) and `NUMBERS.md` (65 + 18 + 18 + 23 + 8). |
| Lean map (Table S1) | script that parses every row of `app_lean.tex` and checks each name against the source line it cites | **121/121** file:line references point to a `theorem`/`lemma`/`def` with that name. Every name in the table is in `Axioms.lean`. |
| Statement fidelity | line-by-line reading of 46 Lean statements against the paper text (§1) | Faithful, with the precision issues L1–L7 below. |
| LaTeX | `tectonic` rebuild of `main_submission`, `main_anon`, `main` and `supplement` in the clone | All exit 0. No undefined references or citations. Page counts are unchanged (53/53/53/14). |
| Numbers | recomputed with the repo venv | 40·log₂9 + 15 = 141.8; log₂ 512,497,728 = 28.93 (inside the stated 21.5–29.2); log₂35 = 5.13. For Theorem 7.1: C₂(BEC₀.₆) = 0.640, C₁(BSC₀.₁) = 0.531, C∞ = 0.848 and 0.678, crossing at α\* = 1.3537 (stated ≈1.354). Prop. 5.x(c): V(10/9) = 0.9111, R = 0.152, Γ\* = 0.0177. All correct. |
| Citations | Crossref API (DOI metadata) for 37 entries, plus web checks for 5 more (§3.6) | All bibliographic data correct. Two entries lack issue/pages (cosmetic). |
| Anonymity of `main_anon.pdf` / `supplement_anon.pdf` | `pdftotext` and decompressed object streams searched for the name, the affiliations, the GitHub user, `/home/`, the Info dictionary and URIs | Clean (§3.7). |

The clone was deleted after the checks.

---

## 1. Lean fidelity: statement-by-statement spot checks

Battleship, Alpha and Coding were read in full; the rest were sampled. "✓" means that the Lean statement proves what the paper says is machine-checked, with the hypotheses stated in Table S1 / deviations 1–11.

**Battleship (`Battleship.lean`, 12 statements)**
1. `card_outcome`: |Outcome k| = 2k+1. ✓
2. `question_revelation_le_two`: Λ(question) ≤ 2. ✓
3. `question_revelation_eq_two`: Λ = 2 **if** both answers occur. ✓ for "if" (see L2).
4. `question_one_bit`: s ≤ 2 s₀ for every goal. ✓
5. `shot_revelation_le`: Λ(shot) ≤ 2k+1, for every prior on boards and any history H. ✓
6. `shot_hit_bound`. ✓
7. `first_shot_not_sunk`. ✓
8. `first_shot_revelation_le`: Λ ≤ k+1 when every ship has ≥ 2 tiles. ✓ (matches "log₂5 = 2.32" for k = 4.)
9. `schedule_revelation_le`, `battleship_ceiling`, `prod_roundBound`, `battleship_ceiling_pow`: s ≤ (2k+1)^#shots · 2^#questions · s₀ for deterministic strategies with a fixed shot/question schedule. ✓, matching §10's restriction; the randomized and adaptive-order extension is correctly listed as on paper.
10. Strip instance:
    - `strip_blind`: s₀ = 1/2. ✓
    - `strip_full`: s_full = 1. ✓
    - `strip_question`: Λ = 2, s\* = 1 = Λs₀. I checked the encoding: tiles are 0-based in Lean and 1-based in the paper, and `leftQ` = θ ≤ 1 is "does the ship cover tile 2?". ✓
11. `strip_value_le`: V(L) ≤ min(L/2, 1) for every stochastic channel. ✓
12. `strip_shot`: Λ = 2 for every first shot. The Bayes value of `hitNew x` ("second shot hits a different tile") is 1/2 at the centre and 3/4 elsewhere. ✓ The paper states the "another tile" constraint explicitly. This matters: under the plain hit goal a first shot at tile 2 followed by a re-shot also gives s\* = 1.

**Alpha (`Alpha.lean`, 12 statements)**
13. `revelation_tensor`, `R_tensor`: (A1) for R, on the product world Θ₁×Θ₂, exactly as (A1) is defined. ✓
14. `R_garble_le`: (A2), with a positivity hypothesis for `logb`. ✓
15. `revelation_id_bool`: (A3). ✓
16. `revelation_isGreatest`: Λ is the greatest s/s₀. The action set is fixed to Θ but gains are only required to satisfy S ≥ 0 (deviation 10). Together with T1 for arbitrary A, this gives Thm 7.2(i). ✓
17. `prior_uniform_attains`: S = ⟦a=θ⟧·min π/π(θ) ∈ [0,1], attaining Λ·m. This is exactly the paper's goal in Thm 7.2(i). ✓
18. `success_le_blind_mul_revelation_garble`: s ≤ s₀Λ(PQ), with no normalization hypotheses on P. ✓
19. `revelation_garble_le_sub`, `kAction_bound`, `revelation_sub_le`, `kAction_card`, `kAction_attained`: G_k = log Λ_k ≤ log k. Attainment is for injective f, i.e. |T| = |A|, which suffices. ✓
20. `revelation_two_rows`: Λ of two rows = 1 + TV. ✓ (It holds even without nonnegativity.)
21. `revelation_bec`, `mutualInfo_bec`, `bec_shannon_lt_R`: I/ln 2 ≤ β < log₂(1+β) for every prior. The prior is not even required to be nonnegative, which is a harmless strengthening. ✓
22. `noiseless_shannon_eq_R`. ✓

**Coding (`Coding.lean`, 14 statements)**
23. `MStrat.sim_dist`, `sim_cost`, `sim_WF`: exact private simulation. ✓
24. `prodW_update`, `sum_resample`. ✓
25. `lagrangian_converse`: n·W ≤ E Σ_j (d_j + λN_j) for deterministic finite local trees, every n and every λ (no sign hypothesis is needed). W lower-bounds the single-component Lagrangian over *randomized* trees. ✓, matching "Thm 8.x(a) every-n converse in Lagrangian form". Fenchel duality and truncation are on paper, as stated.
26. `converse_convexity`: stated for an abstract convex antitone D\*. ✓, matching deviation 11.
27. `expected_budget_counterexample`:
    - the mixture of shoot-all and stop has E N = n/2 and P(d_n = 0) ≥ 1/2;
    - every mixture with E N ≤ n/2 has E Σ ham ≥ n/4.

    ✓ for Thm 8.x(d).
28. `noiseless_cell_lagrangian`. ✓
29. `erasure_converse`, `erasure_repeat_cost`, `erasure_repeat_dist`, `erasure_repeat_tight`: unnormalized sums over θ, so dividing by M gives (1−1/M)(1−(1−ε)E N). ✓ (see L6).
30. `grv_garbling_strict`, `qary_grv_garbling_strict`, `qaryEntropy_max`: the strict chord inequality (nats). ✓
31. `bsc_risk_step` … `bsc_chord_lower_bound`: E d + (½−p)E N ≥ ½ for every finite tree with private coins. ✓ (see L3).
32. `price_split`, `zero_price_iff`: `by ring` and a trivial order fact (see L5).

**Value of r bits and core (`Budget.lean`, `Theory.lean`, `Extensions.lean`, `Additions.lean`, `Guessing.lean`; 14 statements)**
33. `revelation_garble_le`. ✓
34. `bayes_recommendation`: ∃x with the same row sums, x ≥ 0, Λ(x) ≤ Λ(P), recValue = bayesValue. ✓
35. `recValue_le_bayesValue` (no hypotheses needed). ✓
36. `budget_value_le`: s\* ≤ min(Ls₀, s_full) for stochastic P. ✓
37. `budget_mix`. ✓
38. `ident_value`: attainment at every real 1 ≤ L ≤ |Θ| by `leakChannel`, plus the upper bound. ✓, matching Prop. 5.x(a) as listed.
39. `det_channel_menu`: only the direction "deterministic ≤ some menu", as the text now says. ✓
40. `subset_gap`: K₄ (worlds = 6 edges), Λ = 2, s₀ = 1/2, s\* = 1; every deterministic f with |image| ≤ 2 has s\* ≤ 5/6. ✓, "for deterministic two-outcome experiments", as §10 now says.
41. `experience_theorem`: needs neither normalization nor S ≤ 1. ✓
42. `control_le_revelation_log'`: only s > 0. ✓
43. `certificate_pre`: outside input first. ✓
44. `input_output_sharp`: per-goal form. ✓
45. `consistent_attains_solved`: count of solved worlds = number of distinct histories. ✓
46. `ml_attains`, `shtarkov_lower`. ✓

**Lean-fidelity findings (precision, not correctness)**

- **L1. Overclaim in §6.1.** `sec_examples.tex` ends the strip paragraph with "Every value in this paragraph is machine-checked". The paragraph also asserts three things that are not in Lean:
  - V(L) = min(L/2, 1) for every L ≥ 1, via the corner test. Attainment for 1 < L < 2 is not in Lean, and §10's own not-checked list says so ("V(L)=L/2 for 1<L<2 in the exact instance").
  - that the LP returns the same values;
  - D(2) = 1 via the menu {2,4}.

  *Fix:* "Every value in this paragraph except V(L) for 1<L<2 is machine-checked".
- **L2.** Corollary 4.x (Battleship) says "with equality **if and only if** both answers can occur". Lean proves only "if" (`question_revelation_eq_two`). The converse is trivial (Λ = |image| = 1), but §10 lists the corollary as checked without qualification. Add the one-line converse to Lean via `revelation_det`, or say "if".
- **L3.** §10 lists "Proposition 8.x(adaptivity)(i) for all finite adaptive strategies with private coins". Lean proves the **converse half**: D\*(k) ≥ ½ − (½−p)k. The equality D\* = D_na = chord (achievability by mixing 0 and 1 looks) is on paper. Write "the lower bound in (i)".
- **L4.** Thm 8.x(d) is listed as checked. Lean has the counterexample and the converse E d ≥ 1/4 at k = ½ for this instance. Equality D\*(½) = ¼ also needs the (trivial) achievability. Fine as is, but say "(d), with D\*(½) ≥ ¼".
- **L5.** `price_split` is `kC − R = (kC − I_H) + (I_H − I_a) + (I_a − R)` proved `by ring`; `zero_price_iff` is "a sum of three nonnegatives is 0 iff each is". Listing them as "the identity of Theorem 8.x (anatomy) and its zero-price equivalence (algebra only)" is honest. However, it inflates the audited count (124) and the abstract's "the core of the coding theorem … with exact instances of the price". The content of Theorem 8.x is the identification of the three terms as drift, garbling and mismatch and their nonnegativity, which needs the chain rule over trees, and none of that is formalized. *Fix:* drop both from the "machine-checked" sentence of §10 and from the abstract, or label them "trivial".
- **L6.** In Prop. 8.x (erasures), Lean gives the converse line and its attainment at the discrete budgets k_L = (1−ε^L)/(1−ε). The rest of the proposition is not in Lean:
  - intermediate budgets, by mixing;
  - "D\* = D_π(kC) only at the endpoints";
  - "every optimal strategy has zero drift";
  - "zero mismatch".

  The not-checked list covers these only implicitly ("all mutual-information statements … and the results that rest on them"), and its explicit list "Propositions noisy–oneshot-rates" skips Props grv and erasure and Corollary strictgap because they precede *noisy* in the numbering. *Fix:* name them explicitly: "the main statements of Corollary 8.x and Proposition 8.x (matched points) beyond the chord step, and the drift/mismatch clauses of Proposition 8.x (erasures)".
- **L7. Lean source hygiene inconsistent with the paper.**
  - `Coding.lean`'s module docstring is headed "# P4: finite core …" and cites `papers/p4_theory/THEORY_P4.md`.
  - Its docstrings use P4's numbering ("Theorem 1a", "Theorem 1d", "Prop 3.2", "Prop 3.3", "Prop 5(i)", "Thm 3"), which matches nothing in P1.
  - The paper's reproducibility text and `app_proofs_rates.tex` send readers to `papers/p4_theory/scripts/` and `results/`.

  A JMLR reader will look for a fourth paper. *Fix:* renumber the docstrings to the P1 labels and move the rates scripts under `papers/p1_theory/scripts/rates/` (or `exp/rates/`), updating `sec_repro`, `sec_contrib`, `app_proofs_rates` and `NUMBERS.md`.
- **L8.** `lean/REPORT.md:95` says "The Wordle kernel … is no longer part of the development". This is revision-history wording, and it contradicts the author decision "No Wordle anywhere in the series (P1, P3, Lean)". Delete the sentence.
- **L9 (cosmetic).** Fix the 5 deprecated-lemma warnings (`ite_true`, `ite_eq_left`, `ite_eq_right`) and the unused-hypothesis warnings. The round-3 response described the build as clean.

**L10 (must-fix, reproducibility). The cited commit does not contain the development the paper describes.**
- `main.tex:82` sets `\repohash{18b15dd981e5}`.
- `sec_repro.tex` says: "the Lean development, scripts and outputs described here are those of commit 18b15dd981e5".
- That commit (03:33 today) has **no** `Battleship.lean`, `Alpha.lean` or `Coding.lean`, still has `Wordle.lean`, and predates §§6.1, 7, 8 and 9.

Anyone checking out the stated hash cannot reproduce 3 of the 10 Lean files, 64 of the 124 audited P1 theorems or any number in §§7–9. *Fix:* update `\repohash` to the content commit and rebuild `main.pdf`/`main_submission.pdf`. Better, add a check (e.g. in `NUMBERS.md` or a script) that `git ls-tree $repohash` contains every file named in §10.

**Verdict on (A):** the formal development is sound and the paper's description of it is accurate to within the precision issues L1–L6. The axiom audit and the file:line map are exact. L10 is a real reproducibility defect in the non-anonymous builds.

---

## 2. Recommendation (Action Editor): **Major revision**

The mathematics I checked is correct and the attribution is careful. But as a JMLR submission under this title, the manuscript now has the opposite problem to round 3. It has grown from 35 to 53 pp by appending three substantial bodies of work (§7 α-family, §8 rates, §9 predictions) onto a paper whose organization, abstract and conclusion still centre the one-shot QIF bound and §5. The result reads as four papers in sequence. The thesis that is supposed to earn the title ("communication has an encoder; intelligence does not") first appears in a paragraph on p. 3 and becomes mathematics only on p. 25. The required changes are structural and editorial. No new mathematics is needed for acceptance, though §4 lists what would be needed to earn the title.

---

## 3. Editorial assessment

### 3.1 How far the content goes toward earning the title

I score the four properties of `ROADMAP.md` against what is actually proved.

**1. A uniquely justified quantity: partially met, and honestly so.**
- §7.1 shows that the natural axioms do **not** single out R. Every C_α and the row-count functional U satisfy them, the solutions form a convex set, and they rank experiments differently. This is a valuable negative result, and the paper resists overclaiming ("we claim no structural characterization of R").
- What singles R out is Thm 7.2: G(P) = R(P). Part (i) is the known miracle theorem's tightness. Saying that R is "the least goal-uniform bound" restates the definition of the goal-uniform supremum.
- The genuinely new content is (iii): no finite order is valid even up to constants. With (ii) and (iv) it gives a sharp threshold in α.

So the paper has an *operational extremality* characterization, not an axiomatic uniqueness theorem of Shannon's kind. The text says so; the title implies otherwise.

**2. Exactness for every instance: met only in the sense of reduction to a finite optimization.**
- V(L) is an LP. That is exact and polynomial, but not a formula.
- D\*(k) is single-letter, but it is the value of a one-component sequential design problem (a dynamic program). Closed forms appear only in examples: erasure, and BSC on [0,1].
- Thm 7.3(b) obtains C₁ through Shannon's own theorem, with the codebook placed in the analyst's prior; the paper says so explicitly.

There is no analogue of "C = max I(X;Y)" for the uncooperative world. The closest is the cooperative benchmark D_π(kC), which is the *non*-attained comparison point.

**3. Surprise: modest.** The strongest candidates are:
- (a) the price of an indifferent world is strictly positive unless the prior is capacity-achieving, and matched points are isolated. This is a clean analogue of Gastpar–Rimoldi–Vetterli's "to code or not to code";
- (b) adaptivity changes the distortion–budget function at first order;
- (c) the hard/expected-budget dichotomy for the strong converse.

(c) has a close analogue in variable-length feedback coding (Polyanskiy–Poor–Verdú 2011, cited). (b) will not surprise readers from active hypothesis testing (Chernoff; Naghshvar–Javidi).

The single most surprising statement is already proved, but the paper does not lead with it. **In an uncooperative world, block length buys nothing:** the converse holds at every n, so D\*(k) is attained component by component and long blocks yield no coding gain. This is the exact opposite of Shannon. The paper buries it as "converse for every n", attributes it, correctly, to Lagrangian weak duality for weakly coupled DPs, and never states it as the punchline. That framing would make §8 the centre of the paper: the gap between Shannon's D_π(kC), which needs long blocks and an encoder, and D\*(k), which needs neither and cannot use them.

**4. A design principle: weak as currently argued.**
- "No goal-agnostic exploration is optimal" (Prop. 8.x, goal dependence) is Blackwell/DeGroot, and decision-aware versus information-gain acquisition is a known theme in Bayesian experimental design.
- §9's evidence is mixed:
  - The "diminishing returns" test (939 checks of s ≤ V(Λ), 0 violations) checks a *theorem* on data. A violation could only be a bug or a mis-specified Λ. It is a sanity check of the pipeline, not a test of a prediction, and should not be called one.
  - The informative content is the size of the V-versus-ceiling gap (up to 1.04 bits in logic) and how close the V-guided agent and the AI agents come to V.
  - Goal-directed beat info-max at small budgets in all four families, but the one-step goal-directed heuristic *loses* to info-max at larger budgets in two families (logic K ≥ 7, hydraulics K ≥ 4). The paper reports this honestly.

  As evidence for a design principle, it amounts to "use V as value-to-go", which the V-guided agent supports in one family (logic).

**Overall.** Measured against the four properties, the current P1 has an honest negative uniqueness result plus an operational characterization, exact-but-algorithmic values, mild surprises, and a candidate design principle with partial evidence. That is real progress since round 3. But the title is still not earned, and the "Scope" paragraph says so ("the title should be read with this scope"). If the title stays, that sentence works against it in front of external referees. Either earn the title (§4) or replace the apology with a positive statement of the thesis that the title names.

### 3.2 Structure and length

The current allocation of the 53 pp:

| pages | content |
|---|---|
| 1–12 | intro, related work, model (≈11 pp) |
| 12–18 | §4 "Theorems": mostly known QIF results plus small extensions, including §4.5 "innate knowledge", which the text calls "an interpretation, not a substantive result" |
| 18–21 | §5 value of r bits |
| 21–22 | §6 examples |
| 22–25 | §7 α-family |
| 25–32 | §8 rates |
| 32–34 | §9 predictions |
| 34–36 | §10 Lean |
| 36–40 | §11 computation, including a 2-pp P-vs-NP essay |
| 40–42 | discussion and conclusion |
| 42–44 | statements |
| 44–46 | appendix |
| 46–53 | references (7.5 pp) |

The narrative order is QIF bound → fixed-goal LP → examples → why R → rates → data → Lean → computation. The thesis named in the abstract and the title is the fifth topic.

**Proposed restructuring (target ≈ 32–35 pp main text plus supplement):**

1. **Introduction (3 pp).** Open with the encoder/no-encoder thesis and Battleship: a friend who knows the board versus shots. State the three headline results in one sentence each:
   - "block length buys nothing without an encoder" (Thm 8.x);
   - the price-of-indifference anatomy;
   - "the right one-shot measure is R, the right rate measure is C₁" (Thm 7.3).

   Merge "What is and is not new" into Related Work, and keep one short paragraph here.
2. **Model and the one-shot converse (5 pp).** Agent–world system, Γ, R, Γ\*, ε, κ. State T1, T2, the attainable-control theorem and the adaptive chain rule as *known* results in one theorem block with citations, with proofs in the supplement. Move Thm 4.x (sequences of actions), §4.5 (innate knowledge), the action theorem, the input–output corollary, the learning theorem / Shtarkov identity and §4.8 (consistent agents) to a supplement section "Further known bounds and small extensions" (saves ≈ 5 pp).
3. **Why R: the α-family and the two levels (4 pp).** Current §7, moved *before* the fixed-goal theorem. It answers "why this quantity" immediately after the quantity is defined, and Thm 7.3 sets up §5 and §8 naturally.
4. **The fixed-goal value of r bits (3 pp).** Current §5 plus the strip instance from §6.1, so that the example sits next to the theorem it illustrates.
5. **Rates in an uncooperative world (8 pp): the centrepiece.** Current §8, opening with the no-coding-gain statement.
6. **Predictions and design consequences (2 pp).** Current §9. Recast the 939 checks as a validation of the pipeline. Report the gap V versus ceiling and the goal-directed results as the tests.
7. **Computation: the open problem (2 pp).** Keep Definition, Examples 1–3 and the open problem. Cut §11.1 (P vs NP, turbo/LDPC/polar history, transformers-with-CoT) to half a page, or move it to the supplement. It is an essay, not a result.
8. **Discussion, limitations, conclusion (2 pp).** Move certificates of outside information (§6.2, §12.1) to the supplement or to companion P3, where they are used. In P1 they are a corollary of Lemma 4.x with an evaluation recipe.
9. **Formal verification (1 p) plus statements.** Keep the checked/not-checked lists. The Lean map and deviations are already in S1.

Also:
- Reorder the supplement to follow the new main order. Currently S3 = §7 and S4 = §5, which is inverted relative to the main text.
- Number contributions in section order. Currently the contribution list runs 5, 8, 9, 7, 3, 4, 10, 6, 11 against the section numbers.

JMLR has no hard page limit, so length is not by itself grounds for rejection. Focus is: referees will not find the thesis.

### 3.3 Narrative clarity: the "uncooperative world" thesis

- The thesis appears near-verbatim three times: the abstract; intro ¶ "The uncooperative world"; and the §8 opening ("Communication has an encoder; intelligence does not. In Shannon's problem the sender sees the message…"). The conclusion does not mention it by name and still says "Our main contribution … is its fixed-goal counterpart" (§5).
- The abstract says "Our main result … is its fixed-goal counterpart". If the uncooperative world is the thesis, §5 cannot remain "the main result".
- The Battleship running example breaks in §8: "in this section a shot returns only hit or miss", and the components are cells or independent boards. The paper itself notes that the tiles of one board are not independent. Readers will notice that the flagship example is outside the flagship theorem. Say plainly in the intro that §8 uses an i.i.d. idealization of Battleship, and why: dependence between components is listed as open.
- The Shannon analogy is handled with care ("guides the form of the results and is not a claim to a comparable theory"). Keep it, but the framing should work in both directions.

### 3.4 Abstract

The abstract is **721 words** (`main.tex:119`), about three times a normal JMLR abstract. It enumerates every section, including Lean coverage, Battleship numbers and the computation examples. It also leads with §5 while the title promises a thesis.

Suggested ~190-word replacement (to be tuned):

> An agent learns about an unknown world only through experiments it chooses, and the world, unlike the sender in Shannon's theory, encodes nothing for it. We develop a theory of how much such experience can raise the probability of achieving a goal. One-shot, the right measure of an experiment is its revealable information R (maximal leakage, the log Shtarkov sum): it is the least bound on control valid for every goal, no Rényi capacity of finite order is valid even up to constants, and over independent uses R governs control without a reliability requirement while Shannon capacity governs reliable rates. For a fixed goal, the value of r worst-case bits is a linear program, concave in 2^r, and the best experiment at a given budget may have to be noisy. For a world of i.i.d. components probed locally, the best distortion with k experiments per component is a single-letter quantity D\*(k) at every block length: without an encoder, block length buys nothing. The gap to the cooperative optimum splits exactly into posterior drift, garbling and test-channel mismatch, and vanishes when experiments are not local. We test two consequences on engineering design tasks and machine-check the finite core in Lean 4. Pricing computation is left open.

Move the attribution clauses ("builds on Wu–Wagner–Suh and Cornuéjols et al.") to the introduction.

### 3.5 Consistency across sections after the additions

**Notation clashes.**
- **L** is both the budget Λ, as in V(L), L_c and L\*, and the multiset of ship lengths (π_L). Both appear on p. 21 (§6.1: "π_L", "for every L" and "the corner budget L_c = 2").
- **k** is the number of ships (Cor. 4.x, Battleship), the menu size (Thm 5.x(iv)), the number of actions (Thm 7.2(ii)), the experiments per component (§8), and the guess index (Prop. 4.x).
- **ε** is agent efficiency (§3), the erasure probability (Prop. 8.x), the BSC crossover ("BSC_ε", §7) and the one-way-function advantage ε(ℓ) (§11).
- **α** is the Rényi order (§7) and the prescribed fraction of Γ\* (Example 11.x, contribution 9, abstract).
- **β** is the erasure probability (BEC_β), the fraction of peeking games (§6.2), and a second Rényi order (Thm 7.1, Eq. alpha-order: "1 ≤ α ≤ β ≤ ∞").
- **d** is distortion (§8) and the binary divergence d(s‖s₀) (§3.2).

Suggested renames: ship-length multiset 𝓛 or ℓ⃗; ships m; experiments per component κ̄ or b; prescribed fraction φ; erasure probability δ_e; second Rényi order α′.

**Repeated material.**
- The thesis paragraph (§1 and §8).
- "What is and is not new" (§1) duplicates Related Work (§2) almost item by item.
- The machine-checked lists appear in §10, again in Limitations §12.3 and in contribution 7.
- The verification narrative appears in `sec_contrib.tex` and `sec_repro.tex`.
- The Battleship ceiling arithmetic appears in §6.1 and in Cor. 4.x's discussion.

**Stale or inconsistent statements.**
- §12.2 says that P3 "compares humans and **a** language-model agent". P3 now compares five Anthropic model configurations (author decision of 28 Dec), and P3's own title says "Agents".
- Section 4.5 ("Innate knowledge…") sits inside "Theorems" but states no theorem ("This is an interpretation, not a substantive result").
- The Scope paragraph points to §11.1 and §8 in two consecutive sentences of different register.
- The section labels and page map are coherent: I rebuilt the PDFs, and every `\ref` resolves. The section numbers in `NUMBERS.md` (Sec. 3, 4, 9, 12) are current.

**Competing interests.** `\acks` still says "the human author is affiliated with Saisho.ai", while the affiliation line now reads stylianoskyriacou.ai (author decision). If the Saisho.ai affiliation still holds, keep it, since it is a disclosure. Otherwise update it. Please confirm.

**JMLR title page.** The corresponding-author e-mail is still missing (`main.tex:89` TODO). This is carried over from round 3 (MF7) and is required by JMLR.

### 3.6 Citation correctness (verified on the web)

I verified 42 entries: 37 via the Crossref API by DOI (title, authors, volume, issue, pages, year), and 5 via publisher, proceedings or dblp pages. These cover all new entries since the α-family commit that are cited in §§7–8 and 11, plus a sample of older ones.

| entry | verified against | result |
|---|---|---|
| grand2026battleship | ICLR 2026 proceedings and virtual site (poster/oral), arXiv 2510.20886 | correct. Note the proceedings author order: Grand, Pepe, **Tenenbaum, Andreas**; the bib has Andreas before Tenenbaum, as on arXiv. Prefer the proceedings order. |
| merrill2024cot | ICLR 2024 proceedings bib (pp. 7690–7706) | correct |
| nakiboglu2019renyi | Crossref: TIT 65(2):841–860 | correct |
| gallager1965simple | TIT 11(1):3–18 | correct |
| vanerven2014renyi | TIT 60(7):3797–3820 | correct |
| csiszar1995 | TIT 41(1):26–34 | correct |
| sibson1969 | Z. Wahrsch. 14:149–160 | correct; issue 2 missing (cosmetic) |
| verdu2015alpha | ITA 2015, pp. 1–6 | correct |
| liao2019tunable | TIT 65(12):8043–8066 | correct |
| kurri2024operational | TIT 70(2):1349–1375 | correct |
| braun2009oneTry | ENTCS 249:75–91 | correct |
| alvim2014additive | CSF 2014, pp. 308–322 | correct |
| alvim2016axioms | CSF 2016 | correct; pages 77–92 missing (cosmetic) |
| arimoto1973converse | ACM DL / IEEE Xplore: TIT 19(3):357–359 | correct |
| polyanskiy2010arimoto | Allerton 2010, pp. 1327–1333 | correct |
| sason2018arimoto | TIT 64(1):4–25 | correct |
| dueck1979reliability | TIT 25(1):82–85 | correct |
| malloy2014sequential, malloy2011sequential | TIT 60(12):7862–7873; ISIT 2011, pp. 2661–2665 | correct |
| haupt2011distilled | TIT 57(9):6222–6235 | correct |
| hawkins2003lagrangian | MIT DSpace (PhD thesis, ORC, 2003) | correct |
| adelman2008relaxations | Oper. Res. 56(3):712–727 | correct |
| whittle1988restless | J. Appl. Prob. 25(A):287–298 | correct |
| xie2013sequential | Oper. Res. 61(5):1174–1189 | correct |
| polyanskiy2011feedback | TIT 57(8):4903–4925 | correct |
| gastpar2003code | TIT 49(5):1147–1158 | correct |
| shayevitz2011posterior, horstein1963sequential | TIT 57(3):1186–1222; TIT 9(3):136–143 | correct |
| ungar1960cutoff, aldridge2019rates | CPAM 13(1):49–54; ISIT 2019, pp. 236–240 | correct |
| naghshvar2013active | Ann. Stat. 41(6):2703–2738 | correct |
| rachlin2011sensing | IEEE Xplore / dblp: TIT 57(3):1675–1691 | correct |
| valiant1979permanent, stockmeyer1983approximate, impagliazzo1995personal | TCS 8(2):189–201; STOC 1983, pp. 118–126; SCT 1995, pp. 134–147 | correct |
| raz2019fast, garg2018extractor | JACM 66(1), art. 3 (Crossref issue date 2018, vol. 66 = 2019); STOC 2018, pp. 990–1002 | correct |
| papadimitriou1987mdp | MOR 12(3):441–450 | correct |
| rothe2018people | Comput. Brain Behav. 1(1):69–89 | correct |

Not verified: theorem- and lemma-level locators (e.g. "Nakiboğlu Lemma 15/22", "Gallager Thm 5", "Csiszár Prop. 1") are not checked in this round. The theory referee should confirm Gallager 1965 Thm 5 as the source of product additivity of C_α. My recollection is that Thm 5 lists the properties of E₀(ρ,Q) in ρ, and that additivity over parallel channels may be stated elsewhere in the paper.

`refs.bib` has 176 entries, 126 cited. BibTeX includes only cited entries, so this is harmless, but prune it before release.

### 3.7 Anonymity of `main_anon.pdf` (and `supplement_anon.pdf`)

- **Text:** no occurrence of Kyriacou, Stylianos, Saisho, stylianoskyriacou, Palo Alto or the GitHub user. The byline, running head and companions read "Anonymous". No acknowledgments or competing-interest paragraph. The repository URL and hash are replaced by the "anonymized archive" sentence. The AI-contribution statement refers to "the human author".
- **Metadata:** the Info dictionary has only Creator/Producer/CreationDate (no /Author, /Title or /Subject). The decompressed object streams contain no name, no `/home/` path and no author URL. The only external URIs are to third parties (gabegrand/battleship, arXiv, COPE, TMLR, JMLR, OpenReview, NeurIPS, LessWrong).
- **Residual (low risk, optional):** the text exposes the repository layout (`papers/p1_theory/…`, `papers/p4_theory/scripts/`, `exp/p3/battleship/out/s0_by_L.json`). It does not identify the author, but it is searchable once the repository is public. Consider replacing the paths with "the archive's `scripts/`" in the anonymous build.

### 3.8 Revision-history wording

- `sec_*.tex`, `app_*.tex` and the main files contain no "previous version", "now reads", "revised" or Wordle.
- The one borderline phrase is the Table 1 caption, "Changes made in response to internal AI review were carried out by further Claude agents…". It is a disclosure, not history; acceptable, or rephrase as "Revisions were carried out…".
- `lean/REPORT.md:95` ("…is no longer part of the development") should go (L8).

### 3.9 Companion citations

- **Build rule:** `main.pdf` cites `companionP2ai`/`companionP3ai` ("Kyriacou and Claude (Anthropic) agents"), `main_submission.pdf` cites the sole-author keys, and `main_anon.pdf` cites "Anonymous". This is consistent and symmetric with P2/P3's `companions_full.bib` and `companions_anon.bib`, which cite P1 with the same title.
- **Titles:** the P2 and P3 titles in `refs.bib` match their `\title`s exactly.
- **Issues:** the §12.2 description of P3 is stale (§3.5). §9 rests on P2's families and re-analyses P2's AI-agent logs. `NUMBERS.md` discloses this as the one exception to "P1 quotes no companion results", but the dependence of a P1 section on an unpublished companion should also be stated in the cover letter.

---

## 4. What would move the paper toward the title (for the author's staged plan; not required for this round)

1. **Lead with the no-coding-gain theorem and give it a quantity.** State and prove a clean "uncooperative capacity". For example, define C_unc(k) := R_π(D\*(k))/k, the goal classes resolved per experiment, and characterize when C_unc < C. That would turn the "price" into a rate statement of capacity type. A closed form for a natural family beyond erasure/BSC (e.g. noisy Battleship cells with q = 0.17 and Hamming distortion) would supply the "exact for every instance" property.
2. **Dependent components.** Even a Markov or exchangeable world, e.g. tiles of one board, with a converse at every n would take the running example inside the theorem.
3. **A design principle that can fail.** Replace the 939 bound checks with a prediction that the theory makes and data could refute. For example: the V-guided policy's predicted success curve on a held-out family, before running it; or the predicted crossover budget at which info-max overtakes one-step goal-directed exploration.
4. **Computation.** The memory-bounded version (Raz; Garg–Raz–Tal), already flagged in §11.1, is the step that would put "intelligence" in the title. A single unconditional theorem would outweigh the current 2-pp essay.

---

## 5. Major issues (one line each)

1. **Reproducibility:** `\repohash` 18b15dd981e5 lacks Battleship/Alpha/Coding.lean (and contains Wordle.lean). Update the hash and rebuild (L10).
2. **Structure:** at 53 pp the paper reads as four papers in sequence, and the thesis becomes mathematics only on p. 25. Restructure as in §3.2 (≈32–35 pp main, known results and essays to the supplement).
3. **Narrative:** the abstract and conclusion call §5 the "main result" while the title and intro promote the uncooperative world. Pick one centre, and lead with "without an encoder, block length buys nothing" (§3.1, §3.3).
4. **Abstract:** 721 words. Cut to ≈200 (draft in §3.4).
5. **Title versus content:** the four properties are only partly met (operational, not axiomatic, uniqueness; algorithmic, not closed-form, exactness; modest surprise; weak design principle). The "title should be read with this scope" sentence undercuts the title (§3.1).
6. **§9 framing:** the 939 checks of a proved bound are a pipeline check, not a test of a prediction. The goal-directed evidence is mixed (heuristic loses at larger budgets). Reframe.
7. **Notation:** L, k, ε, α, β and d are each overloaded across sections, with L and k clashing inside §6.1 (§3.5).
8. **Lean precision:** "every value in this paragraph is machine-checked" (§6.1) contradicts §10. Corollary 4.x's "iff", Prop 8.x(i) (adaptivity) and the erasure, matched-point and anatomy listings overstate slightly. `price_split` is `by ring` (L1–L6).
9. **Lean and repo hygiene:** Coding.lean is labelled "P4" with P4 numbering; the rates scripts live in `papers/p4_theory`; REPORT.md mentions Wordle; deprecated-lemma warnings remain (L7–L9).
10. **Stale and pending items:** §12.2 says P3 compares "a language-model agent" (now five configurations); the JMLR corresponding-author e-mail is still missing; confirm the Saisho.ai competing-interest line.

Anonymity of `main_anon.pdf`/`supplement_anon.pdf`: **pass**. Citations (42 checked): **pass**, with cosmetic gaps and one author-order note. Axiom audit and Lean map: **exact**.
