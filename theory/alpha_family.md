# The α-family theorem: what singles out revealable information

*Phase A, item 3 of `ROADMAP.md` (§2.1). Status: all statements proved below; the finite ones are
also proved in Lean (`lean/MTI/MTI/Alpha.lean`); every claim was first tested numerically
(`papers/p1_theory/scripts/alpha_family.py`, output in `papers/p1_theory/scripts/out/alpha_family.json`,
all 34 checks pass).*

**Summary.**

1. **The proposed axioms do not pick out R.** Additivity over independent experiments, monotonicity under
   garbling and the 1-bit normalisation hold for every Sibson/Rényi capacity C_α, α ∈ (0,∞]. They also
   hold for "log of the number of distinguishable worlds" and for every convex combination of these
   functionals. These solutions differ from one another, and they do not even rank experiments the same
   way (Theorem A).
2. **Operational characterisation.** R = C_∞ = log Λ is the *least* functional that bounds one-shot
   control for every goal and prior. It is attained by identification under a uniform prior, and also
   under *every* full-support prior. With k actions the exact bound is log Λ_k, where Λ_k comes from the
   best k-row sub-experiment, and Λ_2 = 1 + (max total variation). For each α < ∞, C_α fails as a
   goal-uniform bound, and the failure is unbounded: no constant factor or additive slack repairs it
   (Theorem B).
3. **One family, two regimes.** For every α > 1 and every agent, Γ ≤ C_α + log(1/s)/(α−1)
   (Theorem C). Over n independent uses this gives the following. With no reliability requirement the
   best control is exactly n·C_∞. With success held above any fixed σ > 0 the best control rate is
   exactly C_1, the Shannon capacity (Theorem D). The reliability requirement selects the order α.
4. **Battleship.** A noiseless yes/no question and a noiseless 3-outcome shot (miss/hit/sunk) collapse
   the family: every C_α is 1 bit, respectively log₂3 bits. A *fogged* shot (hit/miss/unseen, splash seen
   with probability β) separates them: C_α = (α/(α−1)) log₂(1−β+β·2^{(α−1)/α}), running from β up to
   log₂(1+β). A *lying spotter* (binary symmetric, ε = 0.1) has more R but less Shannon capacity than
   the fogged shot with β = 0.6. The two regimes therefore disagree about which instrument is better.

---

## 1. Setting and definitions

All sets are finite. An **experiment** (channel) is P : Θ → Δ(Y), written P(y|θ) or P_θ. Logs are
base 2. Agent–world systems (π, A, S, P, Q), success s, blind value s₀, Bayes value s* and control
Γ = log(s/s₀) are as in P1 (`sec_model.tex`, Def. 1–3). Λ(P) = Σ_y max_θ P(y|θ), R(P) = log Λ(P).

**Rényi divergence** of order α ∈ (0,1)∪(1,∞): D_α(p‖q) = (α−1)^{-1} log Σ_y p(y)^α q(y)^{1−α};
D_1 = Kullback–Leibler, D_∞(p‖q) = log max_y p(y)/q(y). It satisfies data processing
(D_α(pK‖qK) ≤ D_α(p‖q) for every stochastic K) and additivity over products, for all α ∈ [0,∞]
(van Erven and Harremoës 2014).

**Sibson's α-mutual information** (Sibson 1969; Verdú 2015):

  I_α(π, P) = min_Q D_α(π⊗P ‖ π×Q) = (α/(α−1)) log Σ_y ( Σ_θ π(θ) P(y|θ)^α )^{1/α},

with I_1 = Shannon mutual information and I_∞(π,P) = log Σ_y max_{θ∈supp π} P(y|θ).

**α-capacity** C_α(P) = max_π I_α(π,P). For finite alphabets and every α > 0 it equals the **Rényi
radius**, C_α(P) = min_Q max_θ D_α(P_θ‖Q), and it coincides with the maximised Arimoto and
Augustin–Csiszár informations (Csiszár 1995, Prop. 1; Nakiboğlu 2019, Thm. 1). C_1 is Shannon capacity
and C_∞ = log Λ = R. The map α ↦ C_α is nondecreasing on [0,∞], and for finite channels it is continuous
on (0,∞] (Nakiboğlu 2019, Lemma 15(a),(f)). So

  **C_1 ≤ C_α ≤ C_β ≤ C_∞ = R  for 1 ≤ α ≤ β ≤ ∞.**   (1)

**Axioms** for a functional F on finite experiments (all input and output sets):

* (A0) *relabelling and duplication*: F is invariant under relabelling Θ or Y, and under adding or
  removing a world whose row duplicates an existing row;
