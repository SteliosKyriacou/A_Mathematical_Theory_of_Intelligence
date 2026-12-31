"""Random finite-instance checks for the interpretation/decision theory (theory/interpretation.md).

Every claim is tested as PASS/FAIL; results go to out/random_checks.json.
Run: nice -n 19 ../../.venv/bin/python random_checks.py
"""
import json, math, os
import numpy as np
from scipy.optimize import linprog

rng = np.random.default_rng(20261231)
LOG = np.log2
OUT = os.path.join(os.path.dirname(__file__), "out")
os.makedirs(OUT, exist_ok=True)
res = {}


def check(name, ok, **info):
    res[name] = dict(pass_=bool(ok), **info)
    print(("PASS " if ok else "FAIL ") + name, info if info else "")


def dirichlet(k, a=1.0, size=None):
    return rng.dirichlet(a * np.ones(k), size=size)


def dH(p, q):
    """Hilbert projective metric = D_inf(p||q) + D_inf(q||p) (bits)."""
    if np.any((p > 0) != (q > 0)):
        return math.inf
    m = p > 0
    r = p[m] / q[m]
    return LOG(r.max()) - LOG(r.min())


def Dalpha(p, q, a):
    m = p > 0
    if a == math.inf:
        return LOG((p[m] / q[m]).max())
    return LOG(np.sum(p[m] ** a * q[m] ** (1 - a))) / (a - 1)


def KL(p, q):
    m = p > 0
    return float(np.sum(p[m] * LOG(p[m] / q[m])))


# ---------------------------------------------------------------- 1. telescoping identity
N = 20000
viol = dict(acq=0, int_=0, conv=0, ident=0, negdec=0, decbound=0, consistent=0)
max_ident_err = 0.0
neg_examples = []
for it in range(N):
    nT, nA, nH, nE = rng.integers(2, 6), rng.integers(2, 5), rng.integers(2, 5), rng.integers(2, 4)
    pi = dirichlet(nT)
    S = rng.random((nT, nA)) ** rng.choice([1, 3])
    # nE candidate (non-adaptive) experiments; the best one defines s*_K (K=1 here)
    chans = [dirichlet(nH, 0.5, size=nT) for _ in range(nE)]
    s0 = (pi @ S).max()

    def bayes(P):
        J = pi[:, None] * P  # J[theta,h]
        return sum((J[:, h] @ S).max() for h in range(nH))

    sK = max(bayes(P) for P in chans)
    P = chans[rng.integers(nE)]  # agent's experiment
    J = pi[:, None] * P
    m = J.sum(0)
    sstar = bayes(P)
    sq = 0.0
    sa = 0.0
    sa_cons = 0.0
    dh_w = []
    for h in range(nH):
        p = J[:, h] / m[h]
        q = dirichlet(nT, 2.0) * 0.5 + 0.5 * p if rng.random() < 0.5 else dirichlet(nT)
        vq = q @ S
        aq = int(np.argmax(vq))
        Q = dirichlet(nA)  # arbitrary randomized agent
        vp = p @ S
        sq += m[h] * vp[aq]
        sa += m[h] * Q @ vp
        sa_cons += m[h] * vp[aq]  # belief-consistent agent (plays a_q)
        d = dH(p, q)
        # per-history: every action's p-value <= 2^dH * p-value of a_q  (bounds the decision gain)
        if np.any(vp > 2 ** d * vp[aq] * (1 + 1e-12) + 1e-15):
            viol["decbound"] += 1
    Lacq, Lint, Ldec = LOG(sK / sstar), LOG(sstar / sq), LOG(sq / sa)
    G, GK = LOG(sa / s0), LOG(sK / s0)
    err = abs(G - (GK - Lacq - Lint - Ldec))
    max_ident_err = max(max_ident_err, err)
    viol["ident"] += err > 1e-9
    viol["acq"] += Lacq < -1e-12
    viol["int_"] += Lint < -1e-12
    viol["conv"] += Lint + Ldec < -1e-12
    viol["consistent"] += abs(LOG(sq / sa_cons)) > 1e-12
    if Ldec < -1e-9:
        viol["negdec"] += 1
