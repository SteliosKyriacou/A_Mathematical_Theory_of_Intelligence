"""Synthetic numerical checks of T1-T5 on random finite environments (seed 2026).
Outputs: out/synth_checks.json, out/synth_gamma_over_L.npy, figure paper/figs/synth_gamma_over_L.{pdf,png}
"""
import json
import os
from multiprocessing import Pool

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from wordle import FIGS, OUT

N = 100_000
NMAX = 12
TOL = 1e-12


def dirichlet(rng, shape_rows, k):
    a = 10 ** rng.uniform(-1, 1)  # concentration from very peaked to near-uniform
    return rng.dirichlet(np.full(k, a), size=shape_rows)


def gain(rng, nT, nA):
    kind = rng.integers(3)
    if kind == 0:
        return rng.uniform(size=(nT, nA))
    if kind == 1:
        return (rng.uniform(size=(nT, nA)) < rng.uniform(0.05, 0.5)).astype(float)
    # identification-type gain [a == f(theta)]
    S = np.zeros((nT, nA))
    S[np.arange(nT), rng.integers(nA, size=nT)] = 1
    return S


def leak(P):  # P: [Theta, O]
    return P.max(0).sum()


def one(seed):
    rng = np.random.default_rng([2026, seed])
    nT, nA, nO = rng.integers(1, NMAX + 1, size=3)
    pi = dirichlet(rng, 1, nT)[0]
    S = gain(rng, nT, nA)
    P = dirichlet(rng, nT, nO)
    if rng.uniform() < 0.2:  # some deterministic channels
        P = np.eye(nO)[rng.integers(nO, size=nT)]
    s0 = (pi @ S).max()
    lam = leak(P)
    # random policy and Bayes-optimal policy
    Qr = dirichlet(rng, nO, nA)
    joint = (pi[:, None] * P)  # [T, O]
    val = joint.T @ S  # [O, A] = sum_theta pi P S
    s_rand = (Qr * val).sum()
    s_opt = val.max(1).sum()
    r = {"T1_rand": s_rand / (lam * s0) if s0 > 0 else 0.0, "T1_opt": s_opt / (lam * s0) if s0 > 0 else 0.0,
         "T1b": lam / nO, "L": np.log2(lam), "Gamma_opt": np.log2(s_opt / s0) if s0 > 0 else np.nan}
    # T3 adaptive two-stage
    nO2 = rng.integers(1, NMAX + 1)
    P1 = P
    P2 = dirichlet(rng, nT * nO, nO2).reshape(nT, nO, nO2)  # P2[(theta,o1)] over o2
    Pj = (P1[:, :, None] * P2).reshape(nT, nO * nO2)
    r["T3"] = leak(Pj) / (leak(P1) * max(leak(P2[:, o1, :]) for o1 in range(nO)))
    # T4 control converse
    nY = rng.integers(1, NMAX + 1)
    W = dirichlet(rng, nA, nY)
    M = rng.integers(1, nY + 1)
    G = rng.choice(nY, size=M, replace=False)
    bound = W.max(0).sum() / M
    Qg = dirichlet(rng, M, nA)
    succ_r = (Qg * W[:, G].T).sum() / M
    succ_o = W[:, G].max(0).sum() / M
    r["T4_rand"] = succ_r / bound
    r["T4_opt"] = succ_o / bound
    # T5 mixture bound on sequences over X^n (|X^n| <= 12)
    nX = int(rng.integers(2, 4))
    n = int(rng.integers(1, 3 if nX == 3 else 4))
    nseq = nX ** n
    Pth = dirichlet(rng, nT, nseq)
    xi = pi @ Pth
    with np.errstate(divide="ignore", invalid="ignore"):
        rat = np.where(pi[:, None] * Pth > 0, (pi[:, None] * Pth) / xi[None, :], 0)
    r["T5"] = rat.max()  # must be <= 1  (xi >= pi_theta P_theta)
    # T5b converse: deterministic distinct worlds; any predictor q has min_theta q(x_theta) <= 1/M
    Mw = int(min(nT, nseq))
    xs = rng.choice(nseq, size=Mw, replace=False)
    q = dirichlet(rng, 1, nseq)[0]
    r["T5b"] = q[xs].min() * Mw  # must be <= 1
    return r


def run():
    with Pool(16) as p:
        res = p.map(one, range(N), chunksize=500)
    keys = res[0].keys()
    A = {k: np.array([r[k] for r in res], float) for k in keys}
    out = {"n_instances": N, "max_sizes": NMAX, "tol": TOL}
    for k in ["T1_rand", "T1_opt", "T1b", "T3", "T4_rand", "T4_opt", "T5", "T5b"]:
        out[k] = {"max_ratio": float(np.nanmax(A[k])), "violations(>1+tol)": int((A[k] > 1 + TOL).sum())}
    # T1 chain s <= Lambda s0 <= |O| s0 : T1b ratio is Lambda/|O|
    ok = A["L"] > 1e-9
    gl = np.where(ok, A["Gamma_opt"] / np.where(ok, A["L"], 1), np.nan)
    out["Gamma_over_L_optimal_policy"] = {
        "n": int(ok.sum()), "max": float(np.nanmax(gl[ok])), "median": float(np.nanmedian(gl[ok])),
        "frac_ge_0.99": float(np.nanmean(gl[ok] >= 0.99)), "frac_zero(|eta|<1e-9)": float(np.nanmean(np.abs(gl[ok]) < 1e-9)),
        "min_Gamma_opt (must be >= 0 up to roundoff)": float(np.nanmin(A["Gamma_opt"]))}
    # T2 tightness family
    t2 = []
    for k in range(0, 11):
        n = 2 ** k
        pi = np.full(n, 1 / n)
        P = np.eye(n)
        S = np.eye(n)
        Q = np.eye(n)
        s = (pi[:, None] * P @ Q * S).sum()
        s0 = (pi @ S).max()
        lam = leak(P)
        t2.append({"k": k, "s": s, "Lambda": lam, "s0": s0, "Lambda_s0": lam * s0, "Gamma": np.log2(s / s0),
                   "L": np.log2(lam), "equality": bool(abs(s - lam * s0) < 1e-12)})
    out["T2"] = t2
    np.save(os.path.join(OUT, "synth_gamma_over_L.npy"), gl[ok])
    json.dump(out, open(os.path.join(OUT, "synth_checks.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "T2"}, indent=1))
    print("T2 all equality:", all(r["equality"] for r in t2))
    fig, ax = plt.subplots(figsize=(5, 3.4))
    ax.hist(np.clip(gl[ok], -1, 1), bins=100, color="C0")
    ax.axvline(1, color="k", ls="--", lw=1)
    ax.set_xlabel(r"$\eta=\Gamma/L$ (Bayes-optimal policy; clipped at $-1$)")
    ax.set_ylabel("# random environments")
    ax.set_title(f"{ok.sum():,} random environments: max η = {np.nanmax(gl[ok]):.6f}", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "synth_gamma_over_L.pdf"))
    fig.savefig(os.path.join(FIGS, "synth_gamma_over_L.png"), dpi=200)


if __name__ == "__main__":
    run()
