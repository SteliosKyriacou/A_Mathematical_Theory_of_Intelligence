"""Aggregate the prediction tests -> RESULTS.md, results.json, fig_diminishing.pdf, fig_separation.pdf.
Reads out/{logic,airfoil,airfoil_ai,control,fluids}.json, the existing control/fluids reference ladders
(control/out/ref_runs.jsonl, fluids/out/ladder.json) and the pilot summaries.  python report.py
"""
import json
import math
import os
from collections import defaultdict

import numpy as np

import core

HERE = os.path.dirname(os.path.abspath(__file__))
ENG = os.path.dirname(HERE)
OUT = os.path.join(HERE, "out")
TOL = 1e-6


def jl(name):
    p = os.path.join(OUT, name)
    return json.load(open(p)) if os.path.exists(p) else None


def Vget(V, L):
    """V at L from computed points (exact where computed; otherwise the concave piecewise-linear interpolation,
    a lower bound, flagged by returning exact=False)."""
    xs = np.array(sorted(float(k) for k in V))
    ys = np.array([V[k] for k in sorted(V, key=float)])
    if L >= xs[-1]:
        return float(ys[-1]), L == xs[-1]
    i = np.searchsorted(xs, L)
    if abs(xs[i] - L) < 1e-9:
        return float(ys[i]), True
    return float(np.interp(L, xs, ys)), False


def gam(s, s0):
    return math.log2(s / s0) if s > 0 else float("-inf")


def boot_diff(a, b, n=4000, seed=1):
    d = np.asarray(a) - np.asarray(b)
    rng = np.random.default_rng(seed)
    bs = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(n)])
    return float(d.mean()), (float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975)))


def paired_world_ci(sa, sb, z=1.96):
    """Paired CI over worlds for the difference of two fixed policies (per-world success indicators)."""
    d = sa.astype(float) - sb.astype(float)
    m = d.mean()
    se = d.std(ddof=1) / math.sqrt(len(d))
    return float(m), (float(m - z * se), float(m + z * se))


def unhex(hs, N):
    return np.unpackbits(np.frombuffer(bytes.fromhex(hs), np.uint8), count=N).astype(bool)


def dr_rows(name, s0, s_full, Ks, curves, nodes, V, rbits, sci=None):
    """Diminishing-returns diagnostics for one family. curves: policy -> s_K list; nodes: policy -> node counts."""
    rows = []
    for pol, s in curves.items():
        for K in Ks:
            if K >= len(s):
                continue
            r = rbits(K)
            L_nom = 2.0 ** r
            ceil = min(1.0, L_nom * s0)
            Vn, Vn_exact = Vget(V, min(L_nom, 1e300))
            row = {"family": name, "policy": pol, "K": K, "s": s[K], "r_nominal": r, "ceiling": ceil,
                   "V_nominal": Vn, "Gamma": gam(s[K], s0)}
            if nodes and pol in nodes:
                Lr = float(nodes[pol][K])
                VL, ex = Vget(V, Lr)
                row.update(log2_L_realized=math.log2(Lr), V_realized=VL, V_realized_exact=ex,
                           bound_ok=bool(s[K] <= VL + TOL) if ex else None,
                           eff_vs_V_realized=s[K] / VL if VL > 0 else None)
            row["bits_lost_vs_ceiling"] = math.log2(ceil / s[K]) if s[K] > 0 else None
            row["bits_lost_vs_V"] = math.log2(Vn / s[K]) if s[K] > 0 else None
            row["bound_nominal_ok"] = bool(s[K] <= Vn + TOL)
            if sci and pol in sci and K < len(sci[pol]):
                row["s_ci95"] = sci[pol][K]
            rows.append(row)
    return rows


def shape_checks(s, Lr, s0):
    """(a) one more bit at most doubles: s_{K+1}/s_K <= L_{K+1}/L_K; (b) concavity of s in L (slopes nonincreasing),
    (c) s/L nonincreasing. Returns counts of violations and the largest relative violation."""
    out = {"double_viol": 0, "double_worst": 0.0, "concave_viol": 0, "concave_worst": 0.0, "ratio_viol": 0}
    slopes = []
    for k in range(len(s) - 1):
        if Lr[k + 1] <= Lr[k]:
            continue
        g = (s[k + 1] / s[k]) / (Lr[k + 1] / Lr[k])
        if g > 1 + 1e-9:
            out["double_viol"] += 1
            out["double_worst"] = max(out["double_worst"], g - 1)
        if s[k + 1] / Lr[k + 1] > s[k] / Lr[k] * (1 + 1e-9):
            out["ratio_viol"] += 1
        slopes.append((s[k + 1] - s[k]) / (Lr[k + 1] - Lr[k]))
    for a, b in zip(slopes, slopes[1:]):
        if b > a * (1 + 1e-9) + 1e-15:
            out["concave_viol"] += 1
            out["concave_worst"] = max(out["concave_worst"], (b - a) / max(abs(a), 1e-15))
    return out


def fit_eta(Ks, s, rb, s0, s_full):
    """Least-squares (log scale) fit of s_K = min(s_full, 2^(eta r_K) s0), K >= 1."""
    best = None
    for eta in np.linspace(0.001, 1.2, 2400):
        pred = [min(s_full, 2 ** (eta * rb(K)) * s0) for K in Ks]
        e = sum((math.log(max(x, 1e-12)) - math.log(p)) ** 2 for x, p in zip([s[K] for K in Ks], pred))
        if best is None or e < best[1]:
            best = (float(eta), e)
    return {"eta": best[0], "rmse_log": math.sqrt(best[1] / len(Ks))}


