"""Battleship as a computation-budget example (small board, exact enumeration).

Board 5x5, two labelled ships of lengths 2 and 3, uniform over valid placements.  An agent
plays greedy 'shoot the most likely tile' but estimates hit probabilities from s posterior
samples (s = its computation budget: each sample is one consistent board, i.e. one simulator
roll-out of the world model).  Goal per decision (P1 style): 'the t-th shot hits'.
For each budget s we report, at shot t = 5:
   s_agent = hit rate of the agent's t-th shot,
   s*_post = mean over games of max_x P(x occupied | agent's own history)   (unbiased for
             s*(S, P_tau): the Bayes value of the agent's own experience; P1 Sec. 3.1),
   s0      = max_x P(x occupied) (blind value),
   Gamma = log2(s_agent/s0), Gamma*(S,P_tau) = log2(s*_post/s0), conversion loss = difference.
Expected: conversion loss -> 0 as s grows (computation-limited at small s, then information-
limited: Gamma saturates at Gamma*(S,P_tau) <= log2(1/s0)).
Writes ../results/battleship_compute.json.
"""
import json, math
import numpy as np

rng = np.random.default_rng(5)
R = C = 5
LENS = (2, 3)


def lines(L):
    out = []
    for r in range(R):
        for c in range(C - L + 1):
            out.append(frozenset((r, c + i) for i in range(L)))
    for r in range(R - L + 1):
        for c in range(C):
            out.append(frozenset((r + i, c) for i in range(L)))
    return out


boards = []
for a in lines(LENS[0]):
    for b in lines(LENS[1]):
        if not (a & b):
            boards.append(a | b)
B = len(boards)
occ = np.zeros((B, R * C), dtype=bool)
for i, bd in enumerate(boards):
    for (r, c) in bd:
        occ[i, r * C + c] = True
s0 = occ.mean(axis=0).max()


def play(s_budget, t_target=5, games=5000):
    hits, spost = 0, 0.0
    for g in range(games):
        truth = rng.integers(B)
        alive = np.ones(B, dtype=bool)
        shot = np.zeros(R * C, dtype=bool)
        for t in range(1, t_target + 1):
            idx = np.flatnonzero(alive)
            p_exact = occ[idx].mean(axis=0)
            p_exact[shot] = -1
            if s_budget is None:
                est = p_exact
            else:
                samp = occ[rng.choice(idx, size=s_budget, replace=True)].mean(axis=0)
                samp = samp + 1e-9 * rng.random(R * C)   # random tie-breaking
                samp[shot] = -1
                est = samp
            x = int(np.argmax(est))
            if t == t_target:
                spost += p_exact.max()
                hits += occ[truth, x]
            shot[x] = True
            alive &= occ[:, x] == occ[truth, x]
    return hits / games, spost / games


def exact_ceiling(t_target=5):
    """Exact s*_k: best adaptive strategy of t_target-1 shots, then the best unshot tile (DP over histories).
    Unnormalised values: counts of boards; returns (s*_k, first shot of an optimal strategy)."""
    from functools import lru_cache
    occT = occ.T.copy()  # tiles x boards

    @lru_cache(maxsize=None)
    def V(hist):
        alive = np.ones(B, dtype=bool)
        shot = set()
        for (x, o) in hist:
            alive &= occT[x] == o
            shot.add(x)
        if not alive.any():
            return 0
        cnt = occT[:, alive].sum(axis=1)
        if len(hist) == t_target - 1:
            return int(max(cnt[x] for x in range(R * C) if x not in shot))
        best = 0
        for x in range(R * C):
            if x in shot:
                continue
            v = sum(V(tuple(sorted(hist + ((x, o),)))) for o in (False, True))
            best = max(best, v)
        return best

    top = V(())
    return top / B


if __name__ == "__main__":
    out = dict(n_boards=B, s0=s0, log2_inv_s0=math.log2(1 / s0), rows=[])
    s_ex = exact_ceiling()
    out["s_star_k_exact"] = s_ex
    out["Gamma_star_k_exact"] = math.log2(s_ex / s0)
    print("exact ceiling: s*_k", round(s_ex, 4), "Gamma*_k", round(math.log2(s_ex / s0), 3))
    for s in (1, 2, 4, 8, 16, 64, None):
        sa, sp = play(s)
        row = dict(samples=s if s is not None else "exact", s_agent=sa, s_star_post=sp,
                   Gamma=math.log2(sa / s0) if sa > 0 else None, Gamma_star_own=math.log2(sp / s0),
                   conversion_loss_bits=math.log2(sp / sa) if sa > 0 else None)
        out["rows"].append(row)
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items()})
    ex = out["rows"][-1]
    small = out["rows"][0]
    ok = small["conversion_loss_bits"] > 0.1 and abs(ex["conversion_loss_bits"]) < 0.1
    # the exact ceiling dominates every agent's own-experience value (up to Monte Carlo error, 3 s.e.)
    ok = ok and all(r["s_star_post"] <= s_ex + 3 * 0.5 / math.sqrt(5000) for r in out["rows"])
    out["acquisition_gap_exact_agent_bits"] = out["Gamma_star_k_exact"] - ex["Gamma_star_own"]
    out["PASS"] = bool(ok)
    print("boards", B, "s0", round(s0, 4), "PASS" if ok else "FAIL")
    json.dump(out, open("../results/battleship_compute.json", "w"), indent=1, default=float)
