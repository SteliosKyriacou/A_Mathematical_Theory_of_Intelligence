import MTI.Extensions
import MTI.Wordle

/-!
# Deterministic guessing games and the Wordle ceiling

A deterministic adaptive guessing game: worlds `θ : Θ` (the hidden answer), a set of guesses
`G` (need not be finite), a deterministic feedback `fb : G → Θ → Pat` with a finite pattern set,
an injective naming `w : Θ → G` of the answers, and a deterministic adaptive strategy
`guess t h` (the guess at round `t` after the feedback history `h : Fin t → Pat`).

* `hist_kernel`: the `t`-round experience channel of the strategy (the paper's adaptive kernel)
  is the deterministic channel `θ ↦ hist t θ`;
* `guessing_ceiling`: under the uniform prior, `Pr[solved within t+1 guesses] ≤ |Pat|^t / |Θ|`
  — proved by instantiating T1 (`experience_theorem_det`) and the chain rule;
* `guessing_ceiling_image`: the sharper `≤ #{distinct histories} / |Θ|`, and for `t = 1` the
  guess-2 form `≤ n(g)/|Θ|`, `n(g)` = number of distinct patterns of the first guess;
* `consistent_attains`: a consistent final guess attains `#{distinct histories}/|Θ|` exactly;
* `wordle_ceiling`, `wordle_ceiling_two`: the instantiation with the verified Wordle kernel
  (`|Pat| = 3^5 = 243`).
-/

open Finset

namespace MTI

section Guessing

variable {Θ G Pat : Type*} [Fintype Θ] [Nonempty Θ] [Fintype Pat] [DecidableEq Pat]
variable (fb : G → Θ → Pat) (guess : (t : ℕ) → (Fin t → Pat) → G)

/-- Feedback received at round `s` in world `θ` (well-founded recursion on `s`). -/
def pat (θ : Θ) : ℕ → Pat
  | s => fb (guess s (fun i : Fin s => pat θ i.val)) θ
decreasing_by exact i.isLt

/-- The history after `t` rounds. -/
def hist (t : ℕ) (θ : Θ) : Fin t → Pat := fun i => pat fb guess θ i.val

lemma pat_eq (θ : Θ) (s : ℕ) : pat fb guess θ s = fb (guess s (hist fb guess s θ)) θ := by
  rw [pat]; rfl

/-- Round-`t` experience kernel of the strategy. -/
def stepK (t : ℕ) (θ : Θ) (h : Fin t → Pat) (o : Pat) : ℝ := if fb (guess t h) θ = o then 1 else 0

lemma eq_iff_init_last {t : ℕ} (h h' : Fin (t + 1) → Pat) :
    h = h' ↔ Fin.init h = Fin.init h' ∧ h (Fin.last t) = h' (Fin.last t) := by
  constructor
  · rintro rfl; exact ⟨rfl, rfl⟩
  · rintro ⟨h1, h2⟩
    rw [← Fin.snoc_init_self h, ← Fin.snoc_init_self h', h1, h2]

/-- The adaptive kernel of the paper (`adaptiveKernel`) for a deterministic strategy is the
deterministic channel `θ ↦ hist t θ`. -/
theorem hist_kernel : ∀ (t : ℕ) (θ : Θ) (h : Fin t → Pat),
    adaptiveKernel (stepK fb guess) t θ h = if hist fb guess t θ = h then 1 else 0
  | 0, θ, h => by
      simp only [adaptiveKernel]
      rw [if_pos (funext fun i => i.elim0)]
  | t + 1, θ, h => by
      simp only [adaptiveKernel]
      rw [hist_kernel t θ (Fin.init h), stepK]
      have hinit : Fin.init (hist fb guess (t + 1) θ) = hist fb guess t θ := rfl
      have hlast : hist fb guess (t + 1) θ (Fin.last t) = fb (guess t (hist fb guess t θ)) θ :=
        pat_eq fb guess θ t
      have key : (hist fb guess (t + 1) θ = h) ↔ (hist fb guess t θ = Fin.init h ∧
          fb (guess t (hist fb guess t θ)) θ = h (Fin.last t)) := by
        rw [eq_iff_init_last, hinit, hlast]
      by_cases h1 : hist fb guess t θ = Fin.init h
      · rw [if_pos h1, one_mul]
        by_cases h2 : fb (guess t (Fin.init h)) θ = h (Fin.last t)
        · rw [if_pos h2, if_pos (key.mpr ⟨h1, by rw [h1]; exact h2⟩)]
        · rw [if_neg h2, if_neg (fun e => h2 (by have := (key.mp e).2; rw [h1] at this; exact this))]
      · rw [if_neg h1, zero_mul, if_neg (fun e => h1 (key.mp e).1)]

theorem revelation_hist (t : ℕ) :
    revelation (adaptiveKernel (stepK fb guess) t) = (univ.image (hist fb guess t)).card := by
  rw [← revelation_det]
  congr 1
  funext θ h
  exact hist_kernel fb guess t θ h

/-- Solved within `t+1` guesses (rounds `0..t`). -/
def solvedWithin (w : Θ → G) (t : ℕ) (θ : Θ) : Prop :=
  ∃ s ≤ t, guess s (hist fb guess s θ) = w θ

open Classical in
/-- Padded final guess: if an all-green pattern occurs in the history at round `s`, repeat the
guess of round `s`, otherwise play the round-`t` guess. -/
noncomputable def padded (allGreen : Pat) (t : ℕ) (h : Fin t → Pat) : G :=
  if hx : ∃ s : Fin t, h s = allGreen then
    guess (Classical.choose hx).val (fun i : Fin (Classical.choose hx).val =>
      h ⟨i.val, i.isLt.trans (Classical.choose hx).isLt⟩)
  else guess t h

variable (w : Θ → G) (allGreen : Pat) (hG : ∀ g θ, fb g θ = allGreen ↔ g = w θ)
include hG

/-- Padding: the event "solved within `t+1` guesses" equals the event "the padded final guess
names the answer". -/
theorem solvedWithin_iff (t : ℕ) (θ : Θ) :
    solvedWithin fb guess w t θ ↔ padded guess allGreen t (hist fb guess t θ) = w θ := by
  classical
  unfold padded
  split_ifs with hx
  · set s := Classical.choose hx
    have hs : hist fb guess t θ s = allGreen := Classical.choose_spec hx
    have hpre : (fun i : Fin s.val => hist fb guess t θ ⟨i.val, i.isLt.trans s.isLt⟩) =
        hist fb guess s.val θ := rfl
    rw [hpre]
    have hsol : guess s.val (hist fb guess s.val θ) = w θ := by
      rw [← hG]; have := hs; simp only [hist] at this; rw [pat_eq] at this; exact this
    exact ⟨fun _ => hsol, fun _ => ⟨s.val, s.isLt.le, hsol⟩⟩
  · push Not at hx
    constructor
    · rintro ⟨s, hst, hs⟩
      rcases lt_or_eq_of_le hst with hlt | rfl
      · exfalso; apply hx ⟨s, hlt⟩
        show pat fb guess θ s = allGreen
        rw [pat_eq, hG]; exact hs
      · exact hs
    · intro h; exact ⟨t, le_rfl, h⟩

omit hG in
lemma blindValue_naming [DecidableEq Θ] (hw : Function.Injective w) :
    blindValue (unifPrior Θ) (fun θ (a : Option Θ) => if a = some θ then (1 : ℝ) else 0) ≤
      1 / Fintype.card Θ := by
  refine sup'_le _ _ fun a _ => ?_
  cases a with
  | none => simp [unifPrior]
  | some θ₀ => simp [unifPrior]

open Classical in
/-- **Ceiling for deterministic guessing games** (T1 + chain rule instantiated).  Under the
uniform prior, a deterministic adaptive strategy solves within `t+1` guesses with probability
at most `#{distinct `t`-round histories} / |Θ|` and hence at most `|Pat|^t / |Θ|`. -/
theorem guessing_ceiling_image [DecidableEq Θ] (hw : Function.Injective w) (t : ℕ) :
    (1 / (Fintype.card Θ : ℝ)) * (univ.filter fun θ => solvedWithin fb guess w t θ).card ≤
      (univ.image (hist fb guess t)).card / Fintype.card Θ := by
  classical
  -- name a guess by the answer it spells, if any
  let name : G → Option Θ := fun g => if hx : ∃ θ, w θ = g then some (Classical.choose hx) else none
  have hname : ∀ g θ, name g = some θ ↔ g = w θ := by
    intro g θ
    simp only [name]
    split_ifs with hx
    · constructor
      · intro h; cases h; exact (Classical.choose_spec hx).symm
      · rintro rfl; exact congrArg some (hw (Classical.choose_spec hx))
    · simp only [false_iff]; rintro rfl; exact hx ⟨θ, rfl⟩
  let S : Θ → Option Θ → ℝ := fun θ a => if a = some θ then 1 else 0
  let f : (Fin t → Pat) → Option Θ := fun h => name (padded guess allGreen t h)
  have hT1 := experience_theorem_det (unifPrior Θ) S (adaptiveKernel (stepK fb guess) t) f
    (fun _ => by simp [unifPrior]) (fun θ a => by simp only [S]; split_ifs <;> norm_num)
    (adaptiveKernel_nonneg _ (fun t θ h o => by unfold stepK; split_ifs <;> norm_num) t)
  have hL : ∑ θ, unifPrior Θ θ *
      ∑ h, adaptiveKernel (stepK fb guess) t θ h * S θ (f h) =
      (1 / (Fintype.card Θ : ℝ)) * (univ.filter fun θ => solvedWithin fb guess w t θ).card := by
    simp_rw [hist_kernel, ite_mul, one_mul, zero_mul, sum_ite_eq, mem_univ, ite_true]
    simp only [unifPrior, S, f, hname, ← solvedWithin_iff fb guess w allGreen hG]
    rw [← mul_sum]
    simp
  rw [hL] at hT1
  refine hT1.trans ?_
  rw [revelation_hist, div_eq_mul_one_div]
  exact mul_le_mul_of_nonneg_left (blindValue_naming w hw) (Nat.cast_nonneg _)

open Classical in
/-- **`|Pat|^t / |Θ|` form.** -/
theorem guessing_ceiling [DecidableEq Θ] (hw : Function.Injective w) (t : ℕ) :
    (1 / (Fintype.card Θ : ℝ)) * (univ.filter fun θ => solvedWithin fb guess w t θ).card ≤
      (Fintype.card Pat : ℝ) ^ t / Fintype.card Θ := by
  refine (guessing_ceiling_image fb guess w allGreen hG hw t).trans ?_
  apply div_le_div_of_nonneg_right _ (Nat.cast_nonneg _)
  calc ((univ.image (hist fb guess t)).card : ℝ) ≤ (Fintype.card (Fin t → Pat) : ℝ) := by
        exact_mod_cast card_le_univ _
    _ = (Fintype.card Pat : ℝ) ^ t := by simp

open Classical in
/-- **Guess-2 form.** With one round of feedback the ceiling is `n(g)/|Θ|`, where
`n(g)` is the number of distinct patterns that the first guess `g` produces over the answers. -/
theorem guessing_ceiling_two [DecidableEq Θ] (hw : Function.Injective w) :
    (1 / (Fintype.card Θ : ℝ)) * (univ.filter fun θ => solvedWithin fb guess w 1 θ).card ≤
      (univ.image (fb (guess 0 Fin.elim0))).card / Fintype.card Θ := by
  refine (guessing_ceiling_image fb guess w allGreen hG hw 1).trans (le_of_eq ?_)
  congr 2
  have : hist fb guess 1 = (fun p : Pat => fun _ : Fin 1 => p) ∘ fb (guess 0 Fin.elim0) := by
    funext θ i
    rw [Fin.fin_one_eq_zero i]
    show pat fb guess θ 0 = _
    rw [pat_eq]
    simp only [Function.comp]
    congr 2
    funext j; exact j.elim0
  rw [this, ← image_image, card_image_of_injective]
  intro p q h; exact congrFun h 0

omit hG in
open Classical in
/-- **Consistent agents attain the ceiling** (paper Prop. "consistent agents convert
perfectly"): if the final guess after every history is an answer consistent with that history,
then exactly one answer per history is solved, i.e. success `= #{histories}/|Θ| = Λ · s₀`. -/
theorem consistent_attains {H : Type*} [DecidableEq H] (e : Θ → H) (q : H → G)
    (hw : Function.Injective w) (hq : ∀ θ, ∃ θ', e θ' = e θ ∧ q (e θ) = w θ') :
    (univ.filter fun θ => q (e θ) = w θ).card = (univ.image e).card := by
  classical
  apply card_bij (fun θ _ => e θ)
  · intro θ _; exact mem_image_of_mem e (mem_univ θ)
  · intro θ₁ h₁ θ₂ h₂ he
    simp only [mem_filter, mem_univ, true_and] at h₁ h₂
    exact hw (h₁.symm.trans (he ▸ h₂))
  · intro h hh
    obtain ⟨θ, _, rfl⟩ := mem_image.mp hh
    obtain ⟨θ', he, hq'⟩ := hq θ
    exact ⟨θ', by simp [he, hq'], he⟩

end Guessing

/-! ## Instantiation with the verified Wordle kernel -/

namespace Wordle

instance : Fintype Color where
  elems := {.green, .yellow, .gray}
  complete := fun c => by cases c <;> simp

theorem card_pattern : Fintype.card (Fin 5 → Color) = 243 := by
  rw [Fintype.card_fun, Fintype.card_fin]; rfl

theorem feedback_allGreen_iff (g a : Word 5) : feedback g a = (fun _ => .green) ↔ g = a := by
  constructor
  · intro h; funext i; exact (feedback_green_iff g a i).mp (congrFun h i)
  · rintro rfl; exact feedback_self g

open Classical in
/-- **Wordle ceiling (machine-checked).** For any list of `M` distinct answers (`w` injective)
with the uniform prior and any deterministic adaptive strategy, the probability of solving
within `t+1` guesses is at most `243^t / M`. -/
theorem wordle_ceiling {M : ℕ} [NeZero M] (w : Fin M → Word 5) (hw : Function.Injective w)
    (guess : (t : ℕ) → (Fin t → (Fin 5 → Color)) → Word 5) (t : ℕ) :
    (1 / (M : ℝ)) * (univ.filter fun θ =>
        solvedWithin (fun g θ => feedback g (w θ)) guess w t θ).card ≤ (243 : ℝ) ^ t / M := by
  have := guessing_ceiling (fun g θ => feedback g (w θ)) guess w (fun _ => .green)
    (fun g θ => feedback_allGreen_iff g (w θ)) hw t
  rw [card_pattern, Fintype.card_fin] at this
  push_cast at this
  exact this

open Classical in
/-- **Wordle guess-2 ceiling (machine-checked).** Within two guesses the success probability is
at most `n(g)/M`, where `g` is the first guess and `n(g)` the number of distinct feedback
patterns it produces over the `M` answers (`n(trace) = 150` for the 2315-word list, computed
outside Lean). -/
theorem wordle_ceiling_two {M : ℕ} [NeZero M] (w : Fin M → Word 5) (hw : Function.Injective w)
    (guess : (t : ℕ) → (Fin t → (Fin 5 → Color)) → Word 5) :
    (1 / (M : ℝ)) * (univ.filter fun θ =>
        solvedWithin (fun g θ => feedback g (w θ)) guess w 1 θ).card ≤
      (univ.image fun θ => feedback (guess 0 Fin.elim0) (w θ)).card / M := by
  have := guessing_ceiling_two (fun g θ => feedback g (w θ)) guess w (fun _ => .green)
    (fun g θ => feedback_allGreen_iff g (w θ)) hw
  simpa using this

end Wordle

end MTI
