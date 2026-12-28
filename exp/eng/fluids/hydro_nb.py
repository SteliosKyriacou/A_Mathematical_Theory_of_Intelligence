"""Numba-compiled per-world version of hydro.solve (same algorithm, same EPANET friction model).

hydro.solve (vectorised numpy) is the readable reference; this kernel is used for the heavy computations
(prior enumeration, robust design optimisation, posteriors).  validate.py checks both against EPANET 2.2.
"""
import numpy as np
from numba import njit, prange

from hydro import A1, A2, A8, A9, AB, AC, CLOSED_R, G, NU


@njit(cache=True, fastmath=False)
def _fric(q, D, eps):
    q = max(abs(q), 1e-12)
    w = q / (NU * D)
    e = eps / D
    if w >= A1:
        y1 = A8 / w ** 0.9
        y2 = e / 3.7 + y1
        y3 = A9 * np.log(y2)
        return 1.0 / (y3 * y3)
    if w > A2:
        y2 = e / 3.7 + AB
        y3 = A9 * np.log(y2)
        fa = 1.0 / (y3 * y3)
        fb = (2.0 + AC / (y2 * y3)) * fa
        r = w / A2
        x1 = 7.0 * fa - fb
        x2 = 0.128 - 17.0 * fa + 2.5 * fb
        x3 = -0.128 + 13.0 * fa - 2.0 * fb
        x4 = 0.032 - 3.0 * fa + 0.5 * fb
        return x1 + r * (x2 + r * (x3 + r * x4))
    return 16.0 * np.pi / w


@njit(cache=True)
def _solve_one(fr, to, L, isp, nu_, D, eps, K, opn, omega, wear, d, Hf, A_p, B_p, tol, maxit, H, Q, warm=False):
    m = len(fr)
    rL = np.zeros(m)
    rK = np.zeros(m)
    op = opn.copy()
    tot = 0.0
    for i in range(nu_):
        tot += d[i]
    for k in range(m):
        if isp[k]:
            if omega <= 0.0:
                op[k] = False
            if not warm or Q[k] <= 0.0:
                Q[k] = max(tot, 1e-3)
        else:
            rL[k] = 8.0 * L[k] / (G * np.pi ** 2 * D[k] ** 5)
            rK[k] = 8.0 * K[k] / (G * np.pi ** 2 * D[k] ** 4)
            if not warm:
                Q[k] = 0.5 * np.pi * D[k] ** 2 / 4.0
        if not op[k]:
            Q[k] = 0.0
    Mx = np.zeros((nu_, nu_))
    rhs = np.zeros(nu_)
    p = np.zeros(m)
    y = np.zeros(m)
    conv = False
    for status_round in range(4):
        conv = False
        for it in range(maxit):
            for i in range(nu_):
                rhs[i] = -d[i]
                for j in range(nu_):
                    Mx[i, j] = 0.0
            for k in range(m):
                if not op[k]:
                    hl = CLOSED_R * Q[k]
                    hg = CLOSED_R
                elif isp[k]:
                    qp = max(Q[k], 0.0)
                    hl = -wear * (omega * omega * A_p - B_p * qp * qp)
                    hg = max(2.0 * wear * B_p * qp, 1e-7)
                else:
                    aq = abs(Q[k])
                    rr = rL[k] * _fric(Q[k], D[k], eps[k]) + rK[k]
                    hl = rr * Q[k] * aq
                    hg = max(2.0 * rr * aq, 1e-7)
                pk = 1.0 / hg
                p[k] = pk
                y[k] = pk * hl
                a = fr[k]
                b = to[k]
                qy = Q[k] - y[k]
                if b < nu_:
                    rhs[b] += qy
                    Mx[b, b] += pk
                    if a >= nu_:
                        rhs[b] += pk * Hf[a - nu_]
                if a < nu_:
                    rhs[a] -= qy
                    Mx[a, a] += pk
                    if b >= nu_:
                        rhs[a] += pk * Hf[b - nu_]
                if a < nu_ and b < nu_:
                    Mx[a, b] -= pk
                    Mx[b, a] -= pk
            # Cholesky solve (Mx is SPD: weighted graph Laplacian grounded at fixed-head nodes)
            for j in range(nu_):
                s = Mx[j, j]
                for kk in range(j):
                    s -= Mx[j, kk] * Mx[j, kk]
                s = np.sqrt(s)
                Mx[j, j] = s
                for i in range(j + 1, nu_):
                    t = Mx[i, j]
                    for kk in range(j):
                        t -= Mx[i, kk] * Mx[j, kk]
                    Mx[i, j] = t / s
            for i in range(nu_):
                t = rhs[i]
                for kk in range(i):
                    t -= Mx[i, kk] * H[kk]
                H[i] = t / Mx[i, i]
            for i in range(nu_ - 1, -1, -1):
                t = H[i]
                for kk in range(i + 1, nu_):
                    t -= Mx[kk, i] * H[kk]
                H[i] = t / Mx[i, i]
            num = 0.0
            den = 0.0
            for k in range(m):
                ha = H[fr[k]] if fr[k] < nu_ else Hf[fr[k] - nu_]
                hb = H[to[k]] if to[k] < nu_ else Hf[to[k] - nu_]
                qn = Q[k] - y[k] - p[k] * (hb - ha)
                num += abs(qn - Q[k])
                den += abs(qn)
                Q[k] = qn
            if num / max(den, 1e-12) < tol:
                conv = True
                break
        changed = False
        for k in range(m):
            if isp[k] and op[k]:
                ha = H[fr[k]] if fr[k] < nu_ else Hf[fr[k] - nu_]
                hb = H[to[k]] if to[k] < nu_ else Hf[to[k] - nu_]
                if Q[k] < -1e-9 or (hb - ha) > wear * omega * omega * A_p + 1e-9:
                    op[k] = False
                    Q[k] = 0.0
                    changed = True
        if not changed:
            break
    pump_on = True
    for k in range(m):
        if isp[k] and not op[k]:
            pump_on = False
    return conv, pump_on


