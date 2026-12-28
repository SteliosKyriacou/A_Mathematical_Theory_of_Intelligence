"""Batched steady-state hydraulic solver (EPANET-equivalent Global Gradient Algorithm, Todini & Pilati 1988)
and the fixed benchmark network for the FLUIDS family.

Physics (SI units):
  * incompressible steady flow, demand-driven analysis;
  * pipe head loss  h = (8 f L / (g pi^2 D^5) + 8 K / (g pi^2 D^4)) Q|Q|      (Darcy-Weisbach + minor loss K)
    f: laminar 64/Re (Re <= 2000), Swamee-Jain (Re >= 4000), EPANET's Dunlop cubic interpolation in between;
    kinematic viscosity nu = 1.0219e-6 m^2/s (EPANET default, water ~20 C), g = 9.81 m/s^2;
  * pump: head gain  h_p = w * (omega^2 * A - B Q^2), Q >= 0 (check valve: the pump closes if it cannot
    deliver forward flow); A = 4/3 Hd, B = Hd / (3 Qd^2) (EPANET single-point curve), w = wear factor;
  * closed links: EPANET convention, h = 1e8 * Q.
Everything is vectorised over a leading batch axis (many worlds and/or designs solved at once).
"""
import numpy as np

G = 9.81
NU = 1.1e-5 * 0.3048 ** 2          # EPANET default kinematic viscosity (1.1e-5 ft^2/s) = 1.0219e-6 m^2/s
CLOSED_R = 1e8

# EPANET hydcoeffs.c constants (Swamee-Jain / Dunlop interpolation), with w = Q/(nu D) = Re*pi/4
A1 = 1000.0 * np.pi
A2 = 500.0 * np.pi
A8 = 5.74 * (np.pi / 4.0) ** 0.9
A9 = -2.0 / np.log(10.0)
AA = -1.5634601348517065795
AB = 5.74 / (4000.0 ** 0.9)
AC = AA * AB


def friction_factor(Q, D, eps):
    """Darcy friction factor f(Q) exactly as EPANET 2.2 (Swamee-Jain turbulent, Dunlop transitional, 64/Re)."""
    q = np.maximum(np.abs(Q), 1e-12)
    w = q / (NU * D)
    e = eps / D
    # turbulent
    y1 = A8 / w ** 0.9
    y2 = e / 3.7 + y1
    y3 = A9 * np.log(y2)
    f_t = 1.0 / (y3 * y3)
    # transitional (Dunlop cubic)
    y2b = e / 3.7 + AB
    y3b = A9 * np.log(y2b)
    fa = 1.0 / (y3b * y3b)
    fb = (2.0 + AC / (y2b * y3b)) * fa
    r = w / A2
    x1 = 7.0 * fa - fb
    x2 = 0.128 - 17.0 * fa + 2.5 * fb
    x3 = -0.128 + 13.0 * fa - 2.0 * fb
    x4 = 0.032 - 3.0 * fa + 0.5 * fb
    f_tr = x1 + r * (x2 + r * (x3 + r * x4))
    f_l = 16.0 * np.pi / w          # 64/Re
    return np.where(w >= A1, f_t, np.where(w > A2, f_tr, f_l))


def colebrook(Re, rel_eps, it=60):
    """Reference implicit Colebrook-White friction factor (for validation of Swamee-Jain)."""
    f = 0.25 / np.log10(rel_eps / 3.7 + 5.74 / Re ** 0.9) ** 2
    for _ in range(it):
        f = (-2.0 * np.log10(rel_eps / 3.7 + 2.51 / (Re * np.sqrt(f)))) ** -2
    return f


