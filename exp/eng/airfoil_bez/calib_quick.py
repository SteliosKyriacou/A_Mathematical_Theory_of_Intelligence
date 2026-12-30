#!/usr/bin/env python3
"""Quick calibration of the spec prior on the (possibly partial) library: feasibility rate, s0, agent timing."""
import sys
import time

import numpy as np

import refs as R
import world as W

lib = R.Lib()
print("library shapes", lib.NS)
for tier in W.TIERS:
    rng = np.random.default_rng(5)
    s0s, tries = [], []
    t0 = time.time()
    for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 40):
        spec, S, k = R.draw_spec(rng, tier, lib, max_tries=2000)
        s0, si, ai = R.blind(S)
        s0s.append(s0)
        tries.append(k)
    print(tier, "accept rate", round(len(tries) / sum(tries), 3), "s0 mean", round(np.mean(s0s), 3),
          "quantiles", np.percentile(s0s, [10, 50, 90]).round(3), f"{time.time() - t0:.1f}s")
    # agents on a few tasks
    for mode in ("decision", "info", "random"):
        t0 = time.time()
        succ = []
        for i in range(10):
            spec, S, k = R.draw_spec(rng, tier, lib, max_tries=2000)
            w = int(rng.integers(W.NW))
            out, log = R.run_bayes(lib, S, w, mode, 4, rng)
            succ.append([o[0] for o in out])
        print("  ", mode, np.mean(succ, 0).round(2), f"{(time.time() - t0) / 10:.2f}s/task")
