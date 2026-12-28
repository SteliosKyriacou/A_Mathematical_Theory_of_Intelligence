"""LaTeX tables for Paper 3 (Battleship), generated from out/ai_summary.json (analyze_ai.py).
Output: papers/p3_human_vs_agent/tab_bs_control.tex, tab_bs_outcomes.tex, tab_bs_matched.tex, tab_bs_th.tex
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = json.load(open(HERE / "out" / "ai_summary.json"))
P3 = HERE.parents[2] / "papers" / "p3_human_vs_agent"
G = S["groups"]
HUM = "Human/H(free-text, 92.5%)"

ROWS = [  # (label, key, channel)
    ("Humans (42 captains)", HUM, "free-text q., partner 92.5\\%"),
    (None, None, "shots only (set N)"),
    ("AI-A (nA1, nA2)", "AI-A/N", ""), ("AI-B (nB1)", "AI-B/N", ""), ("Bayes-greedy ref.", "REF-greedy/H", ""),
    (None, None, "noisy yes/no questions, $p=0.925$ (set Q)"),
    ("AI-A (qA1, qA2)", "AI-A/Q", ""), ("AI-B (qB1)", "AI-B/Q", ""), ("noisy-q ref. (max-info)", "REF-qa_noisy_info/H", ""),
    ("noisy-q ref. (myopic VOI)", "REF-qa_noisy/H", ""),
    (None, None, "exact yes/no questions (sets H, T, F)"),
    ("AI-A, H (a1--a3)", "AI-A/H", ""), ("AI-B, H (b1)", "AI-B/H", ""), ("AI-B, H (tB1)", "AI-Bss/H", ""),
    ("AI-B, T (tB1)", "AI-Bss/T", ""), ("AI-B, F (b2)", "AI-B/F", ""),
    ("exact-q ref., H (max-info)", "REF-qa_exact_info/H", ""), ("exact-q ref., F (max-info)", "REF-qa_exact_info/F", ""),
    ("Bayes-greedy ref., F", "REF-greedy/F", ""),
]


def ci(d, p=2):
    return f"{d['est']:.{p}f} [{d['lo']:.{p}f}, {d['hi']:.{p}f}]"


def num(d, p=2):
    return f"{d['est']:.{p}f}"


def control_table():
    L = []
    for lab, k, ch in ROWS:
        if k is None:
            L.append(f"\\multicolumn{{9}}{{l}}{{\\emph{{{ch}}}}}\\\\")
            continue
        g = G[k]; P = g["pooled"]; hum = k == HUM
        own = g.get("eps_ref", {}).get("own_channel")
        if k.startswith("REF"):
            ag, st = k[4:].split("/")
            chan = "shots_only" if ag == "greedy" else ("noisy_q" if "noisy" in ag else "exact_q")
            ref = S["Gamma_star_ref"][f"{chan}/{st}"]
            e = {kk: P["Gamma"][kk] / ref[1] for kk in ("est", "lo", "hi")}
            eps = "1 (def.)" if ref[0] == ag else ci(e)
        else:
            eps = ci(own["eps"]) if own else "--"
        L.append(" & ".join([
            lab, f"{P['s']['est']:.3f}", f"{P['s0']['est']:.3f}", "\\textbf{" + ci(P["Gamma"]) + "}",
            num(P["Gamma_shots"]), "--" if hum else num(P["Gamma_q"]),
            num(P["luck_full"]) if not hum else num(P["luck_full"]) + "$^{a}$",
            ("0.000" if abs(P['conv_loss_full']['est']) < 5e-4 else f"{P['conv_loss_full']['est']:.3f}"), eps]) + "\\\\")
    body = "\n".join(L)
    tex = r"""\begin{table}[!t]
