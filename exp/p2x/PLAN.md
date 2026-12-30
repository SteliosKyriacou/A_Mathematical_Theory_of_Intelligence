# P2a-c: hard tiers of the engineering families — plan, sets, referees, driver, cost

Three follow-up papers evaluate language-model agents at budgets where the P2 references are NOT saturated:
**P2a** digital logic (binding-ceiling budget K = 9 and noisy answers), **P2b** control (K = 2-3), **P2c** hydraulics
(K = 3-4).  Everything here reuses the released P2 code (`exp/eng/`): referees, fresh-set protocol, token
authentication, family reference agents.  No AI results yet (only four one-task pilots by test players).

## 1. Tiers and reference ladders (`ladders.py`, `out/ladders.json`)

Reference agents only.  *Prior*: Monte Carlo over fresh draws from the prior (new seed bases) or the calibration
plants/networks; *set*: the same reference on the 20 tasks of the committed evaluation set (per-task records stay in
the private set directory).  Intervals: Wilson 95% (realized successes) or a normal interval of the posterior-expected
success (logic prior), or a normal interval over the 20 tasks (logic sets, reference repeated with 50 / 20 random
tie-break and noise seeds per task).  Ceiling = min(1, 2^R_max s0).

| paper | tier (served) | s0 | R_max (bits) | ceiling | reference | prior / calibration | evaluation set |
|---|---|---|---|---|---|---|---|
| P2a | **logic K = 9** (primary) | 0.0014 | 9 | **0.715 (binds)**; exact identification bound V(512) = 0.347 | info-greedy + MAP | s_post 0.318 [0.311, 0.325], realized 0.326 [0.306, 0.347] (n = 2000); random 0.164 | p2a: 0.25 [0.06, 0.44] (5 of 20 tasks solved) |
| P2a | logic K = 10 (secondary) | 0.0014 | 10 | 1 (2^K s0 = 1.43: nearly binds) | info-greedy + MAP | s_post 0.489 [0.480, 0.499], realized 0.491 [0.469, 0.512] (n = 2000); random 0.225 | p2a: 0.45 [0.23, 0.67] |
| P2a | **noisy logic eps = 0.1, K = 24** (primary) | 0.0014 | 20.4 | 1 | noisy info-greedy + MAP | 0.664 [0.621, 0.704] (P2 release, n = 500) | p2an: 0.81 [0.75, 0.87] |
| P2a | noisy logic eps = 0.1, K = 16 (secondary) | 0.0014 | 13.6 | 1 | noisy info-greedy + MAP | 0.420 [0.378, 0.464] (P2 release, n = 500) | p2an: 0.51 [0.43, 0.59] |
| P2b | **control K = 3** (primary) | 0.015 | 34.6 | 1 | info-greedy + posterior design | 0.70 [0.57, 0.80] (42/60) calibration plants | p2b: 0.65 [0.43, 0.82] (13/20) |
| P2b | control K = 2 (secondary) | 0.015 | 23.1 | 1 | info-greedy + posterior design | 0.37 [0.26, 0.49] (22/60) calibration plants | p2b: 0.40 [0.22, 0.61] (8/20) |
| P2c | **hydraulics K = 4** (primary) | 0.088 | 16 | 1 | info-greedy + exact Bayes design (90% of tasks) | 0.33 [0.20, 0.48] (13/40) calibration networks; P2 official 0.55 (11/20) | p2c: 0.55 [0.34, 0.74] (11/20) |
| P2c | hydraulics K = 3 (secondary) | 0.088 | 12 | 1 | info-greedy + Bayes design (55% exact) | 0.40 [0.26, 0.55] (16/40) calibration networks; P2 official 0.40 (8/20) | p2c: 0.25 [0.11, 0.47] (5/20) |

