#!/usr/bin/env python3
"""Candidate library: shapes x flows canonical polars (xf.polar_array on world.GRID).

  build_lib.py shapes            -> data/lib_shapes.json  (reference, NACA fits, Sobol samples, valid only)
  build_lib.py run [workers]     -> data/lib_polars.jsonl (resumable; one line per (shape, flow))
  build_lib.py pack              -> data/lib.npz  P[shape, flow, 7, grid]  (cl, cd, cdp, cm, xt, xb, pass)
  build_lib.py add-local N SEED  -> appends N local perturbations of the most useful shapes (stage 2) to the shapes
The library is used ONLY by the reference agents, the blind-value (s0) optimisation and spec feasibility
conditioning; grading always runs XFOIL live on the submitted design.
"""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

import bez
import world as W
import xf

SHAPES = os.path.join(W.DATA, "lib_shapes.json")
POLARS = os.path.join(W.DATA, "lib_polars.jsonl")
NPZ = os.path.join(W.DATA, "lib.npz")
NACA_FITS = ["0009", "0012", "0015", "1410", "2410", "2412", "2415", "2418", "3412", "4410", "4412", "4415",
             "4418", "6409", "6412", "2312", "4312", "1412", "3415", "5412"]


def make_shapes(n_sobol=256, seed=7):
    from scipy.stats import qmc
    out = [{"name": "REF2412", **bez.REFERENCE}]
    for c in NACA_FITS:
        p, err = bez.fit_reference(c)
        if bez.is_valid(p):
            out.append({"name": f"NACA{c}fit", **p})
    s = qmc.Sobol(d=8, scramble=True, seed=seed)
    lo = np.array([bez.BOUNDS[k][0] for k in bez.SHAPE_KEYS])
    hi = np.array([bez.BOUNDS[k][1] for k in bez.SHAPE_KEYS])
    k = 0
    while sum(1 for o in out if o["name"].startswith("S")) < n_sobol:
        for v in s.random(64):
            p = bez.unvec(lo + v * (hi - lo))
            p = {kk: round(vv, 5) for kk, vv in p.items()}
            if bez.is_valid(p) and sum(1 for o in out if o["name"].startswith("S")) < n_sobol:
                out.append({"name": f"S{k:04d}", **p})
            k += 1
    return out


def job(si, p, fi):
    t0 = time.time()
    arr, cpu = xf.polar_array(p, *W.FLOWS[fi], grid=W.GRID)
    return si, fi, arr, cpu, time.time() - t0


def done_keys():
    d = set()
    if os.path.exists(POLARS):
        for line in open(POLARS):
            try:
                r = json.loads(line)
                d.add((r["shape"], r["fi"]))
            except Exception:
                pass
    return d


def run(workers=15):
    shapes = json.load(open(SHAPES))
    done = done_keys()
    todo = [(si, s, fi) for si, s in enumerate(shapes) for fi in range(W.NF) if (s["name"], fi) not in done]
    print(f"{len(todo)} polars to do ({len(done)} done)", flush=True)
    t0 = time.time()
    with ProcessPoolExecutor(workers) as ex, open(POLARS, "a") as fh:
        futs = [ex.submit(job, si, {k: s[k] for k in bez.SHAPE_KEYS}, fi) for si, s, fi in todo]
        for n, f in enumerate(as_completed(futs)):
            si, fi, arr, cpu, wall = f.result()
            fh.write(json.dumps({"shape": shapes[si]["name"], "fi": fi, "cpu_s": round(cpu, 3), "wall_s": round(wall, 2),
                                 "arr": [[None if not np.isfinite(x) else float(x) for x in r] for r in arr]}) + "\n")
            fh.flush()
            if n % 50 == 0:
                print(f"{n + 1}/{len(todo)} {time.time() - t0:.0f}s", flush=True)


def pack():
    shapes = json.load(open(SHAPES))
    idx = {s["name"]: i for i, s in enumerate(shapes)}
    P = np.full((len(shapes), W.NF, 7, len(W.GRID)), np.nan)
    have = np.zeros((len(shapes), W.NF), bool)
    cpu = np.full((len(shapes), W.NF), np.nan)
    for line in open(POLARS):
        r = json.loads(line)
        if r["shape"] not in idx:
            continue
        i = idx[r["shape"]]
        P[i, r["fi"]] = np.array([[np.nan if x is None else x for x in row] for row in r["arr"]])
        have[i, r["fi"]] = True
        cpu[i, r["fi"]] = r["cpu_s"]
    keep = have.all(1)
    X = np.array([[s[k] for k in bez.SHAPE_KEYS] for s in shapes])
    np.savez_compressed(NPZ, P=P[keep], X=X[keep], names=np.array([s["name"] for s in shapes])[keep],
                        cpu=cpu[keep], grid=W.GRID)
    print(f"packed {keep.sum()} / {len(shapes)} shapes; mean polar cpu {np.nanmean(cpu):.1f}s; "
          f"converged fraction {np.isfinite(P[keep, :, 0]).mean():.4f}")


def load():
    z = np.load(NPZ, allow_pickle=False)
    return {k: z[k] for k in z.files}


def add_local(n, seed, top_file=os.path.join(W.OUT, "lib_top_shapes.json")):
    """Stage 2: Gaussian perturbations (10 % of the box width) of the shapes listed in out/lib_top_shapes.json."""
    shapes = json.load(open(SHAPES))
    tops = json.load(open(top_file))
    rng = np.random.default_rng(seed)
    lo = np.array([bez.BOUNDS[k][0] for k in bez.SHAPE_KEYS])
    hi = np.array([bez.BOUNDS[k][1] for k in bez.SHAPE_KEYS])
    base = {s["name"]: s for s in shapes}
    added, k = 0, 0
    while added < n:
        t = base[tops[k % len(tops)]]
        k += 1
        v = np.array([t[kk] for kk in bez.SHAPE_KEYS]) + rng.normal(0, 0.10, 8) * (hi - lo)
        v = np.clip(v, lo, hi)
        p = {kk: round(float(x), 5) for kk, x in zip(bez.SHAPE_KEYS, v)}
        if bez.is_valid(p):
            shapes.append({"name": f"L{seed}_{added:03d}", **p})
            added += 1
    W.save_json(shapes, SHAPES)
    print(f"added {added}; library now {len(shapes)} shapes")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "shapes":
        sh = make_shapes()
        W.save_json(sh, SHAPES)
        print(len(sh), "shapes")
    elif cmd == "run":
        run(int(sys.argv[2]) if len(sys.argv) > 2 else 15)
    elif cmd == "pack":
        pack()
    elif cmd == "add-local":
        add_local(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == "refjson":
        # the reference airfoil is library shape REF2412 (same canonical protocol): export its 12 polars
        out = {}
        for line in open(POLARS):
            r = json.loads(line)
            if r["shape"] == "REF2412":
                out[str(r["fi"])] = {"flow": W.flow_dict(r["fi"]), "cpu_s": r["cpu_s"], "arr": r["arr"]}
        assert len(out) == W.NF, len(out)
        W.save_json({"grid": W.GRID.tolist(), "reference": bez.REFERENCE, "polars": out},
                    os.path.join(W.DATA, "ref_polars.json"))
        print("wrote data/ref_polars.json")
