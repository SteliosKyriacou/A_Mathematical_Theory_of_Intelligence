"""Bezier camber + thickness airfoil geometry (P2d family 'airfoil_bez').

Design vector (8 shape floats + angle of attack; units: chord = 1):
  c1, c2, c3   camber-line Bezier control heights at x = 1/4, 1/2, 3/4
               camber line: degree-4 Bezier with control points (0,0), (1/4,c1), (1/2,c2), (3/4,c3), (1,0).
               Equally spaced control abscissae give x(u) = u exactly (linear precision of the Bernstein basis), so
               z_c(x) = sum_i c_i B_i^4(x) is an explicit, single-valued function of x.
  r_le         leading-edge radius (fraction of chord)
  b2, b3, b4   thickness Bezier control heights (half-thickness) at x = 0.1, 0.3, 0.6
  te           trailing-edge thickness (total, fraction of chord); 0 = sharp (closed) trailing edge
  alpha        angle of attack (deg) of the chord line relative to the airfoil's body axis (see the task rules)
Thickness: degree-5 Bezier curve with control points
  (0, 0), (0, b1), (0.1, b2), (0.3, b3), (0.6, b4), (1, te/2),   b1 = sqrt(2 r_le) / 5.
  The abscissae 0, 0, 0.1, 0.3, 0.6, 1 are the degree-5 Bernstein coefficients of x(s) = s^2, so the curve is
  x = s^2, y_t = sum_i b_i B_i^5(s), s in [0, 1].  Two coincident abscissae at x = 0 give a vertical tangent: near the
  nose y_t = 5 b1 sqrt(x) + O(x), i.e. a ROUND leading edge of radius (5 b1)^2 / 2 = r_le.  The surface curvature is
  continuous through the leading edge (kappa = -2/(5 b1)^2 on both sides, independent of b2 and of the camber).
  All b_i >= 0 implies y_t >= 0 everywhere (convex-hull property): no negative thickness by construction.
Surfaces (vertical superposition, as in CST/PARSEC-type parameterisations):
  upper: (x, z_c(x) + y_t(x)), lower: (x, z_c(x) - y_t(x)).
Canonical coordinates for XFOIL: N_SIDE + 1 cosine-spaced stations per surface,
  x_k = (1 - cos(pi k / N_SIDE)) / 2, s_k = sqrt(x_k); written TE(upper) -> LE -> TE(lower) (Selig order), 2 N_SIDE + 1
  points, 8 decimals.  XFOIL then repanels (PANE, 160 panels by default; see xf.py).
Validity (designs violating these are rejected as invalid, never simulated):
  bounds of BOUNDS; max thickness t_max in [T_RANGE]; half-thickness strictly positive on (0, 1) and unimodal
  (exactly one interior local maximum: no thickness bumps); camber |z_c| <= 0.1.
"""
import math

import numpy as np

SHAPE_KEYS = ["c1", "c2", "c3", "r_le", "b2", "b3", "b4", "te"]
KEYS = SHAPE_KEYS + ["alpha"]
BOUNDS = {
    "c1": (-0.02, 0.10), "c2": (-0.02, 0.10), "c3": (-0.04, 0.08),
    "r_le": (0.003, 0.030),
    "b2": (0.005, 0.12), "b3": (0.005, 0.12), "b4": (0.005, 0.10),
    "te": (0.0, 0.005),
    "alpha": (-1.5, 9.5),
}
T_RANGE = (0.06, 0.22)
N_SIDE = 120
CAMBER_X = np.array([0.0, 0.25, 0.5, 0.75, 1.0])
THICK_X = np.array([0.0, 0.0, 0.1, 0.3, 0.6, 1.0])
_FINE = np.linspace(0.0, 1.0, 4001)


def bern(n, s):
    s = np.asarray(s, dtype=float)
    return np.stack([math.comb(n, i) * s ** i * (1 - s) ** (n - i) for i in range(n + 1)], axis=-1)


def b1_of(r_le):
    return math.sqrt(2.0 * r_le) / 5.0


def camber_ctrl(p):
    return np.array([0.0, p["c1"], p["c2"], p["c3"], 0.0])


def thick_ctrl(p):
    return np.array([0.0, b1_of(p["r_le"]), p["b2"], p["b3"], p["b4"], 0.5 * p["te"]])


def camber(p, x):
    return bern(4, x) @ camber_ctrl(p)


def camber_slope(p, x):
    c = camber_ctrl(p)
    return bern(3, x) @ (4 * np.diff(c))


def half_thickness_s(p, s):
    return bern(5, s) @ thick_ctrl(p)


def half_thickness(p, x):
    return half_thickness_s(p, np.sqrt(np.clip(x, 0, 1)))


def stations(n_side=N_SIDE):
    k = np.arange(n_side + 1)
    return 0.5 * (1 - np.cos(np.pi * k / n_side))


def surfaces(p, n_side=N_SIDE):
    x = stations(n_side)
    zc, yt = camber(p, x), half_thickness(p, x)
    return x, zc + yt, zc - yt


