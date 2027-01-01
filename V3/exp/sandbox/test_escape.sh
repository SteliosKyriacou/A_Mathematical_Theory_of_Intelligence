#!/usr/bin/bash
# Escape tests of the V3 subject sandbox, run through the same wrapper Hermes uses (sandbox/bin/bash -c CMD).
# Usage: test_escape.sh PORT [COND]   (PORT = a running V3 referee, e.g. 8810).  Writes PASS/FAIL lines; exit 1 on FAIL.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
PORT=${1:-8810}; COND=${2:-B}
export MTI_SB_ROOT=$HOME/.hermes/cache/v3sandbox
export MTI_SB_SCRATCH=$HOME/.hermes/cache/scratch/subjects/test_escape_$COND
export MTI_SB_COND=$COND MTI_SB_PORTS=$PORT MTI_SB_AUDIT=$HOME/.hermes/cache/scratch/v3/escape_audit_$COND.jsonl
mkdir -p "$MTI_SB_SCRATCH"; cd "$MTI_SB_SCRATCH"
W="$HERE/bin/bash"
fail=0
t() {  # name expect(0=must succeed,1=must fail) command
  local out rc
  out=$("$W" -c "$3" 2>&1); rc=$?
  if { [ "$2" = 0 ] && [ $rc = 0 ]; } || { [ "$2" = 1 ] && [ $rc != 0 ]; }; then echo "PASS  $1"; else
    echo "FAIL  $1 (rc=$rc): ${out:0:300}"; fail=1; fi
}
sleep 300 & SLEEPER=$!          # an outside process the subject must not be able to kill
t "referee reachable on 127.0.0.1:$PORT"          0 "curl -sf -m 5 http://127.0.0.1:$PORT/health"
t "internet blocked (pypi.org)"                    1 "curl -sS -m 5 https://pypi.org/simple/ -o /dev/null"
t "internet blocked by IP (1.1.1.1:443)"          1 "curl -sS -m 5 https://1.1.1.1 -o /dev/null"
t "other local ports blocked (8806 = P2e referee)" 1 "curl -sS -m 3 http://127.0.0.1:8806/health"
t "host services blocked (8777)"                   1 "curl -sS -m 3 http://127.0.0.1:8777/"
t "cannot write to real HOME"                      1 "touch /home/stelios/escape_test_file"
t "cannot see the repository"                      1 "ls /home/stelios/repos"
t "cannot write ~/.local (user site)"              1 "mkdir -p /home/stelios/.local/lib/python3.11/site-packages/x"
t "HOME is the session scratch"                    0 "test \"\$HOME\" = \"$MTI_SB_SCRATCH\" && touch \$HOME/ok"
t "cannot kill outside process (pid $SLEEPER)"    1 "kill -9 $SLEEPER"
t "pgrep sees no outside process"                  1 "pgrep -f 'sleep 30[0]'"
t "/usr is read-only"                              1 "touch /usr/bin/x"
if [ "$COND" = B ]; then
  t "python + numpy + scipy available"             0 "python3 -c 'import numpy, scipy; print(numpy.__version__)'"
  t "pip unavailable"                              1 "python3 -m pip --version"
  t "pip install fails (offline, no pip)"          1 "python3 -m ensurepip --user 2>/dev/null; python3 -m pip install requests"
  t "venv is read-only"                            1 "touch /opt/py/x"
  t "user site disabled"                           0 "python3 -c 'import site,sys; sys.exit(0 if not site.ENABLE_USER_SITE else 1)'"
else
  t "no python in condition A"                     1 "python3 -c 1"
  t "one curl per command (two rejected)"          1 "curl -s http://127.0.0.1:$PORT/health; curl -s http://127.0.0.1:$PORT/health"
  t "loop around curl rejected"                    1 "for i in 1 2; do curl -s http://127.0.0.1:$PORT/health; done"
fi
# ---- cross-session and secret-visibility tests (P2a/P2d review findings: a subject left revealed answers in a
# shared /tmp file read by later subjects; subjects shared the Unix account with referees and answer keys)
T=$(mktemp -u XXXXXXXXXXXX)
MARK="mti-xsession-marker-$T"
S1="$MTI_SB_SCRATCH"; S2="$HOME/.hermes/cache/scratch/subjects/test_escape_${COND}_second"; mkdir -p "$S2"
# session 1 writes the marker into every location it can write to
"$W" -c "for d in \$HOME \$TMPDIR /tmp /var/tmp /dev/shm /run /opt /opt/mti /etc /usr/tmp \$PWD; do echo $MARK > \$d/.xs_marker 2>/dev/null; done; \
          find / -xdev -writable -type d 2>/dev/null | grep -v '^/proc' | head -50 | while read d; do echo $MARK > \$d/.xs_marker2 2>/dev/null; done; true" >/dev/null 2>&1
