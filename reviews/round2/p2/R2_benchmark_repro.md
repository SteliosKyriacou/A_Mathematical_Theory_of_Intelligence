# Round-2 referee report on P2: benchmark design, simulators, reproducibility

**Manuscript.** *Hidden-World Engineering Design: A Benchmark of Information-to-Control in AI Agents* (`papers/p2_engineering/main.pdf`, sources `papers/p2_engineering/*.tex`), repository HEAD `594fb8c`.
**Focus.** Physical and numerical validity of the four simulators and of their validation claims; whether the tasks are well-posed; whether the rules are precise and non-priming; whether a future human or AI can take the benchmark from a fresh clone; the fresh-seed protocol; public answer keys; licensing; documentation; status of the round-1 issues after the split.

**What I did. All work ran in a scratch `git clone`, which I deleted afterwards. I sent no POSTs to ports 8777–8794.**
- **Rules.** Fetched `GET /rules` and `/health` from the live referees on ports 8781–8784. Diffed every rules line against `exp/eng/<family>/README.md`. Checked the transcripts to confirm that subjects saw the same text. Checked `git diff 77de6ef..HEAD`: no referee or simulator code changed after the runs.
- **Environment.** Built a fresh venv with `uv venv --python 3.11 && uv pip sync requirements.txt`, once from cache and once with `--no-cache` in a second venv. Both succeeded with CPython 3.11.18; the venv is 703 MB.
- **Analyses.** Re-ran `analyze.py` for all four families, plus `fluids/player_conversion.py`, `summary_fig.py` and `analyze_r1.py`, from the deposited logs. Every JSON/MD output was byte-identical to the committed one; PDFs differed only in metadata.
- **Referees on test ports.**
  - Started the logic referee from the clone on port 8795 with an empty log and ran `test_referee_client.py`: ALL OK.
  - Started the fluids referee on port 8797 with a fresh-seed task set and ran `test_client.py`: ALL REFEREE CHECKS PASSED.
  - Killed both afterwards.
- **Fresh-seed protocol.**
  - `commit_seed.py new/commit/verify` works.
  - Regenerated private task sets for all four families: logic 0.2 s, control 15 s, fluids 5 s, airfoil `calibrate.py` 1 min 44 s on 8 workers.
- **XFOIL.**
  - Ran `build_xfoil.sh` in the clone. The SHA-256 check passed and the build took 11 s.
  - Ran `sim.polar` with the rebuilt binary and, separately, with the original binary, and compared both against the frozen table on 8 (section, Re, N_crit) polars.
- **Hydraulics.** Checked the design-point sensitivity of the tank flow with `fluids/world.py`.
- **Control.** Read the margin and frequency-response code.

---

## 1. Summary

P2 turns the engineering part of the round-1 manuscript into a standalone benchmark paper. Four hidden-world families (logic, PID control, hydraulics, airfoil) have exactly stated priors, quantized experiment alphabets, fully specified simulators (except for players in airfoil) and binary specifications. The paper reports:
- the worst-case ceiling R_max for each family;
- s₀ with the direction of its bias;
- information-greedy and posterior reference agents;
- a pilot with one model in two conditions (reasoning only, 40/80; code scratchpad, 73/80);
- a release with public answer keys and a commit–reveal tool for fresh sets.

The engineering core holds up well under re-execution.
- Every analysis output regenerates byte-identically from the deposited logs.
- Referees start from a clean clone and pass their smoke tests.
- The pinned environment installs.
- All four generators produce fresh private task sets.
- The rules served by the referees match the README files line for line and contain no examples of designs.
- The control margin code uses the analytic, unwrapped phase, so the 3000-point grid cannot alias phase crossings.
- The hydraulics solver agrees with EPANET to within 0.024 L/s of flow, which is small compared with the 4 L/s tank window.
- The original XFOIL binary reproduces the frozen table exactly: 577/577 points on 8 polars.

