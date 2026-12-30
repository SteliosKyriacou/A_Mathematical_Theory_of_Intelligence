"""Unit tests of the Bezier geometry library (run: .venv/bin/python -m pytest exp/eng/airfoil_bez/test_bez.py
or directly: python test_bez.py)."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bez  # noqa: E402


def _rand_valid(rng, n=200):
    lo = np.array([bez.BOUNDS[k][0] for k in bez.SHAPE_KEYS])
    hi = np.array([bez.BOUNDS[k][1] for k in bez.SHAPE_KEYS])
    out = []
    while len(out) < n:
        p = bez.unvec(lo + rng.random(8) * (hi - lo))
        if bez.is_valid(p):
            out.append(p)
    return out


def test_camber_linear_precision():
    # equally spaced control abscissae => x(u) = u; camber vanishes at both ends
    p = dict(bez.REFERENCE)
    x = np.linspace(0, 1, 11)
    xs = bez.bern(4, x) @ bez.CAMBER_X
    assert np.allclose(xs, x)
    assert abs(bez.camber(p, 0.0)) < 1e-15 and abs(bez.camber(p, 1.0)) < 1e-15


def test_thickness_abscissae_are_s_squared():
    s = np.linspace(0, 1, 21)
    assert np.allclose(bez.bern(5, s) @ bez.THICK_X, s ** 2)


def test_leading_edge_radius():
    # y_t ~ 5 b1 sqrt(x) near the nose => osculating circle radius r_le
    for r in (0.004, 0.0158, 0.028):
        p = dict(bez.REFERENCE, r_le=r)
        x = 1e-8
        k = bez.half_thickness(p, x) / math.sqrt(x)
        assert abs(k * k / 2 - r) / r < 1e-3


def test_curvature_continuous_at_le():
    # parametric curvature at s -> 0+ equals -2/(5 b1)^2 on the upper and lower surfaces (finite differences)
    p = dict(bez.REFERENCE)
    b1 = bez.b1_of(p["r_le"])
    kappa0 = 2.0 / (5 * b1) ** 2
    ss = np.linspace(0, 1, 50)
    for sgn in (1, -1):
        # y(s) is an exact polynomial of degree <= 8 in s: fit it, then differentiate analytically
        yp = np.polynomial.Polynomial.fit(ss, bez.camber(p, ss ** 2) + sgn * bez.half_thickness_s(p, ss), 8).convert()
        s = 1e-6
        dx, ddx = 2 * s, 2.0
        dy, ddy = yp.deriv(1)(s), yp.deriv(2)(s)
        k = abs(dx * ddy - dy * ddx) / (dx ** 2 + dy ** 2) ** 1.5
        assert abs(k - kappa0) / kappa0 < 1e-3, (k, kappa0)


def test_nonnegative_thickness_and_closure():
    rng = np.random.default_rng(1)
    for p in _rand_valid(rng, 100):
        x, yu, yl = bez.surfaces(p)
        assert np.all(yu - yl >= -1e-15)
        assert abs((yu[-1] - yl[-1]) - p["te"]) < 1e-12
        assert abs(yu[0] - yl[0]) < 1e-15


def test_coords_order_and_spacing():
    c = bez.coords(bez.REFERENCE)
    assert c.shape == (2 * bez.N_SIDE + 1, 2)
    assert c[0, 0] == 1.0 and c[-1, 0] == 1.0 and c[bez.N_SIDE, 0] == 0.0
    assert np.all(np.diff(c[:bez.N_SIDE + 1, 0]) < 0) and np.all(np.diff(c[bez.N_SIDE:, 0]) > 0)
    dx = np.diff(bez.stations())
    assert dx[0] < dx[len(dx) // 2] / 50     # clustered at LE and TE


def test_reference_fit_matches_naca2412():
    p, err = bez.fit_reference("2412")
    assert err < 1e-3
    q = bez.props(bez.REFERENCE)
    assert abs(q["t_max"] - 0.12) < 2e-3 and abs(q["camber_max"] - 0.02) < 1e-3


def test_parse_rejects_invalid():
    good = dict(bez.REFERENCE, alpha=2.0)
    bez.parse(good)
    for bad in (dict(good, alpha=11.0), dict(good, c1="x"), dict(good, r_le=float("nan")), {k: v for k, v in good.items()
                if k != "b3"}, dict(good, b2=0.005, b3=0.005, b4=0.005), dict(good, te=0.01)):
        try:
            bez.parse(bad)
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad}")


def test_props_unimodal_and_tmax():
    q = bez.props(bez.REFERENCE)
    assert q["n_thickness_maxima"] == 1 and 0.25 < q["x_tmax"] < 0.35


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            n += 1
            print("PASS", k)
    print(f"{n} tests passed")
