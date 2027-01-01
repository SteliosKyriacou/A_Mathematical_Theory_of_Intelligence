# P2a extended key-exposure scan (`leak_scan_ext.py`)

Campaign window (P2a sessions): 12-30 20:29 to 12-31 09:41 PST.

## (1) Answers in a player's context before its own submission, by encoding

| encoding | first appearances | before own submission |
|---|---|---|
| circuit | 758 | 0 |
| hex | 812 | 75 |

Early appearances in a non-hex encoding: 0; of these not already an early hex appearance of the same (player, answer): 0.


## (2) Files containing an answer (any encoding), by location

Candidates: 154802 files changed after set generation (2026-12-30 17:25:00 UTC), up to 50 MB, under ~, /tmp, /var/tmp and /dev/shm.

| location | files | existed before campaign end | hex | binary | circuit |
|---|---|---|---|---|---|
| /tmp (scanned before to depth 2) | 10 | 10 | 10 | 0 | 10 |
| agent session store / logs | 6 | 3 | 6 | 1 | 3 |
| agent state (other) | 4 | 0 | 4 | 0 | 2 |
| campaign driver session logs (repository) | 37 | 37 | 36 | 0 | 3 |
| home (other) | 135 | 0 | 133 | 2 | 127 |
| orchestrator/reviewer scratch | 2 | 0 | 2 | 0 | 0 |
| referee answer keys and logs (live referee log) | 2 | 2 | 2 | 0 | 0 |
| referee answer keys and logs (repository secrets) | 2 | 2 | 2 | 0 | 2 |
| repository (other) | 132 | 0 | 132 | 0 | 127 |
| subject scratch (scanned before) | 113 | 113 | 113 | 0 | 77 |

Files outside the earlier scan scope that existed before the campaign ended (manual review in AUDIT.md §5b): 44

