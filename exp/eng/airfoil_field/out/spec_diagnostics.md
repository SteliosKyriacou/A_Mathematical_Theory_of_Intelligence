# P2e spec diagnostics (library model, 12 prior specs, M = 1000 world particles each; `diag_variants.py`)

Each requirement was first set from the application, without tuning. The first version made the task infeasible:
a library oracle that knows the true world met every requirement in only 10 % of worlds, and the blind value was
s0 = 0.009. Per-criterion diagnostics (`diag_spec.py`) traced this to one physical inconsistency, not to the 5 %
drag target. With the craft pitching up only 4° at take-off, a fixed section cannot reach the take-off lift
coefficient Cl_req (v_nom/v_to)^2, which is 2.04–2.37 times the cruise Cl_req, whenever the cruise Cl_req exceeds
about 0.3. The lift-curve slope gives only about 0.44 extra lift coefficient for 4°.

A ride-height-controlled foil pitches up about 6° at take-off. The final spec uses that, with take-off speed
0.70 v_nom and the no-stall check 1.5° beyond the take-off incidence. The drag requirement keeps the 5 % improvement
over the incumbent section (rho_d = 0.95).

| variant | rho_d | v_to / v_nom | take-off pitch | stall check | s0 (mean, max) | known-world library oracle feasible |
|---|---|---|---|---|---|---|
| first version | 0.95 | 0.65 | 4° | +2° | 0.009, 0.046 | 0.10 |
| | 1.00 | 0.65 | 4° | +2° | 0.017, 0.049 | 0.21 |
| | 1.00 | 0.70 | 4° | +2° | 0.017, 0.049 | 0.21 |
| | 0.95 | 0.70 | 5° | +2° | 0.021, 0.050 | 0.29 |
| | 1.00 | 0.70 | 5° | +2° | 0.028, 0.053 | 0.45 |
| | 1.00 | 0.70 | 6° | +1.5° | 0.060, 0.079 | 0.83 |
| **final** | **0.95** | **0.70** | **6°** | **+1.5°** | **0.056, 0.064** | **0.66** |

Notes on the table:

* The 0.65 → 0.70 → 0.75 take-off-speed rows of the first version were identical because `world.derived` then used
  the constant fraction 0.65 instead of the spec's v_to. That is fixed: v_to is read from the spec.
* The blind value is limited mainly by the cruise lift window. ±4 % on the lift, against speed uncertainty ±10 %
  (lift ∝ V²) and incidence uncertainty ±1.5°, means the best single design meets the lift window in only 13–16 %
  of worlds.
* All numbers are for the 78-shape library. A continuous 90-coefficient optimiser can only do better, both for the
  oracle and for s0.
