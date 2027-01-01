#!/usr/bin/env python3
"""P2c round-1 revision, review R1 M5: do the S2-affected players' results depend on the downloaded numpy?

The subjects' scratch directories (~/.hermes/cache/scratch/subjects/<player>/, outside the repository because they
contain bearer tokens) were copied to ~/.hermes/cache/scratch/p2c_r1/replay/<player>/, the player's own per-task
state files (observation histories, cached designs, submission records) were deleted, and the player's own
per-task driver was re-executed with the pre-installed Ubuntu interpreter and numpy 1.17.4
(`PYTHONNOUSERSITE=1 /usr/bin/python3`, i.e. WITHOUT the user-site numpy 1.24.4 / scipy 1.10.1 that the campaign
interpreter loaded), inside a network namespace with no network (`unshare -rn`).  Every referee call is answered
offline by replay_stub/sitecustomize.py from the revealed referee log: a query is answered only if it asks for the
same experiment as recorded at that position; a submission is compared with the recorded design.  Precomputed
tables that the players built before their first task (e.g. world/reading tables) were reused as produced in the
campaign; only the per-task decision pipeline (experiment choice and design) was re-executed.

Commands used (per player) are listed in COMMANDS below.  This script aggregates the replay records into
REPLAY.json (copied, with the records, into exp/p2x/numpy_replay/records/).
  python exp/p2x/numpy_replay/replay.py

Round 2 (review R2 item 3): run_r2.py completed h5aB2 (fn12-fn20) and h5bB1 (fn03-fn10) and replayed h5aB1
(fn02-fn10) with the numpy-only scipy stand-in scipy_shim/ (checked against scipy 1.10.1 by test_scipy_shim.py).
Each round-2 task ran in its own directory (runs_r2/<player>_<task>/); its record and log are copied to
records/r2/.  Where a task was replayed in both rounds, the round-2 record (a complete run) is used.
"""
import json
import os
import shutil
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.expanduser("~/.hermes/cache/scratch/p2c_r1/replay")
LOG = os.path.join(os.path.dirname(HERE), "revealed", "p2c", "referee_log.jsonl")
RUNS = os.path.expanduser("~/.hermes/cache/scratch/p2c_r1/runs_r2")
COMMANDS = {
    "h3bB2": "main.py fn13 ... fn20 (one invocation, as in the campaign; fn11-fn12 were played with earlier versions "
             "of main.py that the player edited afterwards, so they are not replayed)",
    "h5bB1": "for each of fn01-fn10: run_task.py <t> query (x3); run_task.py <t> design; run_task.py <t> submit",
    "h5aB2": "for each of fn11-fn20: step.py <t> submit",
    "h5aB1": "for each of fn02-fn10: auto.py <t> (round 2, with scipy_shim/ on PYTHONPATH; fn03-fn10 were played with "
             "auto.py in the campaign; fn02 was played by hand with the same functions (step2.run with the same topk "
             "rule, then best_design), so auto.py reproduces its decision sequence; fn01 was played with an earlier "
             "pipeline (step.py) that the player replaced, and is not replayed)",
}
STOPPED_R1 = ("The h5bB1 and h5aB2 replays (whose drivers start 15-16 worker processes per call) were stopped after "
           "fn01-fn02 (h5bB1) and fn11 (h5aB2) plus a prefix of the next task, to respect a host resource limit "
           "(<= 4 worker processes); a few hours of single-host CPU per player would complete them.")
NOTES = {
    "h5aB1": "uses scipy.sparse (csr_matrix, load_npz, row/column slicing, sums, sparse products), which the "
             "pre-installed Python lacks; round 2 replays it with scipy_shim/, a numpy-only stand-in for exactly these "
             "calls (see scipy_shim/README.md), so the check covers the numpy version AND the absence of scipy.",
    "h5bB2": "experiment selection, filtering and design search run in the player's own C programs (sel, filt, best); "
             "its numpy scripts (ver.py, chkw.py, tw.py, nf.py, retro.py, retro2.py, w20.py) were analyses that "
             "informed the manual submissions of fn14-fn20; they were re-run under numpy 1.17.4 and their printed "
             "outputs compared with the campaign transcript (see h5bB2_numpy_outputs).",
    "h2aB1": "not replayed (haiku-5-5; own virtual environment with downloaded numpy, S1); many ad-hoc scripts.",
    "h2aB2": "not replayed (haiku-5-5; incomplete player, 6 tasks).",
}


