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
