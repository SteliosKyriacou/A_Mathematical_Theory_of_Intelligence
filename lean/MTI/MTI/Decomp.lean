import MTI.Theory
import MTI.Extensions
import MTI.Interp

/-!
# The five-component decomposition, knowledge, and measurement (V3 Paper T, `V3/theory/THEOREMS.md`)

Finite core of the V3 decomposition.  Notation follows `V3/NOTATION.md`: `s_null` is the success
of the ignorant reference `s_∅`, `s₀` the blind value, `s_K = s*_K`, `s_star = s*_τ`, `s_q`, `s`.

* `five_term_identity`: `log(s/s_∅) = κ* + Γ*_K − L_acq − L_int − L_dec`, with the signs.
* `knowledge_theorem`: an agent formed by data `z ∼ P_Z(·|φ)` about the task generator `φ ∼ μ`
  and then acting blind has `E_φ s_ρ(φ) ≤ Λ(P_Z) · s₀(π_μ)` (T1 on the meta-world).
* `knowledge_theorem_joint`: the same when the data may depend on the task instance too.
* `bv_null`, `zero_budget_reduction`: at budget zero the Bayes value is the blind value and the
  agent's knowledge `κ = κ* − L_int⁰ − L_dec⁰` with `κ ≤ κ*`.
* `wrong_prior_bound`: right likelihood, wrong prior `ρ` with `π ≤ c₁ ρ`, `ρ ≤ c₂ π` ⇒
  `s*_τ ≤ c₁ c₂ s_q` for every goal, history set and experiment channel (`L_int ≤ d_H(π,ρ)`).
* `split_not_identified`, `negative_decision_loss`: a finite instance in which two agents with the
  same transcript-and-action law have different (L_int, L_dec); and an agent with `L_dec < 0`.
* `rb_unbiased`, `rb_second_moment`: posterior-expected (Rao–Blackwellised) scores are unbiased
  for the agent's success and have second moment at most that of the realised score.
* `hybrid_telescope`: the dual-role (sequential) decomposition `log(s*/s) = Σ_t δ_t`, `δ_t ≥ 0`.
* `knowledge_conversion`, `knowledge_conversion_hilbert`: knowledge available from the training data
  (`s*_Z`, Bayes after the data) versus knowledge used, `κ̄ = κ*_μ + K*_Z − L^Z_int − L^Z_dec` with
  `0 ≤ K*_Z ≤ R(P_Z)`, `L^Z_int ≥ 0`, `L^Z_int + L^Z_dec ≥ 0`, and `L^Z_int ≤ max_z d_H`.
* `knowledge_single_run_tail`: for one trained agent the ceiling `K*(z) ≤ R(P_Z)` holds only on
  average; training sets with `K*(z) ≥ R(P_Z) + log c` have probability at most `1/c`.
* `pipeline_price_le`: chained prices of computation and the decision-stage correction (log
  algebra).
* `gamma_unique`: the log-ratio is the only additive, monotone, blind-zero, normalised control
  measure on `(0,1]²`.
-/

open Finset

set_option linter.unusedSectionVars false

namespace MTI.Decomp

open MTI.Interp

/-! ## V1: five-term identity -/

/-- **Five-term identity.** `log(s/s_∅) = log(s₀/s_∅) + log(s*_K/s₀) − log(s*_K/s*_τ)
− log(s*_τ/s_q) − log(s_q/s)`, i.e. `log(s/s_∅) = κ* + Γ*_K − L_acq − L_int − L_dec`, with
`L_acq ≥ 0`, `L_int ≥ 0`, `L_int + L_dec ≥ 0` (natural logs; bits differ by a constant factor). -/
theorem five_term_identity (s s_q s_star s_K s₀ s_null : ℝ) (hs : 0 < s) (hq : 0 < s_q)
    (h1 : s_q ≤ s_star) (h2 : s_star ≤ s_K) (h3 : s ≤ s_star) (h0 : 0 < s₀) (hn : 0 < s_null) :
    Real.log (s / s_null) = Real.log (s₀ / s_null) + Real.log (s_K / s₀)
        - Real.log (s_K / s_star) - Real.log (s_star / s_q) - Real.log (s_q / s) ∧
    0 ≤ Real.log (s_K / s_star) ∧ 0 ≤ Real.log (s_star / s_q) ∧
    0 ≤ Real.log (s_star / s_q) + Real.log (s_q / s) := by
  obtain ⟨hid, ha, hi, hc⟩ := interp_identity s s_q s_star s_K s₀ hs hq h1 h2 h3 h0
  refine ⟨?_, ha, hi, hc⟩
  have e1 : Real.log (s / s_null) = Real.log (s / s₀) + Real.log (s₀ / s_null) := by
    rw [Real.log_div hs.ne' hn.ne', Real.log_div hs.ne' h0.ne', Real.log_div h0.ne' hn.ne']; ring
  rw [e1, hid]; ring

/-! ## V2: knowledge theorem -/

section Knowledge

variable {Φ Θ A Z : Type*} [Fintype Φ] [Fintype Θ] [Fintype A] [Fintype Z]
  [Nonempty Φ] [Nonempty A]

/-- Expected gain of action `a` under generator `φ`: `S̄(φ,a) = Σ_θ π_φ(θ) S(θ,a)`. -/
def metaGain (πφ : Φ → Θ → ℝ) (S : Θ → A → ℝ) : Φ → A → ℝ := fun φ a => ∑ θ, πφ φ θ * S θ a

/-- Marginal prior `π_μ(θ) = Σ_φ μ(φ) π_φ(θ)`. -/
def marginal (μ : Φ → ℝ) (πφ : Φ → Θ → ℝ) : Θ → ℝ := fun θ => ∑ φ, μ φ * πφ φ θ

lemma blindValue_meta (μ : Φ → ℝ) (πφ : Φ → Θ → ℝ) (S : Θ → A → ℝ) :
    blindValue μ (metaGain πφ S) = blindValue (marginal μ πφ) S := by
  unfold blindValue metaGain marginal
  congr 1
  funext a
  simp_rw [mul_sum, sum_mul]
  rw [sum_comm]
  exact sum_congr rfl fun _ _ => sum_congr rfl fun _ _ => by ring

