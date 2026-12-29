#!/usr/bin/env python3
"""Grading-robustness re-grade for the P4 airfoil simulator-budget evaluation (round-1 review R2 M7).

Re-runs XFOIL 6.99 for every (shape, flow) needed by the 24 tasks of the fresh set p4a under PERTURBED solution
protocols and stores the filled polars (same retry + gap-filling rules as the grading protocol of airfoil/sim.py):

  base     : the grading protocol (PANE default 160 nodes, ITER 150)   -- taken from the frozen table, not rerun
  pane200  : 200 panel nodes (PPAR N 200), ITER 150
  pane120  : 120 panel nodes (PPAR N 120), ITER 150
  iter300  : 160 nodes, ITER 300 (first pass)
  ncm05    : Ncrit - 0.5 (transition-model tolerance), otherwise the grading protocol
  ncp05    : Ncrit + 0.5

  .venv/bin/python exp/eng/airfoil_sim/robust_regrade.py polars [--workers 12]   -> out/robust/<protocol>.npz
The grading itself (submissions of every cell under each protocol) is done in exp/p4/reanalysis_r1.py.
"""
import argparse
import json
import os
import sys
import tempfile
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import asim as C  # noqa: E402

AIRFOIL = os.path.join(os.path.dirname(HERE), "airfoil")
sys.path.insert(0, AIRFOIL)
import sim as S  # noqa: E402
import world as AW  # noqa: E402

OUTD = os.path.join(HERE, "out", "robust")
TASKS = os.path.join(HERE, "secrets", "private", "p4a", "tasks.json")
if not os.path.exists(TASKS):   # revealed copy
    TASKS = os.path.join(os.path.dirname(os.path.dirname(HERE)), "p4", "revealed", "airfoil_p4a", "tasks.json")
PROTOCOLS = {"pane200": dict(npan=200, iters=150, dn=0.0), "pane120": dict(npan=120, iters=150, dn=0.0),
             "iter300": dict(npan=None, iters=300, dn=0.0), "ncm05": dict(npan=None, iters=150, dn=-0.5),
             "ncp05": dict(npan=None, iters=150, dn=+0.5)}


def _hdr(code, re, ncrit, iters, npan):
    pp = ["PPAR", f"N {npan}", "", ""] if npan else ["PANE"]
    return ["PLOP", "G F", "", f"NACA {code}", *pp, "OPER", f"VISC {re:.6g}", "MACH 0", "VPAR", f"N {ncrit:g}", "",
            f"ITER {iters}"]


def polar(code, re, ncrit, npan=None, iters=150):
    """sim.polar with a configurable panel count and first-pass ITER (retry pass: ITER 300 as in the protocol)."""
    alphas = S.ALPHA_GRID
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as wd:
        amax, amin = float(alphas.max()), float(alphas.min())
        cmds = _hdr(code, re, ncrit, iters, npan) + [
            "PACC", "pa.txt", "", "ALFA 0", f"ASEQ 0.25 {amax} 0.25", "PACC",
            "INIT", "PACC", "pb.txt", "", f"ASEQ -0.25 {amin} -0.25", "PACC", "", "QUIT"]
        S._run(cmds, wd)
        res = {**S._parse_polar(os.path.join(wd, "pa.txt")), **S._parse_polar(os.path.join(wd, "pb.txt"))}
        res = {a: v for a, v in res.items() if a in set(alphas.tolist())}
        missing = [float(a) for a in alphas if float(a) not in res]
        conv = sorted(res)
        for a in missing:
            side = [c for c in conv if abs(c) < abs(a) and c * a >= 0 and abs(c - a) <= 0.5 + 1e-9]
            if not side:
                continue
            start = min(side, key=lambda c: (abs(c - a), c))
            step = 0.05 if a > start else -0.05
            fn = f"r{len(res)}.txt"
            cmds = _hdr(code, re, ncrit, 300, npan) + [
                f"ALFA {start}", "PACC", fn, "", f"ASEQ {start + step:.2f} {a:.2f} {step:.2f}", "PACC", "", "QUIT"]
            S._run(cmds, wd)
            r = S._parse_polar(os.path.join(wd, fn))
            if round(a, 2) in r:
                res[round(a, 2)] = r[round(a, 2)]
        return res


def _job(args):
    prot, si, fi = args
    m, p, t = C.SHAPES[si]
    re, nc = C.FLOWS[fi]
    P = PROTOCOLS[prot]
    t0 = time.time()
    try:
        r = polar(S.naca_code(m, p, t), re, nc + P["dn"], npan=P["npan"], iters=P["iters"])
    except Exception as e:  # noqa: BLE001
        print("fail", prot, si, fi, e, flush=True)
        r = {}
    out = np.full((3, C.NA), np.nan)
    for ai, a in enumerate(C.ALPHA):
        v = r.get(round(float(a), 2))
        if v is not None:
            out[:, ai] = v[:3]
    return prot, si, fi, out, time.time() - t0


def cmd_polars(a):
    os.makedirs(OUTD, exist_ok=True)
    tasks = json.load(open(TASKS))["tasks"]
    flows = sorted({v["spec"]["flow_index"] for v in tasks.values()})
    prots = a.protocols.split(",") if a.protocols else list(PROTOCOLS)
    for prot in prots:
        fn = os.path.join(OUTD, f"{prot}.npz")
        if os.path.exists(fn):
            print("exists", fn)
            continue
        jobs = [(prot, si, fi) for fi in flows for si in range(C.NS)]
        CL, CD, CM = (np.full((C.NS, C.NF, C.NA), np.nan) for _ in range(3))
        t0 = time.time()
        with Pool(a.workers) as P:
            for i, (pr, si, fi, out, dt) in enumerate(P.imap_unordered(_job, jobs)):
                CL[si, fi], CD[si, fi], CM[si, fi] = out
                if i % 100 == 0:
                    print(f"{prot}: {i + 1}/{len(jobs)} {time.time() - t0:.0f}s", flush=True)
        raw_nan = ~np.isfinite(CL)
        CLf, CDf, CMf, nfill = AW.fill_isolated(CL, CD, CM)
        np.savez_compressed(fn, CL=CLf, CD=CDf, CM=CMf, raw_nan=raw_nan, flows=np.array(flows), nfill=nfill,
                            protocol=json.dumps(PROTOCOLS[prot]))
        print("wrote", fn, f"{time.time() - t0:.0f}s, filled {nfill}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["polars"])
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--protocols", default="")
    cmd_polars(ap.parse_args())
