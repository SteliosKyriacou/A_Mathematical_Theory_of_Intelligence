# Lean formalisation report — A Mathematical Theory of Intelligence

**Status (final submission version): `lake build` succeeds; no `sorry`, `admit`, new `axiom` or `native_decide`.
`Axioms.lean` audits 87 theorems (79 for the paper's results and the Wordle kernel — Theory, Extensions,
Adaptive, Guessing, Wordle, Budget, Additions — and 8 for the circuit checker of the companion benchmark);
every one depends only on `propext`, `Classical.choice`, `Quot.sound` (or a subset).**

Machine-checked paper results (finite sets): T1 (+ deterministic-policy form, log form `control_le_revelation_log'`
under `s > 0` alone), Cor. T1b (multiplicative forms, Λ ≤ |Θ|, Λ = |f(Θ)| for deterministic channels),
Thm "attainable control" (s ≤ s* ≤ Λ s₀, s₀ ≤ s*, Bayes policy attains s*), T2, first sentence of Prop.
"identification attains revealable information" (`ml_attains`), T3 (two-stage, n-round; also
`chain_rule_rounds'` with `0 ≤ B t` instead of `[Nonempty O]`), Thm "variable-length adaptive chain rule"
(decision trees), Lemma "private randomness" (coin-dependent experiments), Lemma "certificate" in both orders
of arrival (`certificate`: outside input after the modelled channel; `certificate_pre`: outside input first),
expectation (non-statistical) form, Thm "sequential experience theorem", Cor. "Wordle ceiling" for deterministic
strategies (243^t/M, **238^t/M** via `no_four_green_one_yellow`/`card_realizable`, and guess-2 n(g)/M, with the
verified kernel), T4, Cor. "input–output" (`input_output_sharp`, per-goal form, and `input_output`), T5, T5b,
the two halves of Thm "Shtarkov identity", Prop. "consistent agents convert perfectly" end to end
(`consistent_attains_solved`), the Wordle kernel properties and the equivalence of the imperative two-pass
algorithm with the closed form (`twoPass_eq_feedback`), and the circuit checker.

**Value of r worst-case bits** (`Budget.lean`, paper Thm "value of r bits" and Prop. "exact
cases and a gap"): data processing for Λ (`revelation_garble_le`); revelation principle (`bayes_recommendation`,
`recValue_le_bayesValue`); upper bound s* ≤ min(L·s₀, s_full) (`budget_value_le`, `bayesValue_le_full`);
the mixing step behind concavity (`revelation_mix_le`, `budget_mix`); identification under the uniform prior,
V(L) = L/|Θ| for every real 1 ≤ L ≤ |Θ| (`ident_value`, attainment by `leakChannel` and upper bound);
deterministic channels are menus (`det_channel_menu`); the K₄ gap instance (`subset_gap`: a stochastic channel
with Λ = 2 attains s* = 1 = Λ·s₀, every deterministic channel with ≤ 2 outputs has s* ≤ 5/6).

NOT machine-checked (same list as the paper, Sec. "Machine-Checked Formalization"): Prop. I ≤ R (known),
Prop. Fano-type I ≥ d(s‖s₀) (known), Prop. measurable Θ / densities; the statistical (confidence) part of the
certificate lemma; the randomized extension of the Wordle corollary and the randomized clause of Prop.
"consistent agents"; all logarithmic forms other than T1's (T1b, T3, certificate, input–output), which follow
from the multiplicative statements; the max-over-goals identity Λ = max s*/s₀ and the Shtarkov minimax identity
(each assembled from two checked halves); the restriction of Λ to the support of π; in the value-of-r-bits
theorem: the LP form, piecewise linearity, monotonicity of V(L)/L, V(1) = s₀, saturation, the corner test,
the extension from deterministic to stochastic channels with ≤ k outputs (convexity of s* in P), the realization
of a menu by a deterministic channel, monotonicity of V, the partition attainment and the case L > M in the
identification proposition, the rounding bound and its tightness, the general m-subset family, the "hedge" example and the complexity
statements; all numerical values (n(trace) = 150, agents' Λ_t, the random-instance checks of
`papers/p1_theory/scripts/value_bits.py`); the cryptographic examples of the pricing-computation section;
the synthetic checks.

