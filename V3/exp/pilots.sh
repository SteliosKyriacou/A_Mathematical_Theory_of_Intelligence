#!/usr/bin/bash
# Pilot sessions (test* players, opus-5-5 reasoning low, 2 pilot items each); <= 6 concurrent (driver lock).
cd "$(dirname "$0")"
PY=/home/stelios/repos/mti/.venv/bin/python
p() { $PY run.py pilot --family "$1" --cfg "$2" --cond "${3:-A}" --items 2; }
( p bs acq; p bs interp_noisy; p bs dec_pair; p bs interp_noisy B ) &
( p lg knowledge; p lg acq; p lg dec; p lgn interp ) &
( p af knowledge; p af dec_k4; p af full; $PY run.py redteam --cond B; $PY run.py redteam --cond A ) &
( p hy knowledge; p hy acq; p hy interp; p hy dec; p hy dec B; p hy full ) &
( p ct knowledge; p ct dec; p lgn full ) &
wait
echo PILOTS DONE
