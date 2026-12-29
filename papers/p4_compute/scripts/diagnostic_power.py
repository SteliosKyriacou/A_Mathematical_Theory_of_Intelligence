"""Diagnostic: is a task-agent pair information-limited or computation-limited?

Synthetic referee = needle search (N designs, k exact simulator calls; the posterior is exact,
s*_k = (k+1)/N).  An agent with effort level T (tokens / thinking steps) wastes each call with
prob q(T) (re-queries a known miss: acquisition loss) and, when it has seen the needle, still
answers wrongly with prob c(T) (conversion loss).  Three agent types:
   info    : q = c = 0 for all T                       (information-limited)
   compute : q, c decay to 0 as T grows                 (computation-limited, effort helps)
   plateau : q, c constant > 0                          (limited by something effort does not buy)
Protocol per (agent, k): operating point T0 = 2 and a higher effort T_max = 16, n games each.
Tests (one-sided, alpha = 0.05):
  (T1) ceiling test:   H0: s(k, T0) >= s*_k   (exact binomial)
  (T2) effort trend:   H0: s(k, T_max) <= s(k, T0) (two-proportion z, pooled)
  (T3) conversion test: per game D_i = s*_post(o_i) - S_i, H0: E D = 0 (paired t; D in [-1,1])
Classification: not T1 -> 'information-limited'; T1 & T2 -> 'computation-limited (budget)';
T1 & not T2 -> 'plateau below ceiling' (reported with the T3 conversion share).
Reports classification accuracy vs n.  Writes ../results/diagnostic_power.json.
"""
import json, math
import numpy as np
from scipy import stats

rng = np.random.default_rng(4)
N, K = 20, 6
TS = [2, 16]


def rates(kind, T):
    if kind == "info":
        return 0.0, 0.0
    if kind == "compute":
        return 0.5 * math.exp(-T / 3), 0.4 * math.exp(-T / 3)
    return 0.2, 0.2


def play(kind, T, n):
    q, c = rates(kind, T)
    needle = rng.integers(0, N, size=n)
    S = np.zeros(n); D = np.zeros(n)
    for g in range(n):
        probed, found = 0, False
        for t in range(K):
            if rng.random() < q:          # wasted call
                continue
            if probed == needle[g]:
                found = True
            probed += 1                   # probes designs 0,1,2,... in order
            if found:
                break
        remaining = N - probed
        spost = 1.0 if found else 1.0 / remaining
        if found:
            win = rng.random() >= c
        else:
            win = rng.random() < 1.0 / remaining   # guesses among unexplored designs (Bayes)
        S[g] = win; D[g] = spost - win
    return S, D


def classify(kind, n, alpha=0.05):
    sstar = (K + 1) / N
    res = {T: play(kind, T, n) for T in TS}
    S_max = res[TS[-1]][0]
    S_lo = res[TS[0]][0]
    x = int(S_lo.sum())
    p_ceiling = stats.binomtest(x, n, sstar, alternative="less").pvalue
    p1, p2 = S_lo.mean(), S_max.mean(); pp = (S_lo.sum() + S_max.sum()) / (2 * n)
    z = (p2 - p1) / math.sqrt(max(pp * (1 - pp) * 2 / n, 1e-12))
    p_trend = 1 - stats.norm.cdf(z)
    D = res[TS[0]][1]
    p_conv = stats.ttest_1samp(D, 0.0, alternative="greater").pvalue if D.std() > 0 else 1.0
    if p_ceiling >= alpha:
        lab = "info"
    elif p_trend < alpha:
        lab = "compute"
    else:
        lab = "plateau"
    return lab, dict(p_ceiling=p_ceiling, p_trend=p_trend, p_conv=p_conv, s_T0=p1,
                     s_Tmax=p2, s_star=sstar, conv_loss_bits=math.log2((p1 + D.mean()) / p1) if p1 > 0 else None)


if __name__ == "__main__":
    out = {}
    for n in (50, 100, 200, 400, 800):
        acc = {}
        for kind in ("info", "compute", "plateau"):
            labs = [classify(kind, n)[0] for _ in range(100)]
            acc[kind] = sum(l == kind for l in labs) / len(labs)
        out[n] = acc
        print("n =", n, acc)
    lab, det = classify("plateau", 400)
    out["example_plateau_n400"] = det
    print("example plateau:", {k: round(v, 4) if isinstance(v, float) else v for k, v in det.items()})
    # the 'info' accuracy is ~1-alpha by construction; the others should reach > 0.9 at n=800
    ok = out[800]["compute"] > 0.9 and out[800]["plateau"] > 0.9 and out[800]["info"] > 0.85
    out["PASS"] = bool(ok)
    print("PASS" if ok else "FAIL")
    json.dump(out, open("../results/diagnostic_power.json", "w"), indent=1, default=float)
