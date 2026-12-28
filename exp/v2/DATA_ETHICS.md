# Data provenance, terms of use and ethics (human Wordle data)

This note covers the third-party human data used in the paper and what this repository does and does not
redistribute. It accompanies the paper's "Ethics and Data Statement".

## NYT WordleBot aggregates and puzzle answers
- **What was used.** Daily aggregate statistics (guess-count distributions over all tracked plays, normal and hard
  mode) and the daily answer, for 19 June 2021 – 26 December 2026, read from two undocumented public JSON
  endpoints of nytimes.com that need no login (`svc/wordle/v2/<date>.json`, `static01.nyt.com/newsgraphics/2022/wordlebot/...`).
  No personal data are involved: the files are aggregates over all players.
- **Terms.** The NYT `robots.txt` (read 27 Dec 2026) states that automated data mining or scraping of its content
  is prohibited without prior written permission, and lists among prohibited uses "creating or providing archived
  or cached data sets containing our content to others". The files were fetched once, at a rate of about two
  requests per second, for non-commercial research. We have not obtained written permission from NYT.
- **What this repository contains.** Since the round-1 revision the raw JSON files are **no longer tracked**
  (`exp/v2/data/raw_wordlebot/` is gitignored except for `SHA256SUMS`). Only derived per-day statistics needed to
  reproduce the paper's tables and figures are kept (`data/wordlebot_daily.csv`, `out/v2_*`), plus the SHA-256
  manifest so that anyone who is permitted to re-fetch the files can verify them (`bash exp/v2/run_v2.sh --download`).
- **Git history.** Commits made before the round-1 revision (`31dde0e`..`4ecd15d`) still contain the raw files.
  Whether to rewrite the public history is a decision for the human author; it has not been done.

## Kaggle "Wordle games dataset" (tweets)
- **Source.** Ó. Calvet Sisó, *Wordle games dataset: a compilation of real Wordle games extracted from Twitter*,
  Kaggle, 2022, licence CC BY-SA 4.0. We obtained it through the Hugging Face mirror `ExtraJeff/final_homework`
  (pinned revision, SHA-256 `1b476b08…` checked by `run_v2.sh`); identity with the Kaggle original was established
  by schema and content, not by checksum. Users who can download from Kaggle directly should prefer the original.
- **Redistribution.** The raw CSV (803 MB) and the derived per-game parquet are **not** redistributed (gitignored);
  only aggregate statistics are committed. Twitter/X developer terms restrict redistribution of tweet content.
  Any derived data set that is redistributed must carry the CC BY-SA 4.0 share-alike licence and attribution.
- **Personal data.** The tweets are public but pseudonymous and re-identifiable by searching their text. The analysis
  uses account identifiers only to group posts by account (cohorts by posting frequency) and reports **aggregates
  only**. No account identifier, handle or tweet text is released, and the paper makes no claim about any
  individual account. No attempt was made to identify or contact any person. The study used only previously
  public data and involved no interaction with human participants; it was not reviewed by an institutional
  review board.

## MCM 2023 Problem C data
Aggregate daily percentages published by COMAP for the 2023 Mathematical Contest in Modeling, taken from two public
mirrors (see `exp/data/SOURCES.md`); no personal data.

## LLM instances as experimental subjects
The 36 Claude instances that played the games or answered the probe are software; no human-subjects issues arise.
