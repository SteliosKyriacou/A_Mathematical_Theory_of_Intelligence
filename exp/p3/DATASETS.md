# Paper 3 — second human dataset: scouting and decision

Requirement: a hidden-world information-to-control task with (approximately) clean human data — complete
trajectories, no outcome-dependent reporting/selection — where the board/instance-generating prior is known
(so s0, posteriors and Bayes references are computable) and AI agents can play the SAME instances.

## Decision

**Primary: BattleshipQA (Grand, Pepe, Tenenbaum & Andreas, ICLR 2026, arXiv:2510.20886).** Built in `battleship/`.
**Not built (documented as possible small appendix): Entropy-Mastermind help-seeking data (OSF q5rct).**
Rejected: mitpuzzles.com process data, Rothe/Gureckis Battleship question data, H-ARC.

## Candidates

| dataset | what | size | access / licence | complete trajectories? | outcome-dependent selection? | prior known? | same instances for AI? | verdict |
|---|---|---|---|---|---|---|---|---|
| **BattleshipQA** (Grand et al. 2025) | Collaborative Battleship on 8x8 boards, 4 ships (lengths 2–5); Captain shoots / asks yes-no NL questions, Spotter (human, sees board) answers | 126 games = 21 pairs x 6 boards; 42 Prolific participants; 3,470 shots, 1,033 questions; 18 boards x 7 replications | github.com/gabegrand/battleship, **MIT licence** (code + data, `data/battleship-qa.csv`, boards in `experiments/collaborative/contexts/`). IRB-approved, informed consent, Prolific IDs not in the CSV | **yes** — every shot/question/answer of every game, with the revealed board after each shot; we replay all 126 games with 0 mismatches | **no** — all 126 scheduled games of an equal-replication block design (each board exactly 7 times) are released; we verified every pair's 6 boards equal one row of the authors' design matrix (21/21). Wins and losses both present (89 won / 37 lost) | **yes, exactly**: boards are the first 18 draws (seed 456) of the authors' `FastSampler`; we reproduce all 18 with their code and with our re-implementation (`verify_generator.py`) → exact generator prior | **yes**: referee serves the same 18 boards (+ symmetry-transformed copies + fresh generator boards) | **CHOSEN** |
| Rothe, Lake & Gureckis 2017/2018; Gureckis & Markant 2009/2012 (github anselmrothe/question_dataset) | Battleship *snapshots*: 605 free questions on 18 partially revealed 6x6 boards (Rothe); earlier Gureckis/Markant active-search studies | 605 questions / 40 participants (Rothe) | GitHub, licence not stated (Rothe); Gureckis/Markant raw trajectories not found publicly | no — one or two-turn snapshots, no full games | n/a | partly | could serve the snapshot contexts, but no game-level s/Γ | rejected (no trajectories) |
| mitpuzzles.com (Cheyette et al., CogSci 2026, "Self-directed gameplay reveals common and divergent patterns in human problem-solving") | Minesweeper, Sudoku, Nonograms, … with mouse tracking | 85,919 games / 2,258 users | paper CC-BY 4.0; **no public data release found** (no OSF/GitHub link in abstract/page; site is a live collection platform). Not scraped. | (yes, internally) | self-selected volunteers, unknown filtering | Minesweeper yes; Sudoku/Nonogram are deduction puzzles with a unique solution (no hidden world once clues shown) | no instance access | rejected (data not public) |
| Entropy Mastermind help-seeking (Taylor, Hofer & Nelson 2020, Frontiers in Education; OSF q5rct) | Lab Mastermind: 4 positions x 6 colours (1,296 codes) and 6 x 4 (4,096); feedback black/white pegs; up to 18 guesses; "Help" condition lets the experimenter reveal one item on request | 17 participants, 136 games (68 "Norm", 68 "Help"), 2–4 fixed codes per condition, all queries recorded (`helpSeekingDataArchive.txt`, 15.6 kB) | OSF public, **no licence stated** (default copyright; use with citation, redistribute only derived statistics) | yes (full query sequences) | no (all games recorded) but non-randomised condition order, experimenter present, help condition = out-of-channel information | yes (uniform over codes) | yes (codes are in the file) | usable but weak: tiny N, only 8 distinct secrets, help confound; Mastermind already covered by referee-2 set M. Possible small appendix |
| H-ARC (LeGris et al. 2024) | ARC tasks, human action traces | 1,729 participants | open | yes | no | **no computable s0** (induction over programs, no generating prior) | yes | rejected (no prior → no s0, Γ*) |

## Why BattleshipQA fits the framework

* **World** θ = placement of 4 coloured ships; **prior** = the exact generator (sequential uniform placement over
  free spans, order green, red, purple, orange); 352 spans; π_L = prior conditioned on the length multiset L
  that the ship tracker displays from the start (35 possible multisets; π(L) exact, sums to 1).
* **Experience channel** per shot: outcome ∈ {water, colour c hit, colour c hit & sunk} → |O| ≤ 9
  (log2 9 = 3.17 bits/shot); human questions are yes/no (≤ 1 bit each, 15 max, answered by a human with
  92.5 % gold accuracy); referee questions are formal yes/no (exact).
* **Goals**: G1 = hit with the current shot (s = hits/shots; s0 = max_x π_L(x) exact, 0.15–0.37);
  G2 = all ships sunk within 40 moves (s0 = blind completion value, lower-bounded by search).
* **Bayes references** are exactly computable (posterior by exact enumeration or importance sampling with
  the exact prior weights).
* **Caveats** (also in README): two-person collaboration (Captain + human Spotter; Spotter answers can be wrong);
  monetary incentive (+$0.20 per hit, −$0.10 per miss) — consistent with G1; 40-move budget counts
  timed-out moves; boards are public on GitHub (hence referee sets T and F).
