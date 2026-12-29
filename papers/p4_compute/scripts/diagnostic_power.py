"""Diagnostic of the binding resource: power and full confusion matrices (equivalence-test design).

Synthetic referee = needle search (N designs, k exact simulator calls; exact posterior, s*_k = (k+1)/N).
An agent at effort T wastes each call with prob q(T) (acquisition loss) and, having seen the needle,
still answers wrongly with prob c(T) (conversion loss).  Its success is exactly
        s(q, c) = (k (1-q)(1-c) + 1) / N          (needle uniform, probes in order, Bayes guess otherwise),
so each cell of n games is Binomial(n, s) and we sample the cell totals directly.

Agents (operating point T0 = 2, higher effort Tmax = 16):
   info     : q = c = 0                         s = 0.350 at both efforts
   near     : q = c = 0.0513 (constant)         s = 0.320, 0.13 bits below the ceiling, flat
   compute  : q = .5e^{-T/3}, c = .4e^{-T/3}    s = 0.227 -> 0.349  (large effect)
   small    : q = c = .28e^{-T/3}               s = 0.270 -> 0.349  (effect ~ the observed Delta s ~ 0.08)
   plateau  : q = c = 0.2 (constant)            s = 0.242, flat
True label at margin eps (bits), from the exact s (Definition def:binding):
   info               if Gamma(T0) >= Gamma*_k - eps
   comp-responsive    if below by more than eps and Gamma(Tmax) > Gamma(T0) + eps
   comp-flat          otherwise.
Tests (one-sided, alpha = 0.05; s_eps = s*_k 2^{-eps}):
   C1a  at-ceiling (non-inferiority)  H0: s(T0) <= s_eps   exact binomial; reject -> information-limited
   C1b  below-ceiling by > eps        H0: s(T0) >= s_eps   exact binomial; reject -> computation-limited
   C2   effort gain > eps             H0: s(Tmax) <= 2^eps s(T0)   Wald z on p2 - r p1
   neither C1a nor C1b rejects -> 'unresolved'.  If C1b rejects: C2 rejects -> comp-responsive, else
   'comp, gain not shown' (counted as correct for comp-flat).
Also reproduces the round-0 rule (not rejecting H0: s >= s*_k labels 'info'; margin-free) for comparison.
Writes ../results/diagnostic_power.json.
"""
import json, math
import numpy as np
from scipy import stats

rng = np.random.default_rng(4)
N, K = 20, 6
T0, TMAX = 2, 16
ALPHA = 0.05
REPS = 4000
NS = (20, 50, 100, 200, 400, 800, 1600, 3200, 6400, 12800)
EPS = (0.1, 0.25, 0.5)
SSTAR = (K + 1) / N


def qc(kind, T):
    if kind == "info":
        return 0.0, 0.0
    if kind == "near":
        return 0.0513, 0.0513
    if kind == "compute":
        return 0.5 * math.exp(-T / 3), 0.4 * math.exp(-T / 3)
    if kind == "small":
        return 0.28 * math.exp(-T / 3), 0.28 * math.exp(-T / 3)
    return 0.2, 0.2


def s_of(kind, T):
    q, c = qc(kind, T)
    return (K * (1 - q) * (1 - c) + 1) / N


KINDS = ("info", "near", "compute", "small", "plateau")


def true_label(kind, eps):
    s0_, s1_ = s_of(kind, T0), s_of(kind, TMAX)
    gap = math.log2(SSTAR / s0_)
    if gap <= eps + 1e-12:
        return "info"
    if math.log2(s1_ / s0_) > eps:
        return "comp-responsive"
    return "comp-flat"


def verdicts(kind, n, eps, reps=REPS):
    p0, p1 = s_of(kind, T0), s_of(kind, TMAX)
    x0 = rng.binomial(n, p0, size=reps)
    x1 = rng.binomial(n, p1, size=reps)
    se = SSTAR * 2 ** (-eps)
    p_c1a = stats.binom.sf(x0 - 1, n, se)          # P(X >= x0 | s_eps)
    p_c1b = stats.binom.cdf(x0, n, se)             # P(X <= x0 | s_eps)
    r = 2 ** eps
    h0, h1 = x0 / n, x1 / n
    var = np.maximum(h1 * (1 - h1) / n + r * r * h0 * (1 - h0) / n, 1e-12)
    z = (h1 - r * h0) / np.sqrt(var)
    p_c2 = 1 - stats.norm.cdf(z)
    lab = np.where(p_c1a < ALPHA, "info",
                   np.where(p_c1b < ALPHA, np.where(p_c2 < ALPHA, "comp-responsive", "comp-gain-not-shown"),
                            "unresolved"))
    return {L: float(np.mean(lab == L)) for L in ("info", "comp-responsive", "comp-gain-not-shown", "unresolved")}


