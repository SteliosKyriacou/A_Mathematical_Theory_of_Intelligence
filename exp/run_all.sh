#!/usr/bin/env bash
# Reproduce the full MTI experimental pipeline. Seeds are fixed in every script (2026 unless noted).
# Usage: bash exp/run_all.sh [--download]   (run from anywhere)
set -euo pipefail
cd "$(dirname "$0")"
PY=../.venv/bin/python

if [[ "${1:-}" == "--download" ]]; then
  mkdir -p data/raw
  curl -sL -o data/raw/answers_cfreshman.txt https://gist.githubusercontent.com/cfreshman/a03ef2cba789d8cf00c08f767e0fad7b/raw/wordle-answers-alphabetical.txt
  curl -sL -o data/raw/allowed_cfreshman.txt https://gist.githubusercontent.com/cfreshman/cdcdf777450c5b5301e439061d29694c/raw/wordle-allowed-guesses.txt
  curl -sL -o data/raw/mcm_bowenXuu.xlsx https://github.com/bowenXuu/2023_MCM-ICM_Thesis/raw/master/problem/Problem_C_Data_Wordle.xlsx
  curl -sL -o data/raw/mcm_donaldlin30.xlsx https://github.com/donaldlin30/Wordle-Predictor/raw/main/Problem_C_Data_Wordle.xlsx
  curl -sL -A "Mozilla/5.0" -o data/raw/wordle_today_2022.html https://wordle.today/answers/2022
  curl -sL -A "Mozilla/5.0" -o data/raw/fiveforks.html https://www.fiveforks.com/wordle/
  echo "NOTE: the two HTML archives are live pages; their hashes will differ from SOURCES.md, only the parsed 2022 answers matter."
fi
sha256sum -c data/SOURCES.sha256 || echo "WARNING: raw file hashes differ from recorded ones"

$PY prep_data.py            # 1. word lists + cleaned MCM data   -> data/answers.txt allowed.txt human_mcm.csv
$PY make_fb_vectors.py      # 2. feedback test vectors (two impls cross-checked) -> data/fb_vectors.txt
$PY agents.py               # 3. Bayes / consistent-random / blind agents -> out/agent_metrics*.csv, histories_*.jsonl
$PY humans.py               # 4. human analysis + forensics + figures
$PY synth.py                # 5. synthetic theorem checks (100k random environments)
$PY select_ai_games.py      # 6a. 40 secret games (deterministic, seed 2026) -> data/ai_game_secrets.json
# 6b. referee (persistent user service):  systemctl --user enable --now mti-referee
#     test:  $PY test_referee_client.py   (player ids test_*; excluded from analysis by default)
$PY analyze_ai.py           # 7. AI-game analysis (real players only); add --include-test for test players
$PY analyze_ai_pooled.py    # 8. pooled AI statistics, bootstrap CIs -> out/ai_pooled.json, paper/figs/ai_pooled.*

# 9. v2: unbiased human baselines (NYT WordleBot aggregates, Kaggle tweet cohorts); see v2/RESULTS_v2.md
bash v2/run_v2.sh
