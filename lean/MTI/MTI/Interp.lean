import MTI.Theory
import MTI.Extensions

/-!
# Interpretation versus decision (theory/interpretation.md)

The pipeline is world `θ` → experiments → history `h` → belief `q h` (interpretation) →
action (decision).  For finite types we work with the *joint weights* `J h θ = π θ · P(h | θ)`,
so that `J h` is the unnormalised Bayes posterior after history `h`.

* `bv J S`      — Bayes value `Σ_h max_a Σ_θ J h θ S θ a` (= `s*(S, P_τ)`);
* `sqv J S aq`  — value of the belief-optimal actions `aq h` (= `s_q`);
* `sav J S Q`   — value of the agent's (randomised) policy `Q` (= `s`).

Main statements:
* `interp_identity`: `Γ = Γ*_K − L_acq − L_int − L_dec` (natural logs; bits differ by a
  constant factor) with `L_acq, L_int ≥ 0` and `L_int + L_dec ≥ 0`.  An identity.
* `sqv_le_bv`, `sav_le_bv`, `sav_consistent`, `sav_eq_success`: the order
  `s ≤ s*`, `s_q ≤ s*`, and `s = s_q` for a belief-consistent agent.
* `hilbert_bound`: if `p ≤ c₁ q` and `q ≤ c₂ p` pointwise (so `log c₁ c₂` bounds the Hilbert
  projective metric `D_∞(p‖q) + D_∞(q‖p)`), every action's posterior value is at most
  `c₁ c₂` times that of the belief-optimal action: for every goal,
  `L_int ≤ D_∞(p‖q) + D_∞(q‖p)` and the agent's decision gain over `aq` is bounded the same way.
* `goal_bound`: the goal-dependent version (ratios of action values only).
* `interp_bound_avg`, `agent_gain_avg`: the history-averaged forms.
* `hilbert_tight`: a two-action goal attains `c₁ c₂ = (p θ₁ / q θ₁)(q θ₂ / p θ₂)` exactly.
* `wrong_prior_ratio`: right likelihood, wrong prior ⇒ posterior ratio bounds equal prior ones.
* `regret_bregman`: additive interpretation regret is the Bregman divergence of the Bayes value
  `G(w) = max_a val w S a` at the belief, with subgradient `S(·, a_q)` (encoded, not assumed).
-/

open Finset

set_option linter.unusedSectionVars false

namespace MTI.Interp

variable {Θ A H : Type*} [Fintype Θ] [Fintype A] [Fintype H]

/-- Expected gain of action `a` under (possibly unnormalised) weights `w`. -/
def val (w : Θ → ℝ) (S : Θ → A → ℝ) (a : A) : ℝ := ∑ θ, w θ * S θ a

/-- Bayes value `Σ_h max_a val (J h) S a`. -/
noncomputable def bv [Nonempty A] (J : H → Θ → ℝ) (S : Θ → A → ℝ) : ℝ :=
  ∑ h, univ.sup' univ_nonempty (fun a => val (J h) S a)

/-- Value of playing the belief-optimal action `aq h` after each history. -/
def sqv (J : H → Θ → ℝ) (S : Θ → A → ℝ) (aq : H → A) : ℝ := ∑ h, val (J h) S (aq h)

/-- Value of a randomised agent policy `Q h a`. -/
def sav (J : H → Θ → ℝ) (S : Θ → A → ℝ) (Q : H → A → ℝ) : ℝ :=
  ∑ h, ∑ a, Q h a * val (J h) S a

lemma val_le_sup [Nonempty A] (w : Θ → ℝ) (S : Θ → A → ℝ) (a : A) :
    val w S a ≤ univ.sup' univ_nonempty (fun a => val w S a) :=
  le_sup' (fun a => val w S a) (mem_univ a)

/-- `s_q ≤ s*`: interpretation loss is nonnegative. -/
theorem sqv_le_bv [Nonempty A] (J : H → Θ → ℝ) (S : Θ → A → ℝ) (aq : H → A) :
    sqv J S aq ≤ bv J S :=
  sum_le_sum fun h _ => val_le_sup (J h) S (aq h)

