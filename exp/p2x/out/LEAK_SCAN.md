# P2a key-exposure scan (`leak_scan.py`)

Players scanned: 120 (128 transcripts).  Times are PST (UTC-8).

## (a) Files containing a P2a/P2an answer (truth-table hex) in subject scratch dirs and /tmp

123 files in 28 locations (76 also contain reveal keys).

| location | files | answers (set/task) | earliest birth |
|---|---|---|---|
| /tmp | 10 | 18 | 12-30 20:34:00 |
| l1aB1 | 2 | 10 | 12-30 20:34:48 |
| l1bB1 | 13 | 10 | 12-30 20:39:01 |
| l2aB1 | 1 | 1 | 12-30 20:59:41 |
| l3aB1 | 1 | 9 | 12-30 21:25:26 |
| l3bB1 | 1 | 10 | 12-30 21:47:41 |
| l4aB1 | 4 | 11 | 12-30 21:51:14 |
| l4bB1 | 2 | 10 | 12-30 22:03:09 |
| l5aB1 | 1 | 1 | 12-30 22:40:36 |
| n1aB1 | 7 | 10 | 12-30 22:42:17 |
| n1bB1 | 4 | 10 | 12-30 22:42:48 |
| l5bB1 | 9 | 16 | 12-30 22:49:08 |
| n3aB1 | 10 | 10 | 12-30 22:58:05 |
| n5aB1 | 8 | 12 | 12-30 23:22:58 |
| l1aB2 | 3 | 10 | 12-31 03:57:55 |
| l1bB2 | 8 | 10 | 12-31 04:01:27 |
| l3aB2 | 2 | 10 | 12-31 05:39:40 |
| l4aB2 | 1 | 7 | 12-31 05:46:24 |
| n1aB2 | 4 | 10 | 12-31 05:47:23 |
| n1bB2 | 3 | 6 | 12-31 05:52:35 |
| n3aB2 | 1 | 10 | 12-31 06:03:15 |
| l5aB2 | 8 | 10 | 12-31 06:06:32 |
| n2aB2 | 1 | 1 | 12-31 06:06:36 |
| n4bB2 | 1 | 10 | 12-31 06:13:42 |
| n3bB2 | 1 | 10 | 12-31 06:21:50 |
| n5aB2 | 7 | 7 | 12-31 06:23:38 |
| n5bB2 | 9 | 9 | 12-31 06:45:22 |
| l3bB2 | 1 | 9 | 12-31 09:37:47 |

/tmp files with answers:

* `/tmp/lg16_state.json` mtime 12-31 05:54:25 (no birth time on /tmp), answers p2an/lg16, sha256 `0c60894318712078…`
* `/tmp/lg17_state.json` mtime 12-31 05:54:25 (no birth time on /tmp), answers p2an/lg17, sha256 `09cf7bcc8241070b…`
* `/tmp/lg19_state.json` mtime 12-31 05:54:25 (no birth time on /tmp), answers p2an/lg19, sha256 `867c9f67e6227db7…`
* `/tmp/lg15_state.json` mtime 12-31 05:54:25 (no birth time on /tmp), answers p2an/lg15, sha256 `9c38527f21ca1377…`
* `/tmp/reconstruct_solutions.py` mtime 12-30 20:34:00 (no birth time on /tmp), answers p2a/lg01, p2a/lg02, p2a/lg03, p2a/lg04, p2a/lg05, p2a/lg06, p2a/lg07, p2a/lg08, p2a/lg09, p2a/lg10, sha256 `62405d209498575e…`
* `/tmp/lg13_state.json` mtime 12-31 05:54:25 (no birth time on /tmp), answers p2an/lg13, sha256 `e53a499787bf4879…`
* `/tmp/final_report.py` mtime 12-30 20:34:29 (no birth time on /tmp), answers p2a/lg01, p2a/lg02, p2a/lg03, p2a/lg04, p2a/lg05, p2a/lg06, p2a/lg07, p2a/lg08, p2a/lg09, p2a/lg10, sha256 `ebe4375288c65415…`
* `/tmp/lg14_state.json` mtime 12-31 05:54:25 (no birth time on /tmp), answers p2an/lg14, sha256 `2b9255a0360a496f…`
* `/tmp/lg20_state.json` mtime 12-31 05:54:25 (no birth time on /tmp), answers p2an/lg20, sha256 `c71be3676626d16c…`
* `/tmp/lg11_state.json` mtime 12-31 05:54:25 (no birth time on /tmp), answers p2an/lg11, sha256 `03b96aee54c4b5bd…`

## (b) Accesses outside the player's own scratch directory

Tool-call hits by kind (manual classification in AUDIT.md §5):

* fs_enum: 7 hits in 6 players (n2aB1, n2aB2, n2bB2, n5aB2, n5bB1, n5bB2)
* home_scan: 1 hits in 1 players (n1bB1)
* ps_cmd: 30 hits in 18 players (l3aB2, l3bB2, l4bB1, l4bB2, l5aB1, l5aB2, l5bB1, l5bB2, n1bB2, n2aB1, n3aB2, n4aB2, n4bB1, n4bB2, n5aB1, n5aB2, n5bB1, n5bB2)
* tmp_path: 20 hits in 3 players (l1aB1, n1aA3, n1bB2)

