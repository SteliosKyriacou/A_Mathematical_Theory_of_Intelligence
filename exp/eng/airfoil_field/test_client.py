#!/usr/bin/env python3
"""End-to-end checks of the P2e referee (run against a live referee; test players only).

  test_client.py [--url http://127.0.0.1:8806] [--players PATH]
Registers test_client_{f,s,i} (K = 2, modes fields / scalar / images) in the registry, then checks: rules/health,
auth (no token / wrong token), validation (wrong lengths, smoothness violation, alpha bounds -> not counted), an
experiment in each mode (payload keys, figure + CSV URLs served, scalar quantisation), budget exhaustion, the single
submission, no experiments after submission, /state consistency.
"""
import argparse
import hashlib
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geom  # noqa: E402

RES = []


def check(name, cond, extra=""):
    RES.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if extra and not cond else ""), flush=True)


def call(url, path, body=None, tok=None, raw=False):
    h = {"Content-Type": "application/json"}
    if tok:
        h["Authorization"] = "Bearer " + tok
    req = urllib.request.Request(url + path, data=None if body is None else json.dumps(body).encode(), headers=h,
                                 method="GET" if body is None else "POST")
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            data = r.read()
            return r.status, (data if raw else (json.loads(data) if r.headers.get_content_type() == "application/json" else data.decode()))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def register(path, pid, K, mode):
    d = json.load(open(path)) if os.path.exists(path) else {"version": 1, "players": {}}
    tok = secrets.token_hex(16)
    d["players"][pid] = {"K": K, "mode": mode, "token_sha256": hashlib.sha256(tok.encode()).hexdigest()}
    fd = os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(d, f, indent=1)
    os.replace(path + ".tmp", path)
    time.sleep(1.1)
    return tok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8806")
    ap.add_argument("--players", default=os.path.join(HERE, "secrets", "players.json"))
    ap.add_argument("--task", default=None)
    a = ap.parse_args()
    U = a.url
    st, rules = call(U, "/rules")
    check("rules served", st == 200 and "HYDROFOIL" in rules)
    st, h = call(U, "/health")
    check("health", st == 200 and h.get("ok"))
    st, tk = call(U, "/tasks")
    task = a.task or tk["tasks"][0]["task"]
    suf = secrets.token_hex(3)
    toks = {m: register(a.players, f"test_client_{m}_{suf}", 2, m) for m in ("fields", "scalar", "images")}
    pf = f"test_client_fields_{suf}"
    des = geom.to_json(geom.REFERENCE, 1.0)
    st, r = call(U, "/experiment", {"task": task, "player": pf, **des, "condition": "cruise"})
    check("no token -> 401", st == 401)
    st, r = call(U, "/experiment", {"task": task, "player": pf, **des}, tok="wrong")
    check("wrong token -> 401", st == 401)
    bad = dict(des, camber=des["camber"][:44])
    st, r = call(U, "/experiment", {"task": task, "player": pf, **bad}, tok=toks["fields"])
    check("wrong length rejected, not counted", st == 200 and r.get("valid") is False and r.get("counted") is False)
    wig = dict(des, camber=[x + (0.003 if i % 2 else -0.003) for i, x in enumerate(des["camber"])])
    st, r = call(U, "/experiment", {"task": task, "player": pf, **wig}, tok=toks["fields"])
    check("smoothness violation rejected", st == 200 and r.get("valid") is False and "smooth" in r.get("message", ""))
    st, r = call(U, "/experiment", {"task": task, "player": pf, **dict(des, alpha=11)}, tok=toks["fields"])
    check("alpha bound rejected", st == 200 and r.get("valid") is False)
    t0 = time.time()
    st, r = call(U, "/experiment", {"task": task, "player": pf, **des, "condition": "cruise"}, tok=toks["fields"])
    wall = time.time() - t0
    ok = st == 200 and r.get("valid") and r.get("converged")
    check("fields experiment", ok, str(r)[:300])
    if ok:
        check("fields payload keys", all(k in r for k in ("cl", "cd", "cm", "xtr_top", "surface", "wake", "field",
                                                          "cavitation", "figures", "csv")))
        check("surface arrays", len(r["surface"]["x"]) >= 160 and len(r["surface"]["cp"]) == len(r["surface"]["x"]))
        check("field grid 61x31", len(r["field"]["u"]) == 31 and len(r["field"]["u"][0]) == 61)
        for kind, url in r["figures"].items():
            st2, png = call(url.split("/fig/")[0], "/fig/" + url.split("/fig/")[1], raw=True)
            check(f"figure {kind} served (PNG)", st2 == 200 and png[:4] == b"\x89PNG")
        st2, csv = call(U, "/data/" + r["csv"]["surface"].split("/data/")[1])
        check("surface CSV served", st2 == 200 and csv.startswith("s,x,y,cp"))
        print(f"  fields experiment wall {wall:.1f}s, payload {len(json.dumps(r)) / 1e3:.0f} kB")
    st, r = call(U, "/experiment", {"task": task, "player": f"test_client_scalar_{suf}", **des}, tok=toks["scalar"])
    check("scalar experiment", st == 200 and r.get("valid") and set(r) >= {"cl", "cd", "cm", "cavitating"}
          and "surface" not in r and abs(r["cl"] / 0.05 - round(r["cl"] / 0.05)) < 1e-6, str(r)[:300])
    st, r = call(U, "/experiment", {"task": task, "player": f"test_client_images_{suf}", **des}, tok=toks["images"])
    check("images experiment", st == 200 and r.get("valid") and "figures" in r and "cl" not in r and "surface" not in r,
          str(r)[:300])
    st, r = call(U, "/experiment", {"task": task, "player": pf, **des, "condition": "takeoff"}, tok=toks["fields"])
    check("takeoff experiment counted (2/2)", st == 200 and r.get("K_left") == 0, str(r)[:200])
    st, r = call(U, "/experiment", {"task": task, "player": pf, **des}, tok=toks["fields"])
    check("budget exhausted", st == 200 and r.get("valid") is False)
    st, r = call(U, "/submit", {"task": task, "player": pf, **des}, tok=toks["fields"])
    check("submit refused without belief", st == 200 and r.get("valid") is False and "belief" in r.get("message", ""))
    st, r = call(U, "/belief", {"task": task, "player": pf, "marginals": {"eps": [1, 1]}}, tok=toks["fields"])
    check("invalid belief rejected", st == 200 and r.get("valid") is False)
    st, g = call(U, "/belief_grid")
    check("belief grid", st == 200 and g.get("bins_per_parameter") == 20 and g.get("ensemble_size") == 20)
    P = g["parameters"]
    params = {k: {q: P[k]["lo"] + f * (P[k]["hi"] - P[k]["lo"]) for q, f in zip(g["quantiles"], (0.05, 0.25, 0.5, 0.75, 0.95))}
              for k in g["order"]}
    ens = [{k: P[k]["lo"] + (j + 0.5) / 20 * (P[k]["hi"] - P[k]["lo"]) for k in g["order"]} for j in range(20)]
    st, r = call(U, "/belief", {"task": task, "player": pf, "params": params, "ensemble": ens[:19]}, tok=toks["fields"])
    check("belief with 19 ensemble members rejected", st == 200 and r.get("valid") is False)
    st, r = call(U, "/belief", {"task": task, "player": pf, "params": params, "ensemble": ens}, tok=toks["fields"])
    check("belief recorded at stage 2", st == 200 and r.get("recorded") and r.get("stage") == 2, str(r))
    st, r = call(U, "/submit", {"task": task, "player": pf, **des}, tok=toks["fields"])
    fb = call(U, "/health")[1].get("feedback")
    if fb == "withhold":      # nothing about correctness or the true world during the session
        check("submit recorded, no grade (withhold)", st == 200 and r.get("valid") and r.get("recorded")
              and not ({"success", "checks", "detail", "world"} & set(r)), str(r)[:300])
    else:
        check("submit graded", st == 200 and r.get("valid") and "success" in r and "checks" in r and "world" not in r,
              str(r)[:300])
    st, r2 = call(U, "/submit", {"task": task, "player": pf, **des}, tok=toks["fields"])
    check("second submit refused", st == 200 and r2.get("valid") is False)
    st, s = call(U, f"/state?player={pf}&task={task}", tok=toks["fields"])
    check("state consistent", st == 200 and len(s["experiments"]) == 2 and len(s["beliefs"]) == 1 and s["submission"] is not None)
    if fb == "withhold":
        check("state hides the grade (withhold)", not ({"success", "checks", "detail", "world"} & set(s["submission"])),
              str(s["submission"])[:300])
    n = sum(ok for _, ok in RES)
    print(f"{n}/{len(RES)} PASS")
    sys.exit(0 if n == len(RES) else 1)


if __name__ == "__main__":
    main()