\centering\footnotesize
\setlength{\tabcolsep}{2.5pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{lcccccccc}
\toprule
group & $s$ & $s_0$ & $\Gamma$ [95\% CI] & $\Gsh$ & $\Gq$ & residual & conv.\ loss & $\eref$ (own channel) [CI]\\
\midrule
""" + body + r"""
\bottomrule
\end{tabular}}
\caption{Battleship, goal G1 (this shot hits): control in bits per shot, shot-pooled, with the exact decomposition $\Gamma=\Gsh+\Gq+\text{residual}$ of~\eqref{eq:bs-identity} and the conversion loss $\log(s^{\mathrm{full}}_{\mathrm{pred}}/s^{\mathrm{full}}_{\mathrm{conv}})$. $\eref=\Gamma/\Gamma_{\mathrm{ref}}$ against the best reference agent with the same channel on the same boards (max-information question-asker or Bayes-greedy); references are myopic, so $\Gamma_{\mathrm{ref}}$ is a lower bound on $\Gamma^*$ and $\eref>1$ is possible. CIs: humans clustered by captain, all others by board. $^{a}$Humans: question benefit and board luck (their free-text answers cannot enter the posterior). Source: \file{exp/p3/battleship/out/ai\_summary.json}.}
\label{tab:bs-control}
\end{table}
"""
    open(P3 / "tab_bs_control.tex", "w").write(tex)


def outcomes_table():
    L = []
    for lab, k, ch in ROWS:
        if k is None:
            L.append(f"\\multicolumn{{8}}{{l}}{{\\emph{{{ch}}}}}\\\\")
            continue
        g = G[k]
        nq = g.get("n_questions")
        bq = g.get("bits_per_question"); eb = g.get("exp_bits_per_question")
        qcell = "8.2 (free text)" if k == HUM else (f"{nq['est']:.1f}" if nq else "0")
        bcell = "--" if (bq is None or k == HUM or (nq and nq["est"] == 0)) else f"{bq['est']:.2f} / {eb['est']:.2f}"
        L.append(" & ".join([lab, str(g["n_games"]), f"{g['won']['est']:.2f}", ci(g["n_shots"], 1), ci(g["misses"], 1),
                             qcell, bcell, f"{g['frac_argmax_p']['est']:.2f}"]) + "\\\\")
    tex = r"""\begin{table}[!t]
\centering\footnotesize
\setlength{\tabcolsep}{3pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{lccccccc}
\toprule
group & games & win & shots/game & misses/game & questions/game & bits/question & at $\argmax p^{\mathrm{board}}$\\
 & & & & & & (realized / expected) & \\
\midrule
""" + "\n".join(L) + r"""
\bottomrule
\end{tabular}}
\caption{Battleship outcomes per game (means; 95\% cluster-bootstrap CIs as in Table~\ref{tab:bs-control}). A game is won when all four ships are sunk within 40 shots. Bits per question: realized $-\log P(\text{answer})$ and expected information about the board (for noisy answers the mutual information, at most $1-h_2(0.075)=0.62$). Source: \file{exp/p3/battleship/out/ai\_summary.json}.}
\label{tab:bs-outcomes}
\end{table}
"""
    open(P3 / "tab_bs_outcomes.tex", "w").write(tex)


def matched_table():
    pb = S["paired_board_bootstrap_vs_humans"]; pr = S["paired_vs_humans_log2_s_ratio"]
    rows = [("shots only (N)", "AI-A (nA1, nA2)", "AI-A/N"), ("", "AI-B (nB1)", "AI-B/N"),
            ("noisy questions (Q)", "AI-A (qA1, qA2)", "AI-A/Q"), ("", "AI-B (qB1)", "AI-B/Q"),
            ("exact questions (H)", "AI-A (a1--a3)", "AI-A/H"), ("", "AI-B (b1)", "AI-B/H"), ("", "AI-B (tB1)", "AI-Bss/H"),
            ("exact questions (T)", "AI-B (tB1)", "AI-Bss/T")]
    L = []
    for ch, lab, k in rows:
        d = pb[k]
        L.append(" & ".join([ch, lab, f"{d['Gamma']['AI']:.2f}", f"{d['Gamma']['human']:.2f}", ci(d["Gamma"]["diff"]),
                             ci(d["Gamma_ratio_AI_over_human"]), ci(d["Gamma_minus_human_Gamma_shots"]), ci(pr[k])]) + "\\\\")
    tex = r"""\begin{table}[!t]
\centering\footnotesize
\setlength{\tabcolsep}{3pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{llcccccc}
\toprule
channel & agent & $\Gamma$ agent & $\Gamma$ humans & difference [CI] & ratio [CI] & agent $\Gamma$ $-$ human $\Gsh$ [CI] & mean per board $\log(s/s_{\mathrm{hum}})$ [CI]\\
\midrule
""" + "\n".join(L) + r"""
\bottomrule
\end{tabular}}
\caption{Humans and the agent on the same 18 boards, both resampled by board ($B=10{,}000$). Humans always had free-text questions to a partner who was right 92.5\% of the time; ``human $\Gsh$'' is their control predicted from shot information alone (0.50 bits per shot), a proxy for shots-only play whose shots were nevertheless steered by answers. Source: \file{exp/p3/battleship/out/ai\_summary.json}.}
\label{tab:bs-matched}
\end{table}
"""
    open(P3 / "tab_bs_matched.tex", "w").write(tex)


def th_table():
    t = S["same_session_TH_test"]
    names = {"s": "hit rate $s$", "Gamma": "$\\Gamma$", "Gamma_shots": "$\\Gsh$", "Gamma_q": "$\\Gq$", "luck_full": "residual"}
    L = [f"{names[k]} & {t[k]['T']:.3f} & {t[k]['H']:.3f} & {ci(t[k]['diff_H_minus_T'], 3)} & {t[k]['p_boot_two_sided']:.2f}\\\\"
         for k in ("s", "Gamma", "Gamma_shots", "Gamma_q", "luck_full")]
    L.append(f"shots (total over 18 games) & {t['total_n_shots']['T']} & {t['total_n_shots']['H']} & "
             f"{ci(t['per_board_diff_n_shots_H_minus_T'], 2)} per board & {t['signflip_p_shots']:.2f}$^{{a}}$\\\\")
    L.append(f"questions (total) & {t['total_n_questions']['T']} & {t['total_n_questions']['H']} & 0 & --\\\\")
    tex = r"""\begin{table}[!t]
