# Engineering family P2e: hydrofoil section design under hidden operating conditions, with full-field experiments (`airfoil_field`)

This family follows P2d (`../airfoil_bez`) and is more realistic and higher-dimensional. It designs the **main-wing
section of a hydrofoil craft**: water, chord Reynolds number 6.5e5–4.9e6, free transition, a cavitation limit from
speed and submergence depth, multi-point requirements, and manufacturability. The design is **90 B-spline shape
coefficients plus the angle of attack**. Each experiment returns the **complete measured flow solution** in the true
hidden conditions (numbers and figures), the way an engineer would get it from a towing-tank or sea trial. Scalar-only
and images-only return modes serve as comparison arms. After its experiments the agent reports a **belief** about the
hidden world; it is scored separately and never affects grading. The graded physics is live XFOIL (why XFOIL and not
SU2 RANS or a GPU solver: `../../p2e/SOLVER.md`). The plan, driver and cost are in `../../p2e/PLAN.md`.

## Family specification

| item | value |
|---|---|
| geometry (`geom.py`) | camber z_c(x) = Σ c_j N_j(x): cubic clamped B-spline on uniform knots in x (47 basis functions, c_0 = c_46 = 0, **c_1..c_45 free**). Half thickness y_t = s(1−s²)·S(s), s = √x, S = Σ t_j M_j(s): cubic clamped B-spline in s (**t_1..t_45**). This is a CST class/shape split with a B-spline shape function: round LE of radius r_le = t_1²/2, curvature-continuous nose, sharp TE with half wedge angle atan t_45, y_t ≥ 0 by the convex hull. Surfaces z_c ± y_t. 321 cosine-spaced points to XFOIL. |
| conditioning | collocation condition number: cubic B-spline with 45 coefficients 4.8, against 7.1e12 for a degree-44 Bernstein/Bézier/CST basis (`geom.cond_report()`). The B-spline is local (one coefficient moves 4 knot intervals) and well conditioned for any number of coefficients. |
| smoothness (validity) | \|Δ²c_j\| ≤ 0.0025 (c_0 = c_46 = 0 included), \|Δ²t_j\| ≤ 0.025; \|z_c\| ≤ 0.1; t_max ∈ [0.06, 0.22]; y_t unimodal; r_le ≥ 0.002; c_j ∈ [−0.06, 0.14], t_j ∈ [0.03, 0.60]; α ∈ [−2, 10]°. Invalid designs are rejected and not counted. Published sections fit within 1e-4–3e-4 c and satisfy the caps (NACA 63-412 Δ²t = 0.019, Δ²c = 0.0013). |
| public reference | NACA 63-412 fitted in this parameterisation (max error 2.9e-4 c, r_le = 0.0104 vs the published 0.0109) (`GET /reference`) |
| hidden world (`world.py`) | independent uniforms: cruise-speed factor ε ∈ [−0.10, 0.10] (V = v_nom(1+ε)); submergence h ∈ [0.4, 1.2] m; water temperature T ∈ [5, 28] °C, which sets ρ, ν and p_v (standard correlations); Ncrit ∈ [2, 9] (inflow turbulence); installation offset δ ∈ [−1.5, 1.5]°. Derived: Re = Vc/ν, σ = (p_atm + ρgh − p_v)/(½ρV²), Re_to = v_to c/ν. |
| spec (public per task) | **cruise** (α+δ, Re, Ncrit): converged; lift per span within ±4 % of W′; Cd ≤ 0.95·Cd_ref (reference section at the same Cl in the same true flow); Cp_min ≥ −σ/1.15; \|Cm\| ≤ cm_max (\|Cm_ref\| at Cl_nom in the nominal flow + 0.01). **Take-off** (α+δ+6°, v_to = 0.70 v_nom): converged, lift ≥ W′; no stall (α+δ+7.5° converges with higher Cl). **Geometry**: t(0.35) ≥ t_spar ∈ {0.09, 0.10, 0.11}, t(0.95) ≥ 1 mm / c, r_le ≥ 0.005. Spec prior: c ∈ [0.12, 0.25] m, v_nom ∈ [9, 15] m/s, Cl_nom ∈ [0.25, 0.45] → W′. No conditioning on feasibility. |
| experiments | the design (90 floats + α) and condition cruise\|takeoff, evaluated in the TRUE conditions. **fields**: Cl, Cd, Cdp, Cm, transition; per surface node s, x, y, Cp, Ue, Cf, δ*, θ, H; the wake; an off-body u, v, Cp grid 61×31; observed cavitation intervals; log speed; figure and CSV URLs; Gaussian instrument noise at the rates in the rules. **scalar**: Cl (0.05), Cd (0.0005), Cm (0.01), cavitating y/n, speed (0.1 m/s). **images**: 4 PNG figures (Cp, Cf, BL, off-body field), with the scalar values in the titles. |
| off-body field | reconstructed from XFOIL's own solution (`fieldrec.py`): a vortex sheet γ = Ue on the surface, transpiration sources d(Ue δ*)/ds on the foil and wake, and the freestream. Interior speed 0.002–0.008 V; Cp rms error 0.012 at 0.5 % c off the displacement surface. |
| belief report (`beliefs.py`) | format of theory/HANDOFF_interp.md: 5 quantiles per hidden parameter plus an ensemble of 20 plausible worlds (fallback: 20-bin marginals). Private scores: log score on the 20-bin grid, energy score, 50/90 % coverage. Required before /submit (`MTI_BELIEF=before_submit`, default), or requested after /submit on a seeded half of the tasks (`after_submit_half`). |
| tiers | K = 1 and K = 3 experiments, on the same 20 tasks, served to different players |
| sets | pilot hf01..hf20 (public seeds, `secrets/tasks.json`); **evaluation set p2e2** (commit–reveal with a drand beacon, `../../p2e/COMMITMENTS.md`). p2e was withdrawn before any evaluation (spec fix). |

