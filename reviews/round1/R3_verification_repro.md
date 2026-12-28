# Referee report R3 (round 1): formal verification and reproducibility

**Manuscript:** *A Mathematical Theory of Intelligence* (`paper/main.pdf`, sources `paper/*.tex`)
**Repository:** github.com/SteliosKyriacou/A_Mathematical_Theory_of_Intelligence, commit `4ecd15d`
**Referee focus:** whether the Lean 4/Mathlib development says what the paper claims; whether the documented pipeline reproduces the committed outputs from a fresh clone.

---

## 1. Summary

The paper proves a multiplicative capacity bound, s ≤ Λ(P)·s₀ ("experience theorem"), plus tightness, an adaptive chain rule, a control converse and a Bayes-mixture regret pair. It formalizes these in Lean 4 and applies them to Wordle (human and LLM data) and to four hidden-world engineering task families.

**Verification.** The Lean development builds and is clean. I found no `sorry`, `admit`, new `axiom`, `native_decide`, `opaque`, `implemented_by` or `unsafe`. All 24 audited theorems and the circuit theorems depend only on `propext`, `Classical.choice` and `Quot.sound`. The Lean statements of T1–T5b match the paper's theorems, and several of them carry fewer hypotheses than the paper states. The file:line table in App. A is correct for every entry. The paper is unusually candid about deviations: the `[Nonempty O]` counterexample, the logarithm conventions, the fact that the Wordle closed form is not proved equal to the two-pass algorithm, and the fact that Cor. 4 is not formalized.

The problems are mostly at the boundary between the verified abstract lemmas and the applied claims:
- the engineering "information bound" L that the paper uses is not the quantity T1/T3 bound;
- the control family violates the paper's own finiteness assumption;
- the Wordle "specification" theorems do not pin down the feedback function, and two of them hold for any feedback function;
- "all theorems are machine-checked" overstates what was formalized.

**Reproducibility.** Reproducibility is very good where the data are tracked:
- the first wave, the second-wave human pipeline (after the documented Kaggle download), all four engineering analyses, the circuit difftest, the Wordle vector check and the paper build all reproduced the committed numbers exactly;
- the only differences were timestamps, absolute paths, PDF metadata and one stale terminology line.

Three things weaken the reproducibility claims:
- there is no pinned Python environment;
- the referee service definitions and the hidden answer keys are not in the repository;
- the claim that answer keys are "never published, so they cannot be in any training data" does not hold: I regenerated the **logic, control, fluids and airfoil secret files bit-for-bit** from the public seeded generators.

## 2. Recommendation

**Minor revision. The verification and reproducibility side is close to acceptance standard. The four MAJOR items below are fixable without new experiments, except possibly M1, which may change the reported η values.**

---

## 3. MAJOR issues

**M1. The engineering "information bound" L is not what T1+T3 bound (`sec_engineering.tex` l.12, l.14, Table caption l.72; `exp/eng/control/analyze.py` l.6–8, l.52, and the analogous code in the other families).**
- **What the paper does.** It states that "the revealable information of any adaptive experiment sequence is at most L = Σ_q log₂|O_q|". It then computes η = Γ/L with L = "mean information bound of the experiments actually run" (A/B: control 64 vs 114 bits, hydraulics 31 vs 28, airfoil 16 vs 13).
- **Why this is not the proved bound.** T1 bounds the success of a *strategy* by Λ of the strategy's whole experience channel. For an adaptive strategy whose number of queries or alphabet varies by path (control lets the agent choose between a 2988-symbol frequency query and a 243-symbol step query, and agents stop early), the valid bound from the chain rule is the **maximum over decision-tree paths** of Π|O_q|. The leaf count of a tree is at most the maximum path product, not the realized or average one.
- **The averaged L is not a bound at all.** Take a strategy that stops after one query in most worlds and runs ten queries in rare worlds. Its prior-averaged Σ log|O_q| is small while Λ is large, so Γ can exceed the averaged L, and η is not bounded by 1.
- **The Lean result is narrower still.** `chain_rule_rounds` / `leakage_rounds_le_card_pow` assume one fixed alphabet `O` and a history-uniform bound `B t`. They give Λ ≤ Π_t max_q|O_q| for a fixed number of rounds, which supports neither the per-path nor the averaged quantity.
- **Fix, either of:**
  - (a) Define L as the worst case over the strategy (K·log₂ max_q|O_q| for budget K) and recompute η.
  - (b) State and prove, ideally in Lean, a variable-alphabet/variable-length chain rule: Λ ≤ max over paths of Π|O_q|. Then report L_used only as a descriptive statistic, not as "the information bound".
  - Either way, Table 6 needs a short explanation of which L is the ceiling.

