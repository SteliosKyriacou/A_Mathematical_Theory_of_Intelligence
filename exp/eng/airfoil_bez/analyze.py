#!/usr/bin/env python3
"""Analysis of AI-player logs of the Bezier-airfoil referee (P2d) on a task set: acquisition vs conversion.

  analyze.py --tasks <private>/tasks.json --log <referee_log.jsonl> [--set-refs <private>/set_refs.json]
             [--out DIR] [--cache PATH] [--workers 8] [--include-test] [--lazy]
Per game (player x task; players test* excluded unless --include-test):
  * experiments: every experiment design is evaluated by XFOIL (canonical point evaluation, as the referee) in ALL
    108 worlds (12 flows x 9 offsets), giving the symbol it would have returned in each world.  The consistent set
    C = worlds whose symbols equal the observed ones (uniform prior, deterministic channel), so the information
    acquired is I = log2(108 / |C|) bits (<= K log2 5).  Sanity check: the true world is in C (the computed
    true-world symbol equals the referee's).
  * conversion: the submitted design is graded in every world (design point and off-design point at alpha + delta
    [+ off_dalpha] in each flow; world.check with Cd_ref of that flow).  s_post = fraction of C in which it
    succeeds (its success probability under the player's own posterior), s_prior = fraction of all 108 worlds;
    s_true = the referee's grade (checked equal).  Library Bayes converter on the same observations:
    s_post_lib = max over the 14 625 library designs of the fraction of C in which it succeeds, and whether that
    design succeeds in the true world.  conversion ratio = s_post / s_post_lib.
  * per-criterion pass/fail from the referee's checks.
Missing XFOIL points are computed in a process pool and appended to --cache (default <out>/analysis_cache.jsonl);
the referee's evaluation cache (MTI_EVAL_CACHE of the unit) can be passed with --seed-cache to avoid recomputation.
Outputs: <out>/per_game.json, <out>/per_player.json.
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
import bez  # noqa: E402
import refs as R  # noqa: E402
import simlayer as SL  # noqa: E402
import world as W  # noqa: E402
import xf  # noqa: E402


def key(shape, fi, a):
    return (bez.shape_key(shape), int(fi), round(float(a), 6))


def _ev(args):
    shape, fi, a = args
    re, nc, m = W.FLOWS[fi]
    try:
        return key(shape, fi, a), xf.evaluate(shape, re, nc, m, round(float(a), 6))
    except Exception as e:   # XFOIL abnormal exit: treat as not converged, flag
        return key(shape, fi, a), {"converged": False, "error": repr(e)[:200]}


def load_cache(paths):
    d = {}
    for p in paths:
        if p and os.path.exists(p):
            for line in open(p):
                try:
                    r = json.loads(line)
                    d[(r["shape"], r["fi"], r["a"])] = r["res"]
                except Exception:
                    pass
    return d


def parse_log(path, include_test=False):
    G = {}
    for line in open(path):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not r.get("counted"):
            continue
        pid = r["player"]
        if pid.startswith("test") and not include_test:
            continue
        g = G.setdefault((pid, r["task"]), {"experiments": [], "submission": None})
        if r["endpoint"] == "/experiment":
            g["experiments"].append(r["record"])
        elif r["endpoint"] == "/submit":
            g["submission"] = r["result"]
    return G


def shape_of(d):
    return {k: float(d[k]) for k in bez.SHAPE_KEYS}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--set-refs")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache")
    ap.add_argument("--seed-cache", action="append", default=[])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--include-test", action="store_true")
    ap.add_argument("--lazy", action="store_true", help="evaluate experiment j only in the worlds consistent with "
                    "experiments < j and the submission only in the final consistent set (no s_prior)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    cache_path = a.cache or os.path.join(a.out, "analysis_cache.jsonl")
    T = json.load(open(a.tasks))["tasks"]
    G = parse_log(a.log, a.include_test)
    C = load_cache([cache_path, *a.seed_cache])

    def compute(need):
        if not need:
            return
        print(f"{len(G)} games, {len(C)} cached points, {len(need)} XFOIL points to compute", flush=True)
        with ProcessPoolExecutor(a.workers) as ex, open(cache_path, "a") as fh:
            for i, (k, res) in enumerate(ex.map(_ev, list(need.values()), chunksize=4)):
                C[k] = res
                fh.write(json.dumps({"shape": k[0], "fi": k[1], "a": k[2], "res": res}) + "\n")
                if i % 500 == 0:
                    fh.flush()
                    print(f"  {i}/{len(need)}", flush=True)

    def consistent_set(g, upto):
        """Worlds consistent with the first `upto` experiments (all their points must be cached)."""
        cons = np.ones(W.NW, bool)
        for e in g["experiments"][:upto]:
            sh, q = shape_of(e), e["quantity"]
            obs = W.NC if e["symbol"] == "NC" else int(e["symbol"])
            for wi, (fi, di) in enumerate(W.WORLDS):
                if cons[wi]:
                    r = C[key(sh, fi, e["alpha"] + W.DELTAS[di])]
                    cons[wi] = W.quantise(q, r.get(q) if r.get("converged") else None) == obs
        return cons

    if a.lazy:
        # only the points that matter: experiment j in the worlds consistent with experiments < j, the submission
        # (design and off-design point) in the final consistent set; s_prior is then not computed
        kmax = max((len(g["experiments"]) for g in G.values()), default=0)
        for j in range(kmax + 1):
            need = {}
            for (pid, t), g in G.items():
                cons = consistent_set(g, j)
                if j < len(g["experiments"]):
                    e = g["experiments"][j]
                    sh = shape_of(e)
                    for wi, (fi, di) in enumerate(W.WORLDS):
                        k = key(sh, fi, e["alpha"] + W.DELTAS[di])
                        if cons[wi] and k not in C:
                            need[k] = (sh, fi, e["alpha"] + W.DELTAS[di])
                elif j == len(g["experiments"]) and g["submission"] is not None:
                    s, spec = g["submission"], T[t]["spec"]
                    sh = shape_of(s)
                    for wi, (fi, di) in enumerate(W.WORLDS):
                        for off in (0.0, spec["off_dalpha"]):
                            k = key(sh, fi, s["alpha"] + W.DELTAS[di] + off)
                            if cons[wi] and k not in C:
                                need[k] = (sh, fi, s["alpha"] + W.DELTAS[di] + off)
            print(f"stage {j}:", flush=True)
            compute(need)
    need = {}
    for (pid, t), g in G.items():
        if a.lazy:
            break
        spec = T[t]["spec"]
        for e in g["experiments"]:
            sh = shape_of(e)
            for wi, (fi, di) in enumerate(W.WORLDS):
                k = key(sh, fi, e["alpha"] + W.DELTAS[di])
                if k not in C:
                    need[k] = (sh, fi, e["alpha"] + W.DELTAS[di])
        s = g["submission"]
        if s is not None:
            sh = shape_of(s)
            for wi, (fi, di) in enumerate(W.WORLDS):
                for off in (0.0, spec["off_dalpha"]):
                    k = key(sh, fi, s["alpha"] + W.DELTAS[di] + off)
                    if k not in C:
                        need[k] = (sh, fi, s["alpha"] + W.DELTAS[di] + off)
    compute(need)
    L = R.Lib()
    Scache = {}
    rows = []
    for (pid, t), g in sorted(G.items()):
        tk = T[t]
        spec, wt = tk["spec"], int(tk["world_index"])
        cons = np.ones(W.NW, bool)
        sym_mismatch = 0
        for e in g["experiments"]:
            sh = shape_of(e)
            q = e["quantity"]
            col = {"cl": "cl", "cd": "cd", "cm": "cm", "xtr_top": "xtr_top"}[q]
            obs = W.NC if e["symbol"] == "NC" else int(e["symbol"])
            symw = np.full(W.NW, -1, int)
            for wi, (fi, di) in enumerate(W.WORLDS):
                r = C.get(key(sh, fi, e["alpha"] + W.DELTAS[di]))
                if r is None:          # lazy mode: world already excluded by an earlier experiment
                    continue
                symw[wi] = W.quantise(q, r.get(col) if r.get("converged") else None)
            sym_mismatch += int(symw[wt] != obs)
            cons &= symw == obs
        if not cons[wt]:   # should not happen; keep the true world in C so that metrics stay defined
            cons[wt] = True
        nC = int(cons.sum())
        row = {"player": pid, "task": t, "tier": tk["tier"], "n_exp": len(g["experiments"]),
               "quantities": [e["quantity"] for e in g["experiments"]], "symbols": [e["symbol"] for e in g["experiments"]],
               "I_bits": float(np.log2(W.NW / nC)), "n_consistent": nC, "sym_mismatch": sym_mismatch,
               "s0_task": tk["s0"]}
        if t not in Scache:
            Scache[t] = L.success(spec).reshape(-1, W.NW)
        S = Scache[t]
        pw = S[:, cons].mean(1)
        j = int(np.argmax(pw))
        row["s_post_lib"] = float(pw[j])
        row["lib_post_opt_true"] = bool(S[j, wt])
        s = g["submission"]
        row["submitted"] = s is not None
        if s is None:
            row.update(success=False, s_post=0.0, s_prior=0.0)
        else:
            sh = shape_of(s)
            props = bez.props(sh)
            okw = np.zeros(W.NW, bool)
            have = np.zeros(W.NW, bool)
            for wi, (fi, di) in enumerate(W.WORLDS):
                at = s["alpha"] + W.DELTAS[di]
                dp, op = C.get(key(sh, fi, at)), C.get(key(sh, fi, at + spec["off_dalpha"]))
                if dp is None or op is None:     # lazy mode: only the consistent worlds are evaluated
                    continue
                have[wi] = True
                okw[wi] = W.check(spec, dp, op, props, SL.cd_ref(fi, spec["cl_target"]))[0]
            assert have[cons].all(), (pid, t)
            row.update(success=bool(s["success"]), s_post=float(okw[cons].mean()),
                       s_prior=(float(okw.mean()) if have.all() else None),
                       grade_mismatch=int(bool(okw[wt]) != bool(s["success"])),
                       checks=s.get("checks"), design={k: s[k] for k in bez.KEYS})
        row["conversion_ratio"] = row["s_post"] / row["s_post_lib"] if row["s_post_lib"] > 0 else None
        rows.append(row)
    json.dump(rows, open(os.path.join(a.out, "per_game.json"), "w"), indent=0)
    pp = {}
    for r in rows:
        pp.setdefault(r["player"], []).append(r)
    summ = {}
    for pid, rs in sorted(pp.items()):
        n = len(rs)
        k = sum(r["success"] for r in rs)
        summ[pid] = {"n": n, "successes": k, "s": k / n, "ci95": list(R.wilson(k, n)),
                     "mean_I_bits": float(np.mean([r["I_bits"] for r in rs])),
                     "mean_exp": float(np.mean([r["n_exp"] for r in rs])),
                     "mean_s_post": float(np.mean([r["s_post"] for r in rs])),
                     "mean_s_prior": (float(np.mean([r["s_prior"] for r in rs])) if all(r["s_prior"] is not None for r in rs) else None),
                     "mean_s_post_lib": float(np.mean([r["s_post_lib"] for r in rs])),
                     "lib_post_opt_true": float(np.mean([r["lib_post_opt_true"] for r in rs])),
                     "sym_mismatch": int(sum(r["sym_mismatch"] for r in rs)),
                     "grade_mismatch": int(sum(r.get("grade_mismatch", 0) for r in rs))}
    json.dump(summ, open(os.path.join(a.out, "per_player.json"), "w"), indent=1)
    for pid, v in summ.items():
        print(pid, {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in v.items()})


if __name__ == "__main__":
    main()
