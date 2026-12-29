#!/usr/bin/env python3
"""Paper outputs for the multi-model section of P3 (Battleship).

Reads out/mm_summary.json (analyze_mm.py), models.json and ../battleship/out/ai_summary.json (reference agents) and
writes
  out/paper_mm.json                                     derived numbers quoted in the paper (eps_ref, ranges, ...)
  ../../../papers/p3_human_vs_agent/tab_mm.tex          Table: per model x condition x set
  ../../../papers/p3_human_vs_agent/tab_mm_contam.tex   Table: contamination residual P - T per model
  ../../../papers/p3_human_vs_agent/figs/mm_scaling.pdf Figure: control by model (set P, both arms; set T)
Deterministic (no resampling here; all intervals come from analyze_mm.py).
Python: $REPO/.venv/bin/python paper_mm.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
PAPER = HERE.parents[2] / "papers" / "p3_human_vs_agent"
MM = json.load(open(OUT / "mm_summary.json"))
R4 = json.load(open(OUT / "r4_summary.json"))      # mm_r4.py: answer luck, pairwise contrasts, acquisition/conversion
SV = json.load(open(OUT / "session_var.json"))      # session_var.py: direct estimate of the A session SD
MODELS = json.load(open(HERE / "models.json"))["configs"]
AIS = json.load(open(HERE.parent / "battleship" / "out" / "ai_summary.json"))
OLD = "opus-5.5 (subagent)"

REF_P = AIS["groups"]["REF-qa_noisy_info/H"]["pooled"]["Gamma"]["est"]   # noisy max-info reference (denominator for P)
REF_T = AIS["groups"]["REF-qa_exact_info/H"]["pooled"]["Gamma"]["est"]   # exact max-info reference (T is a symmetry copy)

ROWS = [  # (label shown, mm label, reasoning text)
    ("Haiku 4.5", "haiku-4.5", "no ext.\\ thinking$^{a}$"),
    ("Haiku 5.5", "haiku-5.5", "medium"),
    ("Sonnet 5.6", "sonnet-5.6", "medium"),
    ("Opus 5.6", "opus-5.6", "medium"),
    ("Opus 5.5", "opus-5.5-low", "low"),
    ("Opus 5.5", "opus-5.5-med", "medium"),
    ("Opus 5.5", "opus-5.5", "medium, check$^{b}$"),
    ("Opus 5.5", OLD, "medium, earlier$^{c}$"),
]
SHORT = {"haiku-4.5": "Haiku 4.5", "haiku-5.5": "Haiku 5.5", "sonnet-5.6": "Sonnet 5.6", "opus-5.6": "Opus 5.6",
         "opus-5.5-low": "Opus 5.5 low", "opus-5.5-med": "Opus 5.5 med.", OLD: "Opus 5.5 med.\\ (earlier)"}


def gname(label, arm, st):
    if label == OLD:
        return f"AI-{arm}/{st}"
    return f"AI-{arm}[{label}]/{st}"


def f2(x):
    return f"{x:.2f}".replace("-", "$-$") if x < 0 else f"{x:.2f}"


def ci(d, p=2):
    def g(v):
        s = f"{v:.{p}f}"
        return s.replace("-", "$-$")
    return f"{g(d['est'])} [{g(d['lo'])}, {g(d['hi'])}]"


def ci3(d, p=2):
    return ci(d, p)


def star(x, fam="A/P luck-adjusted"):
    h = x["holm"].get(f"diff|family:{fam}")
    if h is not None and h < 0.05:
        return "$^{\\ast}$"
    if x["diff"]["p_two_sided"] < 0.05:
        return "$^{\\dagger}$"
    return ""


def main():
    G = MM["groups"]
    ER = R4["error_rates"]
    AC = R4["acq_conv"]
    sigA = MM["sigma_session_A_upper95"]
    derived = {"REF_noisy_info_H": REF_P, "REF_exact_info_H": REF_T, "groups": {}, "sigma_A_upper95": sigA,
               "sigma_A_est": MM["sigma_session_A_est"], "sigma_B_plugin": MM["sigma_session_plugin"]}
    lines = []
    for show, lab, reas in ROWS:
        first = True
        for arm, st in (("A", "P"), ("B", "P"), ("A", "T"), ("A", "H"), ("B", "H")):
            k = gname(lab, arm, st)
            if k not in G:
                continue
            if lab == OLD and st == "H":
                continue          # H rows are in the Battleship section tables
            g = G[k]; P = g["pooled"]
            ref = REF_P if st == "P" else REF_T
            eref = P["Gamma"]["est"] / ref
            er = ER.get(k)
            derived["groups"][k] = {
                "label": lab, "arm": arm, "set": st, "Gamma": P["Gamma"]["est"], "eps_ref": eref,
                "eps_conv": P["eps_conv_full"]["est"], "Gamma_conv_star": P["Gamma_conv_star_full"]["est"],
                "greedy_hit_deficit": -P["conv_loss_full"]["est"], "won": g["won"], "games": g["games"],
                "minus_humans": g["minus_humans_two_way"]["est"],
                "minus_humans_session_var": [g["minus_humans_two_way_session_var"]["lo"],
                                             g["minus_humans_two_way_session_var"]["hi"]],
                "error_rate": er["rate"] if er and er["asked"] else None}
            eq = g.get("exp_bits_per_question")
            eqs = "--" if (eq is None or g["questions_per_game"] < 0.5) else f"{eq:.2f}"
            ers = f"{100 * er['rate']:.1f}" if (er and er["asked"] >= 20) else "--"
            mh = g["minus_humans_two_way"]; ms = g["minus_humans_two_way_session_var"]
            mhs = ci(mh) if st == "P" else "--"
            mss = f"[{ci(ms).split('[')[1]}" if st == "P" else "--"
            name = (f"{show} ({reas})" if first else "")
            first = False
            lines.append(
                f"{name} & {arm}/{st} & {g['n_sessions']} & {g['won']}/{g['games']} & "
                f"{g['questions_per_game']:.1f} & {eqs} & {ers} & \\textbf{{{ci(P['Gamma'])}}} & {f2(P['Gamma_shots']['est'])} & "
                f"{f2(P['Gamma_q']['est'])} & {f2(P['luck_full']['est'])} & {f2(P['Gamma_conv_star_full']['est'])} & "
                f"{f2(-P['conv_loss_full']['est'])} & {f2(P['eps_conv_full']['est'])} & "
                f"{f2(eref)} & {mhs} & {mss}\\\\")
        lines.append("\\addlinespace[2pt]")
    lines = lines[:-1]
    h = MM["humans"]
    tab = r"""\begin{table}[!t]
