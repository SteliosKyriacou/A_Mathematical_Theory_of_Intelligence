# P4 theory notes: the uncooperative-world coding theorem

Status: research notes, Dec 2026 (ROADMAP Phase B item 1); adversarially re-checked 28 Dec 2026
(§14 lists every error found and how it was fixed; §15 is the status table). Every statement is
labelled **[proved+Lean]** (proof here and the finite core machine-checked in
`lean/MTI/MTI/Coding.lean`), **[proved]** (full proof here), **[proved, sketch]** (complete
argument, routine measure-theoretic steps only indicated), **[known]** (a restatement, with
attribution), **[numerical]** (scripts only) or **[conjecture]**.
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
    whole loss in between is garbling for the symmetrised optimal strategy (Prop. 3.3);
  * **the gap is unbounded**: with noisy local experiments no finite budget gives reliable
    identification, while an encoder needs only k > H(π)/C (Prop. 4; for binary components this
    is essentially Malloy–Nowak's lower bound for coordinate-wise sequential sampling, see §11).
* **Adaptivity is first-order in an indifferent world.** In the cooperative problem feedback
  changes neither C nor D_π(kC); it only changes exponents. In the uncooperative problem
  adaptivity changes D\*(k) itself. For a BSC(0.2) cell at k = 2: 0.127 adaptive vs 0.152
  non-adaptive; adaptivity is useless for k ≤ 1 and strictly useful for every k > 1 (Prop. 5,
  proved; the k ≤ 1 half in Lean). It also changes the decay exponent of D\*(k), from the
  Chernoff information (non-adaptive) to D(p‖1−p) (adaptive) (Thm 4.1). The same
  coordinate-wise-adaptive vs non-adaptive contrast is known in sparse recovery (Malloy–Nowak;
  Haupt–Castro–Nowak), see §11.
* **Separation.** (i) Across components, "learn each part separately, pool the budget" is
  asymptotically optimal (Cor. 1.2). (ii) Learn-then-act is optimal by construction for
  terminal goals. (iii) **Source–channel separation fails.** There is no goal-agnostic
  exploration phase: infomax ("learn the world") is optimal for log-loss and can be strictly
  suboptimal for other goals (a consequence of Blackwell/DeGroot, see §8). For example, on a
  1×12 Battleship strip at k = 1.5, hitting a ship fails 4.7% of the time with goal-directed
  exploration, 12.5% with greedy infomax and 37.7% with exact log-loss-optimal exploration
  (which here gives the same numbers as exploration tuned for sinking) (Prop. 8).
* **"R governs one-shot control, I governs rates"** holds in this model (Prop. 7):
  * the one-shot ceiling s ≤ 2^{kn·C_∞} s_0 of P1 is valid; it is attained for k ≤ 1 but in
    general **not** for k > 1 (local repetition, see below);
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
(0, ∞) follows from convexity and finiteness. At 0: mixing the blind action with any strategy
of budget 1 gives D\*(m) ≤ (1−m)D\*(0) + m D\*(1); conversely the event {N = 0} is decided
by the private coin alone, hence independent of θ, so E d ≥ P(N = 0)·D_max ≥ (1−m)D_max for
E N ≤ m (review fix: the original proof gave only the upper half). Then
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

(a) **Converse, every n [proved+Lean, Lagrangian form].** Every strategy with E[N] ≤ kn has E d_n(θ, a) ≥ D\*(k).

(b) **Achievability [proved].** For every D > D\*(k) there are strategies with hard budget kn
and P(d_n ≤ D) → 1, hence also E d_n → ≤ D.

(c) **Strong converse under a hard budget [proved].** If N ≤ kn almost surely and D < D\*(k),
then P(d_n ≤ D) ≤ 2 exp(−c n) for some c = c(D, k, d_max) > 0.

(d) **Under an expected budget, (c) fails [proved+Lean].** There is a strategy with E N = kn and
lim inf P(d_n ≤ D) > 0 for some D < D\*(k).

So the operational distortion–budget function is D\*(k) under both criteria. The equivalent
resolution rate is ρ_unc(k) = R_π(D\*(k)).

**Lagrangian form of (a) [proved+Lean].** For every n, every finite local strategy σ and every
λ ≥ 0: E Σ_j d(θ_j, a_j) + λ E N ≥ n W_λ(π) (`MTI.Coding.lagrangian_converse`, finite Θ, finite
menu, finite-horizon trees, product prior; the proof in Lean is the simulation argument below,
via `sim_dist`, `sim_cost`, `sum_resample`). With N ≤ kn or E N ≤ kn this gives
E d_n ≥ W_λ(π) − λk, and the supremum over λ is D\*(k) by Lemma 0.3 (Fenchel–Moreau, proved on
paper, not in Lean). The convexity route is `converse_convexity` (Jensen). *Honest note:* this
weak-duality bound, valid for every n, is the standard Lagrangian-relaxation bound for weakly
coupled DPs (Hawkins 2003; Adelman–Mersereau 2008); what the simulation adds is that each
component's marginal behaviour is *itself* a single-component strategy, which is what the
information-theoretic results of §3 need.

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

*Proof of (b).* For k = 0 the blind action and Hoeffding suffice. Let k > 0, D > D\*(k), and
read the hard budget as ⌊kn⌋. Pick ε ∈ (0, k) with D\*(k − ε) < D − 3ε. Continuity of D\*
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

*Proof of (d) [proved+Lean].* Take a fair cell with a noiseless shot and Hamming distortion. Then
D\*(k) = (1−k)/2 on [0,1]. With probability ½ (a coin drawn first), shoot every cell, using
budget n; otherwise shoot none. E N = n/2, so k = ½ and D\*(½) = ¼. But P(d_n = 0) ≥ ½,
so P(d_n ≤ D) ≥ ½ for every D ≥ 0. ∎ (`expected_budget_counterexample`: E N = n/2,
P(all correct) ≥ ½, and every mixture of local strategies with E N ≤ n/2 has E Σ_j d_j ≥ n/4,
via `lagrangian_converse` + `noiseless_cell_lagrangian`.)

*Coding analogue.* Polyanskiy–Poor–Verdú (2011, "Feedback in the non-asymptotic regime") show
that variable-length feedback codes under an *average* length constraint have ε-capacity
C/(1−ε): the strong converse fails for the same reason (a coin can concentrate effort on a
fraction of runs). Our scheme "with probability 1−ε run the budget-k/(1−ε) strategy, otherwise
stop" gives P(d_n ≤ D\*(k/(1−ε)) + δ) → 1 − ε under E N ≤ kn. **[conjecture C5]** This is
optimal: the ε-excess-distortion function under an expected budget is D\*(k/(1−ε)).

**Corollary 1.1 (gain form) [proved].** For additive gains S(θ,a) ∈ [0,1], the best average
success is V\*(k) = sup{E S(θ,a): E N ≤ k}, with the same converse, achievability and strong
converse. (Take d = 1 − S.)

**Corollary 1.2 (separation across components; budget pooling) [proved].** There exist
asymptotically optimal strategies that run *independent* single-component sequential tests,
each with *expected* budget k (proof of (b)); cross-component adaptivity is needed only to keep
the pooled budget (it is not claimed that every optimal strategy has this form).

The value of pooling is δ_k − D\*(k) ≥ 0 at integer k, where δ_k is the best value with a
hard per-component budget. It splits as [δ_k − conv δ(k)] (unequal but pre-allocated budgets,
= the non-adaptive D_na(k)) + [conv δ(k) − D\*(k)] (adaptive allocation). For BSC(0.2) cells at
k = 2: δ_2 = 0.200, conv δ(2) = 0.152, D\*(2) = 0.127 [E7-C].

[numerical, E2] Exact joint DP over all adaptive strategies with hard budget 2n gives
V_n/n = 0.200, 0.152, 0.146, 0.141, 0.138, 0.136 for n = 1…6. This decreases toward
D\*(2) = 0.1273 and never goes below it, as (a) requires. The same holds for a ternary
Battleship cell (shot + sonar) at k = 1, n ≤ 4.

[numerical, E5] The achievability scheme at k = 2 (target D\*(1.98) = 0.1287) gives mean
distortion 0.1286 at n = 10⁴, with sd 0.0031. P(d_n ≤ 0.135) = 0.49, 0.67, 0.98 and
P(d_n ≤ 0.12) = 0.39, 0.18, 0.00 for n = 10², 10³, 10⁴.

**Remark (what is and isn't new; revised after the literature audit).** Theorem 1 is the
Lagrangian relaxation of a *weakly coupled* stochastic DP with i.i.d. subproblems and a single
*total* budget: the every-n lower bound is weak duality and achievability is asymptotic
tightness of the relaxation (Whittle 1988; Hawkins 2003; Adelman–Mersereau 2008; Brown–Smith
2020; Gast–Gaujal–Yan 2022). Decomposition of many-alternative Bayesian sampling problems into
independent optimal-stopping problems also appears in Xie–Frazier (Oper. Res. 2013) and, for
coordinate-wise sequential testing, in Malloy–Nowak (2011, 2014). We do **not** claim the
decomposition or the every-n converse as new. What remains ours: the strong converse with an
explicit exponent via the Lagrangian supermartingale, the hard/expected dichotomy (the
coding analogue is PPV 2011), and above all the comparison with the encoder (§3–§4).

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

The price of indifference, in bits per component, is Π(k) := kC − R_π(D\*(k)). Where D\* is
strictly decreasing at k, every optimal sequence has E N → k and Π(k) is the limit of its total
slack; on a flat part of D\* (e.g. beyond the erasure lossless point) optimal sequences may use
less budget and the slack limit is then smaller than Π(k) (review fix: the original "Π = inf of
slack" was false there). Budget form: k_unc(D)/k_coop(D), with k_unc = (D\*)^{−1}(D) and
k_coop = R_π(D)/C. The identity itself is `price_split`, and "no price iff all slacks vanish"
is `zero_price_iff` (Lean; trivial algebra).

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

**Proposition 3.2' (GRV points are isolated; general form) [proved].** Let C := max_e C(P_e)
and suppose
* (G1) *one-shot match:* D_1 := the best distortion with exactly one experiment equals D_π(C),
  and 0 < C < R_π(D_min);
* (G2) *one-step drift:* γ₂ := C − max{ I(p₁; P_e) : e ∈ E, p₁ a posterior reachable after one
  observation from π } > 0 (a finite maximum);
* (G3) R_π is strictly convex on [D_1, D_max].

Then D\*(1) = D_π(C), and D\*(k) > D_π(kC) for every k ∈ (0, k_max] \ {1}, where
k_max := R_π(D_min)/C > 1. If moreover D\*(k) > D_min for all k (e.g. full-support channels,
Prop. 4(a)), the strict gap holds for every k ∈ (0, ∞) \ {1}, since D_π(kC) = D_min for k ≥ k_max.

*Proof.* D\*(1) ≤ D_1 = D_π(C) ≤ D\*(1) by (G1) and Theorem 2. Suppose D\*(k) = D_π(kC) for
some k ∈ (0, k_max] \ {1}, and let τ_m be an optimal sequence (E N ≤ k, D_m → D_π(kC)).
1. *Drift forces N ≤ 1.* Every second experiment is run from a one-step posterior, so
   Δ_drift ≥ γ₂ P(N ≥ 2). Since 0 < kC ≤ R_π(D_min), Theorem 3 (⇒) gives Δ_drift → 0, hence
   P_m(N ≥ 2) → 0.
2. *Truncate.* Stop τ_m after its first observation. Distortion changes by at most
   d_max·P_m(N ≥ 2) → 0 and the budget does not increase. The truncated strategy decides to
   look (probability q_m = P_m(N ≥ 1) ≤ min(k, 1)) with its private coin, before observing, so
   its distortion is ≥ (1−q_m)D_max + q_m D_1.
3. *k > 1:* (1−q)D_max + qD_1 ≥ D_1 = D_π(C) > D_π(kC) for every q ≤ 1 (D_π is strictly
   decreasing on [0, R_π(D_min)]): contradiction with D_m → D_π(kC).
4. *k < 1:* lim D_m ≥ (1−k)D_max + kD_1 =: D^{01}_k. By (G3) the convex function
   k ↦ R_π(D^{01}_k) equals 0 at k = 0 and C at k = 1 and lies strictly below the chord:
   R_π(D^{01}_k) < kC, i.e. D^{01}_k > D_π(kC). Contradiction. ∎

(Review fix: the original proof "restricted to N ∈ {0,1}" without justification; step 2 is the
justification, and steps 3–4 replace the slack bookkeeping by a direct distortion bound.)

**Proposition 3.2 (binary GRV point) [proved; strictness in Lean].** Uniform bit, single BSC(p),
0 < p < ½, Hamming: D\*(1) = p = D_π(C) and D\*(k) > D_π(kC) for every k ∈ (0,∞) \ {1}.
*Proof.* (G1): one look gives p = h⁻¹(1 − C). (G2): after one look the posterior is (1−p, p)
and I((1−p,p); BSC(p)) < 1 − h(p) since uniform is the unique capacity-achieving input.
(G3): R(D) = 1 − h(D), strictly convex; the needed inequality
log 2 − h((1−k)/2 + kp) < k(log 2 − h(p)) is `grv_garbling_strict` (Lean, nats). The BSC has
full support, so D\* > 0 = D_min (Prop. 4(a)) and the gap holds for all k ≠ 1. ∎
(For k ≤ 1 the exact value D\*(k) = ½ − (½−p)k is Prop. 5(i), also in Lean.)

**Proposition 3.2'' (M-ary GRV point) [proved; strictness in Lean].** Uniform π on M ≥ 2 symbols,
one M-ary symmetric channel with crossover q ∈ (0, 1 − 1/M) (correct w.p. 1−q, otherwise
uniform on the other M−1 symbols), Hamming. Then D\*(1) = q = D_π(C) and
D\*(k) > D_π(kC) for all k ∈ (0,∞) \ {1}.
*Proof.* With H_M(D) := h(D) + D log(M−1), R(D) = log M − H_M(D) on [0, 1−1/M] and
C = log M − H_M(q) = R(q): (G1) holds with the MAP rule after one look (D_1 = q).
(G2): the channel matrix has eigenvalues 1 and 1 − q − q/(M−1) ≠ 0, so p ↦ pP is injective,
H(pP) is strictly concave in p, the capacity-achieving input is unique (uniform), and the
one-step posterior (1−q, q/(M−1), …) is not uniform; hence γ₂ > 0. (G3): H_M is strictly
concave (`Real.strictConcaveOn_qaryEntropy`); `qary_grv_garbling_strict` and
`qaryEntropy_max` (H_M(1−1/M) = log M) give the inequality of step 4 in Lean. Full support
(q > 0) gives D\* > 0 = D_min, so the gap holds for all k ≠ 1. ∎
[E7-D: γ₂ = 0.71, 0.32, 0.12 bits for M = 3, q = 0.1, 0.2, 0.3; max_k (R(D^{01}_k) − kC) < 0;
DP gives D\*(1) = q and strict gaps at k = 0.5, 1.5, 2.]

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
0.39–1.11 bits for k ∈ [2.5, 3.9], with garbling ≤ 0.04 bits [E4]. This is Prop. 3.2''
(now fully proved).

**Proposition 3.3 (erasure experiments: ARQ is lossless-optimal, lossy-suboptimal) [proved+Lean
for the formula and ARQ tightness].**
Take π uniform on M symbols, one experiment that reveals θ with probability 1−ε and otherwise
erases, and Hamming distortion.
* D\*(k) = (1 − 1/M)(1 − k(1−ε)) on [0, 1/(1−ε)].
* D\*(k) = D_π(kC) only at k = 0 and at the lossless point k = 1/(1−ε) (repeat until
  revealed, which is the classical fact that feedback/ARQ achieves BEC capacity).
* For 0 < k < 1/(1−ε) the gap is strict. Every optimal strategy has zero drift, and the optimal
  strategy that guesses uniformly at random when nothing was revealed has zero mismatch too, so
  for it **all of the slack is garbling**. (Review fix: an optimal strategy with a fixed default
  guess has the same distortion but a non-symmetric θ → a channel, hence positive mismatch;
  the original "all of it is garbling" holds only for the symmetrised optimal strategy.)

*Proof.* *Formula.* Let r = P(revealed). Distortion ≥ (1−1/M)(1 − r), since an unrevealed
posterior is π. By Wald's identity applied to the experiments taken while unrevealed (each
reveals with probability 1−ε independently of the past), r = (1−ε)E[N_unrev] ≤ (1−ε)E N. Hence
D ≥ (1−1/M)(1 − (1−ε)E N) (`erasure_converse`, by induction over finite strategy trees with
private-coin nodes). "Repeat until revealed, at most L times" has (1−ε)E N = 1 − ε^L and
D = (1−1/M)ε^L, i.e. it lies **on** the line for every L (`erasure_repeat_cost`,
`erasure_repeat_dist`, `erasure_repeat_tight`); mixing with "do nothing" fills in the rest, and
L → ∞ reaches the lossless point k = 1/(1−ε). *Strictness.* R(D) = log M − H_M(D) is strictly
convex, so k ↦ R(D\*(k)) (convex, = 0 at k = 0 and = kC at k = 1/(1−ε)) is strictly below kC
in between. *Drift.* For k < 1/(1−ε), D\* is strictly decreasing, so an optimal strategy cannot
waste experiments after revelation (dropping them would give the same distortion with less
budget); every experiment is then run from π, which is capacity-achieving: drift = 0.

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

(b') **[proved, new in review]** The same holds under an *expected* budget E N ≤ kn:
P(â = θ^n) ≤ E exp(−c Σ_j η^{N_j}) ≤ E exp(−c n η^{N/n}) ≤ δ + exp(−c n η^{k/δ}) for every
δ ∈ (0,1) (Jensen for the convex map x ↦ η^x, then Markov N ≤ kn/δ), with c = π_min/|Θ|;
let n → ∞ then δ → 0. So unlike Thm 1(d), a coin cannot rescue exact identification.

By contrast, with an encoder, P(correct) → 1 if H(π) < kC and only if H(π) ≤ kC [known; strong
converse Wolfowitz]. So the indifferent world has **reliable identification rate 0** at every finite
budget, while the cooperative world has rate kC.

*Proof.*
(a) After N observations, for the MAP value θ̂ and any θ' ≠ θ̂,
post(θ')/post(θ̂) ≥ (π(θ')/π(θ̂)) η^N. So the posterior error is
≥ max_{θ'≠θ̂} post(θ') ≥ (π_min/|Θ|) η^N. Take expectations and apply Jensen to the convex
map N ↦ η^N.

(b) Given the final history, P(all correct | h) = Π_j (1 − e_j(h)) by Lemma 1. Since
Σ_j N_j ≤ kn, at least n/2 components have N_j ≤ 2k, and for those
e_j(h) ≥ (π_min/|Θ|) η^{2k}. ∎

**Theorem 4.1 (exponent of D\*(k)) [proved; replaces the sketch and most of conjecture C1].**
Single component, Hamming identification, all KL divergences finite and positive.

(a) *Binary Θ, one experiment (P_0, P_1), prior π [proved].* With D_0 = D(P_0‖P_1),
D_1 = D(P_1‖P_0) and E\* := (π_0/D_0 + π_1/D_1)^{−1},
−(1/k) ln D\*(k) → E\*. For a uniform bit and BSC(p): E\* = D(p‖1−p) = (1−2p) ln((1−p)/p).

(b) *Converse for M-ary Θ and finite menus [proved].* With
D_θ\* := max_{λ∈Δ(E)} min_{θ'≠θ} Σ_e λ_e D(P_e(·|θ)‖P_e(·|θ')),
limsup −(1/k) ln D\*(k) ≤ (Σ_θ π_θ / D_θ\*)^{−1}.

(c) *Achievability for M-ary menus [known ingredient].* Under Chernoff's (1959) positivity
assumption (or Naghshvar–Javidi 2013's weaker one), Chernoff's procedure stopped when the
posterior error is ≤ δ has error ≤ δ and E_θ N ≤ ln(1/δ)/D_θ\* (1 + o(1)); averaging over θ
gives liminf −(1/k) ln D\*(k) ≥ (Σ_θ π_θ/D_θ\*)^{−1}. So C1 holds whenever (c) applies.

*Proof of the converse (a, b).* Fix a strategy with E N ≤ k and Bayes error D. Let
x_θ := E_θ N and α_θ := P_θ(a ≠ θ) ≤ D/π_θ. For θ' ≠ θ, data processing for the transcript law
and Wald's identity for the log-likelihood ratio (the strategy's choice, stopping and coin
factors cancel; E N < ∞) give
d(P_θ(a=θ) ‖ P_θ'(a=θ)) ≤ D(P_θ^H‖P_θ'^H) = E_θ Σ_{t≤N} D(P_{e_t}(·|θ)‖P_{e_t}(·|θ')).
Choose θ' minimising the right side; with λ_e := E_θ N_e / x_θ it is ≤ x_θ D_θ\*. Using
d(u‖v) ≥ u ln(1/v) − ln 2 and P_θ(a=θ) = 1 − α_θ:
P_θ'(a = θ) ≥ exp(−(x_θ D_θ\* + ln 2)/(1 − α_θ)), and D ≥ π_θ' P_θ'(a=θ). Hence for every θ,
−ln D ≤ ln(1/π_min) + (x_θ D_θ\* + ln 2)/(1 − D/π_min). Since Σ_θ π_θ x_θ ≤ k, some θ has
x_θ D_θ\* ≤ k (Σ_θ π_θ/D_θ\*)^{−1} (otherwise Σ π_θ x_θ > k). Along optimal strategies D → 0
(by (a)/(c), or trivially if not), which gives (b), and (a)'s upper half with D_θ\* = D_θ.

*Proof of achievability in (a).* SPRT on Λ_t = Σ_{s≤t} ln(P_0(y_s)/P_1(y_s)) with thresholds
±B (decide 0 at Λ ≥ B, 1 at Λ ≤ −B). Change of measure gives P_1(decide 0) ≤ e^{−B} and
P_0(decide 1) ≤ e^{−B}. With c := max_y |ln(P_0(y)/P_1(y))|, Wald's identity gives
E_0 N = E_0 Λ_N / D_0 ≤ (B + c)/D_0 and E_1 N ≤ (B + c)/D_1, so E N ≤ (B + c)/E\*. Take
B = E\* k − c: E N ≤ k and D ≤ e^{c} e^{−E\* k}. ∎

*Non-adaptive exponent (BSC) [proved].* D_na is the lower hull of δ_m (MAP error with m looks),
and δ_m = e^{−m C_Ch + o(m)} with C_Ch = −ln(2√(p(1−p))) (Chernoff 1952). A mixture with mean m̄
has Σ w_m δ_m ≥ c_ε Σ w_m e^{−m(C_Ch+ε)} ≥ c_ε e^{−m̄(C_Ch+ε)} (Jensen), so the hull has the same
exponent C_Ch.

*Honest note.* (a)–(c) are the expected-budget dual of Chernoff's (1959) first-order Bayes risk
c ln(1/c) Σ_θ π_θ/D_θ\* for sampling cost c (Kiefer–Sacks 1963 for many actions): by Lemma 0.3,
W_λ ≈ A λ ln(1/λ) with A = Σ π_θ/D_θ\* translates into exponent 1/A [E7-H: E N_λ/ln(1/λ) ≈ 1.10
vs A = 1.11 for the E6 instance]. We use, not improve, this classical theory; the expected
budget averages the *per-hypothesis* rates harmonically, which the hard budget cannot do.

[numerical, E1] Slopes of −ln D\*(k):

| p | window | adaptive slope | D(p‖1−p) | non-adaptive slope | Chernoff |
|---|---|---|---|---|---|
| 0.2 | k ∈ [10, 20] | 0.8295 | 0.8318 | 0.2279 | 0.2231 |
| 0.1 | k ∈ [6, 12] | 1.751 | 1.758 | 0.507 | 0.511 |

**Former conjecture C1** — now Theorem 4.1 (binary single experiment: proved; general: converse
proved, achievability = Chernoff/Naghshvar–Javidi under their assumptions).

[E6] Asymmetric binary case: P_0 = (0.9, 0.1), P_1 = (0.3, 0.7), π uniform.
* The finite-k slope of −ln D\*(k) on k ∈ [6, 12] is 0.880.
* C1 predicts 0.898. For comparison, min D_θ = 0.794 and the arithmetic mean of D_θ is 0.913.
* The non-adaptive slope is 0.256, against a Chernoff information of 0.244.
* Larger windows are corrupted by the depth cap (L = 44) and by numerical tolerance.

The slope 0.880 at k ≤ 12 vs the limit 0.898 is the expected O(1/k) finite-budget correction
(the converse has an additive O(1) term); Theorem 4.1(a) settles the limit.

---------------------------------------------------------------------------------------------

## 5. Proposition 5: adaptivity

**Proposition 5 (BSC cells) [proved; (i) proved+Lean].** Uniform bit, BSC(p), 0 < p < ½,
Hamming. D\*(k) ≤ D_na(k) trivially, and:

(i) D\*(k) = D_na(k) = ½ − (½ − p)k for k ∈ [0, 1]: adaptivity is useless below one look.
*Proof.* Let s = #(y = 1) − #(y = 0) be the count difference, a sufficient statistic. The
potential U(s) := ½ − λ|s|, λ := ½ − p, satisfies U(s) ≤ E U(s') + λ for one more look (since
|s ± 1| ≤ |s| + 1), so U(s_t) + λt is a submartingale, and U(s) ≤ b(s) := p^{|s|}/(p^{|s|} +
(1−p)^{|s|}), the stopping risk, on the integer lattice (b is the logistic of a linear function
of |s|, convex in |s| ≥ 0, and U is its chord through |s| = 0, 1; in Lean via the one-step bound
b(m) − b(m+1) ≤ λ). Optional stopping: E d + λ E N ≥ E b(s_N) + λ E N ≥ U(0) = ½, i.e.
D\*(k) ≥ ½ − λk; one look with probability k attains it. (`bsc_potential`,
`bsc_chord_lower_bound`: for every finite strategy tree with private coins,
E d + (½−p)E N ≥ ½.) Note U > b off the lattice, so the lattice (uniform prior) matters. ∎

(ii) D\*(k) < D_na(k) for **every** k > 1 (review: previously numerical only).
*Proof.* D\* is convex, nonincreasing, positive (Prop. 4(a)) and → 0 (Thm 4.1), hence strictly
decreasing. D_na(k) is attained by a mixture of at most two fixed sample sizes m. If the mixture
uses only m ≤ 1, its budget is ≤ 1 < k, so D\*(k) < D\*(1) ≤ D_na(k). Otherwise replace each
m-run with m ≥ 2 by a cheaper run with the same error: for even m, δ_m = δ_{m−1} (the extra look
only breaks ties), so use m − 1 looks; for odd m ≥ 3, use *curtailed* majority (stop once one
value has (m+1)/2 votes), same decision, E N < m [E7-B: E N = 2.32, 3.63, 4.93, 6.20 for
m = 3, 5, 7, 9 at p = 0.2]. The new mixture has the same error D_na(k) with budget k' < k, so
D\*(k) < D\*(k') ≤ D_na(k). ∎ [E7-B: min gap on k ∈ (1, 8] is 1.2e−3 at p = 0.2.]

Examples:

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

**Proposition 7 [proved; (a) corrected in review].** In the local model with n components and budget kn:

(a) **One-shot (P1 T1 + T3).** For every goal S_n on Θ^n × A_n,
s ≤ 2^{kn·max_e C_∞(P_e)} s_0. For k ≤ 1 (kn integer) the ceiling is attained: run the best
experiment once on kn components and identify them under a uniform prior. **Review fix:** for
k > 1 the ceiling is in general *not* attained by any local strategy, because repeated looks at
one component are a repetition channel: Λ(P^{(k)}) < Λ(P)^k [E7-G: noiseless bit Λ(P^{(k)}) = 2
for all k vs 2^k; BSC(0.2): 1.6, 1.6, 1.79, 1.79 vs 1.6^k]. The sharp uncooperative one-shot
constant for adaptive local strategies is open (for non-adaptive repetition it is (c)).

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
* An encoder may use the product channel instead, for which Λ is exactly Λ(P)^k, and M
  messages give success min(Λ(P)^k, M)/M.
So the one-shot price of indifference is min(Λ(P)^k, M) / Λ(P^{(k)}) (review fix: the cap M
was missing).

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
them: for large rates the correct-decoding exponent is R − log Λ (Arimoto's E_0(ρ) → −log Λ as
ρ → −1, and Λ^n/M is the one-shot success ceiling) [checked in review]. The uncooperative analogue of Arimoto's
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
  **(non-greedy) infomax is exactly optimal for log-loss**: maximizing the expected total
  information gain under the budget is "learning the world". Greedy infomax is a heuristic for
  it (Golovin–Krause bound its loss when adaptive submodularity holds).
* For other goals infomax can be strictly suboptimal. (Review fix: the summary's "optimal
  *exactly* for log-loss / iff" was an overclaim; infomax can also be optimal for other goals,
  e.g. identification in symmetric cases.)
* *Prior art.* That the best experiment depends on the decision problem unless one experiment
  Blackwell-dominates the other is Blackwell's theorem (1951, 1953); DeGroot (1962) makes each
  decision problem induce its own uncertainty function and information measure, with Shannon
  entropy the log-loss case (see also Howard 1966 on value of information). Prop. 8(iii) is
  therefore a restatement in the agent setting; the new content is the contrast with
  source–channel separation and the computed Battleship losses.

Example: Θ = {0,1,2,3} uniform. Experiment e₁ reveals parity (1 bit), e₂ reveals the partition
{0},{1},{2,3} (1.5 bits), budget k = 1.
* Goal "parity": e₁ gives D = 0; infomax picks e₂ and gets D = ¼.
* Goal "identify": e₂ gives ¼ vs ½ for e₁.

Battleship numbers [E3, E7-F]. Goals: g1 sink (identify the placement), g2 hit (name a ship
cell), g3 per-cell map. Entries are g2 failure probability at budget k (final action always
re-optimised for g2):

| board | k | g2-optimal | greedy infomax | log-loss-optimal (= g1-optimal) exploration |
|---|---|---|---|---|
| 1×12 strip, ships 2+3 | 1.5 | 0.047 | 0.125 | 0.377 |
| 1×12 strip, ships 2+3 | 2 | 0.000 | 0.063 | 0.336 |
| 4×4 board, ship 3 | 2 | 0.192 | 0.340 | 0.407 |

(Review fix: the old "infomax" column was *greedy* infomax. Exact log-loss-optimal exploration,
which is what the log-loss identity concerns, gives the same numbers as g1-optimal exploration
here (with noiseless shots and a uniform prior, both risks are increasing functions of the
number of consistent placements; the computed frontiers coincide). So "learning the world" optimally is even worse for g2
than the greedy heuristic.)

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
| `e6_exponent.py` | Thm 4.1(a) asymmetric binary exponent, finite-k slope (formerly C1) | `results/e6.log` |
| `e7_adversarial.py` | review checks: BSC potential & chord (Prop 5(i)); curtailment & strict adaptivity gain (5(ii)); pooling split; M-ary GRV (3.2''); ARQ tightness (3.3); optimal-infomax Battleship column (8); repetition Λ (7); Chernoff duality (4.1) | `results/e7.log` |

Caveats:
* The computed D\* curves are upper bounds, since depth is capped at L.
* The converse checks in E2 use the same cap (L = kn), which every hard-budget strategy
  satisfies, so they are exact checks.

---------------------------------------------------------------------------------------------

## 11. Prior-art map and honest novelty (revised after the 28 Dec 2026 literature audit)

All entries below were checked by web search (title/venue/abstract) on 28 Dec 2026.

| topic | closest prior work | relation |
|---|---|---|
| **same local model, sparse regime** | Malloy–Nowak, "On the limits of sequential testing in high dimensions" (Asilomar 2011, arXiv:1105.4540) and "Sequential testing for sparse recovery" (IEEE TIT 60, 2014, arXiv:1212.1801): *coordinate-wise* sequential sampling of n components with an average budget per component; reliable support recovery iff the average budget exceeds log s / D(P_0‖P_1); non-sequential needs log n / D(P_1‖P_0); SPRTs achieve | **The closest prior work.** Their setting is our local model with binary components, a sparsity prior varying with n and exact recovery. It contains Prop. 4(b) in spirit (budget per component must grow) and the adaptive-vs-non-adaptive gap of Prop. 5 at the level of log s vs log n. Not covered there: fixed-prior per-letter distortion, the single-letter D\*(k), and the encoder comparison |
| adaptive coordinate-wise sensing | Haupt–Castro–Nowak, distilled sensing (IEEE TIT 2011); Castro, adaptive sensing lower bounds (Bernoulli 2014); Arias-Castro–Candès–Davenport (IEEE TIT 2013) for global linear measurements | "adaptivity matters with local measurements, little with global ones" is already visible here; our Prop. 5/6 restate it for fixed priors |
| decomposition across i.i.d. subproblems | weakly coupled DPs: Whittle 1988; Hawkins 2003 (MIT thesis); Adelman–Mersereau (Oper. Res. 2008); Brown–Smith (Mgmt. Sci. 2020); Gast–Gaujal–Yan (Math. Oper. Res., arXiv:2106.10067); many-alternative Bayesian sampling: Xie–Frazier (Oper. Res. 2013); sequential multiple testing across streams: Song–Fellouris (arXiv:1603.02791) | Thm 1(a)(b) = weak duality + asymptotic tightness of the Lagrangian relaxation. **Not new.** The simulation proof is a second proof (useful for §3) |
| single-component problem, exponents | Wald 1945; Chernoff 1952, 1959 (incl. the c ln(1/c) Bayes-risk asymptotics); Kiefer–Sacks 1963; Naghshvar–Javidi (Ann. Stat. 2013); Nitinawarat–Atia–Veeravalli, controlled sensing (IEEE TAC 2013); Li–Liu, ranking experiments under sequential sampling with an expected-sample budget (arXiv:2608.19897, 2026; directed-KL dominance) | D\*(k) is their value function under an expected budget. Thm 4.1 is the expected-budget dual of Chernoff's asymptotics; we give a self-contained converse. Li–Liu's KL-dominance order is the experiment-comparison counterpart of our harmonic-mean exponent |
| strong converse vs expected budget | Polyanskiy–Poor–Verdú, "Feedback in the non-asymptotic regime" (IEEE TIT 2011): VLF codes with average length have ε-capacity C/(1−ε) | the coding analogue of Thm 1(d); motivates C5 |
| cooperative benchmark | Shannon separation; Shannon 1956; Massey 1990; Burnashev 1976 | known |
| uncoded optimality | Gastpar–Rimoldi–Vetterli (IEEE TIT 2003); Gastpar (IEEE TIT 2008, Gaussian sensor network); Bansal–Başar (Automatica 1989) | **New (as far as we found):** the sequential/adaptive version, the drift term, isolated equality points (Prop. 3.2'), the pure-garbling erasure case |
| sensing without an encoder | Rachlin–Negi–Khosla, "The sensing capacity of sensor networks" (IEEE TIT 2011): non-adaptive sensors with fixed local connections, environment "encoded" by the sensor configuration | closest to our b-local open problem (C2), non-adaptive, no single-letter D\*; we cite it as the non-adaptive b-local precedent |
| costly observation / remote estimation | Imer–Başar, estimation with a hard budget of measurements (IJSCC 2010); Lipsa–Martins (IEEE TAC 2011); Nayyar–Başar–Teneketzis–Veeravalli (IEEE TAC 2013); search theory: Stone 1975 | single process, sensor-side (encoder-like) decisions or search for one target; no encoder-vs-no-encoder comparison |
| global questions | noisy 20 questions: Horstein 1963; Jedynak–Frazier–Sznitman (J. Appl. Prob. 2012); posterior matching: Shayevitz–Feder (IEEE TIT 2011) | universal menus ⇒ no price (known ingredients) |
| region questions | group testing: Ungar 1960; Aldridge, "Rates of adaptive group testing in the linear regime" (ISIT 2019: > 0.9 bits/test zero-error, > 0.95 small-error, for < ½ defective); Aldridge, "Individual testing is optimal for nonadaptive group testing in the linear regime" (IEEE TIT 2019); Aldridge–Johnson–Scarlett survey 2019 | intermediate locality; known; numbers in §6(b) verified against the abstracts |
| goal-dependence of experiments | Blackwell 1951/1953; DeGroot (Ann. Math. Stat. 1962); Howard (IEEE TSSC 1966); Golovin–Krause (JAIR 2011); Raginsky–Rakhlin (NeurIPS 2011, active-learning lower bounds) | Prop. 8(iii) is a restatement; new are the separation framing and numbers |
| control with rate limits | Nair–Evans (SICON 2004); Tatikonda–Mitter (IEEE TAC 2004); Sahai–Mitter (IEEE TIT 2006) | encoder at the plant. **Open:** a data-rate theorem for an uncooperative plant observed through agent-chosen local sensors |
| information acquisition | Liang–Mu–Syrgkanis (Econometrica 2022); Sims 2003; Permuter–Weissman, side-information vending machine (IEEE TIT 2011); Arumugam–Van Roy (ICML 2021) | cost-of-information models without the encoder comparison |
| one-shot vs rate | P1 (C_∞), Sibson/Arimoto α-family; Arimoto 1973 | Prop. 7 is a short consequence |

"Uncoded sensing" as a term: no prior use in our sense was found (the phrase appears only for
uncoded *transmission* of sensor data, e.g. arXiv:2001.09594). We avoid it anyway and speak of
"no encoder" / "indifferent world".

**What is genuinely new (revised, honest):**
1. Posing the *no-encoder* source-over-channel problem with agent-chosen local experiments and
   comparing it with the encoder benchmark: D\*(k) vs D_π(kC). The ingredients of Theorem 1 are
   classical (Lagrangian relaxation; Malloy–Nowak have the local model in the sparse regime);
   the strong converse via the Lagrangian supermartingale and the use of the simulation to
   transfer single-letter information bounds appear new.
2. The anatomy kC − R_π(D) = drift + garble + mismatch (Theorem 3) and its consequences: strict
   gap from the first step (Cor. 3.1); GRV points isolated under (G1)–(G3), with binary and
   M-ary instances (Prop. 3.2', 3.2, 3.2''); erasures: ARQ optimal at the lossless point but the
   whole lossy slack is garbling (Prop. 3.3). This is the part with no close precedent.
3. Quantitative facts that are new as stated but close to known phenomena: adaptivity is
   useless below one look and strictly useful above it for BSC cells (Prop. 5; cf. distilled
   sensing / Malloy–Nowak); zero reliable identification rate for noisy local probes even under
   an expected budget (Prop. 4(b'); cf. Malloy–Nowak's lower bound).
4. Demoted: "failure of separation / infomax" (Blackwell–DeGroot); exponents (Chernoff); the
   every-n converse (weak duality).

What reduces to known results: the coop benchmark; exponents (Wald/Chernoff/Kiefer–Sacks/NJ);
the universal-menu case; group-testing numbers; the OR decomposition; Prop. 7(a) (P1).

**Literature items formerly "not yet checked" — now checked:**
* remote estimation / costly observations (Lipsa–Martins 2011; Nayyar et al. 2013; Imer–Başar
  2010): different problem (single process; sensor-side decisions); no overlap with the claims.
* search theory (Stone 1975): single target, detection functions; related in spirit to region
  questions, no overlap with D\*(k).
* "uncoded sensing": not used in the literature in our sense.
* new and important: Malloy–Nowak 2011/2014 (closest), Rachlin–Negi–Khosla 2011, Xie–Frazier
  2013, PPV 2011, Li–Liu 2026, DeGroot 1962. Still to read in full before submission:
  Malloy–Nowak's exact assumptions (do they cover linear sparsity s = πn?), and Song–Fellouris.

---------------------------------------------------------------------------------------------

## 12. Proof gaps and open problems

* Complete as written (paper-appendix level): Lemma 0, Thm 1(a)–(d), Cor 1.1–1.2, Thm 2, Thm 3,
  Cor 3.1, Props 3.2', 3.2, 3.2'', 3.3, Prop 4(a)(b)(b'), Thm 4.1(a)(b), Prop 5(i)(ii),
  Prop 6(a), Prop 7 (as corrected), Prop 8(iii) (log-loss identity + examples). Measure-theoretic
  routine for unbounded N is indicated (truncate at L, monotone limits).
* Thm 4.1(c): relies on Chernoff/NJ achievability (cited, not reproved).
* Conjectures: C2 (b-local menus, multi-letter limit), C3 (classification of equality cases),
  C4 (interleaved tasks), C5 (ε-excess distortion under expected budget = D\*(k/(1−ε))).
* The product-goal success exponent above threshold (uncooperative Arimoto exponent); the sharp
  one-shot constant for adaptive local strategies with k > 1 (Prop. 7(a)).
* Non-i.i.d. worlds (Battleship cells within a board are not i.i.d.; we use i.i.d. boards).

---------------------------------------------------------------------------------------------

## 13. Lean formalisation (`lean/MTI/MTI/Coding.lean`, no sorry, no native_decide)

Builds with `lake build` (imported from `MTI.lean`); only the standard axioms
(propext, Classical.choice, Quot.sound). Theorem names are listed in `HANDOFF_lean.md`.

| result | Lean | scope |
|---|---|---|
| Thm 1(a), Lagrangian form | `lagrangian_converse` (+ `sim_dist`, `sim_cost`, `sim_WF`, `sum_resample`) | finite Θ, Y, finite menu, finite-horizon local trees, product prior, every n, every λ |
| Thm 1(a), convexity step | `converse_convexity` | abstract convex antitone D\* |
| Thm 1(d) | `expected_budget_counterexample` (+ `noiseless_cell_lagrangian`, `shootAll`) | fair bits, noiseless shots, every n |
| Thm 3 identity | `price_split`, `zero_price_iff` | algebra only (MI chain rule over trees not formalised) |
| Prop 3.2 / 3.2'' garbling | `grv_garbling_strict`, `qary_grv_garbling_strict`, `qaryEntropy_max` | step 4 of Prop 3.2' |
| Prop 3.3 | `erasure_converse`, `erasure_repeat_cost`, `erasure_repeat_dist`, `erasure_repeat_tight` | all finite strategies with private coins |
| Prop 5(i) | `bsc_risk_step`, `bsc_risk_chord`, `bsc_weight_bound`, `bsc_potential`, `bsc_chord_lower_bound` | all finite strategies with private coins |

Not formalised: Lemma 0 (duality), Thm 1(b)(c), Thm 2 (MI chain rule over trees), Prop 4,
Thm 4.1, Prop 3.2' steps 1–3 (need the MI chain rule). Next candidate: the MI chain rule over
`Strat` trees (I(θ;H) = Σ_nodes P(node) I(post; P_e) ≤ C·E N), the Shannon analogue of P1's
`revelation_tree_le`.

---------------------------------------------------------------------------------------------

## 14. Adversarial review log (28 Dec 2026)

Errors and gaps found while re-deriving every "proved" claim as a skeptical referee:

1. **Lemma 0, continuity at 0:** only the upper bound was shown. Added D\*(m) ≥ (1−m)D_max
   ({N = 0} is coin-measurable). Minor.
2. **Thm 1(b):** k = 0 and integrality of kn not handled. Fixed. Minor.
3. **Thm 1 novelty:** the every-n converse is Lagrangian weak duality (known). Claim withdrawn;
   the remark now says so. **Changes novelty.**
4. **Cor 1.2:** worded as "asymptotically optimal strategies run independent tests" (a claim
   about all optimal strategies). Reworded as existence. Added the pooling split
   δ_k ≥ conv δ(k) = D_na(k) ≥ D\*(k).
5. **Thm 3, Π(k):** "Π = inf of total slack over optimal sequences" is false where D\* is flat.
   Fixed definition and statement.
6. **Prop 3.2 proof:** the step "restrict to N ∈ {0,1}" was unjustified. Replaced by drift →
   P(N ≥ 2) → 0 → truncation → direct distortion bound; generalised to Prop 3.2' (G1–G3) with
   a range caveat (k ≤ R(D_min)/C unless D\* > D_min everywhere). The M-ary sketch is now a full
   proof (Prop 3.2''), with the uniqueness of the capacity-achieving input made explicit.
7. **Prop 3.3:** "all of the gap is garbling" holds only for the optimal strategy with uniform
   random guessing; a fixed default guess has positive mismatch. Every optimal strategy has
   zero drift (proved). Statement corrected.
8. **Prop 4:** the coop comparison "P(correct) → 1 iff H(π) < kC" is wrong at equality;
   fixed. Added (b'): zero identification rate also under an expected budget.
9. **Exponent sketch:** completed (Thm 4.1(a), SPRT + Wald + data-processing converse); the
   converse proves conjecture C1's upper half in full generality; achievability for menus is
   Chernoff/NJ. The result is the dual of Chernoff 1959's c ln(1/c) asymptotics, so not new.
10. **Prop 5:** was labelled "proved for the examples" but rested on DP numerics. Both halves
    now proved for all p (i: potential argument, Lean; ii: curtailment + strict monotonicity).
11. **Prop 7(a):** "the ceiling is attained for identification" is false for k > 1 in the local
    model (repetition channel). Corrected; 7(c) price needed the cap min(Λ^k, M).
12. **Prop 8(iii):** "infomax optimal *exactly/iff* log-loss" overclaimed; the Battleship
    "infomax" column was greedy infomax. Exact log-loss-optimal exploration computed [E7-F]:
    0.377 / 0.336 / 0.407, worse than greedy. Prior art: Blackwell, DeGroot. **Changes
    novelty.**
13. **Literature:** Malloy–Nowak (2011, 2014) study coordinate-wise sequential sampling with an
    average per-component budget, i.e. our local model in a sparse regime. **Changes novelty**
    of Props 4(b) and 5 (now "close to known") and of Thm 1's framing.

Checked and found correct as written: Lemma 1; Thm 1(a) simulation (now in Lean); Thm 1(c)
(Azuma for submartingales with predictable ranges of width 2(d_max+λ) gives exactly the stated
exponent; conditional Hoeffding step valid by Lemma 1); Thm 1(d) (Lean); Thm 2 (chain rule with
the coin in H_0, optional stopping, monotone limit); Thm 3 identity and ⇔ (continuity of R_π at
D_min via convexity + lower semicontinuity); Cor 3.1 ({N ≥ 1} is coin-measurable, so the
D_min bound on it is valid); Battleship density example; Prop 6(a); log-loss identity.
New numerical checks: `scripts/e7_adversarial.py` → `results/e7.log` (all PASS).

---------------------------------------------------------------------------------------------

## 15. Status table

| result | status |
|---|---|
| Lemma 0 (properties, duality) | proved |
| Lemma 1 (product posterior) | proved |
| Thm 1(a) exact-n converse | **proved+Lean** (Lagrangian form + convexity step; Fenchel duality on paper) |
| Thm 1(b) achievability (pooled budget) | proved |
| Thm 1(c) strong converse, hard budget | proved |
| Thm 1(d) expected-budget counterexample | **proved+Lean** |
| Cor 1.1, 1.2 (gain form; pooling) | proved |
| Thm 2 D\*(k) ≥ D_π(kC) | proved |
| Thm 3 three-term split, equality criterion | proved (identity in Lean, trivial) |
| Cor 3.1 strict gap from first step | proved |
| Prop 3.2' GRV isolation (general) | proved (step 4 in Lean) |
| Prop 3.2 binary GRV isolated | proved (garbling strictness in Lean) |
| Prop 3.2'' M-ary GRV isolated | proved (garbling strictness in Lean) — was sketch |
| Prop 3.3 erasure: formula, ARQ tight, pure garbling (symmetrised) | **proved+Lean** (formula, tightness); rest proved |
| Prop 4(a)(b)(b') no reliable rate for noisy local probes | proved |
| Thm 4.1(a) binary exponent (any prior, one experiment) | proved — was sketch / conjecture C1 |
| Thm 4.1(b) M-ary/menu exponent converse | proved |
| Thm 4.1(c) M-ary/menu achievability | known (Chernoff 1959; Naghshvar–Javidi 2013) |
| Prop 5(i) BSC: adaptive = non-adaptive for k ≤ 1 | **proved+Lean** |
| Prop 5(ii) BSC: adaptive strictly better for all k > 1 | proved — was numerical |
| Prop 6(a) universal menus | proved (known ingredients) |
| Prop 6(b) group tests | known |
| Prop 7 R vs I (as corrected) | proved |
| Prop 8(iii) goal-dependent exploration | proved (restatement of Blackwell/DeGroot + numbers) |
| C2 b-local, C3 equality cases, C4 interleaving, C5 ε-excess under expected budget | conjecture |
