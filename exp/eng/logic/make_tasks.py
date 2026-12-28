"""Generate the 20 hidden tasks lg01..lg20 (seed 2027 + 600 + task number) -> secrets/tasks.json (chmod 600)."""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import taskseed as TS  # noqa: E402
from common import (FAMILY_OFFSET, G_MAX, K_QUERIES, N_TASKS, PREFIX, SEED_BASE, deps, eval_netlist,  # noqa: E402
                    sample_circuit, to_json, N_IN)

if __name__ == "__main__":
    tasks = {}
    for t in range(1, N_TASKS + 1):
        seed = TS.task_seed("logic", t, SEED_BASE + FAMILY_OFFSET + t)
        gates, tt, tries = sample_circuit(random.Random(seed))
        assert eval_netlist(gates, N_IN + len(gates) - 1) == tt
        tasks[f"{PREFIX}{t:02d}"] = dict(seed=seed, tt=f"{tt:016x}", gen_size=len(gates), deps=deps(tt),
                                         circuit=to_json(gates), rejection_tries=tries)
    out = dict(K=K_QUERIES, G=G_MAX, tasks=tasks, provenance=TS.provenance()) if TS.fresh() else dict(K=K_QUERIES, G=G_MAX, tasks=tasks)
    p = TS.tasks_path(HERE)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump(out, f, indent=1)
    os.chmod(p, 0o600)
    print(f"wrote {p}: {len(tasks)} tasks; deps sizes:", [len(v["deps"]) for v in tasks.values()])
