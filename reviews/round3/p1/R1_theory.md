# Referee report, round 3 (final): P1 "A Mathematical Theory of Intelligence". Theory, proofs and the new Section 5

**Referee focus:** information theory, decision theory and combinatorial optimization. In this round I checked:
- every theorem and proof, with most attention on the new Section 5 (`sec_value.tex`, `app_proofs_value.tex`);
- the reworked price-of-computation section (`sec_computation.tex`);
- the two-order certificate (Lemma `lem:certificate`) and the per-goal input–output corollary (Cor. `thm:io`);
- whether each major issue from rounds 1–2 is actually fixed in the current text, not only in the response letter.

**Material read:**
- all `papers/p1_theory/*.tex` files, plus `NUMBERS.md`, `SPLIT_NOTES.md`, `scripts/value_bits.py` and `scripts/out/value_bits.json`;
- `lean/MTI/MTI/Budget.lean`, and `Round2.lean` (`certificate_pre`, `input_output_sharp`);
- `lean/axioms_output.txt`;
- `reviews/round1/*` and `reviews/round2/p1/*`;
- the primary source of Wu–Wagner–Suh (CNS 2020; NSF PAR full text) and the Ageev–Sviridenko (2004) integrality-gap construction (via lecture notes that reproduce it).

**Independent checks.** Scratch scripts were run with the repository venv and deleted afterwards.
1. **Lean.** `lake env lean MTI/Budget.lean` and `MTI/Round2.lean` elaborate with exit code 0 and no errors; the only warnings are deprecations. All Section 5 theorems appear in `axioms_output.txt` (87 lines), with only `propext / Classical.choice / Quot.sound`. No `sorry`, `admit`, `axiom` or `native_decide` appears in `MTI/MTI/*.lean`. I did not rebuild the whole project.
2. **Section 5 on 2,485 random systems.** Sizes |Θ|, |A| ≤ 8. Gains were of four kinds: uniform, Bernoulli, uniform to the fourth power, and sparse weighted.
   - **LP optimality.** I certified the LP value by an explicit dual solution: duality gap ≤ 9e-15, dual infeasibility ≤ 1e-7, which is solver tolerance. The optimal recommendation channel attains the value with Λ ≤ L (error 4e-16).
   - **Revelation principle.** 14,910 random channels with up to 24 outputs, some deterministic, never beat V(Λ(P)). With tight tolerances (1e-10) the largest excess was 4e-16.
   - **Shape claims, re-run with tight tolerances on 293 systems.** V(1) = s₀ (error 5e-13), concavity (largest second difference 6e-16) and saturation at min(|A|, |Θ|) (error 8e-11) all hold. V(L)/L was nonincreasing in all 2,485 systems.
   - **Corner test (iii).** 0 disagreements in 2,462 decided cases (391 "full", 2,071 "not full"), checked in both directions. For identification under 200 random non-uniform priors the test correctly fails every time.
   - **Part (iv).** 0 violations of (1−(1−1/k)^k)V(k) ≤ D(k), either for the best menu or for the greedy menu. 0 cases of a random *stochastic* k-output channel beating D(k), which checks the convexity step. Adversarial local search over 0/1 goals (k = 2, 3) found D/V no lower than 0.833 and 0.909, above c₂ = 0.75 and c₃ = 0.704. This is consistent with tightness being only asymptotic.
   - **Family (b).** The closed form D(k) = 1 − C(n−k,m)/C(n,m) tends to c_k (k = 2, 3, 4; m up to 5,000). K₄ gives 5/6.
   - **Hedge example (c).** The LP gives V(L) = 0.9 + 0.1(L−1) on [1, 2] and V = 1 beyond. V(10/9) = 0.91111, Γ\* = 0.0177 and R = 0.1520, as stated.
   - **Saeidian et al. formula** for general priors: error 1e-16.
3. **Certificate (b)** ("outside input first"): 0 violations of s ≤ Λ(P′)·max_{o′}Λ(P(·|·,o′))·s₀ on 3,000 random two-stage systems.
4. **Per-goal input–output corollary**: 0 violations of either inequality on 3,000 random systems.
5. **Hard-core example**: s₀ = ½ + 2^{−n−1}, reproduced by brute force for n ≤ 6.
6. **The authors' `value_bits.json`** agrees with every number quoted in Section 5 and in `NUMBERS.md`.

---

## 1. Summary

