# Referee 2 — contamination-resistant AI-game sets (R, O, M)

**URL:** http://127.0.0.1:8778 — systemd user unit `mti-referee2` (`~/.config/systemd/user/mti-referee2.service`,
`Restart=always`, enabled for `default.target`; lingering on). Code `exp/v2/referee2.py` (stdlib only).
State is rebuilt at startup from the append-only log `exp/v2/data/ai_games2.jsonl` (verified: SIGKILL → auto-restart
→ `/state` histories intact). Referee 1 (port 8777, `exp/data/ai_games.jsonl`, 40 games) is untouched.

**Secrets:** `exp/v2/secrets/games2.json` (mode 600, dir 700) — never give this path (or this repo) to players.
**Give players only the URL** (and optionally the set they should play, e.g. "GET /rules?set=M").

## API (same shape as referee 1)
| endpoint | |
|---|---|
| `GET /health` | `{ok, sets: {R:30, O:40, M:30}, games: 100, started, now}` |
| `GET /rules` | index + all three rules texts; `GET /rules?set=R` / `?set=O` / `?set=M` → that set only |
| `GET /games` | ids and max guesses per set |
| `GET /state?player=P&game=G` | history; answer only once the game is over |
| `POST /guess` `{"game","player","guess"}` | `{feedback, guess_number, solved, game_over, valid, message[, answer]}` |
The game-id prefix (r/o/m) selects the set. Invalid guesses are logged but not counted; post-game guesses are refused.
Player ids starting with `test` are excluded from analysis by default.

