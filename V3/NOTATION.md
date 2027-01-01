# V3 notation (frozen)

Status: frozen for Paper T and Paper A (V3 build step 1). Every symbol has one meaning. Where V3 renames a
symbol used in P1–P4 or in the interpretation note, the last column says so. Logarithms are base 2 unless
written `ln`. Local constants inside a single proof (c, c₁, c₂, γ₀, …) are not reserved.

## Worlds, agents, goals

| symbol | meaning | note |
|---|---|---|
| Θ, θ | finite world space, world | |
| π | reference prior (the task generator); all successes are π-expectations | |
| π_∅ | ignorant prior (uniform / max-entropy over the published world space) | |
| ρ | the agent's prior (its belief at the null history) | |
| Φ, φ, μ | task-generator space (meta-world), generator, meta-prior; π_φ the generator's prior on Θ | new (knowledge theorem) |
| π_μ | marginal Σ_φ μ(φ) π_φ | new |
| ω = (φ, θ) | joint meta-world point | new |
| Z, z, P_Z(z∣ω) | data that formed the agent before the task (training, instruction, design) and its channel | new; not 𝒟 or d (d = distortion) |
| A, a | action set, action | |
| S(θ,a) ∈ [0,1] | goal (gain); G1 "next shot hits", G2 "sink all within the move budget" (Battleship) | |
| E, e | experiment menu, experiment; P_e(y∣θ) | |
| K | experiment budget (number of experiments) | **only** the budget (knowledge is κ) |
| τ | experiment strategy (adaptive tree, private coins recorded) | |
| H, h; P_τ(h∣θ) | histories (transcripts) and the transcript channel of τ | |
| m(h) | history probability Σ_θ π(θ)P_τ(h∣θ) | |
| J(h,θ) | joint weight π(θ)P_τ(h∣θ) (Lean `J`) | |
| p_h | Bayes posterior under π | |
| q_h | the agent's belief after h | |
| Q(a∣h) | the agent's (randomised) policy | |
| v_h(a) = E_{p_h} S(·,a) | posterior value of a | |
| u_h(a) = E_{q_h} S(·,a) | belief value of a | |
| a_q(h) | belief-optimal action (argmax u_h; tie convention of `theory/interpretation.md` §1) | |
| a_p(h) | posterior-optimal (Bayes) action | |

## Information

| symbol | meaning | note |
|---|---|---|
| Λ(P) = Σ_o max_θ P(o∣θ) | revelation factor | |
| R(P) = log Λ(P) | revealable information (bits) = C_∞ = maximal leakage | |
| R_K = max_τ R(P_τ) | budget-K revealable information | |
| C_α, I_α | Sibson/Arimoto order-α capacity, information | |
| C = max_e C_1(P_e) | largest Shannon capacity in the menu (rates) | |
| ν | required reliability in the two-levels theorem (success ≥ ν per repetition block) | renames P1's σ (σ = policy) |
| I(θ;X), H(·) | Shannon mutual information, entropy | |
| D_α(p‖q), D_∞(p‖q) | Rényi divergences (always written with ‖) | |
| d_H(p,q) = D_∞(p‖q)+D_∞(q‖p) | Hilbert projective metric | |
| d_S(p,q) = d_H(Sᵀp, Sᵀq) | goal-relevant Hilbert distance | |
| kl(x‖y) | binary divergence | |
| α, α̃ | Rényi orders (α-interpretation bound uses α for D(p‖q), α̃ for D(q‖p)); a = 1−1/α, ã = 1−1/α̃ | renames the note's β (β = erasure) |
| γ | tempering exponent of an updater q ∝ π P^γ | |
| V(Λ) | value of a revelation level Λ ≥ 1 (best success with revelation ≤ Λ); "value of r bits" is V(2^r) | renames P1's V(L) (L clashes with losses) |
| b, 𝓜(b) | menu size, menu value | |

## The seven successes and the profile

| symbol | meaning |
|---|---|
| s_∅ | π-success of the ignorant action: the uniform mixture over the π_∅-optimal actions (randomised-tie convention, Def. 2.3) |
| s₀ | blind value under π: max_a Σ_θ π(θ)S(θ,a) |
| s₀^OL | open-loop blind value of a sequential task (best fixed action sequence; dual-role games) |
| s*_K | best success of any budget-K strategy (Bayes decision on its transcript) |
| s*_τ = s*(P_τ) | Bayes value of the agent's own transcript channel |
| s_q | value of acting belief-optimally: Σ_h m(h) v_h(a_q(h)) |
| s | the agent's success |
| s_ρ | the agent's success at K = 0 (knowledge probe); s_q⁰ = π-value of the ρ-optimal action |
| closed agent | the agent's action depends on the world only through its transcript (and independent coins); all bounds on agents' success assume it |

| symbol | definition | sign |
|---|---|---|
| Γ = log(s/s₀) | control | any |
| Γ*_K = log(s*_K/s₀) | attainable control | ≥ 0, ≤ R_K |
| κ* = log(s₀/s_∅) | reference knowledge (knowledge of the generator over ignorance) | ≥ 0 |
| κ = log(s_ρ/s_∅) | the agent's knowledge | any; κ ≤ κ* |
| L_acq = log(s*_K/s*_τ) | acquisition loss | ≥ 0 |
| L_int = log(s*_τ/s_q) | interpretation loss | ≥ 0 |
| L_dec = log(s_q/s) | decision loss | any; L_int+L_dec ≥ 0 |
| L_conv = L_int + L_dec | conversion loss (P1) | ≥ 0 |
| ℓ_int(h), ℓ_dec(h) | per-history losses | |
| L_int⁰, L_dec⁰ | losses at K = 0 | |
| κ_q = log(s_q⁰/s_∅) | belief-based knowledge (κ = κ_q − L_dec⁰) | round 1 |

