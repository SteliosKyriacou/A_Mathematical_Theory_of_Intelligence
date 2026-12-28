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
| `MTI/Guessing.lean` | deterministic guessing games: T1 instantiated for adaptive guessing, padding, the Wordle ceiling 243^t/M and the guess-2 form n(g)/M, consistent agents attain the ceiling (238^t/M in `Additions.lean`) |
| `MTI/Wordle.lean` | verified Wordle feedback kernel; proof that the imperative two-pass algorithm equals the closed form |
| `MTI/Budget.lean` | the value of r worst-case bits for a fixed goal: data processing for Λ, revelation principle, upper bound, mixing (concavity), identification V(L) = L/|Θ|, deterministic channels are menus, the K₄ deterministic-vs-noisy gap |
| `MTI/Additions.lean` | certificate with outside input first, chain rule with nonnegative bounds, consistent agents end to end, per-goal input–output bound, T1 log form under s > 0, the 238-pattern Wordle bound |
| `MTI/Circuit.lean` | verified netlist evaluator and sound/complete equivalence checker for the logic tasks |
| `WordleMain.lean`, `CircuitMain.lean` | executables `wordle_fb`, `circuit_eval` used in differential tests |
| `Axioms.lean` | `#print axioms` for 87 theorems (output: `../axioms_output.txt`) |

## Build

Requires [elan](https://github.com/leanprover/elan). If `lake` complains about
`--filter can only be used when extensions.partialClone is set`, use a recent git.

```bash
cd lean/MTI
lake exe cache get          # download prebuilt Mathlib (do not build Mathlib from source)
lake build                  # builds the library; must finish without errors
lake build wordle_fb circuit_eval
lake env lean Axioms.lean   # every theorem: [propext, Classical.choice, Quot.sound] or a subset
../check_vectors.sh         # Wordle differential test (needs exp/data/fb_vectors.txt; prints mismatches=0)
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
