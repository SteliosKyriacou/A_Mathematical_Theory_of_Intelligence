"""Knowledge conversion (Paper T, Theorem 'knowledge conversion'): knowledge available from the
training experience versus knowledge used.

Meta-world: generators phi ~ mu, worlds theta ~ pi_phi, training data z ~ P_Z(.|phi) (or, under
contamination, z ~ P_Z(.|phi, theta)).  The agent forms a prior rho_z and plays a blind (K = 0) policy
Q(.|z).  With joint weights W(z, theta) = sum_phi mu(phi) P_Z(z|phi[,theta]) pi_phi(theta):

  s*_Z   = sum_z max_a sum_theta W(z,theta) S(theta,a)            (attainable: Bayes after the data)
  s_qZ   = sum_z sum_theta W(z,theta) S(theta, a_{rho_z})           (acting optimally on its prior)
  E s_rho= sum_z sum_a Q(a|z) sum_theta W(z,theta) S(theta,a)       (knowledge-probe success)
  E s_0  = s_0(pi_mu), E s_null = pi_mu-success of the ignorant action (randomised ties).

  kappa_bar = kappa*_mu + K*_Z - L^Z_int - L^Z_dec      (identity)
  K*_Z = log(s*_Z / s_0(pi_mu)) in [0, R(P_Z)],  L^Z_int = log(s*_Z / s_qZ) in [0, max_z d_H(pi_z, rho_z)],
  L^Z_dec >= -max_z d_H(pi_z, rho_z),  L^Z_int + L^Z_dec >= 0,
  uninformative data (R(P_Z) = 0, single generator) => K*_Z = 0 and (L^Z_int, L^Z_dec) = (L_int^0, L_dec^0).

One trained agent (a single training set z): with P(z) = sum_theta W(z,theta), pi_z = W(z,.)/P(z),
  s*(z) = max_a E_{pi_z} S,  s_q(z) = E_{pi_z} S(., a_rho(z)),  s_rho(z) = sum_a Q(a|z) E_{pi_z} S(., a),
  kappa(z) = log(s_rho(z)/E s_null), K*(z) = log(s*(z)/s_0(pi_mu)):
  kappa(z) = kappa*_mu + K*(z) - L_int(z) - L_dec(z),  L_int(z) >= 0,  L_know(z) >= 0,
  L_int(z) <= d_H(pi_z, rho_z),  L_dec(z) >= -d_H(pi_z, rho_z);
  but K*(z) can be negative or exceed R(P_Z): only sum_z P(z) 2^{K*(z)} = 2^{K*_Z} <= 2^{R(P_Z)} holds, so
  E_z K*(z) <= K*_Z <= R(P_Z) and P_Z(K*(z) >= R(P_Z) + t) <= 2^{-t} (Markov); kappa_bar = log E_z 2^{kappa(z)}.

Each test draws from its own random stream (seed (31, crc32(test name))), so adding a test changes no other output.
Checks on random instances (closed and contaminated agents) and prints PASS/FAIL.
Run: nice -n 19 python knowledge_conversion.py   (-> out/knowledge_conversion.json)
"""
import json, os, zlib
import numpy as np

L2 = np.log2
rng = None   # set per test by use_stream()


def use_stream(name):
    global rng
    rng = np.random.default_rng([31, zlib.crc32(name.encode())])

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
res = {}
TOL = 1e-10


def check(name, ok, **info):
    res[name] = dict(pass_=bool(ok), **info)
    print(("PASS " if ok else "FAIL ") + name, {k: v for k, v in info.items() if not isinstance(v, (list, dict))})


def dH(p, q):
    if np.any((p > 0) != (q > 0)):
        return np.inf
    m = p > 0
    return float(L2((p[m] / q[m]).max()) + L2((q[m] / p[m]).max()))


def null_success(pi, S, pi_null):
    u = pi_null @ S
    opt = np.flatnonzero(u >= u.max() - 1e-12)          # randomised-tie convention
    return float((pi @ S)[opt].mean())


def profile(W, S, rho, Q, pi_mu, pi_null):
    """W[z, theta] joint weights; rho[z] agent prior; Q[z] blind policy."""
    nz = W.shape[0]
    s_star = sum(float((W[z] @ S).max()) for z in range(nz))
    s_q = 0.0; s_rho = 0.0; dmax = 0.0
    for z in range(nz):
        u = rho[z] @ S
        opt = np.flatnonzero(u >= u.max() - 1e-12)
        s_q += float((W[z] @ S)[opt].mean())             # tie convention: uniform over the belief argmax
        s_rho += float(Q[z] @ (W[z] @ S))
        if W[z].sum() > 0:
            dmax = max(dmax, dH(W[z] / W[z].sum(), rho[z]))
    s0 = float((pi_mu @ S).max()); sN = null_success(pi_mu, S, pi_null)
    return dict(s_star=s_star, s_q=s_q, s_rho=s_rho, s0=s0, s_null=sN,
                kappa_bar=L2(s_rho / sN), kappa_star=L2(s0 / sN), K_star=L2(s_star / s0),
                L_int=L2(s_star / s_q), L_dec=L2(s_q / s_rho), dH_max=dmax,
                available=L2(s_star / sN), L_know=L2(s_star / s_rho))