Naming: the revelation factor Λ(P) = Σ_o max_θ P(o|θ) is `MTI.revelation` (formerly `leakage`; all
identifiers were renamed, e.g. `control_le_revelation_log`, `revelation_le_card`, `one_le_revelation`,
`revelation_rounds_le_card_pow`).

## Build / check

```bash
export PATH=$HOME/.local/mamba/root/envs/git/bin:$HOME/.elan/bin:$PATH
cd lean/MTI
lake build                      # library MTI: Theory, Extensions, Adaptive, Guessing, Wordle, Budget, Additions, Circuit
lake build wordle_fb circuit_eval   # executables
lake env lean Axioms.lean > ../axioms_output.txt   # #print axioms for 87 theorems
../check_vectors.sh             # differential test vs exp/data/fb_vectors.txt -> vectors=5459241 mismatches=0
grep -rnwE 'sorry|admit|axiom|native_decide' MTI/*.lean *.lean   # no output
```

Toolchain: Lean `v4.38.0-rc2`, Mathlib `v4.38.0-rc2` (lake cache). Files: `MTI/Theory.lean` (T1–T5b),
`MTI/Extensions.lean`, `MTI/Adaptive.lean`, `MTI/Guessing.lean`, `MTI/Wordle.lean`, `MTI/Budget.lean`,
`MTI/Additions.lean`, `MTI/Circuit.lean`,
`WordleMain.lean`, `CircuitMain.lean` (executables), `Axioms.lean`; `lean/check_vectors.sh`.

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

Status: PROVED. Two-stage kernel `adaptive2 P₁ P₂ θ (o₁,o₂) = P₁ θ o₁ * P₂ θ o₁ o₂`. n-round form: `adaptiveKernel step n θ h` is defined recursively (round t channel `step t θ h` depends on the history `h : Fin t → O`); proved Λ ≤ ∏_{t<n} B_t for any per-round bounds B_t on the conditional revelations, hence Λ ≤ |O|^n for stochastic rounds. Extra hypothesis `[Nonempty O]` in the n-round versions: without it the product form is false (O = ∅, B 0 = 1, B 1 = −1: hB is vacuous at t=1 since there are no histories, Λ(K₂)=0 > −1). The |O|^n corollary would also hold for O = ∅, but it is stated with `[Nonempty O]` too (harmless: a round with no possible observation is meaningless). The Wordle corollary is formalised in Guessing.lean (`Wordle.wordle_ceiling`, below). Variable-length strategies: Adaptive.lean.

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

## Guessing games and the Wordle ceiling (Guessing.lean)

Deterministic strategy `guess : (t : ℕ) → (Fin t → Pat) → G`, feedback `fb : G → Θ → Pat`, injective naming
`w : Θ → G` (G arbitrary, e.g. `Word 5 = Fin 5 → Char`). `hist t θ` is defined by well-founded recursion.

| paper | Lean | file:line |
|---|---|---|
| strategy kernel = paper's `adaptiveKernel` is deterministic | `hist_kernel`, `revelation_hist` | Guessing.lean:55, 76 |
| padding convention | `solvedWithin_iff` | Guessing.lean:101 |
| ceiling #histories/|Θ| (T1 + chain rule instantiated) | `guessing_ceiling_image` | Guessing.lean:137 |
| ceiling |Pat|^t/|Θ| | `guessing_ceiling` | Guessing.lean:170 |
| guess-2 ceiling n(g)/|Θ| | `guessing_ceiling_two` | Guessing.lean:182 |
| Prop. consistent agents attain | `consistent_attains` | Guessing.lean:203 |
| Wordle: ≤ 243^t/M | `Wordle.wordle_ceiling` | Guessing.lean:239 |
| Wordle guess 2: ≤ n(g)/M | `Wordle.wordle_ceiling_two` | Guessing.lean:254 |

