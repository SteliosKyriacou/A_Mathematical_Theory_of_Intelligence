"""Reference agents and success-vs-budget curves for the airfoil simulator-budget family.

Every agent knows the spec and the stated flow; a 'call' is one fine-model simulator evaluation of one design
(looked up in the frozen fine table, which is what the referee's live XFOIL returns).  After its calls the agent
submits one design; success is graded on the fine model.  Agents:

  dense      exhaustive enumeration of all admissible designs (t >= t_min): success 1 at N = n_adm (the exact
             optimum; its call count and XFOIL CPU cost are reported).
  random     N distinct admissible designs uniformly at random, submit a successful one if found (else the best
             evaluated; never succeeds then).  Success probability is computed EXACTLY (hypergeometric).
  tat_rank   enumerate designs in decreasing order of the textbook-model (thin-airfoil theory + flat-plate drag,
             asim.tat_predictions) probability of success; N = 0 submits the top-ranked design = s0_tat.
  bo_plain   Bayesian optimisation, independent GP surrogates (Matern-5/2 ARD) for Cl, log Cd, Cm with constant
             prior mean; acquisition = posterior probability that the design meets ALL constraints; stops at the
             first successful evaluation; with the budget spent it submits argmax P(success) (an evaluated
             successful design has P = 1).
  bo_tat     same with the textbook model as GP prior mean (GP on residuals).
  mf_dense   multi-fidelity: coarse model on every admissible design (n_adm coarse calls), then fine calls on the
             designs ranked by coarse margin; success vs number of FINE calls.
GP hyperparameters (length scales, signal variance per output) are fitted once by type-II maximum likelihood on
200 random working-region designs of each OTHER flow, averaged (leave-one-flow-out; out/gp_hyper.json).

Zero-call references (s0): s0_tat (textbook-model design) and s0_fixed (best single design for every spec,
selected on half of the prior sample and evaluated on the other half).
Gamma(N) = log2(s(N) / s0) with s0 = s0_tat (and s0_fixed where > 0).  CIs: bootstrap over tasks (2000 resamples).

Usage: references.py [n_prior_tasks=400] [workers=12]  -> out/references.{json,md}, out/fig_success_vs_N.{pdf,png}
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import asim as C  # noqa: E402

NMAX = 32
LADDER = [0, 1, 2, 4, 8, 16, 32]
NB = 2000


# ------------------------------------------------------------------ features / GP
def features():
    m = C.DES_M / 5.0
    p = np.where(C.DES_M == 0, 0.5, C.DES_P / 6.0)
    t = (C.DES_T - 10) / 8.0
    a = (C.DES_ALPHA + 5) / 18.0
    return np.stack([m, p, t, a], 1)


X_ALL = features()


def matern52(A, B, ls):
    d = np.sqrt(np.maximum(((A[:, None, :] - B[None, :, :]) / ls) ** 2, 0).sum(-1))
    s5 = math.sqrt(5) * d
    return (1 + s5 + s5 ** 2 / 3) * np.exp(-s5)


class GP:
    """Zero-mean GP (the prior mean is subtracted by the caller)."""

    def __init__(self, ls, sf2, sn2):
        self.ls, self.sf2, self.sn2 = np.asarray(ls), sf2, sn2

    def fit(self, X, y):
        self.X = X
        if len(X) == 0:
            return self
        K = self.sf2 * matern52(X, X, self.ls) + (self.sn2 + 1e-8 * self.sf2) * np.eye(len(X))
        self.cf = cho_factor(K, lower=True)
        self.alpha = cho_solve(self.cf, y)
        return self

    def predict(self, Xs):
        if len(self.X) == 0:
            return np.full(len(Xs), 0.0), np.full(len(Xs), self.sf2)
        Ks = self.sf2 * matern52(Xs, self.X, self.ls)
        mean = Ks @ self.alpha
        v = cho_solve(self.cf, Ks.T)
        var = np.maximum(self.sf2 - np.einsum("ij,ji->i", Ks, v), 1e-12)
        return mean, var


def nll(theta, X, y):
    ls, sf2, sn2 = np.exp(theta[:4]), np.exp(theta[4]), np.exp(theta[5])
    K = sf2 * matern52(X, X, ls) + (sn2 + 1e-8) * np.eye(len(X))
    try:
        cf = cho_factor(K, lower=True)
    except np.linalg.LinAlgError:
        return 1e10
    yc = y - y.mean()
    a = cho_solve(cf, yc)
    return 0.5 * yc @ a + np.log(np.diag(cf[0])).sum()


def outputs(fi, fidelity="fine"):
    cl, cd, cm = C.flow_arrays(fi, fidelity)
    with np.errstate(invalid="ignore", divide="ignore"):
        return {"cl": cl, "lcd": np.log(cd), "cm": cm}


def _fit_flow(args):
    """Type-II ML fit of every (variant, output) GP on n random working-region designs of ONE flow."""
    f, seed, n = args
    rng = np.random.default_rng(seed + f)
    o = outputs(f)
    tcl, tcd, tcm = C.tat_predictions(C.FLOWS[f][0])
    tat = {"cl": tcl, "lcd": np.log(tcd), "cm": tcm}
    with np.errstate(invalid="ignore"):
        region = np.isfinite(o["cl"]) & (C.DES_ALPHA >= -2) & (C.DES_ALPHA <= 10) & (np.exp(o["lcd"]) < 0.02)
    idx = rng.choice(np.flatnonzero(region), n, replace=False)
    X = X_ALL[idx]
    res = {}
    for variant in ("plain", "tat"):
        for k in ("cl", "lcd", "cm"):
            y = o[k][idx] - (tat[k][idx] if variant == "tat" else 0)
            th0 = np.r_[np.log([0.5] * 4), np.log(y.var() + 1e-12), np.log(y.var() * 1e-3 + 1e-12)]
            r = minimize(nll, th0, args=(X, y), method="L-BFGS-B",
                         bounds=[(np.log(0.1), np.log(20))] * 4 + [(-20, 5), (-25, 0)])
            res[f"{variant}:{k}"] = r.x.tolist()
    return f, res


def fit_hyper(seed=7, n=200, workers=9):
    """GP hyperparameters for a task at flow fo: type-II ML fits on n random working-region designs (alpha in
    [-2, 10], converged, Cd < 0.02) of each of the OTHER eight flows, averaged in log space (leave-one-flow-out);
    length scales bounded below by 0.1 (scaled units)."""
    path = os.path.join(C.OUT, "gp_hyper.json")
    if os.path.exists(path):
        return json.load(open(path))
    with Pool(workers) as pool:
        per = dict(pool.map(_fit_flow, [(f, seed, n) for f in range(C.NF)]))
    res = {}
    for fo in range(C.NF):
        res[str(fo)] = {}
        for key in per[0]:
            th = np.mean([per[f][key] for f in range(C.NF) if f != fo], 0)
            res[str(fo)][key] = {"ls": np.exp(th[:4]).tolist(), "sf2": float(np.exp(th[4])),
                                 "sn2": float(np.exp(th[5])), "n_train_per_flow": n}
    res["per_flow_fits_log"] = {str(f): per[f] for f in per}
    os.makedirs(C.OUT, exist_ok=True)
    json.dump(res, open(path, "w"), indent=1)
    return res


# ------------------------------------------------------------------ agents
def p_success(spec, mean, var):
    s = {k: np.sqrt(var[k]) for k in var}
    pcl = norm.cdf((spec["cl_target"] + spec["cl_tol"] - mean["cl"]) / s["cl"]) - \
        norm.cdf((spec["cl_target"] - spec["cl_tol"] - mean["cl"]) / s["cl"])
    pcm = norm.cdf((spec["cm_max"] - mean["cm"]) / s["cm"]) - norm.cdf((-spec["cm_max"] - mean["cm"]) / s["cm"])
    pcd = norm.cdf((math.log(spec["cd_max"]) - mean["lcd"]) / s["lcd"])
    return pcl * pcm * pcd


def tat_scores(spec, sig=None):
    """Textbook-model P(success) with fixed model-error scales (Cl 0.10, Cm 0.01, log Cd 0.25)."""
    sig = sig or {"cl": 0.10, "cm": 0.01, "lcd": 0.25}
    tcl, tcd, tcm = C.tat_predictions(spec["re"])
    mean = {"cl": tcl, "lcd": np.log(tcd), "cm": tcm}
    var = {k: np.full(C.NDES, v ** 2) for k, v in sig.items()}
    return p_success(spec, mean, var)


def first_hit_curve(order, ok):
    """success(N) for an agent that evaluates designs in `order` and submits order[0] if N == 0."""
    hits = np.flatnonzero(ok[order])
    first = hits[0] + 1 if len(hits) else 10 ** 9   # number of calls to the first success
    return {N: float(first <= N) if N > 0 else float(ok[order[0]]) for N in LADDER}, int(first)


def run_bo(spec, hyper, variant, nmax=NMAX):
    fi = spec["flow_index"]
    o = outputs(fi)
    ok = C.success_vector(spec, fi)
    adm = np.flatnonzero(C.DES_T >= round(100 * spec["t_min"]))
    if variant == "tat":
        tcl, tcd, tcm = C.tat_predictions(spec["re"])
        prior = {"cl": tcl, "lcd": np.log(tcd), "cm": tcm}
    else:
        prior = {k: np.zeros(C.NDES) for k in ("cl", "lcd", "cm")}
    hp = hyper[str(fi)]
    gps = {k: GP(**{q: hp[f"{variant}:{k}"][q] for q in ("ls", "sf2", "sn2")}) for k in ("cl", "lcd", "cm")}
    # constant prior mean for 'plain' before any data: the mean of the generic training outputs is unknown to the
    # agent; we use textbook-free generic values (Cl 0.5, log Cd log 0.01, Cm -0.05)
    base = {"cl": 0.5, "lcd": math.log(0.01), "cm": -0.05} if variant == "plain" else {k: 0.0 for k in prior}
    evald, data = [], []
    succ_at = {}
    found = None
    for n in range(nmax + 1):
        # posterior over admissible designs
        if data:
            idx = np.array([d for d in evald if np.isfinite(o["cl"][d])], dtype=int)
        else:
            idx = np.array([], dtype=int)
        mean, var = {}, {}
        for k, g in gps.items():
            g.fit(X_ALL[idx], o[k][idx] - prior[k][idx] - base[k])
            mu, v = g.predict(X_ALL[adm])
            mean[k], var[k] = prior[k][adm] + base[k] + mu, v
        ps = p_success(spec, mean, var)
        ps[np.isin(adm, evald)] = -1.0
        if n in LADDER:
            if found is not None:
                succ_at[n] = 1.0
            else:
                succ_at[n] = float(ok[adm[int(np.argmax(ps))]])
        if n == nmax:
            break
        if found is not None:
            continue
        d = int(adm[int(np.argmax(ps))])
        evald.append(d)
        data.append(d)
        if ok[d]:
            found = d
    return succ_at


def random_curve(spec):
    ok = C.success_vector(spec, spec["flow_index"])
    n = int((C.DES_T >= round(100 * spec["t_min"])).sum())
    f = int(ok.sum())
    out = {}
    for N in LADDER:
        if N == 0:
            out[N] = f / n   # a uniformly random admissible design, submitted blind
        else:
            out[N] = 1 - math.comb(n - f, N) / math.comb(n, N)
    return out, n, f


def mf_curve(spec):
    fi = spec["flow_index"]
    ok = C.success_vector(spec, fi)
    cl, cd, cm = C.flow_arrays(fi, "coarse")
    adm = C.DES_T >= round(100 * spec["t_min"])
    with np.errstate(invalid="ignore", divide="ignore"):
        margin = np.minimum.reduce([(spec["cl_tol"] - np.abs(cl - spec["cl_target"])) / 0.01,
                                    (spec["cm_max"] - np.abs(cm)) / 0.002,
                                    (np.log(spec["cd_max"]) - np.log(cd)) / 0.04])
    margin = np.where(adm & np.isfinite(margin), margin, -np.inf)
    order = np.argsort(-margin, kind="stable")
    curve, first = first_hit_curve(order, ok)
    return curve, first, int(adm.sum())


def one_task(args):
    spec, hyper = args
    fi = spec["flow_index"]
    ok = C.success_vector(spec, fi)
    rc, n_adm, f = random_curve(spec)
    ts = tat_scores(spec)
    ts[C.DES_T < round(100 * spec["t_min"])] = -1
    order = np.argsort(-ts, kind="stable")
    tc, tfirst = first_hit_curve(order, ok)
    mc, mfirst, _ = mf_curve(spec)
    return {"n_adm": n_adm, "n_success": f, "random": rc, "tat_rank": tc, "tat_rank_first": tfirst,
            "bo_plain": run_bo(spec, hyper, "plain"), "bo_tat": run_bo(spec, hyper, "tat"),
            "mf_dense": mc, "mf_first_fine": mfirst, "dense": {N: 0.0 for N in LADDER}}


def s0_fixed(specs):
    S = np.array([C.success_vector(s, s["flow_index"]) for s in specs])
    h = len(S) // 2
    best = int(np.argmax(S[:h].sum(0)))
    return {"design": C.design_dict(best), "in_sample": float(S[:h, best].mean()),
            "held_out": float(S[h:, best].mean()), "held_out_successes": int(S[h:, best].sum()), "n_held_out": len(S) - h}


def summarise(rows, s0_tat):
    rng = np.random.default_rng(0)
    n = len(rows)
    B = rng.integers(n, size=(NB, n))
    out = {}
    for agent in ("random", "tat_rank", "bo_plain", "bo_tat", "mf_dense"):
        M = np.array([[r[agent][N] for N in LADDER] for r in rows])
        s = M.mean(0)
        bs = M[B].mean(1)                      # (NB, len(LADDER))
        s0b = np.array([rows[i]["tat_rank"][0] for i in range(n)])[B].mean(1)
        with np.errstate(divide="ignore", invalid="ignore"):
            G = np.log2(bs / s0b[:, None])
            g = np.log2(s / s0_tat) if s0_tat > 0 else s * np.nan
        ci = np.percentile(G, [2.5, 97.5], 0).T
        fin = lambda v: [None if not np.isfinite(x) else round(float(x), 3) for x in v]  # noqa: E731
        out[agent] = {"N": LADDER, "s": s.round(4).tolist(),
                      "s_ci95": np.percentile(bs, [2.5, 97.5], 0).round(4).T.tolist(),
                      "Gamma_vs_s0_tat": fin(g), "Gamma_ci95": [fin(c) for c in ci]}
    return out


def evaluate(specs, hyper, workers):
    with Pool(workers) as pool:
        rows = pool.map(one_task, [(s, hyper) for s in specs])
    for r in rows:   # json keys
        for a in ("random", "tat_rank", "bo_plain", "bo_tat", "mf_dense", "dense"):
            r[a] = {int(k): v for k, v in r[a].items()}
    s0_tat = float(np.mean([r["tat_rank"][0] for r in rows]))
    summ = summarise(rows, s0_tat)
    n_adm = np.array([r["n_adm"] for r in rows])
    summ["dense"] = {"calls_to_exact_optimum_mean": float(n_adm.mean()), "calls_min": int(n_adm.min()),
                     "calls_max": int(n_adm.max()), "s": 1.0}
    tf = np.array([r["tat_rank_first"] for r in rows])
    mf = np.array([r["mf_first_fine"] for r in rows])
    summ["tat_rank_calls_to_first_success"] = {"median": float(np.median(tf)), "p90": float(np.percentile(tf, 90))}
    summ["mf_dense_fine_calls_to_first_success"] = {"median": float(np.median(mf)), "p90": float(np.percentile(mf, 90)),
                                                     "coarse_calls": float(n_adm.mean())}
    summ["s0_tat"] = s0_tat
    summ["n_tasks"] = len(rows)
    summ["successful_designs_per_task"] = {"median": float(np.median([r["n_success"] for r in rows])),
                                           "mean": float(np.mean([r["n_success"] for r in rows]))}
    return summ, rows


def fig(summ, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
    x = np.array(LADDER, float)
    xp = np.where(x == 0, 0.5, x)
    for a, lab in (("random", "random search"), ("tat_rank", "theory-ranked enumeration"),
                   ("bo_plain", "GP-BO (constant mean)"), ("bo_tat", "GP-BO (theory mean)"),
                   ("mf_dense", "coarse sweep + fine calls")):
        s = np.array(summ[a]["s"])
        ci = np.array(summ[a]["s_ci95"])
        ax[0].plot(xp, s, "o-", label=lab, ms=3)
        ax[0].fill_between(xp, ci[:, 0], ci[:, 1], alpha=0.15)
        g = np.array([np.nan if v is None else v for v in summ[a]["Gamma_vs_s0_tat"]], float)
        ax[1].plot(xp, g, "o-", ms=3)
    for a_ in ax:
        a_.set_xscale("log", base=2)
        a_.set_xticks(xp)
        a_.set_xticklabels([str(int(v)) for v in x])
        a_.set_xlabel("fine simulator calls N")
    ax[0].set_ylabel("success s(N)")
    ax[1].set_ylabel(r"$\Gamma=\log_2(s/s_0^{\rm tat})$ (bits)")
    ax[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path + ".pdf")
    fig.savefig(path + ".png", dpi=150)


def md(res):
    L = ["# Airfoil simulator-budget family: reference agents\n",
         f"Prior sample: {res['prior']['n_tasks']} tasks (seed 11); set: {res['set']['n_tasks']} tasks ({res['set_file']}).",
         f"s0_tat (textbook design, 0 calls): prior {res['prior']['s0_tat']:.4f}, set {res['set']['s0_tat']:.4f}. "
         f"s0_fixed (best single design, held out): {res['s0_fixed']['held_out']:.4f} "
         f"({res['s0_fixed']['held_out_successes']}/{res['s0_fixed']['n_held_out']}).",
         f"Exact optimum by dense search: {res['prior']['dense']['calls_to_exact_optimum_mean']:.0f} fine calls per task "
         f"(range {res['prior']['dense']['calls_min']}-{res['prior']['dense']['calls_max']}); fine XFOIL CPU "
         f"{res['cpu']['fine_cpu_s_per_polar']:.2f} s per polar (one polar serves all 73 angles of a shape, so the dense "
         f"search costs about {res['prior']['dense']['calls_to_exact_optimum_mean'] / C.NA:.0f} polars = "
         f"{res['prior']['dense']['calls_to_exact_optimum_mean'] / C.NA * res['cpu']['fine_cpu_s_per_polar']:.0f} CPU-s), "
         f"coarse {res['cpu']['coarse_cpu_s_per_polar']:.2f} s per polar.\n"]
    for part in ("prior", "set"):
        S = res[part]
        L.append(f"## {part} ({S['n_tasks']} tasks)\n")
        L.append("| agent | " + " | ".join(f"N={n}" for n in LADDER) + " |")
        L.append("|---|" + "---|" * len(LADDER))
        for a in ("random", "tat_rank", "bo_plain", "bo_tat", "mf_dense"):
            cells = [f"{s:.3f} [{lo:.3f},{hi:.3f}]" for s, (lo, hi) in zip(S[a]["s"], S[a]["s_ci95"])]
            L.append(f"| {a} s | " + " | ".join(cells) + " |")
        for a in ("random", "tat_rank", "bo_plain", "bo_tat", "mf_dense"):
            cells = [("-inf" if g is None else f"{g:.2f}") + ("" if c[0] is None or c[1] is None else f" [{c[0]:.2f},{c[1]:.2f}]")
                     for g, c in zip(S[a]["Gamma_vs_s0_tat"], S[a]["Gamma_ci95"])]
            L.append(f"| {a} Γ | " + " | ".join(cells) + " |")
        L.append("")
        L.append(f"theory-ranked enumeration, calls to first success: median {S['tat_rank_calls_to_first_success']['median']:.0f}, "
                 f"p90 {S['tat_rank_calls_to_first_success']['p90']:.0f}; coarse sweep + fine: median "
                 f"{S['mf_dense_fine_calls_to_first_success']['median']:.0f} fine calls after "
                 f"{S['mf_dense_fine_calls_to_first_success']['coarse_calls']:.0f} coarse calls.\n")
    L.append("mf_dense uses every admissible design's coarse result (N counts FINE calls only). Γ = log2(s/s0_tat); "
             "CIs: bootstrap over tasks (2000).")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    n_prior = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    set_file = os.environ.get("MTI_TASKS", os.path.join(C.SECRETS, "tasks.json"))
    out_dir = os.environ.get("MTI_REF_OUT", C.OUT)
    hyper = fit_hyper()
    rng = np.random.default_rng(11)
    specs = [C.draw_spec(rng)[0] for _ in range(n_prior)]
    prior, _ = evaluate(specs, hyper, workers)
    tasks = C.load_tasks(set_file)["tasks"]
    sset, rows = evaluate([tasks[t]["spec"] for t in sorted(tasks)], hyper, workers)
    s0f = s0_fixed([C.draw_spec(np.random.default_rng(10_000 + i))[0] for i in range(2000)])
    cv = json.load(open(os.path.join(C.OUT, "coarse_vs_fine.json")))
    live = json.load(open(os.path.join(C.OUT, "live_check.json"))) if os.path.exists(os.path.join(C.OUT, "live_check.json")) else {}
    res = {"prior": prior, "set": sset, "set_file": os.path.relpath(set_file, HERE), "s0_fixed": s0f,
           "set_per_task": {t: {k: r[k] for k in ("n_success", "tat_rank_first", "mf_first_fine")} |
                            {"bo_tat": r["bo_tat"], "bo_plain": r["bo_plain"]} for t, r in zip(sorted(tasks), rows)},
           "cpu": {"fine_cpu_s_per_polar": live.get("fine_cpu_s_per_polar_mean", float("nan")),
                   "coarse_cpu_s_per_polar": cv["coarse_cpu_s_per_polar_mean"]},
           "eps": C.EPS, "ladder": LADDER}
    os.makedirs(out_dir, exist_ok=True)
    json.dump(res, open(os.path.join(out_dir, "references.json"), "w"), indent=1)
    open(os.path.join(out_dir, "references.md"), "w").write(md(res))
    fig(prior, os.path.join(out_dir, "fig_success_vs_N"))
    print(md(res))
