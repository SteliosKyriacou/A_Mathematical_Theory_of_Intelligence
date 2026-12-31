#!/usr/bin/env python3
"""GP-BO baselines of P2e (expected to fail in 90 dimensions).  Each BO step is one experiment (cruise condition,
fields mode, live XFOIL in the true world, exactly the referee's return); the final submission is the best observed
design, graded by live XFOIL.

Spaces:
  coef90  z in [-1, 1]^91: camber c_j = c_ref,j + 0.015 z_j, thickness t_j = t_ref,j + 0.025 z_(45+j),
          alpha = 2 + 3 z_90 (deg).  Invalid points (smoothness etc.) are repaired by up to 30 passes of [1,2,1]/4
          smoothing of the perturbation; still invalid -> the reference shape (counted, wasted).
  gen8    the 7-parameter generator of gen.py (unit cube) + alpha in [-1, 5] (low-dimensional contrast).
Objective (observable by an agent that knows only the prior): -sum of squared hinge violations of the cruise
  criteria using PRIOR-NOMINAL estimates of the hidden quantities (Cl_req, Cd_ref, sigma at eps = 0, T = 15 C,
  h = 0.8 m, Ncrit 5.5), plus the geometry criteria (exact); not converged -> -100.
GP: zero-mean on standardised scores, isotropic RBF (coef90) / ARD-free RBF (gen8), length scale by maximum marginal
  likelihood on a grid, noise 1e-4; acquisition = expected improvement over 4000 candidates (75 % Gaussian
  perturbations of the incumbent, sd 0.25, 25 % uniform).  First point: reference shape at alpha = 2 (coef90) /
  centre of the cube (gen8).
  gpbo.py run --budgets 1,3,10,30 --spaces coef90,gen8 --set prior --n 30 --workers 6 ; gpbo.py summary
"""
import argparse
import concurrent.futures as cf
import json
import math
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen  # noqa: E402
import geom  # noqa: E402
import references as REF  # noqa: E402
import simlayer as SL  # noqa: E402
import world as W  # noqa: E402

OUT = os.path.join(HERE, "out")


def decode(space, z):
    if space == "coef90":
        c0, t0 = geom.split(geom.REFERENCE)
        dz_c, dz_t = 0.015 * z[:45], 0.025 * z[45:90]
        for _ in range(31):
            v = np.r_[np.clip(c0[1:-1] + dz_c, *geom.C_BOUNDS), np.clip(t0 + dz_t, *geom.T_BOUNDS)]
            if geom.is_valid(v):
                return v, 2 + 3 * z[90], True
            dz_c = np.convolve(np.r_[0, dz_c, 0], [0.25, 0.5, 0.25], "same")[1:-1]
            dz_t = np.convolve(np.r_[dz_t[0], dz_t, dz_t[-1]], [0.25, 0.5, 0.25], "same")[1:-1]
        return geom.REFERENCE.copy(), 2 + 3 * z[90], False
    u = (np.clip(z, -1, 1) + 1) / 2
    v = gen.shape(gen.unit_to_g(u[:7]))
    return v, -1 + 6 * u[7], geom.is_valid(v)


def nominal(spec, L):
    w = {"eps": 0.0, "h": 0.8, "T": 15.0, "ncrit": 5.5, "delta": 0.0}
    d = W.derived(spec, w)
    cl, cd = L.pred(0, math.log10(d["re"]), 5.5, L.grid, cols=(0, 1))
    from refs2 import interp_at_cl
    cdr = interp_at_cl(cl[None], cd[None], np.array([d["cl_req"]]))[0]
    return d, cdr


def score(resp, v, spec, d, cdr):
    geo_ok, geo = W.geometry_checks(spec, v)
    gpen = sum(max(0, x) ** 2 for x in ((spec["t_spar"] - geo["t_spar_actual"]) / 0.01,
                                        (spec["te_min"] - geo["t_te_actual"]) / 0.002,
                                        (spec["r_le_min"] - geo["r_le"]) / 0.002))
    if not resp.get("converged"):
        return -100.0 - gpen
    cpmin = min(c for c in resp["surface"]["cp"] if c is not None)
    h = [max(0.0, abs(resp["cl"] - d["cl_req"]) / (spec["lift_tol"] * d["cl_req"]) - 1),
         max(0.0, (resp["cd"] - spec["rho_d"] * cdr) / (0.1 * spec["rho_d"] * cdr)),
         max(0.0, (-d["sigma"] / spec["cav_margin"] - cpmin) / 0.1),
         max(0.0, (abs(resp["cm"]) - spec["cm_max"]) / 0.01)]
    return -float(sum(x * x for x in h)) - gpen


