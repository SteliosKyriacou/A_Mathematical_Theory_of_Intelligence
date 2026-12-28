"""Compare /state of every logged attempt, /rules and /games between two referee instances (ports argv[1], argv[2])."""
import json
import sys
import urllib.request
from pathlib import Path

A, Bp = sys.argv[1], sys.argv[2]
LOG = Path(__file__).resolve().parent.parent / "data" / "ai_games.jsonl"


def get(port, path):
    return urllib.request.urlopen(f"http://127.0.0.1:{port}{path}").read()


keys = set()
for l in open(LOG):
    e = json.loads(l)
    keys.add((e["player"], e["game"]))
same, diff = 0, []
for p, g in sorted(keys):
    a = get(A, f"/state?player={p}&game={g}")
    b = get(Bp, f"/state?player={p}&game={g}")
    if a == b:
        same += 1
    else:
        diff.append((p, g))
print("state identical", same, "of", len(keys), "diff", diff[:5])
print("rules identical", get(A, "/rules") == get(Bp, "/rules"), "games identical", get(A, "/games") == get(Bp, "/games"))
print(get(Bp, "/health").decode())