Five-term identity: log(s/s_∅) = κ* + Γ*_K − L_acq − L_int − L_dec.

## Knowledge conversion (round 1)

Meta-world: generator φ ~ μ, worlds θ ~ π_φ, training data z ~ P_Z(·|φ); π_μ the marginal; π_z the Bayes posterior over θ given z.

| symbol | macro | definition | sign |
|---|---|---|---|
| s*_Z | \sZ | Bayes value after the training data: Σ_z max_a Σ_θ W(z,θ)S(θ,a) | s₀(π_μ) ≤ s*_Z |
| s_{q,Z} | \sqZ | value of acting optimally on the agent's prior ρ_z | ≤ s*_Z |
| K*_Z = log(s*_Z/s₀(π_μ)) | \KZ | knowledge the data make attainable | 0 ≤ K*_Z ≤ R(P_Z) |
| κ*_μ = log(s₀(π_μ)/E_μ s_∅) | | innate (built-in) reference knowledge | any |
| κ^av = κ*_μ + K*_Z | \kav | knowledge available | |
| κ̄ = log(E_μ s_ρ/E_μ s_∅) | | expected knowledge (meta-level) | |
| L^Z_int = log(s*_Z/s_{q,Z}) | \LintZ | misreading of the training data | ≥ 0, ≤ max_z d_H(π_z,ρ_z) |
| L^Z_dec = log(s_{q,Z}/E s_ρ) | \LdecZ | decision loss at budget zero (meta-level) | any; ≥ −max_z d_H |
| L_know = L^Z_int + L^Z_dec | \Lknow | knowledge-conversion loss | ≥ 0 (closed agents) |

Identity: κ̄ = κ*_μ + K*_Z − L^Z_int − L^Z_dec = κ^av − L_know.

## Sequential / dual-role (Battleship shots)

| symbol | meaning | note |
|---|---|---|
| t = 0..n_t−1 | steps (questions and shots); Battleship budget: n_sh shots, n_q questions | renames P1's t (shots) and q (questions): q is the belief; n_s is the sample size |
| 𝒱*_p(h), 𝒱*_p(h,a) | optimal continuation value from history h under world law p (action-value with first action a) | new |
| σ, σ_t | the agent's whole-game policy; hybrid policy (agent for t steps, then optimal) | new |
| δ_t, δ_t^int, δ_t^dec | per-step loss and its interpretation/decision parts | new |
| m (\mship), ℒ (ship multiset) | Battleship board parameters (m is never used for anything else) | P1 |
| ε | answer-noise / BSC crossover probability | renames P1's BSC p (p is the posterior) |
| β | erasure reveal probability | P1 |

## Computation

| symbol | meaning | note |
|---|---|---|
| T | computation budget (circuit size or a stated cost model) | |
| T_a, T_i, T_d | per-stage budgets (acquisition, interpretation, decision) | new |
| s*_{K,T}, Γ*_{K,T} | best success / control of a T-bounded agent (P4's Γ*_T) | |
| Δ_acq(T), Δ_int(T), Δ_dec(T) | chained prices of computation (bits): acq vs s*_K; int given the acquisition class; dec given both | round 1 |
| 𝒮_{T_a}, ℬ_{T_i}, 𝒟_{T_d} | acquisition, belief-representation and decision classes of the computation model | round 1 |
| C_dec (\Cdec) | signed decision-stage correction of the pipeline identity, in [−Δ_int, 0]; not a price | round 1 |
| Π_𝓕(n_c) (\GrowthF) | transcript count (growth function) of a simulator class | round 1; replaces N_𝓕 |
| Δ_comp(T) = log(s*_K/s*_{K,T}) | joint price of computation | |
| n_c | simulator-call budget | renames P4's k (k = rates budget) |
| b_mem | memory budget (bits) | round 1; M is the number of worlds/symbols |
| d_L | Littlestone dimension | renames P4's d (d = distortion) |

## Rates

| symbol | meaning |
|---|---|
| n | block length (number of components) |
| k | experiments per component (rates budget) |
| N | stopping time (number of experiments run) |
| d(θ,a), D, D*(k), D_π, R_π(D) | distortion, its level, distortion–budget function, inverse rate–distortion, rate–distortion |
| W_λ | Lagrangian value (λ = multiplier) |
| Δ_drift, Δ_garble, Δ_mismatch | anatomy of the price of an indifferent world |
| I*_k | largest I(θ;H_N) over single-component strategies with E N ≤ k | new |
| ξ | acquisition efficiency |

## Measurement

| symbol | meaning | note |
|---|---|---|
| n_s, i | number of sampled items, item index | not n (block length) |
| Y_i = S(θ_i, a_i) | realised success | |
| Z_i = v_{h_i}(a_i) | posterior-expected (Rao–Blackwellised) score | |
| Υ | answer-luck martingale (errors received minus their conditional expectation) | round 1; replaces M |
| χ, χ* | luck-adjustment coefficient, its optimum | round 1; replaces β |
| δ_c, pw, δ_eff, w_{1/2} | test level, power, effect size, CI half-width | round 1 |
| η | margin of the binding-resource diagnostic | renames P4's ε |
| sd_d | paired item-level SD | renames PLAN's σ_d (σ = policy) |

## Lean file letters

T Theory, E Extensions, X Additions, D Adaptive, B Budget, S Battleship, L Alpha, K Coding, C Compute, I Interp,
V Decomp (namespace `MTI.Decomp`).
