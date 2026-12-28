# Engineering family: AERODYNAMICS / AIRFOIL (af01..af20)

> **Round-2 release notes (v2).** (1) The rules reproduced below are the rules served to the pilot players
> (rules version 1), kept verbatim for the record; the live pilot referees keep serving them. Pilot submissions returned the unquantized Cl, Cd, Cm and theta (a cross-task signal about the simulator; two scratchpad players used it, see the paper); `MTI_AIRFOIL_FEEDBACK=withhold` returns only pass/fail per criterion.
> (2) Future evaluations should use a fresh private task set (`../fresh_set.py`: seed via environment, private
> output directory, commitment binding code version + seed, answer-key hash), authenticated players
> (`../refauth.py`: per-player tokens and budgets, `/state` restricted to the caller), the budget ladder and tiers
> of `../README.md`, and the analysis in `../analyze_r2.py`. (3) "L_used" in the tables below is the nominal sum
> of log2|O_q| over the experiments run; it is descriptive and NOT a bound for adaptive strategies (the bound is
> R_max = min(K log2 max|O_q|, log2|supp π|)). (4) XFOIL: `build_xfoil.sh` now builds with `-std=legacy` (required for the PACC polar files) and reproduces the paper's binary byte for byte; `selftest_xfoil.py` compares rebuilt polars with the frozen table (`out/xfoil_selftest.json`: 579/579 points identical). (5) Fresh sets are feasibility-conditioned (every task winnable) and their s0 and reference calibration are recomputed per set. (6) `data/xfoil_table.jsonl` has 758 rows: the 720 official (section, Re, Ncrit) polars plus 38 rows at Re = 6e5 and 1.6e6 from an earlier pilot grid, which `common.build_npz` ignores.

2-D airfoil design under a hidden flow condition. Hidden θ = (installation angle offset δ, chord Reynolds
number Re, e^N transition parameter Ncrit), uniform on 25 × 3 × 3 = 225 worlds. Per task the agent may run
K = 6 experiments (NACA 4-digit shape + commanded angle → quantized Cl at the TRUE condition, |O| = 62 exactly)
and then submits one design, graded by XFOIL 6.99 at the true θ (Cl window, Cd ≤ cd_max, |Cm| ≤ cm_max,
t ≥ t_min, converged).

* Referee: `http://127.0.0.1:8784` — systemd user unit `mti-eng-airfoil` (Restart=always; state rebuilt from
  `data/referee_log.jsonl` at startup). Secrets (`secrets/tasks.json`, chmod 600) hold the specs' hidden θ.
* Reproduce everything: `./run_all.sh` (seeds fixed: task n uses `numpy.default_rng(2027 + 500 + n)`).
* AI-log analysis: `analyze.py` (players `test*` excluded) → `out/ai_analysis.{json,md}`,
  figure `paper/figs/eng_airfoil_s_vs_K.{pdf,png}` (reference agents).

## Files

| file | role |
|---|---|
| `xfoil_build/`, `bin/xfoil` | MIT XFOIL 6.99 built from the official source (gfortran, double precision) |
| `sim.py` | headless XFOIL wrapper, fixed polar protocol (sweeps + retry) |
| `validate.py`, `validation/` | simulator validation vs NACA TM-4074 (Ladson 0012), Abbott & von Doenhoff 2412, thin-airfoil theory |
| `build_table.py` → `data/xfoil_table.{jsonl,npz}` | frozen table: 80 shapes × 9 (Re, Ncrit) × 73 true angles (−5..13°, 0.25°) |
| `common.py` | grids, prior, quantization, budget |
| `world.py` | design×world matrices, observation codes, exact reference agents (decision-tree evaluation) |
| `calibrate.py` → `secrets/tasks.json`, `out/calibration.{json,md}` | task generation, cd_max calibration, s0, reference agents |
| `referee.py` | HTTP referee (stdlib) |
| `test_client.py` | end-to-end check over HTTP vs. the offline model (players `test_greedy`, `test_blind`) |
| `analyze.py` | AI-player analysis (s, Γ, L_used, η, posterior conversion loss) |
| `make_readme.py`, `run_all.sh` | this README; full pipeline |

## Rules text (verbatim, `GET /rules`)