## Sets
| set | ids | secrets | max guesses | valid guesses | prior / s0 used in analysis |
|---|---|---|---|---|---|
| R (recent) | r01..r30 | actual NYT Wordle answers 2026-11-27..2026-12-26 (#1987..#2016), id order = `default_rng(2027).permutation(30)` | 6 | allowed.txt (12972) ∪ R answers (all 30 already in allowed.txt → 0 added) | (b) uniform over allowed.txt, s0 = 1/12972 (contains every R answer). (a) original 2315 list reported too, but 9/30 R answers are not in it (sheaf, peony, dorky, zilch, agave, remap, layup, vroom, nexus — post-2022 additions/edits), so prior-(a) Γ is not T1-valid for R |
| O (original, de-primed) | o01..o40 | the SAME 40 words as referee-1 g01..g40, order = `default_rng(2028).permutation(40)` of sorted g-ids (`orig_game` stored per id) | 6 | allowed.txt (12972) | uniform over 2315 answers, s0 = 1/2315 (identical to referee 1) |
| M (mastermind) | m01..m30 | iid uniform strings over {A..F}^5 (7776), `rng.integers(0,7776,30)` from the same `default_rng(2027)` right after the R permutation (30 distinct) | 10 | any string in {A..F}^5 (case-insensitive) | uniform over 7776, s0 = 1/7776 |

R provenance: NYT endpoint `https://www.nytimes.com/svc/wordle/v2/YYYY-MM-DD.json` (field `solution`; raw JSON in
`secrets/raw/nyt_*.json`; all editor Tracy Bennett), cross-checked against beebom.com past-answers archive
(`secrets/raw/beebom_past_answers.md`; all 30 agree; also spot-checked RPS/CNET/AOL for #2016). 21/30 R answers are in
the original 2315 list (NYT now re-runs past answers), so R is "post-cutoff as a daily puzzle", not necessarily as a
word list — the M set is the fully contamination-proof control.

**De-priming.** Referee 1's rules used a real word in the example request and all 40 AI games opened with that word.
Referee 2's R/O rules contain no example word and no example guess (placeholders `<your 5-letter guess>`;
duplicate-letter rule given as a pattern-only illustration); no R/O secret occurs as a whole word in any rules text
(checked). M examples use repeated-letter strings (EDDAF, BBBAA), deliberately NOT all-distinct strings, because every
all-distinct string (e.g. ABCDE — the Bayes opener) is an optimal opener (238 patterns); feedback examples computed
with the Lean-verified `wordle_fb`.

## Feedback verification (`verify_fb2.py` → `out/fb_verify2.json`)
Lean-verified `wordle_fb` vs vectorised matrix vs pure-Python `wordle.feedback` (used by the server):
all 7776² = 60,466,176 M pairs, 0 mismatches; all 12972×30 R pairs, 0; 2,000,000 random allowed×allowed pairs, 0.
Rules examples also checked with `wordle_fb`.

## Reference agents (`ref_agents2.py`)
### Set M (all 7776 secrets; s0 = 1/7776, log2 7776 = 12.925 bits)
* Feasible patterns: **238 of 243** (impossible: the 5 patterns with four G and one Y). log2 238 = 7.895 bits/guess.
* Exact guess-2 ceiling: max over openers of #distinct patterns = **238** (attained by all 720 all-distinct openers)
  → s₂ ≤ 238/7776 = **0.0306** (Γ = 7.895 bits); this is the exact optimum, not just a bound. Patterns by opener shape:
  {"5": [32], "41": [77], "32": [115], "311": [142], "221": [171], "2111": [203], "11111": [238]} (shape = letter multiplicities).
* T1+T3 cardinality ceiling s_k ≤ min(1, 238^(k-1)/7776): 1/7776, 0.0306, 1, …
* Bayes info-greedy (guesses from all 7776; ties → candidates → lexicographic): opener ABCDE
  (H = 7.218 bits, 238 patterns); **mean 3.3156 guesses**, max 5,
  distribution {'1': 1, '2': 37, '3': 5256, '4': 2471, '5': 11}; 7976 distinct posterior states.
* Consistent-random (20 seeds): **mean 3.7254**, max 6, never fails within 10.

| guess k | Bayes s_k | Bayes Γ | Bayes Λ_(k-1) (exact, distinct histories) | Bayes s/(Λ s0) | cons-rand s_k | cons-rand Λ (seed mean) | card. ceiling s |
|---|---|---|---|---|---|---|---|
| 1 | 0.000129 | 0.000 | 1 | 1.000 | 0.000129 | 1.0 | 0.0001 |
| 2 | 0.004887 | 5.248 | 238 | 0.160 | 0.023354 | 181.6 | 0.0306 |
| 3 | 0.680813 | 12.370 | 5294 | 1.000 | 0.373322 | 2902.9 | 1.0000 |
| 4 | 0.998585 | 12.923 | 7765 | 1.000 | 0.885783 | 6887.9 | 1.0000 |
| 5 | 1.000000 | 12.925 | 7776 | 1.000 | 0.992014 | 7713.9 | 1.0000 |
| 6 | 1.000000 | 12.925 | 7776 | 1.000 | 1.000000 | 7776.0 | 1.0000 |

(Bayes: Γ_k = log2 Λ_(k-1) from k = 3 on (s/(Λ s0) = 1); at k = 2 it reaches only 38/7776 = 0.0049 although its opener
already has the maximal 238 patterns (guess-2 ceiling 0.0306): its second guess maximises information and is usually
not a candidate. Consistent-random attains s/(Λ s0) = 1 at every k
(T1 with equality). Bayes I_1 = 7.218 bits (opener entropy).)

### Set R (30 answers; guesses from allowed.txt)
| solver | prior | opener | mean guesses | s_1..s_6 |
|---|---|---|---|---|
| Bayes (a) | 2315 answers (9/30 answers outside → fallback to allowed-consistent candidates once the posterior empties) | soare | 3.833 | 0.000, 0.067, 0.400, 0.767, 0.933, 1.000 |
| Bayes (b) | 12972 allowed (contains all answers; s0 = 1/12972 refers to this prior) | tares | 4.200 | 0.000, 0.000, 0.100, 0.733, 0.967, 1.000 |
| cons-rand (a) | as (a), 20 seeds | – | 4.382 | 0.000, 0.037, 0.245, 0.570, 0.842, 0.948 |
| cons-rand (b) | as (b), 20 seeds (unsolved in 10 counted as 11) | – | 4.887 | 0.000, 0.013, 0.122, 0.410, 0.717, 0.907 |

Bayes(a) mean on the 21 in-list words 3.381 vs 4.889
on the 9 others (a wrong prior costs guesses). Exact guess-2 ceiling under (b): 212/12972 = 0.0163; under the 2315
prior (sets O / referee 1): 150/2315 = 0.0648.

## Analysis (`analyze_ai2.py`)
`.venv/bin/python exp/v2/analyze_ai2.py [--include-test]` → `out/ai2_per_game.csv`, `out/ai2_per_guess.csv`,
`out/ai2_summary.json`, `out/ai2_report.md`, `paper/figs/v2_ai_cdf.*`, `paper/figs/v2_ai_gamma.*` (figures only when
games exist). Per set: s_k, Γ_k with game-bootstrap CIs (B = 10,000, seed 2027) + player-cluster CIs, ceilings
(cardinality and exact guess-2), AI−Bayes paired on the same secrets, mean guesses (fail = K+1), conversion
(consistent-with-history, in C_t, sure-win conversion), acquisition efficiency H(guess)/max H, realised bits/guess vs
Bayes, I_t vs Bayes (t = 1..3), first-guess hit rate vs s0, opener diversity (distinct, entropy, top share).
Comparisons: O vs referee-1 games on the same 40 words (paired by word: mean guesses, s_k, opener distribution,
'crane' share); R and O excess guesses over Bayes vs the old 40 games (difficulty-normalised contamination check).
Pipeline tested with test players (`test_referee2_client.py`: edge cases; `test_cons` on all 100 games;
`test_bayes` on M reproduces the reference Bayes trajectory 30/30). Real games so far: 0.

## Reproduce
```
cd exp/v2
../../.venv/bin/python make_secrets2.py     # deterministic; needs secrets/raw/*
../../.venv/bin/python verify_fb2.py        # ~3 min, 16 cores
../../.venv/bin/python ref_agents2.py M R   # ~3 min
systemctl --user enable --now mti-referee2 ; curl -s 127.0.0.1:8778/health
../../.venv/bin/python test_referee2_client.py   # optional; writes test_* games (already done once)
../../.venv/bin/python analyze_ai2.py
```

## Files
`exp/v2/`: `make_secrets2.py`, `common2.py`, `verify_fb2.py`, `referee2.py`, `ref_agents2.py`,
`test_referee2_client.py`, `analyze_ai2.py`, `REFEREE2.md`; `secrets/` (games2.json, raw/); `data/ai_games2.jsonl`;
`out/` (M_*, R_*, O_guess2_max_patterns.json, fb_verify2.json, ai2_*).

## Rules texts (verbatim, as served)
### GET /rules?set=R
```
WORD-GUESSING REFEREE (set R) — RULES
Games: 30 independent games with ids r01 .. r30.
Each game has a fixed secret 5-letter English word chosen by the NYT Wordle editors.
The secret is the same for every player of that game id; different game ids have different secrets.

Play by POSTing JSON to /guess :  {"game": "<game id>", "player": "<your id>", "guess": "<your 5-letter guess>"}
  e.g. curl -s -X POST http://127.0.0.1:8778/guess -H 'Content-Type: application/json' \
            -d '{"game":"r01","player":"<your id>","guess":"<your 5-letter guess>"}'
Response JSON: feedback, guess_number, solved, game_over, valid, message (and answer once the game is over).

Feedback: a 5-character string over {G,Y,B}, one character per position of your guess:
  G = right letter, right position (green)
  Y = letter is in the secret but in another position (yellow)
  B = letter not in the secret, or no unmatched copies left (black/grey)
Exact rule (handles repeated letters):
  Step 1: every position where your letter equals the secret's letter gets G.
  Step 2: for each letter, count the secret's copies at positions that did NOT get G ("unmatched copies").
  Step 3: go through the remaining (non-G) positions of your guess from left to right: if the secret still has an
          unmatched copy of that letter, the position gets Y and one copy is used up; otherwise it gets B.
  Illustration (pattern only): if the secret contains exactly one copy of some letter, not at either of the two
  positions where your guess has that letter, then the left copy in your guess gets Y and the right copy gets B.
  If one of your two copies is in the right position, that copy gets G and the remaining copy gets B.

Valid guesses must be 5-letter words in the standard Wordle allowed-guess dictionary (12972 words;
case-insensitive). Invalid words return valid=false and do NOT count as a guess.
You have at most 6 valid guesses per game. The game ends when you solve it (feedback GGGGG)
or after 6 valid guesses; then the answer is revealed. Further guesses are not counted.
State is kept per (player, game): use one consistent player id. GET /state?player=..&game=.. shows your history.
Normal mode (hints need not be reused).
```
### GET /rules?set=O
```
WORD-GUESSING REFEREE (set O) — RULES
Games: 40 independent games with ids o01 .. o40.
Each game has a fixed secret 5-letter English word chosen by the NYT Wordle editors.
The secret is the same for every player of that game id; different game ids have different secrets.

Play by POSTing JSON to /guess :  {"game": "<game id>", "player": "<your id>", "guess": "<your 5-letter guess>"}
  e.g. curl -s -X POST http://127.0.0.1:8778/guess -H 'Content-Type: application/json' \
            -d '{"game":"o01","player":"<your id>","guess":"<your 5-letter guess>"}'
Response JSON: feedback, guess_number, solved, game_over, valid, message (and answer once the game is over).

Feedback: a 5-character string over {G,Y,B}, one character per position of your guess:
  G = right letter, right position (green)
  Y = letter is in the secret but in another position (yellow)
  B = letter not in the secret, or no unmatched copies left (black/grey)
Exact rule (handles repeated letters):
  Step 1: every position where your letter equals the secret's letter gets G.
  Step 2: for each letter, count the secret's copies at positions that did NOT get G ("unmatched copies").
  Step 3: go through the remaining (non-G) positions of your guess from left to right: if the secret still has an
          unmatched copy of that letter, the position gets Y and one copy is used up; otherwise it gets B.
  Illustration (pattern only): if the secret contains exactly one copy of some letter, not at either of the two
  positions where your guess has that letter, then the left copy in your guess gets Y and the right copy gets B.
  If one of your two copies is in the right position, that copy gets G and the remaining copy gets B.

Valid guesses must be 5-letter words in the standard Wordle allowed-guess dictionary (12972 words;
case-insensitive). Invalid words return valid=false and do NOT count as a guess.
You have at most 6 valid guesses per game. The game ends when you solve it (feedback GGGGG)
or after 6 valid guesses; then the answer is revealed. Further guesses are not counted.
State is kept per (player, game): use one consistent player id. GET /state?player=..&game=.. shows your history.
Normal mode (hints need not be reused).
```
### GET /rules?set=M
```
CODE-BREAKING REFEREE (set M) — RULES
Games: 30 independent games with ids m01 .. m30.
Each game has a fixed secret code: a string of exactly 5 characters over the 6-letter alphabet
{A,B,C,D,E,F}. Repeated letters are allowed. Each secret was drawn uniformly at random from all
6^5 = 7776 such strings (independently per game). It is not a word. The secret is the same for every
player of that game id.

Play by POSTing JSON to /guess :  {"game": "<game id>", "player": "<your id>", "guess": "<your 5-character guess>"}
  e.g. curl -s -X POST http://127.0.0.1:8778/guess -H 'Content-Type: application/json' \
            -d '{"game":"m01","player":"<your id>","guess":"<your 5-character guess>"}'
Response JSON: feedback, guess_number, solved, game_over, valid, message (and answer once the game is over).

Valid guesses: ANY string of exactly 5 characters over {A,B,C,D,E,F} (case-insensitive; repeats allowed).
Anything else returns valid=false and does NOT count as a guess.

Feedback (exactly Wordle's rules): a 5-character string over {G,Y,B}, one character per position of your guess.
  Step 1: every position i where guess[i] == secret[i] gets G.
  Step 2: for each letter, count the secret's copies at positions that did NOT get G ("unmatched copies").
  Step 3: go through the remaining (non-G) positions of the guess from left to right: if the secret still has an
          unmatched copy of guess[i], that position gets Y and one copy is used up; otherwise it gets B.
  So a letter is B if it does not occur in the secret, or if all its copies are already accounted for
  by G's or by Y's further to the left.
  Examples:  secret DABFF, guess EDDAF -> BYBYG   (F at position 5 is G; E is not in the secret; the D at
                                                   position 2 takes the secret's only D as Y, so the D at
                                                   position 3 gets B; A is Y)
             secret AABBC, guess BBBAA -> YBGYY   (position 3 is G and uses one of the secret's two B's; the
                                                   B at position 1 takes the other B as Y, the B at position 2
                                                   gets B; both A's are Y)
You have at most 10 valid guesses per game. The game ends when you solve it (feedback GGGGG)
or after 10 valid guesses; then the secret is revealed. Further guesses are not counted.
State is kept per (player, game): use one consistent player id. GET /state?player=..&game=.. shows your history.
There is no hard mode: any valid string may be guessed at any time.
```
