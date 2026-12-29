"""Simulator-priced control: exact checks of the resource chain rules on small finite worlds.

World omega = (f, b): f = simulator map on N designs (values in [m]), b = sim-reality
discrepancy; real response g = f + b.  Two query types:
   exp(x): real experiment, returns g(x)   (or a noisy version, see stochastic test)
   sim(x): simulator call, returns f(x)
Goal: pick a design a; S(omega, a) = 1[g(a) = max g].
Exact unnormalised Bayes values V(W, m_exp, k_sim) by DP over consistent world sets.

Checks (all deterministic queries; random classes + the multi-fidelity toy):
 (C1) s*(m,k) <= L_exp(m) * L_sim(k) * s0                      [Thm 1, R_exp + R_sim]
 (C2) s*(m,k) <= L_exp(m) * s*_sim(k)   and  <= L_sim(k) * s*_exp(m)   [Thm 2, resource chain rule]
 (C3) mixed transcript count L(m,k) <= L_exp(m) * L_sim(k)        [product of leaf counts]
Stochastic test: exp returns g(x) through a symmetric noise channel; checks
 (C4) s*(m,k) <= Lam_bar^m * s*_sim(k), Lam_bar = per-experiment revelation factor.
Writes ../results/sim_priced.json.
"""
import itertools, json, math, random
from functools import lru_cache

random.seed(2)


def build_tools(worlds, prior, N, gain):
    """worlds: list of (f, g) tuples. prior: weights. gain[w][a]."""
    W0 = frozenset(range(len(worlds)))

    def split(S, kind, x):
        parts = {}
        for w in S:
            y = worlds[w][0][x] if kind == "sim" else worlds[w][1][x]
            parts.setdefault(y, set()).add(w)
        return [frozenset(p) for p in parts.values()]

    @lru_cache(maxsize=None)
    def V(S, m, k):
        best = max(sum(prior[w] * gain[w][a] for w in S) for a in range(N))
        for kind, budget in (("exp", m), ("sim", k)):
            if budget == 0:
                continue
            for x in range(N):
                parts = split(S, kind, x)
                if len(parts) < 2:
                    continue
                v = sum(V(p, m - (kind == "exp"), k - (kind == "sim")) for p in parts)
                best = max(best, v)
        return best

    @lru_cache(maxsize=None)
    def L(S, m, k):
        if not S:
            return 0
        best = 1
        for kind, budget in (("exp", m), ("sim", k)):
            if budget == 0:
                continue
            for x in range(N):
                parts = split(S, kind, x)
                if len(parts) < 2:
                    continue
                best = max(best, sum(L(p, m - (kind == "exp"), k - (kind == "sim")) for p in parts))
        return best

    return W0, V, L


def check_instance(worlds, prior, N, gain, M, K, tol=1e-12):
    W0, V, L = build_tools(worlds, prior, N, gain)
    s0 = V(W0, 0, 0)
    viol = {"C1": 0, "C2a": 0, "C2b": 0, "C3": 0}
    table = {}
    for m in range(M + 1):
        for k in range(K + 1):
            s = V(W0, m, k)
            Le, Ls, Lm = L(W0, m, 0), L(W0, 0, k), L(W0, m, k)
            if s > Le * Ls * s0 + tol: viol["C1"] += 1
            if s > Le * V(W0, 0, k) + tol: viol["C2a"] += 1
            if s > Ls * V(W0, m, 0) + tol: viol["C2b"] += 1
            if Lm > Le * Ls: viol["C3"] += 1
            table[f"{m},{k}"] = dict(s=s, Gamma=math.log2(s / s0) if s > 0 else None,
                                     R_exp=math.log2(Le), R_sim=math.log2(Ls), L_mixed=Lm)
    return viol, table, s0


def random_instance(N=3, m=3, nworlds=12):
    allw = []
    for f in itertools.product(range(m), repeat=N):
        for b in itertools.product((-1, 0, 1), repeat=N):
            if sum(1 for v in b if v) <= 1:
                allw.append((f, tuple(fi + bi for fi, bi in zip(f, b))))
    worlds = random.sample(allw, nworlds)
    prior = [random.random() for _ in worlds]
    Z = sum(prior); prior = [p / Z for p in prior]
    if random.random() < 0.5:
        gain = [[1.0 if g[a] == max(g) else 0.0 for a in range(N)] for (f, g) in worlds]
    else:
        gain = [[random.random() for a in range(N)] for _ in worlds]
    return worlds, prior, N, gain


