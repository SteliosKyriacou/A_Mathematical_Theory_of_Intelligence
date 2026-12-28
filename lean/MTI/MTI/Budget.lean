import MTI.Extensions

/-!
# The value of `r` worst-case bits for a fixed goal

For a fixed prior `π` and goal `S`, `V(L) = sup { s*(S,P) : Λ(P) ≤ L }` (`L = 2^r`) is the best
success attainable with experience that can reveal at most `r` worst-case bits.

* `revelation_garble_le`: post-processing never increases `Λ` (data processing for `Λ`);
* `bayes_recommendation` (revelation principle): every channel can be replaced by the channel
  that outputs its Bayes action, with the same Bayes value and no larger `Λ`; hence `V(L)` is the
  value of a linear program over recommendation channels `x : Θ → A → ℝ`;
* `bayesValue_le_full`: `s* ≤ s_full = Σ_θ π θ · max_a S θ a`;
* `revelation_mix_le`, `budget_mix`: mixing two recommendation channels mixes their values and
  budgets, so `V` is concave in `L`;
* `ident_value`: for identification under the uniform prior, `V(L) = L / |Θ|` for every real
  `1 ≤ L ≤ |Θ|` (attained by an explicit stochastic channel);
* `det_channel_menu`: a deterministic channel with `k` outputs is no better than a menu of `k`
  actions;
* `subset_gap`: on the 4-vertex instance (world = an edge of `K₄`, goal = name an endpoint) a
  stochastic channel with `Λ = 2` attains `s* = 1 = Λ · s₀`, while every deterministic channel
  with at most two outputs has `s* ≤ 5/6`.
-/

open Finset

namespace MTI

section Budget

variable {Θ A O : Type*} [Fintype Θ] [Fintype A] [Fintype O] [Nonempty Θ] [Nonempty A]

/-- Post-processing of a channel `P` by a stochastic kernel `K`. -/
def garble (P : Θ → O → ℝ) (K : O → A → ℝ) : Θ → A → ℝ := fun θ a => ∑ o, P θ o * K o a

/-- **Data processing for `Λ`.** Post-processing never increases the revelation factor. -/
theorem revelation_garble_le (P : Θ → O → ℝ) (K : O → A → ℝ) (hK : ∀ o a, 0 ≤ K o a)
    (hK1 : ∀ o, ∑ a, K o a = 1) : revelation (garble P K) ≤ revelation P := by
  unfold revelation
  calc ∑ a, colMax (garble P K) a ≤ ∑ a, ∑ o, colMax P o * K o a := by
        refine sum_le_sum fun a _ => sup'_le _ _ fun θ _ => ?_
        exact sum_le_sum fun o _ => mul_le_mul_of_nonneg_right (le_colMax P θ o) (hK o a)
    _ = ∑ o, colMax P o * ∑ a, K o a := by rw [sum_comm]; simp_rw [mul_sum]
    _ = ∑ o, colMax P o := by simp [hK1]

/-- Value of a recommendation channel `x` (the agent plays the recommended action). -/
def recValue (π : Θ → ℝ) (S : Θ → A → ℝ) (x : Θ → A → ℝ) : ℝ := ∑ θ, π θ * ∑ a, x θ a * S θ a

/-- **Revelation principle.** For every channel `P` there is a recommendation channel
`x : Θ → A → ℝ` (stochastic if `P` is) with `Λ(x) ≤ Λ(P)` whose value is the Bayes value
`s*(S,P)`.  Conversely a recommendation channel is itself a channel. Hence
`V(L) = max { recValue x : x stochastic, Λ(x) ≤ L }`, a linear program. -/
theorem bayes_recommendation [DecidableEq A] (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) :
    ∃ x : Θ → A → ℝ, (∀ θ, ∑ a, x θ a = ∑ o, P θ o) ∧
      ((∀ θ o, 0 ≤ P θ o) → ∀ θ a, 0 ≤ x θ a) ∧
      revelation x ≤ revelation P ∧ recValue π S x = bayesValue π S P := by
  obtain ⟨f, hf⟩ := bayesValue_attained π S P
  let K : O → A → ℝ := fun o a => if a = f o then 1 else 0
  have hK : ∀ o a, 0 ≤ K o a := fun o a => by simp only [K]; split_ifs <;> norm_num
  have hK1 : ∀ o, ∑ a, K o a = 1 := fun o => by simp [K]
  refine ⟨garble P K, fun θ => ?_, fun hP θ a => sum_nonneg fun o _ => mul_nonneg (hP θ o) (hK o a),
    revelation_garble_le P K hK hK1, ?_⟩
  · simp only [garble]; rw [sum_comm]; simp [← mul_sum, hK1]
  · rw [← hf, success_det, recValue]
    refine sum_congr rfl fun θ _ => ?_
    congr 1
    simp only [garble, K, sum_mul]
    rw [sum_comm]
    simp [ite_mul]

