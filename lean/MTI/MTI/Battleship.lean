import MTI.Budget

/-!
# Battleship: a finite kernel and exact instances

The running example of the paper. A board on an `r × c` grid (`8 × 8` in the game) carries `k`
labelled ships (`k = 4` in the game); ship `i` occupies a tile set `b i`. A shot at tile `x`
after the earlier shots `H` returns water, a hit on ship `i`, or a hit that sinks ship `i`
(`Outcome k = Option (Fin k × Bool)`, `2k + 1` outcomes, `9` in the game). A yes/no question is
any Boolean function of the world. The world `θ` ranges over an arbitrary finite type `Θ`
(e.g. the valid boards) and `b : Θ → Board r c k` gives its board, so every prior over boards
is covered.

General statements (instances of the theorems of `Theory.lean`, `Extensions.lean`, `Budget.lean`):
* `question_revelation_le_two`, `question_revelation_eq_two`, `question_one_bit`: one yes/no
  question reveals at most one worst-case bit (`Λ ≤ 2`, `= 2` iff both answers occur), so it at
  most doubles the success of any goal;
* `shot_revelation_le`, `shot_hit_bound`: a shot reveals at most `log₂ (2k+1)` bits;
  `first_shot_revelation_le`: if every ship has at least two tiles, the first shot cannot sink
  anything and reveals at most `log₂ (k+1)` bits;
* `schedule_revelation_le`, `battleship_ceiling`, `battleship_ceiling_pow`: for any deterministic
  adaptive sequence of shots and questions (fixed schedule of experiment types), the success of any
  terminal action for any goal is at most `(2k+1)^{#shots} · 2^{#questions} · s₀`.

The exact instance of the paper (`Strip`): a `1 × 5` strip with one ship of length two, uniform
over its four positions, goal "the shot hits".
* `strip_blind`: `s₀ = 1/2`; `strip_full`: `s_full = 1`;
* `strip_question`: the question "is the ship in the left part?" has `Λ = 2` and `s* = 1 = Λ s₀`
  (one bit, fully converted);
* `strip_value_le`: every channel with `Λ ≤ L` has `s* ≤ min (L/2) 1`;
* `strip_shot`: a first shot at tile `x` followed by a shot at another tile: `Λ = 2` for every
  `x`, and the Bayes value of "the second shot hits" is `3/4` off the centre and `1/2` at the
  centre (blind value `1/2` in both cases).
-/

open Finset

namespace MTI
namespace Battleship

/-- Tiles of an `r × c` grid. -/
abbrev Cell (r c : ℕ) := Fin r × Fin c

/-- A board with `k` labelled ships: ship `i` occupies the tiles `b i`. -/
abbrev Board (r c k : ℕ) := Fin k → Finset (Cell r c)

/-- Shot outcomes: `none` = water, `some (i, false)` = hit on ship `i`,
`some (i, true)` = hit that sinks ship `i`. -/
abbrev Outcome (k : ℕ) := Option (Fin k × Bool)

variable {r c k : ℕ}

/-- Tiles occupied by some ship. -/
def occupied (b : Board r c k) : Finset (Cell r c) := univ.biUnion b

/-- The ship hit by a shot at `x` (the first in label order; on valid boards ships are
disjoint). -/
def hitShip (b : Board r c k) (x : Cell r c) : Option (Fin k) :=
  (List.finRange k).find? (fun i => decide (x ∈ b i))

/-- Outcome of a shot at `x` after the earlier shots `H`. -/
def shot (b : Board r c k) (H : Finset (Cell r c)) (x : Cell r c) : Outcome k :=
  match hitShip b x with
  | none => none
  | some i => some (i, decide (b i ⊆ insert x H))

theorem card_outcome : Fintype.card (Outcome k) = 2 * k + 1 := by
  simp [Fintype.card_option, Fintype.card_prod]; ring

lemma hitShip_mem {b : Board r c k} {x : Cell r c} {i : Fin k} (h : hitShip b x = some i) :
    x ∈ b i := by
  have := List.find?_some h
  simpa using this

lemma hitShip_none {b : Board r c k} {x : Cell r c} (h : hitShip b x = none) (i : Fin k) :
    x ∉ b i := by
  have := List.find?_eq_none.mp h i (List.mem_finRange i)
  simpa using this

