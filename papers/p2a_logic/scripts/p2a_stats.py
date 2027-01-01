#!/usr/bin/env python3
"""P2a statistical analyses (calibration, tie classes, clustering, sensitivity sets).

  * calibration ("agent-own-observation" luck test, M2): observed successes against the plug-in posterior
    probability of each submitted design, per session, per cell, pooled, and clustered by task;
  * tie classes of the prior table around ranks 512 and 1024 (M2a);
  * cluster-aware inference (M3): task-level sign-flip / Wilcoxon tests of A vs B, GEE logistic models with task
    or session clusters, a crossed (task x session) pigeonhole bootstrap of the pooled success rates, and the
    variance components (task, session) of a logistic GLMM;
  * every A-vs-B test under S0 (all games), S2 (system-interpreter players dropped) and the key-exposure
    sensitivity sets E1/E2 from exp/p2x/out/leak_scan.json (M4, M1);
  * the bracket on the attainable success s*_K (M5) and the power of the ceiling test at n=20 (minor 3).

Run from the repository root:  .venv/bin/python papers/p2a_logic/scripts/p2a_stats.py
Output: papers/p2a_logic/results/p2a_stats.json, papers/p2a_logic/tab_sens_rows.tex
"""
import csv
import itertools
import json
import math
import os
import warnings
from collections import defaultdict

import numpy as np
from scipy import stats

warnings.filterwarnings("ignore")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = lambda *a: os.path.join(ROOT, *a)  # noqa: E731
OUT = P("papers", "p2a_logic", "results", "p2a_stats.json")
MODELS = {"1": "haiku-4-5", "2": "haiku-5-5", "3": "sonnet-5-6", "4": "opus-5-6", "5": "opus-5-5"}
TIER = {("logic", "a"): 9, ("logic", "b"): 10, ("noisy", "a"): 24, ("noisy", "b"): 16}
rng = np.random.default_rng(20261231)
D = {}

# ------------------------------------------------------------------ per-game data
G = []
for fam in ("logic", "noisy"):
    for r in csv.DictReader(open(P("exp", "p2x", "out", "analysis", fam, "ai_per_game.csv"))):
        p = r["player"]
        G.append(dict(fam=fam, set=("p2a" if fam == "logic" else "p2an"), player=p, model=MODELS[p[1]], tier=p[2],
                      K=TIER[(fam, p[2])], cond=p[3], task=r["task"], y=int(r["success"] == "True"),
                      pd=float(r["design_post_prob"] or 0.0), pmap=float(r["post_map"] or 0.0)))
D["n_games"] = len(G)
assert len(G) == 800


def pb_sf(ps, k):
    """Poisson-binomial P(X >= k)."""
    d = np.zeros(len(ps) + 1)
    d[0] = 1.0
    for p in ps:
        d[1:] = d[1:] * (1 - p) + d[:-1] * p
        d[0] *= (1 - p)
    return float(d[k:].sum())


def pb_cdf(ps, k):
    return 1.0 - pb_sf(ps, k + 1)


def holm(ps):
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    adj, run = [0.0] * m, 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i]))
        adj[i] = run
    return adj


def signflip(x, n=200000, alt="greater"):
    x = np.asarray(x, float)
    S = x.sum()
    f = rng.choice([-1.0, 1.0], size=(n, len(x)))
    T = (f * x).sum(1)
    if alt == "greater":
        return float((np.sum(T >= S - 1e-12) + 1) / (n + 1))
    return float((np.sum(np.abs(T) >= abs(S) - 1e-12) + 1) / (n + 1))


# ------------------------------------------------------------------ M2: calibration against the agent's own posterior
cal = {"sessions": [], "cells": [], "pooled": [], "task_clustered": []}
by = defaultdict(list)
for g in G:
    by[("sess", g["player"])].append(g)
    by[("cell", g["fam"], g["tier"], g["model"], g["cond"])].append(g)
    by[("pool", g["fam"], g["tier"], g["cond"])].append(g)
