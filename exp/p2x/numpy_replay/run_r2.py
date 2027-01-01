#!/usr/bin/env python3
"""P2c round-2 revision (review R2 item 3): complete the numpy-1.17.4 replays of h5aB2 (fn12-fn20) and h5bB1
(fn03-fn10), and replay h5aB1 (fn01-fn10) with a numpy-only stand-in for scipy.sparse (scipy_shim/, see its README).

Same protocol as round 1 (replay.py docstring): each task is re-executed in a fresh copy of the player's replay
directory (~/.hermes/cache/scratch/p2c_r1/replay/<player>/, per-task state files removed), with
`PYTHONNOUSERSITE=1 /usr/bin/python3` (numpy 1.17.4, no user-site numpy/scipy), inside `unshare -rn` (no network),
under `nice -n 19`, every referee call answered offline by replay_stub/sitecustomize.py.  New in round 2:
  * one directory per task (runs_r2/<player>_<task>/) so that tasks can run concurrently without sharing the
    stub's position file;
  * every multiprocessing pool a player opens is capped at REPLAY_MAX_PROCS processes by the stub (the drivers'
    chunking does not depend on the pool size and results are collected with order-preserving Pool.map, so this
    does not change any value), and BLAS threads are set to 1;
  * for h5aB1, scipy_shim/ is put on PYTHONPATH (ahead of nothing else: the pre-installed Python has no scipy).

The h5aB1 replay directory (~/.hermes/cache/scratch/p2c_r1/replay/h5aB1/) is a copy of the player's scratch directory
without its per-task state (fnXX.json observation histories, fnXX_submit.json, fnXX.log, fn01_s*.log); its
precomputed tables M.npz (world x design success matrix) and R.npy (readings of every world under every experiment,
7 GB) are symlinked read-only.

  python run_r2.py <player> [tasks...] [--slots N] [--procs P]
Writes runs_r2/<player>_<task>/replay_record.jsonl and run.log; replay.py aggregates them.
"""
import argparse
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.expanduser("~/.hermes/cache/scratch/p2c_r1/replay")
RUNS = os.path.expanduser("~/.hermes/cache/scratch/p2c_r1/runs_r2")
LOG = os.path.join(os.path.dirname(HERE), "revealed", "p2c", "referee_log.jsonl")
TASKS = {"h5aB2": ["fn%02d" % i for i in range(12, 21)],
         "h5bB1": ["fn%02d" % i for i in range(3, 11)],
         "h5aB1": ["fn%02d" % i for i in range(1, 11)]}
# per-task command sequences (the player's own drivers, as used in the campaign)
CMDS = {"h5aB2": lambda t: [["step.py", t, "submit"]],
        "h5bB1": lambda t: [["run_task.py", t, "query"]] * 3 + [["run_task.py", t, "design"], ["run_task.py", t, "submit"]],
        "h5aB1": lambda t: [["auto.py", t]]}
# per-task state written by the players (removed before a task is replayed)
STATE_PREFIX = ("hist_", "design_", "result_", "rlog_", "log_", "rrun_", "replay_record", ".replay_state", "run.log")


def prepare(player, task):
    d = os.path.join(RUNS, "%s_%s" % (player, task))
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(os.path.join(SRC, player), d, symlinks=True)
    for f in os.listdir(d):
        if f.startswith(STATE_PREFIX):
            os.remove(os.path.join(d, f))
    return d


def n_done_queries(d):
    f = os.path.join(d, "replay_record.jsonl")
    if not os.path.exists(f):
        return 0
    import json
    return sum(1 for line in open(f) if json.loads(line).get("ep") == "query" and json.loads(line).get("match"))


def run_task(player, task, procs, resume=False):
    """resume=True continues a task whose driver sequence was interrupted between commands (h5bB1: the per-query
    commands already answered are skipped; the directory and its state are kept)."""
    d = os.path.join(RUNS, "%s_%s" % (player, task)) if resume else prepare(player, task)
    cmds = CMDS[player](task)
    if resume:
        assert player == "h5bB1", "resume is only implemented for h5bB1's per-query command sequence"
        cmds = cmds[n_done_queries(d):]
    pp = [os.path.join(HERE, "replay_stub")]
    if player == "h5aB1":
        pp.append(os.path.join(HERE, "scipy_shim"))
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ["HOME"], "LANG": "C.UTF-8", "PYTHONNOUSERSITE": "1",
           "PYTHONPATH": ":".join(pp), "REPLAY_PLAYER": player, "REPLAY_LOG": LOG,
           "REPLAY_RECORD": os.path.join(d, "replay_record.jsonl"), "REPLAY_MAX_PROCS": str(procs),
           "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    t0 = time.time()
    with open(os.path.join(d, "run.log"), "a" if resume else "w") as lg:
        for c in cmds:
            lg.write("$ %s\n" % " ".join(c)); lg.flush()
            r = subprocess.run(["nice", "-n", "19", "unshare", "-rn", "/usr/bin/python3"] + c, cwd=d, env=env,
                               stdout=lg, stderr=subprocess.STDOUT)
            lg.write("# exit %d after %.0f s\n" % (r.returncode, time.time() - t0)); lg.flush()
            if r.returncode != 0:
                break
    print("%s %s done in %.0f s" % (player, task, time.time() - t0), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("player")
    ap.add_argument("tasks", nargs="*")
    ap.add_argument("--slots", type=int, default=1)
    ap.add_argument("--procs", type=int, default=1)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    tasks = a.tasks or TASKS[a.player]
    os.makedirs(RUNS, exist_ok=True)
    with ThreadPoolExecutor(a.slots) as ex:
        list(ex.map(lambda t: run_task(a.player, t, a.procs, a.resume), tasks))


if __name__ == "__main__":
    sys.exit(main())
