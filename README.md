# A Mathematical Theory of Intelligence

Code, Lean proofs, derived data and outputs for the paper *A Mathematical Theory of Intelligence*
(S. Kyriacou; `paper/main.pdf`, and the venue-policy single-author version `paper/main_submission.pdf`).

**Scope.** The paper studies a single question: how much can an agent's experience of an unknown world raise its
probability of achieving a goal? In a single decision problem (finite or standard Borel world space, one goal, a
reference prior), control Γ = log₂(s/s₀) is bounded by the revealable information R of the experience channel
(maximal leakage / log Shtarkov sum). The theory prices information, not computation. The central bound is a known
result of quantitative information flow; the paper collects, extends and formally verifies the results needed to
use it as a certified ceiling for evaluating agents, and applies it to Wordle (human data and one LLM) and to four
hidden-world engineering design task families.

**Status:** revised after the first round of review (reports and response in `reviews/round1/`).

## Layout
- `THEORY.md` — definitions and theorem statements (spec).
- `lean/MTI/` — Lean 4 + Mathlib formalization (`MTI/Theory.lean`, `MTI/Wordle.lean`, `MTI/Circuit.lean`, …); see `lean/REPORT.md`.
- `exp/` — Wordle, first wave: data, solvers, referee, human analyses (`RESULTS.md`, `run_all.sh`).
- `exp/v2/` — outcome-inclusive human baselines (NYT WordleBot aggregates, Kaggle cohorts), second-wave AI game sets
  (O, R, M), memorization probe (`RESULTS_v2.md`, `REFEREE2.md`); data provenance and terms in `exp/v2/DATA_ETHICS.md`.
- `exp/eng/` — hidden-world engineering design tasks (logic, control, hydraulic networks, airfoils); `ENG_SPEC.md`.
- `exp/transcripts/` — verbatim prompts, transcripts and audit of all 36 LLM subject sessions.
- `deploy/systemd/` — templates of the referee services (`%h`-relative).
- `paper/` — LaTeX sources and PDFs; `paper/NUMBERS.md` maps every number in the paper to its source file.
- `reviews/` — referee reports and the authors' response.

## Environment
```bash
# Python (exact versions used for the paper: CPython 3.11.18, see requirements.txt)
uv venv --python 3.11 .venv && uv pip sync --python .venv/bin/python requirements.txt
# Lean (toolchain leanprover/lean4:v4.38.0-rc2, Mathlib via the Lake cache; elan installs the toolchain)
cd lean/MTI && lake exe cache get && cd ../..
# LaTeX: the paper is built with tectonic (https://tectonic-typesetting.github.io), placed at ./tectonic
```
All scripts use the repository-relative interpreter `.venv/bin/python` (override with `PY=...`).

## Reproduce
```bash
# Lean 4 proofs
cd lean/MTI && lake build && lake build wordle_fb
lake env lean Axioms.lean          # #print axioms for every audited theorem (expect propext, Classical.choice, Quot.sound)
../check_vectors.sh                # 5,459,241 Wordle feedback vectors vs the verified kernel, expect mismatches=0
cd ../..
# Wordle, first wave (~2 min on 16 cores; seeds fixed). Referee: (cd exp && ../.venv/bin/python referee.py), port 8777
bash exp/run_all.sh && .venv/bin/python exp/analyze_ai.py && .venv/bin/python exp/analyze_ai_pooled.py
# Wordle, second wave: human baselines (needs the 803 MB Kaggle CSV: add --download once) and AI games (port 8778)
bash exp/v2/run_v2.sh --download && .venv/bin/python exp/v2/fig_gamma_v2.py
(cd exp/v2 && ../../.venv/bin/python ref_agents2.py M R && ../../.venv/bin/python analyze_ai2.py)
# Engineering tasks: per-family pipelines (referee restarts are opt-in: MTI_RESTART_REFEREE=1), analyses, summary
for f in logic control fluids airfoil; do (cd exp/eng/$f && sh run_all.sh); done
for f in logic control fluids airfoil; do (cd exp/eng/$f && ../../../.venv/bin/python analyze.py); done
.venv/bin/python exp/eng/fluids/player_conversion.py && .venv/bin/python exp/eng/summary_fig.py
# Engineering round-2 analyses (P2): exact hydraulics posteriors, decomposition with CIs, effort, ladders
.venv/bin/python exp/eng/fluids/decomp_exact.py && .venv/bin/python exp/eng/analyze_r2.py && .venv/bin/python exp/eng/effort_r2.py
.venv/bin/python exp/eng/ladders_r2.py      # after the family ladder.py runs (see exp/eng/README.md)
(cd lean/MTI && lake build circuit_eval) && .venv/bin/python exp/eng/logic/difftest.py
# Paper: author-list version and venue-policy version
cd paper && ../tectonic main.tex && ../tectonic main_submission.tex
```
Long steps: `exp/eng/logic/prior_table.py` (10⁹ draws, ~7 min on 8 workers), `exp/eng/airfoil/build_table.py`
(~1 h; needs XFOIL, built by `exp/eng/airfoil/build_xfoil.sh` from the official source with a pinned SHA-256).
The frozen XFOIL table and all intermediate outputs are tracked, so the analyses run without these steps.

## Answer keys and fresh tests
The answer keys of every task set used in the paper are **published** (`exp/eng/*/secrets/tasks.json`,
`exp/v2/secrets/games2.json`): they are regenerable bit-for-bit from the public seeded generators, so withholding
them protected nothing. These task sets are therefore public and no longer fresh tests. For future evaluations of the engineering benchmark
use the commit-reveal protocol of `exp/eng/fresh_set.py` (round 2; supersedes `commit_seed.py`), which binds the
generator version (git commit), the seed and the answer key, writes everything private to git-ignored
`exp/eng/<family>/secrets/private/<tag>/`, and needs no edits to tracked files:
```bash
python exp/eng/fresh_set.py commit   --family airfoil --tag 2027a   # on a clean checkout; publish the printed line
python exp/eng/fresh_set.py generate --family airfoil --tag 2027a   # only after publishing; prints the key hash
python exp/eng/fresh_set.py reveal   --family airfoil --tag 2027a   # after the evaluation
python exp/eng/fresh_set.py verify   --family airfoil --tag 2027a --git-commit G --seed S --commitment C --tasks-sha256 H
```
Referees accept `--port/--log/--tasks/--tokens/--rules-version` (or `MTI_*` environment variables); with a token
file (`exp/eng/refauth.py issue ...`) players are authenticated and budgets hold per token. Defaults reproduce the
pilot exactly. Benchmark documentation: `exp/eng/README.md`, `exp/eng/DATASHEET.md`.

## Data
- Raw third-party data are pinned by SHA-256 (`exp/data/SOURCES.sha256`, `exp/v2/data/raw_wordlebot/SHA256SUMS`).
- **NYT WordleBot**: raw JSON is not redistributed (NYT terms); only derived per-day statistics are tracked
  (`exp/v2/data/wordlebot_daily.csv`). Note: commits before the round-1 revision still contain the raw files.
- **Kaggle** "Wordle games dataset" (Ó. Calvet Sisó, CC BY-SA 4.0): not redistributed; downloaded by
  `run_v2.sh --download` from a pinned mirror (SHA-256 checked). Results are reported in aggregate only.
- See `exp/v2/DATA_ETHICS.md` and `exp/data/SOURCES.md`.