check("identity_exact", viol["ident"] == 0, max_abs_err=max_ident_err, n=N)
check("L_acq_nonneg", viol["acq"] == 0)
check("L_int_nonneg", viol["int_"] == 0)
check("L_int_plus_L_dec_nonneg", viol["conv"] == 0)
check("belief_consistent_agent_L_dec_zero", viol["consistent"] == 0)
check("per_history_decision_gain_bounded_by_dH", viol["decbound"] == 0)
check("L_dec_can_be_negative(existence)", viol["negdec"] > 0, frac_negative=viol["negdec"] / N)

# explicit 'two wrongs make a right' instance
p = np.array([0.6, 0.4]); q = np.array([0.4, 0.6])
S = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])  # a0 bets world0, a1 bets world1
vq = q @ S; vp = p @ S
aq = int(np.argmax(vq))  # a1
check("negative_L_dec_example", vp[0] > vp[aq], s_star=vp.max(), s_q=vp[aq], s_agent_a0=vp[0],
      L_int=LOG(vp.max() / vp[aq]), L_dec=LOG(vp[aq] / vp[0]))

# ---------------------------------------------------------------- 2. D_inf (Hilbert) bound and tightness
N = 50000
worst = 0.0
viol_b = viol_goal = viol_coarse = 0
for it in range(N):
    nT, nA = rng.integers(2, 7), rng.integers(2, 6)
    p = dirichlet(nT, rng.choice([0.3, 1, 3])); q = dirichlet(nT, rng.choice([0.3, 1, 3]))
    S = rng.random((nT, nA)) * (rng.random((nT, nA)) < 0.7)
    vp, vq = p @ S, q @ S
    if vp.max() <= 0:
        continue
    aq = int(np.argmax(vq))
    if vp[aq] == 0:
        L = math.inf
    else:
        L = LOG(vp.max() / vp[aq])
    d = dH(p, q)
    if L > d + 1e-10:
        viol_b += 1
    if np.isfinite(L) and d > 0:
        worst = max(worst, L / d)
    # goal-dependent bound: Hilbert metric of the action-value vectors (restricted to positive coords)
    ap = int(np.argmax(vp))
    dS = (LOG(vp[ap] / vq[ap]) if vq[ap] > 0 else math.inf) + (LOG(vq[aq] / vp[aq]) if vp[aq] > 0 else math.inf)
    if L > dS + 1e-10 or (np.isfinite(dS) and dS > d + 1e-10):
        viol_goal += 1
    # coarsening: goals depending on theta via f only -> bound with pushforward
    k = rng.integers(1, nT + 1)
    f = rng.integers(0, k, size=nT)
    Sf = rng.random((k, nA))
    S2 = Sf[f]
    fp = np.bincount(f, weights=p, minlength=k); fq = np.bincount(f, weights=q, minlength=k)
    vp2, vq2 = p @ S2, q @ S2
    aq2 = int(np.argmax(vq2))
    L2 = LOG(vp2.max() / vp2[aq2])
    if L2 > dH(fp, fq) + 1e-10 or dH(fp, fq) > d + 1e-10:
        viol_coarse += 1
check("L_int_le_dH_every_goal", viol_b == 0, n=N, max_ratio_L_over_dH=worst)
check("goal_dependent_bound_dS_le_dH", viol_goal == 0)
check("coarsened_goal_bound_pushforward", viol_coarse == 0)

# tightness construction: two actions, ties broken against the agent
tmax = 0.0
for it in range(5000):
    nT = rng.integers(2, 8)
    p = dirichlet(nT); q = dirichlet(nT)
    r = p / q
    t1, t2 = int(np.argmax(r)), int(np.argmin(r))
    c = q[t1] / q[t2]
    scale = min(1.0, 1.0 / c)  # keep gains in [0,1]
    S = np.zeros((nT, 2)); S[t1, 0] = scale; S[t2, 1] = scale * c * (1 + 1e-9)  # q strictly prefers a1
    vp, vq = p @ S, q @ S
    aq = int(np.argmax(vq)); assert aq == 1
    L = LOG(vp.max() / vp[aq])
    tmax = max(tmax, abs(L - dH(p, q)))
check("dH_tight_two_action_goal", tmax < 1e-6, max_abs_gap=tmax)

