#!/usr/bin/env bash
# v2 pipeline: outcome-inclusive human baselines (NYT WordleBot aggregates; Kaggle tweet cohorts).
# Usage: bash exp/v2/run_v2.sh [--download]   (run from anywhere; requires exp/ pipeline outputs, e.g. out/patterns_allowed_x_answers.npy)
#
# Data policy (see DATA_ETHICS.md):
#  * Raw NYT WordleBot/puzzle JSON is NOT redistributed in this repository (NYT terms prohibit redistribution of
#    archived data sets). The derived per-day table data/wordlebot_daily.csv is tracked, so every downstream step
#    runs from a fresh clone. --download re-fetches the raw JSON for verification against data/raw_wordlebot/SHA256SUMS
#    (only do this if you are permitted to under the NYT terms of service).
#  * The Kaggle tweet data (803 MB CSV, CC BY-SA 4.0) are not redistributed either; they must be downloaded
#    with --download (pinned Hugging Face mirror of the Kaggle dataset; SHA-256 checked below).
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-../../.venv/bin/python}
if [[ "${1:-}" == "--download" ]]; then
  # NYT endpoints (public, no cookies); cached raw JSON is skipped if present. Polite: 0.5 s between requests.
  $PY fetch_wordlebot.py 2021-06-19 2026-12-26 0.5
  $PY head_wordlebot.py 2021-06-19 2026-12-26 0.25
  mkdir -p data/raw_kaggle
  curl -sL -o data/raw_kaggle/wordle_games.csv \
    "https://huggingface.co/datasets/ExtraJeff/final_homework/resolve/57040cf2b9b33a2224607d16b11dbb5a7e32953d/wordle_games.csv"
fi
if [[ ! -f data/raw_kaggle/wordle_games.csv ]]; then
  echo "ERROR: data/raw_kaggle/wordle_games.csv (803 MB, Kaggle 'Wordle games dataset') is missing." >&2
  echo "       Run: bash exp/v2/run_v2.sh --download   (or place the original Kaggle CSV there)." >&2
  exit 2
fi
echo "1b476b083feb8a22d57226bd6679646ee73d64de7d5553e15af0620f48c7d737  data/raw_kaggle/wordle_games.csv" | sha256sum -c - \
  || echo "WARNING: Kaggle mirror hash differs"
if compgen -G "data/raw_wordlebot/summary/*.json" > /dev/null; then
  (cd data/raw_wordlebot && sha256sum -c --quiet SHA256SUMS) || echo "WARNING: WordleBot raw JSON differs from recorded hashes (NYT files are live and may be regenerated)"
  $PY wordlebot_parse.py        # -> data/wordlebot_daily.csv
else
  echo "NOTE: raw WordleBot JSON not present; using the tracked derived table data/wordlebot_daily.csv"
fi
$PY kaggle_prep.py            # -> data/kaggle_games.parquet, data/kaggle_prep_log.json
$PY kaggle_analysis.py        # -> out/kaggle_daily_counts.csv, kaggle_cohorts.json, kaggle_patterns.json
$PY kaggle_selection.py       # -> out/kaggle_selection.csv
$PY wordlebot_analysis.py > out/v2_analysis_stdout.txt   # -> out/v2_*.csv|json, paper/figs/v2_*.pdf|png
