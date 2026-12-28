# P4 theory notes: the uncooperative-world coding theorem

Status: research notes, Dec 2026 (ROADMAP Phase B item 1). Every statement below is labelled
**[proved]** (full proof here), **[proved, sketch]** (the argument is complete but some routine
measure-theoretic steps are only indicated), **[known]** (a restatement, with attribution),
**[numerical]** (checked by the scripts only) or **[conjecture]**.
Scripts: `scripts/` (run from that directory with `/home/stelios/repos/mti/.venv/bin/python`);
raw outputs: `results/`.

---------------------------------------------------------------------------------------------

## 0. Summary

* **The theorem.** World θ = (θ_1,…,θ_n), θ_j i.i.d. π on a finite Θ. The agent runs kn
  experiments. Each experiment acts on **one** component, adaptively chosen, through a
  channel P_e(y|θ_j) from a menu E. There is no encoder. After the experiments it acts. The
  best achievable per-letter distortion is
  
  **D_unc(k) = D\*(k) := inf { E d(θ, a) : single-component sequential strategies with E[N] ≤ k }.**
  
  This is a *single-letter* formula. It is the value of a one-component optimal-stopping /
  experimental-design problem with an *expected* budget. The converse holds for every n,
  without asymptotics. Achievability holds as n → ∞, and there is a strong converse (success
  → 0 exponentially) under a hard budget. (Theorem 1.)
* **What this means.** With no encoder, block length buys exactly one thing: **budget
  pooling**, which turns a hard per-component budget into an expected one. It buys no coding
  gain. An optimal agent learns each component separately (Corollary 1.2).
* **Price of an indifferent world.** D\*(k) ≥ D_π(kC) always, where the right-hand side is the
  cooperative (joint source–channel) optimum with an encoder and C = max_e C(P_e). This
  inequality has a single-letter proof (Theorem 2). In rate units the gap splits **exactly** into
  three nonnegative terms (Theorem 3):
  
  kC − R_π(D) = [kC − I(θ;H_N)] (*posterior drift*) + [I(θ;H_N) − I(θ;A)] (*garbling*) + [I(θ;A) − R_π(D)] (*test-channel mismatch*).
  
  Equality ("no price") holds iff all three slacks vanish. In words: the world itself has to be
  a good code for the experiments. Consequences:
  * there is a strict gap at every budget whenever π does not achieve the capacity of a best
    experiment (Cor. 3.1);
  * the Gastpar–Rimoldi–Vetterli matched point (uniform bit, BSC, Hamming) is an *isolated*
    point k = 1 of equality (Prop. 3.2);
  * for erasure experiments equality holds only at k = 0 and at the lossless point, and the
    whole loss in between is garbling (Prop. 3.3);
  * **the gap is unbounded**: with noisy local experiments no finite budget gives reliable
    identification, while an encoder needs only k > H(π)/C (Prop. 4).
* **Adaptivity is first-order in an indifferent world.** In the cooperative problem feedback
  changes neither C nor D_π(kC); it only changes exponents. In the uncooperative problem
  adaptivity changes D\*(k) itself. For a BSC(0.2) cell at k = 2: 0.127 adaptive vs 0.152
  non-adaptive. It also changes the decay exponent of D\*(k), from the Chernoff information
  (non-adaptive) to D(p‖1−p) (adaptive) (Prop. 5).
* **Separation.** (i) Across components, "learn each part separately, pool the budget" is
  asymptotically optimal (Cor. 1.2). (ii) Learn-then-act is optimal by construction for
  terminal goals. (iii) **Source–channel separation fails.** There is no goal-agnostic
  exploration phase: infomax ("learn the world") is optimal exactly for log-loss and can be
  strictly suboptimal for other goals. For example, on a 1×12 Battleship strip at k = 1.5, hitting
  a ship fails 4.7% of the time with goal-directed exploration, 12.5% with infomax and 37.7%
  with exploration tuned for sinking (Prop. 8).
* **"R governs one-shot control, I governs rates"** holds in this model (Prop. 7):
  * the one-shot ceiling s ≤ 2^{kn·C_∞} s_0 of P1 is valid and attained for identification;
  * reliable control needs Shannon information (C_1), which is never more than C_∞;
  * in the uncooperative world the relevant one-shot quantity is Λ of the *repetition*
    channel, Λ(P^{(k)}) ≤ min(Λ(P)^k, |Θ|), not Λ(P)^k.
* **Global experiments erase the price.** If the menu contains arbitrary questions about θ^n,
  the agent can simulate any feedback encoder and D_unc = D_coop (Prop. 6, known ingredients).
  The price is a property of **locality** of the experiments. Group tests (Battleship "region"
  questions) sit in between (Ungar 1960; Aldridge 2019).

---------------------------------------------------------------------------------------------

## 1. Model

Notation follows P1 (sec_model.tex). Logs are base 2 unless stated.

* **World.** θ = (θ_1,…,θ_n) ∈ Θ^n, θ_j i.i.d. π. Θ is finite, and we assume supp π = Θ
  without loss of generality.
* **Experiments.** A finite menu E. Experiment e has output alphabet Y_e and channel P_e(y|θ).
  * *Local model* (the main case): an experiment is a pair (j, e). It returns Y ~ P_e(·|θ_j)
    independently of everything else given θ_j.
  * *b-local model*: an experiment acts on a set of at most b components (§6).
  * *Universal model*: any function of θ^n can be queried (§6).
* **Strategy.** A strategy σ chooses (j_t, e_t) as a function of the history H_{t−1} =
  ((j_s, e_s, Y_s)_{s<t}, Z), where Z is private randomness independent of θ. It stops at a
  stopping time N ≤ kn (**hard budget**). Some results use only E[N] ≤ kn (**expected
  budget**). At the end it picks an action a = (a_1,…,a_n), a function of (H_N, Z).
* **Goal (i): per-letter distortion.** d: Θ × A → [0, d_max], with
  d_n(θ, a) = (1/n) Σ_j d(θ_j, a_j). For gains S = 1 − d this is P1's setting with additive
  goals.
  * Expected-distortion criterion: E d_n ≤ D.
  * Excess-distortion criterion: P(d_n ≤ D) → 1.
