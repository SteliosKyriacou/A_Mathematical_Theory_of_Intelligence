#!/usr/bin/env python3
"""Data for the P2e preliminary report's new figures (PRIOR tasks only, never evaluation items).

  nice -n 19 $CFD/bin/python compute.py designs   # blind / engineer / scalar reader / GP-BO designs on 3 prior tasks
  nice -n 19 $CFD/bin/python compute.py world     # how the hidden world shows up in the fields

Designs: blind, engineer (fields reader, K = 1) and scalar reader (K = 1) come from the recorded reference run
(exp/eng/airfoil_field/out/references_prior.jsonl).  The GP-BO design is a re-run of gpbo.run_bo (coef90, budget 10,
PYTHONHASHSEED fixed) that also returns the design; its outcome may differ from the logged run (different seed).
Every design is graded by live XFOIL in the task's true world (simlayer.grade); fields at cruise and polars at the
cruise and take-off Reynolds numbers are computed with the canonical XFOIL protocol.
"""
import concurrent.futures as cf
import json
import os
import pickle
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
AF = os.path.abspath(os.path.join(HERE, "..", "..", "..", "exp", "eng", "airfoil_field"))
sys.path.insert(0, AF)
import geom  # noqa: E402
import gpbo  # noqa: E402
import references as REF  # noqa: E402
import simlayer as SL  # noqa: E402
import world as W  # noqa: E402
import xf2  # noqa: E402

DATA = os.path.join(HERE, "..", "data")
TASKS = ["pr007", "pr002", "pr009"]
PGRID = np.round(np.arange(-3.0, 14.0 + 1e-9, 0.5), 2)


def recs():
    return {r["task"]: r for r in map(json.loads, open(os.path.join(AF, "out", "references_prior.jsonl")))}


def gpbo_design(tid, task, budget=10):
    """gpbo.run_bo for coef90, returning the best observed design at the budget."""
    L = REF.lib()
    spec, w = task["spec"], task["world"]
    d, cdr = gpbo.nominal(spec, L)
    rng = np.random.default_rng(1234 + int(tid[2:]))
    dim = 91
    Z, y, designs = [], [], []
    for k in range(1, budget + 1):
        if k == 1:
            z = np.zeros(dim)
        else:
            Za, ya = np.array(Z), np.array(y)
            inc = Za[int(np.argmax(ya))]
            cand = np.r_[np.clip(inc + 0.25 * rng.standard_normal((3000, dim)), -1, 1), rng.uniform(-1, 1, (1000, dim))]
            mu, sd = gpbo.gp_fit_predict(Za, ya, cand)
            z = cand[int(np.argmax(gpbo.ei(mu, sd, ya.max())))]
        v, a, valid = gpbo.decode("coef90", z)
        a = float(np.clip(a, *geom.ALPHA_BOUNDS))
        resp = REF.respond(v, a, w, spec, "fields", (tid, "coef90-prelim", k))
        Z.append(z)
        y.append(gpbo.score(resp, v, spec, d, cdr))
        designs.append((v, a))
    i = int(np.argmax(y))
    return designs[i][0], designs[i][1], {"best_step": i + 1, "scores": y}


def job_design(args):
    tid, label, v, alpha = args
    t = REF.prior_tasks(int(tid[2:]) + 1)[tid]
    spec, w = t["spec"], t["world"]
    d = W.derived(spec, w)
    cache = SL.EvalCache(None)
    refp = SL.RefPolars(os.path.join(AF, "data", "ref_polars_live.jsonl"))
    refp.path = None
    ok, ch, det, _ = SL.grade(v, alpha, spec, w, cache, refp)
    a = alpha + w["delta"]
    cr = xf2.evaluate(v, d["re"], w["ncrit"], a, fields=True)
    pol_c, _ = xf2.polar_array(v, d["re"], w["ncrit"], grid=PGRID, retry_max=12.0)
    pol_t, _ = xf2.polar_array(v, d["re_to"], w["ncrit"], grid=PGRID, retry_max=12.0)
    return {"task": tid, "label": label, "v": np.asarray(v), "alpha": alpha, "ok": ok, "checks": ch, "det": det,
            "cruise": cr, "pol_c": pol_c, "pol_t": pol_t, "grid": PGRID, "spec": spec, "world": w, "derived": d,
            "props": geom.props(v)}