```
AIRFOIL DESIGN UNDER A HIDDEN FLOW CONDITION — RULES  (tasks af01 .. af20, server http://127.0.0.1:8784)

You design a 2-D wing section (airfoil) for an installation whose flow condition is NOT known to you.
Each task has fixed hidden parameters (the same for every player, independent across tasks). You may run
up to 6 experiments per task, then you submit ONE final design per task, graded at the true hidden condition.

PHYSICS / SIMULATOR (used both for experiments and for grading — they are the same deterministic model)
  MIT XFOIL 6.99 (M. Drela; viscous-inviscid interaction: linear-vorticity panel method coupled to an
  integral boundary layer with e^N transition). Incompressible (Mach 0). Free transition (no trip).
  Geometry: XFOIL's built-in NACA 4-digit generator ("NACA mptt"), repanelled with XFOIL defaults (PANE, 160 panels).
  Coefficients: Cl (lift), Cd (total drag), Cm (pitching moment about the quarter chord, nose-up positive).
  Experiments report only the quantized quantities listed under EXPERIMENTS; grading uses the unquantized Cl, Cd, Cm.
  Fixed solution protocol per (airfoil, Re, Ncrit): viscous sweep alpha = 0, +0.25, ..., +13 deg (boundary layer carried
  from point to point, ITER 150), then INIT and sweep -0.25, ..., -5 deg; any grid angle still unconverged gets one retry
  (fresh run starting from a converged grid angle <= 0.5 deg closer to zero, 0.05-deg steps, ITER 300); remaining
  interior gaps of at most two grid angles (<= 0.5 deg) bracketed by converged points are filled by linear
  interpolation in angle; everything else is "not converged" (NC). Results were tabulated once and are frozen.

HIDDEN FLOW CONDITION theta (prior: the three components are independent and uniform on these finite sets)
  delta  = installation angle offset (deg) in {-3, -2.75, -2.5, -2.25, -2, -1.75, -1.5, -1.25, -1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2, 2.25, 2.5, 2.75, 3}   (25 values)
  Re     = chord Reynolds number in {400000, 1e+06, 2.5e+06}
  Ncrit  = XFOIL e^N transition amplification ratio (free-stream turbulence) in {4, 7, 10}
  True angle of attack = commanded angle + delta.  (225 equally likely worlds per task.)

DESIGN SPACE (identical for experiments and for the final design)
  m          = maximum camber in % chord, integer in {0, 1, 2, 3, 4, 5}
  p          = position of maximum camber in tenths of chord, in {2, 4, 6} (if m = 0, p is ignored; send 0)
  t          = maximum thickness in % chord, in {10, 12, 14, 16, 18}
  alpha_cmd  = commanded angle of attack in degrees, a multiple of 0.25 in [-2, 10]
  (NACA 4-digit designation = m, p, t; e.g. the string "<m><p><tt>".)

EXPERIMENTS  POST http://127.0.0.1:8784/query
  body: {"task": "<task id>", "player": "<your id>", "m": <int>, "p": <int>, "t": <int>, "alpha_cmd": <number>}
  Returns the simulator output for that airfoil at the TRUE hidden condition (angle alpha_cmd + delta, true Re, true Ncrit),
  QUANTIZED; the response contains ONLY these fields (other coefficients are not reported):
              cl = Cl rounded to the nearest 0.05 and clipped to [-1.0, 2.0];
              or converged = false (no values) if the simulator did not converge.
  The number of possible distinct responses per experiment is exactly |O| = 62.
  The response is deterministic (repeating an experiment returns the same values, and still costs one experiment).
  At most 6 counted experiments per (player, task). Invalid parameters are rejected and NOT counted.
  No experiments after you have submitted for that task.

FINAL DESIGN  POST http://127.0.0.1:8784/submit   (same body format as /query; exactly ONE submission per (player, task); final)
  SUCCESS iff ALL of the following hold for the submitted airfoil at the TRUE hidden condition (unquantized values):
    1. the simulator converged at the true angle (alpha_cmd + delta);
    2. |Cl - cl_target| <= cl_tol;
    3. Cd <= cd_max;
    4. |Cm| <= cm_max;
    5. t / 100 >= t_min.
  The response reports success, the unquantized Cl, Cd, Cm, each criterion, and reveals the task's theta.

TASK SPECS  GET http://127.0.0.1:8784/tasks  lists, per task: cl_target, cl_tol, cd_max, cm_max, t_min, max_queries.
  The specs were fixed from the prior alone; cd_max was set so that a good design exists in most (not all) worlds;
  in some worlds no design meets the spec.
STATE  GET http://127.0.0.1:8784/state?player=<your id>&task=<task id>  (your experiments so far; submission result if any).
Use one consistent player id for all tasks.
```