P1 restates, with careful attribution, the multiplicative g-leakage capacity bound s ≤ Λ(P)s₀ (the "experience theorem", Alvim et al. 2012, Thm 5.1). Around it, P1 builds a small toolkit for evaluating agents:
- a path-maximum adaptive chain rule;
- coin-dependent randomization;
- an open-loop sequential form;
- measurable worlds;
- a certificate of outside information in both orders of arrival;
- a per-goal input–output corollary;
- exact Wordle ceilings;
- a goal-relative formulation of the price of computation.

The new standalone contribution requested by the round-2 editor is Section 5. It studies the fixed-goal value of r worst-case bits, V(2^r) = sup{s\*(S,P) : Λ(P) ≤ 2^r}, and shows:
- **(i) LP form.** By a revelation-principle reduction, V is the value of an explicit LP.
- **(ii) Shape.** V is concave and piecewise linear, V(L)/L is nonincreasing, and V(L) ≤ min(Ls₀, s_full).
- **(iii) Corner test.** V(L) = min(Ls₀, s_full) at every L if and only if it holds at L_c = s_full/s₀.
- **(iv) Menus.** Experiments with ≤ k outcomes are worth exactly the best menu D(k), and c_k·V(k) ≤ D(k) ≤ V(k) with c_k = 1−(1−1/k)^k tight. Computing D(k) is NP-hard, and NP-hard to approximate within 1−1/e+δ.
- **Exact cases.** Identification; a "hidden m-subset" family, which gives the deterministic–noisy gap (K₄: one bit buys certainty, while every two-outcome experiment fails with probability ≥ 1/6); and a hedge goal far below the converse.

**Correctness.** Every statement in Section 5 is correct. All proofs are correct except the proof of Prop. `prop:value-cases`(c), which is incomplete although the claim is true (MF3). The concavity, V(L)/L and corner-test arguments, the threshold-integral rounding proof of (iv), and the convexity argument that stochastic k-output channels are no better than menus all check line by line. Everything else in the paper was already correct in round 2 and is unchanged or correctly amended.

**What remains is textual, and a few attribution points:**
- the headline wording of the corner test is false as written;
- two "new" claims in Section 5 have prior art;
- the computation section claims more than its examples show, and one sentence there is false;
- the proof of Prop. (c) needs patching;
- there is one provenance inconsistency;
- the K₄ verification claim is broader than what Lean proves.

## 2. Recommendation: **Minor revision** (accept after the must-fix items, without another full round)

**Justification:**
- No mathematical error remains in any stated theorem. Every must-fix item below is a wording change, a citation, or a proof patch of at most five lines, and I give the patch for each.
- Every major issue from rounds 1 and 2 is resolved in the text. The one partial item is the "any fraction" example (MF4), and its residual problem has a one-paragraph fix.
- The formal claims are precise, apart from the K₄ phrasing (MF6), and the Section 5 Lean files compile.

**On significance**, a judgement I leave to the editor. Section 5 is a real, correctly positioned and useful fixed-goal complement to the converse. Its mathematical core, however, is an LP that Wu et al. (2020) already wrote down, plus a known integrality-gap analysis of the k-location/max-coverage relaxation (Cornuéjols–Fisher–Nemhauser 1977; Ageev–Sviridenko 2004). The new parts are:
- the identification of V with that LP via the revelation principle;
- the corner test, a two-line consequence of concavity;
- the interpretation of the integrality gap as the price of insisting on experiments with at most 2^r outcomes.

That interpretation is the most interesting insight in the paper ("the best experiment at an integer budget may have to be noisy"). Combined with the formalization and the exact Wordle analysis, I think P1 clears the bar for a careful, honest JMLR theory paper. Its claims of novelty must, however, match the record exactly, because the paper's own standard of attribution is high (MF2).

---

## 3. MUST-FIX issues

### MF1. The headline form of the corner test is false as worded

**Locations:**
- abstract (`main.tex:84`): "the bound Γ ≤ R is attained at every budget if and only if it is attained at a single corner budget";
- contribution 1 (`sec_intro.tex:24`): "the converse Γ ≤ R is attained at every budget if and only if it is attained at one corner budget";
- conclusion (`sec_discussion.tex:30`): "a one-point test decides whether the converse is attained at every budget".

