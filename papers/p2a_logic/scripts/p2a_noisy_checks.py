#!/usr/bin/env python3
"""Checks on the noisy-set calibration excess (Section 9 of the paper).  Read-only: uses the revealed set, the
referee log, the noise model of the referee and the prior table; no referee contact.

  (a) noise model: realised flips given the revealed truths, flips on repeated rows, uniqueness of the query number
      n per (player, task), per-game dispersion of the flip count against the binomial;
  (b) recomputation of every noisy game's plug-in posterior (MAP probability, design probability) and the maximal
      difference from exp/p2x/out/analysis/noisy/ai_per_game.csv;
  (c) set typicality: prior mid-percentile of each task's truth (prior mass above it plus half its tie class;
      Uniform(0,1) for prior draws), for both sets, with a normal-approximation and a KS test;
  (d) conditional-on-truth redraw: each game keeps its queried rows (and repeat counts) and its noise is redrawn
      from the referee's model given the true function (NSIM draws per game); expected 'truth is MAP' counts;
  (e) dependence-robust nulls for the calibration tests: parametric nulls from each game's own posterior with games
      independent, or comonotone within a task (worst case), and the size of the task-level sign-flip test at 0.05
      under both nulls.

Adapted from the round-2 referee's scratch code.  Run from the repository root:
    nice -n 19 .venv/bin/python papers/p2a_logic/scripts/p2a_noisy_checks.py [NSIM=100]
Output: papers/p2a_logic/results/p2a_noisy_checks.json
"""
import csv
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np
from scipy import stats

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = lambda *a: os.path.join(ROOT, *a)  # noqa: E731
OUT = P("papers", "p2a_logic", "results", "p2a_noisy_checks.json")
NSIM = int(sys.argv[1]) if len(sys.argv) > 1 else 100
EPS = 0.1
L9 = math.log((1 - EPS) / EPS)
rng = np.random.default_rng(20261231)

z = np.load(P("exp", "eng", "logic", "out", "prior_table.npz"))
U, C = z["u"], z["c"].astype(np.float64)
W = C / C.sum()
LW = np.log(W)
order = np.argsort(-W, kind="stable")
rank_of = np.empty(len(U), np.int64)
rank_of[order] = np.arange(len(U))
out = {"nsim": NSIM, "eps": EPS}


def idx_of(tt):
    k = np.searchsorted(U, np.uint64(tt))
    return int(k) if k < len(U) and U[k] == tt else None


def prior_pct(tt):
    k = idx_of(tt)
    w = W[k]
    above = W[W > w].sum()
    tie = W[W == w].sum()
    return dict(rank=int(rank_of[k]) + 1, count=int(C[k]), mass_above=float(above), mid_pct=float(above + tie / 2))


# ---------------------------------------------------------------- (c) set typicality
for st in ("p2a", "p2an"):
    T = json.load(open(P("exp", "p2x", "revealed", st, "tasks.json")))["tasks"]
    pp = {t: prior_pct(int(v["tt"], 16)) for t, v in T.items()}
    x = np.array([v["mid_pct"] for v in pp.values()])
    zstat = (x.mean() - 0.5) / math.sqrt(1 / 12 / len(x))
    out[f"typicality_{st}"] = dict(per_task=pp, mean=float(x.mean()), n_below_0_21=int((x < 0.21).sum()),
                                   z=float(zstat), p_normal_lower=float(stats.norm.cdf(zstat)),
                                   p_ks=float(stats.kstest(x, "uniform").pvalue))

# ---------------------------------------------------------------- noisy games from the referee log
T = {t: int(v["tt"], 16) for t, v in json.load(open(P("exp", "p2x", "revealed", "p2an", "tasks.json")))["tasks"].items()}
G = defaultdict(lambda: {"q": [], "sub": None})
for line in open(P("exp", "p2x", "revealed", "p2an", "referee_log.jsonl")):
    r = json.loads(line)
    if r["player"].startswith("test"):
        continue
    g = G[(r["player"], r["task"])]
    if r["type"] == "query":
        g["q"].append((r["row"], r["y"], r.get("repeat"), r["n"], r.get("eps")))
    elif r["type"] == "submit" and r.get("valid") and g["sub"] is None:
        g["sub"] = r

# (a) noise model
fl = nq = fl_rep = n_rep = dup_n = 0
eps_set, per_game = set(), []
for (p, t), g in G.items():
    f = T[t]
    ns = [q[3] for q in g["q"]]
    dup_n += len(ns) - len(set(ns))
    k = 0
    for row, y, rep, n, e in g["q"]:
        eps_set.add(e)
        x = int(((f >> row) & 1) != y)
        fl += x
        nq += 1
        k += x
        if rep:
            fl_rep += x
            n_rep += 1
    per_game.append((k, len(g["q"])))
ks = np.array([k for k, n in per_game])
nn = np.array([n for k, n in per_game])
out["noise"] = dict(n_queries=nq, flips=fl, rate=fl / nq, repeats=n_rep, repeat_flips=fl_rep,
                    repeat_rate=fl_rep / max(n_rep, 1), dup_query_numbers=dup_n, eps_values=sorted(map(str, eps_set)),
                    per_game_dispersion=float(((ks - nn * EPS) ** 2).sum() / (nn * EPS * (1 - EPS)).sum()))
print("noise", out["noise"], flush=True)

# (b) + (d)
csvrows = {(r["player"], r["task"]): r for r in csv.DictReader(open(P("exp", "p2x", "out", "analysis", "noisy",
                                                                       "ai_per_game.csv")))}
