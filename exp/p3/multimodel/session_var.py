#!/usr/bin/env python3
"""Direct estimate of between-session variance for reasoning-only (condition A) play (round-4 R1-M3).

Linear mixed model on per-game control Gamma (and, separately, on the per-game residual):
    y_{g} = config(g) [x set] + board(g) [x set] + u_{session(g)} + e_g,   u ~ N(0, s_sess^2), e ~ N(0, s_e^2)
with configuration and board fixed and crossed, sessions random and nested in configuration (every session id is
used by one configuration only). In each A cell the four sessions of a configuration play disjoint board subsets,
so a session effect is identified as a configuration x board-subset interaction over and above the additive board
and configuration effects; the replicated cells (m6pA1 and m7pA1 on p01-p05, same model, effort and harness) add a
direct same-board replicate.
REML: profile likelihood over lambda = s_sess^2 / s_e^2 (closed-form GLS for beta and s_e^2), maximised on a fine grid
plus bounded refinement. 95% upper confidence limit: one-sided profile-likelihood limit 2*(l_max - l) = 2.706
(chi-bar-square boundary case). Cross-check: F-test of the fixed-effect residuals grouped by session (R1's check).
(statsmodels MixedLM fails with a singular random-effects covariance at these boundary estimates, so it is not used.)

Data: out/ai_games.csv / out/ai_moves.csv (analyze_ai.py --multimodel). Output: out/session_var.json.
Python: $REPO/.venv/bin/python session_var.py
"""
import json, math, os, sys
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import optimize, stats

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
OLD = "opus-5.5 (subagent)"
THINK_NEW = ["haiku-5.5", "sonnet-5.6", "opus-5.6", "opus-5.5-low", "opus-5.5-med", "opus-5.5"]
MERGE = {"opus-5.5": "opus-5.5-med"}     # m6pA1 = same model, effort and harness as config 7


def label(cond):
    if "[" in cond:
        return cond[cond.index("[") + 1:-1]
    return OLD if cond in ("AI-A", "AI-B") else None


def load():
    G = pd.read_csv(OUT / "ai_games.csv")
    M = pd.read_csv(OUT / "ai_moves.csv")
    r = M.groupby(["player", "game"]).agg(h=("is_hit", "sum"), pf=("p_chosen_full", "sum")).reset_index()
    G = G.merge(r, on=["player", "game"], how="left")
    G["resid"] = np.log2(G.h / G.pf)
    G["label"] = G.condition.map(label)
    G["arm"] = G.condition.str[3]
    G["cfg"] = G.label.map(lambda x: MERGE.get(x, x))
    return G


def design(D, joint):
    cols = [np.ones(len(D))]
    if joint:
        cell = D.cfg + "|" + D.set; brd = D.source + "|" + D.set
    else:
        cell = D.cfg; brd = D.source
    for lv in sorted(cell.unique())[1:]:
        cols.append((cell == lv).values.astype(float))
    for lv in sorted(brd.unique())[1:]:
        cols.append((brd == lv).values.astype(float))
    X = np.column_stack(cols)
    sess = sorted(D.player.unique())
    Z = np.column_stack([(D.player == s).values.astype(float) for s in sess])
    return X, Z


