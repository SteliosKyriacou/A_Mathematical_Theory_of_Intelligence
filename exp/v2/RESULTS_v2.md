# MTI v2 — unbiased human baselines for Wordle (NYT WordleBot aggregates, Kaggle tweet cohorts)

All numbers below come from `exp/v2/out/*` (reproduce: `bash exp/v2/run_v2.sh`, add `--download` to refetch).
Theory hook: T1 with zero in-game observations gives s₁ ≤ s₀, so first-try success above s₀ certifies
≥ log₂(s₁/s₀) bits of out-of-game information. Exact one-round ceiling: P(solved by guess 2) ≤ max_g Λ₁(g)·s₀
= 150/2315 = 0.0648 (uniform prior on the original 2315 answers). **Both bounds hold in expectation over a
uniformly drawn answer, not day by day**, so we compare means over days; individual days can exceed them
(e.g. when the answer is a popular opener).

## 0. Headline

| quantity (2022 post-WordleBot-launch days, n = 268, same days for all rows) | MCM tweets (self-reported) | **NYT WordleBot (all tracked plays incl. failures)** | Kaggle tweets, all | Kaggle regular posters¹ |
|---|---|---|---|---|
| first-try rate s₁ (day-mean, 95% CI) | 0.336% [0.242, 0.441] | **0.358% [0.268, 0.516]** | 0.94% [0.73, 1.19]² | 0.092% [0.072, 0.115]² |
| forensic bits log₂(s₁/s₀), s₀ = 1/2315 | 2.96 [2.49, 3.35] | **3.05 [2.63, 3.58]** | 4.44 (pooled) | 1.09 (pooled), 1.24 [0.84, 1.62] day-mean |
| same, no-repeat prior s₀,d = 1/#unused answers | 2.66 [2.20, 3.05] | **2.75 [2.35, 3.25]** | 4.04 | 0.98 [0.58, 1.37] |
| P(solved by guess 2), mean (ceiling 0.0648) | 0.0607 (94% of ceiling) | **0.0489 [0.043, 0.055] (75%)** | 0.100 (**154% — violates**) | 0.041 (63%) |
| mean tries (X = 7) | 4.19 | **4.01** | 4.20 | 4.24 |

¹ users posting on ≥ 70% of days over a span ≥ 60 days, excluding the 3.5% of them with ≥ 3 first-try wins
(see §3 for what this screen does — it conditions on outcomes). ² pooled over games, day-bootstrap CI.

* **The forensic result survives an unbiased population.** WordleBot's aggregates (≈ 98k players/day in 2022,
  failures included, no sharing decision) give s₁ = 0.36%, i.e. **≈ 3.0 bits of out-of-game information**
  (2.6–3.6), essentially identical to the MCM tweets on the same days (ratio tweets/WordleBot 0.94 [0.68, 1.28]).
  Robust versions (heavy right tail from answers that are popular openers — `slate` 2022-12-19: 19% first-try
  wins): drop the top day 2.74 bits, top 10 days 2.55, **median day 0.23% → 2.41 bits** (2.10 with the no-repeat
  prior); excluding launch week 2.97 bits. So ≥ ~2.1–2.4 bits are present on a *typical* day, not just on
  opener days.
* **The original 3.44 bits (RESULTS.md, all 358 MCM days) was inflated by early-2022 tweets:** before WordleBot
  existed (Jan 7 – Apr 6, 89 days) tweets show s₁ = 0.86% (4.32 bits) and the Kaggle tweets 3.9%, while the
  post-launch tweets agree with WordleBot.
* **Guess-2 ceiling: WordleBot is comfortably inside** (75% of 150/2315; 65% of the day-specific no-repeat
  ceiling), unlike all Kaggle tweets (154%, impossible without out-of-game information or selective sharing) and
  the pre-launch MCM tweets (0.0698 = 108%, CI 0.062–0.078). The earlier observation "humans reach 97.6% of the
  ceiling" is partly a reporting artefact: the unbiased figure is 75%.
