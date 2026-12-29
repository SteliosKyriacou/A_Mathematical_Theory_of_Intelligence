#!/usr/bin/env python3
"""P4 analysis: effort sweep (Battleship set T, logic p4e) and airfoil simulator-budget conditions (fresh set p4a).

  .venv/bin/python exp/p4/analyze_p4.py [--procs 6] [--skip-bs]

Inputs : exp/p4/sessions.jsonl (driver records incl. Hermes token/cost records of state.db), the referee logs
         (Battleship: exp/p3/battleship/data/ai_games.jsonl via exp/p3/battleship/analyze_ai.py, exact posterior;
         logic p4e: exp/eng/logic/secrets/private/p4e/referee_log.jsonl + out/prior_table.npz;
         airfoil p4a: exp/eng/airfoil_sim/secrets/private/p4a/referee_log.jsonl), reference curves
         (out/airfoil_p4a_refs.json from fresh_refs.py; exp/eng/airfoil_sim/out/references.json; logic
         out/calibration.json; P3 Battleship reference Gamma*).
Outputs: exp/p4/out/results.json, exp/p4/out/fig_effort.pdf, exp/p4/out/fig_airfoil.pdf (+ .png)
Players analysed: x<k>tA<j> (k = 1..5 for effort low..max), x<k>lA<j>, y<cond><N>s<j>; test_* excluded.
"""
import argparse
import collections
import json
import math
import os
import re
import sys

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "out")
EFF = ["low", "medium", "high", "xhigh", "max"]
ECODE = {str(i + 1): e for i, e in enumerate(EFF)}
LOGIC_LOG = os.path.join(REPO, "exp/eng/logic/secrets/private/p4e/referee_log.jsonl")
if not os.path.exists(LOGIC_LOG):          # revealed copy (round-1 revision): exp/p4/revealed/
    LOGIC_LOG = os.path.join(HERE, "revealed/logic_p4e/referee_log.jsonl")
LOGIC_TABLE = os.path.join(REPO, "exp/eng/logic/out/prior_table.npz")
LOGIC_S0 = json.load(open(os.path.join(REPO, "exp/eng/logic/out/s0.json")))["s0"]
LOGIC_CAL = json.load(open(os.path.join(REPO, "exp/eng/logic/out/calibration.json")))
AF_LOG = os.path.join(REPO, "exp/eng/airfoil_sim/secrets/private/p4a/referee_log.jsonl")
if not os.path.exists(AF_LOG):
    AF_LOG = os.path.join(HERE, "revealed/airfoil_p4a/referee_log.jsonl")
AF_REFS_SET = json.load(open(os.path.join(OUT, "airfoil_p4a_refs.json")))["summary"]
AF_REFS_PRIOR = json.load(open(os.path.join(REPO, "exp/eng/airfoil_sim/out/references.json")))
S0_TAT_PRIOR = AF_REFS_PRIOR["prior"]["tat_rank"]["s"][0]          # 0.035 on 400 prior tasks
S0_FIXED = AF_REFS_PRIOR["s0_fixed"]["held_out"]                     # 0.008
B = 10000


# ------------------------------------------------------------------ helpers
def cp(k, n, a=0.05):
    lo = stats.beta.ppf(a / 2, k, n - k + 1) if k > 0 else 0.0
    hi = stats.beta.ppf(1 - a / 2, k + 1, n - k) if k < n else 1.0
    return float(lo), float(hi)


def cp_lower_one_sided(k, n, a=0.05):
    return float(stats.beta.ppf(a, k, n - k + 1)) if k > 0 else 0.0


def l2(x):
    return math.log2(x) if x and x > 0 else None


def rnd(x, d=3):
    if isinstance(x, dict):
        return {k: rnd(v, d) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rnd(v, d) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), d)
    if isinstance(x, np.integer):
        return int(x)
    return x


def boot_ci(vals, f=np.mean, seed=0):
    v = np.asarray(vals, float)
    rng = np.random.default_rng(seed)
    bs = f(v[rng.integers(len(v), size=(B, len(v)))], axis=1)
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


