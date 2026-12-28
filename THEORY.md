# A Mathematical Theory of Intelligence — core spec (v0)

Working title: **A Mathematical Theory of Intelligence**
Thesis: *Intelligence is the conversion of information about the world into control over the world.*
The fundamental problem: producing, exactly or approximately, a future selected by the agent,
through a world it does not fully know.

Shannon's move, replicated: the *content* of goals is irrelevant. A goal is any gain
function S : Θ × A → [0,1]. All results hold uniformly over goals.

All sets finite. log = log base 2 (bits) in the paper; Lean may use natural log or state
multiplicative forms (preferred: multiplicative forms, no logs needed).

## 1. Objects

- World states Θ (finite, nonempty), prior π : Θ → ℝ≥0, Σ π = 1.
- Actions A (finite, nonempty).
- Goal / gain function S : Θ → A → ℝ, 0 ≤ S ≤ 1 (success prob of action a in world θ).
- Experience channel: finite O, kernel P : Θ → O → ℝ≥0, Σ_o P θ o = 1.
  (Covers observation, instruction, training data, AND innate design: "nature and nurture".)
- Policy Q : O → A → ℝ≥0, Σ_a Q o a = 1 (randomised allowed).
- Success  s(P,Q) = Σ_θ π θ Σ_o P θ o Σ_a Q o a · S θ a.
- Blind value s₀ = max_a Σ_θ π θ · S θ a. (best success with no experience)
- Revealable information of the experience channel (what experience can reveal about the world;
  called maximal leakage / multiplicative Bayes capacity in quantitative information flow — we avoid
  the security connotation, since here the "secret" is the world and revealing it is the point):
  revelation factor Λ(P) = Σ_o max_θ P θ o.     R(P) = log Λ(P) bits.   Note 1 ≤ Λ(P) ≤ |O|.
- Control gained (bits):  Γ = log s − log s₀.
- Conversion efficiency η = Γ / R  (∈ (-∞,1] by Thm 1, when R>0).

## 2. Theorems (all to be machine-checked in Lean 4 + Mathlib)

**T1 (Experience theorem / "no control without information").**
No agent can gain more control than its experience can reveal about the world.
For every π, S, P, Q:  s(P,Q) ≤ Λ(P) · s₀.  Hence Γ ≤ R(P) ≤ log|O|.
Proof: s ≤ Σ_o max_a Σ_θ π θ P θ o S θ a ≤ Σ_o (max_θ' P θ' o) max_a Σ_θ π θ S θ a.
(Known in quantitative information flow as the multiplicative g-leakage capacity bound,
"miracle theorem", Alvim et al. 2012/2014; R(P) is the maximal leakage of Issa–Wagner–Kamath 2016/2020.
We reinterpret: the "adversary" is the agent, the "secret" is the world.)

**T1b (Corollary, cardinality form).** s ≤ |O| · s₀.

**T2 (Tightness / achievability).** For every k ∈ ℕ there is an environment with |O| = 2^k
(indeed Θ = A = O = Fin (2^k), uniform prior, P θ o = [o=θ], S θ a = [a=θ], Q o a = [a=o])
for which s = 1 = Λ(P)·s₀ = 2^k · 2^{-k}. Every bit of experience buys exactly one bit of control.

**T3 (Adaptive chain rule).** If experience is gathered in two stages,
P((o₁,o₂)|θ) = P₁ θ o₁ · P₂ (θ,o₁) o₂  (second channel may depend on first observation —
interaction/active learning), then  Λ(P) ≤ Λ(P₁) · max_{o₁} Λ(P₂(·,o₁)).
Hence R over n interaction rounds ≤ Σ_t max R_t ≤ n log|O_round|.
(Corollary: in Wordle, each guess reveals ≤ log₂ 243 ≈ 7.92 bits; after t guesses
win probability ≤ 243^t / 2315 under the uniform prior on the 2315 answers.)

**T4 (Action theorem / control converse).** World known, action→outcome channel
W : A → Y → ℝ≥0 (stochastic). Goal g drawn uniformly from a set G ⊆ Y, |G| = M ≥ 1;
agent knows g, uses Q : Y → A → ℝ≥0. Success = (1/M) Σ_{g∈G} Σ_a Q g a W a g
 ≤ (1/M) Σ_{y} max_a W a y =: 2^{C∞(W)}/M.
"An agent cannot reliably steer the world to more than 2^{C∞} distinct futures."
(C∞ = max-capacity / Rényi-∞ capacity of the world as a channel.)

**T5 (Learning theorem, Bayes mixture).** Finite hypothesis class Θ of sequence models
P_θ over X^n (any finite type for sequences), prior π with π θ > 0, mixture ξ = Σ π θ P_θ.
For all θ and all x: ξ x ≥ π θ · P_θ x; hence −log ξ x ≤ −log P_θ x + log(1/π θ).
(The price of not knowing the world = its description length under the prior.)

**T5b (Learning converse).** If M worlds are deterministic and distinguishable (P_θ = δ_{x_θ},
x_θ distinct), then for every predictor q (a probability distribution on sequences),
∃ θ with q(x_θ) ≤ 1/M, i.e. regret ≥ log M. Matches T5 with uniform prior.

## 3. Measurement (experiments)

For an agent in an environment with M equiprobable worlds and per-round observation alphabet:
- Γ_t = log₂( s_t / s₀ ), s_t = P(goal achieved by the action after t rounds of experience).
- Ceiling from T1+T3: Γ_t ≤ min( log₂(1/s₀), Σ_{r≤t} log₂|O_r| ).
- Decomposition for agents whose histories are visible:
  acquisition: I_t = log₂( M / |C_t| ) (C_t = worlds consistent with history; info acquired),
  conversion: Γ_t vs I_t (Bayes-rational action on uniform posterior gives s=1/|C_t| ⇒ Γ_t = I_t).
- Forensics: if observed s₀^emp > s₀ (e.g. first-try Wordle wins), T1 implies ≥ log₂(s^emp/s₀)
  bits of *out-of-game* information (prior knowledge, spoilers, cheating, reporting bias).

## 4. Out of scope / open problem
Pricing computation (a resource-bounded T1). Conjecture form only; no claim of proof.
