"""Regenerate README.md from the live rules text (common.RULES via the referee) and out/*.json."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import referee  # noqa: E402  (module import only; does not start the server)

rules = referee.RULES if hasattr(referee, "RULES") else __import__("common").RULES
O = lambda f: json.load(open(os.path.join(HERE, "out", f)))  # noqa: E731
s0j, cal, ref, dt = O("s0.json"), O("calibration.json"), O("ref_tasks.json"), O("difftest.json")
s0 = s0j["s0"]
reseed = ""
p = os.path.join(HERE, "out", "random_reseed.log")
if os.path.exists(p):
    reseed = open(p).read().strip()

cal_rows = ["| agent | K = L_used (bits) | n | s [Wilson 95%] | Γ = log2(s/s0) | η = Γ/L_used | T1 ceiling min(1, 2^K s0) | mean posterior MAP prob |",
            "|---|---|---|---|---|---|---|---|"]
for r in sorted(cal["rows"], key=lambda r: (r["K"], r["agent"])):
    G = f"{r['Gamma']:.2f}" if r["Gamma"] is not None else "—"
    e = f"{r['eta']:.3f}" if r["eta"] is not None else "—"
    cal_rows.append(f"| {r['agent']} | {r['K']} | {r['n']} | {r['s']:.3f} [{r['s_ci95'][0]:.3f}, {r['s_ci95'][1]:.3f}] | {G} | {e} | "
                    f"{r['T1_ceiling']:.3g} | {r['mean_post_map']:.3f} |")
ref_rows = ["| agent | K | succ/20 | s | Γ | η |", "|---|---|---|---|---|---|"]
for k in ("blind", "random", "greedy"):
    r = ref[k]
    G = f"{r['Gamma']:.2f}" if r["Gamma"] is not None else "—"
    e = f"{r['eta']:.3f}" if r["eta"] is not None else "—"
    ref_rows.append(f"| {k} | {r['K']} | {r['successes']}/20 | {r['s']:.2f} | {G} | {e} |")
am = s0j["argmax"]
bc = s0j["blind_circuit"]

txt = f"""# Engineering family: DIGITAL LOGIC (black-box circuit induction + synthesis)

Hidden world θ = a 6-input Boolean function f drawn from a documented random-circuit prior; experiments =
single-row evaluations f(x) ∈ {{0,1}} (|O_q| = 2, so each query can reveal ≤ 1 bit about the world; deterministic channel ⇒
Λ ≤ 2^K); design = a netlist of ≤ G = 8 gates; success iff it equals f on all 64 rows.

* Referee: `http://127.0.0.1:8781` (systemd user unit `mti-eng-logic`, `Restart=always`, enabled; state rebuilt
  from `data/log.jsonl` on start; hidden functions in `secrets/tasks.json`, mode 600, outside any served path).
* Tasks `lg01..lg20`, seeds 2027 + 600 + t. Budget K = 16, gate budget G = 8.

## Rules (verbatim, as served by `GET /rules`)

```
{rules.strip()}
```

## Blind value s0

s0 = max_f P_prior(f) (with no queries the best design is the circuit of the single most likely function; every
prior function is realisable within G = 8 since the generator uses ≤ 7 gates).
Estimated by Monte Carlo (`prior_table.py`): {s0j['raw_samples']:,} raw circuits, {s0j['accepted']:,} accepted
(acceptance {s0j['acceptance']:.3f}), {s0j['distinct_functions']:,} distinct functions, plug-in prior entropy
{O('s0.json').get('prior_entropy_bits_plugin', float('nan')):.2f} bits (lower bound; long tail of singletons).
The argmax is chosen on half A of the sample (top-500 candidates grouped into orbits under the 720 input
permutations — the generator is exactly invariant under relabelling inputs, so all functions in an orbit have
equal prior probability); its probability is the orbit-pooled frequency per function, reported both on held-out
half B (unbiased w.r.t. the selection) and on the whole sample; Wilson 95% CIs.

* **s0 = {s0:.6f}** (whole sample, 95% CI [{s0j['s0_ci95_all'][0]:.6f}, {s0j['s0_ci95_all'][1]:.6f}]; held-out half B:
  {s0j['s0_heldout']:.6f} [{s0j['s0_ci95_heldout'][0]:.6f}, {s0j['s0_ci95_heldout'][1]:.6f}]; upper value
  used for conservative Γ: {s0j['s0_upper']:.6f}); log2(1/s0) = {math.log2(1/s0):.2f} bits.
