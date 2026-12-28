"""Reference agents for the DIGITAL LOGIC family + Monte-Carlo calibration.

Agents (all use the same posterior machinery; posterior = prior table restricted to functions consistent with the
answers so far, weighted by prior counts — out/prior_table.npz, an independent Monte-Carlo sample of the prior):
  blind  : no queries; submits a circuit for the prior-MAP function (success prob = s0)
  random : K distinct uniformly random rows, then MAP function -> exact (min-gate) SAT synthesis
  greedy : adaptive; each query is the row maximising the posterior entropy of the answer bit
           (= expected information gain, deterministic channel), ties broken uniformly; then MAP + synthesis
Fallback if no table function is consistent: minimum-gate SAT circuit consistent with the observed rows (Occam).

  python agents.py calib [--n 3000] [--Ks 0,2,4,...]   # MC over fresh prior draws -> out/calibration.json
  python agents.py tasks [--K 10]                      # the 20 referee tasks (via secrets) -> out/ref_tasks.json
"""
import os as _os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    _os.environ.setdefault(_v, "1")   # one BLAS thread per worker (avoid oversubscription)
import argparse
import json
import math
import os
import random
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import G_MAX, K_QUERIES, N_IN, ROWS, eval_netlist, sample_circuit, to_json, parse_netlist  # noqa: E402
from synth import synth_tt, synthesize  # noqa: E402

_T = {}


def table():
    if not _T:
        z = np.load(os.path.join(HERE, "out", "prior_table.npz"))
        u, c = z["u"], z["c"].astype(np.float64)
        bits = ((u[:, None] >> np.arange(ROWS, dtype=np.uint64)[None, :]) & np.uint64(1)).astype(np.float32)
        _T.update(u=u, w=(c / c.sum()), bits=bits)
    return _T


class Posterior:
    def __init__(self):
        T = table()
        self.idx = np.arange(len(T["u"]))
        self.obs = {}

    def update(self, r, y):
        T = table()
        self.obs[r] = y
        self.idx = self.idx[((T["u"][self.idx] >> np.uint64(r)) & np.uint64(1)) == y]

    def p1(self):
        T = table()
        w = T["w"][self.idx].astype(np.float32)
        if len(self.idx) == len(T["u"]):
            if "p1_root" not in T:
                T["p1_root"] = (w @ T["bits"]).astype(np.float64) / w.sum()
            return T["p1_root"]
        return (w @ T["bits"][self.idx]).astype(np.float64) / max(float(w.sum()), 1e-300)

    def map(self):
        T = table()
        if len(self.idx) == 0:
            return None, 0.0
        w = T["w"][self.idx]
        j = int(np.argmax(w))
        return int(T["u"][self.idx[j]]), float(w[j] / w.sum())

    def mass(self):
        return float(table()["w"][self.idx].sum())


def H2(p):
    p = np.clip(p, 1e-15, 1 - 1e-15)
    return -(p * np.log2(p) + (1 - p) * np.log2(1 - p))


def run_agent(kind, K, oracle, rng, do_synth=True):
    """oracle(r)->bit. Returns dict with queries, map function, circuit, posterior stats."""
    P = Posterior()
    qs = []
    if kind == "random":
        rows = rng.sample(range(ROWS), K)
    for k in range(K if kind != "blind" else 0):
        if kind == "random":
            r = rows[k]
        else:
            h = H2(P.p1())
            h[list(P.obs)] = -1
            best = np.flatnonzero(h >= h.max() - 1e-12)
            r = int(rng.choice(list(best)))
        y = oracle(r)
        P.update(r, y)
        qs.append((r, y))
    f, pmap = P.map()
    res = dict(agent=kind, K=K, queries=qs, n_consistent=int(len(P.idx)), post_map=pmap,
               I_bits=-math.log2(P.mass()) if P.mass() > 0 else None, fallback=f is None)
    if f is None:
        g = synthesize(dict(qs), G_MAX) if do_synth else None
        res["circuit"] = to_json(g) if g else None
        res["design_tt"] = eval_netlist(g, N_IN + len(g) - 1) if g else None
    else:
        res["design_tt"] = f
        if do_synth:
            g = synth_tt(f, G_MAX)
            res["circuit"] = to_json(g) if g else None
            if g is None:
                res["design_tt"] = None
    return res