* **Goal (ii): goal families of size 2^{nρ}.** Identification up to distortion D resolves
  2^{n R_π(D)} classes of worlds (a covering argument). Here R_π(D) is the rate–distortion
  function of (π, d), with distortion–rate inverse D_π(R) and D_min = Σ π(θ) min_a d(θ,a).
  We call ρ_unc(k) := R_π(D_unc(k)) the **uncooperative resolution rate**. The cooperative one
  is ρ_coop(k) = min(kC, R_π(D_min)). Exact identification is the special case
  d = Hamming, D → 0, ρ = H(π).
* **Cooperative benchmark.** An encoder sees θ^n and chooses, for each of the kn uses, an
  experiment e and its *input* x ∈ Θ, possibly using feedback of past outputs. The decoder
  sees the outputs. Write C := max_e C(P_e), the largest Shannon capacity in the menu. The
  local uncooperative agent is the special case x_t = θ_{j_t}.

**Single-component quantities.** A *single-component strategy* τ runs experiments on one θ ~ π
with stopping time N, possibly randomized, and then acts. Define

* D\*(k) = inf { E d(θ, a) : E N ≤ k } (expected budget; N may be unbounded);
* W_λ(p) = inf_τ E_p[ d(θ, a) + λ N ], the Lagrangian value from prior/posterior p;
* D_na(k): the same infimum over **non-adaptive** strategies, meaning fixed multisets of
  experiments, mixed over components;
* δ_m: the value with a **hard** per-component budget N ≤ m (no pooling).

**Lemma 0 (properties of D\*) [proved].**
1. D\* is nonincreasing and convex on [0, ∞), and continuous.
2. D\*(0) = D_max := min_a Σ_θ π(θ) d(θ,a).
3. Duality: D\*(k) = sup_{λ≥0} [W_λ(π) − λk].

*Proof.* Monotonicity is immediate. For convexity, mix two strategies with a private coin
that is drawn before any experiment. Both E N and E d are linear in the mixture. Continuity on
(0, ∞) follows from convexity and finiteness. At 0, mixing the blind action with any strategy
of budget 1 gives D\*(m) ≤ (1−m)D\*(0) + m D\*(1). Then
W_λ(π) = inf_m [D\*(m) + λm]. This is the concave conjugate of the convex, lower
semicontinuous function D\*, so Fenchel–Moreau gives 3. ∎

---------------------------------------------------------------------------------------------

## 2. Theorem 1: the uncooperative coding theorem (local experiments)

**Lemma 1 (product posterior) [proved].** In the local model, given any history h, the
posterior of θ factorizes: P(θ | h) = Π_j p_j(θ_j | h_j). Here h_j is the subsequence of
experiments and outcomes on component j, and p_j is the single-component posterior from π
after h_j.

*Proof.* The likelihood of h is
Π_t σ(j_t, e_t, stop | H_{t−1}) · P_{e_t}(Y_t | θ_{j_t}) · P(Z).
The σ-factors and P(Z) do not depend on θ. So
P(θ|h) ∝ Π_j π(θ_j) Π_{t: j_t = j} P_{e_t}(Y_t|θ_j). ∎

**Theorem 1.** In the local model:

(a) **Converse, every n [proved].** Every strategy with E[N] ≤ kn has E d_n(θ, a) ≥ D\*(k).

(b) **Achievability [proved].** For every D > D\*(k) there are strategies with hard budget kn
and P(d_n ≤ D) → 1, hence also E d_n → ≤ D.

(c) **Strong converse under a hard budget [proved].** If N ≤ kn almost surely and D < D\*(k),
then P(d_n ≤ D) ≤ 2 exp(−c n) for some c = c(D, k, d_max) > 0.

(d) **Under an expected budget, (c) fails [proved].** There is a strategy with E N = kn and
lim inf P(d_n ≤ D) > 0 for some D < D\*(k).

So the operational distortion–budget function is D\*(k) under both criteria. The equivalent
resolution rate is ρ_unc(k) = R_π(D\*(k)).

*Proof of (a): simulation and convexity.* Fix σ and a component j. Build a single-component
strategy τ_j acting on θ_j ~ π:

1. Privately draw θ_{−j} ~ π^{n−1}.
2. Run σ. When σ asks for an experiment on a component i ≠ j, simulate its outcome from
   P_e(·|θ_i). When σ asks for one on j, perform it for real.
3. At the end, output σ's action a_j.

The joint law of (θ_j, simulated history, a_j) equals the law under σ, because the components
are independent and the experiments are local. So E d(θ_j, a_j) under σ equals the distortion
of τ_j. τ_j uses N_j real experiments, with E N_j =: k_j, so E d(θ_j, a_j) ≥ D\*(k_j). Since
Σ_j N_j = N, we have Σ_j k_j ≤ kn. Convexity and monotonicity of D\* then give
E d_n ≥ (1/n) Σ_j D\*(k_j) ≥ D\*((1/n) Σ k_j) ≥ D\*(k). ∎

*Proof of (b).* Let D > D\*(k). Pick ε > 0 with D\*(k − ε) < D − 3ε. Continuity of D\*
allows this.

1. Choose a single-component strategy τ with E N ≤ k − ε and E d ≤ D\*(k − ε) + ε.
2. Truncate τ at depth L, with L large enough that the change in E d is at most ε. This is
   possible because d ≤ d_max and P(N > L) → 0.
3. Run independent copies of the truncated τ on components 1, 2, …, n in turn. If the global
   budget kn runs out, give the remaining components the blind action.

The per-component pairs (N_j, d_j) are i.i.d. and bounded. By the law of large numbers,
Σ N_j ≤ (k − ε/2)n with probability → 1, so the budget binds with vanishing probability.
On that event d_n is an average of i.i.d. bounded variables with mean ≤ D − ε. Hoeffding then
gives P(d_n ≤ D) → 1, exponentially fast. ∎

*Proof of (c): a Lagrangian supermartingale.* Fix λ ≥ 0.

1. **Two facts about W_λ.**
   * Stopping is allowed, so W_λ(p) ≤ b(p) := min_a Σ p(θ) d(θ,a).
   * Bellman: for every experiment e, W_λ(p) ≤ λ + E_{y∼p·P_e} W_λ(p^{e,y}), where p^{e,y} is
     the Bayes update.
2. **Potential.** By Lemma 1 the per-component posteriors p_j(t) are a sufficient state. Let
   Φ_t = Σ_j W_λ(p_j(t)) + λt.
