#!/usr/bin/env python3
"""P2c (hydraulics hard tiers) paper numbers: derived quantities quoted in papers/p2c_hydraulics, from the
committed campaign outputs only (no simulation).

Inputs : out/results_final.json (analyze_p2x.py), out/ladders.json, out/analysis/hydraulics/post_exact.json
         (hydraulics_post.py), revealed/p2c/{tasks.json, referee_log.jsonl, p2x_ref_runs.jsonl}, sessions.jsonl
Output : out/analysis/hydraulics/p2c_numbers.json  (keys cited by papers/p2c_hydraulics/NUMBERS.md)
Run    : python exp/p2x/p2c_numbers.py
"""
import json
import math
import os
from collections import Counter, defaultdict

import numpy as np
from scipy.stats import binomtest

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
REV = os.path.join(HERE, "revealed", "p2c")
DST = os.path.join(OUT, "analysis", "hydraulics", "p2c_numbers.json")
MODELS = {"1": "claude-haiku-4-5", "2": "claude-haiku-5-5", "3": "claude-sonnet-5-6", "4": "claude-opus-5-6",
          "5": "claude-opus-5-5"}
SHORT = {v: v.replace("claude-", "") for v in MODELS.values()}
KT = {"a": 4, "b": 3}
N_THETA = 163800
S0 = 0.0877


def holm(ps):
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    adj, run = [0.0] * m, 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i]))
        adj[i] = run
    return adj


