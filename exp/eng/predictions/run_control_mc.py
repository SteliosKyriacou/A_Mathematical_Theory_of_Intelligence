"""CONTROL family, held-out Monte Carlo (the in-sample surrogate is degenerate: one frequency test splits 3,000
sampled plants into ~1,700 outcome cells, so every policy identifies the plant).
Agent model: a pool of POOL feasible plants from the large prior sample (control/data/prior), with the success of
every reference-grid design precomputed; posterior weights w_theta * exp(-0.5 * d^2 / SIG^2), d = distance of the
pool plant's predicted quantized outcome to the observed one in quantization cells (the referee's quantization;
gain 1 dB, phase 10 deg wrapped, step 0.05; clip symbols match only clip symbols).  Planning partition (shared by
both planners): outcomes coarsened to 3 dB / 30 deg / 0.25.  True plants: NTRUTH held-out feasible plants of the
same sample (not in the pool); success of the submitted grid design is read from the precomputed matrix.
  info   : maximise the entropy of the (coarsened) predicted outcome under the current posterior
  goal   : maximise the expected posterior-optimal success after the experiment (same partition)
  random : uniformly random distinct experiments from the same 86-experiment pool
  python run_control_mc.py [workers] -> out/control_mc.json
"""
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FAM = os.path.join(os.path.dirname(HERE), "control")
sys.path.insert(0, FAM)
sys.path.insert(0, HERE)
import build_control as BC  # noqa: E402
import core  # noqa: E402
import plant as PL  # noqa: E402
import prior_sample as PS  # noqa: E402

POOL = 8000
NTRUTH = int(os.environ.get("NTRUTH", 200))
KMAX = 5
SIG = 4.0             # calibrated: mean posterior success ~ realized success (random policy, 150 truths)
SEED = 2027 + 300 + 66_000
_G = {}


def setup():
    if _G:
        return _G
    z = PS.load()
    feas = np.flatnonzero(z["feas"])
    rng = np.random.default_rng(SEED)
    perm = rng.permutation(feas)
    pool, truth = np.sort(perm[:POOL]), perm[POOL:POOL + NTRUTH]
    queries = [PL.validate_query({"type": "freq", "w": float(w)}) for w in np.geomspace(0.01, 100, 49)] + \
              [PL.validate_query({"type": "step", "t": float(t)}) for t in np.geomspace(0.1, 150, 36)] + \
              [PL.validate_query({"type": "step", "t": 200.0})]
    th = lambda idx: {k: v[idx] for k, v in z["th"].items()}  # noqa: E731
    Op = BC.codes(th(pool), queries)            # (Q, POOL)
    Ot = BC.codes(th(truth), queries)           # (Q, NTRUTH)
    isf = np.array([q["type"] == "freq" for q in queries])
    S = z["S"]                                   # (P, D) bool for all sample plants
    Sp = S[pool].T                               # (D, POOL)
    keep = Sp.any(1)
    _G.update(pool=pool, truth=truth, queries=queries, Op=Op, Ot=Ot, isf=isf, Sp=Sp[keep],
              Spf=Sp[keep].astype(np.float32), St=S[truth][:, keep], plan=planning_codes(Op, isf))
    return _G


def split_codes(O, isf):
    """freq code = g*1000 + p (g in dB or +-999, p in [-180,180)), step code = rint(y*100) + 1e6."""
    g = np.where(isf[:, None], np.floor((O + 500) / 1000).astype(np.int64), 0)
    p = np.where(isf[:, None], O - g * 1000, 0)
    y = np.where(isf[:, None], 0, O - 10**6)
    return g, p, y


def planning_codes(O, isf):
    g, p, y = split_codes(O, isf)
    gc = np.where(np.abs(g) == 999, g * 10, np.floor(g / 3))
    pc = np.floor(((p + 180) % 360) / 30)
    yc = np.where(np.abs(y) == 99900, y, np.floor(y / 25))
    return np.where(isf[:, None], gc * 100 + pc, yc + 10**7).astype(np.int64)


