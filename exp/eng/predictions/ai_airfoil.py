"""Airfoil AI players: truncated-posterior curve (posterior-optimal success after the first k experiments, exact
over the uniform prior on the 225 worlds, averaged over games) and plan values (the experiment sequence as a
fixed plan). Offline, from the referee log.   python ai_airfoil.py -> out/airfoil_ai.json
"""
import json
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FAM = os.path.join(os.path.dirname(HERE), "airfoil")
sys.path.insert(0, FAM)
sys.path.insert(0, HERE)
import core  # noqa: E402
import world as W  # noqa: E402

COND = {"w1": "A", "w2": "A", "w3": "B", "w4": "B"}


def main():
    A = W.world_arrays()
    sec = json.load(open(os.path.join(FAM, "secrets", "tasks.json")))["tasks"]
    games = defaultdict(list)
    subs = {}
    mism = 0
    for line in open(os.path.join(FAM, "data", "referee_log.jsonl")):
        r = json.loads(line)
        p = r.get("player")
        if p not in COND or not r.get("counted"):
            continue
        if r["endpoint"] == "/query":
            q = r["query"]
            games[(p, r["task"])].append((int(q["design_index"]), int(q["obs_code"])))
            th = sec[r["task"]]["hidden"]["theta_index"]
            mism += int(A["OBS"][q["design_index"], th] != q["obs_code"])
        elif r["endpoint"] == "/submit":
            subs[(p, r["task"])] = bool(r["result"]["success"])
    out = []
    for (p, t), qs in sorted(games.items()):
        S = W.success_matrix(sec[t]["spec"], A)
        th = sec[t]["hidden"]["theta_index"]
        C = np.arange(W.NTH)
        post = [float(S[:, C].sum(1).max() / len(C))]
        for d, o in qs:
            C = C[A["OBS"][d, C] == o]
            post.append(float(S[:, C].sum(1).max() / len(C)))
        P = core.Problem(np.ones(W.NTH), S, A["OBS"])
        v, c = P.plan_value([d for d, _ in qs])
        out.append({"player": p, "cond": COND[p], "task": t, "post": post, "plan_value": v.tolist(),
                    "plan_cells": c.tolist(), "success": subs.get((p, t)), "n_queries": len(qs)})
    json.dump({"games": out, "obs_mismatches": mism}, open(os.path.join(HERE, "out", "airfoil_ai.json"), "w"))
    print(len(out), "games; obs mismatches", mism)


if __name__ == "__main__":
    main()
