#!/usr/bin/env python3
"""Reference ladders at the P2a-c hard tiers (reference agents only; no language-model players).

Reuses the family reference code unchanged (exp/eng/logic/ladder.py + agents.py, exp/eng/control/agents.py,
exp/eng/fluids/ladder.py logic + agents.py + decomp_exact.py).  Two kinds of estimates per tier:
  prior : Monte Carlo over FRESH draws from the prior (seed bases distinct from every earlier ladder / calibration /
          task seed) -> population reference success with Wilson 95% intervals;
  set   : the same reference on the 20 tasks of the committed fresh evaluation set (private key, read from
          exp/eng/<family>/secrets/private/<tag>/tasks.json); per-task records stay in that private directory,
          only aggregates go to exp/p2x/out/ladders.json.

  python exp/p2x/ladders.py logic-prior   [--n 2000] [--workers 14]       K = 9, 10 (greedy, random)
  python exp/p2x/ladders.py noisy-prior   [--n 1000] [--workers 14]       eps = 0.1, K = 16, 24 (not run: the P2
                                          release prior MC, n = 500 per cell, is used; summary copies it)
  python exp/p2x/ladders.py logic-set     --tag p2a  [--reps 50]          K = 9, 10  (greedy; 50 tie-break seeds/task)
  python exp/p2x/ladders.py noisy-set     --tag p2an [--reps 50]          eps = 0.1, K = 16, 24 (run with --reps 20)
  python exp/p2x/ladders.py control       --which calib|prior|set [--tag p2b] [--n 60] [--workers 14]   K = 1, 2, 3
  python exp/p2x/ladders.py fluids        --which calib|set [--tag p2c] [--workers 14]                  K = 1..4
  python exp/p2x/ladders.py summary
"""
import argparse
import json
import math
import os
import sys
import time

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
os.environ.setdefault("NUMBA_NUM_THREADS", "1")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ENG = os.path.join(ROOT, "exp", "eng")
OUT = os.path.join(HERE, "out")
RAW = os.path.join(HERE, "out", "ladder_raw")          # aggregates of prior/calib runs (no secrets)
os.makedirs(RAW, exist_ok=True)

LOGIC_KS, NOISY_KS, NOISY_EPS = [9, 10], [16, 24], 0.1
CONTROL_KS, FLUIDS_KS = [1, 2, 3], [1, 2, 3, 4]
SEED_LOGIC, SEED_NOISY = 62_000_000, 72_000_000          # logic/ladder.py uses 60M / 70M, calibration 50M
SEED_CONTROL_PRIOR = 2027 + 300 + 9_000_000               # control calib uses SEED_BASE+OFFSET+5000+i
FAMILY_TAG = {"logic": "p2a", "noisy": "p2an", "control": "p2b", "fluids": "p2c"}


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def mean_ci(xs):
    """Mean with a normal 95% interval over tasks (per-task values in [0,1])."""
    n = len(xs)
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) if n > 1 else 0.0
    h = 1.96 * sd / math.sqrt(n)
    return m, (max(0.0, m - h), min(1.0, m + h))


def private(family, tag):
    return os.path.join(ENG, family, "secrets", "private", tag)


def save(name, obj):
    p = os.path.join(RAW, name + ".json")
    json.dump(obj, open(p, "w"), indent=1)
    print("wrote", p, flush=True)


def _family(fam):
    d = os.path.join(ENG, fam)
    sys.path.insert(0, d)
    sys.path.insert(1, ENG)
    os.chdir(d)
    return d


# ------------------------------------------------------------------ logic
def logic_prior(a):
    _family("logic")
    import ladder as LD
    s0 = json.load(open(os.path.join(ENG, "logic", "out", "s0.json")))["s0"]
    seeds = list(range(SEED_LOGIC, SEED_LOGIC + a.n))
    jobs = [(kind, K, seeds[i:i + 25]) for K in LOGIC_KS for kind in ("greedy", "random") for i in range(0, a.n, 25)]
    agg, sec = LD.run(jobs, LD._ladder_job, a.workers)
    rows = []
    for (kind, K), out in sorted(agg.items(), key=lambda x: (x[0][1], x[0][0])):
        k = sum(o["success"] for o in out)
        sp = sum(o["post_map"] for o in out) / len(out)
        se = math.sqrt(sum((o["post_map"] - sp) ** 2 for o in out) / (len(out) - 1) / len(out))
        rows.append(dict(agent=kind, K=K, n=len(out), successes=k, s=k / len(out), s_ci95=wilson(k, len(out)),
                         s_post=sp, s_post_ci95=(sp - 1.96 * se, sp + 1.96 * se), Gamma_post=math.log2(sp / s0),
                         ceiling=min(1.0, 2 ** K * s0), R_max=K))
        print(rows[-1], flush=True)
    save("logic_prior", dict(s0=s0, seeds=f"{seeds[0]}..{seeds[-1]}", rows=rows, seconds=sec))


