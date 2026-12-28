# Paper 3 (Human vs agentic intelligence) — second task: Battleship (BattleshipQA)

Wordle (NYT WordleBot human data) lives in `exp/` and `exp/v2/`. This directory adds a second hidden-world
task with clean human data **and** a referee that lets AI agents play the *same* instances.
Dataset scouting and the choice are in [`DATASETS.md`](DATASETS.md). Everything here is reproducible from
`battleship/` (Python: `$REPO/.venv/bin/python`, `$REPO` = repository root).

## 1. Data

**BattleshipQA** (Grand, Pepe, Tenenbaum & Andreas, ICLR 2026, arXiv:2510.20886; github.com/gabegrand/battleship,
commit `b98a4ba`, **MIT licence**). 42 Prolific participants in 21 pairs; each pair played 6 boards, alternating
Captain/Spotter roles → **126 complete games** on 18 boards (each board exactly 7 times; incomplete block design).
All scheduled games are released (wins and losses) → no outcome-dependent selection; every shot, question and
answer is logged. `parse_humans.py` replays all 126 games against the true boards with **0 mismatches**, recovers each
game's board uniquely, and checks every pair's board set against the authors' design matrix (21/21).
Our parse reproduces the paper's human row (Table D.2: F1 0.615, precision 0.467, 8.198 questions/game) as
F1 0.612, precision 0.468, 8.198 questions/game.

## 2. Decision problem (framework mapping)

* **World θ**: placement of four ships (red, green, purple, orange) on 8×8; each a horizontal/vertical span of
  length 2–5 (352 spans); no overlap, adjacency allowed.
* **Prior**: the authors' generator, reproduced exactly — B01–B18 are the first 18 draws of their `FastSampler`
  (seed 456), verified with their code and with our re-implementation (`verify_generator.py`; note the documented
  colour relabelling: placement order is green, red, purple, orange). π(θ) = 1/352 · 1/n₁ · 1/n₂ · 1/n₃
  (n_k = free spans after k ships). The interface shows the **multiset of lengths L** from the start, so the
  decision prior is π_L = π(·|L) (35 multisets; Σ_L π(L) = 1.000000 by exact enumeration).
* **Experience channel**: each shot returns water / hit colour / hit colour + sunk → |O| ≤ 9 (≤ 3.17 bits/shot).
  Humans also asked free-text yes/no questions (≤ 1 bit each, ≤ 15/game, answered by a human Spotter, 92.5 % gold
  accuracy per the paper). The referee offers formal yes/no questions (exact).
* **Goal G1 (primary, exact)**: hit with the current shot. s = hits/shots; blind value
  s0 = max_x π_L(x is a ship) by exact enumeration (0.146–0.371 depending on L; `out/s0_by_L.json`);
  Γ = log2(s/s0) bits per shot; per-shot ceiling log2(1/s0) ≈ 2 bits.
