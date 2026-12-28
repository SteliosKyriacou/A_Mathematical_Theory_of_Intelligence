"""End-to-end check of the live referee: plays the decision-greedy reference agent (K = 6) and the blind design
over HTTP as players test_greedy / test_blind, and checks that every response matches the offline world model
(observation codes, success) and the calibration's instance predictions. Usage: test_client.py [tasks...]"""
import json
import os
import sys
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import ACMD, OBS_FIELDS, SHAPES, K_BUDGET, quantize  # noqa: E402
import world as W  # noqa: E402

URL = "http://127.0.0.1:" + os.environ.get("AIRFOIL_PORT", "8784")


def post(path, body):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())


def design_body(task, player, d):
    s, a = divmod(int(d), len(ACMD))
    m, p, t = SHAPES[s]
    return {"task": task, "player": player, "m": m, "p": p, "t": t, "alpha_cmd": float(ACMD[a])}


def obs_code_from_response(r, d, A):
    """Find the code by matching the quantized tuple against the model for design d over all worlds."""
    if not r["converged"]:
        return 0
    for th in range(W.NTH):
        q = quantize(A["VCL"][d, th], A["VCD"][d, th], A["VCM"][d, th])
        if q is not None and q == tuple(r[k] for k in OBS_FIELDS):
            return int(A["OBS"][d, th])
    raise AssertionError("response not producible by the model")


def main():
    cal = json.load(open(os.path.join(HERE, "out", "calibration.json")))
    rows = {r["task"]: r for r in cal["rows"]}
    tasks = sys.argv[1:] or sorted(rows)
    A = W.world_arrays()
    ok = True
    # invalid design is not counted
    r = post("/query", {"task": tasks[0], "player": "test_invalid", "m": 7, "p": 4, "t": 12, "alpha_cmd": 0})
    assert r["valid"] is False and r["counted"] is False, r
    for t in tasks:
        spec = rows[t]["spec"]
        S = W.success_matrix(spec, A)
        ch = W.greedy_chooser(S, A["OBS"])
        C = np.arange(W.NTH)
        tr = []
        for k in range(K_BUDGET):
            q = ch(C, k, tuple(tr))
            r = post("/query", design_body(t, "test_greedy", q))
            assert r["counted"], r
            o = obs_code_from_response(r, q, A)
            tr.append((q, o))
            C = C[A["OBS"][q, C] == o]
        d, _ = W.best_design(S, C)
        res = post("/submit", design_body(t, "test_greedy", d))
        exp = rows[t]["agents"]["K6"]["decision_greedy"]["instance_success"]
        th = rows[t]["hidden"]["theta_index"]
        match = (res["success"] == bool(S[d, th]) == exp)
        ok &= match
        bd = rows[t]["blind_design"]
        rb = post("/submit", {"task": t, "player": "test_blind", "m": bd["m"], "p": bd["p"], "t": bd["t"],
                              "alpha_cmd": bd["alpha_cmd"]})
        mb = rb["success"] == rows[t]["blind_success_on_instance"]
        ok &= mb
        print(f"{t}: greedy success={res['success']} (calib {exp}) |C|={len(C)}  blind success={rb['success']} "
              f"(calib {rows[t]['blind_success_on_instance']})  {'OK' if match and mb else 'MISMATCH'}", flush=True)
    # double submission refused
    r = post("/submit", design_body(tasks[0], "test_greedy", 0))
    assert r["counted"] is False
    print("ALL OK" if ok else "MISMATCHES FOUND")


if __name__ == "__main__":
    main()
