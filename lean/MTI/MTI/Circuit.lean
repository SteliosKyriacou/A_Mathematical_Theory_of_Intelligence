import Mathlib

/-!
# A verified Boolean-circuit evaluator and equivalence checker

Netlists over the gate library {AND, OR, XOR, NAND, NOR, NOT} used by the DIGITAL LOGIC
hidden-world task family (`exp/eng/logic`).

* Signals are natural numbers: `i < n` is input `i`; `n + k` is the output of gate `k` (0-based).
* `evalAll` is the *operational* evaluator (one left-to-right pass, appending each gate's value).
* `denote` is the *denotational* semantics (value of a signal, by well-founded recursion on the
  signal index; a gate operand that does not refer to an earlier signal reads `false`, which is
  exactly what the operational evaluator's `getD … false` does).
* `evalAll_getD` : the two agree on every signal, for every netlist (no well-formedness needed).
* `equiv` checks two netlists on all `2^n` input assignments; `equiv_iff` : it returns `true`
  iff the two circuits agree on every input `x : Fin n → Bool` (sound and complete).
-/

namespace MTI.Circuit

inductive GateType
  | and | or | xor | nand | nor | not
  deriving DecidableEq, Repr

/-- Gate semantics (`not` ignores its second operand). -/
def GateType.apply : GateType → Bool → Bool → Bool
  | .and, a, b => a && b
  | .or, a, b => a || b
  | .xor, a, b => Bool.xor a b
  | .nand, a, b => !(a && b)
  | .nor, a, b => !(a || b)
  | .not, a, _ => !a

structure Gate where
  ty : GateType
  a : ℕ
  b : ℕ
  deriving Repr

structure Netlist where
  gates : List Gate
  out : ℕ
  deriving Repr

/-! ### Operational semantics -/

/-- Append the value of gate `g` to the list of signal values computed so far. -/
def step (vals : List Bool) (g : Gate) : List Bool :=
  vals ++ [g.ty.apply (vals.getD g.a false) (vals.getD g.b false)]

/-- All signal values (inputs first, then gates in order). -/
def evalAll (inp : ℕ → Bool) (n : ℕ) (gs : List Gate) : List Bool :=
  gs.foldl step ((List.range n).map inp)

/-- Output of a netlist on input `inp` (operational). -/
def output (n : ℕ) (inp : ℕ → Bool) (c : Netlist) : Bool :=
  (evalAll inp n c.gates).getD c.out false

/-! ### Denotational semantics -/

/-- Value of signal `i`. -/
def denote (inp : ℕ → Bool) (n : ℕ) (gs : List Gate) (i : ℕ) : Bool :=
  if i < n then inp i else
    match gs[i - n]? with
    | none => false
    | some g =>
        g.ty.apply (if _h : g.a < i then denote inp n gs g.a else false)
                   (if _h : g.b < i then denote inp n gs g.b else false)
termination_by i

variable (inp : ℕ → Bool) (n : ℕ)

theorem evalAll_nil : evalAll inp n [] = (List.range n).map inp := rfl

theorem evalAll_snoc (gs : List Gate) (g : Gate) :
    evalAll inp n (gs ++ [g]) = step (evalAll inp n gs) g := by
  simp [evalAll, List.foldl_append]

theorem length_evalAll (gs : List Gate) : (evalAll inp n gs).length = n + gs.length := by
  induction gs using List.reverseRecOn with
  | nil => simp [evalAll_nil]
  | append_singleton gs g ih => simp [evalAll_snoc, step, ih]; omega

theorem denote_of_ge (gs : List Gate) (i : ℕ) (hi : n + gs.length ≤ i) :
    denote inp n gs i = false := by
  rw [denote]
  have h1 : ¬ i < n := by omega
  have h2 : gs[i - n]? = none := List.getElem?_eq_none (by omega)
  simp [h1, h2]

/-- Appending a gate does not change the value of existing signals. -/
theorem denote_snoc_of_lt (gs : List Gate) (g : Gate) :
    ∀ i, i < n + gs.length → denote inp n (gs ++ [g]) i = denote inp n gs i := by
  intro i
  induction i using Nat.strong_induction_on with
  | _ i ih =>
    intro hi
    rw [denote, denote]
    by_cases hn : i < n
    · simp [hn]
    · have hk : i - n < gs.length := by omega
      have hget : (gs ++ [g])[i - n]? = gs[i - n]? := List.getElem?_append_left hk
      simp only [hn, ite_false, hget]
      cases gs[i - n]? with
      | none => rfl
      | some g' =>
        simp only
        congr 1
        · by_cases ha : g'.a < i
          · simp only [ha, dite_eq_left]; exact ih _ ha (by omega)
          · simp [ha]
        · by_cases hb : g'.b < i
          · simp only [hb, dite_eq_left]; exact ih _ hb (by omega)
          · simp [hb]

theorem denote_snoc_last (gs : List Gate) (g : Gate) :
    denote inp n (gs ++ [g]) (n + gs.length) =
      g.ty.apply (denote inp n gs g.a) (denote inp n gs g.b) := by
  rw [denote]
  have h1 : ¬ n + gs.length < n := by omega
  have h2 : (gs ++ [g])[n + gs.length - n]? = some g := by
    simp
  simp only [h1, ite_false, h2]
  congr 1
  · by_cases ha : g.a < n + gs.length
    · simp only [ha, dite_eq_left]; exact denote_snoc_of_lt inp n gs g _ ha
    · simp only [ha, dite_false]; exact (denote_of_ge inp n gs _ (by omega)).symm
  · by_cases hb : g.b < n + gs.length
    · simp only [hb, dite_eq_left]; exact denote_snoc_of_lt inp n gs g _ hb
    · simp only [hb, dite_false]; exact (denote_of_ge inp n gs _ (by omega)).symm

/-- **Correctness of the evaluator**: the operational evaluator computes the denotational value
of every signal (and `false` beyond the last gate), for every netlist. -/
theorem evalAll_getD (gs : List Gate) :
    ∀ i, (evalAll inp n gs).getD i false = denote inp n gs i := by
  induction gs using List.reverseRecOn with
  | nil =>
    intro i
    rw [denote]
    by_cases hi : i < n
    · simp [evalAll_nil, hi]
    · simp [evalAll_nil, hi, List.getD_eq_getElem?_getD]
  | append_singleton gs g ih =>
    intro i
    have hlen := length_evalAll inp n gs
    rw [evalAll_snoc, step]
    rcases lt_trichotomy i (n + gs.length) with h | h | h
    · rw [List.getD_append _ _ _ _ (by omega), ih, denote_snoc_of_lt inp n gs g i h]
    · subst h
      rw [List.getD_append_right _ _ _ _ (by omega), denote_snoc_last, ih, ih]
      simp [hlen]
    · rw [denote_of_ge inp n _ _ (by simp; omega)]
      rw [List.getD_eq_getElem?_getD, List.getElem?_eq_none (by simp; omega)]
      rfl

/-- The circuit output, denotationally. -/
theorem output_eq_denote (c : Netlist) : output n inp c = denote inp n c.gates c.out :=
  evalAll_getD inp n c.gates c.out

/-- Gate-level sanity lemmas. -/
theorem apply_nand (a b : Bool) : GateType.nand.apply a b = !(GateType.and.apply a b) := rfl
theorem apply_nor (a b : Bool) : GateType.nor.apply a b = !(GateType.or.apply a b) := rfl
theorem apply_not (a b : Bool) : GateType.not.apply a b = GateType.nand.apply a a := by
  cases a <;> rfl

/-! ### Exhaustive equivalence check -/

/-- All Boolean lists of length `k`. -/
def allAssign : ℕ → List (List Bool)
  | 0 => [[]]
  | k + 1 => (allAssign k).flatMap (fun l => [false :: l, true :: l])

theorem mem_allAssign : ∀ (k : ℕ) (l : List Bool), l ∈ allAssign k ↔ l.length = k
  | 0, l => by cases l <;> simp [allAssign]
  | k + 1, l => by
    cases l with
    | nil => simp [allAssign]
    | cons b t =>
      have := mem_allAssign k t
      cases b <;> simp [allAssign, this]

theorem length_allAssign : ∀ k, (allAssign k).length = 2 ^ k
  | 0 => rfl
  | k + 1 => by
    simp [allAssign, List.length_flatMap, length_allAssign k, pow_succ]

/-- Input function of an assignment `x : Fin n → Bool` (inputs `≥ n` read `false`). -/
def toInp {n : ℕ} (x : Fin n → Bool) : ℕ → Bool := fun i => if h : i < n then x ⟨i, h⟩ else false

/-- Check two netlists over `n` inputs on all `2^n` assignments. -/
def equiv (n : ℕ) (c₁ c₂ : Netlist) : Bool :=
  (allAssign n).all fun l => output n (fun i => l.getD i false) c₁ == output n (fun i => l.getD i false) c₂

theorem getD_ofFn {n : ℕ} (x : Fin n → Bool) (i : ℕ) : (List.ofFn x).getD i false = toInp x i := by
  unfold toInp
  by_cases h : i < n <;> simp [List.getD_eq_getElem?_getD, h]

/-- **Soundness and completeness of the equivalence check.** -/
theorem equiv_iff (n : ℕ) (c₁ c₂ : Netlist) :
    equiv n c₁ c₂ = true ↔ ∀ x : Fin n → Bool, output n (toInp x) c₁ = output n (toInp x) c₂ := by
  unfold equiv
  rw [List.all_eq_true]
  constructor
  · intro h x
    have hm : List.ofFn x ∈ allAssign n := (mem_allAssign n _).2 (by simp)
    have := h _ hm
    have hf : (fun i => (List.ofFn x).getD i false) = toInp x := funext (getD_ofFn x)
    rw [hf] at this
    simpa using this
  · intro h l hl
    have hlen := (mem_allAssign n l).1 hl
    have hf : (fun i => l.getD i false) = toInp (fun j : Fin n => l[j.1]'(by omega)) := by
      funext i
      unfold toInp
      by_cases hi : i < n
      · simp [hi, List.getD_eq_getElem?_getD, List.getElem?_eq_getElem (show i < l.length by omega)]
      · simp [hi, List.getD_eq_getElem?_getD, List.getElem?_eq_none (show l.length ≤ i by omega)]
    rw [hf, h]
    simp

/-- Equivalent formulation with the denotational semantics. -/
theorem equiv_iff_denote (n : ℕ) (c₁ c₂ : Netlist) :
    equiv n c₁ c₂ = true ↔
      ∀ x : Fin n → Bool, denote (toInp x) n c₁.gates c₁.out = denote (toInp x) n c₂.gates c₂.out := by
  rw [equiv_iff]
  simp only [output_eq_denote]

/-! ### Truth tables (row `r` ↔ input `i` = bit `i` of `r`), used by the executable -/

def rowInp (r : ℕ) : ℕ → Bool := fun i => r.testBit i

def truthTable (n : ℕ) (c : Netlist) : List Bool :=
  (List.range (2 ^ n)).map fun r => output n (rowInp r) c

theorem truthTable_length (n : ℕ) (c : Netlist) : (truthTable n c).length = 2 ^ n := by
  simp [truthTable]

/-- The executable's truth table is the denotational semantics row by row. -/
theorem truthTable_eq_denote (n : ℕ) (c : Netlist) :
    truthTable n c = (List.range (2 ^ n)).map fun r => denote (rowInp r) n c.gates c.out := by
  simp [truthTable, output_eq_denote]

/-- Row `r` agrees with the assignment `x i = bit i of r` on every input `i < n`. -/
theorem rowInp_eq_toInp (n r i : ℕ) (hi : i < n) :
    rowInp r i = toInp (fun j : Fin n => r.testBit j) i := by
  simp [rowInp, toInp, hi]

end MTI.Circuit