/-- A shot returns water exactly when the tile is unoccupied. -/
theorem shot_eq_none_iff (b : Board r c k) (H : Finset (Cell r c)) (x : Cell r c) :
    shot b H x = none ↔ x ∉ occupied b := by
  unfold shot occupied
  rcases hh : hitShip b x with _ | i
  · simp only [true_iff, mem_biUnion, mem_univ, true_and, not_exists]
    exact hitShip_none hh
  · simp only [reduceCtorEq, false_iff, not_not, mem_biUnion, mem_univ, true_and]
    exact ⟨i, hitShip_mem hh⟩

/-- The "hit" goal: the shot at `a` hits a ship of the board of world `θ`. -/
noncomputable def hitGain {Θ : Type*} (b : Θ → Board r c k) (θ : Θ) (a : Cell r c) : ℝ :=
  if a ∈ occupied (b θ) then 1 else 0

lemma hitGain_nonneg {Θ : Type*} (b : Θ → Board r c k) (θ : Θ) (a : Cell r c) :
    0 ≤ hitGain b θ a := by unfold hitGain; split_ifs <;> norm_num

section General

variable {Θ : Type*} [Fintype Θ] [Nonempty Θ]

omit [Fintype Θ] [Nonempty Θ] in
lemma detCh_nonneg {O : Type*} [DecidableEq O] (f : Θ → O) (θ : Θ) (o : O) :
    0 ≤ detCh f θ o := by unfold detCh; split_ifs <;> norm_num

omit [Fintype Θ] [Nonempty Θ] in
lemma detCh_sum {O : Type*} [Fintype O] [DecidableEq O] (f : Θ → O) (θ : Θ) :
    ∑ o, detCh f θ o = 1 := by simp [detCh]

/-- **One yes/no question reveals at most one worst-case bit:** `Λ ≤ 2`. -/
theorem question_revelation_le_two (q : Θ → Bool) : revelation (detCh q) ≤ 2 := by
  have := revelation_le_card (detCh q) (detCh_nonneg q) (detCh_sum q)
  simpa using this

/-- ... with equality when both answers can occur. -/
theorem question_revelation_eq_two (q : Θ → Bool) (h₁ : ∃ θ, q θ = true)
    (h₂ : ∃ θ, q θ = false) : revelation (detCh q) = 2 := by
  have h := revelation_det q
  have himg : univ.image q = univ := by
    ext x; cases x
    · obtain ⟨θ, hθ⟩ := h₂; simp only [mem_image, mem_univ, true_and, iff_true]; exact ⟨θ, hθ⟩
    · obtain ⟨θ, hθ⟩ := h₁; simp only [mem_image, mem_univ, true_and, iff_true]; exact ⟨θ, hθ⟩
  rw [himg] at h
  show revelation (fun θ o => if q θ = o then (1 : ℝ) else 0) = 2
  rw [h]; simp

