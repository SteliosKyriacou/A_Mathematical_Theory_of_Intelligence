"""Kaggle tweeted-games analysis: all posters vs 'always-poster' cohorts, and grid/pattern statistics.

Input: data/kaggle_games.parquet (from kaggle_prep.py).
Cohort definition (per user): span = last_game - first_game + 1 days, posts = #distinct games posted.
  always-poster(f, L): span >= L and posts/span >= f.  Main: f=0.90, L=60. Variants: (0.95,60), (0.90,150), (0.98,60).
  Implausible-luck screen: users with >= 3 first-try wins (P <= ~1e-3 per honest user over <= 320 days at s0) are
  reported separately ("screened" cohort excludes them).
Missing-day bounds: inside each cohort user's span, a day with no post is either (LB) counted as a failure or (UB)
  counted as a success at every t. s_LB(t) <= true cohort s(t) <= s_UB(t) (exact bounds for the cohort's own games,
  assuming missing days were played; they could also be unplayed, which only narrows nothing - see RESULTS_v2.md).
Outputs (out/):
  kaggle_daily_counts.csv   per (cohort, game): n, c1..c6, cX, n_missing (in-span non-posting cohort users)
  kaggle_cohorts.json       cohort sizes, pooled stats
  kaggle_patterns.json      greens/yellows per row, unrealizable rows, first-row information bounds
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from wordle import get_pattern_matrix, load_words  # noqa: E402

DATA, OUT = HERE / "data", HERE / "out"
OUT.mkdir(exist_ok=True)

g = pd.read_parquet(DATA / "kaggle_games.parquet")
g["tr"] = g.trial.astype(int)  # 7 = X
games = np.sort(g.game.unique())

# ---------- per-user ----------
u = g.groupby("user").agg(first=("game", "min"), last=("game", "max"), posts=("game", "size"),
                          ones=("tr", lambda x: int((x == 1).sum())))
u["span"] = u["last"] - u["first"] + 1
u["frac"] = u.posts / u.span
u["implausible"] = u.ones >= 3

COH = {"cohort90_60": (0.90, 60), "cohort95_60": (0.95, 60), "cohort90_150": (0.90, 150), "cohort98_60": (0.98, 60)}
info = {"n_users": int(len(u)), "n_games": int(len(g)),
        "users_ones_hist": {int(k): int(v) for k, v in u.ones.value_counts().sort_index().items()},
        "cohorts": {}}

rows = []


def daily(sub, name, members=None):
    """per-game counts; if members (user df with first/last) given also in-span missing counts."""
    ct = sub.groupby(["game", "tr"]).size().unstack(fill_value=0).reindex(index=games, columns=range(1, 8), fill_value=0)
    d = pd.DataFrame({"cohort": name, "game": games})
    for k in range(1, 7):
        d[f"c{k}"] = ct[k].to_numpy()
    d["cX"] = ct[7].to_numpy()
    d["n"] = ct.sum(1).to_numpy()
    if members is not None:
        # number of members whose span covers game
        f, l_ = members["first"].to_numpy(), members["last"].to_numpy()
        cover = np.array([((f <= gg) & (l_ >= gg)).sum() for gg in games])
        d["n_cover"] = cover
        d["n_missing"] = cover - d["n"].to_numpy()
    else:
        d["n_cover"] = d["n"]
        d["n_missing"] = 0
    rows.append(d)
    return d


daily(g, "all")
for name, (f, L) in COH.items():
    mem = u[(u.span >= L) & (u.frac >= f)]
    for scr in (False, True):
        m = mem[~mem.implausible] if scr else mem
        nm = name + ("_screened" if scr else "")
        sub = g[g.user.isin(m.index)]
        # only games inside each member's span (by construction all posts are inside)
        d = daily(sub, nm, m)
        tot = d[[f"c{k}" for k in range(1, 7)] + ["cX"]].sum().to_numpy()
        cover = d.n_cover.sum()
        info["cohorts"][nm] = {
            "f": f, "L": L, "n_users": int(len(m)), "n_games": int(tot.sum()), "member_days": int(cover),
            "post_rate": float(tot.sum() / cover),
            "n_implausible_users_in_cohort": int(mem.implausible.sum()),
            "pooled_cum": (np.cumsum(tot[:6]) / tot.sum()).round(5).tolist(),
            "pooled_cum_LB": (np.cumsum(tot[:6]) / cover).round(5).tolist(),
            "pooled_cum_UB": ((np.cumsum(tot[:6]) + (cover - tot.sum())) / cover).round(5).tolist(),
            "median_span": float(m.span.median()), "median_posts": float(m.posts.median()),
        }
alltot = rows[0][[f"c{k}" for k in range(1, 7)] + ["cX"]].sum().to_numpy()
info["all_pooled_cum"] = (np.cumsum(alltot[:6]) / alltot.sum()).round(5).tolist()
info["implausible_users_total"] = int(u.implausible.sum())
info["implausible_users_games"] = int(u.loc[u.implausible, "posts"].sum())
info["implausible_users_first_try_wins"] = int(u.loc[u.implausible, "ones"].sum())
info["first_try_wins_total"] = int((g.tr == 1).sum())
pd.concat(rows).to_csv(OUT / "kaggle_daily_counts.csv", index=False)
json.dump(info, open(OUT / "kaggle_cohorts.json", "w"), indent=1)
print(json.dumps({k: v for k, v in info.items() if k != "users_ones_hist"}, indent=1))

# ---------- patterns ----------
ANS = load_words("answers.txt")
aidx = {w: i for i, w in enumerate(ANS)}
M = get_pattern_matrix()  # [allowed, answers] uint8
NA = len(ANS)
# cnt[gi, p] = #answers giving pattern p for guess gi
cnt = np.zeros((M.shape[0], 243), dtype=np.int32)
for p in range(243):
    cnt[:, p] = (M == p).sum(1)
realizable = {}
I1_lo, I1_hi = {}, {}
for a in g.target.unique():
    col = M[:, aidx[a]].astype(int)
    c = cnt[np.arange(M.shape[0]), col]
    df_ = pd.DataFrame({"p": col, "c": c}).groupby("p").c.agg(["max", "min"])
    realizable[a] = set(df_.index)
    for p, r in df_.iterrows():
        I1_lo[(a, p)] = np.log2(NA / r["max"])  # least informative guess consistent with (a, p)
        I1_hi[(a, p)] = np.log2(NA / r["min"])

N = len(g)
C = np.full((N, 6), -1, dtype=np.int16)
for i, cs in enumerate(g.codes.to_numpy()):
    C[i, :len(cs)] = cs
ai = g.target.map(aidx).to_numpy()
tr = g.tr.to_numpy()
R = np.zeros((NA, 243), dtype=bool)
for a, rs in realizable.items():
    R[aidx[a], list(rs)] = True
valid = C >= 0
Cc = np.where(valid, C, 0).astype(int)
digs = np.stack([(Cc // 3 ** k) % 3 for k in range(5)], -1)  # (N,6,5)
nrow = valid.sum(0)
greens = ((digs == 2).sum(-1) * valid).sum(0)
yellows = ((digs == 1).sum(-1) * valid).sum(0)
isreal = R[ai[:, None], Cc]
unrealm = valid & ~isreal
unreal = unrealm.sum(0)
unreal_games = int(unrealm.any(1).sum())
first_row_greens = np.bincount((digs[:, 0] == 2).sum(-1), minlength=6)
LO = np.full((NA, 243), np.nan); HI = np.full((NA, 243), np.nan)
for (a, p), v in I1_lo.items():
    LO[aidx[a], p] = v; HI[aidx[a], p] = I1_hi[(a, p)]
m1 = tr != 1
lo1 = LO[ai[m1], Cc[m1, 0]]; hi1 = HI[ai[m1], Cc[m1, 0]]
lo1 = lo1[~np.isnan(lo1)]; hi1 = hi1[~np.isnan(hi1)]
pat = {
    "rows_by_index": nrow.astype(int).tolist(),
    "mean_greens_by_row": (greens / nrow).round(4).tolist(),
    "mean_yellows_by_row": (yellows / nrow).round(4).tolist(),
    "unrealizable_rows_by_index": unreal.astype(int).tolist(),
    "games_with_unrealizable_row": int(unreal_games),
    "first_row_greens_hist": first_row_greens.astype(int).tolist(),
    "first_row_info_bits_games": len(lo1),
    "first_row_info_LB_mean": float(np.mean(lo1)), "first_row_info_UB_mean": float(np.mean(hi1)),
    "first_row_info_LB_median": float(np.median(lo1)), "first_row_info_UB_median": float(np.median(hi1)),
    "note": "first-row info: for a game with answer a and first pattern p (non-winning first row), the guess g is "
            "unknown but satisfies fb(g,a)=p; the row reduces the uniform 2315-answer prior to {a': fb(g,a')=p}; "
            "LB uses the largest such set over all allowed g with fb(g,a)=p, UB the smallest. Exact T1 ceiling: "
            "E[2^I] <= 150 for any first guess.",
}
json.dump(pat, open(OUT / "kaggle_patterns.json", "w"), indent=1)
print(json.dumps(pat, indent=1))
