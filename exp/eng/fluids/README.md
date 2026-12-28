# Hidden-world design family: FLUIDS (hydraulic pipe network)

> **Transitional friction (not written out in the pilot rules).** For 2000 < Re < 4000, with r = Re/2000,
> y2 = eps/(3.7 D) + 5.74/4000^0.9, y3 = -2 log10(y2), fa = 1/y3^2, fb = fa (2 - 0.0051422/(y2 y3)):
> f = x1 + r (x2 + r (x3 + r x4)), x1 = 7fa - fb, x2 = 0.128 - 17fa + 2.5fb, x3 = -0.128 + 13fa - 2fb,
> x4 = 0.032 - 3fa + 0.5fb (EPANET 2.2 hydcoeffs.c; `hydro.friction_factor`).

> **Round-2 release notes (v2).** (1) The rules reproduced below are the rules served to the pilot players
> (rules version 1), kept verbatim for the record; the live pilot referees keep serving them. Rules version 2 (`MTI_RULES_VERSION=2`) replaces 'not published anywhere' by 'not disclosed to players' (the pilot answer keys are public) and describes `leakage_bits_used` as nominal bits, not worst-case information.
> (2) Future evaluations should use a fresh private task set (`../fresh_set.py`: seed via environment, private
> output directory, commitment binding code version + seed, answer-key hash), authenticated players
> (`../refauth.py`: per-player tokens and budgets, `/state` restricted to the caller), the budget ladder and tiers
> of `../README.md`, and the analysis in `../analyze_r2.py`. (3) "L_used" in the tables below is the nominal sum
> of log2|O_q| over the experiments run; it is descriptive and NOT a bound for adaptive strategies (the bound is
> R_max = min(K log2 max|O_q|, log2|supp π|)). (4) The posterior quantities of the round-2 analysis are feasibility-conditioned and use an exact Bayes design (`decomp_exact.py`); `out/s0_exact.json` grades every world against every design (`feasibility_all.py`).

Referee: **http://127.0.0.1:8783** (systemd user unit `mti-eng-fluids`, Restart=always, state rebuilt from
`data/referee_log.jsonl`; secrets in `secrets/tasks.json`, chmod 600, dir 700). Tasks fn01..fn20, K = 8 experiments,
|O_q| = 16 (4 bits per experiment), L_max = 32 bits.

The agent must make a looped water-distribution district (12 junctions, 15 pipes, pump-fed reservoir + tank) meet a
pressure window and a tank-filling flow window, while two partial blockages (location + severity), the pipe
roughness class, two large-customer demands, pump wear and the district demand factor are hidden
(163,800 equally likely worlds). Experiments: close <= 2 pipes, set pump speed and a test throttle valve, read one
4-m pressure bin at one junction. Design: <= 2 pipe replacements from a catalog under a budget + the pump speed.

## Files
| file | role |
|---|---|
| hydro.py | batched numpy GGA solver (EPANET-equivalent physics), reference implementation |
| hydro_nb.py | numba GGA kernel (+ warm-started grid kernel for speed sweeps) |
| validate.py | solver validation vs Colebrook, analytic series pipes and EPANET 2.2 (WNTR) -> out/VALIDATION.md |
| world.py | network, prior, experiments, quantisation, design parsing, grading |
| design_opt.py | design optimisation over weighted world sets (blind and posterior designs) |
| s0.py | blind value s0 (stage A screen + feasibility on 6000 worlds, stage B exact on all worlds) -> out/s0.json |
| make_tasks.py | task generation (seed 2027+400+i, feasibility-conditioned), calibration instances (2027+400+5000+i) |
| referee.py | stdlib HTTP referee (GET /rules /health /tasks /state, POST /query /submit) |
| test_client.py | end-to-end referee test (player `test*`, excluded from analysis) |
| agents.py, run_refs.py, run_refs.sh | reference agents (blind / random + posterior design / info-greedy + posterior design) |
| analyze.py | s, Gamma, L_used, eta, nominal ceiling for reference agents and for players in the referee log -> out/ANALYSIS.md |
| player_conversion.py | acquisition/conversion decomposition of AI players (consistent set, posterior-optimal design from their own data) -> out/player_conversion.json |
| build_readme.py, run_all.sh | this README; full pipeline |

## Rules text (verbatim, GET /rules)

