"""Worked engineering example for Paper T (exact, no sampling).

Task: tune a proportional controller for a plant whose gain theta in {1,...,8} is unknown.
Design a (controller gain) succeeds iff the loop gain a*theta lies within a factor sqrt(2) of 1,
i.e. |log2(a*theta)| <= 1/2; the designs are a = 1/(sqrt2 c), c = 0.50, 0.55, ..., 8.00,
so design c succeeds exactly for theta in [c, 2c].  Generator prior pi = (1,2,4,5,4,2,1,1)/20; ignorant reference
pi_null = uniform on {1..8}.  Experiments: threshold step tests "is theta >= t?" (t = 2..8),
each answered through a binary symmetric channel with crossover eps = 0.15.  Budget K = 2 (adaptive).

Outputs every quantity of the profile for six agents and checks the theorems of Paper T on it
(five-term identity, signs, experience theorem, wrong-prior Hilbert bound, zero-budget reduction,
knowledge theorem on a two-generator meta-world).  Writes out/engineering_example.json.
"""
import itertools, json, math, os
import numpy as np

L2 = math.log2
TH = np.arange(1, 9)
PI = np.array([1, 2, 4, 5, 4, 2, 1, 1], float); PI /= PI.sum()
UNI = np.ones(8) / 8
EPS = float(os.environ.get("EPS", "0.15"))
CS = np.round(np.arange(0.5, 8.0001, 0.05), 4)       # design a = 1/(sqrt(2) c): covers theta in [c, 2c]
A = 1.0 / (math.sqrt(2) * CS)
S = np.array([[1.0 if abs(L2(a * t)) <= 0.5 + 1e-12 else 0.0 for a in A] for t in TH])  # |Theta| x |A|
TESTS = list(range(2, 9))
checks = {}


def lik(t, y):
    """P(y | theta) for test t."""
    ind = (TH >= t).astype(float)
    p1 = ind * (1 - EPS) + (1 - ind) * EPS
    return p1 if y == 1 else 1 - p1


def best_action(w):
    """canonical (first) maximiser of w^T S"""
    return int(np.argmax(w @ S))


def blind(prior_for_choice, prior_eval=PI):
    a = best_action(prior_for_choice)
    return float(prior_eval @ S[:, a]), a


s_null, a_null = blind(UNI)
s0, a0 = blind(PI)
s_full = float(PI @ S.max(axis=1))

# ---- strategies: first test t1, second test t2(y1); histories h = (y1, y2)
def histories(strat):
    t1, t2map = strat
    out = []
    for y1 in (0, 1):
        t2 = t2map[y1]
        for y2 in (0, 1):
            out.append(((y1, y2), lik(t1, y1) * lik(t2, y2)))
    return out


def bayes_value(strat):
    return float(sum((PI * l) @ S[:, best_action(PI * l)] for _, l in histories(strat)))


def revelation(strat):
    return float(sum(l.max() for _, l in histories(strat)))


strategies = [(t1, {0: a, 1: b}) for t1 in TESTS for a in TESTS for b in TESTS]
vals = [bayes_value(st) for st in strategies]
sK = max(vals)
opt = strategies[int(np.argmax(vals))]
R_K = max(L2(revelation(st)) for st in strategies)


def agent_profile(strat, belief, policy):
    """belief(h, l) -> q ; policy(q, l) -> distribution over A. Returns s_tau, s_q, s."""
    s_tau = s_q = s = 0.0
    for h, l in histories(strat):
        J = PI * l
        v = J @ S                       # unnormalised posterior values
        q = belief(h, l)
        aq = best_action(q)
        Q = policy(q, l)
        s_tau += v.max(); s_q += v[aq]; s += float(Q @ v)
    return s_tau, s_q, s


def bayes_belief(prior):
    return lambda h, l: prior * l / (prior * l).sum()


def trusting_belief(strat):
    t1, t2map = strat
    def f(h, l):
        y1, y2 = h
        cons = ((TH >= t1) == bool(y1)) & ((TH >= t2map[y1]) == bool(y2))
        w = PI * cons
        return w / w.sum() if w.sum() > 0 else PI.copy()
    return f


def greedy_policy(q, l):
    d = np.zeros(len(A)); d[best_action(q)] = 1; return d


