#!/usr/bin/env python3
"""P2d round-2 revision: grade stability of the headline quantities under XFOIL discretisation (review R2, M6(c)).

  MTI_XFOIL_TIMEOUT=3000 nice -n 10 python r2_regrade.py [--workers 6] [--report]
Round 1 (r1_regrade.py) re-graded only the TRUE-world grade of near-threshold submissions.  This script re-grades
(a) every submitted design of the headline cell (claude-opus-5-6, hard tier, condition B) in EVERY world of its
consistent set C (the worlds behind s_post; C itself is the set the player observed with the canonical protocol and
is kept fixed), and (b) the library blind design of every hard task in all 108 worlds (the worlds behind the
library s0 and hence the library ceiling), each with the canonical protocol at 200 and at 240 panels (all passes at
that panel count, otherwise identical, as in r1_regrade.py).  160-panel grades come from the deposited caches /
the library table.  Results are appended to exp/p2x/out/analysis/airfoil/r2_regrade_cache.jsonl (resumable);
--report writes exp/p2x/out/analysis/airfoil/r2_regrade.json without computing anything new.
"""
import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("OMP_NUM_THREADS", "1")
import analyze as A  # noqa: E402
import bez  # noqa: E402
import refs as RF  # noqa: E402
import simlayer as SL  # noqa: E402
import world as W  # noqa: E402
import xf  # noqa: E402

P2X = os.path.join(HERE, "..", "..", "p2x")
sys.path.insert(0, P2X)
AN = os.path.join(P2X, "out", "analysis", "airfoil")
REV = os.path.join(P2X, "revealed", "p2d")
CACHE = os.path.join(AN, "r2_regrade_cache.jsonl")
HEAD = ("claude-opus-5-6", "B", "hard")