# ------------------------------------------------------------------ sessions / tokens
def sessions():
    R = [json.loads(l) for l in open(os.path.join(HERE, "sessions.jsonl"))]
    R = [r for r in R if not r["player"].startswith("test")]
    by = collections.defaultdict(list)
    for r in R:
        by[r["player"]].append(r)
    out = {}
    for p, rs in by.items():
        h = [r.get("hermes", {}) for r in rs]
        out[p] = {"family": rs[0]["family"], "effort": rs[0]["effort"], "cond": rs[0]["cond"], "N": rs[0].get("N"),
                  "games": rs[0]["games"], "attempts": len(rs), "complete": rs[-1]["complete"],
                  "wall_s": sum(r["wall_s"] for r in rs),
                  "output_tokens": sum(x.get("output_tokens") or 0 for x in h),
                  "input_tokens": sum(x.get("input_tokens") or 0 for x in h),
                  "cache_read_tokens": sum(x.get("cache_read_tokens") or 0 for x in h),
                  "cache_write_tokens": sum(x.get("cache_write_tokens") or 0 for x in h),
                  "api_calls": sum(x.get("api_call_count") or 0 for x in h),
                  "cost_usd": sum(x.get("estimated_cost_usd") or 0 for x in h),
                  "visible_thinking_chars": sum(x.get("visible_thinking_chars") or 0 for x in h),
                  "status": [r["status"] for r in rs], "session_ids": [r.get("session_id") for r in rs]}
    return out


def cost_block(S, players):
    ps = [S[p] for p in players if p in S]
    ng = sum(len(p["games"]) for p in ps)
    if not ps:
        return None
    tot = {k: sum(p[k] for p in ps) for k in ("output_tokens", "cost_usd", "wall_s", "api_calls", "cache_read_tokens",
                                              "visible_thinking_chars")}
    return {"sessions": len(ps), "tasks": ng, **tot,
            "per_task": {k: tot[k] / ng for k in tot}, "attempts": sum(p["attempts"] for p in ps)}


# ------------------------------------------------------------------ Battleship (exact posterior, P3 engine)
def battleship(S, procs):
    sys.path.insert(0, os.path.join(REPO, "exp/p3/battleship"))
    import analyze_ai as AA
    atts = [a for a in AA.load_attempts() if re.match(r"^x[1-5]tA[1-4]$", a["player"]) and a["set"] == "T"]
    inc = [(a["player"], a["game"]) for a in atts if not a["complete"]]
    atts = [a for a in atts if a["complete"]]
    for a in atts:
        a["condition"] = ECODE[a["player"][1]]
    M, Q, G = AA.analyse(atts, procs)
    M = M.assign(_s0=M.game.map(dict(zip(G.game, G.s0))))     # s0 depends on the board's length multiset only
    gstar = AA.json.load(open(os.path.join(REPO, "exp/p3/battleship/out/ai_summary.json")))["Gamma_star_ref"]["exact_q/H"]
    res = {"incomplete_excluded": inc, "Gamma_star_ref_exact_q": {"agent": gstar[0], "Gamma": gstar[1],
           "note": "best Bayes question-asking reference on the H boards (P3); T = H under a grid symmetry, so the "
                   "same value applies"}, "per_effort": {}}
    cols = AA.POOL_COLS
    Mm = M.assign(_n=1)
    per_board = {}
    for e in EFF:
        me, ge = M[M.condition == e], G[G.condition == e]
        if not len(ge):
            continue
        qe = Q[Q.condition == e] if len(Q) else None
        d = AA.group_summary(me, ge, qe, "game")
        # per-game conversion residual D (Prop. 5.1b with goal G1, per shot): D = p_max_full - is_hit
        gD = me.assign(D=me.p_max_full - me.is_hit).groupby("game").D.mean()
        t = stats.ttest_1samp(gD.values, 0.0, alternative="greater")
        d["T3_conversion"] = {"mean_D_per_shot": float(gD.mean()), "t": float(t.statistic), "p_one_sided": float(t.pvalue),
                              "n_games": int(len(gD))}
        pl = [p for p in S if S[p]["family"] == "bs" and S[p]["effort"] == e]
        d["cost"] = cost_block(S, pl)
        res["per_effort"][e] = d
        per_board[e] = Mm[Mm.condition == e].groupby("game")[cols].sum()
    # T2: paired board bootstrap of Gamma(max effort level present) - Gamma(low)
    lv = [e for e in EFF if e in per_board]
    if len(lv) >= 2:
        rng = np.random.default_rng(1)
        boards = sorted(set.intersection(*[set(per_board[e].index) for e in lv]))
        A_ = {e: per_board[e].loc[boards].values.astype(float) for e in lv}
        W = rng.multinomial(len(boards), np.ones(len(boards)) / len(boards), size=B)
        G_e = {e: AA._pooled_from_sums(W @ A_[e])["Gamma"] for e in lv}
        est = {e: float(AA._pooled_from_sums(A_[e].sum(0))["Gamma"]) for e in lv}
        res["paired_board_bootstrap"] = {}
        for e in lv[1:]:
            dlt = G_e[e] - G_e["low"]
            res["paired_board_bootstrap"][f"{e}-low"] = {"dGamma": est[e] - est["low"],
                                                         "ci95": [float(np.percentile(dlt, 2.5)), float(np.percentile(dlt, 97.5))],
                                                         "p_one_sided_le0": float(np.mean(dlt <= 0)), "boards": len(boards)}
        top = lv[-1]
        d1 = G_e[top] - G_e["low"]
        res["T2_trend"] = {"levels": f"{top} vs low", "p_one_sided": float(np.mean(d1 <= 0))}
        # T1: below the reference ceiling? one-sided bootstrap per level
        res["T1_ceiling"] = {e: {"Gamma": est[e], "p_Gamma_ge_ceiling": float(np.mean(G_e[e] >= gstar[1]))} for e in lv}
    return res, G


