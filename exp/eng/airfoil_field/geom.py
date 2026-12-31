"""90-coefficient B-spline airfoil geometry of the P2e family ('airfoil_field').

DESIGN VECTOR: 90 shape coefficients + angle of attack alpha (deg); chord = 1.
  c1..c45   camber-line B-spline coefficients.  z_c(x) = sum_{j=0}^{46} c_j N_j(x), cubic clamped B-spline in x on
            uniform knots (44 intervals of width 1/44), c_0 = c_46 = 0 fixed (z_c(0) = z_c(1) = 0).  Basis function j
            peaks near x = Greville abscissa g_j = (k_{j+1}+k_{j+2}+k_{j+3})/3, so c_j is (approximately, to within the
            smoothing of a cubic spline) the camber height at x = g_j: the coefficients ARE a smoothed camber polygon.
  t1..t45   thickness-shape B-spline coefficients.  With s = sqrt(x):
                y_t(x) = s (1 - s^2) S(s),   S(s) = sum_{j=0}^{44} t_{j+1} M_j(s),
            M_j a cubic clamped B-spline in s on uniform knots (42 intervals of width 1/42; i.e. clustered towards
            the leading edge in x).  Near the nose y_t = t1 sqrt(x) + O(x): a ROUND leading edge of radius
            r_le = t1^2 / 2 (curvature continuous through the LE); at the trailing edge y_t = 0 (sharp TE) with
            half wedge angle atan(t45).  t_j >= 0 gives y_t >= 0 (convex hull).  This is a CST-type class/shape
            split (Kulfan) with a B-spline instead of a Bernstein shape function.
  Surfaces (vertical superposition): upper (x, z_c + y_t), lower (x, z_c - y_t).

WHY B-SPLINES (conditioning): a degree-44 Bernstein (Bezier / CST) basis with 45 coefficients has a collocation
  condition number ~1e13 (cond_report() below): coefficient changes of O(1) move the surface by O(1e-13) in some
  directions, so the coefficients are not identifiable and optimisers / agents fight round-off.  The cubic
  B-spline basis is uniformly well conditioned (collocation condition number < 10 for any number of coefficients,
  de Boor's bound depends only on the degree) and local: coefficient j moves the surface only on 4 knot
  intervals.

SMOOTHNESS (validity constraints; XFOIL's panel/BL solution needs a smooth surface):
  * second differences of the coefficient sequences are capped:
      max_j |c_{j-1} - 2 c_j + c_{j+1}| <= D2C (incl. the fixed end values 0),
      max_j |t_{j-1} - 2 t_j + t_{j+1}| <= D2T;
    (a cubic B-spline's second derivative is the piecewise-linear interpolant of Delta^2 coef / h^2, so this is a
    cap on surface curvature variation; an alternating +-a coefficient pattern needs 4a <= cap: bumps of at most
    D2C/4 chord in camber).
  * |z_c| <= 0.1; t_max = max 2 y_t in [0.06, 0.22]; y_t unimodal (one interior maximum); r_le >= 0.002;
  * bounds: c_j in [-0.06, 0.14], t_j in [0.03, 0.60].
  Invalid designs are rejected (never simulated, never counted).

CANONICAL COORDINATES for XFOIL: N_SIDE + 1 = 161 cosine-spaced stations per surface,
  x_k = (1 - cos(pi k / 160)) / 2, written upper TE -> LE -> lower TE (Selig order, 321 points, 8 decimals);
  XFOIL repanels (PPAR N 160 by default; see xf2.py).
"""
import math
import os

import numpy as np
from scipy.interpolate import BSpline

NC = 45
NT = 45
N_SHAPE = NC + NT
C_KEYS = [f"c{i}" for i in range(1, NC + 1)]
T_KEYS = [f"t{i}" for i in range(1, NT + 1)]
SHAPE_KEYS = C_KEYS + T_KEYS
KEYS = SHAPE_KEYS + ["alpha"]
DEG = 3
C_BOUNDS = (-0.06, 0.14)
T_BOUNDS = (0.03, 0.60)
ALPHA_BOUNDS = (-2.0, 10.0)
D2C = 0.0025
D2T = 0.025
T_RANGE = (0.06, 0.22)
R_LE_FLOOR = 0.002
N_SIDE = 160


def _knots(nbasis, deg=DEG):
    nint = nbasis - deg          # number of intervals
    inner = np.linspace(0.0, 1.0, nint + 1)
    return np.r_[[0.0] * deg, inner, [1.0] * deg]