def random_instance(contaminated=False):
    nphi, nth, na, nz = rng.integers(2, 4), rng.integers(2, 5), rng.integers(2, 5), rng.integers(2, 4)
    mu = rng.dirichlet(np.ones(nphi)); pis = rng.dirichlet(np.ones(nth), size=nphi)
    S = rng.random((nth, na))
    if contaminated:
        PZ = rng.dirichlet(np.ones(nz), size=(nphi, nth))          # P_Z(z | phi, theta)
        W = np.einsum("f,ft,ftz->zt", mu, pis, PZ)
        Lam = float(PZ.reshape(nphi * nth, nz).max(0).sum())
    else:
        PZ = rng.dirichlet(np.ones(nz) * 0.7, size=nphi)          # P_Z(z | phi)
        W = np.einsum("f,ft,fz->zt", mu, pis, PZ)
        Lam = float(PZ.max(0).sum())
    pi_mu = mu @ pis
    kind = rng.integers(3)
    rho = []
    for z in range(nz):
        pz = W[z] / W[z].sum()
        if kind == 0:
            r = rng.dirichlet(np.ones(nth))                      # arbitrary prior
        elif kind == 1:
            r = pz ** rng.uniform(0.2, 3.0); r /= r.sum()        # tempered use of the data
        else:
            r = pi_mu.copy()                                     # ignores its data
        rho.append(np.maximum(r, 1e-12) / np.maximum(r, 1e-12).sum())
    rho = np.array(rho)
    Q = []
    for z in range(nz):
        u = rho[z] @ S; d = np.zeros(na); d[np.argmax(u)] = 1
        eta = rng.choice([0.0, 0.3])
        Q.append((1 - eta) * d + eta * rng.dirichlet(np.ones(na)))
    Q = np.array(Q)
    return W, S, rho, Q, pi_mu, np.ones(nth) / nth, Lam


def random_checks(n=4000):
    use_stream("random_checks")
    worst = dict(identity=0.0, int_neg=0.0, conv_neg=0.0, int_over_dH=-np.inf, dec_under=-np.inf, K_over_R=-np.inf,
                 K_neg=0.0)
    for contaminated in (False, True):
        for _ in range(n):
            W, S, rho, Q, pi_mu, pn, Lam = random_instance(contaminated)
            p = profile(W, S, rho, Q, pi_mu, pn)
            ident = p["kappa_star"] + p["K_star"] - p["L_int"] - p["L_dec"]
            worst["identity"] = max(worst["identity"], abs(ident - p["kappa_bar"]))
            worst["int_neg"] = min(worst["int_neg"], p["L_int"])
            worst["conv_neg"] = min(worst["conv_neg"], p["L_int"] + p["L_dec"])
            worst["K_neg"] = min(worst["K_neg"], p["K_star"])
            worst["K_over_R"] = max(worst["K_over_R"], p["K_star"] - L2(Lam))
            if np.isfinite(p["dH_max"]):
                worst["int_over_dH"] = max(worst["int_over_dH"], p["L_int"] - p["dH_max"])
                worst["dec_under"] = max(worst["dec_under"], -p["dH_max"] - p["L_dec"])
    ok = (worst["identity"] < 1e-10 and worst["int_neg"] > -TOL and worst["conv_neg"] > -TOL and worst["K_neg"] > -TOL
          and worst["K_over_R"] < TOL and worst["int_over_dH"] < TOL and worst["dec_under"] < TOL)
    check("knowledge_conversion_identity_signs_bounds_random", ok, instances=2 * n, **worst)


def reduction_check(n=2000):
    """single generator, uninformative data: K*_Z = 0 and L^Z = averaged zero-budget losses."""
    use_stream("reduction_check")
    err = 0.0
    for _ in range(n):
        nth, na, nz = rng.integers(2, 5), rng.integers(2, 5), rng.integers(1, 4)
        pi = rng.dirichlet(np.ones(nth)); S = rng.random((nth, na)); pz = rng.dirichlet(np.ones(nz))
        W = pz[:, None] * pi[None, :]
        rho = rng.dirichlet(np.ones(nth), size=nz)
        Q = rng.dirichlet(np.ones(na), size=nz)
        p = profile(W, S, rho, Q, pi, np.ones(nth) / nth)
        s0 = (pi @ S).max()
        sq0 = sum(pz[z] * (pi @ S)[np.argmax(rho[z] @ S)] for z in range(nz))
        srho = sum(pz[z] * Q[z] @ (pi @ S) for z in range(nz))
        err = max(err, abs(p["K_star"]), abs(p["L_int"] - L2(s0 / sq0)), abs(p["L_dec"] - L2(sq0 / srho)))
    check("knowledge_conversion_reduces_to_zero_budget", err < 1e-10, max_err=err)


