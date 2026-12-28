"""WordleBot (NYT) vs MCM tweets vs Kaggle tweet cohorts: unbiased-baseline analysis, forensic bits, ceiling checks.

Inputs: data/wordlebot_daily.csv (wordlebot_parse.py), ../data/human_mcm.csv, data/kaggle_games.parquet,
        data/raw_wordlebot/puzzle/*.json (full answer history), ../data/answers.txt, ../data/allowed.txt
Outputs: out/v2_*.csv|json, ../../paper/figs/v2_*.pdf|png
Seeds: numpy default_rng(2026); B = 10,000 bootstrap resamples over days.
"""
import glob
import json
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0, str(EXP))
from wordle import load_words, pattern_matrix  # noqa: E402

DATA, OUT, FIGS = HERE / "data", HERE / "out", EXP.parent / "paper" / "figs"
OUT.mkdir(exist_ok=True)
FIGS.mkdir(exist_ok=True)
RNG = np.random.default_rng(2026)
B = 10000
ANS = load_words("answers.txt")
ALLOWED = load_words("allowed.txt")
NA = len(ANS)
S0 = 1 / NA
LAUNCH = pd.Timestamp("2022-04-07")  # WordleBot launch (NYT Upshot article, 2022-04-07)
W26 = (pd.Timestamp("2026-11-01"), pd.Timestamp("2026-12-26"))
REPEAT_START = pd.Timestamp("2026-02-02")  # NYT began re-using past answers (Gameplay newsletter 2026-01-28)
RES = {}

# ------------------------------------------------------------------ data
wb = pd.read_csv(DATA / "wordlebot_daily.csv", parse_dates=["date"]).set_index("date").sort_index()
BINS = [f"c{k}" for k in range(1, 7)] + ["cX"]


def counts(prefix, df=wb):
    cols = [f"{prefix}_{b}" for b in BINS]
    if cols[0] not in df:
        return None
    return df[cols].fillna(0).to_numpy(float)


wb_cnt = {"normal": counts("normal"), "hard": counts("hard")}
wb_cnt["all"] = wb_cnt["normal"] + wb_cnt["hard"]
if "botUser_normal_c1" in wb:
    wb_cnt["botuser_all"] = counts("botUser_normal") + counts("botUser_hard")
    wb_cnt["ps_all"] = counts("normal_ps") + counts("hard_ps")

mcm = pd.read_csv(EXP / "data" / "human_mcm.csv", parse_dates=["date"]).set_index("date")
PC = ["p1", "p2", "p3", "p4", "p5", "p6", "pX"]
mcm_p = mcm[PC].to_numpy(float)
mcm_p = mcm_p / mcm_p.sum(1, keepdims=True)

# answer history (all days fetched)
hist = []
for f in sorted(glob.glob(str(DATA / "raw_wordlebot" / "puzzle" / "*.json"))):
    p = json.load(open(f))
    hist.append((pd.Timestamp(p["print_date"]), p["solution"]))
if not hist:  # raw NYT JSON is not redistributed (see exp/v2/DATA_ETHICS.md): use the derived daily table
    _d = pd.read_csv(DATA / "wordlebot_daily.csv", usecols=["date", "answer"], parse_dates=["date"])
    hist = list(zip(_d["date"], _d["answer"]))
hist = pd.DataFrame(hist, columns=["date", "answer"]).set_index("date").sort_index()
RES["answer_history"] = {"days": len(hist), "first": str(hist.index.min().date()), "last": str(hist.index.max().date()),
                         "distinct_answers": int(hist.answer.nunique())}

# check MCM labels vs NYT answers
j = mcm.join(hist, how="left")
mism = j[j.word != j.answer]
RES["mcm_vs_nyt_answer_mismatches"] = [(str(d.date()), r.word, r.answer) for d, r in mism.iterrows()]