The proof of `guessing_ceiling_image` applies `experience_theorem_det` with uniform prior, action set
`Option Θ` (the answer named by the padded guess, `none` for non-answers), identification gain and the
deterministic channel `adaptiveKernel (stepK fb guess) t`; s₀ ≤ 1/|Θ| and Λ = #image(hist t) ≤ |Pat|^t.

## Wordle kernel (Wordle.lean)

Words: `abbrev Word (n : ℕ) := Fin n → Char` (Wordle n = 5; all theorems are for general n). Feedback (line 40):

```lean
def rank (g a : Word n) (i : Fin n) : ℕ := #(univ.filter fun j => j < i ∧ g j = g i ∧ g j ≠ a j)
def avail (g a : Word n) (c : Char) : ℕ := #(univ.filter fun j => a j = c ∧ g j ≠ a j)
def feedback (g a : Word n) : Fin n → Color := fun i =>
  if g i = a i then .green
  else if rank g a i < avail g a (g i) then .yellow else .gray
```

This is the closed form of the standard two-pass rule (greens first; non-green guess letters scanned left to right, each yellow consuming one unmatched answer occurrence): after `rank i` earlier same-letter non-green positions, `avail − min(rank, avail)` occurrences remain, which is > 0 iff `rank < avail`. Equivalence to the imperative two-pass implementation is proved in Lean (`twoPass_eq_feedback`, section "two-pass algorithm = closed form" below); the differential test below additionally checks the Python implementations and the compiled executable against the verified function. Properties (a)–(e), proved:

### (a) all-green on self

`MTI.Wordle.feedback_self` — `lean/MTI/MTI/Wordle.lean:50`

```lean
theorem feedback_self (w : Word n) : feedback w w = fun _ => .green
```

### (b) green iff letters agree

`MTI.Wordle.feedback_green_iff` — `lean/MTI/MTI/Wordle.lean:54`

```lean
theorem feedback_green_iff (g a : Word n) (i : Fin n) :
    feedback g a i = .green ↔ g i = a i
```

### combinatorial core (rank lemma)

`MTI.Wordle.card_rank_lt` — `lean/MTI/MTI/Wordle.lean:63`

```lean
theorem card_rank_lt (p : Fin n → Prop) [DecidablePred p] (t : ℕ) :
    #(univ.filter fun i => p i ∧ #(univ.filter fun j => j < i ∧ p j) < t) =
      min #(univ.filter p) t
```

### (c) multiset spec

`MTI.Wordle.nongray_count` — `lean/MTI/MTI/Wordle.lean:117`

```lean
theorem nongray_count (g a : Word n) (c : Char) :
    #(univ.filter fun i => feedback g a i ≠ .gray ∧ g i = c) = min (count g c) (count a c)
```

### two-pass algorithm = closed form

`MTI.Wordle.twoPass_eq_feedback` — `lean/MTI/MTI/Wordle.lean:308`

```lean
theorem twoPass_eq_feedback (g a : Word n) : twoPass g a = feedback g a
```

`twoPass` = fold of `pass2Step` (mutable count map via `Function.update`, colours written left to right)
started from `pass1` (fold counting non-green answer letters). This pins down left-to-right allocation of
duplicate-letter yellows, which (a)–(c) alone do not (a right-to-left variant also satisfies (a)–(c)).
(d) and (e) below are generic facts about candidate filtering that hold for any feedback function.

### (d) soundness of candidate filtering

`MTI.Wordle.answer_consistent` — `lean/MTI/MTI/Wordle.lean:329`

```lean
theorem answer_consistent (ans : Word n) (guesses : List (Word n)) :
    consistent ans (history ans guesses)
```

`MTI.Wordle.consistent_history_iff` — `lean/MTI/MTI/Wordle.lean:337`

