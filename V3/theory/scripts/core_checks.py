"""V3 Theory step 1: numerical tests of the new claims (uniqueness of Gamma, knowledge theorem,
zero-budget reduction, wrong-prior propagation, alpha-interpretation bound).
Every claim is treated as a conjecture: random finite instances, PASS/FAIL, counterexamples recorded.
Run: nice -n 19 /home/stelios/repos/mti/.venv/bin/python core_checks.py   (-> out/core_checks.json)
"""
import json, math, os
import numpy as np

rng = np.random.default_rng(20261231)
L2 = np.log2
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
res = {}


def check(name, ok, **info):
    res[name] = dict(pass_=bool(ok), **info)
    print(("PASS " if ok else "FAIL ") + name, {k: v for k, v in info.items() if not isinstance(v, list)})


def simplex(n, conc=1.0):
    return rng.dirichlet(np.full(n, conc))


def Lam(P):  # P[theta, o]
    return P.max(0).sum()


def dH(p, q):
    if np.any((p > 0) != (q > 0)):
        return math.inf
    m = p > 0
    r = p[m] / q[m]
    return L2(r.max()) - L2(r.min())


# ---------------------------------------------------------------- 4.1 uniqueness of Gamma
def product_task_check(trials=2000):
    worst = 0.0
    for _ in range(trials):
        n1, n2, a1, a2, o1, o2 = rng.integers(2, 5, 6)
        p1, p2 = simplex(n1), simplex(n2)
        S1, S2 = rng.random((n1, a1)), rng.random((n2, a2))
        P1 = np.array([simplex(o1) for _ in range(n1)]); P2 = np.array([simplex(o2) for _ in range(n2)])
        # product task: world (t1,t2), action (b1,b2), gain S1*S2 ("both succeed")
        pi = np.kron(p1, p2); S = np.kron(S1, S2); P = np.kron(P1, P2)
        s0 = (pi @ S).max(); s01 = (p1 @ S1).max(); s02 = (p2 @ S2).max()
        bv = lambda pi, S, P: sum((pi[:, None] * P[:, o][:, None] * S).sum(0).max() for o in range(P.shape[1]))
        worst = max(worst, abs(s0 - s01 * s02), abs(bv(pi, S, P) - bv(p1, S1, P1) * bv(p2, S2, P2)),
                    abs(Lam(P) - Lam(P1) * Lam(P2)))
    check("uniq_product_task_multiplies_s0_sstar_Lambda", worst < 1e-12, max_abs_err=worst)


def uniqueness_alternatives():
    s = rng.uniform(0.01, 1, (5000, 4))  # s1, s01, s2, s02
    F_ratio = lambda x, y: x / y - 1
    lhs = F_ratio(s[:, 0] * s[:, 2], s[:, 1] * s[:, 3]); rhs = F_ratio(s[:, 0], s[:, 1]) + F_ratio(s[:, 2], s[:, 3])
    check("uniq_ratio_minus_one_violates_additivity (A2,A3,A4 hold)", np.max(np.abs(lhs - rhs)) > 1e-3,
          max_violation=float(np.max(np.abs(lhs - rhs))), F_1_half=F_ratio(1, 0.5))
    a = 2.0
    F_a = lambda x, y: a * L2(x) - L2(y)
    lhs = F_a(s[:, 0] * s[:, 2], s[:, 1] * s[:, 3]); rhs = F_a(s[:, 0], s[:, 1]) + F_a(s[:, 2], s[:, 3])
    check("uniq_a_log_s_minus_log_s0_satisfies_A1_A2_A4_fails_A3",
          np.max(np.abs(lhs - rhs)) < 1e-9 and abs(F_a(1, .5) - 1) < 1e-12 and abs(F_a(.3, .3)) > 0.1,
          F_at_blind=float(F_a(.3, .3)))
    # disjunctive composition: either succeeds -> failure probabilities multiply; F = log((1-s0)/(1-s))
    Ff = lambda x, y: L2((1 - y) / (1 - x))
    x1, y1, x2, y2 = (rng.uniform(0.01, .99, 5000) for _ in range(4))
    lhs = Ff(1 - (1 - x1) * (1 - x2), 1 - (1 - y1) * (1 - y2)); rhs = Ff(x1, y1) + Ff(x2, y2)
    # identification of 2 uniform worlds with 1 bit revealed: s0=1/2, s=1 -> failure measure infinite, R=1
    check("uniq_failure_measure_additive_under_disjunction_but_unbounded_by_R",
          np.max(np.abs(lhs - rhs)) < 1e-9, failure_measure_at_s1_s0half="inf", R_bits=1.0)