* `~/.hermes/profiles/sandbox/logs/process-results/proc_3dfc27db920d.json` (agent session store / logs; birth -, mtime 12-31 06:23)
* `~/.hermes/profiles/sandbox/logs/process-results/proc_4fde4c6e3b0e.json` (agent session store / logs; birth -, mtime 12-31 06:00)
* `~/.hermes/profiles/sandbox/logs/process-results/proc_ff7c91c7d311.json` (agent session store / logs; birth -, mtime 12-31 09:40)
* `~/repos/mti/exp/eng/logic/secrets/private/p2a/tasks.json` (referee answer keys and logs (repository secrets); birth -, mtime 12-30 09:25)
* `~/repos/mti/exp/eng/logic/secrets/private/p2an/tasks.json` (referee answer keys and logs (repository secrets); birth -, mtime 12-30 09:25)
* `~/repos/mti/exp/p2x/logic/data/referee_log.jsonl` (referee answer keys and logs (live referee log); birth -, mtime 12-31 09:40)
* `~/repos/mti/exp/p2x/logic_noisy/data/referee_log.jsonl` (referee answer keys and logs (live referee log); birth -, mtime 12-31 08:54)
* `~/repos/mti/exp/p2x/sessions/l1aA2/l1aA2.log` (campaign driver session logs (repository); birth -, mtime 12-31 07:39)
* `~/repos/mti/exp/p2x/sessions/l1aB2/l1aB2.log` (campaign driver session logs (repository); birth -, mtime 12-31 03:59)
* `~/repos/mti/exp/p2x/sessions/l1bA1/l1bA1.log` (campaign driver session logs (repository); birth -, mtime 12-31 07:06)
* `~/repos/mti/exp/p2x/sessions/l1bA2/l1bA2.log` (campaign driver session logs (repository); birth -, mtime 12-31 07:39)
* `~/repos/mti/exp/p2x/sessions/l1bB2/l1bB2.log` (campaign driver session logs (repository); birth -, mtime 12-31 04:05)
* `~/repos/mti/exp/p2x/sessions/l2aA2/l2aA2.log` (campaign driver session logs (repository); birth -, mtime 12-31 07:40)
* `~/repos/mti/exp/p2x/sessions/l2aA4/l2aA4.log` (campaign driver session logs (repository); birth -, mtime 12-31 08:39)
* `~/repos/mti/exp/p2x/sessions/l2aB2/l2aB2.log` (campaign driver session logs (repository); birth -, mtime 12-31 04:31)
* `~/repos/mti/exp/p2x/sessions/l2bA4/l2bA4.log` (campaign driver session logs (repository); birth -, mtime 12-31 08:39)
* `~/repos/mti/exp/p2x/sessions/l2bB1/l2bB1.log` (campaign driver session logs (repository); birth -, mtime 12-30 20:53)
* `~/repos/mti/exp/p2x/sessions/l2bB2/l2bB2.log` (campaign driver session logs (repository); birth -, mtime 12-31 04:58)
* `~/repos/mti/exp/p2x/sessions/l3aA1/l3aA1.log` (campaign driver session logs (repository); birth -, mtime 12-31 07:08)
* `~/repos/mti/exp/p2x/sessions/l3aA2/l3aA2.log` (campaign driver session logs (repository); birth -, mtime 12-31 07:41)
* `~/repos/mti/exp/p2x/sessions/l3aA3/l3aA3.log` (campaign driver session logs (repository); birth -, mtime 12-31 08:08)
* `~/repos/mti/exp/p2x/sessions/l3aB2/l3aB2_res3.log` (campaign driver session logs (repository); birth -, mtime 12-31 09:21)
* `~/repos/mti/exp/p2x/sessions/l3bA1/l3bA1.log` (campaign driver session logs (repository); birth -, mtime 12-31 07:09)
* `~/repos/mti/exp/p2x/sessions/l3bA2/l3bA2.log` (campaign driver session logs (repository); birth -, mtime 12-31 07:41)
* `~/repos/mti/exp/p2x/sessions/l3bA3/l3bA3.log` (campaign driver session logs (repository); birth -, mtime 12-31 08:08)
* `~/repos/mti/exp/p2x/sessions/l3bA4/l3bA4.log` (campaign driver session logs (repository); birth -, mtime 12-31 08:39)
* `~/repos/mti/exp/p2x/sessions/l5bB2/l5bB2.log` (campaign driver session logs (repository); birth -, mtime 12-31 05:56)
* `~/repos/mti/exp/p2x/sessions/n1aA1/n1aA1.log` (campaign driver session logs (repository); birth -, mtime 12-31 07:15)
* `~/repos/mti/exp/p2x/sessions/n1aB1/n1aB1.log` (campaign driver session logs (repository); birth -, mtime 12-30 22:49)
* `~/repos/mti/exp/p2x/sessions/n1bA2/n1bA2.log` (campaign driver session logs (repository); birth -, mtime 12-31 07:47)
* `~/repos/mti/exp/p2x/sessions/n1bA3/n1bA3.log` (campaign driver session logs (repository); birth -, mtime 12-31 08:13)
* `~/repos/mti/exp/p2x/sessions/n1bB1/n1bB1.log` (campaign driver session logs (repository); birth -, mtime 12-30 22:45)
* `~/repos/mti/exp/p2x/sessions/n2aB1/n2aB1.log` (campaign driver session logs (repository); birth -, mtime 12-30 23:02)
* `~/repos/mti/exp/p2x/sessions/n2aB2/n2aB2_res2.log` (campaign driver session logs (repository); birth -, mtime 12-31 06:43)
* `~/repos/mti/exp/p2x/sessions/n2bA1/n2bA1.log` (campaign driver session logs (repository); birth -, mtime 12-31 07:18)
* `~/repos/mti/exp/p2x/sessions/n2bA2/n2bA2.log` (campaign driver session logs (repository); birth -, mtime 12-31 07:48)
* `~/repos/mti/exp/p2x/sessions/n2bB2/n2bB2.log` (campaign driver session logs (repository); birth -, mtime 12-31 07:25)
* `~/repos/mti/exp/p2x/sessions/n3aA3/n3aA3.log` (campaign driver session logs (repository); birth -, mtime 12-31 08:17)
* `~/repos/mti/exp/p2x/sessions/n3bA4/n3bA4.log` (campaign driver session logs (repository); birth -, mtime 12-31 08:48)
* `~/repos/mti/exp/p2x/sessions/n4aB1/n4aB1.log` (campaign driver session logs (repository); birth -, mtime 12-30 23:10)
* `~/repos/mti/exp/p2x/sessions/n5aB1/n5aB1.log` (campaign driver session logs (repository); birth -, mtime 12-30 23:28)
* `~/repos/mti/exp/p2x/sessions/n5aB2/n5aB2.log` (campaign driver session logs (repository); birth -, mtime 12-31 07:06)
* `~/repos/mti/exp/p2x/sessions/n5bB1/n5bB1.log` (campaign driver session logs (repository); birth -, mtime 12-31 00:02)
* `~/repos/mti/exp/p2x/sessions/test_p2x_logic/test_p2x_logic.log` (campaign driver session logs (repository); birth -, mtime 12-30 09:29)

Games that these files would add to the exposed-at-start set of leak_scan.py: 1


## (3) Extra access patterns (tool calls and scratch code)

* session_store [tool_call]: 4 hits in n3bB2, n5bA4
* tree [tool_call]: 1 hits in l1aB2