3. **Bounded submartingale increments.** If step t acts on component j, then
   Φ_t − Φ_{t−1} = W_λ(p_j(t)) − W_λ(p_j(t−1)) + λ. Its conditional expectation is ≥ 0 by
   Bellman. Its absolute value is ≤ d_max + λ.
4. **Azuma.** Φ_N − Φ_0 is at least a martingale with at most kn bounded increments. So
   P(Φ_N − Φ_0 ≤ −εn) ≤ exp(−ε² n / (2k(d_max+λ)²)).
5. **Lower bound on posterior risk.** Φ_0 = n W_λ(π). On the complementary event, using
   N ≤ kn,
   Σ_j b(p_j(N)) ≥ Σ_j W_λ(p_j(N)) = Φ_N − λN ≥ n(W_λ(π) − λk − ε).
   Choose λ that is ε-optimal in Lemma 0.3. Then (1/n) Σ_j b(p_j(N)) ≥ D\*(k) − 2ε with
   probability ≥ 1 − e^{−c₁n}.
6. **From posterior risk to realized distortion.** Given the final history (and coin), the
   pairs (θ_j, a_j) are independent across j by Lemma 1, and E[d(θ_j,a_j) | h] ≥ b(p_j(N)).
   Hoeffding, conditionally on h, gives
   P(d_n ≤ D | h) ≤ exp(−2n(m(h) − D)²/d_max²), where m(h) = (1/n) Σ_j b(p_j(N)).
7. Take ε = (D\*(k) − D)/4 and combine 5 and 6. ∎

*Proof of (d).* Take a fair cell with a noiseless shot and Hamming distortion. Then
D\*(k) = (1−k)/2 on [0,1]. With probability ½ (a coin drawn first), shoot every cell, using
budget n; otherwise shoot none. E N = n/2, so k = ½ and D\*(½) = ¼. But P(d_n = 0) = ½,
so P(d_n ≤ D) ≥ ½ for every D ≥ 0. ∎

**Corollary 1.1 (gain form) [proved].** For additive gains S(θ,a) ∈ [0,1], the best average
success is V\*(k) = sup{E S(θ,a): E N ≤ k}, with the same converse, achievability and strong
converse. (Take d = 1 − S.)

**Corollary 1.2 (separation across components; budget pooling) [proved].** Asymptotically
optimal strategies run *independent* single-component sequential tests, each with *expected*
budget k. Cross-component adaptivity ("look where you are most uncertain") is useful only for
pooling the budget.

The value of pooling is δ_k − D\*(k) ≥ 0 at integer k, where δ_k is the best value with a
hard per-component budget. For BSC(0.2) cells at k = 2: δ_2 = 0.200 vs D\*(2) = 0.127.

[numerical, E2] Exact joint DP over all adaptive strategies with hard budget 2n gives
V_n/n = 0.200, 0.152, 0.146, 0.141, 0.138, 0.136 for n = 1…6. This decreases toward
D\*(2) = 0.1273 and never goes below it, as (a) requires. The same holds for a ternary
Battleship cell (shot + sonar) at k = 1, n ≤ 4.

[numerical, E5] The achievability scheme at k = 2 (target D\*(1.98) = 0.1287) gives mean
distortion 0.1286 at n = 10⁴, with sd 0.0031. P(d_n ≤ 0.135) = 0.49, 0.67, 0.98 and
P(d_n ≤ 0.12) = 0.39, 0.18, 0.00 for n = 10², 10³, 10⁴.

