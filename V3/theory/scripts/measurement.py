"""Measurement theory checks (T §12): identification instances, Rao-Blackwellised (posterior-expected)
scores, answer-luck adjustment under persistent noise, CI coverage.

Testbed: 4x4 Battleship, ships of lengths 3 and 2 (uniform over legal boards); the agent asks K=2
distinct uniformly random tiles "is x occupied?" (persistent noise: the answer for (board, tile) is
flipped with prob EPS once per session salt), then shoots one tile; goal G1 = the shot hits.
Agents: bayes; trusting (treats answers as exact); conservative (gamma=0.5); decision noise (0.3).
Every population quantity is computed exactly by enumeration (tile pairs x answer patterns x boards).
Run: nice -n 19 python measurement.py  (-> out/measurement.json)

Determinism: every test draws from its own random stream, seeded by (12, crc32(test name)), and every cell of
the coverage table from its own stream; adding, removing or reordering tests cannot change any other test's
output, and the coverage cells can be computed in parallel with bit-identical results.
"""
import itertools, json, math, os, sys, zlib
from multiprocessing import Pool
import numpy as np
from scipy import stats


def stream(name):
    """independent, name-keyed random stream (stable across Python runs and test order)"""
    return np.random.default_rng([12, zlib.crc32(name.encode())])

L2 = np.log2
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
res = {}


def check(name, ok, **info):
    res[name] = dict(pass_=bool(ok), **info)
    print(("PASS " if ok else "FAIL ") + name, {k: v for k, v in info.items() if not isinstance(v, (list, dict))})


G = 4; NT = 16; K = 2; EPS = 0.2; DN = 0.3


def segs(L):
    return [frozenset(r * G + c + i for i in range(L)) for r in range(G) for c in range(G - L + 1)] + \
        [frozenset((r + i) * G + c for i in range(L)) for r in range(G - L + 1) for c in range(G)]


boards = sorted({a | b for a in segs(3) for b in segs(2) if not a & b}, key=sorted)
nB = len(boards)
Occ = np.zeros((nB, NT))
for i, b in enumerate(boards):
    Occ[i, list(b)] = 1
pi = np.ones(nB) / nB
s0 = (pi @ Occ).max()
pairs = list(itertools.combinations(range(NT), K))
answers = list(itertools.product([0, 1], repeat=K))


def lik(tiles, y, eps):
    truth = Occ[:, list(tiles)]
    mism = (truth != np.array(y)[None]).sum(1)
    return eps ** mism * (1 - eps) ** (K - mism)


def policy(name, tiles, y):
    """returns (belief q, action distribution over tiles, a_q distribution)"""
    if name in ("bayes", "noisy"):
        q = pi * lik(tiles, y, EPS)
    elif name in ("trusting", "trust+noisy"):
        q = pi * lik(tiles, y, 1e-9)
    elif name == "conservative":
        q = pi * lik(tiles, y, EPS) ** 0.5
    q = q / q.sum()
    aq = np.zeros(NT); aq[np.argmax(q @ Occ)] = 1
    act = (1 - DN) * aq + DN * np.ones(NT) / NT if name in ("noisy", "trust+noisy") else aq
    return q, act, aq


AGENTS = ["bayes", "trusting", "conservative", "noisy", "trust+noisy"]


def exact(name):
    sstar = sq = s = 0.0
    for tiles in pairs:
        for y in answers:
            J = pi * lik(tiles, y, EPS) / len(pairs)
            m = J.sum(); v = (J / m) @ Occ
            q, act, aq = policy(name, tiles, y)
            sstar += m * v.max(); sq += m * v @ aq; s += m * v @ act
    sK = None
    return dict(s_tau=sstar, s_q=sq, s=s, Gamma=L2(s / s0), L_int=L2(sstar / sq), L_dec=L2(sq / s))


EX = {a: exact(a) for a in AGENTS}
print("s0", s0, {a: {k: round(v, 4) for k, v in EX[a].items() if v is not None} for a in AGENTS})


