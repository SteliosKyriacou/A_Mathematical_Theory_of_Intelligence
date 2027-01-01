"""Estimators of V3/theory/THEOREMS.md §12 for Paper A (item-level scores from analysis/score.py).

Per item i: A_i (Bayes value of the history), B_i (value of the report-optimal action), C_i (value of the agent's
action), s0_i (blind value), optionally sK_i (attainable/bracketed s*_K), s_rho_i / s_empty_i (knowledge probe),
Y_i (realised outcome), M_i (answer-luck martingale), cluster_i (session).

Plug-ins (ratio of sums; they satisfy the decomposition identity EXACTLY, Thm 12.3):
  Gamma   = log2(sum C / sum s0)          Gamma*_K = log2(sum sK / sum s0)
  L_acq   = log2(sum sK / sum A)          L_int    = log2(sum A / sum B)          L_dec = log2(sum B / sum C)
  conv    = L_int + L_dec = log2(sum A / sum C)
  kappa   = log2(sum s_rho / sum s_empty)  kappa* = log2(sum s0 / sum s_empty)
  => Gamma = Gamma*_K - L_acq - L_int - L_dec   and  log2(sum C / sum s_empty) = kappa* + Gamma  (identity checks)
Posterior-expected scores (A, B, C) are unbiased ONLY for fresh prior draws (Thm 12.3 pitfall): never use them on a
fixed non-prior set; there use realised Y, with the luck adjustment Y - beta M (Thm 12.4; beta cross-fitted).
CIs: cluster (session) bootstrap, percentile and BCa (jackknife acceleration over clusters); delta method; for a
near-zero L_int report the one-sided 95% upper bound (BCa).  Multiplicity: Holm within each hypothesis family.
"""
import math

import numpy as np
from scipy import stats

LOG2 = math.log(2)


def lr(num, den):
    num, den = float(num), float(den)
    if num <= 0 or den <= 0:
        return float("nan")
    return math.log2(num / den)


def plugins(d):
    """d: dict of equal-length arrays (any subset of A, B, C, s0, sK, s_rho, s_empty). Returns estimates."""
    S = {k: float(np.sum(v)) for k, v in d.items() if k in ("A", "B", "C", "s0", "sK", "s_rho", "s_empty")}
    o = {}
    if "C" in S and "s0" in S:
        o["Gamma"] = lr(S["C"], S["s0"])
    if "A" in S and "B" in S:
        o["L_int"] = lr(S["A"], S["B"])
    if "B" in S and "C" in S:
        o["L_dec"] = lr(S["B"], S["C"])
    if "A" in S and "C" in S:
        o["conv"] = lr(S["A"], S["C"])
    if "sK" in S and "A" in S:
        o["L_acq"] = lr(S["sK"], S["A"])
    if "sK" in S and "s0" in S:
        o["GammaStarK"] = lr(S["sK"], S["s0"])
    if "A" in S and "s0" in S:
        o["Gamma_tau"] = lr(S["A"], S["s0"])          # log2(s*(P_tau)/s0): control of the agent's own transcripts
    if "s_rho" in S and "s_empty" in S:
        o["kappa"] = lr(S["s_rho"], S["s_empty"])
    if "s0" in S and "s_empty" in S:
        o["kappa_star"] = lr(S["s0"], S["s_empty"])
    return o


def identity_residual(est):
    """Gamma - (Gamma*_K - L_acq - L_int - L_dec); exactly 0 (up to float) for the plug-ins."""
    need = ("Gamma", "GammaStarK", "L_acq", "L_int", "L_dec")
    if not all(k in est for k in need):
        return None
    return est["Gamma"] - (est["GammaStarK"] - est["L_acq"] - est["L_int"] - est["L_dec"])


def _clusters(d, cluster):
    n = len(next(iter(d.values())))
    cluster = np.arange(n) if cluster is None else np.asarray(cluster)
    u, inv = np.unique(cluster, return_inverse=True)
    sums = {k: np.bincount(inv, weights=np.asarray(v, float), minlength=len(u)) for k, v in d.items()}
    return sums, len(u)


def bootstrap(d, stat, cluster=None, B=2000, seed=0, alpha=0.05):
    """Cluster bootstrap of stat(plugins-dict) -> dict(est, se, pct=(lo, hi), bca=(lo, hi), bca_upper95, bca_lower95).
    Cluster sums are resampled (ratio-of-sums estimators only need cluster totals)."""
    sums, G = _clusters(d, cluster)
    est = stat(plugins(sums))
    rng = np.random.default_rng(seed)
    bs = np.empty(B)
    for b in range(B):
        idx = rng.integers(0, G, G)
        bs[b] = stat(plugins({k: v[idx] for k, v in sums.items()}))
    bs = bs[np.isfinite(bs)]
    out = {"est": est, "se": float(np.std(bs, ddof=1)) if len(bs) > 1 else float("nan"), "n_clusters": G}
    out["pct"] = (float(np.quantile(bs, alpha / 2)), float(np.quantile(bs, 1 - alpha / 2)))
    # BCa: bias correction z0 and jackknife acceleration over clusters
    z0 = stats.norm.ppf(np.clip(np.mean(bs < est) + 0.5 * np.mean(bs == est), 1e-6, 1 - 1e-6))
    jk = np.array([stat(plugins({k: np.delete(v, g) for k, v in sums.items()})) for g in range(G)])
    jk = jk[np.isfinite(jk)]
    jm = jk.mean()
    num, den = np.sum((jm - jk) ** 3), 6 * np.sum((jm - jk) ** 2) ** 1.5
    acc = num / den if den > 0 else 0.0

    def bca_q(p):
        z = stats.norm.ppf(p)
        adj = stats.norm.cdf(z0 + (z0 + z) / (1 - acc * (z0 + z)))
        return float(np.quantile(bs, np.clip(adj, 0, 1)))
    out["bca"] = (bca_q(alpha / 2), bca_q(1 - alpha / 2))
    out["bca_upper95"] = bca_q(0.95)          # one-sided 95% upper bound (near-zero L_int)
    out["bca_lower95"] = bca_q(0.05)
    out["z0"], out["acc"] = float(z0), float(acc)
    return out


