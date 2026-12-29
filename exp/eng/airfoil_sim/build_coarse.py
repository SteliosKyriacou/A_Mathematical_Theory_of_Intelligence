"""Tabulate the COARSE fidelity (sim_mf.coarse_polar) for all 80 shapes x 9 flows -> data/xfoil_coarse.{jsonl,npz},
and compare with the fine (P2) table -> out/coarse_vs_fine.json (the accuracy statement served in the rules).
Resumable.  Usage: build_coarse.py [workers=12]"""
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

import asim as C
import sim_mf


def job(args):
    si, fi = args
    s, (re, nc) = C.SHAPES[si], C.FLOWS[fi]
    pol, cpu = sim_mf.coarse_polar(C.code(s), re, nc)
    return {"shape": list(s), "code": C.code(s), "re": re, "ncrit": nc, "cpu_s": round(cpu, 3),
            "polar": {f"{a:.2f}": list(v) for a, v in sorted(pol.items())}}


def build_npz():
    CL, CD, CM = (np.full((C.NS, C.NF, C.NA), np.nan) for _ in range(3))
    aidx = {round(float(a), 2): i for i, a in enumerate(C.ALPHA)}
    fidx = {f: i for i, f in enumerate(C.FLOWS)}
    seen, cpu = set(), 0.0
    for line in open(C.COARSE_JSONL):
        r = json.loads(line)
        si, fi = C.SHAPE_INDEX[tuple(r["shape"])], fidx[(r["re"], r["ncrit"])]
        seen.add((si, fi))
        cpu += r["cpu_s"]
        for a, v in r["polar"].items():
            i = aidx[round(float(a), 2)]
            CL[si, fi, i], CD[si, fi, i], CM[si, fi, i] = v[:3]
    assert len(seen) == C.NS * C.NF, len(seen)
    np.savez_compressed(C.COARSE_NPZ, CL=CL, CD=CD, CM=CM)
    return CL, CD, CM, cpu


def compare(cpu_coarse):
    T = C.tables()
    (FL, FD, FM), (cl, cd, cm) = T["fine"], T["coarse"]
    both = np.isfinite(FL) & np.isfinite(cl)
    dcl, dcm = (cl - FL)[both], (cm - FM)[both]
    rcd = (cd / FD - 1)[both]
    fine_cpu = []
    for line in open(os.path.join(C.AIRFOIL, "data", "xfoil_table" + ".jsonl")):
        r = json.loads(line)
        if tuple(r["shape"]) in C.SHAPE_INDEX and (r["re"], r["ncrit"]) in set(C.FLOWS):
            fine_cpu.append(r["sec"])
    res = {"points_both_converged": int(both.sum()),
           "fine_converged_coarse_not": int((np.isfinite(FL) & ~np.isfinite(cl)).sum()),
           "coarse_converged_fine_not": int((~np.isfinite(FL) & np.isfinite(cl)).sum()),
           "cl_diff": {"rms": float(np.sqrt(np.mean(dcl ** 2))), "p95_abs": float(np.percentile(np.abs(dcl), 95)),
                       "max_abs": float(np.abs(dcl).max()), "mean": float(dcl.mean())},
           "cd_rel_diff": {"rms": float(np.sqrt(np.mean(rcd ** 2))), "p95_abs": float(np.percentile(np.abs(rcd), 95)),
                           "max_abs": float(np.abs(rcd).max()), "mean": float(rcd.mean())},
           "cm_diff": {"rms": float(np.sqrt(np.mean(dcm ** 2))), "p95_abs": float(np.percentile(np.abs(dcm), 95)),
                       "max_abs": float(np.abs(dcm).max()), "mean": float(dcm.mean())},
           "coarse_cpu_s_per_polar_mean": cpu_coarse / (C.NS * C.NF),
           "fine_table_wall_s_per_polar_mean (P2 build, 12 workers, incl. retries)": float(np.mean(fine_cpu))}
    os.makedirs(C.OUT, exist_ok=True)
    json.dump(res, open(os.path.join(C.OUT, "coarse_vs_fine.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    os.makedirs(C.DATA, exist_ok=True)
    done = set()
    if os.path.exists(C.COARSE_JSONL):
        for line in open(C.COARSE_JSONL):
            r = json.loads(line)
            done.add((C.SHAPE_INDEX[tuple(r["shape"])], C.FLOWS.index((r["re"], r["ncrit"]))))
    todo = [(si, fi) for si in range(C.NS) for fi in range(C.NF) if (si, fi) not in done]
    t0 = time.time()
    with Pool(workers) as pool, open(C.COARSE_JSONL, "a") as fh:
        for i, r in enumerate(pool.imap_unordered(job, todo)):
            fh.write(json.dumps(r) + "\n")
            if i % 100 == 0:
                print(f"{i + 1}/{len(todo)} {time.time() - t0:.0f}s", flush=True)
    _, _, _, cpu = build_npz()
    C._T.clear()
    compare(cpu)
