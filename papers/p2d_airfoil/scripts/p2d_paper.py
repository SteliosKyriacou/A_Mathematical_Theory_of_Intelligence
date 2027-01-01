#!/usr/bin/env python3
"""P2d paper: derived numbers, LaTeX tables and the paper-only figures (everything else is reused from
exp/eng/airfoil_bez/figs and exp/p2x/figs).

  p2d_paper.py stats        -> ../numbers.json, ../tab_*.tex                         (no XFOIL)
  p2d_paper.py figs         -> ../figs/fig_p2d_{success,failmodes,outcomes,experiments}.pdf   (no XFOIL)
  p2d_paper.py worldmap     -> ../figs/fig_p2d_worldmap_<task>.pdf: success of four designs over the 108 worlds
                               (library designs from lib.npz; submitted designs from the campaign analysis cache;
                               missing points by live XFOIL into a scratch cache)
  p2d_paper.py slices TASK  -> exp/p2x/figs/fig_p2d_slices_<task>.pdf (live XFOIL; viz.fig_slices around the
                               best model design of the task)
Inputs: exp/p2x/out/results_final.json, exp/p2x/out/analysis/airfoil/per_game.json, exp/p2x/revealed/p2d/.
"""
import collections
import json
import math
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
HERE = os.path.dirname(os.path.abspath(__file__))
PAPER = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(PAPER))
P2X = os.path.join(REPO, "exp", "p2x")
AB = os.path.join(REPO, "exp", "eng", "airfoil_bez")
sys.path.insert(0, AB)
sys.path.insert(0, P2X)
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

REV = os.path.join(P2X, "revealed", "p2d")
FIGS = os.path.join(PAPER, "figs")
MODELS = ["claude-haiku-4-5", "claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6", "claude-opus-5-5"]
SHORT = {m: m.replace("claude-", "") for m in MODELS}
COL = {m: c for m, c in zip(MODELS, ["#9e9ac8", "#6a51a3", "#2171b5", "#cb181d", "#fd8d3c"])}
CHECKS = ["converged", "cl_ok", "cd_ok", "cm_ok", "off_converged", "stall_margin_ok", "t_ok", "xt_ok", "rle_ok"]
CHECK_LABEL = {"converged": "design pt.\nconverged", "cl_ok": "Cl in\nwindow", "cd_ok": "Cd ≤ ρ·Cd_ref",
               "cm_ok": "|Cm| ≤ cap", "off_converged": "off-design\nconverged", "stall_margin_ok": "lift margin\nat +3°",
               "t_ok": "t_max", "xt_ok": "x_tmax", "rle_ok": "r_le"}
FM_CHECKS = ["cl_ok", "cd_ok", "cm_ok", "stall_margin_ok", "t_ok"]
FM_LABEL = {"cl_ok": "$C_l$\nwindow", "cd_ok": "drag\ncap", "cm_ok": "moment\ncap", "stall_margin_ok": "lift\nmargin",
            "t_ok": "min.\nthickness"}
RE_TEX = {3e5: "$3{\\times}10^5$", 1e6: "$10^6$", 3e6: "$3{\\times}10^6$"}
TIERS = {"hard": ("a", "bh", 1), "medium": ("b", "bm", 2)}
plt.rcParams.update({"font.size": 7, "axes.titlesize": 7, "axes.labelsize": 7, "legend.fontsize": 6,
                     "xtick.labelsize": 6, "ytick.labelsize": 6})


def wilson(k, n, z=1.959964):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def load():
    import run as RUN
    R = json.load(open(os.path.join(P2X, "out", "results_final.json")))
    G = json.load(open(os.path.join(P2X, "out", "analysis", "airfoil", "per_game.json")))
    T = json.load(open(os.path.join(REV, "tasks.json")))["tasks"]
    SR = {r["i"]: r for r in json.load(open(os.path.join(REV, "set_refs.json")))["per_task"]}
    P = RUN.plan(families=["airfoil"])
    pm = {pid: (RUN.CONFIGS[s["config"]][0], s["cond"]) for pid, s in P.items()}
    subs = {}
    for line in open(os.path.join(REV, "referee_log.jsonl")):
        r = json.loads(line)
        if r.get("endpoint") == "/submit" and r.get("counted") and r["player"] in pm:
            m, c = pm[r["player"]]
            subs[(r["task"], m, c)] = dict(player=r["player"], **r["result"])
    exps = collections.defaultdict(list)
    for line in open(os.path.join(REV, "referee_log.jsonl")):
        r = json.loads(line)
        if r.get("endpoint") == "/experiment" and r.get("counted") and r["player"] in pm:
            m, c = pm[r["player"]]
            exps[(r["task"], m, c)].append(dict(r["record"], raw_value=r.get("raw_value")))
    for g in G:
        g["model"], g["cond"] = pm[g["player"]]
    return R, G, T, SR, subs, exps, pm