def metrics(c):
    """counts (D,7) -> p (D,7), cum (D,6), mean tries X=7."""
    n = c.sum(1, keepdims=True)
    p = c / n
    return p, np.cumsum(p[:, :6], 1), (p * np.arange(1, 8)).sum(1)


def boot_ci(x, stat=np.mean, idx=None):
    idx = RNG.integers(0, len(x), size=(B, len(x))) if idx is None else idx
    v = np.array([stat(x[i]) for i in idx]) if stat is not np.mean else x[idx].mean(1)
    return np.percentile(v, [2.5, 97.5])


def pooled_boot(c, idx):
    tot = c[idx].sum(1)  # (B,7)
    return tot


# ------------------------------------------------------------------ 1. population description
pop = wb[["answer", "normal_n", "hard_n", "last_modified"]].copy()
pop["n_all"] = pop.normal_n.fillna(0) + pop.hard_n.fillna(0)
pop["hard_share"] = pop.hard_n / pop.n_all
pre = pop[pop.index < LAUNCH]
post22 = pop[(pop.index >= LAUNCH) & (pop.index <= "2022-12-31")]
RES["population"] = {
    "pre_launch_days": len(pre), "pre_launch_median_n_all": float(pre.n_all.median()),
    "post_launch_2022_days": len(post22), "post_launch_2022_median_n_all": float(post22.n_all.median()),
    "post_launch_2022_n_all_range": [float(post22.n_all.min()), float(post22.n_all.max())],
    "post_launch_2022_median_hard_share": float(post22.hard_share.median()),
    "w2026_median_n_all": float(pop.loc[W26[0]:W26[1]].n_all.median()),
    "w2026_median_hard_share": float(pop.loc[W26[0]:W26[1]].hard_share.median()),
    "last_modified_values_2022": pop.loc["2022"].last_modified.str[:16].value_counts().head(5).to_dict(),
}
# pre-launch first-try rate (retroactive population)
pre_c = wb_cnt["all"][wb.index < LAUNCH]
RES["population"]["pre_launch_pooled_first_try"] = float(pre_c[:, 0].sum() / pre_c.sum())
RES["population"]["pre_launch_pooled_s2"] = float(pre_c[:, :2].sum() / pre_c.sum())

# ------------------------------------------------------------------ 2. same-day comparison 2022
kg = pd.read_parquet(DATA / "kaggle_games.parquet", columns=["date", "user", "game", "trial"])
kg["tr"] = kg.trial.astype(int)
ku = kg.groupby("user").agg(first=("game", "min"), last=("game", "max"), posts=("game", "size"),
                            ones=("tr", lambda x: int((x == 1).sum())))
ku["span"] = ku["last"] - ku["first"] + 1
ku["frac"] = ku.posts / ku.span
KCOH = {"kaggle_all": ku.index,
        "kaggle_reg90_screened": ku[(ku.span >= 60) & (ku.frac >= 0.9) & (ku.ones < 3)].index,
        "kaggle_reg70_screened": ku[(ku.span >= 60) & (ku.frac >= 0.7) & (ku.ones < 3)].index,
        "kaggle_reg70_unscreened": ku[(ku.span >= 60) & (ku.frac >= 0.7)].index}
kday = {}
for name, idx in KCOH.items():
    sub = kg[kg.user.isin(idx)]
    ct = sub.groupby(["date", "tr"]).size().unstack(fill_value=0).reindex(columns=range(1, 8), fill_value=0)
    kday[name] = ct


