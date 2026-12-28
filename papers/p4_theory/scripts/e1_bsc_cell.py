"""E1: noisy shot (BSC(p)) on a fair-coin cell, Hamming distortion.
Compares: uncooperative adaptive D*(k), uncooperative non-adaptive D_na(k),
cooperative (encoder) D_pi(kC) = h^{-1}(1 - k(1-h(p))).
Also checks: (a) GRV matched point at k=1, (b) exponents of D*(k)."""
import json, math, sys
import numpy as np
from p4lib import Component, hull_eval, lower_hull, h2, h2inv

out = {}
for p in [0.05, 0.1, 0.2]:
    P = np.array([[1 - p, p], [p, 1 - p]])
    comp = Component([0.5, 0.5], [P], np.array([[0, 1], [1, 0]]))
    L = 80 if p >= 0.1 else 50
    hull = comp.frontier(L)
    # non-adaptive: delta(m) for m = 0..M, then convex hull in m
    na = [(m, comp.fixed_alloc_dist([m])) for m in range(0, 41)]
    na_hull = lower_hull(na)
    C = 1 - h2(p)
    rows = []
    for k in [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2, 3, 4, 6, 8, 12, 16]:
        Dad = hull_eval(hull, k)
        Dna = hull_eval(na_hull, k)
        Dco = h2inv(1 - k * C)
        rows.append(dict(k=k, D_adaptive=Dad, D_nonadaptive=Dna, D_coop=Dco))
    # exponent estimates: slope of -ln D between k=10 and k=20 (on hull)
    def slope(h, a, b):
        return (math.log(hull_eval(h, a)) - math.log(hull_eval(h, b))) / (b - a)
    KL = (1 - 2 * p) * math.log((1 - p) / p)            # D(p||1-p), nats
    chern = -math.log(2 * math.sqrt(p * (1 - p)))        # Chernoff information, nats
    a_, b_ = (4, 8) if p == 0.05 else ((6, 12) if p == 0.1 else (10, 20))
    ex = dict(adaptive_slope_nats=slope(hull, a_, b_), slope_window=(a_, b_),
              nonadaptive_slope_nats=slope(na_hull, 20, 40),
              KL_p_1mp=KL, chernoff_info=chern, C_bits=C, k_coop_lossless=1 / C)
    out[str(p)] = dict(rows=rows, exponents=ex, hull=hull[:40])
    print(f"p={p}  C={C:.4f}  coop lossless needs k>={1/C:.3f}")
    for r in rows:
        print("  k={k:5.2f}  D*_adapt={D_adaptive:.5f}  D_nonadapt={D_nonadaptive:.5f}  D_coop={D_coop:.5f}".format(**r))
    print("  exponents (nats/experiment):", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in ex.items()})
json.dump(out, open("../results/e1_bsc.json", "w"), indent=1)
