#!/usr/bin/env python3
"""Numerical checks for the alpha-family theorem (theory/alpha_family.md).

Every claim in the note is tested here on random finite channels before it is proved.
Run:  .venv/bin/python papers/p1_theory/scripts/alpha_family.py   (about a minute)
Writes papers/p1_theory/scripts/out/alpha_family.json with all numbers quoted in the note.

Conventions: a channel is a |Theta| x |Y| row-stochastic numpy array P[theta, y];
logs are base 2; alpha = 1 is Shannon, alpha = inf is log Lambda.
"""
import itertools
import json
import math
import os
import sys

import numpy as np
from scipy.optimize import minimize

RNG = np.random.default_rng(20261228)
INF = float("inf")
TOL = 1e-6
RESULTS = {}
FAILS = []


def check(name, ok, detail=""):
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {name} {detail}")
    if not ok:
        FAILS.append(name)


# ---------------------------------------------------------------- basic quantities
def rand_channel(n, m, sparse=0.0):
    P = RNG.dirichlet(np.ones(m) * RNG.choice([0.3, 1.0, 3.0]), size=n)
    if sparse > 0:
        mask = RNG.random((n, m)) < sparse
        P = np.where(mask, 0.0, P)
        for i in range(n):
            if P[i].sum() == 0:
                P[i, RNG.integers(m)] = 1.0
        P = P / P.sum(1, keepdims=True)
    return P


def Lam(P):
    return P.max(0).sum()


def sibson(pi, P, a):
    """Sibson alpha-mutual information I_alpha(pi, P) in bits."""
    pi = np.asarray(pi, float)
    if a == INF:
        sup = pi > 0
        return math.log2(P[sup].max(0).sum())
    if a == 1:
        q = pi @ P
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(P > 0, P * np.log2(P / q[None, :]), 0.0)
        return float(pi @ t.sum(1))
    G = ((pi[:, None] * P ** a).sum(0)) ** (1.0 / a)
    return a / (a - 1) * math.log2(G.sum())


def renyi_div(p, q, a):
    """D_alpha(p||q) in bits (finite alphabets)."""
    if a == INF:
        with np.errstate(divide="ignore"):
            r = np.where(p > 0, p / q, 0.0)
        return math.log2(r.max())
    if a == 1:
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(p > 0, p * np.log2(p / q), 0.0)
        return float(t.sum())
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(p > 0, p ** a * q ** (1 - a), 0.0)
    return math.log2(t.sum()) / (a - 1)


def softmax(z):
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


def blahut_arimoto(P, iters=3000):
    n = P.shape[0]
    pi = np.ones(n) / n
    for _ in range(iters):
        q = pi @ P
        with np.errstate(divide="ignore", invalid="ignore"):
            d = np.where(P > 0, P * np.log(P / q[None, :]), 0.0).sum(1)
        new = pi * np.exp(d)
        new /= new.sum()
        if np.abs(new - pi).max() < 1e-13:
            pi = new
            break
        pi = new
    return sibson(pi, P, 1), pi


def C_alpha(P, a, restarts=6):
    """Sibson/Renyi capacity C_alpha = max_pi I_alpha(pi,P) (lower estimate by optimisation)."""
    if a == INF:
        return math.log2(Lam(P))
    if a == 1:
        return blahut_arimoto(P)[0]
    n = P.shape[0]
    best = -INF
    starts = [np.zeros(n)] + [RNG.normal(size=n) * 2 for _ in range(restarts)]
    for z0 in starts:
        f = lambda z: -sibson(softmax(z), P, a)
        r = minimize(f, z0, method="Nelder-Mead" if n <= 2 else "BFGS",
                     options={"maxiter": 4000})
        best = max(best, -r.fun)
    # also try uniform and vertices
    for pi in [np.ones(n) / n] + list(np.eye(n)):
        best = max(best, sibson(pi, P, a))
    return best


