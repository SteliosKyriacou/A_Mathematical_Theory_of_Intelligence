"""Assemble README.md from the live rules text (out/rules.txt), validation tables and calibration results."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def rd(*p):
    return open(os.path.join(HERE, *p)).read()


cal = json.load(open(os.path.join(HERE, "out", "calibration.json")))
fam = cal["family"]
ninf = sum(1 for r in cal["rows"] if not r["agents"]["K6"]["decision_greedy"]["instance_success"])
calmd = rd("out", "calibration.md").split("\n", 1)[1]
valmd = rd("validation", "VALIDATION_TABLES.md").split("\n", 1)[1].replace("\n## ", "\n### ")
rules = rd("out", "rules.txt")

README = f"""# Engineering family: AERODYNAMICS / AIRFOIL (af01..af20)

2-D airfoil design under a hidden flow condition. Hidden θ = (installation angle offset δ, chord Reynolds
number Re, e^N transition parameter Ncrit), uniform on 25 × 3 × 3 = 225 worlds. Per task the agent may run
K = 6 experiments (NACA 4-digit shape + commanded angle → quantized Cl at the TRUE condition, |O| = 62 exactly)
and then submits one design, graded by XFOIL 6.99 at the true θ (Cl window, Cd ≤ cd_max, |Cm| ≤ cm_max,
t ≥ t_min, converged).

* Referee: `http://127.0.0.1:8784` — systemd user unit `mti-eng-airfoil` (Restart=always; state rebuilt from
  `data/referee_log.jsonl` at startup). Secrets (`secrets/tasks.json`, chmod 600) hold the specs' hidden θ.
* Reproduce everything: `./run_all.sh` (seeds fixed: task n uses `numpy.default_rng(2027 + 500 + n)`).
* AI-log analysis: `analyze.py` (players `test*` excluded) → `out/ai_analysis.{{json,md}}`,
  figure `paper/figs/eng_airfoil_s_vs_K.{{pdf,png}}` (reference agents).

## Files

| file | role |
|---|---|
| `xfoil_build/`, `bin/xfoil` | MIT XFOIL 6.99 built from the official source (gfortran, double precision) |
| `sim.py` | headless XFOIL wrapper, fixed polar protocol (sweeps + retry) |
| `validate.py`, `validation/` | simulator validation vs NACA TM-4074 (Ladson 0012), Abbott & von Doenhoff 2412, thin-airfoil theory |
| `build_table.py` → `data/xfoil_table.{{jsonl,npz}}` | frozen table: 80 shapes × 9 (Re, Ncrit) × 73 true angles (−5..13°, 0.25°) |
| `common.py` | grids, prior, quantization, budget |
| `world.py` | design×world matrices, observation codes, exact reference agents (decision-tree evaluation) |
| `calibrate.py` → `secrets/tasks.json`, `out/calibration.{{json,md}}` | task generation, cd_max calibration, s0, reference agents |
| `referee.py` | HTTP referee (stdlib) |
| `test_client.py` | end-to-end check over HTTP vs. the offline model (players `test_greedy`, `test_blind`) |
| `analyze.py` | AI-player analysis (s, Γ, L_used, η, posterior conversion loss) |
| `make_readme.py`, `run_all.sh` | this README; full pipeline |

## Rules text (verbatim, `GET /rules`)

```
{rules}```

## Simulator validation (XFOIL 6.99, this build)
{valmd}
Conclusion: lift slope within ~9 % of experiment (XFOIL's known slight over-prediction), zero-lift angle within
0.15°, Cm within 0.006, Cd_min within ~15 % — adequate physical realism. Inside the game XFOIL *is* the
ground truth, so validation only concerns realism, not grading correctness.

## Task generation and s0

* Spec per task (from the seed, independent of θ): Cl* ∈ {{0.30, 0.35, …, 1.00}}, cl_tol = 0.05,
  cm_max ∈ {{0.04, 0.06, 0.08, 0.10}}, t_min ∈ {{0.10, 0.12, 0.14}}; hidden θ ~ U(225 worlds).
* cd_max is calibrated from the PRIOR only: cdbest(θ) = min Cd over designs meeting the other criteria in
  world θ; cd_max = ⌈quantile_q(cdbest)⌉ (1e-5) with q = 0.80, lowered in 0.05 steps (≥ 0.50) until s0 ≤ 0.10.
* s0 = max over all 3920 designs (80 shapes × 49 commanded angles) of the exact fraction of the 225 worlds in
  which the design succeeds (exhaustive, no sampling error). Family mean s0 = {fam['s0']:.4f}
  (range 0.062–0.098). The design achieving s0 is listed per task below (not shown to players).
* All reference-agent numbers are EXACT prior expectations: the adaptive agent's decision tree is expanded over
  all 225 worlds (deterministic channel), with the posterior-optimal (Bayes) design at each leaf.

## Calibration and reference agents
{calmd}
Γ = log2(s/s0); L_used = K·log2 62 = 5.95 K bits (nominal bits; not a bound on adaptive strategies); η = Γ/L_used; nominal ceiling
min(1, 62^K s0) = 1 for every K ≥ 1 (not binding). Exact revelation factor: Λ = number of distinct transcripts ≤ 225.

Live-referee check (`test_client.py`, decision-greedy K = 6 and blind design over HTTP): every response matched
the offline model; greedy instance successes 14/20 (= calibration prediction), blind 1/20 (= prediction);
invalid designs not counted; double submission refused; state survives `systemctl --user restart`.

## Caveats

1. **Easy identification for model-based agents.** With only 225 worlds and Cl resolution 0.05 (≈0.45° of
   angle), 3–4 well-chosen experiments identify θ; even *random* experiments + exact Bayes design reach
   s = {fam['agents']['random_K6']['s']:.3f} at K = 6 vs the full-information ceiling {fam['s_full']:.3f}. The
   reference agents separate only at K = 1–2. The difficulty for an AI player lies in not having the frozen
   table: it must infer δ / Re / Ncrit from Cl readings via aerodynamic knowledge (or by running its own
   XFOIL 6.99 with the documented protocol, which is public and would reproduce the table — allowed by the rules).
2. **Infeasible instances.** cd_max is a prior quantile, so in 11–33 % of worlds (per task) no design meets the spec —
   always the low-Re worlds (Re = 4e5 with Ncrit = 4 in every task, usually Ncrit = 7 too, sometimes all three). {ninf}/20 task instances drew such a world, so the maximum achievable instance
   success is {20 - ninf}/20 = {(20 - ninf) / 20:.2f}; the prior-expected ceiling is {fam['s_full']:.3f}.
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
"""
open(os.path.join(HERE, "README.md"), "w").write(README)
print("README.md written", len(README))
