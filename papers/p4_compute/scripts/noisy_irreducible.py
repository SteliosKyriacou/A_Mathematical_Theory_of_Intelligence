"""Irreducible experiments with NOISY real experiments: a non-vacuous instance of Cor. irreducible.

World = multi-fidelity example of sim_priced.py (4 designs; simulator f, reality g = f + b, b shifts at most one
design by +-2; 324 worlds, uniform prior; goal: pick a true maximiser of g).  A simulator call reads f(x) exactly.
A real experiment at design x returns the bit [g(x) = max g] through a binary symmetric channel with crossover p,
so each experiment has revelation factor b = Lambda(BSC) = 2(1-p) and r_exp = log2(2(1-p)) < 1 bit.

With unlimited free calls, learning f first is weakly optimal (calls are deterministic functions of the world, so a
strategy that knows f can emulate any interleaving), hence
    s*(m, infinity) = sum_f  V_exp(pi restricted to worlds with simulator f, m)
with V_exp the exact unnormalised Bayes value of m adaptive noisy experiments (DP over outcome-count states).
We compare the exact minimum number of experiments m*(gamma) = min{m : Gamma*(m, inf) >= gamma} with the
Corollary-irreducible lower bound  ceil((gamma - Gamma*_sim(inf)) / r_exp)  and check the chain-rule inequality
Gamma*(m, inf) <= Gamma*_sim(inf) + m r_exp.  Writes ../results/noisy_irreducible.json.
"""
import json, math
from functools import lru_cache
from sim_priced import multifidelity_toy

worlds, prior, N, gain = multifidelity_toy()
W = len(worlds)
s0 = max(sum(prior[w] * gain[w][a] for w in range(W)) for a in range(N))
ind = [[1 if gain[w][x] > 0 else 0 for x in range(N)] for w in range(W)]  # [g(x) = max g]


def vexp_factory(ws, p):
    """Exact unnormalised Bayes value with m noisy experiments, worlds ws (indices), uniform weights."""
    ws = tuple(ws)

    def weight(w, counts):
        # counts[x] = (number of 0-outcomes, number of 1-outcomes) observed at design x
        v = prior[w]
        for x in range(N):
            n0, n1 = counts[x]
            if ind[w][x]:
                v *= p ** n0 * (1 - p) ** n1
            else:
                v *= (1 - p) ** n0 * p ** n1
        return v

    @lru_cache(maxsize=None)
    def V(counts, m):
        wt = [weight(w, counts) for w in ws]
        best = max(sum(wt[i] * gain[w][a] for i, w in enumerate(ws)) for a in range(N))
        if m == 0:
            return best
        for x in range(N):
            tot = 0.0
            for o in (0, 1):
                c = list(counts)
                n0, n1 = c[x]
                c[x] = (n0 + 1, n1) if o == 0 else (n0, n1 + 1)
                tot += V(tuple(c), m - 1)
            best = max(best, tot)
        return best

    return V


def run(p, M):
    r_exp = math.log2(2 * (1 - p))
    by_f = {}
    for w, (f, g) in enumerate(worlds):
        by_f.setdefault(f, []).append(w)
    start = tuple((0, 0) for _ in range(N))
    s_inf = []
    Vs = [vexp_factory(ws, p) for ws in by_f.values()]
    for m in range(M + 1):
        s_inf.append(sum(V(start, m) for V in Vs))
    Vall = vexp_factory(range(W), p)
    s_exp = [Vall(start, m) for m in range(min(M, 6) + 1)]
    g_inf = [math.log2(s / s0) for s in s_inf]
    g_exp = [math.log2(s / s0) for s in s_exp]
    g_sim = g_inf[0]  # Gamma*_sim(inf): all calls, no experiment
    rows, viol = [], 0
    for m, g in enumerate(g_inf):
        if g > g_sim + m * r_exp + 1e-12:
            viol += 1
    for gamma in (1.25, 1.3, 1.35, 1.4, 1.45, 1.5):
        exact = next((m for m, g in enumerate(g_inf) if g >= gamma - 1e-12), None)
        bound = max(0, math.ceil((gamma - g_sim) / r_exp - 1e-12))
        rows.append(dict(gamma=gamma, exact_min_experiments=exact, corollary_bound=bound))
        if exact is not None and bound > exact:
            viol += 1
    return dict(p=p, b=2 * (1 - p), r_exp=r_exp, Gamma_sim_inf=g_sim, Gamma_m_inf=g_inf, Gamma_exp_m=g_exp,
                ceiling=math.log2(1 / s0), rows=rows, violations=viol)


