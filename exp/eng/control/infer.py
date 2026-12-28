"""Bayesian machinery for the reference agents: vectorized forward model of the experiments,
interval (quantization-cell) likelihood, particle posterior via tempered MCMC, posterior-optimal design.

Parameter space: x in R^7 = log of (k, T1, r2, tau, wr, zr, z) inside the prior box + flags (res, rhp).
Inactive parameters (wr,zr if no resonance; z if no RHP zero) are kept as auxiliary uniform variables so
flag flips are symmetric moves.  Target  pi(x,flags) * exp(-beta * loss),  loss = sum of squared distances
(in quantization-cell units) of the predicted measurement to the observed cell (0 iff consistent).
"""
import math
import numpy as np
import plant as PL
import sim as SM

BOX = np.log(np.array([PL.PRIOR["k"], PL.PRIOR["T1"], PL.PRIOR["r2"], PL.PRIOR["tau"],
                       PL.PRIOR["wr"], PL.PRIOR["zr"], PL.PRIOR["z"]], float))
LO, HI = BOX[:, 0], BOX[:, 1]


def x_to_thm(x, res, rhp):
    """x (N,7), flags (N,) -> thm (N,9) (tau rounded to 0.01 like the prior)"""
    e = np.exp(x)
    thm = np.zeros((len(x), 9))
    thm[:, 0] = e[:, 0]; thm[:, 1] = e[:, 1]; thm[:, 2] = e[:, 1] * e[:, 2]
    thm[:, 3] = np.maximum(np.round(e[:, 3], 2), 0.01)
    thm[:, 4] = res; thm[:, 5] = np.where(res, e[:, 4], 0); thm[:, 6] = np.where(res, e[:, 5], 0)
    thm[:, 7] = rhp; thm[:, 8] = np.where(rhp, e[:, 6], 0)
    return thm


def thm_to_x(thm, rng):
    """inverse (aux params for inactive flags drawn from prior)"""
    N = len(thm)
    x = rng.uniform(LO, HI, size=(N, 7))
    x[:, 0] = np.log(thm[:, 0]); x[:, 1] = np.log(thm[:, 1]); x[:, 2] = np.log(thm[:, 2] / thm[:, 1])
    x[:, 3] = np.log(np.clip(thm[:, 3], math.exp(LO[3]), math.exp(HI[3])))
    r = thm[:, 4] > 0.5; z = thm[:, 7] > 0.5
    x[r, 4] = np.log(thm[r, 5]); x[r, 5] = np.log(thm[r, 6]); x[z, 6] = np.log(thm[z, 8])
    return np.clip(x, LO, HI), r, z


def thm_dict(thm):
    d = {k: thm[:, i] for i, k in enumerate(PL.KEYS)}
    d["res"] = d["res"] > 0.5; d["rhp"] = d["rhp"] > 0.5
    return d


def step_batch(thm, times):
    """open-loop step response for N plants at Q times -> (N,Q); vectorized modal form"""
    N = len(thm)
    times = np.asarray(times, float)
    out = np.zeros((N, len(times)))
    k, T1, T2, tau = thm[:, 0], thm[:, 1], thm[:, 2], thm[:, 3]
    res, wr, zr, rhp, z = thm[:, 4] > 0.5, thm[:, 5], thm[:, 6], thm[:, 7] > 0.5, thm[:, 8]
    for rflag in (False, True):
        m = res == rflag
        if not m.any():
            continue
        p1 = -1 / T1[m]; p2 = -1 / T2[m]
        if rflag:
            w, zz = wr[m], zr[m]
            re = -zz * w; im = w * np.sqrt(1 - zz ** 2)
            poles = np.stack([p1 + 0j, p2 + 0j, re + 1j * im, re - 1j * im], 1)
            gain = k[m] / (T1[m] * T2[m]) * w ** 2
        else:
            poles = np.stack([p1 + 0j, p2 + 0j], 1)
            gain = k[m] / (T1[m] * T2[m])
        n = poles.shape[1]
        # residues of gain*(1 - s/z)/prod(s - p_j) at p_i
        diff = poles[:, :, None] - poles[:, None, :]
        diff[:, np.arange(n), np.arange(n)] = 1.0
        dprod = diff.prod(axis=2)
        numv = np.where(rhp[m][:, None], 1 - poles / np.where(rhp[m], z[m], 1.0)[:, None], 1.0)
        r = gain[:, None] * numv / dprod
        s = times[None, :] - tau[m][:, None]
        sp = np.maximum(s, 0)
        val = np.real(np.einsum("ni,niq->nq", r / poles, np.expm1(poles[:, :, None] * sp[:, None, :])))
        out[m] = np.where(s > 0, val, 0.0)
    return out


