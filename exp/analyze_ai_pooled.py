"""Pooled statistics for the AI-agent Wordle games, with bootstrap CIs over games.

Run after analyze_ai.py (which writes out/ai_per_game.csv and out/ai_per_guess.csv):
    ../.venv/bin/python analyze_ai_pooled.py

Outputs:
    out/ai_pooled.json          all pooled numbers quoted in the paper (Sec. AI agents)
    out/ai_pooled_curves.csv    cumulative success / control per guess for AI, humans, Bayes, cons-random, ceilings
    paper/figs/ai_pooled.{pdf,png}

Conventions: prior uniform over the 2315 answers, s0 = 1/2315. "Guess k" = solved within k guesses
(= after t = k-1 rounds of feedback).  Bootstrap: B = 10,000 resamples of the 40 games (seed 2026);
a cluster bootstrap over the 8 players (resampling players, keeping their 5 games) is reported as a
sensitivity check, because the 5 games of one player share one agent instance.
Paired comparisons resample games jointly, so AI, Bayes, cons-random and humans are compared on the
same words.
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
DATA = os.path.join(HERE, "data")
FIGS = os.path.abspath(os.path.join(HERE, "..", "paper", "figs"))
NA = 2315
S0 = 1 / NA
B = 10_000
K = 6
rng = np.random.default_rng(2026)

pg = pd.read_csv(os.path.join(OUT, "ai_per_game.csv"))
pq = pd.read_csv(os.path.join(OUT, "ai_per_guess.csv"))
pw = pd.read_csv(os.path.join(OUT, "agents_per_word.csv")).set_index("word")
hum = pd.read_csv(os.path.join(OUT, "human_per_day.csv")).set_index("contest")
assert len(pg) == 40 and pg.finished.all()

pg = pg.sort_values("game").reset_index(drop=True)
n = len(pg)
ks = np.arange(1, K + 1)

# per-game indicator matrices [game, k]: solved within k guesses
ai = np.array([[float(sa <= k) for k in ks] for sa in pg.solved_at.fillna(99)])
bay = np.array([[float(pw.loc[w, "bayes_n"] <= k) for k in ks] for w in pg.word])
cr = np.array([[pw.loc[w, f"consrand_p_le{k}"] for k in ks] for w in pg.word])
hp = hum.loc[pg.contest, ["p1", "p2", "p3", "p4", "p5", "p6", "pX"]].to_numpy(float)
hp = hp / hp.sum(1, keepdims=True)
hu = np.cumsum(hp[:, :K], 1)
mats = {"ai": ai, "bayes": bay, "consrand": cr, "humans": hu}

# Lambda_1 (number of distinct feedback patterns on the 2315 answers) for openers of interest
Pm = np.load(os.path.join(OUT, "patterns_allowed_x_answers.npy"))
alw = [w.strip() for w in open(os.path.join(DATA, "allowed.txt")) if w.strip()]
aidx = {w: i for i, w in enumerate(alw)}
npat = np.array([len(np.unique(Pm[i])) for i in range(Pm.shape[0])])
lam1 = {w: int(npat[aidx[w]]) for w in ["crane", "trace", "soare", "slate"]}
lam1_max = int(npat.max())
crane_rank = int((npat > lam1["crane"]).sum()) + 1

# bootstrap indices
idx_games = rng.integers(0, n, size=(B, n))
players = pg.player.to_numpy()
uplayers = np.unique(players)
rows_by_player = {p: np.flatnonzero(players == p) for p in uplayers}
idx_players = rng.integers(0, len(uplayers), size=(B, len(uplayers)))


def ci(x):
    return [float(np.quantile(x, 0.025)), float(np.quantile(x, 0.975))]


def boot_mean(m, cluster=False):
    if cluster:
        res = np.empty((B,) + m.shape[1:])
        for b in range(B):
            rr = np.concatenate([rows_by_player[uplayers[j]] for j in idx_players[b]])
            res[b] = m[rr].mean(0)
        return res
    return m[idx_games].mean(1)


def gamma(s):
    s = np.asarray(s, float)
    with np.errstate(divide="ignore"):
        return np.where(s > 0, np.log2(s / S0), -np.inf)


res = {"n_games": n, "n_players": int(len(uplayers)), "B": B, "seed": 2026, "s0": S0}
curves = []
for name, m in mats.items():
    pt = m.mean(0)
    bs = boot_mean(m)
    lo, hi = np.quantile(bs, 0.025, 0), np.quantile(bs, 0.975, 0)
    res[f"s_{name}"] = {int(k): {"s": float(pt[i]), "ci": [float(lo[i]), float(hi[i])],
                                 "Gamma": float(gamma(pt[i])),
                                 "Gamma_ci": [float(gamma(lo[i])), float(gamma(hi[i]))]}
                        for i, k in enumerate(ks)}
    if name == "ai":
        bc = boot_mean(m, cluster=True)
        res["s_ai_cluster_ci"] = {int(k): ci(bc[:, i]) for i, k in enumerate(ks)}
    for i, k in enumerate(ks):
        curves.append({"who": name, "guess": int(k), "s": pt[i], "lo": lo[i], "hi": hi[i],
                       "Gamma": float(gamma(pt[i]))})

# ceilings (uniform prior over all 2315 answers): s_k <= Lambda_{k-1} s0
ceil_card = np.minimum(1.0, 243.0 ** (ks - 1) / NA)
ceil_exact2 = lam1_max / NA
ceil_crane2 = lam1["crane"] / NA
for i, k in enumerate(ks):
    curves.append({"who": "ceiling_card", "guess": int(k), "s": ceil_card[i], "Gamma": float(gamma(ceil_card[i]))})
res["ceiling"] = {"card": {int(k): float(ceil_card[i]) for i, k in enumerate(ks)},
                  "guess2_exact_any_opener": ceil_exact2, "guess2_crane": ceil_crane2,
                  "Lambda1": lam1, "Lambda1_max": lam1_max, "crane_rank_by_Lambda1": crane_rank,
                  "Gamma_guess2_crane_bits": float(np.log2(lam1["crane"])),
                  "Gamma_guess2_exact_bits": float(np.log2(lam1_max))}

# paired differences AI - other (same words), bootstrap over games
res["paired_diff"] = {}
for other in ["bayes", "consrand", "humans"]:
    d = ai - mats[other]
    bs = boot_mean(d)
    bc = boot_mean(d, cluster=True)
    res["paired_diff"][other] = {int(k): {"diff": float(d[:, i].mean()), "ci": ci(bs[:, i]),
                                          "ci_cluster": ci(bc[:, i])} for i, k in enumerate(ks)}
# exact McNemar (binomial on discordant pairs) AI vs Bayes at guesses 2..4
res["mcnemar_ai_vs_bayes"] = {}
for k in [2, 3, 4]:
    i = k - 1
    b10 = int(((ai[:, i] == 1) & (bay[:, i] == 0)).sum())
    b01 = int(((ai[:, i] == 0) & (bay[:, i] == 1)).sum())
    p = float(stats.binomtest(b10, b10 + b01, 0.5).pvalue) if b10 + b01 else 1.0
    res["mcnemar_ai_vs_bayes"][k] = {"ai_only": b10, "bayes_only": b01, "p_two_sided": p}

# mean guesses to solve (all solved)
ng = pg.solved_at.to_numpy(float)
bng = np.array([pw.loc[w, "bayes_n"] for w in pg.word], float)
crng = np.array([pw.loc[w, "consrand_mean_n"] for w in pg.word], float)
hmt = pg.human_mean_tries.to_numpy(float)  # X counted as 7
res["mean_guesses"] = {
    "ai": float(ng.mean()), "ai_ci": ci(ng[idx_games].mean(1)),
    "ai_total_guesses": int(ng.sum()), "ai_solved": int(pg.solved_at.notna().sum()),
    "ai_distribution": {int(k): int((ng == k).sum()) for k in np.unique(ng)},
    "bayes_same_words": float(bng.mean()), "consrand_same_words": float(crng.mean()),
    "humans_same_days_meantries_X7": float(hmt.mean()),
    "ai_minus_bayes": float((ng - bng).mean()), "ai_minus_bayes_ci": ci((ng - bng)[idx_games].mean(1)),
    "ai_minus_humans": float((ng - hmt).mean()), "ai_minus_humans_ci": ci((ng - hmt)[idx_games].mean(1)),
}

# acquisition / conversion, pooled over guesses; bootstrap over games
pq = pq.merge(pg[["game"]], on="game")
gid = {g: i for i, g in enumerate(pg.game)}
pq["gi"] = pq.game.map(gid)


def pooled_rate(mask_fn, val_col):
    """ratio of sums over games -> pooled per-guess rate with bootstrap over games."""
    sub = pq[mask_fn(pq)]
    num = np.bincount(sub.gi, weights=sub[val_col].astype(float), minlength=n)
    den = np.bincount(sub.gi, minlength=n).astype(float)
    pt = num.sum() / den.sum()
    bs = num[idx_games].sum(1) / np.maximum(den[idx_games].sum(1), 1e-12)
    return {"rate": float(pt), "ci": ci(bs), "n_guesses": int(den.sum()), "n_true": float(num.sum())}


res["conversion"] = {
    "consistent_word_all_guesses": pooled_rate(lambda d: d.k >= 1, "consistent_word"),
    "consistent_word_after_first": pooled_rate(lambda d: d.k >= 2, "consistent_word"),
    "consistent_candidate_after_first": pooled_rate(lambda d: d.k >= 2, "consistent_candidate"),
}
# deliberate exploration: inconsistent guesses, their size of C before and realised bits
inc = pq[(pq.k >= 2) & (~pq.consistent_word)]
res["inconsistent_guesses"] = {
    "n": int(len(inc)), "C_before_median": float(inc.C_before.median()),
    "C_before_min": int(inc.C_before.min()), "C_before_max": int(inc.C_before.max()),
    "bits_mean": float(inc.bits.mean()), "acq_eff_mean": float(inc.acq_eff.mean()),
    "frac_leaving_C_after_le2": float((inc.C_after <= 2).mean()),
    "consistent_bits_mean_same_k": float(pq[(pq.k >= 2) & pq.consistent_word & (pq.C_before > 1)].bits.mean()),
}
# sure-win conversions: when |C| = 1 before a guess, did the agent play the remaining candidate?
sure = pq[pq.C_before == 1]
res["sure_wins"] = {"n_positions_with_C1": int(len(sure)),
                    "n_converted": int((sure.feedback == "GGGGG").sum())}
# acquisition efficiency: expected-information of the guess / max over allowed words (positions with |C|>1)
res["acquisition"] = {
    "acq_eff_positions_Cgt1": pooled_rate(lambda d: d.C_before > 1, "acq_eff"),
    "acq_eff_first_guess_crane": float(pq[pq.k == 1].acq_eff.iloc[0]),
    "acq_eff_after_first_Cgt1": pooled_rate(lambda d: (d.C_before > 1) & (d.k >= 2), "acq_eff"),
    "realised_bits_per_guess": pooled_rate(lambda d: d.k >= 1, "bits"),
    "H_crane": float(pq[pq.k == 1].H_guess.iloc[0]), "H_max_first": float(pq[pq.k == 1].H_max.iloc[0]),
}
res["openers"] = pq[pq.k == 1].guess.value_counts().to_dict()
res["openers_distinct"] = int(pq[pq.k == 1].guess.nunique())

# acquisition I_t (mean log2(2315/|C_t|)) vs Bayes on the same words, t = 1,2
bay_hist = {}
for line in open(os.path.join(OUT, "histories_bayes.jsonl")):
    d = json.loads(line)
    bay_hist[d["answer"]] = d
I_rows = {}
for t in [1, 2, 3]:
    ai_I, b_I = [], []
    for _, r in pg.iterrows():
        g = pq[pq.game == r.game].sort_values("k")
        sizes = [NA] + g.C_after.tolist()
        ai_I.append(np.log2(NA / (sizes[t] if t < len(sizes) else 1)))
        bs_ = bay_hist[r.word]["sizes"]
        b_I.append(np.log2(NA / (bs_[t] if t < len(bs_) else 1)))
    ai_I, b_I = np.array(ai_I), np.array(b_I)
    I_rows[t] = {"ai": float(ai_I.mean()), "ai_ci": ci(ai_I[idx_games].mean(1)),
                 "bayes_same_words": float(b_I.mean()), "diff_ci": ci((ai_I - b_I)[idx_games].mean(1))}
res["I_t_bits"] = I_rows

# per-player spread (5 games each)
pp = pg.groupby("player").agg(mean_guesses=("solved_at", "mean"))
cw = pq[pq.k >= 2].groupby("player").consistent_word.mean()
res["per_player"] = {"mean_guesses_range": [float(pp.mean_guesses.min()), float(pp.mean_guesses.max())],
                     "consistent_after_first_range": [float(cw.min()), float(cw.max())]}

# difficulty quartiles (human mean tries) -- 10 words each
sec = json.load(open(os.path.join(DATA, "ai_game_secrets.json")))["games"]
pg["quartile"] = pg.game.map(lambda g: sec[g]["quartile"])
res["by_quartile"] = {int(q): {"ai_mean": float(d.solved_at.mean()),
                               "bayes_mean": float(np.mean([pw.loc[w, "bayes_n"] for w in d.word])),
                               "humans_mean_tries": float(d.human_mean_tries.mean())}
                      for q, d in pg.groupby("quartile")}
rho = stats.spearmanr(pg.solved_at, pg.human_mean_tries)
res["spearman_ai_vs_human_difficulty"] = [float(rho.statistic), float(rho.pvalue)]
rho2 = stats.spearmanr(pg.solved_at, bng)
res["spearman_ai_vs_bayes_n"] = [float(rho2.statistic), float(rho2.pvalue)]

json.dump(res, open(os.path.join(OUT, "ai_pooled.json"), "w"), indent=1, default=float)
pd.DataFrame(curves).to_csv(os.path.join(OUT, "ai_pooled_curves.csv"), index=False)

# ---------------- figure ----------------
plt.rcParams.update({"font.size": 8})
fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.0))
style = {"ai": ("LLM agent (8 instances, 40 games)", "C3", "o-"),
         "humans": ("humans, same 40 days", "C0", "s-"),
         "bayes": ("Bayes-greedy solver", "C2", "^--"),
         "consrand": ("consistent-random", "C7", "v--")}
ax = axs[0]
for name, (lab, col, mk) in style.items():
    r = res[f"s_{name}"]
    s = np.array([r[k]["s"] for k in ks])
    lo = np.array([r[k]["ci"][0] for k in ks])
    hi = np.array([r[k]["ci"][1] for k in ks])
    ax.plot(ks, s, mk, color=col, label=lab, ms=4, lw=1.2)
    if name in ("ai", "humans"):
        ax.fill_between(ks, lo, hi, color=col, alpha=0.15, lw=0)
ax.plot(ks, ceil_card, "k:", lw=1.2, label=r"T1+T3 ceiling $\min(1,243^{k-1}s_0)$")
ax.plot([2], [ceil_exact2], "k*", ms=8, label=r"exact guess-2 ceiling $150/2315$")
ax.set_xlabel("guess number $k$")
ax.set_ylabel(r"$P(\mathrm{solved\ within}\ k)$")
ax.set_ylim(-0.02, 1.05)
ax.legend(fontsize=6, loc="lower right")
ax.set_title("(a) cumulative success, 95% bootstrap CI", fontsize=8)
ax = axs[1]
for name, (lab, col, mk) in style.items():
    r = res[f"s_{name}"]
    g = np.array([r[k]["Gamma"] for k in ks])
    m = np.isfinite(g)
    ax.plot(ks[m], g[m], mk, color=col, ms=4, lw=1.2, label=lab)
    if name in ("ai", "humans"):
        lo = np.array([r[k]["Gamma_ci"][0] for k in ks])
        hi = np.array([r[k]["Gamma_ci"][1] for k in ks])
        mm = m & np.isfinite(lo)
        ax.fill_between(ks[mm], lo[mm], hi[mm], color=col, alpha=0.15, lw=0)
gc = gamma(ceil_card)
ax.plot(ks, gc, "k:", lw=1.2, label="ceiling")  # gc[0] = 0 bits: no in-game information before guess 1
ax.plot([2], [np.log2(lam1_max)], "k*", ms=8)
ax.axhline(np.log2(NA), color="k", lw=0.5, alpha=0.4)
ax.set_xlabel("guess number $k$")
ax.set_ylabel(r"control $\Gamma_k=\log_2(s_k/s_0)$ [bits]")
ax.set_title("(b) control in bits (ceiling at $\\log_2 2315=11.18$)", fontsize=8)
ax.set_ylim(0, 12)
fig.tight_layout()
fig.savefig(os.path.join(FIGS, "ai_pooled.pdf"))
fig.savefig(os.path.join(FIGS, "ai_pooled.png"), dpi=200)
print(json.dumps(res, indent=1, default=float))
