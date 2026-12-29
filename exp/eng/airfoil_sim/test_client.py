#!/usr/bin/env python3
"""End-to-end check of a running airfoil_sim referee (players test_*; registered here in the referee's registry).

  test_client.py [URL=http://127.0.0.1:8796]
Checks: rules/tasks served without secrets; unknown player refused; budget enforcement (N fine, coarse, none);
values returned equal the frozen tables; submission graded like the offline success test; resubmission refused;
log records carry CPU accounting.  Uses tasks as01-as03 with fresh test_e2e_<time> player ids.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import asim as C  # noqa: E402

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8796"
PY = sys.executable


def get(path):
    try:
        with urllib.request.urlopen(URL + path, timeout=120) as r:
            body = r.read().decode()
            return r.status, (json.loads(body) if body.startswith("{") else body)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


def post(path, body):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


def main():
    ok = True

    def check(cond, msg):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + msg)
        ok &= bool(cond)

    st, rules = get("/rules")
    check(st == 200 and "SIMULATOR CALLS" in rules and "secret" not in rules.lower() and "cd_star" not in rules, "rules served, neutral")
    st, tasks = get("/tasks")
    check(st == 200 and all("cd_star" not in t and "successful_designs" not in json.dumps(t) for t in tasks["tasks"]), "tasks without secrets")
    tag = time.strftime("%H%M%S")
    pA, pC, pM = f"test_e2e_{tag}_n0", f"test_e2e_{tag}_n2", f"test_e2e_{tag}_mf"
    reg = os.environ.get("MTI_PLAYERS", os.path.join(HERE, "secrets", "players.json"))
    for p, n, nc in ((pA, 0, 0), (pC, 2, 0), (pM, 1, 3)):
        subprocess.run([PY, os.path.join(HERE, "players.py"), "add", "--file", reg, "--player", p, "--N", str(n),
                        "--N-coarse", str(nc)], check=True, capture_output=True)
    st, r = post("/simulate", {"task": "as01", "player": "nobody_x", "m": 2, "p": 4, "t": 12, "alpha": 2})
    check(st == 403, "unknown player refused")
    st, r = post("/simulate", {"task": "as01", "player": pA, "m": 2, "p": 4, "t": 12, "alpha": 2})
    check(r.get("counted") is False and "no budget" in r.get("message", ""), "N=0 player cannot simulate")
    T = C.tables()
    spec = {t["task"]: t for t in tasks["tasks"]}["as01"]
    fi = C.FLOWS.index((spec["re"], spec["ncrit"]))
    for k, (m, p, t, a) in enumerate([(2, 4, 12, 2.0), (2, 4, 12, 2.0), (1, 2, 10, 3.0)]):
        st, r = post("/simulate", {"task": "as01", "player": pC, "m": m, "p": p, "t": t, "alpha": a})
        if k < 2:
            si, ai = C.SHAPE_INDEX[(m, p, t)], int(np.where(C.ALPHA == a)[0][0])
            ref = [T["fine"][q][si, fi, ai] for q in range(3)]
            check(r.get("counted") and np.allclose([r["cl"], r["cd"], r["cm"]], ref, atol=1e-12), f"fine call {k + 1} = table {ref}")
        else:
            check(r.get("counted") is False and "exhausted" in r.get("message", ""), "budget N=2 enforced")
    st, r = post("/simulate", {"task": "as01", "player": pC, "m": 2, "p": 4, "t": 12, "alpha": 2, "fidelity": "coarse"})
    check(r.get("counted") is False, "coarse refused when N_coarse=0")
    st, r = post("/simulate", {"task": "as01", "player": pM, "m": 2, "p": 4, "t": 12, "alpha": 2, "fidelity": "coarse"})
    si, ai = C.SHAPE_INDEX[(2, 4, 12)], int(np.where(C.ALPHA == 2.0)[0][0])
    check(r.get("counted") and abs(r["cd"] - T["coarse"][1][si, fi, ai]) < 1e-12, "coarse call = coarse table")
    st, r = post("/simulate", {"task": "as01", "player": pC, "m": 2, "p": 5, "t": 12, "alpha": 2})
    check(r.get("valid") is False and r.get("counted") is False, "invalid design rejected, not counted")
    # submissions: an optimal design (from the key) and a poor one
    key = json.load(open(os.environ.get("MTI_TASKS", os.path.join(C.SECRETS, "tasks.json"))))["tasks"]
    good = key["as01"]["successful_designs"][0]
    st, r = post("/submit", {"task": "as01", "player": pC, **{k: good[k] for k in ("m", "p", "t", "alpha")}})
    check(r.get("success") is True and "cl" not in r, f"optimal design succeeds (feedback withheld): {r.get('checks')}")
    st, r = post("/submit", {"task": "as01", "player": pC, "m": 0, "p": 0, "t": 18, "alpha": 0})
    check(r.get("counted") is False, "second submission refused")
    st, r = post("/submit", {"task": "as02", "player": pA, "m": 0, "p": 0, "t": 18, "alpha": 0})
    check(r.get("success") is False, "poor design fails")
    st, s = get(f"/state?player={pC}&task=as01")
    check(st == 200 and s["left"]["N"] == 0 and len(s["fine_calls"]) == 2, "state consistent")
    st, b = get(f"/budget?player={pM}")
    check(b["per_task"]["as01"] == {"N": 1, "N_coarse": 3, "K_exp": 0}, "budget endpoint")
    st, h = get("/health")
    log = os.environ.get("MTI_LOG", os.path.join(HERE, "data", "referee_log.jsonl"))
    recs = [json.loads(x) for x in open(log) if pC in x]
    check(all("cpu_s" in x and "polar_cpu_s" in x for x in recs if x.get("counted")), "log carries CPU accounting")
    print("ALL PASS" if ok else "SOME FAILED", "backend", h.get("backend"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
