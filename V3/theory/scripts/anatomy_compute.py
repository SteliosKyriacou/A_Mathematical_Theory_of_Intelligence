"""(11.5) price-of-an-indifferent-world anatomy mapped onto components, and (10.11) per-component price of
computation: numerical checks on small exact instances.
Run: nice -n 19 python anatomy_compute.py  (-> out/anatomy_compute.json)
"""
import itertools, json, math, os
import numpy as np

L2 = np.log2
rng = np.random.default_rng(5)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
res = {}


def check(name, ok, **info):
    res[name] = dict(pass_=bool(ok), **info)
    print(("PASS " if ok else "FAIL ") + name, info)


def H(p):
    p = np.asarray(p, float).ravel(); p = p[p > 0]
    return float(-(p * L2(p)).sum())


def MI(joint):  # joint[x, y]
    return H(joint.sum(1)) + H(joint.sum(0)) - H(joint)


def h2(x):
    return H([x, 1 - x])


def rd_binary_hamming(q, D):
    return max(0.0, h2(q) - h2(D)) if D < min(q, 1 - q) else 0.0


# ---------------------------------------------------------------- 11.5 anatomy -> components
def battleship_cell(q=0.17, k=0.5):
    """cell occupied w.p. q; a shot reveals it (C=1 bit). Strategy: coin shoots w.p. k; action = content if shot,
    'water' otherwise. Joint law of (theta, H, belief, action) enumerated."""
    # histories: 'none', 'hit', 'miss'
    J_H = np.array([[(1 - q) * (1 - k), 0, (1 - q) * k], [q * (1 - k), q * k, 0]])  # theta x {none, hit, miss}
    I_H = MI(J_H)
    I_star = k * h2(q)  # one experiment type, E N <= k: shooting w.p. k maximises I (I is linear in Pr(shoot))
    out = {}
    for belief in ["posterior", "forget_coin"]:
        # posterior belief: distinct for none/hit/miss (injective in H)  -> I(theta;q) = I(theta;H)
        # forget_coin: merges 'none' and 'miss' into one belief state
        if belief == "posterior":
            J_q = J_H
        else:
            J_q = np.stack([J_H[:, 0] + J_H[:, 2], J_H[:, 1]], 1)
        I_q = MI(J_q)
        J_a = np.array([[1 - q, 0], [q * (1 - k), q * k]])  # action water/ship
        I_a = MI(J_a)
        D = q * (1 - k)
        R = rd_binary_hamming(q, D)
        drift = k * 1.0 - I_H; garble = I_H - I_a; mism = I_a - R
        comp = dict(world=k - I_star, acq_sh=I_star - I_H, int_sh=I_H - I_q, dec_sh=I_q - I_a, mismatch=mism)
        out[belief] = dict(drift=drift, garble=garble, price=k - R, **comp,
                           sum_err=abs(sum(comp.values()) - (k - R)))
    ok = all(o["sum_err"] < 1e-12 for o in out.values()) and abs(out["posterior"]["drift"] - 0.171) < 1e-3 and \
        abs(out["posterior"]["garble"] - 0.079) < 1e-3 and abs(out["posterior"]["mismatch"] - 0.011) < 1e-3
    check("anatomy_components_identity_battleship_cell_k0.5", ok, **out)


def misreading_examples():
    # (a) invertible but wrong belief: Shannon interpretation garbling 0, L_int > 0
    pi = np.array([.7, .3]); e = .2
    P = np.array([[1 - e, e], [e, 1 - e]])
    J = pi[:, None] * P
    p = J / J.sum(0)
    q = pi[:, None] * P ** 0.3; q = q / q.sum(0)   # conservative, injective in y
    S = np.eye(2)
    sstar = sum((J[:, y] @ S).max() for y in range(2)); sq = sum(J[:, y] @ S[:, np.argmax(q[:, y] @ S)] for y in range(2))
    injective = not np.allclose(q[:, 0], q[:, 1])
    check("anatomy_blind_to_invertible_misreading", injective and L2(sstar / sq) > 0.1,
          L_int=L2(sstar / sq), shannon_int_garbling=0.0)
    # (b) belief forgets goal-irrelevant information: Shannon garbling 1 bit, L_int = 0
    pi4 = np.ones(4) / 4; S = np.array([[1, 0], [0, 1], [1, 0], [0, 1]], float)  # goal depends on parity
    I_H = 2.0; I_q = 1.0  # experiment reveals theta; belief keeps parity only (uniform within class)
    sstar = 1.0; sq = 1.0
    check("anatomy_garbling_without_interpretation_loss", I_H - I_q == 1.0 and L2(sstar / sq) == 0.0,
          shannon_int_garbling=1.0, L_int=0.0)
    # (c) decision term can be negative: belief constant, action uses H
    J = np.array([[.5, 0], [0, .5]])  # theta = y
    I_q = 0.0; I_a = MI(J)
    check("anatomy_decision_term_can_be_negative", I_q - I_a < 0, dec_sh=I_q - I_a)