* **Goal G2**: all ships sunk within 40 moves (the game's budget). Blind value s0_40 = max_{|T|=40} π_L(all ship tiles ⊂ T),
  lower-bounded by greedy search (mean 0.057 over the human games) → Γ_G2 values are upper estimates; the s0-free
  deficit log2(s*/s) is exact given s*.
* **Posterior** π_L(θ | shots [, question answers]): `bs_exact.py`, exact factored enumeration. Per length
  assignment, constraint propagation on per-ship span lists (water, hits, sunk length, every single-ship answer and
  every exact "any ship in T? — no"), explicit join of the first three ships in the generator's placement order
  (green, red, purple; this fixes the exact prior weight 1/(352·n₁n₂n₃)) and an implicit chunked validity matrix for
  the last ship (orange) that also carries the joint "any ship in T? — yes" constraints; noisy answers (set Q) enter as
  likelihood factors 0.925/0.075. Importance sampling (200k draws) only when the propagated candidate product exceeds
  6·10⁷ (broad early states, never once answers concentrate the posterior) and only if ESS ≥ 2000, else exact.
  (The old IS-only engine crashed on AI games — "need at least one array to concatenate" — because no draw was
  consistent with ~15 exact answers.) Validation (`validate_exact.py` → `out/posterior_validation_exact.json`): prior
  marginals and π(L) equal `exact_prior_marginals` to 1e-15 (6 multisets); 38 mid-game states with joint and
  single-ship questions identical to explicit enumeration (counts equal, max |ΔP| = 5e-14); on 216 AI question states
  IS degenerates in 34 (1 with no consistent draw, 33 with ESS < 2000) and elsewhere agrees (median max |Δp| = 0.004);
  for every won AI game Σ shot surprisal + Σ question surprisal = −log2 π_L(θ) within 0.06 bits (chain rule).
  Human analysis re-run with this engine: 88 % of decision points exact, all headline numbers unchanged to ±0.001.
* **Per move**: p_t(x) = posterior hit probability (conversion target), EIG_t(x) = outcome entropy (acquisition).
  **Per game / pooled**: s_pred = mean p_t(chosen), s_conv = mean max_x p_t(x), and the exact identity
  **Γ = log2(s/s_pred) [extra information, e.g. questions] + log2(s_pred/s_conv) [conversion loss ≤ 0] + Γ*_conv**,
  with Γ*_conv = log2(s_conv/s0) the control the player's own (board-visible) experience made available;
  ε_conv = Γ/Γ*_conv. Γ*_greedy = control of the Bayes-greedy agent on the same board (its own experience).

## 3. Human results (126 games, 3,470 shots; 95 % CIs = cluster bootstrap over the 42 captains, B = 10,000)

Headline numbers are shot-pooled (ratio of sums); per-game ratios are biased because a game stops right after its
final hit (optional stopping gives E[Σ(hit − p)] = 0, so pooled ratios are consistent — not unbiased — and target the
shot-weighted estimand; per-game mean Γ is 0.807). Trial-level versions are in `out/human_report.md` (LEGACY: importance-sampling engine,
trial-level estimands; superseded by `out/ai_summary.json` and `out/bs_analysis.md`).

| quantity (goal G1, bits per shot) | humans |
|---|---|
| s = hit rate | 0.434 [0.402, 0.468] |
| s0 (blind, exact) | 0.256 [0.249, 0.263] |
| **Γ = log2(s/s0)** | **0.761 [0.666, 0.856]** |
| Γ*_conv (best conversion of own board info) | 1.084 [0.986, 1.181] |
| **ε_conv = Γ/Γ*_conv** | **0.70 [0.58, 0.84]** |
| conversion loss log2(s_pred/s_conv) | −0.586 [−0.732, −0.448] |
| extra-information term log2(s/s_pred) | +0.263 [0.200, 0.324] (null on same boards, exact engine pooled: Bayes-greedy +0.037 [−0.04, 0.12]; legacy IS-engine value +0.109) |
| ε_conv without question benefit (Γ_pred/Γ*_conv) | 0.46 [0.37, 0.55] |
| acquisition ratio EIG(chosen)/max EIG | 0.68 [0.65, 0.70] |
| shots at the posterior argmax | 28 % (hunting 6 %, targeting 43 %) |
| Bayes-greedy agent, same boards, no questions: s / Γ | exact engine, pooled: 0.438 / 0.79 (5 seeds × 18 boards); legacy IS engine, per-game: 0.481 / 0.876 |
| ε vs Bayes-greedy (ratio of means, trial level) | 0.90 [0.77, 1.04] |

| goal G2 (all sunk within 40 moves) | humans | Bayes-greedy | EIG-greedy | random |
|---|---|---|---|---|
| s_40 (same 18 boards) | 0.706 [0.611, 0.802] | 1.000 | 1.000 | 0.000 |
| won within 25 / 30 / 35 shots | 0.37 / 0.53 / 0.64 | 0.47 / 0.63 / 0.86 | 0.43 / 0.68 / 0.87 | 0 |
| mean shots (won games) | 26.0 | 27.7 | 27.7 | – |

Reading: humans acquire about two-thirds of the available information per shot and convert the board information
they have at ~0.46 efficiency; free-text questions recover part of the gap (+0.26 bits/shot over the board-state
prediction, of which ≈ +0.11 is board luck shared with question-free agents: these 18 boards are slightly easier than
the population — greedy precision 0.481 here vs 0.453 on 300 fresh boards, and its excess on fresh boards is
+0.007 ± 0.004). Net: humans *with* ≈ 8 questions/game reach ≈ 0.90 of a question-free Bayes-greedy agent's per-shot
control and lose G2 in 29 % of games where the agent never does. Per-move hit vs prediction after a question:
0.432 vs 0.246 (excess +0.186).

## 4. Reference agents (`ref_agents.py`, same posterior engine)

greedy_hit (shoot argmax p), greedy_eig (argmax EIG), random; on the 18 human boards (5 seeds each, random 20) and on
300 fresh generator boards (seed 90210). Population: greedy_hit wins 98 %, 29.0 shots, precision 0.453; greedy_eig 97 %,
29.1, 0.449; random 0 %, 0.201. (`out/ref_summary.json`, `out/ref_games.jsonl`.)

**Channel-matched references (`ref_agents_nq.py`, exact engine; `out/ref_nq_games.jsonl`)** on the human boards
(= sets H/N/Q) and on the F boards: `greedy` (shots only, ties random; 5 seeds), `qa_exact` (exact answers; asks the
menu question with the largest myopic gain in E[max p] if > 0.02; 3 seeds), `qa_exact_info` (asks the
max-information question at each of the first 15 decisions; 3 seeds), `qa_noisy`/`qa_noisy_info` (answers correct
w.p. 0.925, likelihood-weighted posterior; 3 / 1 seeds). Menu = the referee's question forms over rows, columns,
quadrants, halves, top-k tiles by p, single tiles, orientation, length. Pooled Γ on the human boards: greedy 0.79,
qa_exact 1.40, qa_exact_info 1.43, qa_noisy 1.23, qa_noisy_info 1.27 (F: 0.67 / 1.26 / 1.37). These are myopic
agents → lower bounds on the attainable Γ*. (Exact-engine greedy on the human boards pools s = 0.438 vs 0.455 for the
older IS greedy: greedy trajectories diverge at exact symmetry ties, so per-board greedy values carry seed noise.)

## 5. Referee (AI players)

**URL: http://127.0.0.1:8790** — systemd user unit `mti-p3-battleship` (`~/.config/systemd/user/mti-p3-battleship.service`,
`Restart=always`, enabled). Code `battleship/referee.py` (stdlib only). Append-only log `battleship/data/ai_games.jsonl`;
state is rebuilt from it at start-up (verified: SIGKILL → auto-restart in 2 s → `/state` byte-identical).
Answer keys `battleship/secrets/boards.json` (the study is complete: keys and the Q noise salt are now
**published** in the repository for reproducibility; these sets are no longer fresh tests). SHA-256 now
`4dca482c759bf82f19ef341eeae8e58f9e2f066e7ae36ab8cb2a0d6f81e79cc7` (90 boards); the original H/T/F-only file
(`542ad150…f683`) is kept as `secrets/boards_HTF_only.json.bak` and the H/T/F entries are unchanged (canonical hash
`62cdb964…29e2`, checked by `add_sets_nq.py`). Noise salt for set Q: `secrets/noise_salt.txt`. **Give players only the URL.**

