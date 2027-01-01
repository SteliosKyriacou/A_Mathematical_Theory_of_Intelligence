# V3 plan: *A Mathematical Theory of Intelligence* — Theory (T) and Application (A)

Status: planning document, branch `V3` (worktree `/home/stelios/repos/mti-v3`). No AI subject has been run for V3.
Inputs read (on `main`, Dec 31 2026): P1 (final), P4 (round-1 revision), P2, P3, `theory/alpha_family.md`,
`theory/interp/` + `lean/MTI/MTI/Interp.lean` (the interpretation note `theory/interpretation.md` was not yet
committed; its claims are taken from `Interp.lean` and `theory/interp/random_checks.py`, all 20 checks PASS),
`exp/{p3,p4,p2x,eng,p2e}` (incl. `exp/p2x/RESULTS.md`, `exp/p2e/{run.py,cost_estimate.py,COMMITMENTS.md}`;
`exp/p2e/PLAN.md` does not exist), every review in `reviews/` (rounds 1–4, P4 round 1), `ROADMAP.md`,
`reviews/AUTHOR_DECISIONS.md`.
Scripts written for this plan: `V3/scripts/power_v3.py` (power, → `out/power_v3.json`) and
`V3/scripts/cost_v3.py` (cost/time, → `out/cost_v3.json`). Both read only committed data and run in seconds.

---------------------------------------------------------------------------------------------------------------

## 0. The definition both papers serve (fixed by the author)

> **Intelligence is how well an agent turns what it can learn about the world into a better chance of reaching
> its goal.** It is measured as control Γ = log₂(s/s₀) in bits, it is bounded by revealable information — *no
> agent can gain more control than its experience can reveal about the world* — and it decomposes into separately
> measurable components, each in bits: **knowledge** (what the agent starts with), **acquisition** (choosing what
> to find out), **interpretation** (observation → belief), **decision** (belief → action), with **computation** as
> the resource that cuts across all four.

Paper T states this as a formal definition and proves every clause. Paper A measures every clause, component by
component, with probes that isolate one component at a time, and then checks that the components recombine on
full tasks.

### 0.1 The exact decomposition (the spine of V3)

Fix a task (Θ, π, A, S), an experiment menu with budget K, and an agent with experiment strategy τ, belief map
h ↦ q_h and (possibly randomized) policy. All successes are expectations under the reference prior π (the task
generator). Define the seven successes

| symbol | meaning | how it is obtained |
|---|---|---|
| s_∅ | success of the *ignorant reference* (best action under π_∅: the uniform/max-entropy prior over the published world space) | computed |
| s₀ | blind value under π (Bayes, no experience) | computed (exact or bracketed) |
| s*_K | best success of any strategy with budget K (attainable) | exact (DP/LP) or bracket [best reference, theorem ceiling] |
| s*(P_τ) | Bayes value of the agent's own transcript channel | exact posterior on the agent's transcripts |
| s_q | posterior value of the action that is optimal under the agent's *reported* belief q_h | belief report + exact posterior |
| s | agent's success | observed (Rao–Blackwellised: posterior-expected) |
| s_ρ | agent's success with K = 0 (knowledge probe) | observed |

Then, with K* = log₂(s₀/s_∅), Γ*_K = log₂(s*_K/s₀), L_acq = log₂(s*_K/s*(P_τ)), L_int = log₂(s*(P_τ)/s_q),
L_dec = log₂(s_q/s):

  **log₂(s/s_∅) = K* + Γ*_K − L_acq − L_int − L_dec**,  and Γ = log₂(s/s₀) = Γ*_K − L_acq − L_int − L_dec,

with L_acq ≥ 0, L_int ≥ 0, L_int + L_dec ≥ 0 (L_dec alone can be negative: "two wrongs make a right",
`theory/interp` example). At K = 0 the identity reduces to the knowledge probe: K := log₂(s_ρ/s_∅) =
K* − L_int⁽⁰⁾ − L_dec⁽⁰⁾, i.e. *the agent's knowledge is the interpretation of the null experiment*; the
shortfall K* − K is the price of a wrong prior. Computation indexes every optimum by a budget T
(s*_{K,T}, s*_T(P_τ), …), giving a price of computation per component, Δ_X(T) = (loss at T) − (loss at ∞) ≥ 0.
The identity itself is telescoping (Lean `interp_identity`, `control_decomposition`); the content is in the
bounds on each term (§1.2) and in the identification theorem (which observables identify which term).

---------------------------------------------------------------------------------------------------------------

## 1. Paper T — *A Mathematical Theory of Intelligence — Theory*

Venue-neutral, no length limit. Target ~70 pp main + ~45 pp supplement (estimate per section below).
Running example: Battleship throughout (1×5 strip, 5×5 mini-board with noisy answers, BattleshipQA 8×8), no
Wordle (author decision). Paper T contains **no AI-subject results**; empirical numbers appear only as synthetic,
exactly computed examples (mini-Battleship, random finite systems), so T is final before A's campaign ends.

### 1.1 Outline

| § | title | content | pp |
|---|---|---|---|
| 1 | Introduction | the definition verbatim; the four Shannon properties (unique quantity, exact, surprising, design principle — ROADMAP) and where T meets each; known-vs-new ledger in one table | 5 |
| 2 | Agent–world system | Def. system, success, blind value, Bayes value; reference vs ignorant prior; experiment strategies as trees (incl. private coins); resource classes (circuit size T, simulator calls k, memory M) | 5 |
| 3 | Control and its ceiling | T1, cardinality, attainable control, tightness, chain rules (fixed and variable length), coins, sequential/open-loop, action/steering, input–output, MI ≤ R, Fano, measurable worlds; Battleship ceiling | 8 |
| 4 | Why these quantities | uniqueness of Γ (log-ratio) + α-family theorem for R; two levels (C_∞ one-shot, C_1 reliable repetition) | 7 |
| 5 | The decomposition | the formal definition of intelligence as the profile (Γ; K, Γ*_K, L_acq, L_int, L_dec; T); exact identity; sign structure; zero-budget reduction (knowledge = interpretation of the null experiment); dual-role actions (shots that are both experiments and actions) | 6 |
| 6 | Knowledge | ignorant reference; knowledge theorem (K* ≤ R of the channel that produced the knowledge); certificates of outside knowledge (paper and statistical forms); wrong-prior propagation bound | 4 |
| 7 | Acquisition | Γ*_K ≤ R_K; value of r bits V(L) (LP, concavity, corner test, integrality gap, NP-hardness of menus); goal-dependent exploration; adaptivity; strip example | 7 |
| 8 | Interpretation | L_int ≥ 0; Hilbert-metric bound and tightness; goal-coarsened bound; α-interpretation bound; additive regret = Bregman of Bayes value, TV bounds; log-score (Shannon) decomposition; proper scoring | 6 |
| 9 | Decision | L_dec sign structure; belief-consistency ⇒ L_dec = 0; steering bound; decision under computation (inversion goal) | 3 |
| 10 | Computation | Γ*_T and its properties; simulator-priced control (adaptive Sauer–Shelah), exactness, Lipschitz needle, noisy calls; resource chain rule, irreducible experiments, exchange rates; memory (Raz parity world); oracle vs computation (conditional); component-wise price of computation | 9 |
| 11 | Rates in an uncooperative world | no-encoder model; coding theorem (converse ∀n, achievability, strong converse, failure under expected budget); cooperative bound; price of an indifferent world and its anatomy mapped onto the components; strict gap; matched points isolated; erasures; noisy probes; locality; adaptivity exponents; one-shot vs rates | 9 |
| 12 | Measurement theory | estimands; identification theorem; Rao–Blackwellised estimators; answer-luck adjustment; CIs (delta, exact, cluster bootstrap) and their coverage; bounds vs estimates for s*_K; binding-resource diagnostic with margins; certificates; sample-size formulas | 7 |
| 13 | Formalization | Lean scope table (exact statements), not-checked list, audit commands | 3 |
| 14 | Discussion | what is and is not new; open problems (structural uniqueness of R, R_M for natural classes, dependent components, per-letter exchange rates) | 2 |
| S | Supplement | full proofs (S1 Lean map, S2 uniqueness/α, S3 decomposition+knowledge, S4 value, S5 interpretation, S6 computation, S7 rates, S8 measurement incl. coverage simulations, S9 measurable extension) | 45 |

