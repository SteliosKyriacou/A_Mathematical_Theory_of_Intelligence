# Rates scripts (P1, Section "Rates in an Uncooperative World"; supplement S5)

Numerical checks for the rates section of *A Mathematical Theory of Intelligence*. Run each script from this
directory with the repository venv, e.g. `/home/stelios/repos/mti/.venv/bin/python e7_adversarial.py > results/e7.log`.
Outputs (logs and JSON) are in `results/`; every number quoted in P1 is traced to them in `papers/p1_theory/NUMBERS.md`.

| script | content |
|---|---|
| `p4lib.py` | single-component Lagrangian DP (exact lower hull of D*), Blahut–Arimoto for C and R_π |
| `e1_bsc_cell.py` | sonar cell (BSC_p): D*, D_na, D_π(kC), exponents |
| `e2_exact_n.py` | exact joint DP over n components with a hard budget (every-n converse, pooling) |
| `e3_battleship.py` | small Battleship boards with hit/miss shots; goal-dependent exploration; Bernoulli cells |
| `e4_random_anatomy.py` | random-instance test of the cooperative bound; anatomy of the price at frontier vertices |
| `e5_concentration.py` | achievability simulation (hard budget) |
| `e6_exponent.py` | asymmetric binary exponent |
| `e7_adversarial.py` | 31 targeted PASS/FAIL checks (A–H) |
| `e8_cells_strip.py` | anatomy of the price for Battleship cells at k < 1; 1×12 strip under two priors |

The development notes (`papers/p4_theory/THEORY_P4.md`) use their own numbering; P1 is authoritative.
