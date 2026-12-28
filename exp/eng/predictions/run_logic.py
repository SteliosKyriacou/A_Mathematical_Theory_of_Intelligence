"""Logic family: exact evaluation (over the tabulated prior, logic/out/prior_table.npz) of
  info  (max answer entropy = expected information gain; the P2 'greedy' reference, ties -> lowest row)
  goal  (max expected posterior-MAP mass after the query; ties -> entropy, then lowest row)
  goalp (as goal, ties -> lowest row)
  goalV (goal-directed with the P1 value-to-go: maximise sum over answers of the top-2^j posterior mass,
         j = queries remaining after this one; = goal at the last query; K-dependent, one tree per K)
  random (K distinct uniformly random rows, non-adaptive; Monte Carlo over 200 orders, exact over worlds)
  opt1..opt3 (exact optimum of a K-query adaptive policy, K <= 3)
and of the P1 value curve: for identification, V(L) = sum of the L largest prior masses (Saeidian et al.;
P1 Prop. value-cases(a) for uniform priors), evaluated at L = 2^K and at the realized number of leaves.
AI players: truncated-posterior curves (MAP mass after the first k queries on the true task) and plan values.
  python run_logic.py [workers] -> out/logic.json
"""
import json
import math
import os
import sys
import time
from collections import defaultdict
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FAM = os.path.join(os.path.dirname(HERE), "logic")
KMAX = 16
NRAND = 200
ROWS = 64
SH = np.arange(ROWS, dtype=np.uint64)

_T = {}


def table():
    if not _T:
        z = np.load(os.path.join(FAM, "out", "prior_table.npz"))
        u, c = z["u"], z["c"].astype(np.float64)
        o = np.argsort(-c, kind="stable")
        _T["u"] = u[o]
        _T["w"] = c[o] / c.sum()
        _T["cum"] = np.concatenate([[0.0], np.cumsum(_T["w"])])
    return _T


def bits(uu):
    return ((uu[:, None] >> SH[None, :]) & np.uint64(1)).astype(bool)


def H2(p):
    p = np.clip(p, 1e-300, 1 - 1e-16)
    q = 1 - p
    return -(p * np.log2(p) + q * np.log2(np.maximum(q, 1e-300)))


def entropies(C):
    T = table()
    w = T["w"][C]
    W = w.sum()
    p1 = np.zeros(ROWS)
    step = 200_000
    for s in range(0, len(C), step):
        p1 += w[s:s + step] @ bits(T["u"][C[s:s + step]])
    return H2(p1 / W)


def top_branch(C, n):
    """For each row r and answer y: sum of the n largest masses in C with bit r = y. Returns (2, 64)."""
    T = table()
    uc = T["u"][C]
    var = np.bitwise_or.reduce(uc) ^ np.bitwise_and.reduce(uc)     # rows that are not constant on C
    nonconst = ((np.uint64(var) >> SH) & np.uint64(1)).astype(bool)
    m = min(len(C), 4 * n + 256)
    while True:
        B = bits(T["u"][C[:m]])
        wp = T["w"][C[:m]]
        out = np.zeros((2, ROWS))
        ok = True
        for y in (0, 1):
            By = B if y == 1 else ~B
            cnt = np.cumsum(By, 0, dtype=np.int32)
            out[y] = wp @ (By & (cnt <= n))
            if m < len(C) and (cnt[-1][nonconst] < n).any():
                ok = False
        if ok:
            return out
        m = min(len(C), 4 * m)


def goal_scores(C, n=1):
    tb = top_branch(C, n)
    return tb.sum(0)


def choose(kind, C, j):
    if kind == "info":
        return int(np.argmax(entropies(C)))
    n = 1 if kind in ("goal", "goalp") else 2 ** j
    v = goal_scores(C, n)
    cand = np.flatnonzero(v >= v.max() - 1e-15)
    if kind == "goalp" or len(cand) == 1:
        return int(cand[0])
    H = entropies(C)[cand]
    return int(cand[int(np.argmax(H))])


def tree(kind, K):
    """Exact s_k (k = 0..K) and node counts. For goalV the policy is the K-budget one (only s_K is meaningful)."""
    T = table()
    acc = np.zeros(K + 1)
    nodes = np.zeros(K + 1, int)
    stack = [(np.arange(len(T["u"])), 0)]
    while stack:
        C, d = stack.pop()
        acc[d] += T["w"][C[0]]
        nodes[d] += 1
        if d == K:
            continue
        if len(C) == 1:
            for dd in range(d + 1, K + 1):
                acc[dd] += T["w"][C[0]]
                nodes[dd] += 1
            continue
        r = choose(kind, C, K - d - 1)
        b = ((T["u"][C] >> np.uint64(r)) & np.uint64(1)).astype(bool)
        for part in (C[~b], C[b]):
            if len(part):
                stack.append((part, d + 1))
    return acc, nodes


