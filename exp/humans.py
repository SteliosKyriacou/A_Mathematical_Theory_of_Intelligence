"""Human (MCM 2023 Problem C) analysis vs reference agents on the same words.
Outputs: out/human_summary.csv, out/human_per_day.csv, out/human_forensics.json, figures in paper/figs/.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from wordle import DATA, FIGS, OUT, load_words
from agents_common import entropies_first_guess

RNG = np.random.default_rng(2026)
B = 10000
ANS = load_words("answers.txt")
NA = len(ANS)
S0 = 1 / NA
L243 = np.log2(243)
PC = ["p1", "p2", "p3", "p4", "p5", "p6", "pX"]

h = pd.read_csv(os.path.join(DATA, "human_mcm.csv"), parse_dates=["date"])
pw = pd.read_csv(os.path.join(OUT, "agents_per_word.csv")).set_index("word")
am = pd.read_csv(os.path.join(OUT, "agent_metrics.csv"))
h = h.join(pw, on="word")
assert h.bayes_n.notna().all()

pct = h[PC].to_numpy(float)
pct = pct / pct.sum(1, keepdims=True)  # renormalise rounding (sums 98..102)
cum = np.cumsum(pct[:, :6], axis=1)  # cum[:, t] = P(solved within t+1)
for t in range(6):
    h[f"s{t}"] = cum[:, t]
h["mean_tries_7X"] = (pct * np.arange(1, 8)).sum(1)  # X counted as 7
bay = np.stack([(h.bayes_n <= t + 1).to_numpy(float) for t in range(6)], 1)
cr = np.stack([h[f"consrand_p_le{t + 1}"].to_numpy(float) for t in range(6)], 1)
h.to_csv(os.path.join(OUT, "human_per_day.csv"), index=False)


def boot_mean(x, w=None):
    idx = RNG.integers(0, len(x), size=(B, len(x)))
    if w is None:
        m = x[idx].mean(1)
    else:
        m = (x[idx] * w[idx]).sum(1) / w[idx].sum(1)
    return np.percentile(m, [2.5, 97.5])


rows = []
wts = h.n_reported.to_numpy(float)
wts_ok = np.where(h.n_reported_suspect, np.nan, wts)
for t in range(6):
    x = cum[:, t]
    m = x.mean()
    lo, hi = boot_mean(x)
    wm = np.nansum(x * wts_ok) / np.nansum(wts_ok)
    a_b = am[(am.agent == "bayes") & (am.t == t)].iloc[0]
    rows.append({"t": t, "guess": t + 1,
                 "human_s_daymean": m, "human_s_lo": lo, "human_s_hi": hi, "human_s_reportweighted": wm,
                 "human_Gamma": np.log2(m / S0), "human_Gamma_lo": np.log2(lo / S0) if lo > 0 else -np.inf,
                 "human_Gamma_hi": np.log2(hi / S0),
                 "bayes_s_same_words": bay[:, t].mean(), "consrand_s_same_words": cr[:, t].mean(),
                 "bayes_Gamma_same_words": np.log2(bay[:, t].mean() / S0) if bay[:, t].mean() > 0 else -np.inf,
                 "consrand_Gamma_same_words": np.log2(cr[:, t].mean() / S0),
                 "bayes_Lambda_all2315": a_b.Lambda,
                 "ceiling_card": min(np.log2(NA), t * L243),
                 "human_exceeds_card_ceiling": bool(np.log2(m / S0) > min(np.log2(NA), t * L243) + 1e-12)})
summ = pd.DataFrame(rows)
summ.to_csv(os.path.join(OUT, "human_summary.csv"), index=False)

# ---------------- forensics: first-try wins ----------------
p1 = h.p1.to_numpy(float) / 100
p1n = pct[:, 0]
lo_r = np.clip(h.p1 - 0.5, 0, None).to_numpy() / 100  # integer rounding bounds
hi_r = (h.p1 + 0.5).to_numpy() / 100
lo, hi = boot_mean(p1n)
# report-weighted
wm = np.nansum(p1n * wts_ok) / np.nansum(wts_ok)
# day-specific blind value if players know past answers are never repeated: s0_c = 1/(2315 - #past answers)
past = h.contest.to_numpy()  # contest k is the (k+1)-th puzzle (contest 0 = 19 Jun 2021)
s0_norep = 1 / (NA - past)
# objective 'starter-word' proxy: first-guess entropy of the answer word (humans favour high-coverage starters)
H1 = entropies_first_guess()
h["word_first_guess_entropy"] = h.word.map(H1)
h["word_entropy_rank_among_answers"] = h.word.map(pd.Series(H1).rank(ascending=False))
rho, prho = stats.spearmanr(h.word_first_guess_entropy, h.p1)
top = h.sort_values(["p1", "n_reported"], ascending=False).head(12)[
    ["date", "contest", "word", "n_reported", "p1", "word_entropy_rank_among_answers"]]
# days where 1st-try rate is significantly above s0 even at the bottom of the rounding interval
n_days_above = int((lo_r > S0).sum())
fx = {
    "s0": S0,
    "first_try_daymean": float(p1n.mean()), "first_try_daymean_CI95": [float(lo), float(hi)],
    "first_try_reportweighted": float(wm),
    "first_try_rounding_bounds_daymean": [float(lo_r.mean()), float(hi_r.mean())],
    "implied_bits_daymean": float(np.log2(p1n.mean() / S0)),
    "implied_bits_CI95": [float(np.log2(lo / S0)), float(np.log2(hi / S0))],
    "implied_bits_rounding_bounds": [float(np.log2(lo_r.mean() / S0)), float(np.log2(hi_r.mean() / S0))],
    "implied_bits_vs_norepeat_prior_daymean": float(np.log2(p1n.mean() / s0_norep.mean())),
    "norepeat_prior_gain_bits_range": [float(np.log2(NA * s0_norep.min())), float(np.log2(NA * s0_norep.max()))],
    "frac_days_p1_ge1pct": float((h.p1 >= 1).mean()),
    "n_days_lower_rounding_bound_above_s0": n_days_above, "n_days": int(len(h)),
    "max_day_p1": int(h.p1.max()), "max_day_implied_bits": float(np.log2(h.p1.max() / 100 / S0)),
    "spearman_p1_vs_word_first_guess_entropy": [float(rho), float(prho)],
    "top_first_try_days": top.astype(str).to_dict("records"),
}
# ---------------- time trends ----------------
h["month"] = h.date.dt.to_period("M").astype(str)
mon = h.groupby("month").agg(days=("word", "size"), p1=("p1", "mean"), s2=("s2", "mean"),
                             mean_tries=("mean_tries_7X", "mean"), hard_share=("hard_share", "mean"),
                             n_reported=("n_reported", "median"), bayes_mean=("bayes_n", "mean")).reset_index()
mon.to_csv(os.path.join(OUT, "human_monthly.csv"), index=False)
tr = {}
for c in ["p1", "mean_tries_7X", "hard_share", "s2"]:
    ok = h[c].notna()
    r = stats.spearmanr(h.contest[ok], h[c][ok])
    tr[c] = {"spearman_vs_time": float(r.statistic), "p": float(r.pvalue)}
# residual difficulty trend: human mean tries minus solver-based word difficulty
X = np.column_stack([np.ones(len(h)), h.contest, h.bayes_n, h.consrand_mean_n])
beta, *_ = np.linalg.lstsq(X, h.mean_tries_7X, rcond=None)
tr["ols_mean_tries_on_[1,contest,bayes_n,consrand_mean_n]"] = [float(b) for b in beta]
tr["corr_human_mean_tries_vs_consrand_mean_n"] = float(np.corrcoef(h.mean_tries_7X, h.consrand_mean_n)[0, 1])
tr["corr_human_mean_tries_vs_bayes_n"] = float(np.corrcoef(h.mean_tries_7X, h.bayes_n)[0, 1])
fx["trends"] = tr
# exact one-round ceiling: Lambda_1 <= max over first guesses of # distinct feedback patterns on the answers
from wordle import get_pattern_matrix
_P = get_pattern_matrix()
_npat = np.array([len(np.unique(r)) for r in _P])
_alw = load_words("allowed.txt")
LAM1 = int(_npat.max())
fx["t1_exact_ceiling"] = {"max_Lambda1": LAM1, "argmax_first_guesses": [_alw[i] for i in np.flatnonzero(_npat == LAM1)],
                          "s1_ceiling": LAM1 / NA, "human_s1_daymean": float(cum[:, 1].mean()),
                          "human_s1_CI95": [float(x) for x in boot_mean(cum[:, 1])],
                          "human_s1_over_ceiling": float(cum[:, 1].mean() / (LAM1 / NA)),
                          "consrand_s1_same_words": float(cr[:, 1].mean()), "bayes_s1_same_words": float(bay[:, 1].mean())}
json.dump(fx, open(os.path.join(OUT, "human_forensics.json"), "w"), indent=1, default=str)

pd.set_option("display.width", 250)
print(summ.round(4).to_string())
print(json.dumps({k: v for k, v in fx.items() if k != "top_first_try_days"}, indent=1, default=str))
print(top.to_string())
print(mon.round(3).to_string())

# ---------------- figures ----------------
os.makedirs(FIGS, exist_ok=True)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, name + ".pdf"))
    fig.savefig(os.path.join(FIGS, name + ".png"), dpi=200)
    plt.close(fig)


# Fig: Gamma_t for humans and agents vs ceilings
fig, ax = plt.subplots(figsize=(6.2, 4.2))
t = np.arange(6)
ab = am[am.agent == "bayes"].set_index("t")
ac = am[am.agent == "consrand"].set_index("t")
abl = am[am.agent == "blind"].set_index("t")
ax.plot(t, np.minimum(np.log2(NA), t * L243), "k--", label=r"ceiling $\min(\log_2 2315,\ t\log_2 243)$")
ax.plot([1], [np.log2(LAM1)], "k*", ms=9, label=r"exact $t{=}1$ ceiling $\log_2\max_g\Lambda_1(g)=\log_2 %d$" % LAM1)
ax.plot(t, ab.log2Lambda[t], "k:", label=r"$\log_2\Lambda_t$ (Bayes solver channel)")
ax.plot(t, ab.I[t], color="C0", alpha=.5, lw=1, ls="-.", label=r"$I_t$ Bayes (info acquired)")
ax.plot(t, np.where(ab.s[t] > 0, np.log2(np.maximum(ab.s[t], 1e-12) / S0), np.nan), "o-", color="C0", label="Bayes max-entropy solver")
ax.plot(t, np.log2(ac.s[t] / S0), "s-", color="C1", label="consistent-random (20 seeds)")
ax.plot(t, np.log2(abl.s[t] / S0), "^-", color="C2", label="blind random")
hs = summ.human_s_daymean.to_numpy()
ax.errorbar(t, np.log2(hs / S0), yerr=[np.log2(hs / summ.human_s_lo), np.log2(summ.human_s_hi / hs)],
            fmt="D-", color="C3", label="humans (MCM 2022, 358 days)")
ax.set_xlabel("t = rounds of feedback before the guess (guess number t+1)")
ax.set_ylabel(r"control $\Gamma_t=\log_2(s_t/s_0)$ [bits]")
ax.set_ylim(-0.5, 12)
ax.legend(fontsize=7, loc="lower right")
save(fig, "wordle_gamma")

# Fig: cumulative success
fig, ax = plt.subplots(figsize=(6, 4))
g = np.arange(1, 7)
ax.plot(g, hs, "D-", color="C3", label="humans")
ax.plot(g, bay.mean(0), "o-", color="C0", label="Bayes solver (same words)")
ax.plot(g, cr.mean(0), "s-", color="C1", label="consistent-random (same words)")
ax.plot(g, np.minimum(1, ab.Lambda[t].to_numpy() * S0), "k:", label=r"$\Lambda_t s_0$ (Bayes channel)")
ax.set_xlabel("guess number")
ax.set_ylabel("P(solved by guess)")
ax.legend(fontsize=8)
save(fig, "wordle_cdf")

# Fig: forensics first-try
fig, axs = plt.subplots(1, 2, figsize=(9, 3.6))
axs[0].plot(h.date, h.p1, ".", ms=4, color="C3")
axs[0].axhline(100 * S0, color="k", ls="--", lw=1, label=r"$s_0=1/2315$ (0.043%)")
for j, (_, r) in enumerate(top.head(6).iterrows()):
    axs[0].annotate(r.word, (r.date, r.p1), fontsize=7, xytext=(-28 if r.word == "dream" else 3, 2), textcoords="offset points")
axs[0].set_ylabel("first-try wins (%, integer-rounded)")
axs[0].legend(fontsize=7, loc="center right")
axs[0].set_ylim(-0.3, 6.8)
axs[0].tick_params(axis="x", rotation=30, labelsize=7)
axs[1].scatter(h.word_first_guess_entropy, h.p1 + RNG.uniform(-.15, .15, len(h)), s=6, color="C3")
axs[1].set_xlabel("answer word's entropy as a first guess [bits]")
axs[1].set_ylabel("first-try wins (%, jittered)")
axs[1].set_title(f"Spearman ρ={rho:.2f} (p={prho:.1g})", fontsize=8)
save(fig, "wordle_forensics")

# Fig: trends
fig, axs = plt.subplots(1, 3, figsize=(10, 3))
axs[0].plot(h.date, h.mean_tries_7X, ".", ms=3)
axs[0].set_title("human mean tries (X=7)", fontsize=9)
axs[1].plot(h.date, 100 * h.hard_share, ".", ms=3)
axs[1].set_title("hard-mode share (%)", fontsize=9)
axs[2].semilogy(h.date, h.n_reported, ".", ms=3)
axs[2].set_title("# reported results", fontsize=9)
for a in axs:
    a.tick_params(axis="x", rotation=30, labelsize=7)
save(fig, "wordle_human_trends")
print("figures written to", FIGS)