**Problem.** For L > L_c = s_full/s₀ the converse can never be attained, because V(L) ≤ s_full < L·s₀. What Theorem `thm:value`(iii) actually states, correctly, is that V(L) = min(L·s₀, s_full) for all L. In words, the converse is attained at every budget up to the corner, and the trivial bound s ≤ s_full is attained beyond it. The headline version, read literally, is false for every goal with s_full < ∞·s₀, i.e. always.

**Fix.** Replace the sentence in all three places with: "the attainable control equals min(r, log(s_full/s₀)), the converse capped by full information, at every budget if and only if it does so at the corner budget r_c = log(s_full/s₀)".

### MF2. Section 5's "what is new" needs two citations and a recalibration

**Locations:**
- `sec_intro.tex:20`: "its formulation as the value of revealable information for a goal, the revelation principle that connects these, the corner test and the deterministic–noisy gap are new";
- `sec_value.tex:37` ("Prior work and what is new");
- `sec_value.tex:31` ("its constant cannot be improved");
- Prop. `prop:value-cases`(b).

**(a) The revelation principle is standard.**
- Replacing a signal by the recommendation of the action it induces, without loss for the decision maker, is the "straightforward signal" step of Bayesian persuasion (Kamenica & Gentzkow 2011, AER, Prop. 1) and the revelation principle of information design (Bergemann & Morris 2016/2019; Myerson 1982 for the general principle).
- The second half, that post-processing does not increase Λ, is the data-processing inequality for maximal leakage (Issa, Wagner & Kamath 2020, IEEE TIT, Lemma 1).
- Wu et al. (2020) formulate their LP directly over mechanisms X → Y. The new step is only the observation that the sup over *arbitrary* channels with Bayes decoding reduces to their LP. That is worth stating, but it is not a new principle.

*Fix:* cite these sources and change "the revelation principle … are new" to "we use the standard revelation-principle reduction (…) to identify V with this LP".

**(b) The tightness instance is the classical integrality-gap instance.**
- Family (b) takes worlds to be all m-subsets of an n = km element ground set, actions to be elements, and k actions chosen. This is the Ageev–Sviridenko (2004, J. Comb. Optim. 8:307–328, §3) construction showing that the max-coverage LP has integrality gap arbitrarily close to 1 − (1−1/k)^k.
- The two parameterizations coincide by C(n−k,m)/C(n,m) = C(n−m,k)/C(n,k). Ageev–Sviridenko state the gap in terms of element frequency; the paper states it in terms of the number of chosen sets, with n = km. The instance and the product formula are the same.
- Wu et al. (2020, §IV) already note that deterministic mechanisms at integer exp-leak budgets are the schemes "induced by a subset" (i.e. menus), and bound the greedy against the deterministic optimum by submodularity. They also show D = V at integer points for staircase costs.
- What is new is therefore that the gap is *nonzero for general goals and as large as the LP integrality gap*, read as the price of insisting on experiments with ≤ 2^r outcomes. The tight instance itself is not new.

*Fix:* cite Ageev–Sviridenko (2004) at Theorem `thm:value`(iv) ("its constant cannot be improved") and at Prop. (b). Also check whether Cornuéjols et al. (1977) already show that their LP bound is tight, and cite them if so. Recast "the deterministic–noisy gap is new" as "its interpretation as a deterministic–noisy gap in experiment design is new".

**(c) The corner test is a corollary of concavity.**
- The corner test follows from V(1) = s₀, V ≤ L·s₀ and concavity in two lines. More generally, if V(L′) = L′s₀ for *any* L′ > 1, then V(L) = L·s₀ on [1, L′].
- Calling it "new" is defensible, but call it a corollary.
- Optionally, state the more informative quantity L\* = max{L : V(L) = L·s₀}, the largest budget at which every bit is fully convertible. The test says L\* = L_c iff the converse is attained, and L\* is computable by the LP.

### MF3. The proof of Prop. `prop:value-cases`(c) is incomplete

**Location:** `app_proofs_value.tex:15`.

**Problem.** The proof computes Λ and the value only for recommendation channels that never send a world to the *other* world's specialist. It then dismisses such mass with "mass on the other world's specialist only lowers the value". That ignores the fact that the same mass can *lower Λ*: it removes mass from the safe column, whose maximum is 1 − min(p₁, p₂). So the reduction to the restricted family is not justified as written. The claim is true; my LP check gives V = 0.9 + 0.1(L−1) exactly on [1, 2].