/-- `s ≤ s*` for every randomised policy: conversion loss `L_int + L_dec` is nonnegative. -/
theorem sav_le_bv [Nonempty A] (J : H → Θ → ℝ) (S : Θ → A → ℝ) (Q : H → A → ℝ)
    (hQ : ∀ h a, 0 ≤ Q h a) (hQ1 : ∀ h, ∑ a, Q h a = 1) : sav J S Q ≤ bv J S := by
  refine sum_le_sum fun h _ => ?_
  calc ∑ a, Q h a * val (J h) S a
      ≤ ∑ a, Q h a * univ.sup' univ_nonempty (fun a => val (J h) S a) :=
        sum_le_sum fun a _ => mul_le_mul_of_nonneg_left (val_le_sup _ S a) (hQ h a)
    _ = univ.sup' univ_nonempty (fun a => val (J h) S a) := by rw [← sum_mul, hQ1 h, one_mul]

/-- A belief-consistent agent (plays `aq h`) has `s = s_q`, i.e. zero decision loss. -/
theorem sav_consistent [DecidableEq A] (J : H → Θ → ℝ) (S : Θ → A → ℝ) (aq : H → A) :
    sav J S (fun h a => if a = aq h then 1 else 0) = sqv J S aq := by
  unfold sav sqv
  refine sum_congr rfl fun h _ => ?_
  simp [ite_mul]

/-- With joint weights `J h θ = π θ P θ h`, the agent value is P1's success `s(P,Q)`. -/
theorem sav_eq_success (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → H → ℝ) (Q : H → A → ℝ) :
    sav (fun h θ => π θ * P θ h) S Q = success π S P Q := by
  unfold sav val success
  simp_rw [mul_sum]
  conv_rhs => rw [sum_comm]
  refine sum_congr rfl fun h _ => ?_
  rw [sum_comm]
  refine sum_congr rfl fun θ _ => sum_congr rfl fun a _ => ?_
  ring

/-- **Telescoping identity.**  With `0 < s`, `0 < s_q`, `s_q ≤ s* ≤ s*_K`, `s ≤ s*`, `s₀ > 0`:
`log(s/s₀) = log(s*_K/s₀) − log(s*_K/s*) − log(s*/s_q) − log(s_q/s)`, i.e.
`Γ = Γ*_K − L_acq − L_int − L_dec`, with `L_acq ≥ 0`, `L_int ≥ 0` and `L_int + L_dec ≥ 0`
(`L_dec` alone can be negative).  An identity of ratio-of-expectations quantities. -/
theorem interp_identity (s s_q s_star s_K s₀ : ℝ) (hs : 0 < s) (hq : 0 < s_q)
    (h1 : s_q ≤ s_star) (h2 : s_star ≤ s_K) (h3 : s ≤ s_star) (h0 : 0 < s₀) :
    Real.log (s / s₀) = Real.log (s_K / s₀) - Real.log (s_K / s_star)
        - Real.log (s_star / s_q) - Real.log (s_q / s) ∧
    0 ≤ Real.log (s_K / s_star) ∧ 0 ≤ Real.log (s_star / s_q) ∧
    0 ≤ Real.log (s_star / s_q) + Real.log (s_q / s) := by
  have hst : 0 < s_star := hq.trans_le h1
  have hK : 0 < s_K := hst.trans_le h2
  refine ⟨?_, Real.log_nonneg ((one_le_div hst).mpr h2), Real.log_nonneg ((one_le_div hq).mpr h1),
    ?_⟩
  · rw [Real.log_div hs.ne' h0.ne', Real.log_div hK.ne' h0.ne', Real.log_div hK.ne' hst.ne',
      Real.log_div hst.ne' hq.ne', Real.log_div hq.ne' hs.ne']
    ring
  · rw [Real.log_div hst.ne' hq.ne', Real.log_div hq.ne' hs.ne']
    have := Real.log_le_log hs h3
    linarith

