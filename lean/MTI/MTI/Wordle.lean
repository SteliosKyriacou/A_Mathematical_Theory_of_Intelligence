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


/-! ### The imperative two-pass algorithm equals the closed form

The usual implementation: pass 1 counts, in a mutable map, the answer letters at non-green
positions; pass 2 scans the guess left to right, marking green positions green and a non-green
position yellow iff the count of its letter is still positive (then decrementing it), gray
otherwise.  `twoPass_eq_feedback` proves that this algorithm computes `feedback`, so the
closed form is pinned down (in particular, duplicate-letter yellows go left to right). -/

/-- Pass 1 (a fold with a mutable count map). -/
def pass1Step (g a : Word n) (cnt : Char → ℕ) (i : ℕ) : Char → ℕ :=
  if h : i < n then
    (if g ⟨i, h⟩ ≠ a ⟨i, h⟩ then Function.update cnt (a ⟨i, h⟩) (cnt (a ⟨i, h⟩) + 1) else cnt)
  else cnt

def pass1 (g a : Word n) : Char → ℕ := (List.range n).foldl (pass1Step g a) (fun _ => 0)

/-- Pass 2 step: state = (remaining counts, colours written so far). -/
def pass2Step (g a : Word n) (st : (Char → ℕ) × (ℕ → Color)) (i : ℕ) :
    (Char → ℕ) × (ℕ → Color) :=
  if h : i < n then
    if g ⟨i, h⟩ = a ⟨i, h⟩ then (st.1, Function.update st.2 i .green)
    else if 0 < st.1 (g ⟨i, h⟩) then
      (Function.update st.1 (g ⟨i, h⟩) (st.1 (g ⟨i, h⟩) - 1), Function.update st.2 i .yellow)
    else (st.1, Function.update st.2 i .gray)
  else st

/-- The imperative two-pass Wordle algorithm. -/
def twoPass (g a : Word n) : Fin n → Color :=
  fun i => ((List.range n).foldl (pass2Step g a) (pass1 g a, fun _ => .gray)).2 i.val

/-- Number of positions `j < k` satisfying `p`. -/
def cntUpTo (p : Fin n → Prop) [DecidablePred p] (k : ℕ) : ℕ :=
  #(univ.filter fun j : Fin n => j.val < k ∧ p j)

lemma cntUpTo_succ (p : Fin n → Prop) [DecidablePred p] (k : ℕ) (hk : k < n) :
    cntUpTo p (k + 1) = cntUpTo p k + if p ⟨k, hk⟩ then 1 else 0 := by
  unfold cntUpTo
  have hsplit : (univ.filter fun j : Fin n => j.val < k + 1 ∧ p j) =
      (univ.filter fun j : Fin n => j.val < k ∧ p j) ∪
        (univ.filter fun j : Fin n => j = ⟨k, hk⟩ ∧ p j) := by
    ext j
    by_cases hp : p j <;>
      simp only [mem_filter, mem_univ, true_and, mem_union, Fin.ext_iff, hp, and_true,
        and_false, or_false] <;> omega
  have hdisj : Disjoint (univ.filter fun j : Fin n => j.val < k ∧ p j)
      (univ.filter fun j : Fin n => j = ⟨k, hk⟩ ∧ p j) := by
    rw [disjoint_filter]; intro j _ h1 h2; rw [h2.1] at h1; exact lt_irrefl _ h1.1
  rw [hsplit, card_union_of_disjoint hdisj]
  congr 1
  by_cases hp : p ⟨k, hk⟩
  · rw [if_pos hp]
    have : (univ.filter fun j : Fin n => j = ⟨k, hk⟩ ∧ p j) = {⟨k, hk⟩} := by
      ext j; simp only [mem_filter, mem_univ, true_and, mem_singleton]
      exact ⟨fun h => h.1, fun h => ⟨h, h ▸ hp⟩⟩
    rw [this, card_singleton]
  · rw [if_neg hp, card_eq_zero, filter_eq_empty_iff]
    rintro j _ ⟨rfl, h⟩; exact hp h