def solve(net, par, tol=1e-7, maxit=200, return_iters=False):
    """Solve a batch of networks sharing the topology `net`.

    net: dict with  B (n_all x m incidence: +1 at to-node, -1 at from-node), n_u (# unknown-head junctions, the
         first n_u rows of B), L (m,) lengths, is_pump (m,) bool, pump fields A, B (scalars).
    par: dict of batched arrays (S = batch):
         D (S,m) diameter [m], eps (S,m) roughness [m], K (S,m) minor-loss coeff, open (S,m) bool,
         omega (S,) pump speed, wear (S,) pump wear factor, d (S,n_u) demands [m^3/s], Hf (S,n_f) fixed heads.
    returns dict: H (S,n_u) junction heads, Q (S,m) link flows, conv (S,) bool, pump_on (S,) bool
    """
    Bm = net["B"].astype(float)
    nu_ = net["n_u"]
    Bu, Bf = Bm[:nu_], Bm[nu_:]
    L = net["L"]
    isp = net["is_pump"]
    D, eps, K, opn = par["D"], par["eps"], par["K"], par["open"].copy()
    S, m = D.shape
    omega = par["omega"]
    wear = par["wear"]
    d = par["d"]
    Hf = par["Hf"]
    A_p, B_p = net["pump_A"], net["pump_B"]
    pump_idx = np.where(isp)[0]
    # pump with omega==0 is closed
    for j in pump_idx:
        opn[:, j] &= omega > 0
    nf = Bf.shape[0]
    Kuu = np.einsum("ik,jk->kij", Bu, Bu).reshape(m, -1)
    Kuf = np.einsum("ik,jk->kij", Bu, Bf).reshape(m, -1)
    area = np.pi * D ** 2 / 4.0
    rL = np.where(isp, 0.0, 8.0 * L / (G * np.pi ** 2 * D ** 5))    # times f
    rK = np.where(isp, 0.0, 8.0 * K / (G * np.pi ** 2 * D ** 4))
    Q = np.where(isp, np.maximum(d.sum(1), 1e-3)[:, None], 0.5 * area)   # initial guess
    Q = np.where(opn, Q, 0.0)
    conv = np.zeros(S, bool)
    H = np.zeros((S, nu_))
    it_used = np.zeros(S, int)
    for status_round in range(4):
        active = ~conv
        for it in range(maxit):
            f = friction_factor(Q, D, eps)
            aQ = np.abs(Q)
            # pipes: h = (rL f + rK) Q|Q|, grad ~ 2 (rL f + rK)|Q| (+ df/dQ term omitted; quasi-Newton)
            rr = rL * f + rK
            hl = rr * Q * aQ
            hg = 2.0 * rr * aQ
            # laminar: h = rL*f*Q^2 with f ~ 1/Q -> linear; gradient rL*f*|Q| suffices
            hg = np.maximum(hg, 1e-7)
            # pumps: headloss = -w (omega^2 A - B Q^2)
            if len(pump_idx):
                om = omega[:, None]
                wr = wear[:, None]
                qp = np.maximum(Q[:, pump_idx], 0.0)
                hl[:, pump_idx] = -wr * (om ** 2 * A_p - B_p * qp ** 2)
                hg[:, pump_idx] = np.maximum(2.0 * wr * B_p * qp, 1e-7)
            hl = np.where(opn, hl, CLOSED_R * Q)
            hg = np.where(opn, hg, CLOSED_R)
            p = 1.0 / hg
            y = p * hl
            Muu = (p @ Kuu).reshape(S, nu_, nu_)
            Muf = (p @ Kuf).reshape(S, nu_, nf)
            rhs = (Q - y) @ Bu.T - d - np.matmul(Muf, Hf[..., None])[..., 0]
            Hu = np.linalg.solve(Muu, rhs[..., None])[..., 0]
            Hall = np.concatenate([Hu, Hf], 1)
            dH = Hall @ Bm    # = H_to - H_from
            Qn = Q - y - p * dH
            dq = np.abs(Qn - Q).sum(1) / np.maximum(np.abs(Qn).sum(1), 1e-12)
            Q = np.where(active[:, None], Qn, Q)
            H = np.where(active[:, None], Hu, H)
            it_used += active
            done = dq < tol
            conv |= active & done
            active &= ~done
            if not active.any():
                break
        # pump status check (check valve): close pumps with reverse flow or insufficient shut-off head
        changed = np.zeros(S, bool)
        for j in pump_idx:
            a = np.where(Bm[:, j] < 0)[0][0]
            b = np.where(Bm[:, j] > 0)[0][0]
            Hall = np.concatenate([H, Hf], 1)
            lift = Hall[:, b] - Hall[:, a]
            shut = wear * omega ** 2 * A_p
            bad = opn[:, j] & ((Q[:, j] < -1e-9) | (lift > shut + 1e-9))
            opn[bad, j] = False
            Q[bad, j] = 0.0
            changed |= bad
        if not changed.any():
            break
        conv &= ~changed
    out = {"H": H, "Q": Q, "conv": conv, "pump_on": opn[:, pump_idx].all(1) if len(pump_idx) else np.ones(S, bool)}
    if return_iters:
        out["iters"] = it_used
    return out
