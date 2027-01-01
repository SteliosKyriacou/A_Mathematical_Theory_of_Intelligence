#!/usr/bin/bash
# P2b review round 2: cross-fit at 256 particles per posterior (2 posteriors per game) on the balanced random
# subsample of the player games (80 games, every plant 4x) and on all 6 information-greedy reference runs per plant
# and budget (the recorded run + 5 seed runs, 240 games).  Resumable; output out/analysis/control/crossfit256.jsonl.
# usage: systemd-run --user --unit mti-p2b-cf256 --nice=19 --working-directory=$REPO /usr/bin/bash exp/p2x/control_crossfit_r2.sh
set -e
export CF_NPART=256 CF_OUT=crossfit256.jsonl NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
L=exp/p2x/out/analysis/control/crossfit256.log
NP=${NP:-8}
.venv/bin/python exp/p2x/control_crossfit.py ref $NP >> $L 2>&1
.venv/bin/python exp/p2x/control_crossfit.py players $NP 4 >> $L 2>&1
.venv/bin/python exp/p2x/control_crossfit.py refseed $NP 1,2,3,4,5 >> $L 2>&1
echo DONE >> $L