# ============================================================================ families
def logic(res):
    d = jl("logic.json")
    if d is None:
        return
    s0 = d["s0"]
    V = d["V"]
    K = d["KMAX"]
    Ks = list(range(K + 1))
    R = np.array(d["random_runs"])
    rnd = R.mean(0)
    se = R.std(0, ddof=1) / math.sqrt(len(R))
    curves = {"info": d["info"]["s"], "goal": d["goal"]["s"], "goalp": d["goalp"]["s"], "random": rnd.tolist()}
    goalV = [s0] + [d["goalV"][str(k)]["s"] if str(k) in d["goalV"] else None for k in range(1, K + 1)]
    goalV[1] = d["opt"]["1"]
    curves["goalV"] = goalV
    nodes = {"info": d["info"]["nodes"], "goal": d["goal"]["nodes"], "goalp": d["goalp"]["nodes"],
             "random": np.round(np.mean(d["random_cells"], 0)).astype(int).tolist(),
             "goalV": [1] + [d["goalV"][str(k)]["nodes"] if str(k) in d["goalV"] else 2 ** k for k in range(1, K + 1)]}
    sci = {"random": [(float(a - 1.96 * b), float(a + 1.96 * b)) for a, b in zip(rnd, se)]}
    rb = lambda k: float(k)  # noqa: E731
    dr = dr_rows("logic", s0, 1.0, Ks, curves, nodes, V, rb, sci)
    shapes = {p: shape_checks(curves[p], nodes[p], s0) for p in ("info", "goal", "goalV")}
    Vcurve = [Vget(V, 2.0 ** k)[0] for k in Ks]
    shapes["V"] = shape_checks(Vcurve, [2.0 ** k for k in Ks], s0)
    # AI
    ai = defaultdict(list)
    for g in d["ai"]:
        ai[g["cond"]].append(g)
    aisum = {}
    for c, gs in sorted(ai.items()):
        Kc = min(len(g["post_map"]) for g in gs)
        post = np.array([g["post_map"][:Kc] for g in gs])
        plan = np.array([g["plan_value"][:Kc] for g in gs])
        aisum[c] = {"n_games": len(gs), "K": Kc - 1,
                    "post_mean": post.mean(0).tolist(),
                    "post_ci": [core.boot_ci(post[:, k]) for k in range(Kc)],
                    "plan_mean": plan.mean(0).tolist(),
                    "plan_ci": [core.boot_ci(plan[:, k]) for k in range(Kc)],
                    "success": sum(bool(g["success"]) for g in gs), "rows_first": [g["rows"][:4] for g in gs[:3]]}
        aisum[c]["post_bound_ok"] = [bool(lo <= Vcurve[k] + TOL) for k, (lo, hi) in enumerate(aisum[c]["post_ci"])]
        refs = jl("ai_refs.json")
        if refs:
            for pol in ("info", "goal"):
                ref = np.array([refs["logic"][g["task"]][pol][:Kc] for g in gs])
                dif = post - ref
                prior_k = np.array(curves[pol][:Kc])
                cv = dif.mean(0) + prior_k
                cis = [core.boot_ci(dif[:, k]) for k in range(Kc)]
                aisum[c]["cv_" + pol] = cv.tolist()
                aisum[c]["cv_" + pol + "_ci"] = [(a + prior_k[k], b + prior_k[k]) for k, (a, b) in enumerate(cis)]
                aisum[c]["ref_" + pol + "_tasks"] = ref.mean(0).tolist()
                aisum[c]["minus_" + pol + "_paired"] = dif.mean(0).tolist()
                aisum[c]["minus_" + pol + "_paired_ci"] = cis
            aisum[c]["cv_bound_ok"] = [bool(aisum[c]["cv_info_ci"][k][0] <= Vcurve[k] + TOL) for k in range(Kc)]
            aisum[c]["goalV16_tasks"] = float(np.mean([refs["logic"][g["task"]]["goalV"][-1] for g in gs]))
        aisum[c]["plan_bound_ok"] = [bool(aisum[c]["plan_mean"][k] <= Vcurve[k] + TOL) for k in range(Kc)]
    # separation
    sep = []
    for k in range(1, K + 1):
        row = {"K": k, "info": curves["info"][k], "goal": curves["goal"][k], "goalp": curves["goalp"][k],
               "goalV": curves["goalV"][k], "random": float(rnd[k]), "random_ci": sci["random"][k],
               "opt": d["opt"].get(str(k)), "V": Vcurve[k], "ceiling": min(1.0, 2 ** k * s0)}
        for g in ("goal", "goalp", "goalV"):
            if row[g] is not None:
                row[g + "_minus_info"] = row[g] - row["info"]
                row[g + "_gain_bits"] = math.log2(row[g] / row["info"])
        row["info_strictly_worse_than_goalV"] = bool(row["goalV"] is not None and
                                                     row["goalV"] > row["info"] * (1 + 1e-9))
        row["info_strictly_worse_than_goal"] = bool(row["goal"] > row["info"] * (1 + 1e-9))
        row["info_strictly_worse_than_opt"] = bool(row["opt"] is not None and row["opt"] > row["info"] * (1 + 1e-9))
        row["info_vs_random_diff"] = row["info"] - row["random"]
        sep.append(row)
    res["logic"] = {"s0": s0, "s_full": 1.0, "n_table": d["n_table"], "Ks": Ks, "curves": curves, "nodes": nodes,
                    "random_ci": sci["random"], "V_2K": Vcurve, "ceiling": [min(1.0, 2 ** k * s0) for k in Ks],
                    "dr": dr, "shape": shapes, "fit": {p: fit_eta(Ks[1:], curves[p], rb, s0, 1.0)
                                                         for p in ("info", "goal")},
                    "ai": aisum, "sep": sep, "rbits_per_K": 1.0}