Most round-1 engineering issues are resolved in the text: R_max replaces L, there is an instance-level primary test, and the decomposition is posterior-expected.

Problems remain at the level of the **benchmark as a reusable artifact**:
1. The documented XFOIL rebuild produces a binary that crashes when writing the polar files that the table builder uses. The failure is silent, and the claim "a rebuild reproduces the tabulated polars digit for digit" rests on three console points.
2. The repository has no licence.
3. The referees do not authenticate players. Experiment budgets, and therefore the R_max guarantee, hold per *self-declared* identifier. `/state` exposes other players' revealed worlds, and `test*` identifiers are silently dropped from analysis. For a benchmark meant for future AIs this undermines the central guarantee.
4. At the official budgets the benchmark is already saturated by the tool-using condition: 20/20 in three families and 13/14 winnable in airfoil. The information ceiling equals 1 in every family. The paper's distinctive quantities are therefore not operative at the settings it asks future users to report.
5. The fresh-seed protocol works but is fragile and under-specified:
   - it requires hand-editing four differently named seed constants in tracked files;
   - it writes the new private key over the published one at a tracked path;
   - the commitment covers only the seed, not the code or the key;
   - nothing prevents the evaluator from selecting seeds.
6. Round-1 R3 M1 (the invalid "sum of log₂|O|" bound) is fixed in the paper but still appears in places users will see: the rules served to players call it "the worst-case information your answers so far can carry", and the fluids and airfoil READMEs and `airfoil/out/ai_analysis.md` still call it "worst-case revealable information" and compute a "T1 ceiling = min(1, 2^L_used s₀)". The control and fluids rules still say the instances "are not published anywhere", which is now false for the public sets.

## 2. Recommendation

**Major revision.** The science and the pilot analysis are sound and fully reproducible from the deposited data. The benchmark-release contribution is a headline contribution, and the criteria of a datasets-and-benchmarks venue apply to it. Against those criteria it is not yet ready:
- one of the four simulators cannot be rebuilt from the documented recipe;
- there is no licence;
- the referee does not enforce the budget on which the ceiling rests;
- the official configuration has no headroom for the agents the paper targets.

None of this needs new subject runs. Items 1–3 are engineering fixes. Item 4 needs official low-budget or harder variants with reference curves, which the existing code already almost computes.

---

## 3. MAJOR issues

**M1. The XFOIL build recipe does not reproduce a working simulator, and the "digit for digit" claim is unsupported.** (`sec_benchmark.tex:56`; `app_airfoil.tex:4` "A rebuild reproduces the table digit for digit"; `exp/eng/airfoil/build_xfoil.sh`; `sim.py:36–43`; RESPONSE.md, R3 minor 12)
- **What happened.**
  - I ran `build_xfoil.sh` in a fresh clone on the authors' own host: same gfortran 9.4.0, Ubuntu 20.04, SHA-256 verified.
  - The rebuilt binary aborts as soon as a converged point is written to an accumulation file (`PACC`): `At line 664 of file ../src/iopol.f (unit = 9, file = 'pa.txt') Fortran runtime error: Sequential READ or WRITE not allowed after EOF marker`, exit code 2.
  - `sim.polar` discards XFOIL's stdout and stderr and ignores the exit status, so the failure shows up only as **"0/73 converged"**.
  - `build_table.py` run with this binary would therefore silently produce an all-"not converged" table.
- **What does work.**
  - The rebuilt and original binaries print identical console output for `ALFA` commands (104/104 lines identical, NACA 4415, Re 4×10⁵, N 4).
  - The *original* binary reproduces the frozen table exactly: 8 polars, 577/577 points, Cl, Cd and Cm identical.
  - So the numerics are faithful, but the recipe does not yield the binary the pipeline needs.
  - The script's own check ("digit-identical NACA 2412 polars (Re 1e6: alpha 2, 5, CL 0.8)") evidently used console output only, which never reaches the crashing code path.
  - I also tried `CHK=-finit-real=inf`, `-fbounds-check`, `-finit-local-zero` and the default `CHK`. All crash, the default one with SIGFPE.