**Remark (what is and isn't new).** The decomposition is the asymptotic tightness of the
Lagrangian relaxation of a *weakly coupled* stochastic dynamic program with i.i.d.
subproblems. That fact is known in operations research: Whittle 1988; Hawkins 2003; Adelman &
Mersereau 2008; Brown & Smith 2020; Gast–Gaujal–Yan 2022, "LP-update" policies. The
information-theoretic content is different:
* the converse is exact at every n (the simulation argument needs no LP);
* the strong converse has an explicit exponent;
* the hard/expected budget dichotomy (c)/(d);
* above all, the comparison with the encoder (§3–§4).

---------------------------------------------------------------------------------------------

## 3. Theorems 2–3: the price of an indifferent world

**Theorem 2 (single-letter cooperative bound) [proved].** For every single-component strategy,
E d(θ,a) ≥ D_π(C·E N). Hence D\*(k) ≥ D_π(kC) = D_coop(k).

The cooperative optimum D_coop(k) = D_π(kC) is **[known]**: Shannon's source–channel
separation, for expected or excess distortion. Feedback changes neither the capacity (Shannon
1956) nor the joint source–channel converse, since I(θ^n; Y^{kn}) ≤ knC with feedback (Massey
1990).

*Proof.* Write H_N for the full transcript including Z.

1. **Information identity.** The strategy's choice and stopping factors cancel in the
   likelihood ratio. So I(θ; H_N) = E Σ_{t≤N} ι_t, where
   ι_t := I(θ; Y_t | H_{t−1} = h) = I(p_{t−1}; P_{e_t}) ≤ C(P_{e_t}) ≤ C. Here p_{t−1} is the
   current posterior and I(p; P) is the mutual information of channel P with input law p.
2. **Optional stopping.** For bounded N this is exact:
   E Σ_t ι_t 1{N ≥ t} = Σ_t E[1{N≥t} ι_t], because {N ≥ t} ∈ σ(H_{t−1}). For unbounded N,
   apply it to N∧L and let L → ∞ (lower semicontinuity of I and monotone convergence). Hence
   I(θ; H_N) ≤ C·E N.
3. **Data processing.** a is a function of H_N and an independent coin, so
   I(θ; a) ≤ I(θ; H_N).
4. **Rate–distortion.** By definition of R_π, I(θ;a) ≥ R_π(E d). So
   R_π(E d) ≤ C·E N, i.e. E d ≥ D_π(C E N). Taking the infimum gives D\*(k) ≥ D_π(kC). ∎

Note that no block length was needed: the cooperative limit is already a *single-letter*
lower bound for the indifferent world.

**Theorem 3 (anatomy of the price) [proved].** For any single-component strategy with
k = E N and D = E d,

    kC − R_π(D) = Δ_drift + Δ_garble + Δ_mismatch,
    Δ_drift    = E Σ_{t≤N} [C − I(p_{t−1}; P_{e_t})]  ≥ 0,
    Δ_garble   = I(θ; H_N) − I(θ; a)                 ≥ 0,
    Δ_mismatch = I(θ; a) − R_π(D)                     ≥ 0.

Let 0 < kC ≤ R_π(D_min), i.e. the budget is not more than an encoder needs for the best
fidelity. Then **D\*(k) = D_π(kC) iff there are strategies τ_m with E N → k, E N ≤ k and all
three slacks → 0.**

The price of indifference, in bits per component, is
Π(k) := kC − R_π(D\*(k)) = inf over optimal-sequence strategies of the total slack. Its
budget form is the ratio k_unc(D)/k_coop(D), where k_unc = (D\*)^{−1}(D) and
k_coop = R_π(D)/C.

*Proof.* The identity is the telescoping of the chain in Theorem 2. Each term is nonnegative:
the first by ι_t ≤ C, the second by data processing, the third by the definition of R_π.

(⇐) If the slacks vanish along τ_m, then R_π(D_m) → kC. R_π is continuous and strictly
decreasing on [D_min, D_max] where positive, so D_m → D_π(kC).

(⇒) Take τ_m with E N ≤ k and D_m → D\*(k) = D_π(kC). Then R_π(D_m) → kC by continuity,
and the total slack satisfies k_m C − R_π(D_m) ≤ kC − R_π(D_m) → 0. Each slack is ≥ 0, so
each → 0, and also k_m → k. ∎

Read as a design statement: an indifferent world costs nothing only if **(drift)** every
posterior the agent visits is capacity-achieving for the experiment it runs next, **(garble)**
the action keeps all the information gathered, and **(mismatch)** the induced
world-to-action channel is a rate–distortion test channel. Gastpar–Rimoldi–Vetterli (2003)
gave conditions of this type for a *single* uncoded channel use. Here the conditions must hold
along a whole adaptive trajectory, and the drift term is new: an uncooperative world's
posterior moves away from the capacity-achieving input as soon as anything is learned.

**Corollary 3.1 (first-step criterion: strict gap at every budget) [proved].** Suppose no
experiment of capacity C has π as a capacity-achieving input. Then D\*(k) > D_π(kC) for every
k with 0 < kC ≤ R_π(D_min).

*Proof.* Let γ := C − max_{e: C(P_e)=C} I(π; P_e) > 0, and let γ' := C − max_{e: C(P_e)<C} C(P_e) > 0
(or +∞ if no such e). The first step is taken from posterior π, so
Δ_drift ≥ min(γ, γ') P(N ≥ 1). By Theorem 3, equality needs strategies with P(N ≥ 1) → 0.
The event {N = 0} is decided by the private coin, which is independent of θ, so on it the
conditional distortion is ≥ D_max. Hence D_m ≥ (1 − P(N≥1)) D_max + P(N≥1) D_min → D_max.
But D_π(kC) < D_max for kC > 0, a contradiction. ∎

*Example (Battleship density, [proved]).* Cells are Bernoulli(q = 0.17), the classic
17/100. A shot reveals the cell, so C = 1 bit; distortion is Hamming.
* Uncooperative: D\*(k) = q(1−k)⁺. Each cell needs its own shot; the hull runs from (0,q)
  to (1,0).
* Cooperative: D_π(k) = h⁻¹(h(q) − k), which is 0 for k ≥ h(q) = 0.658.
* At k = 0.5 these are 0.085 vs 0.023. The lossless budget ratio is 1/h(q) = 1.52.
* The whole price is drift: 1 − h(0.17) = 0.342 bits at k = 1 [E4].

**Proposition 3.2 (the GRV point is isolated) [proved].** Take a uniform binary θ, a single
BSC(p) experiment with 0 < p < ½, and Hamming distortion. Then D\*(1) = p = D_π(C), and
D\*(k) > D_π(kC) for every k ∈ (0, ∞) \ {1} with D_π(kC) > 0. (For k ≥ 1/C, D_π(kC) = 0
while D\*(k) > 0 by Prop. 4.)

*Proof.* Uniform π is capacity-achieving, so there is no first-step drift. After one
observation the posterior is (1−p, p), and
γ₂ := C − I((1−p,p); BSC(p)) > 0. So Δ_drift ≥ γ₂ P(N ≥ 2), and equality would need
P(N ≥ 2) → 0. Restrict to N ∈ {0,1} with q := P(N = 1) ≤ min(k,1) + o(1).
* **k > 1:** D ≥ (1−q)/2 + qp ≥ p > D_π(kC).
* **k < 1:** the optimal action yields θ → a = BSC(D_q) with D_q = qp + (1−q)/2.
  * This channel is the R–D test channel for (uniform, Hamming), so Δ_mismatch = 0.
  * However I(θ;H) = q(1 − h(p)) while I(θ;a) = 1 − h(D_q). Strict concavity of h gives
    Δ_garble = q(1−h(p)) − 1 + h(D_q) > 0 for q ∈ (0,1).
  * q → 0 forces D → ½, and q → 1 needs k ≥ 1.

So no sequence has all slacks → 0. ∎

[numerical, E1] D\*(k) vs D_π(kC):

| case | D\*(k) | D_π(kC) | notes |
|---|---|---|---|
| p = 0.2, k = 0.5 | 0.350 | 0.284 | |
| p = 0.2, k = 1 | 0.200 | 0.200 | equality |
| p = 0.2, k = 2 | 0.127 | 0.092 | |
| p = 0.2, k = 4 | 0.035 | 0 | encoder lossless needs k ≥ 3.60 |
| p = 0.1, k = 1.5 | 0.069 | 0.032 | |

At the vertices of D\*, essentially all of the price is drift; garbling is ≤ 0.014 bits [E4].

The same pattern holds for a uniform ternary cell with a ternary symmetric channel (0.8 on the
diagonal) and Hamming distortion: equality at k = 1 (D = 0.2), then a growing drift of
0.39–1.11 bits for k ∈ [2.5, 3.9], with garbling ≤ 0.04 bits [E4]. The proof of Prop. 3.2
carries over to symmetric M-ary channels (posterior drift after the first observation;
garbling for N ∈ {0,1} mixtures by strict concavity of H). **[proved, sketch]**

**Proposition 3.3 (erasure experiments: ARQ is lossless-optimal, lossy-suboptimal) [proved].**
Take π uniform on M symbols, one experiment that reveals θ with probability 1−ε and otherwise
erases, and Hamming distortion.
* D\*(k) = (1 − 1/M)(1 − k(1−ε)) on [0, 1/(1−ε)].
* D\*(k) = D_π(kC) only at k = 0 and at the lossless point k = 1/(1−ε) (repeat until
  revealed, which is the classical fact that feedback/ARQ achieves BEC capacity).
* For 0 < k < 1/(1−ε) the gap is strict and **all of it is garbling.**

*Proof.* Every posterior visited is either π (after an erasure), which is capacity-achieving,
or a point mass, after which further experiments give I = 0 and an optimal strategy stops. So
there is no drift on optimal strategies. Each experiment taken from π reveals θ with
probability 1−ε. Distortion is (1−1/M) P(never revealed) and E N ≥ P(revealed)/(1−ε), which
gives the linear formula, attained by "repeat until revealed, up to a random cap".

The induced channel θ → a is symmetric: correct with probability r + (1−r)/M, otherwise
uniform on the rest. That is the R–D test channel for (uniform, Hamming), so Δ_mismatch = 0.
But I(θ; H) = r log M > I(θ; a) for 0 < r < 1, because the agent's knowledge of whether it
saw θ is discarded by the action. ∎

[E4/analytic] For M = 4 and ε = ½ at k = 1: D\* = 0.375 vs D_π(1) = 0.189. The slack is
1 − 0.451 = 0.549 bits, all of it garbling.

**Remark (when the world *is* a code).** Equality points known so far:
1. Noiseless partition questions on a single component with a dyadic π, at k = H(π): Huffman
   splitting keeps every posterior uniform on its cell, so there is no drift, and there is
   nothing to garble.
2. ARQ on erasures at the lossless point.
3. GRV-matched single uses at k = 1.

For non-dyadic π the lossless budget is the optimal expected number of available questions,
which lies in [H, H+1) for unrestricted subset questions. With shot-only questions it is
larger: 3.125 vs 3 bits on a 1×10 strip with a 3-ship, and 4.375 vs 4 on a 4×4 board [E3].
**[conjecture C3]** These three families exhaust the equality cases for finite menus. A precise
version: equality at some k > 0 with D_π(kC) > D_min forces either N ≤ 1 a.s. (GRV) or
posteriors that remain capacity-achieving along every continued path.

---------------------------------------------------------------------------------------------

## 4. Proposition 4: the lossless regime — no reliable rate without an encoder

**Proposition 4 [proved].** Suppose every experiment has full support on Θ, so
η := min_{e,y,θ,θ'} P_e(y|θ')/P_e(y|θ) > 0 (e.g. any BSC).

(a) D\*_Hamming(k) ≥ (π_min/|Θ|) η^k > 0 for every k.

(b) For exact identification of θ^n under any hard budget kn, P(â = θ^n) ≤ (1 − (π_min/|Θ|) η^{2k})^{n/2} → 0.

By contrast, with an encoder, P(correct) → 1 iff H(π) < kC [known; strong converse
Wolfowitz]. So the indifferent world has **reliable identification rate 0** at every finite
budget, while the cooperative world has rate kC.

*Proof.*
(a) After N observations, for the MAP value θ̂ and any θ' ≠ θ̂,
post(θ')/post(θ̂) ≥ (π(θ')/π(θ̂)) η^N. So the posterior error is
≥ max_{θ'≠θ̂} post(θ') ≥ (π_min/|Θ|) η^N. Take expectations and apply Jensen to the convex
map N ↦ η^N.

(b) Given the final history, P(all correct | h) = Π_j (1 − e_j(h)) by Lemma 1. Since
Σ_j N_j ≤ kn, at least n/2 components have N_j ≤ 2k, and for those
e_j(h) ≥ (π_min/|Θ|) η^{2k}. ∎

**Exponent of D\*(k).** For a binary uniform cell with a BSC(p):

* Adaptive: −(1/k) ln D\*(k) → D(p‖1−p) = (1−2p) ln((1−p)/p).
* Non-adaptive: −(1/k) ln D_na(k) → C_Ch = −ln(2√(p(1−p))), the Chernoff information.

Status: **[proved, sketch]**. Achievability is by SPRT (Wald). The converse uses Wald's
identity E_θ[N] D ≥ d(1−α_θ ‖ α_θ') together with E N ≤ k. Both directions are classical
(Wald 1945; Chernoff 1959).

[numerical, E1] Slopes of −ln D\*(k):

| p | window | adaptive slope | D(p‖1−p) | non-adaptive slope | Chernoff |
|---|---|---|---|---|---|
| 0.2 | k ∈ [10, 20] | 0.8295 | 0.8318 | 0.2279 | 0.2231 |
| 0.1 | k ∈ [6, 12] | 1.751 | 1.758 | 0.507 | 0.511 |

**[conjecture C1]** For general binary experiments with prior π, the exponent is
(Σ_θ π(θ)/D_θ)^{−1}, with D_0 = D(P_0‖P_1) and D_1 = D(P_1‖P_0). For M-ary components and
menus, D_θ is replaced by Chernoff's/Naghshvar–Javidi's
D_θ = max_{λ∈Δ(E)} min_{θ'≠θ} Σ_e λ_e D(P_e(·|θ)‖P_e(·|θ')).
Rationale: the asymptotically optimal tests have E_θ N ≈ ln(1/δ)/D_θ, and the expected budget
averages over θ.

[E6] Asymmetric binary case: P_0 = (0.9, 0.1), P_1 = (0.3, 0.7), π uniform.
* The finite-k slope of −ln D\*(k) on k ∈ [6, 12] is 0.880.
* C1 predicts 0.898. For comparison, min D_θ = 0.794 and the arithmetic mean of D_θ is 0.913.
* The non-adaptive slope is 0.256, against a Chernoff information of 0.244.
* Larger windows are corrupted by the depth cap (L = 44) and by numerical tolerance.

The evidence is consistent with C1 but does not decide it.

---------------------------------------------------------------------------------------------

## 5. Proposition 5: adaptivity

**Proposition 5 [proved for the examples; general statement trivial].**
D\*(k) ≤ D_na(k), and the inequality can be strict at first order: the curve itself changes,
not only exponents. For BSC(p) cells, D\*(k) = D_na(k) for k ≤ 1, and D\*(k) < D_na(k) for
every k > 1 [E1]. Examples:

| p | k | D\*(k) | D_na(k) |
|---|---|---|---|
| 0.2 | 2 | 0.127 | 0.152 |
| 0.2 | 4 | 0.0347 | 0.0810 |
| 0.1 | 3 | 0.0075 | 0.0280 |

The exponent improves from C_Ch to D(p‖1−p), a factor of 3.7 at p = 0.2.

*Contrast.* In the cooperative problem, feedback leaves C and D_π(kC) unchanged (Shannon 1956;
Massey 1990). It improves only error exponents: Burnashev 1976 for variable-length feedback,
and Naghshvar–Javidi 2013 for active hypothesis testing, which is the M-hypothesis,
δ → 0 analogue of our single-component problem.

**Message:** in the indifferent world, adaptivity is a first-order resource. Within a
component it is the only substitute the agent has for an encoder. Across components it buys
only budget pooling (Cor. 1.2).

Compare Arias-Castro, Candès & Davenport (2013): for sparse recovery with *global* linear
measurements, adaptivity gains at most constant/log factors. Locality is what makes
adaptivity matter.

---------------------------------------------------------------------------------------------

## 6. Proposition 6: non-local experiments

(a) **Universal menus [known ingredients; proved reduction].** Suppose that for every
function f: Θ^n → X the menu contains "observe f(θ^n) through the DMC W". Then
D_unc(k) = D_coop(k) = D_π(kC(W)) as n → ∞.

*Proof.* The agent knows π, d and W, so it can compute any encoder. Fix a separation scheme:
a lossy compressor m(θ^n) at rate kC(W) − ε and a channel code x_t(m). At step t the agent
asks f_t(θ^n) := x_t(m(θ^n)). With feedback the questions may also depend on past answers,
e.g. posterior matching (Horstein 1963; Shayevitz–Feder 2011). For noiseless binary questions
this is arithmetic coding by questions. The converse is Theorem 2. ∎

So **the price of an indifferent world is a property of the locality of experiments**, not of
adaptivity or noise. The noisy-20-questions literature (Jedynak–Frazier–Sznitman 2012;
Chung–Hero et al.) is the universal-menu case.

(b) **Group tests: Battleship "region" questions [known].** Here the question is "is there a
ship anywhere in S?" for any S, and cells are Bernoulli(q).
* Zero-error adaptive testing: individual testing is optimal iff q ≥ (3−√5)/2 ≈ 0.382
  (Ungar 1960). So the lossless price 1/h(q) > 1 persists even with arbitrary region
  queries in that range.
* Small error, linear regime (Aldridge 2019, generalized binary splitting): rates
  > 0.95 bits/test for q < ½. Region questions nearly remove the price of indifference at
  Battleship densities: for q = 0.17, single shots need 1/0.658 = 1.52× the cooperative budget;
  region questions need ≤ 1.05×.
* Non-adaptive testing in the linear regime: individual testing is optimal (Aldridge 2019,
  "Individual testing is optimal…"). There is an adaptivity gap here too.

(c) **b-local menus [open].** Here experiments act on at most b components. Blocking into
super-components of size m and using only within-block experiments gives
D_unc(k) ≤ inf_m D\*^{(m)}(k), where D\*^{(m)} is the single-letter value for the
super-component θ^m with per-letter normalization. A converse needs to handle experiments
that straddle blocks.

**[conjecture C2]** D_unc(k) = lim_m D\*^{(m)}(k) for b-local menus. This is a multi-letter
formula; whether it single-letterizes is open.

---------------------------------------------------------------------------------------------

## 7. Proposition 7: one-shot R versus rates

Let C_∞(P) = R(P) = log Λ(P) (P1; Sibson order ∞) and C_1(P) = Shannon capacity.

**Proposition 7 [proved].** In the local model with n components and budget kn:

(a) **One-shot (P1 T1 + T3).** For every goal S_n on Θ^n × A_n,
s ≤ 2^{kn·max_e C_∞(P_e)} s_0. The ceiling is attained by the best goal (identification under
a uniform prior), so R measures the largest control at *any* success level.

(b) **Reliability.** Success → 1 for identification up to D requires D ≥ D\*(k)
(Theorem 1c). Since D\*(k) ≥ D_π(kC_1), it also requires R_π(D) ≤ kC_1 ≤ k C_∞. **The
one-shot ceiling never binds for reliability**: rates are governed by Shannon information,
and in the indifferent world by the stricter D\*(k).

(c) **Repetition-channel form.** For exact identification with π uniform on M values, a
non-adaptive uncooperative agent that runs experiment e k times on every component has
success exactly (Λ(P_e^{(k)})/M)^n. Here P_e^{(k)}(y^k|θ) = Π_i P_e(y_i|θ) is the
**repetition** channel: the world cannot be re-encoded.
* By P1 T1 with Prop. tight-any and multiplicativity of Λ over independent components,
  this success is exact.
* Λ(P^{(k)}) ≤ min(Λ(P)^k, M).
* An encoder may use the product channel instead, for which Λ is exactly Λ(P)^k.
So the one-shot price of indifference is Λ(P)^k / Λ(P^{(k)}).

*Proof of (c).* Components are independent and the channel is a product, so Λ factorizes
over components: Λ(⊗_j Q_j) = Π_j Λ(Q_j) for product inputs. Under a uniform prior the ML
rule attains s\* = Λ s_0 (P1 Prop. tight-any). Λ(P^{(k)}) ≤ Λ(P)^k by the chain rule, and
≤ M by cardinality. ∎

*Example.* An experiment reveals θ ∈ [M] with probability β and otherwise reveals nothing.
* C_∞ = log(1 + β(M−1)), while C_1 = β log M.
* For M = 2³⁰ and β = 0.01: C_∞ ≈ 23.4 bits, C_1 = 0.3 bits.
* One experiment can raise identification success by a factor 2^{23.4} over blind guessing,
  but reliable identification of n such components needs k ≥ 1/β = 100 experiments each.
  That holds with or without an encoder: this channel is an erasure channel, so ARQ is
  lossless-optimal (Prop. 3.3).

Here the two regimes are as far apart as possible, and the slogan "R governs one-shot control,
I governs rates" is literal. Arimoto's correct-decoding exponent (1973) interpolates between
them: its slope-1 asymptote is log Λ. **[to check]** The uncooperative analogue of Arimoto's
exponent, the success exponent of the product goal "identify all n" under local adaptive
strategies above the threshold, is open.

---------------------------------------------------------------------------------------------

## 8. Proposition 8: separation (what an agent should do)

(i) **Across components [proved, Cor. 1.2].** Decouple the components and pool the budget.

(ii) **Learn-then-act [trivial in this model].** With a terminal goal and experiments that do
not change the world, acting at the end is optimal by definition. The non-trivial version is
*interleaved* tasks, where probes are also scored actions (Battleship shots both reveal and
sink). There, explore-then-commit is known to be suboptimal in regret order for bandits
(Garivier–Lattimore–Kaufmann 2016). **[conjecture C4]** For terminal-goal tasks with a pooled
budget, explore-then-design is asymptotically optimal in the i.i.d. model (Theorem 1). For
tasks whose probes are themselves scored, interleaving wins by a margin that grows with the
fraction of budget spent on scored probes. This is the PLAN's experiment.

(iii) **Goal-agnostic exploration is not optimal: failure of source–channel separation
[proved].**
* In the cooperative problem the channel code does not depend on the source or the goal.
* In the indifferent world the optimal exploration policy depends on d.
* For log-loss, d(θ, q) = −log q(θ), the Bayes risk is H(θ | H_N) = H(π) − I(θ; H_N). So
  **infomax is exactly optimal for log-loss**: maximizing expected information gain is
  "learning the world".
* For other goals infomax can be strictly suboptimal.

Example: Θ = {0,1,2,3} uniform. Experiment e₁ reveals parity (1 bit), e₂ reveals the partition
{0},{1},{2,3} (1.5 bits), budget k = 1.
* Goal "parity": e₁ gives D = 0; infomax picks e₂ and gets D = ¼.
* Goal "identify": e₂ gives ¼ vs ½ for e₁.

Battleship numbers [E3]. Goals: g1 sink (identify the placement), g2 hit (name a ship cell),
g3 per-cell map. Entries are g2 failure probability at budget k:

| board | k | g2-optimal | infomax | g1-optimal exploration |
|---|---|---|---|---|
| 1×12 strip, ships 2+3 | 1.5 | 0.047 | 0.125 | 0.377 |
| 1×12 strip, ships 2+3 | 2 | 0.000 | 0.063 | 0.336 |
| 4×4 board, ship 3 | 2 | 0.192 | 0.340 | 0.407 |

For g3 (per-cell map) infomax is near-optimal: 0.164 vs 0.193 at k = 3 on the strip, and
equal on the 4×4 board.

**Design principle:** *in an indifferent world, what to look at depends on what you want.* A
generic "explore the environment" phase loses a goal-dependent amount, computable from the
single-component problem.

---------------------------------------------------------------------------------------------

## 9. Battleship as the running example (numbers to use in the paper)

The world is n independent boards (or cells); experiments are shots (local, noiseless) or
sonar (local, noisy). [E3, E1]

| component | encoder lossless budget log₂M (or H) | indifferent-world lossless budget | lossy example |
|---|---|---|---|
| Bernoulli(0.17) cell, shot | 0.658 | 1 | k = 0.5: D 0.085 vs 0.023 |
| 1×10 strip, ship 3 (M = 8) | 3 | 3.125 | k = 2: D 0.315 vs 0.144 |
| 4×4 board, ship 3 (M = 16) | 4 | 4.375 | k = 3: D 0.295 vs 0.120 |
| 1×12 strip, ships 2+3 (M = 64) | 6 | 6.078 | k = 4: D 0.337 vs 0.210 |
| fair cell, sonar BSC(0.2) | 3.60 | ∞ (Prop. 4) | k = 2: D 0.127 vs 0.092 |

Lossless prices are small for noiseless shots on structured boards, where each shot is nearly a
fair coin. Lossy prices are large because an indifferent world cannot be lossily compressed:
the agent can only *not look*. Noisy probes make the lossless price infinite.

---------------------------------------------------------------------------------------------

## 10. Numerics index

| script | what | key output |
|---|---|---|
| `p4lib.py` | single-component Lagrangian DP over count states; exact lower hull by slope bisection (Eisner–Severance); Blahut–Arimoto C and R(D) | — |
| `e1_bsc_cell.py` | BSC cells: D\*, D_na, D_π(kC); GRV point; exponents | `results/e1.log` |
| `e2_exact_n.py` | exact joint DP over all strategies, n ≤ 6: V_n/n ≥ D\*_L(k), → D\*(k) | `results/e2.log` |
| `e3_battleship.py` | boards: D\* vs D_coop, zero-error budgets, separation (g1/g2/g3, infomax) | `results/e3.log` |
| `e4_random_anatomy.py` | 900 strategies on 150 random instances: E d ≥ D_π(C E N) (0 violations; min slack −1.5e−4 = BA tolerance); drift/garble/mismatch decomposition | `results/e4.log` |
| `e5_concentration.py` | exact max P(errors ≤ Dn), n ≤ 12; Monte-Carlo of achievability to n = 10⁴ | `results/e5.log` |
| `e6_exponent.py` | conjecture C1 (asymmetric binary exponent) | `results/e6.log` |

Caveats:
* The computed D\* curves are upper bounds, since depth is capped at L.
* The converse checks in E2 use the same cap (L = kn), which every hard-budget strategy
  satisfies, so they are exact checks.

---------------------------------------------------------------------------------------------

## 11. Prior-art map and honest novelty

| topic | closest prior work | relation |
|---|---|---|
| decomposition across i.i.d. subproblems | weakly coupled DPs, Lagrangian relaxation: Whittle 1988; Hawkins 2003; Adelman–Mersereau 2008; Brown–Smith 2020; Gast–Gaujal–Yan 2022; multistage allocation over many tests: Wei 2014 (arXiv:1410.0950) | Theorem 1(b) is an instance of asymptotic tightness of the relaxation. **New:** exact-every-n converse by simulation, strong converse via the Lagrangian supermartingale, hard-vs-expected budget dichotomy, information-theoretic reading |
| single-component problem | Bayesian sequential testing / design: Wald 1945; Chernoff 1959; Naghshvar–Javidi 2013; controlled sensing: Nitinawarat–Atia–Veeravalli 2013 | D\*(k) is their value function under an expected-budget constraint; exponents are theirs. We use it, we don't improve it |
| cooperative benchmark | Shannon separation; feedback: Shannon 1956, Massey 1990, Burnashev 1976 | known |
| uncoded optimality | Gastpar–Rimoldi–Vetterli 2003; Bansal–Başar 1989 (LQG over Gaussian channel) | **New:** sequential/adaptive version, the drift term, isolated equality points, three-term anatomy |
| global questions | noisy 20 questions: Horstein 1963, Jedynak et al. 2012, Shayevitz–Feder 2011 posterior matching | universal menus ⇒ no price (known ingredients) |
| region questions | group testing: Ungar 1960; Aldridge 2019 (adaptive, linear regime); Aldridge 2019 (non-adaptive individual optimal); Aldridge–Johnson–Scarlett survey 2019 | intermediate locality; known |
| adaptivity | active learning: Dasgupta 2005, Castro–Nowak 2008; adaptive sensing: Arias-Castro–Candès–Davenport 2013; adaptive submodularity: Golovin–Krause 2011 | Golovin–Krause bounds greedy against the adaptive optimum *within one component* (the inner problem of D\*); it says nothing about the coding limit. P1's menu result (1−1/e) is a one-shot cousin |
| control with rate limits | data-rate theorem: Nair–Evans 2004; Tatikonda–Mitter 2004; anytime capacity: Sahai–Mitter 2006 | these assume an encoder at the plant; our setting is the no-encoder analogue. **Open:** a data-rate theorem for an uncooperative plant observed through agent-chosen local sensors |
| information acquisition | dynamic info acquisition: Liang–Mu–Syrgkanis 2017/2022; rational inattention: Sims 2003; side-information vending machine: Permuter–Weissman 2011; rate-distortion for "what to learn": Arumugam–Van Roy 2021 | related cost-of-information models; none has the encoder-vs-no-encoder comparison |
| one-shot vs rate | P1 (C_∞), Sibson/Arimoto α-family; Arimoto 1973 correct-decoding exponent | Prop. 7 is a short consequence |

**What is genuinely new (our assessment):**
1. Posing the *no-encoder* source-over-channel problem with agent-chosen local experiments, and
   the single-letter answer D\*(k) with exact-n converse and strong converse (Theorem 1). The
   ingredients are classical, the statement and comparison appear new.
2. The anatomy kC − R_π(D) = drift + garble + mismatch (Theorem 3) and its consequences:
   * strict gap from the first step (Cor. 3.1);
   * the GRV point is isolated (Prop. 3.2);
   * erasure: lossless-optimal, lossy-strict, pure garbling (Prop. 3.3);
   * infinite lossless price for noisy local probes (Prop. 4).
3. "Adaptivity is first-order without an encoder, second-order with one" (Prop. 5), and
   "locality, not noise or adaptivity, creates the price" (Prop. 6).
4. Failure of source–channel separation for agents: infomax is optimal iff the goal is log-loss
   (Prop. 8). The log-loss identity is folklore; framing it as the separation question, with
   computed Battleship losses, appears new.

What reduces to known results: the coop benchmark; exponents (Wald/Chernoff/NJ); the universal
menu case; group-testing numbers; the OR-literature asymptotic decomposition; Prop. 7(a)
(P1).

**Literature not yet checked** (do before submission):
* sequential *rate–distortion with feedback* and "estimation with costly observations"
  (Lipsa–Martins; Nayyar et al. on remote estimation);
* the sequential design literature on "sensor selection for estimation of many targets"
  (search theory: Stone);
* any prior use of the name "uncoded sensing".

---------------------------------------------------------------------------------------------

## 12. Proof gaps and open problems

* Thm 1–3, Cor 3.1, Props 3.2, 3.3, 4(a,b), 6(a), 7, 8(iii): complete as written, at the
  level of a paper appendix. Measure-theoretic routine for unbounded N is indicated (truncate
  at L, monotone limits).
* Exponent statement in Prop. 4: binary symmetric only, sketch. General M-ary/menu exponent is
  conjecture C1.
* C2 (b-local menus, multi-letter limit), C3 (classification of equality cases), C4
  (interleaved tasks).
* The product-goal success exponent above threshold (uncooperative Arimoto exponent).
* Non-i.i.d. worlds (Battleship boards *within* one board are not i.i.d.; we use i.i.d.
  boards). Extending Theorem 1 to stationary mixing components looks routine via blocking;
  ergodic Markov fields are open.

---------------------------------------------------------------------------------------------

## 13. Candidates for Lean formalisation (finite, algebraic, no measure theory)

1. **Product posterior (Lemma 1)** for finite local strategies, as an identity of finite sums
   and products.
2. **Simulation inequality** (Thm 1a, finite-depth form): for a finite decision tree σ over
   n components, Σ_j E d_j ≥ Σ_j D\*_tree(k_j). Then Jensen for a convex function on ℝ
   (Mathlib has `ConvexOn.map_sum_le`).
3. **Chain of Theorem 2/3 for finite trees:** I(θ;H) = Σ over internal nodes of
   P(node) · I(post_node; P_e) ≤ C · E N. This is the information chain rule over a tree. It
   is the Shannon analogue of P1's `Λ` tree chain rule, already in Lean.
4. **Prop. 4(a)** likelihood-ratio lemma: posterior ratio ≥ (π(θ')/π(θ)) η^N. Elementary.
5. **Closed forms:** Bernoulli-cell D\*(k) = q(1−k)⁺ (hull of two points), and the erasure
   formula. Both are linear programs over two strategies.
6. **Prop. 3.2 garbling strictness:** q(1−h(p)) > 1 − h(qp + (1−q)/2), by strict concavity of
   binary entropy. Mathlib has `Real.binEntropy` and strict concavity results.
7. **Prop. 7(c):** Λ factorizes over product channels, and Λ(P^{(k)}) ≤ min(Λ^k, M). This
   extends P1's Lean `Λ` lemmas.

Items 1, 4, 5, 6, 7 are days each. Items 2–3 need a finite-tree strategy type (weeks), shared
with P1's `tree` chain rule.