def airfoil(res):
    d = jl("airfoil.json")
    if d is None:
        return
    K = d["KMAX"]
    Ks = list(range(K + 1))
    lo = math.log2(62)
    out = {}
    for prior in ("uniform", "conditioned"):
        recs = sorted([r for r in d["records"] if r["prior"] == prior], key=lambda r: r["task"])
        if not recs:
            continue
        nT = len(recs)
        s0 = float(np.mean([r["s0"] for r in recs]))
        sf = float(np.mean([r["s_full"] for r in recs]))
        pols = ("info", "goal", "goalp")
        cur = {p: np.array([r[p] for r in recs]) for p in pols}
        rnd = np.array([np.mean(r["random_runs"], 0) for r in recs])
        cur["random"] = rnd
        opt1 = np.array([r["opt1"] for r in recs])
        opt2 = np.array([r["opt2"] for r in recs])
        # per-task bound checks (realized leaves) and V at nominal budgets
        viol, checks, effs = 0, 0, defaultdict(list)
        Vnom = np.zeros((nT, K + 1))
        Vreal = {p: np.zeros((nT, K + 1)) for p in pols}
        for i, r in enumerate(recs):
            for k in Ks:
                Vnom[i, k] = Vget(r["V"], 62.0 ** k)[0]
                for p in pols:
                    v, ex = Vget(r["V"], float(r[p + "_nodes"][k]))
                    Vreal[p][i, k] = v
                    if ex:
                        checks += 1
                        viol += int(r[p][k] > v + TOL)
            for p in pols:
                effs[p].append([r[p][k] / Vreal[p][i, k] for k in Ks])
        mean = {p: cur[p].mean(0).tolist() for p in cur}
        ci = {p: [core.boot_ci(cur[p][:, k]) for k in Ks] for p in cur}
        sep = []
        for k in range(1, K + 1):
            row = {"K": k}
            for p in cur:
                row[p] = float(cur[p][:, k].mean())
            row["random_ci_tasks"] = ci["random"][k]
            row["random_mc_se"] = float(np.mean([np.std(np.array(r["random_runs"])[:, k], ddof=1) /
                                                  math.sqrt(len(r["random_runs"])) for r in recs]))
            if k == 1:
                row["opt"] = float(opt1.mean())
            if k == 2:
                row["opt"] = float(opt2.mean())
            for g in ("goal", "goalp"):
                m, c = boot_diff(cur[g][:, k], cur["info"][:, k])
                row[g + "_minus_info"] = m
                row[g + "_minus_info_ci"] = c
                row[g + "_better_tasks"] = int((cur[g][:, k] > cur["info"][:, k] + 1e-9).sum())
                row[g + "_worse_tasks"] = int((cur[g][:, k] < cur["info"][:, k] - 1e-9).sum())
            if "opt" in row:
                o = opt1 if k == 1 else opt2
                m, c = boot_diff(o, cur["info"][:, k])
                row["opt_minus_info"], row["opt_minus_info_ci"] = m, c
                row["opt_better_tasks"] = int((o > cur["info"][:, k] + 1e-9).sum())
            m, c = boot_diff(cur["info"][:, k], cur["random"][:, k])
            row["info_minus_random"], row["info_minus_random_ci"] = m, c
            row["info_strictly_worse_than_goal"] = bool(row["goal_minus_info_ci"][0] > 0)
            row["V_nominal"] = float(Vnom[:, k].mean())
            sep.append(row)
        rb = lambda k: k * lo  # noqa: E731
        Vfam = Vnom.mean(0).tolist()
        dr = []
        for p in pols + ("random",):
            for k in Ks:
                s = float(cur[p][:, k].mean())
                dr.append({"family": "airfoil", "prior": prior, "policy": p, "K": k, "s": s, "s_ci95": ci[p][k],
                           "r_nominal": rb(k), "ceiling": min(1.0, 62 ** k * s0), "V_nominal": Vfam[k],
                           "bits_lost_vs_V": math.log2(Vfam[k] / s) if s > 0 else None,
                           "log2_L_realized": float(np.mean([math.log2(r[p + "_nodes"][k]) for r in recs]))
                           if p != "random" else float(np.mean([math.log2(np.mean(np.array(r["random_cells"])[:, k]))
                                                                for r in recs])),
                           "V_realized": float(Vreal[p][:, k].mean()) if p != "random" else None,
                           "eff_vs_V_realized": float(np.mean(np.array(effs[p])[:, k])) if p != "random" else None})
        # shape on the family-mean curve vs mean realized leaves
        shapes = {}
        for p in pols:
            Lr = [float(np.mean([r[p + "_nodes"][k] for r in recs])) for k in Ks]
            shapes[p] = shape_checks(mean[p], Lr, s0)
        # V shape per task (concavity sanity of the LP values) and corner test
        corner = []
        for r in recs:
            xs = sorted(float(x) for x in r["V"])
            ys = [r["V"][k] for k in sorted(r["V"], key=float)]
            env = core.least_concave_majorant(xs, ys)
            corner.append({"task": r["task"], "concave_dev": float(np.max(np.array(env) - np.array(ys))),
                           "V62": Vget(r["V"], 62.0)[0], "s_full": r["s_full"], "s0": r["s0"],
                           "Lstar": max([x for x, y in zip(xs, ys) if y >= x * r["s0"] * (1 - 1e-5)])})
        out[prior] = {"n_tasks": nT, "s0": s0, "s_full": sf, "Ks": Ks, "mean": mean, "ci": ci,
                      "opt1": float(opt1.mean()), "opt2": float(opt2.mean()), "V_nominal": Vfam,
                      "bound_checks": checks, "bound_violations": viol, "sep": sep, "dr": dr, "shape": shapes,
                      "V_tasks": corner, "fit": {p: fit_eta(Ks[1:], mean[p], rb, s0, sf) for p in ("info", "goal")},
                      "realized_log2L": {p: [float(np.mean([math.log2(r[p + "_nodes"][k]) for r in recs]))
                                             for k in Ks] for p in pols},
                      "V_realized_mean": {p: Vreal[p].mean(0).tolist() for p in pols}}
    a = jl("airfoil_ai.json")
    if a:
        ai = defaultdict(list)
        for g in a["games"]:
            ai[g["cond"]].append(g)
        aisum = {}
        for c, gs in sorted(ai.items()):
            Km = max(len(g["post"]) for g in gs)
            # pad with the last value (a player who stopped early keeps its posterior)
            post = np.array([g["post"] + [g["post"][-1]] * (Km - len(g["post"])) for g in gs])
            plan = np.array([g["plan_value"] + [g["plan_value"][-1]] * (Km - len(g["plan_value"])) for g in gs])
            aisum[c] = {"n_games": len(gs), "post_mean": post.mean(0).tolist(),
                        "post_ci": [core.boot_ci(post[:, k]) for k in range(Km)],
                        "plan_mean": plan.mean(0).tolist(), "plan_ci": [core.boot_ci(plan[:, k]) for k in range(Km)],
                        "success": sum(bool(g["success"]) for g in gs),
                        "mean_queries": float(np.mean([g["n_queries"] for g in gs]))}
        refs = jl("ai_refs.json")
        if refs and "uniform" in out:
            recs = {r["task"]: r for r in d["records"] if r["prior"] == "uniform"}
            for c, gs in sorted(ai.items()):
                Km = 7
                post = np.array([(g["post"] + [g["post"][-1]] * Km)[:Km] for g in gs])
                for pol in ("info", "goal"):
                    ref = np.array([refs["airfoil"][g["task"]][pol][:Km] for g in gs])
                    pri = np.array([recs[g["task"]][pol][:Km] for g in gs])
                    dif = post - ref
                    cis = [core.boot_ci(dif[:, k] + pri[:, k]) for k in range(Km)]
                    aisum[c]["cv_" + pol] = (dif + pri).mean(0).tolist()
                    aisum[c]["cv_" + pol + "_ci"] = cis
                    aisum[c]["minus_" + pol + "_paired"] = dif.mean(0).tolist()
                    aisum[c]["minus_" + pol + "_paired_ci"] = [core.boot_ci(dif[:, k]) for k in range(Km)]
        out["ai"] = aisum
    res["airfoil"] = out