/-- A recommendation channel attains at least its value as a channel (identity policy). -/
theorem recValue_le_bayesValue [DecidableEq A] (π : Θ → ℝ) (S : Θ → A → ℝ) (x : Θ → A → ℝ) :
    recValue π S x ≤ bayesValue π S x := by
  have h := success_le_bayesValue π S x (fun o a => if a = o then 1 else 0)
    (fun o a => by split_ifs <;> norm_num) (fun o => by simp)
  have : success π S x (fun o a => if a = o then 1 else 0) = recValue π S x := by
    simp [success, recValue, ite_mul]
  linarith

/-- Full-information value `s_full = Σ_θ π θ · max_a S θ a`. -/
def fullValue (π : Θ → ℝ) (S : Θ → A → ℝ) : ℝ := ∑ θ, π θ * univ.sup' univ_nonempty (S θ)

/-- `s*(S,P) ≤ s_full` for a stochastic channel. -/
theorem bayesValue_le_full (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) (hπ : ∀ θ, 0 ≤ π θ)
    (hP : ∀ θ o, 0 ≤ P θ o) (hP1 : ∀ θ, ∑ o, P θ o = 1) :
    bayesValue π S P ≤ fullValue π S := by
  unfold bayesValue fullValue
  calc ∑ o, univ.sup' univ_nonempty (fun a => ∑ θ, π θ * P θ o * S θ a)
      ≤ ∑ o, ∑ θ, π θ * P θ o * univ.sup' univ_nonempty (S θ) := by
        refine sum_le_sum fun o _ => sup'_le _ _ fun a _ => sum_le_sum fun θ _ => ?_
        exact mul_le_mul_of_nonneg_left (le_sup' (S θ) (mem_univ a))
          (mul_nonneg (hπ θ) (hP θ o))
    _ = ∑ θ, π θ * (∑ o, P θ o) * univ.sup' univ_nonempty (S θ) := by
        rw [sum_comm]; refine sum_congr rfl fun θ _ => ?_; rw [mul_sum, sum_mul]
    _ = _ := by simp [hP1]

/-- **Upper bound on the value of `r` bits.** Every channel with `Λ(P) ≤ L` has
`s*(S,P) ≤ min(L · s₀, s_full)`. -/
theorem budget_value_le [DecidableEq A] (π : Θ → ℝ) (S : Θ → A → ℝ) (P : Θ → O → ℝ) (L : ℝ)
    (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ θ o, 0 ≤ P θ o)
    (hP1 : ∀ θ, ∑ o, P θ o = 1) (hL : revelation P ≤ L) :
    bayesValue π S P ≤ L * blindValue π S ∧ bayesValue π S P ≤ fullValue π S :=
  ⟨(bayesValue_le_revelation_mul π S P hπ hS hP).trans
      (mul_le_mul_of_nonneg_right hL (blindValue_nonneg hπ hS)),
    bayesValue_le_full π S P hπ hP hP1⟩

/-- `Λ` is subadditive under mixing of channels with a common output set. -/
theorem revelation_mix_le (P₁ P₂ : Θ → O → ℝ) (t : ℝ) (ht0 : 0 ≤ t) (ht1 : t ≤ 1) :
    revelation (fun θ o => t * P₁ θ o + (1 - t) * P₂ θ o) ≤
      t * revelation P₁ + (1 - t) * revelation P₂ := by
  unfold revelation
  rw [mul_sum, mul_sum, ← sum_add_distrib]
  refine sum_le_sum fun o _ => sup'_le _ _ fun θ _ => ?_
  exact add_le_add (mul_le_mul_of_nonneg_left (le_colMax P₁ θ o) ht0)
    (mul_le_mul_of_nonneg_left (le_colMax P₂ θ o) (by linarith))

/-- **Concavity of `V`.** Mixing two recommendation channels with budgets `L₁, L₂` gives a
recommendation channel with budget `t L₁ + (1-t) L₂` and the mixed value. -/
theorem budget_mix (π : Θ → ℝ) (S : Θ → A → ℝ) (x₁ x₂ : Θ → A → ℝ) (L₁ L₂ t : ℝ)
    (ht0 : 0 ≤ t) (ht1 : t ≤ 1) (h₁ : revelation x₁ ≤ L₁) (h₂ : revelation x₂ ≤ L₂) :
    revelation (fun θ a => t * x₁ θ a + (1 - t) * x₂ θ a) ≤ t * L₁ + (1 - t) * L₂ ∧
      recValue π S (fun θ a => t * x₁ θ a + (1 - t) * x₂ θ a) =
        t * recValue π S x₁ + (1 - t) * recValue π S x₂ := by
  refine ⟨(revelation_mix_le x₁ x₂ t ht0 ht1).trans
    (add_le_add (mul_le_mul_of_nonneg_left h₁ ht0)
      (mul_le_mul_of_nonneg_left h₂ (by linarith))), ?_⟩
  simp only [recValue, mul_sum, ← sum_add_distrib]
  refine sum_congr rfl fun θ _ => sum_congr rfl fun a _ => by ring

end Budget

/-! ## Identification under the uniform prior: `V(L) = L/|Θ|` -/

section Ident

variable {Θ : Type*} [Fintype Θ] [Nonempty Θ] [DecidableEq Θ]

/-- The channel that reveals each world `θ ≠ θ₀` with probability `c` and otherwise points
to `θ₀`. -/
def leakChannel (θ₀ : Θ) (c : ℝ) : Θ → Θ → ℝ := fun θ a =>
  if a = θ then (if θ = θ₀ then 1 else c) else if a = θ₀ then 1 - c else 0

lemma leakChannel_nonneg (θ₀ : Θ) {c : ℝ} (hc0 : 0 ≤ c) (hc1 : c ≤ 1) (θ a : Θ) :
    0 ≤ leakChannel θ₀ c θ a := by
  unfold leakChannel; split_ifs <;> linarith

lemma leakChannel_sum (θ₀ : Θ) (c : ℝ) (θ : Θ) : ∑ a, leakChannel θ₀ c θ a = 1 := by
  unfold leakChannel
  by_cases h : θ = θ₀
  · subst h
    rw [sum_congr rfl (g := fun x => if x = θ then (1 : ℝ) else 0)
      (fun x _ => by split_ifs <;> simp_all)]
    simp
  · rw [← add_sum_erase _ _ (mem_univ θ), ← add_sum_erase _ _ (mem_erase.mpr ⟨Ne.symm h, mem_univ θ₀⟩)]
    rw [sum_eq_zero]
    · simp [h, Ne.symm h]
    · intro a ha
      simp only [mem_erase] at ha
      simp [ha.1, ha.2.1]

lemma colMax_leak_self (θ₀ : Θ) {c : ℝ} (hc0 : 0 ≤ c) (hc1 : c ≤ 1) :
    colMax (leakChannel θ₀ c) θ₀ = 1 := by
  apply le_antisymm
  · refine sup'_le _ _ fun θ _ => ?_
    unfold leakChannel; split_ifs <;> linarith
  · have := le_colMax (leakChannel θ₀ c) θ₀ θ₀
    simpa [leakChannel] using this

lemma colMax_leak_other (θ₀ : Θ) {c : ℝ} (hc0 : 0 ≤ c) {a : Θ} (ha : a ≠ θ₀) :
    colMax (leakChannel θ₀ c) a = c := by
  apply le_antisymm
  · refine sup'_le _ _ fun θ _ => ?_
    unfold leakChannel
    by_cases h1 : a = θ
    · subst h1; simp [ha]
    · simp [h1, ha, hc0]
  · have := le_colMax (leakChannel θ₀ c) a a
    simpa [leakChannel, ha] using this

lemma revelation_leak (θ₀ : Θ) {c : ℝ} (hc0 : 0 ≤ c) (hc1 : c ≤ 1) :
    revelation (leakChannel θ₀ c) = 1 + (Fintype.card Θ - 1) * c := by
  rw [revelation, ← add_sum_erase _ _ (mem_univ θ₀), colMax_leak_self θ₀ hc0 hc1]
  rw [sum_congr rfl fun a ha => colMax_leak_other θ₀ hc0 (mem_erase.mp ha).1]
  rw [sum_const, card_erase_of_mem (mem_univ _), card_univ, nsmul_eq_mul]
  have : 1 ≤ Fintype.card Θ := Fintype.card_pos
  push_cast [this]
  ring

/-- **Value of `r` bits for identification (uniform prior).** For every real budget
`1 ≤ L ≤ |Θ|`: (i) some stochastic channel with `Λ = L` attains `s* = L/|Θ|`, and (ii) every
stochastic channel with `Λ ≤ L` has `s* ≤ L/|Θ|`.  So `V(L) = min(1, L·s₀)` with `s₀ = 1/|Θ|`. -/
theorem ident_value (L : ℝ) (hL1 : 1 ≤ L) (hLM : L ≤ Fintype.card Θ) :
    (∃ P : Θ → Θ → ℝ, (∀ θ a, 0 ≤ P θ a) ∧ (∀ θ, ∑ a, P θ a = 1) ∧ revelation P = L ∧
        bayesValue (unifPrior Θ) (idGain Θ) P = L / Fintype.card Θ) ∧
    (∀ {O : Type*} [Fintype O] (P : Θ → O → ℝ), (∀ θ o, 0 ≤ P θ o) → revelation P ≤ L →
        bayesValue (unifPrior Θ) (idGain Θ) P ≤ L / Fintype.card Θ) := by
  have hM : (1 : ℝ) ≤ Fintype.card Θ := by exact_mod_cast Fintype.card_pos
  refine ⟨?_, ?_⟩
  · obtain θ₀ := Classical.arbitrary Θ
    by_cases h1 : (Fintype.card Θ : ℝ) = 1
    · have hL : L = 1 := by linarith
      refine ⟨leakChannel θ₀ 0, fun θ a => leakChannel_nonneg θ₀ le_rfl zero_le_one θ a,
        leakChannel_sum θ₀ 0, ?_, ?_⟩
      · rw [revelation_leak θ₀ le_rfl zero_le_one]; simp [hL]
      · rw [ml_attains _ (fun θ a => leakChannel_nonneg θ₀ le_rfl zero_le_one θ a),
          revelation_leak θ₀ le_rfl zero_le_one, blindValue_unif_id]
        simp [hL]
    · have hpos : (0 : ℝ) < Fintype.card Θ - 1 := by
        rcases lt_or_eq_of_le hM with h | h
        · linarith
        · exact absurd h.symm h1
      set c := (L - 1) / (Fintype.card Θ - 1) with hc
      have hc0 : 0 ≤ c := div_nonneg (by linarith) hpos.le
      have hc1 : c ≤ 1 := (div_le_one hpos).mpr (by linarith)
      have hrev : revelation (leakChannel θ₀ c) = L := by
        rw [revelation_leak θ₀ hc0 hc1, hc]; field_simp; ring
      refine ⟨leakChannel θ₀ c, fun θ a => leakChannel_nonneg θ₀ hc0 hc1 θ a,
        leakChannel_sum θ₀ c, hrev, ?_⟩
      rw [ml_attains _ (fun θ a => leakChannel_nonneg θ₀ hc0 hc1 θ a), hrev, blindValue_unif_id]
      ring
  · intro O _ P hP hL
    have := (bayesValue_le_revelation_mul (unifPrior Θ) (idGain Θ) P
      (fun _ => by simp [unifPrior]) (fun θ a => by unfold idGain; split_ifs <;> norm_num) hP)
    rw [blindValue_unif_id] at this
    calc bayesValue (unifPrior Θ) (idGain Θ) P ≤ revelation P * (1 / Fintype.card Θ) := this
      _ ≤ L * (1 / Fintype.card Θ) :=
          mul_le_mul_of_nonneg_right hL (by positivity)
      _ = L / Fintype.card Θ := by ring

end Ident

/-! ## Deterministic channels are menus; a gap instance -/

section Det

variable {Θ A O : Type*} [Fintype Θ] [Fintype A] [Fintype O] [Nonempty Θ] [Nonempty A]
  [DecidableEq O]

/-- The deterministic channel `θ ↦ f θ`. -/
def detCh (f : Θ → O) : Θ → O → ℝ := fun θ o => if f θ = o then 1 else 0

/-- **Deterministic channels are menus.** The Bayes value of a deterministic channel with image
of size `k` equals the value of a decision rule `h : Θ → A` taking at most `k` values. -/
theorem det_channel_menu [DecidableEq A] (π : Θ → ℝ) (S : Θ → A → ℝ) (f : Θ → O) :
    ∃ h : Θ → A, (univ.image h).card ≤ (univ.image f).card ∧
      bayesValue π S (detCh f) = ∑ θ, π θ * S θ (h θ) := by
  obtain ⟨g, hg⟩ := bayesValue_attained π S (detCh f)
  refine ⟨g ∘ f, ?_, ?_⟩
  · rw [← image_image]; exact card_image_le
  · rw [← hg, success_det]
    refine sum_congr rfl fun θ _ => ?_
    simp [detCh, ite_mul]

end Det

section Gap

/-- The six edges of `K₄`. -/
def k4edge : Fin 6 → Fin 4 × Fin 4 := ![(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]

/-- Goal: name an endpoint of the hidden edge. -/
noncomputable def k4gain : Fin 6 → Fin 4 → ℝ := fun θ a =>
  if a = (k4edge θ).1 ∨ a = (k4edge θ).2 then 1 else 0

/-- Noisy probe: reveal a uniformly random endpoint. -/
noncomputable def k4probe : Fin 6 → Fin 4 → ℝ := fun θ a => k4gain θ a / 2

/-- Coverage count of a menu `B`. -/
def k4cover (B : Finset (Fin 4)) : ℕ :=
  (univ.filter fun θ : Fin 6 => (k4edge θ).1 ∈ B ∨ (k4edge θ).2 ∈ B).card

lemma k4cover_le (B : Finset (Fin 4)) (hB : B.card ≤ 2) : k4cover B ≤ 5 := by
  revert B; decide

lemma k4gain_le_one (θ : Fin 6) (a : Fin 4) : k4gain θ a ≤ 1 := by
  unfold k4gain; split_ifs <;> norm_num

lemma k4gain_nonneg (θ : Fin 6) (a : Fin 4) : 0 ≤ k4gain θ a := by
  unfold k4gain; split_ifs <;> norm_num

/-- **Deterministic experiments can be strictly suboptimal at an integer budget.**
(i) The noisy probe is stochastic, has `Λ = 2` (one worst-case bit), and its Bayes value is
`1 = Λ · s₀` (with `s₀ = 1/2`); (ii) every deterministic channel with at most two outputs has
Bayes value at most `5/6`. -/
theorem subset_gap :
    (∀ θ, ∑ a, k4probe θ a = 1) ∧ revelation k4probe = 2 ∧
      blindValue (unifPrior (Fin 6)) k4gain = 1 / 2 ∧
      bayesValue (unifPrior (Fin 6)) k4gain k4probe = 1 ∧
      ∀ {O : Type} [Fintype O] [DecidableEq O] (f : Fin 6 → O), (univ.image f).card ≤ 2 →
        bayesValue (unifPrior (Fin 6)) k4gain (detCh f) ≤ 5 / 6 := by
  have hcol : ∀ a : Fin 4, colMax k4probe a = 1 / 2 := by
    intro a
    apply le_antisymm
    · exact sup'_le _ _ fun θ _ => by
        unfold k4probe; linarith [k4gain_le_one θ a]
    · have key : ∃ θ, k4gain θ a = 1 := by
        fin_cases a
        · exact ⟨0, by simp [k4gain, k4edge]⟩
        · exact ⟨0, by simp [k4gain, k4edge]⟩
        · exact ⟨1, by simp [k4gain, k4edge]⟩
        · exact ⟨2, by simp [k4gain, k4edge]⟩
      obtain ⟨θ, hθ⟩ := key
      have := le_colMax k4probe θ a
      simp only [k4probe, hθ] at this
      linarith
  have hrev : revelation k4probe = 2 := by
    rw [revelation, sum_congr rfl fun a _ => hcol a]; simp; norm_num
  have hsum : ∀ θ, ∑ a, k4probe θ a = 1 := by
    intro θ; fin_cases θ <;> simp [k4probe, k4gain, k4edge, Fin.sum_univ_four] <;> norm_num
  have hcount : ∀ a : Fin 4, ∑ θ, k4gain θ a = 3 := by
    intro a; fin_cases a <;> simp [k4gain, k4edge, Fin.sum_univ_six] <;> norm_num
  have hblind : blindValue (unifPrior (Fin 6)) k4gain = 1 / 2 := by
    unfold blindValue
    have : (fun a => ∑ θ, unifPrior (Fin 6) θ * k4gain θ a) = fun _ => (1 / 2 : ℝ) := by
      funext a; simp only [unifPrior]; rw [← mul_sum, hcount a]; simp; norm_num
    rw [this]; exact sup'_const _ _
  refine ⟨hsum, hrev, hblind, ?_, ?_⟩
  · apply le_antisymm
    · have := bayesValue_le_revelation_mul (unifPrior (Fin 6)) k4gain k4probe
        (fun _ => by simp [unifPrior]) k4gain_nonneg
        (fun θ a => div_nonneg (k4gain_nonneg θ a) (by norm_num))
      rw [hrev, hblind] at this; linarith
    · have h := recValue_le_bayesValue (unifPrior (Fin 6)) k4gain k4probe
      have hv : recValue (unifPrior (Fin 6)) k4gain k4probe = 1 := by
        have : ∀ θ, ∑ a, k4probe θ a * k4gain θ a = 1 := by
          intro θ; fin_cases θ <;> simp [k4probe, k4gain, k4edge, Fin.sum_univ_four] <;> norm_num
        simp only [recValue, this, unifPrior]; simp
      linarith
  · intro O _ _ f hf
    obtain ⟨h, hh, hval⟩ := det_channel_menu (unifPrior (Fin 6)) k4gain f
    rw [hval]
    set B := univ.image h
    have hB : B.card ≤ 2 := hh.trans hf
    have hle : ∀ θ, k4gain θ (h θ) ≤
        (if (k4edge θ).1 ∈ B ∨ (k4edge θ).2 ∈ B then (1 : ℝ) else 0) := by
      intro θ
      have hmem : h θ ∈ B := mem_image_of_mem h (mem_univ θ)
      by_cases hc : (k4edge θ).1 ∈ B ∨ (k4edge θ).2 ∈ B
      · rw [ite_eq_left hc]; exact k4gain_le_one θ (h θ)
      · rw [ite_eq_right hc]
        unfold k4gain
        rw [ite_eq_right]
        rintro (h1 | h1)
        · exact hc (Or.inl (h1 ▸ hmem))
        · exact hc (Or.inr (h1 ▸ hmem))
    calc ∑ θ, unifPrior (Fin 6) θ * k4gain θ (h θ)
        ≤ ∑ θ, unifPrior (Fin 6) θ *
            (if (k4edge θ).1 ∈ B ∨ (k4edge θ).2 ∈ B then (1 : ℝ) else 0) :=
          sum_le_sum fun θ _ => mul_le_mul_of_nonneg_left (hle θ) (by simp [unifPrior])
      _ = (k4cover B : ℝ) / 6 := by
          simp only [unifPrior, ← mul_sum, sum_boole, k4cover]; simp; ring
      _ ≤ 5 / 6 := by
          have := k4cover_le B hB
          have : (k4cover B : ℝ) ≤ 5 := by exact_mod_cast this
          linarith

end Gap

end MTI
