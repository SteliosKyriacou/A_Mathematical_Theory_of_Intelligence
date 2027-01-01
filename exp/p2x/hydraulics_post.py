#!/usr/bin/env python3
"""P2c (hydraulics) acquisition vs conversion for the campaign players, exact where tractable
(exp/eng/fluids/decomp_exact.py, applied to the revealed p2c key and referee log).

Per (player, task):  C = worlds (of all 163,800) reproducing every quantised reading;  I = log2(N / |C|) bits;
  p_sub_uncond  = posterior success of the submitted design (uniform posterior on C; exact, every |C|);
  if |C| <= --cmax:  exact Bayes design over all 36,900 admissible designs (decomp_exact.exact_post):
     p_bayes_cond / p_bayes_uncond (posterior conditioned on feasibility, as stated in the rules / unconditioned),
     p_sub_cond, and whether the exact Bayes design succeeds on the true world.
Output: out/analysis/hydraulics/post_exact.json (list of rows).
  hydraulics_post.py [--cmax 1000] [--workers 4]
"""
import argparse
import json
import math
import os
import sys
from collections import defaultdict
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__))
FL = os.path.join(os.path.dirname(HERE), "eng", "fluids")
sys.path.insert(0, FL)
sys.path.insert(0, os.path.dirname(FL))
for _v in ("OMP_NUM_THREADS", "NUMBA_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")   # the fluids kernels use numba prange: one thread per worker
OUT = os.path.join(HERE, "out", "analysis", "hydraulics", "post_exact.json")
CMAX = 1000   # the partition used in the paper (largest exact |C| 987, smallest non-exact 1043)


def job(args):
    import decomp_exact as DE
    import world as W
    p, t, theta, hist, design, success = args
    C = DE.consistent(hist)
    assert theta in set(C.tolist()), (p, t)
    r = {"player": p, "task": t, "n_queries": len(hist), "consistent": int(len(C)),
         "I_bits": math.log2(W.N_THETA / len(C)), "success": success, "submitted": design is not None}
    if design is not None:
        U, sp, _ = W.parse_design(design)
        ok, _ = W.evaluate_design(C, U, sp, 0)
        r["p_sub_uncond"] = float(ok.mean())
    if len(C) <= CMAX:
        e = DE.exact_post(C, design, theta)
        r.update({k: e[k] for k in ("feasible", "f_C", "p_bayes_cond", "p_bayes_uncond", "bayes_design_success_on_truth")})
        if design is not None:
            r["p_sub_cond"] = e["p_sub_cond"]
        r["exact"] = True
    else:
        r["exact"] = False
    return r


def main():
    global CMAX
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    ap = argparse.ArgumentParser()
    ap.add_argument("--cmax", type=int, default=CMAX)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    CMAX = a.cmax
    tasks = json.load(open(os.path.join(HERE, "revealed", "p2c", "tasks.json")))["tasks"]
    hist, sub, seen = defaultdict(list), {}, set()
    for line in open(os.path.join(HERE, "revealed", "p2c", "referee_log.jsonl")):
        r = json.loads(line)
        if r["player"].startswith("test"):
            continue
        seen.add((r["player"], r["task"]))
        if r["kind"] == "query":
            hist[(r["player"], r["task"])].append((r["query"], r["reading"]))
        elif r["kind"] == "submit":
            sub[(r["player"], r["task"])] = r
    done = {}
    if os.path.exists(OUT):
        done = {(r["player"], r["task"]): r for r in json.load(open(OUT))}
    jobs = [(p, t, int(tasks[t]["theta_index"]), hist[(p, t)], (sub.get((p, t)) or {}).get("design"),
             bool((sub.get((p, t)) or {}).get("grade", {}).get("success"))) for (p, t) in sorted(seen) if (p, t) not in done]
    print(len(jobs), "games to analyse;", len(done), "done", flush=True)
    rows = list(done.values())
    with get_context("fork").Pool(a.workers) as pool:
        for i, r in enumerate(pool.imap_unordered(job, jobs)):
            rows.append(r)
            print(i, {k: r.get(k) for k in ("player", "task", "consistent", "p_bayes_cond", "p_sub_uncond", "success")}, flush=True)
            if i % 10 == 0:
                json.dump(rows, open(OUT, "w"))
    json.dump(sorted(rows, key=lambda r: (r["player"], r["task"])), open(OUT, "w"), indent=0)
    print("->", OUT, len(rows))


if __name__ == "__main__":
    main()
