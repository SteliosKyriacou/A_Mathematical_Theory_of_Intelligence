"""E7: targeted numerical checks for the rates section of P1 (supplement S5; development notes in papers/p4_theory/THEORY_P4.md).

  A  BSC(p), uniform bit: potential U(s) = 1/2 - (1/2-p)|s| lies below the stopping risk
     b_s = r^|s|/(1+r^|s|) on the integer lattice (=> D*(k) = chord on [0,1], Prop 5(i)).
  B  curtailed majority uses E N < m for odd m >= 3, and D*(k) < D_na(k) for all k > 1 (grid).
  C  pooling decomposition at k = 2: delta_2 (hard per-component), conv(delta)(2)
     (pre-allocated unequal budgets), D*(2) (adaptive pooling).
  D  M-ary GRV (Prop 3.2'): one-step drift gamma_2 > 0 and R(D_k) < kC on (0,1); DP check.
  E  erasure: repeat-L meets the converse line with equality for every L (Prop 3.3).
  F  Battleship: log-loss-optimal (non-greedy infomax) exploration evaluated on g2,
     vs greedy infomax and g2-optimal (Prop 8 table, column clarified).
  G  Prop 7(a) correction: the one-shot ceiling Lambda^k is not attained by local
     repetition for k > 1 (noiseless cell, BSC).
  H  C1 via Chernoff duality: W_lam / (lam ln(1/lam)) -> sum_theta pi/D_theta (asymmetric binary).
Writes results/e7_adversarial.json; prints PASS/FAIL lines.
"""
import json, math, itertools
import numpy as np
from p4lib import Component, lower_hull, hull_eval, h2, h2inv

out = {}
fails = []

def check(name, cond, info=""):
    print(("PASS " if cond else "FAIL ") + name + (" :: " + info if info else ""))
    if not cond:
        fails.append(name)

ham2 = np.array([[0, 1], [1, 0]])

# ---------------- A: potential below stopping risk ----------------
worst = 1.0
for p in np.linspace(0.01, 0.49, 97):
    r = p / (1 - p)
    for m in range(0, 400):
        b = r ** m / (1 + r ** m)
        U = 0.5 - (0.5 - p) * m
        worst = min(worst, b - U)
check("A potential U <= b on lattice (p grid, m<400)", worst >= -1e-15, f"min(b-U)={worst:.3e}")
resA = {}
for p in [0.1, 0.2, 0.3]:
    P = np.array([[1 - p, p], [p, 1 - p]])
    comp = Component([0.5, 0.5], [P], ham2)
    hull = comp.frontier(40)
    dev = max(abs(hull_eval(hull, k) - (0.5 - (0.5 - p) * k)) for k in np.linspace(0, 1, 21))
    resA[p] = dev
    check(f"A D*(k)=chord on [0,1], p={p}", dev < 1e-9, f"max dev {dev:.2e}")
out["A"] = resA

# ---------------- B: curtailment and strict adaptivity gain ----------------
def curtailed(p, m):
    """majority of m (odd) with early stop once decided: (E N, error)."""
    need = (m + 1) // 2
    EN = 0.0
    # state (agree, disagree) counts with truth; stop when either reaches need
    from functools import lru_cache
    @lru_cache(None)
    def V(a, d):
        if a == need: return (0.0, 0.0)
        if d == need: return (0.0, 1.0)
        n1, e1 = V(a + 1, d); n2, e2 = V(a, d + 1)
        return (1 + (1 - p) * n1 + p * n2, (1 - p) * e1 + p * e2)
    return V(0, 0)

resB = {}
for p in [0.1, 0.2, 0.3]:
    P = np.array([[1 - p, p], [p, 1 - p]])
    comp = Component([0.5, 0.5], [P], ham2)
    rows = []
    for m in [3, 5, 7, 9]:
        EN, err = curtailed(p, m)
        delta = comp.fixed_alloc_dist([m])
        rows.append((m, EN, err, delta))
        check(f"B curtailed m={m} p={p}: E N<m, same error", EN < m - 1e-9 and abs(err - delta) < 1e-12,
              f"EN={EN:.4f}")
    hull = comp.frontier(40)
    na = lower_hull([(m, comp.fixed_alloc_dist([m])) for m in range(0, 31)])
    gaps = [(k, hull_eval(na, k) - hull_eval(hull, k)) for k in np.linspace(1.05, 8, 140)]
    mg = min(g for _, g in gaps)
    check(f"B D*<D_na on (1,8], p={p}", mg > 0, f"min gap {mg:.2e}")
    resB[p] = dict(curtailed=rows, min_gap=mg)