# ---------------------------------------------------------------- 6.1 knowledge theorem
def knowledge_theorem(trials=4000):
    worst = -np.inf; worst_omega = -np.inf; bayes_gap = []
    for _ in range(trials):
        nphi, nth, na, nz = rng.integers(2, 6, 4)
        mu = simplex(nphi); piphi = np.array([simplex(nth, 0.5) for _ in range(nphi)])
        S = rng.random((nth, na)); PZ = np.array([simplex(nz, 0.5) for _ in range(nphi)])
        Sbar = piphi @ S                       # [phi, a]
        pimu = mu @ piphi
        s_null = (pimu @ S).max()              # blind value under the marginal (= meta blind value)
        Q = np.array([simplex(na, 0.3) for _ in range(nz)])  # random agent Q(a|z)
        lhs = (mu[:, None] * PZ * (Sbar @ Q.T)).sum()
        worst = max(worst, lhs / (Lam(PZ) * s_null))
        # Bayes agent: s*(P_Z) <= Lambda s_null and >= s_null
        bayes = sum((mu * PZ[:, z]) @ Sbar for z in range(nz))
        bayes = sum(((mu * PZ[:, z])[:, None] * Sbar).sum(0).max() for z in range(nz))
        bayes_gap.append(bayes / (Lam(PZ) * s_null))
        # contamination form: data depends on (phi, theta)
        PZw = rng.dirichlet(np.full(nz, .5), size=(nphi, nth))     # [phi, theta, z]
        joint = mu[:, None] * piphi                                   # [phi, theta]
        lhs2 = sum((joint[:, :, None] * PZw[:, :, z][:, :, None] * S[None]).sum((0, 1)) @ Q[z] for z in range(nz))
        Lw = PZw.reshape(-1, nz).max(0).sum()
        worst_omega = max(worst_omega, lhs2 / (Lw * s_null))
    check("knowledge_theorem_E_s_rho_le_Lambda_PZ_s_null", worst <= 1 + 1e-12, max_ratio=float(worst))
    check("knowledge_theorem_bayes_agent_le", max(bayes_gap) <= 1 + 1e-12, max_ratio=float(max(bayes_gap)))
    check("knowledge_theorem_contamination_form_(phi,theta)", worst_omega <= 1 + 1e-12, max_ratio=float(worst_omega))
    # tightness: Phi = Theta, pi_phi = delta_phi, data = phi, identification goal
    n = 6; mu = np.ones(n) / n; S = np.eye(n); PZ = np.eye(n)
    lhs = 1.0; rhs = Lam(PZ) * (mu @ S).max()
    check("knowledge_theorem_tight_identification", abs(lhs - rhs) < 1e-12, lhs=lhs, rhs=float(rhs))
    # counterexample: ignorant reference = uniform, generator marginal not uniform; data uninformative
    S = np.array([[0.9, 0, 0], [0, 1, 0], [0, 0, 0.8]], float)  # rows theta, cols a (no tie under the uniform prior)
    piu = np.ones(3) / 3; a_null = int(np.argmax(piu @ S))      # = action 1 (1/3 > 0.3 > 0.267), unique
    pi = np.array([0.9, 0.1, 0.0])                                # every generator = pi (R(P_Z)=0)
    s_null_maxent = pi @ S[:, a_null]; s_rho = (pi @ S).max()
    check("knowledge_counterexample_maxent_reference_needs_innate_term",
          L2(s_rho / s_null_maxent) > 0.5, kappa_bits=float(L2(s_rho / s_null_maxent)), R_PZ=0.0,
          innate_term_bits=float(L2((pi @ S).max() / s_null_maxent)))


