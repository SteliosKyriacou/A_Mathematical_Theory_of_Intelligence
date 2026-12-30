#!/usr/bin/env python3
"""Consistency and robustness of the XFOIL layer.

  live_check.py [n] [workers]   -> out/live_check.json
(1) n random library points (shape, flow, grid angle) are re-evaluated with the referee's canonical point evaluation
    (xf.evaluate, fresh XFOIL processes) and compared with the library polar value (built by sweeps): identical
    numbers expected (same command path), which makes reference-agent successes exact;
(2) off-grid angles (random continuous alpha) are evaluated to report pass usage / non-convergence / CPU;
(3) robustness statistics of the whole library: fraction of points converged in pass 1 / 2 (ITER 300, 0.125-deg
    steps) / 3 (240 panels) / not converged, by flow, and polar CPU seconds.
"""
import json
import os as _os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    _os.environ.setdefault(_v, "1")
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import refs as R
import world as W
import xf


def job(args):
    si, fi, a, p = args
    t0 = time.time()
    r = xf.evaluate(p, *W.FLOWS[fi], a)
    r["wall_s"] = time.time() - t0
    return si, fi, a, r


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    L = R.Lib()
    rng = np.random.default_rng(3)
    jobs = []
    for _ in range(n):
        si, fi, gi = int(rng.integers(L.NS)), int(rng.integers(W.NF)), int(rng.integers(len(W.GRID)))
        jobs.append((si, fi, float(W.GRID[gi]), L.shapes[si]))
    off = []
    for _ in range(n // 2):
        si, fi = int(rng.integers(L.NS)), int(rng.integers(W.NF))
        off.append((si, fi, round(float(rng.uniform(-3.5, 14.5)), 4), L.shapes[si]))
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(job, jobs))
        res_off = list(ex.map(job, off))
    gi = {round(float(g), 3): i for i, g in enumerate(W.GRID)}
    same, diff, details = 0, 0, []
    for si, fi, a, r in res:
        v = L.P[si, fi, :, gi[round(a, 3)]]
        lib_conv = bool(np.isfinite(v[0]))
        if lib_conv != r["converged"]:
            diff += 1
            details.append({"shape": L.names[si], "fi": fi, "a": a, "lib": v[:4].tolist(), "live": r})
            continue
        if not lib_conv or np.allclose([r["cl"], r["cd"], r["cdp"], r["cm"], r["xtr_top"], r["xtr_bot"]], v[:6],
                                       atol=1e-12, rtol=0):
            same += 1
        else:
            diff += 1
            details.append({"shape": L.names[si], "fi": fi, "a": a, "lib": v[:6].tolist(), "live": r})
    P = L.P[:, :, 6, :]
    tot = P.size
    passes = {f"pass{k}": round(float((P == k).sum() / tot), 5) for k in (1, 2, 3)}
    passes["not_converged"] = round(float(np.isnan(P).sum() / tot), 5)
    # within the design-relevant range (design point angles -3.5 .. 11.5)
    rel = (W.GRID <= 11.5)
    Pr = P[:, :, rel]
    passes_rel = {f"pass{k}": round(float((Pr == k).sum() / Pr.size), 5) for k in (1, 2, 3)}
    passes_rel["not_converged"] = round(float(np.isnan(Pr).sum() / Pr.size), 5)
    by_flow = {str(W.FLOWS[f]): round(float(np.isnan(P[:, f]).mean()), 5) for f in range(W.NF)}
    z = np.load(R.LIB_NPZ)
    cpu = z["cpu"]
    offs = [r for *_, r in res_off]
    out = {"n_grid_points": n, "identical": same, "different": diff, "differences": details[:10],
           "offgrid": {"n": len(offs), "converged": sum(r["converged"] for r in offs),
                       "pass_counts": {str(k): sum(1 for r in offs if r.get("pass") == k) for k in (1, 2, 3, None)},
                       "cpu_s_mean": round(float(np.mean([r["cpu_s"] for r in offs])), 3),
                       "cpu_s_p90": round(float(np.percentile([r["cpu_s"] for r in offs], 90)), 3),
                       "wall_s_mean": round(float(np.mean([r["wall_s"] for r in offs])), 3)},
           "grid_eval_cpu_s_mean": round(float(np.mean([r["cpu_s"] for *_, r in res])), 3),
           "library": {"shapes": int(L.NS), "points": int(tot), "pass_fractions_all": passes,
                       "pass_fractions_alpha_le_11.5": passes_rel, "nc_fraction_by_flow": by_flow,
                       "polar_cpu_s_mean": round(float(np.nanmean(cpu)), 2),
                       "polar_cpu_s_p50_p90_p99": np.nanpercentile(cpu, [50, 90, 99]).round(2).tolist()}}
    W.save_json(out, os.path.join(W.OUT, "live_check.json"))
    print(json.dumps(out, indent=1)[:3000])


if __name__ == "__main__":
    main()
