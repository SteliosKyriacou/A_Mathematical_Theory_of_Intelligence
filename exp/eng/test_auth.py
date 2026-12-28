"""End-to-end test of the optional authenticated mode of a hidden-world referee (round-2 revision).

Start a referee on a TEST port with a token file, a scratch log and (optionally) an admin token, e.g.
  python exp/eng/refauth.py admin --tokens /tmp/tok.json            # prints ADMIN
  MTI_PORT=8795 MTI_LOG=/tmp/l.jsonl MTI_TOKENS=/tmp/tok.json python exp/eng/logic/referee.py &
then run
  python exp/eng/test_auth.py logic http://127.0.0.1:8795 ADMIN
Checks: tokens required (401), unknown tokens refused, player/token mismatch refused (403), reserved 'test*' ids
refused, tokens issued via POST /admin/issue, a per-player budget K=2 enforced, /state shows only the caller's own
history, and a second player cannot see the first player's revealed world.  Exit status 0 iff all checks pass.
"""
import json
import sys
import urllib.error
import urllib.request

FAM, URL, ADMIN = sys.argv[1], sys.argv[2].rstrip("/"), sys.argv[3]

QUERY = {"logic": [{"x": "000000"}, {"x": "100000"}, {"x": "010000"}],
         "control": [{"type": "freq", "w": 0.5}, {"type": "freq", "w": 1.0}, {"type": "step", "t": 2.0}],
         "fluids": [{"close": [], "pump_speed": 1.0, "tcv": 0, "node": "J5"},
                    {"close": [], "pump_speed": 0.9, "tcv": 0, "node": "J7"},
                    {"close": [], "pump_speed": 1.1, "tcv": 0, "node": "J3"}],
         "airfoil": [{"m": 2, "p": 4, "t": 12, "alpha_cmd": 2.0}, {"m": 2, "p": 4, "t": 12, "alpha_cmd": 4.0},
                     {"m": 0, "p": 0, "t": 12, "alpha_cmd": 3.0}]}[FAM]
DESIGN = {"logic": {"netlist": {"gates": [["AND", "x0", "x1"]], "output": "g1"}},
          "control": {"Kp": 0.5, "Ki": 0.2, "Kd": 0.0, "Tf": 0.1},
          "fluids": {"upgrades": [], "pump_speed": 1.0},
          "airfoil": {"m": 2, "p": 4, "t": 12, "alpha_cmd": 3.0}}[FAM]

FAILS = []


def call(path, body=None, token=None):
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(URL + path, data=None if body is None else json.dumps(body).encode(), headers=h)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


def check(name, cond, info=""):
    print(("ok   " if cond else "FAIL ") + name, "" if cond else info)
    if not cond:
        FAILS.append(name)


def main():
    c, h = call("/health")
    check("health reports token mode", h.get("auth") == "token", h)
    tasks = call("/tasks")[1]["tasks"]
    t0 = tasks[0] if isinstance(tasks[0], str) else tasks[0]["task"]
    c, r = call("/admin/issue", {"player": "pA", "K": 2})
    check("issue without admin token refused", c == 401, r)
    c, r = call("/admin/issue", {"player": "pA", "K": 2}, ADMIN)
    check("admin issues token", c == 200 and "token" in r, r)
    ta = r.get("token")
    c, r = call("/admin/issue", {"player": "pB"}, ADMIN)
    tb = r.get("token")
    c, r = call("/admin/issue", {"player": "test-x"}, ADMIN)
    check("reserved test* id refused", c == 409, r)
    q = {"task": t0, **QUERY[0]}
    c, r = call("/query", {**q, "player": "pA"})
    check("query without token refused (401)", c == 401, r)
    c, r = call("/query", q, "deadbeef" * 8)
    check("unknown token refused (401)", c == 401, r)
    c, r = call("/query", {**q, "player": "pB"}, ta)
    check("player/token mismatch refused (403)", c == 403, r)
    c, r = call("/query", q, ta)
    check("query with token accepted", c == 200 and r.get("valid", True) is not False, r)
    c, r = call("/query", {"task": t0, **QUERY[1]}, ta)
    check("second query accepted", c == 200 and r.get("queries_left") == 0, r)
    c, r = call("/query", {"task": t0, **QUERY[2]}, ta)
    check("per-player budget K=2 enforced", c != 200 or r.get("valid") is False, r)
    c, r = call(f"/state?task={t0}", None, ta)
    check("own /state visible", c == 200 and r.get("queries_used") == 2, r)
    c, r = call(f"/state?task={t0}&player=pA", None, tb)
    check("other player's /state refused (403)", c == 403, r)
    c, r = call(f"/state?task={t0}&player=pA")
    check("/state without token refused (401)", c == 401, r)
    c, r = call("/submit", {"task": t0, **DESIGN}, ta)
    check("submit with token accepted", c == 200 and r.get("valid", True) is not False, r)
    c, r = call(f"/state?task={t0}", None, tb)
    check("pB's /state shows pB's own (empty) history", c == 200 and r.get("queries_used") == 0
          and not r.get("submitted") and not r.get("submission"), r)
    print("ALL AUTH CHECKS PASSED" if not FAILS else f"{len(FAILS)} FAILED: {FAILS}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