/-- **Knowledge theorem.** The task generator `φ ∼ μ` draws worlds `θ ∼ π_φ`.  An agent whose state
was formed from data `z ∼ P_Z(·|φ)` (training, instruction, design) and then acts blind with any
randomised policy `Q(a|z)` has expected success at most `Λ(P_Z) · s₀(π_μ)`, the revelation factor of
the data channel times the blind value of an agent that has not seen the data:
`log(E s_ρ / s₀(π_μ)) ≤ R(P_Z)`.  No agent knows more than its past experience revealed. -/
theorem knowledge_theorem (μ : Φ → ℝ) (πφ : Φ → Θ → ℝ) (S : Θ → A → ℝ) (PZ : Φ → Z → ℝ)
    (Q : Z → A → ℝ) (hμ : ∀ φ, 0 ≤ μ φ) (hπ : ∀ φ θ, 0 ≤ πφ φ θ) (hS : ∀ θ a, 0 ≤ S θ a)
    (hP : ∀ φ z, 0 ≤ PZ φ z) (hQ : ∀ z a, 0 ≤ Q z a) (hQ1 : ∀ z, ∑ a, Q z a = 1) :
    ∑ φ, μ φ * ∑ z, PZ φ z * ∑ a, Q z a * ∑ θ, πφ φ θ * S θ a
      ≤ revelation PZ * blindValue (marginal μ πφ) S := by
  rw [← blindValue_meta]
  exact experience_theorem μ (metaGain πφ S) PZ Q hμ
    (fun φ a => sum_nonneg fun θ _ => mul_nonneg (hπ φ θ) (hS θ a)) hP hQ hQ1

/-- **Knowledge theorem, contamination form.** If the data may depend on the task instance as well
(`z ∼ P_Z(·|φ,θ)`, e.g. public benchmark boards seen in training), the same bound holds with the
revelation factor of the channel from `(φ,θ)` to the data. -/
theorem knowledge_theorem_joint [Nonempty Θ] (μ : Φ → ℝ) (πφ : Φ → Θ → ℝ) (S : Θ → A → ℝ)
    (PZ : Φ × Θ → Z → ℝ) (Q : Z → A → ℝ) (hμ : ∀ φ, 0 ≤ μ φ) (hπ : ∀ φ θ, 0 ≤ πφ φ θ)
    (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ ω z, 0 ≤ PZ ω z) (hQ : ∀ z a, 0 ≤ Q z a)
    (hQ1 : ∀ z, ∑ a, Q z a = 1) :
    success (fun ω : Φ × Θ => μ ω.1 * πφ ω.1 ω.2) (fun ω a => S ω.2 a) PZ Q
      ≤ revelation PZ * blindValue (marginal μ πφ) S := by
  have hb : blindValue (fun ω : Φ × Θ => μ ω.1 * πφ ω.1 ω.2) (fun ω a => S ω.2 a)
      = blindValue (marginal μ πφ) S := by
    unfold blindValue marginal
    congr 1
    funext a
    rw [Fintype.sum_prod_type]
    simp_rw [sum_mul]
    rw [sum_comm]
  rw [← hb]
  exact experience_theorem _ _ PZ Q (fun ω => mul_nonneg (hμ ω.1) (hπ ω.1 ω.2))
    (fun ω a => hS ω.2 a) hP hQ hQ1

/-- Meta-level joint weight of data `z` and world `θ`: `W(z,θ) = Σ_φ μ(φ) P_Z(z|φ) π_φ(θ)`
(unnormalised predictive prior after the training data). -/
def metaJoint (μ : Φ → ℝ) (πφ : Φ → Θ → ℝ) (PZ : Φ → Z → ℝ) : Z → Θ → ℝ :=
  fun z θ => ∑ φ, μ φ * PZ φ z * πφ φ θ

omit [Fintype A] [Fintype Z] in
lemma meta_val (μ : Φ → ℝ) (πφ : Φ → Θ → ℝ) (S : Θ → A → ℝ) (PZ : Φ → Z → ℝ) (z : Z) (a : A) :
    ∑ φ, μ φ * PZ φ z * metaGain πφ S φ a = Interp.val (metaJoint μ πφ PZ z) S a := by
  unfold metaGain metaJoint Interp.val
  simp_rw [mul_sum, sum_mul]
  rw [sum_comm]
  exact sum_congr rfl fun _ _ => sum_congr rfl fun _ _ => by ring

