# P4 theory notes: the price of computation

> **Round-1 revision notes (authoritative over the text below where they differ).**
> (1) The Lipschitz log(k+1) bound holds for priors supported on the bump (needle) family only; for general Lipschitz
> priors one exact evaluation can reveal log N bits (f_j = −L|x−c_j|, call at 0). See paper Remark `rem:lipcounter`.
> (2) The diagnostic (§5) now uses a margin ε in both the ceiling and effort tests: C1a non-inferiority (rejection ⇒
> information-limited), C1b below-ceiling-by-more-than-ε (rejection ⇒ computation-limited), otherwise *unresolved*;
> C2 effort gain > ε; C3 conversion. Power: `scripts/diagnostic_power.py` (full confusion matrices).
> (3) The 5×5 Battleship posterior-sample example has exact Γ*_k = 1.22 bits (DP); every sample budget is
> computation-limited (acquisition gap 0.51 bits for the exact greedy agent).
> (4) Prediction corollary of Raz = Garg–Raz–Tal 2018 §4.4 (weak learning); Blackwell example illustrates Xu et al.
> 2020; m-ary count = Rakhlin–Sridharan–Tewari; adaptive deterministic leakage by blocks = Köpf–Basin 2007.
> (5) Tight instance of the irreducible-experiment / exchange-rate counts: erasure experiments
> (`scripts/noisy_irreducible.py`).


Status: research notes, 28 Dec 2026. Builds on P1 (`papers/p1_theory`, final): its model
("The Agent–World System"), one-shot bounds, the section "Pricing Computation: an Open Problem"
and supplement S7 (P vs NP essay); ROADMAP.md §2.3. Labels, as in `papers/p4_theory/THEORY_P4.md`:
**[proved+Lean]** (proof here, finite core machine-checked in `lean/MTI/MTI/Compute.lean`),
**[proved]** (full proof here), **[proved, sketch]** (complete argument, routine steps only
indicated), **[known]** (restatement with attribution), **[numerical]**, **[conjecture]**.
Scripts: `scripts/` (run from that directory with `/home/stelios/repos/mti/.venv/bin/python`;
each prints PASS/FAIL), raw outputs: `results/*.json`. All logs base 2 unless stated.

---------------------------------------------------------------------------------------------

## 0. Summary

