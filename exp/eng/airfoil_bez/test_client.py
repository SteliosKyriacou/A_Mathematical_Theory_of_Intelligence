#!/usr/bin/env python3
"""End-to-end check of the live Bezier-airfoil referee (players test_e2e_*; excluded from any analysis).

  test_client.py [--url http://127.0.0.1:8800] [--restart]
Registers two players (one open, one with a token), then checks: rules text (placeholders only, no task data),
/tasks, unknown player, token auth, invalid designs not counted, experiment symbols & budget exhaustion, /simulate
closed at N = 0 and open at N = 1, single submission, /state bookkeeping, and (with --restart) state rebuilt from the
log after `systemctl --user restart mti-eng-airfoil-bez`.
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
RESULTS = []


def req(url, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"} if data else {})
    if token:
        r.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(r, timeout=600) as f:
            raw = f.read().decode()
            code = f.status
    except urllib.error.HTTPError as e:
        raw, code = e.read().decode(), e.code
    try:
        return code, json.loads(raw)
    except json.JSONDecodeError:
        return code, raw


def check(name, cond, info=""):
    RESULTS.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if info and not cond else ""), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8800")
    ap.add_argument("--restart", action="store_true")
    a = ap.parse_args()
    U = a.url
    ts = time.strftime("%Y%m%d%H%M%S")
    p1, p2 = f"test_e2e_{ts}", f"test_e2e_tok_{ts}"
    subprocess.run([PY, os.path.join(HERE, "players.py"), "add", "--player", p1, "--K-hard", "2", "--K-medium", "2"],
                   check=True, capture_output=True)
    out = subprocess.run([PY, os.path.join(HERE, "players.py"), "add", "--player", p2, "--N", "1", "--token"],
                         check=True, capture_output=True, text=True).stdout
    tok = out.strip().split("TOKEN (shown once): ")[-1].strip()
    code, rules = req(U + "/rules")
    check("rules served", code == 200 and "EXPERIMENTS" in rules and "<c1>" in rules)
    code, h = req(U + "/health")
    check("health", code == 200 and h.get("ok"))
    code, t = req(U + "/tasks")
    tasks = [x["task"] for x in t["tasks"]]
    check("tasks listed without hidden world", code == 200 and tasks and all("world" not in x and "world_index" not in x
                                                                             for x in t["tasks"]))
    hard = [x for x in t["tasks"] if x["tier"] == "hard"][0]["task"]
    des = {"c1": 0.04, "c2": 0.035, "c3": 0.015, "r_le": 0.012, "b2": 0.06, "b3": 0.065, "b4": 0.045, "te": 0.001,
           "alpha": 2.5}
    code, r = req(U + "/experiment", {"task": hard, "player": "nobody", **des, "quantity": "cl"})
    check("unknown player refused", code == 403)
    code, r = req(U + "/experiment", {"task": hard, "player": p2, **des, "quantity": "cl"})
    check("token required", code == 401)
    code, r = req(U + "/experiment", {"task": hard, "player": p1, **dict(des, alpha=20), "quantity": "cl"})
    check("out-of-bounds design rejected, not counted", r.get("valid") is False and r.get("counted") is False)
    code, r = req(U + "/experiment", {"task": hard, "player": p1, **dict(des, b2=0.005, b3=0.005, b4=0.005),
                                      "quantity": "cl"})
    check("too-thin design rejected", r.get("valid") is False)
    code, r = req(U + "/experiment", {"task": hard, "player": p1, **des, "quantity": "lift"})
    check("bad quantity rejected", r.get("valid") is False)
    t0 = time.time()
    code, r = req(U + "/experiment", {"task": hard, "player": p1, **des, "quantity": "cl"})
    check("experiment 1 counted, symbol in alphabet", r.get("counted") and (r.get("symbol") in list(range(4)) + ["NC"]),
          str(r))
    print("   experiment wall", round(time.time() - t0, 2), "s", r.get("symbol"), r.get("bin"))
    code, r = req(U + "/experiment", {"task": hard, "player": p1, **des, "quantity": "cd"})
    check("experiment 2 counted", r.get("counted") and r.get("K_left") == 0, str(r))
    code, r = req(U + "/experiment", {"task": hard, "player": p1, **des, "quantity": "cm"})
    check("budget exhausted", r.get("counted") is False and "exhausted" in r.get("message", ""))
    code, r = req(U + "/simulate", {"task": hard, "player": p1, **des, "re": 1e6, "ncrit": 9, "mach": 0})
    check("simulate closed at N=0", r.get("counted") is False)
    code, r = req(U + "/simulate", {"task": hard, "player": p2, **des, "re": 1e6, "ncrit": 9, "mach": 0}, token=tok)
    check("simulate at N=1 returns coefficients", r.get("counted") and "cl" in r, str(r))
    code, r = req(U + "/simulate", {"task": hard, "player": p2, **des, "re": 1e6, "ncrit": 7, "mach": 0}, token=tok)
    check("simulate off-grid flow rejected", r.get("valid") is False)
    t0 = time.time()
    code, r = req(U + "/submit", {"task": hard, "player": p1, **des})
    check("submit graded", r.get("counted") and "success" in r and "checks" in r and "world" not in r, str(r)[:300])
    print("   submit wall", round(time.time() - t0, 2), "s", r.get("success"), r.get("checks"))
    code, r = req(U + "/submit", {"task": hard, "player": p1, **des})
    check("second submit refused", r.get("counted") is False)
    code, r = req(U + "/experiment", {"task": hard, "player": p1, **des, "quantity": "cl"})
    check("no experiment after submit", r.get("counted") is False)
    code, st = req(U + f"/state?player={p1}&task={hard}")
    check("state bookkeeping", len(st["experiments"]) == 2 and st["submission"] is not None and st["left"]["K"] == 0)
    if a.restart:
        subprocess.run(["systemctl", "--user", "restart", "mti-eng-airfoil-bez"], check=True)
        for _ in range(60):
            time.sleep(1)
            try:
                if req(U + "/health")[0] == 200:
                    break
            except Exception:
                pass
        code, st2 = req(U + f"/state?player={p1}&task={hard}")
        check("state rebuilt after restart", st2.get("experiments") == st["experiments"] and
              st2.get("submission") == st["submission"])
    n = sum(ok for _, ok in RESULTS)
    print(f"{n}/{len(RESULTS)} PASS")
    return 0 if n == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