def predict(thm, queries):
    """-> dict with arrays per query: for freq (gdB, phase_deg unwrapped), for step y"""
    preds = []
    fw = [q["w"] for q in queries if q["type"] == "freq"]
    st = [q["t"] for q in queries if q["type"] == "step"]
    d = thm_dict(thm)
    if fw:
        mag, ph = PL.freq_resp(d, fw)
        gdb = 20 * np.log10(np.maximum(mag, 1e-300))
    if st:
        ys = step_batch(thm, st)
    i = j = 0
    for q in queries:
        if q["type"] == "freq":
            preds.append(("freq", gdb[:, i], ph[:, i])); i += 1
        else:
            preds.append(("step", ys[:, j])); j += 1
    return preds


def loss(thm, queries, obs):
    """sum of squared cell-distances; 0 iff consistent with all quantized observations"""
    L = np.zeros(len(thm))
    if not queries:
        return L
    for pr, o in zip(predict(thm, queries), obs):
        if pr[0] == "freq":
            g = pr[1]
            go = o["gain_db"]
            if go == "below":
                dg = np.maximum(0, g - (PL.GAIN_DB[0] - 0.5))
            elif go == "above":
                dg = np.maximum(0, (PL.GAIN_DB[1] + 0.5) - g)
            else:
                dg = np.maximum(0, np.abs(g - go) - 0.5)
            dp = ((pr[2] - o["phase_deg"] + 180) % 360) - 180
            dp = np.maximum(0, np.abs(dp) - PL.PHASE_STEP / 2) / PL.PHASE_STEP
            L += dg ** 2 + dp ** 2
        else:
            y = pr[1]
            yo = o["y"]
            if yo == "below":
                dy = np.maximum(0, y - (PL.STEP_RANGE[0] - PL.STEP_Q / 2))
            elif yo == "above":
                dy = np.maximum(0, (PL.STEP_RANGE[1] + PL.STEP_Q / 2) - y)
            else:
                dy = np.maximum(0, np.abs(y - yo) - PL.STEP_Q / 2)
            L += (dy / PL.STEP_Q) ** 2
    return L


def outcome_codes(thm, queries):
    """exact quantized outcome code per particle per query -> (N, Q) int codes"""
    codes = []
    for pr in predict(thm, queries):
        if pr[0] == "freq":
            g = PL.q_gain(10 ** (pr[1] / 20)); p = PL.q_phase(pr[2])
            codes.append(g * 1000 + p)
        else:
            codes.append(np.rint(PL.q_step(pr[1]) * 100).astype(int))
    return np.stack(codes, 1) if codes else np.zeros((len(thm), 0), int)


LOGP_RES = (math.log(PL.PRIOR["p_res"]), math.log(1 - PL.PRIOR["p_res"]))
LOGP_RHP = (math.log(PL.PRIOR["p_rhp"]), math.log(1 - PL.PRIOR["p_rhp"]))