def compare(days, label):
    """Paired day-bootstrap comparison on a set of MCM days."""
    days = [d for d in days if d in wb.index]
    iw = wb.index.get_indexer(days)
    im = mcm.index.get_indexer(days)
    src = {"mcm_tweets": mcm_p[im]}
    for m in ("all", "normal", "hard"):
        src[f"wordlebot_{m}"] = wb_cnt[m][iw]
    kd = {}
    for name, ct in kday.items():
        ok = [d for d in days if d in ct.index]
        kd[name] = ct.loc[ok].to_numpy(float)
    D = len(days)
    idx = RNG.integers(0, D, size=(B, D))
    rows = []
    cums, means = {}, {}
    for name, c in src.items():
        p, cum, mt = metrics(c)
        cums[name], means[name] = cum, mt
    for t in range(6):
        r = {"set": label, "days": D, "guess": t + 1}
        for name, cum in cums.items():
            x = cum[:, t]
            lo, hi = np.percentile(x[idx].mean(1), [2.5, 97.5])
            r[f"{name}"] = x.mean()
            r[f"{name}_lo"], r[f"{name}_hi"] = lo, hi
        d = cums["mcm_tweets"][:, t] - cums["wordlebot_all"][:, t]
        r["diff_mcm_minus_wb"] = d.mean()
        r["diff_lo"], r["diff_hi"] = np.percentile(d[idx].mean(1), [2.5, 97.5])
        rat = cums["mcm_tweets"][:, t].mean() / cums["wordlebot_all"][:, t].mean()
        bootrat = cums["mcm_tweets"][:, t][idx].mean(1) / cums["wordlebot_all"][:, t][idx].mean(1)
        r["ratio_mcm_over_wb"] = rat
        r["ratio_lo"], r["ratio_hi"] = np.percentile(bootrat, [2.5, 97.5])
        for name, c in kd.items():  # pooled over games (cohorts are sparse per day)
            if len(c) == 0:
                continue
            Dk = len(c)
            ik = RNG.integers(0, Dk, size=(2000, Dk))
            tot = c.sum(0)
            r[name] = tot[:t + 1].sum() / tot.sum()
            bt = c[ik].sum(1)
            v = bt[:, :t + 1].sum(1) / bt.sum(1)
            r[f"{name}_lo"], r[f"{name}_hi"] = np.percentile(v, [2.5, 97.5])
            r[f"{name}_days"], r[f"{name}_games"] = Dk, int(tot.sum())
        rows.append(r)
    mrow = {"set": label, "days": D, "guess": "mean_tries_X7"}
    for name, mt in means.items():
        mrow[name] = mt.mean()
        mrow[f"{name}_lo"], mrow[f"{name}_hi"] = np.percentile(mt[idx].mean(1), [2.5, 97.5])
    d = means["mcm_tweets"] - means["wordlebot_all"]
    mrow["diff_mcm_minus_wb"] = d.mean()
    mrow["diff_lo"], mrow["diff_hi"] = np.percentile(d[idx].mean(1), [2.5, 97.5])
    for name, c in kd.items():
        tot = c.sum(0)
        mrow[name] = (tot * np.arange(1, 8)).sum() / tot.sum()
    rows.append(mrow)
    return pd.DataFrame(rows), cums, days, idx


MIN_N = 1000  # drop post-launch days with a broken/tiny WordleBot sample (2022-09-24: 40 players)
post_days = [d for d in mcm.index if d >= LAUNCH and pop.loc[d, "n_all"] >= MIN_N]
RES["post_launch_days_dropped_small_n"] = [str(d.date()) for d in mcm.index if d >= LAUNCH and pop.loc[d, "n_all"] < MIN_N]
pre_days = [d for d in mcm.index if d < LAUNCH]
cmp_post, cums_post, days_post, idx_post = compare(post_days, "post_launch")
cmp_pre, cums_pre, days_pre, _ = compare(pre_days, "pre_launch")
cmp = pd.concat([cmp_post, cmp_pre])
cmp.to_csv(OUT / "v2_compare_2022.csv", index=False)

# correlation of per-day first-try and mean tries between sources
iw = wb.index.get_indexer(days_post)
im = mcm.index.get_indexer(days_post)
_, _, mt_wb = metrics(wb_cnt["all"][iw])
_, _, mt_mc = metrics(mcm_p[im])
from scipy import stats  # noqa: E402