# ---------------------------------------------------------------- 5.4 zero budget, 6.4 wrong prior
def zero_budget(trials=20000):
    neg_kappa = 0; viol = 0; worst_int = -np.inf; ident = 0.0
    for _ in range(trials):
        nth, na = rng.integers(2, 6, 2)
        pi = simplex(nth); rho = simplex(nth); piu = np.ones(nth) / nth; S = rng.random((nth, na))
        s0 = (pi @ S).max(); s_null = pi @ S[:, np.argmax(piu @ S)]
        aq = np.argmax(rho @ S); sq0 = pi @ S[:, aq]
        Q = simplex(na, 0.5) if rng.random() < .5 else np.eye(na)[aq]
        s_rho = pi @ S @ Q
        kappa, kstar = L2(s_rho / s_null), L2(s0 / s_null)
        Lint0, Ldec0 = L2(s0 / sq0), L2(sq0 / s_rho)
        ident = max(ident, abs(kappa - (kstar - Lint0 - Ldec0)))
        neg_kappa += kappa < 0
        viol += kappa > kstar + 1e-12
        worst_int = max(worst_int, Lint0 - dH(pi, rho))
    check("zero_budget_identity_kappa_eq_kstar_minus_Lint0_minus_Ldec0", ident < 1e-9, max_err=ident)
    check("zero_budget_kappa_le_kstar", viol == 0, violations=int(viol))
    check("zero_budget_kappa_can_be_negative (finding)", neg_kappa > 0, frac=neg_kappa / trials)
    check("zero_budget_Lint0_le_dH(pi,rho)", worst_int <= 1e-9, max_excess=float(worst_int))


def wrong_prior_propagation(trials=3000, Kmax=5):
    worst = -np.inf; nonmono = 0; tot = 0; example = None
    for _ in range(trials):
        nth, na, no = rng.integers(2, 6, 3)
        pi = simplex(nth); rho = simplex(nth); S = rng.random((nth, na))
        P1 = np.array([simplex(no, .7) for _ in range(nth)])
        d = dH(pi, rho); Ls = []
        P = np.ones((nth, 1))
        for K in range(Kmax + 1):
            J = pi[:, None] * P; Jq = rho[:, None] * P
            VJ = S.T @ J; aqh = np.argmax(S.T @ Jq, 0)
            bv = VJ.max(0).sum(); sq = VJ[aqh, np.arange(J.shape[1])].sum()
            Ls.append(L2(bv / sq))
            worst = max(worst, Ls[-1] - d)
            P = (P[:, :, None] * P1[:, None, :]).reshape(nth, -1)  # one more (repeated) experiment
        tot += 1
        if any(Ls[k] > Ls[0] + 1e-9 for k in range(1, Kmax + 1)):
            nonmono += 1
            if example is None:
                example = dict(pi=pi.tolist(), rho=rho.tolist(), S=S.tolist(), P1=P1.tolist(), L_int=Ls)
    check("wrong_prior_Lint_le_dH(rho,pi)_every_K", worst <= 1e-9, max_excess=float(worst))
    check("wrong_prior_Lint_not_monotone_in_K (finding)", nonmono > 0, frac_instances_with_Lint_K_gt_Lint_0=nonmono / tot,
          example=example)


# ---------------------------------------------------------------- 8.4 alpha-interpretation bound
def renyi(p, q, al):
    m = p > 0
    if np.isinf(al):
        return L2((p[m] / q[m]).max())
    return L2((p[m] ** al * q[m] ** (1 - al)).sum()) / (al - 1)


def alpha_interp(trials=30000):
    worst = -np.inf
    for _ in range(trials):
        nth, na = rng.integers(2, 6, 2)
        p = simplex(nth, .5); q = simplex(nth, .5); S = rng.random((nth, na))
        if rng.random() < .3:
            S = (S > .6).astype(float)
        v, u = p @ S, q @ S
        aq = np.argmax(u)
        if v[aq] <= 0:
            continue
        al = rng.choice([1.5, 2, 3, 10, np.inf]); bt = rng.choice([1.5, 2, 3, 10, np.inf])
        a = 1 if np.isinf(al) else 1 - 1 / al; b = 1 if np.isinf(bt) else 1 - 1 / bt
        bound = a * renyi(p, q, al) + a * b * renyi(q, p, bt) + (1 - a * b) * L2(1 / v[aq])
        worst = max(worst, L2(v.max() / v[aq]) - bound)
    check("alpha_interpretation_bound", worst <= 1e-9, max_excess=float(worst))


