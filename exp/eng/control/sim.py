"""Closed-loop grading (the referee's success test) — numba kernels, shared by referee, s0 and agents.

Loop: unity negative feedback, unit reference step at t=0, controller on the error,
  C(s) = Kp + Ki/s + Kd s/(Tf s + 1);   plant exact ZOH-discretized at DT, input delayed by tau (multiple of DT).
Controller discretized by the trapezoidal (Tustin) rule. Success iff ALL of:
  overshoot  max_t y(t) - 1 <= OS
  settling   |y(t) - 1| <= band for every sample t in [Ts(theta), T_H]
  gain margin  >= GM_dB at every phase crossover (phase = -180 - 360 m) on the margin grid
  phase margin >= PM_deg at every gain crossover (|L| = 1) on the margin grid
(GM >= 6 dB at every phase crossover implies Nyquist stability since the open loop has no RHP poles.)
"""
import math
import numpy as np
from numba import njit, prange
import plant as PL

S = PL.SPEC


@njit(cache=True, fastmath=False)
def _sim(Phi, Gam, Cv, d, Kp, Ki, Kd, Tf, dt, nsteps, Ts, OS, band, early):
    x = np.zeros(5)
    xn = np.zeros(5)
    buf = np.zeros(d + 1)
    e_prev = 0.0
    I = 0.0
    D = 0.0
    ymax = -1e300
    ymin = 1e300
    t_last_out = -1.0
    umax = 0.0
    a = (2 * Tf - dt) / (2 * Tf + dt)
    b = 2 * Kd / (2 * Tf + dt)
    fail = False
    for k in range(nsteps + 1):
        t = k * dt
        y = 0.0
        for i in range(5):
            y += Cv[i] * x[i]
        if y > ymax:
            ymax = y
        if y < ymin:
            ymin = y
        if abs(y - 1.0) > band:
            t_last_out = t
            if t >= Ts - 1e-9:
                fail = True
        if ymax - 1.0 > OS:
            fail = True
        if fail and early:
            break
        if abs(y) > 1e6:
            fail = True
            t_last_out = 1e9
            break
        e = 1.0 - y
        if k > 0:
            I += Ki * dt * 0.5 * (e + e_prev)
        D = a * D + b * (e - e_prev)
        e_prev = e
        u = Kp * e + I + D
        if abs(u) > umax:
            umax = abs(u)
        buf[k % (d + 1)] = u
        ud = buf[(k - d) % (d + 1)] if k >= d else 0.0
        for i in range(5):
            s = Gam[i] * ud
            for j in range(5):
                s += Phi[i, j] * x[j]
            xn[i] = s
        for i in range(5):
            x[i] = xn[i]
    settle = t_last_out + dt if t_last_out >= 0 else 0.0
    return (not fail), ymax - 1.0, settle, ymin, umax


@njit(cache=True)
def _plant_fr(th, w):
    k, T1, T2, tau, res, wr, zr, rhp, z = th[0], th[1], th[2], th[3], th[4], th[5], th[6], th[7], th[8]
    mag = k / math.sqrt(1 + (w * T1) ** 2) / math.sqrt(1 + (w * T2) ** 2)
    ph = -math.atan(w * T1) - math.atan(w * T2) - w * tau
    if rhp > 0.5:
        mag *= math.sqrt(1 + (w / z) ** 2)
        ph -= math.atan(w / z)
    if res > 0.5:
        re = wr * wr - w * w
        im = 2 * zr * wr * w
        mag *= wr * wr / math.sqrt(re * re + im * im)
        ph -= math.atan2(im, re)
    return mag, ph


