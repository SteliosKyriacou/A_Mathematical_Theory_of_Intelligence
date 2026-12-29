#!/usr/bin/env python3
"""Player registry (budgets, optional tokens) of the airfoil simulator-budget referee.

  players.py add  --player ID --N 8 [--N-coarse 0] [--K-exp 0] [--tasks as01,as02] [--token] [--file PATH]
  players.py list [--file PATH]
Default file: secrets/players.json (env MTI_PLAYERS), mode 600.  With --token a random 256-bit token is printed
once and only its SHA-256 is stored; the referee then requires 'Authorization: Bearer <token>' for that player.
The referee re-reads the file when it changes (no restart needed).
"""
import argparse
import fcntl
import hashlib
import json
import os
import secrets

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["add", "list"])
    ap.add_argument("--file", default=os.environ.get("MTI_PLAYERS", os.path.join(HERE, "secrets", "players.json")))
    ap.add_argument("--player")
    ap.add_argument("--N", type=int, default=0)
    ap.add_argument("--N-coarse", type=int, default=0)
    ap.add_argument("--K-exp", type=int, default=0)
    ap.add_argument("--tasks", default="")
    ap.add_argument("--token", action="store_true")
    ap.add_argument("--replace", action="store_true")
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.file), exist_ok=True)
    lock = open(a.file + ".lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX)          # concurrent registrations (parallel drivers) must not lose updates
    d = json.load(open(a.file)) if os.path.exists(a.file) else {"version": 1, "players": {}}
    if a.cmd == "list":
        for p, r in d["players"].items():
            print(p, {k: v for k, v in r.items() if k != "token_sha256"}, "token" if r.get("token_sha256") else "open")
        return
    if not a.player:
        raise SystemExit("--player required")
    if a.player in d["players"] and not a.replace:
        raise SystemExit(f"player {a.player} exists (use --replace)")
    rec = {"N": a.N, "N_coarse": a.N_coarse, "K_exp": a.K_exp}
    if a.tasks:
        rec["tasks"] = [t.strip() for t in a.tasks.split(",") if t.strip()]
    tok = None
    if a.token:
        tok = secrets.token_hex(32)
        rec["token_sha256"] = hashlib.sha256(tok.encode()).hexdigest()
    d["players"][a.player] = rec
    os.makedirs(os.path.dirname(a.file), exist_ok=True)
    tmp = a.file + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, a.file)
    print(f"registered {a.player}: {rec if not tok else {k: v for k, v in rec.items() if k != 'token_sha256'}}")
    if tok:
        print(f"TOKEN (shown once): {tok}")


if __name__ == "__main__":
    main()
