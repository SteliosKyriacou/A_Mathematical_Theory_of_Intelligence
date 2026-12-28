# Lean formalisation report — A Mathematical Theory of Intelligence

**Status: all theorems T1, T1b, T2, T3 (two-stage + n-round), T4, T5 (+ log forms), T5b and the Wordle kernel properties (a)–(e) are machine-checked. No `sorry`, no `admit`, no new `axiom`, no `native_decide`. Every listed theorem depends only on `propext`, `Classical.choice`, `Quot.sound`.**

## Build / check

```bash
export PATH=$HOME/.local/mamba/root/envs/git/bin:$HOME/.elan/bin:$PATH
cd /home/stelios/repos/mti/lean/MTI
lake build                      # library MTI (Theory.lean, Wordle.lean) — succeeds
lake build wordle_fb            # executable
lake env lean Axioms.lean       # #print axioms for every main theorem
../check_vectors.sh             # differential test vs exp/data/fb_vectors.txt
grep -rnwE 'sorry|admit|axiom|native_decide' MTI/*.lean WordleMain.lean   # no output
```

Toolchain: Lean `v4.38.0-rc2`, Mathlib `v4.38.0-rc2` (lake cache). Files: `lean/MTI/MTI/Theory.lean`, `lean/MTI/MTI/Wordle.lean`, `lean/MTI/WordleMain.lean` (exe), `lean/MTI/Axioms.lean`, `lean/check_vectors.sh`.

## Definitions (Theory.lean)

Kernels are plain real functions with explicit hypotheses (no `PMF`).

```lean
def success (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) (Q : O → A → ℝ) : ℝ :=
  ∑ θ, π θ * ∑ o, P θ o * ∑ a, Q o a * S θ a              -- line 21
def blindValue [Nonempty A] (π : Θ → ℝ) (S : Θ → A → ℝ) : ℝ :=
  univ.sup' univ_nonempty (fun a => ∑ θ, π θ * S θ a)     -- s₀, line 25
def colMax [Nonempty Θ] (P : Θ → O → ℝ) (o : O) : ℝ := univ.sup' univ_nonempty (fun θ => P θ o)
def leakage [Nonempty Θ] (P : Θ → O → ℝ) : ℝ := ∑ o, colMax P o     -- Λ, line 33
```

Section variables: `{Θ A O : Type*} [Fintype Θ] [Fintype A] [Fintype O] [Nonempty Θ] [Nonempty A]` (nonemptiness is needed for the max).

## Theorems

### T1 — Experience theorem: s ≤ Λ(P)·s₀

Status: PROVED (hypotheses weakened: only π≥0, S≥0, P≥0, Q≥0, Σ_a Q o a = 1 are assumed; Σπ=1, Σ_o P=1 and S≤1 are not needed). Log corollary Γ ≤ L given in natural log (`control_le_leakage_log`, requires s>0, s₀>0).

`MTI.experience_theorem` — `lean/MTI/MTI/Theory.lean:67`

```lean
theorem experience_theorem (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) (Q : O → A → ℝ)
    (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    success π S P Q ≤ leakage P * blindValue π S
```

`MTI.control_le_leakage_log` — `lean/MTI/MTI/Theory.lean:119`

```lean
theorem control_le_leakage_log (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ)
    (Q : O → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1)
    (hs : 0 < success π S P Q) (hs₀ : 0 < blindValue π S) :
    Real.log (success π S P Q) - Real.log (blindValue π S) ≤ Real.log (leakage P)
```

### T1b — Cardinality form: s ≤ |O|·s₀ (and 1 ≤ Λ ≤ |O|)

Status: PROVED. Here P is assumed stochastic (needed for P θ o ≤ 1).

`MTI.leakage_le_card` — `lean/MTI/MTI/Theory.lean:98`

```lean
theorem leakage_le_card (P : Θ → O → ℝ) (hP : ∀ θ o, 0 ≤ P θ o)
    (hP1 : ∀ θ, ∑ o, P θ o = 1) : leakage P ≤ Fintype.card O
```

`MTI.one_le_leakage` — `lean/MTI/MTI/Theory.lean:106`

```lean
theorem one_le_leakage (P : Θ → O → ℝ) (hP1 : ∀ θ, ∑ o, P θ o = 1) : 1 ≤ leakage P
```

