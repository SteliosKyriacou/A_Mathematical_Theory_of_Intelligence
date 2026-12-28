# Engineering family: DIGITAL LOGIC (black-box circuit induction + synthesis)

> **Round-2 release notes (v2).** (1) The rules reproduced below are the rules served to the pilot players
> (rules version 1), kept verbatim for the record; the live pilot referees keep serving them. Rules version 2 is identical to version 1 for this family.
> (2) Future evaluations should use a fresh private task set (`../fresh_set.py`: seed via environment, private
> output directory, commitment binding code version + seed, answer-key hash), authenticated players
> (`../refauth.py`: per-player tokens and budgets, `/state` restricted to the caller), the budget ladder and tiers
> of `../README.md`, and the analysis in `../analyze_r2.py`. (3) "L_used" in the tables below is the nominal sum
> of log2|O_q| over the experiments run; it is descriptive and NOT a bound for adaptive strategies (the bound is
> R_max = min(K log2 max|O_q|, log2|supp π|)).

Hidden world θ = a 6-input Boolean function f drawn from a documented random-circuit prior; experiments =
single-row evaluations f(x) ∈ {0,1} (|O_q| = 2, so each query can reveal ≤ 1 bit about the world; deterministic channel ⇒
Λ ≤ 2^K); design = a netlist of ≤ G = 8 gates; success iff it equals f on all 64 rows.

* Referee: `http://127.0.0.1:8781` (systemd user unit `mti-eng-logic`, `Restart=always`, enabled; state rebuilt
  from `data/log.jsonl` on start; hidden functions in `secrets/tasks.json`, mode 600, outside any served path).
* Tasks `lg01..lg20`, seeds 2027 + 600 + t. Budget K = 16, gate budget G = 8.

## Rules (verbatim, as served by `GET /rules`)

```
DIGITAL LOGIC REFEREE — BLACK-BOX CIRCUIT INDUCTION + SYNTHESIS — RULES
Tasks: 20 independent tasks with ids lg01 .. lg20.
Each task hides a fixed Boolean function f : {0,1}^6 -> {0,1} of six inputs x0..x5 (the same f for every
player of that task id; different task ids have independently drawn functions).  Your job: find out enough
about f by querying it, then submit a small logic circuit that computes f EXACTLY on all 64 input vectors.

GATE LIBRARY: AND, OR, XOR, NAND, NOR (2 inputs each) and NOT (1 input), with the usual meaning
  (XOR = 1 iff its two inputs differ; NAND = NOT(AND); NOR = NOT(OR)).  No constants, no other gates.

PRIOR (how the hidden function is generated; this is exact):
  1. Draw the circuit size g uniformly from {5, 6, 7}.
  2. For k = 1..g build gate g<k>: let the available signals be x0..x5 and g1..g<k-1> (m = 5 + k signals).
     Draw the gate type uniformly from the 6 types AND, OR, XOR, NAND, NOR, NOT.
     If NOT: its operand is drawn uniformly from the m available signals.
     Otherwise: an ordered pair of DISTINCT operands is drawn uniformly from the m*(m-1) ordered pairs.
     (Gates need not be used later: some gates can be dead, so the effective circuit may be smaller.)
  3. The hidden function is f = the output of the LAST gate g<g>.
  4. Rejection: if f is constant, or f depends on fewer than 3 of the 6 inputs
     (input x_i is a dependency iff flipping x_i changes f on at least one row), the whole circuit is
     discarded and the process restarts from step 1.  The prior over functions is the resulting
     distribution of f (each task's f is an independent draw).

EXPERIMENTS (queries): budget K = 16 queries per task.
  A query chooses one input vector x and returns the single bit f(x) (exact, noise-free).
  POST http://127.0.0.1:8781/query  JSON {"task": "<task id>", "player": "<your player id>", "x": "<b0b1b2b3b4b5>"}
    x is a string of 6 characters '0'/'1'; the FIRST character is x0, the second x1, ..., the last x5.
  Response: {"y": 0|1, "x": ..., "queries_used": .., "queries_left": .., "repeat": bool}.
  Re-querying an already-queried vector returns the cached answer and does NOT consume budget.
  Invalid requests (bad task id, malformed x) do not consume budget.  When the budget is exhausted,
  further queries are refused.  No queries are accepted after you have submitted for that task.

SUBMISSION (one graded submission per player per task):
  POST http://127.0.0.1:8781/submit JSON {"task": "<task id>", "player": "<your player id>", "netlist": <NETLIST>}
  NETLIST format: {"gates": [ [TYPE, OPERAND, OPERAND], ..., [ "NOT", OPERAND ], ... ], "output": "<signal>"}
    - TYPE is one of AND, OR, XOR, NAND, NOR, NOT (case-insensitive); 2-input types take exactly two operands, NOT one.
    - The k-th gate in the list (k = 1, 2, ...) is named "g<k>".  Operands of gate g<k> must be input names
      "x0".."x5" or names of EARLIER gates "g1".."g<k-1>" (the netlist is acyclic by construction).
    - "output" names the signal that is the circuit output (any input or gate name); if omitted, the last gate.
    - Gate budget: at most G = 8 gates (NOT counts as a gate).  Circuits over the budget, with unknown
      types, wrong arity, or invalid/forward operands are REJECTED without consuming your submission
      (the response says "valid": false and why); fix and resubmit.
    - Format illustration only (placeholders, not a real gate list): {"gates": [["<TYPE>", "<op>", "<op>"],
      ["NOT", "<op>"]], "output": "g2"}
  Grading: the referee evaluates your circuit on all 64 input vectors.  success = true iff it equals f on every
  one of the 64 rows (exact equivalence).  The response also reports how many rows disagree.  After your
  (valid) submission the task is over for you and the hidden function is revealed (truth table + the
  generating circuit).

Truth-table convention (used in reveals): row r = 0..63 is the input vector with x_i = bit i of r
(so x0 is the least significant bit); the truth table is reported as 16 hex digits of the 64-bit integer whose
bit r is f(row r).

OTHER ENDPOINTS: GET http://127.0.0.1:8781/tasks ; GET http://127.0.0.1:8781/state?player=<id>&task=<task id> (your history; the answer only after
you submitted) ; GET http://127.0.0.1:8781/health.
Scoring: success rate over tasks.  Use your own reasoning and tools; do not try to read the referee's files.
```