* (A1) *additivity*: F(P⊗P′) = F(P) + F(P′), where (P⊗P′)(y,y′|θ,θ′) = P(y|θ)P′(y′|θ′);
* (A2) *garbling monotonicity*: F(PK) ≤ F(P) for every stochastic K : Y → Δ(Z);
* (A3) *normalisation*: F(Id₂) = 1, where Id₂ is the noiseless yes/no question.

---

## 2. Theorem A — the axioms admit a continuum of solutions

**Theorem A.**
(i) For every α ∈ (0,∞], C_α satisfies (A0)–(A3).
(ii) U(P) := log(number of distinct rows of P) satisfies (A0)–(A3).
(iii) The solution set of (A0)–(A3) is convex. So λC_α + (1−λ)C_β, λC_∞ + (1−λ)U, etc. are all solutions.
(iv) Every solution satisfies 0 ≤ F ≤ U. U is the largest solution.
(v) The solutions are pairwise distinct. For the fogged shot BEC_β (0<β<1), α ↦ C_α(BEC_β) is strictly
increasing on [1,∞] while U(BEC_β) = 1.
(vi) Solutions do not induce the same order on experiments. C_1(BSC_{0.1}) = 0.531 < 0.600 = C_1(BEC_{0.6}),
but C_∞(BSC_{0.1}) = 0.848 > 0.678 = C_∞(BEC_{0.6}). The crossover is at α* ≈ 1.354.

*Proof.* (i) (A0) is clear from the radius form: a duplicated row does not change max_θ. (A3): for a point
mass, D_α(δ_x‖Q) = −log Q(x) for every α, so C_α(Id₂) = min_Q max_x (−log Q(x)) = log 2 = 1.
(A2): by data processing, max_θ D_α(P_θK‖QK) ≤ max_θ D_α(P_θ‖Q). Minimising the right side over Q and
noting that QK is one candidate on the left gives C_α(PK) ≤ C_α(P).
(A1), "≥": for a product prior the Sibson closed form factorises,
Σ_{y,y′}(Σ_{θ,θ′}π(θ)π′(θ′)P^α P′^α)^{1/α} = [Σ_y(Σ_θ πP^α)^{1/α}]·[Σ_{y′}(Σ_{θ′}π′P′^α)^{1/α}],
so I_α(π⊗π′, P⊗P′) = I_α(π,P) + I_α(π′,P′). Maximise over π, π′.
(A1), "≤": let Q*, Q′* be optimal radius centres. Then
C_α(P⊗P′) ≤ max_{θ,θ′} D_α(P_θ⊗P′_{θ′} ‖ Q*⊗Q′*) = max_θ D_α(P_θ‖Q*) + max_{θ′} D_α(P′_{θ′}‖Q′*) = C_α(P) + C_α(P′),
using additivity of D_α over products. (α = 1 is the classical case; α = ∞ is direct from Λ(P⊗P′) = Λ(P)Λ(P′),
Lean `revelation_tensor`.) Additivity of the Rényi capacity was first noted by Gallager (1965, Thm. 5)
in E₀ form; see Nakiboğlu (2019, Lemma 22).
(ii) The rows of P⊗P′ are distinct exactly when the pairs are distinct, so counts multiply. Garbling can
merge rows but never split them. Id₂ has 2 rows. Duplication does not change the count.
(iii) (A1) is linear, (A2) is preserved by nonnegative combinations, and (A3) is affine.
(iv) Let f(m) = F(Id_m). By (A0) and (A1), f(mn) = f(m) + f(n), since Id_m⊗Id_n ≅ Id_{mn}. Id_m with
one row duplicated is a garbling of Id_{m+1} (merge outputs m and m+1). So by (A0) and (A2),
f(m) ≤ f(m+1). A nondecreasing, completely additive f with f(2) = 1 is log₂: for 2^j ≤ m^k < 2^{j+1}
one gets j ≤ k f(m) ≤ j+1, so f(m) = log₂ m. Now take any P with m distinct rows. After removing
duplicates (A0) it is P̃ = Id_m·P̃, a garbling of Id_m, so F(P) ≤ log m = U(P). Every P also garbles to a
constant channel, which by (A0) is ≅ Id₁, and f(1) = 0. Hence F ≥ 0.
(v) By symmetry and quasi-concavity of I_α in π (for α ≥ 1, Σ_y(Σ_θ πP^α)^{1/α} is concave in π),
the uniform prior is optimal. This gives C_α(BEC_β) = (1/t) log(1−β+β2^t) with t = (α−1)/α ∈ (0,1].
This is K(t)/t for the cumulant generating function K(t) = log E 2^{tB}, B ~ Bernoulli(β). K is convex
with K(0) = 0, and strictly convex because B is not constant, so K(t)/t is strictly increasing. The limit
t → 0 gives β = C_1.
(vi) Closed forms: C_α(BSC_ε) = 1 + (α−1)^{-1} log((1−ε)^α + ε^α) and C_α(BEC_β) as in (v). Evaluate. ∎