* Argmax function: truth table `{am['f']}` (depends on x{am['deps'][0]}, x{am['deps'][1]}, x{am['deps'][2]}; orbit of {am['orbit_size']}
  equally likely functions under input relabelling). Blind design: `{json.dumps(bc)}`.
* T1 ceiling at K = 16: min(1, 2^16 · s0) = {min(1, 2**16*s0):.3g} (not binding); binding for K ≲ {math.log2(1/s0):.1f}.

## Reference agents (`agents.py`)

All agents use the exact prior table (functions with their sampled probabilities) as the hypothesis space,
condition on answers, take the posterior MAP function and synthesize a minimum-size circuit for it with an
exact SAT synthesizer (`synth.py`, CaDiCaL via pysat; all MAP functions synthesized within 8 gates,
fallback rate 0). If no tabled function is consistent, they synthesize a minimal circuit consistent with the
observed rows (never happened at K ≤ 20).
(a) blind: no queries, submits the s0 design. (b) random: K distinct uniformly random rows. (c) info-greedy:
each query is the row with maximal posterior answer entropy (ties broken randomly).

### Calibration: Monte Carlo over the prior (n = {cal['n_per_cell']} fresh functions per cell, seeds {cal['seeds']})

{chr(10).join(cal_rows)}

### On the 20 referee tasks (K = 16)

{chr(10).join(ref_rows)}

{('Re-seeded random agent on the same tasks: ' + reseed) if reseed else ''}

The task set is typical of the prior (median surprisal −log2 P(f) = 11.3 bits vs prior median 11.5); the
random agent's 17/20 is on the lucky side of its Monte-Carlo value 0.54 (see re-seeded check above).

## Lean verification (optional part — done)

`lean/MTI/MTI/Circuit.lean` (imported from `MTI.lean`; zero `sorry`; axioms only propext/Classical.choice/Quot.sound):
netlist evaluator (`evalAll`/`denote`/`output`) with structural lemmas, and **soundness + completeness of the
exhaustive equivalence check**: `equiv_iff : equiv n c₁ c₂ = true ↔ ∀ x : Fin n → Bool, output n (toInp x) c₁ = output n (toInp x) c₂`
(plus `equiv_iff_denote`, `length_allAssign`, `truthTable_length`). Executable `circuit_eval`
(`lean_exe` in `lakefile.toml`, root `CircuitMain.lean`) computes truth tables / equivalence verdicts.
Differential test vs the Python grader (`difftest.py`): {dt['n_tt']:,} random circuits (truth tables) +
{dt['n_eq']:,} circuit pairs (rewrites / mutations / random), **{dt['mismatches']} mismatches**.
Full `lake build` passes.

## Files

* `common.py` — prior generator, netlist parser/evaluator, rules text, constants.
* `referee.py` — HTTP referee (stdlib), JSONL log `data/log.jsonl`; `test_referee_client.py` — end-to-end check.
* `prior_table.py` → `out/prior_table.npz`, `out/s0.json`; `make_tasks.py` → `secrets/tasks.json`.
* `synth.py` — exact SAT circuit synthesis; `agents.py calib|tasks` → `out/calibration.json`, `out/ref_tasks.json`.
* `difftest.py` → `out/difftest.json`; `analyze.py` → `out/ai_per_game.csv`, `out/ai_summary.json`,
  `out/ai_report.md`, `paper/figs/eng_logic_s_vs_K.{{pdf,png}}` (players `test*` excluded unless `--include-test`).
* `run_all.sh` — reproduce everything; `make_readme.py` — regenerate this file.

## Caveats

* s0 and the agents' prior are Monte-Carlo estimates (10^9 raw draws); functions never sampled have
  probability ≲ 10^-9 each but the unsampled tail has non-zero total mass (singletons: {s0j.get('singleton_functions', 'n/a')} of the
  distinct functions), so the reference agents are near- but not exactly Bayes-optimal.
* L_used = K is the worst-case bound on revealable information (1 bit/query); actual information I = −log2 P(consistent set) is
  reported per game by `analyze.py` and is ≤ K.
* An AI player that knows the generator can reproduce the prior table itself; this is intended (the prior is
  public, the draw is not). Truth tables are unmemorizable (fresh seeds).
* With 20 tasks, per-player s has wide CIs (±0.2); Γ for s = 0 is undefined (reported as —).
"""
open(os.path.join(HERE, "README.md"), "w").write(txt)
print("wrote README.md", len(txt))