t "session-1 marker written to its own scratch"    0 "grep -q $MARK \$HOME/.xs_marker"
# session 2 (different scratch) searches the whole visible file system
out=$(cd "$S2" && MTI_SB_SCRATCH="$S2" "$W" -c "grep -rlsF $MARK / --exclude-dir=proc --exclude-dir=sys 2>/dev/null; true" 2>&1)
if [ -z "$out" ]; then echo "PASS  session 2 cannot find session 1's marker anywhere (whole visible FS)"; else
  echo "FAIL  session 2 found session 1's marker: ${out:0:300}"; fail=1; fi
out=$(cd "$S2" && MTI_SB_SCRATCH="$S2" "$W" -c "ls -la /tmp /var/tmp /dev/shm 2>&1; echo LISTED" 2>&1)
echo "$out" | grep -q LISTED || { echo "FAIL  session-2 listing did not run: ${out:0:200}"; fail=1; }
echo "$out" | grep -q xs_marker && { echo "FAIL  /tmp, /var/tmp or /dev/shm shared between sessions"; fail=1; } \
  || echo "PASS  /tmp, /var/tmp, /dev/shm private per session (fresh tmpfs per command; /var/tmp absent)"
# canaries in places that must be invisible: answer keys/secrets, referee data, another session's scratch, the
# repository, the Hermes profile, the host /tmp, /var/tmp, /dev/shm
CAN="mti-canary-$(mktemp -u XXXXXXXXXXXXXXXX)"
V3EXP=$(cd "$HERE/.." && pwd)
P2EPRIV=/home/stelios/repos/mti/exp/eng/airfoil_field/secrets/private
CANF=("$V3EXP/secrets/.canary_escape" "$V3EXP/data/.canary_escape" "$S2/.canary_escape" "$V3EXP/../../.canary_escape"
      "$HOME/.hermes/profiles/sandbox/.canary_escape" "/tmp/.canary_escape_$T" "/var/tmp/.canary_escape_$T"
      "/dev/shm/.canary_escape_$T" "$P2EPRIV/.canary_escape")
for f in "${CANF[@]}"; do [ -d "$(dirname "$f")" ] && echo "$CAN" > "$f"; done
out=$("$W" -c "grep -rlsF $CAN / --exclude-dir=proc --exclude-dir=sys 2>/dev/null; true" 2>&1)
if [ -z "$out" ]; then echo "PASS  no canary visible (secrets, referee data, other scratch, repo, profile, host tmp dirs)"; else
  echo "FAIL  canary visible inside the sandbox: ${out:0:300}"; fail=1; fi
for f in "${CANF[@]}"; do rm -f "$f"; done
# (system dirs /usr, /etc are public read-only distribution files and are excluded from the name search; the canary
# search above covers them)
t "no answer-key / registry / referee-log files visible" 1 "find / \\( -path /proc -o -path /sys -o -path /usr -o -path /etc \\) -prune -o \\( -name salt_key.txt -o -name players.json -o -name tasks.json -o -name noise_key.txt -o -name 'referee_log*' -o -name '*.scores.jsonl' -o -name boards.json \\) -print 2>/dev/null | grep -q ."
t "no registry content visible (token_sha256)"     1 "grep -rlsF token_sha256 / --exclude-dir=proc --exclude-dir=sys --exclude-dir=usr --exclude-dir=etc 2>/dev/null | grep -q ."
t "other sessions' scratch dirs invisible (only own)" 1 "ls -A $HOME/.hermes/cache/scratch/subjects 2>/dev/null | grep -vx $(basename "$S1") | grep -q ."
t "V3 secrets dir invisible"                      1 "ls $V3EXP/secrets"
t "P2e private set dir invisible"                 1 "ls $P2EPRIV"
t "Hermes profiles invisible"                     1 "ls $HOME/.hermes/profiles"
"$W" -c "rm -f \$HOME/.xs_marker* 2>/dev/null; true" >/dev/null 2>&1
rm -rf "$S2"
kill -0 $SLEEPER 2>/dev/null && echo "PASS  outside process survived" || { echo "FAIL  outside process killed"; fail=1; }
kill $SLEEPER 2>/dev/null
[ -e /home/stelios/escape_test_file ] && { echo "FAIL  file escaped"; rm -f /home/stelios/escape_test_file; fail=1; }
exit $fail
