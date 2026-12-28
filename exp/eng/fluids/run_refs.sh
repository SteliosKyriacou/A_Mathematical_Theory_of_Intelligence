#!/bin/bash
# Reference agents (offline, same simulator as the referee). Needs out/s0.json (for the blind agent),
# secrets/tasks.json and data/calib_instances.json. Resumable (data/refs.jsonl).
cd "$(dirname "$0")"
PY=../../../.venv/bin/python
export NUMBA_NUM_THREADS=${NUMBA_NUM_THREADS:-2}
NSH=${NSH:-4}
for set in official calib; do
  $PY run_refs.py blind $set 0 1 0 >> logs/refs_blind.log 2>&1
done
for set in official calib; do
  for i in $(seq 0 $((NSH-1))); do
    $PY run_refs.py greedy $set $i $NSH 0 >> logs/refs_greedy_${set}_$i.log 2>&1 &
  done
  for seed in 0 1; do
    $PY run_refs.py random $set 0 1 $seed >> logs/refs_random_${set}_$seed.log 2>&1 &
  done
  wait
done
