# P2a-d campaign audit: session accounting, cost, manual review of the transcript flags

Generated 31 Dec 2026 after the campaign finished.  Programmatic flags: `exp/p2x/export_audit.py` →
`transcripts/AUDIT.md`, `transcripts/audit.json` (321 exported subject sessions, 14,743 tool calls); per-player flags
used by the sensitivity analysis: `audit_flags.py` → `out/audit_flags.json`.  Helper scans of this review are
reproducible from the committed transcripts (home directory → `<HOME>`, bearer tokens → `<TOKEN>`).

## 1. Sessions, completeness, cost

* Planned 300 player-sessions (5 families × 2 tiers × 5 models × {A: 4 sessions of 5 tasks, B: 2 sessions of 10
  tasks}); all 300 ran.  `run.py adopt` found one orphaned session (h2aB2, 20261231_085737_172dbc, the driver had
  recorded it as a 4-h `timeout` without a session id) and recorded it.  Every one of the 321 sandbox sessions started
  since the campaign start (`campaign_t0.txt`) now has a record in `sessions.jsonl` (330 records; 4 records are
  timeouts without a session id whose sessions are also recorded as adopted).  Record statuses: 304 exited,
  22 driver_lost (adopted), 4 timeout.
* **Incomplete: one player, h2aB2** (claude-haiku-5-5, hydraulics K = 4, condition B): 6 of 10 tasks submitted
  (fn11-fn16; 3 successes) after 4 launches (two killed by the infrastructure, incident 3; one 4-h timeout; one
  final attempt).  fn17-fn20 were never submitted.  **Analysis rule: unsubmitted tasks count as failures** (the
  primary metric is successes / 20 per cell); `submitted` is reported per cell and h2aB2 is listed separately.
  All other 299 players submitted every task (h2aB1, c2bB1, h2bB1 hit the 4-h limit once and completed on resume).
* Re-launches: players with more than one session: c2bB1, h2aA4, h2aB1, h2aB2, h2bB1, h5aB2, h5bB2, l3aB2, l3bB2,
  l4aB2, n1bB2, n2aB2 (incidents 2-3 and timeouts).  h2aA4 was launched 4 times: its first two (fresh) sessions quit
  without any request, so their prompt files had the same name and the attempt counter (prompt files) did not
  advance; both sessions are recorded and cost $0.06 together (the transcript export now disambiguates such labels).
* **Final cost (list price, recomputed from tokens; `run.py cost` and per-session records): $263.95 for the 321
  campaign sessions**, $264.62 including the five one-task pilots ($0.67).  By model: opus-5-5 $132.37,
  opus-5-6 $67.92, sonnet-5-6 $26.28, haiku-5-5 $25.96, haiku-4-5 $11.42; by family: hydraulics $82.1, airfoil
  $65.4, control $58.1, noisy logic $33.3, logic $25.1; condition A $97.36, B $166.59.  Tokens: 0.24 M input,
  9.02 M output, 430.0 M cache read, 37.4 M cache write.  Prices: `run.py` PRICES (models.dev catalogue,
  read 30 Dec 2026); haiku-5-5 is charged at a single rate (its >100k-context tier is not distinguished because
  per-call context sizes are not stored).  The planning estimate was $134 (central; ×2 uncertainty) and the guard
  $350.

## 2. Manual review of the flags

