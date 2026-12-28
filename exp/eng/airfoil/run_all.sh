#!/bin/sh
# Reproduce the AIRFOIL family end to end (all seeds fixed in the scripts).
set -e
cd "$(dirname "$0")"
PY=${PY:-../../../.venv/bin/python}   # repo-relative venv (override with PY=...)
export OMP_NUM_THREADS=1
# 0. XFOIL 6.99 is built from the official source into bin/xfoil (recipe, hash and flags: build_xfoil.sh).
[ -x bin/xfoil ] || bash build_xfoil.sh
$PY validate.py                                   # validation/validation.json, VALIDATION_TABLES.md
nice $PY build_table.py 14                        # data/xfoil_table.{jsonl,npz}  (720 XFOIL polars, resumable; ~1 h on 14 cores)
nice $PY calibrate.py 10                          # secrets/tasks.json (600), out/calibration.{json,md}  (~10 min)
# Restarting the live referee is opt-in (it would interrupt running games): MTI_RESTART_REFEREE=1 sh run_all.sh
if [ "${MTI_RESTART_REFEREE:-0}" = 1 ]; then
  systemctl --user daemon-reload
  systemctl --user enable --now mti-eng-airfoil && systemctl --user restart mti-eng-airfoil && sleep 3
  $PY test_client.py                              # plays test_greedy / test_blind over HTTP, checks vs model
  curl -s http://127.0.0.1:8784/rules > out/rules.txt
else
  echo "skipping referee restart/smoke test (set MTI_RESTART_REFEREE=1; unit template in deploy/systemd/)"
fi
$PY analyze.py                                    # out/ai_analysis.{json,md}, paper/figs/eng_airfoil_s_vs_K.{pdf,png}
$PY make_readme.py                                 # README.md
