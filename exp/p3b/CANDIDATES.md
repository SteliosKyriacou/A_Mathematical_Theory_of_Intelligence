# P3b: candidates for a second human-data game (to replace Wordle)

**Status: NOT PURSUED. Author decision 2026-12-28: no second game; P3 uses Battleship only.**
This file keeps the scouting done up to that point. Nothing was built: no data cleaning, no model, no referee,
no systemd unit, nothing on port 8792. Downloaded samples were deleted. Earlier scouting is in `exp/p3/DATASETS.md`.

Criteria: (1) public game-level human data with full move sequences, sampling that doesn't depend on outcome, and a
permissive licence; (2) a finite hidden world with an exact posterior; (3) experiments the agent chooses, with a
natural budget; (4) the same instances can be served to AI agents; (5) low memorisation risk, or transformed twins
are possible.

| candidate | data checked | (1) data / licence | (2) exact posterior | (3) agent-chosen experiments, budget | (4) same instances | (5) twins | verdict |
|---|---|---|---|---|---|---|---|
| **Coenen, Rehder & Gureckis 2015** causal "chip" interventions (github gureckis/coenen2015-causal-interventions) | cloned; `exp1/data/trials.csv` has every intervention | **MIT**; Exp1–3: 105 + 122 + 293 MTurk participants, all trials | yes (link strength 0.8, no background causes) | yes, but self-terminated (≈1–3 interventions per problem) | yes (27–40 named problems) | node relabelling | meets 1–4, but the world has only **2 hypotheses** (≤ 1 bit), far below Battleship's richness. Best fallback |
| **Bramley et al. 2015/2017** active causal learning (github neilbramley/acl_package, `data/e1_e2_data.rdata`, `e3_data.rdata`) | cloned; the rdata could not be read with pyreadr (R not installed) | **no licence** (DESCRIPTION: "What license is it under?") | yes (all DAGs on 3–4 nodes, known noise) | yes: sequences of interventions with a fixed budget per problem | yes | graph relabelling | strongest on criteria 2–4; fails the licence criterion unless the authors grant one |
| Gureckis & Markant 2009 shape search (github NYUCCL/Battleship) | cloned; 25 participant CSVs (sample index, feedback, true board) | no licence; N = 25 | shape-generator prior not documented | yes (sampling, then painting) | yes | grid symmetries | another Battleship variant, small N, no prior; rejected |
| Entropy Mastermind (Taylor, Hofer & Nelson 2020, OSF q5rct; Schulz et al. 2019) | file already in exp/p3/raw | no licence; 17 participants / 136 games, 8 codes (Schulz: 47 students, data not found) | yes | yes | yes | colour permutation | too small; rejected (as in exp/p3/DATASETS.md) |
| Mastermind eye-tracking (OSF wvzs9 "Cognitive strategies revealed by clustering transition matrices") | file listing only | only derived Rdata files (k-means results, item scores) | – | – | – | – | no raw game logs; rejected |
| Markant & Gureckis 2014 category learning (github dmarkant/data_MarkantGureckis2014) | file tree | no licence | boundary prior continuous / not finite | yes (query stimuli) | partly | – | rejected |
| Jiang & Lucas 2024 blicket detector (OSF vk9yd/n9cx2) | paper and preregistrations | data "will be made available": not found | parametric (sigmoid) functional form | yes (20 interventions) | yes | relabelling | data not public; rejected |
| Minesweeper (mitpuzzles.com, Cheyette et al. CogSci 2026; Chen et al. CogSci 2025) | papers | no public data release | boards are logically solvable (deduction, not search) | – | – | – | rejected |
| Hangman (Mazor et al., OSF 3thry) | registration | copyright, not open | word list | yes | yes | – | word game close to Wordle; rejected |
| Bulls & Cows (Kaggle nurielreuven) | page needs login | unverified | yes | yes | yes | digit permutation | provenance and sampling unknown; rejected |
| 20 Questions / Guess Who (Nelson 2014; Ruggeri; Spot-the-spy 2025) | papers | no public game-level data found | – | – | – | – | rejected |
| Zendo / rule learning (bramleyccslab/discovery) | repo | pilot data only | infinite (PCFG) hypothesis space | yes | – | – | rejected |

**Recommendation at the time of stopping:** no candidate matches BattleshipQA (MIT licence, 126 complete games,
an exact generator prior and a rich world). Ranked: (1) Bramley active causal learning, if the authors grant a
licence; (2) Coenen 2015, which is MIT but only a 2-hypothesis world; (3) everything else fails criterion 1 or 2.
The author has decided to keep P3 Battleship-only.