def tightness_example():
    """identification meta-world: Phi = Theta, pi_phi = delta_phi, z = phi.  Bayes agent uses all R(P_Z) bits;
    an agent that ignores its data converts none of them (L^Z_int = K*_Z = R(P_Z))."""
    M = 4; W = np.eye(M) / M; S = np.eye(M); pi_mu = np.ones(M) / M
    bayes = profile(W, S, np.eye(M) * (1 - 1e-12) + 1e-12 / M, np.eye(M), pi_mu, pi_mu)
    ignore = profile(W, S, np.tile(pi_mu, (M, 1)), np.tile(np.eye(M)[0], (M, 1)), pi_mu, pi_mu)
    ok = abs(bayes["K_star"] - 2) < 1e-9 and abs(bayes["L_know"]) < 1e-9 and abs(ignore["L_int"] - 2) < 1e-9
    check("knowledge_conversion_identification_instance", ok, bayes=bayes, ignore=ignore)


def single_run_checks(n=3000):
    """per-training-set form: what holds for one trained agent, and the failure of the ceiling per z."""
    use_stream("single_run_checks")
    worst = dict(identity=0.0, int_neg=0.0, know_neg=0.0, int_over_dH=-np.inf, dec_under=-np.inf,
                 avg_identity=0.0, jensen_excess=-np.inf, tail_excess=-np.inf, kappa_tail_excess=-np.inf,
                 kappa_bar_identity=0.0)
    maxK_over_R = -np.inf; minK = np.inf; n_over = 0; n_neg = 0; nz_total = 0
    for contaminated in (False, True):
        for _ in range(n):
            W, S, rho, Q, pi_mu, pn, Lam = random_instance(contaminated)
            p = profile(W, S, rho, Q, pi_mu, pn)
            R = L2(Lam); s0 = p["s0"]; sN = p["s_null"]
            Pz = W.sum(1); keep = Pz > 0
            Kz = []; kz = []
            for z in np.flatnonzero(keep):
                piz = W[z] / Pz[z]; v = piz @ S
                u = rho[z] @ S; opt = np.flatnonzero(u >= u.max() - 1e-12)
                ss, sq, sr = float(v.max()), float(v[opt].mean()), float(Q[z] @ v)
                K, Li, Ld = L2(ss / s0), L2(ss / sq), L2(sq / sr)
                kap = L2(sr / sN)
                worst["identity"] = max(worst["identity"], abs(p["kappa_star"] + K - Li - Ld - kap))
                worst["int_neg"] = min(worst["int_neg"], Li)
                worst["know_neg"] = min(worst["know_neg"], Li + Ld)
                d = dH(piz, rho[z])
                if np.isfinite(d):
                    worst["int_over_dH"] = max(worst["int_over_dH"], Li - d)
                    worst["dec_under"] = max(worst["dec_under"], -d - Ld)
                Kz.append(K); kz.append(kap)
                maxK_over_R = max(maxK_over_R, K - R); minK = min(minK, K)
                n_over += K > R + 1e-12; n_neg += K < -1e-12; nz_total += 1
            Kz = np.array(Kz); kz = np.array(kz); w = Pz[keep]
            worst["avg_identity"] = max(worst["avg_identity"], abs(L2(w @ 2.0 ** Kz) - p["K_star"]))
            worst["kappa_bar_identity"] = max(worst["kappa_bar_identity"], abs(L2(w @ 2.0 ** kz) - p["kappa_bar"]))
            worst["jensen_excess"] = max(worst["jensen_excess"], float(w @ Kz) - p["K_star"], p["K_star"] - R)
            for t in (0.0, 0.25, 0.5, 1.0, 2.0):
                worst["tail_excess"] = max(worst["tail_excess"], float(w[Kz >= R + t - 1e-12].sum()) - 2.0 ** -t)
                worst["kappa_tail_excess"] = max(worst["kappa_tail_excess"],
                                                 float(w[kz >= p["kappa_star"] + R + t - 1e-12].sum()) - 2.0 ** -t)
    ok = (worst["identity"] < 1e-10 and worst["int_neg"] > -TOL and worst["know_neg"] > -TOL
          and worst["int_over_dH"] < TOL and worst["dec_under"] < TOL and worst["avg_identity"] < 1e-10
          and worst["kappa_bar_identity"] < 1e-10 and worst["jensen_excess"] < TOL and worst["tail_excess"] < TOL
          and worst["kappa_tail_excess"] < TOL and maxK_over_R > 0 and minK < 0)
    check("knowledge_conversion_single_training_set", ok, instances=2 * n, training_sets=nz_total,
          max_Kz_minus_R=maxK_over_R, min_Kz=minK, frac_z_above_R=n_over / nz_total, frac_z_negative=n_neg / nz_total,
          **worst)


random_checks(); reduction_check(); tightness_example(); single_run_checks()
os.makedirs(OUT, exist_ok=True)
json.dump(res, open(os.path.join(OUT, "knowledge_conversion.json"), "w"), indent=1, default=float)
print(sum(r["pass_"] for r in res.values()), "/", len(res), "PASS")