def job(args):
    npan, shape, fi, a = args
    xf.PASSES = [(npan, 100, 0.25), (npan, 300, 0.125)]
    re, nc, m = W.FLOWS[fi]
    try:
        r = xf.evaluate(shape, re, nc, m, round(float(a), 6))
    except Exception as e:
        r = {"converged": False, "error": repr(e)[:200]}
    return (npan, bez.shape_key(shape), int(fi), round(float(a), 6)), r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    import run as RUN
    T = json.load(open(os.path.join(REV, "tasks.json")))["tasks"]
    G = A.parse_log(os.path.join(REV, "referee_log.jsonl"))
    P = RUN.plan(families=["airfoil"])
    pm = {pid: (RUN.CONFIGS[s["config"]][0], s["cond"]) for pid, s in P.items()}
    C = A.load_cache([os.path.join(AN, f) for f in ("analysis_cache.jsonl", "r1_prior_cache.jsonl", "p2d_worldmap_cache.jsonl")])
    D = {}
    if os.path.exists(CACHE):
        for line in open(CACHE):
            try:
                r = json.loads(line)
                D[(r["npan"], r["shape"], r["fi"], r["a"])] = r["res"]
            except Exception:
                pass
    L = RF.Lib()
    items = []   # (kind, task, player, shape, alpha, spec, worlds)
    for (pid, t), g in sorted(G.items()):
        if pid not in pm or T[t]["tier"] != HEAD[2] or pm[pid] != HEAD[:2] or g["submission"] is None:
            continue
        cons = np.ones(W.NW, bool)
        for e in g["experiments"]:
            sh, q = A.shape_of(e), e["quantity"]
            obs = W.NC if e["symbol"] == "NC" else int(e["symbol"])
            for wi, (fi, di) in enumerate(W.WORLDS):
                if cons[wi]:
                    r = C[A.key(sh, fi, e["alpha"] + W.DELTAS[di])]
                    cons[wi] = W.quantise(q, r.get(q) if r.get("converged") else None) == obs
        s = g["submission"]
        items.append(("head", t, pid, A.shape_of(s), float(s["alpha"]), T[t]["spec"], np.flatnonzero(cons)))
    for t in sorted(T):
        if T[t]["tier"] != HEAD[2]:
            continue
        s0, si, ai = RF.blind(L.success(T[t]["spec"]))
        assert abs(s0 - T[t]["s0"]) < 1e-9, (t, s0, T[t]["s0"])
        items.append(("blind", t, None, L.shapes[si], float(W.ALPHA_LIB[ai]), T[t]["spec"], np.arange(W.NW)))
    need = {}
    for kind, t, pid, sh, al, spec, ws in items:
        for wi in ws:
            fi, di = W.WORLDS[wi]
            for off in (0.0, spec["off_dalpha"]):
                for npan in (200, 240):
                    k = (npan, bez.shape_key(sh), int(fi), round(al + W.DELTAS[di] + off, 6))
                    if k not in D:
                        need[k] = (npan, sh, fi, al + W.DELTAS[di] + off)
    print(f"{len(items)} designs, {len(need)} XFOIL points to compute ({len(D)} cached)", flush=True)
    if need and not a.report:
        order = sorted(need.values(), key=lambda v: (v[2], v[0]))
        with ProcessPoolExecutor(a.workers) as ex, open(CACHE, "a") as fh:
            for i, (k, res) in enumerate(ex.map(job, order, chunksize=2)):
                D[k] = res
                fh.write(json.dumps({"npan": k[0], "shape": k[1], "fi": k[2], "a": k[3], "res": res}) + "\n")
                fh.flush()
                if i % 100 == 0:
                    print(f"  {i}/{len(need)}", flush=True)
    rows = []
    for kind, t, pid, sh, al, spec, ws in items:
        props = bez.props(sh)
        wt = int(T[t]["world_index"])
        row = {"kind": kind, "task": t, "player": pid, "n_worlds": int(len(ws)), "true_in": bool(wt in set(ws.tolist()))}
        for npan in (160, 200, 240):
            ok, have, nc = [], 0, 0
            for wi in ws:
                fi, di = W.WORLDS[wi]
                at = al + W.DELTAS[di]
                if npan == 160:
                    dp, op = C.get(A.key(sh, fi, at)), C.get(A.key(sh, fi, at + spec["off_dalpha"]))
                    if dp is None and kind == "blind":   # library table (canonical protocol)
                        ok.append(None)
                        continue
                else:
                    dp = D.get((npan, bez.shape_key(sh), int(fi), round(at, 6)))
                    op = D.get((npan, bez.shape_key(sh), int(fi), round(at + spec["off_dalpha"], 6)))
                if dp is None or op is None:
                    ok.append(None)
                    continue
                have += 1
                nc += int(not dp.get("converged"))
                ok.append(bool(W.check(spec, dp, op, props, SL.cd_ref(fi, spec["cl_target"]))[0]))
            okb = np.array([bool(x) for x in ok])
            row[str(npan)] = {"n_graded": have, "n_ok": int(okb.sum()), "rate": float(okb.mean()), "n_nonconv": nc,
                              "ok": [None if x is None else int(x) for x in ok]}
        if kind == "blind":
            Sm = L.success(spec)
            _, si, ai = RF.blind(Sm)
            row["160"]["rate_lib"] = float(Sm[si, ai].mean())
            row["160"]["ok_lib"] = [int(x) for x in Sm[si, ai]]
        rows.append(row)
    out = {"rows": rows, "n_missing": len([k for k in need if k not in D])}
    K = W.TIERS[HEAD[2]]["K"]
    for kind in ("head", "blind"):
        rs = [r for r in rows if r["kind"] == kind]
        for npan in ("160", "200", "240"):
            key = "rate_lib" if (kind == "blind" and npan == "160") else "rate"
            vals = [r[npan][key] for r in rs]
            out[f"{kind}_mean_{npan}"] = float(np.mean(vals))
            if kind == "blind":
                out[f"ceiling_lib_{npan}"] = float(np.mean([min(1, 5 ** K * v) for v in vals]))
        for npan in ("200", "240"):
            key0 = "ok_lib" if kind == "blind" else "ok"
            fl = [(r["task"], i) for r in rs for i, (x, y) in enumerate(zip(r["160"][key0], r[npan]["ok"]))
                  if x is not None and y is not None and x != y]
            s2f = sum(1 for r in rs for x, y in zip(r["160"][key0], r[npan]["ok"]) if x == 1 and y == 0)
            f2s = sum(1 for r in rs for x, y in zip(r["160"][key0], r[npan]["ok"]) if x == 0 and y == 1)
            out[f"{kind}_flips_{npan}"] = {"n": len(fl), "s2f": s2f, "f2s": f2s,
                                           "n_points": sum(r[npan]["n_graded"] for r in rs),
                                           "nonconv": sum(r[npan]["n_nonconv"] for r in rs)}
    json.dump(out, open(os.path.join(AN, "r2_regrade.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main()