**Fix.** Replace the proof with the general LP bound. Let world i go to its own specialist with probability p_i, to the other specialist with probability q_i, and to the safe action otherwise. Then:
- the value is 0.9 + 0.05(p₁+p₂) − 0.45(q₁+q₂);
- Λ − 1 ≥ max(p₁,q₂) + max(p₂,q₁) − min(p₁+q₁, p₂+q₂) ≥ p₁ + p₂ − (p₁+q₁+p₂+q₂)/2 = (p₁+p₂−q₁−q₂)/2;
- hence value − 0.9 ≤ 0.05(p₁+p₂−q₁−q₂) ≤ 0.1(Λ−1);
- the channel with p₁ = p₂ = t, q = 0 attains equality.

### MF4. Price of computation: one false sentence, and "any fraction" is not shown

**Locations:**
- `sec_computation.tex:32`: "In both examples Δ_T/Γ\* → 1";
- Example `ex:fraction` (l.35): "which can be placed anywhere in (0,1)";
- abstract: "any fraction of the attainable control";
- contribution 6 (`sec_intro.tex`): "any prescribed fraction".

**(a) The sentence is false for Example `ex:invert`.**
- Γ\* = n there, and Δ_T = log(1/s\*_T).
- Under one-wayness alone, Δ_T = ω(log n), so Δ_T/Γ\* may tend to 0.
- Under 2^{−cn} hardness, Δ_T/Γ\* ≥ c, not → 1.
- Only Example `ex:owf` has Δ_T/Γ\* → 1.

(This framing came from the round-2 report, which said "≥ c in Example `ex:invert`". The text turned it into "→ 1".)

**(b) Example `ex:fraction` does not determine the fraction.** It brackets the fraction in [c·α, α] with α = m/(n+m). The fraction is neither placed at a prescribed value nor shown to converge. Note also that c = 1 is impossible: hard-wiring poly(m) preimages already gives s\*_T > 2^{−m}. So "c ∈ (0,1]" in Example `ex:invert` should read "c ∈ (0,1)".

**Fix.** Either:
- reword: Example `ex:invert` "Δ_T/Γ\* ≥ c"; Example `ex:fraction` "Δ_T/Γ\* lies in [cα, α] for any prescribed α ∈ (0,1)"; abstract "computation can cost one bit, a constant fraction of R, or a fraction of Γ\* bounded away from 0 and 1 at any prescribed level"; or
- **(better) replace Example `ex:fraction`** with a construction that attains an exact limit under plain one-way permutations (secure against non-uniform circuits):
  - Let θ = (x₁, (x⁽ⁱ⁾, r⁽ⁱ⁾)_{i≤j}), with x₁ ∈ {0,1}^n and x⁽ⁱ⁾, r⁽ⁱ⁾ ∈ {0,1}^ℓ, all uniform.
  - Let o = (x₁, (f(x⁽ⁱ⁾), r⁽ⁱ⁾)_i) and S = [a = (x₁, b₁, …, b_j)], with b_i = ⟨x⁽ⁱ⁾, r⁽ⁱ⁾⟩ mod 2.
  - Then s\* = 1, s₀ = 2^{−n}(½ + 2^{−ℓ−1})^j, and Γ\* = n + j − O(j·2^{−ℓ}).
  - By Goldreich–Levin and a j-step hybrid, (f(x⁽ⁱ⁾), r⁽ⁱ⁾, b_i)_i is indistinguishable from the same tuple with b replaced by uniform bits. So a size-T predictor of (b_i)_i succeeds with probability ≤ 2^{−j} + negl(ℓ). Since s\*_T ≥ 2^{−j}, we get Δ_T ∈ [j − log(1 + 2^j·negl), j].
  - Take j = ⌈log ℓ⌉, so that 2^j·negl(ℓ) is still negligible, and n = ⌈j(1−α)/α⌉. Then Δ_T/Γ\* → α for any real α ∈ (0,1).
  - This makes "any prescribed fraction" literally true. Also state the non-uniform-security assumption on f explicitly in the "examples below assume" sentence.

### MF5. Provenance: a companion number is quoted but `NUMBERS.md` says none are

**Locations:** `sec_computation.tex:42` ("raised its success from 40/80 to 73/80 tasks"); `NUMBERS.md:52` ("P1 no longer quotes numbers from the companion papers"); `reviews/round2/p1/RESPONSE.md` (lists "40/80→73/80" among the P3 numbers "removed").