Three priced resources: **real experiments** (P1's channels, revealable information R),
**simulator / oracle calls** (an unknown-but-determined map f: design → performance, e.g. an
XFOIL call), and **internal computation** (circuit size, RAM time, chain-of-thought tokens,
memory).

1. **Simulator-priced control theorem** (Thm 1, [proved; deterministic core proved+Lean]).
   Treat f as part of the world, unknown to the agent in a class F (the IBC / probabilistic
   numerics stance). For every interleaved adaptive strategy with real experiments of revelation
   factors b_v and at most k simulator calls, every goal and every policy,

   **Γ ≤ R_exp + R_sim(k)**,  R_exp = log max_path ∏ b_v,  R_sim(k) = log N_F(k),

   where N_F(k) is the largest number of distinct answer transcripts that k adaptive calls can
   produce over (the support of) F. N_F(k) is a combinatorial invariant of the class:
   **N_F(k) ≤ Σ_{i≤d} C(k,i)(m−1)^i** with d the (multiclass) Littlestone dimension of F and m
   the number of δ-distinguishable output levels (Thm 1.3, the adaptive Sauer–Shelah lemma;
   known in essence from online learning). Hence R_sim(k) ≤ min{k log m, log|F_δ|,
   d log(ek(m−1)/d)}: on a class of finite Littlestone dimension, simulator calls are worth
   O(d log k) worst-case bits in total, not k log m.
2. **Exactness.** Tight for the d-sparse class (Prop 1.4, [proved; numerical]); additive with
   independent experiment/simulator components (Λ multiplies: P1's `revelation_tensor`); and
   the goal-uniform ceiling is attained by identification (P1 Prop. "identification attains R").
3. **IBC in control units** (Cor 1.5, [proved+Lean for the finite core]). For global
   optimisation of L-Lipschitz functions on [0,1]^d to accuracy ε, the needle sub-class gives
   **Γ ≤ log(k+1)** for k calls *even with exact real-valued answers*, i.e. s ≤ (k+1)(2ε/L)^d,
   recovering the classical Θ((L/ε)^d) evaluation lower bound (Nemirovsky–Yudin; Novak). Per
   call, the revealable control is log(k+1)/k → 0 bits.
4. **Resource chain rule** (Thm 2, [proved; two-block form proved+Lean]). Goal-specific:
   **Γ*(m exp, k sim) ≤ min{ Γ*_sim(k) + R_exp(m), Γ*_exp(m) + R_sim(k) }**. Consequences:
   *irreducible experiments* — if the simulator–reality discrepancy leaves the simulator-only
   ceiling Γ*_sim(∞) below the target γ, then at least (γ − Γ*_sim(∞))/r_exp real experiments are
   needed however many simulator calls are made (Cor 2.1); and bounds on the exchange rate
   between calls and experiments (Cor 2.2). On a multi-fidelity toy: one real experiment is
   worth 2 calls, two are worth 4, three cannot be replaced by any number (numerical).
5. **Computation-bounded control Γ\*_T** (§3). Axioms for a computation model (monotone, contains
   constants, closed under hard-wiring, closed under composition); circuits satisfy all,
   chain-of-thought transformers inherit circuits (Li–Liu–Zhou–Ma 2024: T CoT steps simulate
   size-T circuits) and polynomial CoT = P (Merrill–Sabharwal 2024). Properties (Prop 3.1,
   [proved]): monotone in T; Γ\*_T ≤ Γ\* ≤ R; **chain rule Γ\*_T(P₁ then P₂) ≤ Γ\*_T(P₁) + R̄(P₂)**
   (Lean: `chain_value_later`); computational garbling Γ\*_T(K∘P) ≤ Γ\*_{T+c(K)}(P), strict
   failure of Blackwell monotonicity (numerical: two Blackwell-equivalent channels, Γ\*_1 = 1 vs
   0 bits); decomposition log(s_full/s₀) − Γ = information shortfall + computation shortfall +
   agent residual (an identity; Lean).
6. **Unconditional instances** (§4). *Memory* (Raz 2016/2019): in the parity world R ≈ Γ\* ≈ n
   bits, but every streaming agent with ≤ cn² memory (c < 1/20) and ≤ 2^{αn} samples has
   **Γ_id ≤ (1−α)n + O(1)** and, for predicting a fresh label (Γ\* → 1 bit),
   **Γ_pred ≤ log(1 + O(2^{−αn/2})) → 0** (Thm 4.2, [proved] from Raz + a Fourier-sampling lemma
   [proved; numerical]). *Oracle calls*: Cor 1.5 and its C^r version. *Conditional*: P1's
   one-way-function examples restated; oracle-vs-computation exchange rates can be
   super-polynomial (Prop 4.4, conditional).
7. **Diagnostic** (§5). Information-limited vs computation-limited, as three one-sided tests
   (ceiling, effort trend, per-game conversion loss) with a power study (numerical: ≥ 0.95
   correct classification at 400 games per cell) and a Battleship instance where posterior
   samples are the computation (conversion loss 0.82 → 0.01 bits as samples go 1 → exact).
8. **Rates** (§6): bits of control per call / token / second; diminishing returns
   Γ\*_sim(k)/k = O(d log k / k); exchange rates (multi-fidelity).

What is new (honest map in §9): the *framing* of simulator calls and computation in P1's
units, the interleaved theorem with two resource types and the goal-specific resource chain
rule, the irreducible-experiment corollary, the hard-wiring chain rule for Γ\*_T, the
prediction-goal corollary of Raz in control units, and the diagnostic. The adaptive
Sauer–Shelah count, the IBC lower bounds, Raz's theorem and the CoT expressivity results are
known and only restated.

---------------------------------------------------------------------------------------------

## 1. Model and the simulator-priced control theorem

**Setup.** P1's agent–world system (Θ, π, A, S, P, Q); success s, blind value s₀, revealable
information R(P) = log Λ(P), control Γ = log(s/s₀), attainable control Γ\* (P1, Sec. "The Agent–World System").

**Simulator-as-world convention.** A simulator is a map f: X → Y (design → performance), fully
determined but unknown to the agent. We put f into the world: ω = (θ, f) with a joint
reference prior π on Θ × F, where F is the class of maps the agent cannot rule out. A call at
x returns f(x) at accuracy δ, modelled either as a deterministic quantiser q_δ(f(x)) (m levels)
or as a noise channel y ~ K(·|f(x)). Real experiments are P1 channels on ω (typically depending
on θ only; correlation of θ and f is allowed). This is exactly the stance of information-based
complexity (the algorithm knows only f ∈ F; worst case = adversarial prior) and of
probabilistic numerics (a prior over the unknown output of a computation; Hennig–Osborne–
Girolami 2015, Cockayne et al. 2019). All control is relative to the blind agent that knows
the prior over F but has not called f. (If the agent knows f's code and has unlimited
computation, F is a singleton and calls are worthless; their value is then purely
computational, §3, Remark 3.3.)

**Strategies.** An interleaved strategy τ is a finite tree with experiment nodes (channel P_v,
revelation bound b_v ≥ Λ(P_v)), simulator nodes (design x_v) and leaves; the agent acts on the
transcript. e(τ), k(τ): max numbers of experiments / calls on a root–leaf path.

**Lemma 1.1** (T1, deterministic experience into any type) [known; proved+Lean
`det_experience`]. For any map g: Θ → O and randomized policy Q,
Σ_θ π(θ) Σ_a Q(a|g(θ)) S(θ,a) ≤ |g(Θ)| s₀.
*Proof.* Group worlds by g(θ); within a fibre the policy is fixed, and Σ_{θ∈fibre} π S(θ,a) ≤ s₀. ∎

**Definition 1.2** (adaptive information cardinality). For W ⊆ supp π and k ≥ 0,
N(W, k) = max over simulator-only trees of depth ≤ k of the number of distinct transcripts
{run(τ, ω): ω ∈ W}. N_F(k) := N(supp π, k), **R_sim(k) := log N_F(k)**. N is monotone in W
and in k, N(W,0) = 1 (W ≠ ∅), N(W,k) ≤ min(m^k, |W/∼_δ|).
The (multiclass) Littlestone dimension of F (Littlestone 1988; Daniely et al. 2015):
Ldim(∅) = −1; for d ≥ 0, Ldim(F) ≤ d iff for every x at most one output class
F_x^y = {f ∈ F: q_δ(f(x)) = y} has Ldim ≥ d (Ldim(F) ≤ 0 iff all f ∈ F agree on X). Binary case
(Lean `LdimLe`): Ldim(F) ≤ d+1 iff for every x one of F_x^0, F_x^1 has Ldim ≤ d.

**Theorem 1.3** (transcript count; adaptive Sauer–Shelah) [known in essence; proved; binary case
proved+Lean `card_image_run_le`]. If Ldim(F) ≤ d and calls have m output levels,
N_F(k) ≤ g_m(k,d) := Σ_{i≤d} C(k,i)(m−1)^i. More generally, for interleaved trees with
deterministic experiments with outcomes in E,
#transcripts ≤ |E|^{e(τ)} · g_2(k(τ), d) (Lean, binary calls).
*Proof.* Induction on the tree. Leaf: 1 ≤ g. Simulator node at x: the transcripts split by the
answer y; by definition of Ldim at most one class F_x^y keeps dimension d, the other m−1 have
dimension ≤ d−1, so #≤ g(k−1,d) + (m−1)g(k−1,d−1) = g(k,d) (Pascal). If d = 0 all f agree, one
class is nonempty: # ≤ g(k−1,0) = 1. Experiment node: Σ_e over ≤|E| children, each bounded by
the induction hypothesis on a subset (Ldim is monotone). ∎
*Known:* Ben-David–Pál–Shalev-Shwartz (COLT 2009, Lemma 12) construct Σ_{i≤Ldim} C(T,i) experts
that reproduce every h ∈ H on every instance sequence; applied to the sequence generated by an
adaptive query tree this gives the binary bound. The count is the online analogue of
Sauer–Shelah. We claim no novelty for Thm 1.3.

**Theorem 1** (simulator-priced control) [proved; deterministic experiments + binary calls:
proved+Lean `sim_priced_control`]. For every interleaved strategy τ with experiment bounds b_v
and at most k calls on every path, every goal S ≥ 0 and every policy,

  s ≤ B_exp(τ) · N_F(k) · s₀,  B_exp(τ) = max_path ∏_{exp nodes} b_v,

i.e. Γ ≤ R_exp + R_sim(k) with R_exp = log B_exp ≤ e(τ) log max b_v, and
R_sim(k) ≤ log g_m(k, Ldim F) ≤ min{k log m, log|F_δ|, d log(e k (m−1)/d)} (last for k ≥ d).
Noisy calls are experiment nodes with b_v = Λ(call) (Prop 1.6).
*Proof.* Write Λ_W(τ) = Σ_leaves max_{ω∈W} pp_ℓ(ω) (pp = path probability; = #reached leaves for
deterministic trees). Claim: Λ_W(τ) ≤ B_exp(τ) N(W, k(τ)). Leaf: 1 ≤ 1·1. Simulator node at x:
the answer is a deterministic function of ω, so leaves under answer y can only be reached from
W_y = {ω ∈ W: q_δ(f(x)) = y} and Λ_W(τ) = Σ_y Λ_{W_y}(τ_y) ≤ max_y B(τ_y) Σ_y N(W_y, k−1) ≤
B(τ) N(W,k) (query x first, then the best subtrees). Experiment node with channel P:
Λ_W(τ) ≤ Σ_o max_ω P(o|ω) · Λ_W(τ_o) ≤ Λ(P) max_o B(τ_o) N(W,k). Then T1 (P1's experience theorem) applied
to the transcript channel gives s ≤ Λ_W s₀ with W = supp π (P1: restriction to the support). ∎

**Proposition 1.4** (exactness) [proved; (c),(d) numerical check `littlestone.py`].
(a) For every strategy τ, max over goals and priors with the same support of s\*/s₀ equals
Λ(transcript channel) (P1 Prop. "identification attains revealable information"): the bound is
exact for the adversarial goal. (b) If θ and f are independent under π, experiments depend on θ
only and the strategy is a product (experiments not adapted to answers and vice versa), Λ
multiplies (P1 Lean `revelation_tensor`), so R = R_exp + R_sim exactly. (c) The d-sparse class
F = {1_A: A ⊆ [k], |A| ≤ d} on k points has Ldim d and N_F(k) = g_2(k,d) (query all points;
checked for (k,d) ∈ {(4,1),(5,2),(6,2),(6,3),(7,2)}). (d) Needle class (d = 1): sequential search
reaches k+1 transcripts and s\* = (k+1)/N exactly (checked N = 6, 9, all k < N).
On 300 random binary and 200 random ternary classes, N_F(k) ≤ g_m(k,d) held in all 2,300
checks (`results/littlestone.json`).
*Not exact in general:* the product-of-path-bounds step loses when different worlds maximise
different factors (P1: subadditivity), and Ldim can be far above log N_F(k) for small k.

**Corollary 1.5** (IBC lower bounds in control units) [proved; finite core proved+Lean
`needle_control`]. Let F_L be the L-Lipschitz functions on [0,1]^d (sup-norm), and the goal
"output x with f(x) ≥ sup f − ε". For a cell side h > 2ε/L with 1/h ∈ ℕ, the N = h^{−d} bump
functions f_j(x) = max(0, Lh/2 − L‖x − c_j‖_∞) are in F_L; a point is ε-optimal for f_j only
inside the open cell j, so s₀ = 1/N under the uniform prior on bumps. A call at x returns 0
unless x lies in cell j, in which case the value identifies j: this is a needle query (Ldim 1)
for every accuracy δ ≥ 0. Hence for every adaptive algorithm with k calls, randomized or not,
s ≤ (k+1)/N, Γ ≤ log(k+1), and success s needs k ≥ s·⌊L/(2ε)⌋^d − 1 calls (approximately).
For C^r classes the same construction with bumps of height ∝ L h^r gives N ≍ (L/ε)^{d/r}.
*Known:* the Θ((L/ε)^d) worst-case complexity of Lipschitz global optimisation
(Nemirovsky–Yudin 1983; Novak 1988, LNM 1349; cf. Traub–Wasilkowski–Woźniakowski 1988) — the
lower bound is the same bump argument. *New:* the statement in P1's units, valid for every goal
(not only ε-optimisation) and every prior supported on the bumps, and the observation that the
revealable control of k exact real-valued evaluations is log(k+1) bits.

**Proposition 1.6** (noisy calls) [proved; numerical `noise_lambda.py`]. If f(x) ranges over
[0, B] as f ranges over F and the call returns f(x) + e: uniform e on [−δ, δ] gives
Λ = 1 + B/(2δ); Gaussian e ~ N(0, σ²) gives Λ = 1 + B/(σ√(2π)). (For y ∈ [0,B] the maximising
mean is μ = y; outside, the nearer end-point; integrate.) A deterministic quantiser with cells
of width 2δ has Λ = #cells met ≤ ⌈B/(2δ)⌉ + 1. Numerical integration matches to < 1e−3
(9 (B, δ) pairs). An unbounded range (Gaussian-process prior) gives Λ = ∞: worst-case bits are
then useless and the Shannon side takes over (§1.7).

### 1.7 Relation to IBC, probabilistic numerics, Bayesian optimisation (what is known)

* **IBC** (Traub–Wasilkowski–Woźniakowski 1988; Novak–Woźniakowski, *Tractability* vol. I,
  2008): the *cardinality of information* needed for error ε, in the worst, average and
  randomized settings; lower bounds by fooling functions. R_sim(k) is the logarithm of the
  number of distinguishable information values; Thm 1 converts any IBC fooling set (a needle
  class) into a control bound for every goal. Adaption helps little for linear problems in the
  worst case (classical, see TWW 1988); in Thm 1 adaption is allowed and costs nothing extra.
* **Probabilistic numerics** (Hennig–Osborne–Girolami 2015; Cockayne–Oates–Sullivan–Girolami,
  SIAM Rev. 61(4) 2019): numerical methods as Bayesian inference over the unknown output of a
  computation. Our convention is the same prior-over-F stance; what P1 adds is the goal-uniform
  worst-case currency R and the control units.
* **Bayesian optimisation.** Srinivas–Krause–Kakade–Seeger (ICML 2010) bound GP-UCB regret by the
  maximal information gain γ_k = max I(f; y_{1:k}) (Shannon bits; for GPs adaptivity does not
  increase it since posterior variances do not depend on observed values). With P1's Fano-type
  proposition, kl(s‖s₀) ≤ I(f; transcript) ≤ γ_k: the Shannon analogue of Thm 1 (average case,
  valid for unbounded GP priors where Λ = ∞). Scarlett–Bogunovic–Cevher (COLT 2017) prove
  algorithm-independent regret lower bounds for RKHS-bounded f with noise (SE: simple regret ε
  needs T = Ω(ε^{−2}(log 1/ε)^{d/2}); Matérn-ν: Ω(ε^{−(2+d/ν)})) with needle-type function
  classes; Cor 1.5 is the noiseless worst-case-bits version of the same construction.

---------------------------------------------------------------------------------------------

## 2. The resource chain rule and exchange rates

Let s\*(m,k) be the best success with at most m experiments and k calls on any path (any
interleaving), s\*_exp(m) = s\*(m,0), s\*_sim(k) = s\*(0,k); Γ\* accordingly.

**Theorem 2** (resource chain rule) [proved; two-block form proved+Lean `chain_value_later`,
`chain_value_earlier`, `chain_bayes_later`; numerical `sim_priced.py`].
(i) s\*(m,k) ≤ Λ̄_exp(m) · s\*_sim(k), with Λ̄_exp(m) = max_τ B_exp(τ) (path bound);
(ii) for deterministic calls, s\*(m,k) ≤ N_F(k) · s\*_exp(m).
Equivalently Γ\*(m,k) ≤ min{Γ\*_sim(k) + R_exp(m), Γ\*_exp(m) + R_sim(k)}.
*Proof.* Let V(π', τ) be the unnormalised Bayes value of strategy τ under a sub-prior π' ≤ π and
V_sim(π', k) the best simulator-only value; V_sim is monotone (π' ≤ π'' ⇒ V ≤) and positively
homogeneous. Claim (i): V(π', τ) ≤ B_exp(τ) V_sim(π', k(τ)). Leaf: blind value ≤ V_sim ≤ B·V_sim
(B ≥ 1). Simulator node: V(π',τ) = Σ_y V(π'1_{W_y}, τ_y) ≤ max_y B(τ_y) Σ_y V_sim(π'1_{W_y}, k−1)
≤ B(τ) V_sim(π', k). Experiment node: V(π', τ) = Σ_o V(π' P(o|·), τ_o) ≤ Σ_o B(τ_o)
V_sim(π' P(o|·), k) ≤ Σ_o B(τ_o) max_ω P(o|ω) V_sim(π', k) ≤ Λ(P) max_o B(τ_o) V_sim(π', k).
(ii) is the same induction with the roles swapped: at a simulator node
Σ_y N(W_y, k−1) V_exp(π'1_{W_y}, m) ≤ V_exp(π', m) N(W, k); at an experiment node
Σ_o N(supp π'P_o, k) V_exp(π'P_o, m−1) ≤ N(W,k) V_exp(π', m). ∎
The Lean statements are the two-block case (first block P₁, second block P₂ adapted to the first
outcome): s ≤ Λ̄(P₂)·B₁ and s ≤ Λ(P₁)·B₂ for any bounds B on the single-block problems with the
other block's outcome hard-wired.
*Known?* The non-adaptive two-channel case is a composition bound for multiplicative g-leakage;
we expect it to appear in the QIF literature (Alvim et al., *The Science of QIF*, 2020,
composition chapters) but have not located the exact statement: treat as folklore, ours is the
interleaved, two-resource version.

**Corollary 2.1** (irreducible experiments) [proved]. s\*(m, ∞) ≤ Λ̄_exp(m) s\*_sim(∞). If the
simulator–reality discrepancy leaves Γ\*_sim(∞) < γ, then any strategy reaching attainable
control γ uses at least (γ − Γ\*_sim(∞))/r_exp real experiments on some path (r_exp = log max b_v),
however many simulator calls it makes.

**Corollary 2.2** (exchange-rate bounds) [proved]. Let e(m) = min{k: Γ\*_sim(k) ≥ Γ\*_exp(m)} (calls
that buy the control of m experiments; ∞ if none). Then R_sim(e(m)) ≥ Γ\*_exp(m), i.e.
e(m) ≥ R_sim^{−1}(Γ\*_exp(m)) ≥ Γ\*_exp(m)/log m, and e(m) = ∞ whenever Γ\*_exp(m) > Γ\*_sim(∞).
Symmetrically for experiments needed to replace k calls.

**Numerics** (`sim_priced.py`, PASS). (1) 150 random instances (12 worlds, 3 designs, values in
{0,1,2} plus a ±1 discrepancy, random priors, identification-type or random gains), m, k ≤ 2:
all 1,350 checks of s\* ≤ L_exp L_sim s₀ (Thm 1), of both forms of Thm 2, and of
L(m,k) ≤ L_exp(m) L_sim(k) passed. (2) Stochastic experiments (BSC(0.2) on g(x) mod 2) with
deterministic calls: Thm 2(i) held in all 40×9 checks (ratio ≤ 1, equality at m = 0).
(3) Multi-fidelity toy: 4 designs, f with a unique maximum, g = f + b where b shifts at most one
design by ±2 (the simulator can miss or invent an optimum), 324 worlds, goal "pick a true
argmax", s₀ = 0.318 (ceiling log(1/s₀) = 1.653 bits):

| m \ k | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| 0 | 0.000 | 0.473 | 0.829 | 1.114 | 1.171 |
| 1 | 0.731 | 1.007 | 1.262 | 1.358 | 1.358 |
| 2 | 1.165 | 1.385 | 1.498 | 1.523 | 1.523 |
| 3 | 1.488 | 1.580 | 1.604 | 1.617 | 1.617 |

(Γ\*(m,k) in bits; R_exp(m) = 0, 2.81, 4.95, 6.78; R_sim(k) = 0, 1.58, 3.00, 4.32, 5.17.) The
simulator saturates at Γ\*_sim(∞) = 1.171 bits; one real experiment is matched by 2 calls, two
by 4, and three (1.488 bits) by no number of calls (Cor 2.2). The R-terms are loose here
(goal relevance κ = Γ\*/R is small), as P1 predicts for single goals.

---------------------------------------------------------------------------------------------

## 3. Computation-bounded control Γ\*_T

**Definition 3.0** (computation model). A family (𝒬_T)_{T≥0} of policy classes (policies
O → Δ(A), and, for adaptive tasks, strategies) with
(M1) monotone: 𝒬_T ⊆ 𝒬_{T'} for T ≤ T';
(M2) constants: every constant action is in 𝒬_{T₀};
(M3) hard-wiring: if Q ∈ 𝒬_T reads (o₁, o₂), then Q(·, o₂) ∈ 𝒬_T for each fixed o₂;
(M4) composition: if K: O → O' is computable at cost c(K) and Q ∈ 𝒬_T on O', then Q∘K ∈
𝒬_{T+c(K)} on O.
s\*_T = sup_{Q∈𝒬_T} s(P,Q), Γ\*_T = log(s\*_T/s₀) (P1's Def. "resource-bounded attainable control" is the circuit instance).

*Models.* (a) Boolean circuits of size T (non-uniform): M1–M4 hold (M3 by constant
propagation, M4 by wiring, c(K) = circuit size of K, M2 with T₀ = O(log|A|)). (b) Uniform
algorithms (RAM time T, the instance given as input): M1, M2, M4 hold; M3 fails in general
(hard-wiring needs program length) — this is P1's distinction between using the observation
and optimising under the prior. (c) Decoder-only transformers with T chain-of-thought steps:
with constant depth, constant precision and O(log n) embedding size they compute every function
computable by Boolean circuits of size T (Li–Liu–Zhou–Ma, ICLR 2024), so
Γ\*^{CoT}_T ≥ Γ\*^{circ}_T for the matched encoding; with polynomially many steps and generalized
pre-norm they recognise exactly P (Merrill–Sabharwal, ICLR 2024), so polynomial-token CoT
control equals uniform polynomial-time control. Logarithmic steps add little; linear steps add
the regular languages and stay within context-sensitive languages (Merrill–Sabharwal). A budget
of thinking tokens is therefore a budget T in a model satisfying M1, M2, M4; M3 holds if the
hard-wired value is placed in the prompt (non-uniform advice).
(d) Memory-M streaming algorithms (§4.1).

**Proposition 3.1** (basic properties) [proved; (iv),(vi) proved+Lean].
(i) s\*_T is nondecreasing in T (M1).
(ii) s\*_T ≤ s\* ≤ Λ(P) s₀, so Γ\*_T ≤ Γ\* ≤ R (P1 Thm "attainable control").
(iii) Γ\*_T ≥ 0 for T ≥ T₀ and stochastic P (M2).
(iv) Chain rule with experiments: Γ\*_T(P₁ then P₂) ≤ Γ\*_T(P₁) + R̄(P₂), R̄(P₂) = log Σ_{o₂}
max_{θ,o₁} P₂(o₂|θ,o₁) (= R(P₂) if P₂ is not adapted). Proof: Lean `chain_value_later` with
B₁ = s\*_T(P₁), the hypothesis supplied by M3. Thinking cannot buy more than computation buys
on the first block, plus what the extra experiment can reveal.
(v) Computational garbling: Γ\*_T(K∘P) ≤ Γ\*_{T+c(K)}(P) (M4). The converse fails: Blackwell-
equivalent channels can have different Γ\*_T. Numerical (`circuit_budget.py`, De Morgan
formulas, size = number of literal leaves, 3-bit observation, uniform x, goal b = x₁):
o = x gives Γ\*_1 = 1 bit; o = (x₁⊕x₂⊕x₃, x₂, x₃) — injective, so Blackwell-equivalent with the
same Γ\* = 1 and R = 3 — gives Γ\*_T = 0, 0, 0.32, 0.32, 0.585, 0.585, 0.585, 0.807, 0.807, 1 for
T = 1…10 (the minimum De Morgan formula size of 3-bit parity is 10; Khrapchenko's bound is 9).
Cryptographic version: P1 Example "inversion goal" (o = f(x) vs o = x for a one-way permutation).
(vi) Decomposition: if the agent's policy lies in 𝒬_T and 0 < s,
log(s_full/s₀) − Γ = log(s_full/s\*) [information shortfall] + (Γ\* − Γ\*_T) [computation
shortfall] + (Γ\*_T − Γ) [agent residual], each ≥ 0, s_full = Σ_θ π(θ) max_a S(θ,a). An identity
(Lean `control_decomposition`); with an experiment budget K the information term splits further
into P1's acquisition and conversion losses.

*Numerical illustration of (i)–(iii)* (`circuit_budget.py`): clean parity (o = x, b = parity):
Γ\*_T rises 0 → 1 bit, saturating at T = 10 = formula size (computation-limited below);
noisy parity (each bit flipped w.p. 0.1): saturates at Γ\* = 0.596 bit < 1 at T = 10
(information-limited above); noisy majority: saturates at 0.789 bit already at T = 5.

**Remark 3.2** (what Γ\*_T does not price; non-uniformity). Under M3 an answer that does not
depend on the observation can be hard-wired. Hence in circuit models a *known* simulator called
non-adaptively is worthless (its answers are constants) and adaptive calls to a known f are
bounded by R̄ of the call block, by (iv). Pricing simulators as computation needs uniform models
(P1's "price of optimising under the prior").

**Proposition 3.3** (calls priced in computation) [proved]. In a uniform model with M4, if f is
computable at cost c_f per evaluation, an agent with budget T and k calls is emulated by one with
budget T + k c_f and no calls: Γ\*^u_{T+kc_f}(0 calls) ≥ Γ\*^u_T(k calls). The exchange rate
calls → steps is at most c_f. Conditionally it can be super-polynomial (Prop 4.4).

---------------------------------------------------------------------------------------------

## 4. Unconditional and conditional instances

### 4.1 Memory: the parity world (Raz)

World x uniform on {0,1}^n; experience: a stream of m samples (a_t, ⟨a_t, x⟩), a_t uniform.

**Fact 4.0** (information is plentiful) [proved; numerical `parity_memory.py`]. Given A, labels
are deterministic and take 2^{rank A} values, so Λ(P_m) = E_A 2^{rank A} and
R = log E 2^{rank A} → n (n = 12: R = 11.29, 11.82, 11.99 bits at m = 12, 14, 18). Identification
attains it (uniform prior): Γ\*_id = R. For predicting the label of a fresh a\* revealed at the
end, s₀ = ½ + 2^{−n−1} and s\* = ½ + ½ E 2^{rank A − n}, so Γ\*_pred ≥ log((1 − 2^{−t−1})/(½ + 2^{−n−1}))
→ 1 bit for m = n + t (n = 12: 0.687, 0.912, 0.994 at m = 12, 14, 18). Gaussian elimination with
n² + O(n) bits of memory attains both.

**Theorem 4.1** (Raz 2016; JACM 66(1) 2019, Thm 1) [known]. For every c < 1/20 there is α > 0
such that every algorithm with at most c n² bits of memory that reads m ≤ 2^{αn} samples outputs
x̃ = x with probability O(2^{−αn}). (Stated in the paper for branching programs — non-uniform,
arbitrary output labelling of the final state; Garg–Raz–Tal STOC 2018 extend the method to any
learning matrix with an L2-extractor property, memory Ω(kℓ) or 2^{Ω(r)} samples, even at
success 2^{−Ω(r)}.)

**Definition** (memory-bounded revealable information). For a memory-M streaming agent let
P_M be the channel x ↦ final memory state, and R_M := sup over such agents of R(P_M). Then every
memory-M agent has Γ ≤ R(P_M) ≤ min(M, R) for every goal (T1 + P1 Cor. T1b + data processing).

**Theorem 4.2** (memory binds while information does not) [proved, from Thm 4.1].
For c < 1/20, α as in Thm 4.1, n large, m ≤ 2^{αn} − 1 and every agent with ≤ cn² memory bits:
(a) R(P_M) ≤ (1 − α)n + O(1), hence Γ ≤ (1 − α)n + O(1) for every goal, although R ≈ Γ\*_id ≈ n
and M may be ≫ n;
(b) for the prediction goal, Γ_pred ≤ log(1 + O(2^{−αn/2})) → 0, although Γ\*_pred → 1.
*Proof.* (a) Under the uniform prior the maximum-likelihood decoder of the final state attains
Λ(P_M) 2^{−n} (P1 Prop. "identification attains R"; Lean `ml_attains`); it is an output
labelling of the final state, so Thm 4.1 gives Λ(P_M) 2^{−n} ≤ O(2^{−αn}).
(b) Let g_v(a) ∈ [−1,1] be the agent's (expected ±1) prediction for fresh a in final state v.
Prediction success is ½ + ½ E[ĝ_v(x)] with ĝ_v(x) = E_a g_v(a)(−1)^{⟨a,x⟩}. The *Fourier-sampling
decoder* outputs y with probability ĝ_v(y)² (Σ_y ĝ_v(y)² ≤ 1 by Parseval; leftover mass: output
nothing). It is a randomized output labelling of v, i.e. a mixture of deterministic ones, so by
Thm 4.1 Pr[y = x] = E ĝ_v(x)² ≤ O(2^{−αn}). By Jensen, (E ĝ_v(x))² ≤ E ĝ_v(x)², so the advantage
½E ĝ_v(x) ≤ O(2^{−αn/2}) and s ≤ ½ + O(2^{−αn/2}) ≤ s₀(1 + O(2^{−αn/2})). ∎
**Lemma 4.3** (Fourier sampling, Pr[decoder = x] ≥ (2·adv)²) [proved; numerical: 900 random
garblings and predictors, n = 3, 4, 5, minimum slack ≥ 0].
*Illustration* (not a lower bound): the natural learner "keep the first r independent equations"
(memory ≈ r(n+1) bits) has Γ_id = r bits and Γ_pred = log(1 + 2^{r−n}) ≈ 2^{r−n}/ln 2 until r ≈ n
(n = 24, m = 32: Γ_pred = 5·10^{−6}, 3.5·10^{−4}, 0.022, 0.32, 0.999 bits at r = 6, 12, 18, 22, 24),
the knee at memory ≈ n², where Raz's theorem puts it for all learners up to the constant.
*What is ours:* the statement in control units, (a) as a bound on the revealable information
of the memory state, and (b) — prediction control → 0 — via Lemma 4.3. The ROADMAP's "control
≈ 0" holds for the one-bit prediction goal; for identification the correct statement is a
constant-fraction loss (1−α)n ≤ … (P4_theory PLAN §8 should be corrected accordingly).

### 4.2 Oracle calls

Cor 1.5 (Lipschitz / C^r global optimisation: Γ ≤ log(k+1) for the needle subclass) and its
noisy GP counterpart via Fano (§1.7) are the unconditional oracle instances. The logic family of
P2 (f: {0,1}^6 → {0,1} from a random 5–7-gate circuit, K = 16 queries) is a binary oracle class:
R_sim(16) ≤ min(16, log|F|, log g_2(16, Ldim F)); computing Ldim of that class is left to the
experiment plan (it is probably ≥ 8, in which case the Sauer bound is not better than 16 bits).

### 4.3 Conditional instances (one-way functions)

P1 Examples "hard-core goal" and "inversion goal" and S7 Example "any fraction of Γ\*" are instances of Γ\*_T with
circuits: hard-core goal (Γ\* → 1 bit, Γ\*_T → 0), inversion goal (Γ\* = R = n, Δ_T = ω(log n),
≥ cR under exponential hardness).

**Proposition 4.4** (oracle calls vs computation, conditional) [proved, sketch]. Let f be a
one-way permutation, θ = x uniform, o = f(x), goal "output x". An agent with one call to an
f^{−1} oracle has Γ = n; polynomial-size agents without it have s\*_T negligible, so
Γ\*_T = n − log(1/s\*_T) = n − ω(log n): a computation shortfall ω(log n) (≥ cn under
exponential hardness, P1 Example "inversion goal"). So one call can be worth more than any polynomial amount
of internal computation: the calls→steps exchange rate of Prop 3.3 has no polynomial bound
without assumptions on the oracle. (Here the oracle's answers are determined by the observation,
so R_sim = 0 relative to (θ, o): the call is pure computation.)

---------------------------------------------------------------------------------------------

## 5. Diagnostic: information-limited or computation-limited?

**Definitions.** For a task with experiment/call budget k and an agent family indexed by
effort T (tokens, samples, CPU time): Γ(k,T) the agent's control, Γ\*_k the information ceiling
(exact posterior, P1 §3.1), Γ\*(S,P_τ) the attainable control of the agent's own experience.
The pair is *information-limited at (k,T)* if Γ(k,T) ≥ Γ\*_k − ε; *budget-computation-limited*
if Γ(k,T) < Γ\*_k − ε and Γ(k,T') > Γ(k,T) + ε for some T' > T; *plateaued* if below the ceiling
and flat in T (limited by something more effort of this kind does not buy: architecture,
representation, conversion habits).

**Proposition 5.1** (what each observable certifies) [proved].
(a) Γ(k,T) ≤ Γ\*_{T,k} ≤ Γ\*_k; Γ(k,T) < Γ\*_k certifies that this agent is not at the information
limit; it certifies Γ\*_{T,k} < Γ\*_k for the *task* only if no agent with budget T does better
(lower bounds on Γ\*_{T,k} come from better agents, upper bounds only from theorems of §4).
(b) Per game, D_i = max_a E[S|transcript_i] − S_i has E D = s\*(S,P_τ) − s ≥ 0 (P1 Sec. 3.1:
unbiased under a fixed strategy with recorded coins), and E D = 0 iff the agent's actions are
Bayes given its own information a.s.: a significant E D > 0 certifies *conversion* loss, a
computation-type loss that no additional experiment removes.
(c) If Γ(k,T) rises with k at the rate of Γ\*_k at fixed T, and conversion loss is ≈ 0, the
binding resource is information (or acquisition).

**Test design** (one-sided, α = 0.05; `diagnostic_power.py`). Operating point (k, T₀), higher
effort T_max, n games each. (T1) ceiling: H₀ s(k,T₀) ≥ s\*_k, exact binomial (s\*_k exact from
the referee; if Monte-Carlo, a two-sample test); (T2) effort trend: H₀ s(k,T_max) ≤ s(k,T₀),
two-proportion z; (T3) conversion: H₀ E D = 0, paired t (D ∈ [−1,1]). Labels: not T1 →
information-limited; T1 ∧ T2 → computation-limited; T1 ∧ ¬T2 → plateau (report T3's
conversion loss in bits). Delta method for bits: Var(log₂ ŝ) ≈ (1−s)/(n s ln² 2).
Power (needle search, N = 20, k = 6, s\*_k = 0.35; synthetic agents with waste/conversion error
rates as in the script; 100 replications): correct classification at n = 50/100/200/400/800
games per cell — information-limited 0.97/0.94/0.94/0.96/0.97 (≈ 1−α by design),
computation-limited 0.26/0.60/0.86/0.99/1.00, plateau 0.37/0.62/0.90/0.95/0.95. Example plateau
agent at n = 400: conversion loss 0.33 bits, p = 10^{−4}.

**Battleship instance** (`battleship_compute.py`; 5×5 board, ships of lengths 2 and 3, 956
boards, s₀ = 0.280, goal "the 5th shot hits"). The agent shoots the most likely tile estimated
from s posterior samples (s = computation budget; 5,000 games per row):

| samples s | 1 | 2 | 4 | 8 | 16 | 64 | exact |
|---|---|---|---|---|---|---|---|
| Γ (bits) | 0.02 | 0.27 | 0.46 | 0.49 | 0.61 | 0.66 | 0.70 |
| Γ\*(S,P_τ) (bits) | 0.84 | 0.81 | 0.78 | 0.74 | 0.70 | 0.69 | 0.71 |
| conversion loss (bits) | 0.82 | 0.54 | 0.32 | 0.25 | 0.10 | 0.03 | 0.01 |

Computation-limited for s ≤ 16, information-limited (conversion ≈ 0, Γ flat) from s ≈ 64.
Note that Γ\*(S,P_τ) *falls* with computation: the noisier agent explores more and acquires more
information relevant to the 5th shot, but converts it badly. The acquisition and conversion
terms of P1's decomposition can move in opposite directions as computation grows.

---------------------------------------------------------------------------------------------

## 6. Rates and exchange rates

**Definitions.** Average and marginal control per call: ρ_call(k) = Γ\*_sim(k)/k,
μ(k) = Γ\*_sim(k+1) − Γ\*_sim(k); per token / step: ρ_T = Γ\*_T/T (model), Γ(k,T)/T (agent); per
CPU-second or per unit cost: Γ / cost. Exchange rate between resources: e(m) of Cor 2.2, and
with prices c_exp, c_sim the cost frontier min{c_exp m + c_sim k : Γ\*(m,k) ≥ γ}.

**Proposition 6.1** (diminishing returns of calls) [proved]. ρ_call(k) ≤ R_sim(k)/k ≤
(1/k) log g_m(k, d) ≤ (d/k) log(e k (m−1)/d) → 0 for every class of finite Littlestone dimension
d; always ρ_call ≤ log m (deterministic) or ≤ log(1 + B/(2δ)) (uniform noise). For needle classes
ρ_call(k) = log(k+1)/k exactly (Prop 1.4(d)).
**Corollary 6.2** (cost lower bound) [proved]. By Thm 2, any (m,k) with Γ\*(m,k) ≥ γ satisfies
m r_exp + R_sim(k) ≥ γ and m r_exp ≥ γ − Γ\*_sim(∞); hence cost ≥
min_k {c_sim k + c_exp ⌈max(γ − R_sim(k), γ − Γ\*_sim(∞), 0)/r_exp⌉}.
Multi-fidelity practice (Kennedy–O'Hagan, Biometrika 2000; Kandasamy et al., NeurIPS 2016;
Peherstorfer–Willcox–Gunzburger, SIAM Rev. 60(3) 2018) allocates calls across fidelities by
cost-weighted information heuristics; Cor 6.2 is a worst-case lower bound on that allocation,
not an algorithm. **[conjecture]** For i.i.d.-component worlds the per-letter exchange rate
converges to a ratio of Shannon capacities (P4_theory's "R governs one-shot, I governs rates").

---------------------------------------------------------------------------------------------

## 7. Running examples

* **Battleship.** Shots and questions are real experiments (P1 Cor. "Battleship ceiling");
  computation is posterior evaluation over boards (≈ 5·10^8 on the 8×8 game). §5 measures the
  computation shortfall with posterior samples as the budget; P3's code scratchpad result is a
  large Δ_{T,K} candidate, now testable with the conversion test (T3).
* **Airfoil (P2 family 4).** 225 worlds (installation offset, Re, N_crit), R_max = 7.8 bits from
  6 experiments. XFOIL calls are computation in the logical view (the agent can run XFOIL on any
  candidate world to evaluate likelihoods and designs) and simulator calls in the epistemic view
  (performance tables unknown to the agent). Thm 2 / Cor 2.1 apply when the agent's simulator
  differs from the referee's reality (e.g. N_crit mis-specified): Γ\*_sim(∞) < Γ\* forces real
  experiments. The sibling referee measures Γ vs XFOIL-call budget (diagnostic §5).
* **Logic (P2 family 1).** Queries f(x) of a hidden small circuit: a binary oracle class, Thm 1.3
  applies directly; formula/circuit-size budgets for the design step are a Γ\*_T in model (a).

---------------------------------------------------------------------------------------------

## 8. Numerics index (all PASS)

| script | checks | output |
|---|---|---|
| `littlestone.py` | Thm 1.3 on 2,300 random-class checks; Prop 1.4(c) equality; needle s\*_k = (k+1)/N | `results/littlestone.json` |
| `sim_priced.py` | Thm 1, Thm 2 (both forms), product of leaf counts, stochastic form; multi-fidelity table, exchange rates | `results/sim_priced.json` |
| `noise_lambda.py` | Prop 1.6 closed forms | `results/noise_lambda.json` |
| `parity_memory.py` | Fact 4.0, Lemma 4.3, keep-r learner curves | `results/parity_memory.json` |
| `circuit_budget.py` | Prop 3.1 (i)–(iii), (v) (Blackwell failure), formula size of parity3 = 10 | `results/circuit_budget.json` |
| `diagnostic_power.py` | §5 test design power | `results/diagnostic_power.json` |
| `battleship_compute.py` | §5 Battleship computation-budget table | `results/battleship_compute.json` |

---------------------------------------------------------------------------------------------

## 9. Prior-art map (web-verified Dec 2026) and what is new

| topic | references (verified) | relation |
|---|---|---|
| IBC | Traub–Wasilkowski–Woźniakowski, *Information-Based Complexity*, Academic Press 1988; Novak–Woźniakowski, *Tractability of Multivariate Problems* I, EMS 2008; Novak, LNM 1349, Springer 1988; Nemirovsky–Yudin, Wiley 1983 | cardinality of information, fooling functions, Lipschitz optimisation Θ((L/ε)^d): **known**; Cor 1.5 restates in control units |
| probabilistic numerics | Hennig–Osborne–Girolami, Proc. R. Soc. A 471(2179) 2015; Cockayne–Oates–Sullivan–Girolami, SIAM Rev. 61(4):756–789, 2019 | prior over the output of a computation: same stance as our simulator-as-world convention |
| BO lower/upper bounds | Srinivas–Krause–Kakade–Seeger, ICML 2010 (γ_T); Scarlett–Bogunovic–Cevher, COLT 2017 (PMLR 65) | Shannon-side analogue (§1.7); needle constructions: **known** |
| Littlestone / adaptive Sauer | Littlestone, Mach. Learn. 2:285–318, 1988; Ben-David–Pál–Shalev-Shwartz, COLT 2009 (Lemma 12); Daniely–Sabato–Ben-David–Shalev-Shwartz, JMLR 16, 2015 (multiclass) | Thm 1.3: **known in essence** |
| memory | Raz, FOCS 2016 / JACM 66(1) 2019; Garg–Raz–Tal, STOC 2018; Steinhardt–Valiant–Wager, COLT 2016 (conjecture) | Thm 4.1 **known**; Thm 4.2 = control-unit corollary (ours) |
| CoT expressivity | Merrill–Sabharwal, ICLR 2024 (arXiv 2310.07923); Li–Liu–Zhou–Ma, ICLR 2024 (arXiv 2402.12875) | tokens as a computation budget: **known**; used to instantiate Γ\*_T |
| QIF / g-leakage | Alvim et al. CSF 2012; Alvim et al. *The Science of QIF*, Springer 2020 | T1, composition of leakage: Thm 2's non-adaptive case probably folklore |
| bounded rationality | Russell–Wefald, AIJ 49, 1991 (metareasoning); Russell–Subramanian, JAIR 2, 1995 (bounded optimality); Ortega–Braun, Proc. R. Soc. A 469(2153) 2013 (information-processing costs as KL); Lieder–Griffiths, BBS 43, 2020 (resource-rational analysis) | define optimality under computation costs, value of computation; none bounds computation-limited control by an information-theoretic or complexity-theoretic quantity in worst-case bits. Ortega–Braun's "information cost" is a KL regulariser on the policy, not revealable information |
| logical uncertainty | Garrabrant et al., arXiv 1609.03543 (2016) | priors over determined facts; motivates the simulator-as-world convention |
| multi-fidelity | Kennedy–O'Hagan, Biometrika 87(1) 2000; Kandasamy et al., NeurIPS 2016; Peherstorfer–Willcox–Gunzburger, SIAM Rev. 60(3) 2018 | exchange of cheap/expensive evaluations: heuristics/algorithms; Cor 2.1/2.2/6.2 are worst-case bounds |
| cryptographic | Goldreich–Levin 1989; Hsiao–Lu–Reyzin 2007 (in P1) | P1 examples, restated |
| simulator | Drela, XFOIL, Lecture Notes in Eng. 54, 1989 (in P2) | running example |

**New (to our knowledge; to be re-audited before submission):**
(1) the simulator-as-world reading of P1, giving Γ ≤ R_exp + R_sim(k) for interleaved strategies
with stochastic experiments, with R_sim the adaptive information cardinality;
(2) the goal-specific resource chain rule (Thm 2, interleaved form) and the irreducible-
experiment and exchange-rate corollaries;
(3) Γ\*_T axioms with the hard-wiring chain rule (Prop 3.1(iv)) and the observation that
Blackwell monotonicity fails for Γ\*_T, with the formula-size demonstration;
(4) Thm 4.2(b): prediction control of memory-bounded learners → 0, via Lemma 4.3, and (a) as a
bound on the revealable information of the memory state;
(5) the three-test diagnostic and the observed opposite movement of acquisition and conversion
with computation.
Not new: Thm 1.3, Cor 1.5's lower bound, Thm 4.1, CoT expressivity, Prop 1.6 (elementary).

---------------------------------------------------------------------------------------------

## 10. Gaps and open problems

* G1. Thm 2 for stochastic *calls* in form (ii) needs a Λ-weighted N; only (i) is proved for
  noisy calls (as experiment nodes).
* G2. The exact value of R_sim(k) for natural continuous classes with accuracy δ (Lipschitz,
  RKHS balls) is open; Cor 1.5 gives the needle lower bound for the goal, not R_sim itself
  (R_sim of the full Lipschitz class is ≈ k log(B/δ) for well-separated queries).
* G3. Prop 4.4 is a sketch; the precise Γ\*_T expression uses negligible s\*_T.
* G4. Γ\*_T for uniform models lacks M3, so Prop 3.1(iv) is proved only for non-uniform classes;
  a uniform chain rule needs a cost for hard-wiring (advice length).
* G5 (P1 Open Problem "resource-bounded attainable control" (i)–(ii)). A goal class 𝒮 for which sup_{S∈𝒮} Γ\*_T is a nontrivial
  functional of P with a chain rule remains open; R_M (memory) is the first candidate with
  unconditional bounds, but we have no chain rule for R_M.
* G6. The diagnostic's ceiling test needs s\*_k exactly or with known MC error; for agents
  choosing their own experiments, T3 needs recorded coins (P1 §3.1).
* G7. [conjecture] Per-letter exchange rates in i.i.d. worlds converge to capacity ratios.

---------------------------------------------------------------------------------------------

## 11. Lean (`lean/MTI/MTI/Compute.lean`, namespace `MTI.Compute`; no sorry, no native_decide)

| statement | Lean |
|---|---|
| Lemma 1.1 | `det_experience` |
| Pascal step, Littlestone monotonicity | `lsum_succ`, `LdimLe.mono`, `LdimLe.succ` |
| Thm 1.3 (binary calls, deterministic experiments, interleaved) | `card_image_run_le` |
| Thm 1 (same case) | `sim_priced_control` |
| Cor 1.5 finite core (needle, Ldim 1, s ≤ (k+1)s₀) | `needle_ldim`, `needle_control` |
| Thm 2, two-block form; Prop 3.1(iv) | `chain_value_later`, `chain_value_earlier`, `chain_bayes_later` |
| Prop 3.1(vi) (identity) | `control_decomposition` |

All 12 audited in `lean/MTI/Axioms.lean` (output in `lean/axioms_output.txt`): only `propext`,
`Classical.choice`, `Quot.sound`. Not in Lean: stochastic experiments/noisy calls in Thm 1,
m-ary calls, interleaved Thm 2, tightness, Prop 1.6, §4 instances, §5–6.

## 12. Status table

| result | status |
|---|---|
| Lemma 1.1 | known; proved+Lean |
| Thm 1.3 | known in essence; proved (m-ary), proved+Lean (binary, interleaved) |
| Thm 1 | proved; proved+Lean (deterministic, binary) |
| Prop 1.4 | proved; numerical |
| Cor 1.5 | known lower bound, control-unit form proved; finite core Lean |
| Prop 1.6 | proved; numerical |
| Thm 2 | proved; two-block Lean; numerical |
| Cor 2.1, 2.2 | proved; numerical toy |
| Prop 3.1 | proved; (iv),(vi) Lean; (v) numerical |
| Prop 3.3 | proved |
| Thm 4.1 | known (Raz) |
| Thm 4.2, Lemma 4.3 | proved (from Raz); Lemma 4.3 numerical |
| Prop 4.4 | proved, sketch (conditional) |
| Prop 5.1 | proved; test design numerical |
| Prop 6.1, Cor 6.2 | proved |
| per-letter exchange rates | conjecture |