def multifidelity_toy(N=4):
    """f unimodal-ish: all maps N -> {0,1,2} with a unique maximum; b: at most one design
    shifted by +-2 (sim-reality discrepancy: the simulator can miss or invent an optimum).  Uniform prior."""
    worlds = []
    for f in itertools.product(range(3), repeat=N):
        if list(f).count(max(f)) != 1:
            continue
        for j in range(-1, N):
            for s in (-2, 2):
                if j == -1 and s == 2:
                    continue
                b = [0] * N
                if j >= 0:
                    b[j] = s
                worlds.append((f, tuple(fi + bi for fi, bi in zip(f, b))))
    prior = [1 / len(worlds)] * len(worlds)
    gain = [[1.0 if g[a] == max(g) else 0.0 for a in range(N)] for (f, g) in worlds]
    return worlds, prior, N, gain


def stochastic_check(trials=40, N=3, p=0.2, M=2, K=2):
    """exp(x) returns g(x) mod 2 flipped with prob p (binary symmetric), sim deterministic.
    Exact Bayes value over unnormalised weight vectors."""
    lam = 2 * (1 - p)  # revelation factor of a BSC(p) used on a binary symbol
    bad = 0
    worst = 0.0
    for t in range(trials):
        worlds, prior, N_, gain = random_instance(N=N, nworlds=10)

        @lru_cache(maxsize=None)
        def V(wt, m, k):
            best = max(sum(wt[w] * gain[w][a] for w in range(len(worlds))) for a in range(N))
            if m > 0:
                for x in range(N):
                    tot = 0.0
                    for y in (0, 1):
                        nw = tuple(wt[w] * ((1 - p) if worlds[w][1][x] % 2 == y else p) for w in range(len(worlds)))
                        tot += V(tuple(round(v, 15) for v in nw), m - 1, k)
                    best = max(best, tot)
            if k > 0:
                for x in range(N):
                    vals = set(worlds[w][0][x] for w in range(len(worlds)) if wt[w] > 0)
                    if len(vals) < 2:
                        continue
                    tot = 0.0
                    for y in vals:
                        nw = tuple(wt[w] if worlds[w][0][x] == y else 0.0 for w in range(len(worlds)))
                        tot += V(nw, m, k - 1)
                    best = max(best, tot)
            return best

        w0 = tuple(prior)
        for m in range(M + 1):
            for k in range(K + 1):
                lhs = V(w0, m, k)
                rhs = lam ** m * V(w0, 0, k)
                worst = max(worst, lhs / rhs)
                if lhs > rhs + 1e-12:
                    bad += 1
    return dict(trials=trials, p=p, violations=bad, max_ratio=worst)


if __name__ == "__main__":
    out = {"random": {"C1": 0, "C2a": 0, "C2b": 0, "C3": 0, "n": 0}}
    for t in range(150):
        viol, _, _ = check_instance(*random_instance(), M=2, K=2)
        for c in viol:
            out["random"][c] += viol[c]
        out["random"]["n"] += 9
    viol, table, s0 = check_instance(*multifidelity_toy(), M=3, K=4)
    out["toy"] = dict(violations=viol, s0=s0, table=table)
    # simulator ceiling and irreducible experiments
    gs = {k: table[f"0,{k}"]["Gamma"] for k in range(5)}
    ge = {m: table[f"{m},0"]["Gamma"] for m in range(4)}
    out["toy"]["Gamma_sim_k"] = gs
    out["toy"]["Gamma_exp_m"] = ge
    # exchange rate: sim calls needed to match m real experiments (None = impossible, k<=4 = saturated)
    exch = {}
    for m in range(4):
        ks = [k for k in range(5) if gs[k] >= ge[m] - 1e-12]
        exch[m] = ks[0] if ks else None
    out["toy"]["sim_calls_to_match_m_experiments"] = exch
    out["toy"]["sim_ceiling"] = gs[4]
    out["toy"]["full_info_ceiling"] = math.log2(1 / s0)
    print("exchange (m -> k):", exch, "sim ceiling", round(gs[4], 3), "log 1/s0", round(math.log2(1 / s0), 3))
    out["stochastic"] = stochastic_check()
    ok = all(v == 0 for c, v in out["random"].items() if c != "n") and all(v == 0 for v in viol.values()) \
        and out["stochastic"]["violations"] == 0
    out["PASS"] = ok
    print("random:", out["random"]) 
    print("toy violations:", viol, "s0=", round(s0, 4))
    print("toy Gamma*(m,k) table (rows m=0..3, cols k=0..4):")
    for m in range(4):
        print(m, [round(table[f'{m},{k}']['Gamma'], 3) for k in range(5)],
              "R_exp", round(table[f'{m},0']['R_exp'], 3))
    print("R_sim(k):", [round(table[f'0,{k}']['R_sim'], 3) for k in range(5)])
    print("stochastic:", out["stochastic"])
    print("PASS" if ok else "FAIL")
    json.dump(out, open("../results/sim_priced.json", "w"), indent=1)