@njit(cache=True)
def _margins(th, Kp, Ki, Kd, Tf, wgrid):
    """returns (GM_dB, PM_deg) per the referee definition (min over all crossings on the grid)."""
    gm = 1e9
    pm = 1e9
    lw_p = 0.0
    lm_p = 0.0
    ph_p = 0.0
    for i in range(wgrid.shape[0]):
        w = wgrid[i]
        pm_, pp_ = _plant_fr(th, w)
        den = 1 + (w * Tf) ** 2
        cr = Kp + Kd * w * w * Tf / den
        ci = Kd * w / den - Ki / w
        cm = math.sqrt(cr * cr + ci * ci)
        lm = math.log10(max(cm * pm_, 1e-300))
        ph = math.degrees(math.atan2(ci, cr) + pp_)
        lw = math.log10(w)
        if i > 0:
            # gain crossover(s)
            if (lm_p > 0) != (lm > 0):
                f = lm_p / (lm_p - lm)
                phc = ph_p + f * (ph - ph_p)
                dd = (phc + 180.0) % 360.0
                if dd > 180.0:
                    dd -= 360.0
                if dd < pm:
                    pm = dd
            # phase crossover(s): levels -180 - 360 m
            m0 = math.floor((ph_p + 180.0) / 360.0)
            m1 = math.floor((ph + 180.0) / 360.0)
            if m0 != m1:
                lo = min(m0, m1) + 1
                hi = max(m0, m1)
                for m in range(lo, hi + 1):
                    lev = 360.0 * m - 180.0
                    f = (lev - ph_p) / (ph - ph_p)
                    lmc = lm_p + f * (lm - lm_p)
                    g = -20.0 * lmc
                    if g < gm:
                        gm = g
        lw_p = lw
        lm_p = lm
        ph_p = ph
    return gm, pm


WGRID = np.logspace(math.log10(PL.W_MIN), math.log10(PL.W_MAX), PL.N_W)


@njit(parallel=True, cache=True)
def _grade_pairs(thm, Phi, Gam, Cv, dsteps, des, pidx, didx, dt, nsteps, Tsv, OS, band, GMr, PMr, wgrid, early,
                 mfirst, out):
    n = pidx.shape[0]
    for q in prange(n):
        p = pidx[q]
        j = didx[q]
        Kp, Ki, Kd, Tf = des[j, 0], des[j, 1], des[j, 2], des[j, 3]
        gm = np.nan
        pm = np.nan
        if mfirst:
            gm, pm = _margins(thm[p], Kp, Ki, Kd, Tf, wgrid)
            if gm < GMr or pm < PMr:
                out[q, 0] = 0.0
                out[q, 1] = np.nan
                out[q, 2] = np.inf
                out[q, 3] = gm
                out[q, 4] = pm
                out[q, 5] = np.nan
                out[q, 6] = np.nan
                continue
        ok, os_, st, ymin, umax = _sim(Phi[p], Gam[p], Cv[p], dsteps[p], Kp, Ki, Kd, Tf, dt, nsteps, Tsv[p], OS,
                                       band, early)
        if st > nsteps * dt:
            st = np.inf
        if (not mfirst) and (ok or not early):
            gm, pm = _margins(thm[p], Kp, Ki, Kd, Tf, wgrid)
        if gm < GMr or pm < PMr:
            ok = False
        out[q, 0] = 1.0 if ok else 0.0
        out[q, 1] = os_
        out[q, 2] = st
        out[q, 3] = gm
        out[q, 4] = pm
        out[q, 5] = ymin
        out[q, 6] = umax


class Plants:
    """precomputed discretizations for a set of plants; Ts = per-plant settling bound (None -> inf)"""

    def __init__(self, th, dt=PL.DT, Ts=None):
        self.th = th
        self.thm = PL.th_matrix(th)
        self.Phi, self.Gam, self.Cv, self.d = PL.ss_disc_many(th, dt)
        self.dt = dt
        self.n = len(th["k"])
        self.Ts = np.full(self.n, np.inf) if Ts is None else np.asarray(Ts, float).copy()


def grade_pairs(pl, designs, pidx, didx, early=True, mfirst=False, Ts=None):
    designs = np.ascontiguousarray(np.asarray(designs, float).reshape(-1, 4))
    pidx = np.ascontiguousarray(pidx, dtype=np.int64)
    didx = np.ascontiguousarray(didx, dtype=np.int64)
    Tsv = np.ascontiguousarray(pl.Ts if Ts is None else Ts, dtype=float)
    out = np.zeros((len(pidx), 7))
    nsteps = int(round(S["T_H"] / pl.dt))
    _grade_pairs(pl.thm, pl.Phi, pl.Gam, pl.Cv, pl.d, designs, pidx, didx, pl.dt, nsteps,
                 Tsv, S["OS"], S["band"], S["GM_dB"], S["PM_deg"], WGRID, early, mfirst, out)
    return out


def all_pairs(P, D):
    return np.repeat(np.arange(P), D), np.tile(np.arange(D), P)


