"""Render tables of Paper T from committed JSON outputs (no hand-typed numbers).
Inputs: V3/theory/scripts/out/measurement.json, theory/interp/out/battleship_exact.json,
        V3/paper_T/scripts/out/engineering_example.json.  Outputs: tab_coverage.tex, tab_minibs.tex, tab_eng.tex"""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(H); ROOT = os.path.dirname(os.path.dirname(P))


def find(*cands):
    """first existing path: repository layout first, then the layout of the anonymized archive"""
    for c in cands:
        if os.path.exists(c):
            return c
    raise FileNotFoundError(cands)


if not os.path.exists(os.path.join(P, "main.tex")):      # running inside the anonymized archive
    P = os.path.join(H, "out_tables"); os.makedirs(P, exist_ok=True)
    ROOT = os.path.join(H, "__no_repository__")            # read only the packed outputs
m = json.load(open(find(os.path.join(ROOT, "V3/theory/scripts/out/measurement.json"), os.path.join(H, "out/measurement.json"))))
cov = m["ci_coverage_table_computed"]
t = cov["table"]; truth = cov["truth"]
mcse = max(c["mc_se"] for cell in t.values() for c in cell.values())
rows = []
names = {"trust+noisy": "trusting + decision noise", "conservative": "conservative ($\\gamma=0.5$)"}
for ag in ["trust+noisy", "conservative"]:
    for n in [50, 100, 400]:
        r = t[f"{ag}_n{n}"]
        f = lambda k: f"{r[k]['coverage']:.2f}"
        first = (f"{names[ag]} ({truth[ag]['L_int']:.4f}, {truth[ag]['L_dec']:.3f})" if n == 50 else "")
        ldec = (" / ".join(f(f'Ldec_{x}') for x in ['delta','pct','bca'])) if truth[ag]['L_dec'] > 0 else "1 (width 0)"
        rows.append(f"{first} & {n} & {f('Gamma_delta')} / {f('Gamma_pct')} / {f('Gamma_bca')} & {f('Gamma_CP_realised')} ({r['Gamma_CP_realised']['mean_width']:.2f}) & "
                    f"{f('Lint_delta')} / {f('Lint_pct')} / {f('Lint_bca')} & {ldec}\\\\")
open(os.path.join(P, "tab_coverage.tex"), "w").write(
"""\\begin{table}[!tb]\\centering\\footnotesize
\\resizebox{\\textwidth}{!}{\\begin{tabular}{@{}lrcccc@{}}\\toprule
agent (true $\\Lint$, $\\Ldec$) & $n_s$ & $\\Gamma$: delta / pct / BCa & $\\Gamma$ CP, realised (width) & $\\Lint$: delta / pct / BCa & $\\Ldec$: delta / pct / BCa\\\\\\midrule
""" + "\n".join(rows) + """
\\bottomrule\\end{tabular}}
\\caption{Coverage of nominal 95\\% intervals on a $4\\times4$ Battleship testbed (ships 3 and 2; two random tile questions with persistent answer noise 0.2; goal ``the shot hits''; @R@ replications, @B@ bootstrap draws; Monte-Carlo standard error of every coverage at most @MCSE@): delta method, percentile and BCa bootstrap on posterior-expected scores, and Clopper--Pearson on realised binary outcomes (with mean width in bits). Source: \\thscript{out/measurement.json} (rendered by \\ptscript{make\\_tables.py}).}
\\label{tab:coverage}\\end{table}
""".replace("@R@", f"{cov['R']:,}".replace(",", "{,}")).replace("@B@", f"{cov['B']:,}".replace(",", "{,}")).replace("@MCSE@", f"{mcse:.3f}"))
b = json.load(open(find(os.path.join(ROOT, "theory/interp/out/battleship_exact.json"), os.path.join(os.path.dirname(H), "aux/interp/out/battleship_exact.json"))))
lab = {"bayes": "exact Bayes", "trusting": "trusting (answers taken as true)", "conservative": "conservative ($\\gamma=0.5$)",
       "overconf": "overconfident ($\\gamma=3$)", "sampler": "posterior sampler (one board)", "noisychoice": "correct belief, 30\\% random shots",
       "trust+noisy": "trusting + 30\\% random shots"}
fmt = lambda x: "$\\infty$" if x == float("inf") else f"{x:.3f}"
rows = []
for k, v in b["agents"].items():
    # the trusting agents put zero belief on boards the posterior keeps: KL and d_H are infinite
    # (the JSON values 15.2 / 83.7 come from smoothing zeros to 1e-9 in battleship_exact)
    ekl, dh = (float("inf"), float("inf")) if k.startswith("trust") else (v['EKL_boards'], v['dH_max'])
    rows.append(f"{lab[k]} & {v['Gamma']:.3f} & {v['L_int']:.4f} & {v['L_dec']:.3f} & {fmt(ekl)} & {fmt(dh)}\\\\")