def delta_logratio(x, y, cluster=None):
    """log2(sum x / sum y) with a delta-method SE over clusters."""
    sums, G = _clusters({"x": x, "y": y}, cluster)
    X, Y = sums["x"], sums["y"]
    mx, my = X.mean(), Y.mean()
    cov = np.cov(X, Y, ddof=1)
    var = (cov[0, 0] / mx ** 2 + cov[1, 1] / my ** 2 - 2 * cov[0, 1] / (mx * my)) / G
    return lr(X.sum(), Y.sum()), math.sqrt(max(var, 0)) / LOG2


def cluster_delta_t(x, y, cluster, alpha=0.05):
    """PRIMARY per-cell interval (few sessions): log2(sum x / sum y), cluster-robust delta-method SE, t_{G-1}
    critical value.  Simulation (test_estimators.py §7, 10 sessions x 10 items with a session effect): coverage
    0.93 vs 0.90 cluster-BCa and 0.86-0.88 item-level intervals that ignore the clustering."""
    est, se = delta_logratio(x, y, cluster)
    G = len(np.unique(cluster))
    q = stats.t.ppf(1 - alpha / 2, max(G - 1, 1))
    return {"est": est, "se": se, "ci": (est - q * se, est + q * se), "G": G,
            "upper95": est + stats.t.ppf(0.95, max(G - 1, 1)) * se}


def paired_contrast(d1, d2, stat, items1, items2, B=2000, seed=0):
    """stat(plugins(d1)) - stat(plugins(d2)) on the COMMON items (paired by item), item-level bootstrap."""
    i1 = {it: k for k, it in enumerate(items1)}
    i2 = {it: k for k, it in enumerate(items2)}
    common = sorted(set(i1) & set(i2))
    a = {k: np.asarray(v, float)[[i1[c] for c in common]] for k, v in d1.items()}
    b = {k: np.asarray(v, float)[[i2[c] for c in common]] for k, v in d2.items()}
    est = stat(plugins(a)) - stat(plugins(b))
    rng = np.random.default_rng(seed)
    n = len(common)
    bs = []
    for _ in range(B):
        idx = rng.integers(0, n, n)
        bs.append(stat(plugins({k: v[idx] for k, v in a.items()})) - stat(plugins({k: v[idx] for k, v in b.items()})))
    bs = np.array(bs)
    bs = bs[np.isfinite(bs)]
    se = float(np.std(bs, ddof=1))
    p = float(2 * min(np.mean(bs <= 0), np.mean(bs >= 0)))
    return {"est": est, "se": se, "ci": (float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))),
            "p_boot": max(p, 1.0 / len(bs)), "n_items": n}


def luck_adjust(Y, M, folds=2, seed=0):
    """Cross-fitted control variate Y - beta M (Thm 12.4): beta for fold f estimated on the other folds, so the
    adjustment stays exactly unbiased.  Returns (adjusted array, betas)."""
    Y, M = np.asarray(Y, float), np.asarray(M, float)
    n = len(Y)
    f = np.random.default_rng(seed).permutation(n) % folds
    out, betas = Y.copy(), []
    for k in range(folds):
        tr, te = f != k, f == k
        v = np.var(M[tr])
        beta = np.cov(Y[tr], M[tr])[0, 1] / v if v > 0 else 0.0
        out[te] = Y[te] - beta * M[te]
        betas.append(float(beta))
    return out, betas


def holm(pvals):
    """Holm step-down adjusted p-values (dict or list)."""
    keys = list(pvals) if isinstance(pvals, dict) else list(range(len(pvals)))
    p = np.array([pvals[k] for k in keys], float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for r, i in enumerate(order):
        run = max(run, (m - r) * p[i])
        adj[i] = min(1.0, run)
    return dict(zip(keys, adj.tolist())) if isinstance(pvals, dict) else adj.tolist()


def tost(est, se, margin, alpha=0.05):
    """Two one-sided tests of |theta| < margin with a normal approximation -> (p, equivalent)."""
    p1 = 1 - stats.norm.cdf((est + margin) / se)
    p2 = stats.norm.cdf((est - margin) / se)
    p = max(p1, p2)
    return float(p), bool(p < alpha)


def clopper_pearson_log2_ratio(k, n, s0, alpha=0.05):
    """Exact CI for Gamma = log2(s/s0) from k realised successes out of n (binary outcomes)."""
    lo = stats.beta.ppf(alpha / 2, k, n - k + 1) if k > 0 else 0.0
    hi = stats.beta.ppf(1 - alpha / 2, k + 1, n - k) if k < n else 1.0
    f = lambda s: math.log2(s / s0) if s > 0 else -math.inf  # noqa: E731
    return f(k / n) if k else -math.inf, (f(lo), f(hi))