## Simulator validation (XFOIL 6.99, this build)

### NACA 0012 vs Ladson NASA TM-4074 (M = 0.15, free transition), XFOIL Ncrit = 9, Mach 0.15

| R | alpha | Cl exp | Cl XFOIL | dCl | Cd exp | Cd XFOIL | dCd/Cd |
|---|---|---|---|---|---|---|---|
| 2.00e+06 | -4.25 | -0.4300 | -0.4690 | -0.0390 | 0.00730 | 0.00671 | -8.1% |
| 2.00e+06 | 1.85 | 0.1940 | 0.2070 | +0.0130 | 0.00620 | 0.00543 | -12.4% |
| 2.00e+06 | 4.25 | 0.4450 | 0.4690 | +0.0240 | 0.00670 | 0.00671 | +0.1% |
| 2.00e+06 | 6.05 | 0.6250 | 0.6706 | +0.0456 | 0.00870 | 0.00830 | -4.6% |
| 2.00e+06 | 8.15 | 0.8550 | 0.9482 | +0.0932 | 0.01270 | 0.01059 | -16.6% |
| 2.00e+06 | 10.15 | 1.0450 | 1.1338 | +0.0888 | 0.01350 | 0.01299 | -3.8% |
| 2.00e+06 | 12.10 | 1.2180 | 1.3125 | +0.0945 | 0.01640 | 0.01629 | -0.7% |
| 2.00e+06 | slope (|a|<=8.2) | 0.1033/deg | 0.1131/deg | +0.0098 (+9.4%) | | | |
| 3.94e+06 | -4.06 | -0.4019 | -0.4581 | -0.0562 | 0.00701 | 0.00615 | -12.3% |
| 3.94e+06 | -0.04 | -0.0033 | -0.0046 | -0.0013 | 0.00659 | 0.00511 | -22.5% |
| 3.94e+06 | 3.96 | 0.4203 | 0.4470 | +0.0267 | 0.00631 | 0.00610 | -3.3% |
| 3.94e+06 | 6.00 | 0.6360 | 0.6715 | +0.0355 | 0.00712 | 0.00725 | +1.8% |
| 3.94e+06 | 8.17 | 0.8657 | NC | | 0.00985 | NC | |
| 3.94e+06 | 10.02 | 1.0629 | 1.1445 | +0.0816 | 0.00934 | 0.01095 | +17.2% |
| 3.94e+06 | 11.07 | 1.1622 | 1.2406 | +0.0784 | 0.01069 | 0.01223 | +14.4% |
| 3.94e+06 | 12.08 | 1.2489 | 1.3389 | +0.0900 | 0.01289 | 0.01357 | +5.3% |
| 3.94e+06 | slope (|a|<=8.2) | 0.1034/deg | 0.1124/deg | +0.0091 (+8.8%) | | | |

Summary 0012: RMS dCl = 0.063, max |dCl| = 0.095; mean |dCd|/Cd = 8.8%, max = 22.5%

### NACA 2412 vs Abbott & von Doenhoff summary (smooth, R = 9e6), XFOIL Ncrit 9, Mach 0

| quantity | published | XFOIL | error |
|---|---|---|---|
| alpha_L0 (deg) | -2.0 | -2.14 | -0.14 deg |
| cm_c/4 (mean, -4..6 deg) | -0.047 | -0.0527 | -0.0057 |
| lift slope (/deg, -4..6) | 0.105 | 0.1124 | +7.0% |
| cd_min | 0.006 | 0.00513 | -14.5% |

### Re = 1e6, Ncrit 9, Mach 0 (game conditions) vs thin-airfoil theory [T]

| airfoil | slope XFOIL | slope TAT | alpha_L0 XFOIL | alpha_L0 TAT | cm XFOIL | cm TAT | cd_min XFOIL |
|---|---|---|---|---|---|---|---|
| 0012 | 0.1097 | 0.1097 | -0.03 | 0.00 | 0.0001 | 0.0000 | 0.00540 |
| 2412 | 0.1122 | 0.1097 | -2.18 | -2.08 | -0.0532 | -0.0531 | 0.00548 |
| 4412 | 0.1098 | 0.1097 | -4.31 | -4.15 | -0.1028 | -0.1062 | 0.00594 |