- **Fix.**
  1. Find out how the original binary was really built. It has the same size as a rebuild (814,376 bytes) but a different hash.
  2. Either correct the recipe, or switch `sim.py` to parse stdout instead of `PACC` files.
  3. Make `_run` raise on a non-zero exit code.
  4. Add a post-build self-test to `build_xfoil.sh` that runs one full `sim.polar` and compares it with the frozen table.
  5. Change the text to state only what has been tested, e.g. "a rebuild reproduces N polars / M points of the table exactly".
  6. Optionally publish the binary's SHA-256, and a container image for the build.

**M2. No licence.** (repository root; `sec_release.tex`; `sec_ethics.tex:9`)
- The repository has no `LICENSE`/`COPYING` file, and no licence is stated in the README, the family READMEs or the paper.
- Without one, the released referees, simulators, tables and keys cannot legally be reused. This is a hard requirement at benchmark venues; NeurIPS D&B, for example, requires a licence and a hosting and maintenance plan.
- **Fix.**
  - Add a code licence (e.g. MIT, Apache-2.0 or BSD-3) and a data licence for the tables, keys and logs (e.g. CC-BY-4.0).
  - State the licence in §7.
  - Note the third-party terms: XFOIL is GPL (only its output is redistributed, and the build script downloads the source); WNTR is BSD; the Ladson NACA 0012 data come from a NASA TM (US government work).
  - Add archival hosting with a DOI and a version tag, a maintenance statement, and a datasheet or Croissant metadata for the task sets.

**M3. The referee does not enforce the experiment budget on which R_max rests, and leaks answers across players.** (`sec_benchmark.tex:9–16`; `sec_release.tex:17–20`; all `referee.py`)
- **Problems.**
  - Budgets and submissions are keyed on a *self-declared, unauthenticated* `player` string.
  - Any agent can run another K experiments on the same task under a fresh identifier and then submit under its own. The ceiling s ≤ 2^{R_max}s₀ and every Γ* comparison then no longer apply to that agent.
  - `GET /state?player=<other>&task=…` returns another player's history and, after that player's submission, the hidden world.
  - Identifiers starting with `test` are silently excluded from analysis, which hides any budget-evasion traffic.
  - In the pilot this was handled by instruction and audit. I confirmed from the deposited logs that only e1–e4, h1–h4, v1–v4, w1–w4 and the authors' `test*` identifiers appear.
  - The paper, however, tells future evaluators to "give each player … a player identifier" (`sec_release.tex:17`), with no technical enforcement.
- **Fix, in the referee.**
  - The evaluator issues random per-player tokens through a config file read at startup.
  - `/query`, `/submit` and `/state` require a token and act only on that token's player.
  - Unknown identifiers are rejected, not silently accepted.
  - The `test` prefix is reserved and refused unless an admin flag is set.
  - Add a `--bind`/`--port` option and a per-run log path, so that a new evaluation never mixes with the pilot's `data/*.jsonl`.
- **Fix, in the paper.** State that R_max is guaranteed per *agent* only under this enforcement.

**M4. At the official settings the benchmark is saturated and its distinctive quantities are inactive.** (`sec_benchmark.tex` Table 1, ¶Calibration l.86; `sec_results.tex` Tables 2–3; `sec_release.tex` ¶What to report)
- **Saturation.**
  - The scratchpad condition solved 20/20 in logic, control and hydraulics and 13/14 winnable airfoil tasks, with ε_ref = 0.96–1.02.
  - The information-greedy references reach 95–100%.
  - 20/20 has a Wilson interval of 0.84–1.00, so any future tool-using agent will tie at the top.
  - With 20 tasks per family the benchmark cannot rank such agents.
