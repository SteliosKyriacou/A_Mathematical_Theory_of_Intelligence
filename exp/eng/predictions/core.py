"""Shared machinery for the two theory-prediction tests on the engineering families.

A finite decision problem with deterministic experiments:
  w    (N,)    prior weights over worlds (sum 1)
  S    (A, N)  bool, design a succeeds in world theta
  OBS  (E, N)  int, outcome code of experiment e in world theta
Policies choose experiments from the posterior (= prior restricted to the consistent set C).
  info : maximise the Shannon entropy of the outcome = expected information gain about theta (deterministic
         experiments), ties -> lowest index                                     ("learn the world")
  goal : maximise the expected posterior-optimal success after the experiment (one-step lookahead on the
         final score), ties -> higher entropy, then lowest index               (goal-directed)
  goalp: as goal, ties -> lowest index only                                   (pure goal-directed)
  random: uniformly random distinct experiments (non-adaptive), Monte Carlo over orders
Policies whose choice does not depend on the remaining budget are evaluated for every K in one exact
recursion over the decision tree (s_K = sum over depth-K nodes of max_a sum_{theta in node} w S).
V(L) (P1, Theorem value-of-r-bits) for 0/1 gains is the max-coverage LP relaxation
  V(L) = max sum_theta pi_theta z_theta  s.t. z_theta <= sum_{a: S(theta,a)=1} m_a, z <= 1, 0 <= m <= 1, sum m <= L
(checked against the full LP of P1 eq. (valuelp) in check_lp()).
"""
import math

import numpy as np
import scipy.sparse as sp
from scipy.optimize import linprog


# ----------------------------------------------------------------------------- small utilities
def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def mean_ci(x, z=1.96):
    x = np.asarray(x, float)
    m = float(x.mean())
    se = float(x.std(ddof=1) / math.sqrt(len(x))) if len(x) > 1 else 0.0
    return m, (m - z * se, m + z * se), se


def boot_ci(x, n=4000, seed=0, stat=np.mean):
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    b = np.array([stat(x[rng.integers(0, len(x), len(x))]) for _ in range(n)])
    return float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))


def least_concave_majorant(x, y):
    """Upper concave envelope of points (x sorted ascending). Returns envelope values at x."""
    pts = []
    for xi, yi in zip(x, y):
        while len(pts) >= 2:
            (x1, y1), (x2, y2) = pts[-2], pts[-1]
            if (y2 - y1) * (xi - x1) <= (yi - y1) * (x2 - x1):
                pts.pop()
            else:
                break
        pts.append((xi, yi))
    px, py = zip(*pts)
    return np.interp(x, px, py)


# ----------------------------------------------------------------------------- finite problem
def prune_dominated(S, ntop=400, chunk=2000):
    """Remove designs whose success set is a strict subset of one of the ntop most successful designs
    (exact: max over designs of any cell sum is unchanged)."""
    cnt = S.sum(1)
    order = np.argsort(-cnt, kind="stable")
    S = S[order]
    cnt = cnt[order]
    nb = (S.shape[1] + 63) // 64 * 64
    Sp = np.zeros((len(S), nb), bool)
    Sp[:, :S.shape[1]] = S
    P = np.packbits(Sp, axis=1).view(np.uint64)                 # (A, words)
    T = P[:ntop]
    dom = np.zeros(len(S), bool)
    for s in range(0, len(S), chunk):
        X = P[s:s + chunk]
        sub = ((X[:, None, :] & ~T[None, :, :]) == 0).all(2)    # X subset of T_t
        sub &= cnt[s:s + chunk, None] < cnt[None, :ntop]       # strict (rows are unique)
        dom[s:s + chunk] = sub.any(1)
    return S[~dom]


