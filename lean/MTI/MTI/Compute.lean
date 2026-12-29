import MTI.Extensions

/-!
# The price of computation: finite core (P4 "The price of computation", `papers/p4_compute`)

Three priced resources: real experiments, simulator (oracle) calls and internal computation.
This file formalises the finite, deterministic-query core of `papers/p4_compute/THEORY.md`.

* `det_experience`: T1 for a deterministic experience map `g : Θ → O` into an arbitrary type
  (no finiteness of `O`): `s ≤ |g(Θ)| · s₀`.
* `MTree`: interleaved adaptive strategies with two query types — real experiments with outcomes
  in a finite type `E`, and binary simulator calls (a δ-quantised call with two levels; `m`-ary
  calls are on paper). `run` is the transcript.
* `LdimLe`: "the simulator class has Littlestone dimension `≤ d`" (recursive characterisation).
* `card_image_run_le`: **transcript count** `|{run τ θ : θ ∈ W}| ≤ |E|^{e(τ)} · Σ_{i≤d} C(k(τ), i)`,
  `e(τ)`, `k(τ)` the maximal numbers of experiments / simulator calls on a path.
* `sim_priced_control`: **simulator-priced control theorem** (THEORY Thm 1, deterministic
  case): `s ≤ |E|^{e} · Σ_{i≤d} C(k,i) · s₀`, i.e. `Γ ≤ R_exp + R_sim(k)` with
  `R_sim(k) ≤ log Σ_{i≤d} C(k,i)`.
* `needle_control`: for the needle class (`d = 1`), `s ≤ (k+1) · s₀` — the IBC lower bound for
  Lipschitz global optimisation in control units, `Γ ≤ log(k+1)`.
* `chain_value_later`, `chain_value_earlier`: **resource chain rules** (THEORY Thm 2) for a
  two-block strategy whose second block may adapt to the first: success is at most
  `Λ̄(second) · B₁` and at most `Λ(first) · B₂`, where `B₁`, `B₂` bound the success of the
  corresponding single-resource problem — for every policy class closed under hard-wiring
  (`chain_value_later` with `B₁ = s*_T`: the chain rule for computation-bounded control).
* `chain_bayes_later`: the unbounded case, `s ≤ Λ̄(P₂) · s*(P₁)`.
* `control_decomposition`: the four-term split of the full-information ceiling (an identity;
  listed for completeness).
-/

open Finset

namespace MTI.Compute

/-! ## T1 for deterministic experience into an arbitrary type -/

section Det

variable {Θ A O : Type*} [Fintype Θ] [Fintype A] [Nonempty A] [DecidableEq O]