def job_ref(tid):
    t = REF.prior_tasks(int(tid[2:]) + 1)[tid]
    d = W.derived(t["spec"], t["world"])
    refp = SL.RefPolars(os.path.join(AF, "data", "ref_polars_live.jsonl"))
    refp.path = None
    return tid, refp.get(d["re"], t["world"]["ncrit"])


def designs():
    R = recs()
    L = REF.lib()
    tasks = REF.prior_tasks(40)
    jobs, gp_meta = [], {}
    for tid in TASKS:
        r = R[tid]
        b = r["blind"]
        e = r["readers"]["fields"][0]["submit"]
        s = r["readers"]["scalar"][0]["submit"]
        jobs += [(tid, "blind", L.V[b["shape"]], b["alpha"]), (tid, "engineer (fields, K=1)", L.V[e["shape"]], e["alpha"]),
                 (tid, "scalar reader (K=1)", L.V[s["shape"]], s["alpha"])]
    with cf.ProcessPoolExecutor(3) as ex:
        gps = list(ex.map(gpbo_design, TASKS, [tasks[t] for t in TASKS]))
    for tid, (v, a, meta) in zip(TASKS, gps):
        jobs.append((tid, "GP-BO 91-D (K=10)", v, a))
        gp_meta[tid] = meta
    print("gpbo done", gp_meta, flush=True)
    with cf.ProcessPoolExecutor(6) as ex:
        out = list(ex.map(job_design, jobs))
        refs = dict(ex.map(job_ref, TASKS))
    names = {tid: {"blind": L.names[R[tid]["blind"]["shape"]],
                   "engineer": R[tid]["readers"]["fields"][0]["submit"]["name"],
                   "scalar": R[tid]["readers"]["scalar"][0]["submit"]["name"]} for tid in TASKS}
    pickle.dump({"designs": out, "ref_polars": refs, "ref_grid": SL.REF_GRID, "gp_meta": gp_meta, "names": names,
                 "reference_v": geom.REFERENCE}, open(os.path.join(DATA, "designs.pkl"), "wb"))
    for o in out:
        print(o["task"], o["label"], o["ok"], [k for k, x in o["checks"].items() if not x], flush=True)


def job_world(args):
    key, v, re, nc, a = args
    return key, xf2.evaluate(v, re, nc, a, fields=True)


def world():
    """One fixed design (engineer's pr007 design) in varied hidden worlds."""
    R = recs()
    L = REF.lib()
    tid = "pr007"
    t = REF.prior_tasks(8)[tid]
    spec = t["spec"]
    e = R[tid]["readers"]["fields"][0]["submit"]
    v = L.V[e["shape"]]
    base = {"eps": 0.0, "h": 0.8, "T": 15.0, "ncrit": 5.5, "delta": 0.0}
    jobs, meta = [], {}

    def add(key, w):
        d = W.derived(spec, w)
        meta[key] = {"world": w, "derived": d}
        jobs.append((key, v, d["re"], w["ncrit"], e["alpha"] + w["delta"]))
    for nc in (2.0, 5.5, 9.0):
        add(f"ncrit{nc}", {**base, "ncrit": nc})
    for dl in (-1.5, 1.5):
        add(f"delta{dl}", {**base, "delta": dl})
    for T in (5.0, 28.0):
        add(f"T{T}", {**base, "T": T})
    for eps in (-0.1, 0.1):
        add(f"eps{eps}", {**base, "eps": eps})
    with cf.ProcessPoolExecutor(6) as ex:
        res = dict(ex.map(job_world, jobs))
    # sigma over the (speed, depth, temperature) prior box (analytic)
    sig = {}
    for T in (5.0, 28.0):
        E, H = np.meshgrid(np.linspace(-0.1, 0.1, 41), np.linspace(0.4, 1.2, 41))
        S = np.vectorize(lambda ee, hh: W.derived(spec, {**base, "eps": ee, "h": hh, "T": T})["sigma"])(E, H)
        sig[T] = (E, H, S)
    pickle.dump({"task": tid, "spec": spec, "shape": e["name"], "alpha": e["alpha"], "v": v, "meta": meta, "res": res,
                 "sigma": sig}, open(os.path.join(DATA, "world.pkl"), "wb"))
    for k, r in res.items():
        print(k, r.get("converged"), r.get("cl"), r.get("cd"), r.get("xtr_top"), r.get("cp_min"), flush=True)


if __name__ == "__main__":
    os.makedirs(DATA, exist_ok=True)
    {"designs": designs, "world": world}[sys.argv[1]]()
