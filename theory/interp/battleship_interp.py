"""Mini-Battleship with noisy answers: acquisition / interpretation / decision losses, exactly,
plus a simulation of the belief-elicitation estimators (coverage of bootstrap CIs).

Board 5x5, two ships (lengths 3 and 2, unlabelled order irrelevant), uniform over legal placements.
Experiments: K=3 yes/no questions "is tile x occupied?", each answer flipped w.p. eps (independent
across distinct tiles; with distinct tiles, persistent and independent noise coincide).
Goal: the next shot hits (S(theta,x) = 1 if x occupied).

Agents (all ask the same K random distinct tiles, so L_acq is common):
  bayes        q = p, plays a_q
  trusting     q = posterior as if answers were noiseless (fallback: likelihood eps'=1e-9)
  conservative q ~ pi * P^0.5 (under-weights evidence)
  overconf     q ~ pi * P^3   (over-weights evidence)
  sampler      q = point mass on one posterior sample (Bayesian-brain sampling, n=1); shoots a
               uniformly random tile of the sampled board
  noisychoice  q = p, but with prob 0.3 shoots a uniformly random tile (decision noise)
  trust+noisy  trusting belief + the same decision noise
Run: nice -n 19 ../../.venv/bin/python battleship_interp.py
"""
import itertools, json, math, os, sys
import numpy as np

LOG = np.log2
OUT = os.path.join(os.path.dirname(__file__), "out")
G = 5; NT = G * G; K = 3; EPS = 0.2; DEC_NOISE = 0.3
if len(sys.argv) > 1 and sys.argv[1] == "mc":  # Monte Carlo scenario: more (noisier) questions
    K = int(sys.argv[2]); EPS = float(sys.argv[3])


def lines(L):
    out = []
    for r in range(G):
        for c in range(G - L + 1):
            out.append(frozenset(r * G + c + i for i in range(L)))
            out.append(frozenset((c + i) * G + r for i in range(L)))
    return out


boards = [a | b for a in lines(3) for b in lines(2) if not (a & b)]
Occ = np.zeros((len(boards), NT))
for i, b in enumerate(boards):
    Occ[i, list(b)] = 1
pi = np.ones(len(boards)) / len(boards)
nB = len(boards)
s0 = (pi @ Occ).max()


def lik(truth, y, eps):  # truth [nB,K] in {0,1}, y [K]
    mism = (truth != y[None, :]).sum(1)
    return (eps ** mism) * ((1 - eps) ** (K - mism))


def agent_beliefs(J_true, truth, y):
    """returns dict name -> (q over boards or None, action distribution over tiles)"""
    p = J_true / J_true.sum()
    vp = p @ Occ
    out = {}
    ap = np.zeros(NT); ap[np.argmax(vp)] = 1
    out["bayes"] = (p, ap)
    qt = pi * lik(truth, y, 1e-9); qt /= qt.sum()
    a = np.zeros(NT); a[np.argmax(qt @ Occ)] = 1
    out["trusting"] = (qt, a)
    for name, g in [("conservative", 0.5), ("overconf", 3.0)]:
        q = pi * lik(truth, y, EPS) ** g; q /= q.sum()
        a = np.zeros(NT); a[np.argmax(q @ Occ)] = 1
        out[name] = (q, a)
    unif = np.ones(NT) / NT
    out["noisychoice"] = (p, (1 - DEC_NOISE) * ap + DEC_NOISE * unif)
    out["trust+noisy"] = (qt, (1 - DEC_NOISE) * out["trusting"][1] + DEC_NOISE * unif)
    # sampler: belief is a random point mass; its expected (over the sample) belief-optimal action
    # distribution is sum_theta' p(theta') * uniform(tiles of theta')
    out["sampler"] = (None, p @ (Occ / Occ.sum(1, keepdims=True)))
    return out


def dH(p, q):
    if np.any((p > 0) != (q > 0)):
        return math.inf
    m = p > 0; r = p[m] / q[m]
    return LOG(r.max()) - LOG(r.min())


def KL(p, q):
    m = p > 0
    if np.any(q[m] == 0):
        return math.inf
    return float(np.sum(p[m] * LOG(p[m] / q[m])))


