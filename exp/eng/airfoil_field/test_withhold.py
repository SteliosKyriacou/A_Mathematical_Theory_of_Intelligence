#!/usr/bin/env python3
"""Regression test for the post-submit leakage incident (../../p2e/INCIDENTS.md, 2027-01-01).

Starts a private referee instance (port 8818 by default, V3 test range; public pilot tasks; temporary log, registry,
figure dir) with MTI_FEEDBACK=withhold in both belief modes and checks that NOTHING about correctness or the true
world reaches the player during a session: the /submit response, /state, the post-submit /belief response and the
rules text carry no success flag, no per-criterion pass/fail, no values, no world.  Also checks that the grade IS
written to the private log (so scoring still works).  Exit 0 = PASS.

  <cfd python> test_withhold.py [--port 8818]
"""
import argparse
import hashlib
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geom  # noqa: E402

FORBIDDEN = {"success", "checks", "detail", "world", "truth", "pass", "passed", "score"}
RES = []


def check(name, cond, extra=""):
    RES.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if extra and not cond else ""), flush=True)


def call(url, path, body=None, tok=None):
    h = {"Content-Type": "application/json"}
    if tok:
        h["Authorization"] = "Bearer " + tok
    req = urllib.request.Request(url + path, data=None if body is None else json.dumps(body).encode(), headers=h,
                                 method="GET" if body is None else "POST")
    with urllib.request.urlopen(req, timeout=900) as r:
        d = r.read().decode()
    try:
        return json.loads(d)
    except ValueError:
        return d


def deep_keys(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from deep_keys(v)
    elif isinstance(o, list):
        for v in o:
            yield from deep_keys(v)


def run(port, belief_mode):
    tmp = tempfile.mkdtemp(prefix="p2e_withhold_", dir=os.environ.get("TMPDIR"))
    tok = secrets.token_hex(16)
    pid = "test_withhold"
    tasks = json.load(open(os.path.join(HERE, "secrets", "tasks.json")))["tasks"]
    task = sorted(tasks)[0]
    json.dump({"version": 1, "players": {pid: {"K": 1, "mode": "scalar", "tasks": [task],
                                                "token_sha256": hashlib.sha256(tok.encode()).hexdigest()}}},
              open(os.path.join(tmp, "players.json"), "w"))
    env = dict(os.environ, MTI_PORT=str(port), MTI_FEEDBACK="withhold", MTI_REVEAL="0", MTI_BELIEF=belief_mode,
               MTI_PLAYERS=os.path.join(tmp, "players.json"), MTI_NOISE_KEY=os.path.join(tmp, "noise.txt"),
               MTI_LOG=os.path.join(tmp, "log.jsonl"), MTI_GETLOG=os.path.join(tmp, "get.jsonl"),
               MTI_FIGDIR=os.path.join(tmp, "figs"), MTI_EVAL_CACHE=os.path.join(tmp, "cache.jsonl"),
               MTI_REF_CACHE=os.path.join(HERE, "data", "ref_polars_live.jsonl"), OMP_NUM_THREADS="1")
    proc = subprocess.Popen([sys.executable, os.path.join(HERE, "referee.py")], env=env, cwd=HERE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(240):
            try:
                h = call(url, "/health")
                break
            except Exception:  # noqa: BLE001
                time.sleep(0.5)
        check(f"[{belief_mode}] health reports feedback=withhold", h.get("feedback") == "withhold", str(h))
        rules = call(url, "/rules")
        check(f"[{belief_mode}] rules promise no grade", "nothing about success" in rules
              and "reports success" not in rules)
        des = geom.to_json(geom.REFERENCE, 2.0)
        if belief_mode == "before_submit":
            g = call(url, "/belief_grid")
            P = g["parameters"]
            params = {k: {q: P[k]["lo"] + f * (P[k]["hi"] - P[k]["lo"]) for q, f in
                          zip(g["quantiles"], (0.05, 0.25, 0.5, 0.75, 0.95))} for k in g["order"]}
            ens = [{k: P[k]["lo"] + (j + 0.5) / 20 * (P[k]["hi"] - P[k]["lo"]) for k in g["order"]} for j in range(20)]
            call(url, "/belief", {"task": task, "player": pid, "params": params, "ensemble": ens}, tok)
        r = call(url, "/submit", {"task": task, "player": pid, **des}, tok)
        check(f"[{belief_mode}] submit recorded", r.get("valid") and r.get("recorded"), str(r)[:300])
        check(f"[{belief_mode}] submit response has no grade/world", not (FORBIDDEN & set(deep_keys(r))), str(r)[:300])
        s = call(url, f"/state?player={pid}&task={task}", tok=tok)
        check(f"[{belief_mode}] state has no grade/world", not (FORBIDDEN & set(deep_keys(s.get("submission")))),
              str(s.get("submission"))[:300])
        if belief_mode == "after_submit_half":
            g = call(url, "/belief_grid")
            P = g["parameters"]
            params = {k: {q: P[k]["lo"] + f * (P[k]["hi"] - P[k]["lo"]) for q, f in
                          zip(g["quantiles"], (0.05, 0.25, 0.5, 0.75, 0.95))} for k in g["order"]}
            ens = [{k: P[k]["lo"] + (j + 0.5) / 20 * (P[k]["hi"] - P[k]["lo"]) for k in g["order"]} for j in range(20)]
            b = call(url, "/belief", {"task": task, "player": pid, "params": params, "ensemble": ens}, tok)
            check(f"[{belief_mode}] post-submit belief response has no score/world",
                  not (FORBIDDEN & set(deep_keys(b))), str(b)[:300])
        logged = [json.loads(x) for x in open(os.path.join(tmp, "log.jsonl"))]
        sub = [x for x in logged if x.get("endpoint") == "/submit" and x.get("counted")]
        check(f"[{belief_mode}] grade kept in the private log", sub and "success" in sub[-1]["result"])
    finally:
        proc.terminate()
        proc.wait(timeout=30)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8818)
    a = ap.parse_args()
    assert 8810 <= a.port <= 8829
    run(a.port, "before_submit")
    run(a.port, "after_submit_half")
    print(f"{sum(RES)}/{len(RES)} PASS")
    sys.exit(0 if all(RES) else 1)


if __name__ == "__main__":
    main()
