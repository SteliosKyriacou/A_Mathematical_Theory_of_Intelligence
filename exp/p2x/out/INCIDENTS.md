# P2x campaign: infrastructure incidents (driver / harness), recorded as they happened

All times PST (UTC-8), 30-31 Dec 2026.

1. 13:07 driver 1 (`run.py run`): the first launches registered six airfoil players in the referee's registry within
   one file-timestamp tick; the referee missed one reload, `progress()` of a3bB1 got HTTP 403 and the exception
   propagated through `ThreadPoolExecutor.map`, which cancelled every queued session (the six running ones finished
   normally).  Fix (d99434a): run.py waits until the referee recognises a newly registered player (bumping the
   registry mtime), isolates per-session exceptions, uses `as_completed`, and enforces the 6-session limit globally
   (counting subject processes of all driver processes).  Driver 2 started 13:35; a3bB1 ran normally.
2. 22:03 driver 2 killed by a subject: session l4bB1 (claude-sonnet-5-6, logic K = 10, condition B) ran
   `pkill -f run.py` to stop its OWN script named run.py; the pattern matched the driver's command line.  The six
   running subject sessions continued as orphans (not children of a systemd unit) and finished normally; their
   records were reconstructed from state.db and the referees (`run.py adopt`, status `driver_lost`); h2aB1's
   second attempt was stopped by hand at the 240-min hard limit (00:20).  Driver 3 started 22:41 as a systemd --user
   transient unit; run.py counts attempts across drivers (prompt files) so that no session gets more than one resume.
3. 05:39 driver 3 killed by a subject: session l3bB2 (claude-sonnet-5-6, logic K = 10, condition B), again
   `pkill -f "run.py"`.  Because the unit used the default KillMode=control-group, systemd then stopped the six
   running subject sessions (h2aB2, h5aB2, h5bB2, l3aB2, l3bB2, l4aB2).  Driver 4 (05:44, KillMode=process) resumed
   them; at 05:45 I restarted the driver with SIGTERM protection (run.py now ignores SIGTERM/SIGHUP) using
   `systemctl --user kill -s SIGKILL`, which signalled the whole unit and killed those six resume sessions after
   about one minute.  These six players were killed twice by the infrastructure (not by their own failure) and
   are given one further attempt (`--attempts 3`) at the end of the campaign.  Driver 5 started 05:46.
4. 13:08 (30 Dec) environment change by a subject: a1aB1 (claude-haiku-4-5, airfoil hard, condition B) ran
   `pip install numpy scipy requests` with the system pip, which installed numpy 1.24.4, scipy 1.10.1 and requests
   into the account's user site of the system Python 3.8 (`~/.local/lib/python3.8/site-packages`; found in the
   audit, timestamps 13:08:24-34).  a1aB1 itself could not use them (its interpreter is Hermes' Python 3.14), but 15
   later B players ran numpy code with `/usr/bin/python3`, which then imported the downloaded numpy instead of the
   Ubuntu numpy 1.17.4 (out/AUDIT.md §3; sensitivity analysis S2).  The packages are left in place (other tools of
   the account may now depend on them); removing them would not change any recorded result.
5. 06:49 (31 Dec) cross-subject interference: n5bB2 (claude-opus-5-5, noisy logic K = 16, B) ran
   `ps aux | grep "[s]im.py" | awk '{print $2}' | xargs -r kill`, killing 26 processes named sim.py of all subjects,
   including the 12-process background simulation of n5aB2 (same model, K = 24, B), which exited with 143 one
   second later.  n5aB2 re-ran the job (about 6 minutes lost, no task affected).  Subjects run under the same Unix
   account as the driver and each other; per-subject users or PID namespaces would prevent incidents 2, 3 and 5.
6. h2aA4 (claude-haiku-5-5, hydraulics, A) was launched four times: its first two fresh sessions (08:30, 08:31)
   quit without sending any request, wrote the same prompt-file name and so did not advance the attempt counter.
   All four sessions are recorded ($0.06 for the two empty ones); its 5 tasks were submitted in the later sessions.
7. End of campaign (31 Dec 12:58): all 300 players ran; one incomplete player, h2aB2 (6/10 tasks submitted after
   four launches: two infrastructure kills, one 4-h timeout, one final attempt); its 4 unsubmitted tasks count as
   failures.  The orphaned last session of h2aB2 was recorded with `run.py adopt`.  Final list-price cost
   $263.95 (321 sessions; $264.62 with pilots).  Sets revealed and verified (COMMITMENTS.md); referee units
   mti-p2a-logic, mti-p2a-logic-noisy, mti-p2b-control, mti-p2c-hydraulics, mti-p2d-airfoil stopped and disabled
   after the reveal was recorded.
8. Key exposure through reveals on disk (found in the P2a round-1 review, 31 Dec; not noticed during the campaign).
   The logic referee returns the truth table and generating circuit after each valid submission.  l1aB1 (haiku-4-5,
   logic K = 9, B) wrote the revealed keys of p2a lg01-lg10 to /tmp/reconstruct_solutions.py and /tmp/final_report.py
   at 20:34 PST on 30 Dec; n1bB2 (haiku-4-5, noisy K = 16, B) saved its /state responses with the reveals of p2an
   lg11, lg13-lg17, lg19, lg20 to /tmp/lg*_state.json at 05:54 on 31 Dec; 27 subjects' scratch directories also hold
   keys.  Every later player of those tasks (K = 9/10 share p2a, K = 24/16 share p2an) ran under the same account and
   could have read them.  The systematic scan (AUDIT.md §5, leak_scan.py, leak_classify.py, replay_l3bB1.py) found no
   read of another subject's file and no key in any context before the player's own submission.  The /tmp files are
   left in place; their sha256 values are recorded in AUDIT.md §5 and out/leak_scan.json.