- **Inactive ceiling.**
  - The information ceiling min(1, 2^{R_max}s₀) equals 1 in all four families at the official K.
  - In control and hydraulics a single experiment already exceeds log₂(1/s₀).
  - The selling point that "mathematical ceilings replace human baselines" (abstract; contribution 2) is therefore not operative in the configuration the paper asks future users to report.
  - What remains is ε_ref, which depends on the reference agent, and that saturates too.
- **Fix.**
  1. Define official **budget ladders**: logic K ∈ {4, 6, 8, 10, 16}; hydraulics K ∈ {2, 4, 6, 8}; airfoil K ∈ {1, 2, 3, 6}; control with step tests only, or K ∈ {1, 2, 4}. The ceiling or Γ*_K binds or discriminates at these budgets, and the code already produces s-vs-K reference curves (Fig. 1, Table 8, Table 9).
  2. Report agents' s(K) curves rather than one full-budget point.
  3. Increase the task count per official set, e.g. 100. Generation is cheap, as shown above.
  4. Make the efficiency metrics in "What to report" primary for saturated families: experiments used, wall-clock time, tokens.
  5. Consider a "hard" tier, e.g. logic with G ≤ 6 and 7–9-gate generators, or a narrower tank window, where the references do not reach 95%.

**M5. The fresh-seed protocol is fragile, and its commitment is too weak for cross-lab claims.** (`sec_release.tex:6–12`; `exp/eng/commit_seed.py`)
- **What I verified.** In a clone I drew a seed, verified the commitment, derived `int(seed,16) % 2**63`, and generated new task sets for all four families. The fluids referee then ran correctly on the fresh set.
- **Problems.**
  - **(a) Hand edits in four places.** The seed must be edited by hand into four tracked files under three different names: `logic/common.py SEED_BASE`, `control/plant.py SEED_BASE`, `fluids/make_tasks.py SEED_BASE, FAMILY_OFFSET`, `airfoil/calibrate.py`.
  - In control, the same `PL.SEED_BASE` also seeds `prior_sample.py` and `s0.py`. A from-scratch rerun would therefore re-estimate s₀ on a different prior sample, contrary to "the prior … and hence s₀ … do not depend on the seed". It is safe today only because cached outputs are skipped.
  - **(b) Private keys at a tracked path.** The private key is written to `secrets/tasks.json`, the tracked path of the *published* keys. One `git commit -a` publishes the fresh key.
  - **(c) The commitment binds only the seed.** It does not bind the generator code, the rules version or the key itself, so a revealed seed can be "verified" against a silently modified generator.
  - **(d) Evaluator seed selection.** An evaluator can draw many seeds, inspect the resulting difficulty, and commit only a favourable one. The current protocol does not prevent this.
  - **(e) Airfoil s₀ and achievable maximum vary with the seed.** In my fresh airfoil set the mean s₀ was 0.087 (paper: 0.0916) and the greedy reference won 15/20. Yet "What to report" says to use "the s₀ of Table 1".
- **Fix.**
  1. Add a single `--seed-file` / `MTI_TASK_SEED` option to every generator, separate from the s₀/prior-sample seeds, writing to a git-ignored `secrets/private/` directory.
  2. Commit to SHA-256(tag ‖ family ‖ seed ‖ git commit of the generator ‖ SHA-256 of the generated `tasks.json`), and verify by regenerating.
  3. Derive the final seed as H(evaluator seed ‖ a public randomness-beacon value published after the commitment, e.g. drand round r). This removes seed selection.
  4. Version the rules: put a rules hash in `/health` and in the commitment.
  5. For airfoil, say that s₀ and the achievable maximum are per set.

---

## 4. MINOR issues

