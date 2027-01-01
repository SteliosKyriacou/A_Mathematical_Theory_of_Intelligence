#!/usr/bin/bash
# Build (idempotent) the fixed subject environment for condition B and the sandbox helpers:
#   $ROOT/py        venv on the uv CPython 3.11 base, numpy 2.4.6 + scipy 1.17.1, pip REMOVED
#   $ROOT/mti-fwd   static TCP->unix forwarder (fwd.c)
#   $ROOT/inner.sh  in-sandbox launcher
#   $ROOT/MANIFEST.txt  versions + sha256 of every file (recorded in the session records)
# Then install + start the relay unit (mti-v3-relay).  Usage: setup_env.sh [ROOT]
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=${1:-$HOME/.hermes/cache/v3sandbox}
BASE=$(sed -n 's/^home = //p' /home/stelios/repos/mti/.venv/pyvenv.cfg)/python3.11
mkdir -p "$ROOT"
if [ ! -x "$ROOT/py/bin/python3" ]; then
  "$BASE" -m venv "$ROOT/py"
  "$ROOT/py/bin/python3" -m pip install -q numpy==2.4.6 scipy==1.17.1
  rm -rf "$ROOT"/py/lib/python3.11/site-packages/pip "$ROOT"/py/lib/python3.11/site-packages/pip-* "$ROOT"/py/bin/pip*
fi
gcc -O2 -static -o "$ROOT/mti-fwd" "$HERE/fwd.c" 2>/dev/null || gcc -O2 -o "$ROOT/mti-fwd" "$HERE/fwd.c"
install -m 755 "$HERE/inner.sh" "$ROOT/inner.sh"
chmod -R a-w "$ROOT/py"
{
  echo "# mti-v3 subject sandbox manifest ($(date -u +%FT%TZ))"
  "$ROOT/py/bin/python3" -c 'import sys, numpy, scipy; print("python", sys.version.split()[0], "numpy", numpy.__version__, "scipy", scipy.__version__)'
  echo "pip: $("$ROOT/py/bin/python3" -m pip --version 2>&1 | head -1 || true)"
  echo "bwrap $(bwrap --version)"
  (cd "$ROOT" && find py mti-fwd inner.sh -type f -print0 | sort -z | xargs -0 sha256sum | sha256sum | sed 's/^/tree-sha256 /')
} > "$ROOT/MANIFEST.txt"
cat "$ROOT/MANIFEST.txt"
# relay unit
mkdir -p ~/.config/systemd/user
sed "s#@V3EXP@#$(dirname "$HERE")#g" "$HERE/../../../deploy/systemd/mti-v3-relay.service" > ~/.config/systemd/user/mti-v3-relay.service
systemctl --user daemon-reload
systemctl --user enable --now mti-v3-relay.service
sleep 1; ls -la "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/mti-v3" | head -5