# ------------------------------------------------------------------ logic (exact posterior from the prior table)
def logic(S):
    T = np.load(LOGIC_TABLE)
    u, c = T["u"], T["c"].astype(float)
    ev = collections.defaultdict(lambda: {"q": [], "sub": None})
    for l in open(LOGIC_LOG):
        e = json.loads(l)
        if not re.match(r"^x[1-5]lA[12]$", e["player"]):
            continue
        k = (e["player"], e["task"])
        if e["type"] == "query" and not e.get("repeat"):
            ev[k]["q"].append((e["row"], e["y"]))
        elif e["type"] == "submit" and e.get("valid") and ev[k]["sub"] is None:
            ev[k]["sub"] = e
    rows = []
    for (p, t), v in sorted(ev.items()):
        if v["sub"] is None:
            continue
        m = np.ones(len(u), bool)
        for r, y in v["q"]:
            m &= ((u >> np.uint64(r)) & np.uint64(1)) == np.uint64(y)
        pmap = float(c[m].max() / c[m].sum()) if m.any() else float("nan")
        rows.append({"player": p, "task": t, "effort": ECODE[p[1]], "success": int(v["sub"]["success"]),
                     "queries": len(v["q"]), "gates": v["sub"]["gates"], "p_map": pmap, "n_consistent": int(m.sum())})
    s16 = [r for r in LOGIC_CAL["rows"] if r["agent"] == "greedy" and r["K"] == 16][0]
    res = {"s0": LOGIC_S0, "ceiling_log2_inv_s0": math.log2(1 / LOGIC_S0),
           "Gamma_star_16_lower": {"agent": "greedy (max answer entropy)", "s": s16["s"], "n": s16["n"],
                                   "Gamma": math.log2(s16["s"] / LOGIC_S0)}, "per_effort": {}, "rows": rows}
    for e in EFF:
        R = [r for r in rows if r["effort"] == e]
        if not R:
            continue
        k, n = sum(r["success"] for r in R), len(R)
        lo, hi = cp(k, n)
        sc = float(np.nanmean([r["p_map"] for r in R]))
        D = np.array([r["p_map"] - r["success"] for r in R])
        tt = stats.ttest_1samp(D, 0.0, alternative="greater") if np.std(D) > 0 else None
        pl = [p for p in S if S[p]["family"] == "logic" and S[p]["effort"] == e]
        res["per_effort"][e] = {
            "n": n, "successes": k, "s": k / n, "s_ci95": [lo, hi], "Gamma": l2(k / n / LOGIC_S0) if k else None,
            "Gamma_ci95": [l2(lo / LOGIC_S0), l2(hi / LOGIC_S0)], "mean_queries": float(np.mean([r["queries"] for r in R])),
            "s_conv_posterior_map": sc, "Gamma_conv_star": l2(sc / LOGIC_S0),
            "conversion_loss_bits": (l2(sc / (k / n)) if k else None),
            "T3_conversion": {"mean_D": float(D.mean()), "p_one_sided": float(tt.pvalue) if tt is not None else None},
            "T1_ceiling_binom_p": float(stats.binomtest(k, n, s16["s"], alternative="less").pvalue),
            "cost": cost_block(S, pl)}
    lv = [e for e in EFF if e in res["per_effort"]]
    if len(lv) >= 2:
        a, b = res["per_effort"]["low"], res["per_effort"][lv[-1]]
        # exact one-sided test of s(top) > s(low): Fisher (tasks are the same 20 for every level -> also McNemar)
        f = stats.fisher_exact([[b["successes"], b["n"] - b["successes"]], [a["successes"], a["n"] - a["successes"]]],
                               alternative="greater")
        lo_ = {r["task"]: r["success"] for r in rows if r["effort"] == "low"}
        hi_ = {r["task"]: r["success"] for r in rows if r["effort"] == lv[-1]}
        common = sorted(set(lo_) & set(hi_))
        b10 = sum(hi_[t] and not lo_[t] for t in common)
        b01 = sum(lo_[t] and not hi_[t] for t in common)
        mc = float(stats.binomtest(b10, b10 + b01, 0.5, alternative="greater").pvalue) if b10 + b01 else 1.0
        res["T2_trend"] = {"levels": f"{lv[-1]} vs low", "fisher_p_one_sided": float(f.pvalue),
                           "mcnemar_exact_p_one_sided": mc, "discordant": [b10, b01]}
    return res