def finite(res, fam):
    d = jl(fam + ".json")
    if d is None:
        return
    N = d["N"]
    s0, sf = d["s0"], d["s_full"]
    K = len(d["info"]) - 1
    Ks = list(range(K + 1))
    R = np.array(d["random_runs"])
    rnd = R.mean(0)
    se = R.std(0, ddof=1) / math.sqrt(len(R))
    pols = ("info", "goal", "goalp")
    curves = {p: d[p] for p in pols}
    curves["random"] = rnd.tolist()
    nodes = {p: d[p + "_nodes"] for p in pols}
    nodes["random"] = np.round(np.mean(d["random_cells"], 0)).astype(int).tolist()
    succ = {p: np.array([unhex(h, N) for h in d[p + "_succ"]]) for p in pols}
    sci = {p: [core.wilson(int(succ[p][k].sum()), N) for k in Ks] for p in pols}
    sci["random"] = [(float(a - 1.96 * b), float(a + 1.96 * b)) for a, b in zip(rnd, se)]
    logO = 4.0 if fam == "fluids" else math.log2(83 * 36)
    rb = lambda k: k * logO  # noqa: E731
    dr = dr_rows(fam, s0, sf, Ks, curves, nodes, d["V"], rb, sci)
    sep = []
    for k in range(1, K + 1):
        row = {"K": k, "mean_leaf_size_info": N / nodes["info"][k]}
        for p in curves:
            row[p] = float(curves[p][k])
        row["random_ci"] = sci["random"][k]
        for g in ("goal", "goalp"):
            m, c = paired_world_ci(succ[g][k], succ["info"][k])
            row[g + "_minus_info"], row[g + "_minus_info_ci"] = m, c
        if k == 1:
            row["opt"] = d["opt1"]
        if k == 2:
            row["opt"] = d["opt2"]
            row["opt_exact"] = d["opt2_exact"]
        row["info_minus_random"] = row["info"] - row["random"]
        row["info_strictly_worse_than_goal"] = bool(row["goal_minus_info_ci"][0] > 0)
        row["reliable"] = bool(row["mean_leaf_size_info"] >= 20)
        sep.append(row)
    ai = defaultdict(list)
    for g in d["ai"]:
        ai[g["cond"]].append(g)
    aisum = {}
    for c, gs in sorted(ai.items()):
        Km = max(len(g["plan_value"]) for g in gs)
        plan = np.array([g["plan_value"] + [g["plan_value"][-1]] * (Km - len(g["plan_value"])) for g in gs])
        aisum[c] = {"n_games": len(gs), "plan_mean": plan.mean(0).tolist(),
                    "plan_ci": [core.boot_ci(plan[:, k]) for k in range(Km)],
                    "success": sum(bool(g["success"]) for g in gs if g["success"] is not None),
                    "mean_queries": float(np.mean([len(g["exps"]) for g in gs]))}
    shapes = {p: shape_checks(curves[p], nodes[p], s0) for p in pols}
    res[fam] = {"N": N, "s0": s0, "s_full": sf, "Ks": Ks, "curves": curves, "nodes": nodes, "ci": sci,
                "V": d["V"], "opt1": d["opt1"], "opt2": d["opt2"], "opt2_exact": d["opt2_exact"], "dr": dr,
                "sep": sep, "ai": aisum, "shape": shapes, "rbits_per_K": logO}


