#!/usr/bin/env python3
"""Laplace-approximation check of the logistic mixed model of Section 7 (round-2 review, R2-6).

The paper's variance components come from a variational-Bayes fit (statsmodels BinomialBayesMixedGLM), which is
known to understate variance components.  This script fits the same model -- fixed effects for condition, model
and tier, crossed random intercepts for function (40) and session (120) -- by maximum likelihood with the Laplace
approximation to the marginal likelihood (the lme4::glmer default, nAGQ = 1), written out directly because no R
installation is available.  The inner step finds the conditional mode of the 160 random effects by Newton's
method; the outer step maximises the Laplace log-likelihood over the fixed effects and the two log-SDs.

Run from the repository root:  nice -n 19 .venv/bin/python papers/p2a_logic/scripts/p2a_glmm_laplace.py
Output: papers/p2a_logic/results/p2a_glmm_laplace.json
"""
import csv
import os as _os
_os.environ.setdefault("OMP_NUM_THREADS", "1")
_os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import json
import math
import os

import numpy as np
from scipy import optimize

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = lambda *a: os.path.join(ROOT, *a)  # noqa: E731
OUT = P("papers", "p2a_logic", "results", "p2a_glmm_laplace.json")
MODELS = {"1": "haiku-4-5", "2": "haiku-5-5", "3": "sonnet-5-6", "4": "opus-5-6", "5": "opus-5-5"}
TIER = {("logic", "a"): 9, ("logic", "b"): 10, ("noisy", "a"): 24, ("noisy", "b"): 16}

G = []
for fam in ("logic", "noisy"):
    for r in csv.DictReader(open(P("exp", "p2x", "out", "analysis", fam, "ai_per_game.csv"))):
        p = r["player"]
        G.append(dict(task=("p2a" if fam == "logic" else "p2an") + "/" + r["task"], player=p, model=p[1],
                      tier=f"{fam}{TIER[(fam, p[2])]}", B=int(p[3] == "B"), y=int(r["success"] == "True")))
assert len(G) == 800
y = np.array([g["y"] for g in G], float)
mods = sorted({g["model"] for g in G})
tiers = sorted({g["tier"] for g in G})
X = np.column_stack([np.ones(len(G)), [g["B"] for g in G]]
                    + [[float(g["model"] == m) for g in G] for m in mods[1:]]
                    + [[float(g["tier"] == t) for g in G] for t in tiers[1:]])
names = ["Intercept", "B"] + [f"model[{MODELS[m]}]" for m in mods[1:]] + [f"tier[{t}]" for t in tiers[1:]]
tasks = sorted({g["task"] for g in G})
players = sorted({g["player"] for g in G})
ti = np.array([tasks.index(g["task"]) for g in G])
pi = np.array([players.index(g["player"]) for g in G]) + len(tasks)
nT, nP = len(tasks), len(players)
Z = np.zeros((len(G), nT + nP))
Z[np.arange(len(G)), ti] = 1
Z[np.arange(len(G)), pi] = 1
U_CACHE = [np.zeros(nT + nP)]


def laplace_nll(theta):
    beta, lsT, lsP = theta[:X.shape[1]], theta[-2], theta[-1]
    dinv = np.concatenate([np.full(nT, math.exp(-2 * lsT)), np.full(nP, math.exp(-2 * lsP))])
    eta0 = X @ beta
    u = U_CACHE[0].copy()
    for _ in range(50):
        eta = eta0 + Z @ u
        mu = 1 / (1 + np.exp(-eta))
        g = Z.T @ (y - mu) - dinv * u
        H = (Z.T * (mu * (1 - mu))) @ Z + np.diag(dinv)
        step = np.linalg.solve(H, g)
        u += step
        if np.max(np.abs(step)) < 1e-9:
            break
    U_CACHE[0] = u
    eta = eta0 + Z @ u
    mu = 1 / (1 + np.exp(-eta))
    H = (Z.T * (mu * (1 - mu))) @ Z + np.diag(dinv)
    ll = np.sum(y * eta - np.logaddexp(0, eta)) - 0.5 * np.sum(dinv * u * u)
    ll += 0.5 * np.sum(np.log(dinv)) - 0.5 * np.linalg.slogdet(H)[1]
    return -ll


theta0 = np.zeros(X.shape[1] + 2)
theta0[-2:] = math.log(0.8)
res = optimize.minimize(laplace_nll, theta0, method="L-BFGS-B", options=dict(maxiter=2000))
print("L-BFGS-B", res.fun, res.nit, flush=True)
res = optimize.minimize(laplace_nll, res.x, method="Powell", options=dict(maxiter=20000, xtol=1e-6, ftol=1e-10))
print("Powell", res.fun, flush=True)
th = res.x
vT, vP = math.exp(2 * th[-2]), math.exp(2 * th[-1])
lat = math.pi ** 2 / 3
# profile-free Wald SE of the fixed effects from the numerical Hessian of the Laplace NLL
eps = 1e-4
k = len(th)
Hn = np.zeros((k, k))
f0 = laplace_nll(th)
for i in range(k):
    for j in range(i, k):
        ei, ej = np.eye(k)[i] * eps, np.eye(k)[j] * eps
        Hn[i, j] = Hn[j, i] = (laplace_nll(th + ei + ej) - laplace_nll(th + ei - ej)
                               - laplace_nll(th - ei + ej) + laplace_nll(th - ei - ej)) / (4 * eps * eps)
se = np.sqrt(np.clip(np.diag(np.linalg.inv(Hn)), 0, None))
vb = json.load(open(P("papers", "p2a_logic", "results", "p2a_stats.json")))["glmm_variance_components"]
out = dict(method="Laplace ML (nAGQ=1), crossed random intercepts function x session", converged=bool(res.success),
           nll=float(res.fun), fixed={n: dict(est=float(b), se=float(s)) for n, b, s in zip(names, th, se)},
           var_logit=dict(task=vT, session=vP), icc_task=vT / (vT + vP + lat), icc_session=vP / (vT + vP + lat),
           B_logOR=float(th[1]), B_OR=float(math.exp(th[1])),
           B_OR_ci=[float(math.exp(th[1] - 1.96 * se[1])), float(math.exp(th[1] + 1.96 * se[1]))],
           variational_bayes=vb)
json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "fixed"}, indent=1))