* **Self-selection bias of the MCM tweets (post-launch, paired over days, tweets − WordleBot):** first try
  −0.02 pp [−0.15, +0.09] (none detectable); **guess 2 +1.19 pp [0.88, 1.47] (×1.24)**; guesses 3–6 *lower* in
  tweets (−4.0, −8.5, −5.2, −0.8 pp); mean tries +0.17 [0.16, 0.19]. The tweets look better at t ≤ 2 and worse
  later — consistent with selective sharing of lucky short games *plus* WordleBot users being stronger players
  (NYT: WordleBot users are ≈ 0.25 guess better than the Times average). The two effects cannot be separated
  with these data; day-level agreement is high (mean tries r = 0.95, s₂ Spearman 0.90, s₁ Spearman 0.48).

## 1. Data obtained

### 1a. NYT WordleBot daily summaries (obtained, full history)
* Endpoints (undocumented, public, no cookies; found in the PyPI package `nytimes-games` 0.11.6,
  `nytgames/client.py`, and its `docs/endpoints.md`):
  `https://www.nytimes.com/svc/wordle/v2/{YYYY-MM-DD}.json` (answer, puzzle id) and
  `https://static01.nyt.com/newsgraphics/2022/wordlebot/{answer}-{YYYY-MM-DD}/summary.json`.
* Fetched 2026-12-27 20:2x–21:3x UTC (12:2x–13:3x PST) for **every day 2021-06-19 … 2026-12-26 (2017 days, 0
  missing)**, ≥ 0.5 s between requests, verbatim under `data/raw_wordlebot/{puzzle,summary}/`, request log
  `fetch_log.jsonl` (one transient network failure, retried OK), per-file sha256 in
  `data/raw_wordlebot/SHA256SUMS` (4034 files; e.g. `summary/2022-01-07.json` d5e293d0…, `2022-12-31.json`
  8068c663…, `2026-11-01.json` 14050c85…, `2026-12-26.json` 7842069c…), HTTP `Last-Modified` per file in
  `headers.jsonl`. Parsed table: `data/wordlebot_daily.csv`.