KC = _knots(NC + 2)      # camber: 47 basis functions (ends fixed to 0)
KT = _knots(NT)          # thickness shape: 45 basis functions
GREV_C = np.array([KC[j + 1:j + DEG + 1].mean() for j in range(NC + 2)])
GREV_T = np.array([KT[j + 1:j + DEG + 1].mean() for j in range(NT)])   # in s; x = s^2


def basis(knots, nb, u):
    u = np.clip(np.asarray(u, float), 0.0, 1.0)
    B = BSpline.design_matrix(u, knots, DEG).toarray()
    assert B.shape[1] == nb
    return B


def stations(n_side=N_SIDE):
    k = np.arange(n_side + 1)
    return 0.5 * (1 - np.cos(np.pi * k / n_side))


_X = stations()
_BC = basis(KC, NC + 2, _X)
_BT = basis(KT, NT, np.sqrt(_X))
_FINE_S = np.linspace(0, 1, 2001)
_FINE_X = _FINE_S ** 2
_BC_F = basis(KC, NC + 2, _FINE_X)
_BT_F = basis(KT, NT, _FINE_S)


def split(v):
    v = np.asarray(v, float)
    return np.r_[0.0, v[:NC], 0.0], v[NC:NC + NT]


def camber(v, x):
    c, _ = split(v)
    return basis(KC, NC + 2, x) @ c


def half_thickness(v, x):
    _, t = split(v)
    s = np.sqrt(np.clip(x, 0, 1))
    return s * (1 - s * s) * (basis(KT, NT, s) @ t)


def surfaces(v, x=None):
    if x is None:
        x, zc, yt = _X, _BC @ split(v)[0], None
        s = np.sqrt(x)
        yt = s * (1 - s * s) * (_BT @ split(v)[1])
    else:
        zc, yt = camber(v, x), half_thickness(v, x)
    return x, zc + yt, zc - yt


def coords(v):
    x, yu, yl = surfaces(v)
    up = np.stack([x[::-1], yu[::-1]], axis=1)
    lo = np.stack([x[1:], yl[1:]], axis=1)
    return np.vstack([up, lo])


def write_dat(v, path, name="P2E"):
    c = coords(v)
    with open(path, "w") as f:
        f.write(name + "\n")
        for xx, yy in c:
            f.write(f"{xx:.8f} {yy:.8f}\n")


def props(v):
    c, t = split(v)
    s, x = _FINE_S, _FINE_X
    yt = s * (1 - s * s) * (_BT_F @ t)
    zc = _BC_F @ c
    i = int(np.argmax(yt))
    j = int(np.argmax(np.abs(zc)))
    d = np.diff(yt)
    nmax = int(np.sum((d[:-1] > 0) & (d[1:] <= 0)))
    return {"t_max": float(2 * yt[i]), "x_tmax": float(x[i]), "camber_max": float(zc[j]),
            "x_camber_max": float(x[j]), "r_le": float(t[0] ** 2 / 2), "te_wedge_deg": float(2 * math.degrees(math.atan(t[-1]))),
            "n_thickness_maxima": nmax, "min_half_thickness_interior": float(yt[1:-1].min()),
            "d2c_max": float(np.abs(np.diff(c, 2)).max()), "d2t_max": float(np.abs(np.diff(t, 2)).max()),
            "area": float(np.trapezoid(2 * yt, x))}


