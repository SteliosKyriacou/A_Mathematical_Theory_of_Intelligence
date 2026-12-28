"""E4: (a) random-instance test of the single-letter converse  E d >= D_pi(C * E N)
for every computed sequential strategy (Lagrangian-optimal, depth-capped);
(b) anatomy of the price of indifference at frontier vertices:
    kC - R_pi(D) = [kC - I(theta;H_N)]          (drift/stopping slack: posteriors not capacity-achieving)
                 + [I(theta;H_N) - I(theta;a)]   (garbling: the action forgets what the agent knew)
                 + [I(theta;a) - R_pi(D)]        (the induced test channel is not R-D optimal)
with k = E N and D = E d.  All terms >= 0 (Theorem 3)."""
import json, math, sys
import numpy as np
from p4lib import Component, capacity, rd_curve, dist_rate, mutual_info, exact_hull

rng = np.random.default_rng(7)


def leaves(comp, lam, L):
    """enumerate leaves (prob, counts, depth) of the lambda-optimal policy"""
    memo = {}
    def V(c, depth):
        if c in memo:
            return memo[c]
        p = comp.post(c)
        stop = comp.bayes(p)
        best = (stop, None)
        if depth < L:
            for e in range(len(comp.P)):
                W = lam + sum(q * V(nc, depth + 1)[0] for q, nc in comp.step(c, e))
                if W < best[0] - 1e-13:
                    best = (W, e)
        memo[c] = best
        return best
    out = []
    def walk(c, prob, depth):
        e = V(c, depth)[1]
        if e is None:
            out.append((prob, c, depth))
        else:
            for q, nc in comp.step(c, e):
                walk(nc, prob * q, depth + 1)
    root = tuple([0] * len(comp.cells))
    walk(root, 1.0, 0)
    return out


def anatomy(comp, lam, L, C, rd):
    lv = leaves(comp, lam, L)
    pi = comp.pi
    EN = sum(p * dpt for p, c, dpt in lv)
    IH = 0.0; ED = 0.0
    na = comp.d.shape[1]
    joint = np.zeros((len(pi), na))
    for p, c, dpt in lv:
        post = comp.post(c)
        IH += p * sum(post[t] * math.log2(post[t] / pi[t]) for t in range(len(pi)) if post[t] > 0)
        a = int(np.argmin(post @ comp.d))
        ED += p * float(post @ comp.d[:, a])
        joint[:, a] += p * post
    pa = joint.sum(0)
    Ia = sum(joint[t, a] * math.log2(joint[t, a] / (pi[t] * pa[a])) for t in range(len(pi)) for a in range(na) if joint[t, a] > 1e-300)
    # R_pi(D): invert D(R) numerically
    Rs = np.linspace(0, math.log2(len(pi)) + 1e-9, 4001)
    Dmax = float((pi @ comp.d).min())
    Rd = next((r for r in Rs if dist_rate(rd, r, Dmax) <= ED + 1e-9), Rs[-1])
    return dict(EN=EN, ED=ED, kC=EN * C, I_H=IH, I_a=Ia, R_D=float(Rd),
                drift=EN * C - IH, garble=IH - Ia, rd_subopt=Ia - Rd)


if __name__ == "__main__":
    # (a) random instances
    viol = 0; tested = 0; mingap = 1e9; near_eq = 0
    for trial in range(150):
        nT = rng.integers(2, 4)
        pi = rng.dirichlet(np.ones(nT))
        exps = []
        for _ in range(rng.integers(1, 3)):
            ny = rng.integers(2, 4)
            exps.append(rng.dirichlet(np.ones(ny) * 0.7, size=nT))
        nA = rng.integers(2, 4)
        d = rng.random((nT, nA)); d[:, 0] = rng.random(nT)
        comp = Component(pi, exps, d)
        C = max(capacity(P)[0] for P in exps)
        rd = rd_curve(pi, d, betas=np.logspace(-1, 2.5, 80), iters=600)
        Dmax = float((pi @ d).min())
        for lam in [0.0, 0.003, 0.01, 0.03, 0.1, 0.3]:
            W, N, D = comp.solve(lam, 6)
            lb = dist_rate(rd, C * N, Dmax)
            tested += 1
            gap = D - lb
            mingap = min(mingap, gap)
            if gap < -2e-3:
                viol += 1
            if abs(gap) < 1e-3 and N > 0:
                near_eq += 1
    print(f"(a) strategies tested={tested} violations(>2e-3)={viol} min gap={mingap:.2e} near-equalities(N>0)={near_eq}")
    res = dict(random=dict(tested=tested, violations=viol, min_gap=mingap, near_eq=near_eq))
    # (b) anatomy on named examples
    examples = {}
    p = 0.2
    examples["BSC0.2_uniform"] = Component([0.5, 0.5], [np.array([[1 - p, p], [p, 1 - p]])], 1 - np.eye(2))
    examples["noiseless_shot_q0.17"] = Component([0.83, 0.17], [np.eye(2)], 1 - np.eye(2))
    eps = 0.5
    M = 4
    bec = np.zeros((M, M + 1)); bec[:, :M] = (1 - eps) * np.eye(M); bec[:, M] = eps
    examples["erasure0.5_M4"] = Component(np.ones(M) / M, [bec], 1 - np.eye(M))
    tsc = np.full((3, 3), 0.1); np.fill_diagonal(tsc, 0.8)
    examples["ternary_symmetric_uniform"] = Component(np.ones(3) / 3, [tsc], 1 - np.eye(3))
    res["anatomy"] = {}
    for name, comp in examples.items():
        C = max(capacity(P)[0] for P in comp.P)
        rd = rd_curve(comp.pi, comp.d, betas=np.logspace(-1, 3, 200), iters=1500)
        rec = {}
        Ld = 14 if comp.P[0].shape[1] <= 2 or name.startswith("erasure") else 8
        def slv(l):
            pt = comp.solve(l, Ld)[1:]
            rec.setdefault(pt, l)
            return pt
        hull = exact_hull(slv, max_calls=120)
        rows = [anatomy(comp, rec[v], Ld, C, rd) for v in hull if v in rec and v[0] <= 8][:8]
        res["anatomy"][name] = dict(C=C, rows=rows)
        print(f"(b) {name}: C={C:.4f}")
        for a in rows:
            print("   EN={EN:.3f} ED={ED:.4f} | kC={kC:.4f} = drift {drift:.4f} + garble {garble:.4f} + rd {rd_subopt:.4f} + R(D) {R_D:.4f}".format(**a))
        sys.stdout.flush()
    json.dump(res, open("../results/e4_random_anatomy.json", "w"), indent=1)
