"""Selection 'dose-response' in the Kaggle tweets: first-try and guess-2 success vs. how regularly a user posts.

Users posting rarely can choose to share only good games; users posting (almost) every day cannot.
Two views: (a) by number of posts of the user; (b) regularity grid posts/span >= f with span >= L.
Each with and without the implausible-luck screen (>= 3 first-try wins). Clopper-Pearson 95% CIs (pooled games).
Also the 'missing days = failures' lower bound for the regularity grid.
Output: out/kaggle_selection.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
S0 = 1 / 2315
g = pd.read_parquet(HERE / "data" / "kaggle_games.parquet", columns=["game", "user", "trial"])
g["tr"] = g.trial.astype(int)
u = g.groupby("user").agg(first=("game", "min"), last=("game", "max"), posts=("game", "size"),
                          ones=("tr", lambda x: int((x == 1).sum())), twos=("tr", lambda x: int((x <= 2).sum())))
u["span"] = u["last"] - u["first"] + 1
u["frac"] = u.posts / u.span
u["impl"] = u.ones >= 3


def cp(k, n):
    lo = beta.ppf(0.025, k, n - k + 1) if k > 0 else 0.0
    hi = beta.ppf(0.975, k + 1, n - k) if k < n else 1.0
    return lo, hi


rows = []


def add(view, label, m):
    for scr in (False, True):
        mm = m[~m.impl] if scr else m
        n, k1, k2 = int(mm.posts.sum()), int(mm.ones.sum()), int(mm.twos.sum())
        days = int(mm.span.sum())
        if n == 0:
            continue
        lo, hi = cp(k1, n)
        r = {"view": view, "group": label, "screened": scr, "users": len(mm), "games": n, "member_days": days,
             "s1": k1 / n, "s1_lo": lo, "s1_hi": hi, "s2": k2 / n,
             "bits_s1": np.log2(k1 / n / S0) if k1 else -np.inf,
             "bits_s1_lo": np.log2(lo / S0) if lo > 0 else -np.inf}
        if view == "regularity":
            r["s1_LB_missing_as_fail"] = k1 / days
            r["bits_s1_LB_missing_as_fail"] = np.log2(k1 / days / S0) if k1 else -np.inf
        rows.append(r)


for lo_, hi_ in [(1, 1), (2, 5), (6, 20), (21, 50), (51, 100), (101, 400)]:
    add("posts", f"{lo_}-{hi_}", u[(u.posts >= lo_) & (u.posts <= hi_)])
for L in (30, 60):
    for f in (0.3, 0.5, 0.7, 0.8, 0.9, 0.95):
        add("regularity", f"span>={L},frac>={f}", u[(u.span >= L) & (u.frac >= f)])
df = pd.DataFrame(rows)
df.to_csv(OUT / "kaggle_selection.csv", index=False)
pd.set_option("display.width", 250)
print(df.round(5).to_string())
