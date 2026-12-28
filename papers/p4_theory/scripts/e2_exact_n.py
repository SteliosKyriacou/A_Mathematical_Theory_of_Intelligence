"""E2: exact n-component optimum with a HARD budget B = k n (joint adaptive DP over
all components, cross-component adaptivity allowed), versus the single-letter
D*(k) (one component, expected budget k).  Theorem 1 predicts
    V_n(kn)/n >= D*_{L}(k)   for every n  (L = kn depth cap is implied),
    V_n(kn)/n -> D*(k)       as n grows.
Also: excess-distortion success  max P(#errors <= t)  (Hamming) for small n.
Usage: python e2_exact_n.py
"""
import json, math, sys
from functools import lru_cache
import numpy as np
from p4lib import Component, hull_eval


def joint_value(comp, n, B):
    """min E[sum_j d_j]/n with at most B experiments in total (joint DP)."""
    ncell = len(comp.cells)
    zero = tuple([0] * ncell)
    bayes_cache = {}
    step_cache = {}
    def bayes(c):
        if c not in bayes_cache:
            bayes_cache[c] = comp.bayes(comp.post(c))
        return bayes_cache[c]
    def step(c, e):
        if (c, e) not in step_cache:
            step_cache[(c, e)] = comp.step(c, e)
        return step_cache[(c, e)]
    memo = {}
    def V(state, b):
        key = (state, b)
        if key in memo:
            return memo[key]
        best = sum(bayes(c) for c in state)
        if b > 0:
            seen = set()
            for i, c in enumerate(state):
                if c in seen:
                    continue
                seen.add(c)
                for e in range(len(comp.P)):
                    v = 0.0
                    for q, nc in step(c, e):
                        ns = tuple(sorted(state[:i] + (nc,) + state[i + 1:]))
                        v += q * V(ns, b - 1)
                    best = min(best, v)
        memo[key] = best
        return best
    return V(tuple([zero] * n), B) / n, len(memo)


def joint_excess(comp, n, B, t):
    """max P(#errors <= t) (Hamming; MAP actions), joint DP, budget B."""
    ncell = len(comp.cells)
    zero = tuple([0] * ncell)
    def err(c):
        return comp.bayes(comp.post(c))
    def pb_cdf(ps, t):
        dist = np.zeros(len(ps) + 1); dist[0] = 1
        for p in ps:
            dist[1:] = dist[1:] * (1 - p) + dist[:-1] * p
            dist[0] *= (1 - p)
        return float(dist[: t + 1].sum())
    memo = {}
    def V(state, b):
        key = (state, b)
        if key in memo:
            return memo[key]
        best = pb_cdf([err(c) for c in state], t)
        if b > 0:
            seen = set()
            for i, c in enumerate(state):
                if c in seen:
                    continue
                seen.add(c)
                for e in range(len(comp.P)):
                    v = 0.0
                    for q, nc in comp.step(c, e):
                        ns = tuple(sorted(state[:i] + (nc,) + state[i + 1:]))
                        v += q * V(ns, b - 1)
                    best = max(best, v)
        memo[key] = best
        return best
    return V(tuple([zero] * n), B)


if __name__ == "__main__":
    res = {}
    models = {}
    p = 0.2
    models["bsc0.2"] = Component([0.5, 0.5], [np.array([[1 - p, p], [p, 1 - p]])], np.array([[0, 1], [1, 0]]))
    # ternary cell (water / small ship / big ship), shot = hit/miss (noiseless), sonar = noisy type
    pi3 = [0.6, 0.25, 0.15]
    shot = np.array([[1, 0], [0, 1], [0, 1]], float)
    sonar = np.array([[0.7, 0.2, 0.1], [0.2, 0.6, 0.2], [0.1, 0.2, 0.7]])
    d3 = 1 - np.eye(3)
    models["ternary"] = Component(pi3, [shot, sonar], d3)
    for name, comp in models.items():
        res[name] = {}
        for k in [1, 2] if name == "bsc0.2" else [1]:
            nmax = 6 if name == "bsc0.2" else 4
            for n in range(1, nmax + 1):
                B = k * n
                v, ns = joint_value(comp, n, B)
                Dstar_L = hull_eval(comp.frontier(B), k)       # same depth cap: exact converse check
                Dstar = hull_eval(comp.frontier(30 if name == "bsc0.2" else 12), k)
                ok = v >= Dstar_L - 1e-9
                print(f"{name} k={k} n={n}: V_n/n={v:.6f}  D*_L(k)={Dstar_L:.6f}  D*(k)~{Dstar:.6f}  converse_ok={ok}  states={ns}")
                res[name][f"k{k}_n{n}"] = dict(Vn=v, DstarL=Dstar_L, Dstar=Dstar, ok=ok)
                sys.stdout.flush()
    # excess distortion (BSC 0.2, k=2): threshold at D*(2)
    comp = models["bsc0.2"]
    Dstar2 = hull_eval(comp.frontier(30), 2)
    print("D*(2) =", Dstar2)
    ex = {}
    for n in [2, 4, 6, 8]:
        row = {}
        for Dfrac in [0.05, 0.10, 0.15, 0.20, 0.30]:
            t = math.floor(Dfrac * n + 1e-9)
            row[Dfrac] = joint_excess(comp, n, 2 * n, t)
        ex[n] = row
        print("n", n, {k: round(v, 4) for k, v in row.items()}); sys.stdout.flush()
    res["excess_bsc0.2_k2"] = dict(Dstar=Dstar2, table=ex)
    json.dump(res, open("../results/e2_exact_n.json", "w"), indent=1, default=str)