omit [Fintype A] in
/-- **Goal-dependent interpretation bound.**  If the posterior value of the posterior-optimal
action `ap` is at most `c₁` times its belief value, and the belief value of the belief-optimal
action `aq` is at most `c₂` times its posterior value, then `max_a val p ≤ c₁ c₂ val p aq`. -/
theorem goal_bound (p q : Θ → ℝ) (S : Θ → A → ℝ) (aq ap : A) (c₁ c₂ : ℝ) (hc₁ : 0 ≤ c₁)
    (hp : val p S ap ≤ c₁ * val q S ap) (hq : val q S aq ≤ c₂ * val p S aq)
    (haq : val q S ap ≤ val q S aq) :
    val p S ap ≤ c₁ * c₂ * val p S aq :=
  calc val p S ap ≤ c₁ * val q S ap := hp
    _ ≤ c₁ * val q S aq := mul_le_mul_of_nonneg_left haq hc₁
    _ ≤ c₁ * (c₂ * val p S aq) := mul_le_mul_of_nonneg_left hq hc₁
    _ = c₁ * c₂ * val p S aq := by ring

omit [Fintype A] in
lemma val_le_mul (p q : Θ → ℝ) (S : Θ → A → ℝ) (c : ℝ) (hS : ∀ θ a, 0 ≤ S θ a)
    (h : ∀ θ, p θ ≤ c * q θ) (a : A) : val p S a ≤ c * val q S a := by
  unfold val
  rw [mul_sum]
  exact sum_le_sum fun θ _ => by
    rw [← mul_assoc]; exact mul_le_mul_of_nonneg_right (h θ) (hS θ a)

omit [Fintype A] in
/-- **Hilbert-metric (two-sided `D_∞`) bound.**  If `p ≤ c₁ q` and `q ≤ c₂ p` pointwise and `aq`
maximises the belief value, then for every action `a`, `val p S a ≤ c₁ c₂ val p S aq`.
With `c₁ = 2^{D_∞(p‖q)}`, `c₂ = 2^{D_∞(q‖p)}` this is `L_int ≤ D_∞(p‖q) + D_∞(q‖p)` for every
nonnegative goal (take `a` posterior-optimal), and it also bounds the decision *gain* of any
action over `aq`. -/
theorem hilbert_bound (p q : Θ → ℝ) (S : Θ → A → ℝ) (hS : ∀ θ a, 0 ≤ S θ a) (c₁ c₂ : ℝ)
    (hc₁ : 0 ≤ c₁) (hp : ∀ θ, p θ ≤ c₁ * q θ) (hq : ∀ θ, q θ ≤ c₂ * p θ) (aq : A)
    (haq : ∀ a, val q S a ≤ val q S aq) (a : A) :
    val p S a ≤ c₁ * c₂ * val p S aq :=
  goal_bound p q S aq a c₁ c₂ hc₁ (val_le_mul p q S c₁ hS hp a) (val_le_mul q p S c₂ hS hq aq)
    (haq a)

/-- **History-averaged bound.**  If after every history the ratio bounds hold with
`c₁ h · c₂ h ≤ C`, then `s* ≤ C · s_q`, i.e. `L_int ≤ log C ≤ max_h d_H(p_h, q_h)`. -/
theorem interp_bound_avg [Nonempty A] (J q : H → Θ → ℝ) (S : Θ → A → ℝ) (hS : ∀ θ a, 0 ≤ S θ a)
    (hJ : ∀ h θ, 0 ≤ J h θ) (c₁ c₂ : H → ℝ) (C : ℝ) (hc₁ : ∀ h, 0 ≤ c₁ h)
    (hp : ∀ h θ, J h θ ≤ c₁ h * q h θ) (hq : ∀ h θ, q h θ ≤ c₂ h * J h θ)
    (hC : ∀ h, c₁ h * c₂ h ≤ C) (aq : H → A) (haq : ∀ h a, val (q h) S a ≤ val (q h) S (aq h)) :
    bv J S ≤ C * sqv J S aq := by
  unfold bv sqv
  rw [mul_sum]
  refine sum_le_sum fun h _ => ?_
  have hv : 0 ≤ val (J h) S (aq h) := sum_nonneg fun θ _ => mul_nonneg (hJ h θ) (hS θ _)
  refine sup'_le _ _ fun a _ => ?_
  calc val (J h) S a ≤ c₁ h * c₂ h * val (J h) S (aq h) :=
        hilbert_bound (J h) (q h) S hS (c₁ h) (c₂ h) (hc₁ h) (hp h) (hq h) (aq h) (haq h) a
    _ ≤ C * val (J h) S (aq h) := mul_le_mul_of_nonneg_right (hC h) hv