def old_rule(kind, n, reps=REPS):
    """Round-0 rule: T1 H0: s >= s*_k (no margin); not rejected -> info; else T2 (no margin)."""
    p0, p1 = s_of(kind, T0), s_of(kind, TMAX)
    x0 = rng.binomial(n, p0, size=reps)
    x1 = rng.binomial(n, p1, size=reps)
    p_t1 = stats.binom.cdf(x0, n, SSTAR)
    pp = (x0 + x1) / (2 * n)
    z = (x1 - x0) / n / np.sqrt(np.maximum(pp * (1 - pp) * 2 / n, 1e-12))
    p_t2 = 1 - stats.norm.cdf(z)
    lab = np.where(p_t1 >= ALPHA, "info", np.where(p_t2 < ALPHA, "compute", "plateau"))
    return {L: float(np.mean(lab == L)) for L in ("info", "compute", "plateau")}


def correct(true, conf):
    if true == "info":
        return conf["info"]
    if true == "comp-responsive":
        return conf["comp-responsive"]
    return conf["comp-gain-not-shown"]


if __name__ == "__main__":
    out = dict(design=dict(N=N, k=K, s_star=SSTAR, T0=T0, Tmax=TMAX, alpha=ALPHA, reps=REPS),
               agents={k: dict(s_T0=s_of(k, T0), s_Tmax=s_of(k, TMAX),
                               gap_bits=math.log2(SSTAR / s_of(k, T0)),
                               gain_bits=math.log2(s_of(k, TMAX) / s_of(k, T0))) for k in KINDS},
               confusion={}, n_needed={}, old_rule={})
    for kd, a in out["agents"].items():
        print(kd, {k: round(v, 3) for k, v in a.items()})
    for eps in EPS:
        ce = {}
        for n in NS:
            ce[n] = {}
            for kd in KINDS:
                conf = verdicts(kd, n, eps)
                tl = true_label(kd, eps)
                ce[n][kd] = dict(true=tl, correct=correct(tl, conf),
                                 coarse_correct=(conf["info"] if tl == "info" else
                                                 conf["comp-responsive"] + conf["comp-gain-not-shown"]),
                                 wrong_side=(conf["comp-responsive"] + conf["comp-gain-not-shown"] if tl == "info"
                                             else conf["info"]), **conf)
        out["confusion"][str(eps)] = ce
        need = {}
        for kd in KINDS:
            nn = [n for n in NS if ce[n][kd]["coarse_correct"] >= 0.8]
            need[kd] = nn[0] if nn else None
        need["all_coarse"] = next((n for n in NS if all(ce[n][k]["coarse_correct"] >= 0.8 for k in KINDS)), None)
        need["all_fine"] = next((n for n in NS if all(ce[n][k]["correct"] >= 0.8 for k in KINDS)), None)
        out["n_needed"][str(eps)] = need
        print(f"\neps = {eps}: n needed (coarse >= 0.8):", need)
        for n in sorted({20, 400, need["all_coarse"] or NS[-1]}):
            print(f"  n = {n}")
            for kd in KINDS:
                c = ce[n][kd]
                print(f"    {kd:8s} true={c['true']:16s} info={c['info']:.3f} resp={c['comp-responsive']:.3f} "
                      f"notshown={c['comp-gain-not-shown']:.3f} unres={c['unresolved']:.3f} wrong_side={c['wrong_side']:.3f}")
    for n in (20, 50, 400):
        out["old_rule"][n] = {kd: old_rule(kd, n) for kd in KINDS}
        print("old rule n =", n, {kd: {k: round(v, 2) for k, v in d.items()} for kd, d in out["old_rule"][n].items()})
    # PASS criteria: the redesigned rule puts an agent on the wrong side of the margin with probability at most
    # alpha (+MC slack) at every n, and resolves every agent at some n in the grid for the default eps = 0.25.
    worst = max(ce_n[kd]["wrong_side"] for e in out["confusion"].values() for ce_n in e.values() for kd in KINDS)
    out["max_wrong_side"] = worst
    ok = worst <= ALPHA + 0.01 and out["n_needed"]["0.25"]["all_coarse"] is not None
    out["PASS"] = bool(ok)
    print("max wrong-side rate", round(worst, 4), "PASS" if ok else "FAIL")
    json.dump(out, open("../results/diagnostic_power.json", "w"), indent=1, default=float)
