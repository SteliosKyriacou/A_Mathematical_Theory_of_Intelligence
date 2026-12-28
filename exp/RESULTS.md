# MTI experiments — results

All numbers below are produced by the scripts in `exp/` (reproduce with `bash exp/run_all.sh`; add `--download`
to re-fetch raw data). Seeds: 2026 everywhere (consistent-random seeds 0–19 via blake2b hashing; blind seeds 1000–1019).
Prior: uniform over the 2315 original answers, so s0 = 1/2315 = 4.32e-4, log2(1/s0) = 11.177 bits.
Per-round alphabet 243 ⇒ ≤ 7.925 bits/round (T3).

## 1. Data
* `data/answers.txt` (2315), `data/allowed.txt` (12972 = answers ∪ 10657 extra). Sources + sha256: `data/SOURCES.md`.
* Human data: COMAP MCM 2023 Problem C (GitHub mirrors; official zip is login-walled). 359 raw rows → 358 clean
  (`data/human_mcm.csv`). 5 misspellings fixed, 1 trailing space, **1 wrong word label found (`peach`→`phase`, #349)**,
  1 row dropped (`nymph`, % sum 126), 1 implausible `n_reported` flagged (#529). Every word label verified against an
  independent answer archive. Details: `data/CLEANING.md`.

## 2. Feedback + test vectors
`data/fb_vectors.txt`: 5,459,241 lines `guess answer expected` = 16 hand-checked edge cases (first 16 lines;
duplicate-letter cases incl. `speed/abide → BBYBY`, `eerie/there → YBYBG`, `added/dread → YYBYG`) + all 2315² answer
pairs + 100k random (allowed, answer) pairs (seed 2026). Two independent implementations (pure-Python reference and a
vectorised NumPy one) agree on all lines (0 mismatches); all edge cases match their hand-derived values.
238 of the 243 patterns occur among answer×answer pairs.

## 3. Reference agents (all 2315 answers, up to 10 guesses)
* Bayes max-entropy solver: first guess **`soare`** (5.886 bits); guesses-to-solve distribution
  {2: 44, 3: 1217, 4: 990, 5: 63, 6: 1}, mean **3.464**, 100% solved within 6.
* Consistent-random (20 seeds): mean **4.024** guesses, 1.55% need >6 guesses (max s_s.d. across seeds 0.04).
* Blind random: s_t = (t+1)/2315 exactly.

| agent | t | s_t | Γ_t (bits) | I_t (bits) | Λ_t | log2 Λ_t | s_t/(Λ_t s0) |
|---|---|---|---|---|---|---|---|
| Bayes | 0 | 0 | −∞ | 0 | 1 | 0 | 0 |
| Bayes | 1 | 0.0190 | 5.459 | 5.886 | 127 | 6.989 | 0.346 |
| Bayes | 2 | 0.5447 | 10.300 | 9.994 | 1342 | 10.390 | 0.940 |
| Bayes | 3 | 0.9724 | 11.136 | 11.120 | 2257 | 11.140 | 0.997 |
| Bayes | 4 | 0.9996 | 11.176 | 11.176 | 2314 | 11.176 | 1.000 |
| Bayes | 5 | 1 | 11.177 | 11.177 | 2315 | 11.177 | 1 |
| cons-rand | 1 | 0.0443 | 6.679 | 4.806 | 102.45 | 6.679 | 1 |
| cons-rand | 2 | 0.3088 | 9.481 | 8.419 | 714.85 | 9.481 | 1 |
| cons-rand | 3 | 0.7127 | 10.688 | 10.377 | 1649.85 | 10.688 | 1 |
| cons-rand | 4 | 0.9286 | 11.070 | 11.005 | 2149.6 | 11.070 | 1 |
| cons-rand | 5 | 0.9845 | 11.154 | 11.141 | 2279.05 | 11.154 | 1 |
| blind | 1 | 0.00086 | 1.000 | 4.798 | 103.7 | 6.696 | 0.019 |
| blind | 5 | 0.00259 | 2.585 | 10.441 | 1672.05 | 10.707 | 0.0036 |

(Λ_t for randomised agents = mean over seeds = revelation factor of the seed-mixture channel. Full table incl. t ≤ 9:
`out/agent_metrics.csv`; per seed: `out/agent_metrics_by_seed.csv`.)

**T1 check (exact integer form):** max over all agents, seeds and t of (#answers solved by guess t+1) − Λ_t = **0**,
i.e. s_t ≤ Λ_t s0 always (max float ratio 1.0000000000000002 = roundoff). Γ_t ≤ min(log2 2315, log2 Λ_t, 7.925 t) holds everywhere.
**Observation:** every always-consistent deterministic agent attains the bound with *equality* at every t
(consistent-random: s_t = Λ_t s0 in 100% of seed×t cells): in a deterministic game the only loss is guessing
non-candidates. The Bayes solver deliberately sacrifices early control (ratio 0.35 at t=1: `soare` is not an answer)
to buy revealable information (log2 Λ_1 = 6.99 vs 6.68 for consistent-random), then converts almost perfectly (ratio ≥ 0.94 from t=2).
Blind random acquires the same information (I_t) but converts essentially none of it (ratio ≤ 0.02) —
information without conversion is not control.

## 4. Humans (MCM 2022, 358 days; day-mean, 95% bootstrap CI over days, B=10,000)

| guess | human s (day-mean) | 95% CI | report-weighted | human Γ (bits) | Bayes s (same words) | cons-rand s (same words) | ceiling min(11.18, 7.92t) |
|---|---|---|---|---|---|---|---|
| 1 | 0.0047 | [0.0039, 0.0055] | 0.0073 | **3.44** | 0 | 0.0007 | **0** |
| 2 | 0.0633 | [0.0587, 0.0682] | 0.0707 | 7.19 | 0.0251 | 0.0479 | 7.92 |
| 3 | 0.2909 | [0.2789, 0.3027] | 0.3015 | 9.40 | 0.5531 | 0.3099 | 11.18 |
| 4 | 0.6202 | [0.6063, 0.6344] | 0.6192 | 10.49 | 0.9637 | 0.7130 | 11.18 |
| 5 | 0.8568 | [0.8467, 0.8662] | 0.8509 | 10.95 | 1 | 0.9313 | 11.18 |
| 6 | 0.9721 | [0.9675, 0.9760] | 0.9709 | 11.14 | 1 | 0.9845 | 11.18 |

* Humans beat both solvers at guesses 1–2 and lose from guess 3 on. Human mean tries (X=7) correlates with
  consistent-random mean guesses on the same word (r = 0.49) more than with the Bayes solver (r = 0.36).
* **Exact one-round ceiling.** Under the uniform prior no agent can exceed s_1 ≤ max_g Λ_1(g)·s0 = 150/2315 = 0.0648
  (`trace` has the most distinct patterns, 150). Humans reach 0.0633 (CI 0.0586–0.0682) = **97.6% of this ceiling**,
  which requires near-optimal first guesses *and* perfect conversion; the report-weighted value (0.0707) exceeds it.
  Consistent-random reaches 0.048, the Bayes solver 0.025.
* **Forensics (t=0).** T1 with zero in-game observations gives s ≤ s0. Humans' first-try rate is 0.47% (day-mean;
  CI 0.39–0.55%) vs s0 = 0.043% ⇒ **≥ 3.44 bits of out-of-game information** (CI 3.18–3.68). Integer rounding of the
  published percentages bounds this to [2.69, 4.49] bits; report-weighted 0.73% ⇒ 4.08 bits. Allowing a "no repeats"
  prior (players exclude previous answers, s0 = 1/(2315−#past)) explains only 0.13–0.40 bits (3.18 bits remain). On
  137/358 days even the lower rounding bound of the first-try rate exceeds s0; max single day 6% (`train`, `slate`)
  = 7.1 bits.
  First-try rate correlates with the answer's quality as a starting word (Spearman ρ = 0.39, p = 1e−14, vs the
  word's first-guess entropy): popular starters (`slate`, `train`, `stale`, `atone`, `alien`) produce excess
  first-try wins — a non-uniform *player* strategy cannot by itself beat s0 in expectation over a uniform answer, so
  what the data show is the combination of (i) selective reporting (people share lucky wins; reports are not a
  random sample), (ii) spoilers/cheating/repeat plays, (iii) topical/contextual information (`feast` on Thanksgiving
  2022 at 5%, `dream` 5%). The theorem quantifies the *total* but cannot attribute it.
* **Trends.** First-try rate falls over 2022 (Spearman ρ = −0.42, p = 5e−17; ~1% in Jan–Feb → 0.1–0.4% later) while
  reports fall from ~240k/day to ~22k/day — consistent with a shrinking, more self-selected early population or with
  reduced cheating/sharing of lucky wins. Hard-mode share rises monotonically 2.7% → 9.5% (ρ = 0.96). Human mean
  tries shows no significant trend (ρ = −0.08, p = 0.13). Monthly table: `out/human_monthly.csv`.

## 5. Synthetic theorem checks (100,000 random environments; |Θ|,|A|,|O| ∈ 1..12; Dirichlet priors/channels
with concentration 10^U(−1,1); gains uniform / Bernoulli / identification; 20% deterministic channels)

| check | max ratio (must be ≤ 1) | violations (> 1+1e−12) |
|---|---|---|
| T1 s ≤ Λ s0, random policy | 1.0000000000000002 | 0 |
| T1 s ≤ Λ s0, Bayes-optimal policy | 1.0000000000000004 | 0 |
| T1b Λ ≤ \|O\| | 1.0 | 0 |
| T3 Λ(P) ≤ Λ(P1)·max_o1 Λ(P2(·,o1)) (adaptive) | 1.0000000000000004 | 0 |
| T4 control converse, random / optimal Q | 1.0000000000000004 / 1.0000000000000007 | 0 / 0 |
| T5 π_θ P_θ(x) ≤ ξ(x) | 1.0 | 0 |
| T5b min_θ q(x_θ) ≤ 1/M | 1.0 | 0 |

T2 family (Θ=A=O=2^k, identity channel/gain/policy, k = 0..10): s = 1 = Λ s0 exactly for all k (Γ = R = k).
η = Γ/R for the Bayes-optimal policy (83,564 environments with R > 0): max 0.9985, median 0.041, 34% exactly 0
(information useless for the goal); min Γ = −8e−16 (roundoff). Output: `out/synth_checks.json`.

## 6. Referee server for AI games
* `exp/referee.py`, stdlib HTTP on **http://127.0.0.1:8777** (`GET /health`, `GET /rules`, `GET /games`,
  `GET /state?player=&game=`, `POST /guess`). Runs as an enabled systemd **user** service `mti-referee`
  (`~/.config/systemd/user/mti-referee.service`, Restart=always; user lingering is on, so it survives logout; enabled for
  default.target so it restarts at boot). State is rebuilt from `data/ai_games.jsonl` on restart (verified).
* 40 secret games `data/ai_game_secrets.json` (seed 2026; MCM days stratified into quartiles of human mean tries,
  10 per quartile; ids shuffled). **Players must be given only the URL — the secrets file lives in `exp/data/`.**
* Verified: `test_referee_client.py` played all 40 games over HTTP as `test_bayes` (reproduces the local Bayes solver
  exactly on all 40 words) and 10 as `test_rand`; invalid words are not counted; post-game guesses are refused and
  the answer is revealed only at game over.

## 7. AI-game analysis
`python exp/analyze_ai.py` (real players only; `--include-test` to include `test*` ids) → `out/ai_report.md`,
`out/ai_summary.csv`, `out/ai_per_game.csv`, `out/ai_per_guess.csv`, `paper/figs/ai_vs_humans.*`.
Reference rows on the same 40 words: humans s_1..6 = 0.0075, 0.082, 0.311, 0.622, 0.853, 0.969; Bayes 0, 0.05, 0.475,
0.975, 1, 1; consistent-random 0.0012, 0.034, 0.274, 0.664, 0.906, 0.980. 40 real games (8 players × 5) are now logged;
pooled statistics with bootstrap CIs: `python exp/analyze_ai_pooled.py` → `out/ai_pooled.json`, `out/ai_pooled_curves.csv`,
`paper/figs/ai_pooled.*` (all 40 solved, mean 3.375 guesses [3.175, 3.575]).

## Figures (`paper/figs/*.pdf|png`)
* `wordle_gamma` — Control Γ_t = log2(s_t/s0) vs feedback rounds for humans (95% CI), Bayes solver, consistent-random,
  blind random; with the T1+T3 ceiling min(log2 2315, t log2 243), the Bayes channel's log2 Λ_t, the exact t=1
  ceiling log2 150, and I_t. Humans lie above the ceiling only at t=0 (out-of-game information).
* `wordle_cdf` — P(solved by guess k), humans vs solvers on the same 358 words, with Λ_t s0.
* `wordle_forensics` — first-try win % per day vs s0 (left); first-try % vs the answer's first-guess entropy (right).
* `wordle_human_trends` — human mean tries, hard-mode share, number of reports over 2022.
* `synth_gamma_over_L` — distribution of conversion efficiency η = Γ/R over 100k random environments (never > 1).
* `ai_vs_humans` — cumulative success of AI players vs humans/solvers on the 40 referee words.

## Reproduce
```
bash exp/run_all.sh            # ~2 min on 16 cores; add --download to re-fetch raw data
systemctl --user enable --now mti-referee ; curl -s 127.0.0.1:8777/health
.venv/bin/python exp/test_referee_client.py   # optional; writes test_* games to the log
.venv/bin/python exp/analyze_ai.py
```

## Caveats
* MCM data are self-reported Twitter shares (selection bias, cheaters, bots), rounded to integer %; one row dropped,
  one relabelled; first-try estimates are coarse (hence rounding bounds). Day-means treat each 2022 answer as a draw from
  the uniform prior; the 358 words are not a uniform sample of all 2315 in a strict sense (NYT editorial removals).
* NYT edited the answer list in 2022 (a few words removed); we use the original 2315-word list as the prior for all agents.
* The "Bayes" solver maximises one-step expected information, not win probability; it is not optimal (optimal mean is ≈3.42).
* The human t ≥ 1 comparisons use the cardinality ceiling; the human channel's Λ_t is unknown (players use varied strategies),
  except the exact t=1 bound (≤150 patterns for any first guess).
* Synthetic checks are floating-point; ratios of 1 + O(1e−16) are roundoff. They complement, not replace, the Lean proofs.
* `fb_vectors.txt` uses standard (2022 NYT) duplicate-letter rules; normal mode only (no hard-mode constraint in referee).