/-- **One question at most doubles the success of any goal** (T1 with `Λ ≤ 2`). -/
theorem question_one_bit {A : Type*} [Fintype A] [Nonempty A] (π : Θ → ℝ) (S : Θ → A → ℝ)
    (q : Θ → Bool) (Q : Bool → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a)
    (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    success π S (detCh q) Q ≤ 2 * blindValue π S :=
  (experience_theorem π S (detCh q) Q hπ hS (detCh_nonneg q) hQ hQ1).trans
    (mul_le_mul_of_nonneg_right (question_revelation_le_two q) (blindValue_nonneg hπ hS))

/-- **A shot reveals at most `log₂ (2k+1)` worst-case bits** (`log₂ 9` in the game). -/
theorem shot_revelation_le (b : Θ → Board r c k) (H : Finset (Cell r c)) (x : Cell r c) :
    revelation (detCh fun θ => shot (b θ) H x) ≤ 2 * k + 1 := by
  have := revelation_le_card _ (detCh_nonneg (fun θ => shot (b θ) H x))
    (detCh_sum (fun θ => shot (b θ) H x))
  rw [card_outcome] at this
  exact_mod_cast this

/-- With one shot as experience, no agent hits with its next shot with probability above
`(2k+1) · s₀` (T1). -/
theorem shot_hit_bound (π : Θ → ℝ) (b : Θ → Board r c k) (H : Finset (Cell r c))
    (x : Cell r c) (Q : Outcome k → Cell r c → ℝ) [Nonempty (Cell r c)]
    (hπ : ∀ θ, 0 ≤ π θ) (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    success π (hitGain b) (detCh fun θ => shot (b θ) H x) Q ≤
      (2 * k + 1) * blindValue π (hitGain b) :=
  (experience_theorem π (hitGain b) _ Q hπ (hitGain_nonneg b) (detCh_nonneg _) hQ hQ1).trans
    (mul_le_mul_of_nonneg_right (shot_revelation_le b H x)
      (blindValue_nonneg hπ (hitGain_nonneg b)))

/-- If every ship has at least two tiles, the first shot cannot sink a ship. -/
theorem first_shot_not_sunk (b : Board r c k) (hb : ∀ i, 2 ≤ (b i).card) (x : Cell r c)
    (i : Fin k) : shot b ∅ x ≠ some (i, true) := by
  unfold shot
  rcases hitShip b x with _ | j
  · simp
  · intro h
    simp only [insert_empty, Option.some.injEq, Prod.mk.injEq] at h
    obtain ⟨-, hsub⟩ := h
    have h1 := card_le_card (of_decide_eq_true hsub)
    have h2 := hb j
    rw [card_singleton] at h1
    omega

/-- **The first shot reveals at most `log₂ (k+1)` bits** when every ship has at least two tiles
(`log₂ 5` in the game). -/
theorem first_shot_revelation_le (b : Θ → Board r c k) (hb : ∀ θ i, 2 ≤ (b θ i).card)
    (x : Cell r c) : revelation (detCh fun θ => shot (b θ) ∅ x) ≤ k + 1 := by
  have h := revelation_det (fun θ => shot (b θ) ∅ x)
  have hsub : univ.image (fun θ => shot (b θ) ∅ x) ⊆
      insert none (univ.image fun i : Fin k => some (i, false)) := by
    intro o ho
    obtain ⟨θ, -, rfl⟩ := mem_image.mp ho
    rcases hs : shot (b θ) ∅ x with _ | ⟨i, s⟩
    · exact mem_insert_self _ _
    · cases s
      · exact mem_insert_of_mem (mem_image.mpr ⟨i, mem_univ _, rfl⟩)
      · exact absurd hs (first_shot_not_sunk (b θ) (hb θ) x i)
  have hcard := (card_le_card hsub).trans (card_insert_le _ _)
  have hk : (univ.image fun i : Fin k => (some (i, false) : Outcome k)).card = k := by
    rw [card_image_of_injective _ (fun i j hij => by simpa using hij)]; simp
  rw [hk] at hcard
  unfold detCh
  rw [h]
  have : ((univ.image fun θ => shot (b θ) ∅ x).card : ℝ) ≤ (k + 1 : ℕ) := by exact_mod_cast hcard
  simpa using this

/-! ### Adaptive sequences of shots and questions -/

/-- Observations of a round: a shot outcome or a question's answer. -/
abbrev Obs (k : ℕ) := Outcome k ⊕ Bool

/-- The deterministic round kernel of an experiment schedule `e`: at round `t`, given the history
`h`, the world `θ` produces the observation `e t h θ`. -/
def step (e : (t : ℕ) → (Fin t → Obs k) → Θ → Obs k) (t : ℕ) (θ : Θ) (h : Fin t → Obs k)
    (o : Obs k) : ℝ := if e t h θ = o then 1 else 0

omit [Fintype Θ] [Nonempty Θ] in
lemma step_nonneg (e : (t : ℕ) → (Fin t → Obs k) → Θ → Obs k) (t : ℕ) (θ : Θ)
    (h : Fin t → Obs k) (o : Obs k) : 0 ≤ step e t θ h o := by
  unfold step; split_ifs <;> norm_num

/-- Per-round bound for a schedule in which round `t` is a shot when `isShot t` and a
yes/no question otherwise. -/
def roundBound (k : ℕ) (isShot : ℕ → Bool) (t : ℕ) : ℝ := if isShot t then 2 * k + 1 else 2

/-- **Chain rule for Battleship.** If round `t` is a shot (outcome in `Outcome k`) when
`isShot t` and a yes/no question otherwise, whatever the history, then the `n`-round revelation
factor is at most `∏_{t<n} (2k+1 or 2)`. -/
theorem schedule_revelation_le (e : (t : ℕ) → (Fin t → Obs k) → Θ → Obs k)
    (isShot : ℕ → Bool)
    (hshot : ∀ t h θ, isShot t = true → ∃ o, e t h θ = Sum.inl o)
    (hq : ∀ t h θ, isShot t = false → ∃ a, e t h θ = Sum.inr a) (n : ℕ) :
    revelation (adaptiveKernel (step e) n) ≤ ∏ t ∈ range n, roundBound k isShot t := by
  refine chain_rule_rounds (step e) (step_nonneg e) (roundBound k isShot) (fun t h => ?_) n
  have hrev := revelation_det (e t h)
  have hfun : (fun θ o => step e t θ h o) = fun θ o => if e t h θ = o then (1 : ℝ) else 0 := rfl
  rw [hfun, hrev]
  unfold roundBound
  cases hs : isShot t
  · have hsub : univ.image (e t h) ⊆ univ.image (Sum.inr : Bool → Obs k) := by
      intro o ho
      obtain ⟨θ, -, rfl⟩ := mem_image.mp ho
      obtain ⟨a, ha⟩ := hq t h θ hs
      rw [ha]; exact mem_image_of_mem _ (mem_univ a)
    have hc := card_le_card hsub
    rw [card_image_of_injective _ Sum.inr_injective] at hc
    simp only [Bool.false_eq_true, ↓reduceIte]
    have : ((univ.image (e t h)).card : ℝ) ≤ (Fintype.card Bool : ℕ) := by exact_mod_cast hc
    simpa using this
  · have hsub : univ.image (e t h) ⊆ univ.image (Sum.inl : Outcome k → Obs k) := by
      intro o ho
      obtain ⟨θ, -, rfl⟩ := mem_image.mp ho
      obtain ⟨a, ha⟩ := hshot t h θ hs
      rw [ha]; exact mem_image_of_mem _ (mem_univ a)
    have hc := card_le_card hsub
    rw [card_image_of_injective _ Sum.inl_injective] at hc
    simp only [↓reduceIte]
    have : ((univ.image (e t h)).card : ℝ) ≤ (Fintype.card (Outcome k) : ℕ) := by
      exact_mod_cast hc
    rw [card_outcome] at this
    exact_mod_cast this

/-- **Battleship ceiling.** For any deterministic adaptive schedule of shots and questions and
any terminal policy `Q` (e.g. the next shot) for any goal `S` (e.g. `hitGain b`), the success is
at most `∏_{t<n} (2k+1 or 2) · s₀` (T1 + the chain rule). -/
theorem battleship_ceiling {A : Type*} [Fintype A] [Nonempty A] (π : Θ → ℝ) (S : Θ → A → ℝ)
    (e : (t : ℕ) → (Fin t → Obs k) → Θ → Obs k) (isShot : ℕ → Bool)
    (hshot : ∀ t h θ, isShot t = true → ∃ o, e t h θ = Sum.inl o)
    (hq : ∀ t h θ, isShot t = false → ∃ a, e t h θ = Sum.inr a) (n : ℕ)
    (Q : (Fin n → Obs k) → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a)
    (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    success π S (adaptiveKernel (step e) n) Q ≤
      (∏ t ∈ range n, roundBound k isShot t) * blindValue π S :=
  (experience_theorem π S _ Q hπ hS (adaptiveKernel_nonneg _ (step_nonneg e) n) hQ hQ1).trans
    (mul_le_mul_of_nonneg_right (schedule_revelation_le e isShot hshot hq n)
      (blindValue_nonneg hπ hS))

/-- The product of round bounds is `(2k+1)^{#shots} · 2^{#questions}`. -/
theorem prod_roundBound (isShot : ℕ → Bool) (n : ℕ) :
    ∏ t ∈ range n, roundBound k isShot t =
      (2 * k + 1 : ℝ) ^ ((range n).filter (fun t => isShot t = true)).card *
        2 ^ ((range n).filter (fun t => ¬ isShot t = true)).card := by
  unfold roundBound
  rw [prod_ite, prod_const, prod_const]

/-- **Battleship ceiling, counting form:** success `≤ (2k+1)^{#shots} · 2^{#questions} · s₀`
(`9^t 2^q s₀` in the game). -/
theorem battleship_ceiling_pow {A : Type*} [Fintype A] [Nonempty A] (π : Θ → ℝ)
    (S : Θ → A → ℝ) (e : (t : ℕ) → (Fin t → Obs k) → Θ → Obs k) (isShot : ℕ → Bool)
    (hshot : ∀ t h θ, isShot t = true → ∃ o, e t h θ = Sum.inl o)
    (hq : ∀ t h θ, isShot t = false → ∃ a, e t h θ = Sum.inr a) (n : ℕ)
    (Q : (Fin n → Obs k) → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a)
    (hQ : ∀ o a, 0 ≤ Q o a) (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    success π S (adaptiveKernel (step e) n) Q ≤
      (2 * k + 1 : ℝ) ^ ((range n).filter (fun t => isShot t = true)).card *
        2 ^ ((range n).filter (fun t => ¬ isShot t = true)).card * blindValue π S := by
  rw [← prod_roundBound]
  exact battleship_ceiling π S e isShot hshot hq n Q hπ hS hQ hQ1

end General

/-! ### The exact instance: a `1 × 5` strip with one ship of length two -/

section Strip

/-- World `θ : Fin 4`: the ship occupies tiles `θ` and `θ + 1` of the strip. -/
def strip (θ : Fin 4) : Board 1 5 1 := fun _ => {(0, θ.castSucc), (0, θ.succ)}

lemma mem_occupied_strip (θ : Fin 4) (a : Cell 1 5) :
    a ∈ occupied (strip θ) ↔ (a.2.val = θ.val ∨ a.2.val = θ.val + 1) := by
  revert θ a; decide

/-- First-shot outcomes on the strip: water or (non-sinking) hit. -/
lemma shot_strip (θ : Fin 4) (x : Cell 1 5) :
    shot (strip θ) ∅ x =
      if x.2.val = θ.val ∨ x.2.val = θ.val + 1 then some (0, false) else none := by
  revert θ x; decide

/-- Supremum over the five tiles as an explicit maximum. -/
lemma sup'_cell (f : Cell 1 5 → ℝ) :
    univ.sup' univ_nonempty f =
      max (f (0, 0)) (max (f (0, 1)) (max (f (0, 2)) (max (f (0, 3)) (f (0, 4))))) := by
  apply le_antisymm
  · refine sup'_le _ _ fun a _ => ?_
    obtain ⟨i, j⟩ := a
    fin_cases i; fin_cases j <;> simp
  · simp only [max_le_iff]
    exact ⟨le_sup' f (mem_univ _), le_sup' f (mem_univ _), le_sup' f (mem_univ _),
      le_sup' f (mem_univ _), le_sup' f (mem_univ _)⟩

/-- Uniform prior on the four ship positions. -/
noncomputable def sπ : Fin 4 → ℝ := unifPrior (Fin 4)

lemma sπ_eq (θ : Fin 4) : sπ θ = 1 / 4 := by simp [sπ, unifPrior]

/-- **Blind value `s₀ = 1/2`** (the three inner tiles are each hit with probability `1/2`). -/
theorem strip_blind : blindValue sπ (hitGain strip) = 1 / 2 := by
  unfold blindValue
  rw [sup'_cell]
  simp only [hitGain, mem_occupied_strip, sπ_eq, Fin.sum_univ_four]
  norm_num

/-- **Full-information value `s_full = 1`.** -/
theorem strip_full : fullValue sπ (hitGain strip) = 1 := by
  unfold fullValue
  simp only [sup'_cell, hitGain, mem_occupied_strip, sπ_eq, Fin.sum_univ_four]
  norm_num

/-- The question "is the ship in the left part (position 0 or 1)?". -/
def leftQ (θ : Fin 4) : Bool := decide (θ.val ≤ 1)

/-- **One question, one bit, fully converted:** `Λ = 2` and `s* = 1 = Λ · s₀`
(`Γ* = R = 1` bit, the control ceiling `log₂ (1/s₀)`). -/
theorem strip_question :
    revelation (detCh leftQ) = 2 ∧ bayesValue sπ (hitGain strip) (detCh leftQ) = 1 ∧
      bayesValue sπ (hitGain strip) (detCh leftQ) =
        revelation (detCh leftQ) * blindValue sπ (hitGain strip) := by
  have hrev : revelation (detCh leftQ) = 2 :=
    question_revelation_eq_two leftQ ⟨0, by decide⟩ ⟨3, by decide⟩
  have hval : bayesValue sπ (hitGain strip) (detCh leftQ) = 1 := by
    unfold bayesValue
    simp only [Fintype.sum_bool, sup'_cell, detCh, leftQ, hitGain, mem_occupied_strip, sπ_eq,
      Fin.sum_univ_four]
    norm_num
  refine ⟨hrev, hval, ?_⟩
  rw [hval, hrev, strip_blind]; norm_num

/-- **Value of `r` bits on the strip (upper half of `V(L) = min(L/2, 1)`):** every stochastic
channel with `Λ(P) ≤ L` has `s* ≤ L/2` and `s* ≤ 1`. With `strip_question` (`L = 2`) the
converse is attained at the corner budget. -/
theorem strip_value_le {O : Type*} [Fintype O] (P : Fin 4 → O → ℝ) (L : ℝ)
    (hP : ∀ θ o, 0 ≤ P θ o) (hP1 : ∀ θ, ∑ o, P θ o = 1) (hL : revelation P ≤ L) :
    bayesValue sπ (hitGain strip) P ≤ L / 2 ∧ bayesValue sπ (hitGain strip) P ≤ 1 := by
  have h := budget_value_le sπ (hitGain strip) P L (fun θ => by rw [sπ_eq]; norm_num)
    (hitGain_nonneg strip) hP hP1 hL
  rw [strip_blind, strip_full] at h
  exact ⟨by linarith [h.1], h.2⟩

/-- Goal after a first shot at `x`: the second shot, at another tile, hits. -/
noncomputable def hitNew (x : Cell 1 5) (θ : Fin 4) (a : Cell 1 5) : ℝ :=
  if a ≠ x ∧ a ∈ occupied (strip θ) then 1 else 0

/-- The first-shot channel at tile `x`. -/
def shotCh (x : Cell 1 5) : Fin 4 → Outcome 1 → ℝ := detCh fun θ => shot (strip θ) ∅ x

/-- **A shot is a one-bit experiment whose bit is partly used up.** For every first shot `x`:
`Λ = 2` (water or hit; nothing can be sunk), the blind value of "the second shot hits" is `1/2`,
and its Bayes value is `1/2` for the centre tile and `3/4` otherwise
(`Γ* = 0` resp. `log₂ (3/2) < R = 1`). -/
theorem strip_shot (x : Cell 1 5) :
    revelation (shotCh x) = 2 ∧ blindValue sπ (hitNew x) = 1 / 2 ∧
      bayesValue sπ (hitNew x) (shotCh x) = if x = (0, 2) then 1 / 2 else 3 / 4 := by
  obtain ⟨i, j⟩ := x
  fin_cases i
  refine ⟨?_, ?_, ?_⟩
  · unfold shotCh detCh
    rw [revelation_det]
    simp only [shot_strip]
    norm_cast
    fin_cases j <;> decide
  · unfold blindValue
    rw [sup'_cell]
    fin_cases j <;>
      simp [hitNew, mem_occupied_strip, sπ_eq, Fin.sum_univ_four] <;> norm_num
  · unfold bayesValue shotCh detCh
    simp only [Fintype.sum_option, Fintype.sum_prod_type, Fin.sum_univ_one, Fintype.sum_bool,
      sup'_cell, shot_strip]
    fin_cases j <;>
      simp [hitNew, mem_occupied_strip, sπ_eq, Fin.sum_univ_four] <;> norm_num

end Strip

end Battleship
end MTI