**Problem.**
- The number is from P2 (`papers/p2_engineering/NUMBERS.md:70`, `exp/eng/out/summary.json`), not P3, and it is still in P1.
- `sec_contrib.tex` asserts that "every number is traced in `NUMBERS.md`". That is currently false for this number, and the response letter misdescribes what was done.

**Fix.** Either drop the numbers and keep a qualitative pointer, or add a `NUMBERS.md` row pointing to the P2 source and correct the `NUMBERS.md` header sentence. Correct the response letter's statement as well.

### MF6. The verification claim for the K₄ instance is broader than the Lean statement

**Location:** `sec_formal.tex:6` ("… and the K₄ instance (n=4, k=2) of Proposition `prop:value-cases`(b)"); `app_lean.tex:35`.

**Problem.**
- Prop. (b) says that *every experiment with at most k outcomes*, stochastic ones included, has s\* ≤ D(k).
- `subset_gap` (Budget.lean:285) proves the bound only for *deterministic* channels `detCh f` with |image f| ≤ 2.
- The extension to stochastic two-outcome channels uses the convexity argument of Theorem `thm:value`(iv). That argument is on paper and appears in neither the checked list nor the not-checked list.

Precision of the verification claims was a must-fix in both earlier rounds.

**Fix.** Write "the K₄ instance for deterministic two-outcome experiments (the extension to stochastic ones, by convexity of s\* in P, is on paper)". Add "the convexity step of (iv)" to the not-checked list.

### MF7. JMLR title-page requirement (submission build)

`main_submission.pdf` still gives no e-mail or postal address for the corresponding author. JMLR requires these, and round-2 R3 M7(e) raised it; the response deferred it. Add them before submission.

---

## 4. OPTIONAL issues

1. **Abstract wording, "they can lose a factor 1−(1−2^{−r})^{2^r}, no more".** "Lose a factor c" reads as losing a fraction c. Write "they retain at least a fraction 1−(1−2^{−r})^{2^r} of the optimum, and no larger constant is possible". The intro has the same issue ("lose exactly up to a factor").
2. **`sec_value.tex:49`, "the converse Γ ≤ R and the exact value log(V(2^R)/s₀) now bracket what any agent can do".** Both are upper bounds on an agent's Γ (Γ ≤ log(V/s₀) ≤ R). "Bracket" suggests a lower and an upper bound. Write "the converse is an upper bound on the exact value log(V(2^r)/s₀), which is attainable".
3. **NP-hardness requires k to be part of the input.** For fixed k, D(k) is computable in time O(|A|^k·|Θ|). Say "with k part of the input". This also explains why the greedy factor c_k > 1−1/e for fixed k does not contradict Feige.
4. **Saturation in (ii).** V(L) = s_full already holds for L ≥ k_full, the smallest k with D(k) = s_full, i.e. the minimum number of actions that are optimal in every world. This is sharper than min(|A|, |Θ|). One phrase.
5. **Definition of V.** Restricting to finite O is harmless; countable O gives the same value by the revelation principle. One sentence would preempt a reader's question.
6. **Context for V.** V is a value of information under a capacity-type information cost. A sentence contrasting it with rational inattention (Sims 2003, cited), where the cost is mutual information and the optimal signal is generally noisy, would help ML/econ readers. The deterministic–noisy gap is then an order-∞ analogue.
7. **Numerical-check paragraph (`sec_value.tex:49`).**
   - State that the corner check in `value_bits.py` counts disagreements only in the "not full ⇒ deviation" direction, and in the other direction reports a maximum deviation (7.8e-9).
   - State the solver tolerances. With default HiGHS tolerances, some checks show 1e-7 "violations" (I reproduced this); with 1e-10 they vanish.
8. **Example `ex:owf` / Remark `rem:echo`.** Say "one-way permutations secure against non-uniform polynomial-size circuits", since agents are non-uniform circuits.
9. **Section 5 title and theorem name.** "Value of r worst-case bits" is good. Consider also naming the integer-budget gap ("integrality gap of experiments") so that later work can cite it.
10. **Abstract length (~330 words).** JMLR has no hard limit, but trimming the list of "small extensions" would sharpen the message, which is now Section 5.
11. **Lemma `lem:certificate`, Wordle example.** "Such as 243^t after t Wordle rounds": 238^t is valid and machine-checked; using it would be consistent with Cor. `cor:wordle`.