1. **The invalid bound still appears in shipped text (R3 M1 residue).**
   - The control and fluids rules served to players say each response reports "the worst-case information (bits) your answers so far can carry … (sum of log2 of the outcome counts)". This is the quantity §3.2 says is *not* a bound for adaptive strategies (`sec_framework.tex`, after Eq. 1).
   - `exp/eng/fluids/README.md:206` and `exp/eng/airfoil/README.md:206` still define "T1 ceiling = min(1, 2^{L_used} s₀)", the airfoil one calling L_used "worst-case revealable information".
   - `exp/eng/airfoil/out/ai_analysis.md:12` still says "L_used … (worst-case revealable information, T1/T3); eta = Gamma/L_used".
   - Fix: for future rule versions, relabel the field "nominal bits of the answers received (not a bound on what an adaptive strategy reveals)". Correct the README and analysis templates and regenerate. Keep the pilot's rules text archived verbatim as v1.
2. **False sentence in the rules for public sets.** The control and fluids rules say the task instances "are not published anywhere" (`control/referee.py:62`, `fluids/referee.py:102`). The keys are now tracked. Fix: "are not disclosed to players". This is true for both public and private sets.
3. **"Python standard-library HTTP server" / "stdlib HTTP referees"** (`sec_benchmark.tex:9`, `sec_intro.tex:17`). Only the HTTP layer is stdlib. The control referee needs numpy and numba, and fluids and airfoil need numpy. Fix: "an HTTP server written with the standard library, over numpy/numba simulators".
4. **Related work mislabels the logic grader** (`sec_related.tex:6`). "A SAT-checked netlist evaluator" is wrong: the grader is an exhaustive, Lean-verified checker, and SAT is used only by the reference synthesizer. The same sentence says all simulators are "validated against reference software or wind-tunnel data", but control has no external reference (`sec_benchmark.tex` §3.3). Fix both.
5. **Control numerics have no external cross-check.**
   - The code is careful: analytic phase, all −180−360m levels, interpolated crossings.
   - Still, ZOH/Tustin closed loops and margins could be checked cheaply against `python-control` or `scipy.signal` (e.g. Padé-free ZOH with an integer-sample delay) on a few hundred (plant, design) pairs.
   - Report the agreement of the success indicator, not only the metrics.
6. **Hydraulics validation is at experiment configurations, not at design points.**
   - The 300 EPANET cases cover the query channel.
   - The grade depends on the tank-flow window at upgraded designs. I measured ≈3 L/s per 0.01 of pump speed, so typically one, sometimes two, pump speeds pass for a given upgrade set.
   - Add an EPANET comparison of the success indicator at (world, design) pairs near the window edges.
   - Also correct "a pump-speed step of 0.01 moves the tank flow across the whole window" (`sec_benchmark.tex:45`, `sec_results.tex:115`). It is ≈75% of the window in the cases I checked (fn01: 11.1 → 14.1 → 17.1 L/s at ω = 0.98/0.99/1.00).
7. **Hydraulics rules are not fully specified for transitional flow.** "EPANET's cubic (Dunlop) interpolation" is referenced but not written out. Principle 3 asks for the simulator to be fully in the rules, so give the formula. It matters only at Re in 2000–4000, i.e. at very low flows under closures.
8. **Airfoil generator still produces unwinnable worlds (R2 M8).** Fresh sets keep c_{d,max} as a prior quantile; 5–6 of 20 task worlds are unwinnable. Round-1 asked for future sets to be conditioned on feasibility, as in hydraulics. Implement this as an option, and make it the default for new sets.
9. **Airfoil table has undocumented extra rows.** `data/xfoil_table.jsonl` has 758 rows, including 38 at Re = 6×10⁵ and 1.6×10⁶ that are not in the prior. The text says 80 × 9 = 720. Remove them or document them.
10. **Airfoil validation regime.** The validation is at Re 2–9×10⁶ with N_crit = 9. The game includes Re = 4×10⁵ with N_crit = 4, where XFOIL's modelling of laminar bubbles is least reliable. Inside the game this does not matter, but the realism claim should be restricted, or a low-Re comparison added (e.g. Selig/UIUC low-speed data).
11. **No uncertainty on the decomposition (Table 4).** The headline interpretation (abstract, §6.6) rests on point estimates from 20 tasks and 2 instances.
    - Add instance-cluster bootstrap CIs for p_Bayes, p_sub and both losses.
    - Use the reference's own posterior-expected value rather than its realized 19/20 or 20/20 as Γ_ref, so that both terms are the same kind of estimator.