def gp_fit_predict(Z, y, Zc):
    ym, ys = y.mean(), y.std() + 1e-9
    yn = (y - ym) / ys
    best = None
    d2 = ((Z[:, None, :] - Z[None, :, :]) ** 2).sum(-1)
    for ell in np.geomspace(0.1, 10, 25) * math.sqrt(Z.shape[1]):
        Kx = np.exp(-0.5 * d2 / ell ** 2) + 1e-4 * np.eye(len(Z))
        try:
            Lc = np.linalg.cholesky(Kx)
        except np.linalg.LinAlgError:
            continue
        al = np.linalg.solve(Lc.T, np.linalg.solve(Lc, yn))
        lml = -0.5 * yn @ al - np.log(np.diag(Lc)).sum()
        if best is None or lml > best[0]:
            best = (lml, ell, Lc, al)
    _, ell, Lc, al = best
    ks = np.exp(-0.5 * ((Zc[:, None, :] - Z[None, :, :]) ** 2).sum(-1) / ell ** 2)
    mu = ks @ al
    vv = np.linalg.solve(Lc, ks.T)
    var = np.maximum(1 - (vv ** 2).sum(0), 1e-12)
    return mu * ys + ym, np.sqrt(var) * ys


def ei(mu, sd, fbest):
    from scipy.special import ndtr
    zz = (mu - fbest) / sd
    return (mu - fbest) * ndtr(zz) + sd * np.exp(-0.5 * zz * zz) / math.sqrt(2 * math.pi)


def run_bo(args):
    tid, task, space, budgets = args
    L = REF.lib()
    spec, w = task["spec"], task["world"]
    d, cdr = nominal(spec, L)
    rng = np.random.default_rng(abs(hash((tid, space))) % 2 ** 31)
    dim = 91 if space == "coef90" else 8
    Z, y, designs = [], [], []
    out = {"task": tid, "space": space, "budgets": {}}
    for k in range(1, max(budgets) + 1):
        if k == 1:
            z = np.zeros(dim)
        else:
            Za, ya = np.array(Z), np.array(y)
            inc = Za[int(np.argmax(ya))]
            nloc = 3000
            cand = np.r_[np.clip(inc + 0.25 * rng.standard_normal((nloc, dim)), -1, 1), rng.uniform(-1, 1, (1000, dim))]
            mu, sd = gp_fit_predict(Za, ya, cand)
            z = cand[int(np.argmax(ei(mu, sd, ya.max())))]
        v, a, valid = decode(space, z)
        resp = REF.respond(v, float(np.clip(a, *geom.ALPHA_BOUNDS)), w, spec, "fields", (tid, space, k))
        Z.append(z)
        y.append(score(resp, v, spec, d, cdr))
        designs.append((v, float(np.clip(a, *geom.ALPHA_BOUNDS)), valid))
        if k in budgets:
            i = int(np.argmax(y))
            v_b, a_b, _ = designs[i]
            ok, ch, det, _ = SL.grade(v_b, a_b, spec, w, REF._CACHE, REF._REFP)
            out["budgets"][k] = {"success": bool(ok), "best_score": y[i], "checks": ch,
                                 "n_valid": int(sum(x[2] for x in designs))}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "summary"])
    ap.add_argument("--budgets", default="1,3,10,30")
    ap.add_argument("--spaces", default="coef90,gen8")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    path = os.path.join(OUT, "gpbo_prior.jsonl")
    if a.cmd == "run":
        budgets = [int(x) for x in a.budgets.split(",")]
        tasks = REF.prior_tasks(a.n)
        done = {(json.loads(l)["task"], json.loads(l)["space"]) for l in open(path)} if os.path.exists(path) else set()
        jobs = [(t, v, s, budgets) for s in a.spaces.split(",") for t, v in tasks.items() if (t, s) not in done]
        with cf.ProcessPoolExecutor(a.workers) as ex, open(path, "a") as fh:
            for r in ex.map(run_bo, jobs):
                fh.write(json.dumps(r) + "\n")
                fh.flush()
                print(r["task"], r["space"], {k: v["success"] for k, v in r["budgets"].items()}, flush=True)
    else:
        recs = [json.loads(l) for l in open(path)]
        res = {}
        for sp in sorted({r["space"] for r in recs}):
            rr = [r for r in recs if r["space"] == sp]
            res[sp] = {}
            for k in sorted({int(k) for r in rr for k in r["budgets"]}):
                c = sum(r["budgets"][str(k)]["success"] for r in rr)
                res[sp][k] = {"success": c / len(rr), "ci": REF.wilson(c, len(rr)), "n": len(rr),
                              "valid_frac": float(np.mean([r["budgets"][str(k)]["n_valid"] / k for r in rr]))}
        W.save_json(res, os.path.join(OUT, "gpbo.json"))
        print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