def radius(P, a, restarts=4):
    """Csiszar radius min_Q max_x D_alpha(P_x||Q) (upper estimate; equals C_alpha)."""
    m = P.shape[1]
    best = INF
    starts = [np.log(P.mean(0) + 1e-12)] + [RNG.normal(size=m) for _ in range(restarts)]
    for z0 in starts:
        f = lambda z: max(renyi_div(P[i], softmax(z), a) for i in range(P.shape[0]))
        r = minimize(f, z0, method="Nelder-Mead", options={"maxiter": 20000, "xatol": 1e-10,
                                                            "fatol": 1e-12})
        best = min(best, r.fun)
    return best


def tensor(P, Q):
    return np.einsum("ij,kl->ikjl", P, Q).reshape(P.shape[0] * Q.shape[0], P.shape[1] * Q.shape[1])


def distinct_rows(P):
    return len({tuple(np.round(r, 12)) for r in P})


def bayes_value(pi, S, P):
    """s* = sum_o max_a sum_theta pi P S ;  S is |Theta| x |A|."""
    M = (pi[:, None] * P).T @ S  # |O| x |A|
    return M.max(1).sum()


def blind_value(pi, S):
    return (pi @ S).max()


ALPHAS = [1.0, 1.5, 2.0, 4.0, 10.0, INF]


# ---------------------------------------------------------------- Theorem A: axioms
def test_axioms():
    print("\n== Theorem A: additivity, garbling monotonicity, normalisation hold for every C_alpha ==")
    Id2 = np.eye(2)
    ok = all(abs(C_alpha(Id2, a) - 1) < 1e-6 for a in ALPHAS)
    check("A3 normalisation C_alpha(Id_2)=1 for all alpha", ok)
    # radius identity (duality check of the optimiser)
    gaps = []
    for _ in range(15):
        P = rand_channel(RNG.integers(2, 4), RNG.integers(2, 4))
        for a in [1.5, 2.0, 4.0]:
            gaps.append(radius(P, a) - C_alpha(P, a))
    check("Csiszar radius = max Sibson (optimiser duality gap)", min(gaps) > -1e-5 and max(gaps) < 1e-4,
          f"gap range [{min(gaps):.2e},{max(gaps):.2e}]")
    add_err = []
    for _ in range(25):
        P = rand_channel(RNG.integers(2, 4), RNG.integers(2, 4))
        Q = rand_channel(RNG.integers(2, 4), RNG.integers(2, 4))
        PQ = tensor(P, Q)
        for a in ALPHAS:
            add_err.append(abs(C_alpha(PQ, a) - C_alpha(P, a) - C_alpha(Q, a)))
    check("A1 additivity C_alpha(P x Q)=C_alpha(P)+C_alpha(Q)", max(add_err) < 1e-4,
          f"max err {max(add_err):.2e} over {len(add_err)} cases")
    RESULTS["additivity_max_err"] = max(add_err)
    mono = []
    for _ in range(40):
        P = rand_channel(RNG.integers(2, 5), RNG.integers(2, 5))
        K = rand_channel(P.shape[1], RNG.integers(2, 5))
        for a in ALPHAS:
            mono.append(C_alpha(P @ K, a) - C_alpha(P, a))
    check("A2 garbling monotone C_alpha(PK)<=C_alpha(P)", max(mono) < 1e-5,
          f"max increase {max(mono):.2e} over {len(mono)} cases")
    # distinct-row functional U = log #distinct rows
    okU = True
    for _ in range(200):
        P = rand_channel(RNG.integers(2, 4), RNG.integers(2, 4))
        P[RNG.integers(P.shape[0])] = P[0]
        Q = rand_channel(RNG.integers(2, 4), RNG.integers(2, 4))
        K = rand_channel(P.shape[1], 3)
        okU &= distinct_rows(tensor(P, Q)) == distinct_rows(P) * distinct_rows(Q)
        okU &= distinct_rows(P @ K) <= distinct_rows(P)
        okU &= Lam(P) <= distinct_rows(P) + 1e-12
    check("U=log #distinct rows: additive, monotone, normalised, >= log Lambda", okU)
    # monotonicity in alpha and the ordering C_1 <= C_alpha <= C_inf
    okord = True
    for _ in range(40):
        P = rand_channel(RNG.integers(2, 4), RNG.integers(2, 4))
        vals = [C_alpha(P, a) for a in ALPHAS]
        okord &= all(vals[i] <= vals[i + 1] + 1e-6 for i in range(len(vals) - 1))
    check("ordering C_1 <= C_1.5 <= C_2 <= C_4 <= C_10 <= C_inf", okord)