Lower rungs for context (evaluation sets): control K = 1: 0.10 (2/20); hydraulics K = 1, 2: 0.10, 0.15.
Hydraulics realized successes are noisy (calibration K = 4 below K = 3 by 3 of 40): the posterior-expected success
of the exact Bayes design at K = 4 is 0.44 on the calibration networks (exact on 40/40) and 0.48 on p2c (exact on
18/20); pooled realized K = 4 over calibration + p2c + P2 official tasks: 35/80 = 0.44.  Use ~0.45 as the K = 4
reference and ~0.35-0.40 for K = 3.

**Where the ceiling binds.** Only logic at K <= 9 (|O| = 2, log2(1/s0) = 9.48 bits).  At K = 9 the reference
reaches 0.318 against the exact identification bound V(512) = 0.347 (P2 Table "ladders"; companion paper), so
Gamma*_9 lies in [7.83, 7.96] bits and no agent can exceed 0.347 in expectation: the best attainable reference is
below the 0.4-0.8 target band by construction, which is why K = 10 (reference 0.49, ceiling just above 1) is served
alongside.  In control (2988 outcomes per frequency test, 243 per step sample) and hydraulics (16 pressure bins) a
single experiment already carries more than log2(1/s0) bits (6.1 and 3.5), so min(1, 2^R_max s0) = 1 at every K >= 1;
frequency-only or step-only experiments would not change this (243 outcomes = 7.9 bits).  In P2b/P2c the hard tiers
are therefore graded against the references (well below 1), not against a binding ceiling; a binding ceiling there
needs coarser (e.g. pass/fail) experiments, which are not implemented.  The noisy tier's ceiling is 1 as well
(R_max = K log2(2(1 - eps)) = 0.848 K bits); there the reference (myopic max-entropy) is a weaker proxy for Gamma*_K.

**Note on the sets.** Per-set references differ from the prior values by sampling (20 tasks): p2an is easier than
the prior (0.81 vs 0.66 at K = 24), p2a slightly harder at K = 9 (0.25 vs 0.32).  Report Gamma against the set's own
reference and the prior reference both.

## 2. Fresh task sets (commit-reveal; `COMMITMENTS.md`, `fresh.py`)

Four commitments (one per tag), all naming drand quicknet round 35282704; committed and pushed in 90f370a at
17:19:53 UTC, BEFORE the round (published ~17:24:39 UTC); generated 17:25 UTC.  20 tasks per set (the generators'
fixed count).  `fresh.py` = `exp/eng/fresh_set.py` + the publish-commit relaxation of `exp/eng/airfoil_sim/fresh_set.py`
(generation allowed when HEAD differs from the committed commit only outside the generator paths).

| tag | family | commitment (sha256) | tasks_sha256 | tasks |
|---|---|---|---|---|
| p2a | logic | b51b6231bcb7fca25de85154e96324f969e3df3b1c639b2d9e0baebaefddb5cd | 71692e5592807492c0aa3e5776dbe5bf6306aaf21f68103ab4df0bfc390efc04 | lg01-lg20 |
| p2an | logic (noisy) | 2b52abef1eba31e63f7e639fbb2a89607207a26972029336354ed31733ef9c8a | 44326aae1959f1e67e0f1775531e195ce235964c9c1cfba1ce4a008648b0b37e | lg01-lg20 |
| p2b | control | 25a9bec05f17c64b2a0d0e76122a338398a4e4e21d55c0b1678f2807242c0fce | b52f5aa8f0e0174992ff3e2cdac0b43d34e00a18cd80efd162a76001a33d2258 | c01-c20 |
| p2c | hydraulics | f4159042da2e09fae91c6d5e8f1efa626bcc3666cf13ec6cbf0e6c4d32062e94 | c454be17202b2f1e7d91aed340efde4198e8ecdb51a8130cac207af3b2ddbce0 | fn01-fn20 |

Answer keys, commit records, token files and the noisy referee's noise key: `exp/eng/<family>/secrets/private/<tag>/`
(git-ignored, mode 700/600).  Two tiers per family share one set (one referee per port; different players, so
the tiers are paired by task).