# ------------------------------------------------------------------ airfoil
def airfoil(S):
    subs, calls = {}, collections.defaultdict(list)
    zsubs = {}
    for l in open(AF_LOG):
        e = json.loads(l)
        p = e.get("player", "")
        if re.match(r"^z[1-5]A0s[12]$", p or "") and e.get("counted") and e["endpoint"] == "/submit":
            zsubs.setdefault((p, e["task"]), e)
        if not re.match(r"^y[ABC]\d+s[12]$", p or "") or not e.get("counted"):
            continue
        k = (p, e["task"])
        if e["endpoint"] == "/submit" and k not in subs:
            subs[k] = e
        elif e["endpoint"] == "/simulate":
            calls[k].append(e)
    cells = collections.defaultdict(list)
    for (p, t), e in sorted(subs.items()):
        m = re.match(r"^y([ABC])(\d+)s", p)
        cond, N = m.group(1), int(m.group(2))
        cl = calls.get((p, t), [])
        cells[(cond, N)].append({"player": p, "task": t, "success": int(e["result"]["success"]), "calls": len(cl),
                                 "cpu_s": sum(x.get("cpu_s") or 0 for x in cl),
                                 "polar_cpu_s": sum(x.get("polar_cpu_s") or 0 for x in cl),
                                 "checks": e["result"]["checks"]})
    s0_set = AF_REFS_SET["s0_tat"]
    res = {"s0_tat_prior": S0_TAT_PRIOR, "s0_tat_set": s0_set, "s0_fixed": S0_FIXED, "cells": {}}
    for (cond, N), R in sorted(cells.items()):
        k, n = sum(r["success"] for r in R), len(R)
        lo, hi = cp(k, n)
        pl = [p for p in S if S[p]["family"] == "airfoil" and S[p]["cond"] == cond and S[p]["N"] == N
              and p.startswith("y")]
        crit = collections.Counter(c for r in R for c, ok in r["checks"].items() if not ok)
        res["cells"][f"{cond}{N}"] = {
            "cond": cond, "N": N, "n": n, "successes": k, "s": k / n, "s_ci95": [lo, hi],
            "Gamma_vs_s0_tat_prior": l2(k / n / S0_TAT_PRIOR) if k else None,
            "Gamma_ci95": [l2(lo / S0_TAT_PRIOR), l2(hi / S0_TAT_PRIOR)],
            "mean_calls": float(np.mean([r["calls"] for r in R])), "mean_cpu_s": float(np.mean([r["cpu_s"] for r in R])),
            "mean_polar_cpu_s": float(np.mean([r["polar_cpu_s"] for r in R])),
            "failed_criteria": dict(crit), "cost": cost_block(S, pl),
            "reference_at_N": {a: AF_REFS_SET[a]["s"][AF_REFS_SET[a]["N"].index(N)] if N in AF_REFS_SET[a]["N"] else None
                               for a in ("tat_rank", "bo_tat", "bo_plain", "random")},
            "per_task": {r["task"]: r["success"] for r in R}}
    # N = 0 certificate (A0, B0, pooled): success above s0 certifies log2(p_lo / s0) worst-case bits from outside the
    # modelled channel (P1 certificate lemma; no simulator calls, Lambda = 1)
    cert = {}
    for lab, keys in (("A0", ["A0"]), ("B0", ["B0"]), ("A0+B0", ["A0", "B0"])):
        cs = [res["cells"][k] for k in keys if k in res["cells"]]
        if not cs:
            continue
        k, n = sum(c["successes"] for c in cs), sum(c["n"] for c in cs)
        plo = cp_lower_one_sided(k, n)
        cert[lab] = {"successes": k, "n": n, "s": k / n, "p_lo_95_one_sided": plo,
                     "binom_p_vs_s0_tat": float(stats.binomtest(k, n, S0_TAT_PRIOR, alternative="greater").pvalue),
                     "certified_bits_vs_s0_tat": l2(plo / S0_TAT_PRIOR) if plo > 0 else None,
                     "certified_bits_vs_s0_fixed": l2(plo / S0_FIXED) if plo > 0 else None,
                     "ceiling_log2_1_over_s0_tat": math.log2(1 / S0_TAT_PRIOR),
                     "note": "A0+B0 pools two attempts on each of the 24 tasks (not independent across tasks pairs)"}
    res["N0_certificate"] = cert
    # effort trend of condition A, N = 0 (z players at low/high/max; medium = the A0 cell)
    ae = {}
    for e in EFF:
        if e == "medium":
            R = [{"task": t, "success": v} for t, v in res["cells"].get("A0", {}).get("per_task", {}).items()]
            pl = [p for p in S if p.startswith("yA0s")]
        else:
            code = [c for c, v in ECODE.items() if v == e][0]
            R = [{"task": t, "success": int(x["result"]["success"])} for (p, t), x in zsubs.items() if p[1] == code]
            pl = [p for p in S if p.startswith(f"z{code}A0s")]
        if not R:
            continue
        k, n = sum(r["success"] for r in R), len(R)
        lo, hi = cp(k, n)
        ae[e] = {"n": n, "successes": k, "s": k / n, "s_ci95": [lo, hi], "Gamma_vs_s0_tat_prior": l2(k / n / S0_TAT_PRIOR),
                 "Gamma_ci95": [l2(lo / S0_TAT_PRIOR), l2(hi / S0_TAT_PRIOR)],
                 "p_lo_95_one_sided": cp_lower_one_sided(k, n),
                 "certified_bits_vs_s0_tat": l2(cp_lower_one_sided(k, n) / S0_TAT_PRIOR),
                 "per_task": {r["task"]: r["success"] for r in R}, "cost": cost_block(S, pl)}
    res["A0_effort"] = ae
    lv = [e for e in EFF if e in ae]
    if "low" in ae and len(lv) >= 2:
        a, b = ae["low"], ae[lv[-1]]
        ts = sorted(set(a["per_task"]) & set(b["per_task"]))
        b10 = sum(b["per_task"][t] and not a["per_task"][t] for t in ts)
        b01 = sum(a["per_task"][t] and not b["per_task"][t] for t in ts)
        res["A0_effort_T2"] = {"levels": f"{lv[-1]} vs low", "discordant": [b10, b01],
                               "mcnemar_exact_p_one_sided": float(stats.binomtest(b10, b10 + b01, 0.5, alternative="greater").pvalue)
                               if b10 + b01 else 1.0}
    # simulator-call efficiency (condition C): bits of control per call and per XFOIL CPU-second, relative to B0
    eff = {}
    for key, c in res["cells"].items():
        b0 = res["cells"].get({"C": "B0", "A": "A0"}.get(c["cond"], ""))
        if c["N"] == 0 or not b0 or not c["successes"] or not b0["successes"]:
            continue
        dG = math.log2(c["s"] / b0["s"])
        eff[key] = {"baseline": f"{b0['cond']}0", "dGamma_vs_baseline_bits": dG, "mean_calls": c["mean_calls"],
                    "bits_per_call": dG / c["mean_calls"] if c["mean_calls"] else None,
                    "bits_per_polar_cpu_s": dG / c["mean_polar_cpu_s"] if c["mean_polar_cpu_s"] else None,
                    "note": "polar_cpu_s = XFOIL CPU of the polar each call needs (cache-independent); cpu_s (actual, "
                            "0 on a hit of the shared polar cache) is reported per cell as mean_cpu_s",
                    "bo_tat_bits_per_call": (math.log2(c["reference_at_N"]["bo_tat"] / s0_set) / c["N"])
                    if c["reference_at_N"]["bo_tat"] else None}
    res["call_efficiency"] = eff
    # paired comparisons on the same 24 tasks (McNemar exact)
    def mcn(a, b):
        if a not in res["cells"] or b not in res["cells"]:
            return None
        A_, B_ = res["cells"][a]["per_task"], res["cells"][b]["per_task"]
        ts = sorted(set(A_) & set(B_))
        b10 = sum(B_[t] and not A_[t] for t in ts)
        b01 = sum(A_[t] and not B_[t] for t in ts)
        return {"tasks": len(ts), f"{b}_only": b10, f"{a}_only": b01,
                "p_two_sided": float(stats.binomtest(b10, b10 + b01, 0.5).pvalue) if b10 + b01 else 1.0}
    res["paired"] = {f"{a}_vs_{b}": mcn(a, b) for a, b in (("A0", "B0"), ("B0", "C1"), ("B0", "C2"), ("B0", "C4"),
                                                          ("B0", "C8"), ("C1", "C8"), ("A0", "A4"), ("A4", "C4"))}
    return res


