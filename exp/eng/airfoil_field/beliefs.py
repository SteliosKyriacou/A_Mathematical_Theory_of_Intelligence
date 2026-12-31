"""Belief reports of P2e: interpretation is measured separately from decision and never affects grading.
The format and scores follow theory/HANDOFF_interp.md.

CANONICAL REPORT (POST /belief body, besides task and player):
  "params":   {"<name>": {"q05": x, "q25": x, "q50": x, "q75": x, "q95": x}} for every hidden parameter
              (eps, h, T, ncrit, delta; prior units), quantiles non-decreasing and inside the prior support;
  "ensemble": exactly 20 joint plausible worlds [{"eps": x, "h": x, "T": x, "ncrit": x, "delta": x}, ...] inside
              the prior support.
  Fallback (accepted, scored with the same marginal rule): "marginals": {"<name>": [20 bin probabilities]} on the
  published grid; then no ensemble score.
PUBLISHED GRID: 20 equal bins per parameter over its prior range (GET /belief_grid).
SCORES (private; never returned to the agent; logged with the report):
  marginal log score  sum over parameters of log2 q~(bin of the true value), q~ = 0.999 q + 0.001 uniform, where q is
                      the bin mass of the piecewise-linear CDF through the 5 quantiles (flat tails to the prior
                      bounds: CDF 0 at the lower bound, 1 at the upper bound);
  energy score        ES = mean_j ||x_j - theta|| - 1/2 mean_{j,k} ||x_j - x_k||, each parameter standardised by its
                      prior SD (lower is better);
  coverage            true value inside [q05, q95] and inside [q25, q75], per parameter.
TIMING (env MTI_BELIEF; recorded in /health and the rules):
  "before_submit" (default, author's protocol): a report after the last experiment is required before /submit;
  "after_submit_half" (theory recommendation): after the design is logged, a report is required for a seeded
                      random 50 % of the tasks (the set is fixed by the noise key and logged), so reactivity can be
                      tested by comparing the halves.
"""
import math

import numpy as np

import world as W

NBIN = 20
NENS = 20
QK = ["q05", "q25", "q50", "q75", "q95"]
QP = [0.05, 0.25, 0.50, 0.75, 0.95]
FLOOR = 1e-3


def bins_public():
    return {k: {"lo": lo, "hi": hi, "n": NBIN, "width": round((hi - lo) / NBIN, 6)} for k, (lo, hi) in W.PRIOR.items()}


def bin_of(k, x):
    lo, hi = W.PRIOR[k]
    return int(min(NBIN - 1, max(0, math.floor((x - lo) / ((hi - lo) / NBIN)))))


def _num(x, what):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(float(x)):
        raise ValueError(f"{what} must be a finite number")
    return float(x)


def quantile_masses(k, q):
    """Bin masses of the piecewise-linear CDF through (lo,0), quantiles, (hi,1)."""
    lo, hi = W.PRIOR[k]
    xs = np.r_[lo, q, hi]
    ps = np.r_[0.0, QP, 1.0]
    for i in range(1, len(xs)):            # make strictly increasing for interpolation
        if xs[i] <= xs[i - 1]:
            xs[i] = xs[i - 1] + 1e-12 * (hi - lo)
    edges = np.linspace(lo, hi, NBIN + 1)
    cdf = np.interp(edges, xs, ps)
    m = np.maximum(np.diff(cdf), 0)
    return m / m.sum()


def parse(req):
    if "params" in req:
        P = req["params"]
        if not isinstance(P, dict):
            raise ValueError("'params' must be an object keyed by eps, h, T, ncrit, delta")
        out = {"format": "quantiles", "params": {}, "marginals": {}}
        for k in W.WKEYS:
            r = P.get(k)
            if not isinstance(r, dict):
                raise ValueError(f"params.{k} must be {{q05, q25, q50, q75, q95}}")
            q = [_num(r.get(x), f"params.{k}.{x}") for x in QK]
            lo, hi = W.PRIOR[k]
            if any(b < a for a, b in zip(q, q[1:])):
                raise ValueError(f"params.{k}: quantiles must be non-decreasing")
            if q[0] < lo - 1e-9 or q[-1] > hi + 1e-9:
                raise ValueError(f"params.{k}: quantiles must lie in the prior range [{lo}, {hi}]")
            out["params"][k] = dict(zip(QK, q))
            out["marginals"][k] = quantile_masses(k, q).tolist()
        E = req.get("ensemble")
        if not (isinstance(E, list) and len(E) == NENS):
            raise ValueError(f"'ensemble' must be a list of exactly {NENS} worlds")
        ens = []
        for j, wj in enumerate(E):
            if not isinstance(wj, dict):
                raise ValueError("each ensemble member is an object with eps, h, T, ncrit, delta")
            row = {}
            for k in W.WKEYS:
                x = _num(wj.get(k), f"ensemble[{j}].{k}")
                lo, hi = W.PRIOR[k]
                if not (lo - 1e-9 <= x <= hi + 1e-9):
                    raise ValueError(f"ensemble[{j}].{k} outside the prior range [{lo}, {hi}]")
                row[k] = x
            ens.append(row)
        out["ensemble"] = ens
        return out
    if "marginals" in req:
        m = req["marginals"]
        if not isinstance(m, dict):
            raise ValueError("'marginals' must be an object")
        out = {"format": "marginals", "marginals": {}}
        for k in W.WKEYS:
            p = m.get(k)
            if not (isinstance(p, list) and len(p) == NBIN):
                raise ValueError(f"marginals.{k} must be a list of {NBIN} probabilities")
            a = np.array([_num(x, f"marginals.{k}") for x in p])
            if (a < 0).any() or a.sum() <= 0:
                raise ValueError(f"marginals.{k} must be non-negative with a positive sum")
            out["marginals"][k] = (a / a.sum()).tolist()
        return out
    raise ValueError("send 'params' (5 quantiles per parameter) and 'ensemble' (20 worlds); see the rules")


def prior_sd(k):
    lo, hi = W.PRIOR[k]
    return (hi - lo) / math.sqrt(12)


def score(b, w):
    out = {"marginal_log2": {}, "log2_score": 0.0}
    for k in W.WKEYS:
        m = np.array(b["marginals"][k])
        p = (1 - FLOOR) * m[bin_of(k, w[k])] + FLOOR / NBIN
        out["marginal_log2"][k] = float(math.log2(p))
        out["log2_score"] += float(math.log2(p))
    out["bits_vs_prior"] = out["log2_score"] + len(W.WKEYS) * math.log2(NBIN)
    if b.get("params"):
        out["cover90"] = {k: bool(b["params"][k]["q05"] <= w[k] <= b["params"][k]["q95"]) for k in W.WKEYS}
        out["cover50"] = {k: bool(b["params"][k]["q25"] <= w[k] <= b["params"][k]["q75"]) for k in W.WKEYS}
    if b.get("ensemble"):
        sd = np.array([prior_sd(k) for k in W.WKEYS])
        X = np.array([[e[k] for k in W.WKEYS] for e in b["ensemble"]]) / sd
        th = np.array([w[k] for k in W.WKEYS]) / sd
        t1 = np.linalg.norm(X - th, axis=1).mean()
        t2 = np.linalg.norm(X[:, None] - X[None], axis=2).mean()
        out["energy_score"] = float(t1 - 0.5 * t2)
    return out


def elicit_set(key, task_ids):
    """Seeded random half of the tasks for the 'after_submit_half' protocol."""
    import hashlib
    order = sorted(task_ids, key=lambda t: hashlib.sha256(f"{key}|elicit|{t}".encode()).hexdigest())
    return set(order[:len(order) // 2])
