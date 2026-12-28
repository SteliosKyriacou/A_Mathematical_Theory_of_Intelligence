import MTI.Budget

/-!
# The α-family theorem: the finite statements

Companion to `theory/alpha_family.md`.  Revealable information `R = log₂ Λ` is the order-`∞`
member `C_∞` of the Sibson/Rényi capacity family `C_α`.  The three "axioms" (additivity over
independent experiments, monotonicity under garbling, 1-bit normalisation) hold for every `C_α`,
so they do not single out `log Λ`; what singles it out is that it is the exact goal-uniform bound
on one-shot control.  This file proves the finite statements:

* `revelation_tensor`, `R_tensor`: `Λ(P ⊗ P') = Λ(P) Λ(P')` (additivity of `R` over independent
  experiments);
* `R_garble_le`: `R(P K) ≤ R(P)` (garbling monotonicity; the multiplicative form is
  `revelation_garble_le` in `Budget.lean`);
* `revelation_id_bool`: normalisation, `Λ(noiseless yes/no question) = 2`;
* `success_le_blind_mul_revelation_garble`: `s ≤ s₀ · Λ(P ∘ Q)` — the experience theorem for the
  *action channel*; with `revelation_garble_le_sub` this gives the `k`-action refinement
  `kAction_bound`: with action set `A`, `s ≤ s₀ · Λ(P ∘ f)` for some `f : A → Θ`, i.e. control
  with `k` actions is bounded by the revelation factor of the best `k`-row sub-experiment;
* `kAction_attained`: that bound is attained (identification on the rows `f`, uniform prior);
* `revelation_two_rows`: `Λ` of a two-row experiment is `1 + TV`;
* `revelation_isGreatest`: `Λ(P)` is the largest value of `s / s₀` over all priors, goals and
  policies (the goal-uniform characterisation, action set `Θ`);
* `prior_uniform_attains`: for *every* full-support prior some goal attains `s* = Λ · s₀`;
* `bec_shannon_lt_R`, `noiseless_shannon_eq_R`: the counterexample.  On the noiseless yes/no
  question mutual information and `R` both give 1 bit (normalisation), but on the fogged shot
  (binary erasure channel, outcome hit / miss / unseen) every prior gives mutual information
  `≤ β` bits while `R = log₂(1+β) > β`.  So Shannon capacity — which is additive, garbling
  monotone and normalised — differs from `R`, and the axioms do not pin `R` down.

No `sorry`, no `native_decide`.
-/

open Finset

namespace MTI

/-! ## Additivity over independent experiments -/

section Tensor

variable {Θ₁ Θ₂ O₁ O₂ : Type*} [Fintype Θ₁] [Fintype Θ₂] [Fintype O₁] [Fintype O₂]
  [Nonempty Θ₁] [Nonempty Θ₂]