---

## 5. Status of the major issues from rounds 1 and 2 (verified against the current text)

| Round / referee / issue | Status | Evidence in current text |
|---|---|---|
| R1·r1 M1: open problem ill-posed (sup over goals) | **Resolved** | Def. `def:bounded` is goal-relative; Remark `rem:echo` shows the goal-uniform version is trivial. Residual overstatement in the examples: MF4. |
| R1·r1 M2: η = Γ/R unsound as a measure | **Resolved** | ε = Γ/Γ\*, κ = Γ\*/R and the acquisition/conversion split (`sec_model.tex`); "profile, no single number" (intro, Scope). |
| R1·r1 M3: forensic bits are max-leakage bits | **Resolved** | Lemma `lem:certificate` with units, prior-mismatch caveat, sampling model and Shannon counterpart; §6.3 example (2.99 vs 0.034 vs 0.0059 bits, reproduced). |
| R1·r1 M4: reference prior | **Resolved** | §4.6 hierarchical prior θ = (L, w), "certifies *at least* 2.49 bits", R(P₀) ≈ 8,771, κ ≈ 0.03%, statistical version excluded. Arithmetic checked. |
| R1·r1 M5: scope (static world, finite sets, sequences) | **Resolved** | Thm `thm:sequential` scope sentence corrected, with the fair-coin counterexample and Kuhn; Prop. `prop:general-theta`(a),(b) with the Gaussian example (Λ formula checked). |
| R1·r1 M6: Lean fidelity | **Resolved** (one new imprecision) | Exact checked and not-checked lists; Budget/Round2 compile. K₄ phrasing: MF6. |
| R1·r1 M7: engineering information bound | **Resolved** (theory side) | Thm `thm:tree` path-maximum bound; application moved to P2. |
| R1·r1 M8: Shannon analogy not earned | **Resolved as far as possible** | "How far the analogy goes" paragraph; Section 5 supplies the fixed-goal one-shot achievability that was missing. Title kept (editor: not blocking). |
| R3·r1 M2: continuous Θ | **Resolved** | Prop. `prop:general-theta`, with a density version. |
| R3·r1 M4: formalization claims | **Resolved** | Abstract: "finite-set statements listed … paper proofs for …". |
| R4·r1 M1/M2: title and framing, analogy | **Partly (editorial)** | Scope in the abstract's first sentence and "We borrow this move"; title unchanged by the author's choice. |
| R4·r1 M3: novelty delineation | **Resolved for §§3–4; partly for §5** | All known results are marked known with pin-cites. Section 5 lacks Kamenica–Gentzkow / Issa et al. (revelation principle, data processing) and Ageev–Sviridenko (tight instance): MF2. |
| R4·r1 M4: VoI / control literature | **Resolved** | §2 paragraphs; for §5, information design is still missing (MF2a). |
| R4·r1 M5: η and the prior | **Resolved** | See R1·r1 M2 and M4. |
| R4·r1 M7: contamination literature | **Resolved** | Oren et al., Golchin, Mirzadeh; §8.1 "Relation to existing tests". |
| R4·r1 M10: authorship/AI statement | **Resolved** (submission build) | AI Contribution Statement with TMLR/arXiv/COPE; specific responsibility statement. |
| R4·r1 M11: length | **Partly** | 39 pp. (main body ≈ 25 pp.); Lean listings removed. Acceptable. |
| R1·r2 M1: Γ\* is g-leakage; Thm `thm:attainable` known | **Resolved** | `sec_model.tex` (prior/posterior g-vulnerabilities, Defs. 3.2–3.3); Thm header "known, Def. 3.3, Thms 4.1, 5.1"; Prop. `prop:fano` marked known (CGZ 2016). |
| R1·r2 M2: sequential scope sentence false | **Resolved** | Text verified, including the counterexample. |
| R1·r2 M3: 2.49-bit example violates θ ∼ π | **Resolved** | Hierarchical prior written out. |
| R1·r2 M4(a): Δ_T = 0 where "all difficulty is computation" | **Resolved** | "Price of *using* the observation"; "What Δ_T does not price"; uniform-agent split of the total loss (identity checked). |
| R1·r2 M4(b): OP(ii) cannot exclude echo | **Resolved** | OP(ii) asks for classes that exclude goals computing the channel; Remark `rem:echo` covers size bounds. |
| R1·r2 M4(c): examples do not bracket Δ_T/Γ\* | **Partly** | Example `ex:fraction` added, but it only brackets; "→ 1 in both examples" is false (MF4). |
| R1·r2 M5: I/O bound is per-goal T1 | **Resolved** | Cor. `thm:io` with the sharper intermediate bound; cyclic-shift attainment; Lean `input_output_sharp` (checked). |
| R2·r2 M1: abstract attributes unformalized results to Lean | **Resolved** | Abstract verified. |
| R2·r2 M2: certificate covers only one order | **Resolved** | Lemma `lem:certificate`(a),(b); Lean `certificate_pre` (read and compiled); my random check: 0 violations. |
| R3·r2 M1, M2: attributions (g-leakage, Fano, Köpf, Rosas) | **Resolved** | Verified in intro, §2, §4. |
| R3·r2 M3: standalone contribution | **Resolved, with caveat** | Section 5. Correct and useful; novelty must be stated as in MF2. |
| R3·r2 M4: title/subtitle | **Partly (editorial)** | Alternative implemented (scope in the abstract). |
| R3·r2 M5: abstract and machine-checking | **Resolved** | |
| R3·r2 M6: companion papers | **Mostly resolved** | P3 numbers gone; "consistent with" and Δ_{T,K} defined. P2 number untraced in `NUMBERS.md` (MF5). |
| R3·r2 M7: authorship/JMLR compliance | **Mostly resolved** | (a)–(d) done; (e) e-mail and postal address missing (MF7). |

