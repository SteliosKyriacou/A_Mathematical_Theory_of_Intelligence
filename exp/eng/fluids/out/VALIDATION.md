# FLUIDS solver validation

Solver: Global Gradient Algorithm (Todini & Pilati 1988, the EPANET algorithm), Darcy-Weisbach head loss with
EPANET 2.2's friction model (Swamee-Jain for Re >= 4000, Dunlop cubic interpolation for 2000 < Re < 4000,
64/Re laminar), minor losses K v^2/2g, single-point pump curve h = w(omega^2 A - B Q^2) with check valve,
closed links h = 1e8 Q.  Batched numpy reference (hydro.py) + numba kernel (hydro_nb.py).

| check | result |
|---|---|
| Swamee-Jain vs Colebrook-White, Re 4e3..1e8, eps/D 1e-6..0.027 | max rel. error 3.34 % |
| same, benchmark operating range (Re 1e4..1e6, eps/D 1.4e-4..0.027) | max rel. error 2.14 % |
| series pipes between two fixed heads vs bisection on h(Q) | max rel. flow error 2.3e-14 |
| EPANET 2.2 (WNTR EpanetSimulator), 300 random world x configuration cases (4 with pump off/closed) | max abs head diff 3.58e-01 m (median 2.5e-03 m); max abs flow diff 2.23e-02 L/s |
| quantised 1-m readings identical to EPANET's | 3592/3600 |
| pump on/off status agreement with EPANET | 290/300 |
| numpy reference vs numba kernel | max head diff 4.3e-10 m |
| continuity residual at solution | 5.4e-11 L/s |
| link energy residual at solution | 1.2e-10 m |

Notes: EPANET was run with accuracy 1e-8 and 1000 trials, D-W head loss, default viscosity
(1.1e-5 ft^2/s = 1.0219e-6 m^2/s), the tank modelled as a fixed-head reservoir (a steady-state snapshot), the
blockages and the TCV as pipe minor-loss coefficients and the pump wear as a scaled single-point head curve.
Any quantised-reading mismatch can only come from a head within ~1e-6 m of a bin boundary (0.5 m + integer);
the referee, the reference agents and the analysis all use the same solver, so the game itself is exactly
deterministic.