def control_mc(res):
    d = jl("control_mc.json")
    if d is None:
        return
    K = d["KMAX"]
    by = defaultdict(dict)
    for r in d["runs"]:
        by[r["kind"]][r["i"]] = r
    ids = sorted(set.intersection(*[set(v) for v in by.values()]))
    n = len(ids)
    S = {k: np.array([by[k][i]["s"] for i in ids], float) for k in by}
    Pp = {k: np.array([by[k][i]["p_post"] for i in ids], float) for k in by}
    ess = {k: np.median([by[k][i]["ess"] for i in ids], 0).tolist() for k in by}
    s0c = json.load(open(os.path.join(ENG, "control", "out", "s0.json")))["s0"]
    out = {"n_truth": n, "pool": d["POOL"], "sigma_cells": d["SIG"], "Ks": list(range(K + 1)), "s0_family": s0c}
    out["s"] = {k: S[k].mean(0).tolist() for k in S}
    out["s_ci"] = {k: [core.wilson(int(S[k][:, j].sum()), n) for j in range(K + 1)] for k in S}
    out["p_post"] = {k: Pp[k].mean(0).tolist() for k in Pp}
    out["p_post_ci"] = {k: [core.boot_ci(Pp[k][:, j]) for j in range(K + 1)] for k in Pp}
    out["ess_median"] = ess
    sep = []
    qs = d.get("queries") or [{"type": "freq"}] * 49 + [{"type": "step"}] * 37   # pool layout of run_control_mc
    for j in range(1, K + 1):
        row = {"K": j}
        for k in S:
            row[k] = float(S[k][:, j].mean())
            row[k + "_post"] = float(Pp[k][:, j].mean())
        for a, b in (("goal", "info"), ("info", "random"), ("goal", "random")):
            m, c = boot_diff(S[a][:, j], S[b][:, j])
            row[f"{a}_minus_{b}"], row[f"{a}_minus_{b}_ci"] = m, c
            m, c = boot_diff(Pp[a][:, j], Pp[b][:, j])
            row[f"{a}_minus_{b}_post"], row[f"{a}_minus_{b}_post_ci"] = m, c
        row["info_strictly_worse_than_goal"] = bool(row["goal_minus_info_ci"][0] > 0)
        row["info_strictly_worse_than_goal_post"] = bool(row["goal_minus_info_post_ci"][0] > 0)
        sep.append(row)
    out["sep"] = sep
    # nominal bits of the experiments actually used (freq: log2(83*36), step: log2 243)
    lf, ls = math.log2(83 * 36), math.log2(243)
    if qs:
        rbits = {}
        for k in by:
            rb = np.zeros(K + 1)
            for i in ids:
                qq = by[k][i]["queries"]
                for j in range(1, K + 1):
                    rb[j] += sum(lf if qs[q]["type"] == "freq" else ls for q in qq[:j]) / n
            rbits[k] = rb.tolist()
        out["r_nominal"] = rbits
    res["control_mc"] = out


def continuous_refs(res):
    """Existing reference ladders on the real (non-surrogate) families: control (continuous prior, particle
    agents; calibration plants) and hydraulics (all 163,800 worlds, exact posterior designs)."""
    by = defaultdict(list)
    for line in open(os.path.join(ENG, "control", "out", "ref_runs.jsonl")):
        r = json.loads(line)
        if r["set"] == "calib":
            by[(r["agent"], r["K"])].append(r)
    ctrl = {}
    for a in ("greedy_post", "random_post", "sweep_post"):
        rows = []
        for K in range(0, 11):
            v = by.get((a, K)) or (by.get(("blind", 0)) if K == 0 else None)
            if v:
                v = sorted(v, key=lambda r: r["instance"])[:30]
                k = sum(bool(r["success"]) for r in v)
                rows.append({"K": K, "s": k / len(v), "n": len(v), "ci": core.wilson(k, len(v))})
        ctrl[a] = rows
    s0c = json.load(open(os.path.join(ENG, "control", "out", "s0.json")))["s0"]
    lad = json.load(open(os.path.join(ENG, "fluids", "out", "ladder.json")))
    fl = []
    for e in lad["sets"]["official"]:
        k = int(round(e["s"] * e["n"]))
        fl.append({"K": e["K"], "s": e["s"], "n": e["n"], "ci": core.wilson(k, e["n"]), "median_C": e.get("median_C"),
                   "s_post_exact_mean": e.get("s_post_exact_mean")})
    res["continuous"] = {"control": {"s0": s0c, "ladders": ctrl}, "fluids": {"s0": lad["s0"], "info_greedy": fl}}


