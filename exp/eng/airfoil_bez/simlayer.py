"""Simulator layer shared by referee, references and viz: canonical XFOIL evaluations with an on-disk cache,
reference-airfoil drag Cd_ref(flow, cl_target), and full grading of a design in a world.

Cd_ref(flow, cl_target): the public reference airfoil's canonical polar (xf.polar_array on world.GRID) in that flow;
  Cd is interpolated linearly in Cl on the attached branch (from the lowest grid angle up to the angle of maximum
  Cl, converged points only, Cl made strictly increasing by dropping non-increasing points).  The 12 reference
  polars are tracked in data/ref_polars.json (regenerable: make_ref()).
"""
import json
import os
import threading

import numpy as np

import bez
import world as W
import xf

REF_FILE = os.path.join(W.DATA, "ref_polars.json")
_REF = {}
_LOCK = threading.Lock()


def make_ref():
    out = {}
    for fi in range(W.NF):
        arr, cpu = xf.polar_array(bez.REFERENCE, *W.FLOWS[fi], grid=W.GRID)
        out[str(fi)] = {"flow": W.flow_dict(fi), "cpu_s": cpu,
                        "arr": [[None if not np.isfinite(x) else float(x) for x in r] for r in arr]}
        print(fi, W.FLOWS[fi], np.isfinite(arr[0]).sum(), f"{cpu:.1f}s", flush=True)
    W.save_json({"grid": W.GRID.tolist(), "reference": bez.REFERENCE, "polars": out}, REF_FILE)


def ref_arr(fi):
    if not _REF:
        d = json.load(open(REF_FILE))
        for k, v in d["polars"].items():
            _REF[int(k)] = np.array([[np.nan if x is None else x for x in r] for r in v["arr"]])
    return _REF[fi]


def attached_branch(cl, cd):
    ok = np.isfinite(cl) & np.isfinite(cd)
    imax = int(np.nanargmax(np.where(ok, cl, -np.inf)))
    xs, ys = [], []
    for i in range(imax + 1):
        if ok[i] and (not xs or cl[i] > xs[-1]):
            xs.append(cl[i])
            ys.append(cd[i])
    return np.array(xs), np.array(ys)


def cd_ref(fi, cl_target):
    a = ref_arr(fi)
    xs, ys = attached_branch(a[0], a[1])
    if cl_target < xs[0] or cl_target > xs[-1]:
        return float("nan")
    return float(np.interp(cl_target, xs, ys))


class EvalCache:
    """Canonical point evaluations cached by (shape key, flow index, true angle rounded to 1e-6)."""

    def __init__(self, path=None):
        self.path = path
        self.d = {}
        self.locks = {}
        if path and os.path.exists(path):
            for line in open(path):
                try:
                    r = json.loads(line)
                    self.d[(r["shape"], r["fi"], r["a"])] = r["res"]
                except Exception:
                    pass

    def get(self, p, fi, a):
        """Returns (result dict, cpu seconds spent now, cache_hit)."""
        key = (bez.shape_key(p), int(fi), round(float(a), 6))
        with _LOCK:
            kl = self.locks.setdefault(key, threading.Lock())
        with kl:
            if key in self.d:
                return self.d[key], 0.0, True
            re, nc, m = W.FLOWS[fi]
            res = xf.evaluate(p, re, nc, m, key[2])
            self.d[key] = res
            if self.path:
                with _LOCK, open(self.path, "a") as fh:
                    fh.write(json.dumps({"shape": key[0], "fi": key[1], "a": key[2], "res": res}) + "\n")
            return res, res["cpu_s"], False


def grade(p, alpha, spec, wi, cache):
    """Full grading of design (shape p, alpha) for spec in world wi.  Returns (success, checks, detail, cpu_s)."""
    fi, di = W.WORLDS[wi]
    delta = W.DELTAS[di]
    a_true = alpha + delta
    dp, c1, _ = cache.get(p, fi, a_true)
    op, c2, _ = cache.get(p, fi, a_true + spec["off_dalpha"])
    props = bez.props(p)
    cref = cd_ref(fi, spec["cl_target"])
    ok, ch = W.check(spec, dp, op, props, cref)
    det = {"design_point": dp, "off_design_point": op, "cd_ref": cref, "cd_max": spec["rho"] * cref,
           "geometry": {k: props[k] for k in ("t_max", "x_tmax", "camber_max", "x_camber_max", "r_le", "te")},
           "alpha_true": a_true}
    return ok, ch, det, c1 + c2


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["make_ref"]:
        make_ref()