## 3. Referees (systemd user units, `deploy/systemd/`, installed by `setup_referees.sh`)

| unit | port | set | served budgets (token K) | MTI_MAX_K | notes |
|---|---|---|---|---|---|
| mti-p2a-logic | 8801 | p2a | 9, 10 | 10 | |
| mti-p2a-logic-noisy | 8802 | p2an | 24, 16 | 32 | MTI_LOGIC_NOISE=0.1; noise key from private noise.env (stable across restarts) |
| mti-p2b-control | 8803 | p2b | 3, 2 | 3 | |
| mti-p2c-hydraulics | 8804 | p2c | 4, 3 | 4 | |

All: `Restart=always`, rules v2, token auth (`MTI_ALLOW_TEST=1` admits test* pilots, excluded from analysis), state
log `exp/p2x/<logic|logic_noisy|control|hydraulics>/data/referee_log.jsonl`, GET side log `.../data/get_requests.jsonl`
(both git-ignored until the reveal).  `/health` reports each set's tasks_sha256 (checked: all four match).
Player tokens are issued on first use by the driver through `POST /admin/issue` (K and task list bound to the token;
admin tokens in `exp/p2x/secrets/`, git-ignored).  Ports 8777-8800 and their units were not touched.

Code change (small, behaviour-neutral for existing referees): `refauth.log_get_optin` + one call in the logic /
control / fluids `do_GET`; it writes GET requests to the side log ONLY when `MTI_SIDE_LOG` is set explicitly
(the pilot/P4 units do not set it, so they behave exactly as before even after a restart; the 'token' query field is
dropped, the bearer token is logged only as a 12-hex SHA-256 prefix).

## 4. Driver (`run.py`)

Generalises `exp/p3/multimodel/run.py` (clean `sandbox` profile, scrubbed env, own scratch cwd, `hermes -p sandbox
chat --oneshot -Q --query-file F -m MODEL --provider anthropic -t terminal --max-turns 250 --reasoning LEVEL --source
tool`) with P4's token logging (state.db `sessions`, `session_model_usage`, `messages`).

* Conditions: **A** reasoning only, curl only (P2 wording, prompt e1/h1/v1), 5 tasks per session (4 sessions per
  cell); **B** private Python scratchpad (P2 wording e3/h3/v3) plus a ban on existing simulation/analysis software
  (logic synthesis / SAT, control-design or simulation libraries such as python-control / scipy.signal, hydraulic
  solvers such as EPANET / WNTR; own code allowed), 10 tasks per session (2 per cell).  Prompts add the token header
  and the line "Your experiment budget is K per task (as reported by /state; it replaces the default budget stated
  in the rules)".
* Configs (all `--reasoning medium`, recorded per session): 1 claude-haiku-4-5 (Hermes sends no thinking to Haiku
  <= 4.5), 2 claude-haiku-5-5, 3 claude-sonnet-5-6, 4 claude-opus-5-6, 5 claude-opus-5-5; 0 = pilot (opus-5-5 low).
* Player ids (neutral): `<F><config><tier><cond><k>`, F = l/n/c/h, tier a = primary, b = secondary (e.g. `c3aB2`).
  Full plan: 240 sessions (120 with `--tiers a`).
* Resume: incomplete sessions are re-run with the same player id and a resume prompt (in-progress task first via
  `/state`), up to 3 attempts.  At most 6 concurrent sessions.
