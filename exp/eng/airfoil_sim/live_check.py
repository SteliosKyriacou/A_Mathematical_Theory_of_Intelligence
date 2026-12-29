"""Live XFOIL vs frozen tables: reruns n random (shape, flow) polars with sim_mf (fine and coarse) and compares every
angle with the tables the referee and the reference agents use; records per-polar CPU time.
Usage: live_check.py [n=8] [seed=0] -> out/live_check.json; exit 0 iff all compared values identical."""
import json
import os
import random
import sys

import numpy as np

import asim as C
import sim_mf


def main(n=8, seed=0):
    T = C.tables()
    rng = random.Random(seed)
    jobs = [(rng.randrange(C.NS), rng.randrange(C.NF)) for _ in range(n)]
    res = {"fine": [], "coarse": []}
    allok = True
    for fid in ("fine", "coarse"):
        CL, CD, CM = T[fid]
        for si, fi in jobs:
            pol, cpu = sim_mf.polar(fid, C.code(C.SHAPES[si]), *C.FLOWS[fi])
            row = sim_mf.to_row(pol)
            ref = np.stack([CL[si, fi], CD[si, fi], CM[si, fi]])
            same = bool(np.array_equal(np.isnan(row), np.isnan(ref)) and
                        np.allclose(np.nan_to_num(row), np.nan_to_num(ref), rtol=0, atol=1e-12))
            allok &= same
            res[fid].append({"code": C.code(C.SHAPES[si]), "flow": C.FLOWS[fi], "cpu_s": round(cpu, 3),
                             "points": int(np.isfinite(row[0]).sum()), "identical": same})
            print(fid, res[fid][-1], flush=True)
    out = {"n": n, "seed": seed, "all_identical": allok,
           "fine_cpu_s_per_polar_mean": float(np.mean([r["cpu_s"] for r in res["fine"]])),
           "coarse_cpu_s_per_polar_mean": float(np.mean([r["cpu_s"] for r in res["coarse"]])), **res}
    json.dump(out, open(os.path.join(C.OUT, "live_check.json"), "w"), indent=1)
    print("PASS" if allok else "FAIL", out["fine_cpu_s_per_polar_mean"], out["coarse_cpu_s_per_polar_mean"])
    return 0 if allok else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(main(int(a[0]) if a else 8, int(a[1]) if len(a) > 1 else 0))