for key, gg in sorted(by.items()):
    k = sum(g["y"] for g in gg)
    ps = [g["pd"] for g in gg]
    row = dict(key="/".join(key[1:]), n=len(gg), k=k, E=sum(ps), p_ge=pb_sf(ps, k), p_le=pb_cdf(ps, k))
    if key[0] == "sess":
        g0 = gg[0]
        row.update(fam=g0["fam"], K=g0["K"], model=g0["model"], cond=g0["cond"])
        cal["sessions"].append(row)
    elif key[0] == "cell":
        cal["cells"].append(row)
    else:
        row["note"] = "games on shared tasks are not independent; see task_clustered"
        cal["pooled"].append(row)
sess_p = [r["p_ge"] for r in cal["sessions"]]
for r, a in zip(cal["sessions"], holm(sess_p)):
    r["p_ge_holm_all_sessions"] = a
cell_p = [r["p_ge"] for r in cal["cells"]]
for r, a in zip(cal["cells"], holm(cell_p)):
    r["p_ge_holm_all_cells"] = a
# task-clustered: per (tier, cond), excess per task summed over the 5 players; sign-flip over the 20 tasks
for fam, tier in TIER:
    for cond in ("A", "B", "AB"):
        ex = defaultdict(float)
        for g in G:
            if g["fam"] == fam and g["tier"] == tier and g["cond"] in cond:
                ex[g["task"]] += g["y"] - g["pd"]
        x = np.array([ex[t] for t in sorted(ex)])
        cal["task_clustered"].append(dict(fam=fam, K=TIER[(fam, tier)], cond=cond, n_tasks=len(x),
                                          excess_total=float(x.sum()), p_signflip=signflip(x),
                                          p_t=float(stats.ttest_1samp(x, 0, alternative="greater").pvalue),
                                          p_wilcoxon=float(stats.wilcoxon(x[x != 0], alternative="greater").pvalue)
                                          if np.any(x != 0) else 1.0))
# all 800 games, task-clustered (40 tasks, excess summed over the 20 players of each task)
ex = defaultdict(float)
for g in G:
    ex[(g["set"], g["task"])] += g["y"] - g["pd"]
x = np.array(list(ex.values()))
cal["task_clustered_all"] = dict(n_tasks=len(x), excess_total=float(x.sum()), k=sum(g["y"] for g in G),
                                 E=sum(g["pd"] for g in G), p_signflip=signflip(x),
                                 p_signflip_two_sided=signflip(x, alt="two"))
# session-clustered (each session's excess one unit), per family x condition
cal["session_clustered"] = []
for fam in ("logic", "noisy"):
    for cond in ("A", "B"):
        xs = [r["k"] - r["E"] for r in cal["sessions"] if r["fam"] == fam and r["cond"] == cond]
        cal["session_clustered"].append(dict(fam=fam, cond=cond, n_sessions=len(xs), excess=float(sum(xs)),
                                             p_signflip=signflip(xs)))
# observation luck, independent of the design decision: is the truth the MAP of the player's own observations,
# against the plug-in posterior probability of that MAP (task-clustered)
cal["truth_is_map"] = []
TM = {}
for fam in ("logic", "noisy"):
    for r in csv.DictReader(open(P("exp", "p2x", "out", "analysis", fam, "ai_per_game.csv"))):
        TM[(r["player"], r["task"])] = int(r["truth_is_map"] == "True")
for g in G:
    g["tm"] = TM[(g["player"], g["task"])]
for fam, tier in TIER:
    for cond in ("A", "B", "AB"):
        ex = defaultdict(float)
        kk = ee = 0.0
        for g in G:
            if g["fam"] == fam and g["tier"] == tier and g["cond"] in cond:
                ex[g["task"]] += g["tm"] - g["pmap"]
                kk += g["tm"]
                ee += g["pmap"]
        x = np.array(list(ex.values()))
        cal["truth_is_map"].append(dict(fam=fam, K=TIER[(fam, tier)], cond=cond, truth_is_map=kk, E=ee,
                                        p_signflip=signflip(x)))