RES["corr_post_launch"] = {
    "mean_tries_pearson": float(np.corrcoef(mt_wb, mt_mc)[0, 1]),
    "first_try_spearman": float(stats.spearmanr(cums_post["wordlebot_all"][:, 0], cums_post["mcm_tweets"][:, 0])[0]),
    "s2_spearman": float(stats.spearmanr(cums_post["wordlebot_all"][:, 1], cums_post["mcm_tweets"][:, 1])[0]),
}

# ------------------------------------------------------------------ 3. no-repeat priors and exact one-round ceilings
orig = list(ANS)
ORIGSET = set(orig)
extra_answers = sorted(set(hist.answer) - ORIGSET)
pool = orig + extra_answers  # U_all
guesses = sorted(set(ALLOWED) | set(pool))
M = pattern_matrix(guesses, pool)  # [G, |pool|]
pidx = {w: i for i, w in enumerate(pool)}
G = len(guesses)


def cell_counts(cols):
    cnt = np.zeros((G, 243), dtype=np.int32)
    if len(cols):
        sub = M[:, cols].astype(np.int64) + 243 * np.arange(G)[:, None]
        cnt = np.bincount(sub.ravel(), minlength=G * 243).reshape(G, 243).astype(np.int32)
    return cnt


lam_U = int((cell_counts(list(range(len(pool)))) > 0).sum(1).max())
lam_orig = int((cell_counts(list(range(NA))) > 0).sum(1).max())
RES["priors_static"] = {"orig_size": NA, "lambda1_orig": lam_orig, "ceiling_s2_orig": lam_orig / NA,
                        "U_all_size": len(pool), "lambda1_U_all": lam_U, "ceiling_s2_U_all": lam_U / len(pool),
                        "answers_outside_original_list": len(extra_answers),
                        "examples_outside": extra_answers[:15]}

# chronological sweep: unused original-list words (C_new) and used words (C_used)
cntNew = cell_counts(list(range(NA)))
cntUsed = np.zeros_like(cntNew)
used = set()
n_new_out = 0  # new (first-use) answers outside the original list
n_first_use = 0
n_repeat_since = 0
n_days_since = 0
per_day = []
need = set(mcm.index) | set(pd.date_range(*W26))
for d, a in hist.answer.items():
    if d in need:
        R = NA - len(used & ORIGSET)  # unused original-list words
        U = len(used)
        # (i) 2022-style no-repeat prior: uniform over unused original-list words
        lam_new = int((cntNew > 0).sum(1).max())
        rec = {"date": d, "answer": a, "unused_orig": R, "used": U, "s0_norepeat": 1 / R,
               "ceil_s2_norepeat": lam_new / R}
        # (ii) 2026 policy-aware two-level prior
        if d >= REPEAT_START:
            r_rep = n_repeat_since / max(n_days_since, 1)
            q_out = n_new_out / max(n_first_use, 1)
            w_new = (1 - r_rep) * (1 - q_out) / R
            w_rep = r_rep / U
            val = np.maximum(w_new * (cntNew > 0), w_rep * (cntUsed > 0)).sum(1)
            rec.update({"r_repeat": r_rep, "q_outside_list": q_out, "w_new": w_new, "w_rep": w_rep,
                        "s0_policy": max(w_new, w_rep), "ceil_s2_policy": float(val.max())})
        per_day.append(rec)
    # update after the day
    if d >= REPEAT_START:
        n_days_since += 1
        n_repeat_since += a in used
    if a not in used:
        n_first_use += 1
        if a not in ORIGSET:
            n_new_out += 1
        col = M[:, pidx[a]].astype(np.int64)
        if a in ORIGSET:
            cntNew[np.arange(G), col] -= 1
        cntUsed[np.arange(G), col] += 1
        used.add(a)
pdy = pd.DataFrame(per_day).set_index("date")
pdy.to_csv(OUT / "v2_priors_per_day.csv")

# ------------------------------------------------------------------ 4. forensic bits + ceiling (2022 post-launch)