def validate(v):
    v = np.asarray(v, float)
    if v.shape != (N_SHAPE,) or not np.all(np.isfinite(v)):
        raise ValueError(f"need {N_SHAPE} finite shape coefficients")
    if v[:NC].min() < C_BOUNDS[0] - 1e-12 or v[:NC].max() > C_BOUNDS[1] + 1e-12:
        raise ValueError(f"camber coefficients must lie in [{C_BOUNDS[0]}, {C_BOUNDS[1]}]")
    if v[NC:].min() < T_BOUNDS[0] - 1e-12 or v[NC:].max() > T_BOUNDS[1] + 1e-12:
        raise ValueError(f"thickness coefficients must lie in [{T_BOUNDS[0]}, {T_BOUNDS[1]}]")
    q = props(v)
    if q["d2c_max"] > D2C + 1e-12:
        bad = int(np.argmax(np.abs(np.diff(split(v)[0], 2)))) + 1
        raise ValueError(f"camber not smooth: |c_(j-1) - 2c_j + c_(j+1)| = {q['d2c_max']:.5f} > {D2C} (at j = {bad})")
    if q["d2t_max"] > D2T + 1e-12:
        bad = int(np.argmax(np.abs(np.diff(split(v)[1], 2)))) + 2
        raise ValueError(f"thickness not smooth: |t_(j-1) - 2t_j + t_(j+1)| = {q['d2t_max']:.5f} > {D2T} (at j = {bad})")
    if abs(q["camber_max"]) > 0.1:
        raise ValueError("camber exceeds 10% chord")
    if not (T_RANGE[0] <= q["t_max"] <= T_RANGE[1]):
        raise ValueError(f"maximum thickness {q['t_max']:.4f} outside [{T_RANGE[0]}, {T_RANGE[1]}]")
    if q["n_thickness_maxima"] != 1:
        raise ValueError("thickness distribution must have exactly one interior maximum (no bumps)")
    if q["r_le"] < R_LE_FLOOR:
        raise ValueError(f"leading-edge radius t1^2/2 = {q['r_le']:.5f} < {R_LE_FLOOR}")
    return q


def is_valid(v):
    try:
        validate(v)
        return True
    except ValueError:
        return False


def parse(d, need_alpha=True):
    """JSON design -> (v (90,), alpha).  Accepts {"camber": [45], "thickness": [45], "alpha"} or {"c1"...,"t45"}."""
    if not isinstance(d, dict):
        raise ValueError("design must be a JSON object")
    if "camber" in d or "thickness" in d:
        cc, tt = d.get("camber"), d.get("thickness")
        if not (isinstance(cc, list) and isinstance(tt, list) and len(cc) == NC and len(tt) == NT):
            raise ValueError(f"'camber' and 'thickness' must be lists of {NC} and {NT} numbers")
        vals = cc + tt
    else:
        miss = [k for k in SHAPE_KEYS if k not in d]
        if miss:
            raise ValueError(f"missing fields {miss[:4]}...; send 'camber' (45 numbers) and 'thickness' (45 numbers)")
        vals = [d[k] for k in SHAPE_KEYS]
    for x in vals:
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(float(x)):
            raise ValueError("all coefficients must be finite numbers")
    v = np.array(vals, float)
    a = None
    if need_alpha:
        a = d.get("alpha")
        if isinstance(a, bool) or not isinstance(a, (int, float)) or not math.isfinite(float(a)):
            raise ValueError("alpha must be a finite number")
        a = float(a)
        if not (ALPHA_BOUNDS[0] - 1e-12 <= a <= ALPHA_BOUNDS[1] + 1e-12):
            raise ValueError(f"alpha = {a:g} outside [{ALPHA_BOUNDS[0]}, {ALPHA_BOUNDS[1]}]")
    validate(v)
    return v, a


def to_json(v, alpha=None):
    v = np.asarray(v, float)
    d = {"camber": [round(float(x), 6) for x in v[:NC]], "thickness": [round(float(x), 6) for x in v[NC:]]}
    if alpha is not None:
        d["alpha"] = round(float(alpha), 4)
    return d


def shape_key(v):
    return ",".join(f"{x:.6f}" for x in np.asarray(v, float))


# ------------------------------------------------------------------ fits of analytic sections
def naca4(code, x):
    m, p, t = int(code[0]) / 100, int(code[1]) / 10, int(code[2:]) / 100
    if m > 0:
        zc = np.where(x < p, m / p ** 2 * (2 * p * x - x ** 2), m / (1 - p) ** 2 * (1 - 2 * p + 2 * p * x - x ** 2))
    else:
        zc = 0 * x
    yt = 5 * t * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4)
    return zc, yt


def fit(zc_fun, yt_fun, smooth=1e-4, s_min=0.0):
    """Least-squares fit of the 90 coefficients to target camber z_c(x) and half thickness y_t(x) (both closed at the
    TE), with a small second-difference penalty (smoothness).  Returns v (90,)."""
    s = np.linspace(0, 1, 400)[1:-1]
    s = s[s >= s_min]
    x = s * s
    A = basis(KC, NC + 2, x)[:, 1:-1]
    D = np.diff(np.eye(NC + 2), 2, axis=0)[:, 1:-1]
    c = np.linalg.lstsq(np.vstack([A, math.sqrt(smooth) * D]), np.r_[zc_fun(x), np.zeros(len(D))], rcond=None)[0]
    w = s * (1 - s * s)
    B = basis(KT, NT, s) * w[:, None]
    Dt = np.diff(np.eye(NT), 2, axis=0)
    t = np.linalg.lstsq(np.vstack([B, math.sqrt(smooth) * Dt]), np.r_[yt_fun(x), np.zeros(len(Dt))], rcond=None)[0]
    return np.r_[np.clip(c, *C_BOUNDS), np.clip(t, *T_BOUNDS)]