def mcmc(x, res, rhp, queries, obs, rng, n_steps=1500, betas=(1, 300), keep_every=50):
    """vectorized random-walk Metropolis over chains; returns final (x,res,rhp), samples list, losses"""
    N = len(x)
    lw = np.full(N, 0.15)
    cur = loss(x_to_thm(x, res, rhp), queries, obs)
    samples = []
    acc_hist = np.zeros(N)
    for it in range(n_steps):
        frac = min(1.0, it / (0.6 * n_steps))
        beta = betas[0] * (betas[1] / betas[0]) ** frac
        xn = x + rng.normal(size=x.shape) * lw[:, None] * (HI - LO) / 4
        # occasional single-coordinate big moves and flag flips
        rn, zn = res.copy(), rhp.copy()
        u = rng.uniform(size=N)
        f1 = u < 0.05; f2 = (u >= 0.05) & (u < 0.10)
        rn[f1] = ~rn[f1]; zn[f2] = ~zn[f2]
        W = HI - LO
        yy = (xn - LO) % (2 * W)                         # reflect into the box
        xn = LO + np.where(yy > W, 2 * W - yy, yy)
        new = loss(x_to_thm(xn, rn, zn), queries, obs)
        lp = (np.where(rn, LOGP_RES[0], LOGP_RES[1]) - np.where(res, LOGP_RES[0], LOGP_RES[1])
              + np.where(zn, LOGP_RHP[0], LOGP_RHP[1]) - np.where(rhp, LOGP_RHP[0], LOGP_RHP[1]))
        a = np.log(rng.uniform(size=N)) < lp - beta * (new - cur)
        x[a] = xn[a]; res[a] = rn[a]; rhp[a] = zn[a]; cur[a] = new[a]
        acc_hist = 0.9 * acc_hist + 0.1 * a
        if it % 20 == 19:
            lw = np.clip(lw * np.where(acc_hist > 0.3, 1.3, np.where(acc_hist < 0.15, 0.7, 1.0)), 1e-4, 1.0)
        if it >= 0.6 * n_steps and (it % keep_every == 0):
            samples.append((x.copy(), res.copy(), rhp.copy(), cur.copy()))
    return x, res, rhp, cur, samples


class Pool:
    """prior pool (feasible plants of the big prior sample) used to initialize chains"""

    def __init__(self, thm, rng):
        self.thm = thm
        self.x, self.res, self.rhp = thm_to_x(thm, rng)


def posterior_particles(pool, queries, obs, rng, n_chains=96, n_steps=1500, n_out=64, init=None):
    """returns thm (n_out,9) particles approximately ~ posterior (consistent if possible)"""
    if init is None:
        L = loss(pool.thm, queries, obs)
        # chains start from the lowest-loss pool members (random tie-break)
        order = np.lexsort((rng.uniform(size=len(L)), L))
        idx = order[:n_chains]
        x, res, rhp = pool.x[idx].copy(), pool.res[idx].copy(), pool.rhp[idx].copy()
    else:
        x, res, rhp = init
        x, res, rhp = x.copy(), res.copy(), rhp.copy()
    if queries:
        x, res, rhp, cur, samples = mcmc(x, res, rhp, queries, obs, rng, n_steps=n_steps)
        X = np.concatenate([s[0] for s in samples]); R = np.concatenate([s[1] for s in samples])
        Z = np.concatenate([s[2] for s in samples]); C = np.concatenate([s[3] for s in samples])
    else:
        X, R, Z, C = x, res, rhp, np.zeros(len(x))
    cons = np.flatnonzero(C <= 1e-12)
    if len(cons) >= 4:
        pick = rng.choice(cons, size=min(n_out, len(cons)), replace=len(cons) < n_out)
    else:
        pick = np.argsort(C)[:n_out]
    thm = x_to_thm(X[pick], R[pick], Z[pick])
    state = (x, res, rhp)
    return thm, float(np.mean(C[pick] <= 1e-12)), state


def posterior_design(thm, G, rng=None):
    """design (from grid G) maximizing the number of particles on which it succeeds;
    tie-break: largest mean normalized settling slack.  Returns (design row, est. success prob)."""
    d = thm_dict(thm)
    pl = SM.Plants(d)
    St, ts = SM.settle_matrix(pl, G, cap_factor=2.0)
    Ts = SM.ts_from_tstar(ts)
    feas = ts <= PL.SPEC["Tstar_max"]
    Sm = St <= Ts[:, None] + 1e-6
    cnt = Sm[feas].sum(0) if feas.any() else Sm.sum(0)
    best = cnt.max()
    cand = np.flatnonzero(cnt == best)
    slack = np.where(Sm, (Ts[:, None] - St) / Ts[:, None], 0).mean(0)
    j = cand[np.argmax(slack[cand])]
    return G[j], best / max(1, feas.sum())
