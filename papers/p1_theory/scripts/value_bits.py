"""Numerical checks for the 'value of r worst-case bits' theorem (Theorem thm:value in sec_value.tex).

V(L) = sup { s*(S,P) : Lambda(P) <= L }, L = 2^r >= 1.
Claim (revelation principle): V(L) equals the linear program
    max  sum_{theta,a} pi(theta) x(theta,a) S(theta,a)
    s.t. sum_a x(theta,a) = 1,  0 <= x(theta,a) <= y(a),  sum_a y(a) <= L.
D(k) = best deterministic channel with at most k outputs = max over menus B, |B| <= k, of
    sum_theta pi(theta) max_{a in B} S(theta,a).

Run:  ../../../.venv/bin/python value_bits.py   (from papers/p1_theory/scripts); writes out/value_bits.json
"""
import itertools, json, math, os, sys
import numpy as np
from scipy.optimize import linprog

rng = np.random.default_rng(20261227)
TOL = 1e-6  # LP solver tolerance is ~1e-9; violations are counted above 1e-6


def lp_value(pi, S, L):
    T, A = S.shape
    nx = T * A
    c = -np.concatenate([(pi[:, None] * S).ravel(), np.zeros(A)])
    # equality: sum_a x(t,a) = 1
    Aeq = np.zeros((T, nx + A))
    for t in range(T):
        Aeq[t, t * A:(t + 1) * A] = 1
    beq = np.ones(T)
    # x(t,a) - y(a) <= 0 ; sum y <= L
    Aub = np.zeros((nx + 1, nx + A))
    for t in range(T):
        for a in range(A):
            Aub[t * A + a, t * A + a] = 1
            Aub[t * A + a, nx + a] = -1
    Aub[nx, nx:] = 1
    bub = np.concatenate([np.zeros(nx), [L]])
    r = linprog(c, A_ub=Aub, b_ub=bub, A_eq=Aeq, b_eq=beq, bounds=(0, None), method="highs",
                options=dict(primal_feasibility_tolerance=1e-10, dual_feasibility_tolerance=1e-10))
    assert r.status == 0, r.message
    x = r.x[:nx].reshape(T, A)
    return -r.fun, x


def revelation(P):  # P: T x O
    return P.max(axis=0).sum()


def bayes_value(pi, S, P):  # s*(S,P)
    # sum_o max_a sum_t pi P(o|t) S(t,a)
    M = (pi[:, None] * P).T @ S  # O x A
    return M.max(axis=1).sum()


def menu_value(pi, S, B):
    return float((pi * S[:, list(B)].max(axis=1)).sum())


def det_value(pi, S, k):
    A = S.shape[1]
    best = 0.0
    for size in range(1, min(k, A) + 1):
        for B in itertools.combinations(range(A), size):
            best = max(best, menu_value(pi, S, B))
    return best


def greedy_value(pi, S, k):
    A = S.shape[1]
    B = []
    for _ in range(min(k, A)):
        cand = max((a for a in range(A) if a not in B), key=lambda a: menu_value(pi, S, B + [a]))
        B.append(cand)
    return menu_value(pi, S, B)


def random_instance():
    T = int(rng.integers(2, 8))
    A = int(rng.integers(2, 8))
    pi = rng.dirichlet(np.ones(T) * 10 ** rng.uniform(-1, 1))
    kind = rng.integers(0, 3)
    if kind == 0:
        S = rng.uniform(size=(T, A))
    elif kind == 1:
        S = (rng.uniform(size=(T, A)) < rng.uniform(0.2, 0.7)).astype(float)
    else:  # sparse 'coverage' goals
        S = (rng.uniform(size=(T, A)) < 0.35).astype(float)
    return pi, S


def random_channel(T):
    O = int(rng.integers(1, 9))
    if rng.uniform() < 0.25:
        f = rng.integers(0, O, size=T)
        P = np.zeros((T, O)); P[np.arange(T), f] = 1
    else:
        P = rng.dirichlet(np.ones(O) * 10 ** rng.uniform(-1, 1), size=T)
    return P