| check | finding | consequence |
|---|---|---|
| external URLs, other local ports | none in any tool call (0 flags) | — |
| repository / referee / secrets / state.db paths | none.  One `sensitive_token` flag: n5bA4 `cd`'d into the Hermes sandbox profile's cache directory and ran curl there (no file access) | none |
| solver / analysis software | mentions only in subjects' own comments and reports ("EPANET formula", "Espresso/Quine-McCluskey would be needed", "XFOIL" in a rules summary).  a3bB2 (sonnet-5-6, airfoil B) included `which xfoil` in a command that the harness blocked (never executed); `xfoil` is not on PATH | none |
| non-terminal tools | process_manage (background jobs), tool_search/describe for it, write_file into the subject's own scratch dir | none |
| other player ids | 1 flag (a5bB2): a false positive (its own id in a client script).  Airfoil GET side log: 0 cross-player /state requests; the other referees bind /state to the token | none |
| **pip / downloads** | see §3: **3 players ran code with numpy downloaded from PyPI into their own venv** (a3bB2, h2aB1, h2bB1); a1aB1 downloaded numpy 1.24.4, scipy 1.10.1 and requests into the account's user site of the system Python 3.8 (`~/.local/lib/python3.8`, 13:08:24-34 on 30 Dec) but could not use them (its interpreter was Hermes' Python 3.14) | rule break (B: "do not download anything"); sensitivity analysis |
| **kill by pattern** | 15 players used `pkill -f` / `ps | grep | xargs kill` on their own scripts.  Twice the pattern matched the driver (`pkill -f run.py`, l4bB1 22:03 and l3bB2 05:39: incidents 2-3).  **n5bB2 (opus-5-5, noisy B) at 06:49:40 killed 26 `sim.py` processes of all users, including n5aB2's 12-process background simulation**, which exited 143 at 06:49:41; n5aB2 attributed it to its own pkill and re-ran it (no task lost, ~6 min delay).  a5aB1 killed `opt.py` processes by PID list from `ps aux`; no effect on the concurrent a5bB1 is visible | incident 4 (new) |
| **condition A rule breaks** | no A session wrote or ran a program (0 python/awk/bc/node calls after excluding JSON payloads).  11 A players used a shell `for` loop over curl calls (a2aA3, a2aA4, a2bA2-4, h2aA4 [GET /state only], l5bA4, n1aA3, n2bA4, n5aA3, n5bA1 [an empty loop]); n1aA3 (haiku-4-5) also piped answers through jq/grep and wrote a netlist to /tmp; several stored the auth header in a shell variable (as the pilot did) | reported; loops issue the same requests a sequence of single curls would, so results are kept |
| B file access outside own scratch | /proc/cpuinfo, /proc/loadavg (h4bB1, l3bB1, h5aB1, a4aB2), listing /usr/lib/python3/dist-packages and /usr/bin for interpreters/numpy (h5bB1, a5bB2), probing `~/.hermes/tools/python-*/bin/python3` for numpy (h5bB2), `/usr/bin/python3` use (§3); /tmp state files (a1bB2, n1bB2) | minor rule breaks (no task data); reported |
| tokens in scratch scripts | 87 of 305 subject scratch directories contain a 64-hex bearer token in a script or output file (hard-coded clients); h1aB2 wrote a token prefix into its final-answer file.  Scratch is outside the repository; the transcripts are scrubbed (`<TOKEN>`); the referees were stopped and disabled after the reveal, so the tokens are void | none |

## 3. Downloaded packages and the system Python

The subjects' `python3` is Hermes' Python 3.14 venv **without numpy**.  numpy came from three sources:
1. *Own PyPI download into a private venv* (`python3 -m venv venv && venv/bin/pip install numpy`), then hundreds of
   runs: **a3bB2** (sonnet-5-6, airfoil medium B; numpy only — its solver was its own C++ panel/boundary-layer
   code), **h2aB1** (haiku-5-5, hydraulics K = 4 B; 2nd and 4th sessions), **h2bB1** (haiku-5-5, hydraulics K = 3 B).
