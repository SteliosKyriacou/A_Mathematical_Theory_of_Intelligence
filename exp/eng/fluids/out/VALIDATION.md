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
| EPANET 2.2 (WNTR EpanetSimulator), 300 random world x configuration cases | all cases: max abs head diff 1.40e-01 m (median 7.9e-03 m), max abs flow diff 2.40e-02 L/s, max head diff / head span 5.6e-04 |
| ... 286 cases with the pump running | max abs head diff 8.90e-02 m (median 7.4e-03 m) |
| ... 14 cases with the pump off/closed (whole district fed from the tank through P15; head spans of up to hundreds of m) | max abs head diff 1.40e-01 m |
| quantised 4-m readings identical to EPANET's | 3597/3600 |
| pump on/off status agreement with EPANET | 300/300 |
| numpy reference vs numba kernel | max head diff 1.6e-10 m |
| continuity residual at solution | 1.9e-11 L/s |
| link energy residual at solution | 5.7e-11 m |

Notes: EPANET was run with accuracy 1e-8 and 1000 trials, D-W head loss, default viscosity
(1.1e-5 ft^2/s = 1.0219e-6 m^2/s), the tank modelled as a fixed-head reservoir (a steady-state snapshot), the
blockages and the TCV as pipe minor-loss coefficients and the pump wear as a scaled single-point head curve.
Residual EPANET differences (median ~1 cm, max ~0.1 m of head, i.e. <0.06 % of the head span) come from EPANET's
own convergence criterion (relative flow change summed over links) and its internal US-unit conversions (most likely); they
only change a quantised reading when the pressure lies within ~0.1 m of a bin boundary (multiples of 4 m).
The referee, the reference agents, s0 and the analysis all use this same solver, so the game itself is
exactly deterministic and self-consistent.