def forensic(c, days, s0_static, s0_day=None, ceil_static=None, ceil_day=None, label=""):
    p, cum, mt = metrics(c)
    D = len(days)
    idx = RNG.integers(0, D, size=(B, D))
    s1, s2 = cum[:, 0], cum[:, 1]
    out = {"label": label, "days": D, "s1_daymean": s1.mean(), "s1_ci": np.percentile(s1[idx].mean(1), [2.5, 97.5]).tolist(),
           "s1_pooled": c[:, 0].sum() / c.sum(), "players_total": float(c.sum()),
           "bits_static": np.log2(s1.mean() / s0_static),
           "bits_static_ci": np.log2(np.percentile(s1[idx].mean(1), [2.5, 97.5]) / s0_static).tolist(),
           "bits_static_pooled": np.log2(c[:, 0].sum() / c.sum() / s0_static),
           "days_s1_gt_s0_static": int((s1 > s0_static).sum()),
           "max_day_bits_static": float(np.log2(s1.max() / s0_static)),
           "s2_daymean": s2.mean(), "s2_ci": np.percentile(s2[idx].mean(1), [2.5, 97.5]).tolist(),
           "s2_pooled": c[:, :2].sum() / c.sum(), "mean_tries": mt.mean()}
    if ceil_static is not None:
        out["ceil_s2_static"] = ceil_static
        out["s2_over_ceiling_static"] = s2.mean() / ceil_static
        out["days_s2_gt_ceiling_static"] = int((s2 > ceil_static).sum())
    if s0_day is not None:
        ratio = s1 * (1 / s0_day)
        out["bits_dayprior"] = np.log2(ratio.mean())
        out["bits_dayprior_ci"] = np.log2(np.percentile(ratio[idx].mean(1), [2.5, 97.5])).tolist()
        out["s0_day_range"] = [float(s0_day.min()), float(s0_day.max())]
    if ceil_day is not None:
        out["s2_over_ceiling_day_mean"] = float((s2 / ceil_day).mean())
        out["days_s2_gt_ceiling_day"] = int((s2 > ceil_day).sum())
        out["ceil_day_range"] = [float(ceil_day.min()), float(ceil_day.max())]
    return {k: (float(v) if isinstance(v, (np.floating, float)) else v) for k, v in out.items()}


FOR = []
iw = wb.index.get_indexer(days_post)
s0d = pdy.loc[days_post, "s0_norepeat"].to_numpy()
cd = pdy.loc[days_post, "ceil_s2_norepeat"].to_numpy()
for m in ("all", "normal", "hard"):
    FOR.append(forensic(wb_cnt[m][iw], days_post, S0, s0d, NA and lam_orig / NA, cd, f"2022post_wordlebot_{m}"))
FOR.append(forensic(mcm_p[mcm.index.get_indexer(days_post)], days_post, S0, s0d, lam_orig / NA, cd, "2022post_mcm_tweets"))
iwpre = wb.index.get_indexer(days_pre)
FOR.append(forensic(wb_cnt["all"][iwpre], days_pre, S0, pdy.loc[days_pre, "s0_norepeat"].to_numpy(), lam_orig / NA,
                    pdy.loc[days_pre, "ceil_s2_norepeat"].to_numpy(), "2022pre_wordlebot_all_RETRO"))
FOR.append(forensic(mcm_p[mcm.index.get_indexer(days_pre)], days_pre, S0, pdy.loc[days_pre, "s0_norepeat"].to_numpy(),
                    lam_orig / NA, pdy.loc[days_pre, "ceil_s2_norepeat"].to_numpy(), "2022pre_mcm_tweets"))
# all 358 MCM days, WordleBot all (mixed populations, for completeness)
alld = list(mcm.index)
FOR.append(forensic(wb_cnt["all"][wb.index.get_indexer(alld)], alld, S0, pdy.loc[alld, "s0_norepeat"].to_numpy(), lam_orig / NA,
                    pdy.loc[alld, "ceil_s2_norepeat"].to_numpy(), "2022all358_wordlebot_all_MIXED"))