**M2. Applying T1 to the control family is covered neither by the model nor by Lean (`sec_model.tex` l.4 "All sets are finite"; `sec_engineering.tex` Table l.29 "stable plant … (continuous)", PID design space; all Lean theorems assume `Fintype Θ`, `Fintype A`, `Fintype O`).**
- **The gap.** The control family has a continuous θ and a continuous design space. s₀ there is a supremum that is estimated by optimization on a prior sample (CI 0.0116–0.0192). So "every family instantiates the theory exactly" (l.4) and "by Theorems 1 and 3 … whatever the agent does" (l.12) are not supported as written.
- **Fix.**
  - Add a proposition (paper proof suffices; a Lean version over measurable Θ with finite O is a bonus): for arbitrary measurable Θ and A and finite O, s ≤ Λ(P)·sup_a E_π S(θ,a) with Λ = Σ_o sup_θ P(o|θ). For a deterministic quantized simulator, Λ equals the number of reachable transcripts.
  - State that the s₀ actually used is an estimate of a lower bound of the true supremum. This biases Γ upward, so the ceiling check is only statistical for control (and for logic, where s₀ comes from a 10⁹-draw tabulation).

**M3. The answer keys are not secret: they regenerate bit-identically from public code (`sec_engineering.tex` l.16; `sec_repro.tex` last paragraph; `README.md` "Notes"; `.gitignore` `**/secrets/`).**
- **The paper's claim.** l.16: "Their hidden parameters are stored outside every player-visible path and were never published, so they cannot be in any training data". The repro statement says they are "regenerable from the seeded generators".
- **What I found.** In a fresh clone, the following produced files whose SHA-256 equals the private originals:
  - `make_tasks.py` for logic, control and fluids;
  - `calibrate.py 12` for airfoil (≈20 s from the tracked XFOIL table).
- **Consequences.**
  1. The "fresh test" property already holds only because the repository post-dates the model's cutoff. Future models trained on GitHub can regenerate the keys, so the stated rationale for withholding them is void.
  2. Withholding them makes the published repository less reproducible: `exp/eng/*/analyze.py`, `exp/eng/fluids/player_conversion.py`, `exp/eng/summary_fig.py`, `exp/v2/ref_agents2.py` and `exp/v2/analyze_ai2.py` all fail with `FileNotFoundError: secrets/...` until the user discovers that regeneration is needed. None of the documented commands regenerate them first; `run_all.sh` skips `make_tasks.py` if the file exists, and logic regenerates it only after a 7-minute step.
  3. The Wordle v2 key `exp/v2/secrets/games2.json` cannot be regenerated from the repo at all. `make_secrets2.py` needs `secrets/raw/nyt_*.json` and a beebom snapshot, which are untracked. Its contents are nevertheless public information: set R is the NYT answers for 2026-11-27…12-26, set O is a permutation of the already-tracked `exp/data/ai_game_secrets.json`, and set M is drawn from seed 2027.
- **Fix, one of:**
  - (a) Publish all secrets now. The experiments are complete and the keys are derivable anyway. Generate *new* tasks with undisclosed seeds for any future fresh-test use.
  - (b) Keep the generators public but draw seeds from a private salt, publishing only a hash commitment of the salt and keys (commit–reveal).
  - In either case, correct l.16 and the README, and add one `make secrets` step to the documented pipeline.

**M4. The formalization claims are broader than what is formalized, and the Wordle "specification" is partly vacuous (`sec_intro.tex` l.36; abstract `main.tex` l.86; `sec_formal.tex` "The Wordle kernel"; `Wordle.lean` l.115–197).**
- **(a) Scope.**
  - Intro l.36 says "All theorems are proved in Lean". The abstract says "a machine-checked Lean 4 formalization of all theorems". But `sec_formal.tex` itself lists Props. 1, 2, 5, Lemma 3 and Cor. 4 as unformalized.
  - Cor. 4 (the Wordle ceiling 243^{k−1}/M and the headline 150/2315 = 6.48%) uses Lemma 3 (private randomness) and the padding argument, and neither is formalized.
  - `Wordle.lean` does not import `Theory.lean`, so no Lean statement connects the verified kernel to the bound.
  - Every applied ceiling in Sections 5–6 therefore rests on informal bridging.
  - **Fix:** rephrase to "all numbered Theorems (T1–T5b)". Better, formalize Lemma 3 and Cor. 4: a ~100-line proof over `Fin 2315` using `adaptiveKernel` with `step t θ h o := [feedback (guess h) θ = o]`. That would make the paper's flagship Wordle number machine-checked and connect the two files.