gl = [g for g in G if g["player"] == "l3bB1"]
cal["l3bB1_truth_is_map"] = dict(k=sum(g["tm"] for g in gl), E=sum(g["pmap"] for g in gl),
                                 p_ge=pb_sf([g["pmap"] for g in gl], sum(g["tm"] for g in gl)),
                                 design_is_map_and_success_equal=all(g["tm"] == g["y"] for g in gl))
# per set, all players of a task (both tiers, both conditions), task-clustered
cal["task_clustered_by_set"] = {}
for st in ("p2a", "p2an"):
    ex = defaultdict(float)
    for g in G:
        if g["set"] == st:
            ex[g["task"]] += g["y"] - g["pd"]
    x = np.array(list(ex.values()))
    cal["task_clustered_by_set"][st] = dict(excess=float(x.sum()), p_signflip=signflip(x))
hp = [r["p_signflip"] for r in cal["task_clustered"] if r["cond"] in ("A", "B")]
for r, a in zip([r for r in cal["task_clustered"] if r["cond"] in ("A", "B")], holm(hp)):
    r["p_signflip_holm8"] = a
# the reference agent's own calibration on the evaluation sets (realized vs posterior-expected, per task)
cal["reference"] = {}
for st, Ks in (("p2a", ("9", "10")), ("p2an", ("24", "16"))):
    J_ = json.load(open(P("exp", "p2x", "revealed", st, "p2x_reference_per_task.json")))
    for K in Ks:
        v = J_[K]
        x = np.array([v[t]["s"] - v[t]["s_post"] for t in sorted(v)])
        cal["reference"][f"{st}/K{K}"] = dict(s=float(np.sum([v[t]["s"] for t in v])),
                                             E=float(np.sum([v[t]["s_post"] for t in v])),
                                             p_signflip=signflip(x))
D["calibration"] = cal

# successes with small design posterior (tail events), e.g. l3bB1
tails = [dict(player=g["player"], task=g["task"], pd=g["pd"]) for g in G if g["y"] and g["pd"] < 0.15]
D["successes_with_design_post_below_0.15"] = sorted(tails, key=lambda t: t["pd"])

# ------------------------------------------------------------------ M2a: tie classes in the prior table
z = np.load(P("exp", "eng", "logic", "out", "prior_table.npz"))
U, CNT = z["u"], z["c"].astype(np.float64)
N = CNT.sum()
order = np.argsort(-CNT, kind="stable")
Cs = CNT[order]
W = Cs / N
cum = np.cumsum(W)
T = json.load(open(P("exp", "p2x", "revealed", "p2a", "tasks.json")))["tasks"]
rank_of = np.empty(len(U), dtype=np.int64)
rank_of[order] = np.arange(1, len(U) + 1)


def tie_class(L, nsd=2.0):
    """Functions whose counts are within nsd Poisson SDs of the count at rank L (indistinguishable from it)."""
    c0 = Cs[L - 1]
    lo, hi = c0 - nsd * math.sqrt(c0), c0 + nsd * math.sqrt(c0)
    idx = np.where((Cs >= lo) & (Cs <= hi))[0]
    return dict(L=L, count_at_L=float(c0), p_at_L=float(c0 / N), ranks=[int(idx.min()) + 1, int(idx.max()) + 1],
                size=int(len(idx)), sd_counts=float(Cs[idx].std()), poisson_sd=float(math.sqrt(c0)),
                V_lo=float(cum[idx.min() - 1]) if idx.min() > 0 else 0.0, V_hi=float(cum[idx.max()]))


