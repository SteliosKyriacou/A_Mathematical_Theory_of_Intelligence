import Mathlib

/-!
# Finite core of the uncooperative-world coding theorem (P1, Section "Rates in an Uncooperative World")

World `θ = (θ_1,…,θ_n)`, `θ_j` i.i.d. `π` on a finite `Θ`. A *local* experiment `(j, e)` returns
`y ~ P e θ_j`. There is no encoder. This file formalises the finite (finite-horizon, finite
alphabets) core of P1's rates section (`papers/p1_theory/sec_rates.tex`, proofs in supplement S5,
`papers/p1_theory/app_proofs_rates.tex`). References below use the LaTeX labels of P1
(e.g. `thm:coding`(a) is part (a) of the uncooperative coding theorem).

* `Strat`: single-component strategies (finite trees with probe and private-chance nodes);
  `cost`, `dist`: expected number of experiments and expected distortion in world `θ`.
* `MStrat n`: `n`-component local strategies; `mval`, `mcount`.
* `sim_dist`, `sim_cost`: **private simulation** (P1 `thm:coding`(a)). Component `j` of any
  `n`-component strategy is reproduced exactly by a single-component strategy that simulates the
  other components privately.
* `lagrangian_converse`: **exact-`n` converse, Lagrangian form.** For every `n`, every local
  strategy and every `λ ≥ 0`: `E Σ_j d(θ_j,a_j) + λ E N ≥ n · W` whenever `W` lower-bounds the
  single-component Lagrangian value `E d + λ E N` of every single-component strategy.
  (`D*(k) = sup_λ (W_λ − λk)` by Fenchel duality, proved on paper, turns this into
  `E d_n ≥ D*(k)`.)
* `converse_convexity`: the convexity step `D*(avg k_j) ≤ avg D*(k_j)` (Jensen).
* `erasure_converse`, `erasure_repeat_cost`, `erasure_repeat_dist`, `erasure_repeat_tight`:
  for a uniform `M`-ary component observed through erasures, every strategy satisfies
  `D ≥ (1−1/M)(1 − (1−ε) E N)`, and "repeat until revealed, at most `L` times" meets this line
  with equality for every `L` (so ARQ is optimal, in particular at the lossless point).
* `noiseless_cell_lagrangian`: for a fair bit and a noiseless shot, `E d + ½ E N ≥ ½`.
* `expected_budget_counterexample`: the hard-vs-expected budget dichotomy (P1 `thm:coding`(d)). A
  strategy with `E N = n/2` has `P(d_n = 0) ≥ ½` for every `n`, while every strategy with
  `E N ≤ n/2` has `E d_n ≥ ¼`.
* `price_split`, `zero_price_iff`: the three-term split of the price as an identity (`by ring`) and
  "no price iff all slacks vanish" (an order fact); the mutual-information content of P1
  `thm:anatomy` (identification and nonnegativity of the three terms) is on paper.
* `grv_garbling_strict`, `qary_grv_garbling_strict`: strict garbling off the GRV point (the chord step
  for `k < 1` in P1 `prop:grv`, binary and `M`-ary instances): `R(D_k) < k·C` for `0 < k < 1` (rates in nats, via strict concavity
  of `binEntropy` / `qaryEntropy`); `qaryEntropy_max`: `H_M(1-1/M) = log M`.
* `bsc_risk_step`, `bsc_risk_chord`, `bsc_weight_bound`, `bsc_potential`, `bsc_chord_lower_bound`:
  for a uniform bit seen through BSC(`p`), every adaptive strategy has
  `E d + (½−p) E N ≥ ½` (potential `½ − (½−p)|#0 − #1|` on the count lattice), so
  `D*(k) = ½ − (½−p)k` on `[0,1]`: adaptivity cannot beat the non-adaptive chord below one look
  (the lower bound in P1 `prop:adaptivity`(i); achievability by mixing is on paper), and `D*(1) = p` without using Shannon's converse.
-/

open Finset

set_option linter.unusedSectionVars false

namespace MTI.Coding

/-! ## 1. Single-component strategies -/

/-- A finite single-component strategy: stop and act, probe with experiment `e` and branch on the
outcome, or branch on a private coin with weights `w`. -/
inductive Strat (E Y A : Type) : Type where
  | stop : A → Strat E Y A
  | probe : E → (Y → Strat E Y A) → Strat E Y A
  | mix : (Y → ℝ) → (Y → Strat E Y A) → Strat E Y A

variable {Θ E Y A : Type} [Fintype Θ] [Fintype Y]

namespace Strat

/-- Expected number of experiments in world `θ`. -/
def cost (P : E → Θ → Y → ℝ) (θ : Θ) : Strat E Y A → ℝ
  | stop _ => 0
  | probe e k => 1 + ∑ y, P e θ y * cost P θ (k y)
  | mix w k => ∑ y, w y * cost P θ (k y)

/-- Expected distortion in world `θ`. -/
def dist (P : E → Θ → Y → ℝ) (d : Θ → A → ℝ) (θ : Θ) : Strat E Y A → ℝ
  | stop a => d θ a
  | probe e k => ∑ y, P e θ y * dist P d θ (k y)
  | mix w k => ∑ y, w y * dist P d θ (k y)

/-- All private-coin weights are probability vectors. -/
def WF : Strat E Y A → Prop
  | stop _ => True
  | probe _ k => ∀ y, WF (k y)
  | mix w k => (∀ y, 0 ≤ w y) ∧ (∑ y, w y = 1) ∧ ∀ y, WF (k y)

lemma cost_nonneg (P : E → Θ → Y → ℝ) (hP : ∀ e θ y, 0 ≤ P e θ y) (θ : Θ) :
    ∀ τ : Strat E Y A, WF τ → 0 ≤ cost P θ τ
  | stop _, _ => le_refl 0
  | probe e k, h => by
      simp only [cost]
      have := sum_nonneg fun y (_ : y ∈ univ) =>
        mul_nonneg (hP e θ y) (cost_nonneg P hP θ (k y) (h y))
      linarith
  | mix w k, h => by
      simp only [cost]
      exact sum_nonneg fun y _ => mul_nonneg (h.1 y) (cost_nonneg P hP θ (k y) (h.2.2 y))

lemma dist_nonneg (P : E → Θ → Y → ℝ) (hP : ∀ e θ y, 0 ≤ P e θ y) (d : Θ → A → ℝ)
    (hd : ∀ θ a, 0 ≤ d θ a) (θ : Θ) : ∀ τ : Strat E Y A, WF τ → 0 ≤ dist P d θ τ
  | stop a, _ => hd θ a
  | probe e k, h => by
      simp only [dist]
      exact sum_nonneg fun y _ => mul_nonneg (hP e θ y) (dist_nonneg P hP d hd θ (k y) (h y))
  | mix w k, h => by
      simp only [dist]
      exact sum_nonneg fun y _ => mul_nonneg (h.1 y) (dist_nonneg P hP d hd θ (k y) (h.2.2 y))

end Strat

/-! ## 2. `n`-component local strategies and private simulation -/