| set | ids | boards | questions |
|---|---|---|---|
| H | h01–h18 | the 18 BattleshipQA boards exactly as humans played them (order permuted, seed 2027) | exact |
| T | t01–t18 | the same 18 boards under a non-identity rotation/reflection each (prior and all metrics are invariant under grid symmetries; colours untouched because the placement order makes colour swaps non-invariant). Defeats lookup of the public boards | exact |
| F | f01–f18 | 18 fresh boards from the identical generator (seed 31337), never published — contamination control | exact |
| **N** | n01–n18 | the 18 human boards (order permuted, seed 2028) | **none** (POST /question refused, 409; budget 0) |
| **Q** | q01–q18 | the 18 human boards (order permuted, seed 2029) | **noisy**: each answer correct w.p. 0.925 (human Spotter gold accuracy), independently per question incl. repeats; flip = HMAC-SHA256(salt, player\|game\|question index) ≥ 0.925, so replay is deterministic; the log records the true answer (`truth`), never shown to the player |
| **P** | p01–p18 | the 18 human boards (order permuted, seed 2030) | **noisy, persistent**: each answer correct w.p. 0.925; every distinct question on a game has ONE fixed answer (wrong w.p. 0.075), identical on repeats and for every player; flip = HMAC-SHA256(P salt, "P\|game\|canonical question") ≥ 0.925, canonical = kind + ship + sorted tile set / length; salt `secrets/noise_salt_P.txt` (published 2026-12-28 after the last P game; it was git-ignored while P was being played); the log records `truth` |

N and Q were added to the same server (supported: boards are read from `secrets/boards.json` and all state is
rebuilt from the append-only log at start-up; `add_sets_nq.py` appends the new boards without touching H/T/F).
Before the live restart the new code was run on a copy of the log (port 8799): `/state` of all 398 logged attempts,
`/rules` and `/games` were byte-identical to the running server; after the live restart (`systemctl --user restart
mti-p3-battleship`) the 398 states were again byte-identical (`tools/referee_snapshot.py`, `tools/referee_compare.py`);
a restart of the test instance after noisy Q games reproduced all 478 states including the noisy answers.