def simulate(name, n, rng, salt=None, boards_idx=None):
    """n trials. Returns per-trial arrays: Y (realised hit), Z=v_h(a) (RB), A=max v_h, B=v_h(a_q), C=v_h(a),
    M = errors received - EPS*K (luck martingale). salt: fixed flip table [nB, NT] (persistent, shared)."""
    th = rng.integers(nB, size=n) if boards_idx is None else boards_idx
    out = {k: np.zeros(n) for k in "YZABCM"}
    for i in range(n):
        tiles = tuple(sorted(rng.choice(NT, K, replace=False)))
        flips = (rng.random(K) < EPS) if salt is None else salt[th[i], list(tiles)]
        y = tuple(int(Occ[th[i], t]) ^ int(f) for t, f in zip(tiles, flips))
        J = pi * lik(tiles, y, EPS); v = (J / J.sum()) @ Occ
        q, act, aq = policy(name, tiles, y)
        a = rng.choice(NT, p=act)
        out["Y"][i] = Occ[th[i], a]; out["Z"][i] = v[a]
        out["A"][i] = v.max(); out["B"][i] = v @ aq; out["C"][i] = v @ act
        out["M"][i] = flips.sum() - EPS * K
    return out


# ------------------------------------------------------------- 12.3 Rao-Blackwell
def rb_checks(n=40000):
    rng = stream("rb_checks")
    rows = {}
    ok = True
    for a in ["trusting", "noisy", "trust+noisy"]:
        d = simulate(a, n, rng)
        se = lambda x: x.std() / math.sqrt(n)
        zY = (d["Y"].mean() - EX[a]["s"]) / se(d["Y"]); zZ = (d["Z"].mean() - EX[a]["s"]) / se(d["Z"])
        vr = d["Z"].var() / d["Y"].var()
        rows[a] = dict(s_exact=EX[a]["s"], mean_Y=d["Y"].mean(), mean_Z=d["Z"].mean(), z_Y=zY, z_Z=zZ, var_ratio_Z_over_Y=vr,
                       var_reduction_eq_E_v1mv=float(d["Y"].var() - d["Z"].var()), E_v_1mv=float((d["Z"] * (1 - d["Z"])).mean()))
        ok &= abs(zY) < 4 and abs(zZ) < 4 and vr < 1
    check("rb_unbiased_and_lower_variance", ok, rows=rows)
    # pitfall: fixed evaluation set (theta not drawn from the prior): Z is not unbiased for the set's success.
    # exact per-board bias b(theta) = E[Z - Y | theta] for the agent "trust+noisy"
    b = np.zeros(nB)
    for tiles in pairs:
        for flips in itertools.product([0, 1], repeat=K):
            pf = np.prod([EPS if f else 1 - EPS for f in flips]) / len(pairs)
            for th in range(nB):
                y = tuple(int(Occ[th, t]) ^ f for t, f in zip(tiles, flips))
                J = pi * lik(tiles, y, EPS); v = (J / J.sum()) @ Occ
                q, act, aq = policy("trust+noisy", tiles, y)
                b[th] += pf * (v @ act - Occ[th] @ act)
    typ = Occ @ (pi @ Occ)            # how typical a board's tiles are
    atyp = np.argsort(typ)[:10]
    check("rb_fixed_evaluation_set_is_biased (pitfall, finding)", abs(pi @ b) < 1e-12 and abs(b[atyp].mean()) > 0.02,
          prior_avg_bias=float(pi @ b), max_abs_board_bias=float(np.abs(b).max()),
          atypical10_set_bias=float(b[atyp].mean()), sd_board_bias=float(b.std()))