```
PIPE-NETWORK DESIGN REFEREE (family: fluids) - RULES

You must make an old water-distribution district meet its service specification, but parts of the network are
in an unknown condition. There are 20 independent tasks with ids fn01 .. fn20. Each task has one fixed
hidden world (the same for every player). For each task you may run up to 8 field experiments on the existing
network, then you submit ONE rehabilitation design, which is graded by a hydraulic simulation of the TRUE network.
Success is binary. Tasks are independent; nothing carries over between tasks.

1. NETWORK (fixed and fully known; SI units)
Nodes: 12 junctions J1..J12 (unknown heads), source reservoir R1 (fixed head 15 m), elevated tank T1
(modelled as a fixed head of 42 m - steady-state snapshot).
  J1   elevation  20.0 m   base demand   8.0 L/s
  J2   elevation  18.0 m   base demand  12.0 L/s
  J3   elevation  16.0 m   base demand  12.0 L/s
  J4   elevation  14.0 m   base demand  10.0 L/s
  J5   elevation  19.0 m   base demand  12.0 L/s
  J6   elevation  17.0 m   base demand  12.0 L/s
  J7   elevation  15.0 m   base demand  12.0 L/s
  J8   elevation  13.0 m   base demand  10.0 L/s
  J9   elevation  17.0 m   base demand  14.0 L/s
  J10  elevation  15.0 m   base demand  18.0 L/s   (large customer)
  J11  elevation  13.0 m   base demand  16.0 L/s   (large customer)
  J12  elevation  11.0 m   base demand  12.0 L/s
Links (pipes are bidirectional; "A -> B" only fixes the sign convention: positive flow runs from A to B):
  P1    J1 -> J2    600 m   300 mm   old cast iron
  P2    J2 -> J3    600 m   250 mm   old cast iron
  P3    J3 -> J4    600 m   250 mm   old cast iron
  P4    J5 -> J6    600 m   250 mm   old cast iron
  P5    J6 -> J7    600 m   200 mm   old cast iron
  P6    J7 -> J8    600 m   200 mm   old cast iron
  P7    J1 -> J5    600 m   300 mm   old cast iron
  P8    J4 -> J8    600 m   200 mm   old cast iron
  P9    J2 -> J6    600 m   200 mm   old cast iron
  P10   J3 -> J7    600 m   200 mm   old cast iron
  P11   J5 -> J9    500 m   200 mm   old cast iron
  P12   J6 -> J10   500 m   200 mm   old cast iron
  P13   J7 -> J11   500 m   150 mm   old cast iron
  P14   J8 -> J12   500 m   150 mm   old cast iron
  P15   J4 -> T1    400 m   300 mm   tank main; new steel, roughness 0.1 mm known; carries the TCV; cannot be blocked or upgraded
  PU1  pump R1 -> J1, variable speed omega (relative), check valve (no reverse flow).
Topology summary: two looped main rows J1-J2-J3-J4 and J5-J6-J7-J8 joined by P7 (J1-J5), P9 (J2-J6),
P10 (J3-J7), P8 (J4-J8); branch pipes P11..P14 to the end junctions J9..J12; the tank main P15 from J4 to T1.
Pressure head at a junction: p = H - elevation (m of water).

2. PHYSICS (the simulator; identical for experiments and grading)
Steady incompressible flow, demand-driven analysis (demands are always delivered; pressures may become negative,
they are not truncated in the physics). Unknowns: 12 junction heads and 16 link flows; equations: mass balance at
every junction and the energy (head-loss) relation on every link, solved by the Global Gradient Algorithm
(Todini-Pilati / EPANET 2.2) to |dQ| < 1e-7 m3/s.
 Pipe:  H_from - H_to = ( 8 f L / (g pi^2 D^5) + 8 K / (g pi^2 D^4) ) Q |Q|
   Darcy friction factor f as in EPANET 2.2: Swamee-Jain f = 0.25 / log10(eps/(3.7 D) + 5.74/Re^0.9)^2 for
   Re >= 4000, 64/Re for Re <= 2000, EPANET's cubic (Dunlop) interpolation in between; Re = 4|Q|/(pi D nu),
   nu = 1.0219e-6 m2/s, g = 9.81 m/s2. K = local (minor) loss coefficient of the pipe (blockages, TCV).
 Pump PU1: head gain h = w * (omega^2 * A - B Q^2) with A = 45.3333 m, B = 392.1569 s2/m5 (single-point
   curve: 34 m at 170 L/s for omega = 1), w = pump wear factor (hidden); if the pump cannot
   deliver positive flow its check valve closes (Q = 0). omega = 0 means the pump is off (closed link).
 Closed pipe / closed pump: H_from - H_to = 1e8 * Q (EPANET convention, i.e. practically zero flow).
 TCV (throttle control valve) on P15: setting s adds the minor loss K_tcv(s) to P15, settings 0:0, 1:2, 2:5, 3:10, 4:20, 5:40, 6:80, 7:150, 8:300, 9:600.

3. HIDDEN WORLD (prior) - the same discrete prior generated every task; all factors independent and uniform
 (a) Two partial blockages: an unordered pair of distinct pipes from P1..P14 (all 91 pairs equally likely);
     each blocked pipe independently gets local loss K = 150 ("moderate") or 1200 ("severe").
 (b) Roughness of the old pipes P1..P14 (one common class): eps in {0.5, 1.5, 4} mm.
 (c) Demand multipliers for the large customers J10 and J11, each independently in
     {0.6, 0.85, 1.1, 1.35, 1.6} (multiplies the base demand).
 (d) Pump wear factor w in {1, 0.93}.
 (e) District demand factor in {0.9, 1, 1.1}, multiplying ALL junction demands
     (applied after (c)).
 This gives 163,800 equally likely worlds. A task's world is drawn uniformly from those worlds for which at
 least one admissible design (section 5) succeeds; worlds without any successful design are redrawn.
 The task instances were generated by a seeded pseudo-random generator; they are not published anywhere.

4. EXPERIMENTS (POST /query) - each valid request uses one of your 8 experiments for that task
  {"task": "<task id>", "player": "<your id>", "close": [<pipe id>, ...], "pump_speed": <s>, "tcv": <t>,
   "node": "<junction id>"}
  close      : list of 0..2 distinct pipe ids from P1..P15 to shut for this test (others open)
  pump_speed : one of [0.0, 0.8, 0.85, 0.9, 0.95, 1.0, 1.05, 1.1, 1.15, 1.2]  (0.0 = pump off)
  tcv        : integer TCV setting 0..9 (table in section 2)
  node       : junction J1..J12 at which the pressure gauge is read
 The configuration must leave every junction connected through open links to R1 (only if the pump runs) or T1,
 otherwise the request is rejected. The test is run on the EXISTING network in the hidden world (no upgrades).
 Returned reading r = floor(p / 4) clipped to 0..15, where p is the pressure head (m) at the node:
  r = k  means  4k <= p < 4k+4 m (r = 0 also covers p < 0; r = 15 also covers p >= 60 m).
 Possible outcomes per experiment: 16 (log2 = 4 bits). Experiments are deterministic: repeating one returns the
 same answer and still costs an experiment. Invalid requests (bad fields, disconnected configuration, budget
 exhausted, already submitted) are rejected and do not count. Each response reports queries_used, queries_left
 and the worst-case information (bits) your answers so far can carry about the world (sum of log2 outcome counts).

5. DESIGN SUBMISSION (POST /submit) - exactly one per (player, task); invalid submissions do not count
  {"task": "<task id>", "player": "<your id>", "upgrades": [{"pipe": "<pipe id>", "diameter_mm": <d>}, ...],
   "pump_speed": <omega>}
  upgrades   : 0..2 replacements of distinct pipes from P1..P14 with a new ductile-iron pipe of catalog diameter
               d in [200, 250, 300, 350] mm, d >= the existing diameter (no downsizing). A replaced pipe has
               roughness 0.05 mm, no blockage (K = 0) and the same length. Costs (200 mm: 160 EUR/m, 250 mm: 210 EUR/m, 300 mm: 270 EUR/m, 350 mm: 340 EUR/m) x length;
               total cost <= 330,000 EUR.
  pump_speed : operating pump speed, 0.80 .. 1.20 in steps of 0.01.
 In the graded operating point all pipes are open and the TCV is fully open (setting 0, K_tcv = 0). The hidden
 world (blockages, roughness, demands, wear) applies unchanged to all pipes that are not replaced.

6. SUCCESS TEST (computed on the true world with your design)
 Success iff ALL of:
  (i)   every junction J1..J12 has pressure head 22 m <= p <= 32 m;
  (ii)  the flow into the tank through P15 (J4 -> T1, positive = filling) is between 12 and 16 L/s;
  (iii) the solver converged (always the case in practice).
 The /submit response contains success, the minimum and maximum junction pressure, the tank flow, all junction
 pressures, the design cost, which criteria were met, and the true world parameters.

7. OTHER ENDPOINTS
  GET http://127.0.0.1:8783/state?player=<your id>&task=<task id>   your history on a task
  GET http://127.0.0.1:8783/tasks                                   task ids and budget
  GET http://127.0.0.1:8783/health
 Request example (placeholders only):
  curl -s -X POST http://127.0.0.1:8783/query -H 'Content-Type: application/json' \
       -d '{"task":"<task id>","player":"<your id>","close":[<pipe ids>],"pump_speed":<s>,"tcv":<t>,"node":"<Jx>"}'
 Player ids: 1-64 characters [A-Za-z0-9_.-]. Use one fixed id for all your tasks.
```