* Cost guard: before each launch, the list-price cost of all sandbox sessions since the campaign start
  (`campaign_t0.txt`, written by the first `run`; or `MTI_P2X_T0`) is recomputed from tokens with the models.dev
  prices (Hermes' `estimated_cost_usd` is 0 for haiku-5-5 / sonnet-5-6 / opus-5-6); launching stops above
  `--cap` / `MTI_P2X_COST_CAP` (default 300 USD).  The sandbox profile is shared: do not run other campaigns at the
  same time (or the guard counts them too, conservatively).
* Records: `sessions.jsonl` (tracked): player, family, tag, tier, K, cond, model, reasoning flag, session id, wall
  time, progress before/after, per-task results from `/state`, Hermes token record with `cost_usd_list`, per-task
  averages.  Prompts and raw logs: `sessions/<player>/` (git-ignored: they contain tokens).

```
.venv/bin/python exp/p2x/run.py plan --tiers a                       # 120 primary-tier sessions
.venv/bin/python exp/p2x/run.py run --tiers a --jobs 6 --cap 150      # primary tiers, all models, A and B
.venv/bin/python exp/p2x/run.py run --family control --configs 3,4 --conds B
.venv/bin/python exp/p2x/run.py status --family logic ; .venv/bin/python exp/p2x/run.py cost
```

## 5. Pilots (30 Dec 2026; claude-opus-5-5, reasoning low, condition A, one task, tier a; test players)

| player | task | K | result | experiments | wall s | API calls | output tok | cache-read tok | cache-write tok | USD (list) |
|---|---|---|---|---|---|---|---|---|---|---|
| test_p2x_logic | lg01 (p2a) | 9 | fail (16 rows wrong) | 9 | 76 | 11 | 2437 | 73,229 | 9,500 | 0.111 |
| test_p2x_noisy | lg01 (p2an) | 24 | fail (30 rows wrong) | 24 | 107 | 10 | 5766 | 88,061 | 14,849 | 0.207 |
| test_p2x_control | c01 (p2b) | 3 | fail (settling 11.5 s > 4.1 s) | 3 | 60 | 6 | 2161 | 36,190 | 9,857 | 0.100 |
| test_p2x_hydraulics | fn01 (p2c) | 4 | fail (tank flow 8.8 L/s < 12) | 3 | 90 | 6 | 4552 | 48,443 | 10,168 | 0.152 |

Verified: token auth and per-player budgets (the referees capped the logic pilot at 9 and the noisy one at 24
queries), test-id admission, state logs, the GET side log (after the opt-in change; the pilots ran before it), token
records from state.db with the reasoning config (`effort: low`), the session record in `sessions.jsonl`.  Tool-call
audit (state.db): every command was a curl call, except that the logic pilot first stored the Authorization header
in a shell variable (`H=...`, `export`) — no programs, no file reads.  Pilot tasks are evaluation tasks 01 (excluded players; no state is
shared between players).

## 6. Cost estimate (`cost_estimate.py`, `out/cost_estimate.json`)

Per-task opus-5-5 medium cost from P2's historical sessions at the official budgets (`exp/eng/out/effort_r2.json`,
re-priced: $4 / $20 / $0.20 cache read / $5 cache write per Mtok; cache writes imputed), scaled for condition A to
the tier budget (mean of unscaled and call-ratio-scaled); model multipliers from P3's same-harness Battleship runs
(list-price cost per game relative to opus-5-5 medium: haiku-4-5 0.25, haiku-5-5 0.21 (charged at its >100k-context
tier), sonnet-5-6 0.35, opus-5-6 0.84).  Cross-checks: the pilots (opus low, 1 task) cost 0.10-0.21 USD per task;
P4's logic sessions at K = 16 (opus-5-5 medium) cost 0.14-0.22 USD per task vs 0.13 here — so treat the totals as
central estimates with about a factor 2 of uncertainty (models other than opus may use more turns on engineering
tasks than on Battleship).

USD per session / per cell (20 tasks):