# ============================================================================ figures
def figures(res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 7.5})
    # ---------------- diminishing returns
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.2))
    col = {"info": "tab:green", "goal": "tab:blue", "goalV": "tab:purple", "random": "0.5", "A": "tab:red",
           "B": "tab:orange"}
    if "logic" in res:
        L = res["logic"]
        ax = axes[0]
        Ks = np.array(L["Ks"])
        ax.plot(Ks, L["ceiling"], "k--", lw=1, label=r"$\min(1,2^r s_0)$")
        ax.plot(Ks, L["V_2K"], "k-", lw=1.5, label=r"$V(2^r)$ (LP)")
        ax.plot(Ks, L["curves"]["info"], "o-", ms=2.5, color=col["info"], label="info-max")
        gv = [x for x in L["curves"]["goalV"]]
        ax.plot(Ks, gv, "^-", ms=2.5, color=col["goalV"], label="goal-directed")
        ax.plot(Ks, L["curves"]["random"], "s-", ms=2, color=col["random"], label="random")
        for c in ("A", "B"):
            if c in L["ai"]:
                a = L["ai"][c]
                y = a.get("cv_info", a["post_mean"])
                yc = a.get("cv_info_ci", a["post_ci"])
                kk = np.arange(len(y))
                ax.fill_between(kk, np.maximum([x[0] for x in yc], 1e-4), [x[1] for x in yc], color=col[c], alpha=0.15)
                ax.plot(kk, y, "-", color=col[c], lw=1, label=f"AI agents, cond. {c}")
        ax.set_yscale("log")
        ax.set_xlabel("r = K (bits)")
        ax.set_ylabel("success")
        ax.set_title("logic (exact, tabulated prior)")
        ax.legend(fontsize=6, loc="lower right")
    if "airfoil" in res and "uniform" in res["airfoil"]:
        A = res["airfoil"]["uniform"]
        ax = axes[1]
        Ks = np.array(A["Ks"])
        r = Ks * math.log2(62)
        ax.plot(r, [min(1, 62 ** k * A["s0"]) for k in Ks], "k--", lw=1)
        ax.plot(r, A["V_nominal"], "k-", lw=1.5)
        for p, m in (("info", "o-"), ("goal", "^-"), ("random", "s-")):
            ax.plot(r, A["mean"][p], m, ms=2.5, color=col["goalV" if p == "goal" else p])
        ax.axhline(A["s_full"], color="0.7", lw=0.8, ls=":")
        ai = res["airfoil"].get("ai", {})
        for c in ("A", "B"):
            if c in ai:
                y = ai[c].get("cv_info", ai[c]["post_mean"])
                kk = np.arange(len(y))
                ax.plot(kk * math.log2(62), y, "-", color=col[c], lw=1)
        ax.set_xlabel(r"r = K log$_2$62 (bits)")
        ax.set_title("airfoil (exact, 20 tasks, mean)")
        ax.set_yscale("log")
    if "control_mc" in res:
        C = res["control_mc"]
        ax = axes[3]
        Ks = np.array(C["Ks"])
        ax.axhline(1.0, color="k", ls="--", lw=1)
        for p, m in (("info", "o-"), ("goal", "^-"), ("random", "s-")):
            y = np.array(C["s"][p])
            lo = np.array([c[0] for c in C["s_ci"][p]])
            hi = np.array([c[1] for c in C["s_ci"][p]])
            ax.errorbar(Ks + {"info": -0.08, "goal": 0.0, "random": 0.08}[p], y, yerr=[y - lo, hi - y], fmt=m, ms=2.5,
                        capsize=1.5, color=col["goalV" if p == "goal" else p])
        cr = res["continuous"]["control"]["ladders"]
        for a, c in (("greedy_post", col["info"]), ("random_post", col["random"])):
            ax.plot([r["K"] for r in cr[a]], [r["s"] for r in cr[a]], ":", color=c, lw=1)
        ax.set_xlabel("K (r = 7.9-11.5 bits per experiment)")
        ax.set_title("control (held-out MC; dotted: P2 refs)")
        ax.set_ylim(0.005, 1.1)
        ax.set_yscale("log")
    for j, fam in ((2, "fluids"),):
        if fam not in res:
            continue
        F = res[fam]
        ax = axes[j]
        Ks = np.array(F["Ks"])
        lr = {p: np.log2(np.maximum(F["nodes"][p], 1)) for p in ("info", "goal", "random")}
        xs = sorted(float(x) for x in F["V"])
        ax.plot(np.log2(xs), [F["V"][str(x)] if str(x) in F["V"] else F["V"][repr(x)] for x in xs], "k-", lw=1.5)
        ax.plot(np.log2(xs), [min(1, x * F["s0"]) for x in xs], "k--", lw=1)
        for p, m in (("info", "o-"), ("goal", "^-"), ("random", "s-")):
            ax.plot(lr[p], F["curves"][p], m, ms=2.5, color=col["goalV" if p == "goal" else p])
        for c in ("A", "B"):
            if c in F["ai"]:
                g = [x for x in jl(fam + ".json")["ai"] if x["cond"] == c]
                Km = max(len(x["plan_cells"]) for x in g)
                cells = np.array([(x["plan_cells"] + [x["plan_cells"][-1]] * Km)[:Km] for x in g], float)
                ax.plot(np.log2(cells).mean(0), F["ai"][c]["plan_mean"][:Km], "-", color=col[c], lw=1)
        ax.set_xlabel(r"log$_2$ realized outcomes $\Lambda_K$ (bits)")
        ax.set_title(f"{'hydraulics' if fam == 'fluids' else 'control'} (surrogate, N={F['N']})")
        ax.set_yscale("log")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "fig_diminishing.pdf"))
    plt.close(fig)
    # ---------------- separation
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.0))
    if "logic" in res:
        ax = axes[0]
        sp = res["logic"]["sep"]
        k = [r["K"] for r in sp]
        info = np.array([r["info"] for r in sp])
        for key, m, c, lab in (("goalV", "^-", col["goalV"], "goal-directed (V lookahead)"),
                               ("goal", "v-", col["goal"], "goal-directed (myopic)"),
                               ("random", "s-", col["random"], "random")):
            y = np.array([r[key] if r[key] is not None else np.nan for r in sp])
            ax.plot(k, np.log2(y / info), m, ms=2.5, color=c, label=lab)
        ko = [r["K"] for r in sp if r["opt"] is not None]
        ax.plot(ko, [math.log2(r["opt"] / r["info"]) for r in sp if r["opt"] is not None], "k*", ms=5, label="optimum")
        ax.axhline(0, color="tab:green", lw=1, label="info-max")
        ax.set_xlabel("K")
        ax.set_ylabel(r"log$_2$(s / s$_{info}$)")
        ax.set_title("logic")
        ax.legend(fontsize=6)
    if "airfoil" in res and "uniform" in res["airfoil"]:
        ax = axes[1]
        sp = res["airfoil"]["uniform"]["sep"]
        k = np.array([r["K"] for r in sp])
        for key, m, c in (("goal", "^-", col["goalV"]), ("goalp", "v-", col["goal"])):
            y = np.array([r[key + "_minus_info"] for r in sp])
            lo = np.array([r[key + "_minus_info_ci"][0] for r in sp])
            hi = np.array([r[key + "_minus_info_ci"][1] for r in sp])
            ax.errorbar(k, y, yerr=[y - lo, hi - y], fmt=m, ms=3, color=c, capsize=2)
        y = np.array([-r["info_minus_random"] for r in sp])
        ax.plot(k, y, "s-", color=col["random"], ms=2.5)
        ko = [r["K"] for r in sp if "opt" in r]
        ax.plot(ko, [r["opt_minus_info"] for r in sp if "opt" in r], "k*", ms=5)
        ax.axhline(0, color="tab:green", lw=1)
        ax.set_xlabel("K")
        ax.set_ylabel(r"s - s$_{info}$")
        ax.set_title("airfoil (20 tasks; 95% task-bootstrap CI)")
        from matplotlib.lines import Line2D
        ax.legend([Line2D([], [], color=col["goalV"], marker="^"), Line2D([], [], color=col["goal"], marker="v"),
                   Line2D([], [], color=col["random"], marker="s"), Line2D([], [], color="k", marker="*", ls=""),
                   Line2D([], [], color="tab:green")],
                  ["goal-directed", "goal-directed (pure ties)", "random", "exact optimum", "info-max"], fontsize=6)
    if "control_mc" in res:
        ax = axes[3]
        sp = res["control_mc"]["sep"]
        k = np.array([r["K"] for r in sp])
        for key, m, c, dx in (("goal_minus_info", "^-", col["goalV"], 0.0), ("info_minus_random", "s-", col["random"], 0.1)):
            y = np.array([r[key] for r in sp]) * (1 if key.startswith("goal") else -1)
            lo = np.array([r[key + "_ci"][0] for r in sp])
            hi = np.array([r[key + "_ci"][1] for r in sp])
            if not key.startswith("goal"):
                lo, hi = -hi, -lo
            ax.errorbar(k + dx, y, yerr=[y - lo, hi - y], fmt=m, ms=3, color=c, capsize=2)
        ax.axhline(0, color="tab:green", lw=1)
        ax.set_xlabel("K")
        ax.set_title("control (held-out MC; paired 95% CI)")
    for j, fam in ((2, "fluids"),):
        if fam not in res:
            continue
        ax = axes[j]
        sp = res[fam]["sep"]
        k = np.array([r["K"] for r in sp])
        for key, m, c in (("goal", "^-", col["goalV"]), ("goalp", "v-", col["goal"])):
            y = np.array([r[key + "_minus_info"] for r in sp])
            lo = np.array([r[key + "_minus_info_ci"][0] for r in sp])
            hi = np.array([r[key + "_minus_info_ci"][1] for r in sp])
            ax.errorbar(k, y, yerr=[y - lo, hi - y], fmt=m, ms=3, color=c, capsize=2)
        ax.plot(k, [-r["info_minus_random"] for r in sp], "s-", color=col["random"], ms=2.5)
        ko = [r["K"] for r in sp if "opt" in r]
        ax.plot(ko, [r["opt"] - r["info"] for r in sp if "opt" in r], "k*", ms=5)
        ax.axhline(0, color="tab:green", lw=1)
        unrel = [r["K"] for r in sp if not r["reliable"]]
        if unrel:
            ax.axvspan(min(unrel) - 0.5, max(unrel) + 0.5, color="0.9", zorder=0)
        ax.set_xlabel("K")
        ax.set_title(f"{'hydraulics' if fam == 'fluids' else 'control'} (surrogate; paired 95% CI)")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "fig_separation.pdf"))
    plt.close(fig)


