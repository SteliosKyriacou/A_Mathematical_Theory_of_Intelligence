"""Off-body flow field of an XFOIL viscous solution (P2e 'airfoil_field'): reconstruction, BL profiles, figures.

OFF-BODY FIELD (documented approximation).  XFOIL's viscous solution is an inviscid panel solution coupled to the
boundary layer through wall transpiration (displacement-thickness correction).  We rebuild the velocity field
outside the boundary layer from XFOIL's own output:
  * a vortex sheet on the foil surface of strength gamma(s) = surface edge velocity Ue(s) (the panel solution has
    zero velocity inside the body, so the tangential velocity just outside the sheet equals gamma);
  * a source sheet on the foil and the wake of strength m(s) = d(Ue delta*)/ds (XFOIL's transpiration sources);
  * freestream (cos a, sin a).
Constant-strength straight panels between consecutive DUMP nodes; exact 2-D panel integrals.  Pressure
Cp = 1 - |V|^2 (incompressible water flow).  Inside the boundary layer / wake (distance < delta_99 estimated by
Green's correlation delta_99 = theta (3.15 + 1.72/(H - 1)) + delta*) the inviscid field is not physical and is
replaced by the BL profile model (below) in the velocity-magnitude image and masked in the pressure image.
Check (selfcheck()): reconstructed Cp at points 0.5 % c outside the displacement surface vs XFOIL's surface Cp.
BL PROFILES: u/Ue from a power law u/Ue = (y/delta)^(1/n) with n = 2/(H - 1) (H = (n+2)/n) for turbulent stations
  and the Pohlhausen-type quartic family matched to H for laminar ones -- a visual aid; the numeric return gives
  delta*, theta, H, Cf, Ue themselves.
"""
import numpy as np

TWO_PI = 2 * np.pi


def panel_velocity(px, py, x1, y1, x2, y2, gam, sig):
    """Velocity at points (px, py) (arrays, shape P) induced by straight panels (x1,y1)->(x2,y2) (shape N) carrying
    constant vortex strength gam (positive = counter-clockwise circulation) and source strength sig."""
    dx, dy = x2 - x1, y2 - y1
    L = np.hypot(dx, dy) + 1e-30
    tx, ty = dx / L, dy / L
    nx, ny = -ty, tx
    rx1 = px[:, None] - x1[None, :]
    ry1 = py[:, None] - y1[None, :]
    xi = rx1 * tx + ry1 * ty
    eta = rx1 * nx + ry1 * ny
    r1sq = xi ** 2 + eta ** 2 + 1e-24
    r2sq = (xi - L) ** 2 + eta ** 2 + 1e-24
    lnr = 0.5 * np.log(r1sq / r2sq)
    dth = np.arctan2(eta, xi - L) - np.arctan2(eta, xi)
    # source panel: u_xi = sig/(2pi) ln(r1/r2), u_eta = sig/(2pi) dtheta
    # vortex panel (counter-clockwise gam): u_xi = gam/(2pi) dtheta, u_eta = -gam/(2pi) ln(r1/r2)... with the
    # orientation fixed by selfcheck (zero interior velocity)
    uxi = (sig * lnr + gam * dth) / TWO_PI
    ueta = (sig * dth - gam * lnr) / TWO_PI
    u = (uxi * tx[None, :] + ueta * nx[None, :]).sum(1)
    v = (uxi * ty[None, :] + ueta * ny[None, :]).sum(1)
    return u, v