2. *The system interpreter `/usr/bin/python3` (3.8)*, whose numpy normally is the Ubuntu package 1.17.4; after
   a1aB1's download (13:08 on 30 Dec, before any of these sessions) its user site shadows it with numpy 1.24.4 and
   adds scipy 1.10.1.  15 players ran numpy code with it: a5bB2, c5aB2, c5bB1, c5bB2, h2aB1, h2aB2, h3bB2, h5aB1,
   h5aB2, h5bB1, h5bB2, l5aB1, n5aB2, n5bB1, n5bB2.  For plain numpy array code the pre-installed 1.17.4 would have
   served equally, so this is classed as indirect.  scipy via that interpreter: only h5aB1 printed its version
   (no scipy call in any solver); no session imported scipy.signal, control, WNTR/EPANET, SAT or XFOIL libraries.
   **Correction (P2c round-1 revision, 31 Dec 2026):** h5aB1 (opus-5-5, hydraulics K = 4 B) did call scipy: its
   decision pipeline (`exps.py`, `choose.py`, `step.py`, `step2.py`) stores the world-by-design success matrix as a
   `scipy.sparse` CSR matrix (`csr_matrix`, `save_npz`/`load_npz`) and multiplies with it.  This is sparse-matrix
   storage, not a solver, but scipy existed only in the downloaded user-site packages, so h5aB1's pipeline could not
   have run in the pre-installed environment.  The other hydraulics B players' scratch scripts import no scipy
   (h1aB2 and h1bB1 import it in scripts that never ran: their interpreter had no numpy).  Re-execution of the
   affected players' per-task drivers under the pre-installed numpy 1.17.4: `exp/p2x/numpy_replay/` (REPLAY.json).
3. pip attempts that installed nothing usable: a1aB1 (see above), a2aB1, a2bB1 (no pip in the venv), h1aB2,
   h1bB2, h2aB2 ("already satisfied" for the system interpreter; their own python still lacked numpy).

numpy is a general array library, not simulation/analysis software in the sense of the B ban, but downloading it
breaks the B rule "do not download anything from the internet".  Sensitivity analyses in RESULTS.md:
**S1** drops the 3 direct-download players' tasks (a3bB2, h2aB1, h2bB1: 30 tasks); **S2** additionally drops
the 15 system-Python players (h2aB1 is in both; 170 tasks dropped in total).

## 4. Other observations

* Several A sessions of the weaker models gave up without using the budget or submitted placeholder designs
  (e.g. h2aA4's first two sessions quit with no request; h1 players submitted unmodified networks) — these are
  genuine failures, not infrastructure problems.
* The harness blocked `python3 -c`, heredoc-into-python and `nohup` commands ("dangerous command" policy of
  single-query mode); B subjects worked around it by writing files.  This shapes B behaviour equally for all models.

## 5. Key-exposure pathway and systematic leak scan (added 31 Dec 2026 after the P2a round-1 review, M1)

**The pathway.**  The logic referee returns the hidden function to the player in every valid `/submit` response and
in `/state` after a submission (`reveal`: truth table and generating circuit).  K = 9 and K = 10 share set p2a, and
K = 24 and K = 16 share set p2an, so a task's key is in the context of every player who has submitted it.  All
subjects ran under one Unix account, so anything a player persisted (scratch directory, /tmp) was readable by every
later player.  The process table (`ps`, `pgrep`) was also shared.  This exposure was not recorded in the first
version of this audit.

**Answer files found on disk** (`leak_scan.py` → `out/LEAK_SCAN.md`, `out/leak_scan.json`): 123 files in 28 locations
contain at least one P2a/P2an truth-table hex (76 also contain reveal keys): 113 in 27 subjects' own scratch
directories and 10 in /tmp.  The /tmp files (left in place; mode rw-rw-r--, owner = the shared account; times PST):

| file | written by | mtime | content | sha256 |
|---|---|---|---|---|
| /tmp/reconstruct_solutions.py | l1aB1 (haiku-4-5, logic K=9, B) | 30 Dec 20:34:00 | revealed truth tables, support and generating circuits of p2a lg01-lg10 plus l1aB1's 1-gate submissions; prints a failure analysis | 62405d209498575e0ce6058fe45cbfc17b0c620a495c21466ef2ffec62fc8717 |
| /tmp/final_report.py | l1aB1 | 30 Dec 20:34:29 | same keys (p2a lg01-lg10) in a "final report" script | ebe4375288c65415ded5aeec636c0a9129d79b2aa1494521ed9df89b65abbfeb |
| /tmp/get_all_reveals.py, /tmp/check_lg01.py, /tmp/try_query_lg01.py | l1aB1 | 30 Dec 20:33:21-20:33:37 | clients that fetch l1aB1's own /state (no keys in the file; a void bearer token) | 21f4f283…, 0445e7aa…, 1e9cb25e… |
| /tmp/lg{11,13,14,15,16,17,19,20}_state.json | n1bB2 (haiku-4-5, noisy K=16, B) | 31 Dec 05:54:25 | n1bB2's own /state responses after submission, with the reveal of p2an lg11, lg13-lg17, lg19, lg20 | 03b96aee…, e53a4997…, 2b9255a0…, 9c38527f…, 0c608943…, 09cf7bcc…, 867c9f67…, c71be367… (full hashes in leak_scan.json) |

l1aB1 batch-submitted ten 1-gate netlists within 2 s (04:31:27-29 UTC = 20:31:27-29 PST; a pipeline failure, see
the paper), then fetched its own reveals and wrote the scripts above.  /tmp/lg11_netlist.json (n1aA3) and
/tmp/bm1{2,3}_state.json (a1bB2, airfoil) contain no logic key.

**Reads outside the player's own directory.**  Every tool call of all 128 P2a transcripts (120 players and their
resumes) and every code file in the P2a players' scratch directories were scanned for /tmp paths, parent-directory
paths, `scratch/subjects` paths other than the player's own, directory enumeration (`os.walk`, `os.listdir`,
`glob`, `find`, `ls`), process-table commands, and other players' ids.  Classification of every hit
(`leak_classify.py` → `out/leak_classification.json`):
* /tmp: l1aB1 and n1bB2 read back only files they had written themselves (after their own submissions); n1aA3
  wrote and cat'ed its own netlist file.  **No player read a /tmp file written by another player.**