# ---------------------------------------------------------------- Battleship examples
def C_bec(beta, a, M=2):
    if a == INF:
        return math.log2(1 + beta * (M - 1))
    if a == 1:
        return beta * math.log2(M)
    t = (a - 1) / a
    return math.log2(1 - beta + beta * M ** t) / t


def C_bsc(eps, a):
    if a == INF:
        return 1 + math.log2(1 - eps)
    if a == 1:
        h = -eps * math.log2(eps) - (1 - eps) * math.log2(1 - eps)
        return 1 - h
    return 1 + math.log2((1 - eps) ** a + eps ** a) / (a - 1)


def bec(beta, M=2):
    P = np.zeros((M, M + 1))
    for i in range(M):
        P[i, i] = beta
        P[i, M] = 1 - beta
    return P


def bsc(eps):
    return np.array([[1 - eps, eps], [eps, 1 - eps]])


def test_battleship():
    print("\n== Battleship examples ==")
    out = {}
    # yes/no question and noiseless 3-outcome shot (miss/hit/sunk): alpha-family collapses
    shot = np.array([[1, 0, 0], [0, 1, 0], [0, 1, 0], [0, 0, 1]], float)  # 4 board states -> 3 outcomes
    vals_q = [C_alpha(np.eye(2), a) for a in ALPHAS]
    vals_s = [C_alpha(shot, a) for a in ALPHAS]
    check("noiseless yes/no question: C_alpha = 1 for all alpha", max(abs(v - 1) for v in vals_q) < 1e-5)
    check("noiseless 3-outcome shot: C_alpha = log2 3 for all alpha",
          max(abs(v - math.log2(3)) for v in vals_s) < 1e-4)
    # fogged shot: hit / miss / unseen  (binary erasure channel)
    beta = 0.6
    P = bec(beta)
    tab = {}
    for a in ALPHAS:
        num = C_alpha(P, a)
        tab[str(a)] = {"closed_form": C_bec(beta, a), "numeric": num}
    errs = [abs(v["closed_form"] - v["numeric"]) for v in tab.values()]
    check("fogged shot BEC(0.6): closed form C_alpha matches numeric", max(errs) < 1e-5,
          " ".join(f"a={k}:{v['closed_form']:.4f}" for k, v in tab.items()))
    out["fogged_shot_beta0.6"] = tab
    # lying spotter: binary symmetric channel eps = 0.1
    eps = 0.1
    Q = bsc(eps)
    tab2 = {}
    for a in ALPHAS:
        tab2[str(a)] = {"closed_form": C_bsc(eps, a), "numeric": C_alpha(Q, a)}
    errs = [abs(v["closed_form"] - v["numeric"]) for v in tab2.values()]
    check("lying spotter BSC(0.1): closed form C_alpha matches numeric", max(errs) < 1e-5,
          " ".join(f"a={k}:{v['closed_form']:.4f}" for k, v in tab2.items()))
    out["lying_spotter_eps0.1"] = tab2
    # order reversal and crossover alpha*
    rev = C_bsc(eps, 1) < C_bec(beta, 1) and C_bsc(eps, INF) > C_bec(beta, INF)
    lo, hi = 1.0001, 1000.0
    f = lambda a: C_bsc(eps, a) - C_bec(beta, a)
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    check("order reversal: C_1(spotter)<C_1(fog) but C_inf(spotter)>C_inf(fog)", rev,
          f"crossover alpha* = {lo:.4f}")
    out["crossover_alpha"] = lo
    # one-shot goal that beats Shannon: ship-here-or-not, uniform prior
    S = np.eye(2)
    pi = np.array([0.5, 0.5])
    g = math.log2(bayes_value(pi, S, P) / blind_value(pi, S))
    check("fogged shot: identification goal attains log(1+beta) > C_1 = beta",
          abs(g - math.log2(1 + beta)) < 1e-12 and g > beta, f"Gamma*={g:.4f} vs C_1={beta}")
    out["fog_identification_gain"] = g
    RESULTS["battleship"] = out