/-- The agent's decision gain over the belief-optimal actions is bounded by the same constant:
`s ≤ C · s_q`, i.e. `L_dec ≥ −log C`. -/
theorem agent_gain_avg (J q : H → Θ → ℝ) (S : Θ → A → ℝ) (hS : ∀ θ a, 0 ≤ S θ a)
    (hJ : ∀ h θ, 0 ≤ J h θ) (c₁ c₂ : H → ℝ) (C : ℝ) (hc₁ : ∀ h, 0 ≤ c₁ h)
    (hp : ∀ h θ, J h θ ≤ c₁ h * q h θ) (hq : ∀ h θ, q h θ ≤ c₂ h * J h θ)
    (hC : ∀ h, c₁ h * c₂ h ≤ C) (aq : H → A) (haq : ∀ h a, val (q h) S a ≤ val (q h) S (aq h))
    (Q : H → A → ℝ) (hQ : ∀ h a, 0 ≤ Q h a) (hQ1 : ∀ h, ∑ a, Q h a = 1) :
    sav J S Q ≤ C * sqv J S aq := by
  unfold sav sqv
  rw [mul_sum]
  refine sum_le_sum fun h _ => ?_
  have hv : 0 ≤ val (J h) S (aq h) := sum_nonneg fun θ _ => mul_nonneg (hJ h θ) (hS θ _)
  calc ∑ a, Q h a * val (J h) S a ≤ ∑ a, Q h a * (C * val (J h) S (aq h)) :=
        sum_le_sum fun a _ => mul_le_mul_of_nonneg_left
          ((hilbert_bound (J h) (q h) S hS (c₁ h) (c₂ h) (hc₁ h) (hp h) (hq h) (aq h) (haq h)
            a).trans (mul_le_mul_of_nonneg_right (hC h) hv)) (hQ h a)
    _ = C * val (J h) S (aq h) := by rw [← sum_mul, hQ1 h, one_mul]

/-- **Tightness.**  For worlds `θ₁, θ₂`, the two-action goal
`S θ true = [θ = θ₁] q θ₂`, `S θ false = [θ = θ₂] q θ₁` makes the belief indifferent
(so `false` is belief-optimal), and the posterior-value ratio of `true` over `false` is exactly
`(p θ₁ / q θ₁)(q θ₂ / p θ₂)`; at the maximising/minimising ratio worlds this is
`2^{D_∞(p‖q) + D_∞(q‖p)}`.  (Scaling by `max(q θ₁, q θ₂)⁻¹` gives gains in `[0,1]`.) -/
theorem hilbert_tight [DecidableEq Θ] (p q : Θ → ℝ) (θ₁ θ₂ : Θ)
    (hq1 : 0 < q θ₁) (hp2 : 0 < p θ₂) :
    let S : Θ → Bool → ℝ := fun θ b =>
      if b then (if θ = θ₁ then q θ₂ else 0) else (if θ = θ₂ then q θ₁ else 0)
    (∀ b, val q S b ≤ val q S false) ∧
    val p S true = (p θ₁ / q θ₁) * (q θ₂ / p θ₂) * val p S false := by
  intro S
  have vt : ∀ w : Θ → ℝ, val w S true = w θ₁ * q θ₂ := fun w => by
    simp [val, S, mul_ite]
  have vf : ∀ w : Θ → ℝ, val w S false = w θ₂ * q θ₁ := fun w => by
    simp [val, S, mul_ite]
  refine ⟨fun b => ?_, ?_⟩
  · cases b
    · exact le_refl _
    · rw [vt, vf, mul_comm]
  · rw [vt, vf]
    field_simp