@njit(parallel=True, cache=True)
def _solve_batch(fr, to, L, isp, nu_, D, eps, K, opn, omega, wear, d, Hf, A_p, B_p, tol, maxit):
    S, m = D.shape
    H = np.zeros((S, nu_))
    Q = np.zeros((S, m))
    conv = np.zeros(S, np.bool_)
    pon = np.zeros(S, np.bool_)
    for s in prange(S):
        c, po = _solve_one(fr, to, L, isp, nu_, D[s], eps[s], K[s], opn[s], omega[s], wear[s], d[s], Hf[s],
                           A_p, B_p, tol, maxit, H[s], Q[s])
        conv[s] = c
        pon[s] = po
    return H, Q, conv, pon


@njit(parallel=True, cache=True)
def _grid_batch(fr, to, L, isp, nu_, D, eps, K, wear, d, Hf, A_p, B_p, speeds, tcvK, tcv_link, elev,
                pmin_req, pmax_req, qmin, qmax, tol, maxit):
    """For every item s (a world with a design's pipes applied) and every (speed, tcv) grid point: success flag
    of the pressure-window + tank-flow criteria.  Warm-starts along the grid (serpentine order)."""
    S, m = D.shape
    ns = len(speeds)
    nt = len(tcvK)
    ok = np.zeros((S, ns, nt), np.bool_)
    for s in prange(S):
        H = np.zeros(nu_)
        Q = np.zeros(m)
        Kc = K[s].copy()
        opn = np.ones(m, np.bool_)
        first = True
        for i in range(ns):
            for jj in range(nt):
                j = jj if i % 2 == 0 else nt - 1 - jj
                Kc[tcv_link] = K[s, tcv_link] + tcvK[j]
                c, po = _solve_one(fr, to, L, isp, nu_, D[s], eps[s], Kc, opn, speeds[i], wear[s], d[s], Hf[s],
                                   A_p, B_p, tol, maxit, H, Q, not first)
                first = False
                good = c
                for n in range(nu_):
                    p = H[n] - elev[n]
                    if p < pmin_req or p > pmax_req:
                        good = False
                qt = Q[tcv_link]
                if qt < qmin or qt > qmax:
                    good = False
                ok[s, i, j] = good
    return ok


def solve_grid(net, par, speeds, tcvK, tcv_link, elev, crit, tol=1e-7, maxit=200):
    key = id(net)
    if key not in _TOPO:
        _TOPO[key] = topo(net)
    fr, to = _TOPO[key]
    f64 = lambda a: np.ascontiguousarray(a, dtype=np.float64)  # noqa: E731
    return _grid_batch(fr, to, f64(net["L"]), np.ascontiguousarray(net["is_pump"]), int(net["n_u"]),
                       f64(par["D"]), f64(par["eps"]), f64(par["K"]), f64(par["wear"]), f64(par["d"]),
                       f64(par["Hf"]), float(net["pump_A"]), float(net["pump_B"]), f64(speeds), f64(tcvK),
                       int(tcv_link), f64(elev), float(crit[0]), float(crit[1]), float(crit[2]), float(crit[3]),
                       tol, maxit)


def topo(net):
    B = net["B"]
    fr = np.array([np.where(B[:, k] < 0)[0][0] for k in range(B.shape[1])], np.int64)
    to = np.array([np.where(B[:, k] > 0)[0][0] for k in range(B.shape[1])], np.int64)
    return fr, to


_TOPO = {}


def solve(net, par, tol=1e-7, maxit=200):
    key = id(net)
    if key not in _TOPO:
        _TOPO[key] = topo(net)
    fr, to = _TOPO[key]
    f64 = lambda a: np.ascontiguousarray(a, dtype=np.float64)  # noqa: E731
    H, Q, conv, pon = _solve_batch(fr, to, f64(net["L"]), np.ascontiguousarray(net["is_pump"]), int(net["n_u"]),
                                   f64(par["D"]), f64(par["eps"]), f64(par["K"]),
                                   np.ascontiguousarray(par["open"], dtype=np.bool_), f64(par["omega"]),
                                   f64(par["wear"]), f64(par["d"]), f64(par["Hf"]),
                                   float(net["pump_A"]), float(net["pump_B"]), tol, maxit)
    return {"H": H, "Q": Q, "conv": conv, "pump_on": pon}
