"""Paper figure v2_wordle_gamma: control Gamma_t vs feedback rounds for the unbiased human baseline
(NYT WordleBot, 268 post-launch 2022 days), self-reported MCM tweets on the same days, and the reference
agents over all 2315 answers, against the T1+T3 ceiling. Inputs: exp/out/agent_metrics.csv,
exp/v2/out/v2_compare_2022.csv. Output: paper/figs/v2_wordle_gamma.{pdf,png}.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FIGS = ROOT / "paper" / "figs"
NA, S0, L243, LAM1 = 2315, 1 / 2315, np.log2(243), 150

am = pd.read_csv(ROOT / "exp" / "out" / "agent_metrics.csv")
cmp_ = pd.read_csv(HERE / "out" / "v2_compare_2022.csv")
post = cmp_[(cmp_.set == "post_launch") & (cmp_.guess != "mean_tries_X7")].copy()
post["k"] = post.guess.astype(int)
post = post.sort_values("k")

fig, ax = plt.subplots(figsize=(6.2, 3.9))
t = np.arange(6)
ab = am[am.agent == "bayes"].set_index("t")
ac = am[am.agent == "consrand"].set_index("t")
abl = am[am.agent == "blind"].set_index("t")
ax.plot(t, np.minimum(np.log2(NA), t * L243), "k--", lw=1, label=r"ceiling $\min(\log_2 2315,\ t\log_2 243)$")
ax.plot([1], [np.log2(LAM1)], "k*", ms=9, label=r"exact one-round ceiling $\log_2 150$")
ax.plot(t, np.where(ab.s[t] > 0, np.log2(np.maximum(ab.s[t], 1e-12) / S0), np.nan), "o-", color="C0",
        label="Bayes-greedy (all 2315)")
ax.plot(t, np.log2(ac.s[t] / S0), "s-", color="C1", label="consistent-random (all 2315)")
ax.plot(t, np.log2(abl.s[t] / S0), "^-", color="C2", label="blind random")
for col, fmt, c, lab in [("wordlebot_all", "D-", "k", "humans: NYT WordleBot (268 days, all plays)"),
                         ("mcm_tweets", "v:", "C3", "humans: MCM tweets (same days, self-reported)")]:
    s, lo, hi = post[col].to_numpy(), post[col + "_lo"].to_numpy(), post[col + "_hi"].to_numpy()
    ax.errorbar(t, np.log2(s / S0), yerr=[np.log2(s / lo), np.log2(hi / s)], fmt=fmt, color=c, ms=4,
                capsize=2, label=lab)
ax.set_xlabel("t = rounds of feedback before the guess (guess number t+1)")
ax.set_ylabel(r"control $\Gamma_t=\log_2(s_{t+1}/s_0)$ [bits]")
ax.set_ylim(-0.5, 12)
ax.legend(fontsize=7, loc="center right", bbox_to_anchor=(1.0, 0.47))
fig.tight_layout()
fig.savefig(FIGS / "v2_wordle_gamma.pdf")
fig.savefig(FIGS / "v2_wordle_gamma.png", dpi=200)
g0 = np.log2(post.wordlebot_all.iloc[0] / S0)
print(f"WordleBot Gamma_0 = {g0:.3f} bits; Gamma_1 = {np.log2(post.wordlebot_all.iloc[1] / S0):.3f}")
