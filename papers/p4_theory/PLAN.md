# P4 plan: "A Mathematical Theory of Intelligence" (working title)

Thesis: *communication has an encoder, intelligence does not*. P4 proves the coding theorem
for an agent facing an indifferent world. It identifies the exact price of having no encoder
and derives design principles for agents. Theory: `THEORY_P4.md`.

## Structure (target about 25 pp + appendix)

1. **Introduction.**
   * Shannon's encoder vs the indifferent world. Battleship as the running example: a friend
     who knows the board vs shots.
   * Three headline results:
     1. the single-letter limit D\*(k);
     2. the price-of-indifference anatomy;
     3. no separation of exploration from goals.
2. **Model.** i.i.d.-component worlds, local experiments, budget kn, goals as per-letter
   distortion or gain. Resolution rate ρ = R_π(D). Cooperative benchmark.
3. **The uncooperative coding theorem** (Thm 1):
   * converse at every n (simulation + convexity);
   * achievability;
   * strong converse (Lagrangian supermartingale);
   * expected-vs-hard budget dichotomy;
   * Cor: decoupling and budget pooling.
4. **The price of an indifferent world.**
   * Thm 2 (single-letter cooperative bound).
   * Thm 3 (drift + garble + mismatch).
   * Cor 3.1 (first-step criterion).
   * Prop 3.2 (GRV point isolated).
   * Prop 3.3 (erasure/ARQ).
   * Prop 4 (no reliable rate with noisy local probes; exponents).
   * Battleship table.
5. **Adaptivity and locality.**
   * Prop 5: adaptivity is first-order without an encoder.
   * Prop 6: universal menus erase the price; group tests / region questions sit in between.
6. **Two levels of information.** Prop 7 (C_∞ one-shot vs C_1 rates; repetition-channel Λ),
   linking to P1.
7. **Separation for agents.**
   * Across components (yes).
   * Learn-then-act (yes for terminal goals).
   * Goal-agnostic exploration (no; infomax ⇔ log-loss).
   * Battleship numbers.
8. **The price of memory: a first instance (Raz parity).** See below.
9. **Experiments with agents** (separation test). See below.
10. **Related work** (map in THEORY §11), **limitations, open problems** (C1–C4,
    b-local menus, an uncooperative data-rate theorem, non-i.i.d. worlds).

## Results to include (status from THEORY_P4.md)

