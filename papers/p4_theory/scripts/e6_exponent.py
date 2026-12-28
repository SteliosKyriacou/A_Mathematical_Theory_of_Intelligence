"""E6: exponent of D*(k) for an asymmetric binary experiment (conjecture C1):
   lim -ln D*(k)/k = ( sum_theta pi(theta)/D_theta )^{-1},  D_0 = D(P0||P1), D_1 = D(P1||P0),
versus the non-adaptive exponent (Chernoff information)."""
import math, json
import numpy as np
from p4lib import Component, hull_eval, lower_hull

P = np.array([[0.9, 0.1], [0.3, 0.7]])
def kl(a, b):
    return sum(x * math.log(x / y) for x, y in zip(a, b) if x > 0)
D0, D1 = kl(P[0], P[1]), kl(P[1], P[0])
lams = np.linspace(0, 1, 2001)
chern = -min(math.log(sum(P[0, y] ** (1 - l) * P[1, y] ** l for y in range(2))) for l in lams)
out = {}
for pi0 in [0.5]:
    comp = Component([pi0, 1 - pi0], [P], 1 - np.eye(2))
    hull = comp.frontier(44)
    pred = 1 / (pi0 / D0 + (1 - pi0) / D1)
    sl = {}
    for a, b in [(6, 12), (10, 20), (14, 28)]:
        sl[f"{a}-{b}"] = (math.log(hull_eval(hull, a)) - math.log(hull_eval(hull, b))) / (b - a)
    na = lower_hull([(m, comp.fixed_alloc_dist([m])) for m in range(0, 61)])
    sl_na = (math.log(hull_eval(na, 30)) - math.log(hull_eval(na, 60))) / 30
    out[pi0] = dict(D0=D0, D1=D1, predicted=pred, slopes=sl, nonadaptive=sl_na, chernoff=chern,
                    min_D=min(D0, D1), max_D=max(D0, D1))
    print(pi0, out[pi0])
json.dump(out, open("../results/e6_exponent.json", "w"), indent=1)