\centering\footnotesize
\resizebox{\textwidth}{!}{%
\begin{tabular}{lcccc}
\toprule
quantity (player tB1, one session) & T (transformed) & H (published) & H $-$ T [95\% CI] & $p$\\
\midrule
""" + "\n".join(L) + r"""
\bottomrule
\end{tabular}}
\caption{Same-session contamination test. One scratchpad instance played the 18 human boards twice, alternating each board's symmetry-transformed copy (T) and its published orientation (H): t01, h01, t02, h02, \dots\ (a T game always preceded the H game of the same source board). Paired by source board; board bootstrap; $p$ two-sided bootstrap. $^{a}$Exact sign-flip test on per-board shot differences. Source: \file{exp/p3/battleship/out/ai\_summary.json} (\texttt{same\_session\_TH\_test}).}
\label{tab:bs-th}
\end{table}
"""
    open(P3 / "tab_bs_th.tex", "w").write(tex)


def perplayer_table():
    L = []
    cond = {"AI-A": "A", "AI-B": "B", "AI-Bss": "B"}
    for k, d in S["per_player"].items():
        pl, st = k.split("/")
        bq = "--" if d["bits_per_question"] is None or d["bits_per_question"] != d["bits_per_question"] else f"{d['bits_per_question']:.2f}"
        L.append(" & ".join([pl, st, cond[d["condition"]], str(d["games"]), str(d["won"]), str(d["shots"]), str(d["misses"]),
                             str(d["questions"]), bq, f"{d['s']:.3f}", ci(d["Gamma"]), f"{d['luck_full']:.3f}",
                             f"{d['conv_loss_full']:.3f}"]) + "\\\\")
    tex = r"""\begin{table}[!htbp]
\centering\footnotesize
\setlength{\tabcolsep}{3pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{lllrrrrrrrcrr}
\toprule
player & set & cond. & games & won & shots & misses & questions & bits/q & $s$ & $\Gamma$ [95\% CI, boards] & residual & conv.\ loss\\
\midrule
""" + "\n".join(L) + r"""
\bottomrule
\end{tabular}}
\caption{Battleship results per player identity (resumed sessions are merged with their player). Bits per question: realized. Source: \file{exp/p3/battleship/out/ai\_summary.json} (\texttt{per\_player}).}
\label{tab:bs-perplayer}
\end{table}
"""
    open(P3 / "tab_bs_perplayer.tex", "w").write(tex)


def audit_table():
    T = HERE.parent / "transcripts"
    A = json.load(open(T / "audit.json")); M = json.load(open(T / "sessions.json"))["sessions"]
    L = []
    for lab, r in A.items():
        f = r["findings"]; m = M[lab]
        L.append(" & ".join([lab.replace("_", "\\_"), r["player"], r["sets"], r["condition"], "yes" if r["resumed"] else "",
                             f"{m['wall_minutes']:.1f}", f"{m['output_tokens']:,}".replace(",", "{,}"), str(r["n_tool_calls"]),
                             str(len(f.get("external_or_file_url", [])) + len(f.get("file_url", []))),
                             str(len(f.get("path_outside_permitted_area", []))), str(len(f.get("sensitive_token", []))),
                             str(r["assistant_turns_with_2plus_shot_calls"])]) + "\\\\")
    tex = r"""\begin{table}[!htbp]
\centering\footnotesize
\setlength{\tabcolsep}{3pt}
\resizebox{\textwidth}{!}{%
\begin{tabular}{lllllrrrrrrr}
\toprule
session & player & sets & cond. & resumed & minutes & output tokens & tool calls & external/file URLs & paths outside scratch & repo/key/source refs & turns with $\ge2$ shots\\
\midrule
""" + "\n".join(L) + r"""
\bottomrule
\end{tabular}}
\caption{Battleship subject sessions and transcript audit (\file{exp/p3/transcripts/export\_audit\_bs.py}; \file{sessions.json}, \file{audit.json}). ``Repo/key/source refs'' counts mentions of the repository, referee code, answer keys, noise salt, the BattleshipQA sources or GitHub in any tool-call argument.}
\label{tab:bs-audit}
\end{table}
"""
    open(P3 / "tab_bs_audit.tex", "w").write(tex)


if __name__ == "__main__":
    control_table(); outcomes_table(); matched_table(); th_table(); perplayer_table(); audit_table()
    print("tables written to", P3)