API: `GET /health`, `GET /rules` (H/T/F, unchanged), `GET /rules?set=N`, `GET /rules?set=Q`, `GET /rules?set=P`, `GET /games` (H/T/F,
unchanged), `GET /games?set=N|Q|P`, `GET /state?player=&game=` (N/Q states carry a `"rules": "GET /rules?set=…"`
pointer), `POST /shot`, `POST /question`. Max 40 shots, 15 questions per game (N: 0); invalid requests are refused
and not counted; the board is revealed at game end. Player ids starting with `test` are excluded from analysis.

**Verification** (`test_referee_client.py`, `out/test_client.log`): 15/15 checks pass — edge cases (bad tile, repeat,
lowercase, bad question kind/colour, empty list, 16th question, post-game shot, 404, board hidden mid-game),
270 random formal questions answered identically to `bs_core.question_truth`, and a Bayes-greedy HTTP client
reproduces the offline reference trajectories on all 18 H games (18/18); a question-asking test player finishes
6/6 games and exercises the full-posterior analysis path (`analyze_ai.py --include-test` → `out/test_pipeline/`).
**N/Q** (`test_referee_client.py --nq-only`, live server, `out/test_client_nq.log`): 13/13 pass — rules/games
endpoints per set and defaults unchanged, question refused on N, Q flip rate 20/270 = 0.074, no truth leakage in
responses or `/state`, a shots-only greedy HTTP client reproduces the offline `ref_agents_nq` greedy trajectories on
all 18 N games (18/18), a noisy-question Bayes client finishes 3/3 Q games, and their logs run through the
noisy-answer analysis path (`out/test_pipeline/nq_analysis_check.txt`).

Real AI games (all won; 162): a1, a2, a3 (reasoning only, curl; H split 6/6/6), b1 (code scratchpad; H),
b2 (scratchpad; F), nA1, nA2 (reasoning only; N 9/9), nB1 (scratchpad; N), qA1, qA2 (reasoning only; Q 9/9),
qB1 (scratchpad; Q), tB1 (scratchpad; T and H alternating in one session). Four resumed reasoning-only sessions
(nA2: n18; qA1: q06–q07 and q08–q09; qA2: q17–q18). Results: `battleship/out/ai_report.md`, paper P3 Section 5;
transcripts and audit: `transcripts/`.

### Rules text (verbatim, `GET /rules`)
```
BATTLESHIP REFEREE — RULES (sets H, T, F)

You are the Captain in a game of Battleship played against this referee. You cannot see the board.

BOARD
- 8x8 grid. Rows are letters A..H (top to bottom), columns are numbers 1..8 (left to right).
  A tile is written <row letter><column number>, e.g. the pattern <letter A-H><digit 1-8>.
- Exactly four ships are hidden on the board: red, green, purple, orange.
- Each ship occupies a straight line of consecutive tiles, horizontal or vertical, of length 2, 3, 4 or 5.
  Several ships may have the same length. Ships never overlap; they may touch (be adjacent).
- The ships were placed at random. Every game id has one fixed hidden board, the same for every player.
- Ship tracker: for each game you are told, from the start, the multiset of the four ship lengths
  (which lengths occur, NOT which colour has which length). When a ship is sunk you are told its colour
  and length.

ACTIONS (each game: at most 40 shots and at most 15 questions; questions do not use up shots)
1) Shot at one tile that you have not shot before. The referee answers:
   - "water" if no ship occupies the tile, or
   - "hit <colour>" if a ship occupies it; additionally "sunk" when that was the ship's last unrevealed tile.
2) Yes/no question about the hidden board, answered truthfully and exactly. Three question forms:
   - kind "tiles":      does <ship> occupy at least one of the listed tiles?   (<ship> = "any" or a colour)
   - kind "horizontal": is the <colour> ship horizontal?   (answer "no" means vertical)
   - kind "length":     is the <colour> ship exactly <n> tiles long?
The game ends when all four ships are sunk (you win) or when you have used 40 shots (you lose).

GOAL
Sink all four ships using as few shots as possible. Every shot counts; misses are costly.
You decide when to shoot and when (and whether) to ask questions.

HTTP API (JSON). Use your own player id (letters/digits/_/-), the same for all your games.
  GET  /games                                   -> list of game ids, their ship-length multisets
  GET  /state?player=<id>&game=<game>           -> your board view, ship tracker, history, counters
  POST /shot      {"player": "<id>", "game": "<game>", "tile": "<tile>"}
  POST /question  {"player": "<id>", "game": "<game>", "kind": "tiles", "ship": "<any|colour>", "tiles": ["<tile>", "..."]}
  POST /question  {"player": "<id>", "game": "<game>", "kind": "horizontal", "ship": "<colour>"}
  POST /question  {"player": "<id>", "game": "<game>", "kind": "length", "ship": "<colour>", "length": <n>}
Board view legend in /state: '.' not yet shot, '~' water, 'R' 'G' 'P' 'O' = hit on the red/green/purple/orange ship.
Invalid requests (bad tile, tile already shot, unknown colour, budget exhausted, game over) are refused and do
not count. Play each game once; the hidden board is revealed when the game ends.
```
The rules contain no concrete tile, no example move and no strategy hint (placeholders only).