lemma cntUpTo_all (p : Fin n → Prop) [DecidablePred p] : cntUpTo p n = #(univ.filter p) := by
  unfold cntUpTo; congr 1; ext j; simp [j.isLt]

lemma pass1_inv (g a : Word n) : ∀ k, k ≤ n →
    (List.range k).foldl (pass1Step g a) (fun _ => 0) =
      fun c => cntUpTo (fun j => a j = c ∧ g j ≠ a j) k
  | 0, _ => by funext c; simp [cntUpTo]
  | k + 1, hk => by
      rw [List.range_succ, List.foldl_append, pass1_inv g a k (Nat.le_of_succ_le hk)]
      funext c
      simp only [List.foldl_cons, List.foldl_nil, pass1Step, dif_pos (Nat.lt_of_succ_le hk)]
      rw [cntUpTo_succ _ k (Nat.lt_of_succ_le hk)]
      by_cases hg : g ⟨k, Nat.lt_of_succ_le hk⟩ = a ⟨k, Nat.lt_of_succ_le hk⟩
      · simp [hg]
      · rw [if_pos hg]
        by_cases hc : c = a ⟨k, Nat.lt_of_succ_le hk⟩
        · subst hc; simp [hg]
        · rw [Function.update_of_ne hc]
          simp only [ne_eq, hg, not_false_eq_true, and_true]
          rw [if_neg (Ne.symm hc)]; rfl

lemma pass1_eq (g a : Word n) : pass1 g a = fun c => avail g a c := by
  rw [pass1, pass1_inv g a n le_rfl]
  funext c; rw [cntUpTo_all]; rfl

lemma rank_eq_cntUpTo (g a : Word n) (i : Fin n) :
    rank g a i = cntUpTo (fun j => g j = g i ∧ g j ≠ a j) i.val := by
  unfold rank cntUpTo; congr 1

