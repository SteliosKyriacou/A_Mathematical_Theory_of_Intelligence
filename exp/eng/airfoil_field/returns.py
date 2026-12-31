"""Experiment returns of P2e: full fields (numeric + images), scalar-only, images-only.

measure(r, a_true, sigma, key) -> dict of MEASURED quantities (deterministic pseudo-random instrument noise, seeded
by the referee's secret noise key, task, player and experiment index), used for all three modes:
  coefficients   Cl +- 0.003, Cd x (1 +- 0.015), Cdp x (1 +- 0.03), Cm +- 0.002, Xtr +- 0.005 (1-sigma, Gaussian)
  surface (each XFOIL node, upper TE -> LE -> lower TE): x, y (exact geometry), Cp +- 0.01, Ue/V +- 0.005,
                 Cf x (1 +- 0.03) +- 2e-5, delta* and theta x (1 +- 0.02), H = delta*/theta (from the noisy values)
  wake           x, y, Ue/V, delta*, theta, H (same noise)
  off-body field u/V, v/V +- 0.005, Cp +- 0.01 on a 61 x 31 grid x in [-0.25, 1.45], y in [-0.42, 0.42] (NaN inside
                 the foil and inside the boundary layer / wake, see fieldrec.py)
  cavitation     observed sheet-cavitation extent: chordwise intervals where the (noise-free) surface Cp < -sigma
                 (the TRUE cavitation number, without the spec's margin); 'cavitating' = any interval.
  speed          measured speed through the water (log speed) of the run, +- 0.5 % (all modes; scalar: rounded to
                 0.1 m/s): sea-trial data always include the speed.
SCALAR mode: converged, speed (0.1 m/s), Cl rounded to 0.05, Cd to 0.0005, Cm to 0.01 (noise-free values),
  cavitating yes/no.
IMAGES mode: PNG figures only (Cp, Cf, boundary layer, off-body field), with the scalar-mode coefficients printed in
  the figure title (so images carry at least the scalar information).
"""
import hashlib

import numpy as np

import fieldrec as FR

NOISE = {"cl": 0.003, "cd_rel": 0.015, "cdp_rel": 0.03, "cm": 0.002, "xtr": 0.005, "cp": 0.01, "ue": 0.005,
         "cf_rel": 0.03, "cf_abs": 2e-5, "bl_rel": 0.02, "vel": 0.005, "speed_rel": 0.005}
Q = {"cl": 0.05, "cd": 0.0005, "cm": 0.01}
FIELD_BOX = (-0.25, 1.45, -0.42, 0.42)
FIELD_N = (61, 31)


