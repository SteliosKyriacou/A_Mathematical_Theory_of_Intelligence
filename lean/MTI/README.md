# MTI — Lean 4 formalization of *A Mathematical Theory of Intelligence*

Machine-checked proofs of the paper's theorems (Lean 4 `v4.38.0-rc2`, Mathlib `v4.38.0-rc2`).
The full theorem-by-theorem report, with statements, file:line references, axioms and deviations from
the paper, is in [`../REPORT.md`](../REPORT.md).

## Contents

| file | content |
|---|---|
| `MTI/Theory.lean` | definitions (`success`, `blindValue`, `revelation` = Λ(P), …) and T1 (experience theorem), T1b, T2 (tightness), T3 (adaptive chain rule, n rounds), T4 (action theorem), T5/T5b (Bayes mixture and converse) |
| `MTI/Extensions.lean` | attainable control (Bayes value, s ≤ s* ≤ Λ·s₀, s₀ ≤ s*), tightness for every channel, Λ ≤ \|Θ\|, Λ of deterministic channels, Shtarkov/NML identity, randomized agents with coin-dependent experiments, input–output theorem, certificate lemma |
| `MTI/Adaptive.lean` | adaptive strategies as decision trees: Λ ≤ max over paths of ∏ \|O_q\| (variable length, variable alphabets), T1 for trees, sequential experience theorem |
| `MTI/Guessing.lean` | deterministic guessing games: T1 instantiated for adaptive guessing, padding, the ceiling \|Pat\|^t/\|Θ\| and the guess-2 form n(g)/\|Θ\|, consistent agents attain the ceiling |
| `MTI/Budget.lean` | the value of r worst-case bits for a fixed goal: data processing for Λ, revelation principle, upper bound, mixing (concavity), identification V(L) = L/|Θ|, deterministic channels are menus, the K₄ deterministic-vs-noisy gap |
| `MTI/Additions.lean` | certificate with outside input first, chain rule with nonnegative bounds, consistent agents end to end, per-goal input–output bound, T1 log form under s > 0 |
| `MTI/Battleship.lean` | the running example: finite Battleship kernel (boards, shot outcomes, yes/no questions), one question ≤ 1 bit, one shot ≤ log₂(2k+1) bits, the Battleship ceiling (2k+1)^t 2^q s₀, and the exact 1×5 strip instance |
| `MTI/Alpha.lean` | why revealable information (the α-family): R is additive, garbling-monotone and normalised; Λ is the greatest s/s₀ over priors, goals and policies, attained under every full-support prior; the action-channel bound s ≤ s₀·Λ(PQ) and the exact k-action bound; Λ of two rows = 1 + TV; the fogged shot (binary erasure channel), whose Shannon information is < R |
| `MTI/Coding.lean` | rates in an uncooperative world: single- and n-component strategy trees, exact private simulation and the every-n Lagrangian converse of the coding theorem, the expected-budget counterexample, the (trivial, `by ring`) three-term price identity, strict garbling off the matched point (binary and M-ary), the erasure converse and repeat-until-revealed tightness, the BSC chord lower bound (adaptivity cannot help below one look; achievability on paper) |
| `MTI/Compute.lean` | the price of computation (P4): T1 for deterministic experience into any type, interleaved experiment/simulator strategy trees, recursive Littlestone dimension, the transcript count \|E\|^e·Σ_{i≤d}C(k,i), the simulator-priced control theorem and the needle (Lipschitz optimisation) bound, two-block resource chain rules (also for computation-bounded policy classes closed under hard-wiring), the four-term decomposition (identity) |
| `MTI/Interp.lean` | interpretation vs decision (`theory/interpretation.md`): telescoping identity Γ = Γ*_K − L_acq − L_int − L_dec, belief-consistent agents have zero decision loss, the Hilbert-metric (two-sided D_∞) bound on interpretation loss for every goal (per history and averaged) with a tight two-action goal, the goal-dependent bound, wrong-prior invariance, Bregman form of additive regret (with the Bayes value `bayesG` and its subgradient encoded) |
| `MTI/Decomp.lean` | V3 Paper T: five-term identity (algebra), knowledge theorem and contamination form, **knowledge conversion** (available vs used knowledge, with its Hilbert bound and the single-training-run tail bound), zero-budget reduction, wrong-prior bound, non-identification and negative-decision-loss instances, Rao–Blackwell unbiasedness and second moment, hybrid telescoping and stage split (abstract), chained prices of computation (algebra), uniqueness of the control measure Γ |
| `MTI/Circuit.lean` | verified netlist evaluator and sound/complete equivalence checker for the logic tasks |
| `CircuitMain.lean` | executable `circuit_eval` used by the companion benchmark |
| `Axioms.lean` | `#print axioms` for 181 theorems (173 for the papers, 8 for the circuit checker) (output: `../axioms_output.txt`) |

## Build

Requires [elan](https://github.com/leanprover/elan). If `lake` complains about
`--filter can only be used when extensions.partialClone is set`, use a recent git.

```bash
cd lean/MTI
lake exe cache get          # download prebuilt Mathlib (do not build Mathlib from source)
lake build                  # builds the library; must finish without errors
lake build circuit_eval
lake env lean Axioms.lean   # every theorem: [propext, Classical.choice, Quot.sound] or a subset
```

There is no `sorry`, `admit`, user `axiom` or `native_decide` in the development:

```bash
grep -rnE "sorry|admit|^axiom|native_decide" MTI/*.lean *.lean   # no output
```

## Conventions

Kernels are real-valued functions (`P : Θ → O → ℝ`) with explicit nonnegativity/normalisation
hypotheses; each theorem assumes only what its proof uses. Maxima over finite types use
`Finset.sup'`, so world and action types are `Nonempty`. Logarithmic statements use `Real.log`
(and `Real.logb 2`) with positivity hypotheses because Lean sets `log 0 = 0`.