class Field:
    """Velocity field model built from an XFOIL fields evaluation r (xf2.evaluate(..., fields=True)) at incidence a."""

    def __init__(self, r, a_deg, sign=1.0):
        bl, wk = r["bl"], r["wake"]
        self.a = np.radians(a_deg)
        self.x, self.y = bl[:, 1], bl[:, 2]
        ue = bl[:, 3]
        self.ue, self.ds, self.th, self.cf, self.H = ue, bl[:, 4], bl[:, 5], bl[:, 6], bl[:, 7]
        # foil panels: node i -> i+1 (upper TE -> LE -> lower TE), closed by the TE gap
        x1, y1, x2, y2 = self.x[:-1], self.y[:-1], self.x[1:], self.y[1:]
        g = 0.5 * (ue[:-1] + ue[1:])
        mds = ue * self.ds
        sarc = np.r_[0, np.cumsum(np.hypot(np.diff(self.x), np.diff(self.y)))]
        m = np.diff(mds) / np.maximum(np.diff(sarc), 1e-9)
        # wake panels (sources only)
        if len(wk) > 1:
            wx, wy, wue, wds = wk[:, 1], wk[:, 2], wk[:, 3], wk[:, 4]
            ws = np.r_[0, np.cumsum(np.hypot(np.diff(wx), np.diff(wy)))]
            wm = np.diff(wue * wds) / np.maximum(np.diff(ws), 1e-9)
            x1, y1 = np.r_[x1, wx[:-1]], np.r_[y1, wy[:-1]]
            x2, y2 = np.r_[x2, wx[1:]], np.r_[y2, wy[1:]]
            g = np.r_[g, np.zeros(len(wm))]
            m = np.r_[m, wm]
            self.wx, self.wy, self.wds, self.wth = wx, wy, wds, wk[:, 5]
        else:
            self.wx = self.wy = self.wds = self.wth = np.zeros(0)
        self.p = (x1, y1, x2, y2, sign * g, m)

    def velocity(self, X, Y):
        X, Y = np.asarray(X, float).ravel(), np.asarray(Y, float).ravel()
        U = np.full(X.shape, np.cos(self.a))
        V = np.full(X.shape, np.sin(self.a))
        for k in range(0, len(X), 4000):
            u, v = panel_velocity(X[k:k + 4000], Y[k:k + 4000], *self.p)
            U[k:k + 4000] += u
            V[k:k + 4000] += v
        return U, V

    def inside(self, X, Y):
        from matplotlib.path import Path
        poly = Path(np.c_[self.x, self.y])
        return poly.contains_points(np.c_[np.ravel(X), np.ravel(Y)]).reshape(np.shape(X))

    def d99(self):
        Hm = np.maximum(self.H, 1.05)
        return self.th * (3.15 + 1.72 / (Hm - 1)) + self.ds

    def bl_mask(self, X, Y):
        """Points within delta_99 of the foil surface or within the wake's thickness."""
        P = np.c_[np.ravel(X), np.ravel(Y)]
        d = self.d99()
        out = np.zeros(len(P), bool)
        for k in range(0, len(P), 3000):
            dd = np.hypot(P[k:k + 3000, 0:1] - self.x[None], P[k:k + 3000, 1:2] - self.y[None])
            out[k:k + 3000] = (dd < d[None] * 1.0).any(1)
        if len(self.wx):
            wd99 = self.wth * 4.0 + self.wds
            for k in range(0, len(P), 3000):
                dd = np.hypot(P[k:k + 3000, 0:1] - self.wx[None], P[k:k + 3000, 1:2] - self.wy[None])
                out[k:k + 3000] |= (dd < wd99[None]).any(1)
        return out.reshape(np.shape(X))

    def grid(self, nx=241, ny=121, box=(-0.25, 1.45, -0.42, 0.42)):
        xs, ys = np.linspace(box[0], box[1], nx), np.linspace(box[2], box[3], ny)
        X, Y = np.meshgrid(xs, ys)
        U, V = self.velocity(X, Y)
        U, V = U.reshape(X.shape), V.reshape(X.shape)
        ins = self.inside(X, Y)
        U[ins], V[ins] = np.nan, np.nan
        cp = 1 - (U ** 2 + V ** 2)
        return xs, ys, U, V, cp, ins


def selfcheck(r, a_deg):
    """Reconstructed Cp 0.5 % c outside the displacement surface vs XFOIL surface Cp; interior speed.  Chooses the
    vortex-sheet sign with the smaller interior velocity."""
    best = None
    for sg in (1.0, -1.0):
        f = Field(r, a_deg, sg)
        # interior: points along the camber line
        xi = np.linspace(0.1, 0.8, 15)
        yu = np.interp(xi, f.x[np.argmin(f.x)::-1], f.y[np.argmin(f.x)::-1])
        yl = np.interp(xi, f.x[np.argmin(f.x):], f.y[np.argmin(f.x):])
        U, V = f.velocity(xi, 0.5 * (yu + yl))
        q_in = float(np.sqrt(U ** 2 + V ** 2).mean())
        if best is None or q_in < best[1]:
            best = (sg, q_in, f)
    sg, q_in, f = best
    # normals and offset points
    x, y = f.x, f.y
    tx, ty = np.gradient(x), np.gradient(y)
    L = np.hypot(tx, ty) + 1e-12
    nx, ny = ty / L, -tx / L          # outward for clockwise ordering (upper TE -> LE -> lower TE)
    off = f.ds + 0.005
    sel = (x > 0.05) & (x < 0.9)
    U, V = f.velocity(x[sel] + nx[sel] * off[sel], y[sel] + ny[sel] * off[sel])
    cp_rec = 1 - (U ** 2 + V ** 2)
    cp_x = 1 - f.ue[sel] ** 2
    return {"sign": sg, "interior_speed": q_in, "cp_rms_err": float(np.sqrt(np.mean((cp_rec - cp_x) ** 2))),
            "cp_max_err": float(np.abs(cp_rec - cp_x).max())}


def bl_profile(H, eta):
    """u/Ue at eta = y/delta (0..1) for shape factor H (visual model; see module doc)."""
    H = float(np.clip(H, 1.15, 4.0))
    if H < 2.0:     # turbulent-like power law
        n = 2.0 / (H - 1.0)
        return np.clip(eta, 0, 1) ** (1.0 / n)
    # laminar: Pohlhausen quartic with pressure-gradient parameter Lambda matched to H (approximate inverse)
    lam = np.clip(12 * (2.55 - H), -12, 12)
    e = np.clip(eta, 0, 1)
    return (2 * e - 2 * e ** 3 + e ** 4) + lam / 6 * e * (1 - e) ** 3