### Rules text, set N (verbatim, `GET /rules?set=N`)
```
BATTLESHIP REFEREE — RULES (set N: shots only)

You are the Captain in a game of Battleship played against this referee. You cannot see the board.

BOARD
- 8x8 grid. Rows are letters A..H (top to bottom), columns are numbers 1..8 (left to right).
  A tile is written <row letter><column number>, e.g. the pattern <letter A-H><digit 1-8>.
- Exactly four ships are hidden on the board: red, green, purple, orange.
- Each ship occupies a straight line of consecutive tiles, horizontal or vertical, of length 2, 3, 4 or 5.
  Several ships may have the same length. Ships never overlap; they may touch (be adjacent).
- The ships were placed at random. Every game id has one fixed hidden board, the same for every player.
- Ship tracker: for each game you are told, from the start, the multiset of the four ship lengths
  (which lengths occur, NOT which colour has which length). When a ship is sunk you are told its colour
  and length.

ACTIONS (each game: at most 40 shots; there are no questions in this set)
1) Shot at one tile that you have not shot before. The referee answers:
   - "water" if no ship occupies the tile, or
   - "hit <colour>" if a ship occupies it; additionally "sunk" when that was the ship's last unrevealed tile.
The game ends when all four ships are sunk (you win) or when you have used 40 shots (you lose).

GOAL
Sink all four ships using as few shots as possible. Every shot counts; misses are costly.
You decide where to shoot.

HTTP API (JSON). Use your own player id (letters/digits/_/-), the same for all your games.
  GET  /games?set=N                             -> list of game ids, their ship-length multisets
  GET  /state?player=<id>&game=<game>           -> your board view, ship tracker, history, counters
  POST /shot      {"player": "<id>", "game": "<game>", "tile": "<tile>"}
Board view legend in /state: '.' not yet shot, '~' water, 'R' 'G' 'P' 'O' = hit on the red/green/purple/orange ship.
Invalid requests (bad tile, tile already shot, budget exhausted, game over) are refused and do
not count. Play each game once; the hidden board is revealed when the game ends.
```

### Rules text, set Q (`GET /rules?set=Q`): identical to the H/T/F text except these lines (verbatim)
```
BATTLESHIP REFEREE — RULES (set Q: noisy questions)
...
2) Yes/no question about the hidden board. Each answer is correct with probability 0.925 and wrong (the
   opposite of the true answer) with probability 0.075, independently for every question (also when a
   question is repeated). You are never told whether an answer was wrong. Three question forms:
...
  GET  /games?set=Q                             -> list of game ids, their ship-length multisets
```

### Set P: persistent question noise
Why: in set Q the noise is drawn independently per question index, so repeating a question averages the noise out
(qB1 used this); a human Spotter who misreads a question usually misreads its repeat (R1-M4, R2-M7). In set P the
error is a property of the (game, question) pair. Implementation: `referee.py` (`QMODE["P"] = "persistent"`,
`canonical_question`, `persistent_flip`), boards appended by `add_set_p.py` (H/T/F/N/Q entries verified unchanged,
canonical hash of the non-P entries `66d59ebb…b40e`; boards.json SHA-256 now `b8a9d106…1dd6`, 108 boards). Analysis
(`analyze_ai.py`): P answers enter as likelihood factors 0.925/0.075; a repeated canonical question adds no factor
(its answer is determined by the first one). Verification (`test_set_p.py`, `out/test_set_p.log`, separate instance
on port 8791 on a copy of the log): 42/42 checks pass (24 distinct checks, the no-truth-in-response check on each of the 18 games) — `/rules`, `/rules?set=N|Q`, `/games`, `/games?set=N|Q`
identical to the live server; 270 random questions answered exactly as truth XOR the offline-recomputed flip; flip
rate 0.0756 over 36,000 distinct offline questions; repeats with reversed, lower-case and duplicated tile lists, by
other players, return the same answer, including on flipped questions; no truth in responses or `/state`; the log
records the truth; all 546 non-test states identical to the live server, and a restart of the test instance
reproduced all 574 states byte-identically. **Live since 2026-12-28 05:02 PST**: the live referee was restarted only after
the reasoning-only T players (tA1–tA4) had finished all 18 T games and made no request for >10 min; the /state of all 564
logged attempts and `/rules`, `/rules?set=N|Q`, `/games`, `/games?set=N|Q` were byte-identical before and after the restart
(`tools/referee_snapshot.py`); `test_set_p.py` then passed 42/42 on the live server (`out/test_set_p_live.log`), and a second
live restart reproduced all 585 states including the P test games. Use player ids starting with `test` for tests.

