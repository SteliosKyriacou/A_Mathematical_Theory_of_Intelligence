import Mathlib

/-!
# A verified Wordle feedback kernel

Words of length `n` are `Fin n → Char` (Wordle: `n = 5`).

Standard rules: position `i` is green iff `guess i = answer i`.  Then the non-green guess
positions are scanned left to right; a non-green position with letter `c` is yellow iff the
answer still has an unconsumed non-green occurrence of `c` (each yellow consumes one),
otherwise gray.  Closed form used here: a non-green position `i` is yellow iff
`rank i < avail (guess i)`, where `rank i` = number of earlier non-green guess positions with
the same letter and `avail c` = number of non-green answer positions holding `c`
(this is exactly the number of occurrences left after `rank i` consumptions).
-/

open Finset

namespace MTI.Wordle

inductive Color
  | green
  | yellow
  | gray
  deriving DecidableEq, Repr

abbrev Word (n : ℕ) := Fin n → Char

variable {n : ℕ}

/-- Number of earlier non-green guess positions carrying the same letter as position `i`. -/
def rank (g a : Word n) (i : Fin n) : ℕ :=
  #(univ.filter fun j => j < i ∧ g j = g i ∧ g j ≠ a j)

/-- Number of non-green answer positions carrying letter `c`. -/
def avail (g a : Word n) (c : Char) : ℕ :=
  #(univ.filter fun j => a j = c ∧ g j ≠ a j)

/-- Wordle feedback of guess `g` against answer `a`. -/
def feedback (g a : Word n) : Fin n → Color := fun i =>
  if g i = a i then .green
  else if rank g a i < avail g a (g i) then .yellow else .gray

/-- Number of occurrences of letter `c` in a word. -/
def count (w : Word n) (c : Char) : ℕ := #(univ.filter fun i => w i = c)

/-! ### (a), (b) -/

/-- (a) Guessing the answer gives all green. -/
theorem feedback_self (w : Word n) : feedback w w = fun _ => .green := by
  funext i; simp [feedback]

/-- (b) Position `i` is green iff the letters agree. -/
theorem feedback_green_iff (g a : Word n) (i : Fin n) :
    feedback g a i = .green ↔ g i = a i := by
  unfold feedback
  split_ifs with h1 h2 <;> simp_all

/-! ### (c) multiset specification -/