games = []
for (p, t), g in sorted(G.items()):
    f = T[t]
    kf = idx_of(f)
    rows = sorted({q[0] for q in g["q"]})
    if not rows:
        continue
    n1 = np.array([sum(1 for q in g["q"] if q[0] == r and q[1] == 1) for r in rows], float)
    n0 = np.array([sum(1 for q in g["q"] if q[0] == r and q[1] == 0) for r in rows], float)
    B = ((U[:, None] >> np.array(rows, dtype=np.uint64)[None, :]) & np.uint64(1)).astype(np.float32)
    s = LW + L9 * (B @ (n1 - n0).astype(np.float32))
    w = np.exp(s - s.max())
    w /= w.sum()
    j = int(np.argmax(s))
    d = int(g["sub"]["design_tt"], 16) if g["sub"] else None
    kd = idx_of(d) if d is not None else None
    cr = csvrows.get((p, t))
    rec = dict(player=p, task=t, cond=p[3], tier=p[2], nq=len(g["q"]), pmap=float(w[j]), ptruth=float(w[kf]),
               truth_is_map=bool(int(U[j]) == f), pdesign=float(w[kd]) if kd is not None else 0.0,
               success=bool(g["sub"] and g["sub"]["success"]),
               csv_pmap=float(cr["post_map"]) if cr else None, csv_pd=float(cr["design_post_prob"]) if cr else None)
    fb = np.array([(f >> r) & 1 for r in rows])
    cnt = (n1 + n0).astype(int)
    hits = 0
    for b0 in range(0, NSIM, 50):
        m = min(50, NSIM - b0)
        flips = rng.binomial(cnt[:, None], EPS, size=(len(rows), m))
        ones = np.where(fb[:, None] == 1, cnt[:, None] - flips, flips)
        zeros = cnt[:, None] - ones
        S = LW[:, None] + L9 * (B @ (ones - zeros).astype(np.float32))
        hits += int((np.argmax(S, axis=0) == kf).sum())
    rec["redraw_truth_is_map"] = hits / NSIM
    games.append(rec)
    print(p, t, round(rec["pmap"], 3), rec["truth_is_map"], rec["redraw_truth_is_map"], flush=True)
out["n_games"] = len(games)
out["max_abs_diff_pmap_csv"] = max(abs(g["pmap"] - g["csv_pmap"]) for g in games if g["csv_pmap"] is not None)
out["max_abs_diff_pdesign_csv"] = max(abs(g["pdesign"] - g["csv_pd"]) for g in games if g["csv_pd"] is not None)

# (e) dependence-robust nulls
rng2 = np.random.default_rng(1)


def signflip(x, n=20000):
    x = np.asarray(x)
    f = rng2.choice([-1.0, 1.0], size=(n, len(x)))
    return float((np.sum((f * x).sum(1) >= x.sum() - 1e-12) + 1) / (n + 1))


def analyse(gs, pkey, ykey):
    bt = defaultdict(list)
    for g in gs:
        bt[g["task"]].append(g)
    Pp = [np.array([g[pkey] for g in bt[t]]) for t in sorted(bt)]
    Y = [np.array([float(g[ykey]) for g in bt[t]]) for t in sorted(bt)]
    dd = np.array([(y - q).sum() for q, y in zip(Pp, Y)])
    res = dict(k=float(sum(y.sum() for y in Y)), E=float(sum(q.sum() for q in Pp)), p_signflip=signflip(dd))
    NS = 20000
    for mode in ("indep", "comon"):
        cols = []
        for q in Pp:
            u = rng2.random((NS, len(q))) if mode == "indep" else np.repeat(rng2.random((NS, 1)), len(q), 1)
            cols.append(((u < q).astype(float) - q).sum(1))
        Dm = np.stack(cols, 1)
        res[f"p_param_{mode}"] = float((np.sum(Dm.sum(1) >= dd.sum() - 1e-12) + 1) / (NS + 1))
        res[f"signflip_size_{mode}"] = sum(signflip(Dm[i], 2000) < 0.05 for i in range(400)) / 400
    if ykey == "truth_is_map":
        res["E_redraw_given_truth"] = float(sum(g["redraw_truth_is_map"] for g in gs))
    return res


nulls = {}
for tier, K in (("a", 24), ("b", 16)):
    for cond in ("A", "B", "AB"):
        gs = [g for g in games if g["tier"] == tier and (cond == "AB" or g["cond"] == cond)]
        nulls[f"K{K}_{cond}_truth_is_map"] = analyse(gs, "pmap", "truth_is_map")
        nulls[f"K{K}_{cond}_success"] = analyse(gs, "pdesign", "success")
        print(K, cond, nulls[f"K{K}_{cond}_truth_is_map"], nulls[f"K{K}_{cond}_success"], flush=True)
out["nulls"] = nulls
sizes = [v[k] for v in nulls.values() for k in ("signflip_size_indep", "signflip_size_comon")]
out["signflip_size_range"] = [min(sizes), max(sizes)]
# headline groups (truth-is-MAP K=24, K=16 pooled over conditions; K=16 A success)
hl = [nulls["K24_AB_truth_is_map"], nulls["K16_AB_truth_is_map"], nulls["K16_A_success"]]
out["headline_p_comon_range"] = [min(h["p_param_comon"] for h in hl), max(h["p_param_comon"] for h in hl)]
out["headline_p_indep_range"] = [min(h["p_param_indep"] for h in hl), max(h["p_param_indep"] for h in hl)]
out["games"] = games
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(out, open(OUT, "w"), indent=1)
print("wrote", OUT)
