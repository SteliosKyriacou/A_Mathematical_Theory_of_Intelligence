"""Smoke test of the control referee (player ids start with 'test' -> excluded from analysis)."""
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
URL = os.environ.get("CONTROL_URL", "http://127.0.0.1:8782")


def call(path, body=None):
    req = urllib.request.Request(URL + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def main():
    sys.path.insert(0, HERE)
    import plant as PL
    sec = json.load(open(os.path.join(HERE, "secrets", "tasks.json")))["tasks"]
    pid = sys.argv[1] if len(sys.argv) > 1 else "test_smoke"
    print(call("/health"))
    print(call("/query", {"task": "c01", "player": pid, "type": "freq", "w": 1000}))   # invalid
    print(call("/query", {"task": "c01", "player": pid, "type": "bogus"}))            # invalid
    c, r = call("/query", {"task": "c01", "player": pid, "type": "freq", "w": 0.5})
    print(c, r)
    assert r["measurement"] == PL.experiment(sec["c01"]["theta"], {"type": "freq", "w": 0.5})
    c, r = call("/query", {"task": "c01", "player": pid, "type": "step", "t": 3.333})
    print(c, r); assert r["query"]["t"] == 3.33 and r["queries_used"] == 2
    print(call("/submit", {"task": "c01", "player": pid, "Kp": 1, "Ki": 0, "Kd": 0, "Tf": 1}))  # invalid Ki
    c, r = call("/submit", {"task": "c01", "player": pid, **sec["c01"]["oracle_design"]})
    print(c, json.dumps(r)[:400]); assert r["success"] is True
    print(call("/submit", {"task": "c01", "player": pid, **sec["c01"]["oracle_design"]})[0])  # second -> 400
    print(call("/query", {"task": "c01", "player": pid, "type": "freq", "w": 0.5})[0])         # after submit -> 400
    for t, T in sorted(sec.items()):   # oracle design must succeed on every task
        c, r = call("/submit", {"task": t, "player": pid + "_oracle", **T["oracle_design"]})
        assert c in (200, 400)
        if c == 200:
            assert r["success"], (t, r)
    print("ok")


if __name__ == "__main__":
    main()