def erasure_instance(n=8, j=3, beta=0.25, M=12):
    """Instance where the corollaries are tight.  Reality theta uniform on {0,1}^n (the true optimal design);
    the simulator f reproduces the first n-j bits of theta and carries no information about the last j
    ('unmodelled') bits.  Goal: name theta (identification).  A call reads one bit of f; a real experiment reads one
    bit of theta through a binary erasure channel that reveals it with probability beta (b = 1 + beta).
    Exact values: with all calls, Gamma*_sim(inf) = n - j; with m experiments on top, the optimal strategy reads
    unrevealed unmodelled bits and s*(m, inf) = 2^{-j} E[2^{min(K_m, j)}], K_m ~ Bin(m, beta); without calls,
    Gamma*_exp(m) = log2 E[2^{min(K_m, n)}]."""
    from math import comb
    r = math.log2(1 + beta)

    def e2k(m, cap):
        return sum(comb(m, k) * beta ** k * (1 - beta) ** (m - k) * 2 ** min(k, cap) for k in range(m + 1))

    g_inf = [(n - j) + math.log2(e2k(m, j)) for m in range(M + 1)]
    g_exp = [math.log2(e2k(m, n)) for m in range(M + 1)]
    rows = []
    viol = 0
    for m, g in enumerate(g_inf):
        if g > (n - j) + m * r + 1e-12:
            viol += 1
    for gamma in (5.5, 6.0, 6.5, 7.0):
        exact = next((m for m, g in enumerate(g_inf) if g >= gamma - 1e-12), None)
        bound = max(0, math.ceil((gamma - (n - j)) / r - 1e-12))
        rows.append(dict(gamma=gamma, exact_min_experiments=exact, corollary_bound=bound))
        if exact is not None and bound > exact:
            viol += 1
    exch = []
    for m in range(1, 9):
        kappa = next(k for k in range(n + 1) if min(k, n - j) >= g_exp[m] - 1e-12) if g_exp[m] <= n - j else None
        bound = math.ceil(g_exp[m] - 1e-12)  # Gamma*_exp(m) / log2(levels), levels = 2
        exch.append(dict(m=m, Gamma_exp=g_exp[m], kappa_exact=kappa, kappa_bound=bound))
        if kappa is not None and bound > kappa:
            viol += 1
    return dict(n=n, j=j, beta=beta, r_exp=r, Gamma_sim_inf=n - j, ceiling=n, Gamma_m_inf=g_inf, Gamma_exp_m=g_exp,
                rows=rows, exchange=exch, violations=viol)


def erasure_bruteforce(n=4, j=2, beta=0.25, M=5):
    """Exact Bayes DP over all adaptive strategies (any bit, repeats allowed) for a small erasure instance,
    conditional on the simulator (the modelled bits are known); checks the closed form used above."""
    from math import comb

    @lru_cache(maxsize=None)
    def V(state, m):
        # state: tuple per bit: None = unknown, else revealed; posterior uniform on consistent thetas
        unknown = [i for i in range(n) if state[i] is None]
        best = 2.0 ** (-len(unknown))
        if m == 0:
            return best
        best = max(best, V(state, m - 1))           # wasted experiment (known bit)
        for i in unknown:
            st0 = list(state); st0[i] = 0
            st1 = list(state); st1[i] = 1
            v = beta * 0.5 * (V(tuple(st0), m - 1) + V(tuple(st1), m - 1)) + (1 - beta) * V(state, m - 1)
            best = max(best, v)
        return best

    start = tuple([0] * (n - j) + [None] * j)
    worst = 0.0
    for m in range(M + 1):
        closed = 2 ** (-j) * sum(comb(m, k) * beta ** k * (1 - beta) ** (m - k) * 2 ** min(k, j) for k in range(m + 1))
        worst = max(worst, abs(V(start, m) - closed))
    return worst


if __name__ == "__main__":
    out = dict(s0=s0, worlds=W, runs=[])
    er = erasure_instance()
    bf = erasure_bruteforce()
    er["bruteforce_max_abs_diff"] = bf
    out["erasure"] = er
    print(f"erasure: r_exp={er['r_exp']:.3f} Gamma_sim_inf={er['Gamma_sim_inf']} brute-force diff {bf:.2e}")
    print("   Gamma*(m,inf):", [round(g, 3) for g in er["Gamma_m_inf"]])
    for row in er["rows"]:
        print("   ", row)
    for row in er["exchange"]:
        print("   ", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items()})
    for p, M in ((0.1, 6), (0.25, 8), (0.4, 10)):
        r = run(p, M)
        out["runs"].append(r)
        print(f"p={p}: r_exp={r['r_exp']:.3f}  Gamma*_sim(inf)={r['Gamma_sim_inf']:.3f}  ceiling={r['ceiling']:.3f}")
        print("   Gamma*(m,inf):", [round(g, 3) for g in r["Gamma_m_inf"]])
        print("   Gamma*_exp(m):", [round(g, 3) for g in r["Gamma_exp_m"]])
        for row in r["rows"]:
            print("   ", row)
    ok = all(r["violations"] == 0 for r in out["runs"]) and er["violations"] == 0 and bf < 1e-12
    out["PASS"] = ok
    print("PASS" if ok else "FAIL")
    json.dump(out, open("../results/noisy_irreducible.json", "w"), indent=1)