```lean
theorem consistent_history_iff (a b : Word n) (guesses : List (Word n)) :
    consistent b (history a guesses) ↔ ∀ g ∈ guesses, feedback g b = feedback g a
```

### (e) indistinguishability

`MTI.Wordle.indistinguishable` — `lean/MTI/MTI/Wordle.lean:348`

```lean
theorem indistinguishable (a b : Word n) (guesses : List (Word n))
    (h : ∀ g ∈ guesses, feedback g a = feedback g b) :
    history a guesses = history b guesses ∧
      ∀ cand, consistent cand (history a guesses) ↔ consistent cand (history b guesses)
```

`consistent cand hist := ∀ p ∈ hist, feedback p.1 cand = p.2`; `history ans guesses := guesses.map fun g => (g, feedback g ans)`; `count w c := #(univ.filter fun i => w i = c)`.

## Executable and differential test

`lean_exe wordle_fb` (root `WordleMain.lean`) reads `guess answer` lines from stdin and prints G/Y/B strings (`ERR` for malformed lines); it calls exactly the verified `feedback`. `#guard` sanity checks in Wordle.lean (speed/abide=BBYBY, eerie/there=YBYBG, llama/hello=YYBBB, crane/crane=GGGGG) run at build time.

Result of `lean/check_vectors.sh` against `exp/data/fb_vectors.txt` (all 2315×2315 answer pairs + 100k random allowed×answer + hand-checked edge cases):

```
vectors=5459241 mismatches=0
```
(~23 s wall.)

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
'MTI.Wordle.wordle_ceiling' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.wordle_ceiling_two' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.feedback_self' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.feedback_green_iff' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.card_rank_lt' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.nongray_count' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.twoPass_eq_feedback' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.answer_consistent' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.consistent_history_iff' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.indistinguishable' depends on axioms: [propext, Classical.choice, Quot.sound]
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
6. **Wordle ceiling** — deterministic strategies defined on all histories; randomized agents are averages (paper). Answers indexed by `Fin M` with injective naming into `Word 5`; n(trace) = 150 is computed in Python.
7. **Certificate lemma** — only the deterministic inequality; the confidence statement (Clopper–Pearson under i.i.d. sampling) is informal.

No statement of the paper was found to be false as written.

## Additions (certificates, Wordle 238 bound, sharper corollaries)

### `Additions.lean`

| paper | Lean | line |
|---|---|---|
| T1 log form under `0 < s` only (s₀ > 0 derived) | `control_le_revelation_log'` | Additions.lean:30 |
| Certificate, outside input first: `B·Bm·s₀ < s` and `∀ o', Λ(P(·|·,o')) ≤ Bm` ⇒ `B < Λ(P')` | `certificate_pre` | Additions.lean:53 |
| n-round chain rule with `0 ≤ B t` (no `[Nonempty O]`) | `chain_rule_rounds'` | Additions.lean:76 |
| Consistent agents, padded game end to end: #solved = #histories | `consistent_attains_solved` | Additions.lean:98 |
| Input–output, per-goal form `Σ_{g∈G} ≤ Λ(P)·Σ_{g∈G} max_a W̄(g|a)` | `input_output_sharp` | Additions.lean:121 |
| Four greens + one yellow never occur (any guess, any length) | `no_four_green_one_yellow` | Additions.lean:139 |
| 238 realizable patterns (`decide`, kernel reduction) | `card_realizable`, `feedback_mem_realizable` | Additions.lean:156, 158 |
| Wordle ceiling 238^t/M | `wordle_ceiling_238` | Additions.lean:165 |

`certificate_pre`, `chain_rule_rounds'`, `consistent_attains_solved` and `no_four_green_one_yellow` adapt the
probe code suggested during review.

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

## Repository

Public repository: https://github.com/SteliosKyriacou/A_Mathematical_Theory_of_Intelligence (the final commit
hash of the submitted version is recorded in the paper's reproducibility statement and in the camera-ready version).
The file formerly named `Round2.lean` is now `Additions.lean` (same theorems, same line numbers).