def noisy_prior(a):
    _family("logic")
    import ladder as LD
    s0 = json.load(open(os.path.join(ENG, "logic", "out", "s0.json")))["s0"]
    seeds = list(range(SEED_NOISY, SEED_NOISY + a.n))
    jobs = [(NOISY_EPS, K, seeds[i:i + 25]) for K in NOISY_KS for i in range(0, a.n, 25)]
    agg, sec = LD.run(jobs, LD._noisy_job, a.workers)
    rows = []
    for (e, K), out in sorted(agg.items()):
        k = sum(o["success"] for o in out)
        sp = sum(o["post_map"] for o in out) / len(out)
        R = K * math.log2(2 * (1 - e))
        rows.append(dict(agent="greedy", eps=e, K=K, n=len(out), successes=k, s=k / len(out),
                         s_ci95=wilson(k, len(out)), s_post=sp, Gamma_post=math.log2(sp / s0), R_max=R,
                         ceiling=min(1.0, 2 ** R * s0)))
        print(rows[-1], flush=True)
    save("noisy_prior", dict(s0=s0, seeds=f"{seeds[0]}..{seeds[-1]}", rows=rows, seconds=sec))


def _logic_set_job(args):
    kind, K, tid, tt, reps, eps = args
    import random
    import numpy as np
    import agents as AG
    import ladder as LD
    if eps:
        # the noisy reference of logic/ladder.py on a fixed function, with fresh noise/tie-break seeds per rep
        T = AG.table()
        u, w0, bits = T["u"], T["w"], T["bits"]
        succ, post = [], []
        for r in range(reps):
            rng = np.random.default_rng([int(tt[:12], 16) % (2**31), r, K])
            lw = np.log(w0).copy()
            ttv = int(tt, 16)
            for _ in range(K):
                w = np.exp(lw - lw.max()); w /= w.sum()
                q1 = eps + (1 - 2 * eps) * (w.astype(np.float32) @ bits).astype(np.float64)
                h = AG.H2(q1)
                row = int(rng.choice(np.flatnonzero(h >= h.max() - 1e-12)))
                y = ((ttv >> row) & 1) ^ int(rng.random() < eps)
                b = ((u >> np.uint64(row)) & np.uint64(1)).astype(np.int8)
                lw += np.where(b == y, math.log(1 - eps), math.log(eps))
            w = np.exp(lw - lw.max()); w /= w.sum()
            j = int(np.argmax(w))
            succ.append(int(u[j]) == ttv); post.append(float(w[j]))
        return tid, K, succ, post
    ttv = int(tt, 16)
    succ, post = [], []
    for r in range(reps):
        res = AG.run_agent(kind, K, lambda x: (ttv >> x) & 1, random.Random(1_000_003 * r + 17 * K + 5), do_synth=False)
        succ.append(res["design_tt"] == ttv); post.append(res["post_map"])
    return tid, K, succ, post


def logic_set(a, noisy=False):
    _family("logic")
    import ladder as LD
    from multiprocessing import Pool
    tag = a.tag or FAMILY_TAG["noisy" if noisy else "logic"]
    tasks = json.load(open(os.path.join(private("logic", tag), "tasks.json")))["tasks"]
    Ks, eps = (NOISY_KS, NOISY_EPS) if noisy else (LOGIC_KS, 0.0)
    jobs = [("greedy", K, tid, t["tt"], a.reps, eps) for K in Ks for tid, t in sorted(tasks.items())]
    import agents as AG
    AG.table(); AG.Posterior().p1()
    per = {}
    t0 = time.time()
    with Pool(a.workers) as P:
        for tid, K, succ, post in P.imap_unordered(_logic_set_job, jobs):
            per.setdefault(K, {})[tid] = dict(s=sum(succ) / len(succ), s_post=sum(post) / len(post))
    json.dump(per, open(os.path.join(private("logic", tag), "p2x_reference_per_task.json"), "w"), indent=1)
    rows = []
    for K in Ks:
        xs = [per[K][t]["s"] for t in sorted(per[K])]
        m, ci = mean_ci(xs)
        rows.append(dict(agent="greedy", K=K, eps=eps, n_tasks=len(xs), reps=a.reps, s=m, s_ci95_tasks=ci,
                         s_post=sum(per[K][t]["s_post"] for t in per[K]) / len(xs),
                         tasks_with_s_ge_half=sum(x >= 0.5 for x in xs)))
        print(rows[-1], flush=True)
    save(f"{'noisy' if noisy else 'logic'}_set_{tag}", dict(tag=tag, rows=rows, seconds=time.time() - t0))


