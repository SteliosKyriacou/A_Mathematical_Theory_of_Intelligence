"""Reference agents and information accounting of P2e (library model; final designs graded by live XFOIL).

LIBRARY MODEL.  lib.npz: canonical polars arr[shape, flow, q, angle] (q = cl, cd, cdp, cm, xtr_top, xtr_bot, pass,
cp_min) on flows log10 Re in LOGRE x Ncrit in NCR and true angles LGRID.  pred(...) interpolates multilinearly in
(log10 Re, Ncrit, angle); a NaN neighbour (not converged) makes the prediction NaN (= fails).  Cd_ref / Cm_ref of
the reference section use library shape 0 (the reference) the same way.  The model is used for decisions and
posteriors only; every reference's submitted design is graded by live XFOIL in the true world.

WORLD PARTICLES.  M prior samples of theta = (eps, h, T, Ncrit, delta) (fixed seed per task); the posterior after
experiments is a weight vector over the particles (importance weights = likelihood of the observations).

OBSERVATION MODELS (likelihood of an experiment return given a particle; the experiment design must be a library
shape at a library-grid angle offset, which the reference agents ensure):
  fields  : summary statistics of the returned fields -- Cl, Cd, Cm, Xtr_top, Xtr_bot (Gaussian; sd = instrument
            noise (+) library-interpolation error: Cl 0.012, Cd 4 %, Cm 0.005, Xtr 0.04) and the cavitation
            observation (cavitating iff Cp_min < -sigma; when cavitating the returned intervals pin -sigma between
            neighbouring surface Cp values, modelled as -sigma = Cp at the interval edge +- 0.03).  Summary statistics
            are a function of the fields, so the information computed this way is a LOWER bound on the information
            in the full fields (data processing).
  images  : as fields but read off figures: Cl, Cd, Cm only at scalar-mode precision (title line), Xtr +- 0.03
            (vertical lines on the Cf plot), cavitation yes/no and extent +- 0.02 (shaded intervals).
  scalar  : quantised Cl (0.05), Cd (0.0005), Cm (0.01) and cavitating yes/no: probability of the returned bin
            under the Gaussian model error (sd Cl 0.012, Cd 4 %, Cm 0.005).
INFORMATION.  Bits = H(prior over the RESOLUTION grid of world.py: 60480 cells, 15.88 bits) - H(posterior over the
  grid), the posterior histogram estimated from the weighted particles (Miller-Madow corrected with the effective
  sample size).
"""
import json
import math
import os

import numpy as np

import world as W

HERE = os.path.dirname(os.path.abspath(__file__))
NPZ = os.path.join(HERE, "data", "lib.npz")
ALPHAS = np.round(np.arange(-2.0, 10.0 + 1e-9, 0.25), 2)
SD = {"cl": 0.012, "cd_rel": 0.04, "cm": 0.005, "xtr": 0.04, "cav": 0.03}
QCOL = {"cl": 0, "cd": 1, "cdp": 2, "cm": 3, "xt": 4, "xb": 5, "pass": 6, "cpmin": 7}


