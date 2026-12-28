import MTI.Theory

/-!
# Extensions of the core theory (round-1 revision)

* attainable control: the Bayes value `s*(S,P)` with `s ≤ s* ≤ Λ(P)·s₀` and `s₀ ≤ s*`;
* tightness for every channel (identification goal, uniform prior, `s* = Λ·s₀`);
* cardinality bounds `Λ ≤ |Θ|`, `Λ ≤ |support|`, and `Λ` of a deterministic channel;
* the Shtarkov / normalised-maximum-likelihood identity: `Λ(P)` is the minimax pointwise
  regret factor of the model class `{P θ}`;
* randomized agents whose experiments depend on private coins (`coinMix`);
* the combined input–output theorem `M · s ≤ Λ(P) · 2^{C∞(W̄_π)}`;
* the certificate lemma (success above `Λ(P)·s₀` certifies an outside channel).

All statements use only the hypotheses their proofs need.
-/

open Finset

namespace MTI

section Basic

variable {Θ A O : Type*} [Fintype Θ] [Fintype A] [Fintype O] [Nonempty Θ] [Nonempty A]

lemma colMax_exists (P : Θ → O → ℝ) (o : O) : ∃ θ, colMax P o = P θ o := by
  obtain ⟨θ, _, h⟩ := exists_mem_eq_sup' (univ_nonempty (α := Θ)) (fun θ => P θ o)
  exact ⟨θ, h⟩

/-- `s(P,Q) = Σ_o Σ_a Q o a · Σ_θ π θ P θ o S θ a`. -/
lemma success_eq (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) (Q : O → A → ℝ) :
    success π S P Q = ∑ o, ∑ a, Q o a * ∑ θ, π θ * P θ o * S θ a := by
  unfold success
  simp_rw [mul_sum]
  rw [sum_comm]
  refine sum_congr rfl fun o _ => ?_
  rw [sum_comm]
  refine sum_congr rfl fun a _ => sum_congr rfl fun θ _ => by ring

/-- Success of a deterministic policy `f : O → A`. -/
lemma success_det [DecidableEq A] (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) (f : O → A) :
    success π S P (fun o a => if a = f o then 1 else 0) = ∑ θ, π θ * ∑ o, P θ o * S θ (f o) := by
  unfold success
  simp [ite_mul, sum_ite_eq']

/-- T1 for a deterministic policy. -/
theorem experience_theorem_det [DecidableEq A] (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ)
    (f : O → A) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o) :
    ∑ θ, π θ * ∑ o, P θ o * S θ (f o) ≤ revelation P * blindValue π S := by
  rw [← success_det]
  exact experience_theorem π S P _ hπ hS hP (fun o a => by split_ifs <;> norm_num)
    (fun o => by simp)

/-! ## Attainable control -/

/-- Bayes value (attainable success) `s*(S,P) = Σ_o max_a Σ_θ π θ P θ o S θ a`. -/
def bayesValue (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) : ℝ :=
  ∑ o, univ.sup' univ_nonempty (fun a => ∑ θ, π θ * P θ o * S θ a)

