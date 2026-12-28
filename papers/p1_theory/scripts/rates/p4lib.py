"""Core numerics for the rates section of P1 (Section "Rates in an Uncooperative World"; supplement S5).

Single component: theta ~ pi on finite Theta; menu of experiments e with channel
P[e][theta, y]; distortion d[theta, a].  A sequential (adaptive) strategy picks
experiments one at a time, stops, and outputs a Bayes action.  Since the
posterior depends only on the outcome counts c[(e,y)], states are count tuples.

D*(k) = inf { E d : strategy with E[N] <= k }  is the lower convex envelope of
the (E N, E d) pairs of Lagrangian-optimal strategies (min E d + lam E N),
computed here with a depth cap L (so the computed curve is an UPPER bound on
D*, converging as L grows).

Everything is in bits (log base 2).
"""
from __future__ import annotations
import itertools, math
from functools import lru_cache
import numpy as np


class Component:
    def __init__(self, prior, exps, dist):
        self.pi = np.asarray(prior, float)
        self.P = [np.asarray(p, float) for p in exps]  # each |Theta| x |Y_e|
        self.d = np.asarray(dist, float)               # |Theta| x |A|
        self.cells = [(e, y) for e, p in enumerate(self.P) for y in range(p.shape[1])]
        self.cell_index = {c: i for i, c in enumerate(self.cells)}
        with np.errstate(divide="ignore"):
            self.logP = [np.log(p) for p in self.P]

    # --- posterior from counts -------------------------------------------
    def post(self, counts):
        lw = np.log(self.pi + 1e-300).copy()
        for i, c in enumerate(counts):
            if c:
                e, y = self.cells[i]
                lw = lw + c * self.logP[e][:, y]
        lw -= lw.max()
        w = np.exp(lw)
        return w / w.sum()

    def bayes(self, p):
        """posterior expected distortion of the Bayes action"""
        return float((p @ self.d).min())

    def step(self, counts, e):
        """list of (prob, new_counts) for running experiment e"""
        p = self.post(counts)
        py = p @ self.P[e]
        out = []
        for y, q in enumerate(py):
            if q > 1e-15:
                nc = list(counts); nc[self.cell_index[(e, y)]] += 1
                out.append((q, tuple(nc)))
        return out

    def info(self, counts, e):
        """I(theta; Y_e | state) in bits"""
        p = self.post(counts)
        py = p @ self.P[e]
        I = 0.0
        for th in range(len(p)):
            for y in range(self.P[e].shape[1]):
                v = p[th] * self.P[e][th, y]
                if v > 0:
                    I += v * math.log2(self.P[e][th, y] / py[y])
        return I

    # --- Lagrangian DP ------------------------------------------------------
    def solve(self, lam, L, allowed=None):
        """min E[d + lam N] with depth cap L.  Returns (W, EN, Ed) at the root.
        allowed: optional list of experiment indices."""
        allowed = list(range(len(self.P))) if allowed is None else allowed
        memo = {}
        def V(counts, depth):
            key = counts
            if key in memo:
                return memo[key]
            p = self.post(counts)
            stop = self.bayes(p)
            best = (stop, 0.0, stop)
            if depth < L:
                for e in allowed:
                    W = lam; N = 1.0; D = 0.0
                    for q, nc in self.step(counts, e):
                        w2, n2, d2 = V(nc, depth + 1)
                        W += q * w2; N += q * n2; D += q * d2
                    if W < best[0] - 1e-13:
                        best = (W, N, D)
            memo[key] = best
            return best
        root = tuple([0] * len(self.cells))
        return V(root, 0)

    def frontier(self, L, lams=None, allowed=None):
        if lams is None:
            return exact_hull(lambda l: self.solve(l, L, allowed)[1:])
        if lams is None:
            lams = np.concatenate([[0.0], np.logspace(-6, 1, 220)])
        pts = set()
        for lam in lams:
            W, N, D = self.solve(lam, L, allowed)
            pts.add((round(N, 12), D))
        return lower_hull(sorted(pts))

    # --- nonadaptive fixed allocation ---------------------------------------
    def fixed_alloc_dist(self, alloc):
        """Bayes distortion when experiment e is run alloc[e] times (non-adaptively)."""
        # enumerate count vectors per experiment
        per = []
        for e, m in enumerate(alloc):
            ny = self.P[e].shape[1]
            vecs = [v for v in itertools.product(range(m + 1), repeat=ny) if sum(v) == m]
            per.append(vecs)
        tot = 0.0
        for combo in itertools.product(*per):
            # joint probability of counts for each theta (with multinomial coeff)
            w = self.pi.copy()
            for e, v in enumerate(combo):
                m = sum(v)
                coef = math.factorial(m)
                for c in v:
                    coef //= math.factorial(c)
                w = w * coef * np.prod(self.P[e] ** np.array(v), axis=1)
            # sum_theta w(theta) d(theta,a) minimised over a
            tot += float((w @ self.d).min())
        return tot