---

## 6. Strengths

- **Correct mathematics throughout.** In three rounds no stated theorem has been found false, and the new Section 5 is no exception. Its proofs are short and right; the threshold-integral proof of the c_k bound is particularly clean. Every claim I tested survived roughly 30,000 random checks, an explicit LP-duality certificate and an adversarial search.
- **Section 5 answers the right question.** It gives the fixed-goal value of revealable information, exactly computable, with a sharp and memorable structural insight: at an integer budget the optimal experiment may have to be noisy, and restricting to 2^r outcomes costs up to the max-coverage integrality gap. The K₄ example is a good teaching example and is (partly) machine-checked.
- **Exemplary handling of review.** Each round-2 major item was addressed in the text, not only in the letter. Two of them (M2, M3) were fixed with exactly the constructions requested, and one reviewer suggestion that turned out to be false was rebutted with a checked counterexample.
- **Precise formal claims, honest attribution and a well-scoped open problem.** The checked/not-checked lists, the deviations appendix, the name map and the "What is and is not new" paragraph remain well above the norm. The computation section now cleanly separates the cost of using observations from the cost of optimizing under the prior.
- **Reproducibility.** `value_bits.py` reproduces every Section 5 number, and `NUMBERS.md` traces the rest, apart from MF5.

---

## Final answer

**Recommendation: Minor revision.** The mathematics is correct and all prior majors are resolved except one partial item (MF4).

**Must-fix:**
1. **MF1.** Abstract, contribution 1 and conclusion: "Γ ≤ R attained at every budget iff at the corner" is false for L > L_c. Restate as min(r, log(s_full/s₀)).
2. **MF2.** Section 5 attribution: cite Kamenica–Gentzkow / Issa et al. for the revelation-principle and data-processing step, and Ageev–Sviridenko (2004) for the tight all-subsets integrality-gap instance. Recalibrate the "new" claims, and call the corner test a corollary of concavity.
3. **MF3.** The proof of Prop. `prop:value-cases`(c) ignores that cross-specialist mass lowers Λ. Replace it with the three-line LP bound given above.
4. **MF4.** `sec_computation.tex`: "In both examples Δ_T/Γ\* → 1" is false for Example `ex:invert`, and Example `ex:fraction` only brackets the fraction. Reword "any fraction", or use the j-hard-core-bit construction given above, which attains any α.
5. **MF5.** The P2 number "40/80 → 73/80" is quoted in P1 but not traced in `NUMBERS.md`, which says that no companion numbers are quoted. Fix one or the other, and fix the response letter.
6. **MF6.** `sec_formal.tex`: the K₄ instance is machine-checked only for deterministic two-outcome channels. Say so, and list the convexity step as not checked.
7. **MF7.** Add the corresponding author's e-mail and postal address to the submission title page (JMLR requirement).