omit [Fintype Θ] in
/-- **Wrong prior, right likelihood.**  If the agent updates a wrong prior `π'` with the
correct likelihood `L`, the posterior ratio bounds are those of the priors: Bayesian updating
does not increase the Hilbert distance, so `L_int ≤ D_∞(π‖π') + D_∞(π'‖π)` after every history
and for every goal (combine with `hilbert_bound`; normalisation constants cancel in `c₁ c₂`). -/
theorem wrong_prior_ratio (π π' L : Θ → ℝ) (hL : ∀ θ, 0 ≤ L θ) (c₁ c₂ : ℝ)
    (h1 : ∀ θ, π θ ≤ c₁ * π' θ) (h2 : ∀ θ, π' θ ≤ c₂ * π θ) :
    (∀ θ, π θ * L θ ≤ c₁ * (π' θ * L θ)) ∧ (∀ θ, π' θ * L θ ≤ c₂ * (π θ * L θ)) :=
  ⟨fun θ => by rw [← mul_assoc]; exact mul_le_mul_of_nonneg_right (h1 θ) (hL θ),
   fun θ => by rw [← mul_assoc]; exact mul_le_mul_of_nonneg_right (h2 θ) (hL θ)⟩

/-- Bayes value of a (possibly unnormalised) law: `G(w) = max_a val w S a`. -/
noncomputable def bayesG [Nonempty A] (w : Θ → ℝ) (S : Θ → A → ℝ) : ℝ :=
  univ.sup' univ_nonempty (fun a => val w S a)

/-- **Additive regret is a Bregman divergence** of the Bayes value `G(w) = max_a val w S a`.
If `aq` is belief-optimal (`val q S a ≤ val q S aq` for all `a`), then
(i) `G(q) = val q S aq`; (ii) the regret of `aq` under `p` is the Bregman divergence
`G(p) − val p aq = G(p) − G(q) − Σ_θ S θ aq (p θ − q θ)`; (iii) `S(·, aq)` is a subgradient of `G`
at `q`:
`Σ_θ S θ aq · r θ ≤ G(r)` for every `r`, with equality at `r = q`; (iv) the regret is nonnegative.
-/
theorem regret_bregman [Nonempty A] (p q : Θ → ℝ) (S : Θ → A → ℝ) (aq : A)
    (haq : ∀ a, val q S a ≤ val q S aq) :
    bayesG q S = val q S aq ∧
    bayesG p S - val p S aq = bayesG p S - bayesG q S - ∑ θ, S θ aq * (p θ - q θ) ∧
    (∀ r : Θ → ℝ, ∑ θ, S θ aq * r θ ≤ bayesG r S) ∧
    0 ≤ bayesG p S - val p S aq := by
  have hG : bayesG q S = val q S aq :=
    le_antisymm (sup'_le _ _ fun a _ => haq a) (le_sup' (fun a => val q S a) (mem_univ aq))
  have hsub : ∀ r : Θ → ℝ, ∑ θ, S θ aq * r θ = val r S aq := fun r => by
    unfold val; exact sum_congr rfl fun θ _ => by ring
  refine ⟨hG, ?_, fun r => ?_, ?_⟩
  · rw [hG]
    have : ∑ θ, S θ aq * (p θ - q θ) = val p S aq - val q S aq := by
      unfold val; rw [← sum_sub_distrib]; exact sum_congr rfl fun θ _ => by ring
    rw [this]; ring
  · rw [hsub r]; exact le_sup' (fun a => val r S a) (mem_univ aq)
  · have := le_sup' (fun a => val p S a) (mem_univ aq)
    unfold bayesG; linarith

end MTI.Interp