def rng_for(key, *parts):
    h = hashlib.sha256(("|".join([key] + [str(p) for p in parts])).encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little"))


def cav_intervals(x, cp, sigma):
    """Chordwise intervals (x0, x1, surface) where cp < -sigma; x, cp in XFOIL node order."""
    ile = int(np.argmin(x))
    out = []
    for name, sl in (("upper", slice(0, ile + 1)), ("lower", slice(ile, len(x)))):
        xs, cs = x[sl], cp[sl]
        o = np.argsort(xs)
        xs, cs = xs[o], cs[o]
        bad = cs < -sigma
        i = 0
        while i < len(xs):
            if bad[i]:
                j = i
                while j + 1 < len(xs) and bad[j + 1]:
                    j += 1
                out.append({"surface": name, "x_start": round(float(xs[i]), 4), "x_end": round(float(xs[j]), 4)})
                i = j + 1
            else:
                i += 1
    return out


def qround(x, step):
    return round(round(x / step) * step, 6)


def scalar(r, sigma, speed=None):
    out = {} if speed is None else {"speed": qround(speed, 0.1)}
    if not r.get("converged"):
        return {"converged": False, **out}
    return {"converged": True, **out, "cl": qround(r["cl"], Q["cl"]), "cd": qround(r["cd"], Q["cd"]),
            "cm": qround(r["cm"], Q["cm"]), "cavitating": bool(r["cp_min"] < -sigma)}


def measure(r, a_true, sigma, key, *ids, speed=None):
    """Measured fields (dict of numpy arrays / floats) of a converged fields evaluation r."""
    g = rng_for(key, *ids)
    n = lambda shape: g.standard_normal(shape)  # noqa: E731
    bl, wk, cp = r["bl"], r["wake"], r["cp"]
    sp = float(speed * (1 + NOISE["speed_rel"] * n(()))) if speed is not None else None
    m = {"converged": True, "speed": sp,
         "cl": r["cl"] + NOISE["cl"] * n(()), "cd": r["cd"] * (1 + NOISE["cd_rel"] * n(())),
         "cdp": r["cdp"] * (1 + NOISE["cdp_rel"] * n(())), "cm": r["cm"] + NOISE["cm"] * n(()),
         "xtr_top": float(np.clip(r["xtr_top"] + NOISE["xtr"] * n(()), 0, 1)),
         "xtr_bot": float(np.clip(r["xtr_bot"] + NOISE["xtr"] * n(()), 0, 1))}
    N = len(bl)
    ds = bl[:, 4] * (1 + NOISE["bl_rel"] * n(N))
    th = bl[:, 5] * (1 + NOISE["bl_rel"] * n(N))
    m["surface"] = {"x": bl[:, 1], "y": bl[:, 2], "s": bl[:, 0], "cp": cp[:, 1] + NOISE["cp"] * n(N),
                    "ue": bl[:, 3] + NOISE["ue"] * n(N),
                    "cf": bl[:, 6] * (1 + NOISE["cf_rel"] * n(N)) + NOISE["cf_abs"] * n(N),
                    "dstar": ds, "theta": th, "H": ds / np.maximum(th, 1e-9)}
    M = len(wk)
    wds = wk[:, 4] * (1 + NOISE["bl_rel"] * n(M))
    wth = wk[:, 5] * (1 + NOISE["bl_rel"] * n(M))
    m["wake"] = {"x": wk[:, 1], "y": wk[:, 2], "s": wk[:, 0], "ue": wk[:, 3] + NOISE["ue"] * n(M),
                 "dstar": wds, "theta": wth, "H": wds / np.maximum(wth, 1e-9)}
    fld = FR.Field(r, a_true)
    xs = np.linspace(FIELD_BOX[0], FIELD_BOX[1], FIELD_N[0])
    ys = np.linspace(FIELD_BOX[2], FIELD_BOX[3], FIELD_N[1])
    X, Y = np.meshgrid(xs, ys)
    U, V = fld.velocity(X, Y)
    U, V = U.reshape(X.shape), V.reshape(X.shape)
    mask = fld.inside(X, Y) | fld.bl_mask(X, Y)
    CP = 1 - (U ** 2 + V ** 2)
    U = U + NOISE["vel"] * n(U.shape)
    V = V + NOISE["vel"] * n(V.shape)
    CP = CP + NOISE["cp"] * n(CP.shape)
    U[mask], V[mask], CP[mask] = np.nan, np.nan, np.nan
    m["field"] = {"x": xs, "y": ys, "u": U, "v": V, "cp": CP, "frame": "chord along x, freestream at the true incidence"}
    m["cavitation"] = cav_intervals(cp[:, 0], cp[:, 1], sigma)
    m["cavitating"] = bool(len(m["cavitation"]) > 0)
    m["_fieldobj"] = fld
    return m


def _r(a, nd):
    a = np.asarray(a, float)
    return [None if not np.isfinite(x) else round(float(x), nd) for x in a.ravel()] if a.ndim == 1 else \
        [[None if not np.isfinite(x) else round(float(x), nd) for x in row] for row in a]


def to_json(m):
    """JSON-serialisable numeric payload of a measurement."""
    out = {k: (round(float(m[k]), 6) if isinstance(m[k], (float, np.floating)) else m[k])
           for k in ("converged", "speed", "cl", "cd", "cdp", "cm", "xtr_top", "xtr_bot", "cavitating", "cavitation")}
    out["surface"] = {k: _r(v, 6) for k, v in m["surface"].items()}
    out["wake"] = {k: _r(v, 6) for k, v in m["wake"].items()}
    f = m["field"]
    out["field"] = {"x": _r(f["x"], 4), "y": _r(f["y"], 4), "u": _r(f["u"], 4), "v": _r(f["v"], 4),
                    "cp": _r(f["cp"], 4), "frame": f["frame"]}
    return out


def to_csv(m, which):
    if which == "surface":
        S = m["surface"]
        keys = ["s", "x", "y", "cp", "ue", "cf", "dstar", "theta", "H"]
        rows = [",".join(keys)] + [",".join(f"{S[k][i]:.6g}" for k in keys) for i in range(len(S["x"]))]
    elif which == "wake":
        S = m["wake"]
        keys = ["s", "x", "y", "ue", "dstar", "theta", "H"]
        rows = [",".join(keys)] + [",".join(f"{S[k][i]:.6g}" for k in keys) for i in range(len(S["x"]))]
    else:
        f = m["field"]
        rows = ["x,y,u,v,cp"]
        for j, y in enumerate(f["y"]):
            for i, x in enumerate(f["x"]):
                rows.append(f"{x:.4f},{y:.4f},{f['u'][j, i]:.5g},{f['v'][j, i]:.5g},{f['cp'][j, i]:.5g}")
    return "\n".join(rows) + "\n"