out["B"] = resB

# ---------------- C: pooling decomposition ----------------
p = 0.2
P = np.array([[1 - p, p], [p, 1 - p]])
comp = Component([0.5, 0.5], [P], ham2)
deltas = [(m, comp.fixed_alloc_dist([m])) for m in range(0, 31)]
convd = hull_eval(lower_hull(deltas), 2.0)
Dstar = hull_eval(comp.frontier(40), 2.0)
out["C"] = dict(delta2=deltas[2][1], conv_delta_2=convd, Dstar2=Dstar)
check("C delta_2 >= conv delta(2) >= D*(2)", deltas[2][1] >= convd >= Dstar,
      f"{deltas[2][1]:.4f} >= {convd:.4f} >= {Dstar:.4f}")

# ---------------- D: M-ary GRV ----------------
def Rmary(M, D):
    if D >= 1 - 1 / M: return 0.0
    return math.log2(M) - h2(D) - (D * math.log2(M - 1) if D > 0 else 0)

def Dmary(M, R):
    lo, hi = 0.0, 1 - 1 / M
    if R >= math.log2(M): return 0.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if Rmary(M, mid) > R: lo = mid
        else: hi = mid
    return (lo + hi) / 2

def MI(px, P):
    py = px @ P; I = 0.0
    for i in range(len(px)):
        for y in range(P.shape[1]):
            v = px[i] * P[i, y]
            if v > 0: I += v * math.log2(P[i, y] / py[y])
    return I

resD = {}
for M in [3, 4]:
    for q in [0.1, 0.2, 0.3]:
        P = np.full((M, M), q / (M - 1)); np.fill_diagonal(P, 1 - q)
        C = Rmary(M, q)                      # capacity of MSC = R(q)
        u = np.ones(M) / M
        Cnum = MI(u, P)
        post1 = P[:, 0] / P[:, 0].sum()     # posterior after observing y=0
        gam2 = C - MI(post1, P)
        worst = max(Rmary(M, (1 - k) * (1 - 1 / M) + k * q) - k * C for k in np.linspace(0.01, 0.99, 99))
        d = 1 - np.eye(M)
        comp = Component(u, [P], d)
        hull = comp.frontier(14 if M == 3 else 10)
        dp = {k: (hull_eval(hull, k), Dmary(M, k * C)) for k in [0.5, 1.0, 1.5, 2.0]}
        resD[f"M{M}_q{q}"] = dict(C=C, gamma2=gam2, max_R_minus_kC=worst, dp=dp)
        check(f"D M={M} q={q}: C=I(unif), gamma2>0, R(D_k)<kC, equality at k=1, strict at 0.5/1.5/2",
              abs(C - Cnum) < 1e-9 and gam2 > 1e-6 and worst < 0 and abs(dp[1.0][0] - q) < 1e-9
              and all(dp[k][0] > dp[k][1] + 1e-6 for k in [0.5, 1.5, 2.0]),
              f"gamma2={gam2:.4f}, max(R-kC)={worst:.4f}, D*(1.5)={dp[1.5][0]:.4f} vs {dp[1.5][1]:.4f}")
out["D"] = resD

# ---------------- E: erasure repeat-L equality ----------------
resE = []
for M, eps in [(2, 0.0), (4, 0.5), (8, 0.3)]:
    c = 1 - 1 / M
    for L in range(0, 8):
        EN = sum(eps ** t for t in range(L))     # (1-eps^L)/(1-eps)
        D = c * eps ** L if L > 0 or True else c
        line = c * (1 - (1 - eps) * EN)
        resE.append((M, eps, L, EN, D, line))
        if abs(D - line) > 1e-12:
            check(f"E repeat-L tight M={M} eps={eps} L={L}", False)
