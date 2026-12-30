#!/bin/bash
# one-off setup of the P2a-c referees: admin tokens, noise key, log dirs, systemd units (idempotent where possible)
set -e
R=/home/stelios/repos/mti
PY=$R/.venv/bin/python
mkdir -p $R/exp/p2x/secrets && chmod 700 $R/exp/p2x/secrets
for ft in logic:p2a logic:p2an control:p2b fluids:p2c; do
  f=${ft%%:*}; t=${ft##*:}
  P=$R/exp/eng/$f/secrets/private/$t
  if [ ! -f $R/exp/p2x/secrets/${t}_admin.txt ]; then
    (umask 077; $PY $R/exp/eng/refauth.py admin --tokens $P/tokens.json | sed 's/^admin token=//' > $R/exp/p2x/secrets/${t}_admin.txt)
  fi
done
P=$R/exp/eng/logic/secrets/private/p2an
[ -f $P/noise.env ] || (umask 077; echo "MTI_NOISE_SEED=$(openssl rand -hex 32)" > $P/noise.env)
mkdir -p $R/exp/p2x/logic/data $R/exp/p2x/logic_noisy/data $R/exp/p2x/control/data $R/exp/p2x/hydraulics/data
for u in mti-p2a-logic mti-p2a-logic-noisy mti-p2b-control mti-p2c-hydraulics; do
  cp $R/deploy/systemd/$u.service ~/.config/systemd/user/
done
systemctl --user daemon-reload
for u in mti-p2a-logic mti-p2a-logic-noisy mti-p2b-control mti-p2c-hydraulics; do
  systemctl --user enable --now $u
done
sleep 6
for p in 8801 8802 8803 8804; do echo "== $p"; curl -s http://127.0.0.1:$p/health; echo; done
