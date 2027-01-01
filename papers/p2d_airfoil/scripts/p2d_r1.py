#!/usr/bin/env python3
"""P2d round-1 revision analyses (reviews/p2d/round1/R1.md): derived numbers -> ../numbers_r1.json and the
accepted-specification figure ../figs/fig_p2d_specs.pdf.  No XFOIL (library model and deposited logs only), except
that it reads the outputs of exp/eng/airfoil_bez/r1_prior.py and r1_regrade.py when present.

  p2d_r1.py            all of the below
M2  posterior-expected success per cell: mean over the 20 tasks of s_post (success probability of the submitted design
    over the worlds consistent with the player's own observations, graded by live XFOIL) = E[success | observations];
    paired-t and Student-t 95% intervals; ratio to the set ceiling; the decision-greedy reference's posterior success
    on the same tasks; exact paired sign-flip permutation tests on per-task s_post (A vs B per model; model pairs per
    tier x condition; each cell vs the reference), Holm-corrected as in the paper.
M1  games whose submitted design beats the library Bayes converter on the player's own data (s_post > s_post_lib);
    power of the ceiling test; (r1_prior.json) games / tasks whose submitted design beats the library blind value.
M3  signed conversion loss acq - conv; the decision-greedy reference's realised information on the set, its expected
    Shannon information (policy tree) and its min-entropy leakage log2(#reachable outcomes).
M4  accepted-specification distribution (300 prior specs per tier, 20 evaluation specs): quantiles, shares; the
    K = 0 rung of the prior ladder against the Poisson-binomial distribution of the blind design's realised success.
M5  lift-margin failures conditional on the lift window; exclusive failure attribution.
M7  success by position of the task in its session.
"""
import collections
import itertools
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p2d_paper as PP  # noqa: E402
import numpy as np  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

PAPER, P2X, AB, REV, FIGS = PP.PAPER, PP.P2X, PP.AB, PP.REV, PP.FIGS
MODELS, SHORT = PP.MODELS, PP.SHORT
AN = os.path.join(P2X, "out", "analysis", "airfoil")


def tci(x, z=None):
    x = np.asarray(x, float)
    n = len(x)
    m = float(x.mean())
    if n < 2:
        return m, m, m
    from scipy import stats as st
    h = st.t.ppf(0.975, n - 1) * x.std(ddof=1) / math.sqrt(n)
    return m, m - h, m + h


_SIGNS = {}


def _signs(n):
    if n not in _SIGNS:
        idx = np.arange(2 ** n, dtype=np.int64)[:, None]
        _SIGNS[n] = (1 - 2 * ((idx >> np.arange(n)) & 1)).astype(np.float32)
    return _SIGNS[n]


def signflip_p(d):
    """Exact two-sided paired sign-flip permutation p-value for mean(d) = 0 (all 2^n sign patterns, zeros dropped)."""
    d = np.asarray(d, float)
    d = d[np.abs(d) > 1e-12]
    n = len(d)
    if n == 0:
        return 1.0
    obs = abs(d.sum())
    tot = np.abs(_signs(n) @ d.astype(np.float32))
    return float(np.mean(tot >= obs - 1e-6))


def holm(ps):
    ps = np.asarray(ps, float)
    o = np.argsort(ps)
    m = len(ps)
    adj = np.empty(m)
    run = 0.0
    for r, i in enumerate(o):
        run = max(run, (m - r) * ps[i])
        adj[i] = min(1.0, run)
    return adj.tolist()


def pbinom_tail(p, k):
    """P(X >= k) for X a sum of independent Bernoulli(p_j)."""
    dist = np.zeros(len(p) + 1)
    dist[0] = 1.0
    for q in p:
        dist[1:] = dist[1:] * (1 - q) + dist[:-1] * q
        dist[0] *= (1 - q)
    return float(dist[k:].sum())


