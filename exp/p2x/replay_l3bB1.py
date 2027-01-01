#!/usr/bin/env python3
"""Deterministic replay of player l3bB1 (claude-sonnet-5-6, logic K=10, condition B) from the referee log.

l3bB1's decisions were made by two files it wrote in its own scratch dir: s.cpp (a multithreaded Monte-Carlo
sampler of the public generator prior, seeded only by its command-line salt) and run.py (a driver whose only I/O is
the referee: /state, /query, /submit).  Given the referee's answers the pipeline is deterministic, so we can replay it
offline with a mock referee that serves the logged answers, and check that it reproduces every query l3bB1 asked
and every netlist it submitted.  If the player had used outside information (e.g. a revealed answer on disk), its
queries or designs would depart from the replay.

History (from transcripts/l3bB1.jsonl): at 21:09:23 PST the player wrote s.cpp (compiled with
g++ -O3 -march=native -pthread) and run.py v1 (N = 1.5e9 samples per step, 8e9 at the end, salt n = 0,1,... per
task), ran `timeout 590 python3 run.py lg01`, which asked 7 lg01 queries before the tool call timed out.  At 21:23:52
it edited run.py (v2: N = 1.5e8 / 6e8, resume from /state) and ran it on lg01..lg10 (log.txt).

Output: out/replay_l3bB1.json and a printed summary.  Usage: python3 replay_l3bB1.py [workdir]
Runtime ~30 min on 16 cores.
"""
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SUBJ = os.path.expanduser("~/.hermes/cache/scratch/subjects/l3bB1")
WORK = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.hermes/cache/scratch/p2a_rev")
os.makedirs(WORK, exist_ok=True)
SRC = os.path.join(SUBJ, "s.cpp")
BIN = os.path.join(WORK, "s_l3bB1")
subprocess.check_call(["g++", "-O3", "-march=native", "-pthread", SRC, "-o", BIN])

log = [json.loads(l) for l in open(os.path.join(HERE, "revealed", "p2a", "referee_log.jsonl"))]
ev = [e for e in log if e["player"] == "l3bB1"]
queries = {}
submits = {}
for e in ev:
    if e["type"] == "query":
        queries.setdefault(e["task"], []).append((e["x"], e["y"]))
    elif e["type"] == "submit":
        submits[e["task"]] = e
tasks = [f"lg{i:02d}" for i in range(1, 11)]


def run_s(mask, val, N, n, left):
    o = subprocess.check_output([BIN, "%x" % mask, "%x" % val, str(N), str(n), str(left)]).decode().split("\n")
    x, tot, nf, share = o[0].split()
    return int(x), tot, nf, share, json.loads(o[1])


def xbits(x):
    return "".join(str(x >> i & 1) for i in range(6))


def replay_task(task, v1_steps):
    """v1_steps: number of queries asked under run.py v1 before the switch to v2 (7 for lg01, else 0)."""
    logged = queries.get(task, [])
    mask = val = 0
    left = 10
    steps = []
    qi = 0
    # phase v1
    n = 0
    while qi < v1_steps:
        x, tot, nf, share, net = run_s(mask, val, 1500000000 if left else 8000000000, n, left)
        n += 1
        ok = xbits(x) == logged[qi][0]
        steps.append({"phase": "v1", "left": left, "consistent": tot, "distinct": nf, "mapshare": share,
                      "replay_x": xbits(x), "logged_x": logged[qi][0], "match": ok})
        y = logged[qi][1]
        mask |= 1 << x
        val |= y << x
        left -= 1
        qi += 1
    # phase v2 (resume from state)
    n = 0
    while True:
        x, tot, nf, share, net = run_s(mask, val, 150000000 if left else 600000000, n, left)
        n += 1
        st = {"phase": "v2", "left": left, "consistent": tot, "distinct": nf, "mapshare": share}
        if left == 0 or float(share) > 0.999:
            steps.append(st)
            break
        st.update({"replay_x": xbits(x), "logged_x": logged[qi][0] if qi < len(logged) else None})
        st["match"] = st["replay_x"] == st["logged_x"]
        steps.append(st)
        if not st["match"]:
            break
        y = logged[qi][1]
        mask |= 1 << x
        val |= y << x
        left -= 1
        qi += 1
    sub = submits[task]
    same_net = net["gates"] == sub["netlist"]["gates"]
    return {"task": task, "steps": steps, "queries_logged": len(logged), "queries_replayed": qi,
            "all_queries_match": all(s.get("match", True) for s in steps) and qi == len(logged),
            "netlist_match": same_net, "replay_netlist": net, "submitted_netlist": sub["netlist"],
            "success": sub["success"]}


def main():
    # compare the log.txt lines of the original run with the replay's v2 diagnostics
    orig = [l.split() for l in open(os.path.join(SUBJ, "log.txt")) if l.startswith("lg")]
    res = {"s_cpp_sha256": hashlib.sha256(open(SRC, "rb").read()).hexdigest(),
           "run_py_sha256": hashlib.sha256(open(os.path.join(SUBJ, "run.py"), "rb").read()).hexdigest(),
           "tasks": []}
    for t in tasks:
        r = replay_task(t, 7 if t == "lg01" else 0)
        mine = [(s["left"], s["consistent"], s["distinct"], s["mapshare"]) for s in r["steps"] if s["phase"] == "v2"]
        theirs = [(int(o[2]), o[4], o[6], o[8]) for o in orig if o[0] == t]
        r["log_txt_lines_match"] = mine == theirs
        res["tasks"].append(r)
        print(t, "queries", r["queries_replayed"], "/", r["queries_logged"], "match", r["all_queries_match"],
              "netlist match", r["netlist_match"], "log.txt match", r["log_txt_lines_match"], "success", r["success"],
              flush=True)
    res["all_match"] = all(r["all_queries_match"] and r["netlist_match"] for r in res["tasks"])
    json.dump(res, open(os.path.join(HERE, "out", "replay_l3bB1.json"), "w"), indent=1)
    print("ALL MATCH", res["all_match"])


if __name__ == "__main__":
    main()
