"""Cross-check of the Battleship numbers in P1 (Sec. "Worked examples", Cor. "Battleship ceiling").

(1) The exact instance: a 1x5 strip with one ship of length 2, uniform over its 4 positions,
    goal "the shot hits".  Computes s0, s_full, the value V(L) of Theorem thm:value by the linear
    program (eq. valuelp) on a grid of budgets, the best menu D(2), the Bayes value of the question
    "is the ship in the left part?", and, for every first shot x, the blind and Bayes values of
    "the second shot (at another tile) hits".  The same values are machine-checked in
    lean/MTI/MTI/Battleship.lean (strip_blind, strip_full, strip_question, strip_value_le, strip_shot).
(2) The 8x8 game (exp/p3/battleship/out/s0_by_L.json, exact enumeration of the board prior per
    multiset L of ship lengths): s0 range, per-shot control ceiling log2(1/s0), log2 of the number
    of boards, the chain-rule budget 40 log2 9 + 15, and the certificate example (L = [2,3,4,5]).

Run from the repository root:  .venv/bin/python papers/p1_theory/scripts/battleship_example.py
Writes papers/p1_theory/scripts/out/battleship_example.json.
"""
import itertools, json, math, os
import numpy as np
from scipy.optimize import linprog

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "out", "battleship_example.json")


def lp_value(pi, S, L):
    """V(L) = max sum pi x S  s.t. x(t,.) in simplex, x(t,a) <= y(a), sum y <= L  (eq. valuelp)."""
    T, A = S.shape
    nx = T * A
    c = -np.concatenate([(pi[:, None] * S).ravel(), np.zeros(A)])
    Aeq = np.zeros((T, nx + A))
    for t in range(T):
        Aeq[t, t * A:(t + 1) * A] = 1
    Aub = np.zeros((nx + 1, nx + A))
    for t in range(T):
        for a in range(A):
            Aub[t * A + a, t * A + a] = 1
            Aub[t * A + a, nx + a] = -1
    Aub[nx, nx:] = 1
    r = linprog(c, A_ub=Aub, b_ub=np.concatenate([np.zeros(nx), [L]]), A_eq=Aeq, b_eq=np.ones(T),
                bounds=(0, None), method="highs",
                options=dict(primal_feasibility_tolerance=1e-10, dual_feasibility_tolerance=1e-10))
    assert r.status == 0, r.message
    return -r.fun


def bayes_value(pi, S, f):
    """s*(S, P) for the deterministic channel o = f(theta)."""
    out = {}
    for t, o in enumerate(f):
        out.setdefault(o, np.zeros(S.shape[1]))
        out[o] += pi[t] * S[t]
    return sum(v.max() for v in out.values()), len(out)


def strip():
    n, T = 5, 4
    occ = [{t, t + 1} for t in range(T)]
    pi = np.full(T, 1 / T)
    S = np.array([[1.0 if a in occ[t] else 0.0 for a in range(n)] for t in range(T)])
    s0 = (pi @ S).max()
    sfull = float(pi @ S.max(axis=1))
    grid = [1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0]
    V = {L: lp_value(pi, S, L) for L in grid}
    Vdev = max(abs(V[L] - min(L * s0, sfull)) for L in grid)
    D2 = max(sum(pi[t] * max(S[t, a] for a in B) for t in range(T))
             for B in itertools.combinations(range(n), 2))
    q_val, q_out = bayes_value(pi, S, [t <= 1 for t in range(T)])
    shots = {}
    for x in range(n):
        Sx = S.copy(); Sx[:, x] = 0.0            # the second shot must go to another tile
        s0x = (pi @ Sx).max()
        val, nout = bayes_value(pi, Sx, ["hit" if x in occ[t] else "water" for t in range(T)])
        shots[x] = dict(s0=s0x, s_star=val, Lambda=nout, Gamma_star_bits=math.log2(val / s0x))
    return dict(s0=s0, s_full=sfull, control_ceiling_bits=math.log2(1 / s0),
                V={str(L): V[L] for L in grid}, V_minus_min_Ls0_sfull_maxabs=Vdev,
                corner_Lc=sfull / s0, D2=D2,
                question=dict(s_star=q_val, Lambda=q_out, Gamma_star_bits=math.log2(q_val / s0)),
                first_shot=shots)


def game():
    d = json.load(open(os.path.join(ROOT, "exp/p3/battleship/out/s0_by_L.json")))
    s0s = {k: v["s0"] for k, v in d.items()}
    lo, hi = min(s0s.values()), max(s0s.values())
    nconf = {k: v["n_configs"] for k, v in d.items()}
    L = "[2, 3, 4, 5]"
    s0, N = s0s[L], nconf[L]
    beta = 0.01
    s1 = beta + (1 - beta) * s0
    kl = s1 * math.log2(s1 / s0) + (1 - s1) * math.log2((1 - s1) / (1 - s0))
    # innate knowledge of L (Sec. nature-nurture): reference prior = unconditional generator prior pi
    piL = {k: v["pi_L"] for k, v in d.items()}
    marg = sum(piL[k] * np.array(v["marg"]) for k, v in d.items())   # marginals stored to 6 decimals
    s0_unc = float(marg.max())
    sL = sum(piL[k] * s0s[k] for k in d)
    innate = dict(sum_piL=sum(piL.values()), s0_uncond=s0_unc, s_L_known=sL,
                  Gamma_star_bits=math.log2(sL / s0_unc), R_bits=math.log2(len(d)),
                  kappa=math.log2(sL / s0_unc) / math.log2(len(d)))
    return dict(
        innate=innate,
        n_multisets=len(d), s0_min=lo, s0_max=hi,
        ceiling_bits_min=math.log2(1 / hi), ceiling_bits_max=math.log2(1 / lo),
        log2_boards_min=math.log2(min(nconf.values())), log2_boards_max=math.log2(max(nconf.values())),
        log2_9=math.log2(9), log2_5=math.log2(5), budget_bits=40 * math.log2(9) + 15,
        cert=dict(L=L, s0=s0, argmax=d[L]["argmax"], N=N, log2N=math.log2(N), beta=beta, s1=s1,
                  certificate_bits=math.log2(s1 / s0),
                  R_peek_bits=math.log2(1 + beta * (N - 1)),
                  I_peek_upper_bits=beta * math.log2(N), fano_kl_bits=kl),
        nine_s0_min=9 * lo)


if __name__ == "__main__":
    res = dict(strip=strip(), game=game())
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)
    print(json.dumps(res, indent=1))