class Problem:
    def __init__(self, w, S, OBS, name="", prune=True):
        self.w = np.asarray(w, np.float64)
        self.w = self.w / self.w.sum()
        S = np.asarray(S, bool)
        keep = S.any(1)
        # dedupe success rows (identical success sets); keep one all-fail design implicitly (value 0)
        Su = np.unique(S[keep], axis=0) if keep.any() else np.zeros((1, S.shape[1]), bool)
        if prune and len(Su) > 500:
            Su = prune_dominated(Su)
        self.S = Su
        self.Sf = Su.astype(np.float32)
        self.OBS = np.asarray(OBS)
        self.E = self.OBS.shape[0]
        self.name = name
        self.N = len(self.w)

    # value of the posterior-optimal design on node C (unnormalized: prior mass of success)
    def node_value(self, C):
        if len(C) == 0:
            return 0.0
        return float((self.Sf[:, C] @ self.w[C].astype(np.float32)).max())

    def entropies(self, C, exps=None):
        O = self.OBS[:, C] if exps is None else self.OBS[np.ix_(exps, C)]
        wc = self.w[C] / self.w[C].sum()
        H = np.zeros(O.shape[0])
        order = np.argsort(O, axis=1, kind="stable")
        so = np.take_along_axis(O, order, 1)
        sw = wc[order]
        new = np.ones_like(so, bool)
        new[:, 1:] = so[:, 1:] != so[:, :-1]
        gid = np.cumsum(new, 1) - 1
        for i in range(O.shape[0]):
            p = np.bincount(gid[i], weights=sw[i])
            p = p[p > 0]
            H[i] = -(p * np.log2(p)).sum()
        return H

    def lookahead(self, C, exps=None, chunk=None):
        """For every experiment: sum over outcome cells of max_a sum_{theta in cell} w S  (one-step value)."""
        ex = np.arange(self.E) if exps is None else np.asarray(exps)
        if len(C) == 0:
            return np.zeros(len(ex))
        wc = self.w[C].astype(np.float32)
        rows = np.flatnonzero(self.S[:, C].any(1))
        if len(rows) == 0:
            return np.zeros(len(ex))
        SC = np.unique(self.S[np.ix_(rows, C)], axis=0).astype(np.float32) * wc[None, :]   # (A'', n)
        n = len(C)
        out = np.zeros(len(ex))
        if chunk is None:
            chunk = max(1, int(4e7 // max(1, SC.shape[0] * min(n, 64))))
        for s0 in range(0, len(ex), chunk):
            e = ex[s0:s0 + chunk]
            O = self.OBS[np.ix_(e, C)].astype(np.int64)
            key = (np.arange(len(e), dtype=np.int64)[:, None] << 32) + (O - O.min())
            u, inv = np.unique(key.ravel(), return_inverse=True)
            G = len(u)
            M = sp.csr_matrix((np.ones(len(e) * n, np.float32), (np.tile(np.arange(n), len(e)), inv)),
                              shape=(n, G))
            T = (M.T @ SC.T)                                   # (G, A'')
            cellmax = np.asarray(T.max(1)).ravel()
            owner = (u >> 32).astype(np.int64)
            out[s0:s0 + len(e)] = np.bincount(owner, weights=cellmax, minlength=len(e))
        return out

    def choose(self, kind, C, asked):
        if kind == "info":
            H = self.entropies(C)
            return int(np.argmax(H))
        if kind in ("goal", "goalp"):
            v = self.lookahead(C)
            vmax = v.max()
            cand = np.flatnonzero(v >= vmax - 1e-9 * max(1.0, abs(vmax)))
            if kind == "goalp" or len(cand) == 1:
                return int(cand[0])
            H = self.entropies(C, cand)
            return int(cand[int(np.argmax(H))])
        raise ValueError(kind)

    def _best_row(self, C):
        v = self.Sf[:, C] @ self.w[C].astype(np.float32)
        return int(np.argmax(v))

    def tree(self, kind, Kmax, C=None, depth=0, acc=None, leaves=None, asked=(), succ=None):
        """Exact recursion; returns (s[0..Kmax], number of nodes at each depth). If succ (Kmax+1, N) bool is
        given, succ[d, theta] records whether the posterior-optimal design at depth d succeeds on theta."""
        if acc is None:
            acc = np.zeros(Kmax + 1)
            leaves = np.zeros(Kmax + 1, int)
            C = np.arange(self.N)
        acc[depth] += self.node_value(C)
        leaves[depth] += 1
        if succ is not None:
            succ[depth, C] = self.S[self._best_row(C), C]
        if depth == Kmax:
            return acc, leaves
        if len(C) == 1:   # nothing left to learn: value is constant below
            for d in range(depth + 1, Kmax + 1):
                acc[d] += self.node_value(C)
                leaves[d] += 1
                if succ is not None:
                    succ[d, C] = succ[depth, C]
            return acc, leaves
        q = self.choose(kind, C, asked)
        codes = self.OBS[q, C]
        for c in np.unique(codes):
            self.tree(kind, Kmax, C[codes == c], depth + 1, acc, leaves, asked + (q,), succ)
        return acc, leaves

    def plan_value(self, seq, C=None):
        """Values s_k (k = 0..len(seq)) of a fixed (non-adaptive) experiment sequence, exact over the prior.
        Also returns the number of nonempty cells (realized revelation factor) at each k."""
        C = np.arange(self.N) if C is None else C
        lab = np.zeros(len(C), np.int64)
        vals, cells = [], []
        for k in range(len(seq) + 1):
            if k > 0:
                o = self.OBS[seq[k - 1], C].astype(np.int64)
                _, lab = np.unique(lab * (int(o.max()) + 1) + (o - 0), return_inverse=True)
                lab = lab.astype(np.int64)
            G = int(lab.max()) + 1
            M = sp.csr_matrix((np.ones(len(C), np.float32), (np.arange(len(C)), lab)), shape=(len(C), G))
            SC = self.Sf[:, C] * self.w[C].astype(np.float32)[None, :]
            T = M.T @ SC.T
            vals.append(float(np.asarray(T.max(1)).sum()))
            cells.append(G)
        return np.array(vals), np.array(cells)

    def exact_opt2(self, C=None):
        """Exact optimum of a 2-experiment adaptive policy: max_e1 sum_cells max_e2 lookahead."""
        C = np.arange(self.N) if C is None else C
        best = -1.0
        for e1 in range(self.E):
            codes = self.OBS[e1, C]
            tot = 0.0
            for c in np.unique(codes):
                Cc = C[codes == c]
                tot += float(self.lookahead(Cc).max()) if len(Cc) > 1 else self.node_value(Cc)
            best = max(best, tot)
        return best


# ----------------------------------------------------------------------------- V(L): the P1 linear program
def _merge_worlds(w, S):
    """Merge worlds with identical success columns (V depends on S and pi only)."""
    cols, inv = np.unique(S.T, axis=0, return_inverse=True)
    pw = np.bincount(inv.ravel(), weights=w)
    return pw, cols.T


def V_coverage(w, S, Ls):
    """V(L) for 0/1 gains via the coverage LP (exact equivalent of P1 eq. valuelp; see check_lp)."""
    S = np.asarray(S, bool)
    S = S[S.any(1)]
    if len(S) == 0:
        return [0.0 for _ in Ls]
    S = np.unique(S, axis=0)
    pw, Sm = _merge_worlds(np.asarray(w, float), S)
    A, n = Sm.shape
    # variables [m_1..m_A, z_1..z_n]; minimize -pi.z
    c = np.concatenate([np.zeros(A), -pw])
    St = sp.csr_matrix(Sm.T.astype(float))
    Aub = sp.vstack([sp.hstack([-St, sp.identity(n)]),
                     sp.hstack([sp.csr_matrix(np.ones((1, A))), sp.csr_matrix((1, n))])]).tocsr()
    out = []
    for L in Ls:
        b = np.concatenate([np.zeros(n), [L]])
        r = linprog(c, A_ub=Aub, b_ub=b, bounds=[(0, 1)] * (A + n), method="highs",
                    options={"primal_feasibility_tolerance": 1e-10, "dual_feasibility_tolerance": 1e-10})
        out.append(float(-r.fun) if r.status == 0 else float("nan"))
    return out


def V_full(w, S, L):
    """P1 eq. (valuelp) directly: x(a|theta) in simplex, sum_a max_theta x(a|theta) <= L (small problems)."""
    S = np.asarray(S, float)
    A, n = S.shape
    nx = A * n
    c = np.concatenate([-(S * np.asarray(w)[None, :]).ravel(), np.zeros(A)])     # x[a,theta], m[a]
    rows, cols, vals = [], [], []
    r = 0
    for a in range(A):
        for t in range(n):
            rows += [r, r]; cols += [a * n + t, nx + a]; vals += [1.0, -1.0]; r += 1
    for a in range(A):
        rows.append(r); cols.append(nx + a); vals.append(1.0)
    r += 1
    Aub = sp.csr_matrix((vals, (rows, cols)), shape=(r, nx + A))
    bub = np.concatenate([np.zeros(A * n), [L]])
    Aeq = sp.csr_matrix((np.ones(nx), ([t for a in range(A) for t in range(n)], np.arange(nx))), shape=(n, nx + A))
    res = linprog(c, A_ub=Aub, b_ub=bub, A_eq=Aeq, b_eq=np.ones(n), bounds=[(0, None)] * (nx + A), method="highs")
    return float(-res.fun)


def check_lp(seed=0, trials=200):
    """Coverage LP == full LP on random small 0/1 systems (returns max abs difference)."""
    rng = np.random.default_rng(seed)
    worst = 0.0
    for _ in range(trials):
        A, n = rng.integers(2, 7), rng.integers(2, 8)
        S = rng.random((A, n)) < rng.uniform(0.1, 0.7)
        w = rng.dirichlet(np.ones(n))
        for L in (1.0, 1.5, 2.0, 3.0, 4.5):
            a = V_coverage(w, S, [L])[0]
            S2 = np.vstack([S, np.zeros((1, n), bool)])    # an always-failing design is available in practice
            b = V_full(w, S2, L)
            worst = max(worst, abs(a - b))
    return worst