# ------------------------------------------------------------------ figures
def figures(R):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 4, figsize=(18, 4))
    for i, (fam, key, ylab) in enumerate((("bs", "battleship", "Γ per shot (bits, goal: hit)"),
                                          ("logic", "logic", "Γ (bits)"),
                                          ("af", "airfoil", "Γ vs s0_tat (bits)"))):
        P = R[key]["per_effort"] if key != "airfoil" else R["airfoil"].get("A0_effort", {})
        xs, ys, lo, hi, lab = [], [], [], [], []
        for e in EFF:
            if e not in P or not P[e].get("cost"):
                continue
            xs.append(P[e]["cost"]["per_task"]["output_tokens"])
            if key == "battleship":
                g = P[e]["pooled"]["Gamma"]
                ys.append(g["est"]); lo.append(g["est"] - g["lo"]); hi.append(g["hi"] - g["est"])
            else:
                gk = "Gamma" if key == "logic" else "Gamma_vs_s0_tat_prior"
                g = P[e][gk] or 0
                ys.append(g); lo.append(g - (P[e]["Gamma_ci95"][0] or 0)); hi.append((P[e]["Gamma_ci95"][1] or 0) - g)
            lab.append(e)
        ax[i].errorbar(xs, ys, yerr=[lo, hi], fmt="o-", capsize=3)
        for x, y, l in zip(xs, ys, lab):
            ax[i].annotate(l, (x, y), textcoords="offset points", xytext=(4, 4), fontsize=8)
        if key == "battleship":
            ax[i].axhline(R[key]["Gamma_star_ref_exact_q"]["Gamma"], ls="--", c="k", label="Bayes reference Γ*")
        elif key == "logic":
            ax[i].axhline(R[key]["Gamma_star_16_lower"]["Gamma"], ls="--", c="k", label="greedy Bayes Γ*₁₆ (lower bd)")
            ax[i].axhline(R[key]["ceiling_log2_inv_s0"], ls=":", c="gray", label="log₂(1/s₀)")
        else:
            ax[i].axhline(math.log2(1 / S0_TAT_PRIOR), ls=":", c="gray", label="log₂(1/s0_tat) (s = 1)")
        ax[i].set_xscale("log"); ax[i].set_xlabel("output tokens per game/task (thinking + text)")
        ax[i].set_ylabel(ylab)
        ax[i].set_title({"bs": "Battleship set T (cond. A)", "logic": "logic p4e (cond. A, K = 16)",
                         "af": "airfoil p4a (cond. A, N = 0)"}[fam])
        ax[i].legend(fontsize=7)
    # cost per task vs effort
    for key, lab in (("battleship", "Battleship"), ("logic", "logic"), ("airfoil", "airfoil A0")):
        P = R[key]["per_effort"] if key != "airfoil" else R["airfoil"].get("A0_effort", {})
        es = [e for e in EFF if e in P and P[e].get("cost")]
        ax[3].plot(es, [P[e]["cost"]["per_task"]["cost_usd"] for e in es], "o-", label=lab)
    ax[3].set_ylabel("USD per game/task"); ax[3].set_title("cost vs effort"); ax[3].legend()
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, f"fig_effort.{ext}"), dpi=130)
    # airfoil
    A = R["airfoil"]
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    ref = AF_REFS_SET
    Nn = ref["tat_rank"]["N"]
    xN = [max(n, 0.5) for n in Nn]
    for a, st in (("bo_tat", "GP-BO, theory mean"), ("bo_plain", "GP-BO, constant mean"), ("tat_rank", "theory-ranked"),
                  ("random", "random")):
        ax.plot(xN, ref[a]["s"], "--", alpha=.7, label=f"ref: {st} (set)")
    for cond, mk in (("A", "s"), ("B", "D"), ("C", "o")):
        cs = sorted([c for c in A["cells"].values() if c["cond"] == cond], key=lambda c: c["N"])
        if not cs:
            continue
        x = [max(c["N"], 0.5) * {"A": 0.9, "B": 1.1, "C": 1.0}[cond] for c in cs]
        y = [c["s"] for c in cs]
        e = [[c["s"] - c["s_ci95"][0] for c in cs], [c["s_ci95"][1] - c["s"] for c in cs]]
        ax.errorbar(x, y, yerr=e, fmt=mk + ("-" if cond == "C" else ""), capsize=3, label=f"Opus 5.5 medium, cond. {cond}")
    ax.axhline(A["s0_tat_prior"], c="gray", ls=":", label="s0 textbook (prior)")
    ax.set_xscale("log", base=2); ax.set_xlabel("simulator budget N (fine calls; N = 0 plotted at 0.5)")
    ax.set_ylabel("success rate"); ax.set_title("airfoil_sim fresh set p4a (24 tasks)"); ax.legend(fontsize=7)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, f"fig_airfoil.{ext}"), dpi=130)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=6)
    ap.add_argument("--skip-bs", action="store_true")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    S = sessions()
    R = {"sessions": S}
    prev = os.path.join(OUT, "results.json")
    if a.skip_bs and os.path.exists(prev):
        R["battleship"] = json.load(open(prev)).get("battleship")
    else:
        bs, G = battleship(S, a.procs)
        R["battleship"] = bs
        G.to_csv(os.path.join(OUT, "bs_games.csv"), index=False)
    R["logic"] = logic(S)
    R["airfoil"] = airfoil(S)
    R["totals"] = {"sessions": sum(s["attempts"] for s in S.values()), "players": len(S),
                   "cost_usd": sum(s["cost_usd"] for s in S.values()),
                   "output_tokens": sum(s["output_tokens"] for s in S.values()),
                   "wall_h": sum(s["wall_s"] for s in S.values()) / 3600}
    json.dump(rnd(R, 5), open(prev, "w"), indent=1, default=str)
    figures(R)
    print(json.dumps(rnd(R["totals"]), indent=1))


if __name__ == "__main__":
    main()