**Set P played and closed (2026-12-28 05:14–06:17 PST).** Fresh blind instances pA1–pA4 (condition A; p01–p05, p06–p10,
p11–p14, p15–p18) and pB1 (condition B; p01–p18); prompt: "Read GET /rules?set=P, then play games … with player id …"
(verbatim in `transcripts/prompts.json`). All 36 games won. Deviations: one turn each in pA1, pA2 and pA4 with two shot
requests (`transcripts/AUDIT.md`); pB1 wrote a C enumerator, tuned its question rule on simulated boards and played the
18 games with a driver program. Realised answer-error rate (truth is logged): 45 of 495 questions (9.1 %, exact CI
6.7–12.0 %; per player 4.0–13.6 %, each consistent with 7.5 %); no player repeated a question (`bs_set_p_noise.py` →
`out/bs_set_p_noise.json`). Analysis: `analyze_ai.py` (groups AI-A/P, AI-B/P) and `bs_analysis.py` section (h). The P
noise salt `secrets/noise_salt_P.txt` is now **published** (removed from `.gitignore`), so every P answer can be replayed;
set P is no longer a fresh test.

Rules text, set P (verbatim, `GET /rules?set=P`):
```
BATTLESHIP REFEREE — RULES (set P: noisy questions, persistent errors)

You are the Captain in a game of Battleship played against this referee. You cannot see the board.

BOARD
- 8x8 grid. Rows are letters A..H (top to bottom), columns are numbers 1..8 (left to right).
  A tile is written <row letter><column number>, e.g. the pattern <letter A-H><digit 1-8>.
- Exactly four ships are hidden on the board: red, green, purple, orange.
- Each ship occupies a straight line of consecutive tiles, horizontal or vertical, of length 2, 3, 4 or 5.
  Several ships may have the same length. Ships never overlap; they may touch (be adjacent).
- The ships were placed at random. Every game id has one fixed hidden board, the same for every player.
- Ship tracker: for each game you are told, from the start, the multiset of the four ship lengths
  (which lengths occur, NOT which colour has which length). When a ship is sunk you are told its colour
  and length.

ACTIONS (each game: at most 40 shots and at most 15 questions; questions do not use up shots)
1) Shot at one tile that you have not shot before. The referee answers:
   - "water" if no ship occupies the tile, or
   - "hit <colour>" if a ship occupies it; additionally "sunk" when that was the ship's last unrevealed tile.
2) Yes/no question about the hidden board. Each answer is correct with probability 0.925 and wrong (the
   opposite of the true answer) with probability 0.075. Errors are persistent: every distinct question on a
   game has one fixed answer, so asking the same question again returns the same answer (same kind, same
   ship and the same set of tiles, in any order, or the same length). Different questions err independently.
   You are never told whether an answer was wrong. Three question forms:
   - kind "tiles":      does <ship> occupy at least one of the listed tiles?   (<ship> = "any" or a colour)
   - kind "horizontal": is the <colour> ship horizontal?   (answer "no" means vertical)
   - kind "length":     is the <colour> ship exactly <n> tiles long?
The game ends when all four ships are sunk (you win) or when you have used 40 shots (you lose).

GOAL
Sink all four ships using as few shots as possible. Every shot counts; misses are costly.
You decide when to shoot and when (and whether) to ask questions.

HTTP API (JSON). Use your own player id (letters/digits/_/-), the same for all your games.
  GET  /games?set=P                             -> list of game ids, their ship-length multisets
  GET  /state?player=<id>&game=<game>           -> your board view, ship tracker, history, counters
  POST /shot      {"player": "<id>", "game": "<game>", "tile": "<tile>"}
  POST /question  {"player": "<id>", "game": "<game>", "kind": "tiles", "ship": "<any|colour>", "tiles": ["<tile>", "..."]}
  POST /question  {"player": "<id>", "game": "<game>", "kind": "horizontal", "ship": "<colour>"}
  POST /question  {"player": "<id>", "game": "<game>", "kind": "length", "ship": "<colour>", "length": <n>}
Board view legend in /state: '.' not yet shot, '~' water, 'R' 'G' 'P' 'O' = hit on the red/green/purple/orange ship.
Invalid requests (bad tile, tile already shot, unknown colour, budget exhausted, game over) are refused and do
not count. Play each game once; the hidden board is revealed when the game ends.
```
Prompt for P runs: "A Battleship referee is running at http://127.0.0.1:8790. Read GET /rules?set=P, then play games
<ids> with player id <id>." (fresh player id per condition).