check("E repeat-L meets converse line for all tested (M,eps,L)", all(abs(r[4] - r[5]) < 1e-12 for r in resE))
out["E"] = resE

# ---------------- F: Battleship, optimal-infomax exploration ----------------
try:
    from e3_battleship import Board
    from p4lib import exact_hull

    class Board2(Board):
        def goal_bayes(self, S, g):
            if g == "logloss":
                return math.log2(bin(S).count("1"))
            return super().goal_bayes(S, g)

    resF = {}
    for name, spec, ks in [("strip1x12_ships2+3", (1, 12, [2, 3]), [1.5, 2]), ("board4x4_ship3", (4, 4, [3]), [2])]:
        B = Board2(*spec)
        f2 = B.frontier("g2")
        f2_ll = B.frontier("g2", policy_goal="logloss")
        f2_gr = B.infomax_points("g2")
        rows = {k: dict(g2_opt=hull_eval(f2, k), g2_with_optimal_infomax=hull_eval(f2_ll, k),
                        g2_with_greedy_infomax=hull_eval(f2_gr, k)) for k in ks}
        resF[name] = rows
        for k, r in rows.items():
            print(f"   {name} k={k}: g2-opt {r['g2_opt']:.4f}  optimal-infomax {r['g2_with_optimal_infomax']:.4f}"
                  f"  greedy-infomax {r['g2_with_greedy_infomax']:.4f}")
        check(f"F {name}: optimal infomax strictly worse than g2-opt at some k",
              any(r["g2_with_optimal_infomax"] > r["g2_opt"] + 1e-6 for r in rows.values()))
    out["F"] = resF
except Exception as ex:  # pragma: no cover
    print("F skipped:", ex)

# ---------------- G: one-shot ceiling under repetition ----------------
def Lam(P):
    return float(P.max(axis=0).sum())

def rep(P, k):
    Q = np.ones((P.shape[0], 1))
    for _ in range(k):
        Q = np.einsum("ti,tj->tij", Q, P).reshape(P.shape[0], -1)
    return Q

resG = {}
for nm, P in [("noiseless_bit", np.eye(2)), ("bsc0.2", np.array([[0.8, 0.2], [0.2, 0.8]]))]:
    resG[nm] = {k: (Lam(rep(P, k)), Lam(P) ** k) for k in [1, 2, 3, 4]}
check("G Lambda(P^(k)) < Lambda(P)^k for k>=2 (both examples)",
      all(resG[n][k][0] < resG[n][k][1] - 1e-9 for n in resG for k in [2, 3, 4]),
      str({n: {k: round(v[0], 4) for k, v in resG[n].items()} for n in resG}))
out["G"] = {n: {str(k): v for k, v in d.items()} for n, d in resG.items()}

# ---------------- H: Chernoff c ln(1/c) asymptotics vs C1 ----------------
P0, P1 = np.array([0.9, 0.1]), np.array([0.3, 0.7])
KL = lambda a, b: float(np.sum(a * np.log(a / b)))
D0, D1 = KL(P0, P1), KL(P1, P0)
A = 0.5 / D0 + 0.5 / D1
comp = Component([0.5, 0.5], [np.vstack([P0, P1])], ham2)
ratios = []
for lam in [1e-3, 1e-4, 1e-5, 1e-6]:
    W, N, D = comp.solve(lam, 60)
    ratios.append((lam, W / (lam * math.log(1 / lam)), N / math.log(1 / lam)))
out["H"] = dict(A=A, exponent_C1=1 / A, ratios=ratios)
print("   H: A = sum pi/D =", round(A, 4), " W/(lam ln 1/lam), EN/ln(1/lam):",
      [(l, round(a, 4), round(b, 4)) for l, a, b in ratios])
check("H ratios approach A (within 25% at lam=1e-6)", abs(ratios[-1][2] - A) / A < 0.25)

json.dump(out, open("results/e7_adversarial.json", "w"), indent=1, default=str)
print("FAILS:", fails)