# Kaggle cohorts (pooled per day counts; day-mean over days with >=1 game)
for name, ct in kday.items():
    ok = [d for d in days_post if d in ct.index]
    c = ct.loc[ok].to_numpy(float)
    keep = c.sum(1) > 0
    ok = [d for d, k in zip(ok, keep) if k]
    FOR.append(forensic(c[keep], ok, S0, pdy.loc[ok, "s0_norepeat"].to_numpy(), lam_orig / NA,
                        pdy.loc[ok, "ceil_s2_norepeat"].to_numpy(), f"2022post_{name}"))

# 2026 window
d26 = [d for d in pd.date_range(*W26) if d in wb.index]
i26 = wb.index.get_indexer(d26)
p26 = pdy.loc[d26]
for m in ("all", "normal", "hard", "botuser_all", "ps_all"):
    if m not in wb_cnt:
        continue
    c = wb_cnt[m][i26]
    base = forensic(c, d26, 1 / len(pool), p26.s0_policy.to_numpy(), lam_U / len(pool), p26.ceil_s2_policy.to_numpy(),
                    f"2026_wordlebot_{m}")
    # alternative static priors
    s1m = metrics(c)[1][:, 0].mean()
    base["bits_orig2315"] = float(np.log2(s1m / S0))
    base["bits_unused_uniform_norepeat_assumption"] = float(np.log2((metrics(c)[1][:, 0] / p26.s0_norepeat.to_numpy()).mean()))
    FOR.append(base)
RES["w2026_prior_params"] = {"unused_orig_range": [int(p26.unused_orig.min()), int(p26.unused_orig.max())],
                             "used_range": [int(p26.used.min()), int(p26.used.max())],
                             "r_repeat_range": [float(p26.r_repeat.min()), float(p26.r_repeat.max())],
                             "q_outside_range": [float(p26.q_outside_list.min()), float(p26.q_outside_list.max())],
                             "s0_policy_range": [float(p26.s0_policy.min()), float(p26.s0_policy.max())],
                             "ceil_s2_policy_range": [float(p26.ceil_s2_policy.min()), float(p26.ceil_s2_policy.max())],
                             "repeats_in_window": int(sum(1 for d in d26 if hist.loc[:d - pd.Timedelta(days=1)].answer.eq(hist.loc[d, "answer"]).any())),
                             "answers_outside_orig_in_window": int(sum(hist.loc[d, "answer"] not in ORIGSET for d in d26))}
# robustness of first-try forensics: heavy right tail (answers that are popular openers, e.g. SLATE 2022-12-19)
ROB = []


def robust(c, days, s0, label, s0_day=None):
    s1 = metrics(c)[1][:, 0]
    ser = pd.Series(s1, index=days).sort_values(ascending=False)
    r = {"label": label, "days": len(days), "top3_days": [(str(d.date()), round(float(v), 5)) for d, v in ser.head(3).items()],
         "median_s1": float(np.median(s1)), "bits_median": float(np.log2(np.median(s1) / s0)) if np.median(s1) > 0 else None}
    for k in (1, 3, 5, 10):
        r[f"bits_drop_top{k}"] = float(np.log2(ser.iloc[k:].mean() / s0))
    if s0_day is not None:
        r["bits_median_dayprior"] = float(np.log2(np.median(s1 / s0_day)))
    return r


lw = [d for d in days_post if d >= LAUNCH + pd.Timedelta(days=7)]
ROB.append(robust(wb_cnt["all"][wb.index.get_indexer(days_post)], days_post, S0, "2022post_wordlebot_all",
                  pdy.loc[days_post, "s0_norepeat"].to_numpy()))
ROB.append(robust(wb_cnt["all"][wb.index.get_indexer(lw)], lw, S0, "2022post_wordlebot_all_excl_launch_week",
                  pdy.loc[lw, "s0_norepeat"].to_numpy()))