| result | status | Lean? |
|---|---|---|
| Thm 1 (a)–(d) | proved; (a) every-n converse is Lagrangian weak duality (not new) | (a) Lagrangian form + convexity step, (d): **done** (`Coding.lean`) |
| Thm 2, Thm 3 | proved | identity only; MI tree chain rule: next |
| Cor 3.1, Props 3.2', 3.2, 3.2'', 3.3 | proved (3.2'' was a sketch) | garbling strictness (binary, M-ary), erasure formula + ARQ tightness: **done** |
| Prop 4 (a,b,b') | proved; (b) close to Malloy–Nowak | no |
| Thm 4.1 exponent | binary: proved; M-ary converse proved, achievability = Chernoff/NJ | no |
| Prop 5 | proved for all p (was numerical) | (i) **done** |
| Prop 6 | known reduction / known | no |
| Prop 7 | proved; (a) corrected (ceiling not attained for k > 1) | Λ repetition: open |
| Prop 8 | restatement of Blackwell/DeGroot + Battleship numbers (greedy vs optimal infomax) | no |

Review (28 Dec 2026): THEORY_P4.md §14 (errors fixed), §15 (status), §11 (prior art; the closest
work is Malloy–Nowak 2011/2014 on coordinate-wise sequential sampling).

## Section 8: Raz-parity memory instance

The point of the section: experience is not the only resource. Memory can bind when
information does not.

* **World.** θ = x ∈ {0,1}^m uniform. Experiments are random parity samples (a, ⟨a,x⟩), with
  a uniform. Each sample is a noiseless 1-bit experiment.
* **What the information theory says.** C_∞ = C_1 = 1 bit per sample. After about m samples
  an unbounded agent identifies x, so with budget k·m, k > 1, identification succeeds.
* **What memory changes.** Raz (2016) and Garg–Raz–Tal (2018) show that any agent with
  memory below about m²/c must use 2^{Ω(m)} samples to get success above 2^{−Ω(m)}. In our
  language, the attainable control of a memory-M agent with an exponential budget is about 0,
  while the experience theorem allows m bits.
* **Statement for P4.** Define the memory-M attainable control Γ\*_M(budget). Then
  Γ\*_M(km) ≤ o(m) for M < m²/c, while Γ\*_∞(km) = m. This is a restatement with
  attribution, not a new theorem.
* **New content: the extractor property in our terms.** GRT's condition is that the matrix
  (a, x) ↦ (−1)^{⟨a,x⟩} is an L2-extractor. Express it as a property of the experience
  channel (a statement about the channel matrix), and note which Battleship-like channels
  satisfy it (random region parities do; single shots do not, since local experiments are
  learnable with O(log) memory per component). This gives a crisp contrast:
  * **local experiments** carry a price of indifference but no memory price;
  * **global parity experiments** carry no price of indifference (Prop. 6) but a memory price.
* **Numerics.** Exact small-m simulation of a memory-bounded learner, for example storing only
  r equations. Show the phase transition in success vs memory at fixed sample budget.
  m ≤ 20 is feasible.

## Section 9: separation experiment with blind agents (engineering tasks)

Hypotheses from the theory:

* **H1 (goal-dependence, Prop. 8).** Agents told to "first explore the system generically, then
  design" underperform agents that explore with the design goal in view, at the same probe
  budget. The loss is largest when the goal depends on few features of the world.
* **H2 (terminal goals, Thm 1 + Cor 1.2).** If the explorer is goal-aware, explore-then-design
  matches interleaved design within noise when the score depends only on the final design.
* **H3 (scored probes, C4).** When probes are themselves scored designs, interleaving beats
  explore-then-design. The gap grows with the scored fraction of the budget.
* **H4 (pooling).** On multi-part tasks (n independent sub-systems), agents allowed to reallocate
  budget across parts beat fixed per-part budgets by about the predicted δ_k − D\*(k).

Design:
* **Tasks.** Use the existing P2 engineering ladders (hidden-world design tasks) with probe
  budgets K ∈ {small, medium, large}.
* **Arms.**
  * (A) generic explore → design;
  * (B) goal-aware explore → design;
  * (C) interleaved;
  * (D) per-part fixed vs pooled budget, for H4.
* **Agents.** Same LLM agents and seeds as P2. Arms differ only in the instructions and in when
  design submissions are allowed.
* **Metrics.**
  * success s(K) and control log(s/s_0);
  * the acquisition/conversion decomposition of P1 eq. (decomp);
  * for H1, the measured loss vs the goal-agnostic loss predicted from a single-component
    model of the task where one exists.
* **Analysis.** Paired by task. Report the effect size and a bootstrap CI per budget. Pre-register
  H1–H4.
* **Cost.** Reuse P2 infrastructure; about 4 arms × 3 budgets × the P2 task set.

## Writing order

1. Sections 2–4 (theory core) from THEORY_P4.md, with appendix proofs.
2. Battleship figures:
   * D\*(k) vs D_π(kC) for the cell, strip and board;
   * BSC adaptive vs non-adaptive vs coop;
   * the anatomy bar chart.
3. Section 7 with the separation numbers.
4. Section 8 (Raz). Literature first; then the small-m simulation.
5. Section 9 after the experiment runs.
6. Lean: product posterior, likelihood-ratio lemma, closed forms, Λ repetition bound.

## Risks

* Referees will see Thm 1 as weakly coupled DP decomposition — they are right (THEORY §11).
  Present it as such, cite Malloy–Nowak for the local model, and lead with the encoder
  comparison: Theorem 3 (drift/garble/mismatch), Prop 3.2'/3.3 as the conceptual payload.
* The "big title" needs the memory section to be more than a restatement. If the
  extractor-in-channel-terms reformulation yields nothing new, the title should be narrower
  ("…of agents in indifferent worlds").
