import MTI.Extensions

/-!
# Variable-length adaptive experiments (decision trees)

An adaptive experiment strategy is a finite decision tree.  At an internal node the agent runs
an experiment whose outcome law given the world is `P θ o` (a node whose experiment has a
smaller alphabet simply puts no mass outside it); the next node depends on the outcome; a leaf
means "stop".  The agent's experience is the leaf reached (equivalently the whole transcript),
with probability `pathProb T θ ℓ` = product of the node probabilities along the path.

Main results:
* `revelation_tree_le`: `Λ(tree) ≤ max over root-to-leaf paths of ∏ c(P_v)` for any node bound
  `Λ(P_v) ≤ c(P_v)`;
* `revelation_tree_le_paths`: with `c = number of possible outcomes of the node's experiment`,
  `Λ ≤ max_paths ∏_q |O_q|` (variable alphabets, early stopping);
* `revelation_tree_le_pow`: `Λ ≤ m^K` if every node has `Λ ≤ m` and depth `≤ K`;
* `tree_experience_theorem`, `sequential_experience_theorem`: T1 for adaptive strategies, and for
  goals that depend on the whole action sequence (open-loop blind baseline).
-/

open Finset

universe u v

namespace MTI

/-- A finite adaptive experiment strategy. -/
inductive DTree (Θ : Type u) (O : Type v) : Type (max u v)
  | leaf : DTree Θ O
  | node : (Θ → O → ℝ) → (O → DTree Θ O) → DTree Θ O

namespace DTree

variable {Θ : Type u} {O : Type v}

/-- Leaves (= complete transcripts) of a strategy. -/
def Leaves : DTree Θ O → Type v
  | leaf => PUnit
  | node _ next => Σ o : O, Leaves (next o)

instance instFintypeLeaves [Fintype O] : (T : DTree Θ O) → Fintype (Leaves T)
  | leaf => inferInstanceAs (Fintype PUnit)
  | node _ next =>
      have : ∀ o, Fintype (Leaves (next o)) := fun o => instFintypeLeaves (next o)
      inferInstanceAs (Fintype (Σ o : O, Leaves (next o)))

/-- Probability of reaching leaf `ℓ` in world `θ`: the experience channel of the strategy. -/
def pathProb : (T : DTree Θ O) → Θ → Leaves T → ℝ
  | leaf, _, _ => 1
  | node P next, θ, l => P θ l.1 * pathProb (next l.1) θ l.2

/-- Every node satisfies `p`. -/
def AllNodes (p : (Θ → O → ℝ) → Prop) : DTree Θ O → Prop
  | leaf => True
  | node P next => p P ∧ ∀ o, AllNodes p (next o)

/-- Maximum over root-to-leaf paths of the product of node weights `c(P_v)`
(for nonnegative `c`). -/
noncomputable def pathBound [Fintype O] [Nonempty O] (c : (Θ → O → ℝ) → ℝ) : DTree Θ O → ℝ
  | leaf => 1
  | node P next => c P * univ.sup' univ_nonempty (fun o => pathBound c (next o))

/-- Depth (maximal number of experiments on a path). -/
def depth [Fintype O] : DTree Θ O → ℕ
  | leaf => 0
  | node _ next => 1 + univ.sup (fun o => depth (next o))

lemma AllNodes.mono {p q : (Θ → O → ℝ) → Prop} (hpq : ∀ P, p P → q P) :
    ∀ T : DTree Θ O, AllNodes p T → AllNodes q T
  | leaf, _ => trivial
  | node _ next, h => ⟨hpq _ h.1, fun o => AllNodes.mono hpq (next o) (h.2 o)⟩

lemma pathProb_nonneg : ∀ (T : DTree Θ O), AllNodes (fun P => ∀ θ o, 0 ≤ P θ o) T →
    ∀ θ l, 0 ≤ pathProb T θ l
  | leaf, _, _, _ => zero_le_one
  | node P next, h, θ, l => mul_nonneg (h.1 θ l.1) (pathProb_nonneg (next l.1) (h.2 l.1) θ l.2)

variable [Fintype O] [Fintype Θ] [Nonempty Θ]

