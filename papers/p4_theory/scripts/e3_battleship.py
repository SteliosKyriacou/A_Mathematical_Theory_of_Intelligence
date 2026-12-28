"""E3: Battleship-like components with noiseless shots (deterministic experiments).
World = n independent small boards (i.i.d. components); experiments = shots at a cell
of one board (hit/miss).  By Theorem 1 the n-board limit is the single-board D*(k).

Computes, for each board:
  * D*(k) for three goals: g1 identify the placement (sink everything),
    g2 name one ship cell (hit something), g3 per-cell board reconstruction;
  * the cooperative benchmark for g1: D_pi(kC), C = 1 bit per binary answer,
    pi uniform on M placements (Hamming);
  * min expected shots for zero-error identification (D*(k)=0 threshold) vs log2 M;
  * separation test: exploration policies optimal for g1, and greedy infomax,
    evaluated on g2 (final action re-optimised for g2), vs the g2-optimal frontier.
"""
import itertools, json, math, sys
import numpy as np
from p4lib import lower_hull, hull_eval, h2, exact_hull


def placements(R, Cc, ships):
    """all non-overlapping placements of ships (lengths) on an R x Cc board -> list of frozensets"""
    singles = []
    for ln in ships:
        opts = []
        for r in range(R):
            for c in range(Cc):
                if c + ln <= Cc:
                    opts.append(frozenset((r, c + i) for i in range(ln)))
                if ln > 1 and r + ln <= R:
                    opts.append(frozenset((r + i, c) for i in range(ln)))
        singles.append(opts)
    out = set()
    for combo in itertools.product(*singles):
        cells = set()
        ok = True
        for s in combo:
            if cells & s:
                ok = False; break
            cells |= s
        if ok:
            out.add(frozenset(cells))
    return sorted(out, key=lambda s: sorted(s))


class Board:
    def __init__(self, R, Cc, ships):
        self.cellsxy = [(r, c) for r in range(R) for c in range(Cc)]
        self.T = placements(R, Cc, ships)
        self.M = len(self.T)
        self.occ = np.array([[1 if xy in t else 0 for xy in self.cellsxy] for t in self.T])  # M x cells
        self.full = (1 << self.M) - 1
        self.masks = []  # per cell: bitmask of placements with a hit
        for j in range(len(self.cellsxy)):
            m = 0
            for i in range(self.M):
                if self.occ[i, j]:
                    m |= 1 << i
            self.masks.append(m)

    def members(self, S):
        return [i for i in range(self.M) if S >> i & 1]

    def goal_bayes(self, S, g):
        idx = self.members(S); m = len(idx)
        if g == "g1":
            return 1 - 1 / m
        occ = self.occ[idx].mean(0)
        if g == "g2":
            return 1 - occ.max()
        if g == "g3":
            return float(np.minimum(occ, 1 - occ).mean())

    def children(self, S):
        """informative shots: list of (cell, (prob_hit, S_hit), (prob_miss, S_miss))"""
        m = bin(S).count("1")
        out = []
        for j, mk in enumerate(self.masks):
            h = S & mk
            if h and h != S:
                ph = bin(h).count("1") / m
                out.append((j, (ph, h), (1 - ph, S & ~mk)))
        return out

    def solve(self, lam, g, policy_goal=None):
        """Lagrangian-optimal policy for goal policy_goal (default g); returns (EN, E d_g)."""
        pg = policy_goal or g
        memo = {}
        def V(S):
            if S in memo:
                return memo[S]
            stopW = self.goal_bayes(S, pg)
            best = (stopW, 0.0, self.goal_bayes(S, g))
            for j, (ph, Sh), (pm, Sm) in self.children(S):
                a, b = V(Sh), V(Sm)
                W = lam + ph * a[0] + pm * b[0]
                if W < best[0] - 1e-12:
                    best = (W, 1 + ph * a[1] + pm * b[1], ph * a[2] + pm * b[2])
            memo[S] = best
            return best
        _, N, D = V(self.full)
        return N, D

    def frontier(self, g, policy_goal=None, lams=None):
        if lams is None:
            return exact_hull(lambda l: self.solve(l, g, policy_goal))
        return lower_hull([self.solve(l, g, policy_goal) for l in lams])

    def infomax_points(self, g, depth_max=40):
        """greedy max-entropy shot (= max information, deterministic outcomes), run m steps."""
        pts = []
        for m in range(depth_max + 1):
            def run(S, t):
                ch = self.children(S)
                if t == m or not ch:
                    return 0.0, self.goal_bayes(S, g)
                j, (ph, Sh), (pm, Sm) = max(ch, key=lambda c: (h2(c[1][0]), -c[0]))
                a, b = run(Sh, t + 1), run(Sm, t + 1)
                return 1 + ph * a[0] + pm * b[0], ph * a[1] + pm * b[1]
            pts.append(run(self.full, 0))
        return lower_hull(pts)


