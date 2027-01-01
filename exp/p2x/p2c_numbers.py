#!/usr/bin/env python3
"""P2c (hydraulics hard tiers) paper numbers: derived quantities quoted in papers/p2c_hydraulics, from the
committed campaign outputs only (no simulation).

Inputs : out/results_final.json (analyze_p2x.py), out/ladders.json, out/analysis/hydraulics/post_exact.json
         (hydraulics_post.py), out/analysis/hydraulics/p2c_r1_post.json (p2c_r1_post.py: blind baseline on every
         game's consistent set, Monte Carlo Bayes design where |C| > 1000, re-derived reference posteriors),
         figs/p2c/task_figs_summary.json (p2c_figs.py), numpy_replay/REPLAY.json (numpy_replay/replay.py),
         revealed/p2c/{tasks.json, referee_log.jsonl, p2x_ref_runs.jsonl}, sessions.jsonl
Round-1 revision (review R1): key "rev1" holds the task-clustered tests (M2), the matched blind baseline (M1),
the reference comparisons (M3) and the all-games acquisition/conversion split (M4).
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
    res["rev1"] = rev1(vec, tasks, sub, post, games)
    if "_rev2" in res["rev1"]:
        res["rev2"] = res["rev1"].pop("_rev2")
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    json.dump(res, open(DST, "w"), indent=1, default=float)
    print("wrote", DST)


# ==================================================================== round-1 revision analyses
def _wilcoxon(d):
    from scipy.stats import wilcoxon
    d = [x for x in d if x != 0]
    if not d:
        return {"n_nonzero": 0, "p": 1.0}
    return {"n_nonzero": len(d), "n_pos": sum(x > 0 for x in d), "n_neg": sum(x < 0 for x in d),
            "p": float(wilcoxon(d).pvalue)}


def _sign(d):
    pos, neg = sum(x > 0 for x in d), sum(x < 0 for x in d)
    return {"pos": pos, "neg": neg, "ties": len(d) - pos - neg,
            "p": float(binomtest(pos, pos + neg, 0.5).pvalue) if pos + neg else 1.0}


def _boot(fn, n_tasks, B=10000, seed=7):
    rng = np.random.default_rng(seed)
    xs = [fn(rng.integers(0, n_tasks, n_tasks)) for _ in range(B)]
    return [float(np.percentile(xs, 2.5)), float(np.percentile(xs, 97.5))]


def rev1(vec, tasks, sub, post, games):
    R = {}
    tids = sorted(tasks)
    ms = list(MODELS.values())
    top = [m for m in ms if m != "claude-haiku-4-5"]
    T = len(tids)
    # ---------------------------------------------------------------- M2: task-clustered tests
    cnt = {(m, tier, cond): np.array(vec[(tier, m, cond)], int) for m in ms for tier in "ab" for cond in "AB"}
    nA = sum(cnt[(m, t, "A")] for m in ms for t in "ab")
    nB = sum(cnt[(m, t, "B")] for m in ms for t in "ab")
    d = (nB - nA).tolist()
    R["task_AB_all"] = {"nA_per_task": nA.tolist(), "nB_per_task": nB.tolist(), "sign": _sign(d), "wilcoxon": _wilcoxon(d),
                        "diff": float((nB.sum() - nA.sum()) / 200),
                        "diff_ci95_task_boot": _boot(lambda i: (nB[i].sum() - nA[i].sum()) / 200, T)}
    per = []
    for m in ms:
        a = cnt[(m, "a", "A")] + cnt[(m, "b", "A")]
        b = cnt[(m, "a", "B")] + cnt[(m, "b", "B")]
        w = _wilcoxon((b - a).tolist())
        per.append({"model": SHORT[m], "k_A": int(a.sum()), "k_B": int(b.sum()), **w,
                    "ci95_task_boot": _boot(lambda i: (b[i].sum() - a[i].sum()) / 40, T)})
    for x, ph in zip(per, holm([x["p"] for x in per])):
        x["p_holm"] = ph
    R["task_AB_per_model"] = per
    # tier effect and condition x budget interaction (top four models), per task
    tier = {}
    for cond in "AB":
        k4 = sum(cnt[(m, "a", cond)] for m in top)
        k3 = sum(cnt[(m, "b", cond)] for m in top)
        tier[cond] = k4 - k3
        R[f"task_tier_{cond}"] = {"k_K4": int(k4.sum()), "k_K3": int(k3.sum()), **_wilcoxon((k4 - k3).tolist()),
                                  "sign": _sign((k4 - k3).tolist())}
    inter = (tier["B"] - tier["A"]).tolist()
    R["task_interaction"] = {**_wilcoxon(inter), "sign": _sign(inter),
                             "mean_B_minus_A_tier_effect": float(np.mean(inter)) / 4,
                             "ci95_task_boot": _boot(lambda i: float(np.mean(np.array(inter)[i])) / 4, T)}
    # conditional logistic regression stratified by task (task fixed effects), top four models
    try:
        from statsmodels.discrete.conditional_models import ConditionalLogit
        y, X, g = [], [], []
        for m in top:
            for tr in "ab":
                for cond in "AB":
                    for i, t in enumerate(tids):
                        y.append(vec[(tr, m, cond)][i])
                        b_, k4 = float(cond == "B"), float(tr == "a")
                        X.append([b_, k4, b_ * k4] + [float(m == mm) for mm in top[1:]])
                        g.append(i)
        fit = ConditionalLogit(np.array(y), np.array(X), groups=np.array(g)).fit(disp=0)
        names = ["B", "K4", "BxK4"] + [f"model_{SHORT[mm]}" for mm in top[1:]]
        R["clogit_task_strata_top4"] = {n: {"coef": float(c), "se": float(se), "p": float(p)}
                                       for n, c, se, p in zip(names, fit.params, fit.bse, fit.pvalues)}
        R["clogit_task_strata_top4"]["n"] = len(y)
    except Exception as e:  # noqa: BLE001
        R["clogit_task_strata_top4"] = {"error": repr(e)}
    # within-session position (m7): B sessions hold fn01-10 / fn11-20, A sessions fn01-05, ...
    pos = defaultdict(list)
    for m in top:
        for tr in "ab":
            for cond in "AB":
                for i, t in enumerate(tids):
                    size = 10 if cond == "B" else 5
                    pos[(cond, "first_half" if (i % size) < size // 2 else "second_half")].append(vec[(tr, m, cond)][i])
    R["session_position_top4"] = {f"{c}/{h}": {"k": int(sum(v)), "n": len(v)} for (c, h), v in sorted(pos.items())}
    # ---------------------------------------------------------------- M3: against the reference, per task
    ref = {}
    for line in open(os.path.join(REV, "p2x_ref_runs.jsonl")):
        r = json.loads(line)
        if r.get("set") == "set":
            ref[r["instance"]] = r
    vsref = []
    for tr, K in (("a", 4), ("b", 3)):
        rv = [bool(ref[t]["K"][str(K)]["success"]) for t in tids]
        rows = []
        for m in ms:
            for cond in "AB":
                p, n10, n01 = mcnemar(vec[(tr, m, cond)], rv)
                rows.append({"tier": tr, "K": K, "model": SHORT[m], "cond": cond, "k": int(sum(vec[(tr, m, cond)])),
                             "k_ref": int(sum(rv)), "only_model": n10, "only_ref": n01, "p": p})
        bp = holm([x["p"] for x in rows if x["cond"] == "B"])
        for x, ph in zip([x for x in rows if x["cond"] == "B"], bp):
            x["p_holm_B_cells"] = ph
        vsref += rows
    R["vs_reference_realised"] = vsref
    # m11: counts of designs that replaced both blocked pipes
    bb = defaultdict(lambda: [0, 0])
    for (p, t), s_ in sub.items():
        bl = set(tasks[t]["theta"]["blocked"])
        up = {u["pipe"] for u in s_["design"].get("upgrades") or []}
        bb[p[3]][0] += bl <= up
        bb[p[3]][1] += 1
    R["both_blocked_counts"] = {c: {"k": v[0], "n": v[1]} for c, v in bb.items()}
    # ---------------------------------------------------------------- M1, M3, M4 from p2c_r1_post.json
    # numpy replay (M5)
    rp = os.path.join(HERE, "numpy_replay", "REPLAY.json")
    if os.path.exists(rp):
        R["numpy_replay"] = json.load(open(rp))
    pth = os.path.join(OUT, "analysis", "hydraulics", "p2c_r1_post.json")
    if not os.path.exists(pth):
        return R
    P = json.load(open(pth))
    R["cutoff_exact"] = P["cutoff"]
    R["mc_m"] = P["m"]
    gp = {(r["player"], r["task"]): r for r in P.get("games", [])}
    # per game: unconditioned acquisition (exact or MC lower estimate), conversion, blind baseline
    rows = []
    for g in games:
        pr, x = post.get(g), gp.get(g)
        if pr is None or x is None:
            continue
        m, tr, cond = MODELS[g[0][1]], g[0][2], g[0][3]
        conv = pr.get("p_sub_uncond") or 0.0
        if pr["exact"]:
            acq, acq_hi, exact, btruth = pr["p_bayes_uncond"], pr["p_bayes_uncond"], True, pr["bayes_design_success_on_truth"]
        else:
            acq = max(x["mc_out"], conv)
            acq_hi = max(x["mc_in"], x["mc_fullC"], conv)
            exact, btruth = False, x["bayes_truth"]
        rows.append(dict(player=g[0], task=g[1], model=SHORT[m], tier=tr, cond=cond, exact=exact, C=pr["consistent"],
                         acq=acq, acq_hi=acq_hi, conv=conv, blind=x["p_blind_uncond"], bayes_truth=bool(btruth),
                         success=bool(pr["success"]), submitted=bool(pr["submitted"])))
    R["n_games_split"] = len(rows)
    R["n_games_mc"] = sum(not r["exact"] for r in rows)
    # reference acquisition per task (re-derived reference runs)
    refacq = {}
    refcal = {}
    for rr in P.get("ref", []):
        for K in ("3", "4"):
            v = rr["K"][K]
            refacq[(rr["instance"], int(K))] = v["acq_uncond"]
        refcal[rr["instance"]] = rr["reproduces_stored"]
    R["ref_rederived_reproduces_stored"] = {"n": len(refcal), "all": all(refcal.values()) if refcal else None}
    if P.get("ref"):
        rc = {}
        for K in (3, 4):
            vals = [rr["K"][str(K)] for rr in P["ref"]]
            rc[str(K)] = {"realised": float(np.mean([v["ref_success"] for v in vals])),
                          "post_uncond_mean": float(np.mean([v["acq_uncond"] for v in vals])),
                          "post_cond_mean_exact": float(np.mean([v["acq"] for v in vals if v.get("acq_exact")])),
                          "n_exact_cutoff": int(sum(bool(v.get("acq_exact")) for v in vals)),
                          "n_exact_ref_routine": int(sum(bool(v.get("ref_exact")) for v in vals)),
                          "bayes_truth_at_cutoff": int(sum(v["bayes_truth"] for v in vals)),
                          "ref_success": int(sum(v["ref_success"] for v in vals))}
        R["ref_calibration"] = rc
    # M1: matched blind baseline, per model x condition (and per cell)
    def grp(filt):
        xs = [r for r in rows if filt(r)]
        if not xs:
            return None
        sub_ = np.array([r["conv"] for r in xs])
        bl = np.array([r["blind"] for r in xs])
        # task-level paired test: mean difference per task, Wilcoxon over tasks
        bt = defaultdict(list)
        for r in xs:
            bt[r["task"]].append(r["conv"] - r["blind"])
        dt = [float(np.mean(v)) for v in bt.values()]
        return {"n": len(xs), "sub": float(sub_.mean()), "blind": float(bl.mean()), "ratio": float(sub_.mean() / bl.mean()),
                "n_sub_gt_blind": int((sub_ > bl).sum()), "n_sub_lt_blind": int((sub_ < bl).sum()),
                "task_wilcoxon": _wilcoxon(dt)}
    mb = {}
    for cond in "AB":
        mb[f"all/{cond}"] = grp(lambda r, c=cond: r["cond"] == c)
        for m in ms:
            mb[f"{SHORT[m]}/{cond}"] = grp(lambda r, c=cond, mm=SHORT[m]: r["cond"] == c and r["model"] == mm)
            for tr in "ab":
                mb[f"{SHORT[m]}/{tr}/{cond}"] = grp(lambda r, c=cond, mm=SHORT[m], t_=tr:
                                                    r["cond"] == c and r["model"] == mm and r["tier"] == t_)
    R["blind_matched"] = mb
    R["s0_unconditioned"] = 0.05788156288156288
    # M4: all-games acquisition / conversion (unconditioned scale)
    def split(filt):
        xs = [r for r in rows if filt(r)]
        if not xs:
            return None
        acq = np.array([r["acq"] for r in xs])
        conv = np.array([r["conv"] for r in xs])
        ra = np.array([refacq.get((r["task"], KT[r["tier"]]), np.nan) for r in xs])
        short = ra - acq
        closs = acq - conv
        bt = defaultdict(list)
        for r, a_, c_ in zip(xs, short, closs):
            bt[r["task"]].append(c_ - a_)
        dt = [float(np.mean(v)) for v in bt.values()]
        bay, own = sum(r["bayes_truth"] for r in xs), sum(r["success"] for r in xs)
        b_only = sum(r["bayes_truth"] and not r["success"] for r in xs)
        o_only = sum(r["success"] and not r["bayes_truth"] for r in xs)
        return {"n": len(xs), "n_mc": int(sum(not r["exact"] for r in xs)), "acq": float(acq.mean()),
                "acq_hi": float(np.mean([r["acq_hi"] for r in xs])), "conv": float(conv.mean()),
                "ref_acq": float(np.nanmean(ra)) if np.isfinite(ra).any() else None,
                "acq_shortfall_vs_ref": float(np.nanmean(short)) if np.isfinite(short).any() else None,
                "conv_loss": float(closs.mean()), "conv_kept_frac": float(conv.mean() / acq.mean()) if acq.mean() else None,
                "task_wilcoxon_convloss_minus_acqshort": _wilcoxon(dt) if np.isfinite(short).any() else None,
                "bayes_truth": int(bay), "own_success": int(own), "bayes_only": int(b_only), "own_only": int(o_only),
                "bayes_vs_own_p": float(binomtest(b_only, b_only + o_only, 0.5).pvalue) if b_only + o_only else 1.0,
                "bayes_truth_ci95": wilson(bay, len(xs)), "own_ci95": wilson(own, len(xs))}
    sp = {}
    for cond in "AB":
        sp[f"all/{cond}"] = split(lambda r, c=cond: r["cond"] == c)
        for tr in "ab":
            sp[f"all/{tr}/{cond}"] = split(lambda r, c=cond, t_=tr: r["cond"] == c and r["tier"] == t_)
            for m in ms:
                sp[f"{SHORT[m]}/{tr}/{cond}"] = split(lambda r, c=cond, mm=SHORT[m], t_=tr:
                                                      r["cond"] == c and r["model"] == mm and r["tier"] == t_)
        for m in ms:
            sp[f"{SHORT[m]}/{cond}"] = split(lambda r, c=cond, mm=SHORT[m]: r["cond"] == c and r["model"] == mm)
        sp[f"exact/{cond}"] = split(lambda r, c=cond: r["cond"] == c and r["exact"])
        sp[f"mc/{cond}"] = split(lambda r, c=cond: r["cond"] == c and not r["exact"])
    R["split_all_games"] = sp
    # M3: posterior-expected acquisition of each B/A cell against the reference on the same tasks (paired per task)
    pe = []
    for tr, K in (("a", 4), ("b", 3)):
        for m in ms:
            for cond in "AB":
                xs = {r["task"]: r for r in rows if r["model"] == SHORT[m] and r["tier"] == tr and r["cond"] == cond}
                d_ = [xs[t]["acq"] - refacq[(t, K)] for t in tids if t in xs and (t, K) in refacq]
                if not d_:
                    continue
                pe.append({"tier": tr, "K": K, "model": SHORT[m], "cond": cond, "n": len(d_),
                           "acq": float(np.mean([xs[t]["acq"] for t in tids if t in xs])),
                           "ref_acq": float(np.mean([refacq[(t, K)] for t in tids if t in xs])),
                           "mean_diff": float(np.mean(d_)), **_wilcoxon(d_)})
        bp = [x for x in pe if x["tier"] == tr and x["cond"] == "B"]
        for x, ph in zip(bp, holm([x["p"] for x in bp])):
            x["p_holm_B_cells"] = ph
    R["vs_reference_posterior"] = pe
    R["_rev2"] = rev2(rows, P, post, gp, tids, ms)
    return R


# ==================================================================== round-2 revision analyses (review R2)
def rev2(rows, P, post, gp, tids, ms):
    """R2 item 1: the feasibility-conditioned scale next to the uniform-on-C scale; item 2: Monte Carlo clamp and
    exact validation; item 4: task-level test of 'Bayes design on A data vs own'.

    Conditioned scale: a posterior quantity divided by the feasible fraction f of the consistent set C (true worlds are
    drawn from feasible worlds only).  f is exact (f_C) for games with |C| <= 1000 and, for the Monte Carlo games, the
    feasible fraction of the 60-world stage-A sample (f_hat_A; unbiased but noisy).  The Bayes argmax is the same on
    both scales.  Reference: exact conditioned value where exact, acq_uncond / f_hat_A otherwise (all 20 tasks).
    """
    R = {"scale_note": "cond = uncond / f; f = f_C (exact games) or f_hat_A (MC games, 60-world stage-A sample)"}
    gq = {}
    for r in rows:
        k = (r["player"], r["task"])
        pr, x = post[k], gp[k]
        f = pr["f_C"] if r["exact"] else x["f_hat_A"]
        r["f"] = f
        r["acq_c"] = r["acq"] / f if f > 0 else float("nan")
        r["conv_c"] = r["conv"] / f if f > 0 else float("nan")
        r["blind_c"] = r["blind"] / f if f > 0 else float("nan")
        r["clamped"] = (not r["exact"]) and r["conv"] > x["mc_out"]
        gq[k] = r
    R["n_f_zero"] = int(sum(not r["f"] > 0 for r in rows))
    ref_u, ref_c, ref_f = {}, {}, {}
    for rr in P["ref"]:
        for K in ("3", "4"):
            v = rr["K"][K]
            ref_u[(rr["instance"], int(K))] = v["acq_uncond"]
            if v.get("acq_exact"):
                ref_c[(rr["instance"], int(K))] = v["acq"]
                ref_f[(rr["instance"], int(K))] = v["f_C"]
            else:
                ref_c[(rr["instance"], int(K))] = v["acq_uncond"] / v["f_hat_A"]
                ref_f[(rr["instance"], int(K))] = v["f_hat_A"]
    R["reference"] = {str(K): {"post_uncond": float(np.mean([ref_u[(t, K)] for t in tids])),
                               "post_cond": float(np.mean([ref_c[(t, K)] for t in tids])),
                               "mean_f": float(np.mean([ref_f[(t, K)] for t in tids])),
                               "n_exact": int(sum(bool(rr["K"][str(K)].get("acq_exact")) for rr in P["ref"])),
                               "realised": float(np.mean([rr["K"][str(K)]["ref_success"] for rr in P["ref"]]))}
                      for K in (3, 4)}
    # per cell, both scales against the reference (paired per task, Wilcoxon over tasks, Holm over the 5 B cells)
    pe = []
    for tr, K in (("a", 4), ("b", 3)):
        for m in ms:
            for cond in "AB":
                xs = {r["task"]: r for r in rows if r["model"] == SHORT[m] and r["tier"] == tr and r["cond"] == cond}
                ts = [t for t in tids if t in xs]
                if not ts:
                    continue
                du = [xs[t]["acq"] - ref_u[(t, K)] for t in ts]
                dc = [xs[t]["acq_c"] - ref_c[(t, K)] for t in ts]
                pe.append({"tier": tr, "K": K, "model": SHORT[m], "cond": cond, "n": len(ts),
                           "acq_uncond": float(np.mean([xs[t]["acq"] for t in ts])),
                           "ref_uncond": float(np.mean([ref_u[(t, K)] for t in ts])),
                           "acq_cond": float(np.mean([xs[t]["acq_c"] for t in ts])),
                           "ref_cond": float(np.mean([ref_c[(t, K)] for t in ts])),
                           "mean_f": float(np.mean([xs[t]["f"] for t in ts])),
                           "conv_cond": float(np.mean([xs[t]["conv_c"] for t in ts])),
                           "realised": float(np.mean([xs[t]["success"] for t in ts])),
                           "test_uncond": _wilcoxon(du), "test_cond": _wilcoxon(dc)})
        for sc in ("test_uncond", "test_cond"):
            bp = [x for x in pe if x["tier"] == tr and x["cond"] == "B"]
            for x, ph in zip(bp, holm([x[sc]["p"] for x in bp])):
                x[sc]["p_holm_B_cells"] = ph
    R["vs_reference_both_scales"] = pe
    # calibration of the conditioned scale against realized success
    cal = {}
    for cond in "AB":
        for lab, filt in (("all", lambda r: True), ("exact", lambda r: r["exact"]), ("mc", lambda r: not r["exact"])):
            xs = [r for r in rows if r["cond"] == cond and filt(r)]
            cal[f"{cond}/{lab}"] = {"n": len(xs), "conv_cond": float(np.nanmean([r["conv_c"] for r in xs])),
                                    "conv_uncond": float(np.mean([r["conv"] for r in xs])),
                                    "realised": float(np.mean([r["success"] for r in xs])),
                                    "acq_cond": float(np.nanmean([r["acq_c"] for r in xs])),
                                    "acq_uncond": float(np.mean([r["acq"] for r in xs])),
                                    "blind_cond": float(np.nanmean([r["blind_c"] for r in xs])),
                                    "mean_f": float(np.mean([r["f"] for r in xs]))}
    R["calibration_cond"] = cal
    # conditioned versions of the pooled split (for the text)
    sp = {}
    for cond in "AB":
        for tr in ("a", "b", None):
            xs = [r for r in rows if r["cond"] == cond and (tr is None or r["tier"] == tr)]
            K = {"a": 4, "b": 3}.get(tr)
            ra = [ref_c[(r["task"], KT[r["tier"]])] for r in xs]
            short = [a - r["acq_c"] for a, r in zip(ra, xs)]
            closs = [r["acq_c"] - r["conv_c"] for r in xs]
            bt = defaultdict(list)
            for r, a_, c_ in zip(xs, short, closs):
                bt[r["task"]].append(c_ - a_)
            sp[f"{cond}/{tr or 'all'}"] = {"acq_cond": float(np.nanmean([r["acq_c"] for r in xs])),
                                          "conv_cond": float(np.nanmean([r["conv_c"] for r in xs])),
                                          "ref_acq_cond": float(np.mean(ra)), "K": K,
                                          "acq_shortfall_cond": float(np.mean(short)),
                                          "conv_loss_cond": float(np.mean(closs)),
                                          "conv_kept_frac_cond": float(np.mean([r["conv_c"] for r in xs]) /
                                                                       np.mean([r["acq_c"] for r in xs])),
                                          "task_wilcoxon_convloss_minus_acqshort":
                                              _wilcoxon([float(np.mean(v)) for v in bt.values()])}
    R["split_cond"] = sp
    # MC clamp (acquisition set to the submitted design's value when the MC estimate falls below it)
    R["mc_clamp"] = {cond: {"n_mc": int(sum((not r["exact"]) for r in rows if r["cond"] == cond)),
                            "n_clamped": int(sum(r["clamped"] for r in rows if r["cond"] == cond))} for cond in "AB"}
    R["mc_clamp"]["per_cell_B"] = {f"{SHORT[m]}/{tr}": {"n_mc": int(sum((not r["exact"]) for r in rows if r["cond"] == "B"
                                                                      and r["model"] == SHORT[m] and r["tier"] == tr)),
                                                       "n_clamped": int(sum(r["clamped"] for r in rows if r["cond"] == "B"
                                                                            and r["model"] == SHORT[m] and r["tier"] == tr))}
                                   for m in ms for tr in "ab"}
    # item 4: Bayes design on A players' own data vs their own designs, per task (10 A games per task)
    for lab, filt in (("all", lambda r: True), ("exact", lambda r: r["exact"])):
        bt, ot = defaultdict(int), defaultdict(int)
        for r in rows:
            if r["cond"] == "A" and filt(r):
                bt[r["task"]] += r["bayes_truth"]
                ot[r["task"]] += r["success"]
        d = [bt[t] - ot[t] for t in tids]
        R[f"bayes_vs_own_A_tasks_{lab}"] = {"bayes_per_task": [bt[t] for t in tids], "own_per_task": [ot[t] for t in tids],
                                            "bayes": int(sum(bt.values())), "own": int(sum(ot.values())),
                                            "sign": _sign(d), "wilcoxon": _wilcoxon(d),
                                            "diff_ci95_task_boot": _boot(lambda i: float(np.sum(np.array(d)[i])) /
                                                                          max(1, sum(1 for r in rows if r["cond"] == "A" and filt(r))), len(tids))}
    # item 2: validation of the Monte Carlo estimator on exact games (p2c_r2_mccheck.py)
    mp_ = os.path.join(OUT, "analysis", "hydraulics", "p2c_r2_mccheck.json")
    if os.path.exists(mp_):
        R["mc_validation"] = json.load(open(mp_)).get("summary")
    return R


if __name__ == "__main__":
    main()