# ---------------------------------------------------------------- Theorem B
def Lam_k(P, k):
    n = P.shape[0]
    best = 0
    for T in itertools.combinations(range(n), min(k, n)):
        best = max(best, P[list(T)].max(0).sum())
    return best


def rand_goal(n, k):
    S = RNG.random((n, k))
    if RNG.random() < 0.5:
        S = (S < RNG.random()).astype(float)
    return S


def test_sup_goals():
    print("\n== Theorem B: operational characterisation of C_inf ==")
    viol, att, att_prior = 0.0, 0.0, 0.0
    for _ in range(3000):
        n, m, k = RNG.integers(2, 6), RNG.integers(2, 6), RNG.integers(1, 7)
        P = rand_channel(n, m, sparse=0.3 * RNG.random())
        pi = RNG.dirichlet(np.ones(n))
        S = rand_goal(n, k)
        s0 = blind_value(pi, S)
        if s0 <= 0:
            continue
        viol = max(viol, bayes_value(pi, S, P) / s0 / Lam(P) - 1)
    check("(i) s*/s0 <= Lambda over 3000 random goals/priors", viol < 1e-12, f"max excess {viol:.2e}")
    for _ in range(500):
        n, m = RNG.integers(2, 6), RNG.integers(2, 6)
        P = rand_channel(n, m)
        pi = np.ones(n) / n
        S = np.eye(n)
        att = max(att, abs(bayes_value(pi, S, P) / blind_value(pi, S) - Lam(P)))
        # fixed full-support prior: weighted identification S = (pi_min/pi_theta) 1[a=theta]
        pi2 = RNG.dirichlet(np.ones(n)) + 1e-3
        pi2 /= pi2.sum()
        S2 = np.diag(pi2.min() / pi2)
        att_prior = max(att_prior, abs(bayes_value(pi2, S2, P) / blind_value(pi2, S2) - Lam(P)))
    check("(i) identification + uniform prior attains Lambda", att < 1e-12)
    check("(ii) every full-support prior: weighted identification attains Lambda", att_prior < 1e-12)
    # (iii) k-action refinement
    vk, ak, tv = 0.0, 0.0, 0.0
    for _ in range(3000):
        n, m, k = RNG.integers(2, 6), RNG.integers(2, 6), RNG.integers(1, 5)
        P = rand_channel(n, m, sparse=0.3 * RNG.random())
        pi = RNG.dirichlet(np.ones(n) * 0.7)
        S = rand_goal(n, k)
        s0 = blind_value(pi, S)
        if s0 <= 0:
            continue
        vk = max(vk, bayes_value(pi, S, P) / s0 / Lam_k(P, k) - 1)
    for _ in range(500):
        n, m = RNG.integers(2, 6), RNG.integers(2, 6)
        k = RNG.integers(1, n + 1)
        P = rand_channel(n, m)
        T = max(itertools.combinations(range(n), k), key=lambda T: P[list(T)].max(0).sum())
        pi = np.zeros(n)
        pi[list(T)] = 1 / k
        S = np.zeros((n, k))
        for j, t in enumerate(T):
            S[t, j] = 1
        ak = max(ak, abs(bayes_value(pi, S, P) / blind_value(pi, S) - Lam_k(P, k)))
        tvmax = max(0.5 * np.abs(P[i] - P[j]).sum() for i in range(n) for j in range(n))
        tv = max(tv, abs(Lam_k(P, 2) - 1 - tvmax))
    check("(iii) k actions: s*/s0 <= Lambda_k (best k-row subchannel)", vk < 1e-12, f"max excess {vk:.2e}")
    check("(iii) Lambda_k attained by identification on the best k rows", ak < 1e-12)
    check("(iii) Lambda_2 = 1 + max pairwise total variation", tv < 1e-12)
    # (iv) for alpha < inf, C_alpha is not a valid one-shot bound; violation unbounded
    fam = []
    for a in [1.0, 2.0, 4.0]:
        rows = []
        for M in [2 ** 4, 2 ** 8, 2 ** 16, 2 ** 32]:
            b = 1 / math.log2(M) if a == 1 else M ** (-(a - 1) / a)
            rows.append({"M": M, "beta": b, "C_alpha": C_bec(b, a, M), "C_inf": C_bec(b, INF, M)})
        fam.append({"alpha": a, "rows": rows})
        ratio = [r["C_inf"] / r["C_alpha"] for r in rows]
        check(f"(iv) M-ary erasure family: C_inf/C_{a} unbounded", ratio[-1] > 3 * ratio[0],
              " ".join(f"{x:.2f}" for x in ratio))
    # numeric confirmation of closed form for M=4
    P4 = bec(0.3, 4)
    e = max(abs(C_alpha(P4, a) - C_bec(0.3, a, 4)) for a in [1.0, 2.0, 4.0])
    check("M-ary erasure closed form (M=4) matches optimiser", e < 1e-5, f"err {e:.1e}")
    RESULTS["unbounded_family"] = fam


