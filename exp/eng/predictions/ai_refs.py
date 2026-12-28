"""Reference policies run on the SAME official tasks as the AI players (logic, airfoil), for paired comparisons
and a control-variate estimate of the AI curves:  AI_k - ref_k(tasks) + ref_k(prior).
  logic  : info and goal (myopic) policies on each task's true function; posterior MAP mass after k queries;
           goalV (K = 16 budget) endpoint.
  airfoil: info and goal policies on each task's true world; posterior-optimal success after k experiments.
  python ai_refs.py -> out/ai_refs.json
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ENG = os.path.dirname(HERE)
sys.path.insert(0, HERE)


def logic():
    import run_logic as R
    T = R.table()
    sec = json.load(open(os.path.join(ENG, "logic", "secrets", "tasks.json")))["tasks"]
    out = {}
    for tid, v in sorted(sec.items()):
        tt = int(v["tt"], 16)
        rec = {}
        for kind, K in (("info", 16), ("goal", 16), ("goalV", 16)):
            C = np.arange(len(T["u"]))
            post = [float(T["w"][C[0]] / T["w"][C].sum())]
            for d in range(K):
                r = R.choose(kind, C, K - d - 1)
                C = C[((T["u"][C] >> np.uint64(r)) & np.uint64(1)) == ((tt >> r) & 1)]
                post.append(float(T["w"][C[0]] / T["w"][C].sum()))
            rec[kind] = post
        out[tid] = rec
        print("logic", tid, {k: round(x[-1], 3) for k, x in rec.items()}, flush=True)
    return out


def airfoil():
    sys.path.insert(0, os.path.join(ENG, "airfoil"))
    import core
    import world as W
    A = W.world_arrays()
    sec = json.load(open(os.path.join(ENG, "airfoil", "secrets", "tasks.json")))["tasks"]
    out = {}
    for tid, T in sorted(sec.items()):
        S = W.success_matrix(T["spec"], A)
        th = T["hidden"]["theta_index"]
        P = core.Problem(np.ones(W.NTH), S, A["OBS"])
        rec = {}
        for kind in ("info", "goal"):
            C = np.arange(W.NTH)
            post = [P.node_value(C) / P.w[C].sum()]
            for d in range(6):
                q = P.choose(kind, C, ())
                C = C[A["OBS"][q, C] == A["OBS"][q, th]]
                post.append(P.node_value(C) / P.w[C].sum())
            rec[kind] = post
        out[tid] = rec
        print("airfoil", tid, {k: round(x[-1], 3) for k, x in rec.items()}, flush=True)
    return out


if __name__ == "__main__":
    res = {"logic": logic(), "airfoil": airfoil()}
    json.dump(res, open(os.path.join(HERE, "out", "ai_refs.json"), "w"))