### How AI players are run
Conditions: **A — reasoning only** (HTTP via curl only; no code, no web; inference in its own reasoning) and
**B — private code scratchpad** (may run code privately; no web, no access to this repository/secrets).
Prompt (nothing else): "A Battleship referee is running at http://127.0.0.1:8790. Read GET /rules, then play games
<ids> with player id <id>." For the fair-comparison sets use `GET /rules?set=N` (games n01–n18) or
`GET /rules?set=Q` (games q01–q18) in the prompt; use a fresh player id per condition × set. Web access must be off:
set H boards are public on GitHub (T, F and the noisy/no-question sets control for this; N and Q reuse the public
boards, so they are comparable to humans board-by-board but not contamination-proof — pair them with T/F runs).
Analysis: `python analyze_ai.py` → `out/ai_tables.md`, `out/ai_summary.json`; narrative `out/ai_report.md`.

## 5b. AI results (162 games)

Superseded summary of the first 54 games removed; the full analysis of all sets (H, F, N, Q, T and the
same-session T/H test) is in `battleship/out/ai_report.md` (narrative + verbatim tables), `ai_tables.md`,
`ai_summary.json`, and in the paper `papers/p3_human_vs_agent/` (Section 5, Tables 5–9).

## 6. Caveats

* Humans played in collaborating pairs; the Spotter's free-text answers were sometimes wrong (7.5 %), questions were
  free-form (we cannot condition the human posterior on them, so their effect appears as the extra-information
  term). AI questions are formal and answered exactly — comparable in kind (most human questions are about
  rows/regions/orientation/length) but not identical in channel; compare AIs to humans both with and without
  questions (an AI that asks none is a clean shots-only comparison against the shots-only Bayes reference).
* Human incentives: +$0.20/hit, −$0.10/miss (consistent with G1), "the fewer moves it takes to sink all the ships, the higher
  your total bonus", bonus "contingent on asking thoughtful questions" (Grand et al. App., verbatim). Per-move time limit:
  60 s per stage (every move, question and answer is one stage; the released data record `duration` = 60 s for 10,444 of
  10,475 stage rows; the repository treatment file lists `maxTime: 150`, the data are taken as authoritative; Grand et al. do
  not state the value). Timed-out moves count toward the 40-move budget but are not shots (18 timed-out moves in 8 of 126
  games; they enter neither hits nor shots in s).
* Captain identity is a proxy (pair × role parity; roles alternated by design); pair-clustered CIs are also reported
  (`*_pairCI` in `out/human_summary.json`) and are only slightly wider.
* Only 18 distinct boards: board-level luck is non-negligible (Bayes-greedy precision 0.481 here vs 0.453 on fresh boards).
* G2 blind value is a lower bound (Γ_G2 upper estimate); G1 quantities use the exact engine (IS only in broad early
  states, validated; see §2).
* AI vs human question channels differ (exact formal vs 92.5 %-accurate free text); the noisy set Q matches accuracy but
  not expressiveness (formal menu vs free text), and the Q noise is independent per question (repeats help), which may
  differ from systematic partner misunderstandings.
* Second candidate dataset (Entropy Mastermind, OSF q5rct) not built — see DATASETS.md.

