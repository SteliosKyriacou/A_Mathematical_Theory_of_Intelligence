import Mathlib

/-!
# A Mathematical Theory of Intelligence — core theorems

All sets are finite types; all quantities are real numbers.  Probability kernels are
plain functions `Θ → O → ℝ` with explicit nonnegativity / normalisation hypotheses, and only
the hypotheses actually used by each proof are assumed (so the statements are slightly
*stronger* than in `THEORY.md`).
-/

open Finset

namespace MTI

section Defs

variable {Θ A O : Type*} [Fintype Θ] [Fintype A] [Fintype O]

/-- Success `s(P,Q) = Σ_θ π θ Σ_o P θ o Σ_a Q o a · S θ a`. -/
def success (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) (Q : O → A → ℝ) : ℝ :=
  ∑ θ, π θ * ∑ o, P θ o * ∑ a, Q o a * S θ a

/-- Blind value `s₀ = max_a Σ_θ π θ · S θ a`. -/
def blindValue [Nonempty A] (π : Θ → ℝ) (S : Θ → A → ℝ) : ℝ :=
  univ.sup' univ_nonempty (fun a => ∑ θ, π θ * S θ a)

/-- Column maximum `max_θ P θ o`. -/
def colMax [Nonempty Θ] (P : Θ → O → ℝ) (o : O) : ℝ :=
  univ.sup' univ_nonempty (fun θ => P θ o)

/-- Revelation factor `Λ(P) = Σ_o max_θ P θ o` (paper: `Λ(P) = 2^{R(P)}`; known in quantitative
information flow as the multiplicative Bayes capacity / exponential of maximal leakage, and in
universal coding as the Shtarkov sum). -/
def revelation [Nonempty Θ] (P : Θ → O → ℝ) : ℝ :=
  ∑ o, colMax P o

lemma le_colMax [Nonempty Θ] (P : Θ → O → ℝ) (θ : Θ) (o : O) : P θ o ≤ colMax P o :=
  le_sup' (fun θ => P θ o) (mem_univ θ)

lemma colMax_nonneg [Nonempty Θ] {P : Θ → O → ℝ} (hP : ∀ θ o, 0 ≤ P θ o) (o : O) :
    0 ≤ colMax P o :=
  (hP (Classical.arbitrary Θ) o).trans (le_colMax P _ o)

lemma revelation_nonneg [Nonempty Θ] {P : Θ → O → ℝ} (hP : ∀ θ o, 0 ≤ P θ o) :
    0 ≤ revelation P :=
  sum_nonneg fun o _ => colMax_nonneg hP o

lemma le_blindValue [Nonempty A] (π : Θ → ℝ) (S : Θ → A → ℝ) (a : A) :
    ∑ θ, π θ * S θ a ≤ blindValue π S :=
  le_sup' (fun a => ∑ θ, π θ * S θ a) (mem_univ a)

lemma blindValue_nonneg [Nonempty A] {π : Θ → ℝ} {S : Θ → A → ℝ}
    (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) : 0 ≤ blindValue π S :=
  (sum_nonneg fun θ _ => mul_nonneg (hπ θ) (hS θ (Classical.arbitrary A))).trans
    (le_blindValue π S _)

end Defs

/-! ## T1: the experience theorem `s ≤ Λ(P) · s₀` -/

section T1

variable {Θ A O : Type*} [Fintype Θ] [Fintype A] [Fintype O] [Nonempty Θ] [Nonempty A]