open(os.path.join(P, "tab_minibs.tex"), "w").write(
"""\\begin{table}[!tb]\\centering\\footnotesize
\\begin{tabular}{@{}lrrrrr@{}}\\toprule
agent & $\\Gamma$ & $\\Lint$ & $\\Ldec$ & $\\E D(p\\|q)$ (boards) & $\\max_h\\dH$\\\\\\midrule
""" + "\n".join(rows) + """
\\bottomrule\\end{tabular}
\\caption{Mini-Battleship ($5\\times5$, ships 3 and 2, %d boards; three yes/no tile questions answered wrongly with probability %.1f; goal ``the next shot hits''). All agents ask three uniformly random distinct tiles; $s_0=%.4f$, $s^*_K=%.4f$, $\\Gs_K=%.3f$, $\\Lacq=%.3f$ bits for every agent. Exact enumeration; identity error below $10^{-15}$. An agent that takes answers as true rules out boards that the posterior keeps, so its divergences are infinite; the implementation gives contradicted boards likelihood $10^{-9}$ (needed when answers conflict), for which they are %.1f and %.1f bits. Source: \\reused{theory/interp/out/battleship\\_exact.json}{interp/out/battleship\\_exact.json}.}
\\label{tab:minibs}\\end{table}
""" % (b["nBoards"], b["eps"], b["s0"], b["sK"], b["Gamma_star_K"], b["L_acq"], b["agents"]["trusting"]["EKL_boards"], b["agents"]["trusting"]["dH_max"]))
e = json.load(open(find(os.path.join(H, "out/engineering_example.json"))))
lab = {"bayes": "exact Bayes, optimal tests", "repeat_test": "Bayes, repeats the mid-range test", "trusting": "trusts the tests as noiseless",
       "ignorant_prior": "Bayes with the uniform prior", "decision_noise_0.2": "exact posterior, random design w.p.\\ 0.2",
       "trusting+noise_0.2": "trusting + random design w.p.\\ 0.2"}
rows = []
for k, v in e["agents"].items():
    rows.append(f"{lab[k]} & {v['kappa']:.3f} & {v['Gamma']:.3f} & {v['L_acq']:.3f} & {v['L_int']:.3f} & {v['L_dec']:.3f} & {v['s']:.3f}\\\\")
open(os.path.join(P, "tab_eng.tex"), "w").write(
"""\\begin{table}[!tb]\\centering\\footnotesize
\\begin{tabular}{@{}lrrrrrr@{}}\\toprule
agent & $\\kappa$ & $\\Gamma$ & $\\Lacq$ & $\\Lint$ & $\\Ldec$ & $s$\\\\\\midrule
""" + "\n".join(rows) + """
\\bottomrule\\end{tabular}
\\caption{Profiles in the controller-tuning example ($\\sN=%.2f$, $s_0=%.2f$, $s^*_K=%.4f$, $\\kst=%.3f$, $\\Gs_K=%.3f$, $R_K=%.3f$ bits; $K=2$ threshold tests through $\\mathrm{BSC}_{%.2f}$). $\\kappa$ is the knowledge-probe value of the same agent at $K=0$. Exact; identity error 0. Source: \\ptscript{out/engineering\\_example.json}.}
\\label{tab:eng}\\end{table}
""" % (e["s_null"], e["s0"], e["sK"], e["kappa_star"], e["Gamma_star_K"], e["R_K"], e["setup"]["eps"]))
# derived numbers quoted in the prose (macros), so that no number is typed by hand
k = json.load(open(find(os.path.join(ROOT, "V3/theory/scripts/out/knowledge_conversion.json"), os.path.join(H, "out/knowledge_conversion.json"))))
sr = k["knowledge_conversion_single_training_set"]
macros = {"KCsingleInst": f"{sr['instances']:,}".replace(",", "{,}"), "KCsingleZ": f"{sr['training_sets']:,}".replace(",", "{,}"),
          "KCmaxK": f"{sr['max_Kz_minus_R']:.2f}", "KCminK": f"${sr['min_Kz']:.2f}$".replace("-", "-"),
          "KCfracAbove": f"{100 * sr['frac_z_above_R']:.2f}", "KCfracNeg": f"{100 * sr['frac_z_negative']:.0f}"}
open(os.path.join(P, "derived_numbers.tex"), "w").write(
    "% generated by scripts/make_tables.py from the committed JSON outputs; do not edit\n" +
    "".join(f"\\newcommand{{\\{n}}}{{{v}}}\n" for n, v in macros.items()))
print("ok")
