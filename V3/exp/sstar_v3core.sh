#!/usr/bin/bash
# s*_K on the v3core Battleship acquisition items (PREREG A1) + exhaustive K = 2 check on a 10 % subsample of the
# 'acq' (K = 2) items (sample: random.Random('v3core-exhaustive-10pct').sample of the 100 acq ids).  Resumable.
cd "$(dirname "$0")"
PY=/home/stelios/repos/mti/.venv/bin/python
export OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=2
echo "== $(date) s*_K BS v3core"
$PY analysis/sstar.py --family bs --set v3core
echo "== $(date) exhaustive K=2 subsample"
$PY analysis/sstar.py --family bs --set v3core --cfgs acq --exhaustive --items bs-acq-001,bs-acq-005,bs-acq-013,bs-acq-017,bs-acq-018,bs-acq-020,bs-acq-045,bs-acq-052,bs-acq-053,bs-acq-063
echo "== $(date) SSTAR V3CORE DONE"
