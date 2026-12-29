# P4 plan: "The price of computation"

Thesis: P1 prices information; intelligence also pays for computation. With three priced
resources — real experiments, simulator/oracle calls, internal computation — the one-shot
theory extends: simulator calls are experiments on an unknown-but-determined map (priced by an
adaptive information cardinality, R_sim), computation is a restriction of the policy class
(Γ\*_T), and the binding resource can be diagnosed from data. Theory: `THEORY.md`.
Lean: `lean/MTI/MTI/Compute.lean`. Numerics: `scripts/`, `results/`.

## Structure (target about 25 pp + supplement)

1. **Introduction.** Battleship: shots are experiments, enumerating boards is computation; an
   XFOIL call is neither — it is an experiment on a computation. Headline results:
   (i) Γ ≤ R_exp + R_sim(k) with R_sim ≤ d log(ek(m−1)/d) (Littlestone);
   (ii) the resource chain rule and "irreducible experiments";
   (iii) memory binds while information does not (Raz, in control units, prediction → 0);
   (iv) a three-test diagnostic, applied to agents.
2. **Model.** P1 recap; simulator-as-world convention (IBC / probabilistic numerics stance);
   interleaved strategies; computation models (axioms M1–M4; circuits, uniform, CoT, memory).
3. **Simulator-priced control** (THEORY §1): Lemma 1.1, Thm 1.3 (known; cite BPS09), Thm 1,
   Prop 1.4 (exactness), Cor 1.5 (Lipschitz/C^r in control units), Prop 1.6 (noise), §1.7
   (IBC, PN, BO: what is known; Shannon side via Fano + γ_k).
4. **Resource chain rule and exchange rates** (THEORY §2, §6): Thm 2, Cor 2.1, 2.2, Prop 6.1,
   Cor 6.2; multi-fidelity toy table.
5. **Computation-bounded control** (THEORY §3): Def 3.0, Prop 3.1 (chain rule by hard-wiring,
   computational garbling and the failure of Blackwell monotonicity — formula-size figure),
   Remark 3.2 (non-uniformity), Prop 3.3 (calls priced in steps).
6. **Instances** (THEORY §4): memory (Thm 4.1 known, Thm 4.2 ours, Lemma 4.3; keep-r figure);
   oracle (Cor 1.5); conditional (P1 examples; Prop 4.4).
7. **Diagnostic** (THEORY §5): definitions, Prop 5.1, test design and power; Battleship
   posterior-sample table; then the agent experiments below.
8. **Experiments with agents** (below).
9. **Related work** (THEORY §9), **limitations and open problems** (THEORY §10; P1's Open Problem).
Supplement: full proofs (Thm 1 interleaved stochastic case, Thm 2 both forms, Thm 4.2), Lean
map, numerics.

## Experiments (coordinated with the sibling agent's referee `exp/eng/airfoil_sim/`)

The sibling referee (live XFOIL 6.99, port 8796) serves *known-physics* tasks (everything
stated except the simulator's answers; fine and coarse calls budgeted, CPU seconds logged) and
*hidden-N_crit* tasks (prior on N_crit, a budgeted `/experiment` channel at the true
condition). Mapping to the theory:

| referee variant | theory | measured quantity |
|---|---|---|
| known physics, fine calls only, budget N | Thm 1 / Cor 1.5 (epistemic simulator), §5 diagnostic | Γ vs N (calls), Γ vs tokens/CPU-s at fixed N; saturation test |
| known physics, fine + coarse | Thm 2 with two simulator fidelities; Cor 2.2 | exchange rate coarse→fine calls: e = calls of one fidelity matching a given control of the other |
| hidden N_crit, experiments + calls | Thm 2, Cor 2.1 (irreducible experiments) | Γ\*(m,k) surface; does any number of calls replace the experiments? |
| effort/token sweep (sibling) | Prop 3.1, §5 (T2 trend, T3 conversion) | Γ(k,T) at T ∈ {low, high} effort; conversion loss per game |

**E1. Airfoil simulator-budget sweep.** Budgets N ∈ {2, 4, 8, 16, 32} fine calls; agents: the
sibling's reference players plus LLM agents at two effort levels. Report Γ(N) with
Clopper–Pearson bands against the referee's ceiling. Needed from the referee: s₀ (blind
design) and, where computable, Γ\*_N (best adaptive N-call strategy) — for the frozen tables
this is a finite DP over the task prior; if infeasible, report the oracle optimum
(s = 1 at N = ∞) and the best reference player as a lower bound on Γ\*_N.
**E2. Multi-fidelity exchange.** Same tasks, (fine, coarse) budget grid; estimate e(·) and
compare with the bound of Cor 2.2 (coarse polar costs ≈ 0.2 s CPU vs 3–6 s fine: report
control per CPU-second, §6).
**E3. Irreducible experiments.** Hidden-N_crit tasks; calls at a wrong N_crit are a biased
simulator. Prediction (Cor 2.1): above Γ\*_sim(∞) success requires experiments.
**E4. Effort sweep (diagnostic).** For each family (Battleship, airfoil, logic) and agent: T₀ vs
T_max effort, n ≥ 400 games per cell (power table, THEORY §5) — T1 ceiling, T2 trend, T3
conversion; classify information-limited / computation-limited / plateau.
**E5. Battleship computation as posterior samples** (done in miniature: THEORY §5 table); extend
to the 8×8 game with the P1 enumerator and to LLM agents with/without a code tool (P3's
scratchpad effect as a Δ_{T,K} measurement).
**E6 (theory numerics, done).** All scripts in `scripts/` (THEORY §8).

## Open decisions

* Whether P4 stays a separate paper or its §3–§5 fold into P1's "Pricing computation" section
  (ROADMAP Phase A.1 allows P4 material to merge into P1).
* Whether to include the noisy-GP (Shannon) side as a theorem or only as related work.
* The airfoil Γ\*_N computation: exact DP feasibility depends on the sibling's task prior size.