/-- Combinatorial core: among the positions satisfying `p`, those whose `p`-rank is `< t`
number exactly `min #p t`. -/
theorem card_rank_lt (p : Fin n → Prop) [DecidablePred p] (t : ℕ) :
    #(univ.filter fun i => p i ∧ #(univ.filter fun j => j < i ∧ p j) < t) =
      min #(univ.filter p) t := by
  set P := univ.filter p with hP
  set r : Fin n → ℕ := fun i => #(univ.filter fun j => j < i ∧ p j) with hr
  have hsub : ∀ i, (univ.filter fun j => j < i ∧ p j) ⊆ P := fun i j hj => by
    simp only [mem_filter, mem_univ, true_and, hP] at hj ⊢; exact hj.2
  have hlt : ∀ i ∈ P, r i < #P := by
    intro i hi
    apply card_lt_card
    rw [ssubset_iff_of_subset (hsub i)]
    exact ⟨i, hi, by simp⟩
  have hmono : ∀ i j, i < j → p i → r i < r j := by
    intro i j hij hpi
    apply card_lt_card
    rw [ssubset_iff_of_subset]
    · exact ⟨i, by simp [hij, hpi], by simp⟩
    · intro k hk
      simp only [mem_filter, mem_univ, true_and] at hk ⊢
      exact ⟨hk.1.trans hij, hk.2⟩
  have hinj : Set.InjOn r P := by
    intro i hi j hj hij
    simp only [coe_filter, mem_univ, true_and, Set.mem_setOf_eq, hP] at hi hj
    rcases lt_trichotomy i j with h | h | h
    · exact absurd hij (hmono i j h hi).ne
    · exact h
    · exact absurd hij (hmono j i h hj).ne'
  have himage : P.image r = range #P := by
    apply eq_of_subset_of_card_le
    · intro x hx
      obtain ⟨i, hi, rfl⟩ := mem_image.mp hx
      exact mem_range.mpr (hlt i hi)
    · rw [card_range, card_image_of_injOn hinj]
  have hfilt : (univ.filter fun i => p i ∧ r i < t) = P.filter fun i => r i < t := by
    ext i; simp [hP]
  change #(univ.filter fun i => p i ∧ r i < t) = min #P t
  rw [hfilt, ← card_image_of_injOn (hinj.mono (coe_subset.mpr (filter_subset _ _)))]
  have : (P.filter fun i => r i < t).image r = (range #P).filter fun x => x < t := by
    rw [← himage]; ext x; simp only [mem_image, mem_filter]
    constructor
    · rintro ⟨i, ⟨hi, hit⟩, rfl⟩; exact ⟨⟨i, hi, rfl⟩, hit⟩
    · rintro ⟨⟨i, hi, rfl⟩, hit⟩; exact ⟨i, ⟨hi, hit⟩, rfl⟩
  rw [this]
  have : (range #P).filter (fun x => x < t) = range (min #P t) := by
    ext x; simp only [mem_filter, mem_range]; omega
  rw [this, card_range]

/-- Split a filtered card along a second predicate. -/
lemma card_split (q r : Fin n → Prop) [DecidablePred q] [DecidablePred r] :
    #(univ.filter q) = #(univ.filter fun i => q i ∧ r i) + #(univ.filter fun i => q i ∧ ¬ r i) := by
  rw [← card_filter_add_card_filter_not (s := univ.filter q) r, filter_filter, filter_filter]

/-- (c) **Multiset specification.** For every letter `c`, the number of non-gray guess positions
holding `c` equals `min (count c guess) (count c answer)`. -/
theorem nongray_count (g a : Word n) (c : Char) :
    #(univ.filter fun i => feedback g a i ≠ .gray ∧ g i = c) = min (count g c) (count a c) := by
  classical
  let p : Fin n → Prop := fun i => g i = c ∧ g i ≠ a i
  have hrank : ∀ i, g i = c →
      rank g a i = #(univ.filter fun j => j < i ∧ p j) := by
    intro i hi
    unfold rank
    congr 1; ext j; simp [p, hi]
  -- split non-gray positions into greens and yellows
  have hsplit : (univ.filter fun i => feedback g a i ≠ .gray ∧ g i = c) =
      (univ.filter fun i => g i = c ∧ g i = a i) ∪
        (univ.filter fun i => p i ∧ #(univ.filter fun j => j < i ∧ p j) < avail g a c) := by
    ext i
    simp only [mem_filter, mem_univ, true_and, mem_union, p]
    by_cases hgi : g i = c
    · rw [← hrank i hgi]
      unfold feedback
      subst hgi
      split_ifs <;> simp_all
    · simp [hgi]
  have hdisj : Disjoint (univ.filter fun i => g i = c ∧ g i = a i)
      (univ.filter fun i => p i ∧ #(univ.filter fun j => j < i ∧ p j) < avail g a c) := by
    rw [disjoint_filter]; intro i _ h1 h2; exact h2.1.2 h1.2
  rw [hsplit, card_union_of_disjoint hdisj, card_rank_lt p]
  have hg : count g c = #(univ.filter fun i => g i = c ∧ g i = a i) + #(univ.filter p) :=
    card_split (fun i => g i = c) (fun i => g i = a i)
  have ha : count a c = #(univ.filter fun i => g i = c ∧ g i = a i) + avail g a c := by
    rw [count, card_split (fun i => a i = c) (fun i => g i = a i), avail]
    congr 2
    ext i; simp only [mem_filter, mem_univ, true_and]
    constructor
    · rintro ⟨h1, h2⟩; exact ⟨h2 ▸ h1, h2⟩
    · rintro ⟨h1, h2⟩; exact ⟨h2 ▸ h1, h2⟩
  rw [hg, ha]
  omega

/-! ### (d), (e) candidate filtering -/

/-- A history is a list of (guess, observed feedback) pairs. -/
abbrev History (n : ℕ) := List (Word n × (Fin n → Color))

/-- `cand` is consistent with `hist` if it reproduces every observed feedback. -/
def consistent (cand : Word n) (hist : History n) : Prop :=
  ∀ p ∈ hist, feedback p.1 cand = p.2

instance (cand : Word n) (hist : History n) : Decidable (consistent cand hist) := by
  unfold consistent; infer_instance

/-- The history generated by playing `guesses` against the true answer `ans`. -/
def history (ans : Word n) (guesses : List (Word n)) : History n :=
  guesses.map fun g => (g, feedback g ans)

/-- (d) **Soundness of candidate filtering**: the true answer is never eliminated. -/
theorem answer_consistent (ans : Word n) (guesses : List (Word n)) :
    consistent ans (history ans guesses) := by
  intro p hp
  obtain ⟨g, _, rfl⟩ := List.mem_map.mp hp
  rfl

/-- Characterisation: `b` survives the history generated by `a` iff `a`, `b` give the same
feedback to every guess played. -/
theorem consistent_history_iff (a b : Word n) (guesses : List (Word n)) :
    consistent b (history a guesses) ↔ ∀ g ∈ guesses, feedback g b = feedback g a := by
  constructor
  · intro h g hg
    exact h (g, feedback g a) (List.mem_map.mpr ⟨g, hg, rfl⟩)
  · intro h p hp
    obtain ⟨g, hg, rfl⟩ := List.mem_map.mp hp
    exact h g hg

/-- (e) **Indistinguishability**: answers giving identical feedback to every guess generate the
same history, hence the same set of consistent candidates. -/
theorem indistinguishable (a b : Word n) (guesses : List (Word n))
    (h : ∀ g ∈ guesses, feedback g a = feedback g b) :
    history a guesses = history b guesses ∧
      ∀ cand, consistent cand (history a guesses) ↔ consistent cand (history b guesses) := by
  have heq : history a guesses = history b guesses := by
    unfold history
    exact List.map_congr_left fun g hg => by rw [h g hg]
  exact ⟨heq, fun _ => by rw [heq]⟩

/-! ### Executable helpers -/

def Color.toChar : Color → Char
  | .green => 'G'
  | .yellow => 'Y'
  | .gray => 'B'

/-- Parse a string of length `n` into a word. -/
def ofString? (n : ℕ) (s : String) : Option (Word n) :=
  let l := s.toList
  if l.length = n then some fun i => l.getD i.val ' ' else none

def feedbackString (g a : Word n) : String :=
  String.ofList ((List.finRange n).map fun i => (feedback g a i).toChar)

-- sanity checks (compiled evaluation at elaboration time; no axioms involved)
#guard feedbackString ((ofString? 5 "speed").get!) ((ofString? 5 "abide").get!) == "BBYBY"
#guard feedbackString ((ofString? 5 "eerie").get!) ((ofString? 5 "there").get!) == "YBYBG"
#guard feedbackString ((ofString? 5 "llama").get!) ((ofString? 5 "hello").get!) == "YYBBB"
#guard feedbackString ((ofString? 5 "crane").get!) ((ofString? 5 "crane").get!) == "GGGGG"

end MTI.Wordle