def main():
    rec_dir = os.path.join(HERE, "records")
    os.makedirs(rec_dir, exist_ok=True)
    log = defaultdict(lambda: {"q": 0, "s": 0})
    for line in open(LOG):
        r = json.loads(line)
        log[(r["player"], r["task"])]["q" if r["kind"] == "query" else "s"] += 1
    out = {"commands": COMMANDS, "notes": NOTES, "stopped_round1": STOPPED_R1, "players": {}}
    r2_dir = os.path.join(rec_dir, "r2")
    os.makedirs(r2_dir, exist_ok=True)
    for p in sorted(COMMANDS):
        recs = defaultdict(list)   # task -> list of record dicts
        src = {}
        f = os.path.join(SRC, p, "replay_record.jsonl")
        if os.path.exists(f):
            shutil.copy(f, os.path.join(rec_dir, f"{p}.jsonl"))
            for line in open(f):
                r = json.loads(line)
                if "task" in r:
                    recs[r["task"]].append(r)
                    src[r["task"]] = "round1"
        if os.path.isdir(RUNS):
            for d in sorted(os.listdir(RUNS)):
                if not d.startswith(p + "_"):
                    continue
                t = d.split("_", 1)[1]
                f2 = os.path.join(RUNS, d, "replay_record.jsonl")
                if not os.path.exists(f2):
                    continue
                shutil.copy(f2, os.path.join(r2_dir, f"{d}.jsonl"))
                lg = os.path.join(RUNS, d, "run.log")
                if os.path.exists(lg):
                    shutil.copy(lg, os.path.join(r2_dir, f"{d}.log"))
                recs[t] = [json.loads(line) for line in open(f2) if "task" in json.loads(line)]
                src[t] = "round2"
        if not recs:
            out["players"][p] = {"status": "missing"}
            continue
        per = {}
        for t, rs in recs.items():
            v = {"queries_matched": 0, "queries_diverged": 0, "submit": None, "source": src[t]}
            for r in rs:
                if r.get("ep") == "query":
                    v["queries_matched" if r["match"] else "queries_diverged"] += 1
                elif r.get("ep") == "submit":
                    v["submit"] = bool(r["match"])
            v["queries_recorded"] = log[(p, t)]["q"]
            per[t] = v
        tasks_full = [t for t, v in per.items() if v["submit"] and v["queries_diverged"] == 0 and
                      v["queries_matched"] == v["queries_recorded"]]
        out["players"][p] = {"tasks": dict(sorted(per.items())), "tasks_replayed": len(per),
                             "tasks_identical": len(tasks_full), "tasks_identical_list": sorted(tasks_full),
                             "tasks_diverged": sorted(t for t, v in per.items() if v["queries_diverged"] or
                                                      v["submit"] is False),
                             "queries_matched": sum(v["queries_matched"] for v in per.values()),
                             "queries_diverged": sum(v["queries_diverged"] for v in per.values()),
                             "submissions_identical": sum(bool(v["submit"]) for v in per.values())}
    # h5aB1: the campaign also kept the driver's printed output for fn04-fn10 (subjects/h5aB1/fnXX.log); compare it
    # line by line with the replay's output.  Compared: the lines the player's code computes (posterior size and best
    # design, myopic and look-ahead rankings, DESIGN); excluded: timing lines ('load ...') and the echoed referee
    # responses (QUERY/SUBMIT lines, which the offline stub renders slightly differently, e.g. no true-world reveal)
    subj = os.path.expanduser("~/.hermes/cache/scratch/subjects/h5aB1")
    cmp_ = {}
    for t in ["fn%02d" % i for i in range(4, 11)]:
        a, b = os.path.join(subj, t + ".log"), os.path.join(RUNS, "h5aB1_" + t, "run.log")
        if os.path.exists(a) and os.path.exists(b):
            keep = lambda L: [x.rstrip("\n") for x in L if not x.startswith(("load ", "$ ", "# exit", "QUERY ", "SUBMIT "))]
            ca, cb = keep(open(a)), keep(open(b))
            cmp_[t] = {"campaign_lines": len(ca), "replay_lines": len(cb),
                       "identical": sum(x == y for x, y in zip(ca, cb)), "all_identical": ca == cb}
    if cmp_:
        out["h5aB1_printed_output_vs_campaign"] = cmp_
    tot = {k: sum(d.get(k, 0) for d in out["players"].values()) for k in
           ("queries_matched", "queries_diverged", "submissions_identical", "tasks_identical")}
    out["totals"] = tot
    h = os.path.join(SRC, "h5bB2", "rerun_numpy117.txt")
    if os.path.exists(h):
        shutil.copy(h, os.path.join(rec_dir, "h5bB2_rerun_numpy117.txt"))
        out["h5bB2_numpy_outputs"] = "records/h5bB2_rerun_numpy117.txt (compare with records/h5bB2_campaign_outputs.json)"
    json.dump(out, open(os.path.join(HERE, "REPLAY.json"), "w"), indent=1)
    print(json.dumps({p: {k: v for k, v in d.items() if k != "tasks"} for p, d in out["players"].items()}, indent=1))


if __name__ == "__main__":
    main()
