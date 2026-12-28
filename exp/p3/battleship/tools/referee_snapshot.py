"""Snapshot /state of every (player, game) in a referee log: python snapshot_states.py <port> <log> <out.json>"""
import json
import sys
import urllib.request

port, log, out = sys.argv[1], sys.argv[2], sys.argv[3]
keys = sorted({(json.loads(l)["player"], json.loads(l)["game"]) for l in open(log)})
snap = {f"{p}|{g}": urllib.request.urlopen(f"http://127.0.0.1:{port}/state?player={p}&game={g}").read().decode() for p, g in keys}
json.dump(snap, open(out, "w"))
print(len(snap), "states")
