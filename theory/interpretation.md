# Interpretation versus decision, quantified in bits

Status: theory note for later folding into P1 (draft section: `theory/sec_interp_draft.tex`).
Numerics: `theory/interp/random_checks.py` (24/24 PASS, `out/random_checks.json`) and
`theory/interp/battleship_interp.py` (`out/battleship_*.json`). Lean: `lean/MTI/MTI/Interp.lean`
(13 theorems, no `sorry`/`native_decide`, axioms `propext, Classical.choice, Quot.sound`).
P1 results are cited by name (experience theorem T1, attainable control, decomposition into acquisition and
conversion, α-control bound, two levels). P4 results: Γ*_T and the four-term decomposition.

## 0. Summary

P1 splits an agent's shortfall into **acquisition** (it collected a less useful transcript than the best budget-K
strategy) and **conversion** (it did not turn its own transcript into the best action). This note splits conversion
into **interpretation** (observation → belief) and **decision** (belief → action), each in the same bits as Γ.

| Result | Status |
|---|---|
| Telescoping identity Γ = Γ*_K − L_acq − L_int − L_dec (ratio of expectations, population level; per history in the same form) | proved (identity), Lean |
| L_acq ≥ 0, L_int ≥ 0, L_int + L_dec = P1 conversion loss ≥ 0 | proved, Lean |
| L_dec ≥ 0 | **refuted** (counterexample: two wrongs make a right); 10.8% of random instances have L_dec < 0. True for belief-consistent agents (L_dec = 0) |
| L_int ≤ D_∞(p‖q) + D_∞(q‖p) for every goal | proved, Lean. The right side is the Hilbert projective metric d_H(p,q) |
| ... tight for some goal | proved: the supremum over [0,1]-goals equals d_H; two actions suffice; attained with adversarial tie-breaking, approached otherwise. Lean |
| One-sided D_∞(p‖q) or D_∞(q‖p) suffices | **refuted** (both directions, explicit goals) |
| Decision gain over a_q is bounded by the same d_H; objective and subjective decision losses differ by ≤ d_H | proved (first: Lean) |
| Goal-dependent bound: L_int ≤ d_H(Sᵀp, Sᵀq) ≤ d_H(p,q); coarsened goals ≤ d_H(f#p, f#q) | proved (Lean for the general form) |
| α-interpretation bound (Hölder), recovers d_H at α = β = ∞ | proved (paper), numerics |
| Additive regret = Bregman divergence of the Bayes-value function; ≤ 2 TV ≤ √(2 ln2 · D) ; sup over goals ∈ [TV, 2TV] | proved (Bregman: Lean), numerics |
| Log-score (Shannon) decomposition E[−log q(θ|H)] = H(π) − I(θ;H) + E D(p_H‖q_H) | proved, numerics |
| Wrong prior + correct likelihood: d_H(p_h,q_h) ≤ d_H(π,π') for every history (so every goal) | proved (Lean form), known invariance of density-ratio classes |
| Without elicitation only L_int + L_dec is identified | proved (non-identifiability proposition) |

What is new (Section 7): the split of P1's conversion loss into interpretation and decision in P1's multiplicative
bits, with the exact identity; the goal-uniform characterisation "sup over goals of interpretation loss = Hilbert
projective metric = D_∞(p‖q) + D_∞(q‖p)" as the interpretation analogue of R = C_∞; the α-interpolation; the
measurement protocol with paired estimators. The ingredients (Bregman regret of decision-induced scoring rules,
density-ratio invariance, max-divergence ratio bounds) are known.

## 1. The pipeline and the definitions

World θ ∈ Θ (finite), prior π, actions A, goal S : Θ × A → [0,1], blind value s₀ = max_a Σ_θ π(θ)S(θ,a) > 0.

1. **Acquisition.** The agent runs an experiment strategy τ (adaptive, budget K, possibly randomised with the coin
   recorded in the history). It induces a channel P_τ(h | θ) to histories h ∈ H.
2. **Interpretation.** After h the agent holds a belief q_h ∈ Δ(Θ). The **Bayes posterior** is
   p_h(θ) = π(θ)P_τ(h|θ)/m(h), m(h) = Σ_θ π(θ)P_τ(h|θ). Write J(h,θ) = π(θ)P_τ(h|θ) (joint weights).
3. **Decision.** The agent acts with Q(a | h) (possibly randomised).
4. **Success.** s = Σ_h m(h) Σ_a Q(a|h) v_h(a), where v_h(a) = E_{p_h}[S(·,a)] is the *posterior value* of a.
   This is P1's s(P_τ, Q) (Lean `sav_eq_success`).

Values of actions under the belief: u_h(a) = E_{q_h}[S(·,a)]. Per history define

* s*(p_h) = max_a v_h(a) — the Bayes value of the history;
* the **belief-optimal action** a_q(h) ∈ argmax_a u_h(a). *Tie convention:* if the agent's own action distribution
  Q(·|h) is supported in argmax u_h, a_q(h) is that distribution (so a belief-consistent agent is not charged for
  how it breaks ties); otherwise a fixed canonical maximiser. (For the worst-case tightness statements, ties are
  broken against the agent; Section 3.)

Population values (all ratio-of-expectations, as in P1):

* s*_K = max over budget-K strategies of the Bayes value (P1's budget-K attainable value); Γ*_K = log(s*_K/s₀);
* s*_τ = Σ_h m(h) s*(p_h) = s*(S, P_τ) (Bayes value of the agent's own channel);
* s_q = Σ_h m(h) v_h(a_q(h)) (value of acting optimally on one's own beliefs);
* s (the agent's success), Γ = log(s/s₀).

**Losses (bits):**

    L_acq = log(s*_K / s*_τ),   L_int = log(s*_τ / s_q),   L_dec = log(s_q / s).

Per-history versions: ℓ_int(h) = log(s*(p_h)/v_h(a_q)), ℓ_dec(h) = log(v_h(a_q)/Σ_a Q(a|h)v_h(a)).

Two auxiliary objects:

* **Hilbert projective metric** d_H(p,q) = D_∞(p‖q) + D_∞(q‖p) = log max_θ p(θ)/q(θ) + log max_θ q(θ)/p(θ)
  (= ∞ if the supports differ). It is a metric on rays of the open simplex (Hilbert's projective metric; Birkhoff's contraction theorem, see Bushell 1973, *Arch. Rational Mech. Anal.* 52).
* **Subjective decision loss** ℓ_dec^subj(h) = log(u_h(a_q)/Σ_a Q(a|h)u_h(a)) ≥ 0: how far the action falls short by
  the agent's *own* lights.

### Why ratio of expectations

P1 defines Γ = log(s/s₀), the log of an expected success. The identity below is exact at that level. The
expectation of per-history logs does **not** telescope to Γ: E_h log(s*(p_h)/v_h(a_q)) ≠ log(s*_τ/s_q) in general.
The two are related exactly by

    2^{L_int} = Σ_h w_h 2^{ℓ_int(h)},   w_h = m(h) v_h(a_q(h)) / s_q,

so L_int ≥ Σ_h w_h ℓ_int(h) (Jensen) and L_int ≤ max_h ℓ_int(h). Same for L_dec with weights m(h)s(h)/s.
Expectation-of-log accounting is the natural one for log-loss goals (Section 4); it is reported there separately.

## 2. The identity

**Theorem 1 (telescoping identity).** If s > 0 and s_q > 0, then

    Γ = Γ*_K − L_acq − L_int − L_dec,

with L_acq ≥ 0, L_int ≥ 0, and L_int + L_dec = log(s*_τ/s) ≥ 0, which is P1's conversion loss. Per history,
log(s*(p_h)/s(h)) = ℓ_int(h) + ℓ_dec(h) holds in the same form. The identity holds exactly for any finite
population of tasks (with m the empirical distribution of histories), hence for the plug-in estimators of Section 5.

*Proof.* log(s/s₀) = log(s*_K/s₀) − log(s*_K/s*_τ) − log(s*_τ/s_q) − log(s_q/s) is algebra. s*_τ ≤ s*_K because
τ is one of the budget-K strategies. s_q ≤ s*_τ because v_h(a_q) ≤ max_a v_h(a) for every h. s ≤ s*_τ because
Σ_a Q(a|h)v_h(a) ≤ max_a v_h(a). ∎ (Lean: `interp_identity`, `sqv_le_bv`, `sav_le_bv`.)

**Proposition 1 (sign of the decision loss).**
(i) A belief-consistent agent (Q(·|h) supported on argmax u_h for all h) has L_dec = 0 (Lean `sav_consistent`).
(ii) L_dec can be negative. Two worlds, p_h = (0.6, 0.4), q_h = (0.4, 0.6), actions "bet world 0" / "bet world 1"
(S = identity). The belief picks "bet 1", value 0.4; an agent that bets 0 (against its own belief) gets 0.6:
ℓ_int = log(0.6/0.4) = 0.585, ℓ_dec = −0.585. In random instances with arbitrary randomised agents, 10.8% have
L_dec < 0 (`random_checks.json`).
(iii) The decision gain is bounded: ℓ_dec(h) ≥ −d_H(p_h,q_h), and population L_dec ≥ −max_h d_H(p_h,q_h)
(Theorem 2; Lean `agent_gain_avg`). Always L_dec ≥ −L_int.
(iv) |ℓ_dec(h) − ℓ_dec^subj(h)| ≤ d_H(p_h,q_h) for deterministic actions: an agent that is near-optimal by its own
beliefs is near-optimal by the posterior's, up to the belief error.

*Proof of (iv).* For actions a, b: v(b)/v(a) ≤ c₁ u(b) / (u(a)/c₂) with c₁ = max p/q, c₂ = max q/p, and
symmetrically. ∎

So "decision loss" is the loss *relative to acting on one's beliefs*; it is signed. Mistakes of interpretation and
decision can cancel, which is exactly why they must be measured separately: an agent with zero conversion loss can
have positive L_int and negative L_dec.

**Relation to P1 and P4.** L_int + L_dec is P1's conversion loss; L_acq is P1's acquisition loss. In P4's
four-term decomposition (information shortfall + computation shortfall + agent residual), both L_int and L_dec are
agent-side and are spread over the computation shortfall and the residual: computing the posterior is the
computational cost of interpretation, maximising the posterior value is the computational cost of decision. The
split here is orthogonal to P4's: P4 asks *which resource* limits the agent; this note asks *which stage* of the
pipeline loses the bits.

## 3. Interpretation loss and divergences between belief and posterior

**Theorem 2 (Hilbert / two-sided D_∞ bound).** For every goal S ≥ 0, every history and every action a,

    v_h(a) ≤ 2^{d_H(p_h,q_h)} v_h(a_q(h)).

Hence ℓ_int(h) ≤ D_∞(p_h‖q_h) + D_∞(q_h‖p_h) = d_H(p_h,q_h), the agent's decision gain over a_q is bounded the same
way, and at population level L_int ≤ log Σ_h w'_h 2^{d_H(p_h,q_h)} ≤ max_h d_H(p_h,q_h) (w'_h ∝ m(h)v_h(a_q)).

*Proof.* With c₁ = 2^{D_∞(p‖q)}, c₂ = 2^{D_∞(q‖p)}: p ≤ c₁ q and q ≤ c₂ p pointwise, so, since S ≥ 0,
v(a) ≤ c₁ u(a) ≤ c₁ u(a_q) ≤ c₁ c₂ v(a_q). Sum over h with weights m(h) for the population form. ∎
(Lean: `hilbert_bound`, `interp_bound_avg`, `agent_gain_avg`.) Only S ≥ 0 is used; the gains need not be ≤ 1.

**Theorem 3 (tightness; the goal-uniform interpretation loss is the Hilbert metric).** For every p, q with the same
support,

    sup over finite A and goals S : Θ × A → [0,1] of log(s*(p)/v_p(a_q)) = d_H(p,q),

where a_q ranges over argmax u (ties broken against the agent). Two actions suffice. With ties broken in the
agent's favour the supremum is approached but not attained. If supp q ⊉ supp p or supp p ⊉ supp q, the
supremum is +∞.

*Proof.* "≤" is Theorem 2. "≥": let θ₁ maximise p/q and θ₂ minimise it. Take
S(θ, a₁) = t·[θ=θ₁] q(θ₂), S(θ, a₂) = t·[θ=θ₂] q(θ₁), with t = 1/max(q(θ₁),q(θ₂)). Then u(a₁) = u(a₂) (a₂ is
belief-optimal) and v(a₁)/v(a₂) = (p(θ₁)/q(θ₁))·(q(θ₂)/p(θ₂)) = 2^{d_H}. Multiplying S(·,a₂) by (1+δ) makes a₂ the
strict q-optimum and loses a factor (1+δ). If q(θ') = 0 < p(θ'): let a₁ bet on θ' (S = [θ=θ']) and a₂ = δ·[θ=θ'']
with q(θ'') > 0; a₂ is the strict q-optimum and v(a₁)/v(a₂) ≥ p(θ')/(δ p(θ'')) → ∞ as δ → 0 (or v(a₂) = 0). If
p(θ') = 0 < q(θ'): let a₂ = [θ=θ'] and a₁ = δ·[θ=θ''] with p(θ'') > 0 and δ small, so a₂ is the strict q-optimum
and v(a₂) = 0 < v(a₁): infinite loss. ∎ (Lean: `hilbert_tight`; random check max gap
1.4·10⁻⁹ over 5000 instances.)

This is the interpretation analogue of P1's characterisation R = C_∞ = sup over goals of attainable control. Both
are order-∞ quantities and both are attained by an adversarially chosen goal. Here the order is ∞ in *both
directions*:

**Proposition 2 (one-sided order-∞ divergences do not bound interpretation loss).**
(a) p = (½, ½), q = (1−10⁻⁶, 10⁻⁶), S(·,a₁) = (10⁻³, 0), S(·,a₂) = (0, 1): D_∞(q‖p) = 1.000 bit but
ℓ_int = 9.97 bits (and → ∞ as the 10⁻³ gain → 0).
(b) p = (1−10⁻⁶, 10⁻⁶), q = (½, ½), S(·,a₁) = (1−10⁻³, 0), S(·,a₂) = (0, 1): D_∞(p‖q) = 1.000 bit but
ℓ_int = 19.9 bits (and → ∞ as p(θ₂) → 0).
Overconfidence (q too sharp: D_∞(q‖p) small, D_∞(p‖q) large) and underconfidence about a decisive world both cost.

**Corollary 1 (trusting a wrong observation).** An agent that treats noisy observations as noiseless puts q_h(θ) = 0
on worlds that the posterior keeps; then d_H = ∞ and some goal has unbounded interpretation loss after that history.
Whether *this* goal suffers depends on the goal (Theorem 4, and the Battleship numbers in Section 6).

**Corollary 2 (wrong prior, right likelihood; wrong likelihood).** If q_h ∝ π'(θ)P_τ(h|θ) (the agent updates a wrong
prior correctly), then d_H(p_h, q_h) ≤ d_H(π, π') for *every* history, with equality when P_τ(h|·) > 0, so
ℓ_int(h) ≤ d_H(π,π') for every goal and history. If the agent also uses a wrong likelihood P', then
d_H(p_h,q_h) ≤ d_H(π,π') + d_H(P_τ(h|·), P'(h|·)), and for a product of n observations the likelihood term is at
most the sum of the per-observation terms: misreading errors add up, as revealable information does in P1's
chain rule. For tempered updating q_h ∝ π P^γ (γ < 1 conservative, γ > 1 overconfident),
d_H(p_h, q_h) = |γ − 1| · log(max_θ P(h|θ) / min_θ P(h|θ)).

*Proof.* The ratio p_h/q_h equals (π/π')(P/P') up to a normalising constant, which cancels in d_H; the maximum of a
product is at most the product of maxima. For tempering, p/q ∝ P^{1−γ}. ∎ (Lean: `wrong_prior_ratio`; numerics:
`wrong_prior_dH_not_increased_by_updating`, `dH_prior_plus_likelihood_triangle`, `tempered_belief_dH_formula`.)
The invariance of density-ratio classes under Bayesian updating is classical in robust Bayesian analysis
(DeRobertis and Hartigan 1981; Wasserman 1992, who shows these are the only classes with this invariance).

### 3.1 Goal-dependent ("decision-relevant") interpretation loss

Belief errors are harmless when they do not change what the goal cares about.

**Theorem 4 (goal-dependent bound).** Let v = Sᵀp and u = Sᵀq be the action-value vectors and a_p a posterior-optimal
action. Then

    ℓ_int ≤ log(v(a_p)/u(a_p)) + log(u(a_q)/v(a_q)) ≤ d_S(p,q) := d_H(Sᵀp, Sᵀq) ≤ d_H(p,q),

where d_H on the cone ℝ₊^A is the same Hilbert metric (ratios over actions). If S depends on θ only through a
statistic f(θ), then ℓ_int ≤ d_H(f#p, f#q) ≤ d_H(p,q).

*Proof.* v(a_p) ≤ c₁u(a_p) ≤ c₁u(a_q) ≤ c₁c₂v(a_q) with c₁ = v(a_p)/u(a_p), c₂ = u(a_q)/v(a_q) (Lean
`goal_bound`). The last inequality is Birkhoff's contraction (nonnegative linear maps do not expand d_H): each
(Sᵀp)(a)/(Sᵀq)(a) is a weighted average of p/q. The coarsening is the special case S = S'∘f. ∎

**Harmless directions.** Exactly: ℓ_int(h) = 0 iff a_q(h) ∈ argmax v_h, i.e. q lies in the same *decision cell*
of the simplex as p. The bound d_S vanishes iff Sᵀq ∝ Sᵀp: belief errors in the projective kernel of Sᵀ (e.g.
errors about the joint distribution that leave the goal-relevant marginals unchanged) are free. The decision-
relevant interpretation divergence is therefore d_S, not d_H, KL or the log score. In Battleship the goal "next shot
hits" depends on the board only through the 25 (or 64) tile-occupancy marginals, so a belief that is 15 bits wrong in
KL over boards can lose ~0.001 bits of control (Section 6).

### 3.2 The α-family: an interpolating bound

**Theorem 5 (α-interpretation bound).** For α, β ∈ (1, ∞], with a = 1 − 1/α and b = 1 − 1/β (a = 1 at α = ∞),

    ℓ_int ≤ a·D_α(p‖q) + a·b·D_β(q‖p) + (1 − ab)·log(1/v(a_q)).

At α = β = ∞ this is Theorem 2. *Proof.* Hölder with exponents (α, α/(α−1)) under q: for f ∈ [0,1],
E_p f = E_q[(p/q)f] ≤ ‖p/q‖_{L^α(q)} ‖f‖_{L^{α'}(q)} ≤ [2^{D_α(p‖q)} E_q f]^{a}, using f^{α'} ≤ f. Apply to
f = S(·,a_p): s*(p) ≤ [2^{D_α(p‖q)} u(a_p)]^a ≤ [2^{D_α(p‖q)} u(a_q)]^a, and to f = S(·,a_q) with the roles of p
and q exchanged: u(a_q) ≤ [2^{D_β(q‖p)} v(a_q)]^b. Take logs. ∎ (300,000 random checks, 0 violations.)

The penalty (1−ab) log(1/v(a_q)) plays the role of (1/(α−1)) log(1/s) in the α-control bound (Esposito, Gastpar and
Issa 2021, Cor. 1): finite orders bound the loss only at a price that grows as the belief-optimal action becomes
unlikely to succeed. As in P1, order ∞ is exact for one-shot, hard [0,1] goals; Theorem 3 says no smaller
goal-uniform quantity works.

## 4. Average-case versions: proper scoring rules and Shannon bits

**Proposition 6 (additive regret is a Bregman divergence).** Let G(p) = max_a v_p(a) (convex, the Bayes value as a
function of the belief). Then

    s*(p) − v_p(a_q) = G(p) − G(q) − ⟨S(·,a_q), p − q⟩ = d_G(p, q),

the Bregman divergence of G with subgradient S(·,a_q) at q (Lean `regret_bregman`). Equivalently, every goal induces
the proper scoring rule score(q,θ) = S(θ,a_q) (Grünwald and Dawid 2004; Dawid 2007; Gneiting and Raftery 2007
characterise proper scores as supergradients of convex/concave entropies). Moreover

    d_G(p,q) ≤ 2 TV(p,q) ≤ √(2 ln2 · D(p‖q))   (D in bits),

and sup over [0,1]-goals of d_G(p,q) is the value of the Neyman–Pearson linear program max{E_p f : E_q f ≤ 0,
f ∈ [−1,1]^Θ}, which lies in [TV, 2TV] (both ends approached in random instances: ratios 1.0003 and 1.9999).
At population level, with Δ = s*_τ − s_q ≤ E_h 2TV(p_h,q_h) ≤ √(2 ln2 · E_h D(p_h‖q_h)),

    L_int = −log(1 − Δ/s*_τ) ≤ −log(1 − √(2 ln2 · E_h D(p_h‖q_h)) / s*_τ).

*Proof.* The Bregman identity is algebra using u(a_q) = G(q). For TV: d_G = (E_p − E_q)[S(·,a_p) − S(·,a_q)] +
[u(a_p) − u(a_q)], the second term ≤ 0 and the first ≤ 2TV since the integrand is in [−1,1]; f = 1_A − q(A) with
A = {p > q} gives TV. Pinsker and Jensen give the KL form. ∎

So **average-case interpretation is measured in Shannon bits through KL**, but the conversion into control bits
is loose and depends on s*_τ (as Fano-type bounds do in P1): KL controls interpretation loss on average, d_H in the
worst case.

**Proposition 7 (log-score decomposition: acquisition and interpretation in Shannon bits).** For the log-score
"goal" (the agent reports a distribution, loss −log q_H(θ)), with expectation-of-log accounting,

    E[−log q_H(θ)] = H(π) − I(θ; H_τ) + E_H D(p_H ‖ q_H)
                   = [H(π) − I*_K] + [I*_K − I(θ;H_τ)] + E_H D(p_H‖q_H),

where I*_K is the largest mutual information of a budget-K strategy. The three terms are the irreducible
uncertainty, the Shannon acquisition shortfall and the Shannon interpretation loss. If the agent then *acts* with a
reported distribution b_H ≠ q_H, the extra term E_H[D(p_H‖b_H) − D(p_H‖q_H)] = E log(q_H(θ)/b_H(θ)) is a (signed)
decision term. *Proof.* E_{p_h}[−log q_h] = H(p_h) + D(p_h‖q_h); average over h; H(θ|H) = H(π) − I(θ;H). ∎
The per-trial statistic Z = log p_H(θ) − log q_H(θ) is an unbiased estimate of E_H D(p_H‖q_H) whenever tasks are
drawn from the prior (θ | H ~ p_H), which makes the Shannon interpretation loss directly measurable from belief
reports (Section 5).

Remark: in P1's multiplicative accounting the "score" S(θ,b) = b(θ) is linear and improper (optimised by a point
mass on the posterior mode): it is the identification goal, whose interpretation loss is log(max p / p(argmax q)).

## 5. Measurement

### 5.1 What is identifiable without elicitation

**Proposition 8 (non-identifiability).** From (h, action, outcome) data alone, with the posterior computable, the
quantities s*_K, s*_τ and s are identified, hence L_acq and L_int + L_dec, but not the split. For a deterministic
agent, after each history the belief q = p is consistent with the data and gives (ℓ_int, ℓ_dec) = (0, conversion);
if the agent's action a is a best response to *some* belief (equivalently, by the separating-hyperplane lemma used
for rationalisability, a is not strictly dominated by a mixture of other actions), a belief q with a ∈ argmax u is
also consistent and gives (conversion, 0) under the tie convention. If a is strictly dominated by a mixed action,
then ℓ_dec^subj > 0 for every belief: a *decision* error is certain, but its objective size still depends on the
unobserved belief. ∎

So elicitation is necessary for the split. The protocol below uses elicited beliefs; the agent's actual behaviour
is unaffected only if elicitation does not change it, which must be checked.

### 5.2 Belief-elicitation protocol

Per trial i (tasks θ_i drawn from the published prior; experiment strategy and coins logged):

1. The agent runs its experiments (history h_i).
2. **Belief report** q_i, *after* the agent commits to its action a_i (the action is recorded before the report is
   requested, so the report cannot change the action). Formats:
   * discrete worlds (Battleship): occupancy probability for every unrevealed tile (64 numbers in [0,1]), optionally
     probabilities for named ships' orientations; scored by the sum of binary log scores (strictly proper for the
     marginals);
   * parametric worlds (hydraulics, hydrofoil): for each hidden parameter the 5/25/50/75/95% quantiles **and** an
     ensemble of M = 20 "plausible worlds" (joint parameter vectors) on the published discretisation grid; marginals
     scored by the log score on grid bins (with a floor ε = 10⁻³ mixed with uniform, stated in advance) and the
     ensemble by the energy score (strictly proper for multivariate distributions; Gneiting and Raftery 2007).
3. The analyst computes, per trial,
   * a_p(h_i): the Bayes action from the exact posterior (Battleship: enumeration) or the best reference policy
     (hydraulics/hydrofoil);
   * a_q(h_i): the optimal action under the report (from the ensemble/marginals, with the analyst's strongest
     optimiser and the tie convention);
   * the three successes A_i = S(θ_i, a_p), B_i = S(θ_i, a_q), C_i = S(θ_i, a_i) in the true world, and, when the
     posterior is computable, their posterior expectations Ā_i = v_{h_i}(a_p), B̄_i = v_{h_i}(a_q), C̄_i = v_{h_i}(a_i)
     (lower variance);
   * Z_i = log p_{h_i}(θ_i) − log q_i(θ_i) (or the per-tile binary log-score difference).
4. Estimators: L̂_int = log(ΣA/ΣB), L̂_dec = log(ΣB/ΣC), L̂_acq = log(ŝ*_K/ (ΣA/n)) with ŝ*_K from the reference
   strategy on separate trials, Γ̂ = log(ΣC/(n s₀)). The identity Γ̂ = Γ̂*_K − L̂_acq − L̂_int − L̂_dec holds
   exactly for the plug-ins. Unbiasedness of each mean: if tasks are prior draws, θ | h ~ p_h, so
   E[S(θ, a(h))] = E[v_h(a(h))] for every history-measurable action a(·). CIs: paired nonparametric bootstrap of the
   log ratios over trials (or the delta method); the Shannon interpretation loss E D: mean of Z ± 1.96 SE.
5. Reactivity control: elicit on a random half of the trials and test that s does not differ between halves.

**Without the exact posterior** (hydrofoil): if a_p is a reference policy, ΣA/n estimates a lower bound on s*_τ, so
L̂_int is a lower bound on L_int and L̂_acq an upper bound on L_acq. L_dec needs no posterior at all: it is
identified from the report, the analyst's optimiser and true-world evaluations of a_q and a. If the analyst's
optimiser misses the argmax under q, s_q is underestimated, L_int is overstated and L_dec understated by the same
amount (the sum is unaffected).

**Simulation of the protocol** (`battleship_interp.py coverage`; agent "trusting + 30% decision noise", true
L_int = 0.0013, L_dec = 0.2687 bits; 200 replications, 500 bootstrap draws):

| n | coverage L_int (posterior / realised) | coverage L_dec (posterior / realised) | coverage E D (per-tile) | mean CI width L_dec (posterior / realised) |
|---|---|---|---|---|
| 100 | 0.76 / 0.78 | 0.945 / 0.94 | 0.95 | 0.21 / 0.53 |
| 400 | 0.885 / 0.92 | 0.96 / 0.94 | 0.965 | 0.10 / 0.25 |

L_dec and the log-score statistic are well covered. The percentile bootstrap under-covers a near-zero L_int that
is driven by rare histories (a mean of mostly-zero differences): report L_int with a one-sided upper bound or BCa
intervals and n ≥ 400, or use the posterior-expected version, whose CIs are two orders of magnitude narrower.
Using posterior expectations instead of realised successes cuts the CI width of L_dec by a factor of about 2.5.

## 6. Examples

### 6.1 Battleship with noisy answers (exact)

Mini-Battleship (`battleship_interp.py`): 5×5 board, ships of lengths 3 and 2, 956 equally likely boards;
K = 3 yes/no questions "is tile x occupied?", each answer wrong with probability ε = 0.2; goal "the next shot
hits". s₀ = 0.2803, s*_K = 0.5456 (optimal adaptive question strategy, exact), Γ*_K = 0.961 bits; all agents ask
three uniformly random distinct tiles, s*_τ = 0.4617, L_acq = 0.241 bits. Exact (enumeration of all 2,300 tile
triples × 8 answer patterns × boards):

| agent | Γ | L_int | L_dec | E D(p‖q) boards | max_h d_H |
|---|---|---|---|---|---|
| Bayes | 0.720 | 0 | 0 | 0 | 0 |
| trusting (answers taken as true) | 0.719 | 0.0013 | 0 | 15.2 | 83.7 (∞ as ε'→0) |
| conservative (γ = 0.5) | 0.692 | 0.028 | 0 | 0.13 | 3.0 = 0.5·log(0.8³/0.2³) |
| overconfident (γ = 3) | 0.719 | 0.0012 | 0 | 1.28 | 12.0 = 2·6 |
| posterior sampler (one sample, "one and done") | −0.183 | 0.903 | 0 | ∞ | ∞ |
| correct belief, 30% random shots | 0.451 | 0 | 0.269 | 0 | 0 |
| trusting + 30% random shots | 0.450 | 0.0013 | 0.269 | 15.2 | 83.7 |

Identity error < 10⁻¹⁵ in every row. Readings: (i) *Shooting optimally for a wrong belief is zero decision loss*
(rows 2–5 have L_dec = 0 exactly); the loss is interpretation. (ii) *Trusting a wrong answer is interpretation
loss*, but for this goal it is tiny although the belief is 15 bits wrong in KL: the next-shot goal depends only on
tile marginals, and the trusting agent's arg-max tile rarely differs from the Bayes one (Theorem 4). With K = 8
questions and ε = 0.25 (Monte Carlo, n = 4000) the trusting agent's L_int rises to 0.014 [0.012, 0.015] bits.
(iii) A posterior sampler that acts on one sampled board — a Bayesian-brain-style approximation — loses 0.90 bits of
interpretation, more than the whole acquisition loss, and does worse than blind. (iv) Decision noise costs
0.27 bits whatever the belief.
A single history shows the mechanism of (ii) in isolation: question "is tile x occupied?", prior 0.2, answer
"yes" with error 0.3. The posterior is 0.14/0.38 = 0.368; a trusting agent shoots x, while the Bayes agent
shoots another tile with occupancy 0.5: ℓ_int = log(0.5/0.368) = 0.44 bits on that history (d_H = ∞).

### 6.2 Hydraulics: correct belief, failure to solve the network

In the hidden-network family the world is the set of pipe roughness/demand parameters and the action is a design
(pump/valve settings, pipe sizes) graded by a network solver. An agent whose experiments identify the parameters
(q = p, or q ≈ p with small d_H) but whose design is infeasible or suboptimal for that network has ℓ_int ≈ 0 and all
its conversion loss in ℓ_dec: by Proposition 1(iv), ℓ_dec ≈ ℓ_dec^subj, the shortfall *by its own lights*, which
is what the analyst measures by solving the network under the reported parameters (a_q) and comparing with the
agent's design in the true world. The P4 reading: this is a computation shortfall on the decision stage.

### 6.3 Hydrofoil fields

In the hydrofoil family the agent sees full fields (surface Cp/Cf, boundary-layer quantities, off-body pressure and
velocity) and designs a 90-coefficient B-spline section under a cavitation limit. Interpretation = turning fields
into a belief about the hidden conditions (e.g. inflow angle, Reynolds number, roughness, turbulence level);
misreading a field (e.g. mistaking a separation signature for a transition signature) is interpretation loss,
bounded for every design goal by d_H between reported and posterior beliefs and, for goals depending only on a few
hidden parameters, by d_H of those marginals (Theorem 4). Failing to optimise the 90-dimensional design for a
correct belief is decision loss. The posterior is not computable exactly, so L_int is reported as a lower bound and
L_dec exactly (Section 5.2).

## 7. Prior art and what is new

Verified sources (titles, venues and years checked by web search on 2026-12-31):

* **Decision-induced proper scoring rules and Bregman regret.** Grünwald and Dawid (2004, *Ann. Statist.* 32,
  "Game theory, maximum entropy, minimum discrepancy and robust Bayesian decision theory"): every decision problem
  defines a generalised entropy, a proper score and a divergence. Dawid (2007, *AISM* 59, "The geometry of proper
  scoring rules"); Gneiting and Raftery (2007, *JASA* 102, "Strictly proper scoring rules, prediction, and
  estimation"). Proposition 6 is this theory applied to P1's goals.
* **Calibration–refinement decompositions.** Murphy (1973, *J. Appl. Meteor.* 12); DeGroot and Fienberg (1983,
  *The Statistician* 32); Bröcker (2009, *QJRMS* 135, "Reliability, sufficiency, and the decomposition of proper
  scores"). Proposition 7 is the corresponding decomposition with the "uncertainty" term split further into
  acquisition via I(θ;H).
* **Decision-aware evaluation of beliefs/predictions.** Decision calibration (Zhao, Kim, Sahoo, Ma and Ermon 2021,
  NeurIPS, "Calibrating predictions to decisions"); the SPO loss of predict-then-optimise (Elmachtoub and Grigas
  2022, *Management Science*), which is the additive interpretation regret for linear objectives; value
  equivalence and objective mismatch in model-based RL (Grimm, Barreto, Singh and Silver 2020, NeurIPS; Lambert,
  Amos, Yadan and Calandra 2020, L4DC), and the simulation lemma bounding planning loss by model error (Kearns and
  Singh 2002, *Machine Learning*). These are the additive/average-case counterparts of Theorem 4's harmless
  directions.
* **Density-ratio classes and the Hilbert metric.** DeRobertis and Hartigan (1981, *Ann. Statist.* 9, "Bayesian
  inference using intervals of measures"); Wasserman (1992, *Ann. Statist.* 20, "Invariance properties of density
  ratio priors"); Birkhoff's contraction of the Hilbert metric (Bushell 1973). Ratio bounds of the form E_p u ≤ e^ε E_q u for
  every nonnegative u are the standard consequence of max-divergence bounds in differential privacy (McSherry and
  Talwar 2007, FOCS, "Mechanism design via differential privacy": ε-DP mechanisms change every nonnegative utility
  by at most a factor e^ε).
* **Bounded rationality / rational inattention.** Sims (2003, *J. Monetary Econ.* 50): information-processing
  constraints in Shannon bits. Here the constraint is not modelled; the loss is measured.
* **Inference versus choice errors in cognitive science.** Drugowitsch, Wyart, Devauchelle and Koechlin (2016,
  *Neuron* 92, "Computational precision of mental inference as critical source of human choice suboptimality"):
  dissociate sensory, inference and response-selection noise and find that inference imperfections cause a dominant
  fraction of suboptimal choices (two thirds of it from limited precision rather than systematic bias). Beck, Ma,
  Pitkow, Latham and Pouget (2012, *Neuron* 74, "Not noisy, just wrong"): suboptimal (deterministic) inference as the
  main source of behavioural variability. Vul, Goodman, Griffiths and Tenenbaum (2014, *Cognitive Science* 38, "One
  and done? Optimal decisions from very few samples"): acting on few posterior samples can be near-optimal *when
  sampling time is costly*; our sampler row shows that for a fixed one-shot goal the interpretation price of one
  sample can be large (0.90 bits).
* **Value of information.** Howard (1966); Blackwell (1953) — the acquisition side, as in P1.
* **RL credit assignment** (Minsky 1961; Sutton 1984) asks which past action caused a reward; our split asks which
  *stage* (acquisition, interpretation, decision) lost the reward, in bits, for a single decision.

**What is new, as far as we found:** (1) the exact four-term identity in P1's multiplicative bits, separating
interpretation from decision inside P1's conversion loss, with its sign structure (L_dec signed, bounded by d_H;
belief-consistent agents have L_dec = 0); (2) the characterisation of the goal-uniform interpretation loss for hard
[0,1] goals as the Hilbert projective metric d_H = D_∞(p‖q) + D_∞(q‖p), with two-action tightness and the failure of
each one-sided order — the interpretation analogue of R = C_∞; (3) the α-interpolating bound with the same
structure as the α-control bound; (4) the decision-relevant divergence d_S = d_H(Sᵀp, Sᵀq); (5) a measurement
protocol with paired estimators that satisfy the identity exactly, a non-identifiability result showing elicitation
is needed, and coverage checks. We did not find (2) stated, but the steps are elementary (one-sided ratio bounds are
standard in DP and robust Bayes), so it should be presented as a short characterisation, not a deep theorem.
The identity itself is bookkeeping (like P1's and P4's decompositions) and must not be called a main result.

## 8. Lean coverage (`lean/MTI/MTI/Interp.lean`, namespace `MTI.Interp`)

| Statement | Lean |
|---|---|
| Thm 1 identity + signs | `interp_identity` |
| s_q ≤ s*, s ≤ s*, belief-consistent ⇒ s = s_q, joint-weight value = P1 success | `sqv_le_bv`, `sav_le_bv`, `sav_consistent`, `sav_eq_success` |
| Thm 2 per history (every action), averaged, decision-gain bound | `val_le_mul`, `hilbert_bound`, `interp_bound_avg`, `agent_gain_avg` |
| Thm 3 tightness (two actions) | `hilbert_tight` |
| Thm 4 goal-dependent bound | `goal_bound` |
| Cor 2 wrong prior | `wrong_prior_ratio` |
| Prop 6 Bregman form | `regret_bregman` |

Paper proofs only: Prop 1(iv), Prop 2 (numeric counterexamples), Thm 5 (Hölder), TV/KL bounds, Prop 7, Prop 8.

## 9. Open problems

* Sequential pipelines: when actions also act as experiments (Battleship shots), interpretation errors change the
  *future* history; a per-round identity holds, but the attribution of downstream acquisition loss to an earlier
  interpretation error needs a counterfactual definition.
* Computation-bounded interpretation: replace p_h by the best belief computable in time T (P4's Γ*_T) to separate
  "could not compute the posterior" from "computed it wrongly".
* Sharper average-case conversion from KL to control bits (the TV route ignores the goal).