def mcnemar(a, b):
    n10 = sum(1 for x, y in zip(a, b) if x and not y)
    n01 = sum(1 for x, y in zip(a, b) if y and not x)
    if n10 + n01 == 0:
        return 1.0, n10, n01
    return binomtest(n10, n10 + n01, 0.5).pvalue, n10, n01


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def main():
    R = json.load(open(os.path.join(OUT, "results_final.json")))
    res = {}
    # ---------------------------------------------------------------- references and ceilings
    L = json.load(open(os.path.join(OUT, "ladders.json")))
    lad = {}
    for key in ("fluids_calib", "fluids_set_p2c"):
        if key in L:
            lad[key] = [{k: r.get(k) for k in ("K", "agent", "s", "n", "k", "s_post") if k in r} for r in L[key]["rows"]]
    res["ladders"] = lad
    res["references"] = {t: R["references"][f"hydraulics/{t}"] for t in "ab"}
    Rmax = {t: min(4 * KT[t], math.log2(N_THETA)) for t in "ab"}
    res["ceiling"] = {"R_max_bits": Rmax, "log2_N": math.log2(N_THETA), "bits_per_experiment": 4,
                      "log2_1_over_s0": math.log2(1 / S0), "one_experiment_bound": 16 * S0,
                      "ceiling": {t: min(1.0, 2 ** Rmax[t] * S0) for t in "ab"}}
    # reference information on the set (info-greedy; consistent-set sizes per K)
    refI = defaultdict(list)
    refexact = defaultdict(list)
    for line in open(os.path.join(REV, "p2x_ref_runs.jsonl")):
        r = json.loads(line)
        if r.get("set") != "set":
            continue
        for K, v in r["K"].items():
            refI[int(K)].append(math.log2(N_THETA / v["C"]))
            refexact[int(K)].append(bool(v.get("exact")))
    res["ref_info_set"] = {K: {"n": len(v), "mean_I_bits": float(np.mean(v)), "median_C": float(np.median(
        [N_THETA / 2 ** x for x in v])), "exact_frac": float(np.mean(refexact[K]))} for K, v in sorted(refI.items())}

    # ---------------------------------------------------------------- cells
    cells = [c for c in R["cells"] if c["family"] == "hydraulics"]
    keep = ("tier", "K", "model", "cond", "successes", "n_tasks", "submitted", "s", "ci95", "Gamma", "Gamma_ci95",
            "eps_set", "eps_prior", "mean_experiments", "cost_usd", "cost_per_task", "output_tokens", "wall_per_task_s",
            "mean_I_bits", "acq_n", "acq_conv_n", "acq_s_post_bayes", "conv_s_post_design", "sessions", "attempts")
    res["cells"] = [{k: c.get(k) for k in keep} for c in cells]
    vec = {(c["tier"], c["model"], c["cond"]): c["success_vector"] for c in cells}
    res["a_vs_b"] = [x for x in R["a_vs_b"] if x["family"] == "hydraulics"]
    res["contrasts_sig"] = [x for x in R["contrasts"] if x["family"] == "hydraulics" and x["p_holm"] < 0.05]

    # ---------------------------------------------------------------- pooled over the two tiers
    pooled = {}
    for m in MODELS.values():
        for cond in "AB":
            v = vec[("a", m, cond)] + vec[("b", m, cond)]
            k = sum(v)
            pooled[f"{SHORT[m]}/{cond}"] = {"k": k, "n": len(v), "s": k / len(v), "ci95": wilson(k, len(v))}
    for cond in "AB":
        ks = sum(pooled[f"{SHORT[m]}/{cond}"]["k"] for m in MODELS.values())
        pooled[f"all/{cond}"] = {"k": ks, "n": 200, "s": ks / 200, "ci95": wilson(ks, 200)}
        top = [m for m in MODELS.values() if m != "claude-haiku-4-5"]
        kt = sum(pooled[f"{SHORT[m]}/{cond}"]["k"] for m in top)
        pooled[f"top4/{cond}"] = {"k": kt, "n": 160, "s": kt / 160}
    res["pooled"] = pooled
    ab = []
    for m in MODELS.values():
        a = vec[("a", m, "A")] + vec[("b", m, "A")]
        b = vec[("a", m, "B")] + vec[("b", m, "B")]
        p, n10, n01 = mcnemar(a, b)
        ab.append({"model": SHORT[m], "s_A": sum(a) / 40, "s_B": sum(b) / 40, "only_A": n10, "only_B": n01, "p": p})
    for x, ph in zip(ab, holm([x["p"] for x in ab])):
        x["p_holm"] = ph
    aa = sum((vec[(t, m, "A")] for t in "ab" for m in MODELS.values()), [])
    bb = sum((vec[(t, m, "B")] for t in "ab" for m in MODELS.values()), [])
    p, n10, n01 = mcnemar(aa, bb)
    res["pooled_a_vs_b"] = {"per_model": ab, "all": {"only_A": n10, "only_B": n01, "p": p}}
    mc = {}
    for cond in "AB":
        rows = []
        ms = list(MODELS.values())
        for i in range(5):
            for j in range(i + 1, 5):
                a = vec[("a", ms[i], cond)] + vec[("b", ms[i], cond)]
                b = vec[("a", ms[j], cond)] + vec[("b", ms[j], cond)]
                p, n10, n01 = mcnemar(a, b)
                rows.append({"m1": SHORT[ms[i]], "m2": SHORT[ms[j]], "s1": sum(a) / 40, "s2": sum(b) / 40,
                             "only_1": n10, "only_2": n01, "p": p})
        for x, ph in zip(rows, holm([x["p"] for x in rows])):
            x["p_holm"] = ph
        mc[cond] = rows
    res["pooled_model_contrasts"] = mc
    # tier effect among B players of the top 4 models (K = 4 vs K = 3 on the same tasks)
    top = [m for m in MODELS.values() if m != "claude-haiku-4-5"]
    for cond in "AB":
        a = sum((vec[("a", m, cond)] for m in top), [])
        b = sum((vec[("b", m, cond)] for m in top), [])
        p, n10, n01 = mcnemar(a, b)
        res[f"tier_effect_{cond}"] = {"s_K4": sum(a) / 80, "s_K3": sum(b) / 80, "only_K4": n10, "only_K3": n01, "p": p}

    # ---------------------------------------------------------------- per game: posterior, experiments, grades
    post = {(r["player"], r["task"]): r for r in json.load(open(os.path.join(OUT, "analysis", "hydraulics",
                                                                                  "post_exact.json")))}
    tasks = json.load(open(os.path.join(REV, "tasks.json")))["tasks"]
    qs, sub = defaultdict(list), {}
    for line in open(os.path.join(REV, "referee_log.jsonl")):
        r = json.loads(line)
        if r["player"].startswith("test"):
            continue
        if r["kind"] == "query":
            qs[(r["player"], r["task"])].append(r["query"])
        elif r["kind"] == "submit":
            sub[(r["player"], r["task"])] = r
    games = sorted(set(qs) | set(sub) | set(post))
    res["games_seen"] = len(games)
    res["games_submitted"] = len(sub)

    def key_of(p):
        return MODELS[p[1]], p[2], p[3]

    agg = defaultdict(lambda: defaultdict(list))
    for g in games:
        m, tier, cond = key_of(g[0])
        for grp in (f"{SHORT[m]}/{tier}/{cond}", f"all/{cond}", f"all/{tier}/{cond}", f"{SHORT[m]}/{cond}"):
            A = agg[grp]
            pr = post.get(g)
            if pr:
                A["I"].append(pr["I_bits"])
                A["C"].append(pr["consistent"])
                A["exact"].append(bool(pr["exact"]))
                if pr.get("p_sub_uncond") is not None:
                    A["p_sub_uncond"].append(pr["p_sub_uncond"])
                if pr["exact"]:
                    A["x_bayes_cond"].append(pr["p_bayes_cond"])
                    A["x_sub_cond"].append(pr.get("p_sub_cond") or 0.0)
                    A["x_bayes_truth"].append(bool(pr["bayes_design_success_on_truth"]))
                    A["x_success"].append(bool(pr["success"]))
                    A["x_fC"].append(pr["f_C"])
                    A["x_identified"].append(pr["feasible"] == 1)
            ql = qs.get(g, [])
            A["n_q"].append(len(ql))
            A["full_budget"].append(len(ql) == KT[tier])
            for q in ql:
                A["q_close"].append(len(q.get("close") or []) > 0)
                A["q_speed"].append(float(q.get("pump_speed", 1.0)) != 1.0)
                A["q_tcv"].append(int(q.get("tcv", 0)) != 0)
                A["q_default"].append(not q.get("close") and float(q.get("pump_speed", 1.0)) == 1.0 and
                                      int(q.get("tcv", 0)) == 0)
            s = sub.get(g)
            if s:
                cr = s["grade"]["criteria"]
                A["fail_pmin"].append(not cr["pressure_min"])
                A["fail_pmax"].append(not cr["pressure_max"])
                A["fail_tank"].append(not cr["tank_flow"])
                A["success"].append(bool(s["grade"]["success"]))
                A["n_upgrades"].append(len(s["design"].get("upgrades") or []))
                bl = set(tasks[g[1]]["theta"]["blocked"])
                up = {u["pipe"] for u in s["design"].get("upgrades") or []}
                A["hits_blocked"].append(len(bl & up))
                A["both_blocked"].append(bl <= up)
                A["tank_flow"].append(s["grade"]["tank_flow_lps"])
    summ = {}
    for grp, A in agg.items():
        d = {"games": len(A["n_q"])}
        mean = lambda k: float(np.mean(A[k])) if A[k] else None  # noqa: E731
        d.update(mean_I_bits=mean("I"), median_C=float(np.median(A["C"])) if A["C"] else None,
                 exact_n=int(sum(A["exact"])), mean_p_sub_uncond=mean("p_sub_uncond"), n_p_sub=len(A["p_sub_uncond"]),
                 x_bayes_cond=mean("x_bayes_cond"), x_sub_cond=mean("x_sub_cond"),
                 x_bayes_truth=int(sum(A["x_bayes_truth"])), x_success=int(sum(A["x_success"])),
                 x_identified=int(sum(A["x_identified"])), x_fC=mean("x_fC"),
                 mean_queries=mean("n_q"), full_budget_frac=mean("full_budget"),
                 q_n=len(A["q_close"]), q_close_frac=mean("q_close"), q_speed_frac=mean("q_speed"),
                 q_tcv_frac=mean("q_tcv"), q_default_frac=mean("q_default"),
                 submitted=len(A["success"]), successes=int(sum(A["success"])),
                 fail_pmin=int(sum(A["fail_pmin"])), fail_pmax=int(sum(A["fail_pmax"])),
                 fail_tank=int(sum(A["fail_tank"])), mean_upgrades=mean("n_upgrades"),
                 mean_hits_blocked=mean("hits_blocked"), both_blocked_frac=mean("both_blocked"))
        summ[grp] = d
    res["games"] = summ
    # per-task difficulty and successes
    pt = {}
    for t in sorted(tasks):
        ss = [bool(s["grade"]["success"]) for (p, tt), s in sub.items() if tt == t]
        sA = [bool(s["grade"]["success"]) for (p, tt), s in sub.items() if tt == t and p[3] == "A"]
        sB = [bool(s["grade"]["success"]) for (p, tt), s in sub.items() if tt == t and p[3] == "B"]
        pt[t] = {"n_ok_designs": tasks[t]["n_ok_designs"], "blocked": tasks[t]["theta"]["blocked"],
                 "succ": sum(ss), "succ_A": sum(sA), "succ_B": sum(sB), "n": len(ss)}
    res["per_task"] = pt
    nok = np.array([pt[t]["n_ok_designs"] for t in sorted(pt)])
    sB = np.array([pt[t]["succ_B"] for t in sorted(pt)])
    from scipy.stats import spearmanr
    rho, pv = spearmanr(nok, sB)
    res["difficulty"] = {"n_ok_min": int(nok.min()), "n_ok_max": int(nok.max()), "n_ok_median": float(np.median(nok)),
                         "spearman_nok_vs_succB": float(rho), "p": float(pv)}
    # ---------------------------------------------------------------- sensitivity, cost, incomplete
    sens = {}
    for S in ("S1", "S2"):
        sens[S] = {k: v for k, v in R["sensitivity"][S].items() if k.startswith("hydraulics/")}
        sens[S + "_excluded"] = [p for p in R["sensitivity"][S + "_excluded"] if p.startswith("h")]
    # paired A vs B restricted to the B tasks kept under S1 / S2 (same tasks, same tier, the A player's result)
    owner = defaultdict(dict)   # (tier, model, cond) -> task -> player
    for (p, t) in games:
        m, tier, cond = key_of(p)
        owner[(tier, m, cond)][t] = p
    tids = sorted(tasks)
    inv = {v: k for k, v in MODELS.items()}
    for (tier, m, cond), d in owner.items():   # B sessions: tasks fn01-10 -> session 1, fn11-20 -> session 2
        if cond == "B":
            assert all(p == f"h{inv[m]}{tier}B{1 if tids.index(t) < 10 else 2}" for t, p in d.items())
    for tier in "ab":
        for m in MODELS.values():
            for i, t in enumerate(tids):
                owner[(tier, m, "B")].setdefault(t, f"h{inv[m]}{tier}B{1 if i < 10 else 2}")
    for S in ("S1", "S2"):
        excl = set(sens[S + "_excluded"])
        rows, allA, allB = [], [], []
        for m in MODELS.values():
            a, b = [], []
            for tier in "ab":
                for i, t in enumerate(tids):
                    if owner[(tier, m, "B")].get(t) in excl:
                        continue
                    a.append(vec[(tier, m, "A")][i])
                    b.append(vec[(tier, m, "B")][i])
            p, n10, n01 = mcnemar(a, b)
            rows.append({"model": SHORT[m], "n": len(a), "k_A": sum(a), "k_B": sum(b), "only_A": n10, "only_B": n01,
                         "p": p})
            allA += a
            allB += b
        for x, ph in zip(rows, holm([x["p"] for x in rows])):
            x["p_holm"] = ph
        p, n10, n01 = mcnemar(allA, allB)
        sens[S + "_paired"] = {"per_model": rows, "all": {"n": len(allA), "k_A": sum(allA), "k_B": sum(allB),
                                                          "only_A": n10, "only_B": n01, "p": p}}
    res["sensitivity"] = sens
    res["incomplete"] = R["incomplete"]
    res["cost_total_hydraulics"] = float(sum(c["cost_usd"] for c in cells))
    res["cost_by_model"] = {SHORT[m]: float(sum(c["cost_usd"] for c in cells if c["model"] == m)) for m in MODELS.values()}
    res["cost_by_cond"] = {cond: float(sum(c["cost_usd"] for c in cells if c["cond"] == cond)) for cond in "AB"}
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    json.dump(res, open(DST, "w"), indent=1, default=float)
    print("wrote", DST)


if __name__ == "__main__":
    main()