**Lean.** `revelation_tensor`, `R_tensor` (A1 for R); `revelation_garble_le` (Budget.lean),
`R_garble_le` (A2 for R); `revelation_id_bool` (A3 for R). The counterexample for Shannon capacity is
formalised directly: `mutualInfo_bec`, `bec_shannon_lt_R` and `noiseless_shannon_eq_R` show that on the
fogged shot every prior gives mutual information ≤ β bits < log₂(1+β) = R, while on Id₂ both give 1 bit.
General additivity and garbling monotonicity of C_1 and C_α are cited, not formalised.

**Consequence.** "R is the only quantity satisfying additivity, garbling monotonicity and 1-bit
normalisation" is false. Adding validity as a control bound (F ≥ R) does not rescue it either. U and
every λR + (1−λ)U are valid, additive, monotone and normalised. What pins R down is *minimality*:
exactness for the most favourable goal. That is Theorem B.

---

## 3. Theorem B — operational characterisation of C_∞

For an experiment P define the **goal-uniform attainable control**

  G(P) = sup { Γ*(S,P,π) : finite A, S : Θ×A → [0,1], prior π with s₀ > 0 },

and, for k ≥ 1, G_k(P) as the same supremum over action sets with |A| ≤ k. Let

  Λ_k(P) = max_{T⊆Θ, |T|≤k} Σ_y max_{θ∈T} P(y|θ).

**Theorem B.**
(i) *(Known.)* G(P) = C_∞(P) = log Λ(P). The supremum is attained by identification
(A = Θ, S = 1[a=θ]) under the uniform prior.
(ii) *(Known.)* For every prior π with full support, sup_{A,S} Γ*(S,P,π) = C_∞(P). It is attained by
the weighted identification goal S(θ,a) = (π_min/π(θ))·1[a=θ] ∈ [0,1].
(iii) *(Action-channel form and k-action refinement.)* For every policy Q,
s ≤ s₀ · Λ(P∘Q), where P∘Q : Θ → Δ(A) is the world-to-action channel. Consequently
G_k(P) = log Λ_k(P). In particular G_1 = 0, G_2(P) = log(1 + max_{θ,θ′} TV(P_θ,P_{θ′})),
G_k ≤ log k, and G_k = G for k ≥ min(|Θ|,|Y|).
(iv) *(Least valid bound; the α-family threshold.)* Call F a valid one-shot control bound if
Γ*(S,P,π) ≤ F(P) for all systems. F is valid iff F ≥ C_∞, so C_∞ is the least valid bound. It already
is the least F that is valid for identification goals under uniform priors. Among
{C_α : α ∈ (0,∞]} only α = ∞ is valid. For every α ∈ [1,∞) and every κ, c ≥ 0 there is an experiment
and a goal with Γ* > κ·C_α(P) + c.
(v) *(Interpolation.)* For α ∈ (1,∞) and N distinct rows, C_∞ − C_α ≤ (log N − C_∞)/(α−1).

