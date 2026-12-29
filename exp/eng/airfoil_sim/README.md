# Engineering family: AIRFOIL WITH A SIMULATOR BUDGET (P4, "the price of computation")

Known-physics airfoil design. Every task states its flow condition (chord Reynolds number Re, XFOIL transition
parameter Ncrit, Mach 0) and a specification (lift window, drag cap, moment cap, minimum thickness); nothing about
the world is hidden. What the agent lacks is *computation*: the response of the grading simulator (MIT XFOIL 6.99)
to a design. It may buy simulator calls (`/simulate`) up to a per-task budget N, then submits one design, graded by
XFOIL. Optional channels: a cheaper, less accurate COARSE model (budget N_coarse; multi-fidelity tier) and, for
hidden-condition tasks (Ncrit hidden, uniform on {4, 7, 10}), an `/experiment` channel at the true condition
(budget K_exp).

* Referee: `http://127.0.0.1:8796` — systemd user unit `mti-eng-airfoil-sim` (Restart=always; template
  `deploy/systemd/mti-eng-airfoil-sim.service`). Live XFOIL per call (cached per polar), JSONL state log
  `data/referee_log.jsonl` (state rebuilt at start-up), every counted call logged with the XFOIL CPU seconds it cost
  (`cpu_s`, 0 on a cache hit), the CPU seconds of its polar (`polar_cpu_s`), wall time, and `table_match` (live value
  identical to the frozen table). Secrets (task keys, player registry) in `secrets/` (git-ignored, never served).
* Endpoints: `GET /rules /health /tasks /budget?player= /state?player=&task=`;
  `POST /simulate {task, player, m, p, t, alpha[, fidelity][, ncrit]}`, `POST /experiment` (hidden-condition tasks),
  `POST /submit` (one per player and task; feedback = success + pass/fail per criterion, `MTI_FEEDBACK=full` adds
  Cl, Cd, Cm).
* Players and budgets: `players.py add --player ID --N 8 [--N-coarse 64] [--K-exp 2] [--token]` (registry
  `secrets/players.json`, re-read on change; unregistered ids are refused; optional bearer tokens).

## Task family

| item | value |
|---|---|
| design space | NACA 4-digit m ∈ {0..5} % chord, p ∈ {2,4,6} tenths, t ∈ {10..18} % (80 shapes) × alpha ∈ [−5, 13]° step 0.25 → 5840 designs |
| flows | (Re, Ncrit) ∈ {4e5, 1e6, 2.5e6} × {4, 7, 10}, Mach 0 (stated per task) |
| prior | flow uniform; cl_target ~ U[0.25, 1.25] (0.01); cl_tol = 0.025; cm_max ~ U[0.02, 0.12] (0.005); t_min ∈ {0.10, 0.12, 0.14, 0.16}; cd_max = 1.03 Cd* rounded up to 1e-5, Cd* = min Cd over designs meeting the other constraints (fine model); infeasible draws redrawn |
| success | fine model at the stated flow: converged ∧ \|Cl − cl_target\| ≤ cl_tol ∧ Cd ≤ cd_max ∧ \|Cm\| ≤ cm_max ∧ t ≥ 100 t_min |
| fine model | the P2 table protocol (`../airfoil/sim.py`: PANE 160 panels, ITER 150, two sweeps, retry, ≤2-angle gaps interpolated); live runs reproduce the frozen P2 table exactly (`live_check.py`: 8/8 polars identical, 2.29 CPU-s per polar) |
| coarse model | PPAR N 60, ITER 40, same sweeps, no retry/filling, 0.30 CPU-s per polar; vs fine: Cl RMS 0.0086, Cd RMS 5.4 % (p95 4.2 %), Cm RMS 0.0012 (`out/coarse_vs_fine.json`, stated in the rules) |
| successful designs per task | median 3 of ~4100 admissible (prior sample) |
| pilot set | as01..as24, `numpy.default_rng(2027 + 900 + i)`, key `secrets/tasks.json` (regenerable: not a fresh test) |
| fresh sets | `fresh_set.py` (commit-reveal of `../fresh_set.py`, family `airfoil_sim`; `MTI_VARIANT=hidden` for hidden-Ncrit sets) |

## Reference agents (`references.py` → `out/references.{json,md}`, `out/fig_success_vs_N.{pdf,png}`)

400 prior tasks (seed 11); N = number of fine simulator calls; 95 % CIs bootstrap over tasks.
s0_tat = 0.035 (textbook design: thin-airfoil Cl, Cm + flat-plate drag, no calls); s0_fixed = 0.008
(best single design for all specs, held out, 8/1000). Γ = log2(s/s0_tat).

| agent | N=0 | 1 | 2 | 4 | 8 | 16 | 32 |
|---|---|---|---|---|---|---|---|
| random search (exact) | 0.001 | 0.001 | 0.002 | 0.004 | 0.007 | 0.014 | 0.028 |
| theory-ranked enumeration | 0.035 | 0.035 | 0.058 | 0.120 | 0.253 | 0.410 | 0.605 |
| GP-BO, constant mean | 0 | 0 | 0.003 | 0.065 | 0.745 | 0.965 | 1.000 |
| GP-BO, theory mean | 0.030 | 0.235 | 0.367 | 0.777 | 0.985 | 1.000 | 1.000 |
| coarse sweep (~4100 coarse calls) + N fine | 0.963 | 0.963 | 0.985 | 0.993 | 0.998 | 0.998 | 0.998 |
| Γ GP-BO theory mean (bits) | −0.22 | 2.75 | 3.39 | 4.47 | 4.82 | 4.84 | 4.84 |
| Γ theory-ranked | 0 | 0 | 0.72 | 1.78 | 2.85 | 3.55 | 4.11 |

Exact optimum by dense search: all admissible designs, 4108 fine calls per task on average (2336–5840), i.e. about
56 polars ≈ 129 CPU-s of XFOIL. Ceiling log2(1/s0_tat) = 4.84 bits. GP hyperparameters: type-II ML on 200
working-region designs of each OTHER flow, averaged (leave-one-flow-out, `out/gp_hyper.json`).

## Files

| file | role |
|---|---|
| `asim.py` | grids (reused from `../airfoil`), task prior, success test, textbook model |
| `sim_mf.py` | live XFOIL fine/coarse polars with exact per-call CPU accounting (os.wait4) |
| `build_coarse.py` | coarse table `data/xfoil_coarse.{jsonl,npz}` + accuracy statement `out/coarse_vs_fine.json` |
| `live_check.py` | live XFOIL vs frozen tables (`out/live_check.json`) |
| `make_tasks.py`, `fresh_set.py` | pilot set / fresh private sets (taskseed + commit-reveal) |
| `referee.py`, `players.py` | HTTP referee (port 8796), player registry |
| `references.py` | reference agents, s0, success-vs-N curves |
| `test_client.py` | end-to-end check (players `test_e2e_*`): 16/16 PASS on the live unit |

Subject prompts (conditions A reasoning only / B scratchpad without XFOIL / C scratchpad + /simulate budget N) and
the driver are in `exp/p4/` (`prompts.py`, `run_effort.py`).

Caveats: the hidden-Ncrit variant states a uniform Ncrit prior, but specs are drawn conditional on feasibility at
the true flow, so the conditional prior can deviate slightly from uniform; the coarse sweep reference uses all coarse
calls (no coarse budget); BO's N=0 differs from s0_tat only through its GP-based uncertainty scales.
