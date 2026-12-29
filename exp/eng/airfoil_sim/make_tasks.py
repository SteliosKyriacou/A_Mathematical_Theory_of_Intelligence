"""Generate the task set as01..as24 of the airfoil simulator-budget family -> tasks.json (chmod 600).

Pilot/public set (no environment): task i uses numpy.default_rng(2027 + 900 + i); written to secrets/tasks.json
(git-ignored; this family keeps every answer file out of the repository).
Fresh private set: run through ./fresh_set.py (commit-reveal protocol of exp/eng/fresh_set.py), which sets
MTI_TASK_SEED and MTI_TASKS_OUT; task i then uses the 64-bit seed of exp/eng/taskseed.py and the key goes to the
private directory.  Specs are drawn from the prior documented in asim.py (rejection on feasibility); the secret
part of each task is the optimum (cd_star, the optimal designs) -- nothing in a task is hidden from the player
except the simulator's answers, so tasks.json holds only the spec, its seed and the oracle solution.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import asim as C  # noqa: E402
import taskseed as TS  # noqa: E402


VARIANT = os.environ.get("MTI_VARIANT", "known")   # known | hidden (Ncrit hidden, uniform prior; /experiment channel)
assert VARIANT in ("known", "hidden")


def make(n=C.N_TASKS):
    tasks = {}
    for i in range(1, n + 1):
        seed = TS.task_seed(C.FAMILY, i, C.SEED_BASE + C.FAMILY_OFFSET + i)
        spec, tries = C.draw_spec(np.random.default_rng(seed))
        ok = C.success_vector(spec, spec["flow_index"])
        opt = [C.design_dict(int(d)) for d in np.flatnonzero(ok)]
        tasks[f"{C.PREFIX}{i:02d}"] = {"seed": int(seed), "spec": spec, "rejection_tries": tries,
                                       "n_successful_designs": int(ok.sum()), "successful_designs": opt}
        if VARIANT == "hidden":
            tasks[f"{C.PREFIX}{i:02d}"]["hidden_ncrit"] = True
    return tasks


if __name__ == "__main__":
    tasks = make()
    out = {"family": C.FAMILY, "variant": VARIANT, "eps": C.EPS, "n_designs": C.NDES, "tasks": tasks, "provenance": TS.provenance()}
    p = TS.tasks_path(HERE)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump(out, f, indent=1)
    os.chmod(p, 0o600)
    print(f"wrote {p}: {len(tasks)} tasks; successful designs per task:",
          [v["n_successful_designs"] for v in tasks.values()])