*Proof.* (i) The upper bound Γ* ≤ R is T1 (Alvim et al. 2012, Thm. 5.1, the "Miracle" theorem; P1
Thm. 1). Attainment: with π uniform and S identification, s₀ = 1/|Θ|, and the maximum-likelihood
policy gives s* = |Θ|^{-1} Σ_y max_θ P(y|θ) = Λ s₀ (Braun et al. 2009; P1 Prop. `tight-any`;
Lean `ml_attains`, `revelation_isGreatest`).
(ii) With m = π_min, Σ_θ π(θ)S(θ,a) = π(a)·m/π(a) = m for every a, so s₀ = m. The ML policy
g(y) = argmax_θ P(y|θ) gives s = Σ_y π(g(y))P(g(y)|y)·m/π(g(y)) = mΛ. This is the gain function g_π of
Alvim et al. (2014). Lean `prior_uniform_attains`.
(iii) Write s = Σ_a Σ_θ π(θ)S(θ,a)(P∘Q)(a|θ). Bound (P∘Q)(a|θ) by max_θ′(P∘Q)(a|θ′) and use
Σ_θ π(θ)S(θ,a) ≤ s₀ to get s ≤ s₀ Σ_a max_θ (P∘Q)(a|θ) = s₀ Λ(P∘Q). (Since P∘Q is a garbling of P,
this re-proves T1.) Choose θ_a ∈ argmax_θ (P∘Q)(a|θ). Then
Λ(P∘Q) = Σ_a Σ_y P(y|θ_a)Q(a|y) ≤ Σ_y max_a P(y|θ_a) Σ_a Q(a|y) = Λ(P|_{{θ_a}}) ≤ Λ_k.
Attainment: identification on the best T (|T| = k) under the uniform prior on T gives exactly Λ(P|_T)
(Lean `kAction_attained`). For two rows, Σ_y max(p,q) = Σ_y (p+q+|p−q|)/2 = 1 + TV (Lean
`revelation_two_rows`). Λ_k ≤ k because each row sums to 1 (Lean `kAction_card`). For k ≥ |Y|, the set
of column maximisers has ≤ |Y| elements and attains Λ. Lean: `success_le_blind_mul_revelation_garble`,
`revelation_garble_le_sub`, `kAction_bound`.
(iv) Validity of F ⇔ F ≥ G = C_∞ by (i). By (i) the identification goals alone force F ≥ C_∞. C_∞ is
valid by T1. For the threshold, use the **M-ary erasure experiment** E_{M,β}: it reveals θ ∈ [M] with
probability β and otherwise outputs "?". By symmetry, as in A(v), C_α(E_{M,β}) =
(α/(α−1)) log(1−β+βM^{(α−1)/α}) for α > 1, C_1 = β log M, and C_∞ = log(1+β(M−1)). For α > 1 take
β = M^{−(α−1)/α}: C_α = (α/(α−1)) log(2−β) < α/(α−1) stays bounded, while C_∞ ≥ log(βM) =
(log M)/α → ∞. For α = 1 take β = 1/log M: C_1 = 1, while C_∞ ≥ log(M/log M) → ∞. In either case
C_∞ − κC_α − c → ∞, and by (i) some goal attains Γ* = C_∞. (Numerics: C_∞/C_1 = 2.25, 5.04, 12.0, 27.0
for M = 2⁴, 2⁸, 2¹⁶, 2³²; C_∞/C_2 = 1.39 … 8.0.)
(v) Take the uniform prior over the N distinct rows. Since (Σ_θ N^{-1}P(y|θ)^α)^{1/α} ≥ N^{−1/α} max_θ P(y|θ),
C_α ≥ I_α(unif) ≥ (α/(α−1))(log Λ − (log N)/α). Rearrange. ∎

**What (iv) says, honestly.** Once (i) is known, "C_∞ is the least valid bound" is immediate. It is
the definitional form of goal-uniformity. The content lies elsewhere. First, it is exactness
(minimality), not additivity, monotonicity or normalisation, that selects R (Theorem A). Second, the
selection is sharp within the α-family: no finite order is valid even up to constants. Third, the
refined classes (fixed full-support prior; k actions) keep the same structure, with Λ_k replacing Λ.

---

## 4. Theorem C — the α-control bound

**Theorem C.** Let α ∈ (1,∞]. For every system (π, A, S, P) with s₀ > 0 and every policy Q with
success s > 0,

  Γ = log(s/s₀) ≤ I_α(π,P) + (α−1)^{-1} log(1/s) ≤ C_α(P) + (α−1)^{-1} log(1/s),   (2)

equivalently s ≤ (s₀ 2^{I_α(π,P)})^{(α−1)/α}. If s = 1, then log(1/s₀) ≤ I_α(π,P) for every α ∈ (0,∞].

*Proof.* Let Q_Y attain the minimum in Sibson's I_α = min_{Q_Y} D_α(π⊗P‖π×Q_Y). Push both measures
through the kernel (θ,y) ↦ Z ∈ {0,1} with Pr(Z=1|θ,y) = Σ_a Q(a|y)S(θ,a). Under π⊗P, Pr(Z=1) = s.
Under π×Q_Y, Pr(Z=1) = q := Σ_y Q_Y(y)Σ_a Q(a|y)Σ_θ π(θ)S(θ,a) ≤ s₀, since θ is independent of the
action and each Σ_θ πS(·,a) ≤ s₀. By data processing, I_α ≥ d_α(s‖q), the binary Rényi divergence.
For α ∈ (1,∞),
d_α(s‖q) = (α−1)^{-1} log(s^α q^{1−α} + (1−s)^α(1−q)^{1−α}) ≥ (α−1)^{-1} log(s^α q^{1−α})
= (α/(α−1)) log s + log(1/q) ≥ log(s/s₀) − (α−1)^{-1} log(1/s).
If q = 0 the divergence is +∞. For α = ∞, d_∞(s‖q) ≥ log(s/q) ≥ log(s/s₀). Finally I_α ≤ C_α.
For s = 1 and α ∈ (0,1), d_α(1‖q) = (α−1)^{-1} log q^{1−α} = log(1/q) ≥ log(1/s₀). ∎

