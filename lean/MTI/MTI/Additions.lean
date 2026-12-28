import MTI.Guessing

/-!
# Additions: certificates and sharper corollaries

* `control_le_revelation_log'`: the log form of T1 under the single hypothesis `0 < s`
  (positivity of `s₀` is derived from T1);
* `certificate_pre`: the certificate lemma with the outside input *first* (training data,
  memorised answers), may steer the experiments: `s ≤ Λ(P') · max_{o'} Λ(P(·|·,o')) · s₀`;
* `chain_rule_rounds'`: the `n`-round chain rule with `0 ≤ B t` instead of `[Nonempty O]`;
* `consistent_attains_solved`: Prop. "consistent agents convert perfectly" end-to-end for a
  guessing game (padded consistent final guess ⇒ number solved = number of histories).

The first four statements were suggested during review (as compiled probe code) and are
adapted here.
-/

open Finset

namespace MTI

section LogForm

variable {Θ A O : Type*} [Fintype Θ] [Fintype A] [Fintype O] [Nonempty Θ] [Nonempty A]

/-- **T1, log form, paper hypotheses.** Whenever `s > 0`: `log s - log s₀ ≤ log Λ(P)`. -/
theorem control_le_revelation_log' (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ)
    (Q : O → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1) (hs : 0 < success π S P Q) :
    Real.log (success π S P Q) - Real.log (blindValue π S) ≤ Real.log (revelation P) := by
  have h := experience_theorem π S P Q hπ hS hP hQ hQ1
  have hΛ0 := revelation_nonneg hP
  have hs0' := blindValue_nonneg hπ hS
  have hs₀ : 0 < blindValue π S := by
    rcases lt_or_eq_of_le hs0' with h' | h'
    · exact h'
    · rw [← h'] at h; linarith
  exact control_le_revelation_log π S P Q hπ hS hP hQ hQ1 hs hs₀

end LogForm

section CertificatePre

variable {Θ A O O' : Type*} [Fintype Θ] [Fintype A] [Fintype O] [Fintype O']
  [Nonempty Θ] [Nonempty A]

/-- **Certificate lemma, outside input first.** The outside input `o' ∼ P'(·|θ)` arrives first
and may change the modelled experiments `P(·|θ, o')`.  If every modelled channel has
`Λ(P(·|·,o')) ≤ Bm` and the success exceeds `B · Bm · s₀`, then `Λ(P') > B`. -/
theorem certificate_pre (π : Θ → ℝ) (S : Θ → A → ℝ) (P' : Θ → O' → ℝ)
    (P : Θ → O' → O → ℝ) (Q : O' × O → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a)
    (hP' : ∀ θ o', 0 ≤ P' θ o') (hP : ∀ θ o' o, 0 ≤ P θ o' o)
    (hQ : ∀ x a, 0 ≤ Q x a) (hQ1 : ∀ x, ∑ a, Q x a = 1) (Bm B : ℝ) (hBm : 0 ≤ Bm)
    (hPB : ∀ o', revelation (fun θ o => P θ o' o) ≤ Bm)
    (h : B * Bm * blindValue π S < success π S (adaptive2 P' P) Q) :
    B < revelation P' := by
  by_contra hc
  push Not at hc
  have h1 := experience_theorem π S (adaptive2 P' P) Q hπ hS
    (fun θ x => mul_nonneg (hP' θ x.1) (hP θ x.1 x.2)) hQ hQ1
  have h2 := chain_rule_bound P' P hP' hP Bm hPB
  have h3 : revelation P' * Bm ≤ B * Bm := mul_le_mul_of_nonneg_right hc hBm
  have h4 := mul_le_mul_of_nonneg_right (h2.trans h3) (blindValue_nonneg hπ hS)
  linarith

end CertificatePre

section Rounds

variable {Θ O : Type*} [Fintype Θ] [Nonempty Θ] [Fintype O]

/-- **T3, `n` rounds, without `[Nonempty O]`:** nonnegative per-round bounds suffice. -/
theorem chain_rule_rounds' (step : (t : ℕ) → Θ → (Fin t → O) → O → ℝ)
    (hs : ∀ t θ h o, 0 ≤ step t θ h o) (B : ℕ → ℝ) (hB0 : ∀ t, 0 ≤ B t)
    (hB : ∀ t (h : Fin t → O), revelation (fun θ o => step t θ h o) ≤ B t) :
    ∀ n, revelation (adaptiveKernel step n) ≤ ∏ t ∈ range n, B t
  | 0 => by simp [revelation, colMax, adaptiveKernel]
  | n + 1 => by
      rw [revelation_adaptiveKernel_succ, prod_range_succ]
      calc revelation (adaptive2 (adaptiveKernel step n) (step n))
          ≤ revelation (adaptiveKernel step n) * B n :=
            chain_rule_bound _ _ (adaptiveKernel_nonneg step hs n) (hs n) _ (hB n)
        _ ≤ (∏ t ∈ range n, B t) * B n :=
            mul_le_mul_of_nonneg_right (chain_rule_rounds' step hs B hB0 hB n) (hB0 n)

end Rounds

section Consistent

open Classical in
/-- **Consistent agents convert perfectly, end to end.** In a deterministic guessing game, if
the padded final guess after every occurring history names an answer consistent with that
history, then the number of answers solved within `t+1` guesses equals the number of distinct
`t`-round histories (so the success probability is exactly `Λ_t / |Θ|`). -/
theorem consistent_attains_solved {Θ G Pat : Type*} [Fintype Θ] [Nonempty Θ] [Fintype Pat]
    [DecidableEq Pat] (fb : G → Θ → Pat) (guess : (t : ℕ) → (Fin t → Pat) → G)
    (w : Θ → G) (allGreen : Pat) (hG : ∀ g θ, fb g θ = allGreen ↔ g = w θ)
    (hw : Function.Injective w) (t : ℕ)
    (hq : ∀ θ, ∃ θ', hist fb guess t θ' = hist fb guess t θ ∧
      padded guess allGreen t (hist fb guess t θ) = w θ') :
    (univ.filter fun θ => solvedWithin fb guess w t θ).card =
      (univ.image (hist fb guess t)).card := by
  have h := consistent_attains (w := w) (e := hist fb guess t)
    (q := padded guess allGreen t) hw hq
  rw [← h]; congr 1; ext θ; simp [solvedWithin_iff fb guess w allGreen hG]

end Consistent


section InputOutputSharp

variable {Θ O A Y : Type*} [Fintype Θ] [Fintype O] [Fintype A] [Fintype Y]
  [Nonempty Θ] [Nonempty A]
omit [Fintype Y] in
/-- **Input–output corollary, per-goal form.** T1 applied to each goal `g` (gain `W θ a g`,
blind value `max_a W̄_π(g|a)`) and summed over `G`:
`Σ_{g∈G} Pr[success | g] ≤ Λ(P) · Σ_{g∈G} max_a W̄_π(g|a)`. -/
theorem input_output_sharp (π : Θ → ℝ) (P : Θ → O → ℝ) (W : Θ → A → Y → ℝ)
    (Q : O → Y → A → ℝ) (G : Finset Y) (hπ : ∀ θ, 0 ≤ π θ) (hP : ∀ θ o, 0 ≤ P θ o)
    (hW : ∀ θ a y, 0 ≤ W θ a y) (hQ : ∀ o y a, 0 ≤ Q o y a) (hQ1 : ∀ o y, ∑ a, Q o y a = 1) :
    ∑ g ∈ G, ∑ θ, π θ * ∑ o, P θ o * ∑ a, Q o g a * W θ a g ≤
      revelation P * ∑ g ∈ G, rowMax (avgWorld π W) g := by
  rw [mul_sum]
  refine sum_le_sum fun g _ => ?_
  have h := experience_theorem π (fun θ a => W θ a g) P (fun o a => Q o g a) hπ
    (fun θ a => hW θ a g) hP (fun o a => hQ o g a) (fun o => hQ1 o g)
  have hb : blindValue π (fun θ a => W θ a g) = rowMax (avgWorld π W) g := rfl
  unfold success at h
  rwa [hb] at h

end InputOutputSharp

end MTI
