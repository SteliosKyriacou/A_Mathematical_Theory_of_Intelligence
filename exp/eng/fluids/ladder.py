"""Budget ladder K = 0..8 for the HYDRAULICS family with the corrected reference design (round-2 revision).

Information-greedy reference (agents.greedy_query; unchanged experiment choice) on the 20 official and 40
calibration tasks; at every K = 1..8 the design is
  * the EXACT Bayes design over all 36,900 designs on the feasibility-conditioned consistent set when the set has
    at most EXACT_MAX worlds (every world graded against every design; review R1 M1(b)), else
  * the subsampled agents.posterior_design routine (as in round 1).
Recorded per (task, K): realized success, |C|, and the posterior success of the design (exact when computed).
K = 0 is the blind design (out/s0.json).  Shards are resumable:
  python ladder.py <official|calib> <shard> <n_shards>   -> data/ladder.jsonl
  python ladder.py summary                               -> out/ladder.json
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import agents as AG  # noqa: E402
import decomp_exact as DE  # noqa: E402
import world as W  # noqa: E402

DATA = os.path.join(HERE, "data", "ladder.jsonl")
EXACT_MAX = 300
KS = list(range(1, 9))


def run(which, shard, nsh):
    inst = (json.load(open(os.path.join(HERE, "secrets", "tasks.json")))["tasks"] if which == "official"
            else json.load(open(os.path.join(HERE, "data", "calib_instances.json")))["tasks"])
    done = set()
    if os.path.exists(DATA):
        done = {(json.loads(line)["set"], json.loads(line)["instance"]) for line in open(DATA)}
    for n, (iid, T) in enumerate(sorted(inst.items())):
        if n % nsh != shard or (which, iid) in done:
            continue
        theta = int(T["theta_index"])
        rng = np.random.default_rng([11, n, 7])
        t0 = time.time()
        C = AG.ALL_THETA
        rec = {"set": which, "instance": iid, "theta": theta, "K": {}}
        for K in KS:
            closed, speed, tcv, node = AG.greedy_query(C, rng)
            obs = int(W.observe(np.array([theta]), closed, speed, tcv, node)[0])
            C = C[W.observe(C, closed, speed, tcv, node) == obs]
            if len(C) <= EXACT_MAX:
                e = DE.exact_post(C, None, theta)
                r = {"C": int(len(C)), "exact": True, "success": e["bayes_design_success_on_truth"],
                     "p_post": e["p_bayes_cond"], "f_C": e["f_C"]}
            else:
                U, sp, val = AG.posterior_design(C, rng)
                ok, _ = W.evaluate_design(np.array([theta]), U, sp, 0)
                r = {"C": int(len(C)), "exact": False, "success": bool(ok[0]), "p_post_routine_uncond": float(val)}
            rec["K"][K] = r
        rec["seconds"] = round(time.time() - t0, 1)
        with open(DATA, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(which, iid, {k: (v["C"], int(v["success"])) for k, v in rec["K"].items()}, rec["seconds"], flush=True)


def summary():
    rows = [json.loads(line) for line in open(DATA)]
    s0 = json.load(open(os.path.join(HERE, "out", "s0.json")))["s0"]
    ex = os.path.join(HERE, "out", "s0_exact.json")
    if os.path.exists(ex):
        s0 = json.load(open(ex))["s0_exact"]
    refs = [json.loads(line) for line in open(os.path.join(HERE, "data", "refs.jsonl"))]
    out = {"s0": s0, "sets": {}}
    for which in ("official", "calib"):
        rs = [r for r in rows if r["set"] == which]
        blind = [r for r in refs if r["kind"] == "blind" and r["set"] == which]
        lad = [{"K": 0, "n": len(blind), "s": float(np.mean([b["designs"]["0"]["success"] for b in blind])) if blind else None,
                "ceiling": min(1.0, s0)}]
        for K in KS:
            v = [r["K"][str(K)] for r in rs]
            if not v:
                continue
            post = [x["p_post"] for x in v if x["exact"]]
            lad.append({"K": K, "n": len(v), "s": float(np.mean([x["success"] for x in v])),
                        "median_C": float(np.median([x["C"] for x in v])),
                        "exact_fraction": float(np.mean([x["exact"] for x in v])),
                        "s_post_exact_mean": float(np.mean(post)) if len(post) == len(v) else None,
                        "ceiling": min(1.0, 16 ** K * s0)})
        out["sets"][which] = lad
    json.dump(out, open(os.path.join(HERE, "out", "ladder.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "summary":
        summary()
    else:
        run(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