ties = {}
for L in (512, 1024):
    tc = tie_class(L)
    inset = []
    surely = 0
    for tid, t in sorted(T.items()):
        k = int(np.searchsorted(U, np.uint64(int(t["tt"], 16))))
        r = int(rank_of[k]) if k < len(U) and U[k] == np.uint64(int(t["tt"], 16)) else None
        if r is not None and tc["ranks"][0] <= r <= tc["ranks"][1]:
            inset.append((tid, r))
        elif r is not None and r < tc["ranks"][0]:
            surely += 1
    tc["set_tasks_in_tie_class"] = inset
    tc["set_count_surely_inside"] = surely
    # count range: surely-inside plus 0..(tie-class tasks) subject to the class straddling L
    n_slots = L - (tc["ranks"][0] - 1)
    tc["set_count_range"] = [surely + max(0, len(inset) - (tc["size"] - n_slots)), surely + min(len(inset), n_slots)]
    ties[str(L)] = tc
D["tie_classes"] = ties

# ------------------------------------------------------------------ M3/M4: A vs B under clustering and sensitivity sets
S2 = set(json.load(open(P("exp", "p2x", "out", "results_final.json")))["sensitivity"]["S2_excluded"])
LEAK = json.load(open(P("exp", "p2x", "out", "leak_scan.json")))
exp_start = {(x["player"], x["set"], x["task"]) for x in LEAK["games"] if x["exposed_at_start"]}
exp_sub = {(x["player"], x["set"], x["task"]) for x in LEAK["games"] if x["exposed_at_submit"]}
tmp_exp = {}
for h in LEAK["answer_files"]:
    if h["owner_dir"] == "/tmp" and not h["table_dump"]:
        for s_, t_ in h["answers"]:
            tmp_exp[(s_, t_)] = min(tmp_exp.get((s_, t_), 1e18), h["birth"] or h["mtime"])
exp_tmp = {(x["player"], x["set"], x["task"]) for x in LEAK["games"]
           if (x["set"], x["task"]) in tmp_exp and tmp_exp[(x["set"], x["task"])] < x["start"]}
ACCESS_PLAYERS = set(json.load(open(P("exp", "p2x", "out", "leak_classification.json")))["players_with_outside_read"])
SETS = {
    "S0": lambda g: True,
    "S2": lambda g: g["player"] not in S2,
    # E1: drop every game whose answer was on disk (readable by the player) before the player's session started
    "E1": lambda g: (g["player"], g["set"], g["task"]) not in exp_start,
    # E1t: drop every game whose answer was in a /tmp file (the one shared conventional location) before the
    #      player's session started
    "E1t": lambda g: (g["player"], g["set"], g["task"]) not in exp_tmp,
    # E2: drop every game of a player that read any file outside its own scratch dir (transcript or code evidence),
    #     if that game's answer was on disk before its submission
    "E2": lambda g: not (g["player"] in ACCESS_PLAYERS and (g["player"], g["set"], g["task"]) in exp_sub),
    # E3: drop session l3bB1 (largest calibration excess)
    "E3": lambda g: g["player"] != "l3bB1",
}


def mcnemar(a, b):
    x = sum(1 for i, j in zip(a, b) if i and not j)
    y = sum(1 for i, j in zip(a, b) if j and not i)
    return x, y, (float(stats.binomtest(min(x, y), x + y).pvalue) if x + y else 1.0)


def paired(gs, fam, tier, model):
    A = {g["task"]: g["y"] for g in gs if g["fam"] == fam and g["tier"] == tier and g["model"] == model and g["cond"] == "A"}
    B = {g["task"]: g["y"] for g in gs if g["fam"] == fam and g["tier"] == tier and g["model"] == model and g["cond"] == "B"}
    ts = sorted(set(A) & set(B))
    return [A[t] for t in ts], [B[t] for t in ts], ts


