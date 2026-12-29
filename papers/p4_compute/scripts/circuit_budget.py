"""Gamma*_T in a concrete computation model: De Morgan formulas of size T (number of literal
leaves; AND/OR gates; constants cost 1 leaf) reading a 3-bit observation, 1-bit goals.

s*_T = max over formulas g of size <= T of Pr[g(o) = b(theta)];  Gamma*_T = log2(s*_T/s0).
Instances:
  clean-parity   : o = x,              b = x1^x2^x3      (computation-limited until T = 10)
  noisy-parity   : o = x ^ e, e_i~B(p), b = parity(x)     (information-limited ceiling < 1 bit)
  noisy-majority : o = x ^ e,           b = maj(x)
  blackwell-id   : o = x,                       b = x1    (T = 1 suffices)
  blackwell-perm : o = (x1^x2^x3, x2, x3),       b = x1    (same Blackwell class / same Gamma*,
                                                           needs a parity formula: T = 10)
Checks: Gamma*_T nondecreasing, Gamma*_T <= Gamma* <= R, Gamma*_T = Gamma* for T >= formula
size of the Bayes rule; Khrapchenko's bound n^2 = 9 for parity of 3 bits; the exhaustive DP finds the exact minimum 10.
Writes ../results/circuit_budget.json.
"""
import itertools, json, math

n = 3
NX = 2 ** n
FULL = (1 << NX) - 1


def var(i):
    return sum(1 << x for x in range(NX) if (x >> i) & 1)


def formula_sizes(maxT):
    F = {1: {var(i) for i in range(n)} | {FULL ^ var(i) for i in range(n)} | {0, FULL}}
    best = {f: 1 for f in F[1]}
    for s in range(2, maxT + 1):
        new = set()
        for i in range(1, s):
            for a in F[i]:
                for b in F[s - i]:
                    new.add(a & b); new.add(a | b)
        F[s] = new
        for f in new:
            best.setdefault(f, s)
    return best


def evalf(tt, o):
    return (tt >> o) & 1


def instance(name, p=0.1):
    """returns dict (o -> [P(o,b=0), P(o,b=1)]) and R of the channel x -> o (worst-case bits)"""
    J = {o: [0.0, 0.0] for o in range(NX)}
    par = lambda x: bin(x).count("1") % 2
    maj = lambda x: int(bin(x).count("1") >= 2)
    for x in range(NX):
        px = 1 / NX
        if name in ("clean-parity", "blackwell-id", "blackwell-perm"):
            if name == "blackwell-perm":
                x1, x2, x3 = x & 1, (x >> 1) & 1, (x >> 2) & 1
                o = (x1 ^ x2 ^ x3) | (x2 << 1) | (x3 << 2)
            else:
                o = x
            b = par(x) if name == "clean-parity" else (x & 1)
            J[o][b] += px
        else:
            b = par(x) if name == "noisy-parity" else maj(x)
            for e in range(NX):
                k = bin(e).count("1")
                J[x ^ e][b] += px * p ** k * (1 - p) ** (n - k)
    return J


def channel_R(name, p=0.1):
    # Lambda of x -> o
    if name in ("clean-parity", "blackwell-id", "blackwell-perm"):
        return math.log2(NX)
    return math.log2(NX * (1 - p) ** n)  # sum_o max_x P(o|x) = 8 (1-p)^3


if __name__ == "__main__":
    best = formula_sizes(11)
    par_tt = sum(1 << x for x in range(NX) if bin(x).count("1") % 2)
    out = {"min_leaves_parity3": best.get(par_tt), "n_functions_reached": len(best)}
    ok = best.get(par_tt) == 10
    for name in ("clean-parity", "noisy-parity", "noisy-majority", "blackwell-id", "blackwell-perm"):
        J = instance(name)
        s0 = max(sum(v[0] for v in J.values()), sum(v[1] for v in J.values()))
        sstar = sum(max(v) for v in J.values())
        G = math.log2(sstar / s0)
        R = channel_R(name)
        curve = []
        for T in range(1, 12):
            sT = max(sum(J[o][evalf(tt, o)] for o in range(NX)) for tt, sz in best.items() if sz <= T)
            curve.append(math.log2(sT / s0))
        mono = all(curve[i] <= curve[i + 1] + 1e-12 for i in range(len(curve) - 1))
        below = all(c <= G + 1e-12 for c in curve) and G <= R + 1e-12
        Tsat = next(T for T, c in zip(range(1, 12), curve) if abs(c - G) < 1e-12)
        out[name] = dict(s0=s0, s_star=sstar, Gamma_star=G, R=R, curve=curve, T_saturation=Tsat,
                         monotone=mono, below_ceiling=below)
        ok &= mono and below
        print(f"{name:15s} Gamma*={G:.3f} R={R:.3f} T_sat={Tsat} curve=", [round(c, 3) for c in curve])
    out["PASS"] = bool(ok)
    print("min leaves for parity3 =", out["min_leaves_parity3"], "PASS" if ok else "FAIL")
    json.dump(out, open("../results/circuit_budget.json", "w"), indent=1)