r_ = robust(wb_cnt["all"][wb.index.get_indexer(lw)], lw, S0, "tmp")
s1lw = metrics(wb_cnt["all"][wb.index.get_indexer(lw)])[1][:, 0]
ROB[-1]["mean_s1"] = float(s1lw.mean())
ROB[-1]["bits_mean"] = float(np.log2(s1lw.mean() / S0))
ROB.append(robust(mcm_p[mcm.index.get_indexer(days_post)], days_post, S0, "2022post_mcm_tweets"))
for m in ("all", "botuser_all"):
    ROB.append(robust(wb_cnt[m][i26], d26, 1 / len(pool), f"2026_wordlebot_{m}_vsU", p26.s0_policy.to_numpy()))
json.dump(ROB, open(OUT / "v2_robustness.json", "w"), indent=1)
pd.DataFrame(FOR).to_json(OUT / "v2_forensics.json", orient="records", indent=1)
json.dump(RES, open(OUT / "v2_summary.json", "w"), indent=1, default=str)

# per-day table for paper
pdt = pd.DataFrame(index=wb.index)
for m in ("all", "normal", "hard"):
    p, cum, mt = metrics(wb_cnt[m])
    pdt[f"wb_{m}_s1"], pdt[f"wb_{m}_s2"], pdt[f"wb_{m}_mean"] = cum[:, 0], cum[:, 1], mt
pdt["n_all"] = pop.n_all
pdt["answer"] = wb.answer
pdt.to_csv(OUT / "v2_wordlebot_per_day.csv")

# ------------------------------------------------------------------ figures
plt.rcParams.update({"font.size": 9})


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(FIGS / f"v2_{name}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


# Fig 1: cumulative success curves, post-launch 2022 days
fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
t = np.arange(1, 7)
sty = {"mcm_tweets": ("MCM tweets (self-reported)", "C3", "o"), "wordlebot_all": ("WordleBot, all modes", "k", "s"),
       "wordlebot_normal": ("WordleBot normal", "C0", "^"), "wordlebot_hard": ("WordleBot hard", "C2", "v")}
for name, (lab, col, mk) in sty.items():
    y = cmp_post[cmp_post.guess != "mean_tries_X7"][name].to_numpy(float)
    for a in ax:
        a.plot(t, y, marker=mk, color=col, label=lab, ms=4)
for name, lab, col in (("kaggle_all", "Kaggle tweets, all", "C1"), ("kaggle_reg70_screened", "Kaggle regular posters (>=70%, screened)", "C4")):
    y = cmp_post[cmp_post.guess != "mean_tries_X7"][name].to_numpy(float)
    for a in ax:
        a.plot(t, y, marker="x", ls="--", color=col, label=lab, ms=4)
ax[0].set_xlabel("guess t"); ax[0].set_ylabel("P(solved by guess t)")
ax[0].legend(fontsize=7)
ax[1].set_yscale("log"); ax[1].set_xlim(0.8, 3.2); ax[1].set_xlabel("guess t")
ax[1].axhline(S0, color="gray", ls=":", lw=1); ax[1].text(2.2, S0 * 1.15, "$s_0=1/2315$", fontsize=7)
ax[1].axhline(lam_orig / NA, color="gray", ls="--", lw=1); ax[1].text(2.2, lam_orig / NA * 1.1, "150/2315", fontsize=7)
ax[1].set_ylim(2e-4, 0.5)
fig.suptitle(f"2022 post-launch days (n={len(days_post)}): tweets vs NYT WordleBot", fontsize=9)
save(fig, "wordlebot_vs_tweets")

# Fig 2: first-try time series
fig, ax = plt.subplots(1, 2, figsize=(10, 3.2), gridspec_kw={"width_ratios": [3, 1]})
x = mcm.index
ax[0].plot(x, mcm_p[:, 0], ".", color="C3", ms=3, label="MCM tweets")
s1all = pdt["wb_all_s1"]
ax[0].plot(s1all.loc["2022-01-07":"2022-12-31"].index, s1all.loc["2022-01-07":"2022-12-31"], ".", color="k", ms=3, label="WordleBot (all modes)")
ax[0].axvline(LAUNCH, color="gray", lw=0.8); ax[0].text(LAUNCH, 0.15, " WordleBot launch", fontsize=7)
ax[0].axhline(S0, color="gray", ls=":", lw=1)
ax[0].set_yscale("log"); ax[0].set_ylabel("first-try win rate"); ax[0].legend(fontsize=7, loc="upper right")
s = s1all.loc[W26[0]:W26[1]]
ax[1].plot(s.index, s, ".", color="k", ms=4)
ax[1].axhline(1 / len(pool), color="gray", ls=":", lw=1)
ax[1].plot(p26.index, p26.s0_policy, "-", color="C5", lw=1, label="policy-aware $s_0$")
ax[1].set_yscale("log"); ax[1].legend(fontsize=7)
import matplotlib.dates as mdates  # noqa: E402
ax[1].xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 15])); ax[1].xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
ax[1].tick_params(axis="x", rotation=30, labelsize=7)
ax[1].set_title("Nov-Dec 2026", fontsize=8)
save(fig, "first_try_timeseries")