class Lib:
    def __init__(self, path=NPZ):
        z = np.load(path, allow_pickle=False)
        self.arr = z["arr"].astype(float)       # S, F, 8, A
        self.V = z["V"]
        self.grid = z["grid"]
        self.names = list(z["names"])
        fl = z["flows"]
        self.logre = np.unique(np.round(np.log10(fl[:, 0]), 3))
        self.ncr = np.unique(np.round(fl[:, 1], 3))
        S, F, Q, A = self.arr.shape
        self.A4 = self.arr.reshape(S, len(self.logre), len(self.ncr), Q, A)
        self.S = S
        import geom
        self.geo = []
        for v in self.V:
            q = geom.props(v)
            t = lambda x: 2 * float(geom.half_thickness(v, np.array([x]))[0])  # noqa: E731
            self.geo.append({"t35": t(W.X_SPAR), "t95": t(W.X_TE), "r_le": q["r_le"]})

    def _w(self, axis, x):
        x = np.clip(x, axis[0], axis[-1])
        i = np.clip(np.searchsorted(axis, x) - 1, 0, len(axis) - 2)
        f = (x - axis[i]) / (axis[i + 1] - axis[i])
        return i, f

    def pred(self, s, logre, ncrit, a, cols=(0, 1, 3, 7, 4, 5)):
        """Interpolated quantities for shape s at arrays (logre, ncrit, a) (broadcast).  Returns (len(cols), ...)."""
        logre, ncrit, a = np.broadcast_arrays(np.asarray(logre, float), np.asarray(ncrit, float), np.asarray(a, float))
        i, fi = self._w(self.logre, logre)
        j, fj = self._w(self.ncr, ncrit)
        k, fk = self._w(self.grid, a)
        out_of = (a < self.grid[0] - 1e-9) | (a > self.grid[-1] + 1e-9)
        T = self.A4[s][:, :, list(cols), :]      # L, N, C, A
        res = 0.0
        for di, wi in ((0, 1 - fi), (1, fi)):
            for dj, wj in ((0, 1 - fj), (1, fj)):
                for dk, wk in ((0, 1 - fk), (1, fk)):
                    vals = T[i + di, j + dj][..., k + dk] if False else T[i + di, j + dj, :, k + dk]
                    res = res + (wi * wj * wk)[..., None] * vals
        res = np.moveaxis(res, -1, 0)
        res[:, out_of] = np.nan
        return res


def interp_at_cl(cl_curve, y_curve, cl_t):
    """Vectorised attached-branch interpolation: cl_curve, y_curve (..., A); cl_t (...)."""
    out = np.full(cl_t.shape, np.nan)
    for idx in np.ndindex(cl_t.shape):
        cl, y = cl_curve[idx], y_curve[idx]
        ok = np.isfinite(cl) & np.isfinite(y)
        if not ok.any():
            continue
        imax = int(np.nanargmax(np.where(ok, cl, -np.inf)))
        xs, ys = [], []
        for ii in range(imax + 1):
            if ok[ii] and (not xs or cl[ii] > xs[-1]):
                xs.append(cl[ii])
                ys.append(y[ii])
        if len(xs) >= 2 and xs[0] <= cl_t[idx] <= xs[-1]:
            out[idx] = np.interp(cl_t[idx], xs, ys)
    return out


