"""Run reference agents offline (same deterministic simulator as the referee) on official tasks and/or
calibration instances.  Appends one JSON line per (kind, instance, seed) to data/refs.jsonl; resumable.
  python run_refs.py <kind: blind|random|greedy> <set: official|calib> <shard i> <n shards> [seed]
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import agents as A  # noqa: E402
import world as W  # noqa: E402

OUT = os.path.join(HERE, "data", "refs.jsonl")
CHECKPOINTS = [2, 4, 6, 8]


def instances(which):
    if which == "official":
        return json.load(open(os.path.join(HERE, "secrets", "tasks.json")))["tasks"]
    return json.load(open(os.path.join(HERE, "data", "calib_instances.json")))["tasks"]


def done_keys():
    s = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            r = json.loads(line)
            s.add((r["kind"], r["instance"], r["seed"]))
    return s


def main():
    kind, which, shard, nsh = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    seed = int(sys.argv[5]) if len(sys.argv) > 5 else 0
    inst = instances(which)
    s0 = json.load(open(os.path.join(HERE, "out", "s0.json")))
    sd = s0["s0_design"]
    s0_design = (tuple((W.PIPE_IDS.index(u["pipe"]), u["diameter_mm"]) for u in sd["upgrades"]), sd["pump_speed"], None)
    done = done_keys()
    for n, (iid, T) in enumerate(sorted(inst.items())):
        if n % nsh != shard or (kind, iid, seed) in done:
            continue
        rng = np.random.default_rng([seed, n, 7])
        t = time.time()
        r = A.run_agent(T["theta_index"], kind, max(CHECKPOINTS), rng, checkpoints=CHECKPOINTS, s0_design=s0_design)
        r.update({"instance": iid, "set": which, "seed": seed, "seconds": round(time.time() - t, 1)})
        r["designs"] = {str(k): v for k, v in r["designs"].items()}
        with open(OUT, "a") as f:
            f.write(json.dumps(r, default=lambda o: o.tolist() if hasattr(o, "tolist") else int(o)) + "\n")
        print(kind, iid, seed, {k: v["success"] for k, v in r["designs"].items()}, r["C_sizes"], r["seconds"],
              flush=True)


if __name__ == "__main__":
    main()