* Fields: `steps[mode]` = player counts by guesses 1…6 and X for modes `normal`, `hard`, `normal-ps`, `hard-ps`
  (`-ps` = analyses with WordleBot's "Use knowledge of past solutions" toggle, per the NYT Help Center),
  `average`, `luck`, `efficiency` (skill), `percentiles`, `unsolvedPenalty`, the bot's own solve paths, and from
  2026-07-01 also `botUserSteps`/`botUserAverage` and `normalUsers`/`hardUsers`.
* **Encoding quirk (verified):** `steps` lists have leading and trailing zero bins stripped (lengths 5–7 occur
  before 2022-04). The offset is recovered by matching the implied mean to the file's own `average`
  (2022-era files satisfy average = (Σ k·n_k + 7·n_X + unsolvedPenalty)/N exactly; 2026 files average = mean with
  X = 7). 162 normal / 217 hard lists needed offset 1, all pre-launch; 0 ambiguous. Without this fix, e.g.
  2022-02-01 would show a bogus 19% first-try rate.

### 1b. What population the WordleBot numbers represent (investigated; partly inferred)
* **Not self-selected by outcome**: counts include failures (X) and are computed from tracked games, not shares.
  But it is *not* "all Wordle players": NYT's 2023/2024 descriptions say the averages come from a random sample of
  the day's submissions (TechRadar: "random sample of 1,778,346 Wordlers"; arXiv 2309.02110 quotes WordleBot: "a
  random sampling of all the approximately 1.7 million submissions"). Hard mode is reported separately; we use
  normal + hard ("all modes") as the main comparison to the MCM data, which mix modes. Hard share: 20% of
  WordleBot plays in 2022 vs 2.7–9.5% of MCM tweets — a more engaged population.
* **Pre-launch days are retroactive.** WordleBot launched 2022-04-07. Days 2021-06-19…2022-04-06 have only
  ≈ 600–1,600 players/day (median 1,127) vs ≈ 20k–314k/day from 2022-04-07 (median 98k in 2022; one broken day,
  2022-09-24, has 40 players and is excluded). These pre-launch counts must come from later plays/analyses of old
  puzzles (archive play or manual/screenshot entry into WordleBot); we treat them as a different, retroactive
  population and report them separately (s₁ = 0.195%, pooled 0.28%). 2022-04-03…06 (668→3,855 players) look like
  pre-launch testing.
* **All files dated ≤ 2026-02-10 were regenerated by NYT on 2026-02-10/11** (`Last-Modified`; 1,696 of 2,017
  files), a week after NYT started re-using past answers (2026-02-02) and when the `-ps` modes appear. So the
  2022 numbers we see are a 2026 re-export; whether NYT recomputed them from raw data that now include later
  (archive) plays cannot be determined from outside. Evidence that post-launch 2022 counts are essentially
  contemporaneous: their size (10⁵/day) dwarfs the ≈ 10³/day retroactive volume visible on pre-launch days, so
  any archive contamination is ≲ 1–2% of plays. Worst case: if ~1,100 retro plays/day with the pre-launch
  first-try rate (0.28%) were mixed in, s₁ would change by < 0.01 pp — negligible.
* **Which 2022 sub-population?** In files from 2026-07-01 on, `steps` and `botUserSteps` differ (e.g. 2026-12-20:
  mean 5.01 vs 4.47); NYT says WordleBot users score ≈ 0.25 guess better than the Times average, so we read
  `steps` = sampled Times players, `botUserSteps` = WordleBot users. Before 2026-07 only `steps` exists and its
  first-try rate jumps from ≈ 0.15% (Jan–Jun 2026) to ≈ 0.4% exactly when `botUserSteps` appears, which suggests
  `steps` was WordleBot users up to mid-2026. **Hence the 2022 WordleBot data most likely describe WordleBot users**
  (engaged NYT readers who opened the bot), not all players. This is an inference, not documented by NYT.
* Recent days: each file is last modified ≈ 1 day after its date (23:57 UTC next day); 2026-12-26 was last
  modified 2026-12-27 20:27 UTC, minutes before our fetch, and may still grow.
* Daily vs archive plays in 2026: not distinguished by the files; unknown.

### 1c. Kaggle "Wordle games" tweets (obtained via a mirror)
* Kaggle API needs credentials (none available; none requested). A public Hugging Face mirror carries the
  same file: `https://huggingface.co/datasets/ExtraJeff/final_homework` (commit 57040cf2b9b3…), `wordle_games.csv`,
  802,641,298 bytes, **sha256 1b476b083feb8a22d57226bd6679646ee73d64de7d5553e15af0620f48c7d737** (equals the
  LFS oid; also present in `ExtraJeff/YinYuhang`). Downloaded 2026-12-27. Identity with Kaggle
  `scarcalvetsis/wordle-games` is by schema/content (`Game, Trial, Username, processed_text, target`; anonymised
  integer usernames; emoji grids; 6,877,046 rows; games #196–#515 = 2022-01-01…2022-11-16), **not checksum-verified
  against Kaggle**.
* Cleaning (`kaggle_prep.py`, log `data/kaggle_prep_log.json`): 0 unparseable grids; 34 rows dropped where the
  grid contradicts `Trial` (row count / last row not all-green / all-green row before the end); 0 duplicate
  (user, game); 6,877,012 games, 977,501 users, all 320 targets in the 2315 list, one target per game.
  `Trial` 7 = failure (370,410 games). The file is a *sample* of tweets (≈ 9k–32k games/day vs 20k–300k MCM
  reports/day; 46% of users appear exactly once), so a user's missing days are mostly sampling, not choice.

## 2. Same-day comparison, 2022 (`out/v2_compare_2022.csv`; paired day bootstrap, B = 10,000, seed 2026)

P(solved by guess t), day-mean [95% CI]. Post-launch: 268 MCM days 2022-04-07…12-31 (2022-09-24 dropped).

| t | MCM tweets | WordleBot all | WB normal | WB hard | tweets − WB | ratio | Kaggle all (pooled) | Kaggle regular, screened (pooled) |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.00336 [.00242,.00441] | 0.00358 [.00268,.00516] | 0.00403 | 0.00177 | −0.00023 [−.00152,.00085] | 0.94 [0.68,1.28] | 0.00941 | 0.00092 |
| 2 | 0.0607 [.0552,.0667] | 0.0489 [.0430,.0553] | 0.0472 | 0.0552 | +0.0119 [.0088,.0147] | 1.24 [1.17,1.32] | 0.0999 | 0.0405 |
| 3 | 0.2883 | 0.3285 | 0.3210 | 0.3572 | −0.0402 [−.0465,−.0338] | 0.88 | 0.3279 | 0.2650 |
| 4 | 0.6244 | 0.7098 | 0.7018 | 0.7407 | −0.0854 [−.0906,−.0804] | 0.88 | 0.5770 | 0.6140 |
| 5 | 0.8620 | 0.9137 | 0.9099 | 0.9283 | −0.0517 [−.0555,−.0480] | 0.94 | 0.8157 | 0.8662 |
| 6 | 0.9730 | 0.9814 | 0.9805 | 0.9853 | −0.0085 [−.0102,−.0069] | 0.99 | 0.9660 | 0.9729 |
| mean tries | 4.188 | 4.014 | 4.036 | 3.932 | +0.174 [.159,.189] | | 4.204 | 4.241 |

Pre-launch (89 days, Jan 7 – Apr 6; WordleBot = retroactive population): s₁ tweets 0.864% vs WordleBot 0.195%
(ratio 4.4 [2.7, 8.4]); s₂ 0.0698 vs 0.0603; mean tries 4.21 vs 3.83.

## 3. Kaggle cohorts and the selection "dose-response" (`out/kaggle_selection.csv`, `kaggle_cohorts.json`)

| users grouped by # tweets (Jan–Nov 2022) | 1 | 2–5 | 6–20 | 21–50 | 51–100 | 101–400 |
|---|---|---|---|---|---|---|
| first-try rate, all | 10.1% | 4.6% | 1.98% | 0.84% | 0.50% | 0.32% |
| … excluding users with ≥ 3 first-try wins | 10.1% | 4.3% | 1.48% | 0.55% | 0.28% | 0.15% |
| P(solved ≤ 2), all | 36.6% | 25.1% | 15.7% | 9.8% | 7.5% | 5.6% |

* **Selective sharing is massive among occasional posters**: someone who tweets once has a 10% first-try rate
  (233× s₀) and a 37% two-guess rate (5.7× the 150/2315 ceiling). The rate falls monotonically with posting
  frequency.
* **Always-poster cohort as specified (≥ 90% of days over a span ≥ 60 days): only 85 users** (11,845 games,
  post rate 93%, median span 144 days) because the file is a tweet sample. Their first-try rate is 3.8% —
  driven by 6 users with ≥ 3 first-try wins (up to 262–272 each: bots/cheaters). Without them (79 users,
  10,768 games) s₁ = 0.111% [0.058, 0.195] (1.37 bits, CI 0.42–2.17); treating each missing in-span day as a
  failure (an outcome-independent lower bound) gives 0.104% (1.27 bits). Guess-2 rate 3.8% (58% of ceiling).
* Larger cohort, ≥ 70% regularity over ≥ 60 days: 1,528 users, 254,894 games, s₁ = 0.78%; **53 users (3.5%) with
  ≥ 3 first-try wins account for 85% of the cohort's first-try wins**; the other 1,475 have s₁ = 0.120%
  [0.107, 0.135] → 1.48 bits (1.10 bits with missing days as failures).
* Caveat on the screen: excluding users with ≥ 3 first-try wins conditions on the outcome. For a player who
  really is at s₀, P(≥ 3 first-try wins in ≤ 320 games) ≲ 10⁻³, so the screen barely affects honest players, but
  it removes exactly the out-of-game information we want to measure. The screened numbers are therefore an
  estimate for the *non-cheating* regular posters, not an unbiased population value. The unscreened regular
  cohort (s₁ ≈ 0.57–0.78%, 3.7–4.2 bits) is the outcome-independent figure, and it is above WordleBot.
* Reading: out-of-game information is concentrated in a few users, but even the screened regular posters stay
  above s₀ by ≈ 1–1.5 bits (CI excludes 0 for the ≥ 70% cohort): small amounts of information from outside the game (spoilers, previous-answer
  exclusion ≈ 0.1–0.4 bits, …) remain.

**Grid/pattern statistics** (`out/kaggle_patterns.json`, all 6.88M games): mean greens per row 0.62, 1.61, 2.62,
3.33, 3.94, 4.52 (rows 1–6); yellows 1.04, 0.99, 0.69, 0.43, 0.23, 0.08. No row pattern is unrealisable for its
target under the 12,972-word guess list (a weak check: almost every pattern is realisable for any answer).
First-row information (row 1 not a win; guess unknown): bounding over all allowed guesses g consistent with
the observed (answer, pattern), the row narrows the 2315-answer prior by between 4.07 bits (mean; least
informative consistent guess) and 7.10 bits (most informative); medians 3.68 / 7.01 bits. The exact T1 ceiling
for one row is log₂ 150 = 7.23 bits. We did not attempt multi-row information (needs the unknown guesses).

## 4. Late 2026 (2026-11-01 … 12-26, 56 days; `out/v2_forensics.json`)

Since 2026-02-02 NYT re-uses past answers, and 91 answers since 2022 lie outside the original 2315 list
(18 in this window; 6 repeats in the window). Priors for s₀ (all from the fetched answer history):
* **U (main)**: uniform on the 2315 original words ∪ every answer ever used = 2406 words; s₀ = 1/2406; exact
  one-round ceiling max_g Λ₁/|U| = 150/2406 = 0.0623.
* **Original list**: s₀ = 1/2315.
* **Policy-aware** (gives the blind player the most credit, fewest bits): per day, with r = empirical repeat
  rate since 2026-02-02 (0.102–0.108), q = share of first-use answers outside the original list (0.038–0.046),
  R = unused original-list words (424–456), U_d = words used so far: π(unused word) = (1−r)(1−q)/R,
  π(used word) = r/U_d; s₀ = max π = 0.19–0.20%; exact ceiling max_g Σ_cells max π = 0.188–0.192.
* No-repeat uniform on unused original-list words (the pre-2026 rule; wrong after Feb 2026): s₀ = 1/R.

| population (WordleBot fields) | players/day | s₁ | bits vs U | vs 2315 | vs policy-aware | median-day bits (U / policy) | s₂ (ceiling 0.0623) | mean tries |
|---|---|---|---|---|---|---|---|---|
| `steps` all modes (sampled Times players) | ≈ 660k | 0.455% [0.409, 0.512] | **3.45 [3.30, 3.62]** | 3.40 | **1.23 [1.07, 1.40]** | 3.34 / 1.10 | 0.0425 (68%) | 4.28 |
| `steps` normal | | 0.511% | 3.62 | 3.57 | 1.40 | | 0.0403 | 4.33 |
| `steps` hard | | 0.287% | 2.79 | 2.73 | 0.56 | | 0.0492 | 4.11 |
| `botUserSteps` all modes (WordleBot users) | ≈ 660k | 0.217% [0.175, 0.272] | 2.39 [2.07, 2.72] | 2.33 | 0.16 [−0.15, 0.49] | 2.00 / −0.23 | 0.0542 (87%) | 3.93 |
| `-ps` modes (past-solutions toggle) | ≈ 8.7k | 0.154% | 1.89 | 1.83 | −0.33 | | 0.0610 | 3.88 |

* In 2026 the choice of prior matters a lot: against uniform-2406 the excess is 3.45 bits, but a player who knows
  the answer pool has shrunk to ≈ 440 unused words plus ≈ 10% repeats can reach s₀ ≈ 0.2% blind. What then remains
  is ≈ 1.2 bits for the general sample and ≈ 0 for WordleBot users. So the 2026 out-of-game information is mostly
  public knowledge about the answer-generating process, not secret information. The general sample's extra ≈ 1 bit
  over WordleBot users is consistent with cheaters/spoilers concentrated outside the WordleBot-using population.
* Guess-2 ceiling: all populations are within the uniform-U ceiling on average and far inside the policy-aware
  one. Days with s₂ above the uniform-U value (11/56 for `steps`) are not violations (the bound is an
  average over answers).

## 5. Figures (`paper/figs/`)
* `v2_wordlebot_vs_tweets.{pdf,png}` — P(solved by guess t) on the 268 post-launch 2022 days: MCM tweets, WordleBot
  (all/normal/hard), Kaggle all tweets, Kaggle regular posters (≥ 70%, screened). Right panel: log scale,
  t ≤ 3, with s₀ = 1/2315 and the exact one-round ceiling 150/2315. Only the Kaggle all-tweets curve crosses
  the ceiling.
* `v2_first_try_timeseries.{pdf,png}` — daily first-try rate 2022 (MCM tweets red, integer-% resolution, zeros not
  shown on log axis; WordleBot black; vertical line = WordleBot launch 2022-04-07; dotted = s₀) and Nov–Dec 2026
  (WordleBot `steps`; dotted = 1/2406; solid = policy-aware s₀).
* `v2_wordlebot_population.{pdf,png}` — players per day in the WordleBot summaries (normal+hard, hard), log scale:
  ≈ 10³/day retroactive before launch, 10⁵ after.
* `v2_kaggle_selection.{pdf,png}` — first-try rate vs tweets per user (left) and vs posting regularity
  (right; span ≥ 60 days), all users vs screened, Clopper–Pearson 95% CIs; dotted s₀, dashed WordleBot-2022
  mean.

## 6. Caveats
* WordleBot ≠ all players: a sample of engaged NYT users (in 2022 most likely WordleBot users; hard-mode share
  20%), and NYT's sampling is undocumented. Their skill exceeds the tweeters' at t ≥ 3, so "tweets − WordleBot"
  mixes selection bias and population difference.
* The 2022 files were regenerated in Feb 2026; we cannot rule out that NYT's recomputation includes later
  archive plays (bounded above as negligible for s₁ if at the pre-launch scale, but unverifiable).
* WordleBot first-try counts include anything NYT records as a game (e.g. multiple devices, testing the bot
  with known answers — likely on launch days 2022-04-07…09, s₁ 1.2–1.9%); excluding launch week changes 3.05 → 2.97
  bits.
* The day-mean s₁ is heavy-tailed (opener days). The T1 bound concerns the mean over a uniform answer, so the mean
  is the right statistic, but its CI is wide; the median-day figure (2.41 bits, 2022) is a conservative
  "typical day" value.
* MCM percentages are integers (s₁ resolution 1%; median day 0%), so their per-day first-try comparisons are coarse.
* Kaggle: tweet sample of unknown scraping design; mirror not checksum-verified against Kaggle; hard mode
  not recorded (the `*` is lost in `processed_text`); the ≥ 3-first-try screen is outcome-dependent (§3).
* 2026 priors are modelling choices; the reported range (0.16–3.45 bits for the same data) shows the
  sensitivity. The policy-aware prior ignores the editors' non-uniform word choice, which can only raise s₀
  further.

## 7. Files
Code `exp/v2/`: `fetch_wordlebot.py`, `head_wordlebot.py`, `wordlebot_parse.py`, `kaggle_prep.py`,
`kaggle_analysis.py`, `kaggle_selection.py`, `wordlebot_analysis.py`, `run_v2.sh`.
Data `exp/v2/data/`: `raw_wordlebot/` (2017 puzzle + 2017 summary JSON, `SHA256SUMS`, `fetch_log.jsonl`,
`headers.jsonl`), `wordlebot_daily.csv`, `raw_kaggle/wordle_games.csv` (803 MB), `kaggle_games.parquet`,
`kaggle_prep_log.json`.
Outputs `exp/v2/out/`: `v2_compare_2022.csv`, `v2_forensics.json`, `v2_robustness.json`, `v2_summary.json`,
`v2_priors_per_day.csv`, `v2_wordlebot_per_day.csv`, `kaggle_daily_counts.csv`, `kaggle_cohorts.json`,
`kaggle_selection.csv`, `kaggle_patterns.json`, `v2_analysis_stdout.txt`.
