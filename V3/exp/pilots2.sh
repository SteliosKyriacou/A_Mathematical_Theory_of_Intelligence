#!/usr/bin/bash
# Pilot sessions for the pre-launch additions (test* players, opus-5-5 reasoning low; PUBLIC pilot items only):
# HF probes (referee 8816), BS full games (H4) and the public-board knowledge arm (H6).
cd "$(dirname "$0")"
PY=/home/stelios/repos/mti/.venv/bin/python
p() { $PY run.py pilot --family "$1" --cfg "$2" --cond "${3:-A}" --items "${4:-2}"; }
( p hf knowledge A 2; p hf acq A 2 ) &
( p hf dec A 1; p hf interp A 1; p hf dec B 1 ) &
( p bs full_fresh A 1; p bs full_human A 1 ) &
( p bs full_fresh B 1; p bs knowledge_public A 2 ) &
wait
echo PILOTS2 DONE