\centering\footnotesize
\setlength{\tabcolsep}{2.0pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{lcccccccccccccccc}
\toprule
model (reasoning) & cond./set & sess. & won & q/g & EIG/q & err.\,\% & $\Gamma$ [95\% CI] & $\Gsh$ & $\Gq$ & resid. & $\Gamma^*_{\mathrm{conv}}$ & deficit & $\econv$ & $\eref$ & $\Gamma-$humans [CI] & + session var.\\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}}
\caption{Model configurations on the 18 BattleshipQA boards: control per shot (goal G1, shot-pooled) with the exact split $\Gamma=\Gsh+\Gq+\text{residual}$. Set P: the human boards as published, answers correct with probability 0.925 and errors persistent (the closest match to the human channel); set T: the same boards under a grid symmetry, exact answers. A: reasoning only; B: private code scratchpad (one session, so one agent-written program per row). EIG/q: expected Shannon information per question under the exact (noise-aware) posterior. err.\,\%: realised share of wrong answers on P (nominal 7.5\%; Section~\ref{sec:mm-luck}). $\Gamma^*_{\mathrm{conv}}$: attainable control of the player's own observations; deficit: greedy-hit deficit $\log_2(s_{\mathrm{conv}}/s_{\mathrm{pred}})$, the conversion loss free of answer and board luck; $\econv=\Gamma/\Gamma^*_{\mathrm{conv}}$ also contains the residual. $\eref=\Gamma/\Gamma_{\mathrm{ref}}$ against the myopic max-information reference with the same answer accuracy on the same boards (""" + f"{REF_P:.2f}" + r""" noisy, """ + f"{REF_T:.2f}" + r""" exact); the reference is greedy, so $\eref>1$ is possible and says nothing about $\Gamma^*_K$. CIs by board; $\Gamma-$humans uses the two-way (captain $\times$ board) bootstrap with humans at """ + f"{h['Gamma']['est']:.2f}" + r"""; the last column adds between-session variance divided by the number of sessions ($\sigma_{\mathrm{session}}=""" + f"{sigA:.2f}" + r"""$ for A, the 95\% upper limit of the direct estimate; """ + f"{MM['sigma_session_plugin']:.2f}" + r""" for B, one degree of freedom). Contrasts with humans are given for set P only. $^{a}$The harness sends no reasoning parameter to Haiku 4.5, so it ran without extended thinking, which the model supports (harness limitation). $^{b}$Harness check: one session on five P boards ($\eref$ against the 18-board reference). $^{c}$The earlier subagent harness of Section~\ref{sec:battleship} (rows AI-A/P, AI-B/P, AI-A/T of Table~\ref{tab:bs-control}). Sources: \file{exp/p3/multimodel/out/mm\_summary.json}, \file{r4\_summary.json}, \file{paper\_mm.json}.}
\label{tab:mm}
\end{table}
"""
    (PAPER / "tab_mm.tex").write_text(tab)

    # contamination table (raw and luck-adjusted residual P - T)
    C = MM["contamination"]; CR = R4["contamination"]
    cl = []
    order = [("Haiku 4.5 (no ext.\\ thinking)", "haiku-4.5"), ("Haiku 5.5", "haiku-5.5"), ("Sonnet 5.6", "sonnet-5.6"),
             ("Opus 5.6", "opus-5.6"), ("Opus 5.5 (low)", "opus-5.5-low"), ("Opus 5.5 (medium)", "opus-5.5-med"),
             ("Opus 5.5 (medium, earlier harness)", OLD)]
    cutoff = {v["label"]: v.get("training_data_cutoff", v["knowledge_cutoff"])[:7] for v in MODELS.values()}
    cutoff[OLD] = cutoff["opus-5.5"]
    derived["contamination"] = {}
    for show, lab in order:
        c = C[f"{lab}: P - T"]; r = CR[lab]
        derived["contamination"][lab] = {"Gamma_P_minus_T": c["Gamma"]["diff_a_minus_b"],
                                         "residual_P_minus_T": c["luck_full"]["diff_a_minus_b"],
                                         "residual_P_minus_T_adjusted": r["adjusted"],
                                         "residual_P": c["luck_full"]["a"], "residual_T": c["luck_full"]["b"]}
        cl.append(f"{show} & {cutoff[lab]} & {c['Gamma']['a']:.2f} & {c['Gamma']['b']:.2f} & {ci(c['Gamma']['diff_a_minus_b'])} & "
                  f"{f2(c['luck_full']['a'])} & {f2(c['luck_full']['b'])} & {ci(c['luck_full']['diff_a_minus_b'])} & "
                  f"{ci(r['adjusted'])} & [{f2(r['adjusted']['lo90'])}, {f2(r['adjusted']['hi90'])}]\\\\")
    pt = CR["pooled_thinking_adjusted"]
    cl.append(f"thinking configurations, mean & & & & & & & & {ci(pt['diff'])} & [{f2(pt['diff']['lo90'])}, {f2(pt['diff']['hi90'])}]\\\\")
    c = C[f"{OLD}: H - T"]
    cl.append("\\midrule")
    cl.append(f"Opus 5.5, H$-$T (exact answers on both) & {cutoff[OLD]} & {c['Gamma']['a']:.2f} & {c['Gamma']['b']:.2f} & "
              f"{ci(c['Gamma']['diff_a_minus_b'])} & {f2(c['luck_full']['a'])} & {f2(c['luck_full']['b'])} & "
              f"{ci(c['luck_full']['diff_a_minus_b'])} & -- & --\\\\")
    absmax = max(abs(v["residual_P_minus_T"]["est"]) for v in derived["contamination"].values())
    absmax_adj = max(abs(v["residual_P_minus_T_adjusted"]["est"]) for v in derived["contamination"].values())
    derived["contamination_max_abs_residual_diff"] = absmax
    derived["contamination_max_abs_residual_diff_adjusted"] = absmax_adj
    tabc = r"""\begin{table}[!t]
\centering\footnotesize
\setlength{\tabcolsep}{2.5pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{lccccccccc}
\toprule
model (reasoning only, A) & training data to & $\Gamma$ P & $\Gamma$ T & $\Gamma$ P$-$T [95\% CI] & resid.\ P & resid.\ T & resid.\ P$-$T [95\% CI] & luck-adjusted [95\% CI] & 90\% CI\\
\midrule
""" + "\n".join(cl) + r"""
\bottomrule
\end{tabular}}
\caption{Contamination check per model, paired by source board (board bootstrap). P: the published boards (noisy persistent answers); T: symmetry-transformed copies (exact answers). $\Gamma$ differs between P and T mostly through the answer channel, so the test statistic is the residual $\log(s/s^{\mathrm{full}}_{\mathrm{pred}})$, the hits beyond what the exact posterior given everything the player saw predicts; it has mean zero over answer-noise realisations for a player without outside information. On P each model drew its own fixed set of wrong answers, which shifts its residual (Section~\ref{sec:mm-luck}); the luck-adjusted column removes the shift predicted by the model's excess of wrong answers (within-board regression, re-estimated in every bootstrap replicate). The mean over the six thinking configurations is resampled with shared board weights. The boards have been public on GitHub since November 2024, before every listed training-data cutoff (Anthropic's published dates), so no configuration is a negative control. Source: \file{exp/p3/multimodel/out/mm\_summary.json}, \file{r4\_summary.json}.}
\label{tab:mm-contam}
\end{table}
"""
    (PAPER / "tab_mm_contam.tex").write_text(tabc)

    # pairwise contrast table (appendix): lower-triangular, row minus column, Holm across the family
    pw = R4["pairwise"]
    def panel(cell, labs, fam):
        rows = []
        for i, a in enumerate(labs):
            cells = []
            for j, b in enumerate(labs):
                if j >= i:
                    cells.append("")
                    continue
                x = next((x for x in pw if x["cell"] == cell and ((x["a"] == a and x["b"] == b) or (x["a"] == b and x["b"] == a))), None)
                if x is None:
                    cells.append("--"); continue
                sgn = 1 if x["a"] == a else -1
                cells.append(f"{f2(sgn * x['diff']['est'])}{star(x, fam)}")
            rows.append(f"{SHORT[a]} & " + " & ".join(cells[:-1]) + "\\\\")
        return rows
    labsA = ["haiku-4.5", "haiku-5.5", "sonnet-5.6", "opus-5.6", "opus-5.5-low", "opus-5.5-med", OLD]
    labsB = ["haiku-4.5", "haiku-5.5", "sonnet-5.6", "opus-5.6", "opus-5.5-low", OLD]
    hdrA = " & ".join(SHORT[l] for l in labsA[:-1])
    hdrB = " & ".join(SHORT[l] for l in labsB[:-1])
    pl = []
    for title, cell, labs, hdr, fam in (("A/P, luck-adjusted", "A/P luck-adjusted", labsA, hdrA, "A/P luck-adjusted"),
                                        ("A/P, unadjusted", "A/P raw", labsA, hdrA, "A/P raw"),
                                        ("A/T (exact answers)", "A/T", labsA, hdrA, "A/P luck-adjusted"),
                                        ("B/P (one program each)", "B/P", labsB, hdrB, "A/P luck-adjusted")):
        ncol = len(labs) - 1
        pl.append(f"\\multicolumn{{{ncol + 1}}}{{l}}{{\\emph{{{title}}}}}\\\\")
        pl.append(f" & {hdr}" + (" & " * (len(labsA) - len(labs))) + "\\\\")
        pl += [r + "" for r in panel(cell, labs, fam)[1:]]
        pl.append("\\midrule")
    pl = pl[:-1]
    fs = R4["pairwise_family_size"]["A/P luck-adjusted"]
    tabp = r"""\begin{table}[!htbp]