- **(b) The specification does not determine the function.**
  - (a) `feedback_self`, (b) `feedback_green_iff` and (c) `nongray_count` are all satisfied by a kernel that allocates duplicate-letter yellows **right-to-left** instead of left-to-right.
  - So the "multiset specification" does not identify NYT Wordle. Which position turns yellow is fixed only by the definition itself and by the 5.46 M test vectors.
- **(c) Two of the properties hold for any feedback function.**
  - (d) `answer_consistent` is proved by `rfl`.
  - (d') `consistent_history_iff` and (e) `indistinguishable` are statements about `List.map`.
  - All three hold for *any* function `feedback`, so they say nothing about Wordle and should not be presented as properties of the verified kernel.
- **Fix:**
  - Add a positional property ("among non-green positions with letter c, the yellow ones are exactly the first min(·,·) in left-to-right order").
  - Better, define the imperative two-pass algorithm in Lean as a `foldl` with a mutable count map and prove it equal to `feedback`. This is short given `card_rank_lt` and closes the gap the paper currently fills by testing.
  - Relabel (d)/(e) as generic facts about candidate filtering.

---

## 4. MINOR issues

1. **The axiom audit script omits the circuit theorems.** `lean/MTI/Axioms.lean` prints 24 theorems but no `MTI.Circuit.*`, although `app_lean.tex` l.4 and `sec_formal.tex` claim the circuit checker is audited the same way. Add `#print axioms` for `equiv_iff`, `equiv_iff_denote`, `evalAll_getD`, `output_eq_denote`, `length_allAssign` and `truthTable_length`, and regenerate `lean/axioms_output.txt`. (I ran these: `equiv_iff`, `equiv_iff_denote` and `evalAll_getD` use the standard three; `length_allAssign` uses `[propext, Quot.sound]`; `truthTable_length` uses `[propext, Classical.choice]`.)
2. **`truthTable` is not connected to `equiv` or `denote` by any theorem.** The executable's `TT` mode, half of the 2×10⁵ difftest, uses `truthTable`/`rowInp` (`Circuit.lean` l.230–236, `CircuitMain.lean`). Only its length is proved. Add `truthTable n c = (List.range (2^n)).map (fun r => denote (rowInp r) n c.gates c.out)` (immediate from `output_eq_denote`), and a lemma that `rowInp r` agrees with `toInp` of the bit-vector of `r` for `r < 2^n`.
3. **Name mismatch: `leakage` vs "revelation factor".** The paper renamed Λ to "revelation factor" and R to "revealable information" (commit `0e38007`), but the Lean identifiers (`leakage`, `leakage_le_card`, `one_le_leakage`, `control_le_leakage_log`, `leakage_rounds_le_card_pow`), `lean/REPORT.md` (28 occurrences) and `THEORY.md` (3) still say leakage. App. A l.4 documents the mapping, which is acceptable. Cleaner: `abbrev revelationFactor := leakage`, restate the main theorems with the new name, and keep `@[deprecated]` aliases.
4. **`lean/REPORT.md` is stale.**
   - l.10 says `lake build` builds "Theory.lean, Wordle.lean", but there is no Circuit section.
   - l.17's file list and the `grep` command on l.14 omit `Circuit.lean` and `CircuitMain.lean`.
   - `lean/MTI/README.md` is the unedited Lake/GitHub template ("To set up your new GitHub repository…"). Replace it with build instructions.
5. **`#guard` comment.** `Wordle.lean` l.214 says the `#guard` checks involve "no axioms". `#guard` runs the compiler/evaluator, not the kernel; it is a sanity check outside the trusted base. Say so, or replace with `example : … := by decide` (I checked that `decide` succeeds for small circuit `equiv` instances, so it should work for 5-letter words too). Separately, the Mathlib linter flags `#guard` as disallowed in Mathlib-style files; this is harmless.
6. **Unimportant hypotheses.** `leakage_rounds_le_card_pow` assumes `[Nonempty O]` although the paper notes it holds without it. `chain_rule` needs `[Nonempty O₁]` only for `sup'`. Fine as is, but `sec_formal.tex` item 2 could say the cardinality corollary is unconditional.
7. **The T1 log form covers only one direction.** `control_le_leakage_log` needs s > 0 and s₀ > 0, which matches the definition of Γ. The paper text "Equivalently, whenever s>0, Γ ≤ R(P)" (Thm 1) also needs s₀ > 0, which follows from s > 0 and T1 but is not stated. Add "(then s₀>0 by T1)".
8. **No pinned Python environment.** The repo has no `requirements.txt`, `pyproject.toml` or lockfile. Every script uses `.venv/bin/python`, which is gitignored. The working environment is CPython 3.11.18 (uv 0.14.0) with numpy 2.4.6, scipy 1.17.1, pandas 3.1.2, pyarrow 27.0.0, numba 0.68.1, llvmlite 0.50.0, matplotlib 3.11.2 and wntr 1.5.0. Commit a `uv.lock` or `requirements.txt` with these pins, and a one-line `uv venv && uv pip sync` step in `sec_repro.tex`.
9. **Hard-coded absolute paths and side effects in documented scripts.**
   - `exp/eng/{logic,control,airfoil}/run_all.sh` and `control/run_refs.sh` hard-code `PY=/home/stelios/repos/mti/.venv/bin/python`.
   - `logic/run_all.sh` and `airfoil/run_all.sh` run `systemctl --user restart mti-eng-*`, which restarts the author's live referee mid-pipeline. `sec_repro.tex` tells readers to run them in a loop.
   - Use relative `PY=../../../.venv/bin/python`, and move service control behind an opt-in flag.
10. **Referee service definitions are not in the repository.** The six units `mti-referee`, `mti-referee2` and `mti-eng-{logic,control,fluids,airfoil}` live only in `~/.config/systemd/user/`, with absolute paths. `exp/v2/REFEREE2.md` cites the path but not the content. Commit them, e.g. under `deploy/systemd/`, with `%h`-relative paths, or document `python referee.py` as the portable entry point.
11. **Kaggle data is gitignored but required by `run_all.sh`.** `exp/run_all.sh` ends with `bash v2/run_v2.sh`, which fails (`kaggle_prep.py`: `FileNotFoundError data/raw_kaggle/wordle_games.csv`) unless `--download` was passed. The download is 803 MB, its SHA-256 matches the documented `1b476b08…`, and after downloading the v2 pipeline reproduced every committed output in 7 min 53 s. `sec_repro.tex` says "--download re-fetches raw data", implying the data are present. State explicitly that the Kaggle CSV (803 MB) must be downloaded, or make `run_v2.sh` stop with a clear message.
12. **XFOIL build not reproducible from the repo.** `exp/eng/airfoil/xfoil_build/` and `bin/` are gitignored, and the README says only "built from the official source (gfortran, double precision)". The frozen table is tracked, so downstream steps reproduce. Add the exact build recipe: source URL, SHA-256, compiler flags and patch, if any.
13. **Committed outputs slightly stale relative to code.**
    - `exp/eng/airfoil/out/calibration.md` (committed) still says "exact leakage", while the committed code now writes "revelation factor".
    - `exp/out/ai_report.md` and `exp/v2/out/ai2_report.md` report 354/1128 requests, while the committed logs have 355/1129. The extra lines are `/health` GETs, so the games are unaffected.
    - Regenerate the outputs once after the final code change.
14. **Absolute paths in outputs.** Committed outputs embed absolute paths (`exe`, `log` fields in `difftest.json`, `ai_report.md`, `ai2_summary.json`), so a reproduction never compares byte-identical. Write repo-relative paths.
15. **NUMBERS.md attributes the line-number verification only to `Theory.lean`.** NUMBERS.md l.13 cites `REPORT.md`, which covers only Theory/Wordle, as "verified against Theory.lean". The W: and C: entries are also correct (I checked all of them), but the provenance should say so.

---

## 5. Build summary (Lean)

| step | result |
|---|---|
| toolchain | `leanprover/lean4:v4.38.0-rc2`, Mathlib `v4.38.0-rc2` (matches paper) |
| `lake build` (original, cached) | **success**, 18,493 jobs, 3.7 s. Warnings are style linters only: header/copyright, line length > 100, `#guard` in Mathlib-style file, numeric projection, `module` suggestion |
| `lake build MTI wordle_fb circuit_eval` (fresh clone, project files recompiled, Mathlib via symlinked packages) | **success**, 18 s. All of Theory, Wordle, Circuit, WordleMain and CircuitMain compiled from source |
| `lake env lean Axioms.lean` | 24 theorems, all `[propext, Classical.choice, Quot.sound]`; output **identical** to committed `lean/axioms_output.txt` |
| extra `#print axioms` on Circuit theorems (scratch file, not in repo) | standard axioms only (see Minor 1) |
| `grep -nwE 'sorry\|admit\|axiom\|native_decide'` (+ `opaque`, `implemented_by`, `unsafe`) over `MTI/*.lean` and `*.lean` | **no matches** |
| statement fidelity, T1–T5b vs `sec_theorems.tex` | match, with Lean equal or weaker in hypotheses. Hypotheses are satisfiable (T2 instantiates them for every k) and no theorem is vacuous. Gaps: M1, M2, M4, Minor 7 |
| App. A file:line table | all 28 entries correct |

## 6. Reproduction log (fresh `git clone` into scratch; `.venv` symlinked; original repo untouched)

| step | needs gitignored data? | result |
|---|---|---|
| `bash exp/run_all.sh`, steps 1–8 (prep, `make_fb_vectors`, agents, humans, synth, AI selection, `analyze_ai`, pooled) | no | **OK**, 85 s. All 6 raw hashes OK. All committed CSV/JSON/MD outputs byte-identical, except `ai_report.md` (path, plus 354→355 requests). PDFs differ only in metadata (same size) |
| regenerated `exp/data/fb_vectors.txt` (gitignored) | regenerated | SHA-256 **identical** to the author's local copy (`ce40a11f…`) |
| `lean/check_vectors.sh` | `fb_vectors.txt` (regenerable) | **vectors=5459241 mismatches=0** (25 s) |
| `exp/v2/run_v2.sh` without download | Kaggle raw | **FAILED**: `FileNotFoundError raw_kaggle/wordle_games.csv` (Minor 11) |
| same, after downloading the documented HF mirror (803 MB) | Kaggle raw | hash OK; WordleBot raw hashes OK; **OK**, 7 min 53 s; all `exp/v2/out` and `data` outputs byte-identical |
| `exp/v2/fig_gamma_v2.py` | no | OK (Γ₀ = 3.052 bits, matches Table 3) |
| `exp/v2/ref_agents2.py M R`, `analyze_ai2.py` | `secrets/games2.json` | **FAILED** without the secret (not regenerable from repo, M3). After copying the author's private file locally: OK, outputs identical except path and request count |
| `exp/eng/{logic,control,fluids}/make_tasks.py` | none | **secret files regenerated bit-identically** (M3) |
| `exp/eng/airfoil/calibrate.py 12` | tracked XFOIL table | OK, 21 s; secret file bit-identical; calibration numbers identical (only `sec` timings and the stale wording differ, Minor 13) |
| `exp/eng/{logic,control,fluids,airfoil}/analyze.py` | secrets (regenerated) | **OK**; all JSON/MD outputs identical |
| `exp/eng/fluids/player_conversion.py`, `exp/eng/summary_fig.py` | secrets | OK after regeneration; `summary.json` identical |
| `exp/eng/logic/difftest.py --n 100000` (Lean `circuit_eval` built in the clone) | no | **OK**, 0 mismatches; identical except `exe` path and timing |
| `paper/`: `tectonic main.tex` (author's binary) | `tectonic` binary is gitignored | OK, no undefined references |
| Not run (>30 min or would touch live services) | — | `logic/prior_table.py` (10⁹ draws, ~7 min on 8 workers; skipped to avoid overwriting the committed table), `agents.py calib`, `control/prior_sample.py` and `run_refs.sh`, `fluids/s0.py`/`validate.py`/`run_refs.sh`, `airfoil/build_table.py` (~1 h, needs XFOIL binary), and every `systemctl`/referee step. I made no POSTs to ports 8777–8784 |

Spot checks against the paper: n(trace)/2315 = 0.064795 (`ai_pooled.json`); WordleBot 3.0519 bits (`v2_forensics.json`); logic s₀ = 0.0013967 (0.0013958–0.0013975); control s₀ = 0.01488 (0.01156–0.01915); logic A 13/20, B 20/20, McNemar p = 0.0156. All agree with the text and tables.

Seeds: fixed in every script inspected:
- Wordle: 2026;
- engineering tasks: 2027 + family offset (300/400/500/600) + task index;
- Wordle v2 secrets: 2027/2028.

Seeded regeneration is deterministic (bit-identical), which is good for reproducibility and is also why M3 is a problem.

Data provenance: `exp/data/SOURCES.sha256` and `exp/v2/data/raw_wordlebot/SHA256SUMS` both verify, and the Kaggle mirror hash in `run_v2.sh` verifies.