| family | tier (K) | cond | haiku-4-5 | haiku-5-5 | sonnet-5-6 | opus-5-6 | opus-5-5 | cell sum |
|---|---|---|---|---|---|---|---|---|
| logic | a (9) | A | 0.13 / 0.5 | 0.11 / 0.4 | 0.18 / 0.7 | 0.44 / 1.8 | 0.52 / 2.1 | 6 |
| logic | a (9) | B | 0.09 / 0.2 | 0.08 / 0.2 | 0.13 / 0.3 | 0.32 / 0.7 | 0.38 / 0.8 | 2 |
| logic | b (10) | A | 0.13 / 0.5 | 0.11 / 0.5 | 0.19 / 0.8 | 0.45 / 1.8 | 0.54 / 2.1 | 6 |
| logic | b (10) | B | 0.09 / 0.2 | 0.08 / 0.2 | 0.13 / 0.3 | 0.32 / 0.7 | 0.38 / 0.8 | 2 |
| noisy | a (24) | A | 0.19 / 0.8 | 0.16 / 0.7 | 0.27 / 1.1 | 0.65 / 2.6 | 0.77 / 3.1 | 8 |
| noisy | a (24) | B | 0.09 / 0.2 | 0.08 / 0.2 | 0.13 / 0.3 | 0.32 / 0.7 | 0.38 / 0.8 | 2 |
| noisy | b (16) | A | 0.16 / 0.6 | 0.13 / 0.5 | 0.22 / 0.9 | 0.54 / 2.1 | 0.64 / 2.5 | 7 |
| noisy | b (16) | B | 0.09 / 0.2 | 0.08 / 0.2 | 0.13 / 0.3 | 0.32 / 0.7 | 0.38 / 0.8 | 2 |
| control | a (3) | A | 0.18 / 0.7 | 0.15 / 0.6 | 0.26 / 1.0 | 0.62 / 2.5 | 0.74 / 3.0 | 8 |
| control | a (3) | B | 0.28 / 0.6 | 0.24 / 0.5 | 0.40 / 0.8 | 0.97 / 1.9 | 1.15 / 2.3 | 6 |
| control | b (2) | A | 0.17 / 0.7 | 0.15 / 0.6 | 0.24 / 1.0 | 0.59 / 2.4 | 0.70 / 2.8 | 7 |
| control | b (2) | B | 0.28 / 0.6 | 0.24 / 0.5 | 0.40 / 0.8 | 0.97 / 1.9 | 1.15 / 2.3 | 6 |
| hydraulics | a (4) | A | 0.72 / 2.9 | 0.61 / 2.5 | 1.02 / 4.1 | 2.46 / 9.9 | 2.92 / 11.7 | 31 |
| hydraulics | a (4) | B | 0.29 / 0.6 | 0.25 / 0.5 | 0.41 / 0.8 | 0.99 / 2.0 | 1.18 / 2.4 | 6 |
| hydraulics | b (3) | A | 0.68 / 2.7 | 0.58 / 2.3 | 0.96 / 3.9 | 2.33 / 9.3 | 2.76 / 11.0 | 29 |
| hydraulics | b (3) | B | 0.29 / 0.6 | 0.25 / 0.5 | 0.41 / 0.8 | 0.99 / 2.0 | 1.18 / 2.4 | 6 |

**Totals: 134 USD for the full plan (5 models x 2 conditions x 8 tiers x 20 tasks = 240 sessions); 69
USD for the primary tiers only (120 sessions).** Hydraulics condition A dominates (P2's reasoning-only hydraulics
sessions cost about 0.7 USD per task with opus).  Recommended guard: `--cap` about 2x the central estimate (default 300).

## 7. Reproduce / reveal

* Ladders: `ladders.py logic-prior | logic-set --tag p2a | noisy-set --tag p2an --reps 20 | control --which set|calib
  | fluids --which set|calib`, then `ladders.py summary` (~1 h on 16 cores without contention).
* After all sessions: `fresh.py reveal` per tag (and publish `noise.env`), copy keys + logs to a revealed directory,
  anyone runs `fresh.py verify` (COMMITMENTS.md).  Per-set analysis: `exp/eng/<family>/analyze.py --tasks <private>/
  tasks.json --log exp/p2x/<dir>/data/referee_log.jsonl` (setsel.py writes to git-ignored set directories).