lemma pass2_inv (g a : Word n) : ∀ k, k ≤ n →
    let st := (List.range k).foldl (pass2Step g a) (pass1 g a, fun _ => .gray)
    (∀ c, st.1 c = avail g a c - min (avail g a c) (cntUpTo (fun j => g j = c ∧ g j ≠ a j) k)) ∧
      ∀ j : Fin n, j.val < k → st.2 j.val = feedback g a j
  | 0, _ => by
      refine ⟨fun c => ?_, fun j hj => absurd hj (Nat.not_lt_zero _)⟩
      simp [pass1_eq, cntUpTo]
  | k + 1, hk => by
      have hkn : k < n := Nat.lt_of_succ_le hk
      obtain ⟨ih1, ih2⟩ := pass2_inv g a k (Nat.le_of_succ_le hk)
      intro st
      have hst : st = pass2Step g a
          ((List.range k).foldl (pass2Step g a) (pass1 g a, fun _ => .gray)) k := by
        simp only [st, List.range_succ, List.foldl_append, List.foldl_cons, List.foldl_nil]
      set old := (List.range k).foldl (pass2Step g a) (pass1 g a, fun _ => .gray) with hold
      have hrank : rank g a ⟨k, hkn⟩ = cntUpTo (fun j => g j = (g ⟨k, hkn⟩) ∧ g j ≠ a j) k :=
        rank_eq_cntUpTo g a ⟨k, hkn⟩
      have hcol : ∀ col : Color, ∀ j : Fin n, j.val < k + 1 →
          (Function.update old.2 k col) j.val = if j.val = k then col else feedback g a j := by
        intro col j hj
        by_cases hjk : j.val = k
        · rw [hjk, Function.update_self, if_pos rfl]
        · rw [Function.update_of_ne hjk, if_neg hjk, ih2 j (by omega)]
      have hfbk : ∀ j : Fin n, j.val = k → j = ⟨k, hkn⟩ := fun j hj => Fin.ext hj
      rw [hst]
      unfold pass2Step
      rw [dif_pos hkn]
      by_cases hgreen : (g ⟨k, hkn⟩) = a ⟨k, hkn⟩
      · rw [if_pos hgreen]
        refine ⟨fun c => ?_, fun j hj => ?_⟩
        · dsimp only; rw [ih1 c, cntUpTo_succ _ k hkn, if_neg (fun h => h.2 hgreen), add_zero]
        · dsimp only; rw [hcol _ j hj]; split_ifs with hjk
          · rw [hfbk j hjk]; exact ((feedback_green_iff g a _).mpr hgreen).symm
          · rfl
      · rw [if_neg hgreen]
        have hyel : feedback g a ⟨k, hkn⟩ =
            if rank g a ⟨k, hkn⟩ < avail g a (g ⟨k, hkn⟩) then .yellow else .gray := by
          simp only [feedback]; rw [if_neg hgreen]
        by_cases hpos : 0 < old.1 (g ⟨k, hkn⟩)
        · rw [if_pos hpos]
          have hlt : cntUpTo (fun j => g j = (g ⟨k, hkn⟩) ∧ g j ≠ a j) k < avail g a (g ⟨k, hkn⟩) := by
            have := ih1 (g ⟨k, hkn⟩); omega
          refine ⟨fun c => ?_, fun j hj => ?_⟩
          · by_cases hc : c = (g ⟨k, hkn⟩)
            · subst hc
              dsimp only; rw [Function.update_self, ih1, cntUpTo_succ _ k hkn, if_pos ⟨rfl, hgreen⟩]
              omega
            · dsimp only; rw [Function.update_of_ne hc, ih1 c, cntUpTo_succ _ k hkn,
                if_neg (fun h => hc h.1.symm), add_zero]
          · dsimp only; rw [hcol _ j hj]; split_ifs with hjk
            · rw [hfbk j hjk, hyel, if_pos (hrank ▸ hlt)]
            · rfl
        · rw [if_neg hpos]
          have hge : avail g a (g ⟨k, hkn⟩) ≤ cntUpTo (fun j => g j = (g ⟨k, hkn⟩) ∧ g j ≠ a j) k := by
            have := ih1 (g ⟨k, hkn⟩); omega
          refine ⟨fun c => ?_, fun j hj => ?_⟩
          · by_cases hc : c = (g ⟨k, hkn⟩)
            · subst hc
              dsimp only; rw [ih1, cntUpTo_succ _ k hkn, if_pos ⟨rfl, hgreen⟩]
              omega
            · dsimp only; rw [ih1 c, cntUpTo_succ _ k hkn, if_neg (fun h => hc h.1.symm), add_zero]
          · dsimp only; rw [hcol _ j hj]; split_ifs with hjk
            · rw [hfbk j hjk, hyel, if_neg (by rw [hrank]; omega)]
            · rfl

/-- **The imperative two-pass algorithm computes the closed-form feedback.** -/
theorem twoPass_eq_feedback (g a : Word n) : twoPass g a = feedback g a := by
  funext i
  exact (pass2_inv g a n le_rfl).2 i i.isLt

/-! ### (d), (e) candidate filtering (generic facts, valid for any feedback function) -/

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

-- sanity checks: `#guard` runs the compiled evaluator at elaboration time; it is a test
-- outside Lean's trusted kernel, not a proof
#guard feedbackString ((ofString? 5 "speed").get!) ((ofString? 5 "abide").get!) == "BBYBY"
#guard feedbackString ((ofString? 5 "eerie").get!) ((ofString? 5 "there").get!) == "YBYBG"
#guard feedbackString ((ofString? 5 "llama").get!) ((ofString? 5 "hello").get!) == "YYBBB"
#guard feedbackString ((ofString? 5 "crane").get!) ((ofString? 5 "crane").get!) == "GGGGG"

end MTI.Wordle
