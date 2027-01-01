#!/usr/bin/bash
# Score the pilot sessions (one family per process) + reference agents on the pilot items; then summarise.
cd "$(dirname "$0")"
PY=/home/stelios/repos/mti/.venv/bin/python
for f in ${@:-bs lg lgn af ct hy}; do
  nice -n 19 $PY analysis/score.py --family $f --set pilot-v3 --reference oracle,random
done
nice -n 19 $PY analysis/pilot_summary.py