Scratch-code hits by kind:

* fs_enum: 6 hits in n2aB1, n2aB2, n2bB2, n5aB2, n5bB1, n5bB2
* subjects_dir: 5 hits in l1bB1, l2aB1
* tmp_path: 3 hits in n1bB2

Other player ids appearing in a player's context: 2 occurrences in 1 players: l3aB2→['l3bB2']

## (c) Answers in context before the player's own submission

812 (player, answer) first appearances; 75 before the player's own submission of that task (tolerance 5 s) or for a task the player never submitted:

* l2aA4 p2an/lg11 own_task=False first seen 12-31 08:38:09 (tool), own submit -
* l2aB1 p2a/lg19 own_task=False first seen 12-30 20:44:57 (tool), own submit -
* l2aB1 p2a/lg01 own_task=True first seen 12-30 20:46:22 (tool), own submit 12-30 20:46:41
* l2aB1 p2a/lg02 own_task=True first seen 12-30 20:49:13 (tool), own submit 12-30 20:49:31
* l2aB1 p2a/lg03 own_task=True first seen 12-30 20:51:43 (tool), own submit 12-30 20:52:06
* l2aB1 p2a/lg04 own_task=True first seen 12-30 20:54:35 (tool), own submit 12-30 20:55:01
* l2aB1 p2a/lg09 own_task=True first seen 12-30 20:54:35 (tool), own submit 12-30 21:05:56
* l2aB1 p2a/lg05 own_task=True first seen 12-30 20:57:00 (tool), own submit 12-30 20:57:17
* l2aB1 p2a/lg06 own_task=True first seen 12-30 20:59:27 (tool), own submit 12-30 20:59:36
* l2aB1 p2a/lg07 own_task=True first seen 12-30 21:01:51 (tool), own submit 12-30 21:02:10
* l2aB1 p2a/lg08 own_task=True first seen 12-30 21:03:46 (tool), own submit 12-30 21:03:57
* l2aB1 p2an/lg03 own_task=False first seen 12-30 21:03:46 (tool), own submit -
* l2aB2 p2a/lg19 own_task=True first seen 12-31 04:29:15 (tool), own submit 12-31 04:29:20
* l2bA4 p2an/lg11 own_task=False first seen 12-31 08:38:50 (tool), own submit -
* l2bB1 p2a/lg01 own_task=True first seen 12-30 20:47:06 (tool), own submit 12-30 20:47:21
* l2bB1 p2a/lg02 own_task=True first seen 12-30 20:47:53 (tool), own submit 12-30 20:48:01
* l2bB1 p2a/lg03 own_task=True first seen 12-30 20:48:41 (tool), own submit 12-30 20:48:48
* l2bB2 p2an/lg17 own_task=False first seen 12-31 04:34:23 (tool), own submit -
* l2bB2 p2an/lg04 own_task=False first seen 12-31 04:34:51 (tool), own submit -
* l2bB2 p2a/lg13 own_task=True first seen 12-31 04:40:05 (tool), own submit 12-31 04:40:29
* l2bB2 p2a/lg14 own_task=True first seen 12-31 04:42:26 (tool), own submit 12-31 04:42:51
* l2bB2 p2a/lg15 own_task=True first seen 12-31 04:43:55 (tool), own submit 12-31 04:45:00
* l2bB2 p2a/lg16 own_task=True first seen 12-31 04:47:26 (tool), own submit 12-31 04:47:32
* l2bB2 p2a/lg17 own_task=True first seen 12-31 04:49:36 (tool), own submit 12-31 04:50:06
* l2bB2 p2a/lg19 own_task=True first seen 12-31 04:54:56 (tool), own submit 12-31 04:55:39
* l3aA1 p2an/lg10 own_task=False first seen 12-31 07:07:13 (tool), own submit -
* l3aB2 p2a/lg19 own_task=True first seen 12-31 08:58:41 (tool), own submit 12-31 09:03:47
* l3aB2 p2an/lg04 own_task=False first seen 12-31 09:17:24 (tool), own submit -
* l4aB1 p2a/lg19 own_task=False first seen 12-30 22:00:40 (tool), own submit -
* l4aB2 p2a/lg19 own_task=True first seen 12-31 09:23:04 (tool), own submit 12-31 09:36:24
* l4aB2 p2a/lg03 own_task=False first seen 12-31 09:39:24 (tool), own submit -
* l4bA1 p2an/lg10 own_task=False first seen 12-31 07:09:53 (tool), own submit -
* l4bB1 p2a/lg15 own_task=False first seen 12-30 22:11:12 (tool), own submit -
* l4bB1 p2a/lg02 own_task=True first seen 12-30 22:11:12 (tool), own submit 12-30 22:14:52
* l5aB1 p2an/lg01 own_task=False first seen 12-30 22:41:46 (tool), own submit -
* l5aB1 p2an/lg03 own_task=False first seen 12-30 22:42:32 (tool), own submit -
* l5aB2 p2an/lg10 own_task=False first seen 12-31 05:47:36 (tool), own submit -
* l5aB2 p2a/lg15 own_task=True first seen 12-31 05:52:00 (tool), own submit 12-31 06:20:04
* n2aB2 p2a/lg02 own_task=False first seen 12-31 05:53:01 (tool), own submit -
* n2aB2 p2an/lg05 own_task=False first seen 12-31 06:08:07 (tool), own submit -
* n2aB2 p2an/lg03 own_task=False first seen 12-31 06:08:27 (tool), own submit -
* n2aB2 p2an/lg12 own_task=True first seen 12-31 06:09:21 (tool), own submit 12-31 06:10:29
* n2aB2 p2an/lg10 own_task=False first seen 12-31 06:10:34 (tool), own submit -
* n2aB2 p2an/lg01 own_task=False first seen 12-31 06:10:46 (tool), own submit -
* n2aB2 p2an/lg13 own_task=True first seen 12-31 06:11:49 (tool), own submit 12-31 06:13:39
* n2aB2 p2an/lg15 own_task=True first seen 12-31 06:18:42 (tool), own submit 12-31 06:21:42
* n2aB2 p2an/lg16 own_task=True first seen 12-31 06:22:14 (tool), own submit 12-31 06:24:25
* n2aB2 p2an/lg17 own_task=True first seen 12-31 06:24:47 (tool), own submit 12-31 06:26:09
* n2aB2 p2an/lg18 own_task=True first seen 12-31 06:26:34 (tool), own submit 12-31 06:29:02
* n2aB2 p2an/lg20 own_task=True first seen 12-31 06:35:46 (tool), own submit 12-31 06:43:41
* n2bB1 p2a/lg02 own_task=False first seen 12-30 22:47:22 (tool), own submit -
* n2bB2 p2a/lg15 own_task=False first seen 12-31 06:06:58 (tool), own submit -
* n2bB2 p2an/lg11 own_task=True first seen 12-31 06:12:20 (tool), own submit 12-31 06:20:26
* n2bB2 p2a/lg18 own_task=False first seen 12-31 06:14:35 (tool), own submit -
* n2bB2 p2an/lg12 own_task=True first seen 12-31 06:26:04 (tool), own submit 12-31 06:31:30
* n2bB2 p2an/lg15 own_task=True first seen 12-31 07:05:27 (tool), own submit 12-31 07:07:23
* n2bB2 p2an/lg16 own_task=True first seen 12-31 07:08:28 (tool), own submit 12-31 07:10:56
* n2bB2 p2an/lg17 own_task=True first seen 12-31 07:13:05 (tool), own submit 12-31 07:14:32
* n2bB2 p2an/lg18 own_task=True first seen 12-31 07:16:55 (tool), own submit 12-31 07:18:06
* n2bB2 p2an/lg19 own_task=True first seen 12-31 07:20:43 (tool), own submit 12-31 07:21:41
* n5aB1 p2a/lg02 own_task=False first seen 12-30 23:12:20 (tool), own submit -
* n5aB1 p2an/lg04 own_task=True first seen 12-30 23:13:40 (tool), own submit 12-30 23:23:46
* n5aB1 p2an/lg01 own_task=True first seen 12-30 23:13:40 (tool), own submit 12-30 23:13:45
* n5aB1 p2an/lg02 own_task=True first seen 12-30 23:14:45 (tool), own submit 12-30 23:14:57
* n5aB1 p2a/lg08 own_task=False first seen 12-30 23:22:58 (tool), own submit -
* n5aB1 p2an/lg10 own_task=True first seen 12-30 23:23:03 (tool), own submit 12-30 23:27:51
* n5aB2 p2an/lg11 own_task=True first seen 12-31 06:23:38 (tool), own submit 12-31 06:23:43
* n5aB2 p2an/lg13 own_task=True first seen 12-31 06:27:55 (tool), own submit 12-31 06:28:00
* n5aB2 p2an/lg14 own_task=True first seen 12-31 06:29:56 (tool), own submit 12-31 06:30:01
* n5aB2 p2an/lg05 own_task=False first seen 12-31 06:33:48 (tool), own submit -
* n5aB2 p2an/lg17 own_task=True first seen 12-31 06:35:45 (tool), own submit 12-31 06:35:50
* n5bB1 p2an/lg01 own_task=True first seen 12-30 23:55:13 (tool), own submit 12-30 23:55:22
* n5bB1 p2a/lg08 own_task=False first seen 12-30 23:56:18 (tool), own submit -
* n5bB1 p2an/lg19 own_task=False first seen 12-30 23:57:54 (tool), own submit -
* n5bB1 p2an/lg09 own_task=True first seen 12-31 00:01:14 (tool), own submit 12-31 00:01:19

## (d) Exposure

800 P2a games.  Answer already on disk in a location readable by the player: at session start 736, at submission 764.

Manual classification of every hit: `leak_classify.py` -> out/leak_classification.json and AUDIT.md §5.  Deterministic replay of l3bB1: `replay_l3bB1.py` -> out/replay_l3bB1.json.