*Remarks.* α = ∞ is T1, with Λ taken over the support of π. Letting α ↓ 1 makes (2) vacuous unless
s = 1. The average-case companion at α = 1 is the Fano-type bound d(s‖s₀) ≤ I (P1 Prop. `fano`).
The proof is the Polyanskiy–Verdú (2010) derivation of Arimoto's (1973) converse. It is the same
data-processing step that Sason and Verdú (2018) use for M-ary hypothesis testing. What is added here is
that it holds for *arbitrary* [0,1] gain functions, with the blind value s₀ in place of 1/M. This is a
routine extension. Its value is that the one-shot theory then *contains* the rate theory (Theorem D).
Numerically, (2) held on 34,332 random (system, policy, α) instances, with maximal slack violation
4.9e−32 (rounding).

---

## 5. Theorem D — two levels: C_∞ for one-shot control, C_1 for reliable rates

Let P^{⊗n} be n independent uses of P on n independent world components: worlds Θ^n, observations Y^n,
and arbitrary priors and goals on Θ^n. Define, for σ ∈ (0,1),

  G_n = sup_{S,π} Γ*(S,P^{⊗n},π),   G_n(σ) = sup { Γ*(S,P^{⊗n},π) : s*(S,P^{⊗n},π) ≥ σ }.

**Theorem D.**
(a) G_n = n·C_∞(P) for every n. There is no reliability constraint here, and the optimum has
s* = Λ^n/|Θ|^n.
(b) For every σ ∈ (0,1), lim_{n→∞} G_n(σ)/n = C_1(P), the Shannon capacity of P viewed as a channel
from worlds to observations.
(c) (Converse trade-off.) If s* ≥ 2^{−nδ}, then Γ*/n ≤ min{ C_∞, inf_{α>1} [C_α + δ/(α−1)] }. The
right side runs from C_1 at δ = 0 up to C_∞.

*Proof.* (a) Λ(P^{⊗n}) = Λ(P)^n (Lean `revelation_tensor`), combined with Theorem B(i).
(b) *Converse.* By (2) and A(i), for every α > 1,
Γ* ≤ I_α(π,P^{⊗n}) + (α−1)^{-1} log(1/σ) ≤ n C_α(P) + (α−1)^{-1} log(1/σ). Hence limsup G_n(σ)/n ≤ C_α
for every α > 1, and C_α ↓ C_1 as α ↓ 1 (continuity, Nakiboğlu 2019, Lemma 15(f)).
*Achievability.* Fix R < C_1 and ε ≤ 1−σ. By Shannon's channel coding theorem (Shannon 1948), for large n
there are codewords θ^n(1), …, θ^n(M) ∈ Θ^n with M ≥ 2^{nR} and average decoding error ≤ ε. Take
π uniform on the codewords, A = [M] and S(θ^n, m) = 1[θ^n = θ^n(m)]. Then s₀ = 1/M and s* ≥ 1−ε ≥ σ,
so Γ* ≥ nR + log σ. Hence liminf G_n(σ)/n ≥ R for every R < C_1.
(c) Apply (2) with log(1/s) ≤ nδ and divide by n. Use T1 for the C_∞ cap. ∎

*Reading.* The prior is the analyst's to choose in the goal-uniform supremum. In (b) the codebook enters
as the support of the prior, not as an encoder. The agent still has no encoder. One family covers the
regimes, and the reliability demanded selects the order:

| reliability demanded | governing quantity | where |
|---|---|---|
| none (one shot, or success allowed to vanish) | C_∞ = R | B(i), D(a) |
| s ≥ 2^{−nδ} | inf_α C_α + δ/(α−1) | D(c) (converse) |
| s ≥ σ > 0 fixed, n → ∞ | C_1 (Shannon) | D(b) |
| s = 1 exactly, one shot | inf_{α>0} C_α | C (last clause) |

What D does *not* cover is left to Phase B (another agent). It does not cover adaptive choice of
experiments for C_1; the C_∞ chain rule (P1 Thm. 3) covers adaptivity for C_∞. It does not cover worlds
that are not i.i.d. components. It does not prove achievability of the trade-off curve (c); for channel
codes the exponent of correct decoding above capacity is Dueck and Körner (1979), and relating it to
(c) is open here. It also does not cover the "no encoder" gap when the prior is fixed rather than
chosen.

Numbers (fogged shot, β = 0.6, C_1 = 0.600, C_∞ = 0.678). The per-use converse bound of (b) with
σ = 0.5 is 0.678, 0.647, 0.617, 0.606 and 0.601 at n = 10, 10², 10³, 10⁴ and 10⁶.