12. **Analysis tooling is not generic.** `analyze_r1.py:35` and `summary_fig.py:26` hard-code the pilot identifiers (e1…w4) and the pairings. Provide a `report.py --log … --arms A:id,id B:id,id` that outputs the "What to report" quantities, including the decomposition, for any new evaluation.
13. **Repository hygiene.**
    - `logic/run_all.sh` hard-codes `PATH=$HOME/.local/mamba/root/envs/git/bin:…` for `lake`.
    - `fluids/run_all.sh` hard-codes `PY` with no override and is `#!/bin/bash` while the paper says `sh run_all.sh`.
    - The analysis scripts write figures to `paper/figs/` (the old combined manuscript), not `papers/p2_engineering/figs/`; the P2 figures are hand copies (currently identical).
    - The systemd templates assume `~/repos/mti`.
    - `difftest.json` keeps absolute paths (R3 minor 14, declined).
14. **Training-cutoff wording** (`sec_protocol.tex:4`, `sec_benchmark.tex:16`). "We could not verify the model's training cutoff … the task sets were generated after that cutoff" is self-contradictory. The operative property is that the seeds and keys were never public before the runs. Say that.
15. **Statistics.** The exact Mann–Whitney test (unpaired) is not appropriate for matched pairs. Drop it, or label it as ignoring the pairing. Sign and Wilcoxon suffice.
16. **Control figure.** SPLIT_NOTES lists `eng_control_s_vs_K` as using raw legend labels (`greedy_post`); fix before submission.

---

## 5. Status of relevant round-1 issues

| round-1 item | issue | status in P2 | evidence / residue |
|---|---|---|---|
| R3 M1 / R1 M7 | L = Σlog₂\|O_q\| is not a bound | **Resolved in the paper; residue in release** | Thm 2 and R_max = min(K log max\|O\|, log\|supp π\|) are correct (16 / 115.5 / 17.3 / 7.8). Rules served to players, two READMEs and `ai_analysis.md` still present L_used as "worst-case" (Minor 1) |
| R3 M2 | T1 for continuous control | **Resolved** | Prop. `prop:general` (paper proof, Tonelli); stated as not in Lean |
| R3 M3 / R2 m15 | Answer keys regenerable, not secret | **Resolved, with new weaknesses** | Keys tracked; `commit_seed.py` works (verified). Protocol weaknesses in M5; rules still say "not published anywhere" (Minor 2) |
| R3 m8 | No pinned environment | **Resolved** | `requirements.txt`; fresh `uv pip sync --no-cache` OK, CPython 3.11.18, 703 MB |
| R3 m9 | Absolute paths, systemctl side effects | **Mostly resolved** | Restart is opt-in; `PY` relative. Residue: logic `lake` PATH, fluids `PY` (Minor 13) |
| R3 m10 | systemd units not in repo | **Resolved** | `deploy/systemd/` with `%h` paths; `python referee.py` portable (verified on port 8795) |
| R3 m12 | XFOIL build not reproducible | **Not resolved** | Script exists, but the rebuilt binary crashes in `PACC`; silent "0/73 converged"; claim overstated (M1) |
| R3 m13 | Stale outputs | **Partly** | `calibration.md` regenerated; `ai_analysis.md` and READMEs keep the old L wording |
| R3 m14 | Absolute paths in outputs | **Not resolved (declined)** | `difftest.json` |
| R2 M7 | A/B attribution; binary decomposition | **Resolved (needs CIs)** | Instance-level sign test p = 0.008 (recomputed: 2/256), Holm McNemar, "same channel and budget available"; posterior-expected Table 4 (numbers recomputed from `r1_analysis.json`). No CIs on the decomposition (Minor 11) |
| R2 M8 | Reference labels, airfoil fairness, s₀ bias, unwinnable tasks | **Partly** | Labels, disclosure of the airfoil advantage, ex-airfoil test (6/6, p = 0.03) and s₀ bias direction all done. Generator still produces unwinnable airfoil worlds (Minor 8); airfoil still not a "θ-only-unknown" family for players |
| R2 M6 | Skills and disclosures | **Resolved** | §6.7 (i)–(vi); batch order corrected (airfoil concurrent with control) |
| R2 m7–m11, m14 | Logic decomposition, ground-rule counts, isolation, plug-in entropy, η, one model | **Resolved** | App. B/F text |
| R4 M5 / R2 m11 | η normalization | **Resolved** | ε_ref (an upper bound on ε) primary; Γ/R_max demoted to a descriptive "ceiling ratio" |
| R4 M11 | Scope and length; split | **Resolved** | Split into three papers; P2 is 37 pp |
| R4 m13 | BED citations; "rediscovered" | **Resolved** | Rainforth et al. 2024, Golovin et al. 2010, Nowak 2011 cited; "implemented textbook methods" |

