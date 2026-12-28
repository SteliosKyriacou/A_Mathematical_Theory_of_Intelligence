# papers/p4_theory — development notebook (folded into P1)

This folder is the development notebook for the uncooperative-world coding theorem. Its results are now part of
P1, *A Mathematical Theory of Intelligence* (`papers/p1_theory/`): Section "Rates in an Uncooperative World"
(`sec_rates.tex`) in the main paper and Section S5 (`app_proofs_rates.tex`) of the supplement, with every number
traced in `papers/p1_theory/NUMBERS.md`. There is no separate P4 paper.

The folder is kept because P1 cites its scripts and outputs:

| path | content |
|---|---|
| `THEORY_P4.md` | full working notes: statements, proofs, status table (§15), error log (§14), prior-art map (§11) |
| `PLAN.md` | original plan |
| `scripts/` | numerical checks (`p4lib.py`, `e1_bsc_cell.py` … `e7_adversarial.py`); run from this directory with `/home/stelios/repos/mti/.venv/bin/python` |
| `results/` | raw outputs (`e1.log` … `e7.log`, JSON) quoted in P1 |
| `HANDOFF_lean.md` | Lean theorem names (`lean/MTI/MTI/Coding.lean`), now audited in `lean/MTI/Axioms.lean` |

Numbering in `THEORY_P4.md` (Theorem 1, Prop. 3.2, conjectures C2–C5, …) is the notebook's own; P1 renumbers
(the conjectures are Open Problem "rates" (i)–(iv) in P1). Where the notebook and P1 differ, P1 is authoritative.
