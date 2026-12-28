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
MODELS = json.load(open(HERE / "models.json"))["configs"]
AIS = json.load(open(HERE.parent / "battleship" / "out" / "ai_summary.json"))
OLD = "opus-5.5 (subagent)"

REF_P = AIS["groups"]["REF-qa_noisy_info/H"]["pooled"]["Gamma"]["est"]   # noisy max-info reference (denominator for P)
REF_T = AIS["groups"]["REF-qa_exact_info/H"]["pooled"]["Gamma"]["est"]   # exact max-info reference (T is a symmetry copy)

ROWS = [  # (label shown, mm label, reasoning text, [groups])
    ("Haiku 4.5", "haiku-4.5", "none$^{a}$"),
    ("Haiku 5.5", "haiku-5.5", "medium"),
    ("Sonnet 5.6", "sonnet-5.6", "medium"),
    ("Opus 5.6", "opus-5.6", "medium"),
    ("Opus 5.5", "opus-5.5-low", "low"),
    ("Opus 5.5", "opus-5.5", "medium$^{b}$"),
    ("Opus 5.5", OLD, "medium$^{c}$"),
]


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


def main():
    G = MM["groups"]
    derived = {"REF_noisy_info_H": REF_P, "REF_exact_info_H": REF_T, "groups": {}}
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
            derived["groups"][k] = {
                "label": lab, "arm": arm, "set": st, "Gamma": P["Gamma"]["est"], "eps_ref": eref,
                "eps_conv": P["eps_conv_full"]["est"], "Gamma_conv_star": P["Gamma_conv_star_full"]["est"],
                "greedy_hit_deficit": P["conv_loss_full"]["est"], "won": g["won"], "games": g["games"],
                "minus_humans": g["minus_humans_two_way"]["est"],
                "minus_humans_session_var": [g["minus_humans_two_way_session_var"]["lo"],
                                             g["minus_humans_two_way_session_var"]["hi"]]}
            eq = g.get("exp_bits_per_question")
            eqs = "--" if (eq is None or g["questions_per_game"] < 0.5) else f"{eq:.2f}"
            mh = g["minus_humans_two_way"]; ms = g["minus_humans_two_way_session_var"]
            mhs = ci(mh) if st == "P" else "--"
            mss = f"[{ci(ms).split('[')[1]}" if st == "P" else "--"
            name = (f"{show} ({reas})" if first else "")
            first = False
            lines.append(
                f"{name} & {arm}/{st} & {g['n_sessions']} & {g['won']}/{g['games']} & {g['shots_per_game']:.1f} & "
                f"{g['questions_per_game']:.1f} & {eqs} & \\textbf{{{ci(P['Gamma'])}}} & {f2(P['Gamma_shots']['est'])} & "
                f"{f2(P['Gamma_q']['est'])} & {f2(P['luck_full']['est'])} & {f2(P['eps_conv_full']['est'])} & "
                f"{f2(eref)} & {mhs} & {mss}\\\\")
        lines.append("\\addlinespace[2pt]")
    lines = lines[:-1]
    h = MM["humans"]
    tab = r"""\begin{table}[!t]
\centering\footnotesize
\setlength{\tabcolsep}{2.2pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{lcccccccccccccc}
\toprule
model (reasoning) & cond./set & sess. & won & shots/g & q/g & EIG/q & $\Gamma$ [95\% CI] & $\Gsh$ & $\Gq$ & resid. & $\econv$ & $\eref$ & $\Gamma-$humans [CI] & + session var.\\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}}
\caption{Five model configurations and \texttt{claude-opus-5-5} at medium effort on the 18 BattleshipQA boards: control per shot (goal G1, shot-pooled) with the exact split $\Gamma=\Gsh+\Gq+\text{residual}$. Set P: the human boards as published, answers correct with probability 0.925 and errors persistent (the closest match to the human channel); set T: the same boards under a grid symmetry, exact answers. A: reasoning only; B: private code scratchpad (one session; the games were played by an agent-written program). EIG/q: expected Shannon information per question under the exact (noise-aware) posterior. $\eref=\Gamma/\Gamma_{\mathrm{ref}}$ against the myopic max-information reference with the same answer accuracy on the same boards (""" + f"{REF_P:.2f}" + r""" noisy, """ + f"{REF_T:.2f}" + r""" exact); references are greedy, so $\eref>1$ is possible. CIs by board; $\Gamma-$humans uses the two-way (captain $\times$ board) bootstrap with humans at """ + f"{h['Gamma']['est']:.2f}" + r"""; the last column adds the between-session variance plug-in ($\sigma_{\mathrm{session}}=""" + f"{MM['sigma_session_plugin']:.2f}" + r"""$, one degree of freedom) divided by the number of sessions. Contrasts with humans are given for set P only (T has exact answers). $^{a}$The harness sends no reasoning parameter to Haiku 4.5, so it ran without extended thinking. $^{b}$Harness check: five P games in the new harness ($\eref$ against the 18-board reference). $^{c}$The earlier subagent sessions of Section~\ref{sec:battleship} (rows AI-A/P, AI-B/P, AI-A/T of Table~\ref{tab:bs-control}). Sources: \file{exp/p3/multimodel/out/mm\_summary.json}, \file{out/paper\_mm.json}.}
\label{tab:mm}
\end{table}
"""
    (PAPER / "tab_mm.tex").write_text(tab)

    # contamination table
    C = MM["contamination"]
    cl = []
    order = [("Haiku 4.5", "haiku-4.5"), ("Haiku 5.5", "haiku-5.5"), ("Sonnet 5.6", "sonnet-5.6"), ("Opus 5.6", "opus-5.6"),
             ("Opus 5.5 (low)", "opus-5.5-low"), ("Opus 5.5 (medium, earlier)", OLD)]
    cutoff = {v["label"]: v["knowledge_cutoff"][:7] for v in MODELS.values()}
    cutoff[OLD] = cutoff["opus-5.5"]
    derived["contamination"] = {}
    for show, lab in order:
        c = C[f"{lab}: P - T"]
        derived["contamination"][lab] = {"Gamma_P_minus_T": c["Gamma"]["diff_a_minus_b"],
                                         "residual_P_minus_T": c["luck_full"]["diff_a_minus_b"],
                                         "residual_P": c["luck_full"]["a"], "residual_T": c["luck_full"]["b"]}
        cl.append(f"{show} & {cutoff[lab]} & {c['Gamma']['a']:.2f} & {c['Gamma']['b']:.2f} & {ci(c['Gamma']['diff_a_minus_b'])} & "
                  f"{f2(c['luck_full']['a'])} & {f2(c['luck_full']['b'])} & {ci(c['luck_full']['diff_a_minus_b'])}\\\\")
    c = C[f"{OLD}: H - T"]
    cl.append("\\midrule")
    cl.append(f"Opus 5.5, H$-$T (exact answers on both) & {cutoff[OLD]} & {c['Gamma']['a']:.2f} & {c['Gamma']['b']:.2f} & "
              f"{ci(c['Gamma']['diff_a_minus_b'])} & {f2(c['luck_full']['a'])} & {f2(c['luck_full']['b'])} & "
              f"{ci(c['luck_full']['diff_a_minus_b'])}\\\\")
    absmax = max(abs(v["residual_P_minus_T"]["est"]) for v in derived["contamination"].values())
    derived["contamination_max_abs_residual_diff"] = absmax
    tabc = r"""\begin{table}[!t]
\centering\footnotesize
\setlength{\tabcolsep}{3pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{lccccccc}
\toprule
model (reasoning only, A) & knowledge cutoff & $\Gamma$ P & $\Gamma$ T & $\Gamma$ P$-$T [95\% CI] & residual P & residual T & residual P$-$T [95\% CI]\\
\midrule
""" + "\n".join(cl) + r"""
\bottomrule
\end{tabular}}
\caption{Contamination check per model, paired by source board (board bootstrap). P: the published boards (noisy persistent answers); T: symmetry-transformed copies (exact answers). $\Gamma$ differs between P and T mostly through the answer channel, so the test statistic is the residual $\log(s/s^{\mathrm{full}}_{\mathrm{pred}})$, the hits beyond what the exact posterior given everything the player saw predicts (the noisy answers enter as likelihoods); it has mean zero for a player without outside information. Haiku 4.5's knowledge cutoff precedes the release of BattleshipQA (October 2025), so it is a negative control. Knowledge cutoffs as listed in the model catalogue used by the harness. Source: \file{exp/p3/multimodel/out/mm\_summary.json}.}
\label{tab:mm-contam}
\end{table}
"""
    (PAPER / "tab_mm_contam.tex").write_text(tabc)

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
\caption{Multi-model sessions (28 December 2026, Pacific time). Output tokens include thinking (the API reports no separate count). The six one-game pilot sessions are not listed. Source: \file{exp/p3/multimodel/out/sessions\_table.md}, \file{transcripts/sessions.json}.}
\label{tab:mm-sessions}
\end{table}
"""
    (PAPER / "tab_mm_sessions.tex").write_text(tabs)

    # ranges quoted in the text
    think = ["haiku-5.5", "sonnet-5.6", "opus-5.6", "opus-5.5-low", OLD]
    top = ["sonnet-5.6", "opus-5.6", "opus-5.5-low", OLD]
    dg = derived["groups"]
    def rng(labs, arm, st, key):
        v = [dg[gname(l, arm, st)][key] for l in labs if gname(l, arm, st) in dg]
        return [min(v), max(v)]
    derived["ranges"] = {
        f"{name}_{arm}{st}_{key}": rng(labs, arm, st, key)
        for name, labs in (("thinking", think), ("top", top))
        for arm, st in (("A", "P"), ("B", "P"), ("A", "T"))
        for key in ("Gamma", "eps_conv", "eps_ref", "Gamma_conv_star", "greedy_hit_deficit", "minus_humans")}
    json.dump(derived, open(OUT / "paper_mm.json", "w"), indent=1)

    # figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8})
    cats = [("haiku-4.5", "Haiku 4.5\n(no thinking)\n2025-10"), ("opus-5.5-low", "Opus 5.5\nlow\n2026-09"),
            (OLD, "Opus 5.5\nmedium\n2026-09"), ("haiku-5.5", "Haiku 5.5\n2026-10"),
            ("sonnet-5.6", "Sonnet 5.6\n2026-12"), ("opus-5.6", "Opus 5.6\n2026-12")]
    fig, ax = plt.subplots(figsize=(7.0, 3.3))
    hh = MM["humans"]["Gamma"]
    ax.axhspan(hh["lo"], hh["hi"], color="0.90", zorder=0)
    ax.axhline(hh["est"], color="0.45", lw=1, zorder=1)
    ax.text(5.45, hh["est"] - 0.07, "humans (free-text questions)", fontsize=7, color="0.3", ha="right")
    ax.axhline(REF_P, color="C2", lw=0.9, ls="--", zorder=1)
    ax.text(-0.45, REF_P - 0.075, "reference, noisy answers", fontsize=7, color="C2", ha="left")
    ax.axhline(REF_T, color="C4", lw=0.9, ls=":", zorder=1)
    ax.text(-0.45, REF_T + 0.025, "reference, exact answers", fontsize=7, color="C4", ha="left")
    styles = [("A", "P", -0.2, "C0", "o", "A, set P (noisy)"), ("B", "P", 0.0, "C1", "s", "B, set P (noisy)"),
              ("A", "T", 0.2, "C4", "^", "A, set T (exact)")]
    for arm, st, dx, col, mk, lab in styles:
        xs, ys, lo, hi = [], [], [], []
        for i, (l, _) in enumerate(cats):
            k = gname(l, arm, st)
            if k not in G:
                continue
            P = G[k]["pooled"]["Gamma"]
            xs.append(i + dx); ys.append(P["est"]); lo.append(P["est"] - P["lo"]); hi.append(P["hi"] - P["est"])
        ax.errorbar(xs, ys, yerr=[lo, hi], fmt=mk, color=col, capsize=2.5, ms=5, lw=1.2, label=lab, zorder=3)
    k = gname("opus-5.5", "A", "P"); P = G[k]["pooled"]["Gamma"]
    ax.errorbar([2 - 0.32], [P["est"]], yerr=[[P["est"] - P["lo"]], [P["hi"] - P["est"]]], fmt="o", mfc="white",
                color="C0", capsize=2.5, ms=5, lw=1, zorder=3, label="A, set P, new harness (5 games)")
    ax.set_xticks(range(len(cats))); ax.set_xticklabels([c[1] for c in cats], fontsize=7)
    ax.set_ylabel(r"$\Gamma=\log_2(s/s_0)$, bits per shot")
    ax.set_ylim(-0.05, 1.9); ax.set_xlim(-0.5, 5.5)
    ax.grid(alpha=0.3, axis="y")
    ax.legend(fontsize=6.5, loc="upper left", ncol=2, frameon=False)
    fig.tight_layout()
    fig.savefig(PAPER / "figs" / "mm_scaling.pdf")
    fig.savefig(OUT / "fig_mm_scaling.png", dpi=150)
    print(json.dumps(derived["ranges"], indent=1))
    print("max |residual P-T| =", absmax)


if __name__ == "__main__":
    main()
