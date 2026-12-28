"""Smoke test of the logic referee: python test_referee_client.py [URL]  (uses player ids 'test-*')."""
import json
import sys
import time
import urllib.error
import urllib.request

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8781"


def call(path, body=None):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            d = r.read().decode()
            code = r.status
    except urllib.error.HTTPError as e:
        d, code = e.read().decode(), e.code
    try:
        return code, json.loads(d)
    except Exception:  # noqa: BLE001
        return code, d


ok = True


def check(cond, msg):
    global ok
    print(("PASS " if cond else "FAIL ") + msg)
    ok &= bool(cond)


code, h = call("/health")
check(code == 200 and h["ok"], f"health {h}")
code, rules = call("/rules")
check(code == 200 and "NETLIST" in rules and "PRIOR" in rules, "rules text")
code, t = call("/tasks")
task = t["tasks"][0]
P = f"test-smoke-{int(time.time())}"
code, r = call("/query", {"task": task, "player": P, "x": "01"})
check(code == 400, "malformed x rejected")
code, r = call("/query", {"task": "nope", "player": P, "x": "000000"})
check(code == 400, "bad task rejected")
code, r0 = call("/query", {"task": task, "player": P, "x": "000000"})
check(code == 200 and r0["queries_used"] == 1 and r0["y"] in (0, 1), f"query {r0}")
code, r1 = call("/query", {"task": task, "player": P, "x": "000000"})
check(r1["repeat"] and r1["queries_used"] == 1, "repeat query free")
code, r = call("/submit", {"task": task, "player": P, "netlist": {"gates": [["AND", "x0", "g1"]]}})
check(code == 400 and not r["valid"], f"forward operand rejected: {r.get('error')}")
code, r = call("/submit", {"task": task, "player": P, "netlist": {"gates": [["NOT", "x0"]] * 9}})
check(code == 400 and "budget" in r["error"], "gate budget enforced")
code, r = call("/submit", {"task": task, "player": P, "netlist": {"gates": [["XOR", "x0", "x1"], ["NOT", "g1"]],
                                                                   "output": "g2"}})
check(code == 200 and r["valid"] and "reveal" in r, f"valid submission graded: success={r.get('success')} "
      f"mismatch={r.get('mismatching_rows')}")
code, r = call("/submit", {"task": task, "player": P, "netlist": {"gates": [["NOT", "x0"]]}})
check(code == 409, "second submission refused")
code, r = call("/query", {"task": task, "player": P, "x": "111111"})
check(code == 409, "query after submit refused")
code, s = call(f"/state?player={P}&task={task}")
check(s["submitted"] and s["queries_used"] == 1 and "reveal" in s, "state")
# a correct submission from the revealed circuit on a second task
task2 = t["tasks"][1]
code, s2 = call(f"/state?player={P}&task={task2}")
check("reveal" not in s2, "no reveal before submission")
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
