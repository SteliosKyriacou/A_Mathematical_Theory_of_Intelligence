"""Prepare word lists and the MCM 2023 Problem C human dataset.

Inputs (raw, downloaded; see data/SOURCES.md):
  data/raw/answers_cfreshman.txt, data/raw/allowed_cfreshman.txt,
  data/raw/mcm_bowenXuu.xlsx (primary, cols B-M), data/raw/mcm_donaldlin30.xlsx (cross-check)
Outputs: data/answers.txt, data/allowed.txt, data/human_mcm.csv, data/human_mcm_raw.csv,
         data/cleaning_log.json (machine-readable list of changes, mirrored in CLEANING.md)
"""
import json
import os

import pandas as pd

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
R = os.path.join(D, "raw")

answers = [w.strip() for w in open(os.path.join(R, "answers_cfreshman.txt")) if w.strip()]
extra = [w.strip() for w in open(os.path.join(R, "allowed_cfreshman.txt")) if w.strip()]
assert len(answers) == 2315 and len(set(answers)) == 2315
assert all(len(w) == 5 and w.isalpha() and w.islower() for w in answers + extra)
assert not (set(answers) & set(extra))
allowed = sorted(set(answers) | set(extra))
assert len(allowed) == 12972
open(os.path.join(D, "answers.txt"), "w").write("\n".join(answers) + "\n")
open(os.path.join(D, "allowed.txt"), "w").write("\n".join(allowed) + "\n")

COLS = ["date", "contest", "word", "n_reported", "n_hard", "p1", "p2", "p3", "p4", "p5", "p6", "pX"]


def load(path, first_col):
    x = pd.read_excel(path, header=None).iloc[2:, first_col:first_col + 12]
    x.columns = COLS
    x = x.reset_index(drop=True)
    x["date"] = pd.to_datetime(x["date"]).dt.date
    for c in COLS[3:] + ["contest"]:
        x[c] = x[c].astype(int)
    x["word"] = x["word"].astype(str)
    return x


prim = load(os.path.join(R, "mcm_bowenXuu.xlsx"), 1)  # unmodified word column (has an extra analyst-added col P, ignored)
sec = load(os.path.join(R, "mcm_donaldlin30.xlsx"), 0)  # mirror where rprobe/naive were already hand-fixed
assert prim.shape == sec.shape == (359, 12)
diff = (prim.astype(str) != sec.astype(str)).any(axis=1)
mirror_diffs = prim[diff].to_dict("records")
prim.to_csv(os.path.join(D, "human_mcm_raw.csv"), index=False)

aset, allset = set(answers), set(allowed)
log = []
rows = []
# Manual fixes: decided by (a) contest number -> known NYT answer order (answers list is the
# original NYT list in play order is NOT available here; we rely on spelling proximity and
# uniqueness within the 2315-word answer list, checked programmatically below).
MANUAL = {"rprobe": "probe", "clen": "clean", "tash": "trash", "marxh": "marsh",
          "naïve": "naive", "realy": "relay"}
for _, r in prim.iterrows():
    r = r.to_dict()
    w0 = r["word"]
    w = w0.strip().lower()
    notes = []
    if w != w0:
        notes.append(f"whitespace/case normalised {w0!r}->{w!r}")
    if w in MANUAL:
        notes.append(f"misspelling fixed {w!r}->{MANUAL[w]!r}")
        w = MANUAL[w]
    # percent sum check
    psum = sum(r[c] for c in ["p1", "p2", "p3", "p4", "p5", "p6", "pX"])
    r["pct_sum"] = psum
    r["word_raw"] = w0
    r["word"] = w
    r["in_answers"] = w in aset
    if w not in aset:
        notes.append(f"word {w!r} not in answers.txt -> DROPPED")
        log.append({"contest": r["contest"], "date": str(r["date"]), "raw": w0, "action": "; ".join(notes)})
        continue
    if r["n_hard"] > r["n_reported"]:
        notes.append(f"n_hard {r['n_hard']} > n_reported {r['n_reported']} (kept; hard share set NaN)")
    if abs(psum - 100) > 2:
        notes.append(f"percent sum {psum} (|dev|>2) -> DROPPED")
        log.append({"contest": r["contest"], "date": str(r["date"]), "raw": w0, "action": "; ".join(notes)})
        continue
    if notes:
        log.append({"contest": r["contest"], "date": str(r["date"]), "raw": w0, "action": "; ".join(notes)})
    rows.append(r)

df = pd.DataFrame(rows).sort_values("contest").reset_index(drop=True)
# Independent cross-check of every (contest -> word) against an answer archive (wordle.today/answers/2022)
import re
html = open(os.path.join(R, "wordle_today_2022.html")).read()
arch = {int(n): w.lower() for n, w in re.findall(r'Wordle (\d+)\D{0,200}?>([A-Z]{5})<', html)}
ff = open(os.path.join(R, "fiveforks.html"), encoding="utf-8", errors="replace").read()
arch2 = {int(n): w.lower() for w, n in re.findall(r'\b([A-Z]{5}) (\d{3}) \d\d/\d\d/2\d', ff)}
mism = [(c, w, arch.get(c), arch2.get(c)) for c, w in zip(df.contest, df.word) if arch.get(c) != w]
print("archive mismatches:", mism)
for c, w, a1, a2 in mism:
    assert a1 is not None and a1 == a2 and a1 in aset, (c, w, a1, a2)  # both archives must agree
    df.loc[df.contest == c, "word"] = a1
    log.append({"contest": c, "date": str(df.loc[df.contest == c, "date"].iloc[0]), "raw": w,
                "action": f"word label {w!r} contradicts both answer archives (wordle.today, fiveforks.com) for contest {c}; relabelled to {a1!r} ({w!r} was the answer of an earlier, pre-dataset puzzle)"})
n2 = sum(1 for c, w in zip(df.contest, df.word) if arch2.get(c) == w)
print("fiveforks agreement:", n2, "/", len(df))
print("archive cross-check: all", len(df), "contest->word pairs match wordle.today")
# known reporting anomaly: contest 529 'study' n_reported=2569 (other days ~20k); n_hard 2405 => 94% hard
df["n_reported_suspect"] = df["contest"].eq(529)
log.append({"contest": 529, "date": "2022-11-30", "raw": "study",
            "action": "n_reported=2569 implausible (neighbours ~20-25k; hard share would be 94%) -> kept percentages, flagged n_reported_suspect, hard_share set NaN"})
df["hard_share"] = df["n_hard"] / df["n_reported"]
df.loc[df["n_hard"] > df["n_reported"], "hard_share"] = float("nan")
df.loc[df["n_reported_suspect"], "hard_share"] = float("nan")
dup = df[df["word"].duplicated(keep=False)]
contest_gaps = sorted(set(range(df.contest.min(), df.contest.max() + 1)) - set(df.contest))
df.to_csv(os.path.join(D, "human_mcm.csv"), index=False)
json.dump({"changes": log, "mirror_diffs": [{k: str(v) for k, v in m.items()} for m in mirror_diffs],
           "duplicate_words": dup[["contest", "word"]].to_dict("records"),
           "missing_contests": contest_gaps, "n_raw": len(prim), "n_clean": len(df)},
          open(os.path.join(D, "cleaning_log.json"), "w"), indent=1, default=str)
print("raw", len(prim), "clean", len(df), "changes", len(log))
for l in log:
    print(l)
print("mirror diffs", len(mirror_diffs), "dups", dup[["contest", "word"]].values.tolist(), "gaps", contest_gaps)
print("pct sums", df.pct_sum.value_counts().sort_index().to_dict())