# ----------------------------------------------------------------------------------------------- stats
def stats():
    R, G, T, SR, subs, exps, pm = load()
    N = {}
    cells = [c for c in R["cells"] if c["family"] == "airfoil"]
    for tier, (tk, pre, K) in TIERS.items():
        ref = R["references"]["airfoil/" + tk]
        N[tier] = dict(K=K, s0=ref["s0"], s0_prior=ref["s0_prior"], ref_set=ref["ref_set"], ref_prior=ref["ref_prior"],
                       ceiling=ref["ceiling"], ceiling_prior=ref["ceiling_prior"], gpbo_set=ref["gpbo_tat_set"],
                       Rmax=min(K * math.log2(5), math.log2(108)))
        ts = sorted(t for t in T if t.startswith(pre))
        s0t = [T[t]["s0"] for t in ts]
        N[tier]["s0_task_min"], N[tier]["s0_task_max"] = min(s0t), max(s0t)
        N[tier]["ceiling_K1_set"] = float(np.mean([min(1, 5 * s) for s in s0t]))
        N[tier]["ceiling_K2_set"] = float(np.mean([min(1, 25 * s) for s in s0t]))
        N[tier]["blind_true_set"] = sum(bool(T[t]["blind_success_true_world"]) for t in ts)
        N[tier]["lib_succ_median"] = float(np.median([T[t]["library_successes_true_world"] for t in ts]))
        N[tier]["lib_succ_min"] = int(min(T[t]["library_successes_true_world"] for t in ts))
        N[tier]["bayes_dec_set_k"] = sum(bool(SR[t]["bayes_decision"][K]) for t in ts)
        N[tier]["bayes_info_set_k"] = sum(bool(SR[t]["bayes_info"][K]) for t in ts)
        N[tier]["bayes_rand_set_k"] = sum(bool(SR[t]["bayes_random"][K]) for t in ts)
        N[tier]["gpbo_tat_set_k"] = sum(bool(SR[t]["gpbo_tat"][K]) for t in ts)
        N[tier]["gpbo_const_set_k"] = sum(bool(SR[t]["gpbo_const"][K]) for t in ts)
        N[tier]["bayes_dec_post_mean"] = float(np.mean([SR[t]["bayes_decision_post"][K] for t in ts]))
        N[tier]["cells"] = {}
        for c in cells:
            if c["tier"] != tk:
                continue
            key = SHORT[c["model"]] + "_" + c["cond"]
            games = [g for g in G if g["tier"] == tier and g["model"] == c["model"] and g["cond"] == c["cond"]]
            fails = [g for g in games if not g["success"]]
            fc = {k: sum(1 for g in fails if g["checks"] and not g["checks"].get(k, True)) for k in CHECKS}
            only_cl = sum(1 for g in fails if g["checks"] and [k for k in CHECKS if not g["checks"][k]] == ["cl_ok"])
            qs = collections.Counter(q for g in games for q in g["quantities"])
            N[tier]["cells"][key] = dict(
                k=c["successes"], n=c["n_tasks"], s=c["s"], ci=c["ci95"], Gamma=c["Gamma"], Gamma_ci=c["Gamma_ci95"],
                eps_set=c["eps_set"], eps_prior=c["eps_prior"], s_over_ceiling=c["s_over_ceiling"],
                exp_per_task=c["mean_experiments"], I_bits=c.get("mean_I_bits"),
                acq=c.get("acq_s_post_bayes"), conv=c.get("conv_s_post_design"),
                usd_task=c["cost_per_task"], out_tok_task=c["output_tokens"] / c["n_tasks"],
                wall_task=c["wall_per_task_s"], fail_checks=fc, n_fail=len(fails), only_cl_fail=only_cl,
                quantities=dict(qs), s_prior_mean=float(np.mean([g["s_prior"] for g in games
                                                                  if g.get("s_prior") is not None]))
                if any(g.get("s_prior") is not None for g in games) else None)
    # pooled per tier x condition and failure modes
    for tier in TIERS:
        for cond in "AB":
            gs = [g for g in G if g["tier"] == tier and g["cond"] == cond]
            fails = [g for g in gs if not g["success"]]
            inwin = [g for g in fails if g["checks"]["cl_ok"]]
            low = [g for g in fails if not g["checks"]["cl_ok"] and
                   subs[(g["task"], g["model"], g["cond"])]["detail"]["design_point"]["cl"] < T[g["task"]]["spec"]["cl_target"]]
            N[tier]["pool_" + cond] = dict(
                k=sum(g["success"] for g in gs), n=len(gs),
                fail_checks={k: sum(1 for g in fails if g["checks"] and not g["checks"][k]) for k in CHECKS},
                n_fail=len(fails), n_cl_low=len(low), n_inwin=len(inwin),
                inwin_checks={k: sum(1 for g in inwin if not g["checks"][k]) for k in CHECKS},
                lm_below=sum(1 for g in low if not g["checks"]["stall_margin_ok"]),
                acq=float(np.mean([g["s_post_lib"] for g in gs])), conv=float(np.mean([g["s_post"] for g in gs])),
                I_bits=float(np.mean([g["I_bits"] for g in gs])))
        gs = [g for g in G if g["tier"] == tier]
        N[tier]["quantities_all"] = dict(collections.Counter(q for g in gs for q in g["quantities"]))
        N[tier]["sym_mismatch"] = sum(g["sym_mismatch"] for g in gs)
        N[tier]["grade_mismatch"] = sum(g["grade_mismatch"] for g in gs)
    # ceiling tests, contrasts, A vs B
    N["ceiling_tests"] = {t["tier"] + "_" + SHORT[t["model"]] + "_" + t["cond"]: dict(k=t["successes"], p=t["p_exceed"],
                                                                     ratio=t["s_over_ceiling"])
                          for t in R["ceiling_tests"] if t["family"] == "airfoil"}
    N["a_vs_b"] = [x for x in R["a_vs_b"] if x.get("family") == "airfoil"]
    N["contrasts_sig"] = [x for x in R["contrasts"] if x.get("family") == "airfoil" and x.get("p_holm", 1) < 0.05]
    N["sensitivity"] = {k: v for k, v in R["sensitivity"].items() if k in ("S1_excluded", "S2_excluded")}
    # costs
    cost = collections.defaultdict(float)
    for c in cells:
        cost[SHORT[c["model"]]] += c["cost_usd"]
    N["cost_by_model"] = dict(cost)
    N["cost_total"] = sum(cost.values())
    N["n_games"] = len(G)
    # quantity table: share of experiments per quantity per model (both tiers, both conditions)
    qtab = {}
    for m in MODELS:
        c = collections.Counter(q for g in G if g["model"] == m for q in g["quantities"])
        qtab[SHORT[m]] = dict(c)
    N["quantities_by_model"] = qtab
    # submitted-design outcome statistics (design-point coefficients from the referee log)
    out = {}
    for tier, (tk, pre, K) in TIERS.items():
        d = []
        for (t, m, c), s in subs.items():
            if not t.startswith(pre):
                continue
            dp = s["detail"]["design_point"]
            sp = T[t]["spec"]
            if dp.get("converged"):
                d.append(dict(dcl=dp["cl"] - sp["cl_target"], cdr=dp["cd"] / s["detail"]["cd_max"]))
        out[tier] = dict(n_conv=len(d), n=sum(1 for k in subs if k[0].startswith(pre)),
                         frac_cl_within_2tol=float(np.mean([abs(x["dcl"]) <= 2 * (0.03 if tier == "hard" else 0.05)
                                                             for x in d])),
                         median_abs_dcl=float(np.median([abs(x["dcl"]) for x in d])),
                         frac_cd_ok=float(np.mean([x["cdr"] <= 1 for x in d])))
    N["outcomes"] = out
    # experiment design vs submitted design (same shape? same alpha?)
    same = collections.Counter()
    for (t, m, c), s in subs.items():
        ex = exps.get((t, m, c), [])
        shp = tuple(round(float(s[k]), 6) for k in ("c1", "c2", "c3", "r_le", "b2", "b3", "b4", "te"))
        tier = "hard" if t.startswith("bh") else "medium"
        same[(tier, c, "n")] += 1
        if any(tuple(round(float(e[k]), 6) for k in ("c1", "c2", "c3", "r_le", "b2", "b3", "b4", "te")) == shp for e in ex):
            same[(tier, c, "same_shape")] += 1
    N["exp_vs_submit"] = {"_".join(k): v for k, v in same.items()}
    json.dump(N, open(os.path.join(PAPER, "numbers.json"), "w"), indent=1, default=float)
    write_tables(N)
    # per-task table
    rows = []
    for t in sorted(T):
        tier = "hard" if t.startswith("bh") else "medium"
        K = TIERS[tier][2]
        sp, w = T[t]["spec"], T[t]["world"]
        nA = sum(bool(subs[(t, m, "A")]["success"]) for m in MODELS)
        nB = sum(bool(subs[(t, m, "B")]["success"]) for m in MODELS)
        rows.append(f"{t} & {sp['cl_target']:.2f} & {sp['rho']:.3f} & {sp['cm_max']:.3f} & {sp['t_min']:.2f} & "
                    + RE_TEX[w["re"]] + f" & {w['ncrit']:g} & {w['mach']:g} & {w['delta']:+g} & {T[t]['s0']:.3f} & "
                    f"{T[t]['library_successes_true_world']} & {'yes' if T[t]['blind_success_true_world'] else 'no'} & "
                    f"{'yes' if SR[t]['bayes_decision'][K] else 'no'} & {nA} & {nB}\\\\")
        if t == "bh20":
            rows.append("\\midrule")
    tab = ("\\begin{tabular}{@{}lrrrrlrrrrrccrr@{}}\n\\toprule\ntask & $C_l^*$ & $\\rho$ & $c_m^{\\max}$ & $t_{\\min}$ & "
           "$Re$ & $N_{\\mathrm{crit}}$ & $M$ & $\\delta$ & $s_0$ & lib. & blind & Bayes & A & B\\\\\n\\midrule\n"
           + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
    open(os.path.join(PAPER, "tab_tasks.tex"), "w").write(tab)
    print("wrote numbers.json and tables")


def fmt_g(x):
    if x is None:
        return "--"
    if x == float("-inf"):
        return "$-\\infty$"
    return f"{x:.2f}"


def fmt_p(p):
    return "$<$.001" if p < 0.001 else f"{p:.3f}".lstrip("0") if p < 0.01 else f"{p:.2f}".lstrip("0")


def write_tables(N):
    r1p = os.path.join(PAPER, "numbers_r1.json")
    N1 = json.load(open(r1p)) if os.path.exists(r1p) else None
    rows = []
    for tier in ("hard", "medium"):
        t = N[tier]
        refp = N1[f"{tier}_ref_post_mean"] if N1 else float("nan")
        rows.append("\\midrule\n\\multicolumn{11}{l}{\\textbf{%s}, $K=%d$: $s_0=%.3f$; library ceiling %.3f%s; "
                    "decision-greedy reference: realised %.2f, posterior-expected %.3f}\\\\"
                    % ("Hard tier" if tier == "hard" else "Medium tier", t["K"], t["s0"], t["ceiling"],
                       " (below 1)" if tier == "hard" else "", t["ref_set"], refp))
        for cond in "AB":
            for m in MODELS:
                c = t["cells"][SHORT[m] + "_" + cond]
                lo, hi = c["ci"]
                g = fmt_g(c["Gamma"])
                c1 = N1["cells"][f"{tier}_{SHORT[m]}_{cond}"]
                plo, phi = c1["ci"]
                rows.append(f"{SHORT[m]} & {cond} & {c['k']}/20 & {c['s']:.2f} [{lo:.2f}, {hi:.2f}] & {g} & "
                            f"\\textbf{{{c1['s_post']:.2f}}} [{max(0, plo):.2f}, {min(1, phi):.2f}] & {c1['ratio']:.2f} & "
                            f"{c1['vs_ref_diff']:+.2f} ({fmt_p(c1['vs_ref_p'])}) & {c['I_bits']:.2f} & {c['acq']:.2f} & {c['usd_task']:.3f}\\\\")
    tab = ("\\begin{tabular}{@{}llrcrcrrrrr@{}}\n\\toprule\n & & \\multicolumn{3}{c}{realised} & "
           "\\multicolumn{3}{c}{posterior-expected (headline)} & & & \\\\\n\\cmidrule(lr){3-5}\\cmidrule(lr){6-8}\n"
           "model & cond. & $k/n$ & $s$ [95\\% CI] & $\\Gamma$ (bits) & $\\bar s_{\\mathrm{post}}$ [95\\% CI] & "
           "$\\bar s_{\\mathrm{post}}/\\bar c$ & vs.\\ ref.\\ ($p$) & $\\bar I$ (bits) & acq.\\ (lib.) & USD/task\\\\\n"
           + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
    open(os.path.join(PAPER, "tab_results.tex"), "w").write(tab)
    # failure-mode table (round 1: conditional on the lift window, so that one root cause is not counted twice)
    rows = []
    for tier in ("hard", "medium"):
        for cond in "AB":
            p = N[tier]["pool_" + cond]
            nf, ni = p["n_fail"], p["n_inwin"]
            fc, ic = p["fail_checks"], p["inwin_checks"]
            rows.append(f"{tier} & {cond} & {p['k']}/{p['n']} & {nf} & {fc['cl_ok']} ({p['n_cl_low']}) & "
                        f"{fc['stall_margin_ok']} ({p['lm_below']}) & {ni} & {ic['cd_ok']} & {ic['cm_ok']} & "
                        f"{ic['stall_margin_ok']} & {ic['t_ok']}\\\\")
    tab = ("\\begin{tabular}{@{}llrrrrrrrrr@{}}\n\\toprule\n"
           " & & & & \\multicolumn{2}{c}{all failures} & \\multicolumn{5}{c}{failures with $C_l$ in the window}\\\\\n"
           "\\cmidrule(lr){5-6}\\cmidrule(l){7-11}\n"
           "tier & cond. & succ. & fails & $C_l$ out (below) & margin (below) & $n$ & $C_d$ & $C_m$ & margin & $t$\\\\\n"
           "\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
    open(os.path.join(PAPER, "tab_failmodes.tex"), "w").write(tab)


# ----------------------------------------------------------------------------------------------- figures
def figs():
    R, G, T, SR, subs, exps, pm = load()
    N = json.load(open(os.path.join(PAPER, "numbers.json")))
    r1p = os.path.join(PAPER, "numbers_r1.json")
    N1 = json.load(open(r1p)) if os.path.exists(r1p) else None
    os.makedirs(FIGS, exist_ok=True)
    # (1) success per model x condition with references and ceiling
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=True)
    for ax, tier in zip(axs, ("hard", "medium")):
        t = N[tier]
        x = np.arange(len(MODELS))
        for j, cond in enumerate("AB"):
            ks = [t["cells"][SHORT[m] + "_" + cond]["k"] for m in MODELS]
            s = np.array(ks) / 20
            ci = np.array([wilson(k, 20) for k in ks])
            xx = x + (j - 0.5) * 0.36
            ax.bar(xx, s, 0.34, color=[COL[m] for m in MODELS], alpha=0.45 if cond == "A" else 1.0,
                   edgecolor="k", lw=0.4, hatch="///" if cond == "A" else None, label=f"condition {cond}")
            ax.errorbar(xx, s, yerr=[s - ci[:, 0], ci[:, 1] - s], fmt="none", ecolor="k", lw=0.6, capsize=1.5)
            if N1:
                sp = np.array([N1["cells"][f"{tier}_{SHORT[m]}_{cond}"]["s_post"] for m in MODELS])
                ax.scatter(xx, sp, marker="D", s=11, color="w", edgecolor="k", lw=0.7, zorder=5,
                           label="posterior-expected $\\bar s_{\\mathrm{post}}$" if cond == "A" else None)
        ax.axhline(t["s0"], color="0.4", ls=":", lw=0.9, label=f"blind $s_0$ = {t['s0']:.3f}")
        ax.axhline(t["ref_set"], color="g", ls="--", lw=0.9, label=f"Bayes reference, realised = {t['ref_set']:.2f}")
        if N1:
            ax.axhline(N1[f"{tier}_ref_post_mean"], color="g", ls=(0, (1, 1)), lw=1.1,
                       label=f"Bayes reference, posterior-expected = {N1[tier + '_ref_post_mean']:.3f}")
        ax.axhline(t["gpbo_set"], color="tab:brown", ls="-.", lw=0.8, label=f"GP-BO reference (set) = {t['gpbo_set']:.2f}")
        ax.axhline(t["ceiling"], color="k", lw=1.2,
                   label=("library ceiling = %.3f" % t["ceiling"]) if tier == "hard"
                   else "library ceiling = 1")
        ax.set_xticks(x)
        ax.set_xticklabels([SHORT[m] for m in MODELS], rotation=20)
        ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax.set_title(f"({'a' if tier == 'hard' else 'b'}) {tier} tier, K = {t['K']} "
                     f"($R_{{\\max}}$ = {t['Rmax']:.2f} bits)")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, fontsize=5.4, frameon=False)
    axs[0].set_ylabel("success rate (20 tasks per bar)")
    axs[0].set_ylim(0, 1.05)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig_p2d_success.pdf"), bbox_inches="tight")
    plt.close(fig)

    # (2) failure modes (columns that are zero in every row -- design/off-design convergence, x_tmax, r_le -- are
    # omitted; Table 3 states that no submission violated them): fraction of failed submissions violating each criterion, per model x condition
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.6))
    fig.subplots_adjust(wspace=0.55)
    for ax, tier in zip(axs, ("hard", "medium")):
        rows, labs = [], []
        for cond in "AB":
            for m in MODELS:
                c = N[tier]["cells"][SHORT[m] + "_" + cond]
                nf = max(1, c["n_fail"])
                rows.append([c["fail_checks"][k] / nf for k in FM_CHECKS])
                labs.append(f"{SHORT[m]} {cond} ({c['n_fail']})")
        Z = np.array(rows)
        im = ax.imshow(Z, cmap="Reds", vmin=0, vmax=1, aspect="auto")
        for i in range(Z.shape[0]):
            for j in range(Z.shape[1]):
                ax.text(j, i, f"{100 * Z[i, j]:.0f}", ha="center", va="center", fontsize=4.6,
                        color="w" if Z[i, j] > 0.6 else "k")
        ax.axhline(4.5, color="k", lw=0.8)
        ax.set_xticks(range(len(FM_CHECKS)))
        ax.set_xticklabels([FM_LABEL[k] for k in FM_CHECKS], rotation=0, fontsize=5.5)
        ax.set_yticks(range(len(labs)))
        ax.set_yticklabels(labs, fontsize=5.5)
        ax.set_title(f"({'a' if tier == 'hard' else 'b'}) {tier} tier (K = {TIERS[tier][2]})")
    fig.suptitle("Share (%) of failed submissions that violate each criterion (row label: model, condition, "
                 "number of failures)", fontsize=7, y=1.0)
    fig.colorbar(im, ax=axs, fraction=0.02, label="fraction of failed submissions")
    fig.savefig(os.path.join(FIGS, "fig_p2d_failmodes.pdf"), bbox_inches="tight")
    plt.close(fig)

    # (3) design outcomes: Cl - cl_target vs Cd / Cd cap at the design point, every submission
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
    for ax, (tier, (tk, pre, K)) in zip(axs, TIERS.items()):
        tol = 0.03 if tier == "hard" else 0.05
        for (t, m, c), s in sorted(subs.items()):
            if not t.startswith(pre):
                continue
            dp = s["detail"]["design_point"]
            if not dp.get("converged"):
                continue
            x = dp["cl"] - T[t]["spec"]["cl_target"]
            y = dp["cd"] / s["detail"]["cd_max"]
            mk = "o" if s["success"] else "x"
            ax.scatter([x], [y], s=12 if s["success"] else 8, marker=mk, color=COL[m],
                       facecolors="none" if (s["success"] and c == "A") else None, lw=0.7 if mk == "x" else 0.8,
                       alpha=0.9)
        ax.axvspan(-tol, tol, color="0.88", zorder=0)
        ax.axhline(1.0, color="k", ls=":", lw=0.8)
        ax.set_xlim(-0.5, 0.35)
        ax.set_ylim(0.6, 1.85)
        ax.set_xlabel("$C_l - C_{l,\\mathrm{target}}$ at the design point (true world)")
        ax.set_title(f"({'a' if tier == 'hard' else 'b'}) {tier} tier: band = Cl window (±{tol}); dotted = Cd cap")
    axs[0].set_ylabel("$C_d / (\\rho\\, C_{d,\\mathrm{ref}})$")
    from matplotlib.lines import Line2D
    h = [Line2D([], [], color=COL[m], marker="s", ls="", ms=4, label=SHORT[m]) for m in MODELS] + \
        [Line2D([], [], color="k", marker="o", ls="", ms=4, label="success (B filled, A open)"),
         Line2D([], [], color="k", marker="x", ls="", ms=4, label="failure")]
    fig.legend(handles=h, loc="lower center", ncol=7, frameon=False, bbox_to_anchor=(0.5, -0.06), fontsize=6)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(FIGS, "fig_p2d_outcomes.pdf"), bbox_inches="tight")
    plt.close(fig)

    # (4) experiments: quantity choice per model and information revealed vs acquisition/conversion
    fig, axs = plt.subplots(1, 3, figsize=(7.4, 2.4))
    qcol = {"cl": "#1b9e77", "cd": "#d95f02", "cm": "#7570b3", "xtr_top": "#e7298a"}
    ax = axs[0]
    for i, m in enumerate(MODELS):
        q = N["quantities_by_model"][SHORT[m]]
        tot = sum(q.values())
        b = 0
        for k in ("cl", "cd", "cm", "xtr_top"):
            v = q.get(k, 0) / tot
            ax.bar(i, v, 0.7, bottom=b, color=qcol[k], label=k if i == 0 else None, edgecolor="k", lw=0.3)
            b += v
    ax.set_xticks(range(len(MODELS)))
    ax.set_xticklabels([SHORT[m] for m in MODELS], rotation=25)
    ax.set_ylabel("share of experiments")
    ax.set_title("(a) quantity measured (all games)")
    ax.legend(fontsize=5, ncol=2, loc="lower right", framealpha=0.9)
    ax = axs[1]
    for tier, mk in (("hard", "o"), ("medium", "^")):
        for cond in "AB":
            for m in MODELS:
                c = N[tier]["cells"][SHORT[m] + "_" + cond]
                ax.scatter(c["I_bits"], c["acq"], marker=mk, s=18, color=COL[m],
                           facecolors="none" if cond == "A" else COL[m], lw=0.8)
    for tier, K in (("hard", 1), ("medium", 2)):
        ax.axvline(min(K * math.log2(5), math.log2(108)), color="0.5", ls=":", lw=0.7)
    ax.set_xlabel("mean information acquired $\\bar I$ (bits)")
    ax.set_ylabel("library Bayes converter on own data")
    ax.set_title("(b) information vs library-relative acquisition\n(dotted: $K\\log_2 5$)")
    ax = axs[2]
    for tier, mk in (("hard", "o"), ("medium", "^")):
        for cond in "AB":
            for m in MODELS:
                c = N[tier]["cells"][SHORT[m] + "_" + cond]
                ax.scatter(c["acq"], c["conv"], marker=mk, s=18, color=COL[m],
                           facecolors="none" if cond == "A" else COL[m], lw=0.8)
    ax.plot([0, 1], [0, 1], "k:", lw=0.7)
    ax.set_xlim(0, 0.9)
    ax.set_ylim(0, 0.9)
    ax.set_xlabel("library Bayes converter on own data")
    ax.set_ylabel("own design, posterior-expected success")
    ax.set_title("(c) own design vs library converter\n(circle hard, triangle medium; open A, filled B)")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig_p2d_experiments.pdf"), bbox_inches="tight")
    plt.close(fig)
    print("figs done")


