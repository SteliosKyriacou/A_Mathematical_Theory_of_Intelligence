# Paper T theorem ledger (V3 build step 1)

Source document for writing *A Mathematical Theory of Intelligence — Theory*. Notation: `V3/NOTATION.md`
(frozen). Numbering follows the inventory of `V3/PLAN.md` §1.2. For every item: statement, proof (full for
everything proved in this step; location for items proved earlier), Lean name, status, known/new.

Status codes: **PROVED** (paper proof here), **PROVED-src** (proof in the cited source), **L** (Lean, no
`sorry`/`native_decide`, axioms `propext, Classical.choice, Quot.sound`), **REFUTED** (counterexample, recorded
as a finding), **OPEN**. Lean letters: T Theory, E Extensions, X Additions, D Adaptive, B Budget, S Battleship,
L Alpha, K Coding, C Compute, I Interp, **V Decomp (new, `lean/MTI/MTI/Decomp.lean`)**.

Numerics (all PASS; scripts in `V3/theory/scripts/`, outputs in `out/`):
`core_checks.py` (16/16), `dual_role.py` (6/6), `anatomy_compute.py` (9/9), `measurement.py` (7/7, incl. the
coverage study R = 300, B = 400). Interpretation numerics: `theory/interp/random_checks.py` (24/24).

---------------------------------------------------------------------------------------------------------

## Summary of this step

