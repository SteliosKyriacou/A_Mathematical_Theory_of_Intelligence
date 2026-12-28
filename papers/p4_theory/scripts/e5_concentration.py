"""E5: threshold behaviour in n (excess-distortion form of Theorem 1).
(i) exact optimum  max P(#errors <= D n)  over ALL joint adaptive strategies with hard
    budget kn (BSC(0.2) cells, k=1 so D*(1)=0.2), n up to 14;
(ii) Monte-Carlo of the achievability scheme at k=2 (per-component Lagrangian-optimal
    strategies mixed to hit E N = k - eps, hard budget enforced, blind guesses after
    the budget is exhausted), n = 100 ... 10000."""
import json, math, sys
import numpy as np
from p4lib import Component, exact_hull, hull_eval
from e2_exact_n import joint_excess

p = 0.2
comp = Component([0.5, 0.5], [np.array([[1 - p, p], [p, 1 - p]])], 1 - np.eye(2))
res = {}
# (i)
tab = {}
for n in range(2, 15, 2):
    row = {}
    for D in [0.1, 0.15, 0.25, 0.3]:
        t = math.floor(D * n + 1e-9)
        row[D] = joint_excess(comp, n, n, t)
    tab[n] = row
    print("exact k=1 n=%d" % n, {k: round(float(v), 4) for k, v in row.items()}); sys.stdout.flush()
res["exact_k1"] = tab

# (ii) achievability simulation at k=2
rng = np.random.default_rng(1)
rec = {}
def slv(l):
    W, N, D = comp.solve(l, 40)
    rec.setdefault((N, D), l)
    return (N, D)
hull = exact_hull(slv)
k = 2.0; eps = 0.02; kt = k - eps
for (x1, y1), (x2, y2) in zip(hull, hull[1:]):
    if x1 <= kt <= x2:
        break
w = (x2 - kt) / (x2 - x1)        # prob of using vertex 1
lam1, lam2 = rec[(x1, y1)], rec[(x2, y2)]
print("mixing vertices", (x1, y1), (x2, y2), "w=", w, "D*(k-eps)=", w * y1 + (1 - w) * y2)

# simple explicit DP for continuation decision (counts -> continue?) at given lambda
def decision_table(lam, L=40):
    memo = {}
    def V(a, b):
        if (a, b) in memo:
            return memo[(a, b)]
        post = comp.post((a, b))
        stop = comp.bayes(post)
        cont = None
        if a + b < L:
            py = post @ comp.P[0]
            cont = lam + py[0] * V(a + 1, b)[0] + py[1] * V(a, b + 1)[0]
        v = (stop, False) if cont is None or stop <= cont + 1e-13 else (cont, True)
        memo[(a, b)] = v
        return v
    V(0, 0)
    return {s: v[1] for s, v in memo.items()}

T1, T2 = decision_table(lam1), decision_table(lam2)
sim = {}
for n in [100, 1000, 10000]:
    reps = 400 if n <= 1000 else 100
    dists = []
    for _ in range(reps):
        theta = rng.integers(0, 2, n)
        budget = int(k * n)
        errs = 0
        for j in range(n):
            T = T1 if rng.random() < w else T2
            a = b = 0
            while T.get((a, b), False) and budget > 0:
                y = theta[j] if rng.random() > p else 1 - theta[j]
                if y == 0: a += 1
                else: b += 1
                budget -= 1
            guess = 0 if a > b else (1 if b > a else rng.integers(0, 2))
            errs += guess != theta[j]
        dists.append(errs / n)
    dists = np.array(dists)
    sim[n] = dict(mean=float(dists.mean()), sd=float(dists.std()),
                  P_le={D: float((dists <= D).mean()) for D in [0.11, 0.12, 0.125, 0.135, 0.15]})
    print("sim n=%d" % n, sim[n]); sys.stdout.flush()
res["sim_k2"] = dict(Dstar=hull_eval(hull, k), Dstar_k_minus_eps=w * y1 + (1 - w) * y2, sims=sim)
json.dump(res, open("../results/e5_concentration.json", "w"), indent=1, default=float)