def main():
    R, G, T, SR, subs, exps, pm = PP.load()
    N = {}
    # ---------------------------------------------------------------- M2
    cell = {}
    for tier, (tk, pre, K) in PP.TIERS.items():
        ts = sorted(t for t in T if t.startswith(pre))
        ref_post = {t: SR[t]["bayes_decision_post"][K] for t in ts}
        ceil = float(np.mean([min(1, 5 ** K * T[t]["s0"]) for t in ts]))
        N[f"{tier}_ref_post_mean"] = float(np.mean(list(ref_post.values())))
        N[f"{tier}_ref_post_ratio"] = N[f"{tier}_ref_post_mean"] / ceil
        N[f"{tier}_ceiling"] = ceil
        for m in MODELS:
            for cond in "AB":
                gs = {g["task"]: g for g in G if g["tier"] == tier and g["model"] == m and g["cond"] == cond}
                x = [gs[t]["s_post"] for t in ts]
                mu, lo, hi = tci(x)
                d = [gs[t]["s_post"] - ref_post[t] for t in ts]
                cell[(tier, m, cond)] = x
                N.setdefault("cells", {})[f"{tier}_{SHORT[m]}_{cond}"] = dict(
                    k=sum(gs[t]["success"] for t in ts), s_post=mu, ci=[lo, hi], ratio=mu / ceil,
                    sd=float(np.std(x, ddof=1)), se_post=float(np.std(x, ddof=1) / math.sqrt(len(x))),
                    se_binary=float(math.sqrt(max(1e-9, np.mean([gs[t]["success"] for t in ts]) *
                                                  (1 - np.mean([gs[t]["success"] for t in ts])) / len(ts)))),
                    vs_ref_diff=float(np.mean(d)), vs_ref_p=signflip_p(d),
                    acq=float(np.mean([gs[t]["s_post_lib"] for t in ts])),
                    loss=float(np.mean([gs[t]["s_post_lib"] - gs[t]["s_post"] for t in ts])),
                    n_neg_loss=sum(gs[t]["s_post"] > gs[t]["s_post_lib"] + 1e-12 for t in ts),
                    I=float(np.mean([gs[t]["I_bits"] for t in ts])))
        # variance ratio, pooled over cells
    vr = []
    for key, c in N["cells"].items():
        if c["se_binary"] > 1e-4:
            vr.append((c["se_post"] / c["se_binary"]) ** 2)
    N["var_ratio_median"] = float(np.median(vr))
    # A vs B per model on s_post
    ab = []
    for tier in PP.TIERS:
        ps = []
        rows = []
        for m in MODELS:
            d = np.array(cell[(tier, m, "B")]) - np.array(cell[(tier, m, "A")])
            p = signflip_p(d)
            ps.append(p)
            rows.append(dict(tier=tier, model=SHORT[m], diff=float(d.mean()), p=p))
        for r, ph in zip(rows, holm(ps)):
            r["p_holm"] = ph
        ab += rows
    N["a_vs_b_spost"] = ab
    # model contrasts on s_post
    con = []
    for tier in PP.TIERS:
        for cond in "AB":
            ps, rows = [], []
            for m1, m2 in itertools.combinations(MODELS, 2):
                d = np.array(cell[(tier, m2, cond)]) - np.array(cell[(tier, m1, cond)])
                p = signflip_p(d)
                ps.append(p)
                rows.append(dict(tier=tier, cond=cond, m1=SHORT[m1], m2=SHORT[m2], diff=float(d.mean()), p=p))
            for r, ph in zip(rows, holm(ps)):
                r["p_holm"] = ph
            con += rows
    N["contrasts_spost_sig"] = [r for r in con if r["p_holm"] < 0.05]
    N["n_contrasts_spost_sig"] = len(N["contrasts_spost_sig"])
    N["n_contrasts_spost_sig_nonhaiku"] = sum(1 for r in N["contrasts_spost_sig"]
                                              if "haiku" not in r["m1"] and "haiku" not in r["m2"])
    N["contrasts_spost_sig_nonhaiku"] = [r for r in N["contrasts_spost_sig"]
                                         if "haiku" not in r["m1"] and "haiku" not in r["m2"]]
    # pooled per tier x condition (all models)
    for tier in PP.TIERS:
        for cond in "AB":
            gs = [g for g in G if g["tier"] == tier and g["cond"] == cond]
            N[f"pool_{tier}_{cond}"] = dict(acq=float(np.mean([g["s_post_lib"] for g in gs])),
                                            conv=float(np.mean([g["s_post"] for g in gs])),
                                            I=float(np.mean([g["I_bits"] for g in gs])))
    # ---------------------------------------------------------------- M1
    beat = [g for g in G if g["s_post"] > g["s_post_lib"] + 1e-12]
    N["n_beat_lib_bayes"] = len(beat)
    N["n_beat_lib_bayes_tier"] = {t: sum(g["tier"] == t for g in beat) for t in PP.TIERS}
    N["max_beat_lib_bayes"] = float(max(g["s_post"] - g["s_post_lib"] for g in beat))
    N["n_beat_lib_bayes_success"] = sum(g["success"] for g in beat)
    # power of the ceiling test (hard set): smallest k with P(X >= k) < 0.05 under the per-task ceilings
    ph = [min(1, 5 * T[t]["s0"]) for t in sorted(T) if t.startswith("bh")]
    N["ceiling_k_needed"] = next(k for k in range(21) if pbinom_tail(ph, k) < 0.05)
    # power if the true expected success were the ceiling itself: P(reject) = P(X >= k_needed) under p = ceilings
    N["ceiling_power_at_ceiling"] = pbinom_tail(ph, N["ceiling_k_needed"])
    # if true per-task success were 1.2 x ceiling (continuous blind value ~20% higher)
    N["ceiling_power_at_1p2"] = pbinom_tail([min(1, 1.2 * p) for p in ph], N["ceiling_k_needed"])
    pr = os.path.join(AN, "r1_prior.json")
    if os.path.exists(pr):
        P = json.load(open(pr))
        N["prior"] = {k: v for k, v in P.items() if k not in ("games", "per_task")}
        N["prior_per_task"] = P["per_task"]
        g = [x for x in P["games"] if x["tier"] == "hard"]
        N["prior_hard_n_games"] = len(g)
        N["prior_hard_max_excess_worlds"] = max(round((x["s_prior"] - x["s0_task"]) * 108) for x in g)
    # ---------------------------------------------------------------- M3: reference information on the set
    sys.path.insert(0, AB)
    import refs as RF
    import world as W
    L = RF.Lib()
    for tier, (tk, pre, K) in PP.TIERS.items():
        ts = sorted(t for t in T if t.startswith(pre))
        Ir, Ish, Imin = [], [], []
        for t in ts:
            spec, wt = T[t]["spec"], int(T[t]["world_index"])
            S = L.success(spec)
            out, log = RF.run_bayes(L, S, wt, "decision", K, np.random.default_rng(0))
            ag = RF.Bayes(L, S, "decision", None)
            for (q, si, a), sym in log:
                ag.observe(ag.Emeta.index((q, si, a)), sym)
            Ir.append(math.log2(W.NW / int((ag.post > 0).sum())))
            # policy tree (deterministic tie-break, rng None): Shannon info and number of reachable outcomes
            ag2 = RF.Bayes(L, S, "decision", None)
            probs = []

            def rec(post, depth, mass):
                if depth == K:
                    probs.append(mass)
                    return
                ag2.post = post
                e = ag2.choose()
                row = ag2.E[e]
                for sym in np.unique(row[post > 0]):
                    p2 = post * (row == sym)
                    mm = p2.sum()
                    rec(p2 / mm, depth + 1, mass * mm)
            rec(np.ones(W.NW) / W.NW, 0, 1.0)
            p = np.array(probs)
            Ish.append(float(-(p * np.log2(p)).sum()))
            Imin.append(math.log2(len(p)))
        N[f"{tier}_ref_I_realised"] = float(np.mean(Ir))
        N[f"{tier}_ref_I_shannon"] = float(np.mean(Ish))
        N[f"{tier}_ref_I_minentropy"] = float(np.mean(Imin))
        N[f"{tier}_ref_n_outcomes_mean"] = float(np.mean([2 ** x for x in Imin]))
    # ---------------------------------------------------------------- M4
    RT = json.load(open(os.path.join(AB, "out", "references_tasks.json")))
    specs = {}
    for tier, (tk, pre, K) in PP.TIERS.items():
        pri = [r["spec"] for r in RT[tier]]
        ev = [T[t]["spec"] for t in sorted(T) if t.startswith(pre)]
        specs[tier] = (pri, ev)
        lo, hi = W.TIERS[tier]["rho"]

        def sh(xs, f):
            return float(np.mean([f(x) for x in xs]))
        N[f"spec_{tier}"] = dict(
            prior_cl_ge_073=sh(pri, lambda s: s["cl_target"] >= 0.73), eval_cl_ge_073=sh(ev, lambda s: s["cl_target"] >= 0.73),
            prior_cl_median=float(np.median([s["cl_target"] for s in pri])), eval_cl_median=float(np.median([s["cl_target"] for s in ev])),
            prior_rho_median=float(np.median([s["rho"] for s in pri])), eval_rho_median=float(np.median([s["rho"] for s in ev])),
            prior_rho_ge_090=sh(pri, lambda s: s["rho"] >= 0.90 - 1e-9), eval_rho_ge_090=sh(ev, lambda s: s["rho"] >= 0.90 - 1e-9),
            prior_rho_ge_098=sh(pri, lambda s: s["rho"] >= 0.98 - 1e-9), eval_rho_ge_098=sh(ev, lambda s: s["rho"] >= 0.98 - 1e-9),
            prior_cm_median=float(np.median([s["cm_max"] for s in pri])), eval_cm_median=float(np.median([s["cm_max"] for s in ev])),
            prior_tmin_mean=sh(pri, lambda s: s["t_min"]), eval_tmin_mean=sh(ev, lambda s: s["t_min"]),
            prior_tmin_013=sh(pri, lambda s: s["t_min"] >= 0.13 - 1e-9), eval_tmin_013=sh(ev, lambda s: s["t_min"] >= 0.13 - 1e-9),
            raw_rho_ge_090=float((0.94 - 0.895) / (0.94 - 0.86)) if tier == "hard" else None)
        # K = 0 rung: realised blind success on the 300 prior specs vs its Poisson-binomial distribution
        p0 = [r["s0"] for r in RT[tier]]
        k0 = sum(bool(r["blind_ok"]) for r in RT[tier])
        N[f"ladder0_{tier}"] = dict(k=k0, n=len(p0), realised=k0 / len(p0), expected=float(np.mean(p0)),
                                    sd=float(math.sqrt(sum(q * (1 - q) for q in p0)) / len(p0)),
                                    z=float((k0 / len(p0) - np.mean(p0)) / (math.sqrt(sum(q * (1 - q) for q in p0)) / len(p0))),
                                    p_upper=pbinom_tail(p0, k0), p_two=min(1.0, 2 * min(pbinom_tail(p0, k0), 1 - pbinom_tail(p0, k0 + 1))),
                                    dec_post_K1=float(np.mean([r["bayes_decision_post"][1] for r in RT[tier]])),
                                    dec_realised_K1=float(np.mean([r["bayes_decision"][1] for r in RT[tier]])))
    # figure: accepted-spec distributions
    fig, axs = plt.subplots(2, 4, figsize=(7.2, 3.3))
    keys = [("cl_target", "target lift $C_l^*$"), ("rho", "drag ratio $\\rho$"), ("cm_max", "moment cap $c_m^{\\max}$"),
            ("t_min", "min. thickness $t_{\\min}$")]
    for i, tier in enumerate(PP.TIERS):
        pri, ev = specs[tier]
        lo, hi = W.TIERS[tier]["rho"]
        for j, (k, lab) in enumerate(keys):
            ax = axs[i, j]
            rngs = {"cl_target": (0.445, 0.855, 0.01 * 4), "rho": (lo - 0.005, hi + 0.005, 0.01),
                    "cm_max": (0.0475, 0.1025, 0.005), "t_min": (0.095, 0.135, 0.01)}[k]
            bins = np.arange(rngs[0], rngs[1] + 1e-9, rngs[2])
            ax.hist([s[k] for s in pri], bins=bins, density=True, color="0.75", label="300 accepted prior specs")
            ax.hist([s[k] for s in ev], bins=bins, density=True, histtype="step", color="C3", lw=1.2,
                    label="20 evaluation specs")
            ax.axhline(1 / (rngs[1] - rngs[0]), color="k", ls=":", lw=0.8, label="stated prior (uniform)")
            ax.set_yticks([])
            if i == 1:
                ax.set_xlabel(lab)
            if j == 0:
                ax.set_ylabel(f"{tier} tier\n(density)")
    axs[0, 0].legend(fontsize=5, loc="upper left", frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig_p2d_specs.pdf"), bbox_inches="tight")
    plt.close(fig)
    # ---------------------------------------------------------------- M5
    for tier in PP.TIERS:
        fails = [g for g in G if g["tier"] == tier and not g["success"]]
        lm = [g for g in fails if not g["checks"]["stall_margin_ok"]]
        N[f"liftmargin_{tier}"] = dict(n=len(lm), below_window=sum(1 for g in lm if not g["checks"]["cl_ok"]),
                                       in_window=sum(1 for g in lm if g["checks"]["cl_ok"]))
        # exclusive attribution: lift window first, then drag, moment, lift margin, geometry
        order = [("cl_ok", "lift window"), ("cd_ok", "drag cap"), ("cm_ok", "moment cap"),
                 ("stall_margin_ok", "lift margin"), ("t_ok", "thickness")]
        for cond in "AB":
            fs = [g for g in fails if g["cond"] == cond]
            att = collections.Counter()
            inwin = [g for g in fs if g["checks"]["cl_ok"]]
            for g in fs:
                for k, lab in order:
                    if not g["checks"][k]:
                        att[lab] += 1
                        break
            N[f"failattr_{tier}_{cond}"] = dict(n_fail=len(fs), first=dict(att), n_inwin=len(inwin),
                                               inwin=dict(cd=sum(not g["checks"]["cd_ok"] for g in inwin),
                                                          cm=sum(not g["checks"]["cm_ok"] for g in inwin),
                                                          lm=sum(not g["checks"]["stall_margin_ok"] for g in inwin),
                                                          t=sum(not g["checks"]["t_ok"] for g in inwin)),
                                               cl=sum(not g["checks"]["cl_ok"] for g in fs),
                                               cl_low=sum(1 for g in fs if not g["checks"]["cl_ok"] and
                                                          subs_cl(subs, g) < T[g["task"]]["spec"]["cl_target"]))
    # ---------------------------------------------------------------- M7: position in session
    order = collections.defaultdict(list)
    for line in open(os.path.join(REV, "referee_log.jsonl")):
        r = json.loads(line)
        if r.get("endpoint") == "/submit" and r.get("counted") and r["player"] in pm:
            order[r["player"]].append((r["ts"], r["task"], bool(r["result"]["success"])))
    pos = collections.defaultdict(list)
    posA = collections.defaultdict(list)
    gpost = {(g["player"], g["task"]): g["s_post"] for g in G}
    for pid, lst in order.items():
        lst.sort()
        cond = pm[pid][1]
        for i, (ts, t, ok) in enumerate(lst):
            if cond == "B":
                pos["first5" if i < 5 else "last5"].append((ok, gpost[(pid, t)]))
                pos["first5" if i < 5 else "last5"]
            else:
                posA["first" if i == 0 else "later"].append((ok, gpost[(pid, t)]))
            if cond == "B" and i < 5:
                pos["B_pos_le5_all"].append((ok, gpost[(pid, t)]))
    N["position_B"] = {k: dict(n=len(v), s=float(np.mean([a for a, b in v])), s_post=float(np.mean([b for a, b in v])))
                       for k, v in pos.items()}
    N["position_A"] = {k: dict(n=len(v), s=float(np.mean([a for a, b in v])), s_post=float(np.mean([b for a, b in v])))
                       for k, v in posA.items()}
    # B restricted to the first five tasks of each session vs A (same number of feedback opportunities)
    # ---------------------------------------------------------------- M6 (from r1_regrade.json)
    rg = os.path.join(AN, "r1_regrade.json")
    if os.path.exists(rg):
        Rg = json.load(open(rg))
        N["regrade"] = Rg["summary"]
        rows = Rg["rows"]
        dcd = [abs(r["grades"][p]["cd"] / r["grades"]["160"]["cd"] - 1) for r in rows for p in ("200", "240")
               if r["grades"][p].get("cd") and r["grades"]["160"].get("cd")]
        dcl = [abs(r["grades"][p]["cl"] - r["grades"]["160"]["cl"]) for r in rows for p in ("200", "240")
               if r["grades"][p].get("cl") is not None and r["grades"]["160"].get("cl") is not None]
        N["regrade_dcd_median"], N["regrade_dcd_max"] = float(np.median(dcd)), float(np.max(dcd))
        N["regrade_dcl_median"], N["regrade_dcl_max"] = float(np.median(dcl)), float(np.max(dcl))
        N["regrade_dcd_p90"], N["regrade_dcl_p90"] = float(np.percentile(dcd, 90)), float(np.percentile(dcl, 90))
        # cell-level effect: success counts per cell under 200 / 240 panels (others unchanged)
        key = {(g["player"], g["task"]): (g["tier"], SHORT[g["model"]], g["cond"]) for g in G}
        ch = collections.defaultdict(lambda: {"200": 0, "240": 0})
        for r in rows:
            c = key[(r["player"], r["task"])]
            for p in ("200", "240"):
                if r[f"flip_{p}"]:
                    ch["_".join(c)][p] += 1 if r["grades"][p]["success"] else -1
        N["regrade_cell_changes"] = dict(ch)
    json.dump(N, open(os.path.join(PAPER, "numbers_r1.json"), "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in N.items() if k not in ("cells", "prior_per_task")}, indent=1, default=float)[:9000])
    for k, c in N["cells"].items():
        print(k, c["k"], round(c["s_post"], 3), [round(x, 3) for x in c["ci"]], round(c["ratio"], 2),
              round(c["vs_ref_diff"], 3), round(c["vs_ref_p"], 3), "neg", c["n_neg_loss"])


def extra():
    """Sensitivity of the model / A-B contrasts to S1/S2 (minor 3), NC observations (minor 4), medium experiment
    shapes; appended to numbers_r1.json."""
    from scipy.stats import binomtest
    R, G, T, SR, subs, exps, pm = PP.load()
    N = json.load(open(os.path.join(PAPER, "numbers_r1.json")))
    out = {}
    for tag, drop in (("S1", {"a3bB2"}), ("S2", {"a3bB2", "a5bB2"})):
        dropped = {(g["task"]) for g in G if g["player"] in drop}
        res = {}
        for kind in ("mcnemar", "spost"):
            sig = []
            for tier in PP.TIERS:
                ts = sorted(t for t in T if t.startswith(PP.TIERS[tier][1]))
                cellv = {}
                for m in MODELS:
                    for cond in "AB":
                        gs = {g["task"]: g for g in G if g["tier"] == tier and g["model"] == m and g["cond"] == cond}
                        cellv[(m, cond)] = gs
                fam = []
                for cond in "AB":
                    ps, rows = [], []
                    for m1, m2 in itertools.combinations(MODELS, 2):
                        a, b = cellv[(m1, cond)], cellv[(m2, cond)]
                        use = [t for t in ts if not ((a[t]["player"] in drop or b[t]["player"] in drop) and t in dropped)]
                        if kind == "mcnemar":
                            o1 = sum(a[t]["success"] and not b[t]["success"] for t in use)
                            o2 = sum(b[t]["success"] and not a[t]["success"] for t in use)
                            p = binomtest(o1, o1 + o2, 0.5).pvalue if o1 + o2 else 1.0
                        else:
                            p = signflip_p([b[t]["s_post"] - a[t]["s_post"] for t in use])
                        ps.append(p)
                        rows.append((tier, cond, SHORT[m1], SHORT[m2]))
                    for r, ph in zip(rows, holm(ps)):
                        if ph < 0.05:
                            sig.append(r)
                # A vs B
                ps, rows = [], []
                for m in MODELS:
                    a, b = cellv[(m, "A")], cellv[(m, "B")]
                    use = [t for t in ts if not (b[t]["player"] in drop)]
                    if kind == "mcnemar":
                        o1 = sum(a[t]["success"] and not b[t]["success"] for t in use)
                        o2 = sum(b[t]["success"] and not a[t]["success"] for t in use)
                        p = binomtest(o1, o1 + o2, 0.5).pvalue if o1 + o2 else 1.0
                    else:
                        p = signflip_p([b[t]["s_post"] - a[t]["s_post"] for t in use])
                    ps.append(p)
                    rows.append((tier, "AB", SHORT[m]))
                for r, ph in zip(rows, holm(ps)):
                    if ph < 0.05:
                        sig.append(r)
            res[kind] = dict(n_sig=len(sig), sig=sig)
        out[tag] = res
    N["sens_contrasts"] = out
    # NC observations
    nc = [(g["player"], g["task"], g["success"]) for g in G if "NC" in [str(x) for x in g["symbols"]]]
    N["nc_observed"] = nc
    # medium: both experiments on the same shape?
    same = 0
    n2 = 0
    for (t, m, c), ex in exps.items():
        if t.startswith("bm") and len(ex) == 2:
            n2 += 1
            k = [tuple(round(float(e[x]), 6) for x in ("c1", "c2", "c3", "r_le", "b2", "b3", "b4", "te")) for e in ex]
            same += k[0] == k[1]
    N["medium_two_exp_same_shape"] = [same, n2]
    N["medium_two_exp_both_cl"] = sum(1 for (t, m, c), ex in exps.items() if t.startswith("bm") and len(ex) == 2
                                      and all(e["quantity"] == "cl" for e in ex))
    json.dump(N, open(os.path.join(PAPER, "numbers_r1.json"), "w"), indent=1, default=float)
    print(json.dumps({k: N[k] for k in ("sens_contrasts", "nc_observed", "medium_two_exp_same_shape",
                                         "medium_two_exp_both_cl")}, indent=0, default=float))


def regrade():
    """M6: grade stability summary from r1_regrade.json -> numbers_r1.json (key regrade_*)."""
    R, G, T, SR, subs, exps, pm = PP.load()
    N = json.load(open(os.path.join(PAPER, "numbers_r1.json")))
    Rg = json.load(open(os.path.join(AN, "r1_regrade.json")))
    rows = Rg["rows"]
    N["regrade"] = Rg["summary"]
    dcd = [abs(r["grades"][p]["cd"] / r["grades"]["160"]["cd"] - 1) for r in rows for p in ("200", "240")
           if r["grades"][p].get("cd") and r["grades"]["160"].get("cd")]
    dcl = [abs(r["grades"][p]["cl"] - r["grades"]["160"]["cl"]) for r in rows for p in ("200", "240")
           if r["grades"][p].get("cl") is not None and r["grades"]["160"].get("cl") is not None]
    N["regrade_dcd"] = dict(median=float(np.median(dcd)), p90=float(np.percentile(dcd, 90)), max=float(np.max(dcd)))
    N["regrade_dcl"] = dict(median=float(np.median(dcl)), p90=float(np.percentile(dcl, 90)), max=float(np.max(dcl)))
    key = {(g["player"], g["task"]): (g["tier"], SHORT[g["model"]], g["cond"]) for g in G}
    flips = collections.defaultdict(lambda: {"200": 0, "240": 0})
    det = []
    for r in rows:
        c = "_".join(key[(r["player"], r["task"])])
        for p in ("200", "240"):
            if r[f"flip_{p}"]:
                flips[c][p] += 1 if r["grades"][p]["success"] else -1
        if r["flip_200"] or r["flip_240"]:
            det.append(dict(task=r["task"], player=r["player"], cell=c, logged=r["logged_success"],
                            g200=r["grades"]["200"]["success"], g240=r["grades"]["240"]["success"],
                            why200=r["check_flips_200"], why240=r["check_flips_240"],
                            conv200=r["grades"]["200"]["converged"], conv240=r["grades"]["240"]["converged"]))
    N["regrade_cell_changes"] = dict(flips)
    N["regrade_flip_details"] = det
    N["regrade_n_flip_either"] = len(det)
    N["regrade_n_flip_both"] = sum(1 for x in det if x["g200"] != x["logged"] and x["g240"] != x["logged"])
    N["regrade_n_s2f"] = sum(1 for x in det if x["logged"])
    N["regrade_n_f2s"] = sum(1 for x in det if not x["logged"])
    N["regrade_max_cell_change"] = max((abs(v[p]) for v in flips.values() for p in v), default=0)
    # per-tier realised totals under each discretisation (only the re-graded submissions can change)
    for tier in PP.TIERS:
        base = sum(g["success"] for g in G if g["tier"] == tier)
        N[f"regrade_total_{tier}"] = {p: base + sum(v[p] for c, v in flips.items() if c.startswith(tier)) for p in ("200", "240")}
        N[f"regrade_total_{tier}"]["160"] = base
    json.dump(N, open(os.path.join(PAPER, "numbers_r1.json"), "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in N.items() if k.startswith("regrade")}, indent=1, default=float))


def subs_cl(subs, g):
    s = subs[(g["task"], g["model"], g["cond"])]
    return s["detail"]["design_point"]["cl"]


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "extra":
        extra()
    elif len(sys.argv) > 1 and sys.argv[1] == "regrade":
        regrade()
    else:
        main()
        extra()
        regrade()