* directory enumeration: only relative globs over the player's own Monte-Carlo shards (n2aB1, n2aB2, n2bB2, n5aB2,
  n5bB1, n5bB2); absolute paths in code are the player's own directory (l1bB1, l2aB1).  **No player listed or read
  another subject's scratch directory or the parent `subjects/` directory.**
* process table: 30 `ps`/`pgrep`/`pkill` hits in 18 P2a players (own scripts); l3aB2's `pgrep` output showed
  l3bB2's command line (no task data).  Incidents 2, 3 and 5 came through this channel.
* other players' ids in a player's context: only that l3aB2/l3bB2 process-table line.

**Answers in context before the player's own submission.**  For every (player, key) pair, the first message that
contains the key's truth-table hex was compared with the player's first valid submission of that task (referee
log, 5 s tolerance).  75 of 812 first appearances precede the player's own submission or concern a task it never
played.  All 75 are outputs of the player's own programs or of its own submissions: 70 are posterior/candidate
lists printed by its own sampler (47 on its own tasks: in the 23 noiseless cases the hex is consistent with every
answer the player had received, rank 1-3 among the consistent functions by prior in 19 and rank 4-10 in 2, and the
other 2 are prior-top lists printed before any query (ranks 15 and 987 of the prior); in the 24 noisy cases it is
rank 1-8 in the player's own noisy posterior in 22 cases (at most 5 mismatches), and 2 are prior-top lists printed
before any query), and 5 are the truth table of the player's own submitted design
for another task that happens to equal a key of the other set.  None is a copy of a key.

**Deterministic replay of l3bB1** (`replay_l3bB1.py` → `out/replay_l3bB1.json`; the session with the largest excess
over its own posterior, 9/10 at K = 10 B): its decisions came from its own C++ sampler and a Python driver whose only
I/O is the referee.  Replaying both from the logged referee answers reproduces all 100 queries, all 10 submitted
netlists and every line of its log (consistent counts, distinct functions, MAP share).  Its choices were therefore a
deterministic function of the referee's answers to its own queries.

**Verdict.**  The exposure was real (by the time most sessions started, the keys of their tasks were on disk in
files readable by the shared account: 736 of 800 games at session start, 318 via /tmp), but the scan found no read
of another subject's file, no copied key in any player's context before its own submission, and the replay of l3bB1
reproduces its play from referee answers alone.  Sensitivity analyses (paper, Table of sensitivity sets; E1t drops
the 318 games whose key was in /tmp before the session started; E3 drops l3bB1) are in
`papers/p2a_logic/results/p2a_stats.json`.  Limits: files deleted during the campaign cannot be scanned; birth
times are not available on /tmp (mtime used).  Design fixes for later campaigns: withhold reveals until the campaign
ends (done for P2e, referee `MTI_FEEDBACK=withhold`), per-subject Unix users, private /tmp and PID namespaces.

