"""Belief reports of P2e (interpretation measured separately from decision; never affects grading).

PUBLISHED BELIEF GRID (coarse discretisation of the hidden-world prior; uniform prior over the cells):
  eps   5 bins of width 0.04 on [-0.10, 0.10]       h     4 bins of width 0.20 m on [0.40, 1.20]
  T     5 bins of width 4.6 degC on [5, 28]         Ncrit 7 bins of width 1.0 on [2, 9]
  delta 6 bins of width 0.5 deg on [-1.5, 1.5]      -> 5 x 4 x 5 x 7 x 6 = 4200 cells (12.04 bits)
  Bin i of a parameter is [lo + i w, lo + (i+1) w) (last bin closed).
CANONICAL REPORT (JSON body of POST /belief), one of:
  "marginals": {"eps": [5 probs], "h": [4], "T": [5], "ncrit": [7], "delta": [6]}
        -> belief = product of the marginals (each normalised);
  "cells": [[i_eps, i_h, i_T, i_ncrit, i_delta, p], ...]  (sparse joint; unlisted cells share the remaining mass
        1 - sum p uniformly; sum p must be <= 1);
  "estimates": {"eps": {"mean": m, "lo": a, "hi": b}, ...} for all five parameters (parametric fallback: a central
        90 % interval [lo, hi]; converted to a normal with sd = (hi - lo) / 3.29 discretised on the bins).
SCORING (private; never returned to the agent): log2 of the probability of the TRUE cell under the reported belief
  mixed with 0.1 % of the uniform distribution (log score, proper; floor log2(0.001/4200) = -22.0 bits); the score
  relative to the prior = log score + log2(4200) ('bits of correct belief'); per-parameter marginal log scores;
  interval coverage: true value inside [lo, hi] for 'estimates' reports, and for grid reports whether the true bin
  lies in the smallest set of bins holding >= 90 % of each marginal.
"""
import math

import numpy as np

import world as W

BG = {"eps": (-0.10, 0.10, 5), "h": (0.40, 1.20, 4), "T": (5.0, 28.0, 5), "ncrit": (2.0, 9.0, 7),
      "delta": (-1.5, 1.5, 6)}
NB = [BG[k][2] for k in W.WKEYS]
NCELL = int(np.prod(NB))
FLOOR = 1e-3


def bins_public():
    return {k: {"lo": lo, "hi": hi, "n": n, "width": round((hi - lo) / n, 6),
                "edges": [round(lo + i * (hi - lo) / n, 6) for i in range(n + 1)]} for k, (lo, hi, n) in BG.items()}


def bin_of(k, x):
    lo, hi, n = BG[k]
    return int(min(n - 1, max(0, math.floor((x - lo) / ((hi - lo) / n)))))


def _norm(p, n, name):
    if not isinstance(p, list) or len(p) != n:
        raise ValueError(f"marginal {name!r} must be a list of {n} probabilities")
    a = np.array([float(x) for x in p])
    if not np.all(np.isfinite(a)) or (a < 0).any() or a.sum() <= 0:
        raise ValueError(f"marginal {name!r} must be non-negative with a positive sum")
    return a / a.sum()


def parse(req):
    """-> canonical dict {"format", "marginals": {k: list}, "cells": optional, "intervals": optional}."""
    if "marginals" in req:
        m = req["marginals"]
        if not isinstance(m, dict):
            raise ValueError("'marginals' must be an object with keys eps, h, T, ncrit, delta")
        return {"format": "marginals", "marginals": {k: _norm(m.get(k), BG[k][2], k).tolist() for k in W.WKEYS}}
    if "cells" in req:
        cells = req["cells"]
        if not isinstance(cells, list) or len(cells) > NCELL:
            raise ValueError("'cells' must be a list of [i_eps, i_h, i_T, i_ncrit, i_delta, p]")
        out, tot = [], 0.0
        for c in cells:
            if not (isinstance(c, list) and len(c) == 6):
                raise ValueError("each cell is [i_eps, i_h, i_T, i_ncrit, i_delta, p]")
            idx = [int(x) for x in c[:5]]
            if any(not (0 <= i < n) for i, n in zip(idx, NB)):
                raise ValueError("cell index out of range")
            p = float(c[5])
            if not (math.isfinite(p) and p >= 0):
                raise ValueError("cell probabilities must be non-negative")
            out.append(idx + [p])
            tot += p
        if tot > 1 + 1e-6:
            raise ValueError("cell probabilities sum to more than 1")
        J = joint_from_cells(out)
        return {"format": "cells", "cells": out, "marginals": marginals_of(J)}
    if "estimates" in req:
        e = req["estimates"]
        if not isinstance(e, dict):
            raise ValueError("'estimates' must be an object")
        marg, iv = {}, {}
        for k in W.WKEYS:
            r = e.get(k)
            try:
                m, lo, hi = float(r["mean"]), float(r["lo"]), float(r["hi"])
            except Exception:
                raise ValueError(f"estimates.{k} must be {{mean, lo, hi}}")
            if not (lo <= m <= hi) or not all(map(math.isfinite, (m, lo, hi))):
                raise ValueError(f"estimates.{k}: need lo <= mean <= hi")
            sd = max((hi - lo) / 3.29, 1e-6)
            blo, bhi, n = BG[k]
            edges = np.linspace(blo, bhi, n + 1)
            from scipy.special import ndtr
            cdf = ndtr((edges - m) / sd)
            cdf[0], cdf[-1] = 0.0, 1.0
            p = np.maximum(np.diff(cdf), 1e-12)
            marg[k] = (p / p.sum()).tolist()
            iv[k] = [lo, hi, m]
        return {"format": "estimates", "marginals": marg, "intervals": iv}
    raise ValueError("send one of 'marginals', 'cells' or 'estimates' (see the rules)")


def joint_from_cells(cells):
    J = np.zeros(NB)
    tot = 0.0
    for c in cells:
        J[tuple(c[:5])] += c[5]
        tot += c[5]
    J += max(0.0, 1 - tot) / NCELL
    return J / J.sum()


def joint(b):
    if b["format"] == "cells":
        return joint_from_cells(b["cells"])
    J = np.ones(1)
    for k in W.WKEYS:
        J = np.multiply.outer(J, np.array(b["marginals"][k]))
    return J.reshape(NB)


def marginals_of(J):
    out = {}
    for j, k in enumerate(W.WKEYS):
        ax = tuple(i for i in range(5) if i != j)
        out[k] = J.sum(axis=ax).tolist()
    return out


def score(b, w):
    """Private scores of belief b against the true world w (dict)."""
    J = joint(b)
    idx = tuple(bin_of(k, w[k]) for k in W.WKEYS)
    p = (1 - FLOOR) * J[idx] + FLOOR / NCELL
    out = {"log2_score": float(math.log2(p)), "bits_vs_prior": float(math.log2(p) + math.log2(NCELL)),
           "true_cell": list(idx), "marginal_log2": {}, "covered90": {}}
    for j, k in enumerate(W.WKEYS):
        m = np.array(b["marginals"][k])
        pm = (1 - FLOOR) * m[idx[j]] + FLOOR / len(m)
        out["marginal_log2"][k] = float(math.log2(pm))
        if b.get("intervals"):
            lo, hi, _ = b["intervals"][k]
            out["covered90"][k] = bool(lo <= w[k] <= hi)
        else:
            o = np.argsort(-m)
            cum = np.cumsum(m[o])
            keep = set(o[:int(np.searchsorted(cum, 0.9) + 1)].tolist())
            out["covered90"][k] = idx[j] in keep
    return out
