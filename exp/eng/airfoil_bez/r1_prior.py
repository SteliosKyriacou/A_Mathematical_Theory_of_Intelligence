#!/usr/bin/env python3
"""P2d round-1 revision: prior (all-108-world) success of every submitted design, s_prior (review M1).

  nice -n 19 python r1_prior.py [--tiers hard,medium] [--workers 10] [--count] [--bound-only]
Each submitted design is graded (design point + off-design point, canonical XFOIL protocol, world.check) in all 108
worlds; points already in the P2d analysis cache (and the paper's deposited world-map cache exp/p2x/out/analysis/airfoil/p2d_worldmap_cache.jsonl) are reused, new ones
are appended to exp/p2x/out/analysis/airfoil/r1_prior_cache.jsonl.  --bound-only computes nothing new: worlds whose
points are not cached count as failures, so s_prior is a LOWER BOUND (exact where all 108 worlds are cached; the
consistent set of every game is always cached).  Output: exp/p2x/out/analysis/airfoil/r1_prior.json with, per
game, s_prior (fraction of the 108 worlds in which the design succeeds) and the library blind value s0 of the task,
plus per task the best submitted s_prior (a continuous lower bound on the true blind value).
"""
import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze as A  # noqa: E402
import bez  # noqa: E402
import simlayer as SL  # noqa: E402
import world as W  # noqa: E402

P2X = os.path.join(HERE, "..", "..", "p2x")
AN = os.path.join(P2X, "out", "analysis", "airfoil")
TASKS = os.path.join(P2X, "revealed", "p2d", "tasks.json")
LOG = os.path.join(P2X, "revealed", "p2d", "referee_log.jsonl")
CACHE_NEW = os.path.join(AN, "r1_prior_cache.jsonl")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tiers", default="hard,medium")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--count", action="store_true")
    ap.add_argument("--bound-only", action="store_true")
    a = ap.parse_args()
    tiers = a.tiers.split(",")
    T = json.load(open(TASKS))["tasks"]
    G = A.parse_log(LOG)
    C = A.load_cache([os.path.join(AN, "analysis_cache.jsonl"), CACHE_NEW,
                      os.path.join(AN, "p2d_worldmap_cache.jsonl")])
    need = {}
    for (pid, t), g in G.items():
        if T[t]["tier"] not in tiers or g["submission"] is None:
            continue
        s, spec = g["submission"], T[t]["spec"]
        sh = A.shape_of(s)
        for fi, di in W.WORLDS:
            for off in (0.0, spec["off_dalpha"]):
                k = A.key(sh, fi, s["alpha"] + W.DELTAS[di] + off)
                if k not in C:
                    need[k] = (sh, fi, s["alpha"] + W.DELTAS[di] + off)
    print(f"{len(need)} points to compute ({len(C)} cached)", flush=True)
    if a.count:
        return
    if need and not a.bound_only:
        # order by (shape, flow) so that workers interleave designs
        with ProcessPoolExecutor(a.workers) as ex, open(CACHE_NEW, "a") as fh:
            for i, (k, res) in enumerate(ex.map(A._ev, list(need.values()), chunksize=2)):
                C[k] = res
                fh.write(json.dumps({"shape": k[0], "fi": k[1], "a": k[2], "res": res}) + "\n")
                if i % 200 == 0:
                    fh.flush()
                    print(f"  {i}/{len(need)}", flush=True)
    rows = []
    for (pid, t), g in sorted(G.items()):
        if T[t]["tier"] not in tiers or g["submission"] is None:
            continue
        s, spec = g["submission"], T[t]["spec"]
        sh = A.shape_of(s)
        props = bez.props(sh)
        okw = np.zeros(W.NW, bool)
        have = np.zeros(W.NW, bool)
        for wi, (fi, di) in enumerate(W.WORLDS):
            at = s["alpha"] + W.DELTAS[di]
            dp, op = C.get(A.key(sh, fi, at)), C.get(A.key(sh, fi, at + spec["off_dalpha"]))
            if dp is None or op is None:
                continue
            have[wi] = True
            okw[wi] = W.check(spec, dp, op, props, SL.cd_ref(fi, spec["cl_target"]))[0]
        wt = int(T[t]["world_index"])
        rows.append({"player": pid, "task": t, "tier": T[t]["tier"], "s0_task": T[t]["s0"],
                     "s_prior": float(okw.mean()), "n_worlds": int(okw.sum()), "n_graded": int(have.sum()),
                     "exact": bool(have.all()),
                     "true_ok": bool(okw[wt]), "success": bool(s["success"])})
    per_task = {}
    for r in rows:
        d = per_task.setdefault(r["task"], {"tier": r["tier"], "s0_lib": r["s0_task"], "best_sub": 0.0, "best_player": None})
        if r["s_prior"] > d["best_sub"]:
            d["best_sub"], d["best_player"] = r["s_prior"], r["player"]
    out = {"games": rows, "per_task": per_task,
           "n_beat_blind": {ti: sum(r["s_prior"] > r["s0_task"] + 1e-12 for r in rows if r["tier"] == ti) for ti in tiers},
           "n_tie_blind": {ti: sum(abs(r["s_prior"] - r["s0_task"]) < 1e-12 for r in rows if r["tier"] == ti) for ti in tiers},
           "tasks_beaten": {ti: sorted(t for t, d in per_task.items() if d["tier"] == ti and d["best_sub"] > d["s0_lib"] + 1e-12) for ti in tiers},
           "grade_mismatch": sum(r["true_ok"] != r["success"] for r in rows),
           "n_exact": sum(r["exact"] for r in rows), "bound_only": bool(a.bound_only),
           "n_games": {ti: sum(r["tier"] == ti for r in rows) for ti in tiers}}
    for ti in tiers:
        s0l = [d["s0_lib"] for d in per_task.values() if d["tier"] == ti]
        s0c = [max(d["s0_lib"], d["best_sub"]) for d in per_task.values() if d["tier"] == ti]
        out[f"set_s0_lib_{ti}"] = float(np.mean(s0l))
        out[f"set_s0_cont_lb_{ti}"] = float(np.mean(s0c))
        out[f"set_ceiling_lib_{ti}"] = float(np.mean([min(1, 5 ** W.TIERS[ti]["K"] * x) for x in s0l]))
        out[f"set_ceiling_cont_lb_{ti}"] = float(np.mean([min(1, 5 ** W.TIERS[ti]["K"] * x) for x in s0c]))
    json.dump(out, open(os.path.join(AN, "r1_prior.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("games", "per_task")}, indent=1))


if __name__ == "__main__":
    main()