**New problems introduced by the revision or split:**
- M3 now matters more, because the paper invites external evaluations.
- M4: the paper now positions itself as a benchmark, so saturation counts against it.
- M5 (a)–(e).
- Minors 3, 4, 13 (figure paths point to `paper/`) and 14.

---

## 6. Strengths

- **Exceptionally reproducible pilot.** Every analysis output regenerated byte-identically from deposited logs in a fresh clone. Referees replay their JSONL logs; subjects' transcripts and an audit are deposited.
- **Rules are precise enough to reimplement.** The B subjects rebuilt the prior samplers and the grader numerics in logic, control and hydraulics from `/rules` alone. That is strong evidence of well-posedness. The rules are placeholder-only, contain no examples of designs, and match the READMEs line for line.
- **Sound simulators.**
  - Logic: exact grading with a Lean-verified checker. Every prior function is realizable within the 8-gate budget, since the generators have at most 7 gates.
  - Control: analytic, unwrapped phase margins over all crossing levels; time-domain simulation catches any residual instability.
  - Hydraulics: a GGA solver with EPANET 2.2 friction and pump conventions; the single-point pump curve constants are correct (A = 4/3·34, B = (34/3)/0.17²); flow agreement with EPANET 0.024 L/s.
  - Airfoil: the frozen XFOIL table is exactly reproducible with the original binary.
- **No side channels through rejections.** Rejections of invalid queries or designs depend only on the request, never on θ, so they leak nothing.
- **Honest scoping.** The paper discloses the restricted-set bias of s₀ with sensitivity, the reference agents' structural advantages, unwinnable airfoil tasks, post-hoc statistics and instruction-only enforcement.
- **Useful conceptual framing.** Separating information, which is fixed by the channel, from computation, and adding the acquisition–conversion split, is a real contribution to agent evaluation. The airfoil family is a useful negative example: the channel is formally the same, but the agent's model of it is not.

---

## Final answer

**Recommendation: major revision.**
1. **M1.** The documented XFOIL rebuild crashes in polar-file output, so `sim.py` silently returns "0/73 converged". The "digit for digit" claim rests on three console points; only the original binary reproduces the table.
2. **M2.** The repository has no licence, and no hosting, DOI or maintenance plan. The released benchmark cannot legally be reused.
3. **M3.** Player identifiers are unauthenticated: the K budget (hence R_max) is enforceable only per self-declared ID, `/state` leaks other players' revealed worlds, and `test*` IDs are silently excluded.
4. **M4.** At the official budgets the benchmark is saturated (B 20/20 in three families) and the information ceiling is 1 in every family. Official budget ladders, harder tiers and larger task sets are needed.
5. **M5.** The fresh-seed protocol needs hand edits of four seed constants and writes private keys to a tracked path. The commitment binds neither code nor key, and evaluator seed selection is not prevented. Airfoil s₀ varies with the seed but "What to report" says to use Table 1.