# ---------------------------------------------------------------- Theorem C: alpha-control bound
def test_alpha_bound():
    print("\n== Theorem C: Gamma <= I_alpha(pi,P) + log(1/s)/(alpha-1) for every policy ==")
    worst = -INF
    count = 0
    for _ in range(3000):
        n, m, k = RNG.integers(2, 6), RNG.integers(2, 6), RNG.integers(2, 6)
        P = rand_channel(n, m, sparse=0.3 * RNG.random())
        pi = RNG.dirichlet(np.ones(n))
        S = rand_goal(n, k)
        s0 = blind_value(pi, S)
        if s0 <= 0:
            continue
        # random policy and Bayes policy
        Qr = RNG.dirichlet(np.ones(k), size=m)
        s_r = float(pi @ ((P @ Qr) * S).sum(1))
        s_b = bayes_value(pi, S, P)
        for s in [s_r, s_b]:
            if s <= 0:
                continue
            for a in [1.01, 1.5, 2.0, 4.0, 10.0, 100.0]:
                bound = sibson(pi, P, a) + math.log2(1 / s) / (a - 1)
                worst = max(worst, math.log2(s / s0) - bound)
                count += 1
    check("alpha-control bound on random systems", worst < 1e-9,
          f"max (Gamma - bound) = {worst:.2e} over {count} cases")
    RESULTS["alpha_bound_worst"] = worst
    # gap proposition: C_inf - C_alpha <= (log N - C_inf)/(alpha-1)
    wg = -INF
    for _ in range(60):
        n, m = RNG.integers(2, 5), RNG.integers(2, 5)
        P = rand_channel(n, m)
        cinf = math.log2(Lam(P))
        for a in [1.5, 2.0, 4.0, 10.0]:
            wg = max(wg, (cinf - C_alpha(P, a)) - (math.log2(n) - cinf) / (a - 1))
    check("gap bound C_inf - C_alpha <= (log|Theta| - C_inf)/(alpha-1)", wg < 1e-6, f"max excess {wg:.1e}")
    # s = 1 remark: perfectly reliable control bounded by every C_alpha, alpha > 0
    w1 = -INF
    found = 0
    for _ in range(20000):
        n, m, k = RNG.integers(2, 6), RNG.integers(2, 7), RNG.integers(2, 5)
        P = rand_channel(n, m, sparse=0.6)
        S = (RNG.random((n, k)) < 0.5).astype(float)
        pi = RNG.dirichlet(np.ones(n))
        if abs(bayes_value(pi, S, P) - 1) > 1e-12:
            continue
        s0 = blind_value(pi, S)
        if s0 >= 1 - 1e-12:
            continue
        found += 1
        for a in [0.1, 0.3, 0.5, 0.9]:
            w1 = max(w1, math.log2(1 / s0) - sibson(pi, P, a))
    check("s*=1 goals: log(1/s0) <= I_alpha for alpha in (0,1)", found > 20 and w1 < 1e-9,
          f"{found} goals with s*=1, max excess {w1:.1e}")


