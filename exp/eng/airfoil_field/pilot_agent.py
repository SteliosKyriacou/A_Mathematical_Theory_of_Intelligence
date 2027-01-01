#!/usr/bin/env python3
"""Pilot: the reference readers playing through the LIVE referee (players test_pilot_<mode>_K<k>; excluded from
analysis).  For each task: experiments chosen as in references.py (blind design, then posterior-best), every
return parsed from the referee's JSON, a belief report (posterior marginals over the published belief grid) after
each experiment, then /submit.  Writes out/pilot_<player>.json.

  pilot_agent.py --mode fields --K 3 [--tasks hf01,hf02] [--players secrets/private/p2e2/players.json]
"""
import argparse
import hashlib
import json
import os
import secrets
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402

import beliefs as BL  # noqa: E402
import geom  # noqa: E402
import references as REF  # noqa: E402
import refs2 as R  # noqa: E402
import world as W  # noqa: E402


def call(url, path, body=None, tok=None):
    h = {"Content-Type": "application/json", "Authorization": "Bearer " + tok}
    req = urllib.request.Request(url + path, data=None if body is None else json.dumps(body).encode(), headers=h,
                                 method="GET" if body is None else "POST")
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.load(r)


def belief_report(T, w, rng):
    """Weighted-particle quantiles per parameter + 20 posterior draws (the handoff format)."""
    wn = w / w.sum()
    params = {}
    for j, k in enumerate(W.WKEYS):
        o = np.argsort(T.Wa[:, j])
        c = np.cumsum(wn[o])
        params[k] = {q: float(T.Wa[o[min(int(np.searchsorted(c, f)), len(o) - 1)], j])
                     for q, f in zip(BL.QK, BL.QP)}
    idx = rng.choice(len(wn), size=BL.NENS, p=wn)
    ens = [{k: float(T.Wa[i, j]) for j, k in enumerate(W.WKEYS)} for i in idx]
    return {"params": params, "ensemble": ens}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8806")
    ap.add_argument("--mode", default="fields")
    ap.add_argument("--K", type=int, default=3)
    ap.add_argument("--tasks", default="")
    ap.add_argument("--players", default=os.path.join(HERE, "secrets", "private", "p2e2", "players.json"))
    ap.add_argument("--M", type=int, default=4000)
    a = ap.parse_args()
    pid = f"test_pilot_{a.mode}_K{a.K}"
    reg = json.load(open(a.players)) if os.path.exists(a.players) else {"version": 1, "players": {}}
    tok = secrets.token_hex(16)
    reg["players"][pid] = {"K": a.K, "mode": a.mode, "token_sha256": hashlib.sha256(tok.encode()).hexdigest()}
    fd = os.open(a.players + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(reg, f, indent=1)
    os.replace(a.players + ".tmp", a.players)
    time.sleep(1.2)
    tasks = call(a.url, "/tasks", tok=tok)["tasks"]
    if a.tasks:
        tasks = [t for t in tasks if t["task"] in a.tasks.split(",")]
    L = REF.lib()
    res = []
    for t in tasks:
        spec = {k: v for k, v in t.items() if k != "task"}
        T = R.Task(L, spec, M=a.M, seed=7)
        T.success_tensor()
        s_e, a_e, s0 = T.best()
        ll = np.zeros(T.M)
        w = np.ones(T.M)
        log = []
        for k in range(1, a.K + 1):
            body = {"task": t["task"], "player": pid, **geom.to_json(L.V[s_e], a_e), "condition": "cruise"}
            r = call(a.url, "/experiment", body, tok)
            obs = R.obs_for_lik(r, "fields" if a.mode != "scalar" else "scalar")
            if a.mode == "images":   # the pilot cannot see images: it uses the title-line values only
                obs = {kk: r.get(kk) for kk in ("converged",)}
            ll = ll + T.loglik(obs, a.mode, s_e, a_e)
            w = np.exp(ll - ll.max())
            call(a.url, "/belief", {"task": t["task"], "player": pid, **belief_report(T, w, np.random.default_rng(k))}, tok)
            log.append({"k": k, "shape": L.names[s_e], "alpha": a_e, "cl": r.get("cl"), "speed": r.get("speed"),
                        "converged": r.get("converged")})
            s_e, a_e, _ = T.best(w)
        s_f, a_f, p_f = REF.refine_alpha(T, w)
        sub = call(a.url, "/submit", {"task": t["task"], "player": pid, **geom.to_json(L.V[s_f], a_f)}, tok)
        res.append({"task": t["task"], "s0_lib": s0, "experiments": log, "submitted": {"shape": L.names[s_f], "alpha": a_f,
                    "p_post": p_f}, "success": sub.get("success"), "checks": sub.get("checks")})
        print(t["task"], sub.get("success"), round(p_f, 3), flush=True)
    # under MTI_FEEDBACK=withhold the response carries no grade: success is None here; read it from the referee log
    n = sum(bool(r["success"]) for r in res)
    out = {"player": pid, "mode": a.mode, "K": a.K, "n": len(res), "successes": n, "tasks": res}
    # private: the records concern evaluation-set tasks
    W.save_json(out, os.path.join(os.path.dirname(os.path.abspath(a.players)), f"pilot_{pid}.json"))
    print(f"{pid}: {n}/{len(res)}")


if __name__ == "__main__":
    main()
