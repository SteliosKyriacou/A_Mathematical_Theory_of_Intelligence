#!/usr/bin/bash
# Pre-launch computations that outlive an interactive session (run as a transient systemd user unit, nice 19):
#   systemd-run --user --unit mti-v3-prelaunch --nice=19 --working-directory=$PWD /usr/bin/bash prelaunch_pending.sh
# All steps are resumable (they skip finished cells / items).  Log: journalctl --user -u mti-v3-prelaunch
cd "$(dirname "$0")"
PY=/home/stelios/repos/mti/.venv/bin/python
CFD=/home/stelios/.local/mamba/root/envs/cfd/bin/python
export OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=2
echo "== $(date) sample-size rule: core families (BS, LG, LGN, AF)"
$PY analysis/sample_size_rule.py run --family bs --workers 2
$PY analysis/sample_size_rule.py run --family lg
$PY analysis/sample_size_rule.py run --family lgn
$PY analysis/sample_size_rule.py run --family af --workers 2
$PY analysis/sample_size_rule.py summary
echo "== $(date) s*_K: LGN full (MC), BS exhaustive K=2 check on 2 pilot items"
$PY analysis/sstar.py --family lgn --set pilot-v3 --m 60
$PY analysis/sstar.py --family bs --set pilot-v3 --cfgs acq --Ks 2 --exhaustive --items bs-acq-001,bs-acq-002
echo "== $(date) waiting for the HY feasibility mask (unit mti-v3-hy-feasible)"
while systemctl --user is-active -q mti-v3-hy-feasible; do sleep 300; done
echo "== $(date) HY: score the pilot sessions (./score_pilots.sh hy), s*_K, sample-size rule"
./score_pilots.sh hy
$PY analysis/sstar.py --family hy --set pilot-v3 --m 40
$PY analysis/sample_size_rule.py run --family hy --workers 2
$PY analysis/sample_size_rule.py summary
echo "== $(date) Full-extension families: CT, HF (slow: MC plants / live XFOIL)"
$PY analysis/sstar.py --family ct --set pilot-v3 --m 30
$PY analysis/sample_size_rule.py run --family ct --workers 2
$CFD analysis/sample_size_rule.py run --family hf --workers 3
$PY analysis/sample_size_rule.py summary
$PY analysis/pilot_summary.py
echo "== $(date) PRELAUNCH PENDING DONE"