# ----------------------------------------------------------------------------------------------- world maps
def worldmap(tasks=("bh10", "bm02")):
    import bez
    import refs as RF
    import simlayer as SL
    import world as W
    import cfd_figs as CF
    R, G, T, SR, subs, exps, pm = load()
    L = RF.Lib()
    scratch = os.path.join(P2X, "out", "analysis", "airfoil", "p2d_worldmap_cache.jsonl")  # deposited (R2-1)
    if not os.path.exists(scratch):
        with open(scratch, "w") as fh:
            for src in (os.path.join(P2X, "out", "analysis", "airfoil", "analysis_cache.jsonl"),
                        os.path.join(REV, "eval_cache.jsonl")):
                if os.path.exists(src):
                    fh.write(open(src).read())
    cache = SL.EvalCache(scratch)

    def grade_all(p, al, spec):
        # fill missing canonical points in parallel (same xf.evaluate as the referee), then grade from the cache
        need = []
        for wi in range(len(W.WORLDS)):
            fi, di = W.WORLDS[wi]
            for a in (al + W.DELTAS[di], al + W.DELTAS[di] + spec["off_dalpha"]):
                key = (bez.shape_key(p), int(fi), round(float(a), 6))
                if key not in cache.d and key not in need:
                    need.append(key)
        if need:
            from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(int(os.environ.get("P2D_WORKERS", "8"))) as ex:
                res = list(ex.map(_eval_point, [(p, k[1], k[2]) for k in need]))
            with open(cache.path, "a") as fh:
                for k, r in zip(need, res):
                    cache.d[k] = r
                    fh.write(json.dumps({"shape": k[0], "fi": k[1], "a": k[2], "res": r}) + "\n")
        return np.array([SL.grade(p, al, spec, wi, cache)[0] for wi in range(len(W.WORLDS))])

    for t in tasks:
        task = T[t]
        spec, wi0 = task["spec"], int(task["world_index"])
        S = L.success(spec)
        bd, bok, K = CF.bayes_design(t, task)
        sh = lambda d: {k: float(d[k]) for k in bez.SHAPE_KEYS}  # noqa: E731
        items = []
        blind = task["blind_design"]
        items.append(("blind design (library)", grade_all(sh(blind), float(blind["alpha"]), spec)))
        items.append((f"Bayes reference after K={K}", grade_all(sh(bd), float(bd["alpha"]), spec)))
        # best model design: a successful condition-B design of the strongest model, else any
        order = ["claude-opus-5-6", "claude-sonnet-5-6", "claude-opus-5-5", "claude-haiku-5-5", "claude-haiku-4-5"]
        best = next(((m, c) for c in "BA" for m in order if subs.get((t, m, c), {}).get("success")), None)
        if best:
            s = subs[(t,) + best]
            items.append((f"{SHORT[best[0]]} {best[1]} (success)", grade_all(sh(s), float(s["alpha"]), spec)))
        tf = CF.typical_failure(t, subs)
        if tf:
            items.append((f"typical failure: {SHORT[tf[0]]} {tf[1]}", grade_all(sh(tf[2]), float(tf[2]["alpha"]), spec)))
        fig, axs = plt.subplots(1, len(items), figsize=(1.85 * len(items), 2.5), sharey=True)
        for ax, (name, ok) in zip(axs, items):
            Z = ok.reshape(W.NF, len(W.DELTAS)).astype(float)
            ax.imshow(Z, cmap=matplotlib.colors.ListedColormap(["#f0f0f0", "#08519c"]), vmin=0, vmax=1, aspect="auto")
            fi0, di0 = W.WORLDS[wi0]
            ax.add_patch(plt.Rectangle((di0 - 0.5, fi0 - 0.5), 1, 1, fill=False, ec="r", lw=1.4))
            ax.set_xticks(range(len(W.DELTAS)))
            ax.set_xticklabels([f"{d:g}" for d in W.DELTAS], fontsize=4.5)
            ax.set_xlabel("offset δ (deg)", fontsize=6)
            ax.set_title(f"{name}\nsucceeds in {int(ok.sum())}/108 worlds", fontsize=6)
        axs[0].set_yticks(range(W.NF))
        axs[0].set_yticklabels([f"Re {r:.0e}, Ncrit {n:g}, M {m:g}" for r, n, m in W.FLOWS], fontsize=4.5)
        fig.suptitle(f"Task {t} ({task['tier']} tier): success over the 108 hidden worlds (dark = meets the whole "
                     f"specification; red box = true world); target Cl = {spec['cl_target']} ± {spec['cl_tol']}, "
                     f"ρ = {spec['rho']}, |Cm| ≤ {spec['cm_max']}, t ≥ {spec['t_min']}", fontsize=6.5, y=1.03)
        fig.tight_layout()
        out = os.path.join(FIGS, f"fig_p2d_worldmap_{t}.pdf")
        fig.savefig(out, bbox_inches="tight")
        plt.close(fig)
        json.dump({name: ok.tolist() for name, ok in items}, open(os.path.join(FIGS, f"worldmap_{t}.json"), "w"))
        print(out, [(n, int(o.sum())) for n, o in items], flush=True)