---

## 6. Battleship

World: the content of a cell (or of a set of cells). Prior: whatever the game state gives.

* **Yes/no question, noiseless** ("is there a ship at E5?"): P = Id₂. C_α = 1 bit for all α.
* **Shot, noiseless, 3 outcomes** (miss / hit / sunk). This is a deterministic channel f with 3 reachable
  outcomes. For any deterministic f with m outcomes, I_α(π) = H_{1/α}(f(θ)), the Rényi entropy of the
  outcome, so C_α = log m for all α ∈ (0,∞]. **Noiseless Battleship collapses the α-family.** Every
  member agrees, which is why the earlier P1 examples could not tell them apart.
* **Fogged shot** (hit / miss / unseen; the splash is seen with probability β): BEC_β,
  C_α = (α/(α−1)) log(1−β+β2^{(α−1)/α}). For β = 0.6:

  | α | 1 | 1.5 | 2 | 4 | 10 | ∞ |
  |---|---|---|---|---|---|---|
  | C_α (bits) | 0.600 | 0.627 | 0.641 | 0.660 | 0.671 | 0.678 |

  One shot: the goal "ship here or not?" under a 50/50 prior has s* = (1+β)/2 and Γ* = log₂(1+β) = 0.678 > C_1.
  *Shannon capacity does not bound one-shot control.* This is Lean `bec_shannon_lt_R`, for every β ∈ (0,1).
* **Lying spotter** (reports the wrong result with probability ε = 0.1): BSC_ε, C_α = 1 + (α−1)^{-1} log((1−ε)^α+ε^α):
  0.531 (α = 1), 0.649, 0.714, 0.797, 0.831, 0.848 (α = ∞).
* **Which instrument is better?** For one decisive shot, the spotter: R = 0.848 > 0.678. For a long
  campaign that must locate a fleet reliably, the fog: 0.600 > 0.531 bits per shot. The two regimes
  disagree for every α on either side of α* ≈ 1.354. No single number ranks instruments for both
  purposes. The α-family is the honest replacement.
* **Binary decisions** (fire / hold): with k = 2 actions the control gain factor is at most
  1 + max TV (Theorem B(iii)). For the fogged shot TV(ship, water) = β, so binary decisions already
  extract all of R. With |Θ| > 2 cell states (water / destroyer / carrier …) and a noisy report,
  Λ₂ < Λ in general, and a fire/hold decision cannot use all the revealable information.

---

## 7. Prior art and what is new

**Known, and cited as such.**
* Sibson's I_α and its maximisation; capacity = radius; coincidence of the Sibson, Arimoto and
  Augustin–Csiszár capacities (Sibson 1969; Csiszár 1995, Prop. 1; Verdú 2015; Nakiboğlu 2019, Thm. 1).
* Additivity of C_α over products (Gallager 1965, Thm. 5; Nakiboğlu 2019, Lemma 22). Data processing
  and product additivity of D_α (van Erven and Harremoës 2014). Monotonicity and continuity in α
  (Nakiboğlu 2019, Lemma 15). Hence Theorem A(i) is folklore.
* C_∞ as the goal-uniform maximum of multiplicative leakage. The uniform prior attains it (Braun,
  Chatzikokolakis and Palamidessi 2009). Every gain function is bounded by it, the "Miracle" theorem
  (Alvim, Chatzikokolakis, Palamidessi and Smith 2012, Thm. 5.1). Every full-support prior attains it,
  via g_π (Alvim et al. 2014). Book treatment: Alvim et al. 2020, Ch. 7. Guessing randomised functions
  U of X, with the same closed form ("maximal leakage" = Sibson I_∞): Issa, Wagner and Kamath 2020.
  **Theorem B(i),(ii) are these results in control language.**
* An α-family with operational meaning on the *soft-decision* side. Maximal α-leakage equals mutual
  information at α = 1, the Arimoto capacity of order α for α ∈ (1,∞), and maximal leakage at α = ∞
  (Liao, Kosut, Sankar and Calmon 2019). Maximal g-leakage, which maximal leakage upper-bounds even
  under multiple guesses, is due to Kurri, Sankar and Kosut (2024). These papers give each C_α a
  guessing interpretation through tunable α-loss. Our Theorem B instead says that, for *hard*
  [0,1]-valued goals (control), only α = ∞ is exact.
* The Rényi-divergence converse technique: Arimoto (1973); Polyanskiy and Verdú (2010); Sason and Verdú
  (2018). Shannon (1948) for achievability in D(b).
* The axiomatic QIF literature (Alvim et al. 2016) works with axioms on *vulnerabilities* (prior and
  posterior, for a fixed prior). It proves that measures satisfying them are g-vulnerabilities. Our
  axioms are on channel functionals (capacities), a different object. The two do not conflict.

