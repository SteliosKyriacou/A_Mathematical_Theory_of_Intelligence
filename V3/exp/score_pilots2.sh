#!/usr/bin/bash
# Score the pilot sessions of the pre-launch additions (BS full games / public arm, HF probes) + reference agents,
# then refresh PILOTS.md.  Run as a transient unit (survives the interactive session):
#   systemd-run --user --unit mti-v3-pilotscore --nice=19 --working-directory=$PWD /usr/bin/bash score_pilots2.sh
cd "$(dirname "$0")"
PY=/home/stelios/repos/mti/.venv/bin/python
CFD=/home/stelios/.local/mamba/root/envs/cfd/bin/python
export OMP_NUM_THREADS=1
$PY analysis/score.py --family bs --set pilot-v3 --players test_v3_bs_knowledge_public,test_v3_bs_full_fresh,test_v3_bs_full_fresh_B,test_v3_bs_full_human
$PY analysis/pilot_summary.py
$CFD analysis/score.py --family hf --set pilot-v3 --players test_v3_hf_knowledge,test_v3_hf_acq,test_v3_hf_interp,test_v3_hf_dec,test_v3_hf_dec_B
$PY analysis/pilot_summary.py
$PY analysis/score.py --family bs --set pilot-v3 --reference oracle,random
$CFD analysis/score.py --family hf --set pilot-v3 --reference oracle,random
$PY analysis/pilot_summary.py
echo "PILOT SCORING DONE"