\centering\footnotesize
\setlength{\tabcolsep}{3pt}
\begin{tabular}{lcccccc}
\toprule
""" + "\n".join(pl) + r"""
\bottomrule
\end{tabular}
\caption{Pairwise differences in control between configurations (row minus column, bits per shot; paired board bootstrap). $^{\ast}$: significant after Holm adjustment across the family of """ + str(fs) + r""" model contrasts (A/P luck-adjusted, A/T and B/P); $^{\dagger}$: unadjusted $p<0.05$ only. The unadjusted A/P panel is adjusted within its own family (with A/T and B/P). Intervals, $p$-values and the versions with session variance are in \file{exp/p3/multimodel/out/r4\_tables.md}.}
\label{tab:mm-pairs}
\end{table}
"""
    (PAPER / "tab_mm_pairs.tex").write_text(tabp)

    # acquisition / conversion table
    al = []
    for st in ("P", "T"):
        for lab in ["haiku-4.5", "haiku-5.5", "sonnet-5.6", "opus-5.6", "opus-5.5-low", "opus-5.5-med", OLD]:
            k = gname(lab, "A", st)
            if k not in AC:
                continue
            a = AC[k]
            al.append(f"{SHORT[lab]} & A/{st} & {a['Gamma']['est']:.2f} & {ci(a['Gamma_conv_star'])} & {ci(a['acq_shortfall_vs_ref'])} & "
                      f"{ci(a['conv_gap'])} & {ci(a['deficit'])} & {f2(a['residual']['est'])}\\\\")
        al.append("\\midrule")
    al = al[:-1]
    taba = r"""\begin{table}[!htbp]
