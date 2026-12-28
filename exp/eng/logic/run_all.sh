#!/bin/sh
# Reproduce the DIGITAL LOGIC family end to end (seeds fixed in the scripts).
set -e
cd "$(dirname "$0")"
PY=${PY:-../../../.venv/bin/python}   # repo-relative venv (override with PY=...)
export OMP_NUM_THREADS=1
$PY prior_table.py --raw 1000000000 --workers 8        # out/prior_table.npz, out/s0.json   (~7 min)
$PY make_tasks.py                                      # secrets/tasks.json (chmod 600)
$PY agents.py calib --n 1000 --Ks 0,4,6,8,10,12,14,16,20 --workers 8   # out/calibration.json
$PY agents.py tasks                                    # out/ref_tasks.json (20 referee tasks)
# Lean-verified evaluator + differential test (>= 1e5 circuits and 1e5 pairs)
(cd ../../../lean/MTI && PATH=$HOME/.local/mamba/root/envs/git/bin:$HOME/.elan/bin:$PATH lake build circuit_eval)
$PY difftest.py --n 100000                             # out/difftest.json
# Restarting the live referee is opt-in (it would interrupt running games): MTI_RESTART_REFEREE=1 sh run_all.sh
if [ "${MTI_RESTART_REFEREE:-0}" = 1 ]; then
  systemctl --user restart mti-eng-logic && sleep 2 && $PY test_referee_client.py
else
  echo "skipping referee restart/smoke test (set MTI_RESTART_REFEREE=1; unit template in deploy/systemd/)"
fi
$PY analyze.py                                         # out/ai_*.json/md, paper/figs/eng_logic_*
$PY make_readme.py                                    # README.md