`MTI.experience_theorem_card` — `lean/MTI/MTI/Theory.lean:111`

```lean
theorem experience_theorem_card (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ)
    (Q : O → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hP1 : ∀ θ, ∑ o, P θ o = 1) (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    success π S P Q ≤ Fintype.card O * blindValue π S
```

### T2 — Tightness

Status: PROVED for every k. Instance: `tPrior k θ = 1/2^k`, `tGain k θ a = [a=θ]`, `tChan k θ o = [o=θ]`, `tPol k o a = [a=o]` on `Fin (2^k)` (Theory.lean:142-145). Gives s = 1, s₀ = 1/2^k, Λ = 2^k and s = Λ·s₀.

`MTI.tightness` — `lean/MTI/MTI/Theory.lean:174`

```lean
theorem tightness :
    success (tPrior k) (tGain k) (tChan k) (tPol k) = 1 ∧
    blindValue (tPrior k) (tGain k) = 1 / (2 : ℝ) ^ k ∧
    leakage (tChan k) = (2 : ℝ) ^ k ∧
    success (tPrior k) (tGain k) (tChan k) (tPol k) =
      leakage (tChan k) * blindValue (tPrior k) (tGain k)
```

### T3 — Adaptive chain rule

Status: PROVED. Two-stage kernel `adaptive2 P₁ P₂ θ (o₁,o₂) = P₁ θ o₁ * P₂ θ o₁ o₂`. n-round form: `adaptiveKernel step n θ h` is defined recursively (round t channel `step t θ h` depends on the history `h : Fin t → O`); proved Λ ≤ ∏_{t<n} B_t for any per-round bounds B_t on the conditional leakages, hence Λ ≤ |O|^n for stochastic rounds. Extra hypothesis `[Nonempty O]` in the n-round versions: without it the product form is false (O = ∅, B 0 = 1, B 1 = −1: hB is vacuous at t=1 since there are no histories, Λ(K₂)=0 > −1). The |O|^n corollary would also hold for O = ∅, but it is stated with `[Nonempty O]` too (harmless: a round with no possible observation is meaningless). Wordle corollary (243^t/2315) is not separately formalised; it is T1 + `leakage_rounds_le_card_pow` with |O| = 243.

`MTI.chain_rule_bound` — `lean/MTI/MTI/Theory.lean:198`

```lean
theorem chain_rule_bound (P₁ : Θ → O₁ → ℝ) (P₂ : Θ → O₁ → O₂ → ℝ)
    (h₁ : ∀ θ o₁, 0 ≤ P₁ θ o₁) (h₂ : ∀ θ o₁ o₂, 0 ≤ P₂ θ o₁ o₂) (B : ℝ)
    (hB : ∀ o₁, leakage (fun θ o₂ => P₂ θ o₁ o₂) ≤ B) :
    leakage (adaptive2 P₁ P₂) ≤ leakage P₁ * B
```

`MTI.chain_rule` — `lean/MTI/MTI/Theory.lean:214`

```lean
theorem chain_rule [Nonempty O₁] (P₁ : Θ → O₁ → ℝ) (P₂ : Θ → O₁ → O₂ → ℝ)
    (h₁ : ∀ θ o₁, 0 ≤ P₁ θ o₁) (h₂ : ∀ θ o₁ o₂, 0 ≤ P₂ θ o₁ o₂) :
    leakage (adaptive2 P₁ P₂) ≤
      leakage P₁ * univ.sup' univ_nonempty (fun o₁ => leakage (fun θ o₂ => P₂ θ o₁ o₂))
```

`MTI.chain_rule_rounds` — `lean/MTI/MTI/Theory.lean:245`

```lean
theorem chain_rule_rounds [Nonempty O] (step : (t : ℕ) → Θ → (Fin t → O) → O → ℝ)
    (hs : ∀ t θ h o, 0 ≤ step t θ h o) (B : ℕ → ℝ)
    (hB : ∀ t (h : Fin t → O), leakage (fun θ o => step t θ h o) ≤ B t) :
    ∀ n, leakage (adaptiveKernel step n) ≤ ∏ t ∈ range n, B t
```

`MTI.leakage_rounds_le_card_pow` — `lean/MTI/MTI/Theory.lean:262`

