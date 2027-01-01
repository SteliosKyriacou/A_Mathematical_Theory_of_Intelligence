#!/usr/bin/env python3
"""Replay every served noisy-logic answer (set p2an) from the revealed noise key and the referee's hash rule
(exp/eng/logic/referee.py: noisy()), and compare with the referee log.  Output: out/noise_replay.json."""
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "revealed", "p2an")
env = dict(l.strip().split("=", 1) for l in open(os.path.join(D, "noise.env")) if "=" in l)
KEY, EPS = env["MTI_NOISE_SEED"], 0.1
T = json.load(open(os.path.join(D, "tasks.json")))["tasks"]
n = mism = flips = 0
for l in open(os.path.join(D, "referee_log.jsonl")):
    e = json.loads(l)
    if e["type"] != "query" or e["player"].startswith("test"):
        continue
    y0 = (int(T[e["task"]]["tt"], 16) >> e["row"]) & 1
    h = hashlib.sha256(f"mti-logic-noise|{KEY}|{e['player']}|{e['task']}|{e['n']}".encode()).digest()
    y = y0 ^ int(int.from_bytes(h[:8], "big") / 2.0 ** 64 < EPS)
    n += 1
    flips += y != y0
    mism += y != int(e["y"])
res = {"queries": n, "flips": flips, "mismatches": mism}
json.dump(res, open(os.path.join(HERE, "out", "noise_replay.json"), "w"), indent=1)
print(res)
