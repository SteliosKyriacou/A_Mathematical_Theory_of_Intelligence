#!/usr/bin/bash
# Generate the pilot items (public seed; never evaluation items) for every pilot cell.  One family per process.
cd "$(dirname "$0")"
PY=/home/stelios/repos/mti/.venv/bin/python
gen() { nice -n 19 $PY items.py pilot --family "$1" --cfg "$2" --n "${3:-3}"; }
( gen bs acq; gen bs interp_noisy; gen bs interp_exact; gen bs dec_pair; gen bs dec_single ) &
( gen lg knowledge; gen lg acq; gen lg dec; gen lg full ) &
( gen lgn interp; gen lgn full ) &
( gen af knowledge; gen af dec_k4; gen af dec_k0; gen af full ) &
( gen ct knowledge; gen ct dec ) &
( gen hy knowledge; gen hy acq; gen hy interp; gen hy dec; gen hy full ) &
wait
echo ALL DONE