class Task:
    """A spec with M world particles and the library success tensor succ[S, alpha, M] (bool) + the per-particle
    predicted observables of every (shape, alpha) for the cruise condition (lazily)."""

    def __init__(self, lib, spec, M=4000, seed=0, worlds=None):
        self.lib, self.spec = lib, spec
        rng = np.random.default_rng(seed)
        self.ws = worlds if worlds is not None else W.sample_worlds(rng, M)
        self.Wa = W.world_array(self.ws)
        self.M = len(self.ws)
        D = [W.derived(spec, w) for w in self.ws]
        self.d = {k: np.array([x[k] for x in D]) for k in D[0]}
        self.logre = np.log10(self.d["re"])
        self.logre_to = np.log10(self.d["re_to"])
        # reference drag at Cl_req per particle (library shape 0)
        ref = lib.pred(0, self.logre[:, None], self.d["ncrit"][:, None], lib.grid[None, :], cols=(0, 1))
        self.cd_ref = interp_at_cl(ref[0], ref[1], self.d["cl_req"])
        self.succ = None

    def success_tensor(self):
        lib, sp, d = self.lib, self.spec, self.d
        S, A, M = lib.S, len(ALPHAS), self.M
        succ = np.zeros((S, A, M), bool)
        a_true = ALPHAS[:, None] + d["delta"][None, :]
        for s in range(S):
            g = lib.geo[s]
            if not (g["t35"] >= sp["t_spar"] - 1e-12 and g["t95"] >= sp["te_min"] - 1e-12 and g["r_le"] >= sp["r_le_min"] - 1e-12):
                continue
            cl, cd, cm, cpm = lib.pred(s, self.logre[None, :], d["ncrit"][None, :], a_true, cols=(0, 1, 3, 7))
            clt, = lib.pred(s, self.logre_to[None, :], d["ncrit"][None, :], a_true + sp["da_to"], cols=(0,))
            cls_, = lib.pred(s, self.logre_to[None, :], d["ncrit"][None, :], a_true + sp["da_to"] + sp["da_stall"], cols=(0,))
            with np.errstate(invalid="ignore"):
                ok = (np.abs(cl - d["cl_req"]) <= sp["lift_tol"] * d["cl_req"]) & (cd <= sp["rho_d"] * self.cd_ref) \
                    & (cpm >= -d["sigma"] / sp["cav_margin"]) & (np.abs(cm) <= sp["cm_max"]) \
                    & (clt >= d["cl_req_to"]) & (cls_ > clt)
            succ[s] = ok
        self.succ = succ
        return succ

    def best(self, w=None):
        """argmax over (shape, alpha) of the posterior success probability with particle weights w."""
        if self.succ is None:
            self.success_tensor()
        w = np.full(self.M, 1.0 / self.M) if w is None else w / w.sum()
        P = self.succ.astype(float) @ w
        s, a = np.unravel_index(int(np.argmax(P)), P.shape)
        return int(s), float(ALPHAS[a]), float(P[s, a])

    # ---------------- observations ----------------
    def predict_obs(self, s, alpha, cond="cruise"):
        d = self.d
        lr = self.logre if cond == "cruise" else self.logre_to
        sig = d["sigma"] if cond == "cruise" else d["sigma"] * d["q"] / d["q_to"]
        cl, cd, cm, cpm, xt, xb = self.lib.pred(s, lr, d["ncrit"], alpha + d["delta"])
        V = d["V"] if cond == "cruise" else np.full(self.M, self.spec["v_to"])
        return {"cl": cl, "cd": cd, "cm": cm, "cpmin": cpm, "xt": xt, "xb": xb, "sigma": sig, "speed": V}

    def loglik(self, obs, mode, s, alpha, cond="cruise"):
        """obs: the referee's return (dict) for a design (library shape s, alpha).  Returns log-likelihood per particle."""
        P = self.predict_obs(s, alpha, cond)
        conv = np.isfinite(P["cl"])
        ll = np.zeros(self.M)
        if obs.get("speed") is not None:     # log speed: 0.5 % noise (fields / images), rounding to 0.1 m/s (scalar)
            sd_v = 0.005 * P["speed"] if mode != "scalar" else np.sqrt((0.005 * P["speed"]) ** 2 + 0.03 ** 2)
            ll += -0.5 * ((obs["speed"] - P["speed"]) / sd_v) ** 2
        if not obs.get("converged"):
            return np.where(conv, -8.0, 0.0)
        ll[~conv] = -50.0
        with np.errstate(invalid="ignore"):
            if mode == "fields" or mode == "images":
                if mode == "fields":
                    ll += -0.5 * ((obs["cl"] - P["cl"]) / SD["cl"]) ** 2
                    ll += -0.5 * ((np.log(obs["cd"]) - np.log(P["cd"])) / SD["cd_rel"]) ** 2
                    ll += -0.5 * ((obs["cm"] - P["cm"]) / SD["cm"]) ** 2
                    sx = SD["xtr"]
                else:
                    ll += self._binll(obs, P)
                    sx = max(SD["xtr"], 0.03)
                ll += -0.5 * ((obs["xtr_top"] - P["xt"]) / sx) ** 2 - 0.5 * ((obs["xtr_bot"] - P["xb"]) / sx) ** 2
                cav = obs.get("cavitating", False)
                pred_cav = P["cpmin"] < -P["sigma"]
                if cav and obs.get("sigma_edge") is not None:
                    sd = SD["cav"] if mode == "fields" else 0.05
                    ll += -0.5 * ((P["sigma"] - obs["sigma_edge"]) / sd) ** 2
                else:
                    ll += np.where(pred_cav == bool(cav), 0.0, -6.0)
            else:
                ll += self._binll(obs, P)
                ll += np.where((P["cpmin"] < -P["sigma"]) == bool(obs.get("cavitating")), 0.0, -6.0)
        ll[~np.isfinite(ll)] = -50.0
        return ll

    @staticmethod
    def _binll(obs, P):
        from scipy.special import ndtr
        ll = 0.0
        for k, step, sd, logsp in (("cl", 0.05, SD["cl"], False), ("cd", 0.0005, None, True), ("cm", 0.01, SD["cm"], False)):
            lo, hi = obs[k] - step / 2, obs[k] + step / 2
            mu = P[k]
            s_ = sd if sd is not None else SD["cd_rel"] * np.abs(mu)
            p = ndtr((hi - mu) / s_) - ndtr((lo - mu) / s_)
            ll = ll + np.log(np.maximum(p, 1e-12))
        return ll

    def info_bits(self, w):
        """Information estimates of a posterior weight vector (see info_bits)."""
        return info_bits(self.Wa, w)