sens = {}
for name, keep in SETS.items():
    gs = [g for g in G if keep(g)]
    res = {"n_games": len(gs), "per_tier": {}, "pooled": []}
    for fam, tier in TIER:
        rows = []
        for model in MODELS.values():
            a, b, ts = paired(gs, fam, tier, model)
            x, y, p = mcnemar(a, b)
            rows.append(dict(model=model, n_pairs=len(ts), kA=sum(a), kB=sum(b), onlyA=x, onlyB=y, p=p))
        for r, adj in zip(rows, holm([r["p"] for r in rows])):
            r["p_holm"] = adj
        res["per_tier"][f"{fam}/K{TIER[(fam, tier)]}"] = rows
    rows = []
    for model in MODELS.values():
        # pooled over tiers: McNemar on all pairs (treats the two tiers' uses of a task as independent) and the
        # task-clustered version: per (set, task) the summed difference over its two tiers, sign-flip over tasks
        x = y = 0
        diff = defaultdict(int)
        for fam, tier in TIER:
            a, b, ts = paired(gs, fam, tier, model)
            xx, yy, _ = mcnemar(a, b)
            x += xx
            y += yy
            for t, i, j in zip(ts, a, b):
                diff[(fam, t)] += j - i
        d = np.array(list(diff.values()), float)
        p_mc = float(stats.binomtest(min(x, y), x + y).pvalue) if x + y else 1.0
        p_sf = signflip(d, alt="two") if np.any(d) else 1.0
        p_w = float(stats.wilcoxon(d[d != 0]).pvalue) if np.sum(d != 0) > 0 else 1.0
        rows.append(dict(model=model, onlyA=x, onlyB=y, p_mcnemar=p_mc, n_tasks=len(d), p_task_signflip=p_sf,
                         p_task_wilcoxon=p_w))
    for key in ("p_mcnemar", "p_task_signflip", "p_task_wilcoxon"):
        for r, adj in zip(rows, holm([r[key] for r in rows])):
            r[key + "_holm"] = adj
    res["pooled"] = rows
    res["n_per_tier_sig_holm"] = sum(1 for v in res["per_tier"].values() for r in v if r["p_holm"] < 0.05)
    res["n_models_pooled_sig_mcnemar_holm"] = sum(1 for r in rows if r["p_mcnemar_holm"] < 0.05)
    res["n_models_pooled_sig_task_signflip_holm"] = sum(1 for r in rows if r["p_task_signflip_holm"] < 0.05)
    # ceiling tests K=10 B under this set
    ct = []
    for model in MODELS.values():
        yy = [g["y"] for g in gs if g["fam"] == "logic" and g["tier"] == "b" and g["cond"] == "B" and g["model"] == model]
        if yy:
            ct.append(dict(model=model, k=sum(yy), n=len(yy), p=float(stats.binom.sf(sum(yy) - 1, len(yy), 0.548484))))
    res["ceiling_K10_B"] = ct
    # calibration, pooled K=10 B, task clustered
    ex = defaultdict(float)
    for g in gs:
        if g["fam"] == "logic" and g["tier"] == "b" and g["cond"] == "B":
            ex[g["task"]] += g["y"] - g["pd"]
    xx = np.array(list(ex.values()))
    res["calib_K10_B"] = dict(k=sum(g["y"] for g in gs if g["fam"] == "logic" and g["tier"] == "b" and g["cond"] == "B"),
                              E=sum(g["pd"] for g in gs if g["fam"] == "logic" and g["tier"] == "b" and g["cond"] == "B"),
                              p_task_signflip=signflip(xx) if len(xx) else None)
    cc = {}
    for fam, tier in TIER:
        for cond in ("A", "B"):
            ex = defaultdict(float)
            kk = ee = 0.0
            for g in gs:
                if g["fam"] == fam and g["tier"] == tier and g["cond"] == cond:
                    ex[g["task"]] += g["y"] - g["pd"]
                    kk += g["y"]
                    ee += g["pd"]
            xx = np.array(list(ex.values()))
            cc[f"{fam}/K{TIER[(fam, tier)]}/{cond}"] = dict(k=kk, E=ee, n_tasks=len(xx),
                                                           p_task_signflip=signflip(xx) if len(xx) else None)
    res["calib_task_clustered"] = cc
    sens[name] = res