def plan_value(rows, C=None):
    T = table()
    C = np.arange(len(T["u"])) if C is None else C
    lab = np.zeros(len(C), np.int64)
    vals, cells = [float(T["w"][C[0]])], [1]
    for r in rows:
        b = ((T["u"][C] >> np.uint64(r)) & np.uint64(1)).astype(np.int64)
        _, first, lab = np.unique(lab * 2 + b, return_index=True, return_inverse=True)
        lab = lab.astype(np.int64)
        vals.append(float(T["w"][C[first]].sum()))
        cells.append(len(first))
    return vals, cells


def opt_value(C, K):
    """Exact optimum of a K-query adaptive policy on node C (mass units)."""
    T = table()
    if K == 0 or len(C) == 1:
        return float(T["w"][C[0]])
    if K == 1:
        return float(goal_scores(C, 1).max())
    best = 0.0
    B = None
    for r in range(ROWS):
        b = ((T["u"][C] >> np.uint64(r)) & np.uint64(1)).astype(bool)
        if b.all() or (~b).all():
            continue
        v = sum(opt_value(p, K - 1) for p in (C[~b], C[b]))
        best = max(best, v)
    return best


# ----------------------------------------------------------------------------- jobs
def job(args):
    kind, K = args
    table()
    t0 = time.time()
    if kind == "random":
        rng = np.random.default_rng(K)                   # K = replicate index here
        rows = rng.permutation(ROWS)[:KMAX].tolist()
        v, c = plan_value(rows)
        return kind, K, {"vals": v, "cells": c, "rows": rows}
    if kind.startswith("opt"):
        return kind, K, {"value": opt_value(np.arange(len(table()["u"])), K), "sec": time.time() - t0}
    s, n = tree(kind, K)
    return kind, K, {"s": s.tolist(), "nodes": n.tolist(), "sec": time.time() - t0}


def ai_curves():
    T = table()
    sec = json.load(open(os.path.join(FAM, "secrets", "tasks.json")))["tasks"]
    games = defaultdict(list)
    subs = {}
    for line in open(os.path.join(FAM, "data", "log.jsonl")):
        r = json.loads(line)
        if str(r.get("player", "")).startswith("test"):
            continue
        if r["type"] == "query":
            games[(r["player"], r["task"])].append(int(r["row"]))
        elif r["type"] == "submit" and r.get("valid"):
            subs[(r["player"], r["task"])] = bool(r["success"])
    cond = {"e1": "A", "e2": "A", "e3": "B", "e4": "B"}
    out = []
    for (p, t), rows in sorted(games.items()):
        tt = int(sec[t]["tt"], 16)
        C = np.arange(len(T["u"]))
        post = [float(T["w"][C[0]] / T["w"][C].sum())]
        truth_in = []
        for r in rows:
            C = C[((T["u"][C] >> np.uint64(r)) & np.uint64(1)) == ((tt >> r) & 1)]
            post.append(float(T["w"][C[0]] / T["w"][C].sum()) if len(C) else 0.0)
        pv, pc = plan_value(rows)
        out.append({"player": p, "cond": cond.get(p, "?"), "task": t, "rows": rows, "post_map": post,
                    "plan_value": pv, "plan_cells": pc, "success": subs.get((p, t))})
    return out


def main():
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    T = table()
    t0 = time.time()
    jobs = [("info", KMAX), ("goal", KMAX), ("goalp", KMAX), ("opt1", 1), ("opt2", 2), ("opt3", 3)]
    jobs += [("goalV", K) for K in range(2, KMAX + 1)]
    jobs += [("random", i) for i in range(NRAND)]
    res = defaultdict(dict)
    with Pool(workers) as p:
        for kind, K, r in p.imap_unordered(job, jobs):
            res[kind][K] = r
            with open(os.path.join(HERE, "out", "logic_jobs.jsonl"), "a") as f:
                f.write(json.dumps({"kind": kind, "K": K, "r": r}) + "\n")
            if kind != "random":
                print(kind, K, {k: (np.round(v, 5).tolist() if isinstance(v, list) else v) for k, v in r.items()},
                      round(time.time() - t0), flush=True)
    s0 = float(T["w"][0])
    Ls = sorted({2 ** k for k in range(KMAX + 1)} |
                {int(n) for kind in ("info", "goal", "goalp") for n in res[kind][KMAX]["nodes"]} |
                {int(n) for K, r in res["goalV"].items() for n in [r["nodes"][K]]})
    V = {str(L): float(T["cum"][min(L, len(T["w"]))]) for L in Ls}
    out = {"s0": s0, "n_table": int(len(T["u"])), "KMAX": KMAX, "V": V,
           "info": res["info"][KMAX], "goal": res["goal"][KMAX], "goalp": res["goalp"][KMAX],
           "goalV": {K: {"s": r["s"][K], "nodes": r["nodes"][K]} for K, r in sorted(res["goalV"].items())},
           "opt": {K: res["opt%d" % K][K]["value"] for K in (1, 2, 3)},
           "random_runs": [res["random"][i]["vals"] for i in range(NRAND)],
           "random_cells": [res["random"][i]["cells"] for i in range(NRAND)],
           "ai": ai_curves(), "seconds": time.time() - t0}
    json.dump(out, open(os.path.join(HERE, "out", "logic.json"), "w"))
    print("done", round(time.time() - t0))


if __name__ == "__main__":
    main()