def reml_profile(y, X, Z):
    """REML via the error contrasts K'y (K: orthonormal basis of the null space of X'); with M = K'ZZ'K = U diag(mu) U',
    l(lambda) = -1/2 [ sum log(1 + lambda mu) + (n-p) log s2(lambda) ],  s2 = sum (U'K'y)^2 / (1 + lambda mu) / (n-p)."""
    U_, sv, _ = np.linalg.svd(X, full_matrices=True)
    p = int((sv > 1e-9 * sv[0]).sum())
    K = U_[:, p:]
    n = len(y)
    mu, V = np.linalg.eigh(K.T @ Z @ Z.T @ K)
    mu = np.clip(mu, 0, None)
    w = (V.T @ (K.T @ y)) ** 2

    def ll(lam):
        d = 1 + lam * mu
        s2 = float((w / d).sum()) / (n - p)
        return -0.5 * (np.log(d).sum() + (n - p) * math.log(s2)), s2

    grid = np.concatenate([[0.0], np.geomspace(1e-4, 5.0, 120)])
    vals = [ll(l)[0] for l in grid]
    i = int(np.argmax(vals))
    lo, hi = grid[max(0, i - 1)], grid[min(len(grid) - 1, i + 1)]
    if i == 0:
        lam_hat = 0.0
        lmax = vals[0]
        r = optimize.minimize_scalar(lambda l: -ll(l)[0], bounds=(0, grid[1]), method="bounded")
        if -r.fun > lmax:
            lam_hat, lmax = float(r.x), float(-r.fun)
    else:
        r = optimize.minimize_scalar(lambda l: -ll(l)[0], bounds=(lo, hi), method="bounded")
        lam_hat, lmax = float(r.x), float(-r.fun)
    s2_hat = ll(lam_hat)[1]
    # upper limit
    f = lambda l: 2 * (lmax - ll(l)[0]) - 2.706
    up = lam_hat + 1e-6
    while f(up) < 0 and up < 50:
        up = up * 2 + 0.01
    lam_up = optimize.brentq(f, lam_hat + 1e-9, up) if f(up) > 0 else float("inf")
    s2_up = ll(lam_up)[1]
    return {"lambda_hat": lam_hat, "sigma_e": math.sqrt(s2_hat), "sigma_session": math.sqrt(lam_hat * s2_hat),
            "sigma_session_upper95": math.sqrt(lam_up * s2_up), "loglik_reml_max": lmax,
            "lrt_vs_zero": 2 * (lmax - ll(0.0)[0])}


def ftest(y, X, Z):
    """R1's check: residuals of the additive fixed-effect fit, one-way ANOVA by session (session dummies after FE)."""
    n = len(y)
    b0, *_ = np.linalg.lstsq(X, y, rcond=None); r0 = y - X @ b0
    XZ = np.column_stack([X, Z])
    b1, *_ = np.linalg.lstsq(XZ, y, rcond=None); r1 = y - XZ @ b1
    p0 = np.linalg.matrix_rank(X); p1 = np.linalg.matrix_rank(XZ)
    df1, df2 = p1 - p0, n - p1
    F = ((r0 @ r0 - r1 @ r1) / df1) / ((r1 @ r1) / df2)
    return {"F": float(F), "df": [int(df1), int(df2)], "p": float(stats.f.sf(F, df1, df2))}


def main():
    G = load()
    A = G[(G.arm == "A") & G.set.isin(["P", "T"])]
    out = {"model": "per-game y ~ config + board (fixed, crossed) + (1|session); REML; 95% UL = one-sided profile likelihood",
           "fits": {}}
    specs = {
        "thinking_new_P": (A.label.isin(THINK_NEW)) & (A.set == "P"),
        "thinking_new_T": (A.label.isin(THINK_NEW)) & (A.set == "T"),
        "thinking_new_PT": A.label.isin(THINK_NEW),
        "thinking_all_PT": A.label.isin(THINK_NEW + [OLD]),
        "all_PT": A.label.notna(),
    }
    for name, msk in specs.items():
        D = A[msk].reset_index(drop=True)
        joint = D.set.nunique() > 1
        X, Z = design(D, joint)
        out["fits"][name] = {"games": int(len(D)), "sessions": int(D.player.nunique()),
                             "configs": sorted(D.cfg.unique().tolist()), "sets": sorted(D.set.unique().tolist())}
        for yname in ("Gamma", "resid"):
            y = D[yname].values.astype(float)
            d = reml_profile(y, X, Z)
            d["F_test"] = ftest(y, X, Z)
            out["fits"][name][yname] = d
    prim = out["fits"]["thinking_new_PT"]
    out["sigma_A"] = {"source": "thinking_new_PT, per-game Gamma", "est": prim["Gamma"]["sigma_session"],
                      "upper95": prim["Gamma"]["sigma_session_upper95"],
                      "residual_est": prim["resid"]["sigma_session"], "residual_upper95": prim["resid"]["sigma_session_upper95"],
                      "used_in_paper": "upper95 (conservative) for condition-A cells; the B plug-in (0.20, 1 df) only for B cells"}
    json.dump(out, open(OUT / "session_var.json", "w"), indent=1)
    for k, v in out["fits"].items():
        print(k, v["games"], v["sessions"], {y: (round(v[y]["sigma_session"], 4), round(v[y]["sigma_session_upper95"], 4),
                                               round(v[y]["F_test"]["F"], 2)) for y in ("Gamma", "resid")})
    print("sigma_A", out["sigma_A"])


if __name__ == "__main__":
    main()