def info_bits(Wa, w):
    """Two estimates for a posterior weight vector over M prior particles:
    bits      = log2 M - H2(w)  (information about the continuous world: log of the prior-to-posterior volume
                ratio as seen by the particles; exact for a posterior uniform on a subset; saturates at log2 M);
    bits_grid = H(prior) - H(posterior) of the particle histograms over the published BELIEF grid (4200 cells),
                prior histogram from the same particles (cancels the finite-sample bias to first order)."""
    import beliefs as BLF
    w = np.asarray(w, float)
    w = w / w.sum()
    M = len(w)
    nz = w[w > 0]
    H2 = float(-np.sum(nz * np.log2(nz)))
    idx = np.zeros(M, dtype=np.int64)
    for j, k in enumerate(W.WKEYS):
        lo, hi, n = BLF.BG[k]
        b = np.clip(((Wa[:, j] - lo) / ((hi - lo) / n)).astype(int), 0, n - 1)
        idx = idx * n + b
    u, inv = np.unique(idx, return_inverse=True)
    p = np.bincount(inv, weights=w)
    p0 = np.bincount(inv) / M
    Hg = float(-np.sum(p[p > 0] * np.log2(p[p > 0])))
    H0 = float(-np.sum(p0 * np.log2(p0)))
    return {"bits": float(math.log2(M) - H2), "bits_grid": H0 - Hg, "ess": float(1.0 / np.sum(w ** 2)),
            "cap_bits": float(math.log2(M))}


def obs_for_lik(resp, mode):
    """Referee response -> observation dict for loglik (sigma_edge from the cavitation intervals and the surface Cp)."""
    o = {"converged": resp.get("converged", False)}
    if not o["converged"]:
        return o
    for k in ("cl", "cd", "cm", "xtr_top", "xtr_bot", "cavitating", "speed"):
        if k in resp:
            o[k] = resp[k]
    if resp.get("cavitating") and "surface" in resp:
        x = np.array(resp["surface"]["x"], float)
        cp = np.array([np.nan if c is None else c for c in resp["surface"]["cp"]], float)
        # -sigma lies at the Cp level of the interval edges: mean Cp at the nodes adjacent to the interval ends
        edges = []
        for iv in resp["cavitation"]:
            for xe in (iv["x_start"], iv["x_end"]):
                j = int(np.argmin(np.abs(x - xe)))
                edges.append(cp[j])
        o["sigma_edge"] = float(-np.nanmean(edges)) if edges else None
    return o
