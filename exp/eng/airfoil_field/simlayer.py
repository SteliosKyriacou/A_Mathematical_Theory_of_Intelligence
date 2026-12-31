"""Simulator layer of P2e: cached canonical XFOIL evaluations (with fields), reference-section drag Cd_ref, trim cap,
and full grading of a design in a world.

Cd_ref(Re, Ncrit, Cl): the public reference section's (NACA 63-412 fit) canonical polar with Cp_min at the exact
  flow (xf2.polar_array on REF_GRID = -3..12 deg, retry passes only up to 10 deg), Cd interpolated linearly in Cl on the attached branch (lowest grid angle up to
  maximum Cl, converged points, Cl strictly increasing).  Computed live for the exact true flow (cached on disk by
  (Re rounded to 1, Ncrit rounded to 1e-4)).
cm_max(spec) = |Cm_ref at Cl_nom in the nominal flow (V_nom, 15 C, Ncrit 5.5)| + CM_TOL (interpolated in Cl the same
  way); part of the public spec, fixed at task generation.
"""
import json
import os
import threading

import numpy as np

import geom
import world as W
import xf2

_LOCK = threading.Lock()
REF_GRID = np.round(np.arange(-3.0, 12.0 + 1e-9, 0.25), 2)   # reference polar: -3..12 deg, retries up to 10 deg


def attached(cl, y):
    ok = np.isfinite(cl) & np.isfinite(y)
    if not ok.any():
        return np.array([]), np.array([])
    imax = int(np.nanargmax(np.where(ok, cl, -np.inf)))
    xs, ys = [], []
    for i in range(imax + 1):
        if ok[i] and (not xs or cl[i] > xs[-1]):
            xs.append(cl[i])
            ys.append(y[i])
    return np.array(xs), np.array(ys)


def interp_at_cl(arr, cl_target, row):
    xs, ys = attached(arr[0], arr[row])
    if len(xs) < 2 or cl_target < xs[0] or cl_target > xs[-1]:
        return float("nan")
    return float(np.interp(cl_target, xs, ys))


class RefPolars:
    """Reference-section polars at exact flows, cached in a JSONL file."""

    def __init__(self, path=None):
        self.path, self.d = path, {}
        if path and os.path.exists(path):
            for line in open(path):
                r = json.loads(line)
                self.d[(r["re"], r["ncrit"])] = np.array([[np.nan if x is None else x for x in row] for row in r["arr"]])

    def get(self, re, ncrit):
        key = (int(round(re)), round(float(ncrit), 4))
        with _LOCK:
            if key in self.d:
                return self.d[key]
        arr, _ = xf2.polar_array(geom.REFERENCE, key[0], key[1], grid=REF_GRID, retry_max=10.0)
        with _LOCK:
            self.d[key] = arr
            if self.path:
                with open(self.path, "a") as fh:
                    fh.write(json.dumps({"re": key[0], "ncrit": key[1],
                                         "arr": [[None if not np.isfinite(x) else float(x) for x in row] for row in arr]}) + "\n")
        return arr

    def cd_ref(self, re, ncrit, cl):
        return interp_at_cl(self.get(re, ncrit), cl, 1)

    def cm_ref(self, re, ncrit, cl):
        return interp_at_cl(self.get(re, ncrit), cl, 3)


def nominal_flow(spec):
    return spec["v_nom"] * spec["chord"] / W.nu_w(W.T_REF_C), W.NCRIT_NOM


def cm_max(spec, refp):
    re, nc = nominal_flow(spec)
    return round(abs(refp.cm_ref(re, nc, spec["cl_nom"])) + W.CM_TOL, 4)


class EvalCache:
    """Canonical evaluations (fields included) cached in memory and, without the arrays, on disk."""

    def __init__(self, path=None, maxmem=4000):
        self.path, self.d, self.locks, self.maxmem = path, {}, {}, maxmem
        self.scalar = {}
        if path and os.path.exists(path):
            for line in open(path):
                try:
                    r = json.loads(line)
                    self.scalar[(r["shape"], r["re"], r["ncrit"], r["a"])] = r["res"]
                except Exception:
                    pass

    def get(self, v, re, ncrit, a, fields=False):
        key = (geom.shape_key(v), round(float(re), 2), round(float(ncrit), 6), round(float(a), 6))
        with _LOCK:
            kl = self.locks.setdefault(key, threading.Lock())
        with kl:
            if key in self.d and (not fields or "cp" in self.d[key]):
                return self.d[key], 0.0, True
            if not fields and key in self.scalar:
                return self.scalar[key], 0.0, True
            res = xf2.evaluate(np.asarray(v, float), key[1], key[2], key[3], fields=fields)
            with _LOCK:
                if len(self.d) > self.maxmem:
                    self.d.clear()
                self.d[key] = res
                if key not in self.scalar:
                    sc = {k: x for k, x in res.items() if k not in ("cp", "bl", "wake")}
                    self.scalar[key] = sc
                    if self.path:
                        with open(self.path, "a") as fh:
                            fh.write(json.dumps({"shape": key[0], "re": key[1], "ncrit": key[2], "a": key[3], "res": sc}) + "\n")
            return res, res["cpu_s"], False


def grade(v, alpha, spec, w, cache, refp):
    """Full grading of design (v, alpha) for spec in world w (dict).  Returns (success, checks, detail, cpu_s)."""
    d = W.derived(spec, w)
    a = alpha + w["delta"]
    cr, c1, _ = cache.get(v, d["re"], w["ncrit"], a, fields=True)
    to, c2, _ = cache.get(v, d["re_to"], w["ncrit"], a + spec["da_to"])
    st, c3, _ = cache.get(v, d["re_to"], w["ncrit"], a + spec["da_to"] + spec["da_stall"])
    cref = refp.cd_ref(d["re"], w["ncrit"], d["cl_req"])
    geo_ok, geo = W.geometry_checks(spec, v)
    ok, ch = W.check(spec, d, cr, to, st, cref, geo_ok)
    strip = lambda r: {k: x for k, x in r.items() if k not in ("cp", "bl", "wake")}  # noqa: E731
    det = {"cruise": strip(cr), "takeoff": strip(to), "takeoff_plus": strip(st), "cd_ref": cref,
           "cd_max": spec["rho_d"] * cref, "cl_req": d["cl_req"], "cl_req_to": d["cl_req_to"],
           "cp_min_allowed": -d["sigma"] / spec["cav_margin"], "geometry": geo, "alpha_true": a}
    return ok, ch, det, c1 + c2 + c3
