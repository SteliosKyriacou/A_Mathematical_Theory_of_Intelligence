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
"""
import json
import os
import shutil
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.expanduser("~/.hermes/cache/scratch/p2c_r1/replay")
LOG = os.path.join(os.path.dirname(HERE), "revealed", "p2c", "referee_log.jsonl")
COMMANDS = {
    "h3bB2": "main.py fn13 ... fn20 (one invocation, as in the campaign; fn11-fn12 were played with earlier versions "
             "of main.py that the player edited afterwards, so they are not replayed)",
    "h5bB1": "for each of fn01-fn10: run_task.py <t> query (x3); run_task.py <t> design; run_task.py <t> submit",
    "h5aB2": "for each of fn11-fn20: step.py <t> submit",
}
STOPPED = ("The h5bB1 and h5aB2 replays (whose drivers start 15-16 worker processes per call) were stopped after "
           "fn01-fn02 (h5bB1) and fn11 (h5aB2) plus a prefix of the next task, to respect a host resource limit "
           "(<= 4 worker processes); a few hours of single-host CPU per player would complete them.")
NOTES = {
    "h5aB1": "not re-executable under the pre-installed environment: its pipeline (exps.py, choose.py, step*.py) "
             "uses scipy.sparse (csr_matrix, load_npz), and the pre-installed Python has no scipy; scipy 1.10.1 was "
             "available only through the downloaded user-site packages.",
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
    out = {"commands": COMMANDS, "notes": NOTES, "stopped": STOPPED, "players": {}}
    for p in sorted(COMMANDS):
        f = os.path.join(SRC, p, "replay_record.jsonl")
        if not os.path.exists(f):
            out["players"][p] = {"status": "missing"}
            continue
        shutil.copy(f, os.path.join(rec_dir, f"{p}.jsonl"))
        per = defaultdict(lambda: {"queries_matched": 0, "queries_diverged": 0, "submit": None})
        for line in open(f):
            r = json.loads(line)
            if r.get("ep") == "query":
                per[r["task"]]["queries_matched" if r["match"] else "queries_diverged"] += 1
            elif r.get("ep") == "submit":
                per[r["task"]]["submit"] = bool(r["match"])
        for t, v in per.items():
            v["queries_recorded"] = log[(p, t)]["q"]
        tasks_full = [t for t, v in per.items() if v["submit"] and v["queries_diverged"] == 0 and
                      v["queries_matched"] == v["queries_recorded"]]
        out["players"][p] = {"tasks": dict(sorted(per.items())), "tasks_replayed": len(per),
                             "tasks_identical": len(tasks_full),
                             "queries_matched": sum(v["queries_matched"] for v in per.values()),
                             "queries_diverged": sum(v["queries_diverged"] for v in per.values()),
                             "submissions_identical": sum(bool(v["submit"]) for v in per.values())}
    h = os.path.join(SRC, "h5bB2", "rerun_numpy117.txt")
    if os.path.exists(h):
        shutil.copy(h, os.path.join(rec_dir, "h5bB2_rerun_numpy117.txt"))
        out["h5bB2_numpy_outputs"] = "records/h5bB2_rerun_numpy117.txt (compare with records/h5bB2_campaign_outputs.json)"
    json.dump(out, open(os.path.join(HERE, "REPLAY.json"), "w"), indent=1)
    print(json.dumps({p: {k: v for k, v in d.items() if k != "tasks"} for p, d in out["players"].items()}, indent=1))


if __name__ == "__main__":
    main()