```lean
theorem leakage_rounds_le_card_pow [Nonempty O] (step : (t : ℕ) → Θ → (Fin t → O) → O → ℝ)
    (hs : ∀ t θ h o, 0 ≤ step t θ h o) (hs1 : ∀ t θ h, ∑ o, step t θ h o = 1) (n : ℕ) :
    leakage (adaptiveKernel step n) ≤ (Fintype.card O : ℝ) ^ n
```

### T4 — Control converse

Status: PROVED. `rowMax W y = max_a W a y` (Theory.lean:278). Normalised version uses 1/|G|; for G = ∅ both sides are 0 (Lean division by 0), so no M ≥ 1 hypothesis is needed.

`MTI.control_converse` — `lean/MTI/MTI/Theory.lean:282`

```lean
theorem control_converse (W : A → Y → ℝ) (Q : Y → A → ℝ) (G : Finset Y)
    (hW : ∀ a y, 0 ≤ W a y) (hQ : ∀ y a, 0 ≤ Q y a) (hQ1 : ∀ y, ∑ a, Q y a = 1) :
    ∑ g ∈ G, ∑ a, Q g a * W a g ≤ ∑ y, rowMax W y
```

`MTI.control_converse_avg` — `lean/MTI/MTI/Theory.lean:298`

```lean
theorem control_converse_avg (W : A → Y → ℝ) (Q : Y → A → ℝ) (G : Finset Y)
    (hW : ∀ a y, 0 ≤ W a y) (hQ : ∀ y a, 0 ≤ Q y a) (hQ1 : ∀ y, ∑ a, Q y a = 1) :
    (1 / (G.card : ℝ)) * ∑ g ∈ G, ∑ a, Q g a * W a g ≤ (∑ y, rowMax W y) / G.card
```

### T5 — Bayes mixture dominance

Status: PROVED. `mixture π P x = Σ_θ π θ * P θ x`. Log forms in natural log and in bits (`Real.logb 2`). Sequences are any type X (no finiteness needed).

`MTI.mixture_dominance` — `lean/MTI/MTI/Theory.lean:316`

```lean
theorem mixture_dominance (π : Θ → ℝ) (P : Θ → X → ℝ) (hπ : ∀ θ, 0 ≤ π θ)
    (hP : ∀ θ x, 0 ≤ P θ x) (θ : Θ) (x : X) : π θ * P θ x ≤ mixture π P x
```

`MTI.mixture_regret` — `lean/MTI/MTI/Theory.lean:321`

```lean
theorem mixture_regret (π : Θ → ℝ) (P : Θ → X → ℝ) (hπ : ∀ θ, 0 ≤ π θ)
    (hP : ∀ θ x, 0 ≤ P θ x) (θ : Θ) (x : X) (hπθ : 0 < π θ) (hPθ : 0 < P θ x) :
    -Real.log (mixture π P x) ≤ -Real.log (P θ x) + Real.log (1 / π θ)
```

`MTI.mixture_regret_bits` — `lean/MTI/MTI/Theory.lean:332`

```lean
theorem mixture_regret_bits (π : Θ → ℝ) (P : Θ → X → ℝ) (hπ : ∀ θ, 0 ≤ π θ)
    (hP : ∀ θ x, 0 ≤ P θ x) (θ : Θ) (x : X) (hπθ : 0 < π θ) (hPθ : 0 < P θ x) :
    -Real.logb 2 (mixture π P x) ≤ -Real.logb 2 (P θ x) + Real.logb 2 (1 / π θ)
```

### T5b — Learning converse