def fit_naca4(code):
    def zc(x):
        return naca4(code, x)[0]

    def yt(x):
        y = naca4(code, x)[1]
        return y - x * naca4(code, np.ones(1))[1][0]     # close the TE linearly
    return fit(zc, yt)


def read_coords(path):
    """Selig (TE->upper->LE->lower->TE) or Lednicer (counts line, upper LE->TE, lower LE->TE) .dat file ->
    (xu, yu, xl, yl), each surface ordered LE -> TE."""
    rows = []
    for line in open(path).read().replace("\r", "").splitlines()[1:]:
        f = line.split()
        if len(f) >= 2:
            try:
                rows.append((float(f[0]), float(f[1])))
            except ValueError:
                pass
    a = np.array(rows)
    if a[0, 0] > 1.5:     # Lednicer
        nu_, nl_ = int(a[0, 0]), int(a[0, 1])
        up, lo = a[1:1 + nu_], a[1 + nu_:1 + nu_ + nl_]
    else:
        ile = int(np.argmin(a[:, 0]))
        up, lo = a[:ile + 1][::-1], a[ile:]
    return up[:, 0], up[:, 1], lo[:, 0], lo[:, 1]


def fit_coords(path, smooth=2e-3, s_min=0.12):
    """Fit of a published section (coordinates file) by vertical superposition: z_c = (y_u + y_l)/2,
    y_t = (y_u - y_l)/2 with the TE closed linearly (y_t - x t_te/2).  Returns (v, max fit error in chords)."""
    xu, yu, xl, yl = read_coords(path)
    xu, yu, xl, yl = (xu - xu.min()) / (xu.max() - xu.min()), yu / (xu.max() - xu.min()), \
        (xl - xl.min()) / (xl.max() - xl.min()), yl / (xl.max() - xl.min())
    from scipy.interpolate import PchipInterpolator
    fu, fl = PchipInterpolator(xu, yu), PchipInterpolator(xl, yl)
    te = float(fu(1.0) - fl(1.0))
    off = 0.5 * float(fu(0.0) + fl(0.0))

    def zc(x):
        return 0.5 * (fu(x) + fl(x)) - off * (1 - x) - 0.5 * float(fu(1.0) + fl(1.0)) * x

    def yt(x):
        return np.maximum(0.5 * (fu(x) - fl(x)) - 0.5 * te * x, 0.0)
    v = fit(zc, yt, smooth=smooth, s_min=s_min)
    x = np.linspace(0.01, 0.99, 400)
    err = max(np.abs(camber(v, x) - zc(x)).max(), np.abs(half_thickness(v, x) - yt(x)).max())
    return v, float(err)


def cond_report():
    """Collocation condition numbers: cubic B-spline (this family) vs Bernstein of the same size."""
    from math import comb
    u = np.linspace(0, 1, 400)
    out = {}
    for n in (9, 15, 25, 45):
        Bs = basis(_knots(n), n, u)
        Bb = np.stack([comb(n - 1, i) * u ** i * (1 - u) ** (n - 1 - i) for i in range(n)], axis=1)
        out[n] = {"bspline": float(np.linalg.cond(Bs)), "bernstein": float(np.linalg.cond(Bb))}
    return out


REFERENCE = None   # set below: the public reference airfoil (fit of NACA 2412)
REFERENCE = fit_coords(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "n63412.dat"))[0]   # NACA 63-412

if __name__ == "__main__":
    import json
    print(json.dumps(cond_report(), indent=1))
    for code in ("2412", "0012", "4412", "2415", "1410", "6409"):
        v = fit_naca4(code)
        q = props(v)
        x = np.linspace(0.001, 1, 500)
        zc, yt = naca4(code, x)
        yt = yt - x * naca4(code, np.ones(1))[1][0]
        err = max(np.abs(camber(v, x) - zc).max(), np.abs(half_thickness(v, x) - yt).max())
        print(code, "err %.2e" % err, {k: round(val, 4) for k, val in q.items()}, is_valid(v))
