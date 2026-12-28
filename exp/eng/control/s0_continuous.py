"""Continuous-design check of the control blind value (round-2 revision; review R1 M6).

s0 in out/s0.json is the held-out success of a design selected on the 6364-design reference grid (plus a coordinate
refinement).  Its 95% CI is the sampling interval of THAT design's value; it does not bound the restriction bias
sup_{continuous designs} P(success) - max_{grid} P(success).  This script searches the continuous PID space
(Kp, Ki, Kd, Tf within the published bounds, Kp + Kd/Tf <= 200, 3 significant digits as in the rules) with a
cross-entropy method in log space, multi-started from the top grid designs and from broad random draws, maximizing
success on the SAME selection half A of the prior sample, and evaluates the best design found on the held-out half B.
  python s0_continuous.py   -> out/s0_continuous.json      (~20-40 min with 4 numba threads)
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plant as PL  # noqa: E402
import prior_sample as PS  # noqa: E402
import s0 as S0  # noqa: E402
import sim as SM  # noqa: E402

NAMES = ["Kp", "Ki", "Kd", "Tf"]
LO = np.log([1e-3, 1e-3, 1e-4, 0.02])
HI = np.log([100.0, 100.0, 100.0, 20.0])


def to_design(x):
    v = np.exp(np.clip(x, LO, HI))
    d = {n: PL.sig3(float(a)) for n, a in zip(NAMES, v)}
    d["Tf"] = max(d["Tf"], 0.02)
    return d if PL.design_ok(d) else None


def main():
    t0 = time.time()
    z = PS.load()
    feas = z["feas"]
    th = {k: v[feas] for k, v in z["th"].items()}
    S = z["S"][feas]
    G = z["grid"]
    ts = z["tstar"][feas]
    P = len(ts)
    rng = np.random.default_rng(PL.SEED_BASE + PL.FAMILY_OFFSET + 77)   # the split used by s0.py
    perm = rng.permutation(P)
    A, B = perm[: 2 * P // 3], perm[2 * P // 3:]
    pl = SM.Plants(th, Ts=SM.ts_from_tstar(ts))
    cache = {}

    def fA(d):
        k = tuple(d[n] for n in NAMES)
        if k not in cache:
            cache[k] = float(S0.evaluate(pl, list(k), A).mean())
        return cache[k]

    colA = S[A].mean(0)
    starts = [np.log(np.maximum(G[j], [1e-3, 1e-3, 1e-4, 0.02])) for j in np.argsort(-colA)[:8]]
    r2 = np.random.default_rng(12345)
    starts += [LO + (HI - LO) * r2.random(4) for _ in range(4)]
    best = (-1, None)
    hist = []
    for si, mu in enumerate(starts):
        sd = np.full(4, 0.6 if si < 8 else 1.5)
        for gen in range(15):
            X = mu + sd * r2.standard_normal((48, 4))
            vals = []
            for x in X:
                d = to_design(x)
                vals.append((fA(d), x) if d else (-1.0, x))
            vals.sort(key=lambda t: -t[0])
            elite = np.array([x for _, x in vals[:8]])
            mu = elite.mean(0)
            sd = 0.7 * sd + 0.3 * elite.std(0) + 1e-3
            if vals[0][0] > best[0]:
                best = (vals[0][0], to_design(vals[0][1]))
        hist.append({"start": si, "best_A_so_far": best[0]})
        print(f"start {si}: best A {best[0]:.4f} {best[1]}  evals {len(cache)}  {time.time() - t0:.0f}s", flush=True)
    old = json.load(open(os.path.join(HERE, "out", "s0.json")))
    dB = S0.evaluate(pl, [best[1][n] for n in NAMES], B)
    kB, nB = int(dB.sum()), len(B)
    grid_best_A = float(colA.max())
    res = {"n_evaluations": len(cache), "best_continuous_design": best[1], "best_continuous_in_sample_A": best[0],
           "grid_best_in_sample_A": grid_best_A, "best_continuous_heldout_B": kB / nB,
           "best_continuous_heldout_B_CI95": S0.wilson(kB, nB), "s0_published": old["s0"],
           "s0_published_CI95": old["s0_CI95"],
           "note": ("Restriction-bias check: a cross-entropy search of the continuous design space found in-sample "
                    "(selection half A) success {:.4f} against {:.4f} for the best grid design; held out (B) the "
                    "continuous design scores {:.4f}. The published s0 CI is the sampling interval of the selected "
                    "design's value and is not a bound on the restriction bias.").format(best[0], grid_best_A, kB / nB),
           "history": hist, "secs": round(time.time() - t0, 1)}
    json.dump(res, open(os.path.join(HERE, "out", "s0_continuous.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "history"}, indent=1))


if __name__ == "__main__":
    main()
