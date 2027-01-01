#!/usr/bin/env python3
"""P2c round-2 revision (review R2 item 2): validate the Monte Carlo Bayes-design estimator on games whose exact
Bayes value is known.

The estimator used above the 1000-world cut-off (p2c_r1_post.mc_bayes, m = 300 as for the last 85 MC games) is
re-run, unchanged, on the n largest games that have an EXACT Bayes value (|C| <= 1000; post_exact.json).  For each
game we record
  exact     : the exact Bayes value (uniform on C; best of all 36,900 designs graded on all of C)
  mc_fullC  : the value on the full C of the design the MC procedure selects        (<= exact by definition)
  mc_out    : the held-out estimate reported for MC games (unbiased for the selected design's value)
  mc_in     : the in-sample value on the stage-B sample
This reproduces the referee's check (reviews/p2c/round2/R2.md, item 2) as a committed script.

  cd exp/p2x && nice -n 19 ../../.venv/bin/python p2c_r2_mccheck.py [n=14]
  -> out/analysis/hydraulics/p2c_r2_mccheck.json
"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p2c_r1_post as R  # noqa: E402

DST = os.path.join(R.OUTD, "p2c_r2_mccheck.json")


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 14
    cwd = os.getcwd()
    os.chdir(R.FL)
    import decomp_exact as DE  # noqa: E402  (in the fluids directory)
    post = json.load(open(os.path.join(R.OUTD, "post_exact.json")))
    tasks = json.load(open(os.path.join(R.HERE, "revealed", "p2c", "tasks.json")))["tasks"]
    hist, sub, _ = R.load_log()
    ex = sorted([r for r in post if r["exact"]], key=lambda r: -r["consistent"])[:n]
    out = []
    for r in ex:
        k = (r["player"], r["task"])
        C = DE.consistent(hist[k])
        t0 = time.time()
        m = R.mc_bayes(C, int(tasks[k[1]]["theta_index"]), [9, len(C)], 300, (sub.get(k) or {}).get("design"))
        o = dict(game=list(k), C=len(C), exact=r["p_bayes_uncond"], mc_out=m["mc_out"], mc_in=m["mc_in"],
                 mc_fullC=m["mc_fullC"], sec=round(time.time() - t0))
        print(o, flush=True)
        out.append(o)
    ex_ = np.array([o["exact"] for o in out])
    full = np.array([o["mc_fullC"] for o in out])
    mo = np.array([o["mc_out"] for o in out])
    mi = np.array([o["mc_in"] for o in out])
    summ = {"n_games": len(out), "C_range": [min(o["C"] for o in out), max(o["C"] for o in out)], "m": 300,
            "n_selected_equals_exact": int(np.sum(np.isclose(full, ex_, atol=1e-12))),
            "shortfall_fullC_mean": float(np.mean(ex_ - full)), "shortfall_fullC_max": float(np.max(ex_ - full)),
            "shortfall_fullC_range_when_short": [float(np.min((ex_ - full)[~np.isclose(full, ex_, atol=1e-12)]))
                                                 if (~np.isclose(full, ex_, atol=1e-12)).any() else 0.0,
                                                 float(np.max(ex_ - full))],
            "heldout_minus_exact_mean": float(np.mean(mo - ex_)),
            "heldout_minus_exact_sd": float(np.std(mo - ex_, ddof=1)),
            "n_insample_below_exact": int(np.sum(mi < ex_ - 1e-12)),
            "insample_minus_exact_mean": float(np.mean(mi - ex_))}
    os.chdir(cwd)
    json.dump({"games": out, "summary": summ}, open(DST, "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