/-- **T1, deterministic form.** If the experience is a function `g θ` (any type), every
randomized policy `Q` has `Σ_θ π θ Σ_a Q (g θ) a S θ a ≤ |g(Θ)| · s₀`. -/
theorem det_experience (π : Θ → ℝ) (S : Θ → A → ℝ) (g : Θ → O) (Q : O → A → ℝ)
    (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hQ : ∀ o a, 0 ≤ Q o a)
    (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    ∑ θ, π θ * ∑ a, Q (g θ) a * S θ a ≤ ((univ.image g).card : ℝ) * blindValue π S := by
  rw [← sum_fiberwise_of_maps_to (s := univ) (t := univ.image g) (g := g)
    (fun θ _ => mem_image_of_mem g (mem_univ θ))]
  rw [card_eq_sum_ones, Nat.cast_sum, sum_mul]
  refine sum_le_sum fun o _ => ?_
  have h1 : ∑ θ ∈ univ.filter (fun θ => g θ = o), π θ * ∑ a, Q (g θ) a * S θ a
      = ∑ a, Q o a * ∑ θ ∈ univ.filter (fun θ => g θ = o), π θ * S θ a := by
    rw [sum_congr rfl fun θ hθ => by rw [(mem_filter.mp hθ).2]]
    simp_rw [mul_sum]
    rw [sum_comm]
    exact sum_congr rfl fun a _ => sum_congr rfl fun θ _ => by ring
  rw [h1]
  calc ∑ a, Q o a * ∑ θ ∈ univ.filter (fun θ => g θ = o), π θ * S θ a
      ≤ ∑ a, Q o a * blindValue π S := by
        refine sum_le_sum fun a _ => mul_le_mul_of_nonneg_left ?_ (hQ o a)
        calc ∑ θ ∈ univ.filter (fun θ => g θ = o), π θ * S θ a ≤ ∑ θ, π θ * S θ a :=
              sum_le_sum_of_subset_of_nonneg (filter_subset _ _)
                fun θ _ _ => mul_nonneg (hπ θ) (hS θ a)
          _ ≤ blindValue π S := le_blindValue π S a
    _ = (1 : ℕ) * blindValue π S := by rw [← sum_mul, hQ1 o]; simp

end Det

/-! ## Binomial sums -/

/-- `Σ_{i ≤ d} C(n, i)` (the Sauer–Shelah / Littlestone count). -/
def lsum (n d : ℕ) : ℕ := ∑ i ∈ range (d + 1), n.choose i

lemma lsum_zero_right (n : ℕ) : lsum n 0 = 1 := by simp [lsum]

lemma lsum_one_right (n : ℕ) : lsum n 1 = n + 1 := by
  simp [lsum, sum_range_succ]; ring

lemma lsum_mono_left {n n' : ℕ} (h : n ≤ n') (d : ℕ) : lsum n d ≤ lsum n' d :=
  sum_le_sum fun i _ => Nat.choose_le_choose i h

lemma lsum_succ (n d : ℕ) : lsum (n + 1) (d + 1) = lsum n (d + 1) + lsum n d := by
  unfold lsum
  rw [sum_range_succ' (fun i => (n + 1).choose i)]
  simp_rw [Nat.choose_succ_succ, sum_add_distrib]
  rw [sum_range_succ' (fun i => n.choose i) (d + 1)]
  simp only [Nat.choose_zero_right]
  ring

/-! ## Interleaved strategies with experiments and simulator calls -/

/-- An interleaved adaptive strategy: `exp x k` runs real experiment `x` (outcome in `E`),
`sim x k` calls the simulator at design `x` (binary outcome), `leaf` stops. -/
inductive MTree (X E : Type) : Type where
  | leaf : MTree X E
  | exp : X → (E → MTree X E) → MTree X E
  | sim : X → (Bool → MTree X E) → MTree X E

namespace MTree

variable {X E : Type} [Fintype E]

/-- Maximal number of real experiments on a path. -/
def nexp : MTree X E → ℕ
  | leaf => 0
  | exp _ k => univ.sup (fun e => nexp (k e)) + 1
  | sim _ k => max (nexp (k true)) (nexp (k false))

/-- Maximal number of simulator calls on a path. -/
def nsim : MTree X E → ℕ
  | leaf => 0
  | exp _ k => univ.sup (fun e => nsim (k e))
  | sim _ k => max (nsim (k true)) (nsim (k false)) + 1

variable {Θ : Type*}

/-- Transcript of the strategy in world `θ`: `ee θ x` is the outcome of experiment `x`,
`es θ x` the simulator answer at `x`. -/
def run (ee : Θ → X → E) (es : Θ → X → Bool) : MTree X E → Θ → List (E ⊕ Bool)
  | leaf, _ => []
  | exp x k, θ => Sum.inl (ee θ x) :: run ee es (k (ee θ x)) θ
  | sim x k, θ => Sum.inr (es θ x) :: run ee es (k (es θ x)) θ

end MTree

section Ldim

variable {Θ X : Type*}

/-- `LdimLe es d W`: the simulator class `{es θ : θ ∈ W}` has Littlestone dimension `≤ d`
(recursive characterisation: dimension `0` means all functions agree; dimension `≤ d+1` means
that every query leaves one of its two answer classes with dimension `≤ d`). -/
def LdimLe (es : Θ → X → Bool) : ℕ → Finset Θ → Prop
  | 0, W => ∀ θ ∈ W, ∀ θ' ∈ W, ∀ x, es θ x = es θ' x
  | d + 1, W => ∀ x, LdimLe es d (W.filter (fun θ => es θ x = true)) ∨
      LdimLe es d (W.filter (fun θ => es θ x = false))

theorem LdimLe.mono (es : Θ → X → Bool) :
    ∀ (d : ℕ) {W W' : Finset Θ}, W' ⊆ W → LdimLe es d W → LdimLe es d W'
  | 0, _, _, h, hW => fun θ hθ θ' hθ' x => hW θ (h hθ) θ' (h hθ') x
  | d + 1, _, _, h, hW => fun x =>
      (hW x).imp (LdimLe.mono es d (filter_subset_filter _ h))
        (LdimLe.mono es d (filter_subset_filter _ h))

theorem LdimLe.succ (es : Θ → X → Bool) :
    ∀ (d : ℕ) {W : Finset Θ}, LdimLe es d W → LdimLe es (d + 1) W
  | 0, W, hW => fun x => by
      by_cases h : ∃ θ ∈ W, es θ x = true
      · right
        obtain ⟨θ₀, h₀, ht⟩ := h
        intro θ hθ
        have := (mem_filter.mp hθ)
        exact absurd (ht ▸ hW θ this.1 θ₀ h₀ x) (by simp [this.2])
      · left
        intro θ hθ
        exact absurd ⟨θ, (mem_filter.mp hθ).1, (mem_filter.mp hθ).2⟩ h
  | d + 1, _, hW => fun x => (hW x).imp (LdimLe.succ es d) (LdimLe.succ es d)

end Ldim

/-! ## The transcript count -/

section Count

variable {Θ X E : Type} [Fintype E] [Nonempty E] [DecidableEq E]

open MTree in
/-- **Transcript count.** For an interleaved strategy with at most `e(τ)` real experiments
(outcomes in `E`) and at most `k(τ)` binary simulator calls on every path, and a simulator class
of Littlestone dimension `≤ d` on `W`, the number of distinct transcripts over `W` is at most
`|E|^{e(τ)} · Σ_{i ≤ d} C(k(τ), i)`. -/
theorem card_image_run_le (ee : Θ → X → E) (es : Θ → X → Bool) :
    ∀ (τ : MTree X E) (d : ℕ) (W : Finset Θ), LdimLe es d W →
      ((W.image (run ee es τ)).card : ℕ) ≤ Fintype.card E ^ nexp τ * lsum (nsim τ) d := by
  have hE : 0 < Fintype.card E := Fintype.card_pos
  intro τ
  induction τ with
  | leaf =>
      intro d W _
      have : W.image (run ee es (MTree.leaf : MTree X E)) ⊆ {[]} := by
        intro y hy; obtain ⟨θ, _, rfl⟩ := mem_image.mp hy; simp [run]
      calc (W.image (run ee es MTree.leaf)).card ≤ ({[]} : Finset (List (E ⊕ Bool))).card :=
            card_le_card this
        _ = 1 := card_singleton _
        _ ≤ Fintype.card E ^ nexp (MTree.leaf : MTree X E) *
              lsum (nsim (MTree.leaf : MTree X E)) d := by
            simp only [nexp, nsim, pow_zero, one_mul, lsum]
            exact single_le_sum (f := fun i => Nat.choose 0 i) (fun _ _ => Nat.zero_le _)
              (mem_range.mpr (Nat.succ_pos d))
  | exp x k ih =>
      intro d W hW
      have hsub : W.image (run ee es (MTree.exp x k)) ⊆ univ.biUnion (fun e =>
          ((W.filter (fun θ => ee θ x = e)).image (run ee es (k e))).image
            (List.cons (Sum.inl e))) := by
        intro y hy
        obtain ⟨θ, hθ, rfl⟩ := mem_image.mp hy
        refine mem_biUnion.mpr ⟨ee θ x, mem_univ _, ?_⟩
        exact mem_image.mpr ⟨run ee es (k (ee θ x)) θ,
          mem_image.mpr ⟨θ, mem_filter.mpr ⟨hθ, rfl⟩, rfl⟩, rfl⟩
      set M := univ.sup (fun e => nexp (k e))
      set Ks := univ.sup (fun e => nsim (k e))
      have hchild : ∀ e, (((W.filter (fun θ => ee θ x = e)).image (run ee es (k e))).image
          (List.cons (Sum.inl e))).card ≤ Fintype.card E ^ M * lsum Ks d := by
        intro e
        refine (card_image_le).trans ((ih e d _ (LdimLe.mono es d (filter_subset _ _) hW)).trans ?_)
        exact Nat.mul_le_mul
          (Nat.pow_le_pow_right hE (le_sup (f := fun e => nexp (k e)) (mem_univ e)))
          (lsum_mono_left (le_sup (f := fun e => nsim (k e)) (mem_univ e)) d)
      calc (W.image (run ee es (MTree.exp x k))).card ≤ _ := card_le_card hsub
        _ ≤ ∑ e, (((W.filter (fun θ => ee θ x = e)).image (run ee es (k e))).image
              (List.cons (Sum.inl e))).card := card_biUnion_le
        _ ≤ ∑ _e : E, Fintype.card E ^ M * lsum Ks d := sum_le_sum fun e _ => hchild e
        _ = Fintype.card E ^ nexp (MTree.exp x k) * lsum (nsim (MTree.exp x k)) d := by
            simp only [sum_const, card_univ, smul_eq_mul, nexp, nsim, M, Ks]; ring
  | sim x k ih =>
      intro d W hW
      set W1 := W.filter (fun θ => es θ x = true)
      set W0 := W.filter (fun θ => es θ x = false)
      have hsub : W.image (run ee es (MTree.sim x k)) ⊆
          (W1.image (run ee es (k true))).image (List.cons (Sum.inr true)) ∪
          (W0.image (run ee es (k false))).image (List.cons (Sum.inr false)) := by
        intro y hy
        obtain ⟨θ, hθ, rfl⟩ := mem_image.mp hy
        cases h : es θ x
        · refine mem_union_right _ (mem_image.mpr ⟨run ee es (k false) θ,
            mem_image.mpr ⟨θ, mem_filter.mpr ⟨hθ, h⟩, rfl⟩, ?_⟩)
          simp [run, h]
        · refine mem_union_left _ (mem_image.mpr ⟨run ee es (k true) θ,
            mem_image.mpr ⟨θ, mem_filter.mpr ⟨hθ, h⟩, rfl⟩, ?_⟩)
          simp [run, h]
      set M := max (nexp (k true)) (nexp (k false))
      set Ks := max (nsim (k true)) (nsim (k false))
      have hb : ∀ (b : Bool) (d' : ℕ), LdimLe es d' (W.filter (fun θ => es θ x = b)) →
          ((W.filter (fun θ => es θ x = b)).image (run ee es (k b))).card ≤
            Fintype.card E ^ M * lsum Ks d' := by
        intro b d' h
        refine (ih b d' _ h).trans
          (Nat.mul_le_mul (Nat.pow_le_pow_right hE ?_) (lsum_mono_left ?_ d'))
        · cases b <;> simp [M]
        · cases b <;> simp [Ks]
      have hsplit : (W.image (run ee es (MTree.sim x k))).card ≤
          (W1.image (run ee es (k true))).card + (W0.image (run ee es (k false))).card :=
        (card_le_card hsub).trans ((card_union_le _ _).trans
          (Nat.add_le_add card_image_le card_image_le))
      have hn : nsim (MTree.sim x k) = Ks + 1 := rfl
      have hm : nexp (MTree.sim x k) = M := rfl
      rw [hn, hm]
      cases d with
      | zero =>
          rw [lsum_zero_right]
          by_cases h : ∃ θ ∈ W, es θ x = true
          · obtain ⟨θ₀, h₀, ht⟩ := h
            have hW0 : W0 = ∅ := by
              apply filter_eq_empty_iff.mpr
              intro θ hθ hf
              have := hW θ hθ θ₀ h₀ x
              rw [hf, ht] at this; exact Bool.false_ne_true this
            have := hb true 0 (LdimLe.mono es 0 (filter_subset _ _) hW)
            rw [lsum_zero_right] at this
            calc _ ≤ _ := hsplit
              _ ≤ Fintype.card E ^ M * 1 + 0 := by
                  rw [hW0, image_empty, card_empty]; exact Nat.add_le_add_right this 0
              _ = _ := by ring
          · have hW1 : W1 = ∅ := by
              apply filter_eq_empty_iff.mpr
              intro θ hθ ht; exact h ⟨θ, hθ, ht⟩
            have := hb false 0 (LdimLe.mono es 0 (filter_subset _ _) hW)
            rw [lsum_zero_right] at this
            calc _ ≤ _ := hsplit
              _ ≤ 0 + Fintype.card E ^ M * 1 := by
                  rw [hW1, image_empty, card_empty]; exact Nat.add_le_add_left this 0
              _ = _ := by ring
      | succ d =>
          rw [lsum_succ]
          have h1 := hb true (d + 1) (LdimLe.mono es (d + 1) (filter_subset _ _) hW)
          have h0 := hb false (d + 1) (LdimLe.mono es (d + 1) (filter_subset _ _) hW)
          rcases hW x with hx | hx
          · have h1' := hb true d hx
            calc _ ≤ _ := hsplit
              _ ≤ Fintype.card E ^ M * lsum Ks d + Fintype.card E ^ M * lsum Ks (d + 1) :=
                  Nat.add_le_add h1' h0
              _ = _ := by ring
          · have h0' := hb false d hx
            calc _ ≤ _ := hsplit
              _ ≤ Fintype.card E ^ M * lsum Ks (d + 1) + Fintype.card E ^ M * lsum Ks d :=
                  Nat.add_le_add h1 h0'
              _ = _ := by ring

end Count

/-! ## Simulator-priced control -/

section Control

variable {Θ X E A : Type} [Fintype Θ] [Fintype E] [Nonempty E] [DecidableEq E]
  [Fintype A] [Nonempty A]

open MTree in
/-- **Simulator-priced control theorem** (deterministic experiments and binary simulator
calls). For every interleaved adaptive strategy `τ` with at most `e(τ)` experiments and `k(τ)`
simulator calls on any path, a simulator class of Littlestone dimension `≤ d`, every goal and
every randomized policy acting on the transcript:
`s ≤ |E|^{e(τ)} · Σ_{i ≤ d} C(k(τ), i) · s₀`. -/
theorem sim_priced_control (π : Θ → ℝ) (S : Θ → A → ℝ) (ee : Θ → X → E) (es : Θ → X → Bool)
    (τ : MTree X E) (d : ℕ) (hd : LdimLe es d univ) (Q : List (E ⊕ Bool) → A → ℝ)
    (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hQ : ∀ o a, 0 ≤ Q o a)
    (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    ∑ θ, π θ * ∑ a, Q (run ee es τ θ) a * S θ a ≤
      ((Fintype.card E ^ nexp τ * lsum (nsim τ) d : ℕ) : ℝ) * blindValue π S :=
  (det_experience π S (run ee es τ) Q hπ hS hQ hQ1).trans
    (mul_le_mul_of_nonneg_right (by exact_mod_cast card_image_run_le ee es τ d univ hd)
      (blindValue_nonneg hπ hS))

/-- The needle class (`es θ x = [θ = x]`) has Littlestone dimension `≤ 1`. -/
theorem needle_ldim [DecidableEq Θ] : LdimLe (fun θ x : Θ => decide (θ = x)) 1 univ := by
  intro x
  left
  intro θ hθ θ' hθ' y
  have h1 := (mem_filter.mp hθ).2
  have h2 := (mem_filter.mp hθ').2
  simp only [decide_eq_true_eq] at h1 h2
  subst h1; subst h2; rfl

open MTree in
/-- **Needle bound** (IBC lower bound for global optimisation of Lipschitz functions, in
control units): if the simulator answers only "is the needle at `x`?", every strategy with at
most `k` simulator calls on any path (and experiments with a single possible outcome) has
`s ≤ (k + 1) · s₀`, i.e. `Γ ≤ log(k+1)`, for every goal. -/
theorem needle_control [DecidableEq Θ] (π : Θ → ℝ) (S : Θ → A → ℝ) (ee : Θ → Θ → Unit)
    (τ : MTree Θ Unit) (Q : List (Unit ⊕ Bool) → A → ℝ)
    (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a) (hQ : ∀ o a, 0 ≤ Q o a)
    (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    ∑ θ, π θ * ∑ a, Q (run ee (fun θ x => decide (θ = x)) τ θ) a * S θ a ≤
      ((nsim τ + 1 : ℕ) : ℝ) * blindValue π S := by
  have h := sim_priced_control π S ee (fun θ x => decide (θ = x)) τ 1 needle_ldim Q hπ hS hQ hQ1
  simpa [lsum_one_right] using h

end Control

/-! ## Resource chain rules (two blocks, second block adaptive) -/

section Chain

variable {Θ A O₁ O₂ : Type*} [Fintype Θ] [Fintype A] [Fintype O₁] [Fintype O₂]
  [Nonempty Θ]

/-- Joint channel of a first block `P₁` followed by a second block `P₂` that may depend on the
first outcome. -/
def seq2 (P₁ : Θ → O₁ → ℝ) (P₂ : Θ × O₁ → O₂ → ℝ) : Θ → O₁ × O₂ → ℝ :=
  fun θ o => P₁ θ o.1 * P₂ (θ, o.1) o.2

/-- **Two-block chain rule, later block priced by `Λ̄`.** If every policy class member, with the
second-block outcome hard-wired, has success `≤ B₁` on the first block alone, then `s ≤ Λ̄(P₂)·B₁`,
`Λ̄(P₂) = Σ_{o₂} max_{θ,o₁} P₂(o₂|θ,o₁)` (a union over adaptations: may exceed `N_F(k)` for calls).
With `B₁ = s*_T(P₁)`: chain rule for computation-bounded control (classes closed under hard-wiring). -/
theorem chain_value_later [Nonempty O₁] (π : Θ → ℝ) (S : Θ → A → ℝ) (P₁ : Θ → O₁ → ℝ)
    (P₂ : Θ × O₁ → O₂ → ℝ)
    (Q : O₁ × O₂ → A → ℝ) (B₁ : ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a)
    (hP₁ : ∀ θ o, 0 ≤ P₁ θ o) (hP₂ : ∀ θ o, 0 ≤ P₂ θ o) (hQ : ∀ o a, 0 ≤ Q o a)
    (hB : ∀ o₂, success π S P₁ (fun o₁ => Q (o₁, o₂)) ≤ B₁) :
    success π S (seq2 P₁ P₂) Q ≤ revelation P₂ * B₁ := by
  have hs : success π S (seq2 P₁ P₂) Q = ∑ o₂, ∑ θ, π θ * ∑ o₁,
      P₁ θ o₁ * P₂ (θ, o₁) o₂ * ∑ a, Q (o₁, o₂) a * S θ a := by
    unfold success seq2
    rw [sum_comm]
    refine sum_congr rfl fun θ _ => ?_
    rw [← mul_sum, Fintype.sum_prod_type, sum_comm]
  rw [hs, revelation, sum_mul]
  refine sum_le_sum fun o₂ _ => ?_
  have hin : ∀ θ o₁, 0 ≤ ∑ a, Q (o₁, o₂) a * S θ a := fun θ o₁ =>
    sum_nonneg fun a _ => mul_nonneg (hQ _ a) (hS θ a)
  calc ∑ θ, π θ * ∑ o₁, P₁ θ o₁ * P₂ (θ, o₁) o₂ * ∑ a, Q (o₁, o₂) a * S θ a
      ≤ ∑ θ, π θ * ∑ o₁, colMax P₂ o₂ * (P₁ θ o₁ * ∑ a, Q (o₁, o₂) a * S θ a) := by
        refine sum_le_sum fun θ _ => mul_le_mul_of_nonneg_left ?_ (hπ θ)
        refine sum_le_sum fun o₁ _ => ?_
        rw [mul_comm (P₁ θ o₁), mul_assoc]
        exact mul_le_mul_of_nonneg_right (le_colMax P₂ (θ, o₁) o₂)
          (mul_nonneg (hP₁ θ o₁) (hin θ o₁))
    _ = colMax P₂ o₂ * success π S P₁ (fun o₁ => Q (o₁, o₂)) := by
        unfold success; rw [mul_sum]
        refine sum_congr rfl fun θ _ => ?_
        rw [← mul_sum]; ring
    _ ≤ colMax P₂ o₂ * B₁ := mul_le_mul_of_nonneg_left (hB o₂) (colMax_nonneg hP₂ o₂)

/-- **Two-block chain rule, earlier block priced by `Λ`.** If, for every first outcome `o₁`, the
second block alone (with `o₁` hard-wired) gives success `≤ B₂`, then `s ≤ Λ(P₁) · B₂`. -/
theorem chain_value_earlier (π : Θ → ℝ) (S : Θ → A → ℝ) (P₁ : Θ → O₁ → ℝ)
    (P₂ : Θ × O₁ → O₂ → ℝ) (Q : O₁ × O₂ → A → ℝ) (B₂ : ℝ) (hπ : ∀ θ, 0 ≤ π θ)
    (hS : ∀ θ a, 0 ≤ S θ a) (hP₁ : ∀ θ o, 0 ≤ P₁ θ o) (hP₂ : ∀ θ o, 0 ≤ P₂ θ o)
    (hQ : ∀ o a, 0 ≤ Q o a)
    (hB : ∀ o₁, success π S (fun θ => P₂ (θ, o₁)) (fun o₂ => Q (o₁, o₂)) ≤ B₂) :
    success π S (seq2 P₁ P₂) Q ≤ revelation P₁ * B₂ := by
  have hs : success π S (seq2 P₁ P₂) Q = ∑ o₁, ∑ θ, π θ * (P₁ θ o₁ * ∑ o₂,
      P₂ (θ, o₁) o₂ * ∑ a, Q (o₁, o₂) a * S θ a) := by
    unfold success seq2
    rw [sum_comm]
    refine sum_congr rfl fun θ _ => ?_
    rw [← mul_sum, Fintype.sum_prod_type]
    congr 1
    refine sum_congr rfl fun o₁ _ => ?_
    rw [mul_sum]; exact sum_congr rfl fun o₂ _ => by ring
  rw [hs, revelation, sum_mul]
  refine sum_le_sum fun o₁ _ => ?_
  have hin : ∀ θ, 0 ≤ ∑ o₂, P₂ (θ, o₁) o₂ * ∑ a, Q (o₁, o₂) a * S θ a := fun θ =>
    sum_nonneg fun o₂ _ => mul_nonneg (hP₂ _ o₂)
      (sum_nonneg fun a _ => mul_nonneg (hQ _ a) (hS θ a))
  calc ∑ θ, π θ * (P₁ θ o₁ * ∑ o₂, P₂ (θ, o₁) o₂ * ∑ a, Q (o₁, o₂) a * S θ a)
      ≤ ∑ θ, π θ * (colMax P₁ o₁ * ∑ o₂, P₂ (θ, o₁) o₂ * ∑ a, Q (o₁, o₂) a * S θ a) :=
        sum_le_sum fun θ _ => mul_le_mul_of_nonneg_left
          (mul_le_mul_of_nonneg_right (le_colMax P₁ θ o₁) (hin θ)) (hπ θ)
    _ = colMax P₁ o₁ * success π S (fun θ => P₂ (θ, o₁)) (fun o₂ => Q (o₁, o₂)) := by
        unfold success; rw [mul_sum]
        exact sum_congr rfl fun θ _ => by ring
    _ ≤ colMax P₁ o₁ * B₂ := mul_le_mul_of_nonneg_left (hB o₁) (colMax_nonneg hP₁ o₁)

/-- Unbounded agents: `s ≤ Λ̄(P₂) · s*(P₁)` (`Γ*(P₁ then P₂) ≤ Γ*(P₁) + R̄(P₂)`). -/
theorem chain_bayes_later [Nonempty O₁] [Nonempty A] (π : Θ → ℝ) (S : Θ → A → ℝ)
    (P₁ : Θ → O₁ → ℝ) (P₂ : Θ × O₁ → O₂ → ℝ)
    (Q : O₁ × O₂ → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a)
    (hP₁ : ∀ θ o, 0 ≤ P₁ θ o) (hP₂ : ∀ θ o, 0 ≤ P₂ θ o) (hQ : ∀ o a, 0 ≤ Q o a)
    (hQ1 : ∀ o, ∑ a, Q o a = 1) :
    success π S (seq2 P₁ P₂) Q ≤ revelation P₂ * bayesValue π S P₁ :=
  chain_value_later π S P₁ P₂ Q _ hπ hS hP₁ hP₂ hQ fun _ =>
    success_le_bayesValue π S P₁ _ (fun _ a => hQ _ a) (fun _ => hQ1 _)

end Chain

/-! ## The four-term decomposition (identity) -/

/-- With `0 < s ≤ s_T ≤ s* ≤ s_full` and `s₀ > 0` (natural logs; bits differ by a factor):
`log(s_full/s₀) − log(s/s₀) = log(s_full/s*) + log(s*/s_T) + log(s_T/s)`, and the three terms
(information shortfall, computation shortfall, agent residual) are nonnegative.
This is an identity, listed for completeness. -/
theorem control_decomposition (s s_T s_star s_full s₀ : ℝ) (hs : 0 < s) (h1 : s ≤ s_T)
    (h2 : s_T ≤ s_star) (h3 : s_star ≤ s_full) (h0 : 0 < s₀) :
    Real.log (s_full / s₀) - Real.log (s / s₀) =
      Real.log (s_full / s_star) + Real.log (s_star / s_T) + Real.log (s_T / s) ∧
    0 ≤ Real.log (s_full / s_star) ∧ 0 ≤ Real.log (s_star / s_T) ∧ 0 ≤ Real.log (s_T / s) := by
  have hT : 0 < s_T := hs.trans_le h1
  have hst : 0 < s_star := hT.trans_le h2
  have hf : 0 < s_full := hst.trans_le h3
  refine ⟨?_, Real.log_nonneg ((one_le_div hst).mpr h3), Real.log_nonneg ((one_le_div hT).mpr h2),
    Real.log_nonneg ((one_le_div hs).mpr h1)⟩
  rw [Real.log_div hf.ne' h0.ne', Real.log_div hs.ne' h0.ne', Real.log_div hf.ne' hst.ne',
    Real.log_div hst.ne' hT.ne', Real.log_div hT.ne' hs.ne']
  ring

end MTI.Compute