## Tiers and references (`references.py`, `out/references.{json,md}`; 40 prior tasks; every final design graded by live XFOIL in the true world)

| agent | K=0 | K=1 | K=2 | K=3 | info exp 1 (bits) | after 3 |
|---|---|---|---|---|---|---|
| blind (library s0 design) | 0.075 [0.03, 0.20] | | | | | |
| **field-reading engineer** (fields) | | **0.70** [0.55, 0.82] | 0.65 [0.50, 0.78] | 0.70 [0.55, 0.82] | 8.4 (grid 7.8) | 10.5 (grid 9.8) |
| images reader | | 0.55 [0.40, 0.69] | 0.53 [0.38, 0.67] | 0.57 [0.42, 0.72] | 7.6 (7.1) | 10.2 (9.5) |
| scalar reader | | 0.40 [0.26, 0.55] | 0.47 [0.33, 0.63] | 0.45 [0.31, 0.60] | 6.8 (6.4) | 9.3 (8.6) |

* **s0.** The library blind value, averaged over the prior, is s0 = 0.053 (sd 0.007 over specs). The realised blind
  design succeeded on 3 of 40 tasks (0.075). Blind failures are mostly the lift window: in 34 of 40 tasks the ±4 %
  lift window cannot be met with speed ±10 % and incidence ±1.5° unknown; drag fails in 14.
* **Feasibility.** The library (78 shapes) is feasible in the true world in 27 of 40 tasks. A known-world library
  oracle, which uses the library model and no verification, succeeds in 23 of 40. The engineer reaches 28 of 40 at
  K = 1 because the experiment measures the true behaviour of its own candidate.
* **Readers.** Each reader does approximate Bayes over 4000 world particles with the library model (`refs2.py`).
  Experiment 1 is the blind design; later experiments test the posterior-best design; the submission is
  posterior-best with α refined to 0.05°.
  * The likelihoods use the returned summaries: Cl, Cd, Cm, transition, cavitation edges, log speed.
  * The fields reader's remaining failures are lift (10 of 40) and drag (6 of 40). These are library-model errors
    (the pass-1 library against canonical live XFOIL). Extra experiments do not raise success because the reader does
    not correct its model with the observed performance of the candidate. K = 3 is therefore a lower bound on what the
    information allows.
* **Information** (`refs2.info_bits`). Two estimates:
  * 'bits' = log2 M − H(posterior weights), i.e. the information about the continuous world as seen by the
    particles. It saturates at log2 4000 = 12.
  * 'grid' = entropy reduction of the particle histogram over the 4200 cells of the 5×4×5×7×6 grid.

  Both are computed from summary statistics only, so they are lower bounds on the information in the full fields
  (data processing).
* **GP-BO baselines** (`gpbo.py`, `out/gpbo.json`). These run in the 91-dimensional coefficient space (smooth
  perturbations of the reference) and in the 8-dimensional generator space, with budgets 1, 3, 10 and 30 experiments.
  Results: see PLAN.md, where they are filled in when the run completes.

