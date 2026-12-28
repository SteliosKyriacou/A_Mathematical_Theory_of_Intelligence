#!/bin/sh
# reference agents (resumable; results appended to out/ref_runs.jsonl)
cd "$(dirname "$0")"
PY=${PY:-../../../.venv/bin/python}   # repo-relative venv (override with PY=...)
export NUMBA_NUM_THREADS=${NUMBA_NUM_THREADS:-3}
NP=${NP:-4}
for S in official calib; do
  $PY agents.py $S zn,zn_tl,simc 10 $NP
  $PY agents.py $S sweep_post,random_post,greedy_post 10 $NP
done
# budget curve (calibration set)
for K in 2 4 6; do
  $PY agents.py calib random_post,greedy_post,sweep_post $K $NP
done
