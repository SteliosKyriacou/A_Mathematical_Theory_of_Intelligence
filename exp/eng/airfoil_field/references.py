#!/usr/bin/env python3
"""References of P2e: blind design (s0), field-reading engineer / images reader / scalar reader (approximate Bayes
over world particles, library model), information per experiment per return mode, ladders with CIs.  Every final
design is graded by LIVE XFOIL in the task's true world (simlayer.grade); experiment returns are produced by the
referee's own code (returns.measure / returns.scalar) under the true world with a reference noise key.

  references.py run  --set prior --n 60 --workers 6      # prior sample tasks (seeds 9000+i), library cm_max
  references.py run  --set pilot                          # the pilot set hf01..hf20 (secrets/tasks.json)
  references.py summary                                   # out/references.{json,md}

Agents (K = 0..3 experiments, all at the cruise condition):
  blind      argmax_{shape, alpha} prior success probability (library; alpha grid 0.25 deg), no experiment.
  reader(m)  m in {fields, images, scalar}: experiment 1 = the blind design; after each experiment the particle
             weights are multiplied by the likelihood of the return (refs2.Task.loglik); experiment k+1 = the
             posterior-best design; submission = posterior-best design over all shapes, alpha refined to 0.05 deg
             on the 5 best shapes.  'engineer' = reader(fields).
"""
import argparse
import concurrent.futures as cf
import json
import math
import os
import sys
import time

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import refs2 as R  # noqa: E402
import returns as RT  # noqa: E402
import simlayer as SL  # noqa: E402
import world as W  # noqa: E402

OUT = os.path.join(HERE, "out")
KMAX = 3
MODES = ("fields", "images", "scalar")
NOISE_KEY = "reference-noise-key-p2e"
_LIB = None
_CACHE = None
_REFP = None


def lib():
    global _LIB, _CACHE, _REFP
    if _LIB is None:
        _LIB = R.Lib()
        _CACHE = SL.EvalCache(os.path.join(HERE, "data", "eval_cache_refs.jsonl"))
        _REFP = SL.RefPolars(os.path.join(HERE, "data", "ref_polars_live.jsonl"))
    return _LIB


def cm_max_lib(L, spec):
    re, nc = SL.nominal_flow(spec)
    cl, cm = L.pred(0, math.log10(re), nc, L.grid, cols=(0, 3))
    return round(abs(R.interp_at_cl(cl[None], cm[None], np.array([spec["cl_nom"]]))[0]) + W.CM_TOL, 4)


def prior_tasks(n, base=9000):
    L = lib()
    out = {}
    for i in range(n):
        rng = np.random.default_rng(base + i)
        spec = W.draw_spec_raw(rng)
        spec["cm_max"] = cm_max_lib(L, spec)
        w = W.sample_worlds(rng, 1)[0]
        out[f"pr{i:03d}"] = {"spec": spec, "world": w}
    return out


def respond(v, alpha, w, spec, mode, ids):
    """Exactly what the referee returns for an experiment (cruise) in world w."""
    d = W.derived(spec, w)
    a_true = alpha + w["delta"]
    res, _, _ = _CACHE.get(v, d["re"], w["ncrit"], a_true, fields=True)
    g = RT.rng_for(NOISE_KEY, "speed", *ids)
    sp = float(d["V"] * (1 + RT.NOISE["speed_rel"] * g.standard_normal()))
    if not res.get("converged"):
        return {"converged": False, "speed": sp}
    if mode == "scalar":
        return RT.scalar(res, d["sigma"], sp)
    m = RT.measure(res, a_true, d["sigma"], NOISE_KEY, *ids)
    body = RT.to_json(m)
    body["speed"] = sp
    if mode == "images":   # what can be read off the figures: title (scalar values), transition lines, cavitation
        sc = RT.scalar(res, d["sigma"], sp)
        body = {**body, "cl": sc["cl"], "cd": sc["cd"], "cm": sc["cm"], "speed": round(sp, 1)}
    return body


def refine_alpha(T, w, top=5, step=0.05):
    """Posterior-best design with alpha refined on a fine grid for the top shapes (library interpolation)."""
    if T.succ is None:
        T.success_tensor()
    wn = w / w.sum()
    P = T.succ.astype(float) @ wn
    best_s = np.argsort(-P.max(1))[:top]
    fine = np.round(np.arange(R.ALPHAS[0], R.ALPHAS[-1] + 1e-9, step), 3)
    saved = R.ALPHAS
    try:
        R.ALPHAS = fine
        sub = R.Task.__new__(R.Task)
        sub.__dict__.update(T.__dict__)
        best = (None, None, -1)
        lib_ = T.lib
        for s in best_s:
            S_full = lib_.S
            lib_.S = 1
            A4 = lib_.A4
            G = lib_.geo
            lib_.A4, lib_.geo = A4[s:s + 1], [G[s]]
            try:
                sub.succ = None
                ss = sub.success_tensor()[0].astype(float) @ wn
            finally:
                lib_.A4, lib_.geo, lib_.S = A4, G, S_full
            k = int(np.argmax(ss))
            if ss[k] > best[2]:
                best = (int(s), float(fine[k]), float(ss[k]))
    finally:
        R.ALPHAS = saved
    return best