D["sensitivity_sets"] = {k: {kk: vv for kk, vv in v.items()} for k, v in sens.items()}
D["sensitivity_sets_def"] = {"S0": "all 800 games", "S2": "drop the 15 system-interpreter players (4 in P2a)",
                             "E1": "drop games whose answer was on disk before the player's session started",
                             "E1t": "drop games whose answer was in a /tmp file before the player's session started",
                             "E2": "drop exposed games of players with any read outside their own directory",
                             "E3": "drop session l3bB1"}
D["E_counts"] = {"exposed_tmp_at_start": len(exp_tmp), "exposed_at_start": len(exp_start), "exposed_at_submit": len(exp_sub),
                 "access_players": sorted(ACCESS_PLAYERS)}

# ------------------------------------------------------------------ M3: GEE, crossed bootstrap, variance components
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
import statsmodels.formula.api as smf  # noqa: E402

df = pd.DataFrame(G)
df["task_id"] = df["set"] + "/" + df["task"]
df["tierK"] = df["fam"] + df["K"].astype(str)
df["B"] = (df["cond"] == "B").astype(int)
gee = {}
for clus in ("task_id", "player"):
    m = smf.gee("y ~ B + C(model) + C(tierK)", groups=clus, data=df, family=sm.families.Binomial(),
                cov_struct=sm.cov_struct.Exchangeable()).fit()
    ci = m.conf_int().loc["B"].tolist()
    gee[clus] = dict(OR_B=float(math.exp(m.params["B"])), OR_ci=[math.exp(ci[0]), math.exp(ci[1])],
                     p=float(m.pvalues["B"]), working_corr=float(m.cov_struct.dep_params))
    # per model A vs B interaction
    per = {}
    for model in MODELS.values():
        sub = df[df["model"] == model]
        try:
            mm = smf.gee("y ~ B + C(tierK)", groups=clus, data=sub, family=sm.families.Binomial(),
                         cov_struct=sm.cov_struct.Independence()).fit()
            per[model] = dict(OR=float(math.exp(mm.params["B"])), p=float(mm.pvalues["B"]))
        except Exception as e:  # haiku-4-5: near-zero cells
            per[model] = dict(error=str(e)[:80])
    ps = [per[m_].get("p", 1.0) for m_ in MODELS.values()]
    for m_, a in zip(MODELS.values(), holm(ps)):
        per[m_]["p_holm"] = a
    gee[clus]["per_model"] = per
D["gee"] = gee

# crossed (pigeonhole) bootstrap by task and session for pooled success per condition and the B-A difference
tasks = sorted(df["task_id"].unique())
players = sorted(df["player"].unique())
ti = {t: i for i, t in enumerate(tasks)}
pi = {p: i for i, p in enumerate(players)}
tix = df["task_id"].map(ti).values
pix = df["player"].map(pi).values
y = df["y"].values
isB = df["B"].values == 1
reps = []
for _ in range(4000):
    wt = rng.multinomial(len(tasks), [1 / len(tasks)] * len(tasks))
    wp = rng.multinomial(len(players), [1 / len(players)] * len(players))
    w = wt[tix] * wp[pix]
    sA = (w[~isB] * y[~isB]).sum() / max(w[~isB].sum(), 1)
    sB = (w[isB] * y[isB]).sum() / max(w[isB].sum(), 1)
    reps.append((sA, sB, sB - sA))
reps = np.array(reps)
D["crossed_bootstrap"] = dict(sA=float(y[~isB].mean()), sB=float(y[isB].mean()),
                              ciA=np.percentile(reps[:, 0], [2.5, 97.5]).tolist(),
                              ciB=np.percentile(reps[:, 1], [2.5, 97.5]).tolist(),
                              diff=float(y[isB].mean() - y[~isB].mean()),
                              ci_diff=np.percentile(reps[:, 2], [2.5, 97.5]).tolist(), reps=4000)

# variance components: logistic GLMM with random intercepts for task and session (variational Bayes)
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM  # noqa: E402

glmm = BinomialBayesMixedGLM.from_formula("y ~ B + C(model) + C(tierK)",
                                          {"task": "0 + C(task_id)", "session": "0 + C(player)"}, df).fit_vb()