# one-sided D_inf does not bound L_int
p = np.array([0.5, 0.5]); q = np.array([1 - 1e-6, 1e-6]); delta = 1e-3
S = np.array([[delta, 0.0], [0.0, 1.0]])
vp, vq = p @ S, q @ S
aq = int(np.argmax(vq))
check("one_sided_Dinf_q_given_p_insufficient", LOG(vp.max() / vp[aq]) > 5 * Dalpha(q, p, math.inf),
      L_int=LOG(vp.max() / vp[aq]), Dinf_q_p=Dalpha(q, p, math.inf))
p, q = q.copy(), p.copy()  # now p=(1-1e-6,1e-6), q uniform
S = np.array([[1.0 - delta, 0.0], [0.0, 1.0]])
vp, vq = p @ S, q @ S
aq = int(np.argmax(vq))
check("one_sided_Dinf_p_given_q_insufficient", LOG(vp.max() / vp[aq]) > 5 * Dalpha(p, q, math.inf),
      L_int=LOG(vp.max() / vp[aq]), Dinf_p_q=Dalpha(p, q, math.inf))

# ---------------------------------------------------------------- 3. alpha-interpretation bound
# L_int <= (1-1/a) D_a(p||q) + (1-1/a)(1-1/b) D_b(q||p) + (1-(1-1/a)(1-1/b)) log(1/E_p S(a_q))
viol_al = 0; cnt = 0
for it in range(20000):
    nT, nA = rng.integers(2, 6), rng.integers(2, 5)
    p = dirichlet(nT); q = dirichlet(nT); S = rng.random((nT, nA))
    vp, vq = p @ S, q @ S
    aq = int(np.argmax(vq)); L = LOG(vp.max() / vp[aq])
    for a in [1.5, 2, 4, 10, math.inf]:
        for b in [1.5, 3, math.inf]:
            ca = 1 if a == math.inf else 1 - 1 / a
            cb = 1 if b == math.inf else 1 - 1 / b
            bound = ca * Dalpha(p, q, a) + ca * cb * Dalpha(q, p, b) + (1 - ca * cb) * LOG(1 / vp[aq])
            cnt += 1
            viol_al += L > bound + 1e-9
check("alpha_interpretation_bound", viol_al == 0, n_checks=cnt)

# ---------------------------------------------------------------- 4. additive regret: Bregman form and TV bounds
viol_br = viol_tv = 0; lp_lo = 0; ratios = []
for it in range(3000):
    nT, nA = rng.integers(2, 6), rng.integers(2, 5)
    p = dirichlet(nT); q = dirichlet(nT); S = rng.random((nT, nA))
    vp, vq = p @ S, q @ S; aq = int(np.argmax(vq))
    reg = vp.max() - vp[aq]
    G = lambda x: (x @ S).max()
    breg = G(p) - G(q) - S[:, aq] @ (p - q)
    viol_br += abs(reg - breg) > 1e-12
    tv = 0.5 * np.abs(p - q).sum()
    viol_tv += reg > 2 * tv + 1e-12
    # sup over [0,1] two-action goals: max E_p f s.t. E_q f <= 0, f in [-1,1]
    r = linprog(-p, A_ub=q[None, :], b_ub=[0.0], bounds=[(-1, 1)] * nT)
    sup = -r.fun
    lp_lo += sup < tv - 1e-9 or sup > 2 * tv + 1e-9
    ratios.append(sup / tv if tv > 0 else 1)
check("additive_regret_is_Bregman_of_Bayes_value", viol_br == 0)
check("additive_regret_le_2TV", viol_tv == 0)
check("sup_goal_additive_regret_in_[TV,2TV]", lp_lo == 0, min_ratio=float(min(ratios)), max_ratio=float(max(ratios)))

# ---------------------------------------------------------------- 5. log-score decomposition (Shannon analogue)
viol_ls = 0
for it in range(3000):
    nT, nH = rng.integers(2, 6), rng.integers(2, 6)
    pi = dirichlet(nT); P = dirichlet(nH, 0.7, size=nT)
    J = pi[:, None] * P; m = J.sum(0)
    post = J / m
    Q = dirichlet(nT, size=nH).T  # belief per history (columns)
    Elog = -np.sum(J * LOG(Q))
    H = -np.sum(pi * LOG(pi)); I = np.sum(J * LOG(post / pi[:, None]))
    EKL = sum(m[h] * KL(post[:, h], Q[:, h]) for h in range(nH))
    viol_ls += abs(Elog - (H - I + EKL)) > 1e-9