### 1.2 Theorem inventory (every statement, with status)

Status codes: **P1/P4/TH** = proved in that source (paper proof exists); **L:name** = Lean theorem (file letter:
T Theory, E Extensions, X Additions, D Adaptive, B Budget, S Battleship, L Alpha, K Coding, C Compute,
I Interp, new V = `lean/MTI/MTI/Decomp.lean` to be written); **known** = prior literature (cite, do not claim);
**NEED** = needs a proof written (difficulty e/m/h = easy/moderate/hard); **NEED-L** = paper proof exists, Lean
to be added; **CONJ** = conjecture/open, stated as such.

**§3 Control and its ceiling**

| # | statement | status | known / new |
|---|---|---|---|
| 3.1 | T1 experience theorem s ≤ Λ(P)s₀, Γ ≤ R | P1; L:T `experience_theorem`, E `experience_theorem_det`, X `control_le_revelation_log'` | known (Alvim et al. 2012 Thm 5.1) |
| 3.2 | cardinality 1 ≤ Λ ≤ min(\|O\|,\|Θ\|); deterministic Λ = \|f(Θ)\| | P1; L:T `one_le_revelation`, `revelation_le_card`, E `revelation_det` | known |
| 3.3 | attainable control s ≤ s* ≤ Λs₀, Bayes policy attains | P1; L:E `success_le_bayesValue`, `bayesValue_attained`, `bayesValue_le_revelation_mul` | known (g-leakage) |
| 3.4 | tightness T2; identification attains R for every channel | P1; L:T `tightness`, E `ml_attains` | known (Braun et al. 2009) |
| 3.5 | adaptive chain rule T3 (n rounds) | P1; L:T `chain_rule_bound`, `chain_rule_rounds`, X `chain_rule_rounds'` | known |
| 3.6 | variable-length tree chain rule (path maximum) | P1; L:D `revelation_tree_le`, `revelation_tree_le_paths`, `tree_experience_theorem` | known in essence; path form stated new in P1 |
| 3.7 | private randomness cannot buy revelation | P1; L:E `randomized_experience_theorem`, `revelation_coinMix_le` | new (elementary) |
| 3.8 | sequential/open-loop experience theorem | P1; L:D `sequential_experience_theorem` | new form |
| 3.9 | Battleship ceiling min(1,(2m+1)^t 2^q s₀) | P1; L:S `battleship_ceiling`, `battleship_ceiling_pow`, `shot_revelation_le`, `question_revelation_le_two` | new (instance) |
| 3.10 | action/steering theorem T4; input–output bound | P1; L:T `control_converse`, X `input_output_sharp` | known (T4); I/O new form |
| 3.11 | I(θ;O) ≤ R; generalized Fano kl(s‖s₀) ≤ I | P1 (paper only) | known (Verdú 2015; Chen et al. 2016) |
| 3.12 | T1 for arbitrary measurable Θ, A | P1 supplement (paper) | routine |
| 3.13 | learning theorem T5/T5b, Shtarkov identity R = minimax pointwise regret | P1; L:T `mixture_regret_bits`, `learning_converse`, E `nml_regret` | known — **move to supplement** (used only for the knowledge section's "description length" reading) |

**§4 Why these quantities**

| # | statement | status | known / new |
|---|---|---|---|
| 4.1 | **Uniqueness of Γ.** A control measure F(s, s₀) that (i) depends on the success ratio only through a monotone function, (ii) is additive over independent tasks played jointly (successes multiply), (iii) is normalized (doubling success = 1 bit) is F = log₂(s/s₀) | **NEED** (e: Cauchy equation with monotonicity) + **NEED-L** (m) | new as stated (standard functional-equation argument) |
| 4.2 | Axioms (additivity, garbling monotonicity, normalization) admit a convex continuum of solutions: every C_α, U, mixtures; BSC/BEC order reversal | TH-α Thm A, P1 `thm:nonunique`; L:L `revelation_tensor`, `R_garble_le`, `revelation_id_bool` (α = ∞ only) | new (non-uniqueness theorem); pieces folklore |
| 4.3 | What singles out R: C_∞ = goal-uniform maximum; full-support prior version; k-action form G_k = log Λ_k, G_2 = log(1+max TV) | TH-α Thm B, P1 `thm:charR`; L:L `revelation_isGreatest`, `prior_uniform_attains`, `kAction_bound`, `kAction_attained`, `revelation_two_rows` | (i),(ii) known (Braun 2009; Alvim 2012/2014; Issa–Wagner–Kamath 2020); k-action new or folklore |
| 4.4 | Sharp α-threshold: no finite order is a valid bound, even up to constants (erasure family); interpolation bound | TH-α B(iv),(v); numerics | new as stated (elementary) |
| 4.5 | α-control bound Γ ≤ I_α + log(1/s)/(α−1) | TH-α Thm C, P1 `thm:alphacontrol` (paper) | known (Esposito–Gastpar–Issa 2021 Cor 1) |
| 4.6 | Two levels: sup Γ* = nC_∞ (no reliability); rate → C_1 under fixed reliability σ; trade-off converse | TH-α Thm D, P1 `thm:twolevel`; (a) via L:L `revelation_tensor` | (a),(b) known for guessing (IWK 2020 Sec VI-A, Thm 12); control framing ours |
| 4.7 | Structural (axiomatic) characterization of R | **CONJ/open** (flagged-mixture axiom fails on a 3-world channel, TH-α §7) | open |

**§5 The decomposition (core of V3)**

| # | statement | status | known / new |
|---|---|---|---|
| 5.1 | Definition (Intelligence profile): (Γ; K, K*, Γ*_K, L_acq, L_int, L_dec) indexed by resources (K, T) | definition | new |
| 5.2 | **Exact decomposition identity** log₂(s/s_∅) = K* + Γ*_K − L_acq − L_int − L_dec; L_acq, L_int ≥ 0; L_int + L_dec ≥ 0 | TH-int; L:I `interp_identity`, `sqv_le_bv`, `sav_le_bv` (4-term); knowledge term **NEED-L** (e, extend `interp_identity`) | identity elementary; the 5-component structure is new |
| 5.3 | L_dec < 0 is possible (explicit instance); belief-consistent agents have L_dec = 0 | TH-int numerics (`negative_L_dec_example`); L:I `sav_consistent`; instance **NEED-L** (e, `norm_num`) | new |
| 5.4 | Zero-budget reduction: K = K* − L_int⁽⁰⁾ − L_dec⁽⁰⁾ | **NEED** (e) + NEED-L (e) | new |
| 5.5 | Computation-indexed identity: each term at budget T, per-component price Δ_X(T) ≥ 0, monotone in T, → 0 as T → ∞ for finite systems | P4 Prop `gT` (i)–(vi), L:C `control_decomposition`; per-component version **NEED** (e) | P4 new; component form new |
| 5.6 | **Dual-role actions.** For tasks whose experiments are also scored actions (Battleship shots), the per-step split charges exploration to "conversion" (round-2 P3 R2 M2). Define the decomposition at the level of the whole-game goal via the open-loop baseline s₀^OL (3.8) and prove the identity and signs there; show per-step G1 split is not a decomposition | **NEED** (m) | new; fixes a reviewed flaw |

**§6 Knowledge**

| # | statement | status | known / new |
|---|---|---|---|
| 6.1 | **Knowledge theorem.** Hierarchical world φ ~ μ, θ ~ π_φ; an agent whose state was formed from data D ~ P_D(·\|φ) (training, instruction, design) and then acts blind has E_φ s_ρ(φ) ≤ Λ(P_D)·s_∅, i.e. K ≤ K* ≤ R(P_D): no agent can know more than its past experience revealed | **NEED** (e: T1 on the meta-world with goal S̄(φ,a) = Σ_θ π_φ(θ)S(θ,a)) + **NEED-L** (e: instance of `experience_theorem`) | new framing; proof = T1 |
| 6.2 | Two-stage ceiling: log₂(s/s_∅) ≤ R(P_D) + R_K (knowledge then experience) | P1 certificate lemma (b); L:X `certificate_pre`, E `certificate` | proved P1 |
| 6.3 | Certificate of outside knowledge (paper form, both orders) and statistical form (one-sided lower confidence bound, i.i.d. items, Bayes s₀) | P1 `lem:certificate`, P4 `lem:p1-cert` (paper); L:E `certificate`, X `certificate_pre` | P1 (form corrected in round 2) |
| 6.4 | Wrong-prior propagation: a Bayesian updater with the correct likelihood and prior ρ has d_H(q_h,p_h) = d_H(ρ,π) on the common support for every history, hence L_int ≤ d_H(ρ,π) for every goal | L:I `wrong_prior_ratio` + `hilbert_bound`; composed statement **NEED-L** (e) | new |
| 6.5 | Knowledge as description length: K* vs −log π(θ) (T5 reading) | P1 T5 (supplement) | known; remark only |

**§7 Acquisition**

| # | statement | status | known / new |
|---|---|---|---|
| 7.1 | Γ*_K ≤ R_K := max_τ R(P_τ) ≤ path-max Σ log b_v | P1 (3.5, 3.6) | known |
| 7.2 | Γ*(S,P_τ) ≤ log₂(V(Λ(P_τ))/s₀): acquisition value is capped by the value of r bits | P1 Thm value (i) | P1 |
| 7.3 | Value of r bits: revelation principle → LP; concave, piecewise linear, V(L)/L nonincreasing; corner test; integrality gap (1−(1−1/b)^b)V(b) ≤ M(b) ≤ V(b); computing M(b) NP-hard | P1 `thm:value`; L:B `revelation_garble_le`, `bayes_recommendation`, `budget_value_le`, `budget_mix`, `det_channel_menu` | LP known (Wu–Wagner–Suh 2020); reading + gap new |
| 7.4 | Exact cases: identification V = min(1, L s₀); hidden-set member (K₄ instance); goal far from converse | P1 `prop:value-cases`; L:B `ident_value`, `subset_gap` | (a) known (Saeidian et al.) |
| 7.5 | Strip Battleship: one question attains 1 bit, one shot 0.585 or 0 | P1 §6.1; L:S `strip_*` | new instance |
| 7.6 | Goal-dependent exploration: "learn the world" optimal only for log-loss | P1 `prop:goaldep` | new (simple) |
| 7.7 | Adaptivity is first-order without an encoder (BSC): D* < D_na for k > 1; Chernoff vs KL exponents | P1 `prop:adaptivity`; L:K `bsc_chord_lower_bound`, `bsc_potential` | (iii) classical |
| 7.8 | Greedy acquisition guarantee for Γ*_K | **CONJ** — false in general (no adaptive submodularity for 0/1 goals); state the counterexample and the class where Golovin–Krause applies | known for specific objectives |

**§8 Interpretation** (from `theory/interp`, `Interp.lean`; the note `theory/interpretation.md` is being written by
another agent — integrate it when committed)

| # | statement | status | known / new |
|---|---|---|---|
| 8.1 | L_int ≥ 0; s_q ≤ s* | L:I `sqv_le_bv` | elementary |
| 8.2 | **Hilbert bound**: if p ≤ c₁q, q ≤ c₂p then every action's posterior value under q-optimality is ≥ (c₁c₂)⁻¹ × Bayes value; L_int ≤ E_h d_H(p_h,q_h) (and ≤ max); tight for two-action goals; one-sided D_∞ does not suffice | L:I `hilbert_bound`, `interp_bound_avg`, `agent_gain_avg`, `hilbert_tight`; one-sided failure numerics | new |
| 8.3 | Goal-coarsened bound d_S ≤ d_H (push-forward to decision-relevant events) | L:I `goal_bound`; coarsening numerics | new |
| 8.4 | α-interpretation bound L_int ≤ (1−1/a)D_a(p‖q) + (1−1/a)(1−1/b)D_b(q‖p) + (1−(1−1/a)(1−1/b))log(1/E_pS(a_q)) | numerics PASS (300k checks); **NEED** paper proof (m; expected in interpretation.md), no Lean | new |
| 8.5 | Additive regret = Bregman divergence of the Bayes value; ≤ 2TV; sup over goals ∈ [TV, 2TV] | L:I `regret_bregman`; TV statements **NEED** proof write-up (e) | Bregman form known (proper scoring); TV bounds new as stated |
| 8.6 | Log-score decomposition E[−log q_h(θ)] = H(θ) − I(θ;H) + E KL(p_h‖q_h) | numerics; **NEED** (e) | known (scoring-rule decomposition, cite Gneiting–Raftery 2007, DeGroot–Fienberg) |
| 8.7 | Proper scoring elicits q; the log score of reported beliefs identifies E KL; strategic reports cannot raise the score | known (cite) | known |

**§9 Decision**

| # | statement | status | known / new |
|---|---|---|---|
| 9.1 | L_int + L_dec ≥ 0; L_dec = 0 iff the action is q-optimal a.s. (under ties: q-optimal set) | L:I `sav_le_bv`, `sav_consistent`; "iff" **NEED** (e) | new (elementary) |
| 9.2 | Decision under bounded computation: inversion goal Γ*_T = n − log(1/s*_T); one-way ⇒ ω(log n) shortfall | P4 `lem:p1-inversion`, P1 §9 (paper) | conditional, known ingredients |
| 9.3 | Steering bound (outcome goals) C_∞(W) | = 3.10 | known |

**§10 Computation**

| # | statement | status | known / new |
|---|---|---|---|
| 10.1 | Γ*_T: monotone in T, ≤ Γ* ≤ R, ≥ 0 for T ≥ T₀, chain rule with experiments under (M3), decomposition identity | P4 `prop:gT`; L:C `chain_value_later`, `chain_value_earlier`, `chain_bayes_later`, `control_decomposition` | P4 new |
| 10.2 | Adaptive transcript count N_F(k) ≤ Σ_{i≤d} C(k,i)(ℓ−1)^i (Littlestone d) | P4 `thm:count`; L:C `card_image_run_le` (binary, deterministic) | known in essence (Rakhlin–Sridharan–Tewari) |
| 10.3 | Simulator-priced control Γ ≤ R_exp + R_sim(k) | P4 `thm:simpriced`; L:C `sim_priced_control` (deterministic, binary) | new |
| 10.4 | Exactness (identification attains Λ of the transcript channel) | P4 `prop:exact` | P4 |
| 10.5 | Lipschitz optimisation in control units (needle family only — round-1 P4 R1 M1) | P4 `cor:lip`; L:C `needle_ldim`, `needle_control` | known lower bound, control form new |
| 10.6 | Noisy calls Λ = 1 + B/(2δ), 1 + B/(σ√2π); quantiser count | P4 `prop:noise` | new (elementary) |
| 10.7 | Resource chain rule; irreducible experiments; exchange rates (with the non-vacuous erasure-identification instance) | P4 `thm:chain`, `cor:irreducible`, `cor:exchange`; two-block Lean (10.1) | new |
| 10.8 | Calls priced in computation (oracle substitution) | P4 `prop:callcost` | new |
| 10.9 | Memory binds while information does not (Raz parity world) | P4 `thm:memory` from Raz 2019 (known); Fourier lemma numerics | instance new, ingredients known |
| 10.10 | One oracle call worth more than any polynomial computation (one-way permutation) | P4 `prop:oracle` (sketch → **NEED** full proof, m) | conditional |
| 10.11 | Component-wise price of computation (acquisition: query choice is computation, P4 settled; interpretation; decision) | **NEED** (e–m) | new |
| 10.12 | R_M (memory) for natural goal classes with a chain rule; per-letter exchange rates → capacity ratios | **CONJ/open** (P4 G5, G7) | open |

**§11 Rates in an uncooperative world**

| # | statement | status | known / new |
|---|---|---|---|
| 11.1 | Local no-encoder model; D* convex, Fenchel form, product posteriors | P1 `def:uncoop`, `lem:rates-basic` | new model |
| 11.2 | **Uncooperative coding theorem**: converse ∀n (expected budget), achievability (hard budget, exponential), strong converse (hard budget), failure of (c) under expected budget | P1 `thm:coding`; L:K `lagrangian_converse`, `converse_convexity`, `MStrat.sim_dist/sim_cost/sim_WF`, `sum_resample`, `expected_budget_counterexample`, `noiseless_cell_lagrangian` | new (closest: active hypothesis testing, data-rate theorem) |
| 11.3 | Single-letter cooperative bound D* ≥ D_π(kC) | P1 `thm:coopbound` | known ingredients |
| 11.4 | Price of an indifferent world: anatomy kC − R_π(D) = Δ_drift + Δ_garble + Δ_mismatch | P1 `thm:anatomy` (identity; L:K `price_split` is `by ring` — do **not** call it a main result) | identity |
| 11.5 | **Anatomy ↔ components**: drift is rate-level acquisition loss, garble is rate-level interpretation+decision loss (information gathered but not used), mismatch is goal mismatch | **NEED** (e; identity + interpretation) | new reading |
| 11.6 | Strict gap from the first experiment unless π is capacity-achieving | P1 `cor:strictgap` | new |
| 11.7 | Matched points are isolated | P1 `prop:grv`; L:K `grv_garbling_strict`, `qary_grv_garbling_strict` | new (GRV 2003 cited accurately) |
| 11.8 | Erasures: the whole loss is garbling | P1 `prop:erasure`; L:K `erasure_converse`, `erasure_repeat_*` | new instance |
| 11.9 | Noisy probes: no reliable rate without an encoder | P1 `prop:noisy` | new |
| 11.10 | Locality creates the price (universal menus have none) | P1 `prop:universal` | new |
| 11.11 | One-shot ceiling never binds for reliable control | P1 `prop:oneshot-rates` | new |
| 11.12 | Exponents | P1 `thm:exponent` | known ingredients |
| 11.13 | Dependent components (Battleship tiles of one board) | **CONJ/open** (P1 `op:rates`) | open |

**§12 Measurement theory** (largely new; every item gets a script with PASS/FAIL checks)

| # | statement | status | known / new |
|---|---|---|---|
| 12.1 | Estimands: each component is a log-ratio of expectations of the seven successes of §0.1 | definition | new |
| 12.2 | **Identification theorem**: from (transcripts, actions, outcomes) only K*, Γ*_K, L_acq and L_int + L_dec ("conversion") are identified; L_int and L_dec separately require belief reports (two agents with equal transcripts and actions but different beliefs); K requires the zero-budget probe; Γ*_K is identified only by exact computation or by a theorem upper bound + an agent lower bound | **NEED** (e) + NEED-L for the finite non-identification instance (e) | new |
| 12.3 | **Rao–Blackwellised estimator**: replacing realised success by posterior-expected success E[S(θ,a)\|h] (exact posterior under the generator) is unbiased with variance ≤ the realised estimator's; per-item scores of probes are exact | **NEED** (e; law of total variance) + NEED-L finite unbiasedness (e; cf. `sav_eq_success`) | known principle; application new |
| 12.4 | **Answer-luck adjustment**: with persistent noisy answers, the luck-adjusted residual (subtract its conditional expectation given the questions asked) is unbiased for the model's skill and removes the per-model realisation bias found in round 4 (P3 R1 M1) | **NEED** (e) | new |
| 12.5 | CIs: delta method for log-ratios; exact (Clopper–Pearson-transformed) for binary s; cluster bootstrap over sessions; coverage table (mini-Battleship shows percentile-bootstrap undercoverage at n = 100 for near-zero L_int: 0.76–0.78 vs 0.95 — use BCa/exact) | **NEED** (m; simulation) | known methods; coverage study new |
| 12.6 | Bounds vs estimates for s*_K: upper bounds only from theorems (T1, V(L), DP) or exact computation; lower from reference agents; "information-limited" never issued from a lower bound | P4 `prop:diag` | P4 |
| 12.7 | Binding-resource diagnostic with margin ε (C1a non-inferiority, C1b below-ceiling, C2 effort gain, else *unresolved*) and its confusion matrix (n = 20 is unresolved ~90% of the time; posterior-scored probes need ~120 items at ε = 0.2 bits) | P4 `def:binding`, `prop:diag`, `diagnostic_power.py`; posterior-scored version **NEED** (e; numerics) | P4 + new |
| 12.8 | Sample-size formulas (full tasks: McNemar; probes: Rao–Blackwellised paired; Γ precision) | `V3/scripts/power_v3.py` | standard |

### 1.3 Lean plan for T (finite core)

Existing and reused unchanged: Theory, Extensions, Additions, Adaptive, Budget, Battleship, Alpha, Coding, Compute,
Interp (≈4,100 lines, no `sorry`/`native_decide`; Circuit.lean belongs to A). New file `Decomp.lean`
(namespace `MTI.Decomp`), estimated 300–450 lines: (V1) five-term identity with the knowledge term; (V2) knowledge
theorem as an instance of `experience_theorem` on a hierarchical world; (V3) zero-budget reduction; (V4)
wrong-prior bound L_int ≤ d_H(ρ,π) from `wrong_prior_ratio` + `hilbert_bound`; (V5) finite non-identification
instance for 12.2; (V6) Rao–Blackwell unbiasedness (finite); (V7) negative-L_dec instance; (V8, stretch)
uniqueness of Γ (monotone additive F on ratios, via Mathlib's monotone additive maps on ℝ). Not in Lean:
finite-α Rényi quantities, asymptotics (rates achievability, Shannon), Raz, measurable extension, CIs, the
α-interpretation bound. Build in the worktree with `lean/MTI/.lake/packages` symlinked to the main repo's and
`flock /home/stelios/.hermes/cache/scratch/mti-lake.lock`.

### 1.4 What is known vs new (for the ledger in §1 of T)

Known and cited as known: T1/attainable/Miracle (Alvim et al.), identification attainment (Braun et al.), maximal
leakage and its two regimes (Issa–Wagner–Kamath 2020), α-control (Esposito–Gastpar–Issa 2021), V(L) LP (Wu–Wagner–
Suh 2020), b-location gap (Cornuéjols et al.; Ageev–Sviridenko), adaptive Sauer–Shelah (Rakhlin–Sridharan–Tewari),
Raz parity, proper scoring rules, Shannon/Fano. New: the five-component profile and its identification theorem;
the knowledge theorem and wrong-prior propagation; the interpretation bounds (Hilbert/goal-coarsened/α); the
uncooperative coding theorem and the price of an indifferent world; simulator-priced control and the resource
chain rule; Rao–Blackwellised/luck-adjusted measurement; uniqueness of Γ as stated; the α non-uniqueness and
sharp-threshold statements. Round-4 lesson: the anatomy and the decomposition are identities — the claims of T
rest on the bounds and the coding theorem, not on the identities.

---------------------------------------------------------------------------------------------------------------

## 2. Paper A — *A Mathematical Theory of Intelligence — Application*

Organised **by component**. Each component section has (i) an isolating probe whose per-item score is computed
exactly from the exact posterior (no outcome noise), (ii) the theory prediction it tests, (iii) agents: 4 Claude
configurations, reference agents on every item, humans where data exist. Full tasks then test whether the
components measured in isolation recombine (the decomposition closure test). Target ~50 pp main + ~45 pp
appendices.

### 2.1 Outline

| § | title | content | pp |
|---|---|---|---|
| 1 | Introduction | definition, the five components, what is measured and how; summary of findings | 4 |
| 2 | Measurement protocol | estimands from T §12; Rao–Blackwellised scores; belief elicitation (proper log score, never graded); fresh-set commit–reveal; pre-registered hypotheses; audit | 5 |
| 3 | Tasks, priors, exact posteriors | Battleship (BattleshipQA generator), logic, noisy logic, control, hydraulics, Bézier airfoil, 90-parameter hydrofoil with full flow fields; s_∅, s₀, s*_K (exact or bracketed) per family; validation of posterior engines | 6 |
| 4 | Agents | models, harness, conditions; reference agents; humans (BattleshipQA) | 2 |
| 5 | Knowledge | zero-budget probe (blind action + prior belief); public vs fresh boards (outside-knowledge certificate) | 4 |
| 6 | Acquisition | exact answers + referee's Bayes decision; L_acq vs exact/bracketed s*_K; diminishing-returns ladder (V(L) shape) | 5 |
| 7 | Interpretation | evidence handed over; belief vs exact posterior (KL, decision-relevant L_int, calibration); noisy vs exact evidence; trusting/conservative signatures; Hilbert-bound check | 5 |
| 8 | Decision | exact posterior or world handed over; L_dec; design synthesis (logic netlists, controllers, airfoils/hydrofoils) | 4 |
| 9 | Computation | A vs B on every probe; reasoning effort (randomised, interleaved); simulator-call budget; per-component price of computation; binding-resource diagnostic | 5 |
| 10 | Full tasks | decomposition closure (probe-predicted vs observed Γ); Battleship humans vs agents on the same boards; engineering families incl. hydrofoil with fields; ceiling consistency | 7 |
| 11 | Audit and robustness | tool-call audit, incidents, sensitivity analyses, luck adjustment, session variance, perturbed-protocol regrading | 3 |
| 12 | Discussion | what each component tells a builder; limits | 2 |
| App | per-family specs, prompts, references, all cells, preregistration, deviations log, datasheet | 45 |

### 2.2 Families, agents, conditions

**Families** (codes used below; all referees exist and are reused, with the extensions of §2.6):

| code | family | world / prior | exact posterior | goal | referee |
|---|---|---|---|---|---|
| BS | Battleship 8×8, 4 ships (BattleshipQA generator, π_L exact) | 352 spans | exact factored enumeration (`exp/p3/battleship/bs_exact.py`) | G1 next shot hits; G2 sink all within 40 moves | `exp/p3/battleship/referee.py` |
| LG | digital logic (hidden Boolean function, 3-input netlists) | P2a generator | exact enumeration | functionally equivalent netlist (verified checker `Circuit.lean` `equiv_iff`) | `exp/eng/logic` (8801) |
| LGN | logic with noisy queries ε = 0.1 | as LG | exact | as LG | 8802 |
| CT | control (plant identification + controller design) | continuous; library | MC posterior with stated error (no exact) | spec met | 8803 |
| HY | hydraulics network | discrete grid | exact (`exp/p2x/hydraulics_post.py`) | spec met | 8804 |
| AF | Bézier camber+thickness airfoil (XFOIL) | 14,625-design library | library posterior (exact over the library) | spec met | 8805 |
| HF | 90-parameter B-spline hydrofoil, full flow fields (P2e) | 5-parameter world (ε, h, T, Ncrit, δ), 4,200-cell belief grid | grid/importance-sampling posterior with MC error | spec met | `exp/eng/airfoil_field` (8806) |

**Agents.** Four configurations at reasoning *medium*: claude-haiku-5-5 (H5), claude-sonnet-5-6 (S6),
claude-opus-5-6 (O6), claude-opus-5-5 (O5). claude-haiku-4-5 is dropped: it scored 0.025 pooled in P2a–d and its
"no extended thinking" confounds size, generation and thinking (round-4 P3 R1 M6, R2 M1). Reference agents
(exact Bayes, information-greedy, decision-greedy, one-step lookahead, posterior sampler, trusting/over-/under-
confident updaters, random) are run on **every** item at no API cost. Humans: BattleshipQA, 126 games
(21 pairs × 6 boards, 18 boards, 3,470 shots, 1,033 questions), full task only.

**Conditions.** A = reasoning only (curl to the referee); B = private Python scratchpad (numpy/scipy pre-installed,
network to the referee only, no package installs, no domain solvers); effort ∈ {low, medium, high} (computation
slice only, randomised interleaved order); simulator-call budget k ∈ {0, 1, 4, 16} (AF/HF decision probes); HF
evidence modes fields/scalar/images (from P2e).

### 2.3 Experiment matrix (component × task × agent × condition; n = items per model per condition)

FULL option (4 models). CORE option in brackets (3 models: H5, S6, O6; fewer families; smaller n).

| component | probe design (what is handed over → what is output → score) | families | conds | n per cell | belief report |
|---|---|---|---|---|---|
| **Knowledge** | nothing (K = 0) → blind action + prior belief → s_ρ (exact prior-expected success), log score of prior vs π, K = log₂(s_ρ/s_∅) | BS, LG, CT, HY, AF, HF [BS, LG, HY, AF] | A | 100 [100] | yes (the output) |
| Knowledge (outside) | public BattleshipQA boards vs fresh boards, K = 0 and full games → certificate lower bound on outside bits | BS | A | 54 public + 54 fresh | yes |
| **Acquisition** | exact answers; agent chooses K experiments; referee applies the Bayes decision to the transcript → s*(P_τ) exact; L_acq = log₂(s*_K/s*(P_τ)) | BS (q exact questions from a mid-game state), LG, HY, HF [BS, LG, HY] | A, B | 120 [100] | yes (secondary: L_int on own transcript) |
| Acquisition ladder | as above with q ∈ {0,1,2,4,8} | BS | A | 60 per q; S6, O6 [O6] | yes |
| **Interpretation** | fixed transcript from a reference strategy (informative and uninformative; exact and noisy answers) → belief (published grid/marginals) → E KL(p_h‖q_h) exact, decision-relevant L_int = log₂(s*/s_q), calibration; check L_int ≤ d_H | BS (noisy ε = 0.075 and exact), LGN, HY, HF [BS, LGN, HY] | A, B | 120 [100] | yes (the output) |
| **Decision** | exact posterior (as weighted samples/table) or the world itself → action/design → posterior-expected (or exact) success; L_dec = log₂(s*_post/s_a) | BS (two-shot goal; marginal-only version as calibration, n = 40), LG (netlist synthesis), CT, HY, AF, HF [BS, LG, HY, AF] | A, B | 100 (BS 40) [80] | not needed (posterior given) |
| **Computation** | (a) A vs B on every probe above; (b) effort low/high vs medium on the BS interpretation and HY decision probes, order randomised and interleaved; (c) simulator calls k ∈ {0,1,4,16} [{0,4}] on AF decision | as stated | A/B | 120 [100]; sim 60 per k | as in the probe |
| **Full tasks** | the whole loop; belief report at the end (BS also at shots 5, 15, 25); all five components estimated per game | BS fresh, human channel (noisy questions, per-session salt): 48 [36] per cond; BS human boards transformed: 54 (A); LG, LGN, CT, HY, AF: 60 [LGN, HY, AF: 40]; HF via P2e K = 3 fields: 60 [40] | A, B | as stated | yes |

Sessions: probes 10 items per session; full tasks 5 (A) / 10 (B) per session; ≥ 4 sessions per cell, items
randomly assigned to sessions, session launch order randomised across models and levels; B is never one
autonomous program per cell (round-2 P3 R1 M2). Totals: FULL 19,920 items (15,000 probe, 1,440 computation,
3,480 full); CORE 8,638.

### 2.4 Pre-registered hypotheses and sizing (fewer, sharper contrasts)

Sizing from `V3/scripts/power_v3.py` (80% power, Bonferroni-planned, Holm in analysis):
* **Full tasks, binary success, paired by task.** P2a–d pooled discordance among the three strongest models was
  0.28–0.39 with success differences of only 0.01–0.09. Detecting D = 0.08 needs 366–754 tasks per arm; D = 0.15
  needs 103–213; D = 0.20 needs 57–119. ⇒ Ranking the top models on full tasks is **not** a hypothesis (it would
  need > 500 tasks per arm per family); full-task contrasts are pooled over families (FULL: 6 × 60 = 360 tasks per
  model per condition), which powers A vs B at D ≈ 0.08–0.10 (P2a–d A→B effects were 0.25–0.32 pooled) and the closure
  test; per-family results are descriptive.
* **Γ precision** (binary): half-width 0.2 bits needs 200 tasks at s = 0.5 and 600 at s = 0.25; this is why
  per-family full-task Γ is reported with wide intervals and why components are estimated on probes.
* **Probes (Rao–Blackwellised scores).** With paired item-level SD σ_d = 0.25: δ = 0.2 bits needs 118 (one test),
  181 (6 tests), 262 (6 tests, session DEFF 1.45); δ = 0.3 needs 56/86/125. ⇒ n = 120 per family per cell
  detects ≈ 0.3 bits per family and, pooled over 4 families (480), ≈ 0.14 bits between models. σ_d is re-estimated
  on the pilot (pilot sets only) and n is adjusted by a pre-registered rule before any evaluation item is served.
  Reference: on mini-Battleship the 95% CI width of L_int at n = 100 games is 0.003 bits posterior-scored vs
  0.19 bits from realised outcomes (`theory/interp/out/battleship_coverage.json`).
* **Diagnostic** (P4 C1a at margin ε = 0.2 bits, s* = 0.35 known): 686 binary games per cell vs 121
  posterior-scored items (σ = 0.2). ⇒ binding-resource labels are issued only on probes (n = 120), never on
  full tasks.

Primary family (Holm within each):
* **H1 (profiles).** Models differ in L_int and L_dec more than in L_acq (pooled probes; 6 model pairs × 3 components).
* **H2 (computation acts on conversion).** B − A reduces L_dec and L_int; the B − A change in L_acq is smaller
  (paired by item; replicates the P2a–d A→B effect, which becomes a pre-registered prediction).
* **H3 (closure).** Full-task Γ equals the probe-predicted Γ*_K − L_acq − L_int − L_dec within ±0.3 bits (TOST,
  pooled; per family descriptive).
* **H4 (humans vs agents, Battleship).** On the same (transformed) boards, the human–agent gap is decomposed into
  acquisition and conversion (L_int + L_dec; humans gave no beliefs, so by T 12.2 their L_int and L_dec are not
  separately identified — stated, not estimated).
* **H5 (ceiling and shape).** No cell exceeds its information ceiling (one-sided exact tests; an excess = audit
  failure); the BS acquisition ladder follows a concave V(L)-shaped curve.
* **H6 (outside knowledge).** Knowledge probe on public vs fresh boards: certificate lower bound and an equivalence
  bound on the excess.
Everything else is secondary and labelled exploratory.

### 2.5 Reuse decisions (each justified)

| asset | decision | why |
|---|---|---|
| BattleshipQA human data (126 games, MIT) | **reuse** (H4) | the only clean human data with a known generator; exact posterior engine validated in P3 |
| P3 manual translations of human questions (`bs_translations_manual.json`) | **reuse, re-audit** (second independent translation of a 20% sample, agreement reported) | needed for human acquisition; the round-2 reviews required the human question channel to be measured |
| P3 AI Battleship games (31,975 records) | **not evidence**; reuse for σ_session and effect-size priors, and as an appendix replication of the human–agent gap | no belief reports; fixed public salt (answer luck, round-4 R1 M1); harness changed mid-study (R1 M4); boards public |
| P2a–d campaign (300 sessions, 5 models, sets revealed) | **not evidence**; reuse for cost/time calibration, power priors, and its revealed sets as **pilot** items | no belief reports; sets now public; its A vs B result becomes a pre-registered replication target (H2) |
| P4 effort sweep | **not reused** | effort confounded with time order and serving conditions, 2 sessions per cell, refusals missing-not-at-random (P4 R2 M4–M5) |
| P4 diagnostic design (margins, C1a/C1b/C2, confusion matrices) | **reuse** | correct after round 1; applied only where powered |
| P4 airfoil simulator-budget referee (`exp/eng/airfoil_sim`) | **reuse with a fresh set** | needed for the simulator-call axis; fix per-call metric baselines (P4 R2 M7) |
| P2e hydrofoil campaign (committed set p2e, belief endpoint) | **reuse if run first** (its K = 3 fields cells = A's HF full-task cells, $245 of the FULL estimate); otherwise run inside A | has belief reports and a fresh commit–reveal set; avoid duplicate spend |
| All referees (8801–8806, BS) and the clean `sandbox` harness (`exp/p2x/run.py`) | **reuse with extensions** (§2.6) | audited across P2–P4; changing harness mid-study is a known confound |
| Exact posterior engines (BS, logic, hydraulics) | **reuse, re-validate** against brute force on random instances | correctness is load-bearing for Rao–Blackwellised scores |
| `theory/interp` mini-Battleship | **reuse** as the estimator-validation testbed (T §12, A §2) | exact ground truth for every component |
| Wordle data | **excluded** | author decision |
| P1 synthetic numerics, P4 scripts | **reuse in T** | they back theorems, not A's claims |

### 2.6 New infrastructure (build before any run)

1. `POST /belief` on every referee (P2e has it): canonical grid/marginal/estimate formats per family, private
   log-score, never affects grading.
2. Probe modes on every referee: `knowledge` (K = 0), `acq` (exact answers; referee applies the Bayes decision;
   the agent's own final action is ignored), `interp` (transcript served, belief required, no experiments),
   `dec` (posterior/world served, action required).
3. Per-session noise salts derived from the beacon (round-4 R1 M1); one experiment per turn enforced or every
   parallel request logged (R1 M8); budget enforcement and per-player tokens (round-2 P2 R2 M3).
4. Sandbox for B: offline wheel cache, numpy/scipy pre-installed, outbound network only to the referee (P2a–d audit
   found subjects downloading numpy from PyPI and replacing the system copy).
5. s*_K computation per family: exact DP (BS q ≤ 2, LG small K, HY) or bracket [best of ≥ 3 strong references,
   V(L)/T1 ceiling]; references computed on the **evaluation** set and on prior draws (P4 R2 M1).
6. Strong blind baselines s₀: exhaustive library search (AF, HF), tuned rule baselines (never the untuned textbook
   model: P4 R2 M3).
7. Analysis code: Rao–Blackwellised scores, luck adjustment, mixed models (session random), cluster bootstrap,
   TOST, Holm; every number → `NUMBERS.json` by script (no hand-written numbers: RESULTS.md files have misquoted
   their own JSON before).

### 2.7 Fresh-set protocol (mti-fresh-v3 = v2 + fixes)

* One set per family per paper, generated by the published generator from a seed = H(private salt ‖ future drand
  quicknet round). The commitment line (git hash, family, tag, generator version, round) is **committed and pushed
  to the public remote before the round** (push event cited, not local timestamps); a registry lists every
  commitment ever made, including abandoned ones (P4 R2 M6: private commitments let an evaluator choose).
* Hypotheses, analysis plan, margins and stopping rules are committed before the first pilot; pilots use pilot
  sets (revealed P2a–d sets, P3 boards), never evaluation items (P4's logic pilot used evaluation task lg01).
* Raw referee logs and session records are committed (scrubbed of tokens) **before** analysis; sets are revealed
  right after the campaign and verified (key regenerates, commitment matches) by a fresh-clone script.
* Deviations log: any change to cells, n, budgets or prompts after commitment is recorded with time and reason.

### 2.8 Audit

Programmatic audit of every tool call (hosts, files, package installs, solver use, cross-task reads), referee-side
budget and token checks, incidents log, refusals and truncations recorded with provider-side usage reconciled,
missing cells flagged as missing-not-at-random where relevant, sensitivity analyses (drop flagged players),
perturbed-protocol regrading for XFOIL-graded families (PANE/ITER/margin perturbation; fraction of successes on
interpolated angles: P4 R2 M7), ceiling-consistency tests, a leakage test (success on items whose answers could
have been read must not exceed the ceiling), and an anonymity scrub of the submission bundle.

---------------------------------------------------------------------------------------------------------------

## 3. Cost and time of all new runs

From `V3/scripts/cost_v3.py`. Bases are measured: P2a–d per-task USD and wall by family × condition × model
(`exp/p2x/sessions.jsonl`, list prices; the whole P2a–d campaign cost $263.95 for 2,000 task attempts, 143
subject-hours in about 24 h elapsed), Battleship per game from `exp/p3/multimodel/sessions.jsonl` (set P, medium:
$0.12 H5, $0.17 S6, $0.52 O6, $0.57 O5 per game in A), hydrofoil from the P2e estimate. Probe items are priced as
multiples of the measured single-experiment airfoil task (assumptions in the script header). Belief elicitation
+20% on full tasks. Elapsed time at 6 concurrent sessions + 10% overhead.

| option | items | USD | subject-h | elapsed | by block (USD) | by model (USD) |
|---|---|---|---|---|---|---|
| **FULL** (4 models, 6–7 families) | 19,920 | **≈ 3,810** | ≈ 1,190 | ≈ 220 h ≈ 9 days (≈ 5.5 days at concurrency 10) | probes 2,506; computation 397; full tasks 909 (incl. HF 245, covered by P2e if it runs first) | H5 271, S6 564, O6 1,552, O5 1,425 |
| **CORE** (H5, S6, O6; BS, LG/LGN, HY, AF + HF via P2e) | 8,638 | **≈ 1,180** | ≈ 400 | ≈ 74 h ≈ 3 days | probes 709; computation 143; full tasks 325 (incl. HF 104) | H5 139, S6 236, O6 801 |

Add ≈ 5% for pilots (FULL ≈ $190, CORE ≈ $60) and a 1.5× contingency on the probe cost model (single-turn probes
have not been measured; the largest uncertainty is the interpretation-probe payload). CORE keeps every component,
every hypothesis H1–H6 and every condition axis, with power for ≈ 0.18-bit pooled probe contrasts instead of
≈ 0.14; it drops O5 (dominated: O6 matched or beat it at about half the cost in P2a–d), CT (no exact posterior),
LG noiseless full tasks, and the effort/simulator ladders are thinned.

### 3.1 Measured update after the pilots (replaces the probe cost model above)

`V3/scripts/cost_v3_measured.py` → `out/cost_v3_measured.json`.  The probe costs are now **measured**: 32 pilot
sessions (test* players, claude-opus-5-5, V3 sandbox harness, 2 pilot items per probe cell, reasoning low; three cells
also at medium), $6.55 in total (`V3/exp/PILOTS.md`, `V3/exp/analysis/out/pilot_costs.json`).  Measured O5-low USD per
item: knowledge 0.04–0.15, acquisition 0.06–0.11, interpretation 0.06–0.07, decision 0.03–0.22, full tasks 0.17–0.20,
HF (P2e) full 0.17 per task; effort medium/low = 2.2× (geometric mean of 1.1×, 1.4×, 7.0× on three cells); model
factors from P2a–d; B/A measured 0.41 but floored at 1.0; high/medium = 2.0 assumed.  Per-item costs of 2-item
sessions include the per-session overhead (upper bound for 10-item sessions).

| stage | items played | USD | subject-h | elapsed (6 concurrent) |
|---|---|---|---|---|
| **Core** (H5, S6, O6; BS, LG/LGN, HY, AF) | 10,740 | **≈ 920** | 253 | ≈ 46 h |
| **Full extension** (O5 on Core + FULL n top-up + CT + HF full = P2e campaign, 112 sessions, ≈ $520 conservative vs the P2e estimate $365) | 10,040 | **≈ 2,260** | 329 | ≈ 60 h |
| **FULL total** (runnable cells) | 20,780 | **≈ 3,190** | 582 | ≈ 107 h ≈ 4.5 days |
| HF probes (adapter pending; old model) | 3,120 | ≈ 1,210 | 260 | ≈ 48 h |
| FULL incl. HF probes | | **≈ 4,390** | | |

Cost caps per PREREG §9 (1.5× the estimate): Core ≈ $1,380; Full extension ≈ $3,400 (≈ $5,200 with the HF probes).  The author
decision of Dec 31 runs the P2e hydrofoil campaign inside the V3 sandbox as Paper A's HF full task (cells
`hf/full_K{1,3}_{fields,scalar,images}` in `V3/exp/campaigns.py`).

Agent-time (not API) estimate for the build: T writing + proofs 3–4 weeks, Lean `Decomp.lean` ≈ 1 week, A
infrastructure 2 weeks (parallel with T), pilots 2 days, campaign 3 (CORE) – 9 (FULL) days, analysis + writing
2 weeks, internal review rounds 1–2 weeks.

---------------------------------------------------------------------------------------------------------------

## 4. Design pitfalls from past reviews (and the V3 countermeasure)

| # | pitfall (source) | V3 countermeasure |
|---|---|---|
| 1 | **Spec leaks / secrecy**: answer keys regenerable from public code (r1 R3 M3); referee leaked answers across players, budget not enforced (r2 P2 R2 M3); cross-task feedback channel in airfoil (r2 P2 R1 M5, r3 P2 MF1); human boards public on GitHub (P3) | beacon-salted seeds; per-player tokens and budget enforcement in the referee; no cross-task state; public boards only as an explicit contamination arm; leakage test in the audit |
| 2 | **Weak baselines**: untuned textbook airfoil s₀ (P4 R2 M3); heuristic "Bayes" and wrong prior in hydraulics (r2 P2 R1 M1); GP-BO with weak mean (P4 R2 M7); reference tie-breaking decided a headline (r4 P2 M3) | strongest feasible references (≥ 3, run on every item); exhaustive s₀; tie-breaking fixed and reported; references on evaluation set and prior |
| 3 | **Ceiling misuse**: averaged L not a bound (r1 R3 M1); vacuous ceilings at evaluated budgets (r2 P2 R3 M1, R2 M4); MC plug-in treated as a bound (r3 P2 MF7); ceilings from prior draws, not evaluation tasks (P4 R2 M1); "information-limited" from failing to reject (P4 R1 M2–M3); verifications presented as predictions (r4 P1 Major 4) | budgets chosen where the ceiling binds; brackets labelled as such; labels only with margins and power; consistency checks called consistency checks |
| 4 | **Effort/time/harness confounds**: effort levels run in sequence (P4 R2 M4); effort confounded with harness (r4 P3 R1 M4, R2 M2); A's computation capped by a harness setting (r2 P2 R1 M4); Haiku 4.5 confounds three factors (r4 P3 R1 M6) | one frozen harness (system-prompt hash recorded); randomised interleaved order; effort varied within harness only; Haiku 4.5 dropped |
| 5 | **Single sessions / clustering**: B one program per cell (r2 P3 R1 M2); σ_session plug-in vs data (r4 P3 R1 M3); clustering ignored (P4 R2 M4; r1 R2 M5) | ≥ 4 sessions per cell; mixed models with session random effects; cluster bootstrap |
| 6 | **Answer luck / outcome noise**: fixed public salt gave each model its own error realisation (r4 P3 R1 M1); hydraulics conversion "1.29 bits mostly luck" (r2 P2 R3 M4) | per-session salts; Rao–Blackwellised and luck-adjusted scores (T 12.3–12.4) |
| 7 | **Estimand mismatches**: human vs agent conversion compared different estimands (r2 P3 R1 M3, R2 M1); per-shot split penalises exploration (r2 P3 R2 M2); question information about the board vs the hit goal (R2 M6) | T 5.6 dual-role decomposition; one estimand per comparison, same posterior for humans and agents |
| 8 | **Equivalence and multiplicity**: "matched" without margin (r2 P2 R1 M3); "no gain" from non-rejection at n = 20 (P4 R2 M4); selective emphasis (r4 P3 R1 M7) | TOST with stated margins; pre-registered primary family with Holm; "no detectable difference" wording |
| 9 | **Small n**: n ≈ 20 per cell (P4 diagnostic: ~75% of below-ceiling agents mislabelled; ~90% unresolved with margins) | sizing in §2.4; full-task contrasts pooled; diagnostic only on probes |
| 10 | **Reproducibility**: uncommitted raw data (P4 R2 M6); unrevealed sets; commitment trusted, not verifiable; pilots on evaluation items; undisclosed design changes | §2.7 protocol; fresh-clone verification script; deviations log |
| 11 | **Missing-not-at-random / refusals**: max-effort airfoil refusals, usage unrecorded (P4 R2 M5) | refusal/truncation policy fixed in advance; provider-side usage reconciliation |
| 12 | **Knife-edge grading**: XFOIL success sets of 1–8 designs, 3% margin (P4 R2 M7); XFOIL build not reproducible (r2 P2 R2 M1) | perturbed-protocol regrade; pinned XFOIL build with checksum |
| 13 | **Saturation / design bias**: benchmark saturated at official settings (r2 P2 R2 M4, R3 M2); tasks calibrated by the evaluated model family (r2 P2 R3 M5) | difficulty calibrated by reference agents only; budgets chosen from reference curves |
| 14 | **Overclaiming novelty / attribution**: known results presented as new (r2 P1 R1 M1; r4 P1 Major 1–2; P4 R1 M4); title overclaim (r1 R4 M1) | per-theorem known/new column (§1.2); identities never called main results |
| 15 | **Lean overclaims**: unformalized results attributed to Lean (r1 R1 M6, r2 P1 R2 M1, r3 P1 MF6) | exact Lean scope table + not-checked list; stale `\repohash` check |
| 16 | **Hand-written numbers**: RESULTS.md misquoting its JSON; captions contradicting outputs (r3 P2 MF9) | numbers only from scripts via `NUMBERS.json` keys |
| 17 | **Anonymity**: public repo, `/home/stelios` paths in deposited files, AI-author build public, revision-history wording, git hashes searchable (r2 P3 R3 M5; r3 P2 R2 M1–M2; r4 P1 R2 3.7–3.8) | anonymous bundle built from a scrubbed export; `\githash{}`/`\withheld` macros (P4); grep gate for revision words and paths before every commit of a submission build |
| 18 | **Parallel requests** chosen without earlier outcomes (r4 P3 R1 M8) | referee serialises or logs; sensitivity analysis |
| 19 | **Data licences/ethics** (r1 R4 M8–M9) | BattleshipQA MIT; no scraped data |

---------------------------------------------------------------------------------------------------------------

## 5. Build order

1. **Freeze notation and definitions** (`V3/NOTATION.md`: the seven successes, component names, symbols kept from P1
   round 4: m ships, b menu size, k rates budget, p BSC, β erasure, kl, ξ acquisition efficiency).
2. **Paper T core proofs** (needs: 4.1, 5.4, 5.6, 6.1, 10.11, 11.5, 12.2–12.5; integrate `theory/interpretation.md`
   when committed: 8.4–8.6); numerics scripts with PASS/FAIL for each new claim.
3. **`Decomp.lean`** (V1–V7, V8 stretch) in the worktree; update the Lean scope table and not-checked list.
4. **Paper T draft** by reorganising P1 + P4 + theory notes into the component structure (§1.1); internal referee
   round (theory, Lean, editor) before A's campaign ends — T must not depend on A.
5. **A infrastructure** in parallel with 2–4: referee probe modes + `/belief`, salts, sandbox, s*_K/s₀ engines,
   posterior validation, analysis code tested on the mini-Battleship simulator (synthetic agents with known
   components; every estimator recovers them).
6. **Pre-registration** (hypotheses H1–H6, margins, sizing rule, stopping, exclusions) committed and pushed.
7. **Pilots** on pilot sets (≈ 5% budget): measure σ_d, costs and wall per probe type; update n by the rule.
8. **Commitments → beacon → set generation** (one per family; registry).
9. **Campaign**: probes first (cheap, isolate components), then computation slice (randomised), then full tasks;
   coordinate HF with P2e (reuse its cells if run first).
10. **Reveal, verify, commit raw logs; audit**; analysis scripts → `NUMBERS.json`.
11. **Paper A draft**; internal referee rounds (stats, empirical, editor/anonymity); fix; submission builds.
12. **Final T/A consistency pass** (shared notation, cross-citations as anonymous companions, Lean hash).