# ------------------------------------------------------------------ control
def control(a):
    _family("control")
    import agents as AG
    import plant as PL
    insts = {}
    if a.which == "calib":
        insts = json.load(open(os.path.join(ENG, "control", "data", "calib_instances.json")))
    elif a.which == "prior":
        import make_tasks as MT
        import sim as SM
        G = SM.design_grid()
        cache = os.path.join(RAW, "control_prior_instances.json")
        if os.path.exists(cache):
            insts = json.load(open(cache))
        for i in range(1, a.n + 1):
            k = f"q{i:03d}"
            if k not in insts:
                insts[k] = MT.make_instance(SEED_CONTROL_PRIOR + i, G)
        json.dump(insts, open(cache, "w"))
    else:
        tag = a.tag or FAMILY_TAG["control"]
        insts = json.load(open(os.path.join(private("control", tag), "tasks.json")))["tasks"]
    insts = dict(sorted(insts.items())[: a.n]) if a.which != "set" else insts
    outp = (os.path.join(private("control", a.tag or FAMILY_TAG["control"]), "p2x_ref_runs.jsonl") if a.which == "set"
            else os.path.join(RAW, f"control_{a.which}_runs.jsonl"))
    done = set()
    if a.which == "calib" and not os.path.exists(outp):
        # pool the P2 release's own greedy_post runs at K = 1..3 (first 30 calibration plants, exp/eng/control/
        # out/ref_runs.jsonl) instead of re-running them; only k031..k060 are run here
        with open(outp, "w") as f:
            for l in open(os.path.join(ENG, "control", "out", "ref_runs.jsonl")):
                r = json.loads(l)
                if r["set"] == "calib" and r["agent"] == "greedy_post" and r["K"] in CONTROL_KS:
                    f.write(json.dumps({**{k: r[k] for k in ("set", "instance", "agent", "K", "success", "n_queries",
                                                             "secs")}, "source": "p2_release"}) + "\n")
    if os.path.exists(outp):
        done = {(json.loads(l)["instance"], json.loads(l)["K"]) for l in open(outp)}
    jobs = []
    for K in CONTROL_KS:
        for n, (iid, inst) in enumerate(sorted(insts.items())):
            if (iid, K) not in done:
                jobs.append((a.which, iid, inst, "greedy_post", K, 104729 * n + 13 * K + 99))
    print(len(jobs), "control jobs", flush=True)
    import multiprocessing as mp
    pool = mp.get_context("fork").Pool(a.workers)
    for r in pool.imap_unordered(AG.run_one, jobs):
        with open(outp, "a") as f:
            f.write(json.dumps({k: r[k] for k in ("set", "instance", "agent", "K", "success", "n_queries", "secs")}) + "\n")
        print(r["instance"], r["K"], r["success"], r["secs"], flush=True)
    rows = []
    recs = [json.loads(l) for l in open(outp)]
    for K in CONTROL_KS:
        v = [r for r in recs if r["K"] == K]
        k = sum(r["success"] for r in v)
        rows.append(dict(agent="greedy_post", K=K, n=len(v), successes=k, s=k / len(v) if v else None,
                         s_ci95=wilson(k, len(v))))
        print(rows[-1], flush=True)
    save(f"control_{a.which}" + (f"_{a.tag or FAMILY_TAG['control']}" if a.which == "set" else ""), dict(rows=rows))


