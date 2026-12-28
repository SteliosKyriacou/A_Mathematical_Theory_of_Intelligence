"""Monte-Carlo standard errors of the logic lower estimate of Gamma*_K (greedy reference, posterior-expected).

The ladder (ladder.py, seeds 60,000,000+, K = 2, 3) and the calibration (agents.py calib, seeds 50,000,000+,
K = 4) report only the MEAN posterior probability of the MAP function, s_post = mean_i p_MAP(o_i).  This script
re-runs exactly the same agents on exactly the same seeds (deterministic: the reported means are reproduced), keeps
the per-function values, and reports
  s_post, its standard error sd/sqrt(n), Gamma_lo = log2(s_post/s0) and its delta-method SE  se/(s_post ln 2),
  and the ceiling min(K, log2 1/s0).
s_post is a plug-in estimate (posterior under the 10^9-draw tabulated prior); it carries Monte-Carlo error and the
upward bias of a maximum over a tabulated posterior, so Gamma_lo is an ESTIMATE of a lower bound, not a bound.
Output: out/gamma_star_se.json.     python gamma_star_se.py [--workers 8]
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
from multiprocessing import Pool  # noqa: E402

import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import agents as AG  # noqa: E402
from common import sample_circuit  # noqa: E402

RUNS = {2: 60_000_000, 3: 60_000_000, 4: 50_000_000}   # seed bases of ladder.json (K=2,3) and calibration.json (K=4)


def job(args):
    K, seeds = args
    AG.table()
    out = []
    for s in seeds:
        _, tt, _ = sample_circuit(random.Random(s))
        r = AG.run_agent("greedy", K, lambda x: (tt >> x) & 1, random.Random(s + 7_000_000), do_synth=False)
        out.append(r["post_map"])
    return K, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    s0 = json.load(open(os.path.join(HERE, "out", "s0.json")))["s0"]
    AG.table()
    AG.Posterior().p1()
    jobs = [(K, list(range(b + i, b + min(i + 25, a.n)))) for K, b in RUNS.items() for i in range(0, a.n, 25)]
    vals = {}
    with Pool(a.workers) as P:
        for K, out in P.imap_unordered(job, jobs):
            vals.setdefault(K, []).extend(out)
    rows = []
    for K in sorted(vals):
        v = np.array(vals[K])
        m, se = float(v.mean()), float(v.std(ddof=1) / math.sqrt(len(v)))
        G, Gse = math.log2(m / s0), se / (m * math.log(2))
        rows.append({"K": K, "n": len(v), "seed_base": RUNS[K], "s_post": m, "s_post_se": se, "Gamma_lo_est": G,
                     "Gamma_lo_se": Gse, "Gamma_lo_ci95": [G - 1.96 * Gse, G + 1.96 * Gse],
                     "ceiling_bits": min(K, math.log2(1 / s0)), "gap_to_ceiling_bits": min(K, math.log2(1 / s0)) - G,
                     "gap_in_SE": (min(K, math.log2(1 / s0)) - G) / Gse})
        print(rows[-1], flush=True)
    json.dump({"s0": s0, "note": __doc__.split("Output:")[0].strip(), "rows": rows},
              open(os.path.join(HERE, "out", "gamma_star_se.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