def coords(p, n_side=N_SIDE):
    """(2 n_side + 1, 2) array, Selig order: upper TE -> LE -> lower TE."""
    x, yu, yl = surfaces(p, n_side)
    up = np.stack([x[::-1], yu[::-1]], axis=1)
    lo = np.stack([x[1:], yl[1:]], axis=1)
    return np.vstack([up, lo])


def write_dat(p, path, name="BEZ", n_side=N_SIDE):
    c = coords(p, n_side)
    with open(path, "w") as f:
        f.write(name + "\n")
        for xx, yy in c:
            f.write(f"{xx:.8f} {yy:.8f}\n")


def props(p):
    """Geometric properties on a fine grid: t_max, x_tmax, max camber and its location, r_le, te, area."""
    s = _FINE
    x = s * s
    yt = half_thickness_s(p, s)
    i = int(np.argmax(yt))
    zc = camber(p, x)
    j = int(np.argmax(np.abs(zc)))
    # interior local maxima of y_t (as a function of x; s is monotone in x)
    d = np.diff(yt)
    nmax = int(np.sum((d[:-1] > 0) & (d[1:] <= 0)))
    area = float(np.trapezoid(2 * yt, x))
    return {"t_max": float(2 * yt[i]), "x_tmax": float(x[i]), "camber_max": float(zc[j]), "x_camber_max": float(x[j]),
            "r_le": float(p["r_le"]), "te": float(p["te"]), "area": area, "n_thickness_maxima": nmax,
            "min_half_thickness_interior": float(yt[1:-1].min())}


def parse(d, need_alpha=True):
    """dict (JSON) -> validated parameter dict of floats.  Raises ValueError with a message."""
    if not isinstance(d, dict):
        raise ValueError("design must be a JSON object")
    keys = KEYS if need_alpha else SHAPE_KEYS
    p = {}
    for k in keys:
        if k not in d:
            raise ValueError(f"missing field {k!r}; need {keys}")
        v = d[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError(f"{k} must be a number")
        v = float(v)
        if not math.isfinite(v):
            raise ValueError(f"{k} must be finite")
        lo, hi = BOUNDS[k]
        if not (lo - 1e-12 <= v <= hi + 1e-12):
            raise ValueError(f"{k} = {v:g} outside [{lo:g}, {hi:g}]")
        p[k] = min(max(v, lo), hi)
    validate(p)
    return p


def validate(p):
    q = props(p)
    if not (T_RANGE[0] <= q["t_max"] <= T_RANGE[1]):
        raise ValueError(f"maximum thickness {q['t_max']:.4f} outside [{T_RANGE[0]}, {T_RANGE[1]}]")
    if q["min_half_thickness_interior"] <= 0:
        raise ValueError("thickness must be positive on 0 < x < 1")
    if q["n_thickness_maxima"] != 1:
        raise ValueError("thickness distribution must have exactly one interior maximum (no bumps)")
    if abs(q["camber_max"]) > 0.1:
        raise ValueError("camber exceeds 10% chord")
    return q


def is_valid(p):
    try:
        validate(p)
        return True
    except ValueError:
        return False


def vec(p, keys=SHAPE_KEYS):
    return np.array([p[k] for k in keys], dtype=float)


def unvec(v, keys=SHAPE_KEYS):
    return {k: float(x) for k, x in zip(keys, v)}


def shape_key(p):
    """Canonical string key of a shape (rounded to 1e-6) for caches."""
    return ",".join(f"{p[k]:.6f}" for k in SHAPE_KEYS)


# Public reference airfoil (stated in the rules): a least-squares Bezier fit to NACA 2412 (fit_reference() below).
#   max |error| 3.0e-4 chord; t_max 0.1197 at x = 0.300; max camber 0.0200 at x = 0.432.
REFERENCE = {"c1": 0.02663, "c2": 0.02362, "c3": 0.01644, "r_le": 0.01445, "b2": 0.06949, "b3": 0.075,
             "b4": 0.05624, "te": 0.0}


def fit_reference(code="2412"):
    """Least-squares fit of the Bezier parameterisation to a NACA 4-digit section (sharp TE)."""
    from scipy.optimize import least_squares
    m, pp, t = int(code[0]) / 100, int(code[1]) / 10, int(code[2:]) / 100
    x = stations(200)
    zc = np.where(x < pp, m / pp ** 2 * (2 * pp * x - x ** 2), m / (1 - pp) ** 2 * (1 - 2 * pp + 2 * pp * x - x ** 2)) \
        if m > 0 else 0 * x
    yt = 5 * t * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4)
    yt[-1] = 0.0

    def res(v):
        p = unvec(np.r_[v, 0.0])
        return np.r_[camber(p, x) - zc, half_thickness(p, x) - yt]
    v0 = np.array([0.02, 0.02, 0.01, 0.0158, 0.06, 0.06, 0.03])
    lo = [BOUNDS[k][0] for k in SHAPE_KEYS[:-1]]
    hi = [BOUNDS[k][1] for k in SHAPE_KEYS[:-1]]
    r = least_squares(res, v0, bounds=(lo, hi))
    p = unvec(np.r_[r.x, 0.0])
    return {k: round(v, 5) for k, v in p.items()}, float(np.abs(r.fun).max())


if __name__ == "__main__":
    ref, err = fit_reference()
    print("NACA 2412 fit:", ref, "max |error|", err, props(ref))
