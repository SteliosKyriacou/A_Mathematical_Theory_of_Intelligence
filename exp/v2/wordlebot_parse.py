"""Parse cached WordleBot summaries into a tidy per-day table.

Encoding of `steps[mode]` (verified empirically, see RESULTS_v2.md): a list of player counts by number of guesses
1..6 then X (failed), BUT with leading and trailing zero bins stripped. We recover the offset o (index of the first
bin) by matching the implied mean (X counted as 7) to the file's own `average[mode]`; days with no `average` and a
list shorter than 7 are flagged `offset_ambiguous`.
(2022-era files satisfy average = (sum_k k n_k + 7 n_X + unsolvedPenalty)/N exactly; 2026 files average = mean
with X = 7; the pre-WordleBot-launch files (before 2022-04-07) match neither exactly -> residual reported.)
Modes: normal, hard ('steps' = all sampled Times players of that mode in recent files); *-ps = 'Use knowledge of
past solutions' analyses; botUser_* = `botUserSteps` (WordleBot users; only in recent files).
Output: data/wordlebot_daily.csv
"""
import glob
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RAW = HERE / "data" / "raw_wordlebot"


def place(lst, avg, pen=None):
    lst = list(lst or [])
    L = len(lst)
    if L == 0:
        return None, None, False, np.nan
    if L > 7:
        raise ValueError(f"length {L}")
    best = None
    for o in range(0, 8 - L):
        v = np.zeros(7)
        v[o:o + L] = lst
        m = (v * np.arange(1, 8)).sum() / v.sum()
        # 2022-era files: average = (sum k n_k + 7 n_X + unsolvedPenalty)/N ; recent files: X counted as 7
        r = min(abs(m - avg), abs(m + (pen or 0) / v.sum() - avg)) if avg is not None else np.nan
        if best is None or (avg is not None and r < best[3]):
            best = (v, o, False, r)
    v, o, _, r = best
    amb = (avg is None) and L < 7
    return v, o, amb, r


def main():
    hdr = {}
    if (RAW / "headers.jsonl").exists():
        for l in open(RAW / "headers.jsonl"):
            h = json.loads(l)
            hdr[h["date"]] = h.get("last_modified")
    rows = []
    for f in sorted(glob.glob(str(RAW / "summary" / "*.json"))):
        ds = os.path.basename(f)[:-5]
        d = json.load(open(f))
        p = json.load(open(RAW / "puzzle" / f"{ds}.json"))
        r = {"date": ds, "game": p.get("days_since_launch"), "puzzle_id": p.get("id"), "answer": p["solution"],
             "last_modified": hdr.get(ds), "keys": "|".join(sorted(d.keys()))}
        for src, pref in (("steps", ""), ("botUserSteps", "botUser_")):
            st = d.get(src) or {}
            av = d.get("average" if src == "steps" else "botUserAverage") or {}
            pens = d.get("unsolvedPenalty") or {}
            for mode in ("normal", "hard", "normal-ps", "hard-ps"):
                key = pref + mode.replace("-", "_")
                v, o, amb, res = place(st.get(mode), av.get(mode), pens.get(mode) if src == "steps" else None)
                if v is None:
                    continue
                for k in range(6):
                    r[f"{key}_c{k + 1}"] = int(v[k])
                r[f"{key}_cX"] = int(v[6])
                r[f"{key}_n"] = int(v.sum())
                r[f"{key}_avg_file"] = av.get(mode)
                r[f"{key}_len"] = len(st.get(mode))
                r[f"{key}_offset"] = o
                r[f"{key}_offset_ambiguous"] = amb
                r[f"{key}_avg_resid"] = res
            if src == "steps":
                r["normalUsers"] = st.get("normalUsers")
                r["hardUsers"] = st.get("hardUsers")
        rows.append(r)
    df = pd.DataFrame(rows)
    df.to_csv(HERE / "data" / "wordlebot_daily.csv", index=False)
    print(len(df), "days", df.date.min(), df.date.max())
    for m in ("normal", "hard"):
        print(m, "offset counts", df[f"{m}_offset"].value_counts().to_dict(),
              "ambiguous", int(df[f"{m}_offset_ambiguous"].sum()),
              "max |resid| (with avg)", float(df[f"{m}_avg_resid"].max()),
              "resid>0.05:", int((df[f"{m}_avg_resid"] > 0.05).sum()))


if __name__ == "__main__":
    main()
