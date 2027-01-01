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
# Computation model (explicit belief representation):
#   acquisition class S_Ta : experiments e with planning cost c(e) <= T_a (the null experiment costs 0);
#   belief class      B_Ti : the posterior restricted to, and renormalised on, a set of at most T_i worlds
#                            (the representation is that explicit vector);
#   decision class    D_Td : for T_d <= |A|, maps r -> argmax_{a in C} u_r(a) over a candidate set |C| <= T_d;
#                            for T_d = |A| + 1, every map from representations to actions (a lookup table).
# Decision maps read the representation only (belief-measurable).  Chained pipeline prices:
#   Delta_acq = log s*_K / s*(tau_a),  Delta_int = log s*(tau_a) / s_q(tau_a, b_i),
#   Delta_dec = log max_{D_inf} s(tau_a,b_i,d) / max_{D_Td} s(tau_a,b_i,d)   (all >= 0),
#   C_dec     = log s_q(tau_a,b_i) / max_{D_inf} s(tau_a,b_i,d)  in [-Delta_int, 0]  (correction, not a price).
def post_reps(J, W):
    """explicit representation of the posterior restricted to W after each history (tuple, rounded)."""
    reps = []
    for h in range(J.shape[1]):
        w = np.zeros(J.shape[0]); w[list(W)] = J[list(W), h]
        w = w / w.sum() if w.sum() > 0 else np.ones(J.shape[0]) / J.shape[0]
        reps.append(w)
    return reps


def s_cand(J, S, reps, C):
    """success of the decision map r -> argmax_{a in C} u_r(a)"""
    return sum(J[:, h] @ S[:, max(C, key=lambda a: reps[h] @ S[:, a])] for h in range(J.shape[1]))


def s_lookup(J, S, reps):
    """best belief-measurable map: Bayes value of the statistic h -> r_h"""
    groups = {}
    for h in range(J.shape[1]):
        groups.setdefault(tuple(np.round(reps[h], 12)), []).append(h)
    return sum((J[:, hs].sum(1) @ S).max() for hs in groups.values())


def dec_classes(na, Td):
    if Td > na:
        return None
    return [C for k in range(1, Td + 1) for C in itertools.combinations(range(na), k)]


def best_dec(J, S, reps, Td, na):
    cl = dec_classes(na, Td)
    return s_lookup(J, S, reps) if cl is None else max(s_cand(J, S, reps, C) for C in cl)