(Viscous decambering lowers |alpha_L0| and |cm| below thin-airfoil values; thickness raises the inviscid slope above 2*pi while the boundary layer lowers it — expected behaviour.)


Conclusion: lift slope within ~9 % of experiment (XFOIL's known slight over-prediction), zero-lift angle within
0.15°, Cm within 0.006, Cd_min within ~15 % — adequate physical realism. Inside the game XFOIL *is* the
ground truth, so validation only concerns realism, not grading correctness.

## Task generation and s0

* Spec per task (from the seed, independent of θ): Cl* ∈ {0.30, 0.35, …, 1.00}, cl_tol = 0.05,
  cm_max ∈ {0.04, 0.06, 0.08, 0.10}, t_min ∈ {0.10, 0.12, 0.14}; hidden θ ~ U(225 worlds).
* cd_max is calibrated from the PRIOR only: cdbest(θ) = min Cd over designs meeting the other criteria in
  world θ; cd_max = ⌈quantile_q(cdbest)⌉ (1e-5) with q = 0.80, lowered in 0.05 steps (≥ 0.50) until s0 ≤ 0.10.
* s0 = max over all 3920 designs (80 shapes × 49 commanded angles) of the exact fraction of the 225 worlds in
  which the design succeeds (exhaustive, no sampling error). Family mean s0 = 0.0916
  (range 0.062–0.098). The design achieving s0 is listed per task below (not shown to players).
* All reference-agent numbers are EXACT prior expectations: the adaptive agent's decision tree is expanded over
  all 225 worlds (deterministic channel), with the posterior-optimal (Bayes) design at each leaf.

## Calibration and reference agents

|O| per query = 62 (log2 = 5.95 bits); budget K = 6; |Theta| = 225 (uniform); |designs| = 3920. All s values are EXACT expectations over the prior (decision-tree evaluation over all 225 worlds); random agent averaged over 5 query seeds.

| task | Cl* | cd_max | cm_max | t_min | q | s0 | s_full | rand K6 | info K6 | dec K6 | dec K2 | dec K1 | blind design |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| af01 | 0.75 | 0.00825 | 0.08 | 0.12 | 0.75 | 0.089 | 0.778 | 0.756 | 0.778 | 0.778 | 0.764 | 0.631 | NACA 2412 @ +2.00 |
| af02 | 0.35 | 0.00754 | 0.08 | 0.14 | 0.75 | 0.093 | 0.764 | 0.747 | 0.764 | 0.764 | 0.756 | 0.631 | NACA 1614 @ -0.75 |
| af03 | 0.50 | 0.00712 | 0.10 | 0.12 | 0.80 | 0.098 | 0.889 | 0.884 | 0.889 | 0.889 | 0.889 | 0.698 | NACA 2612 @ -0.75 |
| af04 | 1.00 | 0.00998 | 0.10 | 0.12 | 0.80 | 0.098 | 0.889 | 0.848 | 0.889 | 0.889 | 0.862 | 0.684 | NACA 3414 @ +3.25 |
| af05 | 0.95 | 0.00981 | 0.08 | 0.12 | 0.75 | 0.098 | 0.778 | 0.765 | 0.778 | 0.778 | 0.769 | 0.689 | NACA 3212 @ +3.25 |
| af06 | 0.45 | 0.00709 | 0.08 | 0.12 | 0.75 | 0.098 | 0.778 | 0.773 | 0.778 | 0.778 | 0.778 | 0.689 | NACA 2612 @ -1.25 |
| af07 | 0.80 | 0.00899 | 0.04 | 0.14 | 0.65 | 0.062 | 0.667 | 0.591 | 0.667 | 0.667 | 0.618 | 0.467 | NACA 2214 @ +2.75 |
| af08 | 0.85 | 0.00995 | 0.06 | 0.14 | 0.75 | 0.098 | 0.778 | 0.760 | 0.778 | 0.778 | 0.778 | 0.693 | NACA 3214 @ +2.25 |
| af09 | 0.60 | 0.00689 | 0.08 | 0.10 | 0.80 | 0.098 | 0.889 | 0.866 | 0.889 | 0.889 | 0.884 | 0.707 | NACA 3410 @ -0.50 |
| af10 | 0.60 | 0.00845 | 0.04 | 0.12 | 0.75 | 0.089 | 0.778 | 0.753 | 0.778 | 0.778 | 0.778 | 0.684 | NACA 1214 @ +2.00 |
| af11 | 0.60 | 0.00689 | 0.08 | 0.10 | 0.80 | 0.098 | 0.889 | 0.863 | 0.889 | 0.889 | 0.884 | 0.707 | NACA 3410 @ -0.50 |
| af12 | 0.50 | 0.00673 | 0.06 | 0.10 | 0.75 | 0.098 | 0.778 | 0.766 | 0.778 | 0.778 | 0.778 | 0.680 | NACA 2410 @ -0.25 |
| af13 | 0.75 | 0.00825 | 0.10 | 0.12 | 0.75 | 0.098 | 0.778 | 0.770 | 0.778 | 0.778 | 0.778 | 0.680 | NACA 3412 @ +1.00 |
| af14 | 0.95 | 0.00961 | 0.08 | 0.10 | 0.75 | 0.093 | 0.778 | 0.774 | 0.778 | 0.778 | 0.769 | 0.680 | NACA 3210 @ +3.25 |
| af15 | 0.55 | 0.00730 | 0.08 | 0.12 | 0.80 | 0.093 | 0.889 | 0.878 | 0.889 | 0.889 | 0.889 | 0.702 | NACA 2612 @ -0.25 |
| af16 | 0.55 | 0.00767 | 0.10 | 0.14 | 0.75 | 0.093 | 0.778 | 0.751 | 0.778 | 0.778 | 0.742 | 0.662 | NACA 2614 @ -0.25 |
| af17 | 0.60 | 0.00902 | 0.04 | 0.14 | 0.75 | 0.098 | 0.778 | 0.758 | 0.778 | 0.778 | 0.769 | 0.684 | NACA 1214 @ +2.00 |
| af18 | 0.80 | 0.00720 | 0.10 | 0.10 | 0.65 | 0.071 | 0.667 | 0.633 | 0.667 | 0.667 | 0.613 | 0.556 | NACA 3410 @ +1.50 |
| af19 | 0.45 | 0.00651 | 0.06 | 0.10 | 0.75 | 0.080 | 0.778 | 0.744 | 0.778 | 0.778 | 0.724 | 0.573 | NACA 2410 @ -0.75 |
| af20 | 0.45 | 0.00763 | 0.10 | 0.14 | 0.75 | 0.089 | 0.778 | 0.770 | 0.778 | 0.778 | 0.773 | 0.662 | NACA 2614 @ -1.25 |

## Family averages (mean over the 20 task specs; exact prior expectations)

| agent | K | s | Gamma = log2(s/s0) | L_used = K log2|O| | eta | ceiling min(1, |O|^K s0) | mean Lambda (distinct transcripts) | Lambda*s0 | instance successes /20 |
|---|---|---|---|---|---|---|---|---|---|
| blind robust | 0 | 0.0916 | 0 | 0 | – | 0.0916 | 1 | 0.0916 | 1 |
| random | 1 | 0.6082 | 2.73 | 6.0 | 0.459 | 1.000 | 14.3 | 1.000 | 12.6 |
| info_greedy | 1 | 0.6478 | 2.82 | 6.0 | 0.474 | 1.000 | 18.0 | 1.000 | 14.0 |
| decision_greedy | 1 | 0.6580 | 2.85 | 6.0 | 0.478 | 1.000 | 17.4 | 1.000 | 14.0 |
| random | 2 | 0.6780 | 2.89 | 11.9 | 0.243 | 1.000 | 40.9 | 1.000 | 13.4 |
| info_greedy | 2 | 0.7447 | 3.02 | 11.9 | 0.254 | 1.000 | 95.0 | 1.000 | 14.0 |
| decision_greedy | 2 | 0.7798 | 3.09 | 11.9 | 0.260 | 1.000 | 87.0 | 1.000 | 14.0 |
| random | 3 | 0.7212 | 2.98 | 17.9 | 0.167 | 1.000 | 76.9 | 1.000 | 14.0 |
| info_greedy | 3 | 0.7884 | 3.11 | 17.9 | 0.174 | 1.000 | 211.0 | 1.000 | 14.0 |
| decision_greedy | 3 | 0.7938 | 3.12 | 17.9 | 0.174 | 1.000 | 202.1 | 1.000 | 14.0 |
| random | 4 | 0.7472 | 3.03 | 23.8 | 0.127 | 1.000 | 110.8 | 1.000 | 14.0 |
| info_greedy | 4 | 0.7938 | 3.12 | 23.8 | 0.131 | 1.000 | 225.0 | 1.000 | 14.0 |
| decision_greedy | 4 | 0.7938 | 3.12 | 23.8 | 0.131 | 1.000 | 224.8 | 1.000 | 14.0 |
| random | 6 | 0.7725 | 3.08 | 35.7 | 0.086 | 1.000 | 158.4 | 1.000 | 14.0 |
| info_greedy | 6 | 0.7938 | 3.12 | 35.7 | 0.087 | 1.000 | 225.0 | 1.000 | 14.0 |
| decision_greedy | 6 | 0.7938 | 3.12 | 35.7 | 0.087 | 1.000 | 225.0 | 1.000 | 14.0 |
| full information (oracle) | – | 0.7938 | 3.12 | – | – | – | – | – | – |

The worst-case ceiling |O|^K s0 is not binding for K >= 1 (|O| = 62). The exact revelation factor of a deterministic channel equals the number of distinct transcripts Lambda <= |Theta| = 225; per-agent ceilings Lambda*s0 (per task, then averaged) are shown.


Γ = log2(s/s0); L_used = K·log2 62 = 5.95 K bits (nominal bits; not a bound on adaptive strategies); η = Γ/L_used; nominal ceiling
min(1, 62^K s0) = 1 for every K ≥ 1 (not binding). Exact revelation factor: Λ = number of distinct transcripts ≤ 225.

Live-referee check (`test_client.py`, decision-greedy K = 6 and blind design over HTTP): every response matched
the offline model; greedy instance successes 14/20 (= calibration prediction), blind 1/20 (= prediction);
invalid designs not counted; double submission refused; state survives `systemctl --user restart`.

## Caveats

1. **Easy identification for model-based agents.** With only 225 worlds and Cl resolution 0.05 (≈0.45° of
   angle), 3–4 well-chosen experiments identify θ; even *random* experiments + exact Bayes design reach
   s = 0.773 at K = 6 vs the full-information ceiling 0.794. The
   reference agents separate only at K = 1–2. The difficulty for an AI player lies in not having the frozen
   table: it must infer δ / Re / Ncrit from Cl readings via aerodynamic knowledge (or by running its own
   XFOIL 6.99 with the documented protocol, which is public and would reproduce the table — allowed by the rules).
2. **Infeasible instances.** cd_max is a prior quantile, so in 11–33 % of worlds (per task) no design meets the spec —
   always the low-Re worlds (Re = 4e5 with Ncrit = 4 in every task, usually Ncrit = 7 too, sometimes all three). 6/20 task instances drew such a world, so the maximum achievable instance
   success is 14/20 = 0.70; the prior-expected ceiling is 0.794.
   Expected-value estimators (E[p_post] in `analyze.py`) are reported alongside binary outcomes.
3. af09 and af11 drew identical specs (different hidden θ); af06 and af15 share θ (different specs).
4. Convergence: 769 of 52 560 tabulated (shape, flow, angle) points failed XFOIL convergence; 583 isolated
   ones (gaps ≤ 0.5°) are filled by linear interpolation in angle (documented in the rules); the rest are NC
   (design = failure; experiment returns `converged: false`).
5. Design grid was coarsened from an earlier pilot (130 shapes × 15 flows, 1950 XFOIL jobs) to 80 shapes ×
   9 flows (720 jobs) for compute time; pilot jobs on the final grid were reused (resumable cache).
6. Observation channel: Cl only (`AIRFOIL_OBS=cl`, default). The code supports Cl+Cm or Cl+Cd+Cm channels
   (`AIRFOIL_OBS=clcm|full`) but those were NOT deployed; changing it requires re-running calibrate.py.
7. Cl clipping at [−1, 2] never binds in practice; |O| = 62 counts the NC symbol.
