"""Build README.md for the FLUIDS family from the live rules text, s0.json, VALIDATION.md and analysis.json."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import referee  # noqa: E402  (only used for the rules text)
import world as W  # noqa: E402

OUT = os.path.join(HERE, "out")


def f(x, d=3):
    if isinstance(x, float) and math.isinf(x):
        return "-inf"
    if isinstance(x, float) and math.isnan(x):
        return "-"
    return f"{x:.{d}f}" if isinstance(x, float) else str(x)


def main():
    s0 = json.load(open(os.path.join(OUT, "s0.json")))
    an = json.load(open(os.path.join(OUT, "analysis.json")))
    val = open(os.path.join(OUT, "VALIDATION.md")).read().split("\n", 1)[1]
    R = an["references"]
    rows = []
    for k, m in R.items():
        rows.append(f"| {k} | {m['n']} | {f(m['s'])} ({f(m['s_CI95'][0], 2)}..{f(m['s_CI95'][1], 2)}) | "
                    f"{f(m['Gamma_bits'], 2)} | {f(m['L_used_bits'], 0)} | {f(m['eta'], 3)} | {f(m['T1_ceiling'], 3)} | "
                    f"{m.get('median_posterior_size', '-')} | {f(m.get('frac_identified', float('nan')), 2)} |")
    sd = s0["s0_design"]
    sdesc = ", ".join(f"{u['pipe']}->{u['diameter_mm']} mm" for u in sd["upgrades"]) + f", pump speed {sd['pump_speed']}"
    top = "\n".join(f"| {i + 1} | " + (", ".join(f"{u['pipe']}->{u['diameter_mm']}" for u in t["upgrades"]) or "none")
                    + f" | {t['pump_speed']} | {t['p_success_feasible']:.4f} |" for i, t in enumerate(s0["top10"][:5]))
    md = f"""# Hidden-world design family: FLUIDS (hydraulic pipe network)

Referee: **http://127.0.0.1:8783** (systemd user unit `mti-eng-fluids`, Restart=always, state rebuilt from
`data/referee_log.jsonl`; secrets in `secrets/tasks.json`, chmod 600, dir 700). Tasks fn01..fn20, K = {referee.K} experiments,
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
{referee.RULES}```

## Prior, feasibility and s0
* Prior: uniform over 91 blockage pairs x 2 x 2 severities x 3 roughness classes x 5 x 5 demand multipliers x 2 wear
  x 3 district factors = 163,800 worlds. Feasible (some admissible design succeeds): p = {s0['p_feasible']:.4f}
  (95% CI {s0['p_feasible_CI95'][0]:.4f}..{s0['p_feasible_CI95'][1]:.4f}, from {s0['stageA_worlds']} worlds graded against all
  {s0['n_designs']:,} designs). Tasks are drawn from the feasibility-conditioned prior.
* Design space: {s0['n_upgrade_sets']} upgrade sets (none, single, pairs within budget; no downsizing) x 41 pump speeds = {s0['n_designs']:,} designs.
* s0 = max over designs of P(success | feasible prior) = **{s0['s0']:.4f}** (95% CI {s0['s0_CI95'][0]:.4f}..{s0['s0_CI95'][1]:.4f});
  unconditioned exact value {s0['s0_unconditioned_exact']:.4f} (success counted exactly on all 163,800 worlds; the CI only reflects
  the feasibility fraction). Blind design: {sdesc}.
* Search completeness: the 30 best upgrade sets of the 6000-world screen were graded exactly on all worlds; the best
  excluded set has screen rate {s0['excluded_sets_best_sample_rate_feasible']:.4f} (Wilson upper {s0['excluded_sets_wilson_upper_feasible']:.4f}) < s0.

| rank | upgrades | speed | P(success / feasible) |
|---|---|---|---|
{top}

## Solver validation
{val}

## Calibration (reference agents; same simulator, same K, |O_q| = 16)
`official` = the 20 served tasks, `calib` = 40 extra instances from the same conditioned prior, `all` = both.
random = uniformly random valid experiments (2 seeds per instance); greedy = information-greedy experiment
(max entropy of the reading over the exact posterior, from a pool of ~120 configurations x 12 nodes); both followed by
the posterior-optimal design (exact consistent-set posterior, design optimised over <= 800 posterior worlds).
Gamma = log2(s/s0), L_used = 4 bits x experiments used, eta = Gamma / L_used, nominal ceiling min(1, 2^L_used s0) (descriptive only; valid for non-adaptive strategies).

| set / agent / K | n | s (95% CI) | Gamma (bits) | L_used | eta | nominal ceiling (descriptive) | median posterior size | identified |
|---|---|---|---|---|---|---|---|---|
{chr(10).join(rows)}

## Caveats
* The prior is discrete and fully enumerable; an agent with enough compute can do exact Bayesian filtering (as the
  reference agents do). That is intended: the bottleneck is choosing informative experiments under K = 8 and 4-bit
  readings and turning the posterior into a robust design.
* The ceiling min(1, 16^K s0) is not binding for any K >= 1 (16 s0 = {16 * s0['s0']:.2f}): one 4-bit reading could
  in principle already suffice; the observed gap to the ceiling (eta << 1) measures how far agents are from it.
* s0 is defined over the design space with no downsizing; the TCV is fixed open in the graded operating point.
* EPANET agreement is to ~0.1 m head; the game is defined by this solver (documented in the rules), not by EPANET.
* Tasks differ strongly in difficulty: the number of successful designs on the true world ranges from a handful to
  ~1,000 of 36,900, so per-task success is heterogeneous.
* Reference-agent posterior designs subsample the posterior to 800 worlds and screen upgrade sets on 80 worlds when
  the posterior is large; they are approximately (not exactly) posterior-optimal.
"""
    open(os.path.join(HERE, "README.md"), "w").write(md)
    print("README.md written", len(md))


if __name__ == "__main__":
    main()