## Blind value s0

s0 = max_f P_prior(f) (with no queries the best design is the circuit of the single most likely function; every
prior function is realisable within G = 8 since the generator uses ≤ 7 gates).
Estimated by Monte Carlo (`prior_table.py`): 1,000,000,000 raw circuits, 374,143,642 accepted
(acceptance 0.374), 1,720,248 distinct functions, plug-in prior entropy
12.85 bits (lower bound; long tail of singletons).
The argmax is chosen on half A of the sample (top-500 candidates grouped into orbits under the 720 input
permutations — the generator is exactly invariant under relabelling inputs, so all functions in an orbit have
equal prior probability); its probability is the orbit-pooled frequency per function, reported both on held-out
half B (unbiased w.r.t. the selection) and on the whole sample; Wilson 95% CIs.

* **s0 = 0.001397** (whole sample, 95% CI [0.001396, 0.001398]; held-out half B:
  0.001396 [0.001395, 0.001398]; upper value
  used for conservative Γ: 0.001398); log2(1/s0) = 9.48 bits.
* Argmax function: truth table `0xfffffcfcfffffcfc` (depends on x1, x2, x4; orbit of 20
  equally likely functions under input relabelling). Blind design: `{"gates": [["OR", "x2", "x4"], ["OR", "x1", "g1"]], "output": "g2"}`.
* ceiling at K = 16: min(1, 2^16 · s0) = 1 (not binding); binding for K ≲ 9.5.

## Reference agents (`agents.py`)

All agents use the exact prior table (functions with their sampled probabilities) as the hypothesis space,
condition on answers, take the posterior MAP function and synthesize a minimum-size circuit for it with an
exact SAT synthesizer (`synth.py`, CaDiCaL via pysat; all MAP functions synthesized within 8 gates,
fallback rate 0). If no tabled function is consistent, they synthesize a minimal circuit consistent with the
observed rows (never happened at K ≤ 20).
(a) blind: no queries, submits the s0 design. (b) random: K distinct uniformly random rows. (c) info-greedy:
each query is the row with maximal posterior answer entropy (ties broken randomly).

### Calibration: Monte Carlo over the prior (n = 1000 fresh functions per cell, seeds 50000000..50000999)