**Ceiling and Γ\*.** The effective information per experiment measured above (≥ 6.8 bits scalar, ≥ 8.4 bits fields)
exceeds log2(1/s0) = 4.2 bits. So the ceiling min(1, 2^{K·R} s0) equals 1 for every mode at K ≥ 1. Nominal R is
larger still: scalar ≈ 23.6 bits (40 × 60 × 30 × 2 × 90 symbols); fields is effectively unbounded (about 9000 noisy
floats). In this family the ceiling does not bind. References bound Γ\*_K from below: Γ_ref = log2(s_ref/s0) =
3.72 bits (fields, K = 1 and 3), 3.38 (images), 2.92 (scalar, K = 1). Γ\*_K ≤ log2(1/s0) = 4.24 bits.

## Robustness of XFOIL for 90-coefficient shapes (`live_check.py` → `out/live_check.json`)

Canonical protocol (pass 1 ITER 100 with 0.25° steps; pass 2 ITER 300 with 0.125° steps; pass 3 with 240 panels).
Three graded points per shape (cruise, take-off, take-off + 1.5°), each at a random prior world and α ∈ [−1, 4]:

| shapes | point | pass 1 | pass 2 | pass 3 | not converged | CPU median / p90 (s) |
|---|---|---|---|---|---|---|
| 40 random smooth 90-coefficient perturbations of the reference (valid under the caps) | cruise | 21 | 0 | 8 | **11** | 1.0 / 47 |
| | take-off | 20 | 0 | 9 | 11 | 7.2 / 58 |
| | take-off + 1.5° | 21 | 0 | 8 | 11 | 2.8 / 48 |
| 20 generator shapes (smooth) | cruise | 20 | 0 | 0 | 0 | 0.3 / 1.0 |
| | take-off | 19 | 1 | 0 | 0 | 1.5 / 2.4 |
| | take-off + 1.5° | 18 | 1 | 0 | 1 | 1.9 / 3.0 |

**90-coefficient shapes with small-scale waviness fail.** The smoothness caps admit shapes with small-scale waviness,
and about a quarter of them do not converge in XFOIL. Panel refinement (pass 3) rescues a fifth of them; pass 2
never does. Smooth shapes converge essentially always. A non-converged cruise point fails the spec, so agents must
produce smooth coefficient sequences. The caps are published and the returns report convergence, so this is part of
the design problem, not a hidden trap. Library polars (pass 1 only): 86.4 % of grid points converged up to 10.5°.

## Referee (`referee.py`; port 8806; systemd user unit `mti-eng-airfoil-field`, `Restart=always`)

* Endpoints:
  * `GET /rules /health /tasks /reference /belief_grid /budget /state`;
  * `POST /experiment /belief /submit`;
  * `GET /fig/<id>_<cp|cf|bl|field>.png` and `/data/<id>_<surface|wake|field>.csv` (capability URLs, 128-bit ids).
* Players (`players.py` or the driver): K, mode, task list, SHA-256 of the token.
* Logs:
  * JSONL state log: every experiment with its true values, beliefs with their private scores, and submissions;
  * GET requests go to a side log.
* Secrets (task key, registry, noise key) live in the private set directory. The rules are neutral and use
  placeholder examples only.
* `test_client.py`: 28/28 PASS on the live unit (auth, validation, smoothness rejection, the three modes, figures
  and CSV, budgets, the belief requirement and format, single submission, state).
* One fields experiment takes about 4 s wall (XFOIL plus 4 figures); the payload is about 63 kB.
* `pilot_agent.py` (players `test_pilot_*`): the reference reader playing through the live referee on hf01–hf06
  gives fields K = 3: 3/6 and scalar K = 1: 2/6.

## Files

`geom.py` geometry · `gen.py` 7-parameter generator (references only) · `xf2.py` XFOIL with fields and polars ·
`fieldrec.py` off-body reconstruction · `returns.py` noise and modes · `viz2.py` figures · `world.py` world, spec,
water · `simlayer.py` grading, Cd_ref, caches · `beliefs.py` belief reports · `referee.py`, `players.py`,
`test_client.py`, `pilot_agent.py` · `make_tasks.py`, `fresh_set.py` task sets · `build_lib.py` library ·
`refs2.py`, `references.py` readers and information · `gpbo.py` GP-BO · `live_check.py` robustness · `diag_spec.py`,
`diag_variants.py`, `out/spec_diagnostics.md` spec diagnostics · `su2case.py`, `bench_su2.py` RANS benchmark ·
`make_figs.py` figures (`figs/`).
