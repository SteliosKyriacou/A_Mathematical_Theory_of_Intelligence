#!/usr/bin/env python3
"""Continuous refinement of the blind (s0) design beyond the library: how much does optimisation over the continuous
Bezier space raise s0?

  blind_opt.py [n_specs_per_tier] [iters] [workers]   -> out/blind_opt.json
For each spec (the first prior tasks of each tier, seeds as in references.py), start from the library s0 design and
run a (1+lambda) evolution strategy on the 8 shape numbers (lambda = 6, all candidates of a generation scored in parallel, step 5 % of the box, halved after a
non-improving generation); a candidate shape is scored by live canonical XFOIL polars in all 12 flows and the best
angle on world.ALPHA_LIB: score = max_alpha P_world(success).  Reported: library s0, refined s0, designs.
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor  # XFOIL runs in subprocesses; threads suffice

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np  # noqa: E402

import bez  # noqa: E402
import references as REF  # noqa: E402
import refs as R  # noqa: E402
import simlayer as SL  # noqa: E402
import world as W  # noqa: E402
import xf  # noqa: E402


def _polar(args):
    p, fi = args
    arr, cpu = xf.polar_array(p, *W.FLOWS[fi], grid=W.GRID)
    return fi, arr, cpu


def score_arrays(p, P, spec):
    """max over alpha of the prior success probability of shape p, given its 12 polars P (NF, 7, NG)."""
    gi = {round(float(g), 3): i for i, g in enumerate(W.GRID)}
    q = bez.props(p)
    if not all(W.geometry_ok(spec, q).values()):
        return 0.0, None
    best, ba = -1.0, None
    cref = np.array([SL.cd_ref(f, spec["cl_target"]) for f in range(W.NF)])
    for a in W.ALPHA_LIB:
        ok = 0
        for (fi, di) in W.WORLDS:
            k1, k2 = gi[round(a + W.DELTAS[di], 3)], gi[round(a + W.DELTAS[di] + W.OFF_DA, 3)]
            dp = {"converged": bool(np.isfinite(P[fi, 0, k1])), "cl": P[fi, 0, k1], "cd": P[fi, 1, k1], "cm": P[fi, 3, k1]}
            op = {"converged": bool(np.isfinite(P[fi, 0, k2])), "cl": P[fi, 0, k2]}
            s, _ = W.check(spec, dp, op, q, cref[fi])
            ok += s
        v = ok / W.NW
        if v > best:
            best, ba = v, float(a)
    return best, ba


def score_many(ps, spec, ex):
    """Score several shapes at once (all 12 x len(ps) polars submitted together)."""
    jobs = [(p, fi) for p in ps for fi in range(W.NF)]
    P = np.full((len(ps), W.NF, 7, len(W.GRID)), np.nan)
    cpu = 0.0
    for k, (fi, arr, c) in enumerate(ex.map(_polar, jobs)):
        P[k // W.NF, fi] = arr
        cpu += c
    return [score_arrays(p, P[i], spec) for i, p in enumerate(ps)], cpu


def main():
    nspec = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    iters = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    L = R.Lib()
    lo = np.array([bez.BOUNDS[k][0] for k in bez.SHAPE_KEYS])
    hi = np.array([bez.BOUNDS[k][1] for k in bez.SHAPE_KEYS])
    rng = np.random.default_rng(99)
    out = []
    with ThreadPoolExecutor(workers) as ex:
        for tier, seed in (("hard", 11), ("medium", 12)):
            tasks = REF.draw_tasks(tier, nspec, seed)
            for spec, w, _ in tasks:
                S = L.success(spec)
                s0, si, ai = R.blind(S)
                x = L.X[si].copy()
                best, ba, cpu_tot = s0, float(W.ALPHA_LIB[ai]), 0.0
                step = 0.05
                hist = [best]
                for it in range(iters):
                    cands, ys = [], []
                    while len(cands) < 6:
                        y = np.clip(x + rng.normal(0, step, 8) * (hi - lo), lo, hi)
                        p = {k: round(float(v), 5) for k, v in zip(bez.SHAPE_KEYS, y)}
                        if bez.is_valid(p):
                            cands.append(p)
                            ys.append(y)
                    scores, cpu = score_many(cands, spec, ex)
                    cpu_tot += cpu
                    j = int(np.argmax([sc for sc, _ in scores]))
                    if scores[j][0] > best + 1e-12:
                        best, ba, x = scores[j][0], scores[j][1], ys[j]
                    else:
                        step /= 2
                    hist.append(best)
                    print(tier, f"iter {it} best {best:.4f} (library {s0:.4f}) step {step:.4f}", flush=True)
                out.append({"tier": tier, "spec": spec, "s0_library": s0, "s0_refined": best, "history": hist,
                            "design": {**bez.unvec(x), "alpha": ba}, "cpu_s": round(cpu_tot, 1)})
                W.save_json(out, os.path.join(W.OUT, "blind_opt.json"))
    print(json.dumps([{k: v for k, v in o.items() if k in ("tier", "s0_library", "s0_refined")} for o in out]))


if __name__ == "__main__":
    main()
