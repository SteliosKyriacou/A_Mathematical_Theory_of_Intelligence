#!/usr/bin/env python3
"""Render the LaTeX tables of papers/p2c_hydraulics from out/analysis/hydraulics/p2c_numbers.json
(p2c_numbers.py) and figs/p2c/task_figs_summary.json (p2c_figs.py).
Run: python exp/p2x/p2c_tables.py   ->  papers/p2c_hydraulics/tables/*.tex
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
N = json.load(open(os.path.join(HERE, "out", "analysis", "hydraulics", "p2c_numbers.json")))
DST = os.path.join(ROOT, "papers", "p2c_hydraulics", "tables")
MS = ["haiku-4-5", "haiku-5-5", "sonnet-5-6", "opus-5-6", "opus-5-5"]


def f2(x, nd=2):
    if x is None:
        return "--"
    if isinstance(x, float) and math.isinf(x):
        return "$-\\infty$"
    return f"{x:.{nd}f}"


def pv(p):
    if p is None:
        return "--"
    if p < 1e-3:
        m, e = f"{p:.1e}".split("e")
        return f"${m}\\cdot10^{{{int(e)}}}$"
    return f"{p:.3f}" if p < 0.1 else f"{p:.2f}"


def cells_table():
    cells = {(c["tier"], c["model"].replace("claude-", ""), c["cond"]): c for c in N["cells"]}
    G = N["games"]
    out = []
    for tier, K in (("a", 4), ("b", 3)):
        ref = N["references"][tier]
        out.append(f"\\midrule\\multicolumn{{12}}{{@{{}}l}}{{\\textbf{{K = {K}}}\\quad reference (info-greedy + Bayes design): "
                   f"set {ref['ref_set']:.2f}, prior {ref['ref_prior']:.3f}; $s_0=0.088$}}\\\\")
        for cond in "AB":
            for m in MS:
                c = cells[(tier, m, cond)]
                g = G.get(f"{m}/{tier}/{cond}", {})
                lo, hi = c["ci95"]
                gam = c["Gamma"]
                gs = "$-\\infty$" if gam is None or (isinstance(gam, float) and math.isinf(gam)) else f"{gam:.2f}"
                sub = "" if c["submitted"] == 20 else f"$^{{\\dagger}}$"
                out.append(" & ".join([
                    m if cond == "A" else m, cond, f"{c['successes']}/20{sub}", f"{c['s']:.2f} [{lo:.2f}, {hi:.2f}]", gs,
                    f"{c['eps_set']:+.2f}", f2(c["mean_experiments"], 1), f2(g.get("mean_I_bits"), 1),
                    f2(g.get("mean_p_sub_uncond")),
                    f"{f2(c.get('acq_s_post_bayes'))} / {f2(c.get('conv_s_post_design'))}",
                    f"{c.get('acq_conv_n') or 0}", f"{c['cost_per_task']:.3f}"]) + "\\\\")
            if cond == "A":
                out.append("\\addlinespace[2pt]")
    open(os.path.join(DST, "cells.tex"), "w").write("\n".join(out) + "\n")


def pooled_table():
    P = N["pooled"]
    ab = {x["model"]: x for x in N["pooled_a_vs_b"]["per_model"]}
    out = []
    for m in MS:
        a, b, x = P[f"{m}/A"], P[f"{m}/B"], ab[m]
        out.append(" & ".join([m, f"{a['k']}/40", f"{a['s']:.3f}", f"{b['k']}/40", f"{b['s']:.3f}",
                               f"{x['only_A']}/{x['only_B']}", pv(x["p_holm"])]) + "\\\\")
    a, b, x = P["all/A"], P["all/B"], N["pooled_a_vs_b"]["all"]
    out.append("\\midrule")
    out.append(" & ".join(["all five", f"{a['k']}/200", f"{a['s']:.3f}", f"{b['k']}/200", f"{b['s']:.3f}",
                           f"{x['only_A']}/{x['only_B']}", pv(x["p"]) + " (raw)"]) + "\\\\")
    open(os.path.join(DST, "pooled.tex"), "w").write("\n".join(out) + "\n")


def acq_table():
    G = N["games"]
    out = []
    for grp, lab in (("all/a/A", "K=4, A"), ("all/a/B", "K=4, B"), ("all/b/A", "K=3, A"), ("all/b/B", "K=3, B")):
        g = G[grp]
        out.append(" & ".join([lab, str(g["games"]), f"{g['mean_I_bits']:.1f}", f"{g['median_C']:.0f}",
                               f"{g['mean_p_sub_uncond']:.3f}", str(g["exact_n"]), f"{g['x_bayes_cond']:.2f}",
                               f"{g['x_sub_cond']:.2f}", f"{g['x_bayes_truth']} / {g['x_success']}"]) + "\\\\")
    ri = N["ref_info_set"]
    out.append("\\midrule")
    out.append(f"reference, K=4 & 20 & {ri['4']['mean_I_bits']:.1f} & {ri['4']['median_C']:.0f} & -- & "
               f"{round(ri['4']['exact_frac'] * 20)} & -- & -- & --\\\\")
    out.append(f"reference, K=3 & 20 & {ri['3']['mean_I_bits']:.1f} & {ri['3']['median_C']:.0f} & -- & "
               f"{round(ri['3']['exact_frac'] * 20)} & -- & -- & --\\\\")
    open(os.path.join(DST, "acq.tex"), "w").write("\n".join(out) + "\n")


def behaviour_table():
    G = N["games"]
    out = []
    for m in MS:
        for cond in "AB":
            g = G[f"{m}/{cond}"]
            out.append(" & ".join([m if cond == "A" else "", cond, f"{g['mean_queries']:.2f}",
                                   f"{g['q_default_frac']:.2f}", f"{g['q_close_frac']:.2f}", f"{g['q_speed_frac']:.2f}",
                                   f"{g['q_tcv_frac']:.2f}", f"{g['mean_hits_blocked']:.2f}",
                                   f"{g['fail_pmin']}/{g['fail_pmax']}/{g['fail_tank']}",
                                   f"{g['successes']}/{g['submitted']}"]) + "\\\\")
    open(os.path.join(DST, "behaviour.tex"), "w").write("\n".join(out) + "\n")


def sens_table():
    S = N["sensitivity"]
    out = []
    for m in MS:
        row = [m]
        for key in ("S1_paired", "S2_paired"):
            x = {r["model"]: r for r in S[key]["per_model"]}[m]
            if x["n"] == 0:
                row += ["0", "--", "--"]
            else:
                row += [str(x["n"]), f"{x['k_A']} / {x['k_B']}", pv(x["p_holm"])]
        out.append(" & ".join(row) + "\\\\")
    out.append("\\midrule")
    row = ["all"]
    for key in ("S1_paired", "S2_paired"):
        x = S[key]["all"]
        row += [str(x["n"]), f"{x['k_A']} / {x['k_B']}", pv(x["p"]) + " (raw)"]
    out.append(" & ".join(row) + "\\\\")
    open(os.path.join(DST, "sens.tex"), "w").write("\n".join(out) + "\n")


def ladder_table():
    L = N["ladders"]
    ri = N["ref_info_set"]
    out = []
    for K in (1, 2, 3, 4):
        st = [r for r in L["fluids_set_p2c"] if r["K"] == K][0]
        ca = [r for r in L["fluids_calib"] if r["K"] == K][0]
        out.append(f"{K} & {4 * K} & {st['s']:.2f} & {ca['s']:.3f} & {ri[str(K)]['mean_I_bits']:.1f} & "
                   f"{ri[str(K)]['median_C']:.0f} & {ri[str(K)]['exact_frac']:.2f}\\\\")
    open(os.path.join(DST, "ladder.tex"), "w").write("\n".join(out) + "\n")


def tasks_table():
    T = N["per_task"]
    out = []
    for t in sorted(T):
        x = T[t]
        bl = ", ".join(f"{p} ({'sev.' if s == 'severe' else 'mod.'})" for p, s in x["blocked"].items())
        out.append(f"{t} & {bl} & {x['n_ok_designs']} & {x['succ_A']}/10 & {x['succ_B']}/10\\\\")
    open(os.path.join(DST, "tasks.tex"), "w").write("\n".join(out) + "\n")


def main():
    os.makedirs(DST, exist_ok=True)
    tasks_table()
    cells_table()
    pooled_table()
    acq_table()
    behaviour_table()
    sens_table()
    ladder_table()
    print("wrote tables to", DST)


if __name__ == "__main__":
    main()
