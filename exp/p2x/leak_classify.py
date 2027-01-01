#!/usr/bin/env python3
"""Classify the hits of leak_scan.py (round-1 review M1).  Reads out/leak_scan.json, writes
out/leak_classification.json and prints a summary.

(1) Early answer appearances: for every (player, answer) whose truth-table hex first appears in the player's context
    before the player's own submission of that task (or for a task it never played), find the message, classify its
    source, and for noiseless own-task cases check that the hex is consistent with every answer the player had received
    for that task by then and give its rank by prior probability among the consistent functions (noisy: rank by
    posterior under the flip likelihood).  A candidate the player's own sampler printed is expected to be consistent
    and highly ranked; a hex copied from a leaked key need not be.
(2) Accesses outside the player's directory: the manual classification of every tool-call and scratch-code hit,
    recorded here so the sensitivity analysis can read it.
"""
import datetime as dt
import json
import os
import re

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
L = json.load(open(os.path.join(HERE, "out", "leak_scan.json")))
T = {s: json.load(open(os.path.join(HERE, "revealed", s, "tasks.json")))["tasks"] for s in ("p2a", "p2an")}
S = json.load(open(os.path.join(HERE, "transcripts", "sessions.json")))["sessions"]
z = np.load(os.path.join(os.path.dirname(HERE), "eng", "logic", "out", "prior_table.npz"))
U, C = z["u"], z["c"].astype(np.float64)
EPS = 0.1


def ts(s):
    return dt.datetime.fromisoformat(s).timestamp()


Q = {}
for s in ("p2a", "p2an"):
    for l in open(os.path.join(HERE, "revealed", s, "referee_log.jsonl")):
        e = json.loads(l)
        if e["type"] == "query":
            Q.setdefault((e["player"], s, e["task"]), []).append((ts(e["ts"]), e["row"], int(e["y"])))


def rank_given(player, s, task, hexs, t):
    obs = [(r, y) for (tq, r, y) in Q.get((player, s, task), []) if tq <= t + 1]
    f = int(hexs, 16)
    if s == "p2a":
        mask = val = 0
        for r, y in obs:
            mask |= 1 << r
            val |= y << r
        consistent = (f & mask) == val
        sel = (U & np.uint64(mask)) == np.uint64(val)
        cs = C[sel]
        uu = U[sel]
        k = np.searchsorted(U, np.uint64(f))
        cf = C[k] if k < len(U) and U[k] == np.uint64(f) else 0.0
        rank = int(np.sum(cs > cf)) + 1
        return dict(n_obs=len(obs), consistent=bool(consistent), rank_among_consistent=rank,
                    n_consistent=int(sel.sum()), post=float(cf / cs.sum()) if cs.sum() else None)
    # noisy: log-likelihood with flips
    ll = np.zeros(len(U))
    for r, y in obs:
        b = ((U >> np.uint64(r)) & np.uint64(1)).astype(np.int8)
        ll += np.where(b == y, np.log(1 - EPS), np.log(EPS))
    lp = np.log(C) + ll
    k = np.searchsorted(U, np.uint64(f))
    lf = lp[k] if k < len(U) and U[k] == np.uint64(f) else -np.inf
    w = np.exp(lp - lp.max())
    mism = sum(1 for r, y in obs if ((f >> r) & 1) != y)
    return dict(n_obs=len(obs), mismatches=mism, rank_posterior=int(np.sum(lp > lf)) + 1,
                post=float(np.exp(lf - lp.max()) / w.sum()))


cache = {}


def msgs(p):
    if p not in cache:
        out = []
        for lab, m in S.items():
            if m["player"] == p:
                out += [json.loads(l) for l in open(os.path.join(HERE, "transcripts", lab + ".jsonl"))]
        cache[p] = out
    return cache[p]


early = []
for x in L["context"]:
    if not x["before_own_submit"]:
        continue
    h = T[x["set"]][x["task"]]["tt"]
    src, snippet = "unknown", ""
    for m in msgs(x["player"]):
        c = m.get("content") or ""
        i = c.lower().find(h)
        if i < 0:
            c = str(m.get("tool_calls") or "")
            i = c.lower().find(h)
        if i >= 0:
            snippet = c[max(0, i - 200):i + 40]
            pre = c[max(0, i - 40):i]
            if "your_truth_table_hex" in pre:
                src = "own_design_tt (submit response for another task)"
            elif '"truth_table_hex' in pre or "truth_table_hex\\\\\": \\\\\"" in pre:
                src = "reveal of the player's own submitted task (same function in the other set)"
            else:
                src = "output of the player's own program (candidate / posterior list)"
            break
    rec = dict(x, source=src, snippet=snippet)
    if x["own_task"]:
        rec["check"] = rank_given(x["player"], x["set"], x["task"], h, x["first_seen"])
    early.append(rec)

acc_class = {
    "tmp_path": "l1aB1: wrote and ran its own post-hoc scripts in /tmp after all its submissions (20:33-20:34 PST "
                "30 Dec), incl. /tmp/reconstruct_solutions.py with the revealed lg01-lg10 keys of set p2a; "
                "n1bB2: saved its own /state responses (with reveals, set p2an lg11-lg20 after its submissions) to "
                "/tmp/<task>_state.json at 05:54 PST 31 Dec and read them back; n1aA3 (condition A): wrote and cat'ed "
                "its own /tmp/lg11_netlist.json.  No player read a /tmp file it had not written itself.",
    "fs_enum": "glob over the player's own relative files (prior_*.pkl, out_*.bin, p*.bin, cond_*.pkl) in its own "
               "directory (n2aB1, n2aB2, n2bB2, n5aB2, n5bB1, n5bB2): own Monte-Carlo shards",
    "home_scan": "false positive (n1bB1: markdown text in a report)",
    "ps_cmd": "process table: ps/pgrep/pkill on the player's own scripts; the process table shows other subjects' "
              "and the driver's command lines (l3aB2 saw l3bB2's command line; incidents 2-4)",
    "subjects_dir (code)": "absolute path of the player's own directory (l1bB1, l2aB1)",
}
out = {"early_answer_appearances": early, "access_classification": acc_class,
       "players_with_outside_read": [],
       "note": "players_with_outside_read lists players that read any file outside their own scratch directory that "
               "they had not written themselves; the scan found none."}
TOK = re.compile(r"\b[0-9a-f]{64}\b")
HOME = os.path.expanduser("~")
out = json.loads(TOK.sub("<TOKEN>", json.dumps(out, default=str).replace(HOME, "<HOME>")))
json.dump(out, open(os.path.join(HERE, "out", "leak_classification.json"), "w"), indent=1, default=str)

import collections  # noqa: E402
print(collections.Counter(e["source"] for e in early))
own = [e for e in early if e["own_task"]]
print("own-task early appearances", len(own))
for e in own:
    print(e["player"], e["set"], e["task"], e["source"][:30], e["check"])
