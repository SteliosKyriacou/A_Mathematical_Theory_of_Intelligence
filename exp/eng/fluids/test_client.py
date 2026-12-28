"""Smoke test of the FLUIDS referee through HTTP (player ids starting with 'test' are excluded from analysis).
Checks: health/rules/tasks, invalid queries rejected and not counted, readings match the offline simulator,
budget enforcement, invalid designs rejected, one submission per task, grading matches offline, /state reveal.
  python test_client.py [base_url] [player]
"""
import json
import os
import sys
import urllib.error
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import world as W  # noqa: E402

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8783"
PLAYER = sys.argv[2] if len(sys.argv) > 2 else "test_client"


def call(path, body=None):
    req = urllib.request.Request(BASE + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read().decode()
            code = r.status
    except urllib.error.HTTPError as e:
        raw, code = e.read().decode(), e.code
    try:
        return code, json.loads(raw)
    except json.JSONDecodeError:
        return code, raw


def main():
    sec = json.load(open(os.path.join(HERE, "secrets", "tasks.json")))
    task = "fn01"
    th = sec["tasks"][task]["theta_index"]
    c, h = call("/health"); assert c == 200 and h["ok"], h
    c, r = call("/rules"); assert c == 200 and "SUCCESS TEST" in r
    c, t = call("/tasks"); assert t["tasks"][0] == "fn01" and len(t["tasks"]) == 20
    K = t["K"]
    c, st = call(f"/state?player={PLAYER}&task={task}")
    if st["submitted"] or st["queries_used"]:
        print("player already used on this task; use a fresh test player id"); sys.exit(1)
    bad = [{"close": ["P99"], "pump_speed": 1.0, "tcv": 0, "node": "J1"},
           {"close": [], "pump_speed": 0.97, "tcv": 0, "node": "J1"},
           {"close": [], "pump_speed": 1.0, "tcv": 10, "node": "J1"},
           {"close": [], "pump_speed": 1.0, "tcv": 0, "node": "R1"},
           {"close": ["P1", "P2", "P3"], "pump_speed": 1.0, "tcv": 0, "node": "J1"},
           {"close": ["P13"], "pump_speed": 1.0, "tcv": 0, "node": "J1"},          # J11 disconnected
           {"close": ["P15"], "pump_speed": 0.0, "tcv": 0, "node": "J1"}]          # no source at all
    for b in bad:
        c, r = call("/query", {"task": task, "player": PLAYER, **b})
        assert c == 400 and not r["valid"], (b, r)
    c, st = call(f"/state?player={PLAYER}&task={task}"); assert st["queries_used"] == 0
    rng = np.random.default_rng(7)
    good = [{"close": [], "pump_speed": 1.0, "tcv": 0, "node": "J7"},
            {"close": ["P15"], "pump_speed": 1.1, "tcv": 0, "node": "J11"},
            {"close": [], "pump_speed": 0.0, "tcv": 3, "node": "J12"}]
    while len(good) < K:
        cl = sorted(rng.choice(W.PIPE_IDS, 1, replace=False).tolist())
        if W.connected_ok({W.PIPE_IDS.index(x) for x in cl}, True):
            good.append({"close": cl, "pump_speed": 0.9, "tcv": int(rng.integers(10)), "node": f"J{rng.integers(1, 13)}"})
    for i, g in enumerate(good):
        c, r = call("/query", {"task": task, "player": PLAYER, **g})
        assert c == 200 and r["valid"], r
        off = int(W.observe(np.array([th]), *W.parse_query(g)[:3], W.parse_query(g)[3])[0])
        assert r["reading"] == off and r["queries_used"] == i + 1, (r, off)
        print("query", g, "->", r["reading"], r["pressure_interval_m"])
    c, r = call("/query", {"task": task, "player": PLAYER, **good[0]}); assert c == 400 and r["queries_left"] == 0
    for b in [{"upgrades": [{"pipe": "P15", "diameter_mm": 350}], "pump_speed": 1.0},
              {"upgrades": [{"pipe": "P1", "diameter_mm": 200}], "pump_speed": 1.0},           # downsizing
              {"upgrades": [{"pipe": "P1", "diameter_mm": 350}, {"pipe": "P2", "diameter_mm": 350}], "pump_speed": 1.0},  # budget
              {"upgrades": [], "pump_speed": 1.234}, {"upgrades": [], "pump_speed": 1.0, "tcv": 3}]:
        c, r = call("/submit", {"task": task, "player": PLAYER, **b})
        assert c == 400 and not r["valid"], (b, r)
    design = {"upgrades": [{"pipe": "P3", "diameter_mm": 300}], "pump_speed": 1.05}
    c, r = call("/submit", {"task": task, "player": PLAYER, **design}); assert c == 200 and r["valid"], r
    ok, m = W.evaluate_design(np.array([th]), ((2, 300),), 1.05, 0)
    assert r["success"] == bool(ok[0]) and abs(r["min_pressure_m"] - m["pmin"][0]) < 1e-2
    print("submit ->", {k: r[k] for k in ("success", "min_pressure_m", "max_pressure_m", "tank_flow_lps", "criteria")})
    c, r2 = call("/submit", {"task": task, "player": PLAYER, **design}); assert c == 400
    c, st = call(f"/state?player={PLAYER}&task={task}")
    assert st["submitted"] and st["true_world"]["theta_index"] == th and st["queries_used"] == K
    print("ALL REFEREE CHECKS PASSED")


if __name__ == "__main__":
    main()