def run_task(args):
    tid, task, M = args
    L = lib()
    spec, w_true = task["spec"], task["world"]
    t0 = time.time()
    T = R.Task(L, spec, M=M, seed=abs(hash(tid)) % 2 ** 31)
    T.success_tensor()
    w0 = np.ones(T.M)
    sb, ab, s0 = T.best()
    rec = {"task": tid, "spec": spec, "world": w_true, "s0": s0, "blind": {"shape": sb, "alpha": ab},
           "n_feasible_prior": float(T.succ.any((0, 1)).mean())}

    def grade(s, a):
        ok, ch, det, _ = SL.grade(L.V[s], a, spec, w_true, _CACHE, _REFP)
        return {"shape": int(s), "name": L.names[s], "alpha": a, "success": bool(ok), "checks": ch}
    rec["blind"]["graded"] = grade(sb, ab)
    rec["readers"] = {}
    for mode in MODES:
        w = w0.copy()
        ll = np.zeros(T.M)
        hist = []
        s_e, a_e = sb, ab
        for k in range(1, KMAX + 1):
            resp = respond(L.V[s_e], a_e, w_true, spec, mode, (tid, mode, k))
            obs = R.obs_for_lik(resp, "fields" if mode != "scalar" else "scalar")
            ll = ll + T.loglik(obs, mode, s_e, a_e)
            w = np.exp(ll - ll.max())
            info = T.info_bits(w)
            s_f, a_f, p_f = refine_alpha(T, w)
            g = grade(s_f, a_f)
            hist.append({"k": k, "exp": {"shape": int(s_e), "alpha": a_e, "converged": resp.get("converged"),
                                         "cavitating": resp.get("cavitating")},
                         "bits": info["bits"], "bits_grid": info["bits_grid"], "ess": info["ess"], "submit": g,
                         "p_post": p_f})
            s_e, a_e, _ = T.best(w)
        rec["readers"][mode] = hist
    # oracle: best library design if the world were known (true world particle only) -- feasibility of the task
    T1 = R.Task(L, spec, worlds=[w_true])
    T1.success_tensor()
    rec["oracle_lib_feasible"] = bool(T1.succ.any())
    if rec["oracle_lib_feasible"]:
        s_o, a_o, _ = T1.best()
        rec["oracle"] = grade(s_o, a_o)
    rec["wall_s"] = round(time.time() - t0, 1)
    return rec


def wilson(k, n, z=1.96):
    if n == 0:
        return [float("nan")] * 2
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(c - h, 3), round(c + h, 3)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "summary"])
    ap.add_argument("--set", default="prior")
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--M", type=int, default=4000)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--tasks", default=os.path.join(W.SECRETS, "tasks.json"))
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.cmd == "run":
        if a.set == "prior":
            tasks = prior_tasks(a.n)
        else:
            tasks = {k: {"spec": v["spec"], "world": v["world"]} for k, v in json.load(open(a.tasks))["tasks"].items()}
        path = os.path.join(OUT, f"references_{a.set}.jsonl")
        done = set()
        if os.path.exists(path):
            done = {json.loads(l)["task"] for l in open(path)}
        jobs = [(t, v, a.M) for t, v in tasks.items() if t not in done]
        print(len(jobs), "tasks", flush=True)
        with cf.ProcessPoolExecutor(a.workers) as ex, open(path, "a") as fh:
            for rec in ex.map(run_task, jobs):
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
                print(rec["task"], "s0 %.3f" % rec["s0"], "blind", rec["blind"]["graded"]["success"],
                      {m: [h["submit"]["success"] for h in rec["readers"][m]] for m in MODES},
                      {m: [round(h["bits"], 1) for h in rec["readers"][m]] for m in MODES}, rec["wall_s"], flush=True)
    else:
        summary()


def summary():
    out = {}
    lines = ["# P2e references (live-XFOIL grading of every final design)", ""]
    for st in ("prior", "pilot"):
        path = os.path.join(OUT, f"references_{st}.jsonl")
        if not os.path.exists(path):
            continue
        recs = [json.loads(l) for l in open(path)]
        n = len(recs)
        s0 = float(np.mean([r["s0"] for r in recs]))
        blind = sum(r["blind"]["graded"]["success"] for r in recs)
        feas = sum(r["oracle_lib_feasible"] for r in recs)
        orac = sum(r.get("oracle", {}).get("success", False) for r in recs)
        o = {"n": n, "s0_lib": s0, "blind_realised": [blind / n, wilson(blind, n)],
             "true_world_library_feasible": feas / n, "oracle_known_world": [orac / n, wilson(orac, n)], "readers": {}}
        lines += [f"## set {st} (n = {n})", "",
                  f"s0 (library blind value, prior-averaged) = {s0:.3f}; blind design realised {blind}/{n} = {blind / n:.3f} "
                  f"{wilson(blind, n)}; library-feasible in the true world {feas}/{n}; known-world oracle (library) {orac}/{n}.", "",
                  "| reader | K=0 | K=1 | K=2 | K=3 | bits exp 1 | bits after 3 |", "|---|---|---|---|---|---|---|"]
        for m in MODES:
            row = [blind / n]
            cis = [wilson(blind, n)]
            for k in range(KMAX):
                c = sum(r["readers"][m][k]["submit"]["success"] for r in recs)
                row.append(c / n)
                cis.append(wilson(c, n))
            b1 = float(np.mean([r["readers"][m][0]["bits"] for r in recs]))
            b3 = float(np.mean([r["readers"][m][-1]["bits"] for r in recs]))
            o["readers"][m] = {"success": row, "ci": cis, "bits_exp1": b1, "bits_after_K3": b3,
                               "bits_per_k": [float(np.mean([r["readers"][m][k]["bits"] for r in recs])) for k in range(KMAX)]}
            lines.append(f"| {m} | " + " | ".join(f"{x:.2f} {c}" for x, c in zip(row, cis)) + f" | {b1:.1f} | {b3:.1f} |")
        lines.append("")
        out[st] = o
    W.save_json(out, os.path.join(OUT, "references.json"))
    open(os.path.join(OUT, "references.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
