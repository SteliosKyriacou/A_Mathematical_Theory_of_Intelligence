"""P2b control: acquisition of the information-greedy REFERENCE on the revealed set, on the same footing as the players.

Re-runs the reference (exp/eng/control/agents.py greedy_post, with the seeds of exp/p2x/ladders.py control --which set,
so the runs reproduce the revealed reference records exactly) at K = 2 and 3 on the 20 p2b plants, then feeds its
observations to the same converter as control_acq.py (fresh 64-particle posterior, posterior-optimal grid design).
This separates the reference's experiment choice from its final posterior step.

usage: .venv/bin/python exp/p2x/control_ref_acq.py [n_proc]  -> exp/p2x/out/analysis/control/ref_acq.jsonl
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "out", "analysis", "control", "ref_acq.jsonl")


def job(args):
    iid, inst, K, seed = args
    sys.path.insert(0, os.path.join(HERE, "..", "eng", "control"))
    import agents as AG
    import control_acq as CA
    r = AG.run_one(("set", iid, inst, "greedy_post", K, seed))
    g = dict(player=f"ref_K{K}", task=iid, theta=inst["theta"], Ts=inst["Ts"],
             qo=list(zip(r["queries"], r["obs"])), design=r["design"], success=r["success"])
    a = CA.work(g)
    a.update(K=K, ref_success=bool(r["success"]), ref_design=r["design"], ref_post_success=r.get("post_success"),
             queries=r["queries"], obs=r["obs"])
    return a


def main():
    nproc = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    tasks = json.load(open(os.path.join(HERE, "revealed", "p2b", "tasks.json")))["tasks"]
    tasks = dict(tasks) if isinstance(tasks, list) else tasks
    done = set()
    if os.path.exists(OUT):
        done = {(json.loads(l)["task"], json.loads(l)["K"]) for l in open(OUT)}
    jobs = []
    for K in (2, 3):
        for n, (iid, inst) in enumerate(sorted(tasks.items())):
            if (iid, K) not in done:
                jobs.append((iid, inst, K, 104729 * n + 13 * K + 99))     # seeds of ladders.py control --which set
    print(len(jobs), "jobs", flush=True)
    import multiprocessing as mp
    with mp.get_context("fork").Pool(nproc) as pool, open(OUT, "a") as f:
        for r in pool.imap_unordered(job, jobs):
            f.write(json.dumps(r) + "\n"); f.flush()
            print(r["task"], r["K"], r["ref_success"], r["acq_post"], r["acq_true"], r["secs"], flush=True)


if __name__ == "__main__":
    main()