Status: PROVED. Requires M ≥ 1 (`0 < M`; for M = 0 the ∃ is false). Regret form additionally assumes q(x i) > 0 for all i (otherwise −log q = 0 under Lean's `Real.log 0 = 0` convention; the regret is +∞ informally).

`MTI.learning_converse` — `lean/MTI/MTI/Theory.lean:343`

```lean
theorem learning_converse [Fintype X] (q : X → ℝ) (hq : ∀ x, 0 ≤ q x) (hq1 : ∑ x, q x ≤ 1)
    {M : ℕ} (hM : 0 < M) (x : Fin M → X) (hx : Function.Injective x) :
    ∃ i, q (x i) ≤ 1 / M
```

`MTI.learning_converse_log` — `lean/MTI/MTI/Theory.lean:361`

```lean
theorem learning_converse_log [Fintype X] (q : X → ℝ) (hq : ∀ x, 0 ≤ q x)
    (hq1 : ∑ x, q x ≤ 1) {M : ℕ} (hM : 0 < M) (x : Fin M → X) (hx : Function.Injective x)
    (hpos : ∀ i, 0 < q (x i)) : ∃ i, Real.log M ≤ -Real.log (q (x i))
```

## Wordle kernel (Wordle.lean)

Words: `abbrev Word (n : ℕ) := Fin n → Char` (Wordle n = 5; all theorems are for general n). Feedback (line 40):

```lean
def rank (g a : Word n) (i : Fin n) : ℕ := #(univ.filter fun j => j < i ∧ g j = g i ∧ g j ≠ a j)
def avail (g a : Word n) (c : Char) : ℕ := #(univ.filter fun j => a j = c ∧ g j ≠ a j)
def feedback (g a : Word n) : Fin n → Color := fun i =>
  if g i = a i then .green
  else if rank g a i < avail g a (g i) then .yellow else .gray
```

This is the closed form of the standard two-pass rule (greens first; non-green guess letters scanned left to right, each yellow consuming one unmatched answer occurrence): after `rank i` earlier same-letter non-green positions, `avail − min(rank, avail)` occurrences remain, which is > 0 iff `rank < avail`. Equivalence to an imperative two-pass implementation is not proved in Lean; it is checked empirically by the differential test below. Properties (a)–(e), proved:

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

### (d) soundness of candidate filtering

`MTI.Wordle.answer_consistent` — `lean/MTI/MTI/Wordle.lean:171`

```lean
theorem answer_consistent (ans : Word n) (guesses : List (Word n)) :
    consistent ans (history ans guesses)
```

`MTI.Wordle.consistent_history_iff` — `lean/MTI/MTI/Wordle.lean:179`

```lean
theorem consistent_history_iff (a b : Word n) (guesses : List (Word n)) :
    consistent b (history a guesses) ↔ ∀ g ∈ guesses, feedback g b = feedback g a
```

### (e) indistinguishability

`MTI.Wordle.indistinguishable` — `lean/MTI/MTI/Wordle.lean:190`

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
'MTI.leakage_le_card' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.one_le_leakage' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.experience_theorem_card' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.control_le_leakage_log' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.tightness' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.chain_rule_bound' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.chain_rule' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.chain_rule_rounds' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.leakage_rounds_le_card_pow' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.control_converse' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.control_converse_avg' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.mixture_dominance' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.mixture_regret' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.mixture_regret_bits' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.learning_converse' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.learning_converse_log' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.feedback_self' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.feedback_green_iff' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.card_rank_lt' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.nongray_count' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.answer_consistent' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.consistent_history_iff' depends on axioms: [propext, Classical.choice, Quot.sound]
'MTI.Wordle.indistinguishable' depends on axioms: [propext, Classical.choice, Quot.sound]
```

## Deviations from THEORY.md

1. **Weaker hypotheses (stronger theorems)** — T1 does not need Σπ = 1, Σ_o P θ o = 1, or S ≤ 1; T4 does not need |G| ≥ 1; T5 does not need Σπ = 1 or π > 0 for the multiplicative form.
2. **T3 n-round** — stated with the general per-round bound `B t` (product form, `∏_{t<n} B t`) and an added `[Nonempty O]`; without `Nonempty O` the product form is false (counterexample above). Log form 'L ≤ Σ_t max L_t' is the log of the proved product form; not stated with logs in Lean.
3. **Logs** — natural log (`Real.log`) for T1/T5b log corollaries; T5 also in bits (`Real.logb 2`). Log statements carry positivity hypotheses (s>0, s₀>0; π θ>0, P θ x>0; q(x i)>0) because Lean's `Real.log 0 = 0`.
4. **T5b** needs M ≥ 1 (stated as `0 < M`); q is over a `Fintype X` of sequences.
5. No statement in THEORY.md was found to be false as written; the Wordle corollary `243^t/2315` is not separately formalised (it follows from T1 + `leakage_rounds_le_card_pow`).
