#!/bin/sh
# Full reproducible pipeline for the control family (all steps seeded and resumable).
#   1. hidden instances (official c01..c20 -> secrets/, calibration k001.. -> data/)
#   2. large prior sample (24 x 500 plants; reference-grid settling matrix) -> data/prior/
#   3. blind value s0 (A/B split, held-out estimate + Wilson CI) -> out/s0.json
#   4. reference agents (blind, classical, posterior agents; budget curve) -> out/ref_runs.jsonl
#   5. analysis (reference + AI players from data/referee_log.jsonl; test* excluded) -> out/analysis.{json,md}, paper/figs/eng_control_*
# The referee itself runs as systemd --user unit mti-eng-control (127.0.0.1:8782):
#   (template: deploy/systemd/mti-eng-control.service) systemctl --user enable --now mti-eng-control ; python test_referee_client.py test_smoke
cd "$(dirname "$0")"
PY=${PY:-../../../.venv/bin/python}   # repo-relative venv (override with PY=...)
set -e
[ -f secrets/tasks.json ] || $PY make_tasks.py
$PY prior_sample.py 24 500
[ -f out/s0.json ] || $PY s0.py
$PY agents.py official blind 0 1
$PY agents.py calib blind 0 1
sh run_refs.sh
$PY analyze.py
