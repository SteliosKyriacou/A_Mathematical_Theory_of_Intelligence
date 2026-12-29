"""Oracle (simulator) calls: adaptive transcript counts vs the Littlestone-Sauer bound.

Checks, by exhaustive dynamic programming on small finite classes F of functions X -> [m]:
  (L1) N_F(k) := max over adaptive k-query strategies of #distinct transcripts over F
       satisfies N_F(k) <= sum_{i<=d} C(k,i) (m-1)^i, d = (multiclass) Littlestone dim of F.
  (L2) equality for the d-sparse class {indicators of sets of size <= d} on k points.
  (L3) needle / Lipschitz-bump class: the exact Bayes value of an eps-optimisation goal with
       k exact queries is (k+1)/N, i.e. Gamma*_k = log2(k+1) (= R_sim(k)), for every k < N.
Writes ../results/littlestone.json.  Run from this directory.
"""
import itertools, json, math, random
from functools import lru_cache

random.seed(1)


def sauer(k, d, m):
    if d < 0:
        return 0
    return sum(math.comb(k, i) * (m - 1) ** i for i in range(0, min(d, k) + 1))


def make_tools(F, nX, m):
    F = tuple(F)

    @lru_cache(maxsize=None)
    def ldim(S):  # S: frozenset of indices into F
        if not S:
            return -1
        best = 0
        for x in range(nX):
            parts = {}
            for i in S:
                parts.setdefault(F[i][x], set()).add(i)
            if len(parts) < 2:
                continue
            ds = sorted((ldim(frozenset(p)) for p in parts.values()), reverse=True)
            best = max(best, 1 + ds[1])  # two branches with distinct labels; take the 2 best
        return best

    @lru_cache(maxsize=None)
    def leaves(S, k):
        if not S:
            return 0
        if k == 0 or len(S) == 1:
            return 1
        best = 1
        for x in range(nX):
            parts = {}
            for i in S:
                parts.setdefault(F[i][x], set()).add(i)
            if len(parts) < 2:
                continue
            best = max(best, sum(leaves(frozenset(p), k - 1) for p in parts.values()))
        return best

    return ldim, leaves


def check_random(trials, nX, m, maxk):
    worst, eq, viol, rows = 0.0, 0, 0, []
    allf = list(itertools.product(range(m), repeat=nX))
    for t in range(trials):
        size = random.randint(2, min(len(allf), 24))
        F = random.sample(allf, size)
        ldim, leaves = make_tools(F, nX, m)
        S = frozenset(range(len(F)))
        d = ldim(S)
        for k in range(1, maxk + 1):
            N = leaves(S, k)
            B = sauer(k, d, m)
            B2 = min(B, len(F))
            if N > B:
                viol += 1
            if N == B:
                eq += 1
            worst = max(worst, N / B)
            rows.append((len(F), d, k, N, B, B2))
    return dict(trials=trials, nX=nX, m=m, maxk=maxk, violations=viol, equalities=eq,
                max_ratio_N_over_bound=worst, n_checks=len(rows))


def sparse_class(k, d):
    F = [tuple(1 if i in s else 0 for i in range(k))
         for r in range(d + 1) for s in itertools.combinations(range(k), r)]
    ldim, leaves = make_tools(F, k, 2)
    S = frozenset(range(len(F)))
    return dict(k=k, d=d, ldim=ldim(S), N=leaves(S, k), bound=sauer(k, d, 2), size=len(F))


def needle_value(N, r, k):
    """1-D Lipschitz bumps: grid of N*r points, f_j = triangular bump of height r on cell j
    (exact integer values), goal: output x with f_j(x) >= max f_j - eps, eps < r (so x in cell j
    with f_j(x) > 0 ... we take eps = r-1: only the peak and its neighbours qualify).
    Worlds j uniform.  Exact Bayes value with k adaptive exact queries by DP."""
    X = N * r
    centre = [j * r + r // 2 for j in range(N)]

    def f(j, x):
        return max(0, r - abs(x - centre[j])) if j * r <= x < (j + 1) * r else 0

    eps = r - 1
    good = [[f(j, x) >= r - eps for x in range(X)] for j in range(N)]

    @lru_cache(maxsize=None)
    def V(S, kk):  # unnormalised (count of worlds won)
        stop = max(sum(good[j][x] for j in S) for x in range(X))
        if kk == 0 or len(S) <= 1:
            return stop if S else 0
        best = stop
        for x in range(X):
            parts = {}
            for j in S:
                parts.setdefault(f(j, x), []).append(j)
            if len(parts) < 2:
                continue
            best = max(best, sum(V(frozenset(p), kk - 1) for p in parts.values()))
        return best

    s0 = V(frozenset(range(N)), 0) / N
    sk = V(frozenset(range(N)), k) / N
    return s0, sk


if __name__ == "__main__":
    out = {}
    out["random_binary"] = check_random(300, 5, 2, 5)
    out["random_ternary"] = check_random(200, 4, 3, 4)
    out["sparse"] = [sparse_class(k, d) for k, d in [(4, 1), (5, 2), (6, 2), (6, 3), (7, 2)]]
    nd = []
    for N in (6, 9):
        for k in range(0, N):
            s0, sk = needle_value(N, 3, k)
            nd.append(dict(N=N, k=k, s0=s0, s_star=sk, predicted=min(1, (k + 1) / N),
                           Gamma_star=math.log2(sk / s0), log2_k1=math.log2(k + 1)))
    out["needle"] = nd
    ok = (out["random_binary"]["violations"] == 0 and out["random_ternary"]["violations"] == 0
          and all(r["N"] == r["bound"] for r in out["sparse"])
          and all(abs(r["s_star"] - r["predicted"]) < 1e-12 for r in nd))
    out["PASS"] = ok
    print(json.dumps({k: v for k, v in out.items() if k != "needle"}, indent=1))
    print("needle (N,k,s*,(k+1)/N):", [(r["N"], r["k"], round(r["s_star"], 4), round(r["predicted"], 4)) for r in nd])
    print("PASS" if ok else "FAIL")
    json.dump(out, open("../results/littlestone.json", "w"), indent=1)
