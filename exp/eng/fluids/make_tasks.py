"""Generate the 20 official FLUIDS tasks fn01..fn20 (+ optional calibration instances).

Task i: rng = numpy default_rng(2027 + 400 + i); draw theta uniformly from the 163,800 enumerated worlds until
the world is FEASIBLE (some admissible design - any of the 900 upgrade sets x 41 pump speeds - meets the spec),
i.e. theta ~ prior conditioned on feasibility.  Calibration instance i (reference agents only, never served):
seed 2027 + 400 + 5000 + i.
  python make_tasks.py              -> secrets/tasks.json (chmod 600, dir chmod 700)
  python make_tasks.py calib N      -> data/calib_instances.json
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import taskseed as TS  # noqa: E402
import design_opt as DO  # noqa: E402
import world as W  # noqa: E402

SEED_BASE, FAMILY_OFFSET = 2027, 400
N_TASKS = 20
K_BUDGET = 8
SETS = DO.all_upgrade_sets()


def n_ok_designs(theta):
    UV = np.array([W.upgrade_vector(u) for u in SETS])
    ok = W.evaluate_grid(np.full(len(SETS), theta), UV, W.DESIGN_SPEEDS, [0])[:, :, 0]
    return int(ok.sum()), ok


def make_instance(seed):
    rng = np.random.default_rng(seed)
    draws = 0
    while True:
        draws += 1
        th = int(rng.integers(W.N_THETA))
        n, ok = n_ok_designs(th)
        if n > 0:
            j, s = np.argwhere(ok)[0]
            return {"theta_index": th, "theta": W.theta_summary(th), "seed": seed, "draws": draws,
                    "n_ok_designs": n, "frac_ok_designs": n / ok.size}


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "official"
    if which == "official":
        tasks = {}
        for i in range(1, N_TASKS + 1):
            tid = f"fn{i:02d}"
            tasks[tid] = make_instance(TS.task_seed("fluids", i, SEED_BASE + FAMILY_OFFSET + i))
            print(tid, tasks[tid]["theta_index"], tasks[tid]["draws"], tasks[tid]["n_ok_designs"], flush=True)
        fn = TS.tasks_path(HERE)
        out = {"family": "fluids", "K": K_BUDGET, "tasks": tasks}
        if TS.fresh():
            out["provenance"] = TS.provenance()
        with open(fn, "w") as f:
            json.dump(out, f, indent=1)
        os.chmod(fn, 0o600)
    else:
        n = int(sys.argv[2])
        inst = {}
        for i in range(1, n + 1):
            inst[f"k{i:03d}"] = make_instance(SEED_BASE + FAMILY_OFFSET + 5000 + i)
        os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
        with open(os.path.join(HERE, "data", "calib_instances.json"), "w") as f:
            json.dump({"K": K_BUDGET, "tasks": inst}, f, indent=1)
        print("calib", n)


if __name__ == "__main__":
    main()
