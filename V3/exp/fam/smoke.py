#!/usr/bin/env python3
"""Smoke test of family item generation + scoring with oracle/random agents (no referee, no API)."""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fam import registry  # noqa: E402


def main():
    fams = sys.argv[1].split(",") if len(sys.argv) > 1 else list(registry.FAMILIES)
    probes = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    if len(fams) > 1:     # one family per process (module-name collisions between engines)
        import subprocess
        for fn in fams:
            subprocess.run([sys.executable, __file__, fn] + sys.argv[2:3])
        return
    for fn in fams:
        F = registry.get(fn)
        for probe, params in registry.PROBE_CONFIGS[fn].items():
            pr = params["probe"]
            if probes and pr not in probes and probe not in probes:
                continue
            t0 = time.time()
            rng = np.random.default_rng(12345)
            it = F.make_item(rng, pr, params)
            it.update(probe=pr, params=params, family=fn, id="smoke")
            t1 = time.time()
            res = registry.oracle_run(F, it, "oracle")
            t2 = time.time()
            rnd = registry.oracle_run(F, it, "random")
            ok = all(abs(res.get(k, res["A"]) - res["A"]) < 1e-9 for k in ("B", "C")) and abs(res.get("KL_rows", res.get("KL", 0))) < 1e-6
            print(fn, probe, "OK" if ok else "CHECK", "gen %.1fs score %.1fs" % (t1 - t0, t2 - t1),
                  "oracle", json.dumps(res, default=str)[:300], "| random",
                  json.dumps({k: rnd.get(k) for k in ("A", "B", "C", "KL")}), flush=True)


if __name__ == "__main__":
    main()