def _eval_point(args):
    import xf
    import world as W
    p, fi, a = args
    re, nc, m = W.FLOWS[fi]
    return xf.evaluate(p, re, nc, m, a)


def _polar(args):
    import xf
    q, re_, nc_, m_ = args
    import world as W
    return xf.polar_array(q, re_, nc_, m_, grid=W.GRID)[0]


def slices(t):
    import viz
    import bez
    R, G, T, SR, subs, exps, pm = load()
    task = T[t]
    order = ["claude-opus-5-6", "claude-sonnet-5-6", "claude-opus-5-5", "claude-haiku-5-5", "claude-haiku-4-5"]
    best = next(((m, c) for c in "BA" for m in order if subs.get((t, m, c), {}).get("success")), None)
    s = subs[(t,) + best]
    base = {k: float(s[k]) for k in bez.SHAPE_KEYS}
    base["alpha"] = float(s["alpha"])
    out = os.path.join(P2X, "figs", f"fig_p2d_slices_{t}.pdf")
    # precompute the 3 x 11 canonical polars in parallel (same xf.polar_array as viz.polar), then plot from memory
    import world as W
    keys, n_c = ("c2", "b3", "r_le"), 11
    fi, _ = W.WORLDS[int(task["world_index"])]
    re_, nc_, m_ = W.FLOWS[fi]
    shapes = []
    for key in keys:
        lo, hi = bez.BOUNDS[key]
        for v in np.linspace(lo, hi, n_c):
            q = dict(base)
            q[key] = float(v)
            if bez.is_valid(q):
                shapes.append({k: q[k] for k in bez.SHAPE_KEYS})
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(int(os.environ.get("P2D_WORKERS", "8"))) as ex:
        arrs = list(ex.map(_polar, [(q, re_, nc_, m_) for q in shapes]))
    memo = {bez.shape_key(q): a for q, a in zip(shapes, arrs)}
    orig = viz.polar
    viz.polar = lambda q, re, nc, m, grid=None: (W.GRID, memo[bez.shape_key(q)]) \
        if bez.shape_key(q) in memo else orig(q, re, nc, m, grid)
    viz.fig_slices(task["spec"], int(task["world_index"]), base, out, n_c=n_c, keys=keys)
    json.dump({"task": t, "model": best[0], "cond": best[1], "base": base},
              open(os.path.join(P2X, "figs", f"fig_p2d_slices_{t}.json"), "w"), indent=1)
    print(out)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stats"
    if cmd == "stats":
        stats()
    elif cmd == "figs":
        figs()
    elif cmd == "worldmap":
        worldmap(tuple(sys.argv[2:]) or ("bh10", "bm02"))
    elif cmd == "slices":
        slices(sys.argv[2])
