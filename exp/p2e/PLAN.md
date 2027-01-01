# P2e — hydrofoil design with full-field experiments: plan, sets, referee, driver, cost

P2e continues P2a–d. It is a **realistic, high-dimensional engineering design problem** in which each experiment
returns the **complete flow solution**, as a human engineer would get it from a towing-tank or sea trial. Return
modes differ by player: **fields** (numeric arrays and figures), **scalar** (quantised coefficients), **images**
(figures only). A separate **belief report** lets interpretation be measured apart from decision. No AI subject has
been run. The pilots are scripted reference agents using test players.

Family details and numbers: `exp/eng/airfoil_field/README.md`. Solver choice (XFOIL vs SU2 RANS vs GPU) with its
benchmark: `SOLVER.md`. Commit–reveal record: `COMMITMENTS.md`. Spec diagnostics:
`exp/eng/airfoil_field/out/spec_diagnostics.md`.

## 1. Problem

* **Application.** The main-wing section of a foiling craft (chord 0.12–0.25 m, cruise 9–15 m/s, Re 6.5e5–4.9e6).
  The section must:
  * carry the load per span W′ at cruise within ±4 %;
  * beat the incumbent section's cruise drag by 5 % (NACA 63-412 fit, same Cl, same true flow);
  * not cavitate, with a 15 % margin on σ = (p_atm + ρgh − p_v)/(½ρV²);
  * trim (|Cm| cap from the reference);
  * lift W′ at take-off (0.70 v_nom, 6° pitch-up) without stall;
  * provide spar depth at x = 0.35, a 1 mm TE at x = 0.95 and r_le ≥ 0.005.
* **Design.** 90 B-spline coefficients (45 camber + 45 CST-type thickness shape; collocation condition number 4.8
  against 7e12 for Bernstein) plus α. Smoothness caps on second differences keep XFOIL's solution well posed.
* **Hidden world.** Speed factor ±10 %, depth 0.4–1.2 m, water temperature 5–28 °C (sets ρ, ν, p_v), Ncrit 2–9,
  installation offset ±1.5°. The prior is published.
* **Fields do not pin everything.** Fields reveal Re (hence T, given the log speed), Ncrit (transition) and δ (Cl).
  The depth h enters only through σ, and is seen only when the foil cavitates in an experiment.

## 2. Tiers and references (40 prior tasks; live-XFOIL grading of every final design; 95 % Wilson CIs)

| tier | s0 | blind | field-reading engineer | images reader | scalar reader | GP-BO 91-D | GP-BO 8-D |
|---|---|---|---|---|---|---|---|
| K = 1 | 0.053 (library) | 0.075 [0.03, 0.20] | **0.70** [0.55, 0.82] | 0.55 [0.40, 0.69] | 0.40 [0.26, 0.55] | 0/12 [0, 0.24] | 0/12 [0, 0.24] |
| K = 3 | 0.053 | 0.075 | **0.70** [0.55, 0.82] | 0.57 [0.42, 0.72] | 0.45 [0.31, 0.60] | 0/12 [0, 0.24] | 0/12 [0, 0.24] |
| K = 10 (GP-BO only) | | | | | | 0/12 [0, 0.24] | 2/12 = 0.17 [0.05, 0.45] |

**Information per experiment** (approximate Bayes with 4000 particles; summary statistics only, so lower bounds on
the full-field information; cap 12 bits):

| mode | bits after exp 1 | after 2 | after 3 | belief-grid estimate, exp 1 |
|---|---|---|---|---|
| fields | 8.4 | 9.9 | 10.5 | 7.8 |
| images | 7.6 | 9.1 | 10.2 | 7.1 |
| scalar | 6.8 | 8.3 | 9.3 | 6.4 |

**Ceiling and Γ\*.** The world entropy is continuous, so information is defined in two ways:

* (a) log2 of the prior-to-posterior volume ratio (particles);
* (b) entropy reduction on a published discretised grid. The 60480-cell RESOLUTION grid of world.py (15.9 bits) is
  used for the theory; the 4200-cell belief grid (12.0 bits) is used for the estimates.

The ceiling is E_spec[min(1, 2^{K·R} s0(spec))] with R the measured effective bits per experiment. R ≥ 6.8 >
log2(1/s0) = 4.2 bits for every mode, so the ceiling is 1 at K ≥ 1. Nominal R: scalar 23.6 bits; fields effectively
unbounded. Γ_ref = log2(s_ref/s0): 3.72 bits (engineer), 3.38 (images), 2.92 (scalar, K = 1); Γ\* ∈ [3.72, 4.24] bits.
In P2e the gap between agents is a **computation/interpretation** gap, not an information gap. That is the design
intent: the fields carry enough information, and the question is whether an agent can read them.

### 2a. GP-BO baselines (`gpbo.py`, 12 prior tasks, budgets 1/3/10)

GP-BO runs in the 91-D coefficient space and in the 8-D generator space. Its objective is a hinge score of the
cruise returns against prior-nominal estimates of the hidden quantities.

* **91-D: 0 of 12 at K = 1, 3 and 10.** It never leaves the neighbourhood of the reference. All 12 final designs fail
  the drag criterion (the reference section itself cannot beat its own drag by 5 %), 9 fail lift and 8 fail the TE
  thickness.
* **8-D: 0, 0 and 2 of 12 at K = 1, 3 and 10.**

An isotropic GP in 91 dimensions with at most 10 points has no usable model, so GP-BO in the full space fails as
expected. The low-dimensional generator space helps only at budgets far above the tiers. Reading the fields with a
simulator model (engineer: 0.70 at K = 1) is what works.

## 3. Evaluation set (commit–reveal)

* **p2e2**, 20 tasks hf01..hf20. Commitment `1c4586cc…` names drand quicknet round 35318474; it was committed and
  pushed before the round. The set was generated after the round. tasks_sha256 `e3aacb8a…`.
* The first commitment **p2e** was withdrawn before any evaluation, because the first spec version was infeasible.
  Both commitments are reported in `COMMITMENTS.md`.
* Private files (key, registry, noise key, logs): `exp/eng/airfoil_field/secrets/private/p2e2/`.

## 4. Referee

`http://127.0.0.1:8806`, systemd user unit `mti-eng-airfoil-field` (`Restart=always`, template
`deploy/systemd/mti-eng-airfoil-field.service`, conda env `~/.local/mamba/root/envs/cfd`).

* Endpoints: `/rules /health /tasks /reference /belief_grid /budget /state`, `POST /experiment /belief /submit`,
  `/fig/<id>_*.png`, `/data/<id>_*.csv`.
* Logs: a JSONL state log with the true values of every experiment and the private belief scores; GET requests in a
  side log.
* `test_client.py`: 28/28 PASS.
* **Belief protocol.** Format from theory/HANDOFF_interp.md: 5 quantiles per parameter plus 20 ensemble worlds.
  Scored by log score on the 20-bin grid, energy score and coverage, never shown to the agent. Required before
  /submit by default; `MTI_BELIEF=after_submit_half` switches to the theory agent's recommended protocol (after
  /submit, seeded 50 % of tasks).
* **Stored for the interpretation/decision losses:** every experiment (design, true values, measured return), every
  belief (canonical form and ensemble) with its stage, and the graded submission.
  * B_i, the belief-optimal design, comes from `refs2.Task(worlds=ensemble).best()` plus `references.refine_alpha`.
    This is the same optimiser for every agent.
  * A_i, the reference design from the agent's own history, needs posterior particles evaluated with live XFOIL on
    the agent's own (non-library) designs. It will be computed in the analysis.

## 5. Driver (`run.py`; no AI subjects run)

P2x harness: clean `sandbox` profile, scrubbed environment, token records, cost guard `MTI_P2E_COST_CAP` (default
250 USD), resume and adopt. `run` is disabled unless `MTI_P2E_ALLOW_RUN=1`.

