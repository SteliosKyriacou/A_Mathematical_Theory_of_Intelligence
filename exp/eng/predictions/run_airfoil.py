"""Airfoil family: exact (decision-tree) evaluation of info-max / goal-directed / random experiment selection and
the P1 value curve V(L), per official task, under the uniform and the feasibility-conditioned prior.
  python run_airfoil.py [workers]   -> out/airfoil.json
"""
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FAM = os.path.join(os.path.dirname(HERE), "airfoil")
sys.path.insert(0, FAM)
sys.path.insert(0, HERE)
import core  # noqa: E402
import world as W  # noqa: E402

KMAX = 6
NRAND = 100
NOBS = 62


def job(args):
    tid, spec, prior = args
    A = W.world_arrays()
    S = W.success_matrix(spec, A)
    C0 = np.arange(W.NTH) if prior == "uniform" else np.flatnonzero(S.any(0))
    w = np.zeros(W.NTH)
    w[C0] = 1.0
    # restrict to support
    P = core.Problem(w[C0], S[:, C0], A["OBS"][:, C0], name=tid)
    t0 = time.time()
    rec = {"task": tid, "prior": prior, "n_worlds": int(len(C0)), "s0": P.node_value(np.arange(P.N)),
           "s_full": float(S[:, C0].any(0).mean())}
    for kind in ("info", "goal", "goalp"):
        s, nodes = P.tree(kind, KMAX)
        rec[kind] = s.tolist()
        rec[kind + "_nodes"] = nodes.tolist()
    rng = np.random.default_rng(abs(hash((tid, prior))) % 2**32)
    R, RC = [], []
    for _ in range(NRAND):
        seq = rng.permutation(P.E)[:KMAX]
        v, c = P.plan_value(seq)
        R.append(v.tolist())
        RC.append(c.tolist())
    rec["random_runs"] = R
    rec["random_cells"] = RC
    rec["opt1"] = float(P.lookahead(np.arange(P.N)).max())
    rec["opt2"] = P.exact_opt2()
    Ls = sorted({float(NOBS ** k) for k in range(KMAX + 1)} | {float(x) for x in range(1, 64)} |
                {float(n) for kind in ("info", "goal", "goalp") for n in rec[kind + "_nodes"]})
    Ls = [L for L in Ls if L <= 1e7]
    rec["V"] = dict(zip([str(L) for L in Ls], core.V_coverage(P.w, S[:, C0], Ls)))
    rec["seconds"] = time.time() - t0
    print(tid, prior, round(rec["seconds"]), "s0", round(rec["s0"], 3), "info", np.round(rec["info"], 3).tolist(),
          "goal", np.round(rec["goal"], 3).tolist(), "opt2", round(rec["opt2"], 3), flush=True)
    return rec


def main():
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    only = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    sec = json.load(open(os.path.join(FAM, "secrets", "tasks.json")))
    jobs = [(tid, T["spec"], prior) for tid, T in sorted(sec["tasks"].items()) for prior in ("uniform", "conditioned")
            if only is None or tid in only]
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with Pool(workers) as p:
        recs = list(p.imap_unordered(job, jobs))
    out = os.path.join(HERE, "out", "airfoil.json" if only is None else "airfoil_test.json")
    json.dump({"KMAX": KMAX, "NRAND": NRAND, "records": recs}, open(out, "w"))


if __name__ == "__main__":
    main()
