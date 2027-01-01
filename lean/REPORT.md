# Lean formalisation report — A Mathematical Theory of Intelligence

**Status (final submission version): `lake build` succeeds; no `sorry`, `admit`, new `axiom` or `native_decide`.
`Axioms.lean` audits 181 theorems (124 for the P1 results and the Battleship running example — Theory,
Extensions, Adaptive, Guessing, Budget, Additions, Battleship, Alpha, Coding —, 12 for the P4 price-of-computation
core — Compute —, 14 for interpretation vs decision — Interp —, 23 for the V3 decomposition, knowledge, knowledge
conversion, measurement and uniqueness of control — Decomp, `V3/theory/THEOREMS.md` — and 8 for the circuit
checker of the companion benchmark);
every one depends only on `propext`, `Classical.choice`, `Quot.sound` (or a subset).**

Machine-checked paper results (finite sets): T1 (+ deterministic-policy form, log form `control_le_revelation_log'`
under `s > 0` alone), Cor. T1b (multiplicative forms, Λ ≤ |Θ|, Λ = |f(Θ)| for deterministic channels),
Thm "attainable control" (s ≤ s* ≤ Λ s₀, s₀ ≤ s*, Bayes policy attains s*), T2, first sentence of Prop.
"identification attains revealable information" (`ml_attains`), T3 (two-stage, n-round; also
`chain_rule_rounds'` with `0 ≤ B t` instead of `[Nonempty O]`), Thm "variable-length adaptive chain rule"
(decision trees), Lemma "private randomness" (coin-dependent experiments), Lemma "certificate" in both orders
of arrival (`certificate`: outside input after the modelled channel; `certificate_pre`: outside input first),
expectation (non-statistical) form, Thm "sequential experience theorem", Cor. "Battleship ceiling" for
deterministic strategies with a fixed schedule of shots and questions (question Λ ≤ 2, shot Λ ≤ 2k+1, first shot
Λ ≤ k+1, success ≤ (2k+1)^t 2^q s₀ for every goal), the exact strip instance of the worked examples, T4, Cor. "input–output" (`input_output_sharp`, per-goal form, and `input_output`), T5, T5b,
the two halves of Thm "Shtarkov identity", Prop. "consistent agents convert perfectly" end to end
(`consistent_attains_solved`), and the circuit checker.

**Value of r worst-case bits** (`Budget.lean`, paper Thm "value of r bits" and Prop. "exact
cases and a gap"): data processing for Λ (`revelation_garble_le`); revelation principle (`bayes_recommendation`,
`recValue_le_bayesValue`); upper bound s* ≤ min(L·s₀, s_full) (`budget_value_le`, `bayesValue_le_full`);
the mixing step behind concavity (`revelation_mix_le`, `budget_mix`); identification under the uniform prior,
V(L) = L/|Θ| for every real 1 ≤ L ≤ |Θ| (`ident_value`, attainment by `leakChannel` and upper bound);
deterministic channels are menus (`det_channel_menu`); the K₄ gap instance (`subset_gap`: a stochastic channel
with Λ = 2 attains s* = 1 = Λ·s₀, every deterministic channel with ≤ 2 outputs has s* ≤ 5/6).

