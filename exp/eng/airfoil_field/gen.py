"""Low-dimensional smooth generator of 90-coefficient hydrofoil shapes (used by the REFERENCES only: library,
blind-design and field-reading-engineer optimisers; agents design the 90 coefficients directly).

g = (m, p, r, t, xt, rle, ts) -> 90 coefficients by least-squares fit (geom.fit, smoothness penalty):
  camber  z_c = m * NACA-4-digit mean line with maximum at x = p  +  r * 6.5 x (1 - x)(x - 0.5)  (aft loading r > 0 /
          reflex r < 0)
  thickness (modified-NACA-type, sharp TE): forward x <= xt: y = a0 sqrt(x) + a1 x + a2 x^2 + a3 x^3 with
          a0 = sqrt(2 rle); aft x >= xt: y = d1 (1 - x) + d2 (1 - x)^2 + d3 (1 - x)^3 with TE slope d1 = ts;
          y(xt) = t/2, y'(xt) = 0 on both sides and equal curvature at xt.
BOUNDS (GB): m [0, 0.06], p [0.25, 0.70], r [-0.03, 0.05], t [0.09, 0.17], xt [0.25, 0.50], rle [0.004, 0.020],
             ts [0.04, 0.30].
"""
import numpy as np

import geom

GKEYS = ["m", "p", "r", "t", "xt", "rle", "ts"]
GB = np.array([[0.0, 0.06], [0.25, 0.70], [-0.03, 0.05], [0.09, 0.17], [0.25, 0.50], [0.004, 0.020], [0.04, 0.30]])


def camber_fn(m, p, r):
    def f(x):
        x = np.asarray(x, float)
        zc = np.where(x < p, m / p ** 2 * (2 * p * x - x ** 2), m / (1 - p) ** 2 * (1 - 2 * p + 2 * p * x - x ** 2))
        return zc + r * 6.5 * x * (1 - x) * (x - 0.5)
    return f


def thick_fn(t, xt, rle, ts):
    a0 = np.sqrt(2 * rle)
    h = t / 2
    u = 1 - xt
    # aft: y = ts*w + d2 w^2 + d3 w^3, w = 1 - x;  y(w=u) = h, dy/dw(u) = 0
    A = np.array([[u ** 2, u ** 3], [2 * u, 3 * u ** 2]])
    d2, d3 = np.linalg.solve(A, [h - ts * u, -ts])
    kappa = 2 * d2 + 6 * d3 * u          # d2y/dx2 at xt (same in w and x)
    # forward: y = a0 sqrt(x) + a1 x + a2 x^2 + a3 x^3; y(xt)=h, y'(xt)=0, y''(xt)=kappa
    X = xt
    M = np.array([[X, X ** 2, X ** 3], [1, 2 * X, 3 * X ** 2], [0, 2, 6 * X]])
    rhs = [h - a0 * np.sqrt(X), -0.5 * a0 / np.sqrt(X), kappa + 0.25 * a0 * X ** -1.5]
    a1, a2, a3 = np.linalg.solve(M, rhs)

    def f(x):
        x = np.asarray(x, float)
        fw = a0 * np.sqrt(np.clip(x, 0, 1)) + a1 * x + a2 * x ** 2 + a3 * x ** 3
        w = 1 - x
        af = ts * w + d2 * w ** 2 + d3 * w ** 3
        return np.maximum(np.where(x <= xt, fw, af), 0.0)
    return f


def shape(g):
    g = np.clip(np.asarray(g, float), GB[:, 0], GB[:, 1])
    m, p, r, t, xt, rle, ts = g
    return geom.fit(camber_fn(m, p, r), thick_fn(t, xt, rle, ts), smooth=1e-4)


def unit_to_g(u):
    return GB[:, 0] + np.asarray(u) * (GB[:, 1] - GB[:, 0])


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    ok = 0
    for i in range(200):
        g = unit_to_g(rng.random(7))
        v = shape(g)
        ok += geom.is_valid(v)
    print("valid", ok, "/ 200")
    v = shape([0.02, 0.5, 0.0, 0.12, 0.35, 0.01, 0.12])
    print(geom.props(v))