lemma revelation_node (P : Θ → O → ℝ) (next : O → DTree Θ O) :
    revelation (pathProb (node P next)) =
      ∑ o, ∑ l : Leaves (next o), colMax (pathProb (node P next)) ⟨o, l⟩ :=
  Fintype.sum_sigma _

/-- **Variable-length adaptive chain rule.** If every node's experiment channel is nonnegative
and has revelation factor at most `c(P_v)`, the strategy's experience channel has
`Λ ≤ max over root-to-leaf paths of ∏_v c(P_v)`. -/
theorem revelation_tree_le [Nonempty O] (c : (Θ → O → ℝ) → ℝ) :
    ∀ T : DTree Θ O, AllNodes (fun P => (∀ θ o, 0 ≤ P θ o) ∧ revelation P ≤ c P) T →
      revelation (pathProb T) ≤ pathBound c T
  | leaf, _ => by
      simp only [revelation, colMax, pathProb, pathBound, sup'_const, sum_const, card_univ,
        nsmul_eq_mul, mul_one]
      exact le_of_eq (by exact_mod_cast Fintype.card_eq_one_iff.mpr ⟨PUnit.unit, fun _ => rfl⟩)
  | node P next, h => by
      have hnn : AllNodes (fun P => ∀ θ o, 0 ≤ P θ o) (node P next) :=
        AllNodes.mono (fun _ hP => hP.1) _ h
      have ih : ∀ o, revelation (pathProb (next o)) ≤ pathBound c (next o) :=
        fun o => revelation_tree_le c (next o) (h.2 o)
      have hsubnn : ∀ o, 0 ≤ pathBound c (next o) := fun o =>
        (revelation_nonneg (pathProb_nonneg _ (hnn.2 o))).trans (ih o)
      set Mx := univ.sup' univ_nonempty (fun o => pathBound c (next o)) with hMx
      have hMx0 : 0 ≤ Mx := (hsubnn (Classical.arbitrary O)).trans
        (le_sup' (fun o => pathBound c (next o)) (mem_univ _))
      rw [revelation_node]
      calc ∑ o, ∑ l : Leaves (next o), colMax (pathProb (node P next)) ⟨o, l⟩
          ≤ ∑ o, colMax P o * revelation (pathProb (next o)) := by
            refine sum_le_sum fun o _ => ?_
            rw [revelation, mul_sum]
            refine sum_le_sum fun l _ => sup'_le _ _ fun θ _ => ?_
            exact mul_le_mul (le_colMax P θ o) (le_colMax (pathProb (next o)) θ l)
              (pathProb_nonneg _ (hnn.2 o) θ l) (colMax_nonneg hnn.1 o)
        _ ≤ ∑ o, colMax P o * Mx := by
            refine sum_le_sum fun o _ => mul_le_mul_of_nonneg_left ?_ (colMax_nonneg hnn.1 o)
            exact (ih o).trans (le_sup' (fun o => pathBound c (next o)) (mem_univ o))
        _ = revelation P * Mx := by rw [revelation, sum_mul]
        _ ≤ c P * Mx := mul_le_mul_of_nonneg_right h.1.2 hMx0
        _ = pathBound c (node P next) := rfl

/-- **Max over paths of `∏_q |O_q|`.** If every node's experiment is a (sub)stochastic kernel
(entries in `[0,1]`), the revelation factor of the whole adaptive strategy is at most the
maximum over root-to-leaf paths of the product of the numbers of possible outcomes. -/
theorem revelation_tree_le_paths [Nonempty O] (T : DTree Θ O)
    (hT : AllNodes (fun P => (∀ θ o, 0 ≤ P θ o) ∧ ∀ θ o, P θ o ≤ 1) T) :
    revelation (pathProb T) ≤ pathBound supportCard T := by
  exact revelation_tree_le _ T
    (AllNodes.mono (fun P hP => ⟨hP.1, revelation_le_supportCard P hP.2 hP.1⟩) T hT)

lemma pathBound_le_pow [Nonempty O] (m : ℝ) (hm : 1 ≤ m) :
    ∀ T : DTree Θ O, AllNodes (fun P => revelation P ≤ m) T →
      pathBound (fun _ => m) T ≤ m ^ depth T
  | leaf, _ => by simp [pathBound, depth]
  | node P next, h => by
      have ih : ∀ o, pathBound (fun _ => m) (next o) ≤ m ^ depth (next o) :=
        fun o => pathBound_le_pow m hm (next o) (h.2 o)
      have hm0 : 0 ≤ m := zero_le_one.trans hm
      calc pathBound (fun _ => m) (node P next)
          = m * univ.sup' univ_nonempty (fun o => pathBound (fun _ => m) (next o)) := rfl
        _ ≤ m * m ^ (univ.sup fun o => depth (next o)) := by
            refine mul_le_mul_of_nonneg_left (sup'_le _ _ fun o _ => ?_) hm0
            exact (ih o).trans (pow_le_pow_right₀ hm (le_sup (f := fun o => depth (next o))
              (mem_univ o)))
        _ = m ^ depth (node P next) := by rw [depth, pow_add, pow_one]

/-- **Uniform form.** If every experiment has `Λ ≤ m` (e.g. `m = max_q |O_q|`) and at most
`K` experiments are run on any path, then `Λ ≤ m^K`, i.e. `R ≤ K log m`. -/
theorem revelation_tree_le_pow [Nonempty O] (T : DTree Θ O) (m : ℝ) (hm : 1 ≤ m) (K : ℕ)
    (hK : depth T ≤ K) (hT : AllNodes (fun P => (∀ θ o, 0 ≤ P θ o) ∧ revelation P ≤ m) T) :
    revelation (pathProb T) ≤ m ^ K := by
  have h1 := revelation_tree_le (fun _ => m) T hT
  have hT' : AllNodes (fun P => revelation P ≤ m) T := AllNodes.mono (fun _ hP => hP.2) T hT
  calc revelation (pathProb T) ≤ pathBound (fun _ => m) T := h1
    _ ≤ m ^ depth T := pathBound_le_pow m hm T hT'
    _ ≤ m ^ K := pow_le_pow_right₀ hm hK

/-- **T1 for adaptive strategies.** Any policy acting on the transcript of an adaptive
strategy has success at most `max_paths ∏ c(P_v) · s₀`. -/
theorem tree_experience_theorem [Nonempty O] {A : Type*} [Fintype A] [Nonempty A]
    (π : Θ → ℝ) (S : Θ → A → ℝ) (T : DTree Θ O) (Q : Leaves T → A → ℝ)
    (c : (Θ → O → ℝ) → ℝ)
    (hT : AllNodes (fun P => (∀ θ o, 0 ≤ P θ o) ∧ revelation P ≤ c P) T)
    (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a)
    (hQ : ∀ l a, 0 ≤ Q l a) (hQ1 : ∀ l, ∑ a, Q l a = 1) :
    success π S (pathProb T) Q ≤ pathBound c T * blindValue π S := by
  have hnn : AllNodes (fun P => ∀ θ o, 0 ≤ P θ o) T := AllNodes.mono (fun _ hP => hP.1) T hT
  exact (experience_theorem π S _ Q hπ hS (pathProb_nonneg T hnn) hQ hQ1).trans
    (mul_le_mul_of_nonneg_right (revelation_tree_le c T hT) (blindValue_nonneg hπ hS))

/-- **Sequential (multi-action) experience theorem.** Let the agent's whole action sequence
(experiments and final actions, `n` of them) be a function `act` of its transcript, and let the
goal `S θ ā` depend on the whole sequence.  Then its success is at most
`Λ(strategy) · s₀^{OL}`, where `s₀^{OL} = max_ā Σ_θ π θ S θ ā` is the best *open-loop*
(blind) action sequence. -/
theorem sequential_experience_theorem {A : Type*} [Fintype A] [DecidableEq A] [Nonempty A]
    {n : ℕ} (π : Θ → ℝ) (S : Θ → (Fin n → A) → ℝ) (T : DTree Θ O)
    (act : Leaves T → (Fin n → A))
    (hnn : AllNodes (fun P => ∀ θ o, 0 ≤ P θ o) T)
    (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) :
    ∑ θ, π θ * ∑ l, pathProb T θ l * S θ (act l) ≤ revelation (pathProb T) * blindValue π S :=
  experience_theorem_det π S (pathProb T) act hπ hS (pathProb_nonneg T hnn)

end DTree

end MTI