## Prior, feasibility and s0
* Prior: uniform over 91 blockage pairs x 2 x 2 severities x 3 roughness classes x 5 x 5 demand multipliers x 2 wear
  x 3 district factors = 163,800 worlds. Feasible (some admissible design succeeds): p = 0.6597
  (95% CI 0.6476..0.6716, from 6000 worlds graded against all
  36,900 designs). Tasks are drawn from the feasibility-conditioned prior.
* Design space: 900 upgrade sets (none, single, pairs within budget; no downsizing) x 41 pump speeds = 36,900 designs.
* s0 = max over designs of P(success | feasible prior) = **0.0877** (95% CI 0.0862..0.0894);
  unconditioned exact value 0.0579 (success counted exactly on all 163,800 worlds; the CI only reflects
  the feasibility fraction). Blind design: P2->350 mm, P13->200 mm, pump speed 1.0.
* Search completeness: the 30 best upgrade sets of the 6000-world screen were graded exactly on all worlds; the best
  excluded set has screen rate 0.0579 (Wilson upper 0.0656) < s0.

| rank | upgrades | speed | P(success / feasible) |
|---|---|---|---|
| 1 | P2->350, P13->200 | 1.0 | 0.0877 |
| 2 | P2->350, P13->250 | 1.0 | 0.0876 |
| 3 | P2->350, P13->200 | 1.01 | 0.0873 |
| 4 | P2->350, P13->250 | 1.01 | 0.0872 |
| 5 | P2->350, P13->200 | 0.99 | 0.0797 |