sd = np.exp(glmm.vcp_mean)
names = glmm.model.vcp_names
vc = {n: float(s ** 2) for n, s in zip(names, sd)}
lat = math.pi ** 2 / 3
D["glmm_variance_components"] = dict(var_logit=vc, icc_task=vc["task"] / (sum(vc.values()) + lat),
                                     icc_session=vc["session"] / (sum(vc.values()) + lat),
                                     B_logOR=float(glmm.fe_mean[list(glmm.model.exog_names).index("B")]),
                                     B_sd=float(glmm.fe_sd[list(glmm.model.exog_names).index("B")]))
# raw intra-session correlation (residual after cell means): one-way ANOVA ICC of success within session, per cell
icc = []
for (fam, tier, model, cond), sub in df.groupby(["fam", "tier", "model", "cond"]):
    gsz = sub.groupby("player")["y"]
    k = gsz.size().mean()
    if sub["y"].var() == 0 or gsz.ngroups < 2:
        continue
    msb = (gsz.size() * (gsz.mean() - sub["y"].mean()) ** 2).sum() / (gsz.ngroups - 1)
    msw = ((sub["y"] - sub.groupby("player")["y"].transform("mean")) ** 2).sum() / (len(sub) - gsz.ngroups)
    icc.append((msb - msw) / (msb + (k - 1) * msw) if (msb + (k - 1) * msw) > 0 else 0.0)
D["anova_icc_session_within_cell"] = dict(mean=float(np.mean(icc)), median=float(np.median(icc)), n_cells=len(icc))

# session heterogeneity examples
D["session_range"] = {r["key"]: (r["k"], r["n"]) for r in cal["sessions"]
                      if r["key"] in ("n2aB1", "n2aB2", "l3bB1", "l3bB2", "l1aB1", "l1aB2")}

# ------------------------------------------------------------------ M5: brackets; minor 3: power
V = {9: 0.347412, 10: 0.548484}
ref_prior = {9: 0.318, 10: 0.489}
D["bracket_s_star"] = {"K9": [ref_prior[9], V[9]], "K10": [ref_prior[10], V[10]]}
pw = {}
for K, v in V.items():
    kc = 0
    while stats.binom.sf(kc - 1, 20, v) > 0.05:
        kc += 1
    pw[f"K{K}"] = dict(k_crit=kc, power_if={f"{s:.2f}": float(stats.binom.sf(kc - 1, 20, s)) for s in (0.45, 0.55, 0.65, 0.75, 0.85)})
p0 = V[9]
pw["n_noninferiority_margin0.05_power0.9_at_s_eq_V"] = math.ceil((stats.norm.ppf(0.95) + stats.norm.ppf(0.9)) ** 2 * p0 * (1 - p0) / 0.05 ** 2)
pw["n_TOST_margin0.05_power0.9_at_s_eq_V"] = math.ceil((stats.norm.ppf(0.95) + stats.norm.ppf(0.95)) ** 2 * p0 * (1 - p0) / 0.05 ** 2)
D["power"] = pw
# Holm over the five K=10 B ceiling tests
pK10 = [float(stats.binom.sf(k - 1, 20, V[10])) for k in (3, 13, 15, 12, 10)]
D["ceiling_K10_B_holm5_min"] = float(min(holm(pK10)))