def success_matrix(pl, designs, chunk=4_000_000):
    """bool (P, D) using pl.Ts"""
    designs = np.asarray(designs, float).reshape(-1, 4)
    P, D = pl.n, len(designs)
    Sm = np.zeros(P * D, dtype=bool)
    allp, alld = all_pairs(P, D)
    for s in range(0, P * D, chunk):
        o = grade_pairs(pl, designs, allp[s:s + chunk], alld[s:s + chunk], early=True, mfirst=True)
        Sm[s:s + chunk] = o[:, 0] > 0.5
    return Sm.reshape(P, D)


def settle_matrix(pl, designs, cap_factor=3.0, chunk=4_000_000):
    """(P, D) settling time of every design meeting OS/GM/PM whose settling time is <= cap_factor*T*
    (inf otherwise; Ts ignored).  Two passes: a 1/16 subset with no cap gives an upper bound T_ub >= T*,
    then all designs with early exit at cap_factor*T_ub.  Returns (St, Tstar)."""
    designs = np.asarray(designs, float).reshape(-1, 4)
    P, D = pl.n, len(designs)
    sub = np.arange(0, D, 16)
    allp, alld = all_pairs(P, len(sub))
    o = grade_pairs(pl, designs[sub], allp, alld, early=True, mfirst=False, Ts=np.full(P, np.inf))
    ub = np.where(o[:, 0] > 0.5, o[:, 2], np.inf).reshape(P, len(sub)).min(1)
    cap = np.where(np.isfinite(ub), cap_factor * ub, S["T_H"])
    St = np.full(P * D, np.inf)
    allp, alld = all_pairs(P, D)
    for s in range(0, P * D, chunk):
        o = grade_pairs(pl, designs, allp[s:s + chunk], alld[s:s + chunk], early=True, mfirst=False, Ts=cap)
        St[s:s + chunk] = np.where(o[:, 0] > 0.5, o[:, 2], np.inf)
    St = St.reshape(P, D)
    return St, St.min(1)


def ts_from_tstar(tstar):
    """instance settling bound: Ts = alpha * T*, rounded UP to 0.1 s"""
    return np.ceil(np.asarray(tstar, float) * S["alpha"] * 10 - 1e-9) / 10


def grade_one(t, design, Ts, dt=PL.DT):
    """full metrics for one plant (dict), one design dict, settling bound Ts -> dict"""
    pl = Plants(PL.th_arr([t]), dt, Ts=[Ts])
    d = np.array([[design["Kp"], design["Ki"], design["Kd"], design["Tf"]]])
    o = grade_pairs(pl, d, [0], [0], early=False, mfirst=False)[0]
    f = lambda v: (None if not np.isfinite(v) else round(float(v), 4))
    return {"success": bool(o[0] > 0.5), "overshoot": f(o[1]), "settling_time": f(o[2]),
            "settling_bound_Ts": float(Ts),
            "gain_margin_dB": f(o[3]), "phase_margin_deg": f(o[4]), "y_min": f(o[5]), "u_peak": f(o[6]),
            "meets": {"overshoot": bool(o[1] <= S["OS"]), "settling": bool(o[2] <= Ts + 1e-6),
                      "gain_margin": bool(o[3] >= S["GM_dB"]), "phase_margin": bool(o[4] >= S["PM_deg"])}}


def design_grid():
    """reference grid used for feasibility conditioning and as candidate set for s0 / posterior design"""
    Kps = np.logspace(math.log10(0.02), math.log10(50), 25)
    Tis = np.logspace(math.log10(0.3), math.log10(30), 15)
    Tds = [0.0] + list(np.logspace(math.log10(0.05), math.log10(5), 9))
    out = []
    for Kp in Kps:
        for Ti in Tis:
            for Td in Tds:
                for N in ([None] if Td == 0 else [5, 15]):
                    d = dict(Kp=PL.sig3(Kp), Ki=PL.sig3(Kp / Ti), Kd=PL.sig3(Kp * Td) if Td else 0.0,
                             Tf=PL.sig3(max(Td / N, 0.02)) if Td else 1.0)
                    if PL.design_ok(d):
                        out.append([d["Kp"], d["Ki"], d["Kd"], d["Tf"]])
    return np.array(out)