def lower_hull(pts):
    """lower convex hull of points (x,y) sorted by x; returns list of vertices."""
    pts = sorted(set(pts))
    # keep, for each x, min y
    best = {}
    for x, y in pts:
        best[x] = min(y, best.get(x, 1e9))
    pts = sorted(best.items())
    hull = []
    for p in pts:
        while len(hull) >= 2:
            (x1, y1), (x2, y2) = hull[-2], hull[-1]
            if (x2 - x1) * (p[1] - y1) - (y2 - y1) * (p[0] - x1) <= 1e-15:
                hull.pop()
            else:
                break
        hull.append(p)
    # keep only the decreasing part (more budget never hurts)
    out = []
    for p in hull:
        if not out or p[1] < out[-1][1] - 1e-15:
            out.append(p)
    return out


def hull_eval(hull, k):
    if k <= hull[0][0]:
        return hull[0][1] if k >= hull[0][0] - 1e-12 else float("nan")
    for (x1, y1), (x2, y2) in zip(hull, hull[1:]):
        if x1 <= k <= x2:
            return y1 + (y2 - y1) * (k - x1) / (x2 - x1)
    return hull[-1][1]


# --- classical information-theoretic functions ---------------------------
def h2(p):
    return 0.0 if p <= 0 or p >= 1 else -p * math.log2(p) - (1 - p) * math.log2(1 - p)


def h2inv(v):
    if v <= 0:
        return 0.0
    if v >= 1:
        return 0.5
    lo, hi = 0.0, 0.5
    for _ in range(100):
        mid = (lo + hi) / 2
        if h2(mid) < v:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def capacity(P, iters=3000):
    """Blahut-Arimoto capacity (bits) and optimal input of channel P[x,y]."""
    P = np.asarray(P, float)
    nx = P.shape[0]
    r = np.ones(nx) / nx
    for _ in range(iters):
        q = r @ P
        with np.errstate(divide="ignore", invalid="ignore"):
            D = np.nansum(np.where(P > 0, P * np.log2(P / q), 0.0), axis=1)
        r = r * np.exp2(D); r /= r.sum()
    q = r @ P
    D = np.nansum(np.where(P > 0, P * np.log2(P / q), 0.0), axis=1)
    return float(r @ D), r


def mutual_info(p, P):
    P = np.asarray(P, float); q = p @ P
    v = 0.0
    for x in range(P.shape[0]):
        for y in range(P.shape[1]):
            if p[x] > 0 and P[x, y] > 0:
                v += p[x] * P[x, y] * math.log2(P[x, y] / q[y])
    return v


def rd_curve(pi, d, betas=None, iters=1500):
    """Blahut-Arimoto rate-distortion points (D, R) in bits for prior pi, distortion d."""
    pi = np.asarray(pi, float); d = np.asarray(d, float)
    if betas is None:
        betas = np.logspace(-2, 2.5, 160)
    pts = []
    na = d.shape[1]
    for b in betas:
        qa = np.ones(na) / na
        for _ in range(iters):
            A = qa[None, :] * np.exp(-b * d)
            Q = A / A.sum(1, keepdims=True)
            qa = pi @ Q
        D = float((pi[:, None] * Q * d).sum())
        with np.errstate(divide="ignore", invalid="ignore"):
            R = float(np.nansum(np.where(Q > 0, pi[:, None] * Q * np.log2(Q / qa[None, :]), 0)))
        pts.append((D, R))
    return sorted(pts)


def dist_rate(rd_pts, R, Dmax):
    """distortion-rate function D(R) from BA points (interpolated, convex)."""
    pts = sorted(rd_pts, key=lambda t: t[1])  # by rate
    if R <= 0:
        return Dmax
    if R >= pts[-1][1]:
        return pts[-1][0]
    prev = (Dmax, 0.0)
    for D, r in pts:
        if r >= R:
            D0, r0 = prev
            return D0 + (D - D0) * (R - r0) / (r - r0) if r > r0 else D
        prev = (D, r)
    return pts[-1][0]


def exact_hull(solve, lam_big=1e3, tol=1e-12, max_calls=20000):
    """Exact lower convex hull of {(E N, E d)} over strategies, by slope bisection
    (Eisner-Severance): solve(lam) must return (N, D) of a minimiser of D + lam N."""
    A = solve(lam_big)          # few/no experiments
    B = solve(0.0)              # max experiments (depth cap)
    pts = {A, B}
    calls = [2]
    def rec(A, B):
        if B[0] - A[0] < 1e-12 or calls[0] > max_calls:
            return
        lam = (A[1] - B[1]) / (B[0] - A[0])
        if lam <= 0:
            return
        Pn = solve(lam); calls[0] += 1
        if Pn[1] + lam * Pn[0] < A[1] + lam * A[0] - tol:
            pts.add(Pn)
            rec(A, Pn); rec(Pn, B)
    rec(A, B)
    return lower_hull(sorted(pts))
