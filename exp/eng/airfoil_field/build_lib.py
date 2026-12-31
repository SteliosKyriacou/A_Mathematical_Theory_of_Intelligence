#!/usr/bin/env python3
"""Candidate library of the P2e hydrofoil family (references only; grading is always live XFOIL).

Shapes: the public reference (NACA 63-412 fit), fits of published hydrofoil / NACA sections (data/*.dat, NACA
4-digit), and Sobol samples of the 7-parameter generator (gen.py), valid ones only (geom.validate).
Flows: log10 Re in {5.7, 6.05, 6.4, 6.75} x Ncrit in {2, 5.5, 9} (12 flows) covering the
cruise and take-off Reynolds numbers of the prior.  Canonical polars with Cp_min on LGRID (alpha_true -3..12, 0.25 deg;
retries (passes 2/3) only up to 10 deg).  Output: data/lib_polars.jsonl (raw, resumable), packed by pack() into data/lib.npz
(arr[shape, flow, 8 quantities, angle]).
  build_lib.py shapes | run --workers 6 | pack
"""
import argparse
import glob
import json
import os
import sys
import time

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen  # noqa: E402
import geom  # noqa: E402
import xf2  # noqa: E402

LOGRE = np.round(np.linspace(5.7, 6.75, 4), 3)
NCR = np.round(np.linspace(2.0, 9.0, 3), 3)
LGRID = np.round(np.arange(-3.0, 12.0 + 1e-9, 0.25), 2)   # library angles (true incidence)
RETRY_MAX = -1.0       # library: pass 1 only (ITER 100), no retry passes -- failed-point retries dominated the cost
                       # (up to 240 CPU-s per polar at low Re / high Ncrit on a loaded machine); points not converged
                       # in pass 1 stay NaN (conservative for the references: treated as failing).  Polars of the
                       # first 6 shapes were computed with retries up to 10 / 7 deg (kept; slightly more converged
                       # points at high alpha).
AMAX_EVAL = 10.5       # library angles above 10.5 deg are not evaluated (NaN; beyond every reference's need)
FLOWS = [(float(10 ** lr), float(nc)) for lr in LOGRE for nc in NCR]
SHAPES = os.path.join(HERE, "data", "lib_shapes.json")
RAW = os.path.join(HERE, "data", "lib_polars.jsonl")
NPZ = os.path.join(HERE, "data", "lib.npz")


def make_shapes(n_sobol=64, seed=7):
    from scipy.stats import qmc
    out = [{"name": "ref_n63412", "v": geom.REFERENCE.tolist(), "g": None}]
    for f in sorted(glob.glob(os.path.join(HERE, "data", "*.dat"))):
        nm = os.path.basename(f)[:-4]
        if nm == "n63412":
            continue
        v, err = geom.fit_coords(f)
        if geom.is_valid(v):
            out.append({"name": "fit_" + nm, "v": v.tolist(), "g": None, "fit_err": err})
    for code in ("0012", "2412", "4412", "2415", "4415", "1412", "3412", "2410"):
        v = geom.fit_naca4(code)
        if geom.is_valid(v):
            out.append({"name": "naca" + code, "v": v.tolist(), "g": None})
    s = qmc.Sobol(7, scramble=True, seed=seed).random(256)
    k = 0
    for u in s:
        g = gen.unit_to_g(u)
        v = gen.shape(g)
        if geom.is_valid(v):
            out.append({"name": f"gen{k:03d}", "v": v.tolist(), "g": g.tolist()})
            k += 1
            if k >= n_sobol:
                break
    json.dump({"flows": FLOWS, "grid": LGRID.tolist(), "shapes": out}, open(SHAPES, "w"))
    print(len(out), "shapes")


def _job(args):
    si, fi, v = args
    re, nc = FLOWS[fi]
    t0 = time.time()
    sub = LGRID[LGRID <= AMAX_EVAL + 1e-9]
    a2, cpu = xf2.polar_array(np.array(v), re, nc, grid=sub, retry_max=RETRY_MAX)
    arr = np.full((8, len(LGRID)), np.nan)
    arr[:, :len(sub)] = a2
    return si, fi, arr, cpu, time.time() - t0


def run(workers):
    import concurrent.futures as cf
    S = json.load(open(SHAPES))["shapes"]
    done = set()
    if os.path.exists(RAW):
        for line in open(RAW):
            r = json.loads(line)
            done.add((r["s"], r["f"]))
    jobs = [(si, fi, S[si]["v"]) for si in range(len(S)) for fi in range(len(FLOWS)) if (si, fi) not in done]
    print(len(jobs), "polars to do", flush=True)
    t0 = time.time()
    with cf.ProcessPoolExecutor(workers) as ex, open(RAW, "a") as fh:
        futs = [ex.submit(_job, j) for j in jobs]
        for n, fu in enumerate(cf.as_completed(futs)):
            si, fi, arr, cpu, wall = fu.result()
            fh.write(json.dumps({"s": si, "f": fi, "cpu": round(cpu, 2),
                                 "arr": [[None if not np.isfinite(x) else round(float(x), 6) for x in r] for r in arr]})
                     + "\n")
            fh.flush()
            if n % 100 == 0:
                print(n, f"{time.time() - t0:.0f}s", flush=True)


def pack():
    d = json.load(open(SHAPES))
    S, G = d["shapes"], d["grid"]
    arr = np.full((len(S), len(FLOWS), 8, len(G)), np.nan, dtype=np.float32)
    cpu = np.zeros((len(S), len(FLOWS)))
    for line in open(RAW):
        r = json.loads(line)
        arr[r["s"], r["f"]] = np.array([[np.nan if x is None else x for x in row] for row in r["arr"]])
        cpu[r["s"], r["f"]] = r["cpu"]
    arr[:, :, :, np.array(G) > AMAX_EVAL + 1e-9] = np.nan
    keep = np.array([cpu[i].min() > 0 for i in range(len(S))])     # shapes with all flows computed
    V = np.array([s["v"] for s in S])[keep]
    names = np.array([s["name"] for s in S])[keep]
    arr, cpu = arr[keep], cpu[keep]
    np.savez_compressed(NPZ, arr=arr, cpu=cpu, V=V, grid=np.array(G), flows=np.array(FLOWS), names=names)
    print(NPZ, arr.shape, "filled", np.isfinite(arr[:, :, 0]).mean().round(3), "cpu total", cpu.sum().round(0))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["shapes", "run", "pack"])
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    {"shapes": make_shapes, "run": lambda: run(a.workers), "pack": pack}[a.cmd]()
