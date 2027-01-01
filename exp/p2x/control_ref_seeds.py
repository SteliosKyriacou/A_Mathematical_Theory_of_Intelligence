"""P2b control: seed distribution of the information-greedy reference on the revealed set (review round 1, M1/M2).

The reference (exp/eng/control/agents.py greedy_post, unchanged code) is stochastic: its MCMC particle posterior drives
both the experiment choice and the final posterior design.  The recorded reference run (ladders.py seeds,
104729 n + 13 K + 99) is one draw.  This script re-runs it with R = 10 further seeds per plant and budget
(seed = 555000 rep + 104729 n + 13 K, rep = 1..10; reps 1-2 are the seeds the round-1 referee used) at K = 2 and 3.
Each record keeps the queries, observations, submitted design, realized success and the reference's own in-sample
posterior estimate post_success (used for the calibration check).

Reps 1-2 were run by the round-1 referee with the same code (~/.hermes/cache/scratch/p2b_refvar.py); `import` copies
those records (task, K, seed, success, post_success, queries; observations recomputed, the experiments being exact)
into ref_seeds.jsonl with source="referee".  Reps 3..R are run here.

usage: nice -n 19 .venv/bin/python exp/p2x/control_ref_seeds.py import <p2b_refvar.jsonl>
       nice -n 19 .venv/bin/python exp/p2x/control_ref_seeds.py [n_proc] [rep_lo] [rep_hi]
       -> exp/p2x/out/analysis/control/ref_seeds.jsonl (resumable)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "analysis", "control", "ref_seeds.jsonl")


def job(a):
    os.environ["NUMBA_NUM_THREADS"] = "1"
    sys.path.insert(0, os.path.join(HERE, "..", "eng", "control"))
    import agents as AG
    iid, inst, K, rep, seed = a
    r = AG.run_one(("set", iid, inst, "greedy_post", K, seed))
    return dict(task=iid, K=K, rep=rep, seed=seed, success=bool(r["success"]), post_success=r.get("post_success"),
                design=r["design"], queries=r["queries"], obs=r["obs"], secs=r["secs"], source="this script")


def do_import(path):
    sys.path.insert(0, os.path.join(HERE, "..", "eng", "control"))
    import plant as PL
    tasks = json.load(open(os.path.join(HERE, "revealed", "p2b", "tasks.json")))["tasks"]
    tasks = dict(tasks) if isinstance(tasks, list) else tasks
    with open(OUT, "a") as f:
        for r in map(json.loads, open(path)):
            if r["agent"] != "greedy_post":
                continue
            n = sorted(tasks).index(r["task"])
            rep = (r["seed"] - 104729 * n - 13 * r["K"]) // 555000
            obs = [PL.experiment(tasks[r["task"]]["theta"], q) for q in r["queries"]]
            f.write(json.dumps(dict(task=r["task"], K=r["K"], rep=int(rep), seed=r["seed"], success=r["success"],
                                    post_success=r["post"], design=None, queries=r["queries"], obs=obs, secs=None,
                                    source="referee")) + "\n")


def main():
    if sys.argv[1] == "import":
        return do_import(sys.argv[2])
    nproc = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    lo = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    hi = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    tasks = json.load(open(os.path.join(HERE, "revealed", "p2b", "tasks.json")))["tasks"]
    tasks = dict(tasks) if isinstance(tasks, list) else tasks
    done = set()
    if os.path.exists(OUT):
        done = {(r["task"], r["K"], r["rep"]) for r in map(json.loads, open(OUT))}
    jobs = []
    for rep in range(lo, hi + 1):
        for K in (3, 2):
            for n, (iid, inst) in enumerate(sorted(tasks.items())):
                if (iid, K, rep) not in done:
                    jobs.append((iid, inst, K, rep, 555000 * rep + 104729 * n + 13 * K))
    print(len(jobs), "jobs", flush=True)
    import multiprocessing as mp
    with mp.get_context("fork").Pool(nproc) as pool, open(OUT, "a") as f:
        for r in pool.imap_unordered(job, jobs):
            f.write(json.dumps(r) + "\n"); f.flush()
            print(r["task"], r["K"], r["rep"], r["success"], r["secs"], flush=True)


if __name__ == "__main__":
    main()
