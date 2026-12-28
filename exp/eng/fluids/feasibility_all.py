"""Exact feasibility of every hydraulics world and the exact blind value over ALL 36,900 designs.

Round-2 review (R1 minor 9, M1): the stage-A/stage-B estimate of s0 in s0.py carried a CI from a 6000-world
feasibility screen and restricted stage B to 30 upgrade sets.  Here every one of the 163,800 worlds is graded
against every design (900 upgrade sets x 41 pump speeds, valve open), so
  feasible[i] = (some design succeeds on world i)          (exact; defines the conditioned prior)
  n_ok[i]     = number of successful designs on world i
  counts[d]   = number of worlds on which design d succeeds  (exact, over all designs)
  s0_exact    = max_d counts[d] / #feasible                  (no restricted-set bias, no CI)

  python feasibility_all.py shard I N     # grade worlds i with i % N == I  -> out/feas/shard_I_of_N.npz
  python feasibility_all.py merge N       # -> out/feasibility.npz, out/s0_exact.json
Run time: ~0.08 s per world per process (about 30-40 min with 8 processes).
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design_opt as DO  # noqa: E402
import s0 as S0  # noqa: E402
import world as W  # noqa: E402

OUTD = os.path.join(HERE, "out", "feas")


def shard(i, n):
    os.makedirs(OUTD, exist_ok=True)
    path = os.path.join(OUTD, f"shard_{i}_of_{n}.npz")
    if os.path.exists(path):
        print("exists", path)
        return
    sets = DO.all_upgrade_sets()
    idx = np.arange(W.N_THETA)[i::n]
    t0 = time.time()
    counts = np.zeros((len(sets), len(W.DESIGN_SPEEDS)), np.int64)
    n_ok = np.zeros(len(idx), np.int32)
    B = 400
    for b in range(0, len(idx), B):
        c, k = S0.grade_sets(idx[b:b + B], sets, chunk_worlds=B, chunk_sets=30)
        counts += c
        n_ok[b:b + B] = k
        print(f"shard {i}: {b + B}/{len(idx)} worlds {time.time() - t0:.0f}s", flush=True)
    np.savez_compressed(path, idx=idx, n_ok=n_ok, counts=counts)


def merge(n):
    sets = DO.all_upgrade_sets()
    n_ok = np.zeros(W.N_THETA, np.int32)
    counts = np.zeros((len(sets), len(W.DESIGN_SPEEDS)), np.int64)
    for i in range(n):
        z = np.load(os.path.join(OUTD, f"shard_{i}_of_{n}.npz"))
        n_ok[z["idx"]] = z["n_ok"]
        counts += z["counts"]
    feas = n_ok > 0
    nf = int(feas.sum())
    j, s = np.unravel_index(np.argmax(counts), counts.shape)
    old = json.load(open(os.path.join(HERE, "out", "s0.json")))
    top = np.argsort(-counts.ravel(), kind="stable")[:10]
    res = {"N_THETA": W.N_THETA, "n_feasible": nf, "p_feasible_exact": nf / W.N_THETA,
           "log2_feasible_support": float(np.log2(nf)),
           "s0_exact": float(counts[j, s] / nf),
           "s0_design": {"upgrades": [{"pipe": W.PIPE_IDS[k], "diameter_mm": d} for k, d in sets[j]],
                         "pump_speed": float(W.DESIGN_SPEEDS[s])},
           "top10": [{"upgrades": [{"pipe": W.PIPE_IDS[k], "diameter_mm": d}
                                   for k, d in sets[np.unravel_index(f, counts.shape)[0]]],
                      "pump_speed": float(W.DESIGN_SPEEDS[np.unravel_index(f, counts.shape)[1]]),
                      "p_success_feasible": float(counts.ravel()[f] / nf)} for f in top],
           "s0_previous_estimate": old["s0"], "s0_previous_CI95": old["s0_CI95"],
           "n_ok_quantiles_feasible": {q: float(np.quantile(n_ok[feas], q)) for q in (0, .1, .5, .9, 1)}}
    np.savez_compressed(os.path.join(HERE, "out", "feasibility.npz"), feasible=feas, n_ok=n_ok, counts=counts)
    json.dump(res, open(os.path.join(HERE, "out", "s0_exact.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "shard":
        shard(int(sys.argv[2]), int(sys.argv[3]))
    else:
        merge(int(sys.argv[2]))
