# A Mathematical Theory of Intelligence

*Intelligence is the conversion of information about the world into control over the world.*

A Shannon-style theory of intelligence (artificial or not): goal-agnostic definitions, theorems with
machine-checked proofs (Lean 4 + Mathlib), and experiments on humans (public data) and AI agents.

**Status: work in progress (draft v1, pre-review).** Engineering-design task families are being added.

## Layout
- `THEORY.md` — definitions and theorem statements (spec).
- `lean/MTI/` — Lean 4 formalization (`MTI/Theory.lean`, `MTI/Wordle.lean`, `MTI/Circuit.lean`); see `lean/REPORT.md`.
  Build: `cd lean/MTI && lake exe cache get && lake build`.
- `exp/` — Wordle experiments: data, solvers, referee, human analyses (`RESULTS.md`, `run_all.sh`).
- `exp/v2/` — unbiased human baselines (NYT WordleBot, Kaggle cohorts), contamination-resistant AI game sets,
  memorization probe (`RESULTS_v2.md`).
- `exp/eng/` — hidden-world engineering design tasks (digital logic, control, pipe networks, airfoils); `ENG_SPEC.md`.
- `paper/` — LaTeX sources and PDFs (`main.pdf`; `main_submission.pdf` is the policy-compliant single-author variant).

## Notes
- Hidden task answers (`**/secrets/`) are not published so the task sets stay usable as fresh tests;
  they are regenerable from the seeded generators in each family.
- Large raw datasets are excluded; sources and checksums are in `exp/data/SOURCES.md` and `exp/v2/RESULTS_v2.md`.