def f3(x):
    return "–" if x is None else (f"{x:.4f}" if abs(x) < 0.01 and x != 0 else f"{x:.3f}")


def ci(c):
    if max(abs(c[0]), abs(c[1])) < 0.01:
        return f"[{c[0]:.4f}, {c[1]:.4f}]"
    return f"[{c[0]:.3f}, {c[1]:.3f}]"


def tables(res):
    L = []
    if "logic" in res:
        g = res["logic"]
        L.append("### Logic (exact over the tabulated prior; s0 = %.5f; %d functions)\n" % (g["s0"], g["n_table"]))
        L.append("| K | ceiling min(1,2^K s0) | V(2^K) (LP) | info-max | goal (myopic) | goal (V-lookahead) | random [95% CI] | optimum | log2(goalV/info) |")
        L.append("|---|---|---|---|---|---|---|---|---|")
        for r in g["sep"]:
            L.append(f"| {r['K']} | {f3(r['ceiling'])} | {f3(r['V'])} | {f3(r['info'])} | {f3(r['goal'])} | "
                     f"{f3(r['goalV'])} | {f3(r['random'])} {ci(r['random_ci'])} | {f3(r['opt'])} | "
                     f"{r.get('goalV_gain_bits', float('nan')):+.3f} |")
        L.append("")
        for c, a in g["ai"].items():
            L.append(f"AI condition {c} ({a['n_games']} games, {a['success']} realized successes): truncated-posterior "
                     "success after k queries: " + ", ".join(f"k={k}: {a['post_mean'][k]:.3f} {ci(a['post_ci'][k])}"
                                                             for k in (2, 4, 6, 8, 10, 12, 14, 16)
                                                             if k < len(a['post_mean'])))
            L.append("")
    if "airfoil" in res:
        for prior in ("uniform", "conditioned"):
            if prior not in res["airfoil"]:
                continue
            A = res["airfoil"][prior]
            L.append(f"### Airfoil, {prior} prior (exact per task, mean of {A['n_tasks']} tasks; s0 = {A['s0']:.3f}, "
                     f"s_full = {A['s_full']:.3f}; bound checks s_K <= V(Lambda_K): {A['bound_violations']} "
                     f"violations of {A['bound_checks']})\n")
            L.append("| K | V(62^K) | info-max | goal | goal (pure) | random [task CI] | optimum | goal-info [95% CI] (tasks +/-) | info-random [95% CI] |")
            L.append("|---|---|---|---|---|---|---|---|---|")
            for r in A["sep"]:
                L.append(f"| {r['K']} | {f3(r['V_nominal'])} | {f3(r['info'])} | {f3(r['goal'])} | {f3(r['goalp'])} | "
                         f"{f3(r['random'])} {ci(r['random_ci_tasks'])} | {f3(r.get('opt'))} | "
                         f"{r['goal_minus_info']:+.3f} {ci(r['goal_minus_info_ci'])} ({r['goal_better_tasks']}/"
                         f"{r['goal_worse_tasks']}) | {r['info_minus_random']:+.3f} {ci(r['info_minus_random_ci'])} |")
            L.append("")
        if "ai" in res["airfoil"]:
            for c, a in res["airfoil"]["ai"].items():
                L.append(f"Airfoil AI condition {c} ({a['n_games']} games, {a['success']} successes, mean "
                         f"{a['mean_queries']:.1f} queries): truncated-posterior success " +
                         ", ".join(f"k={k}: {a['post_mean'][k]:.3f} {ci(a['post_ci'][k])}"
                                   for k in range(len(a['post_mean']))))
                L.append("")
    for fam in ("fluids",):
        if fam not in res:
            continue
        F = res[fam]
        L.append(f"### Hydraulics surrogate (exact over N = {F['N']} feasibility-conditioned worlds; s0 = {F['s0']:.3f})\n")
        L.append("| K | mean leaf size (info) | info-max [Wilson] | goal | goal (pure) | random [MC CI] | optimum | goal-info [paired 95% CI] |")
        L.append("|---|---|---|---|---|---|---|---|")
        for r in F["sep"]:
            L.append(f"| {r['K']} | {r['mean_leaf_size_info']:.0f} | {f3(r['info'])} {ci(F['ci']['info'][r['K']])} | "
                     f"{f3(r['goal'])} | {f3(r['goalp'])} | {f3(r['random'])} {ci(r['random_ci'])} | "
                     f"{f3(r.get('opt'))}{'' if r.get('opt_exact', True) else ' (lower bd)'} | "
                     f"{r['goal_minus_info']:+.3f} {ci(r['goal_minus_info_ci'])} |")
        L.append("")
        L.append("V(L) on the surrogate: " + ", ".join(f"V({float(k):g}) = {v:.3f}" for k, v in
                                                     sorted(F["V"].items(), key=lambda x: float(x[0]))))
        L.append("")
    if "control_mc" in res:
        C = res["control_mc"]
        L.append(f"### Control, held-out Monte Carlo ({C['n_truth']} true plants, pool {C['pool']}, kernel "
                 f"{C['sigma_cells']} cells)\n")
        L.append("| K | info-max s [Wilson] | goal s | random s | goal-info [95% CI] | info-random [95% CI] | posterior-expected: info / goal / random | goal-info (post.) [95% CI] |")
        L.append("|---|---|---|---|---|---|---|---|")
        for r in C["sep"]:
            k = r["K"]
            L.append(f"| {k} | {f3(r['info'])} {ci(C['s_ci']['info'][k])} | {f3(r['goal'])} | {f3(r['random'])} | "
                     f"{r['goal_minus_info']:+.3f} {ci(r['goal_minus_info_ci'])} | {r['info_minus_random']:+.3f} "
                     f"{ci(r['info_minus_random_ci'])} | {r['info_post']:.3f} / {r['goal_post']:.3f} / "
                     f"{r['random_post']:.3f} | {r['goal_minus_info_post']:+.3f} {ci(r['goal_minus_info_post_ci'])} |")
        L.append("")
    if "control" in res:
        F = res["control"]
        L.append(f"Control in-sample surrogate (N = {F['N']} plants): info = goal = goal(pure) at every K "
                 f"(s_1 = {F['curves']['info'][1]:.3f}, s_2 = {F['curves']['info'][2]:.3f}); mean leaf size after one "
                 f"experiment {F['N'] / F['nodes']['info'][1]:.1f} plants, i.e. the surrogate is identification-"
                 "saturated and not used for the separation test.")
        L.append("")
    return "\n".join(L)


def main():
    res = {}
    logic(res)
    airfoil(res)
    for fam in ("fluids", "control"):
        finite(res, fam)
    control_mc(res)
    continuous_refs(res)
    res["lp_check_maxdiff"] = core.check_lp(trials=100)
    bc = {}
    for fam in ("logic", "fluids", "control"):
        if fam in res:
            rows = [r for r in res[fam]["dr"] if r.get("bound_ok") is not None]
            bc[fam] = {"checks": len(rows), "violations": sum(not r["bound_ok"] for r in rows),
                       "nominal_violations": sum(not r["bound_nominal_ok"] for r in res[fam]["dr"])}
    if "airfoil" in res:
        for pr in ("uniform", "conditioned"):
            bc["airfoil_" + pr] = {"checks": res["airfoil"][pr]["bound_checks"],
                                   "violations": res["airfoil"][pr]["bound_violations"]}
    res["bound_checks"] = bc
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    open(os.path.join(OUT, "tables.md"), "w").write(tables(res))
    figures(res)
    print("written results.json and figures; families:", [k for k in res if k not in ("lp_check_maxdiff",)])


if __name__ == "__main__":
    main()
