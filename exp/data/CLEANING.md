# Cleaning of MCM 2023 Problem C data (`prep_data.py`)

Input: `raw/mcm_bowenXuu.xlsx` (359 rows, contests 202–560, 7 Jan–31 Dec 2022). Output: `human_mcm.csv` (358 rows).
Machine-readable log: `cleaning_log.json`. Every (contest → word) label in the output was checked against an
independent answer archive (wordle.today, 358/358 match after the fixes below; fiveforks.com 354/354 parsed rows match).

| contest | date | raw value | action |
|---|---|---|---|
| 545 | 2022-12-16 | `rprobe` | misspelling → `probe` (archive confirms) |
| 540 | 2022-12-11 | `naïve` | diacritic → `naive` (archive confirms) |
| 525 | 2022-11-26 | `clen` | misspelling → `clean` (archive confirms) |
| 473 | 2022-10-05 | `marxh` | misspelling → `marsh` (archive confirms) |
| 314 | 2022-04-29 | `tash` | misspelling → `trash` (archive confirms) |
| 207 | 2022-01-12 | `favor ` | trailing space stripped |
| 349 | 2022-06-03 | `peach` | **wrong word label**: both archives give `phase` for #349 (`peach` was #181, Dec 2021, outside the dataset). Relabelled to `phase`; the numeric results are kept (assumed to be for puzzle #349, since rows are keyed by date/contest). |
| 281 | 2022-03-27 | `nymph` | percentages sum to 126% → **dropped** (cannot be repaired) |
| 529 | 2022-11-30 | `study` | `n_reported`=2569 is implausible (neighbours ≈20–25k; would imply 94% hard mode). Percentages kept; `n_reported_suspect=True`; `hard_share`=NaN; excluded from report-weighted means. |

Other properties: no duplicate words; all 358 words are in `answers.txt`; percentage row sums range 98–102
(integer rounding) and are renormalised to 1 in the analysis. Percentages are integer-rounded, which makes the
first-try rate (typically 0–1%) very coarse; rounding bounds are reported alongside point estimates.