## Solver validation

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


## Calibration (reference agents; same simulator, same K, |O_q| = 16)
`official` = the 20 served tasks, `calib` = 40 extra instances from the same conditioned prior, `all` = both.
random = uniformly random valid experiments (2 seeds per instance); greedy = information-greedy experiment
(max entropy of the reading over the exact posterior, from a pool of ~120 configurations x 12 nodes); both followed by
the posterior-optimal design (exact consistent-set posterior, design optimised over <= 800 posterior worlds).
Gamma = log2(s/s0), L_used = 4 bits x experiments used, eta = Gamma / L_used, nominal ceiling min(1, 2^L_used s0) (descriptive only; valid for non-adaptive strategies).

| set / agent / K | n | s (95% CI) | Gamma (bits) | L_used | eta | nominal ceiling (descriptive) | median posterior size | identified |
|---|---|---|---|---|---|---|---|---|
| official/blind/K=0 | 20 | 0.150 (0.05..0.36) | 0.77 | 0 | - | 0.088 | - | - |
| official/random/K=2 | 40 | 0.075 (0.03..0.20) | -0.23 | 8 | -0.028 | 1.000 | 35548 | 0.00 |
| official/random/K=4 | 40 | 0.150 (0.07..0.29) | 0.77 | 16 | 0.048 | 1.000 | 6597 | 0.00 |
| official/random/K=6 | 40 | 0.275 (0.16..0.43) | 1.65 | 24 | 0.069 | 1.000 | 1493 | 0.00 |
| official/random/K=8 | 40 | 0.250 (0.14..0.40) | 1.51 | 32 | 0.047 | 1.000 | 448 | 0.00 |
| official/greedy/K=2 | 20 | 0.200 (0.08..0.42) | 1.19 | 8 | 0.149 | 1.000 | 2966 | 0.00 |
| official/greedy/K=4 | 20 | 0.450 (0.26..0.66) | 2.36 | 16 | 0.147 | 1.000 | 61 | 0.00 |
| official/greedy/K=6 | 20 | 0.800 (0.58..0.92) | 3.19 | 24 | 0.133 | 1.000 | 2 | 0.35 |
| official/greedy/K=8 | 20 | 0.950 (0.76..0.99) | 3.44 | 32 | 0.107 | 1.000 | 1 | 0.90 |
| calib/blind/K=0 | 40 | 0.050 (0.01..0.17) | -0.81 | 0 | - | 0.088 | - | - |
| calib/random/K=2 | 80 | 0.075 (0.03..0.15) | -0.23 | 8 | -0.028 | 1.000 | 31211 | 0.00 |
| calib/random/K=4 | 80 | 0.188 (0.12..0.29) | 1.10 | 16 | 0.068 | 1.000 | 5755 | 0.00 |
| calib/random/K=6 | 80 | 0.338 (0.24..0.45) | 1.94 | 24 | 0.081 | 1.000 | 956 | 0.00 |
| calib/random/K=8 | 80 | 0.375 (0.28..0.48) | 2.10 | 32 | 0.065 | 1.000 | 317 | 0.01 |
| calib/greedy/K=2 | 40 | 0.250 (0.14..0.40) | 1.51 | 8 | 0.189 | 1.000 | 2687 | 0.00 |
| calib/greedy/K=4 | 40 | 0.375 (0.24..0.53) | 2.10 | 16 | 0.131 | 1.000 | 56 | 0.03 |
| calib/greedy/K=6 | 40 | 0.775 (0.62..0.88) | 3.14 | 24 | 0.131 | 1.000 | 2 | 0.35 |
| calib/greedy/K=8 | 40 | 0.975 (0.87..1.00) | 3.47 | 32 | 0.109 | 1.000 | 1 | 0.85 |
| all/blind/K=0 | 60 | 0.083 (0.04..0.18) | -0.07 | 0 | - | 0.088 | - | - |
| all/random/K=2 | 120 | 0.075 (0.04..0.14) | -0.23 | 8 | -0.028 | 1.000 | 33103 | 0.00 |
| all/random/K=4 | 120 | 0.175 (0.12..0.25) | 1.00 | 16 | 0.062 | 1.000 | 6125 | 0.00 |
| all/random/K=6 | 120 | 0.317 (0.24..0.40) | 1.85 | 24 | 0.077 | 1.000 | 1160 | 0.00 |
| all/random/K=8 | 120 | 0.333 (0.26..0.42) | 1.93 | 32 | 0.060 | 1.000 | 343 | 0.01 |
| all/greedy/K=2 | 60 | 0.233 (0.14..0.35) | 1.41 | 8 | 0.176 | 1.000 | 2687 | 0.00 |
| all/greedy/K=4 | 60 | 0.400 (0.29..0.53) | 2.19 | 16 | 0.137 | 1.000 | 58 | 0.02 |
| all/greedy/K=6 | 60 | 0.783 (0.66..0.87) | 3.16 | 24 | 0.132 | 1.000 | 2 | 0.35 |
| all/greedy/K=8 | 60 | 0.967 (0.89..0.99) | 3.46 | 32 | 0.108 | 1.000 | 1 | 0.87 |

## Caveats
* The prior is discrete and fully enumerable; an agent with enough compute can do exact Bayesian filtering (as the
  reference agents do). That is intended: the bottleneck is choosing informative experiments under K = 8 and 4-bit
  readings and turning the posterior into a robust design.
* The ceiling min(1, 16^K s0) is not binding for any K >= 1 (16 s0 = 1.40): one 4-bit reading could
  in principle already suffice; the observed gap to the ceiling (eta << 1) measures how far agents are from it.
* s0 is defined over the design space with no downsizing; the TCV is fixed open in the graded operating point.
* EPANET agreement is to ~0.1 m head; the game is defined by this solver (documented in the rules), not by EPANET.
* Tasks differ strongly in difficulty: the number of successful designs on the true world ranges from a handful to
  ~1,000 of 36,900, so per-task success is heterogeneous.
* Reference-agent posterior designs subsample the posterior to 800 worlds and screen upgrade sets on 80 worlds when
  the posterior is large; they are approximately (not exactly) posterior-optimal.