| item | result | Lean | known / new |
|---|---|---|---|
| 4.1 uniqueness of Γ | **PROVED**: A1 additivity (conjunctive joint play) + A2 monotone + A3 F(s,s)=0 + A4 F(1,½)=1 ⇒ F = log₂(s/s₀). Each axiom necessary (explicit families). Disjunctive composition gives the failure measure log((1−s₀)/(1−s)), which no revelation bound controls | V `gamma_unique` | Cauchy-equation argument standard (Aczél); analogue of Good's weight-of-evidence uniqueness; new as stated |
| 6.1 knowledge theorem | **PROVED**: E_φ s_ρ ≤ Λ(P_Z) s₀(π_μ); with a non-marginal ignorant reference an *innate* term is needed (counterexample κ = 3.02 bits with R(P_Z) = 0); contamination form; tight | V `knowledge_theorem`, `knowledge_theorem_joint` | inequality = maximal-leakage bound (Issa–Wagner–Kamath 2020; Esposito–Gastpar–Issa 2021); reading as knowledge + innate term new |
| 5.4 zero-budget reduction | **PROVED**: κ = κ* − L_int⁰ − L_dec⁰, κ ≤ κ*, κ < 0 possible; L_int⁰ ≤ d_H(π,ρ) and L_int(K) ≤ d_H(π,ρ) for every K; L_int(K) not monotone in K (finding) | V `zero_budget_reduction`, `bv_null`, `wrong_prior_bound` | new (elementary); density-ratio invariance known (DeRobertis–Hartigan 1981) |
| 5.6 dual-role actions | **PROVED**: hybrid-policy telescoping log(s*/s) = Σ_t δ_t, δ_t ≥ 0, δ_t = δ_t^int + δ_t^dec, per-step Hilbert bound, reduces exactly to the static L_acq/L_int/L_dec; per-shot G1 accounting is not a decomposition (charges an optimal agent 0.415 bits) | V `hybrid_telescope`, `step_split` | multiplicative form of the performance-difference lemma (Kakade–Langford 2002 is additive); new |
| 10.11 per-component price of computation | **PROVED**: Δ_acq, Δ_int ≥ 0, nonincreasing, vanish for finite systems; Δ_dec signed (finding), Δ_int+Δ_dec ≥ 0; joint price ≤ sum of stage prices, strict possible; prices must be class envelopes (a fixed algorithm's loss is not monotone) | V `pipeline_price_le` | new |
| 11.5 anatomy ↔ components | **PROVED**: drift = world + Shannon acquisition, garble = Shannon interpretation + Shannon decision, mismatch = goal; anatomy is blind to invertible misreading; decision term signed | — (identities of mutual informations) | new reading |
| 8.4 α-interpretation bound | **PROVED** (written Hölder proof, verified) | — (finite-α Rényi not in Lean) | new |
| 9.1 "L_dec = 0 iff q-optimal" | **REFUTED** as stated (cancellation across histories); true per history and for correct beliefs | V `negative_decision_loss` (L_dec<0) | new |
| 12.2 identification | **PROVED**: from (θ,h,a): Γ, L_acq, L_conv identified; L_int, L_dec need belief reports; κ needs the K = 0 probe; Γ*_K only by computation or bracket | V `split_not_identified` | new |
| 12.3 Rao–Blackwell scores | **PROVED**: unbiased, variance lower by E Var(S∣h,a) (= E v(1−v) for binary goals); variance ratio 0.05–0.12; biased on fixed (non-prior) evaluation sets (finding) | V `rb_unbiased`, `rb_second_moment` | known principle (Rao–Blackwell; Zinkevich et al. 2006; AIVAT 2018); application new |
| 12.4 answer-luck adjustment | **PROVED**: luck martingale M has E[M∣θ] = 0, so Y − βM is unbiased (even on fixed sets) with variance factor 1−ρ²; posterior scores already remove most answer luck (finding) | — | control variates known (AIVAT); application new |
| 12.5 CI coverage | **DONE** (simulation, 2,000 replications, MC SE ≤ 0.009): Γ and L_dec covered (0.93–0.96); near-zero L_int: delta/percentile under-cover at n_s ≤ 100 (0.82–0.91), BCa under-covers at n_s = 50 and is near nominal from n_s ≈ 100 | — | methods known; study new |
| 5.2 five-term identity | identity + signs | V `five_term_identity` | identity elementary |

---------------------------------------------------------------------------------------------------------

## §3 Control and its ceiling (unchanged; locations)

| # | statement | proof / Lean | known / new |
|---|---|---|---|
| 3.1 | T1: s ≤ Λ(P)s₀, Γ ≤ R | P1; T `experience_theorem`, E `experience_theorem_det`, X `control_le_revelation_log'` | known (Alvim et al. 2012, Thm 5.1) |
| 3.2 | 1 ≤ Λ ≤ min(\|O\|,\|Θ\|); deterministic Λ = \|f(Θ)\| | P1; T `one_le_revelation`, `revelation_le_card`, E `revelation_det` | known |
| 3.3 | s ≤ s* ≤ Λ s₀, Bayes policy attains | P1; E `success_le_bayesValue`, `bayesValue_attained`, `bayesValue_le_revelation_mul` | known |
| 3.4 | identification attains R for every channel | P1; T `tightness`, E `ml_attains` | known (Braun et al. 2009) |
| 3.5 | adaptive chain rule (n rounds) | P1; T `chain_rule_bound`, `chain_rule_rounds`, X `chain_rule_rounds'` | known |
| 3.6 | variable-length tree chain rule (path maximum) | P1; D `revelation_tree_le`, `revelation_tree_le_paths`, `tree_experience_theorem` | path form new in P1 |
| 3.7 | private coins cannot buy revelation | P1; E `randomized_experience_theorem`, `revelation_coinMix_le` | new (elementary) |
| 3.8 | sequential/open-loop experience theorem | P1; D `sequential_experience_theorem` | new form |
| 3.9 | Battleship ceiling min(1,(2m+1)^{n_sh} 2^{n_q} s₀) | P1; S `battleship_ceiling`, `battleship_ceiling_pow`, `shot_revelation_le`, `question_revelation_le_two` | new instance |
| 3.10 | steering T4; input–output | P1; T `control_converse`, X `input_output_sharp` | T4 known |
| 3.11 | I ≤ R; kl(s‖s₀) ≤ I | P1 (paper) | known (Verdú 2015; Chen et al. 2016) |
| 3.12 | measurable Θ, A | P1 supplement | routine |
| 3.13 | learning theorem, Shtarkov | P1; T `mixture_regret_bits`, `learning_converse`, E `nml_regret` | known — supplement |

## §4 Why these quantities

### 4.1 Uniqueness of the control measure — PROVED (V `gamma_unique`)

**Theorem 4.1.** Let F : (0,1]² → ℝ, F(s, s₀) the control credited to an agent with success s on a task with
blind value s₀. Assume
* (A1) *additivity over independent tasks played jointly*: if two independent tasks are played together and the
  joint goal requires both successes, successes and blind values multiply, and
  F(s₁s₂, t₁t₂) = F(s₁,t₁) + F(s₂,t₂) for all s_i, t_i ∈ (0,1];
* (A2) *monotonicity*: F(s,t) ≤ F(s',t) for s ≤ s';
* (A3) *blind play is zero*: F(s,s) = 0;
* (A4) *normalisation*: F(1, ½) = 1 (identifying one fair bit is one bit of control).

Then F(s,s₀) = log₂(s/s₀).

*Why A1 is the right composition.* For independent worlds θ₁ ⊥ θ₂, independent experiments and the conjunctive
goal S(θ,a) = S₁(θ₁,a₁)S₂(θ₂,a₂), the blind value, the Bayes value and the revelation factor all multiply
(`core_checks.py`: max error 1.8·10⁻¹⁵ over 2000 random pairs): max_{a₁,a₂} Σ π₁π₂S₁S₂ = s₀₁s₀₂ because the
objective is a product of nonnegative separable factors, the posterior of a product channel factorises, and
Λ(P₁⊗P₂) = Λ(P₁)Λ(P₂) (L `revelation_tensor`). An agent playing the two tasks independently has s = s₁s₂.

*Proof.* (i) Put t₁ = 1, s₂ = 1 in A1: F(s,t) = F(s,1) + F(1,t). With s = t and A3: F(1,t) = −F(t,1). So
F(s,t) = φ(s) − φ(t) with φ(s) := F(s,1). (ii) A1 with t₁ = t₂ = 1 gives φ(s₁s₂) = φ(s₁) + φ(s₂); A2 makes φ
nondecreasing; φ(1) = 0 by A3, and A4 gives φ(½) = −1. (iii) g(x) := φ(2^{−x}) on [0,∞) is additive and
nonincreasing with g(1) = −1. By induction g(k x) = k g(x) for k ∈ ℕ, so g(m) = −m and n·g(m/n) = g(m), i.e.
g(m/n) = −m/n. (iv) For x ≥ 0 and n ≥ 1 let m = ⌊nx⌋: m/n ≤ x ≤ (m+1)/n, so by monotonicity
−(m+1)/n ≤ g(x) ≤ −m/n and |g(x) + x| ≤ 1/n for every n; hence g(x) = −x. (v) For s ∈ (0,1], x = −log₂ s ≥ 0
and φ(s) = g(x) = log₂ s. ∎ (Lean: `gamma_unique`, exactly this argument with `Real.rpow`, `Nat.floor`.)

**Necessity of each axiom (numerically checked, `core_checks.py`).**
* without A3: F_a(s,s₀) = a log₂ s − log₂ s₀ (any a > 0) satisfies A1, A2, A4 and F_a(s,s) = (a−1)log₂ s ≠ 0;
* without A1: F = s/s₀ − 1 satisfies A2, A3, A4 (F(1,½) = 1) and violates A1;
* without A2: φ may be any additive function of log s (Hamel-basis solutions), so A3+A4 leave non-measurable
  solutions;
* *disjunctive* joint play ("at least one succeeds") multiplies failure probabilities; the same proof gives the
  unique measure log₂((1−s₀)/(1−s)). It is not bounded by revealable information: identifying one fair bit
  (R = 1) gives s = 1, s₀ = ½ and an infinite failure measure. So among the two natural compositions only the
  conjunctive one yields a measure that the experience theorem controls; this is the operational content of A1.

**Prior art.** Monotone solutions of Cauchy's equation (Aczél 1966, *Lectures on Functional Equations*). The
structure parallels Good's characterisation of the weight of evidence log(P(E|H)/P(E|H̄)) as the unique measure
additive over independent evidence (Good 1989/1991; I. J. Good, *J. Statist. Comput. Simul.*). We did not find
the statement for control/success ratios; it is elementary and is presented as a short justification, not a main
result. Note (pitfall from the skill): the α-family of *information* measures also satisfies additivity-type
axioms (4.2); uniqueness here is of the *control* measure, and it is carried by the conjunctive operational axiom.

| # | statement | proof / Lean | known / new |
|---|---|---|---|
| 4.2 | additivity + garbling monotonicity + normalisation admit a convex continuum (C_α, U, mixtures); BSC/BEC order reversal | TH-α Thm A, P1 `thm:nonunique`; L `revelation_tensor`, `R_garble_le`, `revelation_id_bool` | new (non-uniqueness); pieces folklore |
| 4.3 | R = C_∞ = goal-uniform maximum; full-support version; G_k = log Λ_k, G₂ = log(1+max TV) | TH-α Thm B, P1 `thm:charR`; L `revelation_isGreatest`, `prior_uniform_attains`, `kAction_bound`, `kAction_attained`, `revelation_two_rows` | (i),(ii) known (Braun 2009; Alvim 2012/14; IWK 2020) |
| 4.4 | no finite order is a valid bound, even up to constants | TH-α B(iv),(v) | new (elementary) |
| 4.5 | α-control bound Γ ≤ I_α + log(1/s)/(α−1) | TH-α Thm C | known (Esposito–Gastpar–Issa 2021 Cor. 1) |
| 4.6 | two levels (C_∞ one shot; C_1 with reliability ν) | TH-α Thm D, P1 `thm:twolevel` | known for guessing (IWK 2020 §VI-A, Thm 12) |
| 4.7 | structural characterisation of R | **OPEN** (flagged-mixture axiom fails, TH-α §7) | open |

## §5 The decomposition

### 5.1 Definition (intelligence profile)
For a task (Θ, π, A, S), menu E, budget K and computation budget T, the profile of an agent is
(Γ; κ, κ*, Γ*_K, L_acq, L_int, L_dec) with the definitions of `NOTATION.md`, each indexed by (K, T).

### 5.2 Five-term identity — PROVED (V `five_term_identity`; I `interp_identity`, `sqv_le_bv`, `sav_le_bv`)

log(s/s_∅) = κ* + Γ*_K − L_acq − L_int − L_dec, with L_acq ≥ 0, L_int ≥ 0, L_int + L_dec ≥ 0, whenever s, s_q,
s₀, s_∅ > 0. *Proof.* Telescoping of logarithms; s*_τ ≤ s*_K (τ is a budget-K strategy), s_q ≤ s*_τ and s ≤ s*_τ
(`theory/interpretation.md` Thm 1). ∎ An identity; the content is in the bounds on its terms.

### 5.3 Signs of L_dec — PROVED / one clause REFUTED
* L_dec < 0 is possible: Lean `negative_decision_loss` (posterior (0.6,0.4), belief (0.4,0.6), the agent acts
  against its belief and gets 0.6 > s_q = 0.4); 10.8% of random instances (interp numerics).
* Belief-consistent agents have L_dec = 0 (I `sav_consistent`).
* L_dec ≥ −max_h d_H(p_h,q_h) (I `agent_gain_avg`).
* **9.1's "L_dec = 0 iff the action is q-optimal a.s." is REFUTED.** Two equally likely histories, posterior
  (0.6,0.4) in both; in h₁ the belief is (0.4,0.6) and the agent plays world 0 (gain 0.2 over a_q), in h₂ the
  belief is correct and the agent plays world 1 (loss 0.2). Then s_q = s = 0.5 and L_dec = 0 although the agent
  is not belief-consistent. *Correct statements:* (a) per history, ℓ_dec(h) = 0 iff Σ_a Q(a|h)v_h(a) = v_h(a_q(h));
  (b) if q_h = p_h for m-almost every h, ℓ_dec(h) ≥ 0 for all h, so L_dec = 0 iff Q(·|h) is supported on
  argmax v_h for m-a.e. h. *Proof of (b):* with q = p every per-history term is ≥ 0 and s_q − s =
  Σ_h m(h)[v_h(a_q) − Σ_a Q v_h(a)] is a sum of nonnegative terms; it vanishes iff each does. ∎

### 5.4 Zero-budget reduction: knowledge is the interpretation of the null experiment — PROVED (V `zero_budget_reduction`, `bv_null`)

**Theorem 5.4.** At K = 0 the only history is the null history, the agent's belief is its prior ρ, s*_0 =
s*_τ = s₀ (so L_acq = 0) and s = s_ρ. With s_q⁰ = Σ_θ π(θ)S(θ,a_ρ), a_ρ ∈ argmax_a Σ_θ ρ(θ)S(θ,a):

  κ = κ* − L_int⁰ − L_dec⁰,  L_int⁰ = log(s₀/s_q⁰) ≥ 0,  L_int⁰ + L_dec⁰ = log(s₀/s_ρ) ≥ 0,  hence κ ≤ κ*.

Moreover (i) κ can be negative (a wrong prior is worse than ignorance; 55% of random instances with random
policies, `core_checks.py`); (ii) L_int⁰ ≤ d_H(π, ρ); (iii) a Bayesian updater with prior ρ and the correct
likelihood has L_int(K) ≤ d_H(π,ρ) at every budget K and for every goal and experiment strategy
(V `wrong_prior_bound`); (iv) L_int(K) is **not** monotone in K: in 59% of random instances some K ≥ 1 has
L_int(K) > L_int(0) (example in `out/core_checks.json`), so experience can make a wrong prior costlier before it
washes out.

*Proof.* The Bayes value of the one-history channel is max_a Σ_θ π(θ)S(θ,a) = s₀ (`bv_null`). The identity is
the five-term identity with s*_K = s*_τ = s₀ and s = s_ρ. s_q⁰ ≤ s₀ and s_ρ ≤ s₀ because a randomised action is
dominated by the best action (I `sav_le_bv` on one history). (ii) is (iii) at K = 0. (iii): the agent's joint
weights are ρ(θ)P(h|θ) and the true ones π(θ)P(h|θ); if π ≤ c₁ρ and ρ ≤ c₂π pointwise, the same holds for the
joint weights after every history (I `wrong_prior_ratio`), and I `interp_bound_avg` gives s*_τ ≤ c₁c₂ s_q; the
best constants give log c₁c₂ = D_∞(π‖ρ) + D_∞(ρ‖π) = d_H(π,ρ). ∎

**Known/new.** Invariance of density-ratio classes under updating: DeRobertis–Hartigan 1981, Wasserman 1992.
The reduction "knowledge = interpretation of the null experiment" and (iv) are new (elementary).

### 5.5 Computation-indexed identity
P4 Prop `gT` (i)–(vi), C `control_decomposition`. The per-component version is 10.11 below.

### 5.6 Dual-role actions (shots that are both experiments and scored actions) — PROVED (V `hybrid_telescope`, `step_split`)

**Setting.** A sequential task: steps t = 0, …, n_t − 1; at step t the agent chooses a_t from a step menu (pure
experiments such as questions, scored actions such as shots, or both), observes y_t ∼ P(·|θ, h_t, a_t), and the
goal is a terminal S(θ, h_{n_t}) ∈ [0,1] that may depend on every action (e.g. G2: all ship tiles shot). The
agent's whole-game policy σ (beliefs q_{h_t}, possibly randomised choices with recorded coins) has success s.
𝒱*_p(h) is the optimal continuation value from h when θ has law p (exact Bayes updates thereafter) and
𝒱*_p(h,a) the value of playing a first. s* = 𝒱*_π(∅) is the best closed-loop success; s₀^OL = best open-loop
(fixed action sequence) success.

**Theorem 5.6.** Let σ_t follow σ for t steps and then play optimally, and x_t = s(σ_t).
(a) x_t = E_σ[𝒱*_π(h_t)], x_0 = s*, x_{n_t} = s, x_{t+1} = E_σ[𝒱*_π(h_t,a_t)] ≤ x_t, hence

  log(s*/s) = Σ_t δ_t,  δ_t = log(x_t/x_{t+1}) ≥ 0.

(b) With a_q(h_t) ∈ argmax_a 𝒱*_{q_{h_t}}(h_t,a) (the action the agent would take if it planned optimally for the
rest of the game from its current belief), δ_t = δ_t^int + δ_t^dec with
δ_t^int = log(E_σ𝒱*_π(h_t)/E_σ𝒱*_π(h_t,a_q)) ≥ 0 and δ_t^dec = log(E_σ𝒱*_π(h_t,a_q)/E_σ𝒱*_π(h_t,a_t)) (signed).
(c) Per history, 𝒱*_p(h,a) ≤ 2^{d_H(p_h,q_h)} 𝒱*_p(h,a_q(h)) for every a: the Hilbert bound holds stepwise.
(d) *Static reduction.* If steps 0..K−1 are pure experiments and step K is a single scored action with goal
S(θ,a_K), then Σ_{t<K} δ_t = L_acq, δ_K^int = L_int, δ_K^dec = L_dec. The question-step terms refine L_acq into
interpretation-driven and decision-driven acquisition loss.
(e) *Ceiling.* Γ^seq := log(s/s₀^OL) ≤ log(s*/s₀^OL) ≤ R(P_{σ*}) ≤ path-max Σ_t log|Y_t| (sequential experience
theorem 3.8 and the tree chain rule 3.6).
(f) *The per-shot G1 accounting is not a decomposition.* Charging each shot log(max_x Pr(x hit|h)/Pr(a_t hit|h))
(ratio of expectations) does not sum to log(s*/s): on a 1×5 strip with one ship of length 2, 3 shots and goal
"sink", an optimal policy (s = s* = 0.75) is charged 0.415 bits; on 3×3 boards 0.81 bits.

*Proof.* (a) Under π and σ, θ | h_t ∼ p_{h_t} (the agent's coins are independent of θ given h_t), so the optimal
continuation from h_t earns 𝒱*_π(h_t) in conditional expectation; averaging gives x_t. After the agent's action
a_t the optimal continuation earns 𝒱*_π(h_t,a_t) ≤ max_a 𝒱*_π(h_t,a) = 𝒱*_π(h_t). Telescoping of logs
(`hybrid_telescope`). (b) 𝒱*_π(h_t,a_q) ≤ 𝒱*_π(h_t) gives δ^int ≥ 0; the split is algebra (`step_split`).
(c) For a fixed continuation policy κ', the value of (a, κ') is linear in the law: ⟨p_h, g_{a,κ'}⟩ with g ≥ 0, so
𝒱*_p(h,a) = max_{κ'}⟨p_h, g_{a,κ'}⟩ is a maximum of nonnegative linear functionals. If p ≤ c₁q and q ≤ c₂p then
𝒱*_p(h,a) ≤ c₁𝒱*_q(h,a) ≤ c₁𝒱*_q(h,a_q) = c₁⟨q, g_{a_q,κ'_q}⟩ ≤ c₁c₂⟨p, g_{a_q,κ'_q}⟩ ≤ c₁c₂𝒱*_p(h,a_q).
(d) x_0 = s*_K; x_K = E_σ max_a v_{h_K}(a) = s*_τ (Bayes value of the agent's transcript channel); at the last
step 𝒱*_q(h,a) = u_h(a), so a_q is the belief-optimal action and x_{K+1} = s; the three terms are the static ones.
(e) The transcript channel of any policy has Λ ≤ the path maximum of Π_t|Y_t| (Lean D `revelation_tree_le_paths`)
and s ≤ Λ s₀^OL is the sequential experience theorem (D `sequential_experience_theorem`). (f) Exact computation
(`dual_role.py`, `out/dual_role.json`): the greedy hit-maximiser is also optimal there, and the dynamic-programming
optimal policy breaks ties toward lower-marginal tiles that keep the same game value. ∎

**Numerics** (`dual_role.py`, exact): 3×3 board, one ship of length 2, non-uniform generator, 3 steps (shots or
noisy questions, ε = 0.2): identity error < 10⁻⁹; for a wrong-prior agent δ = (0.496, 0.961, 0) bits, all
interpretation; decision noise 0.3 costs 0.648 bits all decision; signs and per-step Hilbert bound hold for 8
agents; static reduction error 3·10⁻¹⁶; ceiling s* = 0.637 ≤ Λ s₀^OL = 7 × 0.546.

**Known/new.** The additive performance-difference lemma (Kakade and Langford 2002, ICML) telescopes value
differences along hybrid policies; the multiplicative (ratio-of-expectations) form, the stage split with
belief-planned a_q, the stepwise Hilbert bound and the reduction to the static profile are new. This resolves the
reviewed flaw (round-2 P3 R2 M2: the per-shot split charged exploration as conversion) and the open problem of
`theory/interpretation.md` §9 (attribution of downstream losses): each loss is charged at the step where it occurs,
measured against optimal play from that step on.

## §6 Knowledge

### 6.1 Knowledge theorem — PROVED (V `knowledge_theorem`, `knowledge_theorem_joint`, `blindValue_meta`)

**Setting.** A task generator φ ∈ Φ is drawn from μ (the meta-world); tasks θ ∼ π_φ. Before the task the agent's
state was formed from data z ∼ P_Z(·|φ) (training corpus, instructions, design). It then acts blind with any
randomised policy Q(a|z) (zero-budget probe). s_ρ(φ) = Σ_z P_Z(z|φ) Σ_a Q(a|z) Σ_θ π_φ(θ)S(θ,a); π_μ = Σ_φ μ(φ)π_φ.

**Theorem 6.1.** (a) E_μ s_ρ ≤ Λ(P_Z) · s₀(π_μ), i.e. log(E_μ s_ρ / s₀(π_μ)) ≤ R(P_Z).
(b) If the ignorant reference is π_∅ = π_μ (the agent that has not seen the data), the expected knowledge
κ̄ := log(E_μ s_ρ / E_μ s_∅) ≤ R(P_Z). For a general ignorant reference (e.g. uniform over the published world space)
κ̄ ≤ R(P_Z) + κ_innate, κ_innate := log(s₀(π_μ)/E_μ s_∅) ≥ 0, the knowledge built into the meta-prior (design).
The innate term cannot be dropped: with π_φ ≡ (0.9, 0.1, 0) for all φ, uninformative data (R(P_Z) = 0) and the
uniform reference, κ = 3.02 bits (`core_checks.py`).
(c) The Bayes agent attains s*(P_Z) on the meta-world, s₀(π_μ) ≤ s*(P_Z) ≤ Λ(P_Z)s₀(π_μ), and the bound is tight
(Φ = Θ, π_φ = δ_φ, z = φ, identification goal: E s_ρ = 1 = Λ s₀).
(d) *Contamination form.* If z ∼ P_Z(·|φ,θ) may depend on the evaluated instance (public boards in training),
(a) holds with Λ of the channel from ω = (φ,θ) to z.
(e) *Knowledge then experience* (6.2): log(s/s₀(π_μ)) ≤ R(P_Z) + R_K in expectation over φ (P1 certificate lemma,
X `certificate_pre`).
(f) The bound is on a ratio of expectations over generators; a single φ can exceed it (luck), exactly as a
single task can exceed T1.

*Proof.* Define the meta-goal S̄(φ,a) = Σ_θ π_φ(θ)S(θ,a) ∈ [0,1]. Then E_μ s_ρ = success(μ, S̄, P_Z, Q) and T1
on the meta-world gives ≤ Λ(P_Z) s₀(μ, S̄). Exchanging sums, s₀(μ,S̄) = max_a Σ_θ π_μ(θ)S(θ,a) = s₀(π_μ)
(`blindValue_meta`). (b) E_μ s_∅ = Σ_θ π_μ(θ)S(θ,a_∅) ≤ s₀(π_μ), with equality when a_∅ is π_μ-optimal. (c) The
Bayes value is ≤ Λ s₀ by E `bayesValue_le_revelation_mul`; tightness by E `ml_attains`. (d) T1 on the world
(φ,θ) with prior μ(φ)π_φ(θ) and goal S(θ,a); its blind value is s₀(π_μ) (`knowledge_theorem_joint`). ∎

**Numerics.** 4000 random hierarchical instances: max ratio 0.996 (random agents), 0.9985 (Bayes agents),
0.836 (contamination form).

**Known/new.** The inequality is the maximal-leakage bound P_{XY}(E) ≤ 2^{L(X→Y)} max_y P_X(E_y) of Issa, Wagner
and Kamath (TIT 2020) and Esposito, Gastpar and Issa (TIT 2021, "Generalization error bounds via Rényi-,
f-divergences and maximal leakage"), where it bounds generalisation error. New: training/design data as an earlier
experience channel on a meta-world of task generators, the innate term and its necessity, the contamination form
as a knowledge certificate, and the combination with the zero-budget probe (5.4).

| # | statement | proof / Lean | known / new |
|---|---|---|---|
| 6.2 | two-stage ceiling log(s/s_∅) ≤ R(P_Z) + R_K | P1 certificate lemma (b); X `certificate_pre`, E `certificate` | P1 |
| 6.3 | certificates of outside knowledge (paper and statistical forms) | P1 `lem:certificate`, P4 `lem:p1-cert`; E `certificate`, X `certificate_pre` | P1 |
| 6.4 | wrong-prior propagation L_int ≤ d_H(π,ρ) at every budget | Thm 5.4(iii); V `wrong_prior_bound` (composes I `wrong_prior_ratio`, `interp_bound_avg`) | new composed form; invariance known |
| 6.5 | knowledge as description length | P1 T5 | known; remark |

## §7 Acquisition (unchanged; locations)

| # | statement | proof / Lean | known / new |
|---|---|---|---|
| 7.1 | Γ*_K ≤ R_K ≤ path-max Σ log b_v | P1 | known |
| 7.2 | Γ*(S,P_τ) ≤ log(V(Λ(P_τ))/s₀) | P1 Thm value (i) | P1 |
| 7.3 | value of a revelation level V(Λ): LP, concave, corner test, integrality gap, NP-hard menus | P1 `thm:value`; B `revelation_garble_le`, `bayes_recommendation`, `budget_value_le`, `budget_mix`, `det_channel_menu` | LP known (Wu–Wagner–Suh 2020) |
| 7.4 | exact cases | P1 `prop:value-cases`; B `ident_value`, `subset_gap` | (a) known |
| 7.5 | strip Battleship | P1 §6.1; S `strip_*` | new instance |
| 7.6 | goal-dependent exploration | P1 `prop:goaldep` | new (simple) |
| 7.7 | adaptivity first-order without an encoder | P1 `prop:adaptivity`; K `bsc_chord_lower_bound`, `bsc_potential` | (iii) classical |
| 7.8 | greedy guarantee | **REFUTED in general / OPEN class** (no adaptive submodularity for 0/1 goals) | known for specific objectives |

## §8 Interpretation (from `theory/interpretation.md`, main commit fe6a514, cherry-picked to V3 as fadc42a)

| # | statement | proof / Lean | known / new |
|---|---|---|---|
| 8.1 | L_int ≥ 0 | I `sqv_le_bv` | elementary |
| 8.2 | Hilbert bound ℓ_int ≤ d_H(p_h,q_h); averaged; decision-gain bound; tight over [0,1] goals with two actions; one-sided D_∞ refuted (both directions) | interp Thms 2–3, Prop 2; I `hilbert_bound`, `interp_bound_avg`, `agent_gain_avg`, `hilbert_tight` | new characterisation (steps elementary; ratio bounds standard in DP / robust Bayes) |
| 8.3 | goal-coarsened d_S = d_H(Sᵀp,Sᵀq) ≤ d_H | interp Thm 4; I `goal_bound` | new |
| 8.4 | α-interpretation bound | **PROVED** below | new |
| 8.5 | regret = Bregman of the Bayes value; ≤ 2TV ≤ √(2 ln2 D); sup over goals ∈ [TV, 2TV] | interp Prop 6 (paper proof); I `regret_bregman` | Bregman form known (Grünwald–Dawid 2004) |
| 8.6 | log-score decomposition E[−log q_H(θ)] = H(π) − I(θ;H) + E D(p_H‖q_H) | interp Prop 7 (paper proof) | known (DeGroot–Fienberg 1983; Bröcker 2009) |
| 8.7 | proper scoring elicits q | known (Gneiting–Raftery 2007) | known |

### 8.4 α-interpretation bound — PROVED (written proof; 30,000 random checks, max excess −8·10⁻⁸)

**Theorem 8.4.** For α, α̃ ∈ (1,∞], a = 1 − 1/α, ã = 1 − 1/α̃ (a = 1 at α = ∞), every goal S ∈ [0,1], every
history (posterior p, belief q, belief-optimal a_q with v(a_q) > 0):

  ℓ_int = log(max_a v(a)/v(a_q)) ≤ a D_α(p‖q) + a ã D_α̃(q‖p) + (1 − aã) log(1/v(a_q)).

At α = α̃ = ∞ this is the Hilbert bound. *Proof.* Lemma: for f : Θ → [0,1], E_p f ≤ [2^{D_α(p‖q)} E_q f]^a.
Indeed, if supp p ⊄ supp q then D_α(p‖q) = ∞ and there is nothing to prove; otherwise by Hölder with exponents
(α, α' = α/(α−1)) under q, E_p f = E_q[(p/q)f] ≤ ‖p/q‖_{L^α(q)} ‖f‖_{L^{α'}(q)}. Here
‖p/q‖_{L^α(q)} = (Σ_θ p^α q^{1−α})^{1/α} = 2^{(α−1)D_α(p‖q)/α} = 2^{a D_α(p‖q)}, and since 0 ≤ f ≤ 1 and α' ≥ 1,
f^{α'} ≤ f, so ‖f‖_{α'} ≤ (E_q f)^{1/α'} = (E_q f)^a. (At α = ∞, E_p f ≤ max(p/q)E_q f directly.) Apply the
lemma to f = S(·,a_p): max_a v(a) = v(a_p) ≤ [2^{D_α(p‖q)} u(a_p)]^a ≤ [2^{D_α(p‖q)} u(a_q)]^a, using u(a_p) ≤
u(a_q). Apply it with p and q exchanged to f = S(·,a_q): u(a_q) ≤ [2^{D_α̃(q‖p)} v(a_q)]^ã. Combining,
v(a_p) ≤ 2^{a D_α(p‖q)} 2^{aã D_α̃(q‖p)} v(a_q)^{aã}; divide by v(a_q) and take logs. ∎
Population form: s*_τ ≤ Σ_h m(h) 2^{…} v_h(a_q)^{aã} (apply per history). The penalty (1 − aã)log(1/v(a_q))
mirrors log(1/s)/(α−1) in the α-control bound (Esposito–Gastpar–Issa 2021, Cor. 1).

## §9 Decision

| # | statement | proof / Lean | known / new |
|---|---|---|---|
| 9.1 | L_int + L_dec ≥ 0; belief-consistent ⇒ L_dec = 0; **"iff" REFUTED**, correct per-history and correct-belief versions | §5.3 above; I `sav_le_bv`, `sav_consistent`; V `negative_decision_loss` | new (elementary) |
| 9.2 | inversion goal under bounded computation | P4 `lem:p1-inversion`, P1 §9 | conditional, known ingredients |
| 9.3 | steering bound | = 3.10 | known |

## §10 Computation

| # | statement | proof / Lean | known / new |
|---|---|---|---|
| 10.1 | Γ*_T properties and decomposition | P4 `prop:gT`; C `chain_value_later`, `chain_value_earlier`, `chain_bayes_later`, `control_decomposition` | P4 new |
| 10.2 | adaptive transcript count (Littlestone d_L) | P4 `thm:count`; C `card_image_run_le` | known in essence (Rakhlin–Sridharan–Tewari) |
| 10.3 | simulator-priced control Γ ≤ R_exp + R_sim(n_c) | P4 `thm:simpriced`; C `sim_priced_control` | new |
| 10.4 | exactness | P4 `prop:exact` | P4 |
| 10.5 | Lipschitz needle family | P4 `cor:lip`; C `needle_ldim`, `needle_control` | control form new |
| 10.6 | noisy calls | P4 `prop:noise` | new (elementary) |
| 10.7 | resource chain rule, irreducible experiments, exchange rates | P4 `thm:chain`, `cor:irreducible`, `cor:exchange` | new |
| 10.8 | calls priced in computation | P4 `prop:callcost` | new |
| 10.9 | memory binds (Raz parity) | P4 `thm:memory` | instance new |
| 10.10 | one oracle call beats any polynomial computation (one-way permutation) | P4 `prop:oracle` (sketch) — **full proof still to write (not in this step's list)** | conditional |
| 10.11 | per-component price of computation | **PROVED** below; V `pipeline_price_le` | new |
| 10.12 | R_M for natural classes; per-letter exchange rates | **OPEN** | open |

### 10.11 Per-component price of computation — PROVED

**Setting.** A computation model assigns costs to experiment strategies, belief maps h ↦ q_h and decision maps
(h, q_h) ↦ Q(·|h). Let 𝒮_{T_a}, ℬ_{T_i}, 𝒟_{T_d} be the classes of cost ≤ T_a, T_i, T_d; they are nested in the
budget, and for a finite system they contain every map once the budget exceeds some T_max. Define (best in class,
evaluated by the true π-success):

* s*_K(T_a) = max_{τ ∈ 𝒮_{T_a}} s*(P_τ);    Δ_acq(T_a) = log(s*_K / s*_K(T_a));
* for the agent's channel τ: s_q(T_i) = max_{b ∈ ℬ_{T_i}} s_q(b);    Δ_int(T_i) = log(s*_τ / s_q(T_i));
* for the agent's beliefs q: s(T_d) = max_{d ∈ 𝒟_{T_d}} s(q, d);    Δ_dec(T_d) = log(s_q / s(T_d));
* joint: s*_{K,T} = best success of any agent of total cost ≤ T;    Δ_comp(T) = log(s*_K / s*_{K,T}).

**Theorem 10.11.** (a) Δ_acq ≥ 0 and Δ_int ≥ 0, both nonincreasing, both 0 for budgets ≥ T_max.
(b) Δ_dec is **signed**: a T_d-bounded decision rule can beat acting optimally on a wrong belief (example:
Δ_int = 0.140, Δ_dec = −0.140 bits, `anatomy_compute.py`); along the pipeline (decision class applied to the
T_i-best belief) Δ_int + Δ_dec = log(s*_τ/s(T_d)) ≥ 0, the same sign structure as L_int + L_dec.
(c) *Agent decomposition.* L_acq = Δ_acq(T_a) + [log(s*_K(T_a)/s*_τ)], L_int = Δ_int(T_i) + [log(s_q(T_i)/s_q)],
L_dec = Δ_dec(T_d) + [log(s(T_d)/s)]; the bracketed residuals are ≥ 0 when the agent's component lies in the
class (a T-bounded agent): the price of computation is the part of each loss that no T-bounded component avoids.
(d) *Joint ≤ pipeline.* If composing components adds costs and the pipeline agent built from the best stage-wise
components is admissible at total budget T = T_a + T_i + T_d, then
Δ_comp(T) ≤ Δ_acq(T_a) + Δ_int(T_i) + Δ_dec(T_d) (V `pipeline_price_le`). Strict inequality occurs (2,286
budget splits in 300 random instances; e.g. Δ_int = 0.015, Δ_dec = 0, joint 0): the joint optimum reallocates
budget or skips explicit beliefs. Example of a structural gap: if beliefs must be output explicitly (|Θ| numbers)
and the experiment identifies θ, an identification policy h ↦ h costs O(log|Θ|) while every pipeline costs ≥ |Θ|.
(e) *Envelopes, not algorithms.* Prices must be defined as best-in-class envelopes: the loss of a fixed
algorithm (posterior restricted to the T highest-prior worlds) is not monotone in T in 17% of random instances,
and classes "exactly T worlds" are not nested (0.7%).

*Proof.* (a) Nested classes make each maximum nondecreasing in the budget; the full class contains the
unrestricted optimum (the Bayes value for acquisition, the posterior p_h for interpretation, whose value is s*_τ),
so the price vanishes; each class value is ≤ the unrestricted optimum, hence ≥ 0. (b) The example is exhibited
numerically; nonnegativity of the composed term: s(T_d) is the success of a policy on the channel τ, so
s(T_d) ≤ s*_τ (I `sav_le_bv`). (c) Telescoping; residuals ≥ 0 because the agent's component is one element of its
class. (d) The pipeline agent's success s_dT is ≤ s*_{K,T}; take logs (`pipeline_price_le`). (e) Numerics. ∎

**Relation to P4.** "Query choice is computation" (P4 round-1 settlement) is Δ_acq; P4's four-term decomposition
(information shortfall + computation shortfall + residual) is the joint version; (d) says the per-stage prices
over-count it when stages share computation. **Known/new.** Resource-rational analysis and rational metareasoning
(Lieder and Griffiths 2020, *BBS*; Russell and Wefald 1991) price computation in utility; per-stage prices in
control bits with the envelope definition, the sign structure and the sub-additivity are new.

## §11 Rates in an uncooperative world (unchanged; locations) and 11.5

| # | statement | proof / Lean | known / new |
|---|---|---|---|
| 11.1 | model; D* convex; Fenchel; product posteriors | P1 `def:uncoop`, `lem:rates-basic` | new model |
| 11.2 | uncooperative coding theorem | P1 `thm:coding`; K `lagrangian_converse`, `converse_convexity`, `MStrat.sim_*`, `sum_resample`, `expected_budget_counterexample`, `noiseless_cell_lagrangian` | new |
| 11.3 | D* ≥ D_π(kC) | P1 `thm:coopbound` | known ingredients |
| 11.4 | anatomy kC − R_π(D) = Δ_drift + Δ_garble + Δ_mismatch | P1 `thm:anatomy`; K `price_split` (`by ring`, an identity) | identity |
| 11.5 | anatomy ↔ components | **PROVED** below | new reading |
| 11.6–11.12 | strict gap, isolated matched points, erasures, noisy probes, locality, one-shot vs rates, exponents | P1; K `grv_garbling_strict`, `qary_grv_garbling_strict`, `erasure_converse`, `erasure_repeat_*` | as P1 |
| 11.13 | dependent components | **OPEN** | open |

### 11.5 The price of an indifferent world, component by component — PROVED

**Theorem 11.5.** For every single-component strategy with E N = k, belief map q (a function of the history H_N)
and action a ∼ Q(·|H_N), with I*_k := sup{I(θ;H_N) : E N ≤ k} (best Shannon acquisition at budget k),

  kC − R_π(D) = Δ_world + Δ_acq^Sh + Δ_int^Sh + Δ_dec^Sh + Δ_mismatch,

  Δ_world = kC − I*_k ≥ 0,  Δ_acq^Sh = I*_k − I(θ;H_N) ≥ 0,  Δ_int^Sh = I(θ;H_N) − I(θ;q_{H_N}) ≥ 0,
  Δ_dec^Sh = I(θ;q_{H_N}) − I(θ;a),  Δ_mismatch = I(θ;a) − R_π(D) ≥ 0,

so Δ_drift = Δ_world + Δ_acq^Sh and Δ_garble = Δ_int^Sh + Δ_dec^Sh. Moreover:
(i) Δ_dec^Sh ≥ 0 if the action depends on H only through q (belief-mediated agent); otherwise it can be negative
(belief constant, action = observation: Δ_dec^Sh = −1 bit) — the same sign structure as L_dec;
(ii) the anatomy is blind to invertible misreading: a tempered (conservative, γ = 0.3) belief is an injective
function of H, so Δ_int^Sh = 0, while L_int = 0.193 bits (π = (0.7,0.3), one BSC_{0.2} look, identification);
(iii) conversely, a belief that forgets goal-irrelevant information has Δ_int^Sh = 1 bit and L_int = 0
(θ uniform on 4 values, goal depends on parity, belief keeps parity);
(iv) a distortion-optimal strategy can have Δ_acq^Sh > 0 (goal-dependent exploration, 7.6), so Δ_world is the
part of the price that no strategy avoids at the Shannon level, and Δ_acq^Sh is not a loss for the goal;
(v) without belief reports only Δ_garble is identified, not its split (Battleship cell, k = ½: the coin-forgetting
belief and the exact posterior give the same garble 0.079 bits, assigned to interpretation in one case and to
decision in the other).

*Proof.* The identity is a telescoping sum of the five terms. Δ_drift = kC − I(θ;H_N) because
I(θ;H_N) = E Σ_{t≤N} I(p_{t−1};P_{e_t}) (chain rule; P1 `thm:coopbound` proof). Δ_world ≥ 0 since I*_k ≤ kC (same
chain rule), Δ_acq^Sh ≥ 0 by definition of I*_k, Δ_int^Sh ≥ 0 by data processing (q is a function of H), and if
a ⊥ H | q then θ → q → a is Markov and Δ_dec^Sh ≥ 0; mismatch ≥ 0 because E d(θ,a) = D and R_π is the minimum
of I over test channels with distortion ≤ D. (ii)–(iii) are the stated instances (`anatomy_compute.py`); (v):
Battleship cell q = 0.17, k = ½ reproduces P1's numbers (drift 0.171, garble 0.079, mismatch 0.011) with
Δ_world = drift, Δ_acq^Sh = 0. ∎

**Reading.** Drift is the price of an indifferent world at the acquisition stage (all of it unavoidable in the
Battleship cell); garbling is information gathered but not carried to the action, split between belief and action;
mismatch is the goal stage. The control-level losses L_int, L_dec measure *misuse* of information, which mutual
information cannot see (ii). Known/new: Gastpar–Rimoldi–Vetterli 2003 conditions (one channel use); the
five-way split and (i)–(v) are new.

## §12 Measurement theory

### 12.1 Estimands — definition (log-ratios of the seven successes, `NOTATION.md`).

### 12.2 Identification — PROVED (V `split_not_identified`; numerics `measurement.py`)

Observation schemes (items θ_i ∼ π i.i.d.; model (π, P_e, S) published, posterior computable):
O1 = (h_i, a_i, θ_i or outcome Y_i); O2 = O1 + belief reports q_i; O0 = zero-budget probe (blind action,
optionally a prior report).

**Theorem 12.2.** (a) From O1: s, s*_τ, hence Γ, L_acq (given s*_K) and L_conv = L_int + L_dec are identified;
s₀, s_∅, κ* are model functionals (computed). (b) L_int and L_dec are not identified from O1: two agents with the
same law of (θ, h, a) but different beliefs have different splits with the same sum (Lean instance: (0, log 1.5)
vs (log 1.5, 0)). With O2 and truthful reports, s_q is identified, hence both. (c) κ is not identified from
budget-K data: with an identifying experiment, agents with priors (0.7,0.3) and (0.2,0.8) behave identically for
K ≥ 1 while κ = 0.49 vs −0.74 bits; O0 identifies s_ρ and κ, and with a prior report L_int⁰, L_dec⁰.
(d) s*_K (hence Γ*_K, L_acq) is not a functional of any agent's data: data give lower bounds (any observed agent or
reference has success ≤ s*_K) and theorems give upper bounds (Λ s₀, V(Λ)); it is identified only by exact
computation or bracketed.
*Proof.* (a) s = E Y; s*_τ = E max_a v_{h}(a), where v_h is computed from the published likelihood (the agent's
choice probabilities do not depend on θ given h and cancel in the posterior); both are expectations of known
functions of observables. (b), (c) exhibit pairs of models with equal observable laws and different estimands.
(d) The agent's data law does not depend on strategies it did not run. ∎ Known/new: rationalisability
(separating-hyperplane) arguments as in `interpretation.md` Prop 8; the theorem as stated is new.

### 12.3 Rao–Blackwellised (posterior-expected) scores — PROVED (V `rb_unbiased`, `rb_second_moment`)

**Theorem 12.3.** If items are prior draws and the agent's action depends on (h, independent coins), then with
Z_i = v_{h_i}(a_i) (or C_i = Σ_a Q(a|h_i)v_{h_i}(a) when the policy is known): E Z = E Y = s and
Var Z = Var Y − E Var(Y | h, a) ≤ Var Y; for binary goals Var Y − Var Z = E[v(1−v)]. The same holds for
A_i = max_a v_{h_i}(a) (estimates s*_τ) and B_i = v_{h_i}(a_q) (s_q). The plug-ins Γ̂ = log(ΣC/(n_s s₀)),
L̂_int = log(ΣA/ΣB), L̂_dec = log(ΣB/ΣC) satisfy the identity exactly; as log-ratios they are consistent with
O(1/n_s) bias (not unbiased).
*Proof.* θ | (h, a) ∼ p_h, so E[Y|h,a] = v_h(a) (tower rule); law of total variance. Lean: `rb_unbiased` (finite,
with m(h) = 0 handled) and `rb_second_moment` (Cauchy–Schwarz (Σ J S)² ≤ (Σ J)(Σ J S²)). ∎
**Numerics** (4×4 Battleship, ships 3+2, K = 2 noisy questions): unbiased (|z| < 1.5), variance ratio
Var Z/Var Y = 0.051 (trusting), 0.116 (decision noise); measured Var Y − Var Z = 0.2209 vs E v(1−v) = 0.2209.
**Pitfall (finding).** On a fixed evaluation set (items not drawn from π) Z is biased for the set's success:
per-board bias E[Z − Y | θ] up to 0.121, a 10-board atypical set biased by +0.093, prior average 0 (exact).
Posterior scoring therefore requires fresh prior draws (the V3 fresh-set protocol), or realised outcomes.
**Known/new.** Rao–Blackwell; unbiased low-variance agent evaluation in games (Zinkevich, Bowling, Bard, Kan,
Billings 2006, "Optimal unbiased estimators for evaluating agent performance", AAAI; Burch et al. 2018, AIVAT,
AAAI 32). Application to the profile and the fixed-set pitfall: new.

### 12.4 Answer-luck adjustment — PROVED

**Setting.** Persistent noisy answers: for each item and tile x a noise bit ξ_x ∼ Bernoulli(ε) is fixed (per
session salt); a repeated question returns the same answer. The referee knows which answers were wrong. Let
M = Σ_{distinct questions asked} (ξ_{x_t} − ε).

**Theorem 12.4.** (a) E[M | θ] = 0 for every agent; hence for every constant (or independently estimated) β,
Y − βM and Z − βM are unbiased — for prior draws and also conditionally on θ (fixed evaluation sets).
(b) Var(Y − β*M) = (1 − ρ²_{YM}) Var Y with β* = Cov(Y,M)/Var M; cross-fitting β on independent items preserves
unbiasedness exactly. (c) The adjustment removes the component of each agent's realised-noise luck that is
linear in M, which is the per-model realisation bias of a shared salt (round-4 P3 R1 M1).
*Proof.* (a) Given θ, the noise bits are i.i.d. and independent of the agent's coins; the t-th new tile x_t is
chosen from the past answers (earlier bits) and coins, so ξ_{x_t} is independent of the past and
E[ξ_{x_t} − ε | past, θ] = 0: M is a sum of at most K bounded martingale differences (optional stopping).
(b) Standard control-variate algebra. ∎
**Numerics** (300 salt realisations × 100 items, `measurement.py`): realised scores: corr(Y, M) = −0.52, SD of the
per-salt estimate 0.046 → 0.040 after adjustment; posterior scores: SD 0.0122 (almost 4× smaller than Y) and the
adjustment changes it by < 3%. **Finding:** posterior-expected scoring already removes most answer luck; the
adjustment matters for realised outcomes (humans, families without exact posteriors). Known/new: control variates
for luck in poker evaluation (DIVAT; AIVAT, Burch et al. 2018); the martingale construction for persistent noisy
answers is new as stated.

### 12.5 CI coverage — DONE (simulation; `measurement.py`, R = 2,000 replications, B = 1,000 bootstrap draws; each cell its own random stream; MC SE ≤ 0.009)

| agent (true L_int, L_dec) | n_s | Γ: delta / pct / BCa | Γ CP (realised) | L_int: delta / pct / BCa | L_dec: delta / pct / BCa |
|---|---|---|---|---|---|
| trusting+noise (0.0009, 0.217) | 50 | 0.94 / 0.93 / 0.94 | 0.97 (width 0.86) | 0.82 / 0.82 / 0.80 | 0.94 / 0.94 / 0.94 |
| | 100 | 0.94 / 0.94 / 0.94 | 0.96 (0.59) | 0.88 / 0.88 / 0.95 | 0.94 / 0.94 / 0.94 |
| | 400 | 0.95 / 0.95 / 0.95 | 0.95 (0.29) | 0.93 / 0.94 / 0.95 | 0.95 / 0.95 / 0.95 |
| conservative (0.0042, 0) | 50 | 0.95 / 0.95 / 0.96 | 0.98 (0.74) | 0.85 / 0.85 / 0.91 | 1 (width 0: B = C exactly) |
| | 100 | 0.94 / 0.94 / 0.95 | 0.95 (0.51) | 0.89 / 0.91 / 0.93 | 1 |
| | 400 | 0.95 / 0.95 / 0.95 | 0.95 (0.25) | 0.94 / 0.94 / 0.95 | 1 |

RB-based Γ intervals have width 0.04–0.16 bits vs 0.25–0.86 for the exact interval on realised binary outcomes.
Recommendations: Γ and L_dec — delta, percentile or BCa from posterior scores; near-zero L_int (rare decisive
histories) — BCa with n_s ≥ 100 or a one-sided upper bound (delta/percentile under-cover at n_s ≤ 100, BCa at
n_s = 50); realised binary outcomes — Clopper–Pearson transformed (covers, 4–7× wider).

| # | statement | proof / Lean | known / new |
|---|---|---|---|
| 12.6 | bounds vs estimates for s*_K | P4 `prop:diag`; Thm 12.2(d) | P4 |
| 12.7 | binding-resource diagnostic; posterior-scored confusion matrix | P4 `def:binding`, `prop:diag`, `diagnostic_power.py`; posterior-scored version **still to compute (not in this step's list)** | P4 + new |
| 12.8 | sample-size formulas | `V3/scripts/power_v3.py` | standard |

---------------------------------------------------------------------------------------------------------

## Lean scope of `Decomp.lean` (namespace `MTI.Decomp`, 19 declarations, all in `lean/axioms_output.txt`)

| Lean | statement |
|---|---|
| `five_term_identity` | 5.2 identity + signs |
| `metaGain`, `marginal`, `blindValue_meta` | meta-world blind value = blind value of the marginal |
| `knowledge_theorem` | 6.1(a) |
| `knowledge_theorem_joint` | 6.1(d) contamination form |
| `bv_null`, `zero_budget_reduction` | 5.4 identity, signs, κ ≤ κ* |
| `wrong_prior_bound` | 5.4(iii)/6.4: s*_τ ≤ c₁c₂ s_q for a Bayesian updater with a wrong prior |
| `Jx`, `qx`, `Sx`, `val_Jx`, `val_qx`, `bv_Jx`, `split_not_identified` | 12.2(b) non-identification instance |
| `negative_decision_loss` | 5.3 L_dec < 0 instance |
| `mass`, `rbScore`, `val_eq_zero_of_mass`, `rb_unbiased`, `rb_second_moment` | 12.3 |
| `hybrid_telescope`, `step_split` | 5.6(a),(b) (abstract sequence form) |
| `pipeline_price_le` | 10.11(d) |
| `gamma_unique` | 4.1 |

**Not checked in Lean** (paper/numerics only): 5.6(c)–(f) (continuation values over strategy trees), 6.1(b) innate
term (one line), 8.4 (finite-α Rényi), 10.11(a),(b),(e), 11.5 (mutual information), 12.2(a),(c),(d),
12.4 (martingale), 12.5 (simulation), the "why A1" product facts for s₀ and s* (numerics; Λ via L
`revelation_tensor`).

## Remaining (outside this step's list)
10.10 full proof (oracle vs computation); 12.7 posterior-scored diagnostic power; 4.7, 10.12, 11.13 open; Lean for
5.6 on explicit strategy trees (would reuse D/K tree types) and the knowledge-identification instance 12.2(c).

## Round-1 revision (supersedes the rows above where they conflict)

| item | status | script / Lean | paper |
|---|---|---|---|
| 10.11 prices of computation | **REVISED.** Explicit computation model (acquisition class 𝒮_{T_a} by planning cost; belief-representation class ℬ_{T_i}; decision class 𝒟_{T_d}). Prices are *chained*: Δ_acq = log s*_K/s*(𝒮_{T_a}); Δ_int = log s*(𝒮_{T_a})/s*(𝒮_{T_a},ℬ_{T_i}, unbounded decision); Δ_dec measured against the best *unbounded* decision map of the same class. Each ≥ 0, nonincreasing, vanishes at full budget. The old signed Δ_dec is renamed the decision-stage correction C_dec ∈ [−Δ_int, 0] (not a price). Agent-relative residuals (c) ≥ 0. Joint ≤ sum (d). Stage split depends on belief representation (e); inversion example reworded. | `anatomy_compute.py` (`compute_price_*`, 218/6000 negative C_dec; 15,171/30,000 strict in (d)); V `pipeline_price_le` (log algebra) | Thm 9.3, S6 |
| 12.3(a) luck adjustment | **CORRECTED.** E[Υ|θ]=0 for closed agents, so Y−χΥ is unbiased conditionally on θ (fixed sets); Z−χΥ only for prior draws. The earlier claim for Z on fixed sets was false. | `measurement.py` `fixed_set_luck` (Y_adj 0.400 vs 0.402, z=−0.9; Z_adj 0.494, z≈115) | Thm 11.3 |
| closed agents | Definition added (action depends on θ only through the transcript and independent coins). Needed for κ ≤ κ*, L_conv ≥ 0, L_int⁰+L_dec⁰ ≥ 0, RB unbiasedness; contamination treated separately (knowledge theorem (e), certificate with realised outcomes). | Lean: policies typed on transcripts | Def 2.4 |
| knowledge conversion | **NEW, PROVED.** Meta-world W(z,θ)=Σ_φ μ(φ)P_Z(z|φ)π_φ(θ). s*_Z = Bayes value after the data, s_{q,Z} = value of acting on ρ_z. Identity κ̄ = κ*_μ + K*_Z − L^Z_int − L^Z_dec; 0 ≤ K*_Z ≤ R(P_Z); 0 ≤ L^Z_int ≤ log Σ_z w_z 2^{d_H(π_z,ρ_z)} ≤ max_z d_H; L^Z_dec ≥ −max_z d_H; L_know ≥ 0 for closed agents; reduces to κ = κ* − L_int⁰ − L_dec⁰ when P_Z is uninformative. | `knowledge_conversion.py` (8,000 + 2,000 instances); `engineering_example.py` (`knowledge_conversion`); V `knowledge_conversion`, `knowledge_conversion_hilbert`, `meta_val` | Thm 5.2, §12 |
| 4.4 α-control for [0,1] gains | **PROOF WRITTEN** (auxiliary Bernoulli Z, data processing for D_α, Sibson minimisation; α=∞ and s=1 cases). | `core_checks.py` `alpha_control_bound_unit_gains` | S2 |
| Birkhoff–Hopf contraction | **ADDED** d_S ≤ tanh(ln2·Δ(S)/4)·d_H for positive S. | `core_checks.py` `birkhoff_hopf_goal_contraction` | Thm 7.2(ii) |
| regret_bregman | **ENCODED** with the Bayes value G = sup' and the subgradient property (no longer a definitional identity). | V/I `regret_bregman`, `bayesG`, `val_le_sup` | Prop 7.3 |
| tie convention | ignorant action = uniform mixture over π_∅-optimal actions (Def 2.3); innate example made tie-free. | `core_checks.py`, `measurement.py` | Def 2.3 |

Round-2 revision (referee report `V3/reviews/round2/R_round2.md`):

| item | status | evidence | paper |
|---|---|---|---|
| knowledge conversion, one trained agent | **NEW, PROVED.** Per training set z (π_z the Bayes predictive prior after z): identity κ(z) = κ*_μ + K*(z) − L_int(z) − L_dec(z); L_int(z) ≥ 0, L_know(z) ≥ 0, L_int(z) ≤ d_H(π_z,ρ_z), L_dec(z) ≥ −d_H(π_z,ρ_z). The ceiling fails per z (K*(z) from −1.18 bits to R + 0.49 bits on random meta-worlds) and holds only on average: Σ_z P(z) 2^{K*(z)} = 2^{K*_Z} ≤ 2^R, E K*(z) ≤ K*_Z ≤ R, P(K*(z) ≥ R + t) ≤ 2^{−t}, P(κ(z) ≥ κ_innate + R + t) ≤ 2^{−t}; κ̄ = log E 2^{κ(z)}. Identifying κ̄ needs independent training runs on generators drawn from μ, or a model of π_z. | `knowledge_conversion.py` `knowledge_conversion_single_training_set` (6,000 meta-worlds, 14,959 training sets); V `knowledge_single_run_tail` (tail bound) | Thm 5.2(g) |
| definition of s | s = E S(θ,a) under the joint law (outside input included); s = Σ_h m(h) Σ_a Q(a|h) v_h(a) only for closed agents. Closedness added to Prop 3.3(i),(iv), Thm 7.1(i) (L_dec ≥ −max d_H), §8 intro, S4 population form. | — | Def 2.5 |
| measurement reproducibility | every test of `measurement.py` and `knowledge_conversion.py` draws from its own named random stream; coverage table recomputed with 2,000 replications × 1,000 bootstrap draws (MC SE ≤ 0.011); `build.sh --check` re-runs all scripts and diffs the outputs. | `measurement.json` | Table 4, §11.4 |
| prices of computation | Δ_int, C_dec, Δ_dec hold for every choice of maximizers; the representation statement is a remark (no conservation law). | — | Thm 9.3, Rem 9.4 |

Axiom audit: 181 theorems (173 papers + 8 circuit), standard axioms only.