def coop_hamming(M, R):
    """distortion-rate for uniform M-ary source, Hamming: solve log M - h(D) - D log(M-1) = R"""
    if R >= math.log2(M):
        return 0.0
    lo, hi = 0.0, 1 - 1 / M
    for _ in range(100):
        mid = (lo + hi) / 2
        r = math.log2(M) - h2(mid) - mid * math.log2(M - 1)
        if r > R:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


if __name__ == "__main__":
    boards = {"strip1x10_ship3": (1, 10, [3]), "board4x4_ship3": (4, 4, [3]),
              "strip1x12_ships2+3": (1, 12, [2, 3])}
    res = {}
    for name, spec in boards.items():
        B = Board(*spec)
        M = B.M
        f1 = B.frontier("g1")
        k0 = [x for x, y in f1 if y < 1e-12][0]   # zero-error expected shots
        r = dict(M=M, log2M=math.log2(M), zero_error_expected_shots=k0)
        rows = []
        for k in [0.5, 1, 2, 3, 4, 5, 6, 8]:
            rows.append(dict(k=k, g1_unc=hull_eval(f1, k), g1_coop=coop_hamming(M, k * 1.0)))
        r["g1"] = rows
        # separation test on g2 and g3
        f2 = B.frontier("g2"); f2_from_g1 = B.frontier("g2", policy_goal="g1"); f2_info = B.infomax_points("g2")
        f3 = B.frontier("g3"); f3_info = B.infomax_points("g3")
        sep = []
        for k in [0.5, 1, 1.5, 2, 3, 4]:
            sep.append(dict(k=k, g2_opt=hull_eval(f2, k), g2_with_g1_policy=hull_eval(f2_from_g1, k),
                            g2_with_infomax=hull_eval(f2_info, k), g3_opt=hull_eval(f3, k),
                            g3_with_infomax=hull_eval(f3_info, k)))
        r["separation"] = sep
        res[name] = r
        print(f"== {name}: M={M} placements, log2 M={math.log2(M):.3f}, zero-error expected shots={k0:.4f}")
        for x in rows:
            print("  k={k:4}: identify placement  uncoop D*={g1_unc:.4f}   coop D_pi(k)={g1_coop:.4f}".format(**x))
        for x in sep:
            print("  k={k:4}: g2 opt={g2_opt:.4f} g1-policy={g2_with_g1_policy:.4f} infomax={g2_with_infomax:.4f} | g3 opt={g3_opt:.4f} infomax={g3_with_infomax:.4f}".format(**x))
        sys.stdout.flush()
    # i.i.d. Bernoulli cells (classic 17/100 density), single-cell shots: closed form check
    q = 0.17
    res["bernoulli_cells"] = dict(q=q, H=h2(q),
        rows=[dict(k=k, unc=q * max(0, 1 - k), coop=(lambda v: 0 if v <= 0 else __import__('p4lib').h2inv(v))(h2(q) - k)) for k in [0.25, 0.5, 0.658, 0.75, 1.0]])
    print("Bernoulli cells q=0.17:", res["bernoulli_cells"])
    json.dump(res, open("../results/e3_battleship.json", "w"), indent=1)