# Fig 3: WordleBot population size over time
fig, ax = plt.subplots(figsize=(7, 2.6))
ax.plot(pop.index, pop.n_all, ".", ms=2, color="k", label="normal+hard (steps)")
ax.plot(pop.index, pop.hard_n, ".", ms=2, color="C2", label="hard")
ax.axvline(LAUNCH, color="gray", lw=0.8)
ax.set_yscale("log"); ax.set_ylabel("players in summary"); ax.legend(fontsize=7)
save(fig, "wordlebot_population")

# Fig 4: Kaggle selection dose-response
ks = pd.read_csv(OUT / "kaggle_selection.csv")
fig, ax = plt.subplots(1, 2, figsize=(9, 3))
for scr, col in ((False, "C3"), (True, "k")):
    q = ks[(ks.view == "posts") & (ks.screened == scr)]
    ax[0].errorbar(range(len(q)), q.s1, yerr=[q.s1 - q.s1_lo, q.s1_hi - q.s1], fmt="o-", color=col, ms=3,
                   label="screened (<3 first-try wins)" if scr else "all users")
    ax[0].set_xticks(range(len(q))); ax[0].set_xticklabels(q.group, fontsize=7)
    q = ks[(ks.view == "regularity") & (ks.screened == scr) & ks.group.str.startswith("span>=60")]
    ax[1].errorbar(range(len(q)), q.s1, yerr=[q.s1 - q.s1_lo, q.s1_hi - q.s1], fmt="o-", color=col, ms=3)
    ax[1].set_xticks(range(len(q))); ax[1].set_xticklabels([g.split("frac>=")[1] for g in q.group], fontsize=7)
wbs1 = [r for r in FOR if r["label"] == "2022post_wordlebot_all"][0]["s1_daymean"]
for a in ax:
    a.axhline(S0, color="gray", ls=":", lw=1); a.axhline(wbs1, color="C0", ls="--", lw=1)
    a.set_yscale("log")
ax[0].set_xlabel("tweets per user (Jan-Nov 2022)"); ax[0].set_ylabel("first-try win rate"); ax[0].legend(fontsize=7)
ax[1].set_xlabel("posting regularity (posts/span, span>=60 d)")
ax[0].text(0, S0 * 1.2, "$s_0$", fontsize=7); ax[0].text(3, wbs1 * 1.1, "WordleBot 2022", fontsize=7, color="C0")
save(fig, "kaggle_selection")

print(json.dumps(RES, indent=1, default=str))
print(json.dumps(ROB, indent=1))
pd.set_option("display.width", 250)
print(cmp.round(5).to_string())
for r in FOR:
    print({k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()})
