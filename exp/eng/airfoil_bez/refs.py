"""Library-based task model: success tensors, spec sampling (all-world feasibility), blind value s0, experiment
symbol tables, and the reference agents.  The library (data/lib.npz, build_lib.py) holds canonical XFOIL polars of
NS shapes in all 12 flows; designs = (shape, alpha in world.ALPHA_LIB).  Values in the library are the SAME numbers
the referee computes for those designs (live_check.py: 60/60 identical), so reference successes are exact.
"""
import math
import os

import numpy as np

import bez
import simlayer as SL
import world as W

LIB_NPZ = os.path.join(W.DATA, "lib.npz")


class Lib:
    def __init__(self, path=LIB_NPZ):
        z = np.load(path, allow_pickle=False)
        self.P, self.X, self.names = z["P"], z["X"], [str(s) for s in z["names"]]
        self.NS = len(self.X)
        self.shapes = [bez.unvec(x) for x in self.X]
        self.NA = len(W.ALPHA_LIB)
        gi = {round(float(g), 3): i for i, g in enumerate(W.GRID)}
        # grid indices (NA, NW) of the design point and off-design point
        self.g1 = np.array([[gi[round(a + W.DELTAS[d], 3)] for (f, d) in W.WORLDS] for a in W.ALPHA_LIB])
        self.g2 = np.array([[gi[round(a + W.DELTAS[d] + W.OFF_DA, 3)] for (f, d) in W.WORLDS] for a in W.ALPHA_LIB])
        Pw = self.P[:, W_FI_IDX(), :, :]                   # (NS, NW, 7, NG)
        A = np.arange(self.NA)[:, None]
        w = np.arange(W.NW)[None, :]
        # gather -> (NS, NA, NW)
        self.CL = Pw[:, w, 0, self.g1]
        self.CD = Pw[:, w, 1, self.g1]
        self.CM = Pw[:, w, 3, self.g1]
        self.XT = Pw[:, w, 4, self.g1]
        self.OFFCL = Pw[:, w, 0, self.g2]
        del A
        self.props = [bez.props(s) for s in self.shapes]
        self.TMAX = np.array([q["t_max"] for q in self.props])
        self.XTMAX = np.array([q["x_tmax"] for q in self.props])
        self.RLE = np.array([q["r_le"] for q in self.props])
        self.SYM = {q: quant(q, getattr(self, {"cl": "CL", "cd": "CD", "cm": "CM", "xtr_top": "XT"}[q]))
                    for q in W.QUANTITIES}
        self._cdref = {}

    def cdref_w(self, cl_target):
        k = round(cl_target, 4)
        if k not in self._cdref:
            self._cdref[k] = np.array([SL.cd_ref(f, cl_target) for f in range(W.NF)])[W.W_FI]
        return self._cdref[k]

    def success(self, spec):
        """bool (NS, NA, NW)."""
        t = spec["cl_target"]
        cdmax = spec["rho"] * self.cdref_w(t)
        geo = (self.TMAX >= spec["t_min"] - 1e-12) & (self.XTMAX >= W.XT_RANGE[0]) & (self.XTMAX <= W.XT_RANGE[1]) & \
              (self.RLE >= spec["r_le_min"] - 1e-12)
        with np.errstate(invalid="ignore"):
            ok = np.isfinite(self.CL) & (np.abs(self.CL - t) <= spec["cl_tol"] + 1e-12) & \
                 (self.CD <= cdmax[None, None, :] + 1e-12) & (np.abs(self.CM) <= spec["cm_max"] + 1e-12) & \
                 np.isfinite(self.OFFCL) & (self.OFFCL >= t + spec["dcl_off"] - 1e-12)
        return ok & geo[:, None, None]

    def design(self, si, ai):
        return {**self.shapes[si], "alpha": float(W.ALPHA_LIB[ai])}


def W_FI_IDX():
    return W.W_FI


def quant(q, v):
    e = np.array(W.EDGES[q])
    s = np.searchsorted(e, np.nan_to_num(v, nan=0.0), side="right").astype(np.int8)
    s[~np.isfinite(v)] = W.NC
    return s