**Why revealable information: the α-family** (`Alpha.lean`, paper Sec. "Why revealable information? The
α-family"): for R = C_∞ the axioms of Thm "the axioms admit a continuum of solutions" — additivity
(`revelation_tensor`, `R_tensor`), garbling monotonicity (`R_garble_le`), normalisation (`revelation_id_bool`);
Thm "what singles out R" (i) — Λ is the greatest value of s/s₀ over priors, goals and policies
(`revelation_isGreatest`), attained under every full-support prior (`prior_uniform_attains`); (ii) — the
action-channel bound s ≤ s₀·Λ(PQ) (`success_le_blind_mul_revelation_garble`), its reduction to ≤ |A| rows
(`revelation_garble_le_sub`, `kAction_bound`, `revelation_sub_le`), the bound s ≤ |A|·s₀ (`kAction_card`), its
attainment by identification on the chosen rows (`kAction_attained`) and Λ of two rows = 1 + TV
(`revelation_two_rows`); the fogged-shot example — Λ(BEC_β) = 1 + β (`revelation_bec`), I(π; BEC_β) = β·h(π)
(`mutualInfo_bec`, in nats), I ≤ β bits < log₂(1+β) = R for every prior (`bec_shannon_lt_R`), and I = R = 1 bit
for the noiseless question (`noiseless_shannon_eq_R`).

**Rates in an uncooperative world** (`Coding.lean`, namespace `MTI.Coding`, paper Sec. "Rates in an Uncooperative
World"): the every-n converse of the coding theorem in Lagrangian form, n·W ≤ E Σ_j (d_j + λ N_j) for every finite local
strategy tree, every n and every λ (`lagrangian_converse`), through exact private simulation (`MStrat.sim_dist`,
`MStrat.sim_cost`, `MStrat.sim_WF`) and product-prior resampling (`prodW_update`, `sum_resample`), with the convexity step
(`converse_convexity`); the expected-budget counterexample (`expected_budget_counterexample`, `noiseless_cell_lagrangian`);
the trivial algebra behind the anatomy of the price (`price_split`, proved `by ring`, and `zero_price_iff`, an order
fact; these are listed for completeness and carry none of the theorem's information-theoretic content);
the strict chord (garbling) inequality off the matched point, binary and M-ary (`grv_garbling_strict`,
`qary_grv_garbling_strict`, `qaryEntropy_max`); the erasure converse and the tightness of repeat-until-revealed
(`erasure_converse`, `erasure_repeat_cost`, `erasure_repeat_dist`, `erasure_repeat_tight`); and, for a uniform bit seen
through BSC(p), E d + (½−p) E N ≥ ½ for every finite adaptive strategy (the lower bound in Prop. "adaptivity" (i);
achievability by mixing is on paper) (`bsc_risk_step`, `bsc_risk_chord`,
`bsc_weight_bound`, `bsc_potential`, `bsc_chord_lower_bound`).

**The price of computation** (`Compute.lean`, namespace `MTI.Compute`, P4 `papers/p4_compute/THEORY.md`): T1 for a
deterministic experience map into an arbitrary type (`det_experience`); interleaved adaptive strategies with real
experiments (outcomes in a finite type E) and binary simulator calls (`MTree`, `run`), the recursive Littlestone
dimension (`LdimLe`, `LdimLe.mono`, `LdimLe.succ`) and the transcript count ≤ |E|^{e(τ)}·Σ_{i≤d} C(k(τ), i)
(`card_image_run_le`, with `lsum_succ`); the simulator-priced control theorem s ≤ |E|^{e}·Σ_{i≤d}C(k,i)·s₀
(`sim_priced_control`) and the needle (Lipschitz global optimisation) bound s ≤ (k+1)·s₀ (`needle_ldim`,
`needle_control`); the two resource chain rules for a two-block strategy whose second block adapts to the first,
s ≤ Λ̄(P₂)·B₁ and s ≤ Λ(P₁)·B₂ for any bounds B on the single-block problems — hence for every policy class closed
under hard-wiring (`chain_value_later`, `chain_value_earlier`), and s ≤ Λ̄(P₂)·s*(P₁) (`chain_bayes_later`); the
four-term decomposition of the full-information ceiling (`control_decomposition`, an identity).

NOT machine-checked (same list as the paper, Sec. "Machine-Checked Formalization"): Prop. I ≤ R (known),
Prop. Fano-type I ≥ d(s‖s₀) (known), Prop. measurable Θ / densities; the statistical (confidence) part of the
certificate lemma; the randomized extension of the Battleship corollary and its adaptive-order extension (by the
path-maximum tree chain rule), V(L) = L/2 for 1 < L < 2 on the strip (corner test), and the randomized clause of Prop.
"consistent agents"; all logarithmic forms other than T1's (T1b, T3, certificate, input–output), which follow
from the multiplicative statements; the max-over-goals identity Λ = max s*/s₀ and the Shtarkov minimax identity
(each assembled from two checked halves); the restriction of Λ to the support of π; in the value-of-r-bits
theorem: the LP form, piecewise linearity, monotonicity of V(L)/L, V(1) = s₀, saturation, the corner test,
the extension from deterministic to stochastic channels with ≤ k outputs (convexity of s* in P), the realization
of a menu by a deterministic channel, monotonicity of V, the partition attainment and the case L > M in the
identification proposition, the rounding bound and its tightness, the general m-subset family, the "hedge" example and the complexity
statements; all numerical values of the 8×8 game (computed in `papers/p1_theory/scripts/battleship_example.py`
from the exact prior enumeration), the random-instance checks of
`papers/p1_theory/scripts/value_bits.py`); the cryptographic examples of the pricing-computation section;
the synthetic checks; in the α-family section: everything about C_α for finite α (Rényi divergences are not
defined in Lean), the functional U and the convexity and maximality statements, the order reversal and all its
numbers, Thm "what singles out R" (iii)–(iv), Thm "α-control bound", Thm "two levels" except the identity
Λ(P⊗P′) = Λ(P)Λ(P′) used in (a), and the numerical checks of `papers/p1_theory/scripts/alpha_family.py`; in the rates section: Fenchel duality and the
other properties of D*, achievability and the strong converse, every mutual-information statement (the single-letter
cooperative bound and the information content of the anatomy; the chain rule over strategy trees is not formalised)
and the results resting on it, the noisy-probe, universal-menu, adaptivity (ii)–(iii), goal-dependence and one-shot
propositions, the exponent theorem, and all numbers (scripts in `papers/p1_theory/scripts/rates/`); in the P4
price-of-computation core: stochastic experiments and noisy simulator calls in the interleaved theorem (paper proof
by the same induction with Λ-weights), m-ary simulator outputs, the general interleaved (non-two-block) resource
chain rule, tightness (d-sparse class) and every IBC / Raz / cryptographic instance, the noise formulas for Λ, the
diagnostic and all numbers (scripts in `papers/p4_compute/scripts/`).

Naming: the revelation factor Λ(P) = Σ_o max_θ P(o|θ) is `MTI.revelation` (formerly `leakage`; all
identifiers were renamed, e.g. `control_le_revelation_log`, `revelation_le_card`, `one_le_revelation`,
`revelation_rounds_le_card_pow`).

## Build / check

```bash
export PATH=$HOME/.local/mamba/root/envs/git/bin:$HOME/.elan/bin:$PATH
cd lean/MTI
lake build                      # library MTI: Theory, Extensions, Adaptive, Guessing, Budget, Additions, Battleship, Alpha, Coding, Compute, Interp, Decomp, Circuit
lake build circuit_eval         # executable
lake env lean Axioms.lean > ../axioms_output.txt   # #print axioms for 181 theorems
grep -rnwE 'sorry|admit|axiom|native_decide' MTI/*.lean *.lean   # no output
```

Toolchain: Lean `v4.38.0-rc2`, Mathlib `v4.38.0-rc2` (lake cache). Files: `MTI/Theory.lean` (T1–T5b),
`MTI/Extensions.lean`, `MTI/Adaptive.lean`, `MTI/Guessing.lean`, `MTI/Budget.lean`,
`MTI/Additions.lean`, `MTI/Battleship.lean`, `MTI/Alpha.lean`, `MTI/Coding.lean`, `MTI/Compute.lean`, `MTI/Interp.lean`, `MTI/Decomp.lean`, `MTI/Circuit.lean`, `CircuitMain.lean` (executable), `Axioms.lean`.

## Definitions (Theory.lean)

Kernels are plain real functions with explicit hypotheses (no `PMF`).

```lean
def success (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) (Q : O → A → ℝ) : ℝ :=
  ∑ θ, π θ * ∑ o, P θ o * ∑ a, Q o a * S θ a              -- line 21
def blindValue [Nonempty A] (π : Θ → ℝ) (S : Θ → A → ℝ) : ℝ :=
  univ.sup' univ_nonempty (fun a => ∑ θ, π θ * S θ a)     -- s₀, line 25
def colMax [Nonempty Θ] (P : Θ → O → ℝ) (o : O) : ℝ := univ.sup' univ_nonempty (fun θ => P θ o)
def revelation [Nonempty Θ] (P : Θ → O → ℝ) : ℝ := ∑ o, colMax P o     -- Λ, line 33
```

Section variables: `{Θ A O : Type*} [Fintype Θ] [Fintype A] [Fintype O] [Nonempty Θ] [Nonempty A]` (nonemptiness is needed for the max).

## Theorems

### T1 — Experience theorem: s ≤ Λ(P)·s₀

Status: PROVED (hypotheses weakened: only π≥0, S≥0, P≥0, Q≥0, Σ_a Q o a = 1 are assumed; Σπ=1, Σ_o P=1 and S≤1 are not needed). Log corollary Γ ≤ L given in natural log (`control_le_revelation_log`, requires s>0, s₀>0).

`MTI.experience_theorem` — `lean/MTI/MTI/Theory.lean:69`

```lean
theorem experience_theorem (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) (Q : O → A → ℝ)
    (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    success π S P Q ≤ revelation P * blindValue π S
```

`MTI.control_le_revelation_log` — `lean/MTI/MTI/Theory.lean:121`

```lean
theorem control_le_revelation_log (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ)
    (Q : O → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1)
    (hs : 0 < success π S P Q) (hs₀ : 0 < blindValue π S) :
    Real.log (success π S P Q) - Real.log (blindValue π S) ≤ Real.log (revelation P)
```

### T1b — Cardinality form: s ≤ |O|·s₀ (and 1 ≤ Λ ≤ |O|)

Status: PROVED. Here P is assumed stochastic (needed for P θ o ≤ 1).

`MTI.revelation_le_card` — `lean/MTI/MTI/Theory.lean:100`

```lean
theorem revelation_le_card (P : Θ → O → ℝ) (hP : ∀ θ o, 0 ≤ P θ o)
    (hP1 : ∀ θ, ∑ o, P θ o = 1) : revelation P ≤ Fintype.card O
```

`MTI.one_le_revelation` — `lean/MTI/MTI/Theory.lean:108`

```lean
theorem one_le_revelation (P : Θ → O → ℝ) (hP1 : ∀ θ, ∑ o, P θ o = 1) : 1 ≤ revelation P
```

`MTI.experience_theorem_card` — `lean/MTI/MTI/Theory.lean:113`

```lean
theorem experience_theorem_card (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ)
    (Q : O → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hP1 : ∀ θ, ∑ o, P θ o = 1) (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    success π S P Q ≤ Fintype.card O * blindValue π S
```

### T2 — Tightness

Status: PROVED for every k. Instance: `tPrior k θ = 1/2^k`, `tGain k θ a = [a=θ]`, `tChan k θ o = [o=θ]`, `tPol k o a = [a=o]` on `Fin (2^k)` (Theory.lean:144-147). Gives s = 1, s₀ = 1/2^k, Λ = 2^k and s = Λ·s₀.

`MTI.tightness` — `lean/MTI/MTI/Theory.lean:176`

```lean
theorem tightness :
    success (tPrior k) (tGain k) (tChan k) (tPol k) = 1 ∧
    blindValue (tPrior k) (tGain k) = 1 / (2 : ℝ) ^ k ∧
    revelation (tChan k) = (2 : ℝ) ^ k ∧
    success (tPrior k) (tGain k) (tChan k) (tPol k) =
      revelation (tChan k) * blindValue (tPrior k) (tGain k)
```

### T3 — Adaptive chain rule

Status: PROVED. Two-stage kernel `adaptive2 P₁ P₂ θ (o₁,o₂) = P₁ θ o₁ * P₂ θ o₁ o₂`. n-round form: `adaptiveKernel step n θ h` is defined recursively (round t channel `step t θ h` depends on the history `h : Fin t → O`); proved Λ ≤ ∏_{t<n} B_t for any per-round bounds B_t on the conditional revelations, hence Λ ≤ |O|^n for stochastic rounds. Extra hypothesis `[Nonempty O]` in the n-round versions: without it the product form is false (O = ∅, B 0 = 1, B 1 = −1: hB is vacuous at t=1 since there are no histories, Λ(K₂)=0 > −1). The |O|^n corollary would also hold for O = ∅, but it is stated with `[Nonempty O]` too (harmless: a round with no possible observation is meaningless). The Battleship corollary instantiates this n-round form (`Battleship.schedule_revelation_le`, below). Variable-length strategies: Adaptive.lean.

`MTI.chain_rule_bound` — `lean/MTI/MTI/Theory.lean:200`

```lean
theorem chain_rule_bound (P₁ : Θ → O₁ → ℝ) (P₂ : Θ → O₁ → O₂ → ℝ)
    (h₁ : ∀ θ o₁, 0 ≤ P₁ θ o₁) (h₂ : ∀ θ o₁ o₂, 0 ≤ P₂ θ o₁ o₂) (B : ℝ)
    (hB : ∀ o₁, revelation (fun θ o₂ => P₂ θ o₁ o₂) ≤ B) :
    revelation (adaptive2 P₁ P₂) ≤ revelation P₁ * B
```

`MTI.chain_rule` — `lean/MTI/MTI/Theory.lean:216`

```lean
theorem chain_rule [Nonempty O₁] (P₁ : Θ → O₁ → ℝ) (P₂ : Θ → O₁ → O₂ → ℝ)
    (h₁ : ∀ θ o₁, 0 ≤ P₁ θ o₁) (h₂ : ∀ θ o₁ o₂, 0 ≤ P₂ θ o₁ o₂) :
    revelation (adaptive2 P₁ P₂) ≤
      revelation P₁ * univ.sup' univ_nonempty (fun o₁ => revelation (fun θ o₂ => P₂ θ o₁ o₂))
```

`MTI.chain_rule_rounds` — `lean/MTI/MTI/Theory.lean:247`

```lean
theorem chain_rule_rounds [Nonempty O] (step : (t : ℕ) → Θ → (Fin t → O) → O → ℝ)
    (hs : ∀ t θ h o, 0 ≤ step t θ h o) (B : ℕ → ℝ)
    (hB : ∀ t (h : Fin t → O), revelation (fun θ o => step t θ h o) ≤ B t) :
    ∀ n, revelation (adaptiveKernel step n) ≤ ∏ t ∈ range n, B t
```

`MTI.revelation_rounds_le_card_pow` — `lean/MTI/MTI/Theory.lean:264`

```lean
theorem revelation_rounds_le_card_pow [Nonempty O] (step : (t : ℕ) → Θ → (Fin t → O) → O → ℝ)
    (hs : ∀ t θ h o, 0 ≤ step t θ h o) (hs1 : ∀ t θ h, ∑ o, step t θ h o = 1) (n : ℕ) :
    revelation (adaptiveKernel step n) ≤ (Fintype.card O : ℝ) ^ n
```

### T4 — Control converse

Status: PROVED. `rowMax W y = max_a W a y` (Theory.lean:280). Normalised version uses 1/|G|; for G = ∅ both sides are 0 only because Lean defines x/0 = 0 — an artefact, not a strengthening (the paper assumes M ≥ 1).

`MTI.control_converse` — `lean/MTI/MTI/Theory.lean:284`

```lean
theorem control_converse (W : A → Y → ℝ) (Q : Y → A → ℝ) (G : Finset Y)
    (hW : ∀ a y, 0 ≤ W a y) (hQ : ∀ y a, 0 ≤ Q y a) (hQ1 : ∀ y, ∑ a, Q y a = 1) :
    ∑ g ∈ G, ∑ a, Q g a * W a g ≤ ∑ y, rowMax W y
```

`MTI.control_converse_avg` — `lean/MTI/MTI/Theory.lean:300`

```lean
theorem control_converse_avg (W : A → Y → ℝ) (Q : Y → A → ℝ) (G : Finset Y)
    (hW : ∀ a y, 0 ≤ W a y) (hQ : ∀ y a, 0 ≤ Q y a) (hQ1 : ∀ y, ∑ a, Q y a = 1) :
    (1 / (G.card : ℝ)) * ∑ g ∈ G, ∑ a, Q g a * W a g ≤ (∑ y, rowMax W y) / G.card
```

### T5 — Bayes mixture dominance

Status: PROVED. `mixture π P x = Σ_θ π θ * P θ x`. Log forms in natural log and in bits (`Real.logb 2`). Sequences are any type X (no finiteness needed).

`MTI.mixture_dominance` — `lean/MTI/MTI/Theory.lean:318`

```lean
theorem mixture_dominance (π : Θ → ℝ) (P : Θ → X → ℝ) (hπ : ∀ θ, 0 ≤ π θ)
    (hP : ∀ θ x, 0 ≤ P θ x) (θ : Θ) (x : X) : π θ * P θ x ≤ mixture π P x
```

`MTI.mixture_regret` — `lean/MTI/MTI/Theory.lean:323`

```lean
theorem mixture_regret (π : Θ → ℝ) (P : Θ → X → ℝ) (hπ : ∀ θ, 0 ≤ π θ)
    (hP : ∀ θ x, 0 ≤ P θ x) (θ : Θ) (x : X) (hπθ : 0 < π θ) (hPθ : 0 < P θ x) :
    -Real.log (mixture π P x) ≤ -Real.log (P θ x) + Real.log (1 / π θ)
```

`MTI.mixture_regret_bits` — `lean/MTI/MTI/Theory.lean:334`

```lean
theorem mixture_regret_bits (π : Θ → ℝ) (P : Θ → X → ℝ) (hπ : ∀ θ, 0 ≤ π θ)
    (hP : ∀ θ x, 0 ≤ P θ x) (θ : Θ) (x : X) (hπθ : 0 < π θ) (hPθ : 0 < P θ x) :
    -Real.logb 2 (mixture π P x) ≤ -Real.logb 2 (P θ x) + Real.logb 2 (1 / π θ)
```

### T5b — Learning converse

Status: PROVED. Requires M ≥ 1 (`0 < M`; for M = 0 the ∃ is false). Regret form additionally assumes q(x i) > 0 for all i (otherwise −log q = 0 under Lean's `Real.log 0 = 0` convention; the regret is +∞ informally).

`MTI.learning_converse` — `lean/MTI/MTI/Theory.lean:345`

```lean
theorem learning_converse [Fintype X] (q : X → ℝ) (hq : ∀ x, 0 ≤ q x) (hq1 : ∑ x, q x ≤ 1)
    {M : ℕ} (hM : 0 < M) (x : Fin M → X) (hx : Function.Injective x) :
    ∃ i, q (x i) ≤ 1 / M
```

`MTI.learning_converse_log` — `lean/MTI/MTI/Theory.lean:363`

```lean
theorem learning_converse_log [Fintype X] (q : X → ℝ) (hq : ∀ x, 0 ≤ q x)
    (hq1 : ∑ x, q x ≤ 1) {M : ℕ} (hM : 0 < M) (x : Fin M → X) (hx : Function.Injective x)
    (hpos : ∀ i, 0 < q (x i)) : ∃ i, Real.log M ≤ -Real.log (q (x i))
```

## Extensions (Extensions.lean) — round-1 revision

| paper | Lean | file:line | hypotheses / notes |
|---|---|---|---|
| T1, deterministic policy | `experience_theorem_det` | Extensions.lean:47 | π,S,P ≥ 0 |
| Def. Bayes value s* | `bayesValue` | Extensions.lean:57 | Σ_o max_a Σ_θ π P S |
| Thm attainable: s ≤ s* | `success_le_bayesValue` | Extensions.lean:61 | Q ≥ 0, Σ_a Q = 1 (no sign condition on π,S,P needed) |
| s* attained by deterministic Bayes policy | `bayesValue_attained` | Extensions.lean:73 | — |
| s₀ ≤ s* | `blindValue_le_bayesValue` | Extensions.lean:84 | Σ_o P θ o = 1 only |
| s* ≤ Λ s₀ | `bayesValue_le_revelation_mul` | Extensions.lean:95 | π,S,P ≥ 0 |
| chain s ≤ s* ≤ Λ s₀ | `success_le_bayesValue_le` | Extensions.lean:104 | |
| Prop. identification attains R | `ml_attains` | Extensions.lean:131 | uniform prior `unifPrior`, `idGain`, A = Θ; P ≥ 0 |
| Λ ≤ |Θ| | `revelation_le_card_worlds` | Extensions.lean:152 | P ≥ 0, Σ_o P = 1 |
| Λ ≤ |support| | `revelation_le_support`, `revelation_le_supportCard` | Extensions.lean:162, 176 | 0 ≤ P ≤ 1 |
| Λ of deterministic channel = #image | `revelation_det` | Extensions.lean:184 | |
| Shtarkov/NML | `nml_sum`, `nml_regret`, `shtarkov_lower` | Extensions.lean:214, 219, 225 | `shtarkov_lower` needs `[Nonempty O]`, P ≥ 0, Σq ≤ 1 (q may be negative somewhere: still true) |
| Lemma private randomness | `revelation_coinMix`, `revelation_coinMix_le`, `revelation_indep_coin`, `randomized_experience_theorem` | Extensions.lean:251, 265, 277, 284 | coin law ν ≥ 0, Σν = 1; coin-dependent channels `P r : Θ → Ω r → ℝ` (dependent observation types) |
| Thm input–output | `input_output` | Extensions.lean:311 | Σ_{g∈G} success(g) ≤ Λ(P)·Σ_y max_a W̄_π(y|a); `avgWorld` = W̄_π |
| Lemma certificate | `certificate` | Extensions.lean:361 | contrapositive form: success > Λ(P)·B·s₀ ⇒ ∃ o, Λ(P'(·|·,o)) > B |

## Decision trees (Adaptive.lean)

`DTree Θ O` is an inductive type (`leaf | node (P : Θ → O → ℝ) (next : O → DTree Θ O)`); `Leaves T` is the
finite type of complete transcripts (`PUnit` at a leaf, `Σ o, Leaves (next o)` at a node) with a recursive
`Fintype` instance; `pathProb T : Θ → Leaves T → ℝ` is the product of node probabilities — the strategy's
experience channel. `pathBound c T` = max over root-to-leaf paths of ∏ c(P_v); `depth T` = max number of
experiments on a path. Variable alphabets: all nodes share an ambient finite `O`; a node whose experiment
has |O_q| outcomes puts zero mass elsewhere, and `supportCard P` counts its possible outcomes.

| paper | Lean | file:line |
|---|---|---|
| Thm tree: Λ ≤ max_paths ∏ c_v | `revelation_tree_le` | Adaptive.lean:89 |
| … with c_v = |O_v| | `revelation_tree_le_paths` | Adaptive.lean:124 |
| … ≤ m^K | `revelation_tree_le_pow` | Adaptive.lean:148 |
| T1 for trees | `tree_experience_theorem` | Adaptive.lean:159 |
| Thm sequential (open-loop baseline) | `sequential_experience_theorem` | Adaptive.lean:175 |

`sequential_experience_theorem` is T1 (`experience_theorem_det`) instantiated with action set `Fin n → A`
and a tree channel; its content is the reduction, not a new inequality.

## Guessing games (Guessing.lean)

Deterministic strategy `guess : (t : ℕ) → (Fin t → Pat) → G`, feedback `fb : G → Θ → Pat`, injective naming
`w : Θ → G` (G arbitrary). `hist t θ` is defined by well-founded recursion.

| paper | Lean | file:line |
|---|---|---|
| strategy kernel = paper's `adaptiveKernel` is deterministic | `hist_kernel`, `revelation_hist` | Guessing.lean:52, 73 |
| padding convention | `solvedWithin_iff` | Guessing.lean:98 |
| ceiling #histories/|Θ| (T1 + chain rule instantiated) | `guessing_ceiling_image` | Guessing.lean:134 |
| ceiling |Pat|^t/|Θ| | `guessing_ceiling` | Guessing.lean:167 |
| guess-2 ceiling n(g)/|Θ| | `guessing_ceiling_two` | Guessing.lean:179 |
| Prop. consistent agents attain | `consistent_attains` | Guessing.lean:200 |

The proof of `guessing_ceiling_image` applies `experience_theorem_det` with uniform prior, action set
`Option Θ` (the answer named by the padded guess, `none` for non-answers), identification gain and the
deterministic channel `adaptiveKernel (stepK fb guess) t`; s₀ ≤ 1/|Θ| and Λ = #image(hist t) ≤ |Pat|^t.

## Battleship kernel and exact instance (Battleship.lean, namespace `MTI.Battleship`)

The paper's running example. Definitions (lines 42–91):

```lean
abbrev Cell (r c : ℕ) := Fin r × Fin c
abbrev Board (r c k : ℕ) := Fin k → Finset (Cell r c)          -- ship i occupies b i
abbrev Outcome (k : ℕ) := Option (Fin k × Bool)                 -- water | hit ship i (sunk?)
def occupied (b : Board r c k) : Finset (Cell r c) := univ.biUnion b
def hitShip (b : Board r c k) (x : Cell r c) : Option (Fin k) :=
  (List.finRange k).find? (fun i => decide (x ∈ b i))
def shot (b : Board r c k) (H : Finset (Cell r c)) (x : Cell r c) : Outcome k :=
  match hitShip b x with
  | none => none
  | some i => some (i, decide (b i ⊆ insert x H))
noncomputable def hitGain (b : Θ → Board r c k) (θ : Θ) (a : Cell r c) : ℝ :=
  if a ∈ occupied (b θ) then 1 else 0
```

Worlds range over any finite type `Θ` with boards `b : Θ → Board r c k`, so every prior over boards is covered;
questions are arbitrary `q : Θ → Bool`; channels are `detCh` (Budget.lean). An adaptive schedule is
`e : (t : ℕ) → (Fin t → Obs k) → Θ → Obs k` with `Obs k = Outcome k ⊕ Bool` and a fixed type schedule
`isShot : ℕ → Bool`.

| paper | Lean | line |
|---|---|---|
| |Outcome k| = 2k+1 (= 9 for four ships) | `card_outcome` | 67 |
| a shot is water iff the tile is unoccupied | `shot_eq_none_iff` | 81 |
| question: Λ ≤ 2 | `question_revelation_le_two` | 110 |
| question: Λ = 2 if both answers occur (the converse, Λ = 1 otherwise, is on paper) | `question_revelation_eq_two` | 115 |
| one question at most doubles success (any goal, any policy) | `question_one_bit` | 127 |
| shot: Λ ≤ 2k+1 | `shot_revelation_le` | 135 |
| one shot: next-shot hit rate ≤ (2k+1)·s₀ | `shot_hit_bound` | 144 |
| first shot cannot sink a ship with ≥ 2 tiles | `first_shot_not_sunk` | 154 |
| first shot: Λ ≤ k+1 | `first_shot_revelation_le` | 169 |
| schedule: Λ ≤ ∏ (2k+1 or 2) | `schedule_revelation_le` | 212 |
| Battleship ceiling: success ≤ ∏ (2k+1 or 2) · s₀ | `battleship_ceiling` | 249 |
| ∏ = (2k+1)^#shots · 2^#questions | `prod_roundBound` | 262 |
| counting form | `battleship_ceiling_pow` | 271 |
| strip 1×5, one ship of length 2, uniform: s₀ = 1/2 | `strip_blind` | 320 |
| s_full = 1 | `strip_full` | 327 |
| question "covers tile 2?": Λ = 2, s* = 1 = Λ·s₀ | `strip_question` | 337 |
| every channel with Λ ≤ L: s* ≤ L/2 and s* ≤ 1 | `strip_value_le` | 354 |
| every first shot x: Λ = 2, blind value of "second shot (another tile) hits" = 1/2, s* = 1/2 at the centre, 3/4 elsewhere | `strip_shot` | 373 |

All are instances of `experience_theorem`, `revelation_le_card`, `revelation_det`, `chain_rule_rounds`,
`budget_value_le` and `bayesValue_le_revelation_mul`. The strip values are computed by `decide` on the finite outcome
table (`shot_strip`, `mem_occupied_strip`) and `norm_num` on the resulting rationals (no `native_decide`).

## `#print axioms` output (lake env lean Axioms.lean)

```
'MTI.experience_theorem' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_le_card' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.one_le_revelation' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.experience_theorem_card' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.control_le_revelation_log' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.tightness' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.chain_rule_bound' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.chain_rule' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.chain_rule_rounds' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_rounds_le_card_pow' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.control_converse' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.control_converse_avg' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.mixture_dominance' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.mixture_regret' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.mixture_regret_bits' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.learning_converse' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.learning_converse_log' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.experience_theorem_det' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.success_le_bayesValue' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.bayesValue_attained' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.blindValue_le_bayesValue' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.bayesValue_le_revelation_mul' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.success_le_bayesValue_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.ml_attains' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_le_card_worlds' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_le_support' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_le_supportCard' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_det' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.nml_sum' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.nml_regret' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.shtarkov_lower' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_coinMix' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_coinMix_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_indep_coin' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.randomized_experience_theorem' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.input_output' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.certificate' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.DTree.revelation_tree_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.DTree.revelation_tree_le_paths' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.DTree.revelation_tree_le_pow' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.DTree.tree_experience_theorem' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.DTree.sequential_experience_theorem' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.hist_kernel' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_hist' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.solvedWithin_iff' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.guessing_ceiling_image' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.guessing_ceiling' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.guessing_ceiling_two' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.consistent_attains' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_garble_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.bayes_recommendation' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.recValue_le_bayesValue' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.bayesValue_le_full' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.budget_value_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_mix_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.budget_mix' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_leak' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.ident_value' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.det_channel_menu' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.subset_gap' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.control_le_revelation_log'' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.certificate_pre' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.chain_rule_rounds'' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.consistent_attains_solved' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.input_output_sharp' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.card_outcome' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.shot_eq_none_iff' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.question_revelation_le_two' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.question_revelation_eq_two' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.question_one_bit' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.shot_revelation_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.shot_hit_bound' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.first_shot_not_sunk' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.first_shot_revelation_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.schedule_revelation_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.battleship_ceiling' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.prod_roundBound' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.battleship_ceiling_pow' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.strip_blind' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.strip_full' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.strip_question' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.strip_value_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Battleship.strip_shot' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.colMax_tensor' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_tensor' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.R_tensor' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.R_garble_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_id_bool' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.success_le_blind_mul_revelation_garble' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_garble_le_sub' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.kAction_bound' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_sub_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.kAction_card' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.kAction_attained' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_two_rows' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_isGreatest' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.prior_uniform_attains' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.revelation_bec' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.mutualInfo_bec' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.bec_shannon_lt_R' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.noiseless_shannon_eq_R' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.MStrat.sim_dist' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.MStrat.sim_cost' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.MStrat.sim_WF' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.prodW_update' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.sum_resample' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.lagrangian_converse' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.converse_convexity' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.erasure_converse' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.erasure_repeat_cost' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.erasure_repeat_dist' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.erasure_repeat_tight' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.noiseless_cell_lagrangian' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.expected_budget_counterexample' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.price_split' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.zero_price_iff' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.grv_garbling_strict' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.qary_grv_garbling_strict' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.qaryEntropy_max' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.bsc_risk_step' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.bsc_risk_chord' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.bsc_weight_bound' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.bsc_potential' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Coding.bsc_chord_lower_bound' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Compute.det_experience' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Compute.lsum_succ' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Compute.LdimLe.mono' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Compute.LdimLe.succ' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Compute.card_image_run_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Compute.sim_priced_control' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Compute.needle_ldim' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Compute.needle_control' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Compute.chain_value_later' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Compute.chain_value_earlier' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Compute.chain_bayes_later' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Compute.control_decomposition' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Interp.interp_identity' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Interp.sqv_le_bv' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Interp.sav_le_bv' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Interp.sav_consistent' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Interp.sav_eq_success' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Interp.goal_bound' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Interp.val_le_mul' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Interp.hilbert_bound' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Interp.interp_bound_avg' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Interp.agent_gain_avg' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Interp.hilbert_tight' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Interp.wrong_prior_ratio' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Interp.regret_bregman' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Interp.val_le_sup' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.five_term_identity' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.blindValue_meta' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.knowledge_theorem' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.knowledge_theorem_joint' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.meta_val' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.knowledge_conversion' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.knowledge_conversion_hilbert' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.knowledge_single_run_tail' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.bv_null' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.zero_budget_reduction' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.wrong_prior_bound' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.val_Jx' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.val_qx' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.bv_Jx' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.split_not_identified' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.negative_decision_loss' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.val_eq_zero_of_mass' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.rb_unbiased' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.rb_second_moment' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.hybrid_telescope' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.step_split' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.pipeline_price_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Decomp.gamma_unique' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Circuit.equiv_iff' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Circuit.equiv_iff_denote' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Circuit.evalAll_getD' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Circuit.output_eq_denote' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Circuit.length_allAssign' depends on axioms: [propext, Quot.sound]
'MTI.Circuit.truthTable_length' depends on axioms: [propext, Classical.choice]
'MTI.Circuit.truthTable_eq_denote' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Circuit.rowInp_eq_toInp' depends on axioms: [propext, Classical.choice]
```

## Deviations from the paper's informal statements

1. **Weaker hypotheses (stronger theorems)** — T1 does not need Σπ = 1, Σ_o P θ o = 1, or S ≤ 1. T5 (multiplicative) needs π ≥ 0 but not π > 0. `success_le_bayesValue` needs no sign conditions on π, S, P.
2. **T4** — `control_converse_avg` divides by |G|; for G = ∅ it reads 0 ≤ 0 only because Lean defines x/0 = 0. This is NOT a strengthening; the paper assumes M ≥ 1.
3. **T3 n-round** — general per-round bounds `B t`, product form, with `[Nonempty O]`; without it the product form is false (O = ∅, B 0 = 1, B 1 = −1: hB vacuous at t = 1, Λ = 0 > −1). Trees also assume `[Nonempty O]` (needed for `sup'`).
4. **Logs** — natural log for T1/T5b log corollaries; T5 also in bits. Positivity hypotheses because `Real.log 0 = 0`. Attainable control, Shtarkov and input–output are stated multiplicatively.
5. **T5b** needs M ≥ 1; `shtarkov_lower` needs a nonempty alphabet.
6. **Battleship ceiling** — deterministic strategies defined on all histories; the type of each round (shot or question) is a fixed schedule `isShot`, the tile or question may depend on the history; randomized agents are averages and an adaptive order of types follows from the tree chain rule (paper). Boards are arbitrary families of tile sets (validity is never used); the ship hit is the first in label order.
7. **Certificate lemma** — only the deterministic inequality; the confidence statement (Clopper–Pearson under i.i.d. sampling) is informal.

No statement of the paper was found to be false as written.

## Additions (certificates, sharper corollaries)

### `Additions.lean`

| paper | Lean | line |
|---|---|---|
| T1 log form under `0 < s` only (s₀ > 0 derived) | `control_le_revelation_log'` | Additions.lean:27 |
| Certificate, outside input first: `B·Bm·s₀ < s` and `∀ o', Λ(P(·|·,o')) ≤ Bm` ⇒ `B < Λ(P')` | `certificate_pre` | Additions.lean:50 |
| n-round chain rule with `0 ≤ B t` (no `[Nonempty O]`) | `chain_rule_rounds'` | Additions.lean:73 |
| Consistent agents, padded game end to end: #solved = #histories | `consistent_attains_solved` | Additions.lean:95 |
| Input–output, per-goal form `Σ_{g∈G} ≤ Λ(P)·Σ_{g∈G} max_a W̄(g|a)` | `input_output_sharp` | Additions.lean:118 |

`certificate_pre`, `chain_rule_rounds'` and `consistent_attains_solved` adapt the probe code suggested during review.

### `Budget.lean` — the value of r worst-case bits

| paper | Lean | line |
|---|---|---|
| Λ(K∘P) ≤ Λ(P) for stochastic post-processing K | `revelation_garble_le` | Budget.lean:37 |
| Revelation principle: recommendation channel with same Bayes value, Λ no larger | `bayes_recommendation` | Budget.lean:53 |
| Recommendation channel value ≤ its Bayes value | `recValue_le_bayesValue` | Budget.lean:72 |
| s* ≤ s_full | `bayesValue_le_full` | Budget.lean:84 |
| Λ(P) ≤ L ⇒ s* ≤ L·s₀ and s* ≤ s_full | `budget_value_le` | Budget.lean:99 |
| Λ of a mixture ≤ mixture of Λ | `revelation_mix_le` | Budget.lean:108 |
| Mixing recommendation channels mixes budgets and values (concavity step) | `budget_mix` | Budget.lean:119 |
| Λ(leakChannel θ₀ c) = 1 + (|Θ|−1)c | `revelation_leak` | Budget.lean:180 |
| Identification, uniform prior: V(L) = L/|Θ| for real 1 ≤ L ≤ |Θ| (both halves) | `ident_value` | Budget.lean:192 |
| Deterministic channel with k outputs = decision rule with ≤ k values (menu) | `det_channel_menu` | Budget.lean:244 |
| K₄ instance: noisy probe Λ = 2, s* = 1 = Λ·s₀; deterministic ≤ 2 outputs ⇒ s* ≤ 5/6 | `subset_gap` | Budget.lean:285 |

The supremum V(L) is not defined in Lean; its concavity is assembled on paper from `bayes_recommendation`,
`recValue_le_bayesValue` and `budget_mix`.

### Further deviation

- **Sequential theorem.** `sequential_experience_theorem` is literally T1 with action set `Fin n → A` and channel
  `pathProb T`; `act` may depend on the whole leaf, so non-anticipation is not enforced (a harmless
  generalization). Its content is the reduction; the modelling step that ties each node's experiment to the
  action chosen there is on paper.

### `Alpha.lean` — the α-family (why revealable information)

| paper | Lean | line |
|---|---|---|
| Λ of a product channel: column maxima multiply (helper) | `colMax_tensor` | Alpha.lean:51 |
| Λ(P⊗P′) = Λ(P)·Λ(P′) (A1 for R; Thm "two levels"(a)) | `revelation_tensor` | Alpha.lean:63 |
| R(P⊗P′) = R(P) + R(P′) (bits, Λ > 0) | `R_tensor` | Alpha.lean:72 |
| R(PK) ≤ R(P) for stochastic K (A2 for R) | `R_garble_le` | Alpha.lean:87 |
| Λ(Id₂) = 2 (A3 for R) | `revelation_id_bool` | Alpha.lean:98 |
| s ≤ s₀·Λ(PQ), world-to-action channel | `success_le_blind_mul_revelation_garble` | Alpha.lean:114 |
| Λ(PQ) ≤ Λ of the rows f(A) for some f : A → Θ | `revelation_garble_le_sub` | Alpha.lean:147 |
| k-action bound: s ≤ s₀·Λ(P restricted to f(A)) | `kAction_bound` | Alpha.lean:165 |
| Λ of a row selection ≤ Λ(P) | `revelation_sub_le` | Alpha.lean:174 |
| s ≤ \|A\|·s₀ | `kAction_card` | Alpha.lean:179 |
| identification on injective f(A), uniform prior on it, attains Λ(P∘f)·s₀ | `kAction_attained` | Alpha.lean:191 |
| Λ of two rows = 1 + TV | `revelation_two_rows` | Alpha.lean:238 |
| Λ = greatest s/s₀ over (π, S, Q) | `revelation_isGreatest` | Alpha.lean:265 |
| every full-support prior: weighted identification attains Λ·π_min | `prior_uniform_attains` | Alpha.lean:285 |
| fogged shot: Λ(BEC_β) = 1 + β | `revelation_bec` | Alpha.lean:347 |
| I(π; BEC_β) = β·h(π) (nats) | `mutualInfo_bec` | Alpha.lean:359 |
| I(π; BEC_β) ≤ β bits < log₂(1+β) = R, every prior | `bec_shannon_lt_R` | Alpha.lean:377 |
| noiseless question: I = R = 1 bit | `noiseless_shannon_eq_R` | Alpha.lean:396 |

Definitions: `tensorChan` (product channel), `idBool` (noiseless yes/no question), `mutualInfo` (Shannon mutual
information in nats, with Lean's log 0 = 0 and x/0 = 0 conventions), `bec` (binary erasure channel on
`Bool → Option Bool`). Deviations: `revelation_isGreatest` uses action set Θ and allows gains S ≥ 0 without
S ≤ 1 (identification satisfies both); `R_tensor`, `R_garble_le` carry the positivity hypotheses needed for
`Real.logb`; mutual information is in nats and converted to bits by dividing by `Real.log 2`.

### `Coding.lean` — rates in an uncooperative world (namespace `MTI.Coding`)

| paper | Lean | line |
|---|---|---|
| Thm "coding" (a): private simulation reproduces component j's distortion and real-experiment count | `MStrat.sim_dist`, `MStrat.sim_cost`, `MStrat.sim_WF` | Coding.lean:149, 163, 137 |
| product-prior resampling Σ_θ w(θ) Σ_t π(t) F(θ[j↦t]) = Σ_θ w(θ) F(θ) | `prodW_update`, `sum_resample` | Coding.lean:187, 199 |
| Thm "coding" (a), every-n converse, Lagrangian form | `lagrangian_converse` | Coding.lean:239 |
| Thm "coding" (a), convexity step | `converse_convexity` | Coding.lean:275 |
| Thm "coding" (d): E N = n/2, P(all correct) ≥ ½, every mixture with E N ≤ n/2 has E Σ d ≥ n/4 | `expected_budget_counterexample`, `noiseless_cell_lagrangian` | Coding.lean:494, 440 |
| Thm "anatomy": kC − R = drift + garble + mismatch; zero iff all vanish (algebra) | `price_split`, `zero_price_iff` | Coding.lean:564, 567 |
| Prop "matched points are isolated": strict chord inequality, binary and M-ary | `grv_garbling_strict`, `qary_grv_garbling_strict`, `qaryEntropy_max` | Coding.lean:576, 590, 600 |
| Prop "erasures": converse line and tightness of repeat-until-revealed | `erasure_converse`, `erasure_repeat_cost`, `erasure_repeat_dist`, `erasure_repeat_tight` | Coding.lean:338, 399, 408, 419 |
| Prop "adaptivity" (i): E d + (½−p) E N ≥ ½ for BSC(p) | `bsc_risk_step`, `bsc_risk_chord`, `bsc_weight_bound`, `bsc_potential`, `bsc_chord_lower_bound` | Coding.lean:632, 650, 659, 705, 761 |

Definitions: `Strat` (single-component trees: `stop` / `probe` / `mix`, the last a private coin), `Strat.cost`,
`Strat.dist`, `Strat.WF`; `MStrat` (n-component local trees, no coin nodes: randomized strategies are mixtures and all
statements are linear), `MStrat.mval`, `MStrat.mcount`, `MStrat.sim`; `prodW`, `lagr`, `eras`, `ham`, `rep`, `shootAll`,
`fill`, `bsc`, `wt`, `Fab`. Deviations: strategies have finite horizon; `lagrangian_converse` takes as hypothesis a lower
bound W on every single-component Lagrangian value (the identification W = inf, and D*(k) = sup_λ(W_λ − λk), are on
paper); `converse_convexity` is for an abstract convex antitone D*; mutual information over trees is not defined, so the
anatomy enters only as the identity `price_split`; entropy inequalities are in nats.

### `Compute.lean` — the price of computation (namespace `MTI.Compute`, P4)

| P4 THEORY.md | Lean | line |
|---|---|---|
| Lemma 1.1: T1 for a deterministic experience map into any type, s ≤ \|g(Θ)\|·s₀ | `det_experience` | Compute.lean:44 |
| Pascal step for Σ_{i≤d} C(n,i) | `lsum_succ` | Compute.lean:83 |
| Littlestone dimension (recursive): monotone under subsets and in d | `LdimLe.mono`, `LdimLe.succ` | Compute.lean:139, 146 |
| Thm 1.3 (transcript count) | `card_image_run_le` | Compute.lean:173 |
| Thm 1 (simulator-priced control, deterministic experiments, binary calls) | `sim_priced_control` | Compute.lean:305 |
| Cor. 1.5 (needle / Lipschitz optimisation: Γ ≤ log(k+1)) | `needle_ldim`, `needle_control` | Compute.lean:316, 330 |
| Thm 2 (resource chain rules, two blocks; bounded classes closed under hard-wiring) | `chain_value_later`, `chain_value_earlier`, `chain_bayes_later` | Compute.lean:357, 388, 418 |
| Prop. 3.1(vi) (four-term decomposition; identity) | `control_decomposition` | Compute.lean:435 |

Definitions: `lsum`, `MTree` (`leaf` / `exp` / `sim`), `MTree.nexp`, `MTree.nsim`, `MTree.run`, `LdimLe`, `seq2`.
Deviations: simulator calls are binary (two δ-levels); experiments are deterministic in the interleaved theorem; the
chain rules take as hypothesis a bound on every hard-wired single-block policy (this is how "closed under hard-wiring"
enters), and are stated for a two-block strategy rather than for arbitrary interleavings.

### `Interp.lean` — interpretation vs decision (namespace `MTI.Interp`, `theory/interpretation.md`)

| interpretation.md | Lean | line |
|---|---|---|
| Thm 1 (telescoping identity Γ = Γ*_K − L_acq − L_int − L_dec; L_acq, L_int ≥ 0, L_int + L_dec ≥ 0) | `interp_identity` | Interp.lean:94 |
| s_q ≤ s* (interpretation loss ≥ 0) | `sqv_le_bv` | Interp.lean:59 |
| s ≤ s* for randomised policies (conversion loss ≥ 0) | `sav_le_bv` | Interp.lean:64 |
| belief-consistent agent: s = s_q (zero decision loss) | `sav_consistent` | Interp.lean:73 |
| joint-weight form equals P1 success s(P,Q) | `sav_eq_success` | Interp.lean:80 |
| Thm 4 (goal-dependent bound via action-value ratios) | `goal_bound` | Interp.lean:115 |
| pointwise ratio bound ⇒ value ratio bound | `val_le_mul` | Interp.lean:125 |
| Thm 2 (Hilbert / two-sided D_∞ bound, every goal, every action) | `hilbert_bound` | Interp.lean:138 |
| Thm 2, history-averaged: s* ≤ C s_q | `interp_bound_avg` | Interp.lean:147 |
| Thm 2, decision gain: s ≤ C s_q | `agent_gain_avg` | Interp.lean:163 |
| Thm 3 (tightness: two-action goal attains d_H) | `hilbert_tight` | Interp.lean:184 |
| Cor. (wrong prior, right likelihood: ratio bounds preserved) | `wrong_prior_ratio` | Interp.lean:207 |
| Prop. 6 (additive regret = Bregman divergence of the Bayes value `bayesG`, subgradient `S(·,a_q)`, regret ≥ 0) | `regret_bregman` | Interp.lean:224 |

Definitions: `val`, `bv` (Bayes value Σ_h max_a), `sqv` (value of belief-optimal actions), `sav` (agent value), all over
joint weights `J h θ = π θ P(h|θ)`. Deviations: logs are natural (bits differ by a constant factor); the D_∞ bound is
stated multiplicatively with constants c₁ ≥ p/q, c₂ ≥ q/p (so log(c₁c₂) ≥ d_H); gains are only required nonnegative;
the tight goal has gains scaled by q (dividing by max(q θ₁, q θ₂) puts them in [0,1]); the KL/TV, α-Hölder and
log-score results of interpretation.md are paper proofs only (checked numerically in theory/interp/random_checks.py).

### `Decomp.lean` — V3 decomposition, knowledge, knowledge conversion, measurement (namespace `MTI.Decomp`)

| V3 result | Lean | line |
|---|---|---|
| five-term identity log(s/s_∅) = κ* + Γ*_K − L_acq − L_int − L_dec (log algebra; orderings are hypotheses, discharged by `sqv_le_bv`, `sav_le_bv`, `le_blindValue`, `blindValue_le_bayesValue`) | `five_term_identity` | Decomp.lean:48 |
| s₀ of the meta-world = s₀(π_μ) | `blindValue_meta` | Decomp.lean:73 |
| knowledge theorem E s_ρ ≤ Λ(P_Z) s₀(π_μ) (instance of T1) | `knowledge_theorem` | Decomp.lean:87 |
| contamination form (data depend on (φ,θ)) | `knowledge_theorem_joint` | Decomp.lean:99 |
| meta-level values are values of the predictive joint weights W(z,θ) | `meta_val` | Decomp.lean:123 |
| **knowledge conversion**: κ̄ = κ*_μ + K*_Z − L^Z_int − L^Z_dec with 0 ≤ K*_Z ≤ R(P_Z), L^Z_int ≥ 0, L^Z_int + L^Z_dec ≥ 0 (inequalities proved, not assumed) | `knowledge_conversion` | Decomp.lean:144 |
| knowledge conversion, Hilbert bound: s*_Z ≤ C s_{q,Z}, E s_ρ ≤ C s_{q,Z} | `knowledge_conversion_hilbert` | Decomp.lean:198 |
| knowledge conversion for one trained agent: training sets with K*(z) ≥ R(P_Z) + log c have probability ≤ 1/c (the ceiling holds only on average over training runs) | `knowledge_single_run_tail` | Decomp.lean:227 |
| Bayes value at budget 0 = blind value | `bv_null` | Decomp.lean:281 |
| zero-budget reduction κ = κ* − L_int⁰ − L_dec⁰ (the K = 0 policy Q : A → ℝ is θ-independent; `aq` is any action, ρ-optimality is not encoded) | `zero_budget_reduction` | Decomp.lean:289 |
| wrong prior, right likelihood: s*_τ ≤ c₁c₂ s_q for every goal and channel | `wrong_prior_bound` | Decomp.lean:325 |
| instance: split (L_int, L_dec) not identified | `split_not_identified` | Decomp.lean:366 |
| instance: negative decision loss | `negative_decision_loss` | Decomp.lean:380 |
| Rao–Blackwell unbiasedness | `rb_unbiased` | Decomp.lean:411 |
| Rao–Blackwell second-moment bound (Cauchy–Schwarz) | `rb_second_moment` | Decomp.lean:424 |
| hybrid telescoping (abstract: any positive nonincreasing sequence; the content x_t = E V*(h_t) is on paper) | `hybrid_telescope` | Decomp.lean:452 |
| per-step split (three-real log algebra) | `step_split` | Decomp.lean:463 |
| chained prices of computation and decision-stage correction (log algebra; orderings are hypotheses) | `pipeline_price_le` | Decomp.lean:482 |
| **uniqueness of Γ** under (A1)–(A4) on (0,1]² | `gamma_unique` | Decomp.lean:515 |

Substantive: `gamma_unique`, `knowledge_theorem(_joint)`, `knowledge_conversion(_hilbert)`, `wrong_prior_bound`, `rb_*`.
Log algebra with the content in hypotheses: `five_term_identity`, `zero_budget_reduction`, `hybrid_telescope`, `step_split`,
`pipeline_price_le` (and `Coding.price_split`). Instances: `split_not_identified`, `negative_decision_loss`
(with helpers `val_Jx`, `val_qx`, `bv_Jx`, `val_eq_zero_of_mass`).

## Repository

Public repository: https://github.com/SteliosKyriacou/A_Mathematical_Theory_of_Intelligence (the final commit
hash of the submitted version is recorded in the paper's reproducibility statement and in the camera-ready version).
The file formerly named `Round2.lean` is now `Additions.lean`.