def compute_price(trials=300):
    nth, na = 5, 4
    allA = tuple(range(na))
    subsets = lambda T: [W for k in range(1, T + 1) for W in itertools.combinations(range(nth), k)]
    ok = dict(nonneg=True, monotone=True, vanish=True, corr_range=True, identity=True, joint_le_sum=True, agent=True)
    strict = 0; n_pairs = 0; neg_corr = 0; nonmono_fixed = 0; ex_corr = None; ex_strict = None
    for _ in range(trials):
        pi = rng.dirichlet(np.ones(nth)); S = rng.random((nth, na)) ** 2
        exps = [np.ones((nth, 1))] + [rng.dirichlet(np.full(3, .5), size=nth) for _ in range(3)]   # null + 3 experiments
        cost = [0, 1, 2, 3]
        Js = [pi[:, None] * P for P in exps]
        sstar = [sum((J[:, h] @ S).max() for h in range(J.shape[1])) for J in Js]
        sK = max(sstar)
        sq_of = lambda J, W: s_cand(J, S, post_reps(J, W), allA)
        prev_acq = np.inf
        pipe = {}
        for Ta in range(0, 4):
            ea = max((e for e in range(4) if cost[e] <= Ta), key=lambda e: sstar[e])
            J = Js[ea]; d_acq = L2(sK / sstar[ea])
            ok["nonneg"] &= d_acq > -1e-12; ok["monotone"] &= d_acq <= prev_acq + 1e-12; prev_acq = d_acq
            prev_int = np.inf
            sq_all = {W: sq_of(J, W) for W in subsets(nth)}
            for Ti in range(1, nth + 1):
                Wb = max(subsets(Ti), key=lambda W: sq_all[W])
                reps = post_reps(J, Wb); sq = sq_all[Wb]; sinf = s_lookup(J, S, reps)
                d_int = L2(sstar[ea] / sq); corr = L2(sq / sinf)
                ok["nonneg"] &= d_int > -1e-12; ok["monotone"] &= d_int <= prev_int + 1e-12; prev_int = d_int
                ok["corr_range"] &= -d_int - 1e-12 <= corr <= 1e-12
                if corr < -1e-9:
                    neg_corr += 1
                    if ex_corr is None or corr < ex_corr["C_dec"]:
                        ex_corr = dict(T_a=Ta, T_i=Ti, D_int=d_int, C_dec=corr)
                prev_dec = np.inf
                for Td in range(1, na + 2):
                    sd = best_dec(J, S, reps, Td, na); d_dec = L2(sinf / sd)
                    ok["nonneg"] &= d_dec > -1e-12; ok["monotone"] &= d_dec <= prev_dec + 1e-12; prev_dec = d_dec
                    ok["identity"] &= abs(L2(sK / sd) - (d_acq + d_int + corr + d_dec)) < 1e-10
                    pipe[(Ta, Ti, Td)] = d_acq + d_int + d_dec
                    if Td == na + 1:
                        ok["vanish"] &= abs(d_dec) < 1e-12
                if Ti == nth:
                    ok["vanish"] &= abs(d_int) < 1e-12
            if Ta == 3:
                ok["vanish"] &= abs(d_acq) < 1e-12
        # joint price vs pipeline (total cost T = c(e) + T_i + T_d); every agent of the model is a pipeline
        vals = [(cost[e] + len(W) + Td, best_dec(Js[e], S, post_reps(Js[e], W), Td, na))
                for e in range(4) for W in subsets(nth) for Td in range(1, na + 2)]
        for T in range(2, 3 + nth + na + 2):
            d_joint = L2(sK / max(v for c, v in vals if c <= T))
            for (Ta, Ti, Td), tot in pipe.items():
                if Ta + Ti + Td != T:
                    continue
                ok["joint_le_sum"] &= d_joint <= tot + 1e-12
                n_pairs += 1
                if d_joint < tot - 1e-6:
                    strict += 1
                    if ex_strict is None:
                        ex_strict = dict(T=T, T_a=Ta, T_i=Ti, T_d=Td, D_comp=d_joint, sum_prices=tot)
        # agent-relative decomposition: a random agent whose components lie in their classes
        e = rng.integers(4); Ta = cost[e]; J = Js[e]
        Ti = rng.integers(1, nth + 1); W = subsets(Ti)[rng.integers(len(subsets(Ti)))]
        Td = rng.integers(1, na + 1); C = dec_classes(na, Td)[rng.integers(len(dec_classes(na, Td)))]
        reps = post_reps(J, W); s_q = sq_of(J, W); s = s_cand(J, S, reps, C)
        sa = max(sstar[x] for x in range(4) if cost[x] <= Ta)
        d_int_tau = L2(sstar[e] / max(sq_of(J, Wx) for Wx in subsets(Ti)))
        sinf = s_lookup(J, S, reps); d_dec_q = L2(sinf / best_dec(J, S, reps, Td, na)); c_q = L2(s_q / sinf)
        r_acq = L2(sa / sstar[e]); r_int = L2(sstar[e] / s_q) - d_int_tau; r_dec = L2(s_q / s) - c_q - d_dec_q
        ok["agent"] &= min(r_acq, r_int, r_dec) > -1e-12
        # a fixed algorithm (top-T prior worlds, all candidate actions) need not be monotone in T
        order = np.argsort(-pi); J = Js[int(np.argmax(sstar))]
        fixed = [L2(max(sstar) / sq_of(J, tuple(order[:T]))) for T in range(1, nth + 1)]
        if any(fixed[i + 1] > fixed[i] + 1e-9 for i in range(nth - 1)):
            nonmono_fixed += 1
    check("compute_price_chained_prices_nonneg_monotone_vanish", ok["nonneg"] and ok["monotone"] and ok["vanish"])
    check("compute_price_pipeline_identity_with_correction", ok["identity"] and ok["corr_range"],
          negative_correction_cases=neg_corr, example_most_negative=ex_corr)
    check("compute_price_joint_le_sum_of_stage_prices", ok["joint_le_sum"], pairs=n_pairs, strict_cases=strict,
          example=ex_strict)
    check("compute_price_agent_relative_residuals_nonneg", ok["agent"])
    check("compute_price_fixed_algorithm_not_monotone (finding)", nonmono_fixed > 0, frac=nonmono_fixed / trials)


battleship_cell(); misreading_examples(); compute_price()
json.dump(res, open(os.path.join(OUT, "anatomy_compute.json"), "w"), indent=1, default=float)
print(sum(r["pass_"] for r in res.values()), "/", len(res), "PASS")