def noisy_policy(p_noise):
    def f(q, l):
        d = np.full(len(A), p_noise / len(A)); d[best_action(q)] += 1 - p_noise; return d
    return f


nonadaptive = (5, {0: 5, 1: 5})       # "repeat the mid-range test"
agents = {
    "bayes": (opt, bayes_belief(PI), greedy_policy, PI),
    "repeat_test": (nonadaptive, bayes_belief(PI), greedy_policy, PI),
    "trusting": (opt, trusting_belief(opt), greedy_policy, PI),
    "ignorant_prior": (opt, bayes_belief(UNI), greedy_policy, UNI),
    "decision_noise_0.2": (opt, bayes_belief(PI), noisy_policy(0.2), PI),
    "trusting+noise_0.2": (opt, trusting_belief(opt), noisy_policy(0.2), PI),
}
dH = lambda p, q: L2((p / q).max()) + L2((q / p).max())
res = {}
for name, (st, bel, pol, rho) in agents.items():
    s_tau, s_q, s = agent_profile(st, bel, pol)
    s_rho = float(pol(rho, None) @ (PI @ S))
    s_q0 = float(PI @ S[:, best_action(rho)])
    r = dict(s_tau=s_tau, s_q=s_q, s=s, s_rho=s_rho, s_q0=s_q0, kappa_q=L2(s_q0 / s_null), L_dec0=L2(s_q0 / s_rho),
             Gamma=L2(s / s0), L_acq=L2(sK / s_tau), L_int=L2(s_tau / s_q), L_dec=L2(s_q / s),
             kappa=L2(s_rho / s_null), R_tau=L2(revelation(st)))
    r["identity_err"] = abs(L2(s / s_null) - (L2(s0 / s_null) + L2(sK / s0) - r["L_acq"] - r["L_int"] - r["L_dec"]))
    res[name] = r

kstar = L2(s0 / s_null)
checks["five_term_identity"] = max(r["identity_err"] for r in res.values()) < 1e-12
checks["signs"] = all(r["L_acq"] >= -1e-12 and r["L_int"] >= -1e-12 and r["L_int"] + r["L_dec"] >= -1e-12 for r in res.values())
checks["experience_theorem_GammaK_le_RK"] = L2(sK / s0) <= R_K + 1e-12
d = dH(PI, UNI)
checks["wrong_prior_Lint_le_dH"] = res["ignorant_prior"]["L_int"] <= d + 1e-12
checks["kappa_le_kstar"] = all(r["kappa"] <= kstar + 1e-12 for r in res.values())

# ---- zero-budget reduction for a mis-specified prior rho_high
rho_high = np.array([1, 1, 1, 1, 2, 4, 4, 2], float); rho_high /= rho_high.sum()
a_rho = best_action(rho_high)
s_rho_high = float(PI @ S[:, a_rho])
kappa_high = L2(s_rho_high / s_null)
L_int0 = L2(s0 / s_rho_high)
checks["zero_budget_identity"] = abs(kappa_high - (kstar - L_int0 - 0.0)) < 1e-12
checks["zero_budget_Lint0_le_dH"] = L_int0 <= dH(PI, rho_high) + 1e-12

# ---- knowledge theorem on a meta-world: two generators (pi and its mirror), equally likely;
# data Z = one reading of the generator through BSC(0.1).  Bayes agent, then acts blind.
pis = [PI, PI[::-1].copy()]
mu = np.array([0.5, 0.5])
PZ = np.array([[0.9, 0.1], [0.1, 0.9]])        # P(z | phi)
pi_mu = mu @ np.array(pis)
s0_mu = float((pi_mu @ S).max())
Es_rho = 0.0
for z in (0, 1):
    w = mu * PZ[:, z]                            # joint weight of phi given z
    meta_gain = sum(w[f] * (pis[f] @ S) for f in range(2))
    Es_rho += float(meta_gain.max())
Lambda_Z = float(PZ.max(axis=0).sum())
Es_null = float(pi_mu @ S[:, a_null])
know = dict(s0_pi_mu=s0_mu, E_s_rho_bayes=Es_rho, Lambda_PZ=Lambda_Z, R_PZ=L2(Lambda_Z),
            ratio=Es_rho / (Lambda_Z * s0_mu), kappa_bar=L2(Es_rho / Es_null),
            kappa_innate=L2(s0_mu / Es_null), bound=L2(Lambda_Z) + L2(s0_mu / Es_null),
            E_s_null=Es_null)