# ------------------------------------------------------------- 12.4 answer luck
def luck_checks(R=300, n=100):
    """Persistent noise with ONE salt per session shared by all agents (the round-4 P3 design). For each
    salt realisation we evaluate each agent on the same n boards; compare estimators across salts."""
    rng = stream("luck_checks")
    out = {}
    for a in ["trusting", "bayes", "trust+noisy"]:
        est = {k: [] for k in ["Y", "Z", "Y_adj", "Z_adj", "Mbar"]}
        # optimal beta estimated on an independent pilot (cross-fitting)
        pil = simulate(a, 20000, rng)
        bY = np.cov(pil["Y"], pil["M"])[0, 1] / pil["M"].var(); bZ = np.cov(pil["Z"], pil["M"])[0, 1] / pil["M"].var()
        for r in range(R):
            salt = rng.random((nB, NT)) < EPS
            idx = rng.integers(nB, size=n)
            d = simulate(a, n, rng, salt=salt, boards_idx=idx)
            est["Y"].append(d["Y"].mean()); est["Z"].append(d["Z"].mean()); est["Mbar"].append(d["M"].mean())
            est["Y_adj"].append((d["Y"] - bY * d["M"]).mean()); est["Z_adj"].append((d["Z"] - bZ * d["M"]).mean())
        e = {k: np.array(v) for k, v in est.items()}
        out[a] = dict(s_exact=EX[a]["s"], beta_Y=bY, beta_Z=bZ, corr_Y_M=float(np.corrcoef(pil["Y"], pil["M"])[0, 1]),
                      corr_Z_M=float(np.corrcoef(pil["Z"], pil["M"])[0, 1]), mean_M=float(e["Mbar"].mean()),
                      **{f"mean_{k}": float(e[k].mean()) for k in ["Y", "Z", "Y_adj", "Z_adj"]},
                      **{f"sd_{k}": float(e[k].std()) for k in ["Y", "Z", "Y_adj", "Z_adj"]})
    ok = all(abs(o["mean_Y_adj"] - o["s_exact"]) < 4 * o["sd_Y_adj"] / math.sqrt(R) and
             abs(o["mean_Z_adj"] - o["s_exact"]) < 4 * o["sd_Z_adj"] / math.sqrt(R) and
             o["sd_Y_adj"] <= o["sd_Y"] * 1.02 for o in out.values())
    check("luck_adjusted_unbiased_not_worse", ok, rows=out)


def fixed_set_luck(R=400, reps=10, agent="trust+noisy"):
    """Fixed (curated) evaluation set: the 10 least typical boards, each played `reps` times per session salt.
    Only Y - chi*M is unbiased for the set's success; Z - chi*M inherits the bias of Z on non-prior sets."""
    rng = stream("fixed_set_luck")
    sY = np.zeros(nB); sZ = np.zeros(nB)
    for tiles in pairs:
        for flips in itertools.product([0, 1], repeat=K):
            pf = np.prod([EPS if f else 1 - EPS for f in flips]) / len(pairs)
            for th in range(nB):
                y = tuple(int(Occ[th, t]) ^ f for t, f in zip(tiles, flips))
                J = pi * lik(tiles, y, EPS); v = (J / J.sum()) @ Occ
                q, act, aq = policy(agent, tiles, y)
                sY[th] += pf * (Occ[th] @ act); sZ[th] += pf * (v @ act)
    typ = Occ @ (pi @ Occ); atyp = np.argsort(typ)[:10]
    idx = np.repeat(atyp, reps)
    target = float(sY[atyp].mean()); z_target = float(sZ[atyp].mean())
    # control-variate coefficients cross-fitted on independent sessions of the same set
    pil = [simulate(agent, len(idx), rng, salt=rng.random((nB, NT)) < EPS, boards_idx=idx) for _ in range(40)]
    Yp = np.concatenate([d["Y"] for d in pil]); Zp = np.concatenate([d["Z"] for d in pil]); Mp = np.concatenate([d["M"] for d in pil])
    cY = np.cov(Yp, Mp)[0, 1] / Mp.var(); cZ = np.cov(Zp, Mp)[0, 1] / Mp.var()
    est = {k: [] for k in ["Y", "Y_adj", "Z", "Z_adj"]}
    for _ in range(R):
        d = simulate(agent, len(idx), rng, salt=rng.random((nB, NT)) < EPS, boards_idx=idx)
        est["Y"].append(d["Y"].mean()); est["Z"].append(d["Z"].mean())
        est["Y_adj"].append((d["Y"] - cY * d["M"]).mean()); est["Z_adj"].append((d["Z"] - cZ * d["M"]).mean())
    e = {k: np.array(v) for k, v in est.items()}
    zsc = {k: float((e[k].mean() - target) / (e[k].std(ddof=1) / math.sqrt(R))) for k in e}
    ok = abs(zsc["Y_adj"]) < 4 and abs(zsc["Y"]) < 4 and abs(zsc["Z_adj"]) > 4 and abs(zsc["Z"]) > 4
    check("luck_fixed_set_only_Y_adjusted_unbiased", ok, set_success=target, set_mean_posterior_score=z_target,
          chi_Y=float(cY), chi_Z=float(cZ), **{f"mean_{k}": float(e[k].mean()) for k in e},
          **{f"sd_{k}": float(e[k].std(ddof=1)) for k in e}, **{f"z_{k}": zsc[k] for k in e}, sessions=R,
          items_per_session=len(idx))