def birkhoff_hopf(trials=20000):
    """goal-coarsened distance contracts: d_S(p,q) <= tanh(ln2 * Delta(S)/4) d_H(p,q) for S > 0, with
    Delta(S) = max_{theta,theta'} d_H(S(theta,.), S(theta',.)) (bits), the projective diameter of the image."""
    worst = -np.inf; worst_diam = 0.0
    dHv = lambda x, y: L2((x / y).max()) + L2((y / x).max())
    for _ in range(trials):
        nth, na = rng.integers(2, 6), rng.integers(2, 6)
        S = rng.random((nth, na)) * rng.uniform(0.01, 1) + rng.uniform(1e-3, 0.5)
        p = simplex(nth, .7); q = simplex(nth, .7)
        Delta = max(dHv(S[i], S[j]) for i in range(nth) for j in range(nth))
        coef = np.tanh(np.log(2) * Delta / 4)
        worst = max(worst, dHv(S.T @ p, S.T @ q) - coef * dHv(p, q))
        # the diameter of the image cone is attained on generators: random interior pairs never exceed Delta
        x = simplex(nth, .5); y = simplex(nth, .5)
        worst_diam = max(worst_diam, dHv(S.T @ x, S.T @ y) - Delta)
    check("birkhoff_hopf_goal_contraction", worst <= 1e-9 and worst_diam <= 1e-9, max_excess=float(worst),
          max_interior_over_diameter=float(worst_diam))


def alpha_control_unit_gains(trials=20000):
    """Gamma <= I_alpha(pi,P) + log(1/s)/(alpha-1) for gains in [0,1] (Sibson I_alpha), and
    log(1/s0) <= I_alpha when s = 1 (alpha in (0,1))."""
    worst = -np.inf
    for _ in range(trials):
        nth, no, na = rng.integers(2, 5), rng.integers(2, 5), rng.integers(2, 5)
        pi = simplex(nth); P = np.array([simplex(no, .5) for _ in range(nth)]); S = rng.random((nth, na))
        if rng.random() < .3:
            S = (S > .5).astype(float)
        Q = np.array([simplex(na, .3) for _ in range(no)])
        s = float(pi @ (P @ Q * S).sum(1)); s0 = float((pi @ S).max())
        if s <= 0 or s0 <= 0:
            continue
        al = rng.choice([1.2, 1.5, 2, 3, 10])
        Ia = al / (al - 1) * L2(((pi[:, None] * P ** al).sum(0) ** (1 / al)).sum())
        worst = max(worst, L2(s / s0) - Ia - L2(1 / s) / (al - 1))
    worst1 = -np.inf
    for _ in range(trials // 4):     # s = 1: a channel that identifies a goal-achieving action
        nth = rng.integers(2, 5); pi = simplex(nth); S = np.eye(nth); P = np.eye(nth)
        al = rng.choice([0.3, 0.5, 0.8])
        Ia = al / (al - 1) * L2(((pi[:, None] * P ** al).sum(0) ** (1 / al)).sum())
        worst1 = max(worst1, L2(1 / (pi @ S).max()) - Ia)
    check("alpha_control_bound_unit_gains", worst <= 1e-9 and worst1 <= 1e-9, max_excess=float(worst),
          max_excess_s1=float(worst1))


product_task_check(); uniqueness_alternatives(); knowledge_theorem(); zero_budget(); wrong_prior_propagation()
alpha_interp(); birkhoff_hopf(); alpha_control_unit_gains()
json.dump(res, open(os.path.join(OUT, "core_checks.json"), "w"), indent=1, default=float)
print(sum(r["pass_"] for r in res.values()), "/", len(res), "PASS")