/-- **T1 (Experience theorem).** `s(P,Q) ≤ Λ(P) · s₀`.
Only `π ≥ 0`, `S ≥ 0`, `P ≥ 0`, `Q ≥ 0`, `Σ_a Q o a = 1` are needed
(no normalisation of `π` or `P`, no upper bound on `S`). -/
theorem experience_theorem (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) (Q : O → A → ℝ)
    (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    success π S P Q ≤ revelation P * blindValue π S := by
  -- rewrite `s = Σ_o Σ_a Q o a · Σ_θ π θ P θ o S θ a`
  have hs : success π S P Q = ∑ o, ∑ a, Q o a * ∑ θ, π θ * P θ o * S θ a := by
    unfold success
    simp_rw [mul_sum]
    rw [sum_comm]
    refine sum_congr rfl fun o _ => ?_
    rw [sum_comm]
    refine sum_congr rfl fun a _ => sum_congr rfl fun θ _ => by ring
  rw [hs, revelation, sum_mul]
  refine sum_le_sum fun o _ => ?_
  have key : ∀ a, ∑ θ, π θ * P θ o * S θ a ≤ colMax P o * blindValue π S := by
    intro a
    calc ∑ θ, π θ * P θ o * S θ a ≤ ∑ θ, colMax P o * (π θ * S θ a) := by
          refine sum_le_sum fun θ _ => ?_
          have : π θ * P θ o * S θ a = P θ o * (π θ * S θ a) := by ring
          rw [this]
          exact mul_le_mul_of_nonneg_right (le_colMax P θ o)
            (mul_nonneg (hπ θ) (hS θ a))
      _ = colMax P o * ∑ θ, π θ * S θ a := by rw [mul_sum]
      _ ≤ colMax P o * blindValue π S :=
          mul_le_mul_of_nonneg_left (le_blindValue π S a) (colMax_nonneg hP o)
  calc ∑ a, Q o a * ∑ θ, π θ * P θ o * S θ a
      ≤ ∑ a, Q o a * (colMax P o * blindValue π S) :=
        sum_le_sum fun a _ => mul_le_mul_of_nonneg_left (key a) (hQ o a)
    _ = colMax P o * blindValue π S := by rw [← sum_mul, hQ1 o, one_mul]

/-- `Λ(P) ≤ |O|` for a stochastic kernel. -/
theorem revelation_le_card (P : Θ → O → ℝ) (hP : ∀ θ o, 0 ≤ P θ o)
    (hP1 : ∀ θ, ∑ o, P θ o = 1) : revelation P ≤ Fintype.card O := by
  have h1 : ∀ o, colMax P o ≤ 1 := fun o =>
    sup'_le _ _ fun θ _ => (hP1 θ) ▸ single_le_sum (fun o _ => hP θ o) (mem_univ o)
  calc revelation P ≤ ∑ _o : O, (1 : ℝ) := sum_le_sum fun o _ => h1 o
    _ = Fintype.card O := by simp

/-- `1 ≤ Λ(P)` for a stochastic kernel (the remark `1 ≤ Λ` in THEORY.md). -/
theorem one_le_revelation (P : Θ → O → ℝ) (hP1 : ∀ θ, ∑ o, P θ o = 1) : 1 ≤ revelation P := by
  rw [← hP1 (Classical.arbitrary Θ)]
  exact sum_le_sum fun o _ => le_colMax P _ o

/-- **T1b (cardinality form).** `s(P,Q) ≤ |O| · s₀`. -/
theorem experience_theorem_card (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ)
    (Q : O → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hP1 : ∀ θ, ∑ o, P θ o = 1) (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    success π S P Q ≤ Fintype.card O * blindValue π S :=
  (experience_theorem π S P Q hπ hS hP hQ hQ1).trans
    (mul_le_mul_of_nonneg_right (revelation_le_card P hP hP1) (blindValue_nonneg hπ hS))

/-- Log form of T1: `log s - log s₀ ≤ log Λ(P)` (natural log; base 2 differs by a factor). -/
theorem control_le_revelation_log (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ)
    (Q : O → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1)
    (hs : 0 < success π S P Q) (hs₀ : 0 < blindValue π S) :
    Real.log (success π S P Q) - Real.log (blindValue π S) ≤ Real.log (revelation P) := by
  have h := experience_theorem π S P Q hπ hS hP hQ hQ1
  have hΛ : 0 < revelation P := by
    by_contra hc
    have : revelation P * blindValue π S ≤ 0 :=
      mul_nonpos_of_nonpos_of_nonneg (not_lt.mp hc) hs₀.le
    linarith
  rw [sub_le_iff_le_add, ← Real.log_mul hΛ.ne' hs₀.ne']
  exact Real.log_le_log hs h

end T1

/-! ## T2: tightness -/

section T2

variable (k : ℕ)

/-- The tight instance: `Θ = A = O = Fin (2^k)`, uniform prior, identity everything. -/
noncomputable def tPrior : Fin (2 ^ k) → ℝ := fun _ => 1 / (2 : ℝ) ^ k
def tGain : Fin (2 ^ k) → Fin (2 ^ k) → ℝ := fun θ a => if a = θ then 1 else 0
def tChan : Fin (2 ^ k) → Fin (2 ^ k) → ℝ := fun θ o => if o = θ then 1 else 0
def tPol : Fin (2 ^ k) → Fin (2 ^ k) → ℝ := fun o a => if a = o then 1 else 0

instance : NeZero (2 ^ k) := ⟨pow_ne_zero k two_ne_zero⟩

theorem tight_success : success (tPrior k) (tGain k) (tChan k) (tPol k) = 1 := by
  unfold success tPrior tGain tChan tPol
  simp only [mul_ite, mul_one, mul_zero, sum_ite_eq, mem_univ, ite_true, sum_ite_eq']
  simp [card_univ, Fintype.card_fin]

theorem tight_blindValue : blindValue (tPrior k) (tGain k) = 1 / (2 : ℝ) ^ k := by
  unfold blindValue
  have : (fun a => ∑ θ, tPrior k θ * tGain k θ a) = fun _ => 1 / (2 : ℝ) ^ k := by
    funext a
    simp [tPrior, tGain]
  rw [this]
  exact sup'_const _ _

theorem tight_revelation : revelation (tChan k) = (2 : ℝ) ^ k := by
  unfold revelation
  have : ∀ o, colMax (tChan k) o = 1 := by
    intro o
    apply le_antisymm
    · exact sup'_le _ _ fun θ _ => by unfold tChan; split_ifs <;> norm_num
    · have := le_colMax (tChan k) o o
      simpa [tChan] using this
  simp [this]

/-- **T2 (Tightness).** For every `k`, the identity instance on `Fin (2^k)` has
`s = 1`, `s₀ = 2^{-k}`, `Λ = 2^k`, and equality `s = Λ · s₀` in T1. -/
theorem tightness :
    success (tPrior k) (tGain k) (tChan k) (tPol k) = 1 ∧
    blindValue (tPrior k) (tGain k) = 1 / (2 : ℝ) ^ k ∧
    revelation (tChan k) = (2 : ℝ) ^ k ∧
    success (tPrior k) (tGain k) (tChan k) (tPol k) =
      revelation (tChan k) * blindValue (tPrior k) (tGain k) := by
  refine ⟨tight_success k, tight_blindValue k, tight_revelation k, ?_⟩
  rw [tight_success, tight_blindValue, tight_revelation]
  field_simp

end T2

/-! ## T3: adaptive chain rule -/

section T3

variable {Θ O₁ O₂ O : Type*} [Fintype Θ] [Nonempty Θ] [Fintype O₁] [Fintype O₂] [Fintype O]

/-- Two-stage adaptive kernel `P((o₁,o₂)|θ) = P₁ θ o₁ · P₂ θ o₁ o₂`. -/
def adaptive2 (P₁ : Θ → O₁ → ℝ) (P₂ : Θ → O₁ → O₂ → ℝ) : Θ → O₁ × O₂ → ℝ :=
  fun θ p => P₁ θ p.1 * P₂ θ p.1 p.2

/-- **T3 (bound form).** If every second-stage channel has revelation `≤ B`, then
`Λ(P₁ ⊗ P₂) ≤ Λ(P₁) · B`. -/
theorem chain_rule_bound (P₁ : Θ → O₁ → ℝ) (P₂ : Θ → O₁ → O₂ → ℝ)
    (h₁ : ∀ θ o₁, 0 ≤ P₁ θ o₁) (h₂ : ∀ θ o₁ o₂, 0 ≤ P₂ θ o₁ o₂) (B : ℝ)
    (hB : ∀ o₁, revelation (fun θ o₂ => P₂ θ o₁ o₂) ≤ B) :
    revelation (adaptive2 P₁ P₂) ≤ revelation P₁ * B := by
  unfold revelation
  rw [Fintype.sum_prod_type, sum_mul]
  refine sum_le_sum fun o₁ _ => ?_
  calc ∑ o₂, colMax (adaptive2 P₁ P₂) (o₁, o₂)
      ≤ ∑ o₂, colMax P₁ o₁ * colMax (fun θ o₂ => P₂ θ o₁ o₂) o₂ := by
        refine sum_le_sum fun o₂ _ => sup'_le _ _ fun θ _ => ?_
        exact mul_le_mul (le_colMax P₁ θ o₁) (le_colMax (fun θ o₂ => P₂ θ o₁ o₂) θ o₂)
          (h₂ θ o₁ o₂) (colMax_nonneg h₁ o₁)
    _ = colMax P₁ o₁ * revelation (fun θ o₂ => P₂ θ o₁ o₂) := by rw [revelation, mul_sum]
    _ ≤ colMax P₁ o₁ * B := mul_le_mul_of_nonneg_left (hB o₁) (colMax_nonneg h₁ o₁)

/-- **T3 (Adaptive chain rule).** `Λ(P) ≤ Λ(P₁) · max_{o₁} Λ(P₂(·,o₁))`. -/
theorem chain_rule [Nonempty O₁] (P₁ : Θ → O₁ → ℝ) (P₂ : Θ → O₁ → O₂ → ℝ)
    (h₁ : ∀ θ o₁, 0 ≤ P₁ θ o₁) (h₂ : ∀ θ o₁ o₂, 0 ≤ P₂ θ o₁ o₂) :
    revelation (adaptive2 P₁ P₂) ≤
      revelation P₁ * univ.sup' univ_nonempty (fun o₁ => revelation (fun θ o₂ => P₂ θ o₁ o₂)) :=
  chain_rule_bound P₁ P₂ h₁ h₂ _ fun o₁ =>
    le_sup' (fun o₁ => revelation (fun θ o₂ => P₂ θ o₁ o₂)) (mem_univ o₁)

/-- `n`-round adaptive interaction: at round `t` the observation in `O` is drawn from
`step t θ h`, where `h : Fin t → O` is the history of previous observations. -/
def adaptiveKernel (step : (t : ℕ) → Θ → (Fin t → O) → O → ℝ) :
    (n : ℕ) → Θ → (Fin n → O) → ℝ
  | 0, _, _ => 1
  | n + 1, θ, h => adaptiveKernel step n θ (Fin.init h) * step n θ (Fin.init h) (h (Fin.last n))

lemma adaptiveKernel_nonneg (step : (t : ℕ) → Θ → (Fin t → O) → O → ℝ)
    (hs : ∀ t θ h o, 0 ≤ step t θ h o) : ∀ n θ h, 0 ≤ adaptiveKernel step n θ h
  | 0, _, _ => zero_le_one
  | n + 1, θ, h => mul_nonneg (adaptiveKernel_nonneg step hs n θ _) (hs _ _ _ _)

/-- Revelation of the `n+1`-round kernel equals that of the two-stage composition. -/
lemma revelation_adaptiveKernel_succ (step : (t : ℕ) → Θ → (Fin t → O) → O → ℝ) (n : ℕ) :
    revelation (adaptiveKernel step (n + 1)) = revelation (adaptive2 (adaptiveKernel step n) (step n)) := by
  unfold revelation
  let e : (Fin n → O) × O ≃ (Fin (n + 1) → O) :=
    (Equiv.prodComm _ _).trans (Fin.snocEquiv fun _ => O)
  rw [← e.sum_comp]
  refine sum_congr rfl fun p _ => ?_
  simp [colMax, adaptive2, adaptiveKernel, e, Fin.snocEquiv_apply, Fin.init_snoc, Fin.snoc_last]

/-- **T3, n rounds (product of per-round bounds).** If at round `t` every conditional
channel has revelation `≤ B t`, then the `n`-round revelation is `≤ ∏_{t<n} B t`. -/
theorem chain_rule_rounds [Nonempty O] (step : (t : ℕ) → Θ → (Fin t → O) → O → ℝ)
    (hs : ∀ t θ h o, 0 ≤ step t θ h o) (B : ℕ → ℝ)
    (hB : ∀ t (h : Fin t → O), revelation (fun θ o => step t θ h o) ≤ B t) :
    ∀ n, revelation (adaptiveKernel step n) ≤ ∏ t ∈ range n, B t
  | 0 => by
      simp [revelation, colMax, adaptiveKernel]
  | n + 1 => by
      rw [revelation_adaptiveKernel_succ, prod_range_succ]
      calc revelation (adaptive2 (adaptiveKernel step n) (step n))
          ≤ revelation (adaptiveKernel step n) * B n :=
            chain_rule_bound _ _ (adaptiveKernel_nonneg step hs n) (hs n) _ (hB n)
        _ ≤ (∏ t ∈ range n, B t) * B n := by
            refine mul_le_mul_of_nonneg_right (chain_rule_rounds step hs B hB n) ?_
            exact (revelation_nonneg (fun θ o => hs n θ (fun _ => Classical.arbitrary O) o)).trans
                (hB n _)

/-- **T3 corollary (cardinality).** With stochastic per-round channels, `Λ ≤ |O|^n`. -/
theorem revelation_rounds_le_card_pow [Nonempty O] (step : (t : ℕ) → Θ → (Fin t → O) → O → ℝ)
    (hs : ∀ t θ h o, 0 ≤ step t θ h o) (hs1 : ∀ t θ h, ∑ o, step t θ h o = 1) (n : ℕ) :
    revelation (adaptiveKernel step n) ≤ (Fintype.card O : ℝ) ^ n := by
  have := chain_rule_rounds step hs (fun _ => (Fintype.card O : ℝ))
    (fun t h => revelation_le_card _ (fun θ o => hs t θ h o) (fun θ => hs1 t θ h)) n
  simpa using this

end T3

/-! ## T4: control converse -/

section T4

variable {A Y : Type*} [Fintype A] [Nonempty A] [Fintype Y]

/-- `max_a W a y`. -/
def rowMax (W : A → Y → ℝ) (y : Y) : ℝ := univ.sup' univ_nonempty (fun a => W a y)

/-- **T4 (Control converse).** For any finite goal set `G ⊆ Y` and policy `Q` (stochastic in
`a`), `Σ_{g∈G} Σ_a Q g a · W a g ≤ Σ_y max_a W a y`. -/
theorem control_converse (W : A → Y → ℝ) (Q : Y → A → ℝ) (G : Finset Y)
    (hW : ∀ a y, 0 ≤ W a y) (hQ : ∀ y a, 0 ≤ Q y a) (hQ1 : ∀ y, ∑ a, Q y a = 1) :
    ∑ g ∈ G, ∑ a, Q g a * W a g ≤ ∑ y, rowMax W y := by
  have hmax : ∀ y, 0 ≤ rowMax W y := fun y =>
    (hW (Classical.arbitrary A) y).trans (le_sup' (fun a => W a y) (mem_univ _))
  calc ∑ g ∈ G, ∑ a, Q g a * W a g ≤ ∑ g ∈ G, rowMax W g := by
        refine sum_le_sum fun g _ => ?_
        calc ∑ a, Q g a * W a g ≤ ∑ a, Q g a * rowMax W g :=
              sum_le_sum fun a _ =>
                mul_le_mul_of_nonneg_left (le_sup' (fun a => W a g) (mem_univ a)) (hQ g a)
          _ = rowMax W g := by rw [← sum_mul, hQ1 g, one_mul]
    _ ≤ ∑ y, rowMax W y := sum_le_sum_of_subset_of_nonneg (subset_univ G)
        fun y _ _ => hmax y

/-- **T4, normalised form.** Success probability for a uniformly drawn goal from `G`
(`|G| = M ≥ 1`) is at most `(Σ_y max_a W a y) / M`. -/
theorem control_converse_avg (W : A → Y → ℝ) (Q : Y → A → ℝ) (G : Finset Y)
    (hW : ∀ a y, 0 ≤ W a y) (hQ : ∀ y a, 0 ≤ Q y a) (hQ1 : ∀ y, ∑ a, Q y a = 1) :
    (1 / (G.card : ℝ)) * ∑ g ∈ G, ∑ a, Q g a * W a g ≤ (∑ y, rowMax W y) / G.card := by
  rw [one_div_mul_eq_div]
  exact div_le_div_of_nonneg_right (control_converse W Q G hW hQ hQ1) (Nat.cast_nonneg _)

end T4

/-! ## T5: Bayes mixture dominance and its converse -/

section T5

variable {Θ X : Type*} [Fintype Θ]

/-- Bayes mixture `ξ x = Σ_θ π θ · P θ x`. -/
def mixture (π : Θ → ℝ) (P : Θ → X → ℝ) (x : X) : ℝ := ∑ θ, π θ * P θ x

/-- **T5 (Bayes mixture dominance).** `ξ x ≥ π θ · P_θ x`. -/
theorem mixture_dominance (π : Θ → ℝ) (P : Θ → X → ℝ) (hπ : ∀ θ, 0 ≤ π θ)
    (hP : ∀ θ x, 0 ≤ P θ x) (θ : Θ) (x : X) : π θ * P θ x ≤ mixture π P x :=
  single_le_sum (f := fun θ => π θ * P θ x) (fun θ _ => mul_nonneg (hπ θ) (hP θ x)) (mem_univ θ)

/-- **T5 (log form).** `-log ξ x ≤ -log P_θ x + log (1/π θ)` (natural log). -/
theorem mixture_regret (π : Θ → ℝ) (P : Θ → X → ℝ) (hπ : ∀ θ, 0 ≤ π θ)
    (hP : ∀ θ x, 0 ≤ P θ x) (θ : Θ) (x : X) (hπθ : 0 < π θ) (hPθ : 0 < P θ x) :
    -Real.log (mixture π P x) ≤ -Real.log (P θ x) + Real.log (1 / π θ) := by
  have h := mixture_dominance π P hπ hP θ x
  have hpos : 0 < π θ * P θ x := mul_pos hπθ hPθ
  have := Real.log_le_log hpos h
  rw [Real.log_mul hπθ.ne' hPθ.ne'] at this
  rw [one_div, Real.log_inv]
  linarith

/-- **T5 (log₂ form, bits).** -/
theorem mixture_regret_bits (π : Θ → ℝ) (P : Θ → X → ℝ) (hπ : ∀ θ, 0 ≤ π θ)
    (hP : ∀ θ x, 0 ≤ P θ x) (θ : Θ) (x : X) (hπθ : 0 < π θ) (hPθ : 0 < P θ x) :
    -Real.logb 2 (mixture π P x) ≤ -Real.logb 2 (P θ x) + Real.logb 2 (1 / π θ) := by
  have h := mixture_regret π P hπ hP θ x hπθ hPθ
  unfold Real.logb
  have h2 : 0 < Real.log 2 := Real.log_pos one_lt_two
  rw [← neg_div, ← neg_div, ← add_div]
  exact div_le_div_of_nonneg_right h h2.le

/-- **T5b (Learning converse).** If `q ≥ 0`, `Σ q ≤ 1` and `x : Fin M → X` is injective
(`M ≥ 1` distinct deterministic worlds), then some world gets `q (x i) ≤ 1/M`. -/
theorem learning_converse [Fintype X] (q : X → ℝ) (hq : ∀ x, 0 ≤ q x) (hq1 : ∑ x, q x ≤ 1)
    {M : ℕ} (hM : 0 < M) (x : Fin M → X) (hx : Function.Injective x) :
    ∃ i, q (x i) ≤ 1 / M := by
  classical
  by_contra h
  push Not at h
  have hsum : ∑ i, q (x i) ≤ ∑ y, q y := by
    rw [← sum_image (fun i _ j _ hij => hx hij)]
    exact sum_le_sum_of_subset_of_nonneg (subset_univ _) fun y _ _ => hq y
  have hlt : ∑ _i : Fin M, (1 / (M : ℝ)) < ∑ i, q (x i) :=
    sum_lt_sum_of_nonempty ⟨⟨0, hM⟩, mem_univ _⟩ fun i _ => h i
  have hM' : (M : ℝ) ≠ 0 := Nat.cast_ne_zero.mpr hM.ne'
  simp only [sum_const, card_univ, Fintype.card_fin, nsmul_eq_mul] at hlt
  rw [mul_one_div_cancel hM'] at hlt
  linarith

/-- **T5b (regret form).** If moreover `q > 0` on the `x i`, some world has regret
`-log q (x i) ≥ log M`. -/
theorem learning_converse_log [Fintype X] (q : X → ℝ) (hq : ∀ x, 0 ≤ q x)
    (hq1 : ∑ x, q x ≤ 1) {M : ℕ} (hM : 0 < M) (x : Fin M → X) (hx : Function.Injective x)
    (hpos : ∀ i, 0 < q (x i)) : ∃ i, Real.log M ≤ -Real.log (q (x i)) := by
  obtain ⟨i, hi⟩ := learning_converse q hq hq1 hM x hx
  refine ⟨i, ?_⟩
  have := Real.log_le_log (hpos i) hi
  rw [one_div, Real.log_inv] at this
  linarith

end T5

end MTI