# ------------------------------------------------------------------ fluids
def _fluids_job(args):
    which, n, iid, theta = args
    import numpy as np
    import agents as AG
    import decomp_exact as DE
    import world as W
    rng = np.random.default_rng([11, n, 7, 2])
    C = AG.ALL_THETA
    rec = {"set": which, "instance": iid, "K": {}}
    t0 = time.time()
    for K in FLUIDS_KS:
        closed, speed, tcv, node = AG.greedy_query(C, rng)
        obs = int(W.observe(np.array([theta]), closed, speed, tcv, node)[0])
        C = C[W.observe(C, closed, speed, tcv, node) == obs]
        if len(C) <= 300:
            e = DE.exact_post(C, None, theta)
            r = {"C": int(len(C)), "exact": True, "success": bool(e["bayes_design_success_on_truth"]),
                 "p_post": float(e["p_bayes_cond"])}
        else:
            U, sp, val = AG.posterior_design(C, rng)
            ok, _ = W.evaluate_design(np.array([theta]), U, sp, 0)
            r = {"C": int(len(C)), "exact": False, "success": bool(ok[0])}
        rec["K"][K] = r
    rec["seconds"] = round(time.time() - t0, 1)
    return rec


def fluids(a):
    _family("fluids")
    if a.which == "calib":
        insts = json.load(open(os.path.join(ENG, "fluids", "data", "calib_instances.json")))["tasks"]
        outp = os.path.join(RAW, "fluids_calib_runs.jsonl")
    else:
        tag = a.tag or FAMILY_TAG["fluids"]
        insts = json.load(open(os.path.join(private("fluids", tag), "tasks.json")))["tasks"]
        outp = os.path.join(private("fluids", tag), "p2x_ref_runs.jsonl")
    done = {json.loads(l)["instance"] for l in open(outp)} if os.path.exists(outp) else set()
    jobs = [(a.which, n, iid, int(T["theta_index"])) for n, (iid, T) in enumerate(sorted(insts.items())) if iid not in done]
    print(len(jobs), "fluids jobs", flush=True)
    import multiprocessing as mp
    pool = mp.get_context("fork").Pool(a.workers)
    for rec in pool.imap_unordered(_fluids_job, jobs):
        with open(outp, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(rec["instance"], {k: int(v["success"]) for k, v in rec["K"].items()}, rec["seconds"], flush=True)
    recs = [json.loads(l) for l in open(outp)]
    rows = []
    for K in FLUIDS_KS:
        v = [r["K"][str(K)] for r in recs]
        k = sum(x["success"] for x in v)
        rows.append(dict(agent="greedy+bayes", K=K, n=len(v), successes=k, s=k / len(v), s_ci95=wilson(k, len(v)),
                         exact_fraction=sum(x["exact"] for x in v) / len(v)))
        print(rows[-1], flush=True)
    save(f"fluids_{a.which}" + (f"_{a.tag or FAMILY_TAG['fluids']}" if a.which == "set" else ""), dict(rows=rows))


def summary(a):
    out = {}
    for f in sorted(os.listdir(RAW)):
        if f.endswith(".json") and not f.endswith("_instances.json"):
            out[f[:-5]] = json.load(open(os.path.join(RAW, f)))
    # P2's own prior Monte Carlo for the noisy tier (n = 500 per cell, exp/eng/logic/ladder.py noisy; seeds 70M..)
    lad = json.load(open(os.path.join(ENG, "logic", "out", "ladder.json")))
    out["noisy_prior_p2_n500"] = {"source": "exp/eng/logic/out/ladder.json (P2 release)",
                                  "rows": [r for r in lad["noisy"]["rows"] if r["eps"] == NOISY_EPS and r["K"] in NOISY_KS]}
    json.dump(out, open(os.path.join(OUT, "ladders.json"), "w"), indent=1)
    for k, v in out.items():
        for r in v.get("rows", []):
            print(k, {x: (round(y, 3) if isinstance(y, float) else y) for x, y in r.items()})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["logic-prior", "noisy-prior", "logic-set", "noisy-set", "control", "fluids", "summary"])
    ap.add_argument("--n", type=int, default=None)
    ap.add_argument("--reps", type=int, default=50)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--which", default="calib")
    ap.add_argument("--tag")
    a = ap.parse_args()
    if a.n is None:
        a.n = {"logic-prior": 2000, "noisy-prior": 1000, "control": 60}.get(a.mode, 0)
    {"logic-prior": logic_prior, "noisy-prior": noisy_prior, "logic-set": logic_set,
     "noisy-set": lambda x: logic_set(x, noisy=True), "control": control, "fluids": fluids, "summary": summary}[a.mode](a)


if __name__ == "__main__":
    main()
