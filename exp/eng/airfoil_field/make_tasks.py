#!/usr/bin/env python3
"""Task sets of the P2e hydrofoil family: hf01..hf20 (one set; the budget tiers K = 1 and K = 3 are served to
different players on the same tasks).

Task i uses numpy.default_rng(seed), seed = 2027 + 1500 + i (public pilot seeds; taskseed.task_seed replaces it by a
private seed under fresh_set.py).  Per task: spec from the spec prior (world.draw_spec_raw) with cm_max from the
reference section in the nominal flow (simlayer.cm_max, live XFOIL), hidden world from the prior (world.PRIOR).
No conditioning on feasibility (realistic requirements; feasibility is reported by the references).
Output: secrets/tasks.json (git-ignored; pilot set, regenerable) or the private directory of a fresh set.
"""
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import taskseed  # noqa: E402

import simlayer as SL  # noqa: E402
import world as W  # noqa: E402

FAMILY = "airfoil_field"
N = 20
PREFIX, OFFSET = "hf", 1500


def make(n=N, prefix=PREFIX, offset=OFFSET, refp=None):
    refp = refp or SL.RefPolars()
    tasks = {}
    for i in range(1, n + 1):
        seed = taskseed.task_seed(FAMILY, i, 2027 + offset + i)
        rng = np.random.default_rng(seed)
        spec = W.draw_spec_raw(rng)
        spec["cm_max"] = SL.cm_max(spec, refp)
        w = W.sample_worlds(rng, 1)[0]
        w = {k: round(x, 6) for k, x in w.items()}
        d = W.derived(spec, w)
        tasks[f"{prefix}{i:02d}"] = {"spec": spec, "world": w,
                                     "derived": {k: (round(x, 6) if isinstance(x, float) else x) for k, x in d.items()}}
    return tasks


def main():
    tasks = make()
    out = taskseed.out_dir(HERE)
    path = os.path.join(out, "tasks.json")
    W.save_json({"family": FAMILY, "fresh": taskseed.fresh(), "tasks": tasks}, path)
    print(f"{len(tasks)} tasks -> {path}")
    for t, v in tasks.items():
        d = v["derived"]
        print(t, {k: v["spec"][k] for k in ("chord", "v_nom", "cl_nom", "lift_per_span", "t_spar", "cm_max")},
              "Re %.2e cl_req %.3f cl_req_to %.3f sigma %.2f" % (d["re"], d["cl_req"], d["cl_req_to"], d["sigma"]))


if __name__ == "__main__":
    main()