def _calib_job(args):
    kind, K, seeds = args
    table()
    out = []
    for s in seeds:
        _, tt, _ = sample_circuit(random.Random(s))
        rng = random.Random(s + 7_000_000)
        r = run_agent(kind, K, lambda x: (tt >> x) & 1, rng, do_synth=False)
        out.append(dict(seed=s, success=r["design_tt"] == tt, n_cons=r["n_consistent"], post_map=r["post_map"],
                        fallback=r["fallback"]))
    return kind, K, out


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def calib(n, Ks, workers):
    s0 = json.load(open(os.path.join(HERE, "out", "s0.json")))["s0"]
    seeds = list(range(50_000_000, 50_000_000 + n))   # independent of tasks (2627..) and table seeds
    jobs = []
    step = 50
    for K in Ks:
        for kind in ("random", "greedy"):
            if K == 0 and kind == "greedy":
                continue
            for i in range(0, n, step):
                jobs.append((kind, K, seeds[i:i + step]))
    t0 = time.time()
    table()
    Posterior().p1()   # load table + root marginals before fork (shared copy-on-write)
    res = []
    with Pool(workers) as P:
        for i, r in enumerate(P.imap_unordered(_calib_job, jobs)):
            res.append(r)
            if i % 20 == 0:
                print(f"  {i + 1}/{len(jobs)} jobs, {time.time() - t0:.0f}s", flush=True)
    agg = {}
    for kind, K, out in res:
        agg.setdefault((kind, K), []).extend(out)
    rows = []
    for (kind, K), out in sorted(agg.items(), key=lambda x: (x[0][1], x[0][0])):
        k = sum(o["success"] for o in out)
        m = len(out)
        s = k / m
        lo, hi = wilson(k, m)
        G = math.log2(s / s0) if s > 0 else None
        rows.append(dict(agent="blind" if K == 0 else kind, K=K, n=m, successes=k, s=s, s_ci95=[lo, hi],
                         Gamma=G, Gamma_ci95=[math.log2(lo / s0) if lo > 0 else None, math.log2(hi / s0)],
                         L_used=K, eta=(G / K if (G is not None and K > 0) else None),
                         T1_ceiling=min(1.0, 2 ** K * s0), log2_ceiling=min(math.log2(1 / s0), K),
                         mean_post_map=float(np.mean([o["post_map"] for o in out])),
                         fallback_rate=float(np.mean([o["fallback"] for o in out]))))
        print(f"{rows[-1]['agent']:7s} K={K:2d} s={s:.4f} [{lo:.4f},{hi:.4f}] Gamma={G} eta={rows[-1]['eta']}")
    json.dump(dict(s0=s0, n_per_cell=n, seeds=f"{seeds[0]}..{seeds[-1]}", rows=rows, seconds=time.time() - t0),
              open(os.path.join(HERE, "out", "calibration.json"), "w"), indent=1)


def tasks(K):
    sec = json.load(open(os.path.join(HERE, "secrets", "tasks.json")))
    s0 = json.load(open(os.path.join(HERE, "out", "s0.json")))["s0"]
    out = {}
    for kind in ("blind", "random", "greedy"):
        rows = []
        for tid, v in sorted(sec["tasks"].items()):
            tt = int(v["tt"], 16)
            rng = random.Random(f"{kind}-{tid}")
            r = run_agent(kind, K, lambda x: (tt >> x) & 1, rng)
            ok = False
            if r["circuit"]:
                g, o = parse_netlist(r["circuit"])
                ok = eval_netlist(g, o) == tt
            rows.append(dict(task=tid, success=ok, n_queries=len(r["queries"]), n_consistent=r["n_consistent"],
                             post_map=r["post_map"], gates=len(r["circuit"]["gates"]) if r["circuit"] else None,
                             fallback=r["fallback"]))
        k = sum(x["success"] for x in rows)
        s = k / len(rows)
        out[kind] = dict(K=0 if kind == "blind" else K, successes=k, n=len(rows), s=s, s_ci95=wilson(k, len(rows)),
                         Gamma=math.log2(s / s0) if s > 0 else None,
                         eta=(math.log2(s / s0) / K if s > 0 and kind != "blind" else None), per_task=rows)
        print(kind, k, "/", len(rows))
    json.dump(out, open(os.path.join(HERE, "out", "ref_tasks.json"), "w"), indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["calib", "tasks"])
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--Ks", default="0,2,4,6,8,10,12,14,16,20")
    ap.add_argument("--K", type=int, default=K_QUERIES)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    if a.mode == "calib":
        calib(a.n, [int(x) for x in a.Ks.split(",")], a.workers)
    else:
        tasks(a.K)