| agent | K = L_used (bits) | n | s [Wilson 95%] | Γ = log2(s/s0) | η = Γ/L_used | ceiling min(1, 2^K s0) | mean posterior MAP prob |
|---|---|---|---|---|---|---|---|
| blind | 0 | 1000 | 0.002 [0.001, 0.007] | 0.52 | — | 0.0014 | 0.001 |
| greedy | 4 | 1000 | 0.021 [0.014, 0.032] | 3.91 | 0.978 | 0.0223 | 0.022 |
| random | 4 | 1000 | 0.015 [0.009, 0.025] | 3.42 | 0.856 | 0.0223 | 0.020 |
| greedy | 6 | 1000 | 0.064 [0.050, 0.081] | 5.52 | 0.920 | 0.0894 | 0.066 |
| random | 6 | 1000 | 0.044 [0.033, 0.059] | 4.98 | 0.830 | 0.0894 | 0.052 |
| greedy | 8 | 1000 | 0.189 [0.166, 0.214] | 7.08 | 0.885 | 0.358 | 0.187 |
| random | 8 | 1000 | 0.106 [0.088, 0.127] | 6.25 | 0.781 | 0.358 | 0.116 |
| greedy | 10 | 1000 | 0.482 [0.451, 0.513] | 8.43 | 0.843 | 1 | 0.487 |
| random | 10 | 1000 | 0.210 [0.186, 0.236] | 7.23 | 0.723 | 1 | 0.216 |
| greedy | 12 | 1000 | 0.734 [0.706, 0.760] | 9.04 | 0.753 | 1 | 0.732 |
| random | 12 | 1000 | 0.325 [0.297, 0.355] | 7.86 | 0.655 | 1 | 0.331 |
| greedy | 14 | 1000 | 0.866 [0.843, 0.886] | 9.28 | 0.663 | 1 | 0.866 |
| random | 14 | 1000 | 0.420 [0.390, 0.451] | 8.23 | 0.588 | 1 | 0.439 |
| greedy | 16 | 1000 | 0.948 [0.932, 0.960] | 9.41 | 0.588 | 1 | 0.945 |
| random | 16 | 1000 | 0.537 [0.506, 0.568] | 8.59 | 0.537 | 1 | 0.546 |
| greedy | 20 | 1000 | 0.989 [0.980, 0.994] | 9.47 | 0.473 | 1 | 0.986 |
| random | 20 | 1000 | 0.690 [0.661, 0.718] | 8.95 | 0.447 | 1 | 0.706 |

### On the 20 referee tasks (K = 16)

| agent | K | succ/20 | s | Γ | η |
|---|---|---|---|---|---|
| blind | 0 | 0/20 | 0.00 | — | — |
| random | 16 | 17/20 | 0.85 | 9.25 | 0.578 |
| greedy | 16 | 19/20 | 0.95 | 9.41 | 0.588 |

Re-seeded random agent on the same tasks: random K=16 on the 20 tasks, 5 seeds each: 64 / 100

The task set is typical of the prior (median surprisal −log2 P(f) = 11.3 bits vs prior median 11.5); the
random agent's 17/20 is on the lucky side of its Monte-Carlo value 0.54 (see re-seeded check above).

## Lean verification (optional part — done)

`lean/MTI/MTI/Circuit.lean` (imported from `MTI.lean`; zero `sorry`; axioms only propext/Classical.choice/Quot.sound):
netlist evaluator (`evalAll`/`denote`/`output`) with structural lemmas, and **soundness + completeness of the
exhaustive equivalence check**: `equiv_iff : equiv n c₁ c₂ = true ↔ ∀ x : Fin n → Bool, output n (toInp x) c₁ = output n (toInp x) c₂`
(plus `equiv_iff_denote`, `length_allAssign`, `truthTable_length`). Executable `circuit_eval`
(`lean_exe` in `lakefile.toml`, root `CircuitMain.lean`) computes truth tables / equivalence verdicts.
Differential test vs the Python grader (`difftest.py`): 100,000 random circuits (truth tables) +
100,000 circuit pairs (rewrites / mutations / random), **0 mismatches**.
Full `lake build` passes.

## Files

* `common.py` — prior generator, netlist parser/evaluator, rules text, constants.
* `referee.py` — HTTP referee (stdlib), JSONL log `data/log.jsonl`; `test_referee_client.py` — end-to-end check.
* `prior_table.py` → `out/prior_table.npz`, `out/s0.json`; `make_tasks.py` → `secrets/tasks.json`.
* `synth.py` — exact SAT circuit synthesis; `agents.py calib|tasks` → `out/calibration.json`, `out/ref_tasks.json`.
* `difftest.py` → `out/difftest.json`; `analyze.py` → `out/ai_per_game.csv`, `out/ai_summary.json`,
  `out/ai_report.md`, `paper/figs/eng_logic_s_vs_K.{pdf,png}` (players `test*` excluded unless `--include-test`).
* `run_all.sh` — reproduce everything; `make_readme.py` — regenerate this file.

## Caveats

* s0 and the agents' prior are Monte-Carlo estimates (10^9 raw draws); functions never sampled have
  probability ≲ 10^-9 each but the unsampled tail has non-zero total mass (singletons: 917340 of the
  distinct functions), so the reference agents are near- but not exactly Bayes-optimal.
* L_used = K is the worst-case bound on revealable information (1 bit/query); actual information I = −log2 P(consistent set) is
  reported per game by `analyze.py` and is ≤ K.
* An AI player that knows the generator can reproduce the prior table itself; this is intended (the prior is
  public, the draw is not). Truth tables are unmemorizable (fresh seeds).
* With 20 tasks, per-player s has wide CIs (±0.2); Γ for s = 0 is undefined (reported as —).