/-- Every policy is dominated by the Bayes value: `s ≤ s*`. -/
theorem success_le_bayesValue (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) (Q : O → A → ℝ)
    (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    success π S P Q ≤ bayesValue π S P := by
  rw [success_eq, bayesValue]
  refine sum_le_sum fun o _ => ?_
  calc ∑ a, Q o a * ∑ θ, π θ * P θ o * S θ a
      ≤ ∑ a, Q o a * univ.sup' univ_nonempty (fun a => ∑ θ, π θ * P θ o * S θ a) :=
        sum_le_sum fun a _ => mul_le_mul_of_nonneg_left
          (le_sup' (fun a => ∑ θ, π θ * P θ o * S θ a) (mem_univ a)) (hQ o a)
    _ = _ := by rw [← sum_mul, hQ1 o, one_mul]

/-- The Bayes value is attained by a deterministic (Bayes) policy. -/
theorem bayesValue_attained [DecidableEq A] (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) :
    ∃ f : O → A, success π S P (fun o a => if a = f o then 1 else 0) = bayesValue π S P := by
  choose f hf using fun o =>
    exists_mem_eq_sup' (univ_nonempty (α := A)) (fun a => ∑ θ, π θ * P θ o * S θ a)
  refine ⟨f, ?_⟩
  rw [success_eq, bayesValue]
  refine sum_congr rfl fun o _ => ?_
  rw [(hf o).2]
  simp [ite_mul, sum_ite_eq']

/-- With a stochastic channel the blind value is attainable: `s₀ ≤ s*` (so `Γ* ≥ 0`). -/
theorem blindValue_le_bayesValue (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ)
    (hP1 : ∀ θ, ∑ o, P θ o = 1) : blindValue π S ≤ bayesValue π S P := by
  refine sup'_le _ _ fun a _ => ?_
  calc ∑ θ, π θ * S θ a = ∑ θ, π θ * (∑ o, P θ o) * S θ a := by simp [hP1]
    _ = ∑ o, ∑ θ, π θ * P θ o * S θ a := by
        rw [sum_comm]; refine sum_congr rfl fun θ _ => ?_
        rw [mul_sum, sum_mul]
    _ ≤ bayesValue π S P := sum_le_sum fun o _ =>
        le_sup' (fun a => ∑ θ, π θ * P θ o * S θ a) (mem_univ a)

/-- **Attainable control is bounded by revealable information:** `s* ≤ Λ(P) · s₀`. -/
theorem bayesValue_le_revelation_mul [DecidableEq A] (π : Θ → ℝ) (S : Θ → A → ℝ)
    (P : Θ → O → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o) :
    bayesValue π S P ≤ revelation P * blindValue π S := by
  obtain ⟨f, hf⟩ := bayesValue_attained π S P
  rw [← hf]
  exact experience_theorem π S P _ hπ hS hP (fun o a => by split_ifs <;> norm_num)
    (fun o => by simp)

/-- **Chain `s ≤ s* ≤ Λ(P)·s₀`** (in logs: `Γ ≤ Γ* ≤ R`). -/
theorem success_le_bayesValue_le [DecidableEq A] (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ)
    (Q : O → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    success π S P Q ≤ bayesValue π S P ∧ bayesValue π S P ≤ revelation P * blindValue π S :=
  ⟨success_le_bayesValue π S P Q hQ hQ1, bayesValue_le_revelation_mul π S P hπ hS hP⟩

end Basic

/-! ## Tightness for every channel (identification, uniform prior) -/

section Tight

variable {Θ O : Type*} [Fintype Θ] [Fintype O] [Nonempty Θ] [DecidableEq Θ]

/-- Uniform prior and identification gain on `Θ`. -/
noncomputable def unifPrior (Θ : Type*) [Fintype Θ] : Θ → ℝ := fun _ => 1 / Fintype.card Θ
def idGain (Θ : Type*) [DecidableEq Θ] : Θ → Θ → ℝ := fun θ a => if a = θ then 1 else 0

theorem blindValue_unif_id : blindValue (unifPrior Θ) (idGain Θ) = 1 / Fintype.card Θ := by
  unfold blindValue
  have : (fun a => ∑ θ, unifPrior Θ θ * idGain Θ θ a) = fun _ => 1 / (Fintype.card Θ : ℝ) := by
    funext a; simp [unifPrior, idGain]
  rw [this]; exact sup'_const _ _

/-- **Tightness for every channel** (the paper's Prop. "revealable information is attained by
identification"): with the uniform prior and the identification goal, the Bayes value equals
`Λ(P) · s₀`, i.e. the maximum-likelihood policy converts all revealable information. -/
theorem ml_attains (P : Θ → O → ℝ) (hP : ∀ θ o, 0 ≤ P θ o) :
    bayesValue (unifPrior Θ) (idGain Θ) P = revelation P * blindValue (unifPrior Θ) (idGain Θ) := by
  apply le_antisymm (bayesValue_le_revelation_mul _ _ P (fun _ => by simp [unifPrior])
    (fun θ a => by unfold idGain; split_ifs <;> norm_num) hP)
  rw [blindValue_unif_id, revelation, sum_mul, bayesValue]
  refine sum_le_sum fun o _ => ?_
  obtain ⟨θ, hθ⟩ := colMax_exists P o
  have hval : ∑ θ', unifPrior Θ θ' * P θ' o * idGain Θ θ' θ = colMax P o * (1 / Fintype.card Θ) := by
    rw [hθ]; simp [unifPrior, idGain, mul_comm]
  rw [← hval]
  exact le_sup' (fun a => ∑ θ', unifPrior Θ θ' * P θ' o * idGain Θ θ' a) (mem_univ θ)

end Tight

/-! ## Cardinality bounds -/

section Card

variable {Θ O : Type*} [Fintype Θ] [Fintype O] [Nonempty Θ]

/-- `Λ(P) ≤ |Θ|` for a stochastic channel (so `R ≤ log |Θ|`). -/
theorem revelation_le_card_worlds (P : Θ → O → ℝ) (hP : ∀ θ o, 0 ≤ P θ o)
    (hP1 : ∀ θ, ∑ o, P θ o = 1) : revelation P ≤ Fintype.card Θ := by
  calc revelation P ≤ ∑ o, ∑ θ, P θ o :=
        sum_le_sum fun o _ => sup'_le _ _ fun θ _ =>
          single_le_sum (f := fun θ => P θ o) (fun θ _ => hP θ o) (mem_univ θ)
    _ = ∑ θ, ∑ o, P θ o := sum_comm
    _ = Fintype.card Θ := by simp [hP1]

/-- `Λ(P) ≤ |s|` if all entries are in `[0,1]` and the outputs lie in `s`: a node whose
experiment has `|O_q|` possible outcomes contributes at most `|O_q|`. -/
theorem revelation_le_support (P : Θ → O → ℝ) (hP1 : ∀ θ o, P θ o ≤ 1) (hP : ∀ θ o, 0 ≤ P θ o)
    (s : Finset O) (hs : ∀ θ o, o ∉ s → P θ o = 0) : revelation P ≤ s.card := by
  classical
  calc revelation P ≤ ∑ o, (if o ∈ s then (1 : ℝ) else 0) := by
        refine sum_le_sum fun o _ => ?_
        split_ifs with ho
        · exact sup'_le _ _ fun θ _ => hP1 θ o
        · exact sup'_le _ _ fun θ _ => (hs θ o ho).le
    _ = s.card := by simp

/-- Number of outcomes an experiment can produce. -/
noncomputable def supportCard (P : Θ → O → ℝ) : ℝ :=
  ((univ.filter fun o => ∃ θ, P θ o ≠ 0).card : ℝ)

theorem revelation_le_supportCard (P : Θ → O → ℝ) (hP1 : ∀ θ o, P θ o ≤ 1)
    (hP : ∀ θ o, 0 ≤ P θ o) : revelation P ≤ supportCard P := by
  classical
  refine revelation_le_support P hP1 hP _ fun θ o ho => ?_
  by_contra h
  exact ho (mem_filter.mpr ⟨mem_univ _, θ, h⟩)

/-- For a deterministic channel `o = f θ`, `Λ` is the number of distinct observations. -/
theorem revelation_det [DecidableEq O] (f : Θ → O) :
    revelation (fun θ o => if f θ = o then (1 : ℝ) else 0) = (univ.image f).card := by
  rw [revelation]
  have : ∀ o, colMax (fun θ o => if f θ = o then (1 : ℝ) else 0) o =
      if o ∈ univ.image f then 1 else 0 := by
    intro o
    split_ifs with ho
    · obtain ⟨θ, _, rfl⟩ := mem_image.mp ho
      apply le_antisymm
      · exact sup'_le _ _ fun θ' _ => by dsimp only; split_ifs <;> norm_num
      · simpa using le_colMax (fun θ o => if f θ = o then (1 : ℝ) else 0) θ (f θ)
    · apply le_antisymm
      · exact sup'_le _ _ fun θ' _ => by
          dsimp only; rw [ite_eq_right]; intro h; exact ho (mem_image.mpr ⟨θ', mem_univ _, h⟩)
      · exact (show (0 : ℝ) ≤ _ by split_ifs <;> norm_num).trans
          (le_colMax (fun θ o => if f θ = o then (1 : ℝ) else 0) (Classical.arbitrary Θ) o)
  simp_rw [this]
  simp

end Card

/-! ## Shtarkov / NML: revealable information is the minimax regret of the model class -/

section Shtarkov

variable {Θ O : Type*} [Fintype Θ] [Fintype O] [Nonempty Θ]

/-- Normalised maximum likelihood distribution `q*(o) = max_θ P θ o / Λ(P)`. -/
noncomputable def nml (P : Θ → O → ℝ) (o : O) : ℝ := colMax P o / revelation P

theorem nml_sum (P : Θ → O → ℝ) (hΛ : 0 < revelation P) : ∑ o, nml P o = 1 := by
  simp_rw [nml]; rw [← sum_div, ← revelation, div_self hΛ.ne']

/-- NML equalises the regret: `max_θ P θ o = Λ(P) · q*(o)` for every `o`
(regret `log (max_θ P θ o / q*(o)) = log Λ = R` in every outcome). -/
theorem nml_regret (P : Θ → O → ℝ) (hΛ : 0 < revelation P) (o : O) :
    colMax P o = revelation P * nml P o := by
  rw [nml, mul_div_cancel₀ _ hΛ.ne']

/-- **Shtarkov converse.** Every sub-probability `q` has some outcome whose maximal
likelihood ratio is at least `Λ(P)`: no predictor has worst-case regret below `R(P)`. -/
theorem shtarkov_lower [Nonempty O] (P : Θ → O → ℝ) (hP : ∀ θ o, 0 ≤ P θ o) (q : O → ℝ)
    (hq1 : ∑ o, q o ≤ 1) : ∃ o, revelation P * q o ≤ colMax P o := by
  by_contra h
  push Not at h
  have h1 : revelation P < ∑ o, revelation P * q o :=
    sum_lt_sum_of_nonempty univ_nonempty fun o _ => h o
  rw [← mul_sum] at h1
  have h2 : revelation P * ∑ o, q o ≤ revelation P :=
    mul_le_of_le_one_right (revelation_nonneg hP) hq1
  linarith

end Shtarkov

/-! ## Randomized agents: experiments chosen with private coins -/

section Coins

variable {Θ : Type*} [Fintype Θ] [Nonempty Θ] {Rr : Type*} [Fintype Rr]
  {Ω : Rr → Type*} [∀ r, Fintype (Ω r)]

/-- Channel of an agent that first draws a private coin `r ∼ ν` (independent of the world)
and then runs the coin-dependent experiment channel `P r`; it observes `(r, ω)`. -/
def coinMix (ν : Rr → ℝ) (P : (r : Rr) → Θ → Ω r → ℝ) : Θ → (Σ r, Ω r) → ℝ :=
  fun θ x => ν x.1 * P x.1 θ x.2

/-- `Λ(coin mixture) = Σ_r ν r · Λ(P r)`. -/
theorem revelation_coinMix (ν : Rr → ℝ) (P : (r : Rr) → Θ → Ω r → ℝ) (hν : ∀ r, 0 ≤ ν r) :
    revelation (coinMix ν P) = ∑ r, ν r * revelation (P r) := by
  rw [revelation, Fintype.sum_sigma]
  refine sum_congr rfl fun r _ => ?_
  rw [revelation, mul_sum]
  refine sum_congr rfl fun ω _ => ?_
  apply le_antisymm
  · exact sup'_le _ _ fun θ _ =>
      mul_le_mul_of_nonneg_left (le_colMax (P r) θ ω) (hν r)
  · obtain ⟨θ, hθ⟩ := colMax_exists (P r) ω
    rw [hθ]
    exact le_colMax (coinMix ν P) θ ⟨r, ω⟩

/-- **Private randomness cannot buy revelation:** `Λ(coin mixture) ≤ max_r Λ(P r)`. -/
theorem revelation_coinMix_le [Nonempty Rr] (ν : Rr → ℝ) (P : (r : Rr) → Θ → Ω r → ℝ)
    (hν : ∀ r, 0 ≤ ν r) (hν1 : ∑ r, ν r = 1) :
    revelation (coinMix ν P) ≤ univ.sup' univ_nonempty (fun r => revelation (P r)) := by
  rw [revelation_coinMix ν P hν]
  calc ∑ r, ν r * revelation (P r)
      ≤ ∑ r, ν r * univ.sup' univ_nonempty (fun r => revelation (P r)) :=
        sum_le_sum fun r _ => mul_le_mul_of_nonneg_left
          (le_sup' (fun r => revelation (P r)) (mem_univ r)) (hν r)
    _ = _ := by rw [← sum_mul, hν1, one_mul]

/-- Coins independent of the experiment are free and useless (old Lemma 4):
`Λ(P ⊗ ν) = Λ(P)`. -/
theorem revelation_indep_coin {O : Type*} [Fintype O] (ν : Rr → ℝ) (P : Θ → O → ℝ)
    (hν : ∀ r, 0 ≤ ν r) (hν1 : ∑ r, ν r = 1) :
    revelation (coinMix (Ω := fun _ => O) ν (fun _ => P)) = revelation P := by
  rw [revelation_coinMix _ _ hν, ← sum_mul, hν1, one_mul]

/-- **T1 for randomized agents.** If the agent's experiments depend on its coins, its success
is at most `max_r Λ(P r) · s₀`. -/
theorem randomized_experience_theorem {A : Type*} [Fintype A] [Nonempty A] [Nonempty Rr]
    (π : Θ → ℝ) (S : Θ → A → ℝ) (ν : Rr → ℝ) (P : (r : Rr) → Θ → Ω r → ℝ)
    (Q : (Σ r, Ω r) → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a)
    (hP : ∀ r θ ω, 0 ≤ P r θ ω) (hν : ∀ r, 0 ≤ ν r) (hν1 : ∑ r, ν r = 1)
    (hQ : ∀ x a, 0 ≤ Q x a) (hQ1 : ∀ x, ∑ a, Q x a = 1) :
    success π S (coinMix ν P) Q ≤
      univ.sup' univ_nonempty (fun r => revelation (P r)) * blindValue π S :=
  (experience_theorem π S _ Q hπ hS (fun θ x => mul_nonneg (hν x.1) (hP x.1 θ x.2)) hQ hQ1).trans
    (mul_le_mul_of_nonneg_right (revelation_coinMix_le ν P hν hν1) (blindValue_nonneg hπ hS))

end Coins

/-! ## Combined input–output theorem -/

section InputOutput

variable {Θ O A Y : Type*} [Fintype Θ] [Fintype O] [Fintype A] [Fintype Y]
  [Nonempty Θ] [Nonempty A]

/-- Prior-averaged world channel `W̄_π(y|a) = Σ_θ π θ W θ a y`. -/
def avgWorld (π : Θ → ℝ) (W : Θ → A → Y → ℝ) : A → Y → ℝ := fun a y => ∑ θ, π θ * W θ a y

/-- **Input–output theorem.** An agent that receives a goal `g ∈ G` (uniform, known to it),
observes `o ∼ P(·|θ)` about the unknown world `θ ∼ π`, acts by `Q(a|o,g)` and succeeds if the
world `W θ` produces outcome `g`, satisfies
`Σ_{g∈G} Pr[success | g] ≤ Λ(P) · Σ_y max_a W̄_π(y|a)`,
i.e. `log M + log s ≤ R(P) + C∞(W̄_π)` for `|G| = M`. -/
theorem input_output (π : Θ → ℝ) (P : Θ → O → ℝ) (W : Θ → A → Y → ℝ) (Q : O → Y → A → ℝ)
    (G : Finset Y) (hπ : ∀ θ, 0 ≤ π θ) (hP : ∀ θ o, 0 ≤ P θ o) (hW : ∀ θ a y, 0 ≤ W θ a y)
    (hQ : ∀ o y a, 0 ≤ Q o y a) (hQ1 : ∀ o y, ∑ a, Q o y a = 1) :
    ∑ g ∈ G, ∑ θ, π θ * ∑ o, P θ o * ∑ a, Q o g a * W θ a g ≤
      revelation P * ∑ y, rowMax (avgWorld π W) y := by
  have hrow : ∀ y, 0 ≤ rowMax (avgWorld π W) y := fun y =>
    (sum_nonneg fun θ _ => mul_nonneg (hπ θ) (hW θ (Classical.arbitrary A) y)).trans
      (le_sup' (fun a => avgWorld π W a y) (mem_univ _))
  have hg : ∀ g, ∑ θ, π θ * ∑ o, P θ o * ∑ a, Q o g a * W θ a g ≤
      revelation P * rowMax (avgWorld π W) g := by
    intro g
    have := success_eq π (fun θ a => W θ a g) P (fun o a => Q o g a)
    unfold success at this
    rw [this, revelation, sum_mul]
    refine sum_le_sum fun o _ => ?_
    have key : ∀ a, ∑ θ, π θ * P θ o * W θ a g ≤ colMax P o * rowMax (avgWorld π W) g := by
      intro a
      calc ∑ θ, π θ * P θ o * W θ a g ≤ ∑ θ, colMax P o * (π θ * W θ a g) :=
            sum_le_sum fun θ _ => by
              rw [show π θ * P θ o * W θ a g = P θ o * (π θ * W θ a g) by ring]
              exact mul_le_mul_of_nonneg_right (le_colMax P θ o) (mul_nonneg (hπ θ) (hW θ a g))
        _ = colMax P o * avgWorld π W a g := by rw [avgWorld, mul_sum]
        _ ≤ colMax P o * rowMax (avgWorld π W) g :=
            mul_le_mul_of_nonneg_left (le_sup' (fun a => avgWorld π W a g) (mem_univ a))
              (colMax_nonneg hP o)
    calc ∑ a, Q o g a * ∑ θ, π θ * P θ o * W θ a g
        ≤ ∑ a, Q o g a * (colMax P o * rowMax (avgWorld π W) g) :=
          sum_le_sum fun a _ => mul_le_mul_of_nonneg_left (key a) (hQ o g a)
      _ = colMax P o * rowMax (avgWorld π W) g := by rw [← sum_mul, hQ1 o g, one_mul]
  calc ∑ g ∈ G, ∑ θ, π θ * ∑ o, P θ o * ∑ a, Q o g a * W θ a g
      ≤ ∑ g ∈ G, revelation P * rowMax (avgWorld π W) g := sum_le_sum fun g _ => hg g
    _ = revelation P * ∑ g ∈ G, rowMax (avgWorld π W) g := by rw [mul_sum]
    _ ≤ revelation P * ∑ y, rowMax (avgWorld π W) y :=
        mul_le_mul_of_nonneg_left
          (sum_le_sum_of_subset_of_nonneg (subset_univ G) fun y _ _ => hrow y)
          (revelation_nonneg hP)

end InputOutput

/-! ## Certificate of outside information -/

section Certificate

variable {Θ A O O' : Type*} [Fintype Θ] [Fintype A] [Fintype O] [Fintype O']
  [Nonempty Θ] [Nonempty A]

/-- **Certificate lemma.** Extend the modelled experience `P` by an arbitrary outside channel
`P'(o'|θ,o)` (adaptive).  If the agent's success exceeds `Λ(P) · B · s₀`, then for some `o` the
outside channel has revelation factor `> B`; with `B = 1`: success above `Λ(P)·s₀` certifies an
outside channel that reveals something about the world. -/
theorem certificate (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) (P' : Θ → O → O' → ℝ)
    (Q : O × O' → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hP' : ∀ θ o o', 0 ≤ P' θ o o') (hQ : ∀ x a, 0 ≤ Q x a) (hQ1 : ∀ x, ∑ a, Q x a = 1) (B : ℝ)
    (h : revelation P * B * blindValue π S < success π S (adaptive2 P P') Q) :
    ∃ o, B < revelation (fun θ o' => P' θ o o') := by
  by_contra hc
  push Not at hc
  have h1 := experience_theorem π S (adaptive2 P P') Q hπ hS
    (fun θ x => mul_nonneg (hP θ x.1) (hP' θ x.1 x.2)) hQ hQ1
  have h2 := chain_rule_bound P P' hP hP' B hc
  have h3 := mul_le_mul_of_nonneg_right h2 (blindValue_nonneg hπ hS)
  linarith

end Certificate

end MTI