/-- **Knowledge conversion.** Knowledge available from the training experience versus knowledge
used.
On the meta-world (generators `φ ∼ μ`, data `z ∼ P_Z(·|φ)`, meta-gain `S̄(φ,a) = Σ_θ π_φ(θ) S(θ,a)`)
let `s*_Z` be the Bayes value of the data channel (best blind action given the data), `s_{q,Z}` the
value
of the agent's prior-optimal blind actions `a_ρ(z)`, `E s_ρ` its knowledge-probe success, `s₀ =
s₀(π_μ)`
and `s_∅ > 0` the ignorant reference.  Then, for every agent whose blind action depends on the data
only
(`Q : Z → A → ℝ`),
`log(E s_ρ/s_∅) = log(s₀/s_∅) + log(s*_Z/s₀) − log(s*_Z/s_{q,Z}) − log(s_{q,Z}/E s_ρ)`,
i.e. `κ̄ = κ*_μ + K*_Z − L^Z_int − L^Z_dec`, with `0 ≤ K*_Z ≤ R(P_Z)`, `L^Z_int ≥ 0` and
`L^Z_int + L^Z_dec ≥ 0` (knowledge-conversion loss).  The inequalities are the experience theorem,
`s ≤ s*` and `s₀ ≤ s*` on the meta-world; they are not hypotheses. -/
theorem knowledge_conversion (μ : Φ → ℝ) (πφ : Φ → Θ → ℝ) (S : Θ → A → ℝ)
    (PZ : Φ → Z → ℝ) (Q : Z → A → ℝ) (aρ : Z → A) (s_null : ℝ)
    (hμ : ∀ φ, 0 ≤ μ φ) (hπ : ∀ φ θ, 0 ≤ πφ φ θ) (hS : ∀ θ a, 0 ≤ S θ a)
    (hP : ∀ φ z, 0 ≤ PZ φ z) (hP1 : ∀ φ, ∑ z, PZ φ z = 1) (hQ : ∀ z a, 0 ≤ Q z a)
    (hQ1 : ∀ z, ∑ a, Q z a = 1) (hn : 0 < s_null)
    (hρ : 0 < success μ (metaGain πφ S) PZ Q)
    (hq : 0 < ∑ z, ∑ φ, μ φ * PZ φ z * metaGain πφ S φ (aρ z)) :
    let s₀ := blindValue (marginal μ πφ) S
    let sZ := bayesValue μ (metaGain πφ S) PZ
    let sqZ := ∑ z, ∑ φ, μ φ * PZ φ z * metaGain πφ S φ (aρ z)
    let sρ := success μ (metaGain πφ S) PZ Q
    Real.log (sρ / s_null) = Real.log (s₀ / s_null) + Real.log (sZ / s₀)
        - Real.log (sZ / sqZ) - Real.log (sqZ / sρ) ∧
    0 ≤ Real.log (sZ / s₀) ∧ Real.log (sZ / s₀) ≤ Real.log (revelation PZ) ∧
    0 ≤ Real.log (sZ / sqZ) ∧ 0 ≤ Real.log (sZ / sqZ) + Real.log (sqZ / sρ) := by
  intro s₀ sZ sqZ sρ
  classical
  have hSm : ∀ φ a, 0 ≤ metaGain πφ S φ a := fun φ a =>
    sum_nonneg fun θ _ => mul_nonneg (hπ φ θ) (hS θ a)
  have h_rho_le : sρ ≤ sZ := success_le_bayesValue μ (metaGain πφ S) PZ Q hQ hQ1
  have h_q_le : sqZ ≤ sZ := by
    unfold sqZ sZ bayesValue
    refine sum_le_sum fun z _ => ?_
    have := le_sup' (fun a => ∑ φ, μ φ * PZ φ z * metaGain πφ S φ a) (mem_univ (aρ z))
    exact this
  have h0_le : s₀ ≤ sZ := by
    have := blindValue_le_bayesValue μ (metaGain πφ S) PZ hP1
    rwa [blindValue_meta] at this
  have h_le_L : sZ ≤ revelation PZ * s₀ := by
    have := bayesValue_le_revelation_mul μ (metaGain πφ S) PZ hμ hSm hP
    rwa [blindValue_meta] at this
  have hΛ0 : 0 ≤ revelation PZ := revelation_nonneg hP
  have hZ : 0 < sZ := hq.trans_le h_q_le
  have h0 : 0 < s₀ := by
    by_contra h; replace h := not_lt.mp h
    have : revelation PZ * s₀ ≤ 0 := mul_nonpos_of_nonneg_of_nonpos hΛ0 h
    linarith
  have hΛ : 0 < revelation PZ := by
    by_contra h; replace h := not_lt.mp h
    have : revelation PZ * s₀ ≤ 0 := mul_nonpos_of_nonpos_of_nonneg h h0.le
    linarith
  refine ⟨?_, Real.log_nonneg ((one_le_div h0).mpr h0_le), ?_,
    Real.log_nonneg ((one_le_div hq).mpr h_q_le), ?_⟩
  · rw [Real.log_div hρ.ne' hn.ne', Real.log_div h0.ne' hn.ne', Real.log_div hZ.ne' h0.ne',
      Real.log_div hZ.ne' hq.ne', Real.log_div hq.ne' hρ.ne']; ring
  · exact Real.log_le_log (div_pos hZ h0) ((div_le_iff₀ h0).mpr h_le_L)
  · rw [Real.log_div hZ.ne' hq.ne', Real.log_div hq.ne' hρ.ne']
    have := Real.log_le_log hρ h_rho_le; linarith

/-- **Knowledge conversion, Hilbert bound.** If after each data value `z` the agent's prior `ρ_z`
and the Bayes predictive weights `W(z,·)` satisfy `W ≤ c₁ ρ`, `ρ ≤ c₂ W` with `c₁ c₂ ≤ C`, and the
agent's blind action `a_ρ(z)` is optimal for `ρ_z`, then `s*_Z ≤ C · s_{q,Z}`, i.e.
`L^Z_int ≤ log C ≤ max_z d_H(π_z, ρ_z)` (the Hilbert distance from the agent's prior to the Bayes
posterior-predictive after its training data), and every blind policy has `E s_ρ ≤ C · s_{q,Z}`. -/
theorem knowledge_conversion_hilbert (μ : Φ → ℝ) (πφ : Φ → Θ → ℝ) (S : Θ → A → ℝ)
    (PZ : Φ → Z → ℝ) (ρ : Z → Θ → ℝ) (aρ : Z → A) (Q : Z → A → ℝ) (c₁ c₂ : Z → ℝ) (C : ℝ)
    (hμ : ∀ φ, 0 ≤ μ φ) (hπ : ∀ φ θ, 0 ≤ πφ φ θ) (hS : ∀ θ a, 0 ≤ S θ a) (hP : ∀ φ z, 0 ≤ PZ φ z)
    (hc₁ : ∀ z, 0 ≤ c₁ z) (hp : ∀ z θ, metaJoint μ πφ PZ z θ ≤ c₁ z * ρ z θ)
    (hq : ∀ z θ, ρ z θ ≤ c₂ z * metaJoint μ πφ PZ z θ) (hC : ∀ z, c₁ z * c₂ z ≤ C)
    (haq : ∀ z a, Interp.val (ρ z) S a ≤ Interp.val (ρ z) S (aρ z))
    (hQ : ∀ z a, 0 ≤ Q z a) (hQ1 : ∀ z, ∑ a, Q z a = 1) :
    bayesValue μ (metaGain πφ S) PZ ≤ C * ∑ z, ∑ φ, μ φ * PZ φ z * metaGain πφ S φ (aρ z) ∧
    success μ (metaGain πφ S) PZ Q ≤ C * ∑ z, ∑ φ, μ φ * PZ φ z * metaGain πφ S φ (aρ z) := by
  have hW : ∀ z θ, 0 ≤ metaJoint μ πφ PZ z θ := fun z θ =>
    sum_nonneg fun φ _ => mul_nonneg (mul_nonneg (hμ φ) (hP φ z)) (hπ φ θ)
  have e_bv : bayesValue μ (metaGain πφ S) PZ = bv (metaJoint μ πφ PZ) S := by
    unfold bayesValue bv
    exact sum_congr rfl fun z _ => by simp_rw [meta_val]
  have e_sq : ∑ z, ∑ φ, μ φ * PZ φ z * metaGain πφ S φ (aρ z) = sqv (metaJoint μ πφ PZ) S aρ := by
    unfold sqv; exact sum_congr rfl fun z _ => meta_val μ πφ S PZ z (aρ z)
  have e_s : success μ (metaGain πφ S) PZ Q = sav (metaJoint μ πφ PZ) S Q := by
    rw [success_eq]; unfold sav
    exact sum_congr rfl fun z _ => sum_congr rfl fun a _ => by rw [meta_val]
  rw [e_bv, e_sq, e_s]
  exact ⟨interp_bound_avg _ ρ S hS hW c₁ c₂ C hc₁ hp hq hC aρ haq,
    agent_gain_avg _ ρ S hS hW c₁ c₂ C hc₁ hp hq hC aρ haq Q hQ hQ1⟩

/-- **Knowledge conversion for one trained agent (single-training-run tail bound).**
Per training set `z`, the Bayes value after the data is `s*(z) = b(z)/P(z)` with
`b(z) = max_a Σ_φ μ(φ) P_Z(z|φ) S̄(φ,a)` and `P(z) = Σ_φ μ(φ) P_Z(z|φ)`.  The ceiling
`K*(z) = log(s*(z)/s₀(π_μ)) ≤ R(P_Z)` can fail for a single `z`, but only with small probability:
the training sets on which `s*(z) ≥ c·Λ(P_Z)·s₀(π_μ)` (i.e. `K*(z) ≥ R(P_Z) + log c`) have total
probability at most `1/c`.  (Markov's inequality applied to `Σ_z b(z) = s*_Z ≤ Λ(P_Z) s₀(π_μ)`.) -/
theorem knowledge_single_run_tail (μ : Φ → ℝ) (πφ : Φ → Θ → ℝ) (S : Θ → A → ℝ)
    (PZ : Φ → Z → ℝ) (hμ : ∀ φ, 0 ≤ μ φ) (hπ : ∀ φ θ, 0 ≤ πφ φ θ) (hS : ∀ θ a, 0 ≤ S θ a)
    (hP : ∀ φ z, 0 ≤ PZ φ z) (c : ℝ) (hc : 0 < c)
    (h0 : 0 < revelation PZ * blindValue (marginal μ πφ) S) :
    ∑ z ∈ univ.filter (fun z => c * (revelation PZ * blindValue (marginal μ πφ) S) *
        ∑ φ, μ φ * PZ φ z ≤
          univ.sup' univ_nonempty (fun a => ∑ φ, μ φ * PZ φ z * metaGain πφ S φ a)),
      ∑ φ, μ φ * PZ φ z ≤ 1 / c := by
  classical
  have hSm : ∀ φ a, 0 ≤ metaGain πφ S φ a := fun φ a =>
    sum_nonneg fun θ _ => mul_nonneg (hπ φ θ) (hS θ a)
  have hb : ∀ z, 0 ≤ univ.sup' univ_nonempty
      (fun a => ∑ φ, μ φ * PZ φ z * metaGain πφ S φ a) := by
    intro z
    obtain ⟨a⟩ := (inferInstance : Nonempty A)
    exact le_trans (sum_nonneg fun φ _ => mul_nonneg (mul_nonneg (hμ φ) (hP φ z)) (hSm φ a))
      (le_sup' (fun a => ∑ φ, μ φ * PZ φ z * metaGain πφ S φ a) (mem_univ a))
  have hBV : bayesValue μ (metaGain πφ S) PZ
      ≤ revelation PZ * blindValue (marginal μ πφ) S := by
    have := bayesValue_le_revelation_mul μ (metaGain πφ S) PZ hμ hSm hP
    rwa [blindValue_meta] at this
  have hcL : 0 < c * (revelation PZ * blindValue (marginal μ πφ) S) := mul_pos hc h0
  calc ∑ z ∈ univ.filter (fun z => c * (revelation PZ * blindValue (marginal μ πφ) S) *
        ∑ φ, μ φ * PZ φ z ≤
          univ.sup' univ_nonempty (fun a => ∑ φ, μ φ * PZ φ z * metaGain πφ S φ a)),
        ∑ φ, μ φ * PZ φ z
      ≤ ∑ z ∈ univ.filter (fun z => c * (revelation PZ * blindValue (marginal μ πφ) S) *
        ∑ φ, μ φ * PZ φ z ≤
          univ.sup' univ_nonempty (fun a => ∑ φ, μ φ * PZ φ z * metaGain πφ S φ a)),
        univ.sup' univ_nonempty (fun a => ∑ φ, μ φ * PZ φ z * metaGain πφ S φ a) /
          (c * (revelation PZ * blindValue (marginal μ πφ) S)) := by
        refine sum_le_sum fun z hz => ?_
        rw [le_div_iff₀ hcL]
        have h := (mem_filter.mp hz).2
        linarith [h, mul_comm (∑ φ, μ φ * PZ φ z)
          (c * (revelation PZ * blindValue (marginal μ πφ) S))]
    _ ≤ ∑ z, univ.sup' univ_nonempty (fun a => ∑ φ, μ φ * PZ φ z * metaGain πφ S φ a) /
          (c * (revelation PZ * blindValue (marginal μ πφ) S)) :=
        sum_le_sum_of_subset_of_nonneg (filter_subset _ _) fun z _ _ => div_nonneg (hb z) hcL.le
    _ = bayesValue μ (metaGain πφ S) PZ / (c * (revelation PZ * blindValue (marginal μ πφ) S)) := by
        rw [← sum_div]; rfl
    _ ≤ (revelation PZ * blindValue (marginal μ πφ) S) /
          (c * (revelation PZ * blindValue (marginal μ πφ) S)) := by gcongr
    _ = 1 / c := by rw [div_mul_eq_div_div_swap, div_self h0.ne']

end Knowledge

/-! ## V3: zero-budget reduction -/

section ZeroBudget

variable {Θ A : Type*} [Fintype Θ] [Fintype A] [Nonempty A]

/-- At budget zero (one history, the null experiment) the Bayes value is the blind value. -/
theorem bv_null (π : Θ → ℝ) (S : Θ → A → ℝ) :
    bv (fun (_ : Unit) θ => π θ) S = blindValue π S := by
  simp [bv, blindValue, Interp.val]

/-- **Zero-budget reduction: knowledge is the interpretation of the null experiment.**
With `s_ρ` the agent's success at `K = 0`, `s_q⁰` the value of the action optimal for its prior,
`log(s_ρ/s_∅) = log(s₀/s_∅) − log(s₀/s_q⁰) − log(s_q⁰/s_ρ)`, i.e. `κ = κ* − L_int⁰ − L_dec⁰`, with
`L_int⁰ ≥ 0`, `L_int⁰ + L_dec⁰ ≥ 0`, hence `κ ≤ κ*`. -/
theorem zero_budget_reduction (π : Θ → ℝ) (S : Θ → A → ℝ) (aq : A)
    (Q : A → ℝ) (hQ : ∀ a, 0 ≤ Q a) (hQ1 : ∑ a, Q a = 1) (s_null : ℝ) (hn : 0 < s_null)
    (hρ : 0 < ∑ a, Q a * ∑ θ, π θ * S θ a) (hq0 : 0 < ∑ θ, π θ * S θ aq) :
    let s₀ := blindValue π S
    let s_q0 := ∑ θ, π θ * S θ aq
    let s_ρ := ∑ a, Q a * ∑ θ, π θ * S θ a
    Real.log (s_ρ / s_null) =
      Real.log (s₀ / s_null) - Real.log (s₀ / s_q0) - Real.log (s_q0 / s_ρ) ∧
    0 ≤ Real.log (s₀ / s_q0) ∧ 0 ≤ Real.log (s₀ / s_q0) + Real.log (s_q0 / s_ρ) ∧
    Real.log (s_ρ / s_null) ≤ Real.log (s₀ / s_null) := by
  intro s₀ s_q0 s_ρ
  have hle_q : s_q0 ≤ s₀ := le_blindValue π S aq
  have hle_ρ : s_ρ ≤ s₀ := by
    have := sav_le_bv (fun (_ : Unit) θ => π θ) S (fun _ a => Q a) (fun _ a => hQ a) (fun _ => hQ1)
    rw [bv_null] at this
    simpa [sav, Interp.val] using this
  have h0 : 0 < s₀ := hq0.trans_le hle_q
  refine ⟨?_, Real.log_nonneg ((one_le_div hq0).mpr hle_q), ?_, ?_⟩
  · rw [Real.log_div hρ.ne' hn.ne', Real.log_div h0.ne' hn.ne', Real.log_div h0.ne' hq0.ne',
      Real.log_div hq0.ne' hρ.ne']; ring
  · rw [Real.log_div h0.ne' hq0.ne', Real.log_div hq0.ne' hρ.ne']
    have := Real.log_le_log hρ hle_ρ; linarith
  · exact Real.log_le_log (div_pos hρ hn) (div_le_div_of_nonneg_right hle_ρ hn.le)

end ZeroBudget

/-! ## V4: wrong-prior bound -/

section WrongPrior

variable {Θ A H : Type*} [Fintype Θ] [Fintype A] [Fintype H] [Nonempty A]

/-- **Wrong prior, right likelihood.** If the agent updates a prior `ρ` with the correct likelihood
`P(h|θ)` and `π ≤ c₁ ρ`, `ρ ≤ c₂ π` pointwise, then for every nonnegative goal and every experiment
channel `s*_τ ≤ c₁ c₂ s_q`, i.e. `L_int ≤ log(c₁c₂)`; with the best constants this is
`L_int ≤ d_H(π, ρ)` at every budget. -/
theorem wrong_prior_bound (π ρ : Θ → ℝ) (P : Θ → H → ℝ) (S : Θ → A → ℝ) (c₁ c₂ : ℝ)
    (hπ : ∀ θ, 0 ≤ π θ) (hP : ∀ θ h, 0 ≤ P θ h) (hS : ∀ θ a, 0 ≤ S θ a) (hc₁ : 0 ≤ c₁)
    (h1 : ∀ θ, π θ ≤ c₁ * ρ θ) (h2 : ∀ θ, ρ θ ≤ c₂ * π θ) (aq : H → A)
    (haq : ∀ h a, val (fun θ => ρ θ * P θ h) S a ≤ val (fun θ => ρ θ * P θ h) S (aq h)) :
    bv (fun h θ => π θ * P θ h) S ≤ c₁ * c₂ * sqv (fun h θ => π θ * P θ h) S aq :=
  interp_bound_avg (fun h θ => π θ * P θ h) (fun h θ => ρ θ * P θ h) S hS
    (fun h θ => mul_nonneg (hπ θ) (hP θ h)) (fun _ => c₁) (fun _ => c₂) (c₁ * c₂) (fun _ => hc₁)
    (fun h θ => (wrong_prior_ratio π ρ (fun θ => P θ h) (fun θ => hP θ h) c₁ c₂ h1 h2).1 θ)
    (fun h θ => (wrong_prior_ratio π ρ (fun θ => P θ h) (fun θ => hP θ h) c₁ c₂ h1 h2).2 θ)
    (fun _ => le_refl _) aq haq

end WrongPrior

/-! ## V5, V7: non-identification of the split; negative decision loss -/

section Instance

/-- Two worlds, posterior `(0.6, 0.4)` (world `false` more likely), identification goal. -/
noncomputable def Jx : Unit → Bool → ℝ := fun _ θ => if θ then 4 / 10 else 6 / 10
/-- The swapped (wrong) belief `(0.4, 0.6)`. -/
noncomputable def qx : Unit → Bool → ℝ := fun _ θ => if θ then 6 / 10 else 4 / 10
def Sx : Bool → Bool → ℝ := fun θ a => if θ = a then 1 else 0

lemma val_Jx (a : Bool) : val (Jx ()) Sx a = if a then 4 / 10 else 6 / 10 := by
  cases a <;> simp [Interp.val, Jx, Sx]

lemma val_qx (a : Bool) : val (qx ()) Sx a = if a then 6 / 10 else 4 / 10 := by
  cases a <;> simp [Interp.val, qx, Sx]

lemma bv_Jx : bv Jx Sx = 6 / 10 := by
  unfold bv
  simp only [Fintype.univ_punit, sum_singleton]
  apply le_antisymm
  · exact sup'_le _ _ fun a _ => by rw [val_Jx]; split_ifs <;> norm_num
  · exact le_sup' (f := fun a => val (Jx ()) Sx a) (mem_univ false) |>.trans' (by simp [val_Jx])

/-- **The split is not identified without beliefs.** The agent plays `true` after the (single)
history.  Agent 1 holds the correct belief `Jx` (belief-optimal action `false`); agent 2 holds the
swapped belief `qx` (belief-optimal action `true`).  Their transcript-and-action laws coincide, so
`s* = 0.6` and `s = 0.4` coincide, but agent 1 has `(s_q) = 0.6` (`L_int = 0`, `L_dec = log 1.5`)
and agent 2 has `s_q = 0.4` (`L_int = log 1.5`, `L_dec = 0`). -/
theorem split_not_identified :
    (∀ a, val (Jx ()) Sx a ≤ val (Jx ()) Sx false) ∧ (∀ a, val (qx ()) Sx a ≤ val (qx ()) Sx true) ∧
    bv Jx Sx = 6 / 10 ∧
    sav Jx Sx (fun _ a => if a = true then 1 else 0) = 4 / 10 ∧
    sqv Jx Sx (fun _ => false) = 6 / 10 ∧ sqv Jx Sx (fun _ => true) = 4 / 10 := by
  refine ⟨fun a => ?_, fun a => ?_, bv_Jx, ?_, ?_, ?_⟩
  · cases a <;> norm_num [val_Jx]
  · cases a <;> norm_num [val_qx]
  · simp [sav, val_Jx]
  · simp [sqv, val_Jx]
  · simp [sqv, val_Jx]

/-- **Negative decision loss.** With the swapped belief `qx` (belief-optimal action `true`, value
0.4), an agent that acts against its belief and plays `false` gets 0.6 > 0.4: `L_dec < 0`. -/
theorem negative_decision_loss :
    (∀ a, val (qx ()) Sx a ≤ val (qx ()) Sx true) ∧
    sqv Jx Sx (fun _ => true) < sav Jx Sx (fun _ a => if a = false then 1 else 0) := by
  refine ⟨fun a => by cases a <;> norm_num [val_qx], ?_⟩
  simp [sav, sqv, val_Jx]
  norm_num

end Instance

/-! ## V6: Rao–Blackwellised scores -/

section RB

variable {Θ A H : Type*} [Fintype Θ] [Fintype A] [Fintype H]

/-- History probability `m(h) = Σ_θ J(h,θ)`. -/
def mass (J : H → Θ → ℝ) (h : H) : ℝ := ∑ θ, J h θ

/-- Posterior-expected score `v_h(a) = E[S(θ,a) | h]`. -/
noncomputable def rbScore (J : H → Θ → ℝ) (S : Θ → A → ℝ) (h : H) (a : A) : ℝ :=
  val (J h) S a / mass J h

omit [Fintype A] [Fintype H] in
lemma val_eq_zero_of_mass (J : H → Θ → ℝ) (S : Θ → A → ℝ) (hJ : ∀ h θ, 0 ≤ J h θ) (h : H)
    (hm : mass J h = 0) (a : A) : val (J h) S a = 0 := by
  have hz := (sum_eq_zero_iff_of_nonneg (fun θ _ => hJ h θ)).1 hm
  exact sum_eq_zero fun θ hθ => by rw [hz θ hθ, zero_mul]

/-- **Unbiasedness of the posterior-expected score.** If tasks are drawn from the prior, the
expected posterior-expected score `Σ_h m(h) Σ_a Q(a|h) v_h(a)` equals the agent's success
`Σ_{h,θ,a} J(h,θ) Q(a|h) S(θ,a)` (= `sav`). -/
theorem rb_unbiased (J : H → Θ → ℝ) (S : Θ → A → ℝ) (Q : H → A → ℝ) (hJ : ∀ h θ, 0 ≤ J h θ) :
    ∑ h, mass J h * ∑ a, Q h a * rbScore J S h a = sav J S Q := by
  unfold sav
  refine sum_congr rfl fun h _ => ?_
  by_cases hm : mass J h = 0
  · rw [hm, zero_mul]
    exact (sum_eq_zero fun a _ => by rw [val_eq_zero_of_mass J S hJ h hm a, mul_zero]).symm
  · rw [mul_sum]
    exact sum_congr rfl fun a _ => by unfold rbScore; field_simp

/-- **Variance reduction.** The second moment of the posterior-expected score is at most that of
the realised score `S(θ,a)` (equal means by `rb_unbiased`, so its variance is no larger):
`Σ_h m(h) Σ_a Q(a|h) v_h(a)² ≤ Σ_{h,a} Q(a|h) Σ_θ J(h,θ) S(θ,a)²`. -/
theorem rb_second_moment (J : H → Θ → ℝ) (S : Θ → A → ℝ) (Q : H → A → ℝ)
    (hJ : ∀ h θ, 0 ≤ J h θ) (hQ : ∀ h a, 0 ≤ Q h a) :
    ∑ h, mass J h * ∑ a, Q h a * rbScore J S h a ^ 2
      ≤ ∑ h, ∑ a, Q h a * ∑ θ, J h θ * S θ a ^ 2 := by
  refine sum_le_sum fun h _ => ?_
  rw [mul_sum]
  refine sum_le_sum fun a _ => ?_
  have hm0 : 0 ≤ mass J h := sum_nonneg fun θ _ => hJ h θ
  have hR : 0 ≤ ∑ θ, J h θ * S θ a ^ 2 := sum_nonneg fun θ _ => mul_nonneg (hJ h θ) (sq_nonneg _)
  -- Cauchy–Schwarz: (Σ J S)² ≤ (Σ J)(Σ J S²)
  have hcs : val (J h) S a ^ 2 ≤ mass J h * ∑ θ, J h θ * S θ a ^ 2 :=
    sum_sq_le_sum_mul_sum_of_sq_le_mul univ (fun θ _ => hJ h θ)
      (fun θ _ => mul_nonneg (hJ h θ) (sq_nonneg _)) (fun θ _ => le_of_eq (by ring))
  rcases hm0.eq_or_lt with hm | hm
  · rw [← hm, zero_mul]; exact mul_nonneg (hQ h a) hR
  · unfold rbScore
    rw [div_pow, mul_left_comm]
    refine mul_le_mul_of_nonneg_left ?_ (hQ h a)
    rw [mul_div_assoc', div_le_iff₀ (by positivity)]
    nlinarith [hcs]

end RB

/-! ## Dual-role (sequential) decomposition and the price of computation -/

/-- **Hybrid-policy telescoping.** If `x t = s(σ_t)` is the success of the policy that follows the
agent for `t` steps and then plays optimally (`x 0 = s*`, `x n = s`) and `x (t+1) ≤ x t`, then
`log(s*/s) = Σ_{t<n} δ_t` with `δ_t = log(x t / x (t+1)) ≥ 0`. -/
theorem hybrid_telescope (x : ℕ → ℝ) (n : ℕ) (hx : ∀ t, 0 < x t) (hmono : ∀ t, x (t + 1) ≤ x t) :
    Real.log (x 0 / x n) = ∑ t ∈ range n, Real.log (x t / x (t + 1)) ∧
    ∀ t, 0 ≤ Real.log (x t / x (t + 1)) := by
  refine ⟨?_, fun t => Real.log_nonneg ((one_le_div (hx _)).mpr (hmono t))⟩
  have : ∀ t, Real.log (x t / x (t + 1)) = Real.log (x t) - Real.log (x (t + 1)) := fun t =>
    Real.log_div (hx t).ne' (hx (t + 1)).ne'
  simp_rw [this]
  rw [sum_range_sub', Real.log_div (hx 0).ne' (hx n).ne']

/-- **Per-step interpretation/decision split.** With `y = E V*(h_t)`, `z = E V*(h_t, a_q)`,
`w = E V*(h_t, a_t)` and `z ≤ y`, `w ≤ y`: `δ_t = δ_t^int + δ_t^dec`, `δ_t^int ≥ 0`, `δ_t ≥ 0`. -/
theorem step_split (y z w : ℝ) (hz : 0 < z) (hw : 0 < w) (hzy : z ≤ y) (hwy : w ≤ y) :
    Real.log (y / w) = Real.log (y / z) + Real.log (z / w) ∧ 0 ≤ Real.log (y / z) ∧
    0 ≤ Real.log (y / w) := by
  have hy : 0 < y := hz.trans_le hzy
  refine ⟨?_, Real.log_nonneg ((one_le_div hz).mpr hzy), Real.log_nonneg ((one_le_div hw).mpr hwy)⟩
  rw [Real.log_div hy.ne' hw.ne', Real.log_div hy.ne' hz.ne', Real.log_div hz.ne' hw.ne']; ring

/-- **Pipeline prices of computation (log algebra; the content is in the hypotheses).**
Chained values: best budget-`K` value `s_K`, best value of a `T_a`-bounded strategy `s_a`, value
`s_q` of
acting belief-optimally on the best `T_i`-bounded belief, best value `s_D` of any belief-measurable
decision map on that belief, best value `s_d` of a `T_d`-bounded decision map, and the best value
`s_T` of a `T`-bounded agent.  If `s_q ≤ s_D ≤ s_a ≤ s_K`, `s_d ≤ s_D` and the pipeline is
admissible
(`s_d ≤ s_T ≤ s_K`), then `log(s_K/s_d) = Δ_acq + Δ_int + C_dec + Δ_dec` with the three prices
`Δ_acq = log(s_K/s_a)`, `Δ_int = log(s_a/s_q)`, `Δ_dec = log(s_D/s_d)` nonnegative, the
decision-stage
correction `C_dec = log(s_q/s_D) ∈ [−Δ_int, 0]`, and `Δ_comp = log(s_K/s_T) ≤ Δ_acq + Δ_int +
Δ_dec`. -/
theorem pipeline_price_le (s_K s_T s_a s_q s_D s_d : ℝ) (hd : 0 < s_d) (hq : 0 < s_q)
    (hqD : s_q ≤ s_D) (hDa : s_D ≤ s_a) (haK : s_a ≤ s_K) (hdD : s_d ≤ s_D)
    (hdT : s_d ≤ s_T) (hTK : s_T ≤ s_K) :
    Real.log (s_K / s_d) = Real.log (s_K / s_a) + Real.log (s_a / s_q) + Real.log (s_q / s_D)
        + Real.log (s_D / s_d) ∧
    0 ≤ Real.log (s_K / s_a) ∧ 0 ≤ Real.log (s_a / s_q) ∧ 0 ≤ Real.log (s_D / s_d) ∧
    Real.log (s_q / s_D) ≤ 0 ∧ -Real.log (s_a / s_q) ≤ Real.log (s_q / s_D) ∧
    0 ≤ Real.log (s_K / s_T) ∧
    Real.log (s_K / s_T) ≤ Real.log (s_K / s_a) + Real.log (s_a / s_q) + Real.log (s_D / s_d) := by
  have hD : 0 < s_D := hq.trans_le hqD
  have ha : 0 < s_a := hD.trans_le hDa
  have hK : 0 < s_K := ha.trans_le haK
  have hT : 0 < s_T := hd.trans_le hdT
  have l1 := Real.log_le_log hq hqD
  have l2 := Real.log_le_log hD hDa
  have l3 := Real.log_le_log ha haK
  have l4 := Real.log_le_log hd hdD
  have l5 := Real.log_le_log hd hdT
  have l6 := Real.log_le_log hT hTK
  rw [Real.log_div hK.ne' hd.ne', Real.log_div hK.ne' ha.ne', Real.log_div ha.ne' hq.ne',
    Real.log_div hq.ne' hD.ne', Real.log_div hD.ne' hd.ne', Real.log_div hK.ne' hT.ne']
  refine ⟨by ring, by linarith, by linarith, by linarith, by linarith, by linarith, by linarith,
    by linarith⟩

/-! ## V8: uniqueness of the control measure -/

section Unique

/-- **Uniqueness of Γ.** Let `F(s, s₀)` be defined for successes `s, s₀ ∈ (0,1]` and satisfy
(A1) additivity over independent tasks played jointly (successes multiply):
`F(s₁s₂, t₁t₂) = F(s₁,t₁) + F(s₂,t₂)`; (A2) monotonicity in the agent's success;
(A3) blind play is zero control, `F(s,s) = 0`; (A4) normalisation `F(1, 1/2) = 1`.
Then `F(s,s₀) = log₂ s − log₂ s₀ = log₂(s/s₀)`. -/
theorem gamma_unique (F : ℝ → ℝ → ℝ)
    (hadd : ∀ s₁ t₁ s₂ t₂ : ℝ, 0 < s₁ → s₁ ≤ 1 → 0 < t₁ → t₁ ≤ 1 → 0 < s₂ → s₂ ≤ 1 → 0 < t₂ →
      t₂ ≤ 1 → F (s₁ * s₂) (t₁ * t₂) = F s₁ t₁ + F s₂ t₂)
    (hmono : ∀ s s' t : ℝ, 0 < s → s ≤ s' → s' ≤ 1 → 0 < t → t ≤ 1 → F s t ≤ F s' t)
    (hzero : ∀ s : ℝ, 0 < s → s ≤ 1 → F s s = 0) (hnorm : F 1 (1 / 2) = 1) :
    ∀ s t : ℝ, 0 < s → s ≤ 1 → 0 < t → t ≤ 1 → F s t = Real.logb 2 s - Real.logb 2 t := by
  -- step 1: F s t = φ s − φ t with φ s = F s 1
  have hsplit : ∀ s t : ℝ, 0 < s → s ≤ 1 → 0 < t → t ≤ 1 → F s t = F s 1 - F t 1 := by
    intro s t hs hs1 ht ht1
    have h1 := hadd s 1 1 t hs hs1 one_pos le_rfl one_pos le_rfl ht ht1
    have h2 := hadd t 1 1 t ht ht1 one_pos le_rfl one_pos le_rfl ht ht1
    rw [mul_one, one_mul] at h1 h2
    rw [hzero t ht ht1] at h2
    linarith
  -- g x = φ(2^{-x}) on x ≥ 0
  set g : ℝ → ℝ := fun x => F ((2 : ℝ) ^ (-x)) 1 with hg
  have hpos : ∀ x : ℝ, 0 < (2 : ℝ) ^ (-x) := fun x => Real.rpow_pos_of_pos (by norm_num) _
  have hle1 : ∀ x : ℝ, 0 ≤ x → (2 : ℝ) ^ (-x) ≤ 1 := fun x hx =>
    Real.rpow_le_one_of_one_le_of_nonpos (by norm_num) (by linarith)
  have gadd : ∀ x y : ℝ, 0 ≤ x → 0 ≤ y → g (x + y) = g x + g y := by
    intro x y hx hy
    have e : (2 : ℝ) ^ (-(x + y)) = (2 : ℝ) ^ (-x) * (2 : ℝ) ^ (-y) := by
      rw [neg_add, Real.rpow_add (by norm_num)]
    simp only [hg]
    rw [e]
    have := hadd _ 1 _ 1 (hpos x) (hle1 x hx) one_pos le_rfl (hpos y) (hle1 y hy) one_pos le_rfl
    rwa [mul_one] at this
  have g0 : g 0 = 0 := by
    have := gadd 0 0 le_rfl le_rfl
    simp only [add_zero] at this
    linarith
  have gnat : ∀ (k : ℕ) (x : ℝ), 0 ≤ x → g (k * x) = k * g x := by
    intro k x hx
    induction k with
    | zero => simp [g0]
    | succ k ih =>
      have hk : (0 : ℝ) ≤ k * x := mul_nonneg (Nat.cast_nonneg k) hx
      rw [Nat.cast_succ, add_mul, one_mul, gadd _ _ hk hx, ih, add_mul, one_mul]
  have g1 : g 1 = -1 := by
    have e : (2 : ℝ) ^ (-(1 : ℝ)) = 1 / 2 := by rw [Real.rpow_neg_one, one_div]
    have h := hsplit 1 (1 / 2) one_pos le_rfl (by norm_num) (by norm_num)
    rw [hzero 1 one_pos le_rfl] at h
    simp only [hg]
    rw [e]
    linarith
  have gmono : ∀ x y : ℝ, 0 ≤ x → x ≤ y → g y ≤ g x := by
    intro x y hx hxy
    simp only [hg]
    exact hmono _ _ 1 (hpos y)
      (Real.rpow_le_rpow_of_exponent_le (by norm_num) (by linarith)) (hle1 x hx) one_pos le_rfl
  -- g at m/n
  have grat : ∀ (m n : ℕ), 0 < n → g ((m : ℝ) / n) = -((m : ℝ) / n) := by
    intro m n hn
    have hn' : (0 : ℝ) < n := Nat.cast_pos.mpr hn
    have hq : (0 : ℝ) ≤ (m : ℝ) / n := div_nonneg (Nat.cast_nonneg m) hn'.le
    have h1 := gnat n ((m : ℝ) / n) hq
    rw [mul_div_cancel₀ _ hn'.ne'] at h1
    have h2 := gnat m 1 zero_le_one
    rw [mul_one, g1] at h2
    rw [h2] at h1
    field_simp
    linarith
  -- squeeze
  have gx : ∀ x : ℝ, 0 ≤ x → g x = -x := by
    intro x hx
    have bound : ∀ n : ℕ, 0 < n → |g x + x| ≤ 1 / n := by
      intro n hn
      have hn' : (0 : ℝ) < n := Nat.cast_pos.mpr hn
      set m := ⌊(n : ℝ) * x⌋₊ with hm
      have hfl : (m : ℝ) ≤ n * x := Nat.floor_le (mul_nonneg hn'.le hx)
      have hfl2 : (n : ℝ) * x < m + 1 := Nat.lt_floor_add_one _
      have hlo : (m : ℝ) / n ≤ x := by rw [div_le_iff₀ hn']; linarith
      have hhi : x ≤ ((m + 1 : ℕ) : ℝ) / n := by
        rw [le_div_iff₀ hn']; push_cast; linarith
      have a1 := gmono _ _ (div_nonneg (Nat.cast_nonneg m) hn'.le) hlo
      have a2 := gmono _ _ hx hhi
      rw [grat m n hn] at a1
      rw [grat (m + 1) n hn] at a2
      push_cast at a2
      have e1 : ((m : ℝ) + 1) / n = (m : ℝ) / n + 1 / n := by rw [add_div]
      rw [e1] at a2
      have hhi' : x ≤ (m : ℝ) / n + 1 / n := by
        have h := hhi; push_cast at h; rw [e1] at h; exact h
      rw [abs_le]
      constructor <;> linarith
    by_contra hne
    have hpos' : 0 < |g x + x| := abs_pos.mpr (by intro h; apply hne; linarith)
    obtain ⟨n, hn⟩ := exists_nat_gt (1 / |g x + x|)
    have hn0 : 0 < n := by
      have : (0 : ℝ) < n := lt_trans (by positivity) hn
      exact_mod_cast this
    have hb := bound n hn0
    have hn' : (0 : ℝ) < n := Nat.cast_pos.mpr hn0
    rw [div_lt_iff₀ hpos'] at hn
    rw [le_div_iff₀ hn'] at hb
    linarith
  -- φ s = log₂ s on (0,1]
  have hφ : ∀ s : ℝ, 0 < s → s ≤ 1 → F s 1 = Real.logb 2 s := by
    intro s hs hs1
    have hx : 0 ≤ -Real.logb 2 s := by
      have := Real.logb_nonpos (b := 2) (by norm_num) hs.le hs1
      linarith
    have e : (2 : ℝ) ^ (-(-Real.logb 2 s)) = s := by
      rw [neg_neg, Real.rpow_logb (by norm_num) (by norm_num) hs]
    have := gx _ hx
    simp only [hg, e] at this
    linarith
  intro s t hs hs1 ht ht1
  rw [hsplit s t hs hs1 ht ht1, hφ s hs hs1, hφ t ht ht1]

end Unique

end MTI.Decomp
