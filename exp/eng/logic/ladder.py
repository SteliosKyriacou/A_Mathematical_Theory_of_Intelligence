"""Budget ladder and harder tiers for the DIGITAL LOGIC family (round-2 revision; reviews R2 M4, R3 M1-M2).

Reference agents only (no LLM).  Monte Carlo over fresh functions from the prior (seeds independent of the task
sets and of calibration.json), posterior = the tabulated prior (out/prior_table.npz).
  ladder : greedy and random agents at K in {2, 3, 5, 7, 9} (K = 4, 6, ..., 20 are in calibration.json);
           reports realized s and the posterior-expected s (mean posterior probability of the MAP function, an
           unbiased lower-variance estimate of the Bayes value of the agent's own channel), the ceiling
           min(1, 2^K s0), and the bracket for the attainable control Gamma*_K:
           log2(s_greedy,post / s0) <= Gamma*_K <= min(K, log2(1/s0)).
  noisy  : tier 'noisy': every answer bit is flipped independently with probability eps (repeats allowed and
           re-sampled).  Lambda per query = 2(1 - eps), so R_max = K log2(2(1 - eps)) (Theorem 3.2 with general
           node factors).  Greedy = max entropy of the noisy answer; design = posterior MAP.
  python ladder.py ladder|noisy [--n 1000] [--workers 4]      -> out/ladder.json (merged)
"""
import os as _os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    _os.environ.setdefault(_v, "1")
import argparse  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import random  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from multiprocessing import Pool  # noqa: E402

import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import agents as AG  # noqa: E402
from common import ROWS, sample_circuit  # noqa: E402

OUT = os.path.join(HERE, "out", "ladder.json")
SEED0 = 60_000_000          # ladder seeds (calibration.json uses 50,000,000+, tasks 2627+)
SEED_NOISY = 70_000_000


def _ladder_job(args):
    kind, K, seeds = args
    AG.table()
    out = []
    for s in seeds:
        _, tt, _ = sample_circuit(random.Random(s))
        r = AG.run_agent(kind, K, lambda x: (tt >> x) & 1, random.Random(s + 7_000_000), do_synth=False)
        out.append({"success": r["design_tt"] == tt, "post_map": r["post_map"]})
    return kind, K, out


def _noisy_job(args):
    eps, K, seeds = args
    T = AG.table()
    u, w0, bits = T["u"], T["w"], T["bits"]
    lw0 = np.log(w0)
    out = []
    for s in seeds:
        _, tt, _ = sample_circuit(random.Random(s))
        rng = np.random.default_rng(s + 9_000_000)
        lw = lw0.copy()
        for _ in range(K):
            w = np.exp(lw - lw.max())
            w /= w.sum()
            p1 = (w.astype(np.float32) @ bits).astype(np.float64)
            q1 = eps + (1 - 2 * eps) * p1
            h = AG.H2(q1)
            r = int(rng.choice(np.flatnonzero(h >= h.max() - 1e-12)))
            y = ((tt >> r) & 1) ^ int(rng.random() < eps)
            b = ((u >> np.uint64(r)) & np.uint64(1)).astype(np.int8)
            lw += np.where(b == y, math.log(1 - eps), math.log(eps))
        w = np.exp(lw - lw.max())
        w /= w.sum()
        j = int(np.argmax(w))
        out.append({"success": int(u[j]) == tt, "post_map": float(w[j])})
    return eps, K, out


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def run(jobs, fn, workers):
    AG.table()
    AG.Posterior().p1()
    agg = {}
    t0 = time.time()
    with Pool(workers) as P:
        for i, (a, K, out) in enumerate(P.imap_unordered(fn, jobs)):
            agg.setdefault((a, K), []).extend(out)
            if i % 10 == 0:
                print(f"  {i + 1}/{len(jobs)} {time.time() - t0:.0f}s", flush=True)
    return agg, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["ladder", "noisy"])
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--Ks", default="2,3,5,7,9")
    ap.add_argument("--eps", default="0.05,0.1")
    ap.add_argument("--noisyKs", default="16,24,32")
    a = ap.parse_args()
    s0 = json.load(open(os.path.join(HERE, "out", "s0.json")))["s0"]
    res = json.load(open(OUT)) if os.path.exists(OUT) else {"s0": s0}
    step = 25
    if a.mode == "ladder":
        Ks = [int(k) for k in a.Ks.split(",")]
        seeds = list(range(SEED0, SEED0 + a.n))
        jobs = [(kind, K, seeds[i:i + step]) for K in Ks for kind in ("greedy", "random") for i in range(0, a.n, step)]
        agg, sec = run(jobs, _ladder_job, a.workers)
        rows = []
        for (kind, K), out in sorted(agg.items(), key=lambda x: (x[0][1], x[0][0])):
            k = sum(o["success"] for o in out)
            sp = float(np.mean([o["post_map"] for o in out]))
            rows.append({"agent": kind, "K": K, "n": len(out), "successes": k, "s": k / len(out),
                         "s_ci95": wilson(k, len(out)), "s_post": sp,
                         "Gamma_post": math.log2(sp / s0), "ceiling": min(1.0, 2 ** K * s0),
                         "Gamma_ceiling": min(K, math.log2(1 / s0))})
            print(rows[-1], flush=True)
        res["ladder"] = {"seeds": f"{seeds[0]}..{seeds[-1]}", "rows": rows, "seconds": sec}
    else:
        eps_l = [float(e) for e in a.eps.split(",")]
        Ks = [int(k) for k in a.noisyKs.split(",")]
        seeds = list(range(SEED_NOISY, SEED_NOISY + a.n))
        jobs = [(e, K, seeds[i:i + step]) for e in eps_l for K in Ks for i in range(0, a.n, step)]
        agg, sec = run(jobs, _noisy_job, a.workers)
        rows = []
        for (e, K), out in sorted(agg.items()):
            k = sum(o["success"] for o in out)
            sp = float(np.mean([o["post_map"] for o in out]))
            R = K * math.log2(2 * (1 - e))
            rows.append({"agent": "greedy", "eps": e, "K": K, "n": len(out), "successes": k, "s": k / len(out),
                         "s_ci95": wilson(k, len(out)), "s_post": sp, "Gamma_post": math.log2(sp / s0),
                         "R_max": R, "ceiling": min(1.0, 2 ** R * s0)})
            print(rows[-1], flush=True)
        res["noisy"] = {"seeds": f"{seeds[0]}..{seeds[-1]}", "rows": rows, "seconds": sec}
    json.dump(res, open(OUT, "w"), indent=1)


if __name__ == "__main__":
    main()