* Models: 2 claude-haiku-5-5, 3 claude-sonnet-5-6, 4 claude-opus-5-6, 5 claude-opus-5-5, all at medium reasoning.
  haiku-4-5 is dropped.
* Conditions:
  * **A**: reasoning only, curl only; modes fields and scalar; 5 tasks per session.
  * **B**: Python scratchpad, no airfoil/CFD software; modes fields, scalar and images; 10 tasks per session.
* **Vision:** only images-only sessions get `-t terminal,vision`. The agent downloads the PNGs with curl into its
  scratch directory and calls vision_analyze on the local path, which loads the image into the model's own context.
* Players `e<config><tier><cond><mode><k>`, tiers a = K1 and b = K3. 112 sessions
  (`run.py plan`; pilot: `run.py pilot --cond A --mode f`).

## 6. Pilots (test players, scripted reference reader through the live referee, p2e2 tasks hf01–hf06)

| player | mode | K | success | notes |
|---|---|---|---|---|
| test_pilot_fields_K3 | fields | 3 | 3/6 | beliefs reported after every experiment; all endpoints exercised |
| test_pilot_scalar_K1 | scalar | 1 | 2/6 | |

No LLM pilot was run (the instruction was to run no AI subjects).

## 7. Cost estimate (`cost_estimate.py` → `cost_estimate.json`)

The base is the measured list-price cost per task of the P2d airfoil campaign (same harness, same models), ×1.5 for
the 91-number designs. On top of that comes the payload: fields ≈ 22k tokens per experiment in A (30 % in B), images
6.4k, scalar 0.15k, plus 1.2k per request; each payload is cached and re-read 12× (A) or 25× (B).

USD per session / per 20-task cell:

| K | cond | mode | haiku-5-5 | sonnet-5-6 | opus-5-6 | opus-5-5 | sum |
|---|---|---|---|---|---|---|---|
| 1 | A | fields | 0.28 / 1.1 | 0.69 / 2.8 | 1.48 / 5.9 | 1.76 / 7.0 | 16.8 |
| 1 | A | scalar | 0.14 / 0.6 | 0.28 / 1.1 | 0.67 / 2.7 | 0.95 / 3.8 | 8.2 |
| 1 | B | fields | 0.73 / 1.4 | 6.14 / 12.3 | 11.58 / 23.2 | 10.36 / 20.7 | 57.6 |
| 1 | B | scalar | 0.60 / 1.2 | 5.82 / 11.6 | 10.94 / 21.9 | 9.72 / 19.4 | 54.1 |
| 1 | B | images | 0.72 / 1.4 | 6.13 / 12.3 | 11.56 / 23.1 | 10.34 / 20.7 | 57.5 |
| 3 | A | fields | 0.68 / 2.7 | 1.62 / 6.5 | 3.34 / 13.4 | 3.79 / 15.2 | 37.7 |
| 3 | A | scalar | 0.28 / 1.1 | 0.41 / 1.6 | 0.91 / 3.7 | 1.37 / 5.5 | 11.9 |
| 3 | B | fields | 2.10 / 4.2 | 2.41 / 4.8 | 10.30 / 20.6 | 7.18 / 14.4 | 44.0 |
| 3 | B | scalar | 1.74 / 3.5 | 1.45 / 2.9 | 8.37 / 16.7 | 5.25 / 10.5 | 33.6 |
| 3 | B | images | 2.09 / 4.2 | 2.38 / 4.8 | 10.24 / 20.5 | 7.12 / 14.2 | 43.7 |

**Total ≈ 365 USD** for 4 models × 2 tiers × 5 arms × 20 tasks (112 sessions). This is a central estimate with a
factor-2 uncertainty. B dominates: P2d's condition-B sessions ran 1–2 h with opus. Recommended `--cap` is about
2× the total per batch.
