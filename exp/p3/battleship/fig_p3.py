"""Figure for Paper 3: Battleship control per shot (Gamma, bits/shot) by question channel, humans vs AI vs references
(sets N, Q, P, H, T, F; B bars are agent-written programs; CIs: humans by captain, others by board).
Input : out/ai_summary.json (analyze_ai.py).  Output: papers/p3_human_vs_agent/figs/bs_gamma_by_channel.{pdf,png}
"""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
S = json.load(open(HERE / "out" / "ai_summary.json"))
FIG = HERE.parents[2] / "papers" / "p3_human_vs_agent" / "figs"
FIG.mkdir(parents=True, exist_ok=True)
G = S["groups"]


def g(k, key="Gamma"):
    d = G[k]["pooled"][key]
    return d["est"], d["lo"], d["hi"]


hum = g("Human/H(free-text, 92.5%)")
hum_shots = g("Human/H(free-text, 92.5%)", "Gamma_shots")
panels = [
    ("shots only (set N)", [("humans$^\\dagger$", hum_shots, "0.55"),
                            ("AI-A", g("AI-A/N"), "C0"), ("AI-B", g("AI-B/N"), "C1"),
                            ("Bayes-greedy ref.", g("REF-greedy/H"), "0.2")]),
    ("noisy yes/no questions, 92.5% (sets Q, P)", [("humans", hum, "0.55"),
                                                ("AI-A (Q)", g("AI-A/Q"), "C0"), ("AI-B (Q)", g("AI-B/Q"), "C1"),
                                                ("AI-A (P)", g("AI-A/P"), "C0"), ("AI-B (P)", g("AI-B/P"), "C1"),
                                                ("noisy-q ref.", g("REF-qa_noisy_info/H"), "0.2")]),
    ("exact yes/no questions (sets H, T, F)", [("AI-A (H)", g("AI-A/H"), "C0"), ("AI-A (T)", g("AI-A/T"), "C0"), ("AI-B (H, b1)", g("AI-B/H"), "C1"),
                                               ("AI-B (H, tB1)", g("AI-Bss/H"), "C1"), ("AI-B (T, tB1)", g("AI-Bss/T"), "C1"),
                                               ("AI-B (F, b2)", g("AI-B/F"), "C1"),
                                               ("exact-q ref. (H)", g("REF-qa_exact_info/H"), "0.2")]),
]
fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.2), sharey=True, gridspec_kw={"width_ratios": [4, 6, 7]})
for ax, (title, rows) in zip(axes, panels):
    for i, (lab, (e, lo, hi), col) in enumerate(rows):
        ax.bar(i, e, color=col, alpha=0.85 if col != "0.55" else 0.6, width=0.7)
        ax.errorbar(i, e, yerr=[[e - lo], [hi - e]], color="k", capsize=3, lw=1)
    ax.axhline(hum[0], color="0.4", ls=":", lw=1)
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels([r[0] for r in rows], rotation=35, ha="right", fontsize=7.5)
    ax.set_title(title, fontsize=9)
axes[0].set_ylabel("control $\\Gamma=\\log_2(s/s_0)$, bits per shot")
axes[0].set_ylim(0, 2.0)
axes[2].axhline(1.95, color="0.6", ls="--", lw=0.8)
axes[2].text(-0.3, 1.80, "ceiling $\\log_2(1/s_0)\\approx1.95$", fontsize=7, ha="left", color="0.4")
fig.tight_layout()
fig.savefig(FIG / "bs_gamma_by_channel.pdf")
fig.savefig(FIG / "bs_gamma_by_channel.png", dpi=150)
print("wrote", FIG / "bs_gamma_by_channel.pdf")