def exact():
    names = ["bayes", "trusting", "conservative", "overconf", "sampler", "noisychoice", "trust+noisy"]
    acc = {n: dict(sq=0.0, sa=0.0, kl=0.0, dH_max=0.0, dH_wavg=0.0, margkl=0.0, sq_id=0.0) for n in names}
    sstar = 0.0
    sstar_id = 0.0
    ys = [np.array(y) for y in itertools.product([0, 1], repeat=K)]
    triples = list(itertools.combinations(range(NT), K))
    w = 1.0 / len(triples)
    for t in triples:
        truth = Occ[:, list(t)]
        for y in ys:
            J = pi * lik(truth, y, EPS)
            m = J.sum() * w
            p = J / J.sum(); vp = p @ Occ
            sstar += m * vp.max()
            sstar_id += m * p.max()
            bel = agent_beliefs(J, truth, y)
            for n, (q, adist) in bel.items():
                if n == "sampler":
                    aq_val = adist @ vp  # belief-optimal action distribution == agent's
                    acc[n]["sq"] += m * aq_val; acc[n]["sa"] += m * aq_val
                    acc[n]["kl"] = math.inf; acc[n]["dH_max"] = math.inf; acc[n]["margkl"] = math.nan
                    acc[n]["sq_id"] += m * float(p @ p)  # names a posterior sample
                    continue
                acc[n]["sq_id"] += m * p[int(np.argmax(q))]
                vq = q @ Occ
                aq = int(np.argmax(vq))
                acc[n]["sq"] += m * vp[aq]
                acc[n]["sa"] += m * (adist @ vp)
                acc[n]["kl"] += m * KL(p, q)
                d = dH(p, q)
                acc[n]["dH_max"] = max(acc[n]["dH_max"], d)
                acc[n]["dH_wavg"] += m * d
                pm, qm = np.clip(vp, 1e-300, 1), np.clip(vq, 1e-300, 1)
                acc[n]["margkl"] += m * float(np.sum(pm * LOG(pm / qm) + (1 - pm) * LOG(np.clip(1 - pm, 1e-300, 1) / np.clip(1 - qm, 1e-300, 1))))
    return sstar, acc, sstar_id


def sK_adaptive():
    lk = {}
    for x in range(NT):
        o = Occ[:, x]
        lk[x] = [np.where(o == y, 1 - EPS, EPS) for y in (0, 1)]

    def V(wv, k):
        if k == 0:
            return (wv @ Occ).max()
        best = 0.0
        for x in range(NT):
            best = max(best, sum(V(wv * lk[x][y], k - 1) for y in (0, 1)))
        return best

    def V1(wv):  # vectorized level 1
        best = 0.0
        for x in range(NT):
            tot = 0.0
            for y in (0, 1):
                tot += ((wv * lk[x][y]) @ Occ).max()
            best = max(best, tot)
        return best

    def V3(wv):
        best = 0.0
        for x in range(NT):
            tot = 0.0
            for y in (0, 1):
                w2 = wv * lk[x][y]
                b2 = 0.0
                for x2 in range(NT):
                    b2 = max(b2, V1(w2 * lk[x2][0]) + V1(w2 * lk[x2][1]))
                tot += b2
            best = max(best, tot)
        return best
    return V3(pi)


def simulate(agent, n, rng, sstar_pop=None):
    """n games drawn from the prior; returns per-game arrays (posterior-expected and realised)."""
    A = np.empty(n); B = np.empty(n); C = np.empty(n)
    Ar = np.empty(n); Br = np.empty(n); Cr = np.empty(n); Z = np.empty(n)
    for i in range(n):
        th = rng.integers(nB)
        t = rng.choice(NT, K, replace=False)
        truth = Occ[:, t]
        y = Occ[th, t].astype(int)
        flip = rng.random(K) < EPS
        y = np.where(flip, 1 - y, y)
        J = pi * lik(truth, y, EPS)
        p = J / J.sum(); vp = p @ Occ
        q, adist = agent_beliefs(J, truth, y)[agent]
        vq = q @ Occ
        ap = int(np.argmax(vp)); aq = int(np.argmax(vq))
        a = rng.choice(NT, p=adist / adist.sum())
        A[i], B[i], C[i] = vp[ap], vp[aq], vp[a]
        Ar[i], Br[i], Cr[i] = Occ[th, ap], Occ[th, aq], Occ[th, a]
        # per-tile binary log-score difference (marginal report): unbiased for sum_x kl(p_x||q_x)
        o = Occ[th]
        qc = np.clip(vq, 1e-12, 1 - 1e-12); pc = np.clip(vp, 1e-12, 1 - 1e-12)
        Z[i] = np.sum(o * LOG(pc / qc) + (1 - o) * LOG((1 - pc) / (1 - qc)))
    return A, B, C, Ar, Br, Cr, Z