\centering\footnotesize
\setlength{\tabcolsep}{3pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{lccccccc}
\toprule
model & cond./set & $\Gamma$ & $\Gamma^*_{\mathrm{conv}}$ [95\% CI] & acquisition shortfall $\Gamma_{\mathrm{ref}}-\Gamma^*_{\mathrm{conv}}$ & conversion gap $\Gamma^*_{\mathrm{conv}}-\Gamma$ & deficit & residual\\
\midrule
""" + "\n".join(al) + r"""
\bottomrule
\end{tabular}}
\caption{Acquisition and conversion per configuration against the reference with the same answer channel (myopic max-information agent: """ + f"{REF_P:.2f}" + r""" with noisy answers on P, """ + f"{REF_T:.2f}" + r""" with exact answers on T; resampled with the same board weights). The conversion gap equals the greedy-hit deficit minus the residual, so on P it contains answer luck; the deficit is the luck-free part. A negative acquisition shortfall means the player's own observations would have allowed more control than the reference achieved. Source: \file{exp/p3/multimodel/out/r4\_summary.json}.}
\label{tab:mm-acq}
\end{table}
"""
    (PAPER / "tab_mm_acq.tex").write_text(taba)

    # sessions table (from out/sessions_table.md, written by export_audit.py from the session records)
    sl = []
    for ln in open(OUT / "sessions_table.md"):
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) < 12 or c[0] in ("config",) or c[0].startswith("---"):
            continue
        sl.append(" & ".join([c[1].replace("-", "-"), c[2].replace("(no thinking sent)", "(none sent)"), c[3], c[4], c[5],
                              c[6], c[7], c[8], c[10], c[11]]) + "\\\\")
    tabs = r"""\begin{table}[!htbp]
\centering\footnotesize
\setlength{\tabcolsep}{3pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{llcccccccc}
\toprule
model & reasoning (recorded) & cond. & set & sessions (completed) & games & wall min (sum / longest) & tool calls & input tok. incl. cache (M) & output tok. (k)\\
\midrule
""" + "\n".join(sl).replace("_", r"\_") + r"""
\bottomrule
\end{tabular}}
\caption{Multi-model sessions (28 December 2026, Pacific time; the eight medium-effort \texttt{claude-opus-5-5} sessions on the full design ran last, 15:14--15:49). Output tokens include thinking (the API reports no separate count). The six one-game pilot sessions are not listed. Source: \file{exp/p3/multimodel/out/sessions\_table.md}, \file{transcripts/sessions.json}.}
\label{tab:mm-sessions}
\end{table}
"""
    (PAPER / "tab_mm_sessions.tex").write_text(tabs)

    # ranges quoted in the text
    think = ["haiku-5.5", "sonnet-5.6", "opus-5.6", "opus-5.5-low", "opus-5.5-med", OLD]
    think_new = ["haiku-5.5", "sonnet-5.6", "opus-5.6", "opus-5.5-low", "opus-5.5-med"]
    top = ["sonnet-5.6", "opus-5.6", "opus-5.5-low", "opus-5.5-med"]
    dg = derived["groups"]
    def rng(labs, arm, st, key):
        v = [dg[gname(l, arm, st)][key] for l in labs if gname(l, arm, st) in dg and dg[gname(l, arm, st)][key] is not None]
        return [min(v), max(v)] if v else None
    derived["ranges"] = {
        f"{name}_{arm}{st}_{key}": rng(labs, arm, st, key)
        for name, labs in (("thinking", think), ("thinking_new", think_new), ("top_new", top))
        for arm, st in (("A", "P"), ("B", "P"), ("A", "T"))
        for key in ("Gamma", "eps_conv", "eps_ref", "Gamma_conv_star", "greedy_hit_deficit", "minus_humans", "error_rate")}
    json.dump(derived, open(OUT / "paper_mm.json", "w"), indent=1)

    # figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9})
    cats = [("haiku-4.5", "Haiku 4.5\n(no ext. thinking)\n2025-10"), ("opus-5.5-low", "Opus 5.5\nlow\n2026-09"),
            ("opus-5.5-med", "Opus 5.5\nmedium\n2026-09"), (OLD, "Opus 5.5 medium\nearlier harness\n2026-09"),
            ("haiku-5.5", "Haiku 5.5\n2026-10"), ("sonnet-5.6", "Sonnet 5.6\n2026-12"), ("opus-5.6", "Opus 5.6\n2026-12")]
    fig, ax = plt.subplots(figsize=(7.6, 3.6))
    hh = MM["humans"]["Gamma"]
    ax.axhspan(hh["lo"], hh["hi"], color="0.90", zorder=0)
    ax.axhline(hh["est"], color="0.45", lw=1, zorder=1)
    ax.text(len(cats) - 0.55, hh["est"] - 0.08, "humans (free-text questions)", fontsize=8, color="0.3", ha="right")
    ax.axhline(REF_P, color="C2", lw=0.9, ls="--", zorder=1)
    ax.text(-0.45, REF_P - 0.085, "reference, noisy answers", fontsize=8, color="C2", ha="left")
    ax.axhline(REF_T, color="C4", lw=0.9, ls=":", zorder=1)
    ax.text(-0.45, REF_T + 0.03, "reference, exact answers", fontsize=8, color="C4", ha="left")
    styles = [("A", "P", -0.2, "C0", "o", "A, set P (noisy)"), ("B", "P", 0.0, "C1", "s", "B, set P (noisy; one program)"),
              ("A", "T", 0.2, "C4", "^", "A, set T (exact)")]
    ymax = 0
    for arm, st, dx, col, mk, lab in styles:
        xs, ys, lo, hi = [], [], [], []
        for i, (l, _) in enumerate(cats):
            k = gname(l, arm, st)
            if k not in G:
                continue
            P = G[k]["pooled"]["Gamma"]
            xs.append(i + dx); ys.append(P["est"]); lo.append(P["est"] - P["lo"]); hi.append(P["hi"] - P["est"])
            ymax = max(ymax, P["hi"])
        ax.errorbar(xs, ys, yerr=[lo, hi], fmt=mk, color=col, capsize=2.5, ms=5, lw=1.2, label=lab, zorder=3)
    ax.set_xticks(range(len(cats))); ax.set_xticklabels([c[1] for c in cats], fontsize=7.5)
    ax.set_ylabel(r"$\Gamma=\log_2(s/s_0)$, bits per shot")
    ax.set_ylim(-0.05, max(2.0, ymax + 0.1)); ax.set_xlim(-0.5, len(cats) - 0.5)
    ax.grid(alpha=0.3, axis="y")
    ax.legend(fontsize=7.5, loc="upper left", ncol=3, frameon=False)
    fig.tight_layout()
    fig.savefig(PAPER / "figs" / "mm_scaling.pdf")
    fig.savefig(OUT / "fig_mm_scaling.png", dpi=150)
    print(json.dumps(derived["ranges"], indent=1))
    print("max |residual P-T| =", absmax, "adjusted", absmax_adj)


if __name__ == "__main__":
    main()
