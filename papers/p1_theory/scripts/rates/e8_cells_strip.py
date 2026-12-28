"""E8: (a) anatomy of the price for i.i.d. Battleship cells (q = 0.17, one noiseless shot, Hamming) at
budgets k < 1, where the optimal strategies shoot with a coin-decided probability k and otherwise guess water;
(b) zero-error expected shots on the 1x12 strip with ships of lengths 2 and 3 under two priors: uniform over the
64 distinguishable occupancy patterns (used in P1), and the board generator's uniform prior over the 72 labelled
placements (ship 2 and ship 3 placed one after the other; patterns of an adjacent 2+3 pair arise twice).
Run from this directory: /home/stelios/repos/mti/.venv/bin/python e8_cells_strip.py -> results/e8_cells_strip.json
"""
import itertools, json, math
from functools import lru_cache
from p4lib import h2


def cells_anatomy(q, k):
    """kC - R(D) = drift + garbling + mismatch for the strategy 'shoot with prob. k, else guess water' (C = 1)."""
    D = q * (1 - k)                       # optimal distortion D*(k) = q(1-k)^+
    I_H = k * h2(q)                       # information gathered: h(q) bits on the shot fraction
    I_a = h2(k * q) - q * h2(k)           # a = theta if shot, 0 otherwise
    R_D = h2(q) - h2(D) if D < min(q, 1 - q) else 0.0
    return dict(q=q, k=k, D=D, kC=k, I_H=I_H, I_a=I_a, R_D=R_D,
                price=k - R_D, drift=k - I_H, garble=I_H - I_a, mismatch=I_a - R_D)


def strip_patterns(n=12, ships=(2, 3)):
    labelled = []
    for starts in itertools.product(*[range(n - L + 1) for L in ships]):
        segs = [set(range(s, s + L)) for s, L in zip(starts, ships)]
        if any(a & b for a, b in itertools.combinations(segs, 2)):
            continue
        labelled.append(frozenset().union(*segs))
    return labelled


def zero_error_shots(patterns, weights):
    pats = sorted(set(patterns), key=sorted)
    w = {p: 0.0 for p in pats}
    for p, x in zip(patterns, weights):
        w[p] += x
    idx = {p: i for i, p in enumerate(pats)}
    W = [w[p] for p in pats]
    ncell = 1 + max(max(p) for p in pats)
    masks = [sum(1 << idx[p] for p in pats if j in p) for j in range(ncell)]

    def mass(S):
        return sum(W[i] for i in range(len(pats)) if S >> i & 1)

    @lru_cache(maxsize=None)
    def V(S):
        if bin(S).count("1") <= 1:
            return 0.0
        m = mass(S); best = math.inf
        for mk in masks:
            h = S & mk
            if h and h != S:
                best = min(best, 1 + (mass(h) * V(h) + mass(S & ~mk) * V(S & ~mk)) / m)
        return best
    return len(pats), V((1 << len(pats)) - 1)


if __name__ == "__main__":
    out = {"cells": [cells_anatomy(0.17, k) for k in (0.25, 0.5, 0.75, 1.0)]}
    for r in out["cells"]:
        print("cells q=0.17 k={k:.2f}: price {price:.3f} = drift {drift:.3f} + garbling {garble:.3f} + mismatch {mismatch:.3f}  (D={D:.4f})".format(**r))
    lab = strip_patterns()
    uniq = sorted(set(lab), key=sorted)
    M_u, e_u = zero_error_shots(uniq, [1.0] * len(uniq))
    M_l, e_l = zero_error_shots(lab, [1.0] * len(lab))
    out["strip1x12"] = dict(labelled_placements=len(lab), occupancy_patterns=len(uniq),
                            zero_error_shots_uniform_patterns=e_u, zero_error_shots_generator_prior=e_l)
    print(f"1x12 strip ships 2+3: {len(lab)} labelled placements, {len(uniq)} occupancy patterns; "
          f"zero-error expected shots {e_u:.4f} (uniform on patterns), {e_l:.4f} (generator prior)")
    checks = [("k=0.5 anatomy sums to price", abs(out['cells'][1]['price'] - out['cells'][1]['drift'] - out['cells'][1]['garble'] - out['cells'][1]['mismatch']) < 1e-12),
              ("k=1 all drift", abs(out['cells'][3]['garble']) < 1e-12 and abs(out['cells'][3]['mismatch']) < 1e-9),
              ("64 patterns / 72 placements", len(uniq) == 64 and len(lab) == 72)]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    out["checks"] = {n: bool(o) for n, o in checks}
    json.dump(out, open("results/e8_cells_strip.json", "w"), indent=1)