# ---------------------------------------------------------------- Theorem D: two levels
def test_two_levels():
    print("\n== Theorem D: two levels (C_inf any reliability, C_1 for fixed reliability) ==")
    beta = 0.6
    P = bec(beta)
    # (a) exact: sup over goals of n uses = n C_inf (multiplicativity of Lambda)
    okm = True
    Pn = P
    for n in range(2, 5):
        Pn = tensor(Pn, P)
        okm &= abs(Lam(Pn) - Lam(P) ** n) < 1e-9
    check("(a) Lambda(P^n) = Lambda(P)^n (n=2..4)", okm)
    # (b) converse curve: per-use bound min_alpha [C_alpha + log(1/sigma)/(n(alpha-1))]
    alphas = np.exp(np.linspace(np.log(1.0005), np.log(2000), 4000))
    curve = []
    for sigma in [0.5, 0.01]:
        for n in [1, 10, 100, 1000, 10 ** 4, 10 ** 6]:
            b = min([C_bec(beta, INF)] +
                    [C_bec(beta, a) + math.log2(1 / sigma) / (n * (a - 1)) for a in alphas])
            curve.append({"sigma": sigma, "n": n, "per_use_bound": b})
    print("   per-use reliable-control bound (fogged shot, beta=0.6; C_1=0.6, C_inf=%.4f):" % C_bec(beta, INF))
    for r in curve:
        print(f"     sigma={r['sigma']:<5} n={r['n']:<8} bound={r['per_use_bound']:.4f}")
    last = [r for r in curve if r["n"] == 10 ** 6]
    check("(b) converse bound -> C_1 as n grows", all(abs(r["per_use_bound"] - beta) < 0.01 for r in last))
    # exponent trade-off: s >= 2^{-n delta}  =>  rate <= min_alpha C_alpha + delta/(alpha-1)
    tr = []
    for delta in [0, 0.05, 0.1, 0.2, 0.4, 0.8, 1.6]:
        r = min(C_bec(beta, a) + delta / (a - 1) for a in alphas)
        tr.append({"delta": delta, "rate_bound": min(r, C_bec(beta, INF))})
    print("   success-exponent trade-off (s >= 2^{-n delta}):",
          " ".join(f"d={t['delta']}:{t['rate_bound']:.3f}" for t in tr))
    # BEC is exactly achievable at every delta? check the rate-0 endpoint and C_inf cap
    check("(b) trade-off interpolates C_1 (delta=0) .. C_inf", abs(tr[0]["rate_bound"] - beta) < 1e-3
          and tr[-1]["rate_bound"] <= C_bec(beta, INF) + 1e-12)
    # achievability illustration: identification of n erasure-coded bits with repetition code
    # (a valid but suboptimal code): prior uniform on 2 codewords of length n -> success 1-(1-beta)^n/2
    ach = []
    for n in [1, 5, 20]:
        s = 1 - 0.5 * (1 - beta) ** n
        ach.append({"n": n, "Gamma": math.log2(2 * s)})
    RESULTS["two_levels"] = {"converse_curve": curve, "tradeoff": tr, "repetition": ach}


if __name__ == "__main__":
    test_axioms()
    test_battleship()
    test_sup_goals()
    test_alpha_bound()
    test_two_levels()
    os.makedirs(os.path.join(os.path.dirname(__file__), "out"), exist_ok=True)
    with open(os.path.join(os.path.dirname(__file__), "out", "alpha_family.json"), "w") as f:
        json.dump(RESULTS, f, indent=1, default=float)
    print("\nFAILS:", FAILS if FAILS else "none")
    sys.exit(1 if FAILS else 0)