# ------------------------------------------------------------- 12.2 identification instances
def identification_checks():
    # (a) same (theta,h,a) law, different beliefs -> different (L_int, L_dec), same sum
    p = np.array([.6, .4]); S = np.eye(2); a = 1
    q1, q2 = p, np.array([.4, .6])
    sp = (p @ S).max(); sa = p @ S[:, a]
    sq1 = p @ S[:, np.argmax(q1 @ S)]; sq2 = p @ S[:, np.argmax(q2 @ S)]
    li1, ld1, li2, ld2 = L2(sp / sq1), L2(sq1 / sa), L2(sp / sq2), L2(sq2 / sa)
    check("ident_split_not_identified_without_beliefs", abs((li1 + ld1) - (li2 + ld2)) < 1e-12 and abs(li1 - li2) > .5,
          agent1=(li1, ld1), agent2=(li2, ld2))
    # (b) knowledge not identified from K>0 data: identifying experiment, two priors
    pi2 = np.array([.7, .3]); rho1, rho2 = pi2, np.array([.2, .8])
    s_K1 = s_K2 = 1.0  # both identify theta and act on it
    kap1 = L2((pi2 @ S)[np.argmax(rho1 @ S)] / .5); kap2 = L2((pi2 @ S)[np.argmax(rho2 @ S)] / .5)
    check("ident_knowledge_needs_zero_budget_probe", s_K1 == s_K2 and abs(kap1 - kap2) > .5, kappa1=kap1, kappa2=kap2,
          note="s_null computed with the uniform reference: s_null = pi(argmax under uniform) = the pi-success of the uniform mixture over the pi_null-optimal actions (randomised-tie convention of Def. 2.3)")


# ------------------------------------------------------------- 12.5 CI coverage
def bca(fmean, cols, B, rng, alpha=.05):
    """percentile and BCa bootstrap intervals for a statistic that is a function of column means.
    cols: array (k, n). Bootstrap and jackknife are vectorised (leave-one-out means in closed form)."""
    n = cols.shape[1]
    th = fmean(cols.mean(1))
    idx = rng.integers(n, size=(B, n))
    boot = fmean(cols[:, idx].mean(2))                       # (B,)
    pct = np.quantile(boot, [alpha / 2, 1 - alpha / 2])
    z0 = stats.norm.ppf(np.clip((boot < th).mean() + 0.5 * (boot == th).mean(), 1e-6, 1 - 1e-6))
    loo = (cols.sum(1, keepdims=True) - cols) / (n - 1)      # (k, n) leave-one-out means
    jk = fmean(loo)
    d = jk.mean() - jk
    acc = (d ** 3).sum() / (6 * ((d ** 2).sum()) ** 1.5 + 1e-300)
    zs = stats.norm.ppf([alpha / 2, 1 - alpha / 2])
    adj = stats.norm.cdf(z0 + (z0 + zs) / (1 - acc * (z0 + zs)))
    return th, pct, np.quantile(boot, adj)


COV_R, COV_B, COV_SIZES, COV_AGENTS = 2000, 1000, (50, 100, 400), ("trust+noisy", "conservative")
COV_KEYS = ["Gamma_delta", "Gamma_pct", "Gamma_bca", "Gamma_CP_realised", "Lint_delta", "Lint_pct", "Lint_bca",
            "Ldec_delta", "Ldec_pct", "Ldec_bca"]


