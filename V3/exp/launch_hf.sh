#!/usr/bin/env bash
# HF full-task launch step (run ONCE, right before the first HF evaluation session; REMAINING.md item 7).
# Installs the prepared drop-in for the P2e evaluation referee (8806), restarts it (its append-only log
# secrets/private/p2e2/referee_log.jsonl is preserved; state is rebuilt from it) and verifies /health.
#   ./launch_hf.sh            dry run: shows what would change, checks nothing is running on 8806 for subjects
#   ./launch_hf.sh --apply    install + restart + verify
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
SRC="$REPO/deploy/systemd/mti-eng-airfoil-field.service.d/belief.conf"
DST="$HOME/.config/systemd/user/mti-eng-airfoil-field.service.d"
P2E2_SHA_PREFIX="e3aacb8a"     # tasks_sha256 of the committed evaluation set p2e2 (exp/p2e/COMMITMENTS.md)
echo "drop-in: $SRC -> $DST/belief.conf"
cat "$SRC"
curl -s -m 10 http://127.0.0.1:8806/health; echo
if [[ "${1:-}" != "--apply" ]]; then echo "dry run (use --apply at launch)"; exit 0; fi
mkdir -p "$DST"
cp "$SRC" "$DST/belief.conf"
systemctl --user daemon-reload
systemctl --user restart mti-eng-airfoil-field
for i in $(seq 1 120); do
  H=$(curl -s -m 5 http://127.0.0.1:8806/health || true)
  [[ -n "$H" ]] && break
  sleep 1
done
echo "$H"
python3 - "$H" "$P2E2_SHA_PREFIX" <<'EOF'
import json, sys
h = json.loads(sys.argv[1]); pre = sys.argv[2]
ok = {"belief_mode": h.get("belief_mode") == "after_submit_half", "feedback": h.get("feedback") == "withhold",
      "reveal": h.get("reveal") is False, "p2e2 tasks": str(h.get("tasks_sha256", "")).startswith(pre)}
print(ok, "rules_sha256", h.get("rules_sha256"))
sys.exit(0 if all(ok.values()) else 1)
EOF
echo "8806 ready for the HF full task"