/-- A finite `n`-component strategy with local experiments: stop with a joint action, or run
experiment `e` on component `j` and branch on the outcome. (Private randomisation of the whole
strategy is a mixture of such trees; all statements below are linear, so they extend.) -/
inductive MStrat (n : ℕ) (E Y A : Type) : Type where
  | stop : (Fin n → A) → MStrat n E Y A
  | probe : Fin n → E → (Y → MStrat n E Y A) → MStrat n E Y A

namespace MStrat

variable {n : ℕ}

/-- Expected value of `g(final action)` in world `θ`. -/
def mval (P : E → Θ → Y → ℝ) (θ : Fin n → Θ) (g : (Fin n → A) → ℝ) : MStrat n E Y A → ℝ
  | stop a => g a
  | probe j e k => ∑ y, P e (θ j) y * mval P θ g (k y)

/-- Expected number of experiments performed on component `i` in world `θ`. -/
def mcount (P : E → Θ → Y → ℝ) (θ : Fin n → Θ) (i : Fin n) : MStrat n E Y A → ℝ
  | stop _ => 0
  | probe j e k => (if j = i then 1 else 0) + ∑ y, P e (θ j) y * mcount P θ i (k y)

/-- Private simulation: component `j` runs for real; experiments on other components `i` are
simulated from `P e (θ' i)` with a private coin. -/
def sim (P : E → Θ → Y → ℝ) (j : Fin n) (θ' : Fin n → Θ) : MStrat n E Y A → Strat E Y A
  | stop a => .stop (a j)
  | probe i e k =>
      if i = j then .probe e fun y => sim P j θ' (k y)
      else .mix (P e (θ' i)) fun y => sim P j θ' (k y)

lemma sim_WF (P : E → Θ → Y → ℝ) (hP : ∀ e θ y, 0 ≤ P e θ y) (hP1 : ∀ e θ, ∑ y, P e θ y = 1)
    (j : Fin n) (θ' : Fin n → Θ) : ∀ σ : MStrat n E Y A, (sim P j θ' σ).WF
  | stop _ => trivial
  | probe i e k => by
      unfold sim
      split_ifs
      · exact fun y => sim_WF P hP hP1 j θ' (k y)
      · exact ⟨fun y => hP _ _ y, hP1 _ _, fun y => sim_WF P hP hP1 j θ' (k y)⟩

variable [DecidableEq (Fin n)]

/-- **Simulation preserves distortion** (P1 `thm:coding`(a)). -/
theorem sim_dist (P : E → Θ → Y → ℝ) (d : Θ → A → ℝ) (j : Fin n) (θ' : Fin n → Θ) (t : Θ) :
    ∀ σ : MStrat n E Y A, (sim P j θ' σ).dist P d t =
      mval P (Function.update θ' j t) (fun a => d t (a j)) σ
  | stop a => rfl
  | probe i e k => by
      unfold sim
      split_ifs with h
      · subst h
        simp only [Strat.dist, mval, Function.update_self]
        exact sum_congr rfl fun y _ => by rw [sim_dist P d i θ' t (k y)]
      · simp only [Strat.dist, mval, Function.update_of_ne h]
        exact sum_congr rfl fun y _ => by rw [sim_dist P d j θ' t (k y)]

/-- **Simulation preserves the number of real experiments.** -/
theorem sim_cost (P : E → Θ → Y → ℝ) (j : Fin n) (θ' : Fin n → Θ) (t : Θ) :
    ∀ σ : MStrat n E Y A, (sim P j θ' σ).cost P t = mcount P (Function.update θ' j t) j σ
  | stop a => rfl
  | probe i e k => by
      unfold sim
      split_ifs with h
      · subst h
        simp only [Strat.cost, mcount, Function.update_self, ite_true]
        congr 1
        exact sum_congr rfl fun y _ => by rw [sim_cost P i θ' t (k y)]
      · simp only [Strat.cost, mcount, Function.update_of_ne h, h, ite_false, zero_add]
        exact sum_congr rfl fun y _ => by rw [sim_cost P j θ' t (k y)]

end MStrat

/-! ## 3. Product-prior bookkeeping -/

section Product

variable {n : ℕ} [DecidableEq (Fin n)]

/-- Weight of a world under the product prior. -/
def prodW (π : Θ → ℝ) (θ : Fin n → Θ) : ℝ := ∏ i, π (θ i)

lemma prodW_update (π : Θ → ℝ) (θ : Fin n → Θ) (j : Fin n) (t : Θ) :
    prodW π (Function.update θ j t) * π (θ j) = prodW π θ * π t := by
  unfold prodW
  have h1 : (fun i => π (Function.update θ j t i)) = Function.update (fun i => π (θ i)) j (π t) := by
    funext i; by_cases hi : i = j
    · subst hi; simp
    · simp [Function.update_of_ne hi]
  rw [h1, prod_update_of_mem (mem_univ j), ← mul_prod_erase univ (fun i => π (θ i)) (mem_univ j)]
  rw [sdiff_singleton_eq_erase]
  ring

/-- Resampling one coordinate: `Σ_θ w(θ) F(θ) = Σ_θ w(θ) Σ_t π(t) F(θ[j↦t])`. -/
theorem sum_resample [DecidableEq Θ] (π : Θ → ℝ) (hπ1 : ∑ t, π t = 1) (j : Fin n)
    (F : (Fin n → Θ) → ℝ) :
    ∑ θ, prodW π θ * ∑ t, π t * F (Function.update θ j t) = ∑ θ, prodW π θ * F θ := by
  -- the map (θ, t) ↦ (θ[j↦t], θ j) is an involution of (Fin n → Θ) × Θ
  let e : (Fin n → Θ) × Θ ≃ (Fin n → Θ) × Θ :=
    { toFun := fun p => (Function.update p.1 j p.2, p.1 j)
      invFun := fun p => (Function.update p.1 j p.2, p.1 j)
      left_inv := fun p => by ext <;> simp
      right_inv := fun p => by ext <;> simp }
  have lhs : ∑ θ, prodW π θ * ∑ t, π t * F (Function.update θ j t) =
      ∑ p : (Fin n → Θ) × Θ, prodW π p.1 * π p.2 * F (Function.update p.1 j p.2) := by
    rw [Fintype.sum_prod_type]
    exact sum_congr rfl fun θ _ => by rw [mul_sum]; exact sum_congr rfl fun t _ => by ring
  have rhs : ∑ θ, prodW π θ * F θ =
      ∑ p : (Fin n → Θ) × Θ, prodW π p.1 * π p.2 * F p.1 := by
    rw [Fintype.sum_prod_type]
    exact sum_congr rfl fun θ _ => by
      simp only []
      rw [← sum_mul, ← mul_sum, hπ1, mul_one]
  rw [lhs, rhs, ← e.sum_comp]
  refine Fintype.sum_congr _ _ fun p => ?_
  simp only [e, Equiv.coe_fn_mk, Function.update_idem, Function.update_eq_self]
  rw [← prodW_update π p.1 j p.2]

end Product

/-! ## 4. Exact-`n` converse (Lagrangian form) -/

section Converse

variable {n : ℕ} [DecidableEq (Fin n)] [DecidableEq Θ]

/-- Bayes Lagrangian value `Σ_θ π(θ)(dist + λ·cost)` of a single-component strategy. -/
def lagr (P : E → Θ → Y → ℝ) (d : Θ → A → ℝ) (π : Θ → ℝ) (lam : ℝ) (τ : Strat E Y A) : ℝ :=
  ∑ t, π t * (τ.dist P d t + lam * τ.cost P t)

/-- **Exact-`n` converse, Lagrangian form (P1 `thm:coding`(a)).** For every `n`, every finite local
strategy `σ` and every `λ`, if `W` lower-bounds the single-component Lagrangian value of every
(well-formed) single-component strategy, then
`E Σ_j d(θ_j, a_j) + λ · E N ≥ n · W` under the product prior. -/
theorem lagrangian_converse (P : E → Θ → Y → ℝ) (hP : ∀ e θ y, 0 ≤ P e θ y)
    (hP1 : ∀ e θ, ∑ y, P e θ y = 1) (d : Θ → A → ℝ) (π : Θ → ℝ) (hπ : ∀ t, 0 ≤ π t)
    (hπ1 : ∑ t, π t = 1) (lam W : ℝ) (hW : ∀ τ : Strat E Y A, τ.WF → W ≤ lagr P d π lam τ)
    (σ : MStrat n E Y A) :
    n * W ≤ ∑ θ, prodW π θ * ∑ j, (MStrat.mval P θ (fun a => d (θ j) (a j)) σ
      + lam * MStrat.mcount P θ j σ) := by
  have hw : ∀ θ : Fin n → Θ, 0 ≤ prodW π θ := fun θ => prod_nonneg fun i _ => hπ _
  have hsum : ∑ θ : Fin n → Θ, prodW π θ = 1 := by
    unfold prodW; rw [← Fintype.prod_sum (fun _ t => π t)]; simp [hπ1]
  rw [show ∑ θ, prodW π θ * ∑ j, (MStrat.mval P θ (fun a => d (θ j) (a j)) σ
      + lam * MStrat.mcount P θ j σ) = ∑ j, ∑ θ, prodW π θ * (MStrat.mval P θ
      (fun a => d (θ j) (a j)) σ + lam * MStrat.mcount P θ j σ) by
    simp_rw [mul_sum]; exact sum_comm]
  have key : ∀ j : Fin n, W ≤ ∑ θ, prodW π θ * (MStrat.mval P θ (fun a => d (θ j) (a j)) σ
      + lam * MStrat.mcount P θ j σ) := by
    intro j
    rw [← sum_resample π hπ1 j]
    have hθ : ∀ θ' : Fin n → Θ, W ≤ ∑ t, π t * (MStrat.mval P (Function.update θ' j t)
        (fun a => d (Function.update θ' j t j) (a j)) σ
        + lam * MStrat.mcount P (Function.update θ' j t) j σ) := by
      intro θ'
      have := hW (MStrat.sim P j θ' σ) (MStrat.sim_WF P hP hP1 j θ' σ)
      unfold lagr at this
      simp only [Function.update_self]
      simpa only [MStrat.sim_dist, MStrat.sim_cost] using this
    calc W = ∑ θ', prodW π θ' * W := by rw [← sum_mul, hsum, one_mul]
      _ ≤ _ := sum_le_sum fun θ' _ => mul_le_mul_of_nonneg_left (hθ θ') (hw θ')
  calc (n : ℝ) * W = ∑ _j : Fin n, W := by simp
    _ ≤ _ := sum_le_sum fun j _ => key j

end Converse

/-! ## 5. Convexity step (P1 `thm:coding`(a), `D*` form) -/

/-- If `D*` is convex and antitone on `[0,∞)`, component `j` has distortion `≥ D*(k_j)` and
`Σ k_j ≤ n k`, then the average distortion is `≥ D*(k)`. -/
theorem converse_convexity {n : ℕ} (hn : 0 < n) (Dstar : ℝ → ℝ)
    (hconv : ConvexOn ℝ (Set.Ici 0) Dstar) (hanti : AntitoneOn Dstar (Set.Ici 0))
    (kj dj : Fin n → ℝ) (hk0 : ∀ j, 0 ≤ kj j) (k : ℝ) (hbud : ∑ j, kj j ≤ n * k)
    (hd : ∀ j, Dstar (kj j) ≤ dj j) : Dstar k ≤ (∑ j, dj j) / n := by
  have hn' : (0 : ℝ) < n := by exact_mod_cast hn
  set avg := ∑ j, (1 / (n : ℝ)) • kj j with havg
  have havg' : avg = (∑ j, kj j) / n := by
    rw [havg]; simp only [smul_eq_mul, ← mul_sum]; field_simp
  have havg0 : 0 ≤ avg := by rw [havg']; exact div_nonneg (sum_nonneg fun j _ => hk0 j) hn'.le
  have havgk : avg ≤ k := by rw [havg', div_le_iff₀ hn']; linarith
  have h1 : Dstar k ≤ Dstar avg := hanti (Set.mem_Ici.2 havg0) (Set.mem_Ici.2 (havg0.trans havgk)) havgk
  have h2 : Dstar avg ≤ ∑ j, (1 / (n : ℝ)) • Dstar (kj j) :=
    hconv.map_sum_le (fun j _ => by positivity) (by simp; field_simp) (fun j _ => Set.mem_Ici.2 (hk0 j))
  have h3 : ∑ j, (1 / (n : ℝ)) • Dstar (kj j) ≤ (∑ j, dj j) / n := by
    simp only [smul_eq_mul, ← mul_sum]
    rw [one_div, div_eq_inv_mul]
    exact mul_le_mul_of_nonneg_left (sum_le_sum fun j _ => hd j) (by positivity)
  linarith

/-! ## 6. Erasure experiments: the converse line and ARQ tightness (P1 `prop:erasure`) -/

section Erasure

variable {Θ : Type} [Fintype Θ] [DecidableEq Θ]

/-- The `M`-ary erasure experiment: reveals `θ` with probability `1-ε`, else outputs `none`. -/
def eras (ε : ℝ) : Unit → Θ → Option Θ → ℝ
  | _, _, none => ε
  | _, θ, some θ' => if θ' = θ then 1 - ε else 0

/-- Hamming distortion. -/
def ham : Θ → Θ → ℝ := fun θ a => if θ = a then 0 else 1

lemma ham_nonneg (θ a : Θ) : 0 ≤ ham θ a := by unfold ham; split_ifs <;> norm_num

lemma sum_ham (a : Θ) : ∑ θ, ham θ a = (Fintype.card Θ : ℝ) - 1 := by
  have : ∀ θ, ham θ a = 1 - (if θ = a then 1 else 0) := fun θ => by
    unfold ham; split_ifs <;> norm_num
  simp only [this, sum_sub_distrib, sum_ite_eq', mem_univ, ite_true, sum_const, card_univ,
    nsmul_eq_mul, mul_one]

lemma eras_nonneg {ε : ℝ} (h0 : 0 ≤ ε) (h1 : ε ≤ 1) (u : Unit) (θ : Θ) (y : Option Θ) :
    0 ≤ eras ε u θ y := by
  cases y with
  | none => exact h0
  | some θ' => simp only [eras]; split_ifs <;> linarith

lemma eras_sum (ε : ℝ) (u : Unit) (θ : Θ) : ∑ y, eras ε u θ y = 1 := by
  rw [Fintype.sum_option]; simp [eras]

/-- Sum over outcomes of the erasure experiment. -/
lemma eras_expect (ε : ℝ) (u : Unit) (θ : Θ) (f : Option Θ → ℝ) :
    ∑ y, eras ε u θ y * f y = ε * f none + (1 - ε) * f (some θ) := by
  rw [Fintype.sum_option]
  simp only [eras, ite_mul, zero_mul, sum_ite_eq', mem_univ, ite_true]

/-- Total (unnormalised) distortion and cost of a strategy, summed over worlds. -/
def totD (ε : ℝ) (τ : Strat Unit (Option Θ) Θ) : ℝ := ∑ θ, τ.dist (eras ε) ham θ
def totN (ε : ℝ) (τ : Strat Unit (Option Θ) Θ) : ℝ := ∑ θ, τ.cost (eras ε) θ

/-- **Erasure converse.** With `M = |Θ|` and a uniform prior, every strategy has
`D ≥ (1 - 1/M)(1 - (1-ε) E N)`; here in unnormalised form
`(M-1) - (M-1)/M · (1-ε) · Σ_θ cost ≤ Σ_θ dist`. -/
theorem erasure_converse [Nonempty Θ] {ε : ℝ} (h0 : 0 ≤ ε) (h1 : ε ≤ 1) :
    ∀ τ : Strat Unit (Option Θ) Θ, τ.WF →
      ((Fintype.card Θ : ℝ) - 1) - ((Fintype.card Θ : ℝ) - 1) / Fintype.card Θ * (1 - ε) * totN ε τ
        ≤ totD ε τ
  | .stop a, _ => by
      simp only [totN, totD, Strat.cost, Strat.dist, sum_const_zero, mul_zero, sub_zero, sum_ham]
      exact le_refl _
  | .probe u k, hk => by
      set M : ℝ := (Fintype.card Θ : ℝ) with hMdef
      have hM : (0 : ℝ) < M := by simp only [M]; exact_mod_cast Fintype.card_pos
      set c : ℝ := (M - 1) / M
      have hcM : c * M = M - 1 := by simp only [c]; field_simp
      have hc : 0 ≤ c * (1 - ε) := by
        apply mul_nonneg _ (by linarith)
        apply div_nonneg _ hM.le
        have : (1 : ℝ) ≤ M := by simp only [M]; exact_mod_cast Fintype.card_pos
        linarith
      have IH := erasure_converse h0 h1 (k none) (hk none)
      have hP : ∀ (e : Unit) (θ : Θ) (y : Option Θ), 0 ≤ eras ε e θ y := eras_nonneg h0 h1
      have hF : ε * totD ε (k none) ≤ totD ε (.probe u k) := by
        simp only [totD, Strat.dist, eras_expect, mul_sum]
        refine sum_le_sum fun θ _ => ?_
        have := Strat.dist_nonneg (eras ε) hP ham ham_nonneg θ (k (some θ)) (hk _)
        nlinarith
      have hG : M + ε * totN ε (k none) ≤ totN ε (.probe u k) := by
        simp only [totN, Strat.cost, eras_expect, sum_add_distrib, sum_const, card_univ,
          nsmul_eq_mul, mul_one, mul_sum]
        have : 0 ≤ ∑ θ, (1 - ε) * Strat.cost (eras ε) θ (k (some θ)) :=
          sum_nonneg fun θ _ => mul_nonneg (by linarith)
            (Strat.cost_nonneg (eras ε) hP θ _ (hk _))
        simp only [M]; linarith
      have h2 := mul_le_mul_of_nonneg_left hG hc
      have h3 := mul_le_mul_of_nonneg_left IH h0
      nlinarith
  | .mix w k, hk => by
      have IH : ∀ y, ((Fintype.card Θ : ℝ) - 1) - ((Fintype.card Θ : ℝ) - 1) / Fintype.card Θ
          * (1 - ε) * totN ε (k y) ≤ totD ε (k y) := fun y => erasure_converse h0 h1 (k y) (hk.2.2 y)
      have eD : totD ε (.mix w k) = ∑ y, w y * totD ε (k y) := by
        simp only [totD, Strat.dist, mul_sum]; exact sum_comm
      have eN : totN ε (.mix w k) = ∑ y, w y * totN ε (k y) := by
        simp only [totN, Strat.cost, mul_sum]; exact sum_comm
      rw [eD, eN]
      calc ((Fintype.card Θ : ℝ) - 1) - ((Fintype.card Θ : ℝ) - 1) / Fintype.card Θ * (1 - ε)
            * ∑ y, w y * totN ε (k y)
          = ∑ y, w y * (((Fintype.card Θ : ℝ) - 1) - ((Fintype.card Θ : ℝ) - 1)
              / Fintype.card Θ * (1 - ε) * totN ε (k y)) := by
            simp only [mul_sub, sum_sub_distrib, ← sum_mul, hk.2.1, one_mul, mul_sum]
            congr 1; exact sum_congr rfl fun y _ => by ring
        _ ≤ ∑ y, w y * totD ε (k y) :=
            sum_le_sum fun y _ => mul_le_mul_of_nonneg_left (IH y) (hk.1 y)

/-- "Repeat until revealed, at most `L` times, then guess `a₀`" (ARQ with cap `L`). -/
def rep (a₀ : Θ) : ℕ → Strat Unit (Option Θ) Θ
  | 0 => .stop a₀
  | L + 1 => .probe () fun y => y.elim (rep a₀ L) Strat.stop

lemma rep_WF (a₀ : Θ) : ∀ L, (rep a₀ L).WF
  | 0 => trivial
  | L + 1 => fun y => by cases y <;> simp only [Option.elim] <;> first | exact rep_WF a₀ L | trivial

/-- ARQ cost: `(1-ε) · E_θ N = 1 - ε^L`. -/
theorem erasure_repeat_cost (ε : ℝ) (a₀ θ : Θ) :
    ∀ L, (1 - ε) * (rep a₀ L).cost (eras ε) θ = 1 - ε ^ L
  | 0 => by simp [rep, Strat.cost]
  | L + 1 => by
      have IH := erasure_repeat_cost ε a₀ θ L
      simp only [rep, Strat.cost, eras_expect, Option.elim]
      rw [pow_succ]; linear_combination ε * IH

/-- ARQ distortion: `E_θ d = ε^L · ham(θ, a₀)`. -/
theorem erasure_repeat_dist (ε : ℝ) (a₀ θ : Θ) :
    ∀ L, (rep a₀ L).dist (eras ε) ham θ = ε ^ L * ham θ a₀
  | 0 => by simp [rep, Strat.dist]
  | L + 1 => by
      have IH := erasure_repeat_dist ε a₀ θ L
      simp only [rep, Strat.dist, eras_expect, Option.elim, IH]
      rw [show ham θ θ = 0 by simp [ham], pow_succ]; ring

/-- **ARQ meets the erasure converse with equality for every cap `L`.** Hence the erasure
`D*(k)` is exactly the line `(1-1/M)(1-(1-ε)k)` at `k = (1-ε^L)/(1-ε)`, and letting `L → ∞`
the lossless budget `1/(1-ε)` is optimal (P1 `prop:erasure`). -/
theorem erasure_repeat_tight [Nonempty Θ] (ε : ℝ) (a₀ : Θ) (L : ℕ) :
    ((Fintype.card Θ : ℝ) - 1) - ((Fintype.card Θ : ℝ) - 1) / Fintype.card Θ * (1 - ε)
      * totN ε (rep a₀ L) = totD ε (rep a₀ L) := by
  have hM : (Fintype.card Θ : ℝ) ≠ 0 := by exact_mod_cast Fintype.card_ne_zero
  have hN : (1 - ε) * totN ε (rep a₀ L) = Fintype.card Θ * (1 - ε ^ L) := by
    simp only [totN, mul_sum, erasure_repeat_cost, sum_const, card_univ, nsmul_eq_mul]
  have hD : totD ε (rep a₀ L) = ε ^ L * ((Fintype.card Θ : ℝ) - 1) := by
    simp only [totD, erasure_repeat_dist, ← mul_sum, sum_ham]
  rw [hD, mul_assoc, hN]; field_simp; ring

end Erasure

/-! ## 7. The hard-vs-expected budget dichotomy (P1 `thm:coding`(d)) -/

section Counterexample

/-- Noiseless shot on a bit (`eras 0` on `Bool`). -/
noncomputable abbrev shotB : Unit → Bool → Option Bool → ℝ := eras 0

/-- For a fair bit observed by a noiseless shot, `E d + ½ E N ≥ ½` for every single-component
strategy; i.e. `D*(k) ≥ (1-k)/2`. -/
theorem noiseless_cell_lagrangian (τ : Strat Unit (Option Bool) Bool) (hτ : τ.WF) :
    1 / 2 ≤ lagr shotB ham (fun _ => 1 / 2) (1 / 2) τ := by
  have h := erasure_converse (Θ := Bool) (le_refl 0) zero_le_one τ hτ
  simp only [Fintype.card_bool, totN, totD] at h
  unfold lagr
  simp only [Fintype.sum_bool] at h ⊢
  norm_num at h ⊢
  linarith

variable {n : ℕ}

/-- Shoot every component in the list `l` and report what was seen (default `acc`). -/
def shootAll : List (Fin n) → (Fin n → Bool) → MStrat n Unit (Option Bool) Bool
  | [], acc => .stop acc
  | j :: l, acc => .probe j () fun y => shootAll l (Function.update acc j (y.getD false))

/-- The action reached by `shootAll`. -/
def fill (θ : Fin n → Bool) : List (Fin n) → (Fin n → Bool) → (Fin n → Bool)
  | [], acc => acc
  | j :: l, acc => fill θ l (Function.update acc j (θ j))

lemma fill_apply (θ : Fin n → Bool) :
    ∀ (l : List (Fin n)) (acc : Fin n → Bool) (i : Fin n), fill θ l acc i = if i ∈ l then θ i else acc i
  | [], acc, i => by simp [fill]
  | j :: l, acc, i => by
      rw [fill, fill_apply θ l]
      by_cases hi : i ∈ l
      · simp [hi]
      · by_cases hij : i = j
        · subst hij; simp [hi]
        · simp [hi, hij]

lemma mval_shootAll (θ : Fin n → Bool) (g : (Fin n → Bool) → ℝ) :
    ∀ (l : List (Fin n)) (acc : Fin n → Bool), MStrat.mval shotB θ g (shootAll l acc) = g (fill θ l acc)
  | [], acc => rfl
  | j :: l, acc => by
      simp only [shootAll, MStrat.mval, eras_expect, Option.getD_some, mval_shootAll θ g l, fill]
      ring

lemma mcount_shootAll (θ : Fin n → Bool) (i : Fin n) :
    ∀ (l : List (Fin n)) (acc : Fin n → Bool),
      MStrat.mcount shotB θ i (shootAll l acc) = (l.count i : ℝ)
  | [], acc => by simp [shootAll, MStrat.mcount]
  | j :: l, acc => by
      simp only [shootAll, MStrat.mcount, eras_expect, mcount_shootAll θ i l, List.count_cons]
      by_cases h : j = i
      · subst h; simp; ring
      · simp [h]

/-- **P1 `thm:coding`(d).** With a fair bit per component and noiseless shots: the coin-flip strategy
"with probability ½ shoot everything, otherwise shoot nothing" has `E N = n/2` and
`P(all n components correct) ≥ ½` for every `n`; yet every mixture of local strategies with
`E N ≤ n/2` has `E Σ_j d_j ≥ n/4` (i.e. `E d_n ≥ D*(½) = ¼`). So no strong converse holds under
an expected budget. -/
theorem expected_budget_counterexample (n : ℕ) :
    let σA : MStrat n Unit (Option Bool) Bool := shootAll (List.finRange n) fun _ => false
    let σB : MStrat n Unit (Option Bool) Bool := .stop fun _ => false
    let π : Bool → ℝ := fun _ => 1 / 2
    (∑ θ, prodW π θ * ∑ i, ((1 / 2) * MStrat.mcount shotB θ i σA
        + (1 / 2) * MStrat.mcount shotB θ i σB)) = n / 2 ∧
    1 / 2 ≤ ∑ θ, prodW π θ * ((1 / 2) * MStrat.mval shotB θ (fun a => if a = θ then 1 else 0) σA
        + (1 / 2) * MStrat.mval shotB θ (fun a => if a = θ then 1 else 0) σB) ∧
    ∀ (m : ℕ) (w : Fin m → ℝ) (σ : Fin m → MStrat n Unit (Option Bool) Bool),
      (∀ i, 0 ≤ w i) → ∑ i, w i = 1 →
      ∑ i, w i * (∑ θ, prodW π θ * ∑ j, MStrat.mcount shotB θ j (σ i)) ≤ n / 2 →
      n / 4 ≤ ∑ i, w i * (∑ θ, prodW π θ * ∑ j, MStrat.mval shotB θ (fun a => ham (θ j) (a j)) (σ i)) := by
  intro σA σB π
  have hπ1 : ∑ t, π t = 1 := by simp [π]
  have hsum : ∑ θ : Fin n → Bool, prodW π θ = 1 := by
    unfold prodW
    simp only [π, prod_const, card_univ, Fintype.card_fin, sum_const, Fintype.card_fun,
      Fintype.card_bool, nsmul_eq_mul]
    push_cast; rw [← mul_pow]; norm_num
  have hw0 : ∀ θ : Fin n → Bool, 0 ≤ prodW π θ := fun θ => prod_nonneg fun i _ => by simp [π]
  refine ⟨?_, ?_, ?_⟩
  · have : ∀ θ : Fin n → Bool, ∑ i, ((1 / 2) * MStrat.mcount shotB θ i σA
        + (1 / 2) * MStrat.mcount shotB θ i σB) = n / 2 := by
      intro θ
      simp only [σA, σB, mcount_shootAll, MStrat.mcount, mul_zero, add_zero]
      simp [List.count_eq_one_of_mem (List.nodup_finRange n) (List.mem_finRange _)]
      ring
    simp only [this, ← sum_mul, hsum, one_mul]
  · have : ∀ θ : Fin n → Bool, (1 / 2 : ℝ) ≤ (1 / 2) * MStrat.mval shotB θ
        (fun a => if a = θ then 1 else 0) σA + (1 / 2) * MStrat.mval shotB θ
        (fun a => if a = θ then 1 else 0) σB := by
      intro θ
      have hf : fill θ (List.finRange n) (fun _ => false) = θ := by
        funext i; simp [fill_apply]
      simp only [σA, σB, mval_shootAll, hf, ite_true, MStrat.mval]
      have : (0 : ℝ) ≤ (if (fun _ : Fin n => false) = θ then 1 else 0) := by split_ifs <;> norm_num
      linarith
    calc (1 / 2 : ℝ) = ∑ θ, prodW π θ * (1 / 2) := by rw [← sum_mul, hsum, one_mul]
      _ ≤ _ := sum_le_sum fun θ _ => mul_le_mul_of_nonneg_left (this θ) (hw0 θ)
  · intro m w σ hw hw1 hbud
    have hP : ∀ e θ y, 0 ≤ shotB e θ y := eras_nonneg (le_refl 0) zero_le_one
    have hP1 : ∀ e θ, ∑ y, shotB e θ y = 1 := eras_sum 0
    have key : ∀ i, (n : ℝ) * (1 / 2) ≤ ∑ θ, prodW π θ * ∑ j,
        (MStrat.mval shotB θ (fun a => ham (θ j) (a j)) (σ i) + (1 / 2) * MStrat.mcount shotB θ j (σ i)) :=
      fun i => lagrangian_converse shotB hP hP1 ham π (fun _ => by simp [π]) hπ1 (1 / 2) (1 / 2)
        (fun τ hτ => noiseless_cell_lagrangian τ hτ) (σ i)
    have split : ∀ i, ∑ θ, prodW π θ * ∑ j, (MStrat.mval shotB θ (fun a => ham (θ j) (a j)) (σ i)
        + (1 / 2) * MStrat.mcount shotB θ j (σ i)) =
        (∑ θ, prodW π θ * ∑ j, MStrat.mval shotB θ (fun a => ham (θ j) (a j)) (σ i))
        + (1 / 2) * (∑ θ, prodW π θ * ∑ j, MStrat.mcount shotB θ j (σ i)) := by
      intro i
      simp only [sum_add_distrib, mul_add, mul_sum]
      congr 1; exact sum_congr rfl fun θ _ => sum_congr rfl fun j _ => by ring
    have hsum' : ∑ i, w i * ((n : ℝ) * (1 / 2)) ≤ ∑ i, w i * ((∑ θ, prodW π θ * ∑ j,
        MStrat.mval shotB θ (fun a => ham (θ j) (a j)) (σ i))
        + (1 / 2) * (∑ θ, prodW π θ * ∑ j, MStrat.mcount shotB θ j (σ i))) :=
      sum_le_sum fun i _ => mul_le_mul_of_nonneg_left ((key i).trans (split i).le) (hw i)
    rw [← sum_mul, hw1, one_mul] at hsum'
    simp only [mul_add, sum_add_distrib] at hsum'
    have : ∑ i, w i * ((1 / 2) * (∑ θ, prodW π θ * ∑ j, MStrat.mcount shotB θ j (σ i))) =
        (1 / 2) * ∑ i, w i * (∑ θ, prodW π θ * ∑ j, MStrat.mcount shotB θ j (σ i)) := by
      rw [mul_sum]; exact sum_congr rfl fun i _ => by ring
    rw [this] at hsum'
    linarith

end Counterexample

/-! ## 8. Price anatomy (algebra of P1 `thm:anatomy`) and strict garbling off the GRV point (P1 `prop:grv`) -/

/-- The three-term split `kC − R(D) = drift + garbling + mismatch` (an identity). -/
theorem price_split (kC IH Ia R : ℝ) : kC - R = (kC - IH) + (IH - Ia) + (Ia - R) := by ring

/-- No price iff all three (nonnegative) slacks vanish. -/
theorem zero_price_iff {a b c : ℝ} (ha : 0 ≤ a) (hb : 0 ≤ b) (hc : 0 ≤ c) :
    a + b + c = 0 ↔ a = 0 ∧ b = 0 ∧ c = 0 := by
  constructor
  · intro h; refine ⟨by linarith, by linarith, by linarith⟩
  · rintro ⟨rfl, rfl, rfl⟩; ring

/-- **Strict garbling off the GRV point (P1 `prop:grv`, `k < 1`).** Uniform bit, BSC(`p`), Hamming:
mixing "one look" with "no look" gives `D_k = (1-k)/2 + k p`, and in nats
`R(D_k) = log 2 − h(D_k) < k (log 2 − h(p)) = k C` for `0 < k < 1`, `p ≠ ½`. -/
theorem grv_garbling_strict {p k : ℝ} (hp0 : 0 ≤ p) (hp1 : p ≤ 1) (hp : p ≠ 1 / 2)
    (hk0 : 0 < k) (hk1 : k < 1) :
    Real.log 2 - Real.binEntropy ((1 - k) * (1 / 2) + k * p) < k * (Real.log 2 - Real.binEntropy p) := by
  have h := Real.strictConcave_binEntropy.2 (show (1 / 2 : ℝ) ∈ Set.Icc 0 1 from ⟨by norm_num, by norm_num⟩)
    (show p ∈ Set.Icc 0 1 from ⟨hp0, hp1⟩) (Ne.symm hp) (show (0 : ℝ) < 1 - k by linarith) hk0
    (show (1 - k) + k = 1 by ring)
  simp only [smul_eq_mul, one_div, Real.binEntropy_two_inv] at h
  rw [one_div]; linarith

/-- **`M`-ary version (P1 `prop:grv`, `M`-ary instance).** For `q`-ary entropy `H_M(D) = D log(M-1) + h(D)` and any
`D₀ ≠ q` in `[0,1]`: `H_M(D₀) − H_M((1-k)D₀ + k q) < k (H_M(D₀) − H_M(q))` for `0 < k < 1`.
With `D₀ = 1 − 1/M` (`qaryEntropy_max`), `H_M(D₀) − H_M(D) = R(D)` is the rate–distortion function
of the uniform `M`-ary source under Hamming loss and `H_M(D₀) − H_M(q)` is the capacity of the
`M`-ary symmetric channel, so mixing one look with no look strictly garbles. -/
theorem qary_grv_garbling_strict (M : ℕ) {D₀ q k : ℝ} (hD0 : D₀ ∈ Set.Icc (0 : ℝ) 1)
    (hq : q ∈ Set.Icc (0 : ℝ) 1) (hne : D₀ ≠ q) (hk0 : 0 < k) (hk1 : k < 1) :
    Real.qaryEntropy M D₀ - Real.qaryEntropy M ((1 - k) * D₀ + k * q)
      < k * (Real.qaryEntropy M D₀ - Real.qaryEntropy M q) := by
  have h := (Real.strictConcaveOn_qaryEntropy (q := M)).2 hD0 hq hne (show (0 : ℝ) < 1 - k by linarith) hk0
    (show (1 - k) + k = 1 by ring)
  simp only [smul_eq_mul] at h
  linarith

/-- The maximum of `q`-ary entropy: `H_M(1 − 1/M) = log M` for `M ≥ 2`. -/
theorem qaryEntropy_max {M : ℕ} (hM : 2 ≤ M) :
    Real.qaryEntropy M (1 - 1 / M) = Real.log M := by
  have hM0 : (0 : ℝ) < M := by positivity
  have hM1 : (1 : ℝ) < M := by exact_mod_cast hM
  have hcast : (((M : ℤ) - 1 : ℤ) : ℝ) = (M : ℝ) - 1 := by push_cast; ring
  unfold Real.qaryEntropy Real.binEntropy
  rw [hcast]
  have e1 : (1 : ℝ) - 1 / M = (M - 1) / M := by field_simp
  have e2 : (1 : ℝ) - (M - 1) / M = 1 / M := by field_simp; ring
  rw [e1, e2]
  simp only [Real.log_inv]
  rw [Real.log_div (by linarith) hM0.ne', one_div, Real.log_inv]
  field_simp
  ring

/-! ## 9. BSC cells: `D*(k)` is the chord on `[0,1]` (lower bound of P1 `prop:adaptivity`(i)) -/

section BSC

/-- Binary symmetric experiment with crossover `p`. -/
def bsc (p : ℝ) : Unit → Bool → Bool → ℝ := fun _ θ y => if y = θ then 1 - p else p

/-- Unnormalised posterior weights after `a` outcomes `false` and `b` outcomes `true`. -/
def wt (p : ℝ) (a b : ℕ) : Bool → ℝ
  | false => (1 - p) ^ a * p ^ b
  | true => p ^ a * (1 - p) ^ b

/-- Weighted Lagrangian value with multiplier `λ = ½ − p` from lattice state `(a, b)`. -/
noncomputable def Fab (p : ℝ) (a b : ℕ) (τ : Strat Unit Bool Bool) : ℝ :=
  ∑ θ, wt p a b θ * (τ.dist (bsc p) ham θ + (1 / 2 - p) * τ.cost (bsc p) θ)

/-- One lattice step changes the stopping risk `p^m/(p^m+q^m)` by at most `½ − p`. -/
lemma bsc_risk_step {p : ℝ} (hp0 : 0 ≤ p) (hp : p ≤ 1 / 2) (m : ℕ) :
    p ^ m / (p ^ m + (1 - p) ^ m) - p ^ (m + 1) / (p ^ (m + 1) + (1 - p) ^ (m + 1)) ≤ 1 / 2 - p := by
  set u := p ^ m; set v := (1 - p) ^ m
  have hq : 0 < 1 - p := by linarith
  have hu : 0 ≤ u := pow_nonneg hp0 m
  have hv : 0 < v := pow_pos hq m
  have huv : u ≤ v := pow_le_pow_left₀ hp0 (by linarith) m
  have e1 : p ^ (m + 1) = p * u := by rw [pow_succ]; ring
  have e2 : (1 - p) ^ (m + 1) = (1 - p) * v := by rw [pow_succ]; ring
  rw [e1, e2]
  have d1 : 0 < u + v := by linarith
  have d2 : 0 < p * u + (1 - p) * v := by nlinarith
  rw [div_sub_div _ _ d1.ne' d2.ne', div_le_iff₀ (mul_pos d1 d2)]
  have key : 0 ≤ (1 - 2 * p) * (v - u) * ((1 - p) * v - p * u) :=
    mul_nonneg (mul_nonneg (by linarith) (by linarith)) (by nlinarith)
  nlinarith [key]

/-- The stopping risk on the lattice lies above the chord: `p^m/(p^m+q^m) ≥ ½ − (½−p) m`. -/
lemma bsc_risk_chord {p : ℝ} (hp0 : 0 ≤ p) (hp : p ≤ 1 / 2) :
    ∀ m : ℕ, 1 / 2 - (1 / 2 - p) * m ≤ p ^ m / (p ^ m + (1 - p) ^ m)
  | 0 => by norm_num
  | m + 1 => by
      have := bsc_risk_chord hp0 hp m
      have := bsc_risk_step hp0 hp m
      push_cast; linarith

/-- Both posterior weights dominate the potential: `w_θ ≥ (w₀+w₁)(½ − (½−p)|a−b|)`. -/
lemma bsc_weight_bound {p : ℝ} (hp0 : 0 ≤ p) (hp : p ≤ 1 / 2) (a b : ℕ) (θ : Bool) :
    (wt p a b false + wt p a b true) * (1 / 2 - (1 / 2 - p) * |(a : ℝ) - b|) ≤ wt p a b θ := by
  have hq : 0 < 1 - p := by linarith
  -- reduce to `m = |a - b|` and common factor `(p q)^min`
  have main : ∀ (c m : ℕ) (w₀ w₁ : ℝ), (w₀ = (p * (1 - p)) ^ c * p ^ m ∧ w₁ = (p * (1 - p)) ^ c * (1 - p) ^ m) →
      ∀ x ∈ ({w₀, w₁} : Set ℝ), (w₀ + w₁) * (1 / 2 - (1 / 2 - p) * m) ≤ x := by
    rintro c m w₀ w₁ ⟨rfl, rfl⟩ x hx
    have hc : 0 ≤ (p * (1 - p)) ^ c := pow_nonneg (mul_nonneg hp0 hq.le) c
    have hden : 0 < p ^ m + (1 - p) ^ m := by
      have := pow_pos hq m; have := pow_nonneg hp0 m; linarith
    have hch := bsc_risk_chord hp0 hp m
    rw [le_div_iff₀ hden] at hch
    have hpq : p ^ m ≤ (1 - p) ^ m := pow_le_pow_left₀ hp0 (by linarith) m
    have h1 : ((p * (1 - p)) ^ c * p ^ m + (p * (1 - p)) ^ c * (1 - p) ^ m) * (1 / 2 - (1 / 2 - p) * m)
        ≤ (p * (1 - p)) ^ c * p ^ m := by
      have := mul_le_mul_of_nonneg_left hch hc; nlinarith
    rcases hx with rfl | rfl
    · exact h1
    · exact h1.trans (mul_le_mul_of_nonneg_left hpq hc)
  rcases le_total b a with hab | hab
  · obtain ⟨m, rfl⟩ := Nat.exists_eq_add_of_le hab
    have habs : |((b + m : ℕ) : ℝ) - b| = m := by push_cast; simp
    rw [habs]
    have hw0 : wt p (b + m) b false = (p * (1 - p)) ^ b * (1 - p) ^ m := by
      simp only [wt]; rw [pow_add, mul_pow]; ring
    have hw1 : wt p (b + m) b true = (p * (1 - p)) ^ b * p ^ m := by
      simp only [wt]; rw [pow_add, mul_pow]; ring
    have := main b m _ _ ⟨hw1, hw0⟩
    rw [add_comm (wt p (b + m) b false)]
    cases θ
    · exact this _ (by simp)
    · exact this _ (by simp)
  · obtain ⟨m, rfl⟩ := Nat.exists_eq_add_of_le hab
    have habs : |(a : ℝ) - ((a + m : ℕ) : ℝ)| = m := by push_cast; simp
    rw [habs]
    have hw0 : wt p a (a + m) false = (p * (1 - p)) ^ a * p ^ m := by
      simp only [wt]; rw [pow_add, mul_pow]; ring
    have hw1 : wt p a (a + m) true = (p * (1 - p)) ^ a * (1 - p) ^ m := by
      simp only [wt]; rw [pow_add, mul_pow]; ring
    have := main a m _ _ ⟨hw0, hw1⟩
    cases θ
    · exact this _ (by simp)
    · exact this _ (by simp)

/-- **Potential argument.** From every lattice state `(a,b)`, every strategy has weighted
Lagrangian value (multiplier `½ − p`) at least `(w₀+w₁)(½ − (½−p)|a−b|)`. -/
theorem bsc_potential {p : ℝ} (hp0 : 0 ≤ p) (hp : p ≤ 1 / 2) :
    ∀ (τ : Strat Unit Bool Bool), τ.WF → ∀ a b : ℕ,
      (wt p a b false + wt p a b true) * (1 / 2 - (1 / 2 - p) * |(a : ℝ) - b|) ≤ Fab p a b τ
  | .stop act, _, a, b => by
      have e : Fab p a b (.stop act) = wt p a b (!act) := by
        cases act <;> simp [Fab, Strat.dist, Strat.cost, ham]
      rw [e]; exact bsc_weight_bound hp0 hp a b _
  | .probe u k, hk, a, b => by
      have I1 := bsc_potential hp0 hp (k false) (hk false) (a + 1) b
      have I2 := bsc_potential hp0 hp (k true) (hk true) a (b + 1)
      have expand : Fab p a b (.probe u k) = (1 / 2 - p) * (wt p a b false + wt p a b true)
          + Fab p (a + 1) b (k false) + Fab p a (b + 1) (k true) := by
        simp only [Fab, Strat.dist, Strat.cost, Fintype.sum_bool, wt, bsc]
        simp only [Bool.true_eq_false, Bool.false_eq_true, ite_true, ite_false, pow_succ]
        ring
      have a1 : |((a + 1 : ℕ) : ℝ) - b| ≤ |(a : ℝ) - b| + 1 := by
        push_cast; calc |(a : ℝ) + 1 - b| = |((a : ℝ) - b) + 1| := by ring_nf
          _ ≤ |(a : ℝ) - b| + |1| := abs_add_le _ _
          _ = _ := by simp
      have a2 : |(a : ℝ) - ((b + 1 : ℕ) : ℝ)| ≤ |(a : ℝ) - b| + 1 := by
        push_cast; calc |(a : ℝ) - (b + 1)| = |((a : ℝ) - b) + (-1)| := by ring_nf
          _ ≤ |(a : ℝ) - b| + |(-1 : ℝ)| := abs_add_le _ _
          _ = _ := by simp
      have hq : 0 ≤ 1 - p := by linarith
      have hw : ∀ a b θ, 0 ≤ wt p a b θ := fun a b θ => by
        cases θ <;> simp only [wt] <;> positivity
      have hlam : 0 ≤ 1 / 2 - p := by linarith
      have W1 : wt p (a + 1) b false + wt p (a + 1) b true
          = (1 - p) * wt p a b false + p * wt p a b true := by simp only [wt, pow_succ]; ring
      have W2 : wt p a (b + 1) false + wt p a (b + 1) true
          = p * wt p a b false + (1 - p) * wt p a b true := by simp only [wt, pow_succ]; ring
      have B1 := mul_le_mul_of_nonneg_left (mul_le_mul_of_nonneg_left a1 hlam)
        (add_nonneg (hw (a + 1) b false) (hw (a + 1) b true))
      have B2 := mul_le_mul_of_nonneg_left (mul_le_mul_of_nonneg_left a2 hlam)
        (add_nonneg (hw a (b + 1) false) (hw a (b + 1) true))
      rw [expand]
      rw [W1] at I1 B1; rw [W2] at I2 B2
      nlinarith [I1, I2, B1, B2]
  | .mix w k, hk, a, b => by
      have IH : ∀ y, (wt p a b false + wt p a b true) * (1 / 2 - (1 / 2 - p) * |(a : ℝ) - b|)
          ≤ Fab p a b (k y) := fun y => bsc_potential hp0 hp (k y) (hk.2.2 y) a b
      have e : Fab p a b (.mix w k) = ∑ y, w y * Fab p a b (k y) := by
        simp only [Fab, Strat.dist, Strat.cost, mul_sum]
        rw [sum_comm]
        refine sum_congr rfl fun θ _ => ?_
        rw [← sum_add_distrib, mul_sum]
        exact sum_congr rfl fun y _ => by ring
      rw [e]
      calc (wt p a b false + wt p a b true) * (1 / 2 - (1 / 2 - p) * |(a : ℝ) - b|)
          = ∑ y, w y * ((wt p a b false + wt p a b true) * (1 / 2 - (1 / 2 - p) * |(a : ℝ) - b|)) := by
            rw [← sum_mul, hk.2.1, one_mul]
        _ ≤ _ := sum_le_sum fun y _ => mul_le_mul_of_nonneg_left (IH y) (hk.1 y)

/-- **P1 `prop:adaptivity`(i), lower bound.** Uniform bit, BSC(`p`), Hamming: every adaptive strategy satisfies
`E d + (½ − p) E N ≥ ½`, i.e. `D*(k) ≥ ½ − (½−p) k`. One look attains this at `k = 1`, so on
`[0,1]` the adaptive optimum equals the non-adaptive chord, and `D*(1) = p`. -/
theorem bsc_chord_lower_bound {p : ℝ} (hp0 : 0 ≤ p) (hp : p ≤ 1 / 2) (τ : Strat Unit Bool Bool)
    (hτ : τ.WF) : 1 / 2 ≤ lagr (bsc p) ham (fun _ => 1 / 2) (1 / 2 - p) τ := by
  have h := bsc_potential hp0 hp τ hτ 0 0
  simp only [wt, pow_zero, mul_one, CharP.cast_eq_zero, sub_zero, abs_zero, mul_zero] at h
  unfold lagr; unfold Fab at h
  simp only [wt, pow_zero, one_mul] at h
  rw [← mul_sum]; norm_num at h ⊢; linarith

end BSC

end MTI.Coding
