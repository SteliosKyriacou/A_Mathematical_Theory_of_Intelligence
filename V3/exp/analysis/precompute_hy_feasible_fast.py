#!/usr/bin/env python3
"""Fast HY feasibility mask (replaces precompute_hy_feasible.py; same result, exact).

A world is feasible iff SOME admissible design (900 upgrade sets x 41 pump speeds) succeeds.  Same grader as
fam/hy.feasible_mask (exp/eng/fluids W.evaluate_grid, as s0.grade_sets), but (1) upgrade sets are tried in order of
their success frequency on a 300-world pilot sample, and (2) a world leaves the computation as soon as one design
succeeds; infeasible worlds are still graded against all 36,900 designs (exact).  Parallel over world chunks
(multiprocessing, nice 19), resumable: results merged into cache/hy/feasible.npy (int8: -1 unknown, 0, 1) under a
file lock after every chunk.
  precompute_hy_feasible_fast.py [--workers 4] [--chunk 2000]
"""
import argparse
import fcntl
import os
import sys
import time
from multiprocessing import get_context

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
from fam import hy  # noqa: E402

W = hy.W
F = os.path.join(hy.CACHE, "feasible.npy")
ORDER_F = os.path.join(hy.CACHE, "set_order.npy")
SC = 30
NO_ORDER = "--no-order" in sys.argv


def order_sets():
    """success-frequency order of the upgrade sets (cached); --no-order uses the natural order (the early exit alone
    already removes most of the work for feasible worlds; the ordering pass is expensive on a loaded host)."""
    if NO_ORDER:
        return np.arange(len(hy.SETS))
    if os.path.exists(ORDER_F):
        return np.load(ORDER_F)
    import s0 as S0m
    rng = np.random.default_rng(0)
    idx = rng.choice(W.N_THETA, 300, replace=False)
    counts, _ = S0m.grade_sets(idx, hy.SETS, chunk_worlds=300, chunk_sets=SC)
    o = np.argsort(-counts.sum(1), kind="stable")
    np.save(ORDER_F, o)
    return o


def chunk_feasible(args):
    idx, order = args
    os.nice(0)
    todo = np.array(idx)
    feas = np.zeros(len(idx), bool)
    pos = {w: i for i, w in enumerate(idx)}
    for j0 in range(0, len(order), SC):
        if len(todo) == 0:
            break
        chunk = [hy.SETS[j] for j in order[j0:j0 + SC]]
        nc = len(chunk)
        UVc = np.array([W.upgrade_vector(u) for u in chunk])
        S = len(todo)
        ok = W.evaluate_grid(np.tile(todo, nc), np.repeat(UVc, S, 0), W.DESIGN_SPEEDS, [0]).reshape(nc, S, -1)
        hit = ok.any((0, 2))
        for w in todo[hit]:
            feas[pos[w]] = True
        todo = todo[~hit]
    return np.asarray(idx), feas


def merge(idx, feas):
    with open(F + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        known = np.load(F) if os.path.exists(F) else np.full(W.N_THETA, -1, np.int8)
        known[idx] = feas.astype(np.int8)
        np.save(F + ".tmp.npy", known)
        os.replace(F + ".tmp.npy", F)
        return int((known >= 0).sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--chunk", type=int, default=2000)
    ap.add_argument("--no-order", action="store_true")
    a = ap.parse_args()
    order = order_sets()
    known = np.load(F) if os.path.exists(F) else np.full(W.N_THETA, -1, np.int8)
    kn = np.flatnonzero(known >= 0)
    if len(kn):        # exactness check against worlds graded by the original (full) grader
        sel = kn[:200]
        _, f2 = chunk_feasible((sel.tolist(), order))
        agree = bool(np.all(f2 == (known[sel] > 0)))
        print("check vs original grader on", len(sel), "worlds: agree =", agree, flush=True)
        if not agree:
            raise SystemExit("fast feasibility disagrees with the original grader")
    todo = np.flatnonzero(known < 0)
    jobs = [(todo[k:k + a.chunk].tolist(), order) for k in range(0, len(todo), a.chunk)]
    print("todo", len(todo), "worlds in", len(jobs), "chunks", flush=True)
    t0 = time.time()
    with get_context("spawn").Pool(a.workers) as pool:
        for idx, feas in pool.imap_unordered(chunk_feasible, jobs):
            n = merge(idx, feas)
            el = time.time() - t0
            print("known %d/%d  feasible in chunk %.3f  %.0fs  ETA %.1f h" % (
                n, W.N_THETA, feas.mean(), el, el / max(1, n - (W.N_THETA - len(todo))) *
                (W.N_THETA - n) / 3600), flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
