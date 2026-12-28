"""Build the prior table (Monte Carlo over the generator) and compute the blind value s0.

  python prior_table.py [--raw 2000000000] [--workers 14]

Outputs
  out/prior_table.npz   functions (uint64 truth tables) + counts, from TWO independent halves (A, B)
  out/s0.json           s0 estimate, CI, argmax function, its synthesized circuit, prior entropy, coverage

s0 = max_f P_prior(f) (a submitted circuit computes exactly one function, so the best blind design is a circuit for
the most probable function).  Estimator: the argmax is selected on half A; its probability is estimated on half B
(held-out, unbiased) and, in addition, pooled over its orbit under the 720 input permutations (the generator is
exactly invariant under relabelling inputs, so every function in an orbit has the same prior probability).
CI: Wilson 95% on the held-out pooled count (orbit counts are a sum of binomials with the same per-function p).
"""
import argparse
import itertools
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import N_IN, ROWS, deps, np_accept, np_sample, to_json  # noqa: E402

CHUNK = 5_000_000


def work(seed):
    rng = np.random.default_rng(seed)
    raw = np_sample(rng, CHUNK)
    acc = np_accept(raw)
    u, c = np.unique(raw[acc], return_counts=True)
    return u, c, int(acc.sum())


def merge(parts):
    u = np.concatenate([p[0] for p in parts])
    c = np.concatenate([p[1] for p in parts])
    uu, inv = np.unique(u, return_inverse=True)
    cc = np.bincount(inv, weights=c).astype(np.int64)
    return uu, cc


def permute_tt(tt, perm):
    """function g(x) = f(x_perm): g(row r) = f(row r') with x'_{perm[i]} = x_i."""
    out = 0
    for r in range(ROWS):
        r2 = 0
        for i in range(N_IN):
            if (r >> i) & 1:
                r2 |= 1 << perm[i]
        if (tt >> r2) & 1:
            out |= 1 << r
    return out


def orbit(tt):
    return sorted({permute_tt(tt, p) for p in itertools.permutations(range(N_IN))})


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def lookup(u, c, keys):
    idx = np.searchsorted(u, keys)
    idx = np.minimum(idx, len(u) - 1)
    return np.where(u[idx] == keys, c[idx], 0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=int, default=2_000_000_000)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--from-saved", action="store_true")
    a = ap.parse_args()
    nchunks = a.raw // CHUNK
    t0 = time.time()
    tab = os.path.join(HERE, "out", "prior_table.npz")
    if a.from_saved:
        z = np.load(tab)
        u, c, uA, cA, uB, cB = (z[k] for k in ("u", "c", "uA", "cA", "uB", "cB"))
        nA, nB, a.raw = int(z["nA"]), int(z["nB"]), int(z["raw"])
    else:
        seeds = list(range(10_000, 10_000 + nchunks))   # chunk seeds (numpy PCG64), CHUNK raw draws each
        with Pool(a.workers) as P:
            res = P.map(work, seeds)
        half = nchunks // 2
        uA, cA = merge(res[:half])
        uB, cB = merge(res[half:])
        nA = sum(r[2] for r in res[:half])
        nB = sum(r[2] for r in res[half:])
        u, c = merge([(uA, cA), (uB, cB)])
        np.savez_compressed(tab, u=u, c=c, uA=uA, cA=cA, uB=uB, cB=cB, nA=nA, nB=nB, raw=a.raw)
    N = nA + nB
    print(f"sampled {a.raw:,} raw, accepted {N:,} ({N / a.raw:.4f}); distinct {len(u):,}; {time.time() - t0:.0f}s")
    # argmax candidates: top-500 functions of half A, grouped into input-permutation orbits; per orbit the pooled
    # held-out (B) and all-sample estimates of the common per-function probability
    top = np.argsort(-cA)[:500]
    cands, seen = [], set()
    for j in top:
        f = int(uA[j])
        if f in seen:
            continue
        orb = orbit(f)
        seen.update(orb)
        keys = np.array(orb, dtype=np.uint64)
        kB = int(lookup(uB, cB, keys).sum())
        kAll = int(lookup(u, c, keys).sum())
        cands.append(dict(f=hex(f), deps=deps(f), orbit_size=len(orb), countA=int(cA[j]), pA=int(cA[j]) / nA,
                          p_heldout_pooled=kB / (nB * len(orb)), p_all_pooled=kAll / (N * len(orb)),
                          orbit_count_B=kB, orbit_count_all=kAll))
    cands.sort(key=lambda d: -d["p_all_pooled"])
    best = cands[0]
    orbsz = best["orbit_size"]
    lo, hi = wilson(best["orbit_count_B"], nB * orbsz)
    loA, hiA = wilson(best["orbit_count_all"], N * orbsz)
    p = c / N
    H = float(-(p * np.log2(p)).sum())
    srt = np.sort(p)[::-1]
    cov = {str(k): float(srt[:k].sum()) for k in (10, 100, 1000, 10_000, 100_000) if k <= len(srt)}
    from synth import synth_tt  # noqa: E402
    g = synth_tt(int(best["f"], 16))
    out = dict(raw_samples=a.raw, accepted=N, acceptance=N / a.raw, distinct_functions=len(u),
               s0=best["p_all_pooled"], s0_ci95_all=[loA, hiA], s0_heldout=best["p_heldout_pooled"],
               s0_ci95_heldout=[lo, hi], s0_upper=max(hi, hiA), argmax=best, blind_circuit=to_json(g),
               top_candidates=cands, prior_entropy_bits_plugin=H, mass_of_top_k=cov,
               singleton_functions=int((c == 1).sum()), seconds=time.time() - t0)
    json.dump(out, open(os.path.join(HERE, "out", "s0.json"), "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("s0", "s0_ci95_all", "s0_heldout", "s0_ci95_heldout", "distinct_functions",
                                          "prior_entropy_bits_plugin", "mass_of_top_k", "singleton_functions")},
                     indent=1))
    print(best)