checks["knowledge_theorem"] = Es_rho <= Lambda_Z * s0_mu + 1e-12
checks["knowledge_with_innate"] = know["kappa_bar"] <= know["bound"] + 1e-12

# ---- knowledge conversion: knowledge available from the data (Bayes after the data) versus used.
# W[z, theta] = sum_phi mu(phi) P_Z(z|phi) pi_phi(theta); predictive prior after z: pi_z = W[z]/W[z].sum()
W = np.array([sum(mu[f] * PZ[f, z] * pis[f] for f in range(2)) for z in (0, 1)])
pred = [W[z] / W[z].sum() for z in (0, 1)]
s_star_Z = float(sum((W[z] @ S).max() for z in (0, 1)))
E_s0_phi = float(sum(mu[f] * (pis[f] @ S).max() for f in range(2)))   # an agent told the generator
kc_agents = {
    "bayes_after_data": ([pred[0], pred[1]], 0.0),
    "ignores_data": ([pi_mu, pi_mu], 0.0),
    "trusts_data_as_certain": ([pis[0], pis[1]], 0.0),
    "bayes_after_data+0.2_wrong_design": ([pred[0], pred[1]], 0.2),
}
kc = dict(s_star_Z=s_star_Z, E_s0_phi=E_s0_phi, K_star_Z=L2(s_star_Z / s0_mu), kappa_star_mu=L2(s0_mu / Es_null),
          available=L2(s_star_Z / Es_null), unavailable=L2(E_s0_phi / s_star_Z), agents={})
for name, (rhos, noise) in kc_agents.items():
    s_qZ = s_rho = 0.0; dmax = 0.0
    for z in (0, 1):
        v = W[z] @ S
        aq = best_action(rhos[z])
        Qz = noisy_policy(noise)(rhos[z], None)
        s_qZ += float(v[aq]); s_rho += float(Qz @ v)
        dmax = max(dmax, dH(pred[z], rhos[z]))
    r = dict(s_qZ=s_qZ, E_s_rho=s_rho, kappa_bar=L2(s_rho / Es_null), L_int_Z=L2(s_star_Z / s_qZ),
             L_dec_Z=L2(s_qZ / s_rho), L_know=L2(s_star_Z / s_rho), dH_max=dmax)
    r["identity_err"] = abs(r["kappa_bar"] - (kc["kappa_star_mu"] + kc["K_star_Z"] - r["L_int_Z"] - r["L_dec_Z"]))
    kc["agents"][name] = r
checks["knowledge_conversion_identity"] = max(r["identity_err"] for r in kc["agents"].values()) < 1e-12
checks["knowledge_conversion_signs_bounds"] = all(
    -1e-12 <= r["L_int_Z"] <= r["dH_max"] + 1e-12 and r["L_dec_Z"] >= -r["dH_max"] - 1e-12 and r["L_know"] >= -1e-12
    for r in kc["agents"].values()) and 0 <= kc["K_star_Z"] <= L2(Lambda_Z) + 1e-12 and kc["unavailable"] >= -1e-12

out = dict(setup=dict(prior=PI.tolist(), eps=EPS, K=2, n_designs=len(A), tests=TESTS,
                      optimal_strategy=[opt[0], opt[1][0], opt[1][1]], nonadaptive=[5, 5, 5]),
           s_null=s_null, s0=s0, s_full=s_full, sK=sK, kappa_star=kstar, Gamma_star_K=L2(sK / s0),
           R_K=R_K, test_Lambda=2 * (1 - EPS), dH_pi_uniform=d,
           ceiling_log=L2(1 / s0), agents=res,
           zero_budget=dict(rho_high=rho_high.tolist(), s_rho=s_rho_high, kappa=kappa_high, L_int0=L_int0,
                            dH=dH(PI, rho_high)),
           knowledge=know, knowledge_conversion=kc, checks=checks, all_pass=all(checks.values()))
os.makedirs(os.path.join(os.path.dirname(__file__), "out"), exist_ok=True)
json.dump(out, open(os.path.join(os.path.dirname(__file__), "out", "engineering_example.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "agents"}, indent=1))
for k, v in res.items():
    print(k, {kk: round(vv, 4) for kk, vv in v.items()})
