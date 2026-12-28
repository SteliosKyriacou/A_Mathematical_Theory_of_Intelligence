"""Parse the Kaggle 'Wordle games' dataset (6.88M tweeted games, 2022-01-01..2022-11-15) into compact tables.

Source file: data/raw_kaggle/wordle_games.csv (HF mirror of Kaggle scarcalvetsis/wordle-games; see RESULTS_v2.md).
Columns: <index>, Game (Wordle #), Trial (1..6, 7 = failed/X), Username (anonymised int), processed_text
(numpy-style list of emoji rows), target (answer, upper case).
Outputs (data/):
  kaggle_games.parquet  one row per (user, game) after dedup: game, date, user, trial, nrows, codes (row pattern codes)
  kaggle_prep_log.json  counts of every cleaning step
Pattern code convention as exp/wordle.py: sum_i f_i 3^i, B=0, Y=1, G=2 (GGGGG = 242).
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
EPOCH = dt.date(2021, 6, 19)  # Wordle #0
MAP = {"🟩": 2, "🟨": 1, "⬜": 0, "⬛": 0}
ROW = re.compile("'([^']*)'")
PW = np.array([1, 3, 9, 27, 81])


def parse(txt):
    rows = ROW.findall(txt)
    out = []
    for r in rows:
        cells = [MAP.get(ch) for ch in r]
        if len(cells) != 5 or any(c is None for c in cells):
            return None
        out.append(int(np.dot(cells, PW)))
    return out


def main():
    log = {}
    df = pd.read_csv(DATA / "raw_kaggle" / "wordle_games.csv", index_col=0)
    log["rows_raw"] = len(df)
    df["target"] = df.target.str.strip().str.lower()
    codes = [parse(t) for t in df.processed_text.to_numpy()]
    df["codes"] = codes
    bad = df.codes.isna()
    log["rows_unparseable"] = int(bad.sum())
    df = df[~bad].copy()
    df["nrows"] = df.codes.map(len)
    last_green = df.codes.map(lambda c: c[-1] == 242)
    win = df.Trial <= 6
    ok = (win & (df.nrows == df.Trial) & last_green) | (~win & (df.nrows == 6) & ~last_green)
    # an all-green row anywhere before the last row is also inconsistent
    early_green = df.codes.map(lambda c: 242 in c[:-1])
    ok &= ~early_green
    log["rows_inconsistent_trial_vs_grid"] = int((~ok).sum())
    df = df[ok].copy()
    n0 = len(df)
    df = df.drop_duplicates(["Username", "Game"], keep="first")
    log["rows_duplicate_user_game"] = n0 - len(df)
    log["rows_clean"] = len(df)
    df["date"] = [EPOCH + dt.timedelta(days=int(g)) for g in df.Game]
    tg = df.groupby("Game").target.nunique()
    log["games_with_multiple_targets"] = int((tg > 1).sum())
    log["n_games"] = int(df.Game.nunique())
    log["n_users"] = int(df.Username.nunique())
    log["date_min"], log["date_max"] = str(min(df.date)), str(max(df.date))
    ans = set(w.strip() for w in open(HERE.parent / "data" / "answers.txt"))
    log["targets_not_in_answers"] = sorted(set(df.target) - ans)
    out = pd.DataFrame({"game": df.Game.astype(np.int16), "date": pd.to_datetime(df.date),
                        "user": df.Username.astype(np.int32), "trial": df.Trial.astype(np.int8),
                        "target": df.target, "codes": df.codes})
    out.to_parquet(DATA / "kaggle_games.parquet", index=False)
    json.dump(log, open(DATA / "kaggle_prep_log.json", "w"), indent=1, default=str)
    print(json.dumps(log, indent=1, default=str))


if __name__ == "__main__":
    sys.exit(main())
