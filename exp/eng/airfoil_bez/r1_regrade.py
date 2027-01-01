#!/usr/bin/env python3
"""P2d round-1 revision: grade stability under XFOIL discretisation (review M6).

  MTI_XFOIL_TIMEOUT=3000 nice -n 10 python r1_regrade.py [--workers 8] [--all]
(on a heavily loaded host the default 300-s wall-clock timeout per XFOIL run can fire before XFOIL gets CPU and
would turn a converged point into a spurious "not converged"; raise it)
Selects the submitted designs whose canonical (160-panel) design point is near a threshold -- drag within 1% of
the cap rho*Cd_ref, or lift within 0.01 of a lift-window edge, or off-design lift within 0.01 of the lift-margin
level, or |Cm| within 0.002 of the cap -- (--all: every submission) and re-grades each in its true world with the
canonical protocol at 200 and at 240 panels (all passes at that panel count, otherwise identical).  Reports per
submission the coefficients and the verdict at 160/200/240 and which grades flip.
Output: exp/p2x/out/analysis/airfoil/r1_regrade.json.
"""
import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bez  # noqa: E402
import simlayer as SL  # noqa: E402
import world as W  # noqa: E402
import xf  # noqa: E402

P2X = os.path.join(HERE, "..", "..", "p2x")
AN = os.path.join(P2X, "out", "analysis", "airfoil")
TASKS = os.path.join(P2X, "revealed", "p2d", "tasks.json")
LOG = os.path.join(P2X, "revealed", "p2d", "referee_log.jsonl")
PANELS = {"160": None, "200": 200, "240": 240}


def passes(npan):
    return [(npan, 100, 0.25), (npan, 300, 0.125)] if npan else list(xf.PASSES)


def job(args):
    tag, npan, shape, re, nc, m, a_dp, a_off = args
    xf.PASSES = passes(npan)
    try:
        dp = xf.evaluate(shape, re, nc, m, a_dp)
        op = xf.evaluate(shape, re, nc, m, a_off)
    except Exception as e:
        dp = op = {"converged": False, "error": repr(e)[:200]}
    return tag, npan, dp, op


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    T = json.load(open(TASKS))["tasks"]
    subs = [json.loads(l) for l in open(LOG)]
    subs = [l for l in subs if l.get("endpoint") == "/submit" and l.get("counted") and not l["player"].startswith("test")]
    sel = []
    for l in subs:
        r, t = l["result"], l["task"]
        sp, w = T[t]["spec"], T[t]["world"]
        d = r["detail"]
        dp, op = d["design_point"], d.get("off_design_point") or d.get("off_point") or {}
        cap = d["cd_max"]
        near = {}
        if dp.get("converged"):
            near["cd"] = abs(dp["cd"] / cap - 1) <= 0.01
            near["cl"] = abs(abs(dp["cl"] - sp["cl_target"]) - sp["cl_tol"]) <= 0.01
            near["cm"] = abs(abs(dp["cm"]) - sp["cm_max"]) <= 0.002
        if op.get("converged"):
            near["off"] = abs(op["cl"] - (sp["cl_target"] + sp["dcl_off"])) <= 0.01
        if a.all or any(near.values()):
            sel.append((l, near))
    print(f"{len(sel)} of {len(subs)} submissions selected", flush=True)
    jobs = []
    for i, (l, near) in enumerate(sel):
        r, t = l["result"], l["task"]
        w = T[t]["world"]
        sh = {k: float(r[k]) for k in bez.SHAPE_KEYS}
        a_dp = r["alpha"] + w["delta"]
        for name in ("200", "240"):
            jobs.append((i, PANELS[name], sh, w["re"], w["ncrit"], w["mach"], round(a_dp, 6),
                         round(a_dp + T[t]["spec"]["off_dalpha"], 6)))
    res = {}
    with ProcessPoolExecutor(a.workers) as ex:
        for n, (i, npan, dp, op) in enumerate(ex.map(job, jobs, chunksize=1)):
            res[(i, npan)] = (dp, op)
            if n % 10 == 0:
                print(f"  {n}/{len(jobs)}", flush=True)
    rows = []
    for i, (l, near) in enumerate(sel):
        r, t = l["result"], l["task"]
        sp, w = T[t]["spec"], T[t]["world"]
        fi = W.FLOWS.index((w["re"], w["ncrit"], w["mach"]))
        sh = {k: float(r[k]) for k in bez.SHAPE_KEYS}
        props = bez.props(sh)
        cdref = SL.cd_ref(fi, sp["cl_target"])
        row = {"player": l["player"], "task": t, "tier": T[t]["tier"], "near": near, "logged_success": bool(r["success"]),
               "logged_checks": r["checks"], "grades": {}}
        d = r["detail"]
        row["grades"]["160"] = {"success": bool(r["success"]), "cl": d["design_point"].get("cl"), "cd": d["design_point"].get("cd"),
                                "cm": d["design_point"].get("cm"), "cd_max": d["cd_max"]}
        for name in ("200", "240"):
            dp, op = res[(i, PANELS[name])]
            ok, ch = W.check(sp, dp, op, props, cdref)
            row["grades"][name] = {"success": ok, "checks": ch, "cl": dp.get("cl"), "cd": dp.get("cd"), "cm": dp.get("cm"),
                                   "off_cl": op.get("cl"), "pass": dp.get("pass"), "converged": dp.get("converged")}
            row[f"flip_{name}"] = ok != bool(r["success"])
            row[f"check_flips_{name}"] = sorted(k for k in ch if ch[k] != r["checks"].get(k))
        rows.append(row)
    summ = {"n_selected": len(rows), "n_submissions": len(subs),
            "n_near": {k: sum(bool(rw["near"].get(k)) for rw in rows) for k in ("cd", "cl", "cm", "off")}}
    for name in ("200", "240"):
        summ[f"flips_{name}"] = [(rw["task"], rw["player"], rw["logged_success"]) for rw in rows if rw[f"flip_{name}"]]
        summ[f"n_flip_{name}"] = len(summ[f"flips_{name}"])
        summ[f"check_flip_counts_{name}"] = {}
        for rw in rows:
            for k in rw[f"check_flips_{name}"]:
                summ[f"check_flip_counts_{name}"][k] = summ[f"check_flip_counts_{name}"].get(k, 0) + 1
        summ[f"n_nonconv_{name}"] = sum(not rw["grades"][name]["converged"] for rw in rows)
    summ["flip_either"] = sorted({(rw["task"], rw["player"], rw["logged_success"]) for rw in rows if rw["flip_200"] or rw["flip_240"]})
    # cell-level effect: k/20 under each discretisation
    cells = {}
    for rw in rows:
        key = (rw["tier"], rw["player"][:3], rw["player"][3])   # a<model><cond-tier letter>
        cells.setdefault(key, [0, 0, 0])
    json.dump({"summary": summ, "rows": rows}, open(os.path.join(AN, "r1_regrade.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