**New in this note** (as far as the sources above show; we found no statement of items 2 and 4):
1. The explicit **non-uniqueness theorem** (A). The axioms admit a convex set of solutions containing
   every C_α, the distinguishable-worlds functional U and their mixtures. U is the largest solution
   under (A0). Solutions even disagree on the ordering of experiments (BSC/BEC reversal). Each piece is
   elementary; the point is that the claim in the review ("log Λ is the only quantity satisfying
   them") is refuted, with the exact structure of the failure.
2. The **action-channel bound** s ≤ s₀Λ(P∘Q), and the exact **k-action** goal-uniform control
   G_k = log Λ_k, with G_2 = log(1 + max TV). The proof is two lines from the Miracle argument, so it
   may be folklore; we did not find it.
3. The **α-control bound** (2) for arbitrary [0,1] gains with blind baseline. It is a routine extension
   of Polyanskiy–Verdú. The **sharp α-threshold** B(iv) (no finite order is valid, even up to constants)
   and the interpolation bound B(v) are elementary and new as stated.
4. The **two-level theorem** D in no-encoder control language. Control without a reliability constraint
   is n·C_∞; control with any fixed reliability has rate C_1; the reliability exponent interpolates.
   The ingredients are classical (Shannon; Arimoto; Polyanskiy–Verdú). The statement that the *same*
   goal-uniform control problem has value C_∞ or C_1 depending only on the reliability demanded, and
   that this is the precise sense of "R governs one-shot control, I governs rates", is our framing.
5. Lean formalisation of the finite statements (§8).

**What is *not* claimed.** We make no claim of a new coding theorem; Theorem D(b) is Shannon's theorem
seen through the goal-uniform supremum. We make no axiomatic uniqueness theorem for R from structural
axioms alone. We tried a flagged-mixture axiom, under which 2^F is affine for coin-flip-selected
experiments whose coin is observed (Λ satisfies this; C_1 and U do not). It gives F ≤ R on channels
that decompose into deterministic flagged mixtures with the same Λ, such as BSC. However, some
3-world channels do not decompose (rows (½,½,0), (0,½,½), (½,0,½), with Λ = 1.5). A total-variation
count shows that every flagged mixture of deterministic experiments that garbles to it has Λ ≥ 1.75.
A purely structural characterisation therefore remains open.

---

## 8. Lean coverage (`lean/MTI/MTI/Alpha.lean`, builds with no sorry and no native_decide)

| Statement | Lean name |
|---|---|
| Λ(P⊗P′) = Λ(P)Λ(P′); R additive | `revelation_tensor`, `R_tensor` (helper `colMax_tensor`, def `tensorChan`) |
| R garbling-monotone | `R_garble_le` (multiplicative: `revelation_garble_le`, Budget.lean) |
| Normalisation Λ(Id₂) = 2 | `revelation_id_bool` |
| s ≤ s₀·Λ(P∘Q) (action channel) | `success_le_blind_mul_revelation_garble` |
| Λ(P∘Q) ≤ Λ(P∘f) for some f : A → Θ | `revelation_garble_le_sub` |
| k-action bound / gain ≤ k | `kAction_bound`, `kAction_card`, `revelation_sub_le` |
| k-action bound attained | `kAction_attained` |
| Λ of two rows = 1 + TV | `revelation_two_rows` |
| Λ = max over (π,S,Q) of s/s₀ | `revelation_isGreatest` |
| every full-support prior attains Λ | `prior_uniform_attains` |
| fogged shot: Λ = 1+β; I(π,BEC) = β·h(π); I ≤ β bits < log₂(1+β) | `revelation_bec`, `mutualInfo_bec`, `bec_shannon_lt_R` |
| noiseless yes/no: I and R both 1 bit | `noiseless_shannon_eq_R` |

Not formalised: Rényi divergences, the general additivity and monotonicity of C_α, Theorem C,
Theorem D (needs Shannon's coding theorem), and B(iv)–(v). These are paper proofs, checked numerically.

---

## 9. Numerics (`alpha_family.py`; ~1 min; 34/34 checks pass)

* A: C_α(Id₂) = 1 for α ∈ {1, 1.5, 2, 4, 10, ∞}. Optimiser duality gap (radius − max-Sibson) ≤ 2e−6.
  Additivity on 150 random product pairs, max error 2.2e−5. Garbling monotonicity on 240 random
  garblings, no increase. U checks pass on 200 cases. The ordering (1) holds on 40 random channels.
* Battleship: the closed forms for BEC/BSC match the optimiser to 1e−5. Order reversal with α* = 1.3537.
  Identification on the fogged shot attains log₂1.6 = 0.678 > 0.6.
* B: s*/s₀ ≤ Λ on 3000 random systems (max excess 2e−16). Identification attains Λ; weighted
  identification attains Λ for random full-support priors. s*/s₀ ≤ Λ_k on 3000 random systems, attained
  by identification on the best k rows. Λ₂ = 1 + max TV (500 channels). Erasure-family ratios are
  unbounded.
* C: (2) on 34,332 instances (random and Bayes policies, α ∈ {1.01, …, 100}), max violation 4.9e−32.
  Interpolation bound B(v), max excess −5e−8. The s = 1 clause on 1,463 goals with s* = 1, α ∈ (0,1).
* D: Λ(P^n) = Λ(P)^n for n ≤ 4. The converse curve tends to C_1. The trade-off curve runs from C_1
  (δ = 0) to C_∞.

---

## References (each verified by web search on 2026-12-28)

* Alvim, Chatzikokolakis, Palamidessi, Smith. *Measuring information leakage using generalized gain functions.* CSF 2012, 265–279. doi:10.1109/CSF.2012.26 (Thm. 5.1 "Miracle"; Cor. 5.2 k-tries).
* Alvim, Chatzikokolakis, McIver, Morgan, Palamidessi, Smith. *Additive and multiplicative notions of leakage, and their capacities.* CSF 2014, 308–322. doi:10.1109/CSF.2014.29 (g_π; fixed-prior capacity).
* Alvim, Chatzikokolakis, McIver, Morgan, Palamidessi, Smith. *Axioms for information leakage.* CSF 2016, 77–92. doi:10.1109/CSF.2016.13.
* Alvim, Chatzikokolakis, McIver, Morgan, Palamidessi, Smith. *The Science of Quantitative Information Flow.* Springer 2020. doi:10.1007/978-3-319-96131-6 (Ch. 7: Thm. 7.2 uniform prior, Thm. 7.5 Miracle).
* Arimoto. *On the converse to the coding theorem for discrete memoryless channels.* IEEE TIT 19(3):357–359, 1973. doi:10.1109/TIT.1973.1055007.
* Braun, Chatzikokolakis, Palamidessi. *Quantitative notions of leakage for one-try attacks.* MFPS 2009, ENTCS 249:75–91. doi:10.1016/j.entcs.2009.07.085.
* Csiszár. *Generalized cutoff rates and Rényi's information measures.* IEEE TIT 41(1):26–34, 1995. doi:10.1109/18.370121.
* Dueck, Körner. *Reliability function of a discrete memoryless channel at rates above capacity.* IEEE TIT 25(1):82–85, 1979. doi:10.1109/TIT.1979.1056003.
* Gallager. *A simple derivation of the coding theorem and some applications.* IEEE TIT 11(1):3–18, 1965. doi:10.1109/TIT.1965.1053730.
* Issa, Wagner, Kamath. *An operational approach to information leakage.* IEEE TIT 66(3):1625–1657, 2020. doi:10.1109/TIT.2019.2962804.
* Kurri, Sankar, Kosut. *An operational approach to information leakage via generalized gain functions.* IEEE TIT 70(2):1349–1375, 2024. doi:10.1109/TIT.2023.3341148.
* Liao, Kosut, Sankar, du Pin Calmon. *Tunable measures for information leakage and applications to privacy-utility tradeoffs.* IEEE TIT 65(12):8043–8066, 2019. doi:10.1109/TIT.2019.2935768.
* Nakiboğlu. *The Rényi capacity and center.* IEEE TIT 65(2):841–860, 2019. doi:10.1109/TIT.2018.2861002 (Thm. 1, Lemma 15, Lemma 22).
* Polyanskiy, Verdú. *Arimoto channel coding converse and Rényi divergence.* Allerton 2010, 1327–1333. doi:10.1109/ALLERTON.2010.5707067.
* Sason, Verdú. *Arimoto–Rényi conditional entropy and Bayesian M-ary hypothesis testing.* IEEE TIT 64(1):4–25, 2018. doi:10.1109/TIT.2017.2757496.
* Shannon. *A mathematical theory of communication.* Bell Syst. Tech. J. 27, 1948.
* Sibson. *Information radius.* Z. Wahrscheinlichkeitstheorie verw. Geb. 14:149–160, 1969. doi:10.1007/BF00537520.
* van Erven, Harremoës. *Rényi divergence and Kullback–Leibler divergence.* IEEE TIT 60(7):3797–3820, 2014. doi:10.1109/TIT.2014.2320500.
* Verdú. *α-mutual information.* ITA 2015, 1–6. doi:10.1109/ITA.2015.7308959.
