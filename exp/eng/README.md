# Hidden-world engineering design tasks (benchmark, release v2)

Four task families in which an agent runs up to K quantized experiments on a hidden world drawn from a published
prior and then submits one design, graded on the true world by a fully specified simulator:

| family | directory | hidden world | experiment (|O|) | official K | design |
|---|---|---|---|---|---|
| logic | `logic/` | 6-input Boolean function (random-circuit prior) | one truth-table row (2) | 16 | netlist of ≤ 8 gates |
| control | `control/` | stable plant with delay, resonance, RHP zero | frequency test (2988) / step sample (243) | 10 | PID + filter |
| hydraulics | `fluids/` | 163,800 network conditions (feasibility-conditioned) | 4-m pressure bin (16) | 8 | ≤ 2 pipe upgrades + pump speed |
| airfoil | `airfoil/` | 225 flow conditions | quantized Cl (62) | 6 | NACA 4-digit section + angle |

Paper: `papers/p2_engineering/` (*Hidden-World Engineering Design Tasks: Measuring How AI Agents Turn
Experiments into Working Designs*). Datasheet: `DATASHEET.md`. Shared design spec: `ENG_SPEC.md`.
Licence: to be stated at release.

## Taking the benchmark (future evaluations)
1. **Fresh private task set** (`fresh_set.py`; per family): `commit` on a clean checkout → publish the printed
   commitment (binds family, tag, git commit, optional beacon round, seed) → `generate` (answer key, per-set s0 and,
   for airfoil, the recomputed reference calibration go to git-ignored `<family>/secrets/private/<tag>/`; airfoil
   sets are feasibility-conditioned) → evaluate → `reveal` → anyone runs `verify` (regenerates the key from a git
   worktree at the committed version). Commit once per evaluation and report every commitment (no seed shopping);
   a beacon round makes the task seed unknowable in advance. Generators read the seed from `MTI_TASK_SEED`
   (`taskseed.py`); no tracked file is edited.
2. **Referee** (any family): `python <family>/referee.py --port N --tasks <private>/tasks.json --log <private>/log.jsonl
   --tokens <private>/tokens.json --rules-version 2`. Without flags a referee reproduces the pilot exactly (rules v1,
   open player ids, pilot paths). Rules v2 corrects two sentences of the pilot rules ("not published anywhere";
   "worst-case information" for the nominal bit count). `/health` reports `auth`, `rules_version`, `rules_sha256`
   and `tasks_sha256` (compare with the manifest of the fresh set). GET requests and start-up markers are written
   only to an untracked side log (`<family>/logs/get_requests.jsonl`; `MTI_SIDE_LOG=off` disables it), never to the
   state log.
   **Noisy logic tier**: `MTI_LOGIC_NOISE=0.1 MTI_MAX_K=32 [MTI_NOISE_SEED=<hex>]` on the logic referee: each answer
   is flipped with probability eps (keyed per player, task and query number), repeats consume budget and are
   re-noised, and the rules state eps and log2(2(1-eps)) bits per answer. Tested by `test_noisy_logic.py --port 8795`.
3. **Authenticated players** (`refauth.py`): `python refauth.py admin --tokens T` (admin token for
   `POST /admin/issue`) or `python refauth.py issue --tokens T --player p01 [--K 4] [--tasks a,b]`. Token budgets are
   capped at `MTI_MAX_K` (default: the family's official K); `/admin/issue` refuses K above the cap and returns
   `K_effective`. Requests carry
   `Authorization: Bearer <token>`; `/state` shows only the caller's history; per-player `K` serves ladder tiers;
   reserved `test*` ids are refused unless `--allow-test`. Analyses exclude ids by `MTI_EXCLUDE_PREFIXES`
   (default `test`). Airfoil: `MTI_AIRFOIL_FEEDBACK=withhold` hides post-submission coefficients and theta.
4. **Instructions to players**: referee URL, token, task ids, "read /rules"; no examples; sandbox the condition.
5. **Analyse per set**: `python <family>/analyze.py --tasks <private>/tasks.json --log <private>/referee_log.jsonl`
   writes to `<family>/out/sets/<family>-<tag>/` (git-ignored; `setsel.py`). A key that does not match its
   `manifest.json` is refused; non-pilot analyses never write to `<family>/out/` or `papers/`, and the pilot
   reference results are used only for the pilot key. `analyze_r2.py` analyses a new evaluation only with
   `MTI_PAIRS=<pairs.json>` AND `--set-dir <dir>` holding that set's own inputs; without arguments it reproduces
   the pilot.
6. **Report** (`analyze_r2.py`, family `analyze.py`): s with clustered intervals, Γ = log2(s/s0) with the set's s0,
   the ladder curve, the acquisition/conversion split with CIs, and cost (experiments, wall time, tokens, money,
   computation); rank saturated families by cost-normalized efficiency.

## Budget ladders and tiers (reference agents only; no AI results yet)
`logic/ladder.py`, `control/agents.py calib greedy_post K`, `fluids/ladder.py`, `airfoil/ladder.py`, summarized by
`ladders_r2.py` → `out/ladder_summary.json`, `papers/p2_engineering/figs/eng_ladders.pdf`. Tiers:
* **official**: the pilot budgets (saturated by a tool-using agent);
* **binding or exact-Γ* budget**: logic K ∈ {4, 7} (ceiling min(1, 2^K s0) < 1 for K ≤ 9; the greedy reference's
  Monte Carlo estimate is within 0.025 bits (1.8 SE) of it at K = 4; `logic/gamma_star_se.py`); airfoil K = 1
  (the ceiling is 1, but s*_1 = 0.668 is exact, so efficiency is measured against the exact Γ*_1);
* **low budget**: control K = 2, hydraulics K = 4 (exact Bayes design on 95% of tasks);
* **noisy logic**: each answer bit flipped with probability ε ∈ {0.05, 0.1}, R_max = K log2(2(1-ε)); served by the
  logic referee (`MTI_LOGIC_NOISE`, `MTI_MAX_K`);
* **airfoil-conditioned**: feasibility-conditioned worlds, withheld post-submission feedback.

## Reproducing the paper
See the repository README and `papers/p2_engineering/NUMBERS.md`. Tests of the release: `test_referees_r2.sh`
(smoke tests, rules v2, token mode, noisy tier; test ports 8795-8798 only; `COMPARE_LIVE=1` additionally compares
open-mode rules with the live pilot referees),
`airfoil/build_xfoil.sh` (+ `selftest_xfoil.py`), `fresh_set.py commit/generate/verify`.