check("log_score_decomposition_H_minus_I_plus_EKL", viol_ls == 0)

# ---------------------------------------------------------------- 6. wrong prior, right likelihood: dH(p_h,q_h) = dH-invariance
viol_wp = 0
for it in range(5000):
    nT, nH = rng.integers(2, 6), rng.integers(2, 5)
    pi = dirichlet(nT); pi2 = dirichlet(nT); P = dirichlet(nH, size=nT)
    for h in range(nH):
        p = pi * P[:, h]; p /= p.sum(); q = pi2 * P[:, h]; q /= q.sum()
        viol_wp += dH(p, q) > dH(pi, pi2) + 1e-10
check("wrong_prior_dH_not_increased_by_updating", viol_wp == 0)

# ---------------------------------------------------------------- 7. extra relations
viol_subj = viol_mult = viol_temp = viol_tri = 0
for it in range(10000):
    nT, nA, nH = rng.integers(2, 6), rng.integers(2, 5), rng.integers(2, 5)
    p = dirichlet(nT); q = dirichlet(nT); S = rng.random((nT, nA))
    vp, vq = p @ S, q @ S; aq = int(np.argmax(vq)); a = rng.integers(nA)
    obj = LOG(vp[aq] / vp[a]); subj = LOG(vq[aq] / vq[a])
    viol_subj += abs(obj - subj) > dH(p, q) + 1e-10
    # multiplicative loss from additive TV / KL (population level)
    pi = dirichlet(nT); P = dirichlet(nH, size=nT); J = pi[:, None] * P; m = J.sum(0)
    sstar = sq = tvsum = klsum = 0.0
    for h in range(nH):
        ph = J[:, h] / m[h]; qh = dirichlet(nT, 5) * 0.3 + 0.7 * ph
        vph, vqh = ph @ S, qh @ S
        sstar += m[h] * vph.max(); sq += m[h] * vph[int(np.argmax(vqh))]
        tvsum += m[h] * 0.5 * np.abs(ph - qh).sum(); klsum += m[h] * KL(ph, qh)
    Lint = LOG(sstar / sq)
    b1 = -LOG(1 - 2 * tvsum / sstar) if 2 * tvsum < sstar else math.inf
    kb = math.sqrt(2 * math.log(2) * klsum)
    b2 = -LOG(1 - kb / sstar) if kb < sstar else math.inf
    viol_mult += (Lint > b1 + 1e-10) or (b1 > b2 + 1e-10)
    # tempered beliefs q ~ pi P^g: dH(p,q) = |g-1| * log(max_theta L / min_theta L)
    g = rng.choice([0.3, 0.5, 2.0, 3.0]); L = P[:, 0]
    pp = pi * L; pp /= pp.sum(); qq = pi * L ** g; qq /= qq.sum()
    viol_temp += abs(dH(pp, qq) - abs(g - 1) * (LOG(L.max()) - LOG(L.min()))) > 1e-8
    # wrong prior and wrong likelihood: dH(p_h,q_h) <= dH(pi,pi') + dH(L,L')
    pi2 = dirichlet(nT); L2 = dirichlet(nH, size=nT)[:, 0]
    q2 = pi2 * L2; q2 /= q2.sum()
    viol_tri += dH(pp, q2) > dH(pi, pi2) + dH(L, L2) + 1e-10
check("objective_vs_subjective_decision_loss_within_dH", viol_subj == 0)
check("L_int_le_minus_log(1-2E[TV]/s*)_le_KL_form", viol_mult == 0)
check("tempered_belief_dH_formula", viol_temp == 0)
check("dH_prior_plus_likelihood_triangle", viol_tri == 0)

json.dump(res, open(os.path.join(OUT, "random_checks.json"), "w"), indent=1, default=float)
print(sum(v["pass_"] for v in res.values()), "/", len(res), "PASS")
