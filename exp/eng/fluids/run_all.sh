#!/bin/bash
# Full reproducible pipeline for the FLUIDS family (seeds fixed inside each script).
set -e
cd "$(dirname "$0")"
PY=${PY:-../../../.venv/bin/python}   # repo-relative venv (override with PY=...)
mkdir -p logs data out
NUMBA_NUM_THREADS=2 $PY validate.py      > logs/validate.log 2>&1      # solver validation vs EPANET 2.2 -> out/VALIDATION.md
NUMBA_NUM_THREADS=14 $PY s0.py           > logs/s0.log 2>&1            # blind value s0 -> out/s0.json
$PY make_tasks.py                                                       # secrets/tasks.json (fn01..fn20)
$PY make_tasks.py calib 40                                              # data/calib_instances.json
NSH=5 ./run_refs.sh                                                     # reference agents -> data/refs.jsonl
$PY analyze.py                                                          # out/analysis.json, out/ANALYSIS.md
$PY build_readme.py                                                     # README.md
# referee: systemctl --user restart mti-eng-fluids ; then: $PY test_client.py http://127.0.0.1:8783 test_<new id>