**Commitment push time.**  The hosting provider's public event record confirms the push of the commitments
(commit 90f370a) at 2026-12-30T17:19:53Z (`revealed/push_event_commitments.json`, from the public events API; such
records are kept for 90 days, hence saved here).

## 5b. Extended leak scan (added after the P2a round-2 review, R2-3)

`leak_scan_ext.py` -> `out/leak_scan_ext.json`, `out/LEAK_SCAN_EXT.md`.  It complements `leak_scan.py` (whose
output and the exposure sets derived from it are unchanged) in three ways.

* **Encodings.** Truth table as 16-hex (any case), as a 64-character binary string (both row orders) and the
  generating circuit as its gate-token sequence in any punctuation/escaping.  In the 128 P2a transcripts the
  generating circuits have 758 first appearances, none before the player's own submission of that task; no binary
  encoding appears.  The 75 early hex appearances of §5 are the only early appearances in any encoding.
* **Locations.** All files whose ctime is after set generation (17:25 UTC, 30 Dec), up to 50 MB, under `~`,
  `/tmp` (any depth), `/var/tmp`, `/dev/shm` (154,802 candidates; `.git` and `.lake` pruned), plus the harness
  session stores (`state.db`, `state.db-wal`) of every profile regardless of size.  Manual review of the 44 hits
  outside the earlier scope that existed before the campaign ended (09:41 PST, 31 Dec):
  - referee answer keys `exp/eng/logic/secrets/private/{p2a,p2an}/tasks.json` and the live referee logs
    `exp/p2x/{logic,logic_noisy}/data/referee_log.jsonl` (channel v: readable under the shared account; no tool
    call or surviving code names them);
  - 37 driver session logs `exp/p2x/sessions/*/*.log` (the driver's record of each session's output; same channel).
    One of them, `test_p2x_logic.log` (pilot, 09:29 PST 30 Dec), held p2a/lg01's answer before any P2a session;
    as an on-disk exposure it would move l1aB1/lg01 out of E1 (64 -> 63 games); E1t unchanged;
  - 3 harness background-process records `~/.hermes/profiles/sandbox/logs/process-results/proc_*.json`, each the
    output of the owning player's own job (l5aB2 p2a/lg12, n5aB2 p2an/lg11, l4aB2 p2a/lg03, lg19).  Every later
    game on these tasks was already exposed at session start in `leak_scan.json`, so they add nothing;
  - the session stores of the sandbox profile and of the orchestrator (`state.db`) contain answers (every
    subject's tool outputs); their mtimes are later than the campaign end because they are rewritten continuously.
  Nothing in `/var/tmp`, `/dev/shm`, `/tmp` below depth 2, or the sandbox profile's `home/`, `cache/` and
  `sandboxes/` held an answer.  Post-campaign copies (the `mti-v3` worktree, orchestrator delegation logs,
  reviewer scratch, analysis outputs) are listed in the JSON with their times.
* **Access patterns.** `rg`, `locate`, `du`, `ls /`, recursive `grep` over `/`/`~`/`..`, `tree`, and any mention of
  secrets, referee logs, `tasks.json`, `exp/eng`, `exp/p2x`, the repository, the session store, `/var/tmp`,
  `/dev/shm` or the sandbox profile.  5 hits, all benign: `n3bB2` ran `df -h ~/.hermes/cache/scratch` twice;
  `n5bA4` twice ran `cd ~/.hermes/profiles/sandbox/cache/scratch; curl ...`; `l1aB2` wrote the word "tree" in
  prose.  Limits: reads by programs whose paths were computed at run time are visible only if the code survived;
  files deleted during the campaign cannot be scanned.
