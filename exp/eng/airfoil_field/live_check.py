#!/usr/bin/env python3
"""Convergence statistics of the canonical XFOIL protocol for 90-coefficient shapes (README 'robustness').

Shapes: (a) random smooth perturbations of the reference in the full 90-coefficient space (gpbo.decode 'coef90' with
z ~ U[-1, 1]^91, repaired by smoothing; the kind of shape an agent or a 90-D optimiser produces), (b) library
generator shapes.  For each: a prior world and spec draw, the three graded points (cruise, take-off, take-off +
1.5 deg) at alpha in U[-1, 4].  Records the converging pass (1, 2, 3) or NC and CPU seconds -> out/live_check.json.
"""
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
import gpbo  # noqa: E402
import world as W  # noqa: E402
import xf2  # noqa: E402


def one(args):
    kind, i = args
    rng = np.random.default_rng(1000 + i + (0 if kind == "coef90" else 5000))
    if kind == "coef90":
        v, _, valid = gpbo.decode("coef90", rng.uniform(-1, 1, 91))
    else:
        v = gen.shape(gen.unit_to_g(rng.random(7)))
        valid = geom.is_valid(v)
    spec = W.draw_spec_raw(rng)
    w = W.sample_worlds(rng, 1)[0]
    d = W.derived(spec, w)
    a = float(rng.uniform(-1, 4)) + w["delta"]
    out = {"kind": kind, "i": i, "valid": bool(valid), "points": []}
    for re_, aa in ((d["re"], a), (d["re_to"], a + spec["da_to"]), (d["re_to"], a + spec["da_to"] + spec["da_stall"])):
        t0 = time.time()
        r = xf2.evaluate(v, re_, w["ncrit"], aa)
        out["points"].append({"re": re_, "a": aa, "pass": r.get("pass"), "cpu": r["cpu_s"], "wall": time.time() - t0})
    return out


def main():
    import concurrent.futures as cf
    jobs = [("coef90", i) for i in range(40)] + [("gen", i) for i in range(20)]
    with cf.ProcessPoolExecutor(int(os.environ.get("WORKERS", "4"))) as ex:
        res = list(ex.map(one, jobs))
    summ = {}
    for kind in ("coef90", "gen"):
        for j, name in enumerate(("cruise", "takeoff", "takeoff_plus")):
            ps = [r["points"][j]["pass"] for r in res if r["kind"] == kind]
            cpu = [r["points"][j]["cpu"] for r in res if r["kind"] == kind]
            summ[f"{kind}/{name}"] = {"n": len(ps), "pass1": ps.count(1), "pass2": ps.count(2), "pass3": ps.count(3),
                                      "nc": ps.count(None), "cpu_median": float(np.median(cpu)),
                                      "cpu_p90": float(np.percentile(cpu, 90))}
    W.save_json({"summary": summ, "records": res}, os.path.join(HERE, "out", "live_check.json"))
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
