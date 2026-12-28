#!/bin/bash
# Test of the release modes of the referees on TEST ports (never the live ports 8777-8794).
# For each family: (1) open mode (pilot defaults) -> the family smoke test passes and, only with COMPARE_LIVE=1,
# /rules is byte-identical to the live pilot referee's /rules (opt-in: the pilot airfoil deployment runs the pilot
# code, which appends GET requests to its tracked log); (2) rules v2 builds; (3) authenticated mode passes
# test_auth.py; (4) logic only: the noisy tier and the token budget cap pass test_noisy_logic.py.
set -u
ENG=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-$ENG/../../.venv/bin/python}
S=${SCRATCH:-${TMPDIR:-/tmp}}/reftest_$$
mkdir -p "$S"
declare -A LIVE=([logic]=8781 [control]=8782 [fluids]=8783 [airfoil]=8784)
declare -A TP=([logic]=8795 [control]=8796 [fluids]=8797 [airfoil]=8798)
RC=0
wait_up() { for i in $(seq 1 120); do curl -sf "http://127.0.0.1:$1/health" >/dev/null && return 0; sleep 1; done; return 1; }
for F in ${FAMILIES:-logic control fluids airfoil}; do
  P=${TP[$F]}
  echo "=== $F (test port $P)"
  # (1) open mode
  (cd "$ENG/$F" && MTI_PORT=$P MTI_LOG=$S/${F}_open.jsonl exec $PY referee.py > $S/${F}_open.out 2>&1) &
  PID=$!; wait_up $P || { echo "FAIL start"; cat $S/${F}_open.out; RC=1; kill $PID; continue; }
  if [ "${COMPARE_LIVE:-0}" = 1 ] && curl -sf "http://127.0.0.1:${LIVE[$F]}/rules" -o $S/${F}_live_rules.txt 2>/dev/null; then
    curl -s "http://127.0.0.1:$P/rules" | sed "s/127.0.0.1:$P/127.0.0.1:${LIVE[$F]}/g" > $S/${F}_test_rules.txt
    if cmp -s $S/${F}_live_rules.txt $S/${F}_test_rules.txt; then echo "ok   open-mode /rules identical to live referee (port ${LIVE[$F]})";
    else echo "FAIL open-mode /rules differ from live"; diff $S/${F}_live_rules.txt $S/${F}_test_rules.txt | head; RC=1; fi
  else echo "skip live comparison (set COMPARE_LIVE=1; live referee on ${LIVE[$F]})"; fi
  case $F in
    logic)   (cd "$ENG/$F" && $PY test_referee_client.py http://127.0.0.1:$P) > $S/${F}_smoke.out 2>&1 ;;
    control) (cd "$ENG/$F" && CONTROL_URL=http://127.0.0.1:$P $PY test_referee_client.py) > $S/${F}_smoke.out 2>&1 ;;
    fluids)  (cd "$ENG/$F" && $PY test_client.py http://127.0.0.1:$P test_r2_$$) > $S/${F}_smoke.out 2>&1 ;;
    airfoil) (cd "$ENG/$F" && AIRFOIL_PORT=$P $PY test_client.py) > $S/${F}_smoke.out 2>&1 ;;
  esac
  st=$?; echo "smoke test exit $st: $(tail -n1 $S/${F}_smoke.out)"; [ $st -eq 0 ] || RC=1
  kill $PID; wait $PID 2>/dev/null
  # (2) rules v2
  (cd "$ENG/$F" && MTI_PORT=$P MTI_LOG=$S/${F}_v2.jsonl MTI_RULES_VERSION=2 exec $PY referee.py > $S/${F}_v2.out 2>&1) &
  PID=$!; wait_up $P && curl -s http://127.0.0.1:$P/rules > $S/${F}_v2_rules.txt && echo "ok   rules v2 served ($(curl -s http://127.0.0.1:$P/health | $PY -c 'import json,sys; d=json.load(sys.stdin); print(d["rules_version"], d["rules_sha256"][:12])'))" || { echo "FAIL rules v2"; cat $S/${F}_v2.out; RC=1; }
  grep -c "not published anywhere\|worst-case information" $S/${F}_v2_rules.txt | sed 's/^/     stale phrases in v2: /'
  kill $PID; wait $PID 2>/dev/null
  # (3) token mode
  ADMIN=$($PY "$ENG/refauth.py" admin --tokens $S/${F}_tokens.json | sed 's/admin token=//')
  (cd "$ENG/$F" && MTI_PORT=$P MTI_LOG=$S/${F}_auth.jsonl MTI_TOKENS=$S/${F}_tokens.json exec $PY referee.py > $S/${F}_auth.out 2>&1) &
  PID=$!; wait_up $P || { echo "FAIL start auth"; cat $S/${F}_auth.out; RC=1; }
  $PY "$ENG/test_auth.py" $F http://127.0.0.1:$P $ADMIN || RC=1
  kill $PID; wait $PID 2>/dev/null
  # (4) noisy logic tier + budget cap
  if [ "$F" = logic ]; then TMPDIR=$S $PY "$ENG/test_noisy_logic.py" --port $P || RC=1; fi
done
echo "scratch: $S"
[ $RC -eq 0 ] && echo "ALL REFEREE TESTS PASSED" || echo "SOME REFEREE TESTS FAILED"
exit $RC