/-- Two independent experiments run side by side on independent worlds:
`(P ⊗ P')((θ, θ'), (o, o')) = P θ o · P' θ' o'`. -/
def tensorChan (P : Θ₁ → O₁ → ℝ) (P' : Θ₂ → O₂ → ℝ) : Θ₁ × Θ₂ → O₁ × O₂ → ℝ :=
  fun θ o => P θ.1 o.1 * P' θ.2 o.2

lemma colMax_tensor (P : Θ₁ → O₁ → ℝ) (P' : Θ₂ → O₂ → ℝ) (hP : ∀ θ o, 0 ≤ P θ o)
    (hP' : ∀ θ o, 0 ≤ P' θ o) (o : O₁ × O₂) :
    colMax (tensorChan P P') o = colMax P o.1 * colMax P' o.2 := by
  apply le_antisymm
  · exact sup'_le _ _ fun θ _ =>
      mul_le_mul (le_colMax P θ.1 o.1) (le_colMax P' θ.2 o.2) (hP' _ _) (colMax_nonneg hP _)
  · obtain ⟨θ₁, h₁⟩ := colMax_exists P o.1
    obtain ⟨θ₂, h₂⟩ := colMax_exists P' o.2
    rw [h₁, h₂]
    exact le_colMax (tensorChan P P') (θ₁, θ₂) o

/-- **Multiplicativity of `Λ`.** `Λ(P ⊗ P') = Λ(P) · Λ(P')`. -/
theorem revelation_tensor (P : Θ₁ → O₁ → ℝ) (P' : Θ₂ → O₂ → ℝ) (hP : ∀ θ o, 0 ≤ P θ o)
    (hP' : ∀ θ o, 0 ≤ P' θ o) :
    revelation (tensorChan P P') = revelation P * revelation P' := by
  unfold revelation
  rw [Fintype.sum_prod_type, sum_mul_sum]
  refine sum_congr rfl fun o₁ _ => sum_congr rfl fun o₂ _ => ?_
  exact colMax_tensor P P' hP hP' (o₁, o₂)

/-- **Additivity of `R`** over independent experiments: `R(P ⊗ P') = R(P) + R(P')` (bits). -/
theorem R_tensor (P : Θ₁ → O₁ → ℝ) (P' : Θ₂ → O₂ → ℝ) (hP : ∀ θ o, 0 ≤ P θ o)
    (hP' : ∀ θ o, 0 ≤ P' θ o) (hΛ : 0 < revelation P) (hΛ' : 0 < revelation P') :
    Real.logb 2 (revelation (tensorChan P P')) =
      Real.logb 2 (revelation P) + Real.logb 2 (revelation P') := by
  rw [revelation_tensor P P' hP hP', Real.logb_mul hΛ.ne' hΛ'.ne']

end Tensor

/-! ## Garbling monotonicity and normalisation -/

section Garble

variable {Θ A O : Type*} [Fintype Θ] [Fintype A] [Fintype O] [Nonempty Θ] [Nonempty A]

/-- **Garbling monotonicity of `R`** (bits): post-processing never increases `R`. -/
theorem R_garble_le (P : Θ → O → ℝ) (K : O → A → ℝ) (hK : ∀ o a, 0 ≤ K o a)
    (hK1 : ∀ o, ∑ a, K o a = 1) (hpos : 0 < revelation (garble P K)) :
    Real.logb 2 (revelation (garble P K)) ≤ Real.logb 2 (revelation P) :=
  Real.logb_le_logb_of_le (by norm_num) hpos (revelation_garble_le P K hK hK1)

end Garble

/-- The noiseless yes/no question. -/
def idBool : Bool → Bool → ℝ := fun θ o => if o = θ then 1 else 0

/-- **Normalisation:** the noiseless yes/no question has `Λ = 2`, i.e. `R = 1` bit. -/
theorem revelation_id_bool : revelation idBool = 2 := by
  have h : ∀ o, colMax idBool o = 1 := fun o => by
    apply le_antisymm
    · exact sup'_le _ _ fun θ _ => by unfold idBool; split_ifs <;> norm_num
    · have := le_colMax idBool o o
      simpa [idBool] using this
  simp [revelation, h]

/-! ## The `k`-action refinement -/

section KAction

variable {Θ A O : Type*} [Fintype Θ] [Fintype A] [Fintype O] [Nonempty Θ] [Nonempty A]

/-- **Experience theorem for the action channel.** For every (possibly randomized) policy `Q`,
`s(P, Q) ≤ s₀ · Λ(P ∘ Q)`, where `P ∘ Q : Θ → A` is the channel from worlds to actions. -/
theorem success_le_blind_mul_revelation_garble (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ)
    (Q : O → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hQ : ∀ o a, 0 ≤ Q o a) :
    success π S P Q ≤ blindValue π S * revelation (garble P Q) := by
  have h1 : success π S P Q = ∑ a, ∑ θ, π θ * S θ a * garble P Q θ a := by
    have lhs : success π S P Q = ∑ θ, ∑ o, ∑ a, π θ * P θ o * Q o a * S θ a := by
      unfold success
      refine sum_congr rfl fun θ _ => ?_
      rw [mul_sum]
      refine sum_congr rfl fun o _ => ?_
      rw [mul_sum, mul_sum]
      exact sum_congr rfl fun a _ => by ring
    have rhs : ∑ a, ∑ θ, π θ * S θ a * garble P Q θ a =
        ∑ a, ∑ θ, ∑ o, π θ * P θ o * Q o a * S θ a := by
      refine sum_congr rfl fun a _ => sum_congr rfl fun θ _ => ?_
      unfold garble
      rw [mul_sum]
      exact sum_congr rfl fun o _ => by ring
    rw [lhs, rhs]
    conv_rhs => rw [sum_comm]
    exact sum_congr rfl fun θ _ => sum_comm
  rw [h1, revelation, mul_sum]
  refine sum_le_sum fun a _ => ?_
  calc ∑ θ, π θ * S θ a * garble P Q θ a ≤ ∑ θ, π θ * S θ a * colMax (garble P Q) a :=
        sum_le_sum fun θ _ => mul_le_mul_of_nonneg_left (le_colMax _ θ a)
          (mul_nonneg (hπ θ) (hS θ a))
    _ = (∑ θ, π θ * S θ a) * colMax (garble P Q) a := by rw [sum_mul]
    _ ≤ blindValue π S * colMax (garble P Q) a :=
        mul_le_mul_of_nonneg_right (le_blindValue π S a)
          (colMax_nonneg (fun θ a => sum_nonneg fun o _ => mul_nonneg (hP θ o) (hQ o a)) a)

/-- The action channel of any policy is dominated by a `|A|`-row sub-experiment of `P`:
`Λ(P ∘ Q) ≤ Λ(P ∘ f)` for some `f : A → Θ`, where `(P ∘ f) a o = P (f a) o`. -/
theorem revelation_garble_le_sub (P : Θ → O → ℝ) (Q : O → A → ℝ) (hQ : ∀ o a, 0 ≤ Q o a)
    (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    ∃ f : A → Θ, revelation (garble P Q) ≤ revelation (fun a o => P (f a) o) := by
  choose f hf using fun a => colMax_exists (garble P Q) a
  refine ⟨f, ?_⟩
  unfold revelation
  calc ∑ a, colMax (garble P Q) a = ∑ a, ∑ o, P (f a) o * Q o a := by
        refine sum_congr rfl fun a _ => ?_
        rw [hf a]; rfl
    _ ≤ ∑ a, ∑ o, colMax (fun a o => P (f a) o) o * Q o a :=
        sum_le_sum fun a _ => sum_le_sum fun o _ =>
          mul_le_mul_of_nonneg_right (le_colMax (fun a o => P (f a) o) a o) (hQ o a)
    _ = ∑ o, colMax (fun a o => P (f a) o) o * ∑ a, Q o a := by
        rw [sum_comm]; simp_rw [mul_sum]
    _ = ∑ o, colMax (fun a o => P (f a) o) o := by simp [hQ1]

/-- **`k`-action bound.** With action set `A` (`k = |A|` actions), every policy satisfies
`s ≤ s₀ · Λ(P ∘ f)` for some choice `f : A → Θ` of `k` rows of the experiment. -/
theorem kAction_bound (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) (Q : O → A → ℝ)
    (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o) (hQ : ∀ o a, 0 ≤ Q o a)
    (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    ∃ f : A → Θ, success π S P Q ≤ blindValue π S * revelation (fun a o => P (f a) o) := by
  obtain ⟨f, hf⟩ := revelation_garble_le_sub P Q hQ hQ1
  exact ⟨f, (success_le_blind_mul_revelation_garble π S P Q hπ hS hP hQ).trans
    (mul_le_mul_of_nonneg_left hf (blindValue_nonneg hπ hS))⟩

/-- A sub-experiment never reveals more than the whole: `Λ(P ∘ f) ≤ Λ(P)`. -/
theorem revelation_sub_le (P : Θ → O → ℝ) (f : A → Θ) :
    revelation (fun a o => P (f a) o) ≤ revelation P :=
  sum_le_sum fun o _ => sup'_le _ _ fun a _ => le_colMax P (f a) o

/-- With `k` actions the gain factor is at most `k`: `s ≤ s₀ · |A|` (stochastic `P`). -/
theorem kAction_card (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) (Q : O → A → ℝ)
    (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hP1 : ∀ θ, ∑ o, P θ o = 1) (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    success π S P Q ≤ blindValue π S * Fintype.card A := by
  obtain ⟨f, hf⟩ := kAction_bound π S P Q hπ hS hP hQ hQ1
  exact hf.trans (mul_le_mul_of_nonneg_left
    (revelation_le_card_worlds (fun a o => P (f a) o) (fun a o => hP _ o) (fun a => hP1 _))
    (blindValue_nonneg hπ hS))

/-- **The `k`-action bound is attained.** For an injective choice of rows `f : A → Θ`, the prior
uniform on the image of `f` and the goal "name the row" (`S θ a = 1` iff `θ = f a`) have
`s₀ = 1/|A|` and a deterministic policy with success `Λ(P ∘ f) / |A|`. -/
theorem kAction_attained [DecidableEq Θ] [DecidableEq A] (P : Θ → O → ℝ) (f : A → Θ)
    (hf : Function.Injective f) :
    let π : Θ → ℝ := fun θ => if θ ∈ Set.range f then 1 / Fintype.card A else 0
    let S : Θ → A → ℝ := fun θ a => if θ = f a then 1 else 0
    ∑ θ, π θ = 1 ∧ blindValue π S = 1 / Fintype.card A ∧
    ∃ g : O → A, success π S P (fun o a => if a = g o then 1 else 0) =
      revelation (fun a o => P (f a) o) * (1 / Fintype.card A) := by
  intro π S
  have hcol : ∀ a, ∑ θ, π θ * S θ a = 1 / Fintype.card A := fun a => by
    simp only [π, S, mul_ite, mul_one, mul_zero]
    rw [sum_ite_eq']
    simp
  refine ⟨?_, ?_, ?_⟩
  · have hs : ∑ θ, π θ = ∑ θ ∈ univ.image f, (1 / Fintype.card A : ℝ) := by
      rw [← sum_filter]
      refine sum_congr ?_ fun _ _ => rfl
      ext θ
      simp
    rw [hs, sum_image (fun a _ b _ h => hf h), sum_const, card_univ, nsmul_eq_mul]
    have : (0 : ℝ) < Fintype.card A := Nat.cast_pos.mpr Fintype.card_pos
    field_simp
  · unfold blindValue
    simp_rw [hcol]
    exact sup'_const _ _
  · choose g hg using fun o => colMax_exists (fun a o => P (f a) o) o
    refine ⟨g, ?_⟩
    rw [success_det, revelation, sum_mul]
    have : ∀ θ, π θ * ∑ o, P θ o * S θ (g o) =
        ∑ o, if θ = f (g o) then P θ o * (1 / Fintype.card A) else 0 := fun θ => by
      rw [mul_sum]
      refine sum_congr rfl fun o _ => ?_
      simp only [π, S]
      by_cases h : θ = f (g o)
      · subst h; simp [mul_comm]
      · simp [h]
    simp_rw [this]
    rw [sum_comm]
    refine sum_congr rfl fun o _ => ?_
    rw [sum_ite_eq']
    simp only [mem_univ, ite_true]
    rw [hg o]

end KAction

/-- **Binary goals and total variation.** For two probability vectors,
`Σ_o max(p o, q o) = 1 + TV(p, q)`, `TV = ½ Σ |p - q|`; so with two actions the gain factor is
at most `1 + max_{θ,θ'} TV(P_θ, P_θ')`. -/
theorem revelation_two_rows {O : Type*} [Fintype O] (p q : O → ℝ) (hp : ∑ o, p o = 1)
    (hq : ∑ o, q o = 1) :
    revelation (fun b : Bool => if b then p else q) = 1 + (∑ o, |p o - q o|) / 2 := by
  have hc : ∀ o, colMax (fun b : Bool => if b then p else q) o = max (p o) (q o) := fun o => by
    apply le_antisymm
    · refine sup'_le _ _ fun b _ => ?_
      cases b
      · exact le_max_right _ _
      · exact le_max_left _ _
    · exact max_le (le_colMax (fun b : Bool => if b then p else q) true o)
        (le_colMax (fun b : Bool => if b then p else q) false o)
  have hm : ∀ o, max (p o) (q o) = (p o + q o + |p o - q o|) / 2 := fun o => by
    rcases le_total (p o) (q o) with h | h
    · rw [max_eq_right h, abs_of_nonpos (by linarith)]; ring
    · rw [max_eq_left h, abs_of_nonneg (by linarith)]; ring
  simp only [revelation, hc, hm]
  rw [← sum_div, sum_add_distrib, sum_add_distrib, hp, hq]
  ring

/-! ## The goal-uniform characterisation -/

section Characterisation

variable {Θ O : Type*} [Fintype Θ] [Fintype O] [Nonempty Θ] [DecidableEq Θ]

/-- **`Λ` is the largest gain factor over all priors, goals and policies** (action set `Θ`;
by T1 the upper bound holds for every action set). -/
theorem revelation_isGreatest (P : Θ → O → ℝ) (hP : ∀ θ o, 0 ≤ P θ o) :
    IsGreatest {r : ℝ | ∃ (π : Θ → ℝ) (S : Θ → Θ → ℝ) (Q : O → Θ → ℝ),
      (∀ θ, 0 ≤ π θ) ∧ (∀ θ a, 0 ≤ S θ a) ∧ (∀ o a, 0 ≤ Q o a) ∧ (∀ o, ∑ a, Q o a = 1) ∧
      0 < blindValue π S ∧ r = success π S P Q / blindValue π S} (revelation P) := by
  refine ⟨?_, ?_⟩
  · obtain ⟨g, hg⟩ := bayesValue_attained (unifPrior Θ) (idGain Θ) P
    have hb : blindValue (unifPrior Θ) (idGain Θ) = 1 / Fintype.card Θ := blindValue_unif_id
    have hpos : 0 < blindValue (unifPrior Θ) (idGain Θ) := by
      rw [hb]; exact div_pos one_pos (Nat.cast_pos.mpr Fintype.card_pos)
    refine ⟨unifPrior Θ, idGain Θ, fun o a => if a = g o then 1 else 0,
      fun θ => by simp [unifPrior], fun θ a => by unfold idGain; split_ifs <;> norm_num,
      fun o a => by dsimp only; split_ifs <;> norm_num, fun o => by simp, hpos, ?_⟩
    rw [hg, ml_attains P hP, mul_div_cancel_right₀ _ hpos.ne']
  · rintro r ⟨π, S, Q, hπ, hS, hQ, hQ1, hpos, rfl⟩
    rw [div_le_iff₀ hpos]
    exact experience_theorem π S P Q hπ hS hP hQ hQ1

/-- **Every full-support prior admits a goal that attains `Λ`.** With `m = min_θ π θ` and the
weighted identification goal `S θ a = (m / π θ) · [a = θ] ∈ [0,1]`, the blind value is `m` and
the maximum-likelihood policy has success `Λ(P) · m`. -/
theorem prior_uniform_attains (π : Θ → ℝ) (hπ : ∀ θ, 0 < π θ) (P : Θ → O → ℝ) :
    let m := univ.inf' univ_nonempty π
    let S : Θ → Θ → ℝ := fun θ a => if a = θ then m / π θ else 0
    (∀ θ a, 0 ≤ S θ a ∧ S θ a ≤ 1) ∧ blindValue π S = m ∧
    ∃ g : O → Θ, success π S P (fun o a => if a = g o then 1 else 0) = revelation P * m := by
  intro m S
  have hm : 0 < m := by
    obtain ⟨θ, _, h⟩ := exists_mem_eq_inf' (univ_nonempty (α := Θ)) π
    change 0 < univ.inf' univ_nonempty π
    rw [h]; exact hπ θ
  have hle : ∀ θ, m ≤ π θ := fun θ => inf'_le _ (mem_univ θ)
  have hcol : ∀ a, ∑ θ, π θ * S θ a = m := fun a => by
    simp only [S]
    rw [sum_eq_single a (fun θ _ h => by simp [Ne.symm h]) (by simp)]
    simp only [ite_true]
    field_simp [(hπ a).ne']
  refine ⟨fun θ a => ?_, ?_, ?_⟩
  · simp only [S]
    split_ifs
    · exact ⟨div_nonneg hm.le (hπ θ).le, (div_le_one (hπ θ)).mpr (hle θ)⟩
    · exact ⟨le_refl 0, zero_le_one⟩
  · unfold blindValue
    simp_rw [hcol]
    exact sup'_const _ _
  · choose g hg using fun o => colMax_exists P o
    refine ⟨g, ?_⟩
    rw [success_det, revelation, sum_mul]
    have : ∀ θ, π θ * ∑ o, P θ o * S θ (g o) =
        ∑ o, if g o = θ then P θ o * m else 0 := fun θ => by
      rw [mul_sum]
      refine sum_congr rfl fun o _ => ?_
      simp only [S]
      by_cases h : g o = θ
      · simp only [h, ite_true]; field_simp [(hπ θ).ne']
      · simp [h]
    simp_rw [this]
    rw [sum_comm]
    refine sum_congr rfl fun o _ => ?_
    rw [sum_ite_eq]
    simp only [mem_univ, ite_true]
    rw [hg o]

end Characterisation

/-! ## The counterexample: Shannon capacity satisfies the axioms but is not `R` -/

section Counterexample

/-- Mutual information `I(π, P)` in nats (Lean's `log 0 = 0` and `x / 0 = 0` implement the
usual `0 log 0 = 0` conventions). -/
noncomputable def mutualInfo {Θ O : Type*} [Fintype Θ] [Fintype O] (π : Θ → ℝ)
    (P : Θ → O → ℝ) : ℝ :=
  ∑ θ, ∑ o, π θ * P θ o * Real.log (P θ o / ∑ θ', π θ' * P θ' o)

/-- **The fogged shot** (binary erasure channel): the world is "ship" / "water" (`true` /
`false`); the splash is seen with probability `β` (outcome `some θ`: hit or miss) and otherwise
the outcome is `none` (unseen). -/
noncomputable def bec (β : ℝ) : Bool → Option Bool → ℝ := fun θ o =>
  match o with
  | none => 1 - β
  | some b => if b = θ then β else 0

theorem revelation_bec {β : ℝ} (h0 : 0 ≤ β) : revelation (bec β) = 1 + β := by
  have hn : colMax (bec β) none = 1 - β := by
    apply le_antisymm (sup'_le _ _ fun θ _ => le_refl _) (le_colMax (bec β) true none)
  have hs : ∀ b, colMax (bec β) (some b) = β := fun b => by
    apply le_antisymm
    · exact sup'_le _ _ fun θ _ => by simp only [bec]; split_ifs <;> linarith
    · have := le_colMax (bec β) b (some b)
      simpa [bec] using this
  simp only [revelation, Fintype.sum_option, hn, hs, Fintype.sum_bool]
  ring

/-- Mutual information of the fogged shot: `I(π, BEC_β) = β · h(π true)` (nats). -/
theorem mutualInfo_bec {β : ℝ} (hβ0 : β ≠ 0) (hβ1 : β ≠ 1) (π : Bool → ℝ)
    (hπ1 : π true + π false = 1) :
    mutualInfo π (bec β) = β * Real.binEntropy (π true) := by
  have hf : π false = 1 - π true := by linarith
  have h1β : (1 : ℝ) - β ≠ 0 := sub_ne_zero.mpr (Ne.symm hβ1)
  have hden : ∀ p : ℝ, β / (p * β) = p⁻¹ := fun p => by
    rw [mul_comm, ← div_div, div_self hβ0, one_div]
  simp only [mutualInfo, bec, Fintype.sum_bool, Fintype.sum_option]
  simp only [ite_true, Bool.true_eq_false, Bool.false_eq_true, ite_false, mul_zero,
    add_zero, zero_add, zero_div, Real.log_zero]
  have hnone : (1 - β) / (π true * (1 - β) + π false * (1 - β)) = 1 := by
    rw [← add_mul, hπ1, one_mul, div_self h1β]
  rw [hnone, Real.log_one, hden, hden, hf, Real.binEntropy]
  ring

/-- **The counterexample.** For the fogged shot with `0 < β < 1`, every prior gives at most
`β` Shannon bits, while the revealable information is `log₂(1 + β) > β` bits.  Hence Shannon
capacity `C₁ = sup_π I ≤ β < R`. -/
theorem bec_shannon_lt_R {β : ℝ} (hβ0 : 0 < β) (hβ1 : β < 1) :
    (∀ π : Bool → ℝ, π true + π false = 1 → mutualInfo π (bec β) / Real.log 2 ≤ β) ∧
    β < Real.logb 2 (revelation (bec β)) := by
  have hl2 : 0 < Real.log 2 := Real.log_pos (by norm_num)
  refine ⟨fun π hπ => ?_, ?_⟩
  · rw [mutualInfo_bec hβ0.ne' hβ1.ne π hπ, div_le_iff₀ hl2]
    exact mul_le_mul_of_nonneg_left Real.binEntropy_le_log_two hβ0.le
  · rw [revelation_bec hβ0.le, Real.logb, lt_div_iff₀ hl2]
    -- strict concavity of `log` between `1` and `2` at weight `β`
    have h := strictConcaveOn_log_Ioi.2 (Set.mem_Ioi.mpr one_pos)
      (Set.mem_Ioi.mpr (by norm_num : (0 : ℝ) < 2)) (by norm_num : (1 : ℝ) ≠ 2)
      (by linarith : 0 < 1 - β) hβ0 (by ring)
    simp only [smul_eq_mul, Real.log_one, mul_zero, zero_add, mul_one] at h
    have : (1 - β) + β * 2 = 1 + β := by ring
    rw [this] at h
    linarith

/-- **Normalisation agrees.** On the noiseless yes/no question, the uniform prior gives
mutual information `log 2` nats (1 bit), every prior gives at most 1 bit, and `R = 1` bit. -/
theorem noiseless_shannon_eq_R :
    mutualInfo (fun _ : Bool => (1 : ℝ) / 2) idBool = Real.log 2 ∧
    (∀ π : Bool → ℝ, π true + π false = 1 → mutualInfo π idBool ≤ Real.log 2) ∧
    Real.logb 2 (revelation idBool) = 1 := by
  have key : ∀ π : Bool → ℝ, π true + π false = 1 →
      mutualInfo π idBool = Real.binEntropy (π true) := fun π hπ => by
    have hf : π false = 1 - π true := by linarith
    simp only [mutualInfo, idBool, Fintype.sum_bool]
    simp only [ite_true, Bool.true_eq_false, Bool.false_eq_true, ite_false, mul_zero,
      add_zero, zero_add, mul_one, zero_div, Real.log_zero, one_div]
    rw [hf, Real.binEntropy]
  refine ⟨?_, fun π hπ => by rw [key π hπ]; exact Real.binEntropy_le_log_two, ?_⟩
  · rw [key _ (by norm_num)]
    rw [show ((1 : ℝ) / 2) = 2⁻¹ by norm_num, Real.binEntropy_two_inv]
  · rw [revelation_id_bool]; simp

end Counterexample

end MTI