def boot_ci(num, den, rng, R=1000):
    n = len(num); idx = rng.integers(n, size=(R, n))
    stats = LOG(num[idx].sum(1) / np.maximum(den[idx].sum(1), 1e-300))
    return np.quantile(stats, [0.025, 0.975])


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    results = {"nBoards": nB, "s0": s0, "K": K, "eps": EPS, "dec_noise": DEC_NOISE}
    if mode in ("all", "exact"):
        sK = sK_adaptive()
        sstar, acc, sstar_id = exact()
        results.update(sK=sK, s_star_tau=sstar, s_star_tau_identify=sstar_id, Gamma_star_K=LOG(sK / s0), L_acq=LOG(sK / sstar))
        tab = {}
        for n, a in acc.items():
            tab[n] = dict(Gamma=LOG(a["sa"] / s0), L_int=LOG(sstar / a["sq"]), L_dec=LOG(a["sq"] / a["sa"]),
                          L_int_identify=LOG(sstar_id / a["sq_id"]),
                          EKL_boards=a["kl"], EKL_tile_marginals=a["margkl"], dH_max=a["dH_max"],
                          dH_avg=a["dH_wavg"] if a["dH_max"] < math.inf else math.inf,
                          identity_err=abs(LOG(a["sa"] / s0) - (LOG(sK / s0) - LOG(sK / sstar) - LOG(sstar / a["sq"]) - LOG(a["sq"] / a["sa"]))))
        results["agents"] = tab
        for n, r in tab.items():
            print(f"{n:13s} " + " ".join(f"{k}={v:.4f}" for k, v in r.items()))
        print("s0", s0, "sK", sK, "s*tau", sstar, "Gamma*_K", LOG(sK / s0), "L_acq", LOG(sK / sstar))
        json.dump(results, open(os.path.join(OUT, "battleship_exact.json"), "w"), indent=1, default=float)
    if mode == "mc":
        n = int(sys.argv[4]); rng = np.random.default_rng(11)
        out = dict(K=K, eps=EPS, n=n, s0=s0)
        for agent in ["bayes", "trusting", "conservative", "overconf", "noisychoice", "trust+noisy"]:
            A, B, C, Ar, Br, Cr, Z = simulate(agent, n, rng)
            lo_i, hi_i = boot_ci(A, B, rng, R=300); lo_d, hi_d = boot_ci(B, C, rng, R=300)
            out[agent] = dict(L_int=LOG(A.sum() / B.sum()), L_int_CI=[lo_i, hi_i], L_dec=LOG(B.sum() / C.sum()),
                              L_dec_CI=[lo_d, hi_d], Gamma=LOG(C.mean() / s0), Gamma_star_tau=LOG(A.mean() / s0),
                              tile_logscore_excess=Z.mean())
            print(agent, {k: (np.round(v, 4).tolist() if not isinstance(v, str) else v) for k, v in out[agent].items()})
        json.dump(out, open(os.path.join(OUT, f"battleship_mc_K{K}_eps{EPS}.json"), "w"), indent=1, default=float)
    if mode in ("all", "coverage"):
        ex = json.load(open(os.path.join(OUT, "battleship_exact.json")))
        agent = "trust+noisy"
        tru = ex["agents"][agent]
        rng = np.random.default_rng(7)
        cov = {}
        for n in (100, 400):
            hits = dict(int_post=0, dec_post=0, int_real=0, dec_real=0, kl=0)
            widths = dict(int_post=[], dec_post=[], int_real=[], dec_real=[])
            R = 200
            for r in range(R):
                A, B, C, Ar, Br, Cr, Z = simulate(agent, n, rng)
                for key, (num, den, truth) in dict(int_post=(A, B, tru["L_int"]), dec_post=(B, C, tru["L_dec"]),
                                                   int_real=(Ar, Br, tru["L_int"]), dec_real=(Br, Cr, tru["L_dec"])).items():
                    lo, hi = boot_ci(num, den, rng, R=500)
                    hits[key] += lo <= truth <= hi; widths[key].append(hi - lo)
                se = Z.std(ddof=1) / math.sqrt(n)
                hits["kl"] += abs(Z.mean() - tru["EKL_tile_marginals"]) <= 1.96 * se
            cov[n] = {k: v / R for k, v in hits.items()}
            cov[n].update({"width_" + k: float(np.mean(v)) for k, v in widths.items()})
            print(n, cov[n])
        json.dump(dict(agent=agent, truth=tru, coverage=cov), open(os.path.join(OUT, "battleship_coverage.json"), "w"), indent=1, default=float)