def main(n_inst=3000):
    stats = dict(instances=0, V1_eq_s0_maxerr=0.0, upper_violations=0, concavity_violations=0,
                 ratio_monotone_violations=0, channel_checks=0, channel_violations=0, channel_max_excess=-1.0,
                 recommendation_gap_max=0.0, det_checks=0, det_strict_gap=0, det_lp_violations=0,
                 rounding_bound_violations=0, greedy_bound_violations=0, min_det_over_V={},
                 corner_checks=0, corner_violations=0, identification_maxerr=0.0, saeidian_maxerr=0.0)
    grid = np.linspace(1, 8, 29)
    for it in range(n_inst):
        pi, S = random_instance()
        T, A = S.shape
        s0 = float((pi[:, None] * S).sum(axis=0).max())
        sfull = float((pi * S.max(axis=1)).sum())
        if s0 < 1e-6:
            continue
        stats["instances"] += 1
        V = np.array([lp_value(pi, S, L)[0] for L in grid])
        stats["V1_eq_s0_maxerr"] = max(stats["V1_eq_s0_maxerr"], abs(V[0] - s0))
        stats["upper_violations"] += int(np.any(V > np.minimum(grid * s0, sfull) + TOL))
        d2 = V[2:] - 2 * V[1:-1] + V[:-2]
        stats["concavity_violations"] += int(np.any(d2 > 1e-6))
        stats["ratio_monotone_violations"] += int(np.any(np.diff(V / grid) > 1e-7))
        # revelation principle: random channels never beat V(Lambda(P)); recommendation channel of LP optimum
        for _ in range(5):
            P = random_channel(T)
            lam = revelation(P)
            sv = bayes_value(pi, S, P)
            vl = lp_value(pi, S, lam)[0]
            stats["channel_checks"] += 1
            stats["channel_max_excess"] = max(stats["channel_max_excess"], sv - vl)
            stats["channel_violations"] += int(sv > vl + TOL)
        L = float(rng.uniform(1, 6))
        val, x = lp_value(pi, S, L)
        stats["recommendation_gap_max"] = max(stats["recommendation_gap_max"],
                                              abs(bayes_value(pi, S, x) - val), max(0.0, revelation(x) - L))
        # deterministic channels (menus)
        for k in range(1, min(A, 5) + 1):
            Vk = lp_value(pi, S, k)[0]
            Dk = det_value(pi, S, k)
            Gk = greedy_value(pi, S, k)
            c = 1 - (1 - 1 / k) ** k
            stats["det_checks"] += 1
            stats["det_lp_violations"] += int(Dk > Vk + TOL)
            stats["det_strict_gap"] += int(Dk < Vk - 1e-6)
            stats["rounding_bound_violations"] += int(Dk < c * Vk - TOL)
            stats["greedy_bound_violations"] += int(Gk < c * Vk - TOL)
            key = str(k)
            stats["min_det_over_V"][key] = min(stats["min_det_over_V"].get(key, 1.0), Dk / Vk)
        # corner criterion: classify by V(L_c) vs s_full, then compare V with min(L s0, s_full) on a grid
        Lc = sfull / s0
        if Lc <= 50:
            stats["corner_checks"] += 1
            gap_c = sfull - lp_value(pi, S, Lc)[0]
            dev = max(abs(lp_value(pi, S, L)[0] - min(L * s0, sfull)) for L in np.linspace(1, Lc + 1, 9))
            if gap_c < 1e-8:
                stats["corner_full_cases"] = stats.get("corner_full_cases", 0) + 1
                stats["corner_full_maxdev"] = max(stats.get("corner_full_maxdev", 0.0), dev)
            elif gap_c > 1e-6:
                stats["corner_notfull_cases"] = stats.get("corner_notfull_cases", 0) + 1
                stats["corner_violations"] += int(dev < 1e-9)
            else:
                stats["corner_borderline"] = stats.get("corner_borderline", 0) + 1
    # identification: uniform -> min(1, L/M); general prior -> Saeidian et al. (2021) Thm 6
    for M in range(2, 9):
        Sid = np.eye(M)
        for L in np.linspace(1, M + 1, 13):
            v = lp_value(np.ones(M) / M, Sid, L)[0]
            stats["identification_maxerr"] = max(stats["identification_maxerr"], abs(v - min(1, L / M)))
            p = np.sort(rng.dirichlet(np.ones(M)))[::-1]
            k = int(math.floor(min(L, M)))
            ref = p[:k].sum() + ((min(L, M) - k) * p[k] if k < M else 0)
            stats["saeidian_maxerr"] = max(stats["saeidian_maxerr"], abs(lp_value(p, Sid, L)[0] - ref))
    # random m-subset family: theta uniform over m-subsets of [n], actions = elements, S = [a in theta]
    fam = []
    for (n, k) in [(4, 2), (6, 2), (8, 2), (12, 2), (6, 3), (9, 3), (12, 3), (8, 4), (12, 4)]:
        m = n // k
        subsets = list(itertools.combinations(range(n), m))
        Sf = np.array([[1.0 if a in sub else 0.0 for a in range(n)] for sub in subsets])
        pif = np.ones(len(subsets)) / len(subsets)
        Vk = lp_value(pif, Sf, k)[0]
        Dk = menu_value(pif, Sf, range(k))  # all k-menus equivalent by symmetry
        closed = 1 - math.comb(n - k, m) / math.comb(n, m)
        fam.append(dict(n=n, m=m, k=k, s0=m / n, V=Vk, D=Dk, D_closed=closed,
                        ratio=Dk / Vk, bound=1 - (1 - 1 / k) ** k))
    # 'hedge' example: two worlds, specialists a1,a2 and a safe action b paying 0.9 in both
    pih = np.array([0.5, 0.5]); Sh = np.array([[1.0, 0.0, 0.9], [0.0, 1.0, 0.9]])
    hedge = [dict(L=L, V=lp_value(pih, Sh, L)[0], T1=min(0.9 * L, 1.0)) for L in [1.0, 10 / 9, 1.5, 2.0]]
    out = dict(stats=stats, subset_family=fam, hedge=hedge, seed=20261227, n_inst=n_inst)
    os.makedirs("out", exist_ok=True)
    with open("out/value_bits.json", "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3000)
