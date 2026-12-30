#!/usr/bin/env python3
"""Pilot task sets of the Bezier airfoil family: bh01..bh20 (hard tier), bm01..bm20 (medium tier).

Task i of tier T uses numpy.default_rng(seed) with seed = 2027 + 1100 + i (hard) / 2027 + 1200 + i (medium)
(taskseed.task_seed: a fresh private seed replaces it under fresh_set.py).  Per task: spec from the tier's spec prior
with all-world feasibility on the library (refs.draw_spec), hidden world uniform on the 108-world grid, and the blind
(s0) design for the spec.  Output: secrets/tasks.json (git-ignored; pilot sets are regenerable, hence not fresh) or
the private directory of a fresh set.
"""
import hashlib
import json
import os as _os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    _os.environ.setdefault(_v, "1")
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import taskseed  # noqa: E402

import refs as R  # noqa: E402
import world as W  # noqa: E402

FAMILY = "airfoil_bez"
N_PER_TIER = 20
OFFSETS = {"hard": ("bh", 1100), "medium": ("bm", 1200)}


def main():
    lib = R.Lib()
    tasks = {}
    for tier, (prefix, off) in OFFSETS.items():
        for i in range(1, N_PER_TIER + 1):
            seed = taskseed.task_seed(f"{FAMILY}-{tier}", i, 2027 + off + i)
            rng = np.random.default_rng(seed)
            spec, S, k = R.draw_spec(rng, tier, lib, max_tries=5000)
            wi = int(rng.integers(W.NW))
            s0, si, ai = R.blind(S)
            tasks[f"{prefix}{i:02d}"] = {"tier": tier, "spec": spec, "world_index": wi, "world": W.world_dict(wi),
                                         "s0": s0, "blind_design": lib.design(si, ai),
                                         "blind_success_true_world": bool(S[si, ai, wi]),
                                         "library_successes_true_world": int(S[:, :, wi].sum())}
    out = taskseed.out_dir(HERE)
    path = os.path.join(out, "tasks.json")
    lib_sha = hashlib.sha256(open(R.LIB_NPZ, "rb").read()).hexdigest()
    W.save_json({"family": FAMILY, "library_sha256": lib_sha, "fresh": taskseed.fresh(), "tasks": tasks}, path)
    print(f"{len(tasks)} tasks -> {path}; mean s0 hard "
          f"{np.mean([t['s0'] for t in tasks.values() if t['tier'] == 'hard']):.3f}, medium "
          f"{np.mean([t['s0'] for t in tasks.values() if t['tier'] == 'medium']):.3f}")


if __name__ == "__main__":
    main()
