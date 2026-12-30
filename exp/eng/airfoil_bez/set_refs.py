#!/usr/bin/env python3
"""Reference agents of the Bezier airfoil family on the tasks of a given (fresh, private) evaluation set.

  set_refs.py --tasks <private>/tasks.json [--out <private>/set_refs.json] [--reps 10] [--workers 12]
Runs references.one_task (blind, Bayes decision/info/random, GP-BO const/tat; ladder K = 0..6) on every task's
(spec, hidden world); the Bayes-random agent is repeated with --reps seeds.  Per-task records stay next to the
private answer key; the per-tier summary (means, 95% Wilson intervals over tasks, s0, ceiling
E[min(1, 2^R s0)]) is printed and stored in the same file under "summary".
"""
import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import references as REF  # noqa: E402
import refs as R  # noqa: E402
import world as W  # noqa: E402


def job(args):
    tid, tier, spec, w, hyp, seed, reps = args
    r = REF.one_task((tier, tid, spec, w, hyp, seed))
    L = REF.lib()
    S = L.success(spec)
    rnd = []
    for k in range(reps):
        out, _ = R.run_bayes(L, S, w, "random", REF.KMAX, np.random.default_rng(seed * 100 + k))
        rnd.append([o[0] for o in out])
    r["bayes_random_reps"] = np.mean(rnd, 0).tolist()
    r["task"] = tid
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--out")
    ap.add_argument("--reps", type=int, default=10)
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    T = json.load(open(a.tasks))["tasks"]
    hyp = json.load(open(os.path.join(W.OUT, "gp_hyper.json")))
    jobs = [(tid, t["tier"], t["spec"], int(t["world_index"]), hyp, 7000 + i, a.reps)
            for i, (tid, t) in enumerate(sorted(T.items()))]
    with ProcessPoolExecutor(a.workers) as ex:
        res = list(ex.map(job, jobs))
    summ = {}
    for tier in ("hard", "medium"):
        rs = [r for r in res if r["tier"] == tier]
        if not rs:
            continue
        s0 = np.array([r["s0"] for r in rs])
        tab = {"blind": {"mean": [float(np.mean([r["blind_ok"] for r in rs]))] * len(REF.LADDER)}}
        for ag in ("bayes_decision", "bayes_info", "bayes_random", "gpbo_const", "gpbo_tat"):
            v = np.array([[r[ag][k] for k in REF.LADDER] for r in rs], float)
            tab[ag] = {"mean": v.mean(0).round(4).tolist(),
                       "ci95": [list(np.round(R.wilson(int(x.sum()), len(x)), 4)) for x in v.T]}
        v = np.array([[r["bayes_random_reps"][k] for k in REF.LADDER] for r in rs])
        tab["bayes_random_reps"] = {"mean": v.mean(0).round(4).tolist()}
        rmax = [min(K * math.log2(W.NSYM), math.log2(W.NW)) for K in REF.LADDER]
        summ[tier] = {"n_tasks": len(rs), "K_tier": W.TIERS[tier]["K"], "ladder": REF.LADDER,
                      "s0_mean": round(float(s0.mean()), 4), "s0_per_task": s0.round(4).tolist(),
                      "R_max_bits": [round(x, 3) for x in rmax],
                      "ceiling_mean": [round(float(np.mean(np.minimum(1, 2 ** r * s0))), 4) for r in rmax],
                      "agents": tab}
        print(tier, json.dumps({k: v for k, v in summ[tier].items() if k != "s0_per_task"}), flush=True)
    out = a.out or os.path.join(os.path.dirname(a.tasks), "set_refs.json")
    W.save_json({"tasks_file": a.tasks, "per_task": res, "summary": summ}, out)
    print("->", out)


if __name__ == "__main__":
    main()
