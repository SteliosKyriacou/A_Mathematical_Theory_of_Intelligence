#!/usr/bin/env python3
"""Reference agents (exp/eng/airfoil_sim/references.py) on the fresh private airfoil_sim set p4a.

Output: exp/p4/out/airfoil_p4a_refs.json (set-level curves: random exact, theory-ranked, GP-BO plain / theory mean,
coarse sweep + fine; s0_tat on the set) and, per task, the private file secrets/private/p4a/refs_per_task.json
(per-task outcomes reveal answer-key information; published with the reveal).
Usage: nice python exp/p4/fresh_refs.py [workers=4]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AS = os.path.join(os.path.dirname(HERE), "eng", "airfoil_sim")
sys.path.insert(0, AS)
import asim as C  # noqa: E402
import references as R  # noqa: E402

PRIV = os.path.join(AS, "secrets", "private", "p4a")

if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    tasks = C.load_tasks(os.path.join(PRIV, "tasks.json"))["tasks"]
    ids = sorted(tasks)
    summ, rows = R.evaluate([tasks[t]["spec"] for t in ids], R.fit_hyper(), workers)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    json.dump({"set": "airfoil_sim p4a (fresh, 24 tasks)", "ladder": R.LADDER, "summary": summ},
              open(os.path.join(HERE, "out", "airfoil_p4a_refs.json"), "w"), indent=1)
    per = {t: {k: r[k] for k in ("n_adm", "n_success", "tat_rank_first", "mf_first_fine", "tat_rank", "bo_tat",
                                 "bo_plain", "random")} for t, r in zip(ids, rows)}
    json.dump(per, open(os.path.join(PRIV, "refs_per_task.json"), "w"), indent=1)
    print(json.dumps({k: summ[k] for k in ("s0_tat", "n_tasks", "tat_rank_calls_to_first_success")}, indent=1))
    for a in ("tat_rank", "bo_tat", "bo_plain", "random", "mf_dense"):
        print(a, summ[a]["s"])