def dist2(Opool_q, o, isf_q):
    """squared distance in quantization cells of pool outcomes to observed code o for one query."""
    if isf_q:
        g = np.floor((Opool_q + 500) / 1000).astype(np.int64)
        p = Opool_q - g * 1000
        go = int(math.floor((o + 500) / 1000))
        po = o - go * 1000
        clip_mis = (np.abs(g) == 999) != (abs(go) == 999)
        dg = np.where((np.abs(g) == 999) | (abs(go) == 999), np.where(g == go, 0, 1e6), g - go)
        dp = ((p - po + 180) % 360 - 180) / 10.0
        return np.where(clip_mis, 1e6, dg.astype(float) ** 2 + dp ** 2)
    y = Opool_q - 10**6
    yo = o - 10**6
    clip = (np.abs(y) == 99900) | (abs(yo) == 99900)
    return np.where(clip, np.where(y == yo, 0.0, 1e6), ((y - yo) / 5.0) ** 2)


def best_design(w):
    v = G["Spf"] @ w.astype(np.float32)
    return int(np.argmax(v)), float(v.max() / w.sum())


def lookahead(w, qs):
    nz = np.flatnonzero(w > w.max() * 1e-4)
    P = core.Problem.__new__(core.Problem)
    P.w = w[nz] / w[nz].sum()
    P.N = len(nz)
    rows = np.flatnonzero(G["Sp"][:, nz].any(1))
    P.S = G["Sp"][np.ix_(rows, nz)]
    P.Sf = P.S.astype(np.float32)
    P.OBS = G["plan"][np.ix_(qs, nz)]
    P.E = len(qs)
    return P.lookahead(np.arange(P.N)), P


def run_truth(args):
    i, kind = args
    global G
    G = setup()
    rng = np.random.default_rng([SEED, i, hash(kind) % 1000])
    w = np.ones(POOL) / POOL
    asked = []
    out = {"i": i, "kind": kind, "s": [], "p_post": [], "ess": []}
    order = rng.permutation(len(G["queries"]))
    for k in range(KMAX + 1):
        d, pp = best_design(w)
        out["s"].append(bool(G["St"][i, d]))
        out["p_post"].append(pp)
        out["ess"].append(float(w.sum() ** 2 / (w ** 2).sum()))
        if k == KMAX:
            break
        qs = [q for q in range(len(G["queries"])) if q not in asked]
        if kind == "random":
            q = int([x for x in order if x not in asked][0])
        elif k == 0 and kind in G.get("root", {}):
            q = G["root"][kind]
        else:
            v, P = lookahead(w, qs)
            if kind == "goal":
                vm = v.max()
                cand = np.flatnonzero(v >= vm - 1e-9)
                H = P.entropies(np.arange(P.N), cand)
                q = qs[int(cand[int(np.argmax(H))])]
            else:
                H = P.entropies(np.arange(P.N))
                q = qs[int(np.argmax(H))]
        if k == 0 and kind != "random":
            G.setdefault("root", {})[kind] = q
        asked.append(q)
        o = int(G["Ot"][q, i])
        w = w * np.exp(-0.5 * dist2(G["Op"][q], o, bool(G["isf"][q])) / SIG ** 2)
        if w.sum() <= 0 or not np.isfinite(w.sum()):
            w = np.ones(POOL) / POOL     # (never observed) fall back to the prior
        w = w / w.sum()
    out["queries"] = asked
    return out


def main():
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    t0 = time.time()
    setup()
    jobs = [(i, k) for i in range(NTRUTH) for k in ("info", "goal", "random")]
    res = []
    with Pool(workers) as p:
        for n, r in enumerate(p.imap_unordered(run_truth, jobs, chunksize=4)):
            res.append(r)
            if n % 60 == 0:
                print(n, len(jobs), round(time.time() - t0), flush=True)
    json.dump({"POOL": POOL, "NTRUTH": NTRUTH, "KMAX": KMAX, "SIG": SIG, "runs": res,
               "queries": G["queries"] if G else None, "seconds": time.time() - t0},
              open(os.path.join(HERE, "out", "control_mc.json"), "w"), default=str)
    print("done", round(time.time() - t0))


G = {}
if __name__ == "__main__":
    main()