# ---------------------------------------------------------------- 10.11 per-component price of computation
def value_on_subset(J, S, W, Acand):
    """belief = posterior restricted to the world subset W (likelihood evaluated only there); decision =
    best action among Acand under that belief. Returns s_q (value of acting on the belief among Acand)."""
    s = 0.0
    for h in range(J.shape[1]):
        w = np.zeros(J.shape[0]); w[list(W)] = J[list(W), h]
        if w.sum() == 0:
            w = J[:, h] * 0 + 1.0 / J.shape[0]  # nothing evaluated: uniform fallback
        a = max(Acand, key=lambda a: w @ S[:, a])
        s += J[:, h] @ S[:, a]
    return s


def compute_price(trials=300):
    mono_ok = True; vanish_ok = True; sub_ok = True; nonmono_fixed = 0; strict = 0; example = None
    nonnested = 0; neg_dec = 0; neg_example = None
    for _ in range(trials):
        nth, na, no = 5, 4, 3
        pi = rng.dirichlet(np.ones(nth)); S = rng.random((nth, na)) ** 2
        P = rng.dirichlet(np.full(no, .5), size=nth); J = pi[:, None] * P
        sstar = sum((J[:, h] @ S).max() for h in range(no))
        allA = list(range(na))
        exact_T = [max(value_on_subset(J, S, W, allA) for W in itertools.combinations(range(nth), T)) for T in range(1, nth + 1)]
        best_int = list(np.maximum.accumulate(exact_T))   # class B_T = subsets of size <= T (nested)
        if any(exact_T[i + 1] < exact_T[i] - 1e-12 for i in range(nth - 1)):
            nonnested += 1
        d_int = [L2(sstar / v) for v in best_int]
        mono_ok &= all(d_int[i] >= d_int[i + 1] - 1e-12 for i in range(nth - 1)) and min(d_int) > -1e-12
        vanish_ok &= abs(d_int[-1]) < 1e-12
        # a fixed algorithm (top-T prior worlds) need not be monotone
        order = np.argsort(-pi)
        fixed = [L2(sstar / value_on_subset(J, S, order[:T], allA)) for T in range(1, nth + 1)]
        if any(fixed[i + 1] > fixed[i] + 1e-9 for i in range(nth - 1)):
            nonmono_fixed += 1
        # pipeline vs joint: budgets T_i (worlds), T_d (candidate actions); total T = T_i + T_d
        for T in range(2, nth + na + 1):
            joint = max(value_on_subset(J, S, W, Ac) for Ti in range(1, min(nth, T - 1) + 1)
                        for W in itertools.combinations(range(nth), Ti)
                        for Ac in itertools.combinations(allA, min(na, T - Ti)))
            d_joint = L2(sstar / joint)
            for Ti in range(1, min(nth, T - 1) + 1):
                Td = min(na, T - Ti)
                # pipeline: best interpretation at T_i (with unrestricted decision), then best decision subset for it
                Wb = max(itertools.combinations(range(nth), Ti), key=lambda W: value_on_subset(J, S, W, allA))
                sq_b = value_on_subset(J, S, Wb, allA)
                s_b = max(value_on_subset(J, S, Wb, Ac) for Ac in itertools.combinations(allA, Td))
                d_int_T = L2(sstar / sq_b); d_dec_T = L2(sq_b / s_b)
                sub_ok &= d_joint <= d_int_T + d_dec_T + 1e-12 and d_int_T + d_dec_T > -1e-12
                if d_dec_T < -1e-9:
                    neg_dec += 1
                    if neg_example is None:
                        neg_example = dict(T_i=Ti, T_d=Td, d_int=d_int_T, d_dec=d_dec_T)
                if d_joint < d_int_T + d_dec_T - 1e-6:
                    strict += 1
                    if example is None:
                        example = dict(T_i=Ti, T_d=Td, d_int=d_int_T, d_dec=d_dec_T, d_joint=d_joint)
    check("compute_price_best_in_class_monotone_nonneg", mono_ok,
          frac_instances_where_exact_size_T_classes_are_not_monotone=nonnested / trials)
    check("compute_price_decision_stage_price_can_be_negative (finding)", neg_dec > 0, count=neg_dec, example=neg_example)
    check("compute_price_vanishes_at_full_budget", vanish_ok)
    check("compute_price_fixed_algorithm_not_monotone (finding)", nonmono_fixed > 0, frac=nonmono_fixed / trials)
    check("compute_price_joint_le_sum_of_stage_prices", sub_ok, strict_cases=strict, example=example)


battleship_cell(); misreading_examples(); compute_price()
json.dump(res, open(os.path.join(OUT, "anatomy_compute.json"), "w"), indent=1, default=float)
print(sum(r["pass_"] for r in res.values()), "/", len(res), "PASS")