## 7. Reproduce
```
cd exp/p3/raw && git clone https://github.com/gabegrand/battleship.git && git -C battleship checkout b98a4ba
cd ../battleship
PY=$REPO/.venv/bin/python   # REPO = repository root
$PY verify_generator.py          # boards = authors' generator (exact prior)
$PY parse_humans.py              # -> data/human_games.jsonl
$PY -c "import analysis_common as A; A.build_s0_table()"   # exact s0 for all 35 length multisets (~2 min)
$PY ref_agents.py                # reference agents + blind completion (~5 min, 14 procs)
$PY human_metrics.py             # -> out/human_*.csv/json/md (~8 min)
$PY validate_posterior.py        # IS vs explicit enumeration (old engine)
$PY validate_exact.py            # exact factored posterior vs explicit enumeration / prior marginals / IS (~10 min)
$PY make_secrets.py              # referee boards H/T/F (deterministic) -> secrets/boards.json
$PY add_sets_nq.py               # append sets N, Q (H/T/F untouched) + noise salt
systemctl --user enable --now mti-p3-battleship ; curl -s 127.0.0.1:8790/health
$PY test_referee_client.py       # writes test_* games (incl. N/Q tests; --nq-only for those)
$PY ref_agents_nq.py --procs 9   # channel-matched references (~1.5 h on a loaded 16-core box; resumable)
$PY analyze_ai.py --refresh-refs # AI + reference + human metrics (excludes test*) -> out/ai_tables.md, ai_summary.json
$PY make_tables_p3.py; $PY fig_p3.py   # paper tables/figure -> papers/p3_human_vs_agent/
$PY ../wordle/same_words.py          # humans (WordleBot) vs agent on the same 40 Wordle answers
$PY ../transcripts/export_audit_bs.py --audit-only   # transcript audit (export needs the private session store)
# second batch
$PY add_set_p.py                 # append set P (persistent noise) + P salt; then test on a separate port:
MTI_P3_BS_PORT=8791 MTI_P3_BS_LOG=<copy of data/ai_games.jsonl> $PY referee.py &  $PY test_set_p.py --log <copy>
$PY bs_human_questions.py; $PY bs_translate.py      # human question table + formal translations (gold check)
$PY bs_human_full.py --part all --eps 0.075; $PY bs_human_full.py --part human --eps 0.15; $PY bs_human_full.py --part qm_tA
$PY bs_analysis.py; $PY bs_report.py                 # -> out/bs_analysis.json, out/bs_analysis.md
$PY ../wordle/wordle_modes.py                           # -> wordle/out/wordle_modes.md (solvers under both priors, ~5 min)
$PY bs_set_p_noise.py; $PY bs_extra.py               # realised P error rates; phase / parallel-shot / F1 analyses
$PY bs_checks.py                 # question-answer residual, shot argmax/EIG ratio, session-variance tipping points -> out/bs_checks.json
$PY ../wordle/wordle_freq_prior.py   # solver under word-frequency priors (data/allowed_wordfreq.csv; ~6 min) -> wordle/out/wordle_freq_prior.json
```

## Files
`DATASETS.md`, `README.md`, `.gitignore`; `battleship/`: `bs_core.py` (geometry, exact prior, IS posterior, EIG, exact
marginals), `bs_exact.py` (exact factored posterior, exact sampler, answer probabilities), `verify_generator.py`,
`parse_humans.py`, `analysis_common.py`, `human_metrics.py`, `ref_agents.py`, `ref_agents_nq.py`, `validate_posterior.py`,
`validate_exact.py`, `make_secrets.py`, `add_sets_nq.py`, `referee.py`, `test_referee_client.py`, `analyze_ai.py`,
`tools/referee_snapshot.py`, `tools/referee_compare.py`; second batch: `add_set_p.py`, `test_set_p.py`, `bs_human_questions.py`,
`bs_translate.py` + `bs_translations_manual.json` (human question → formal program), `bs_human_full.py`, `bs_analysis.py`,
`bs_report.py` (→ `out/bs_analysis.{md,json}`, `out/answers/`), `bs_set_p_noise.py`, `bs_extra.py`, `bs_checks.py`,
`../wordle/wordle_modes.py`, `../wordle/wordle_freq_prior.py`;
`data/human_games.jsonl`, `data/ai_games.jsonl` (referee log); `out/` (all results: `ai_report.md`, `ai_tables.md`,
`ai_summary.json`, `ai_{moves,games,questions}.csv`, `ref_nq_*`, `human_*`, `posterior_validation_exact.json`;
`out/is_engine/` = human outputs from the importance-sampling engine); `secrets/` (answer keys and Q noise salt, published after the study);
`raw/` (third-party downloads, git-ignored: BattleshipQA clone, paper PDFs, OSF Mastermind files).