def coverage_cell(args):
    agent, n, R, B = args
    rng = stream(f"coverage/{agent}/n{n}")
    true = EX[agent]
    hits = {k: 0 for k in COV_KEYS}
    width = {k: [] for k in COV_KEYS}
    z = 1.959964
    gfun = lambda m: L2(m[0] / s0)
    rfun = lambda m: L2(m[0] / m[1])
    for r in range(R):
        d = simulate(agent, n, rng)
        A, Bq, C, Y = d["A"], d["B"], d["C"], d["Y"]
        # Gamma from RB scores (mean): delta method on log
        g = L2(C.mean() / s0); se = C.std(ddof=1) / math.sqrt(n) / C.mean() / math.log(2)
        ci = (g - z * se, g + z * se); hits["Gamma_delta"] += ci[0] <= true["Gamma"] <= ci[1]; width["Gamma_delta"].append(ci[1] - ci[0])
        th, pct, bc = bca(gfun, C[None], B, rng)
        hits["Gamma_pct"] += pct[0] <= true["Gamma"] <= pct[1]; width["Gamma_pct"].append(pct[1] - pct[0])
        hits["Gamma_bca"] += bc[0] <= true["Gamma"] <= bc[1]; width["Gamma_bca"].append(bc[1] - bc[0])
        k = int(Y.sum()); lo = stats.beta.ppf(.025, k, n - k + 1) if k > 0 else 1e-12; hi = stats.beta.ppf(.975, k + 1, n - k) if k < n else 1
        ci = (L2(lo / s0), L2(hi / s0)); hits["Gamma_CP_realised"] += ci[0] <= true["Gamma"] <= ci[1]; width["Gamma_CP_realised"].append(ci[1] - ci[0])
        for nm, X1, X2, tv in [("Lint", A, Bq, true["L_int"]), ("Ldec", Bq, C, true["L_dec"])]:
            est = L2(X1.mean() / X2.mean())
            infl = (X1 / X1.mean() - X2 / X2.mean()) / math.log(2)
            se = infl.std(ddof=1) / math.sqrt(n)
            ci = (est - z * se, est + z * se)
            hits[nm + "_delta"] += ci[0] - 1e-12 <= tv <= ci[1] + 1e-12; width[nm + "_delta"].append(ci[1] - ci[0])
            th, pct, bc = bca(rfun, np.stack([X1, X2]), B, rng)
            hits[nm + "_pct"] += pct[0] - 1e-12 <= tv <= pct[1] + 1e-12; width[nm + "_pct"].append(pct[1] - pct[0])
            hits[nm + "_bca"] += bc[0] - 1e-12 <= tv <= bc[1] + 1e-12; width[nm + "_bca"].append(bc[1] - bc[0])
    cell = {}
    for k in COV_KEYS:
        c = hits[k] / R
        cell[k] = dict(coverage=c, mc_se=math.sqrt(c * (1 - c) / R), mean_width=float(np.mean(width[k])))
    return f"{agent}_n{n}", cell


def coverage(R=COV_R, B=COV_B, sizes=COV_SIZES, procs=6):
    jobs = [(a, n, R, B) for a in COV_AGENTS for n in sizes]
    with Pool(procs) as pool:
        cells = pool.map(coverage_cell, jobs)
    out = dict(cells)
    for key, cell in cells:
        print(key, {k: round(v["coverage"], 3) for k, v in cell.items()})
    check("ci_coverage_table_computed", True, truth={a: EX[a] for a in COV_AGENTS}, table=out, R=R, B=B,
          note="each cell uses its own random stream (12, crc32('coverage/<agent>/n<n>')); mc_se = sqrt(c(1-c)/R)")


if __name__ == "__main__":
    outdir = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else OUT
    identification_checks(); rb_checks(); luck_checks(); fixed_set_luck(); coverage()
    res["_exact"] = dict(pass_=True, s0=s0, nB=nB, agents=EX)
    json.dump(res, open(os.path.join(outdir, "measurement.json"), "w"), indent=1, default=float)
    print(sum(r["pass_"] for r in res.values()), "/", len(res), "PASS")
