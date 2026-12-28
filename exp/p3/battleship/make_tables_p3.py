"""LaTeX tables for Paper 3 (Battleship).

Inputs: out/ai_summary.json (analyze_ai.py), out/bs_analysis.json (bs_analysis.py: two-way bootstrap, answer-conditioned
human posterior, question measures, sink-all goal, contamination tests, set P), out/bs_extra.json (bs_extra.py:
per-game precision/F1), ../transcripts/{audit,sessions}.json.
Output: papers/p3_human_vs_agent/tab_bs_{control,outcomes,matched,contam,questions,perplayer,audit}.tex
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = json.load(open(HERE / "out" / "ai_summary.json"))
R2 = json.load(open(HERE / "out" / "bs_analysis.json"))
X2 = json.load(open(HERE / "out" / "bs_extra.json"))
P3 = HERE.parents[2] / "papers" / "p3_human_vs_agent"
G = S["groups"]
HUM = "Human/H(free-text, 92.5%)"
HF = R2["a_human_full_posterior"]["two-way"]       # humans, answer-conditioned posterior, two-way CIs
DAG = "$^{\\ddagger}$"
SCRIPTED = ("$^{\\ddagger}$Condition B: the games were played by a program that the agent wrote and ran in its session "
            "(one session per cell).")

ROWS = [  # (label, key, section heading)
    ("Humans (42 captains)", HUM, None),
    (None, None, "shots only (set N)"),
    ("AI-A (nA1, nA2)", "AI-A/N", None), ("AI-B (nB1)" + DAG, "AI-B/N", None), ("Bayes-greedy ref.", "REF-greedy/H", None),
    (None, None, "noisy yes/no questions, $p=0.925$: independent errors (set Q) or persistent errors (set P)"),
    ("AI-A, Q (qA1, qA2)", "AI-A/Q", None), ("AI-B, Q (qB1)" + DAG, "AI-B/Q", None),
    ("AI-A, P (pA1--pA4)", "AI-A/P", None), ("AI-B, P (pB1)" + DAG, "AI-B/P", None),
    ("noisy-q ref. (max-info)", "REF-qa_noisy_info/H", None), ("noisy-q ref. (myopic VOI)", "REF-qa_noisy/H", None),
    (None, None, "exact yes/no questions (sets H, T, F)"),
    ("AI-A, H (a1--a3)", "AI-A/H", None), ("AI-A, T (tA1--tA4)", "AI-A/T", None),
    ("AI-B, H (b1)" + DAG, "AI-B/H", None), ("AI-B, H (tB1)" + DAG, "AI-Bss/H", None),
    ("AI-B, T (tB1)" + DAG, "AI-Bss/T", None), ("AI-B, F (b2)" + DAG, "AI-B/F", None),
    ("exact-q ref., H (max-info)", "REF-qa_exact_info/H", None), ("exact-q ref., F (max-info)", "REF-qa_exact_info/F", None),
    ("Bayes-greedy ref., F", "REF-greedy/F", None),
]


def ci(d, p=2):
    return f"{d['est']:.{p}f} [{d['lo']:.{p}f}, {d['hi']:.{p}f}]"


def num(d, p=2):
    return f"{d['est']:.{p}f}"


def table(spec, header, body, caption, label, place="!t", size="\\footnotesize", sep="2.5pt"):
    return ("\\begin{table}[" + place + "]\n\\centering" + size + "\n\\setlength{\\tabcolsep}{" + sep + "}\n"
            "\\resizebox{\\textwidth}{!}{%\n\\begin{tabular}{" + spec + "}\n\\toprule\n" + header + "\n\\midrule\n"
            + "\n".join(body) + "\n\\bottomrule\n\\end{tabular}}\n\\caption{" + caption + "}\n\\label{" + label + "}\n\\end{table}\n")


def control_table():
    L = []
    for lab, k, ch in ROWS:
        if k is None:
            L.append(f"\\multicolumn{{9}}{{l}}{{\\emph{{{ch}}}}}\\\\")
            continue
        g = G[k]; P = dict(g["pooled"]); hum = k == HUM
        own = g.get("eps_ref", {}).get("own_channel")
        if k.startswith("REF"):
            ag, st = k[4:].split("/")
            chan = "shots_only" if ag == "greedy" else ("noisy_q" if "noisy" in ag else "exact_q")
            ref = S["Gamma_star_ref"][f"{chan}/{st}"]
            e = {kk: P["Gamma"][kk] / ref[1] for kk in ("est", "lo", "hi")}
            eps = "1 (denominator)" if ref[0] == ag else ci(e)
        else:
            eps = ci(own["eps"]) if own else "--"
        if hum:
            P.update(Gamma=HF["Gamma"], Gamma_q=HF["Gamma_q"], luck_full=HF["luck_full"], conv_loss_full=HF["conv_loss_full"])
            eps += "$^{b}$"
        cl = P["conv_loss_full"]["est"]
        L.append(" & ".join([lab, f"{P['s']['est']:.3f}", f"{P['s0']['est']:.3f}", "\\textbf{" + ci(P["Gamma"]) + "}",
                             num(P["Gamma_shots"]), num(P["Gamma_q"]) + ("$^{a}$" if hum else ""), num(P["luck_full"]),
                             "0.000" if abs(cl) < 5e-4 else f"{cl:.3f}", eps]) + "\\\\")
    cap = ("Battleship, goal G1 (this shot hits): control $\\Gamma=\\log_2(s/s_0)$ in bits per shot, shot-pooled, with the exact "
           "decomposition $\\Gamma=\\Gsh+\\Gq+\\text{residual}$ of~\\eqref{eq:bs-identity} and the greedy-hit deficit "
           "$\\log(s^{\\mathrm{full}}_{\\mathrm{pred}}/s^{\\mathrm{full}}_{\\mathrm{conv}})\\le0$. "
           "$\\eref=\\Gamma/\\Gamma_{\\mathrm{ref}}$ against the best reference agent with the same channel on the same boards "
           "(the row marked ``denominator''); references are myopic, so $\\Gamma_{\\mathrm{ref}}$ is a lower bound on $\\Gamma^*$ and "
           "$\\eref>1$ is possible; set P is referred to the independent-noise reference. CIs: humans two-way (captain $\\times$ board), "
           "all others by board. $^{a}$Humans: from the 686 answered questions that translate into the referee's formal forms "
           "(Section~\\ref{sec:bs-humanq}); the untranslated third stays in the residual. $^{b}$Against the noisy formal "
           "max-information reference, not the humans' own free-text channel. " + SCRIPTED +
           " Sources: \\file{exp/p3/battleship/out/ai\\_summary.json}, \\file{out/bs\\_analysis.json}.")
    hdr = ("group & $s$ & $s_0$ & $\\Gamma$ [95\\% CI] & $\\Gsh$ & $\\Gq$ & residual & greedy-hit deficit & $\\eref$ [CI]\\\\")
    open(P3 / "tab_bs_control.tex", "w").write(table("lcccccccc", hdr, L, cap, "tab:bs-control"))


GM = X2["grand_metrics"]
SINK = R2["c_sink_all"]


def outcomes_table():
    L = []
    for lab, k, ch in ROWS:
        if k is None:
            L.append(f"\\multicolumn{{9}}{{l}}{{\\emph{{{ch}}}}}\\\\")
            continue
        g = G[k]
        nq = g.get("n_questions")
        bq = g.get("bits_per_question"); eb = g.get("exp_bits_per_question")
        qcell = "8.2 (free text)" if k == HUM else (f"{nq['est']:.1f}" if nq else "0")
        bcell = "--" if (bq is None or k == HUM or (nq and nq["est"] == 0)) else f"{bq['est']:.2f} / {eb['est']:.2f}"
        gk = "humans" if k == HUM else k
        f1 = f"{GM[gk]['f1_per_game']:.2f}" if gk in GM else "--"
        sk = SINK.get(gk)
        med = f"{sk['median_shots_to_win(loss=inf)']:.1f}" if sk else "--"
        L.append(" & ".join([lab, str(g["n_games"]), f"{g['won']['est']:.2f}", ci(g["n_shots"], 1), ci(g["misses"], 1),
                             qcell, bcell, f1, med]) + "\\\\")
    hdr = ("group & games & win & shots/game & misses/game & questions/game & bits/question & F1 & median shots\\\\\n"
           " & & & & & & (realized / expected) & (per game) & to win$^{a}$\\\\")
    cap = ("Battleship outcomes per game (means; 95\\% cluster-bootstrap CIs, humans by captain, others by board). A game is won "
           "when all four ships are sunk within 40 shots. Bits per question: realized $-\\log P(\\text{answer})$ and expected "
           "Shannon information about the board (for noisy answers the mutual information, at most $1-h_2(0.075)=0.62$). F1: "
           "the targeting score of \\citet{grand2026battleship} (harmonic mean of per-game precision and recall), as a per-game "
           "mean. $^{a}$Losses counted as $\\infty$. " + SCRIPTED + " Sources: \\file{exp/p3/battleship/out/ai\\_summary.json}, "
           "\\file{out/bs\\_analysis.json}, \\file{out/bs\\_extra.json}.")
    open(P3 / "tab_bs_outcomes.tex", "w").write(table("lcccccccc", hdr, L, cap, "tab:bs-outcomes", sep="3pt"))


def matched_table():
    d = R2["d_f_human_vs_agent"]["agent_minus_human"]
    rows = [("agent without questions (N)", "AI-A (nA1, nA2)", "AI-A/N"), ("", "AI-B (nB1)" + DAG, "AI-B/N"),
            ("noisy questions, independent errors (Q)", "AI-A (qA1, qA2)", "AI-A/Q"), ("", "AI-B (qB1)" + DAG, "AI-B/Q"),
            ("noisy questions, persistent errors (P)", "AI-A (pA1--pA4)", "AI-A/P"), ("", "AI-B (pB1)" + DAG, "AI-B/P"),
            ("exact questions (H)", "AI-A (a1--a3)", "AI-A/H"), ("", "AI-B (b1)" + DAG, "AI-B/H"), ("", "AI-B (tB1)" + DAG, "AI-Bss/H"),
            ("exact questions (T)", "AI-A (tA1--tA4)", "AI-A/T"), ("", "AI-B (tB1)" + DAG, "AI-Bss/T")]
    L = []
    for ch, lab, k in rows:
        v = d[k]
        lo, hi = v["diff_two-way_90"]
        tost = "yes" if v["TOST_margin0.2_equivalent"] else "no"
        L.append(" & ".join([ch, lab, f"{v['agent_Gamma']:.2f}", ci(v["diff_two-way"]), f"[{lo:.2f}, {hi:.2f}]", tost,
                             ci(v["minus_human_Gamma_shots"])]) + "\\\\")
    hdr = ("channel (agent) & agent & $\\Gamma$ agent & $-$ humans with questions [95\\% CI] & 90\\% CI & within $\\pm0.2$ (TOST) & "
           "$-$ human shots-only proxy $\\Gsh$ [95\\% CI]\\\\")
    cap = ("The agent against the humans on the same 18 boards (humans: $\\Gamma=0.76$, free-text questions to a partner who was "
           "right 92.5\\% of the time; shots-only proxy $\\Gsh=0.50$, their control predicted from shot information alone). "
           "Differences in bits per shot; two-way bootstrap (captain $\\times$ board for the humans, the same board weights for the "
           "agent; $B=10{,}000$); no session variance is included. TOST: both one-sided 5\\% tests reject a "
           "difference of $0.2$ bits per shot; with the session variance added (one-degree-of-freedom estimate 0.20), the "
           "no-question arm is equivalent only within about $\\pm0.3$ (A) and $\\pm0.4$ (B) (see text). Only the agent's channel changes between rows; the humans always had questions. "
           + SCRIPTED + " Source: \\file{exp/p3/battleship/out/bs\\_analysis.json}.")
    open(P3 / "tab_bs_matched.tex", "w").write(table("llccccc", hdr, L, cap, "tab:bs-matched", sep="3pt"))


def contam_table():
    t = S["same_session_TH_test"]
    g = R2["g_contamination"]
    r = g["reasoning_only_T_vs_H"]
    names = {"s": "hit rate $s$", "Gamma": "$\\Gamma$", "Gamma_shots": "$\\Gsh$", "Gamma_q": "$\\Gq$", "luck_full": "residual"}
    L = ["\\multicolumn{5}{l}{\\emph{reasoning only (A): tA1--tA4 on T against a1--a3 on H, separate sessions}}\\\\"]
    for k in ("s", "Gamma", "Gamma_shots", "Gamma_q", "luck_full"):
        v = r[k]
        L.append(f"{names[k]} & {v['T']:.3f} & {v['H']:.3f} & {ci(v['diff_H_minus_T'], 3)} & {v['diff_H_minus_T']['p_two_sided']:.2f}\\\\")
    sb = r["shots_H_minus_T_per_board"]
    L.append(f"shots (total over 18 games) & {sb['total_T']:.0f} & {sb['total_H']:.0f} & {sb['mean']:+.2f} per board & {sb['signflip_p_exact']:.2f}$^{{a}}$\\\\")
    L.append("\\multicolumn{5}{l}{\\emph{scratchpad program (B): tB1 on T and H in one session, order counterbalanced (T first on 9 of 18 boards)}}\\\\")
    for k in ("s", "Gamma", "Gamma_shots", "Gamma_q", "luck_full"):
        L.append(f"{names[k]} & {t[k]['T']:.3f} & {t[k]['H']:.3f} & {ci(t[k]['diff_H_minus_T'], 3)} & {t[k]['p_boot_two_sided']:.2f}\\\\")
    L.append(f"shots (total over 18 games) & {t['total_n_shots']['T']} & {t['total_n_shots']['H']} & "
             f"{ci(t['per_board_diff_n_shots_H_minus_T'], 2)} per board & {t['signflip_p_shots']:.2f}$^{{a}}$\\\\")
    hdr = "quantity & T (transformed) & H (published) & H $-$ T [95\\% CI] & $p$\\\\"
    cap = ("Contamination checks on the public boards. T: each human board under a non-identity rotation or reflection (same "
           "prior and posterior structure); H: the boards as published. Paired by source board; board bootstrap; $p$ two-sided "
           "bootstrap; descriptive (no multiplicity adjustment). Only the reasoning-only comparison can detect board knowledge "
           "held by the model: tB1's games were played by a deterministic program reading only the referee's state, so its "
           "panel checks the program's symmetry invariance (6 of 18 boards have identical shot counts on T and H). The residual "
           "intervals are board-bootstrap only; between-session variation of the residual is about as large (see text), which "
           "also reports the question-answer residual. "
           "$^{a}$Exact sign-flip test on per-board shot differences. Sources: \\file{exp/p3/battleship/out/bs\\_analysis.json}, "
           "\\file{out/ai\\_summary.json}.")
    open(P3 / "tab_bs_contam.tex", "w").write(table("lcccc", hdr, L, cap, "tab:bs-contam", sep="3pt"))


def questions_table():
    qm = R2["b_question_measures"]
    h = qm["humans_translated"]; hs = qm["humans_per_game_sums_translated"]
    rows = [("Humans (translated questions)", None), ("AI-A, Q", "AI-A/Q"), ("AI-B, Q" + DAG, "AI-B/Q"), ("AI-A, P", "AI-A/P"),
            ("AI-B, P" + DAG, "AI-B/P"), ("AI-A, H", "AI-A/H"), ("AI-A, T", "AI-A/T"), ("AI-B, H (b1)" + DAG, "AI-B/H"),
            ("AI-B, H (tB1)" + DAG, "AI-Bss/H")]
    L = []
    for lab, k in rows:
        v = h if k is None else qm["agents"][k]
        qpg = (f"{qm['humans_questions_per_game']['all']:.1f} (5.4 transl.)" if k is None else f"{v['questions_per_game']:.1f}")
        pg = hs if k is None else v["per_game_sums"]
        L.append(" & ".join([lab, str(v["n_questions"]), qpg, ci(v["EIG_0.1"], 3) if k is None else num(v["EIG_0.1"], 3),
                             num(v["EIG_0.075"], 3), ci(v["PG_0.075"], 3) if k is None else num(v["PG_0.075"], 3),
                             ci(v["Linf_0.075"], 3) if k is None else num(v["Linf_0.075"], 3), num(v["WC_actual"], 3),
                             f"{pg['EIG_0.075']:.2f}"]) + "\\\\")
    hdr = ("group & questions & per game & EIG$_{0.1}$ & EIG$_{0.075}$ & PG$_{0.075}$ & $L_\\infty$ (hit & worst-case & "
           "EIG$_{0.075}$ per game\\\\\n & & & (Shannon) & (Shannon) & (prob.\\ gain) & $g$-leakage) & bits & (Shannon)\\\\")
    cap = ("Question quality under one posterior and one set of measures, per question (means; humans with captain-clustered CIs). "
           "Each question is scored under the exact posterior just before it, as if its answer were correct with probability "
           "$1-\\epsilon$: EIG$_\\epsilon$, expected Shannon information about the board (the measure of "
           "\\citealp{grand2026battleship}, who use $\\epsilon=0.1$); PG$_\\epsilon$, probability gain $\\E_a\\max_xp(x\\mid a)-\\max_xp(x)$ "
           "for the next shot \\citep{nelson2005finding}; $L_\\infty=\\log_2\\big(\\E_a\\max_xp(x\\mid a)/\\max_xp(x)\\big)$, the "
           "multiplicative $g$-leakage of the answer for the hit gain function, the currency of $\\Gamma$ (a goal-specific "
           "generalization of probability gain, not a min-entropy measure, since tile marginals do not sum to one); worst-case bits, the "
           "maximal leakage of the question channel actually used ($\\log_22(1-\\epsilon)=0.888$ for any non-redundant noisy "
           "question, 1 for an exact one). Humans: the 686 answered questions that translate into the referee's formal forms. "
           + SCRIPTED + " Source: \\file{exp/p3/battleship/out/bs\\_analysis.json}.")
    open(P3 / "tab_bs_questions.tex", "w").write(table("lcccccccc", hdr, L, cap, "tab:bs-questions", sep="3pt"))


def perplayer_table():
    L = []
    cond = {"AI-A": "A", "AI-B": "B", "AI-Bss": "B"}
    for k, d in S["per_player"].items():
        pl, st = k.split("/")
        bq = "--" if d["bits_per_question"] is None or d["bits_per_question"] != d["bits_per_question"] else f"{d['bits_per_question']:.2f}"
        L.append(" & ".join([pl, st, cond[d["condition"]], str(d["games"]), str(d["won"]), str(d["shots"]), str(d["misses"]),
                             str(d["questions"]), bq, f"{d['s']:.3f}", ci(d["Gamma"]), f"{d['luck_full']:.3f}",
                             f"{d['conv_loss_full']:.3f}"]) + "\\\\")
    hdr = ("player & set & cond. & games & won & shots & misses & questions & bits/q & $s$ & $\\Gamma$ [95\\% CI, boards] & "
           "residual & greedy-hit deficit\\\\")
    cap = ("Battleship results per player identity (resumed sessions are merged with their player). Bits per question: "
           "realized. Source: \\file{exp/p3/battleship/out/ai\\_summary.json} (\\texttt{per\\_player}).")
    open(P3 / "tab_bs_perplayer.tex", "w").write(table("lllrrrrrrrcrr", hdr, L, cap, "tab:bs-perplayer", place="!htbp", sep="3pt"))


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
    hdr = ("session & player & sets & cond. & resumed & minutes & output tokens & tool calls & external/file URLs & "
           "paths outside scratch & repo/key/source refs & turns with $\\ge2$ shots\\\\")
    cap = ("Battleship subject sessions and transcript audit (\\file{exp/p3/transcripts/export\\_audit\\_bs.py}; "
           "\\file{sessions.json}, \\file{audit.json}). ``Repo/key/source refs'' counts mentions of the study's code directory, referee "
           "code, answer keys, noise keys, the BattleshipQA sources or GitHub in any tool-call argument.")
    open(P3 / "tab_bs_audit.tex", "w").write(table("lllllrrrrrrr", hdr, L, cap, "tab:bs-audit", place="!htbp", sep="3pt"))


if __name__ == "__main__":
    control_table(); outcomes_table(); matched_table(); contam_table(); questions_table(); perplayer_table(); audit_table()
    print("tables written to", P3)