def draw_spec(rng, tier, lib, max_tries=200):
    for k in range(max_tries):
        spec = W.draw_spec_raw(rng, tier)
        S = lib.success(spec)
        if S.any(axis=(0, 1)).all():
            return spec, S, k + 1
    raise RuntimeError("spec prior infeasible")


def blind(S):
    """s0(spec) = max over designs of the prior success probability; returns (s0, si, ai)."""
    m = S.mean(axis=2)
    i = int(np.argmax(m))
    si, ai = np.unravel_index(i, m.shape)
    return float(m[si, ai]), int(si), int(ai)


# ------------------------------------------------------------------ Bayesian agents over the 108-world posterior
class Bayes:
    """Exact posterior over the 108 worlds (uniform prior, deterministic quantised outputs).
    mode: 'decision' (one-step decision-greedy), 'info' (max entropy of the next symbol = info gain),
    'random' (random experiments).  Candidate experiments: every library shape x alpha step 0.5 x 4 quantities."""

    def __init__(self, lib, S, mode, rng=None, astep=2):
        self.lib, self.mode, self.rng = lib, mode, rng
        flat = S.reshape(-1, W.NW)
        self.rel = np.where(flat.any(1))[0]
        self.Srel = flat[self.rel].astype(np.float32)
        ai = np.arange(0, lib.NA, astep)
        syms = [lib.SYM[q][:, ai, :].reshape(-1, W.NW) for q in W.QUANTITIES]
        self.E = np.concatenate(syms, 0)                             # (NE, NW) int8
        self.Emeta = [(q, si, a) for q in W.QUANTITIES for si in range(lib.NS) for a in ai]
        self.post = np.ones(W.NW) / W.NW

    def decide(self):
        v = self.Srel @ self.post
        j = int(np.argmax(v))
        si, ai = np.unravel_index(self.rel[j], (self.lib.NS, self.lib.NA))
        return int(si), int(ai), float(v[j])

    def choose(self):
        live = self.post > 0
        E = self.E[:, live]
        p = self.post[live]
        if self.mode == "random":
            return int(self.rng.integers(len(self.E)))
        U, inv = np.unique(E, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        onehot = np.zeros((len(U), W.NSYM, live.sum()), np.float32)
        r = np.arange(live.sum())
        for u in range(len(U)):
            onehot[u, U[u], r] = p
        if self.mode == "info":
            pm = onehot.sum(2)
            with np.errstate(divide="ignore", invalid="ignore"):
                h = -(np.where(pm > 0, pm * np.log2(pm), 0)).sum(1)
            val = h
        else:
            M = onehot.reshape(-1, live.sum()).T                     # (nlive, U*9)
            V = self.Srel[:, live] @ M                               # (nrel, U*9)
            val = V.max(0).reshape(len(U), W.NSYM).sum(1)
            # tie-break by information
            pm = onehot.sum(2)
            with np.errstate(divide="ignore", invalid="ignore"):
                h = -(np.where(pm > 0, pm * np.log2(pm), 0)).sum(1)
            val = val + 1e-6 * h
        best = np.flatnonzero(val >= val.max() - 1e-12)
        u = int(best[0]) if self.rng is None else int(self.rng.choice(best))
        return int(np.flatnonzero(inv == u)[0])

    def observe(self, e, sym):
        self.post = self.post * (self.E[e] == sym)
        s = self.post.sum()
        self.post = self.post / s


def run_bayes(lib, S, w_true, mode, K, rng):
    """Returns list of (success, s_post) after k = 0..K experiments, plus the experiment log."""
    ag = Bayes(lib, S, mode, rng)
    out, log = [], []
    for k in range(K + 1):
        si, ai, v = ag.decide()
        out.append((bool(S[si, ai, w_true]), v))
        if k == K:
            break
        e = ag.choose()
        sym = int(ag.E[e, w_true])
        ag.observe(e, sym)
        log.append((ag.Emeta[e], sym))
    return out, log


def info_of_policy(lib, S, mode, K, rng_seed=0):
    """Mutual information I(world; observations) of the (deterministic) adaptive greedy policy.  Outputs are
    deterministic given the world, so I = H(observation sequence) under the uniform world prior; computed exactly by
    expanding the policy tree (one branch per distinct symbol), not per world."""
    ag = Bayes(lib, S, mode, None)
    probs = []

    def rec(post, depth, mass):
        if depth == K:
            probs.append(mass)
            return
        ag.post = post
        e = ag.choose()
        row = ag.E[e]
        live = post > 0
        for sym in np.unique(row[live]):
            p2 = post * (row == sym)
            m = p2.sum()
            rec(p2 / m, depth + 1, mass * m)
    rec(np.ones(W.NW) / W.NW, 0, 1.0)
    p = np.array(probs)
    p = p[p > 0]
    return float(-(p * np.log2(p)).sum())


# ------------------------------------------------------------------ GP-BO agents (Cl channel only)
def tat_alpha0(p):
    """Thin-airfoil zero-lift angle (deg) of the Bezier camber line."""
    th = np.linspace(0, np.pi, 801)
    x = 0.5 * (1 - np.cos(th))
    dz = bez.camber_slope(p, x)
    return float(np.degrees(-np.trapezoid(dz * (np.cos(th) - 1), th) / np.pi))


class GPBO:
    """GP on the true-world Cl over library designs (features: 8 scaled shape numbers + alpha/12), prior mean
    'const' (0) or 'tat' (thin-airfoil Cl = 2 pi (alpha - alpha_L0)).  Quantised Cl observations enter as the bin
    centre (open bins: edge -/+ 0.075) with noise variance width^2/12.  The other constraints (Cd, Cm, stall
    margin, geometry) enter through their prior-averaged probability p_other(d) (marginal over worlds).
    Query = submission rule = argmax P(|Cl - cl_target| <= cl_tol) * p_other(d)."""

    def __init__(self, lib, spec, S, mean, hyp):
        self.lib, self.spec, self.mean = lib, spec, mean
        lo = np.array([bez.BOUNDS[k][0] for k in bez.SHAPE_KEYS])
        hi = np.array([bez.BOUNDS[k][1] for k in bez.SHAPE_KEYS])
        Xs = (lib.X - lo) / (hi - lo)
        A = W.ALPHA_LIB / 12.0
        self.Z = np.concatenate([np.repeat(Xs, lib.NA, 0), np.tile(A, lib.NS)[:, None]], 1)
        if mean == "tat":
            a0 = np.array([tat_alpha0(s) for s in lib.shapes])
            self.m = (2 * np.pi * np.radians(W.ALPHA_LIB[None, :] - a0[:, None])).reshape(-1)
        else:
            self.m = np.full(lib.NS * lib.NA, hyp["c"])
        self.ls, self.sf2 = np.array(hyp["ls"]), hyp["sf2"]
        t = spec["cl_target"]
        cdmax = spec["rho"] * lib.cdref_w(t)
        geo = (lib.TMAX >= spec["t_min"]) & (lib.XTMAX >= W.XT_RANGE[0]) & (lib.XTMAX <= W.XT_RANGE[1]) & \
              (lib.RLE >= spec["r_le_min"])
        with np.errstate(invalid="ignore"):
            oth = np.isfinite(lib.CL) & (lib.CD <= cdmax) & (np.abs(lib.CM) <= spec["cm_max"]) & \
                  np.isfinite(lib.OFFCL) & (lib.OFFCL >= lib.CL + 0 * t) & (lib.OFFCL >= t + spec["dcl_off"])
        self.pother = (oth & geo[:, None, None]).mean(2).reshape(-1)
        self.obs_i, self.obs_y, self.obs_v = [], [], []

    def k(self, A, B):
        d = (A[:, None, :] - B[None, :, :]) / self.ls
        return self.sf2 * np.exp(-0.5 * (d ** 2).sum(-1))

    def posterior(self):
        if not self.obs_i:
            return self.m, np.full(len(self.m), self.sf2)
        Zo = self.Z[self.obs_i]
        Koo = self.k(Zo, Zo) + np.diag(self.obs_v)
        Kso = self.k(self.Z, Zo)
        L = np.linalg.cholesky(Koo + 1e-9 * np.eye(len(Zo)))
        r = np.array(self.obs_y) - self.m[self.obs_i]
        a = np.linalg.solve(L.T, np.linalg.solve(L, r))
        mu = self.m + Kso @ a
        v = np.linalg.solve(L, Kso.T)
        var = np.maximum(self.sf2 - (v ** 2).sum(0), 1e-8)
        return mu, var

    def score(self):
        from scipy.stats import norm
        mu, var = self.posterior()
        s = np.sqrt(var)
        t, tol = self.spec["cl_target"], self.spec["cl_tol"]
        pcl = norm.cdf((t + tol - mu) / s) - norm.cdf((t - tol - mu) / s)
        return pcl * self.pother

    def pick(self, exclude=()):
        sc = self.score()
        if exclude:
            sc = sc.copy()
            sc[list(exclude)] = -1
        return int(np.argmax(sc))

    def observe(self, i, sym):
        e = W.EDGES["cl"]
        if sym == W.NC:
            return
        lo = e[sym - 1] if sym > 0 else e[0] - 0.15
        hi = e[sym] if sym < len(e) else e[-1] + 0.15
        self.obs_i.append(i)
        self.obs_y.append(0.5 * (lo + hi))
        self.obs_v.append((hi - lo) ** 2 / 12 + 1e-4)


def run_gpbo(lib, spec, S, w_true, mean, hyp, K):
    ag = GPBO(lib, spec, S, mean, hyp)
    out = []
    flatS = S.reshape(-1, W.NW)
    for k in range(K + 1):
        d = ag.pick()
        out.append(bool(flatS[d, w_true]))
        if k == K:
            break
        q = ag.pick(exclude=tuple(ag.obs_i))
        si, ai = np.unravel_index(q, (lib.NS, lib.NA))
        ag.observe(q, int(lib.SYM["cl"][si, ai, w_true]))
    return out


def fit_gp_hyper(lib, mean, n=300, seed=0):
    """Type-II ML of (ls[9], sf2, c) on n random library designs in random worlds (Cl residual from the mean)."""
    from scipy.optimize import minimize
    rng = np.random.default_rng(seed)
    lo = np.array([bez.BOUNDS[k][0] for k in bez.SHAPE_KEYS])
    hi = np.array([bez.BOUNDS[k][1] for k in bez.SHAPE_KEYS])
    Xs = (lib.X - lo) / (hi - lo)
    a0 = np.array([tat_alpha0(s) for s in lib.shapes])
    res = []
    for rep in range(3):
        w = int(rng.integers(W.NW))
        si = rng.integers(lib.NS, size=n)
        ai = rng.integers(lib.NA, size=n)
        y = lib.CL[si, ai, w]
        ok = np.isfinite(y)
        si, ai, y = si[ok], ai[ok], y[ok]
        Z = np.concatenate([Xs[si], (W.ALPHA_LIB[ai] / 12.0)[:, None]], 1)
        m = 2 * np.pi * np.radians(W.ALPHA_LIB[ai] - a0[si]) if mean == "tat" else np.zeros(len(y))

        def nll(th):
            ls, sf2, sn2 = np.exp(th[:9]), np.exp(th[9]), np.exp(th[10])
            c = th[11] if mean != "tat" else 0.0
            d = (Z[:, None, :] - Z[None, :, :]) / ls
            Kx = sf2 * np.exp(-0.5 * (d ** 2).sum(-1)) + (sn2 + 1e-6) * np.eye(len(y))
            try:
                L = np.linalg.cholesky(Kx)
            except np.linalg.LinAlgError:
                return 1e10
            r = y - m - c
            a = np.linalg.solve(L.T, np.linalg.solve(L, r))
            return 0.5 * r @ a + np.log(np.diag(L)).sum()
        th0 = np.r_[np.zeros(9), np.log(0.1), np.log(1e-3), 0.5]
        o = minimize(nll, th0, method="L-BFGS-B", options={"maxiter": 200})
        res.append(o.x)
    th = np.mean(res, 0)
    return {"ls": np.exp(th[:9]).tolist(), "sf2": float(np.exp(th[9])), "sn2": float(np.exp(th[10])),
            "c": float(th[11]) if mean != "tat" else 0.0}


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))
