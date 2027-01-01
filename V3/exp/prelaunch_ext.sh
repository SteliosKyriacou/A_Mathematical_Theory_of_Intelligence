#!/usr/bin/bash
# Remaining Full-extension pre-launch cells (lines 26-31 of prelaunch_pending.sh), split off on 2027-01-01 when the
# HY sample-size cells were run in parallel units (mti-v3-hyss*) to launch Core earlier.  Resumable.
#   systemd-run --user --unit mti-v3-prelaunch-ext --nice=19 --working-directory=$PWD /usr/bin/bash prelaunch_ext.sh
cd "$(dirname "$0")"
PY=/home/stelios/repos/mti/.venv/bin/python
CFD=/home/stelios/.local/mamba/root/envs/cfd/bin/python
export OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=2
echo "== $(date) Full-extension families: CT, HF (slow: MC plants / live XFOIL)"
$PY analysis/sstar.py --family ct --set pilot-v3 --m 30
$PY analysis/sample_size_rule.py run --family ct --workers 2
$CFD analysis/sample_size_rule.py run --family hf --workers 3
$PY analysis/sample_size_rule.py summary
$PY analysis/pilot_summary.py
echo "== $(date) PRELAUNCH EXT DONE"