# minor 1: sonnet B vs set reference at K=10 (realized), and against the set posterior-expected reference
J = json.load(open(P("exp", "p2x", "revealed", "p2a", "p2x_reference_per_task.json")))
sv = {g["task"]: g["y"] for g in G if g["player"].startswith("l3b") and g["cond"] == "B"}
ref = {t: int(J["10"][t]["s"] == 1) for t in J["10"]}
a = sum(1 for t in sv if sv[t] and not ref[t])
b = sum(1 for t in sv if ref[t] and not sv[t])
D["sonnetB_vs_ref_K10"] = dict(onlyAI=a, onlyRef=b, p=float(stats.binomtest(min(a, b), a + b).pvalue))
# every B cell vs the set posterior-expected reference (Poisson-binomial with the reference's per-task s_post)
vs = []
for fam, tier in TIER:
    tag = "p2a" if fam == "logic" else "p2an"
    JJ = json.load(open(P("exp", "p2x", "revealed", tag, "p2x_reference_per_task.json")))[str(TIER[(fam, tier)])]
    sp = [JJ[t]["s_post"] for t in sorted(JJ)]
    for model in MODELS.values():
        for cond in ("A", "B"):
            k = sum(g["y"] for g in G if g["fam"] == fam and g["tier"] == tier and g["model"] == model and g["cond"] == cond)
            vs.append(dict(tier=f"{fam}/K{TIER[(fam, tier)]}", model=model, cond=cond, k=k, ref_post=sum(sp),
                           p_ge=pb_sf(sp, k), p_le=pb_cdf(sp, k)))
D["cells_vs_ref_post"] = vs

json.dump(D, open(OUT, "w"), indent=1, default=float)

# ------------------------------------------------------------------ LaTeX rows for the sensitivity table
lines = []
for model in MODELS.values():
    cells = []
    for name in ("S0", "S2", "E1t", "E3"):
        r = [x for x in sens[name]["pooled"] if x["model"] == model][0]
        f = lambda v: (r"$<10^{-3}$" if v < 1e-3 else "%.2g" % v)  # noqa: E731
        cells.append(r"%d/%d & %s & %s" % (r["onlyA"], r["onlyB"], f(r["p_mcnemar_holm"]), f(r["p_task_signflip_holm"])))
    lines.append(model + " & " + " & ".join(cells) + r"\\")
open(P("papers", "p2a_logic", "tab_sens_rows.tex"), "w").write("\n".join(lines) + "\n")

# ------------------------------------------------------------------ print the headline numbers
show = {k: D[k] for k in ("tie_classes", "crossed_bootstrap", "gee", "glmm_variance_components",
                          "anova_icc_session_within_cell", "session_range", "power", "ceiling_K10_B_holm5_min",
                          "sonnetB_vs_ref_K10", "E_counts")}
print(json.dumps(show, indent=1, default=float))
for r in cal["cells"]:
    if r["p_ge"] < 0.1 or r["p_le"] < 0.1:
        print("CELL", r)
for r in cal["sessions"]:
    if r["p_ge"] < 0.05 or r["p_le"] < 0.05:
        print("SESS", r)
for r in cal["pooled"]:
    print("POOL", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k != "note"})
for r in cal["task_clustered"]:
    print("TASKCL", r)
print("ALL", cal["task_clustered_all"], cal["session_clustered"])
print("TIM", [(r["fam"], r["K"], r["cond"], r["truth_is_map"], round(r["E"], 1), round(r["p_signflip"], 4)) for r in cal["truth_is_map"]], cal["l3bB1_truth_is_map"])
print("BYSET", cal["task_clustered_by_set"], "REF", cal["reference"])
print("HOLM8", [(r["fam"], r["K"], r["cond"], round(r["p_signflip_holm8"], 3)) for r in cal["task_clustered"] if "p_signflip_holm8" in r])
for name in SETS:
    print("CALIB", name, {k: (round(v["k"]), round(v["E"], 1), v["p_task_signflip"] and round(v["p_task_signflip"], 3)) for k, v in sens[name]["calib_task_clustered"].items()})
for name in SETS:
    s = sens[name]
    print(name, s["n_games"], "per-tier sig", s["n_per_tier_sig_holm"], "pooled sig mcn", s["n_models_pooled_sig_mcnemar_holm"],
          "pooled sig task", s["n_models_pooled_sig_task_signflip_holm"])
    for r in s["pooled"]:
        print("   ", r)
    print("    ceilK10B", s["ceiling_K10_B"], s["calib_K10_B"])
    print("    noisyK24", s["per_tier"]["noisy/K24"])
for r in vs:
    if r["p_ge"] < 0.05 or r["p_le"] < 0.05:
        print("VSREF", r)
