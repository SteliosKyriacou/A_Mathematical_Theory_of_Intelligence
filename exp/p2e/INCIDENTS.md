# P2e incidents and notes

## 2027-01-01 — post-submit grade leakage under `MTI_FEEDBACK=withhold` (fixed before any evaluation session)

**What happened.** In the V3 pilot of the HF full task (pilot instance 8817, public pilot tasks hf01–hf20, test
player `test_v3_hf_full_K1_images_B`, opus-5-5 low), the player reported a graded result after `/submit` although the
referee ran with `MTI_FEEDBACK=withhold`.  Cause: in `exp/eng/airfoil_field/referee.py`, `withhold` only removed the
per-criterion *values* (`detail`) and the world; the `/submit` response and `GET /state` still returned `success`
and pass/fail per criterion (`checks`), and the rules said so.  The intended meaning of *withhold* (PREREG of Paper A,
P2e PLAN) is stricter: **nothing about correctness or the true world is returned to the subject until the session
ends.**  Within a multi-task session the grade of task i is feedback that can be used on tasks i+1.. (same family,
same solver, same spec distribution), i.e. a cross-task learning channel.

**Scope.** Only pilot sessions with test players on public pilot tasks (no evaluation set p2e2 task was ever played
by an AI subject; 8806 has served only scripted test players).  No evaluation data are affected.

**Fix** (`referee.py`).  `MTI_FEEDBACK` now has three values: `withhold` (default): `/submit` and `/state` return only
`{"recorded": true, "design", "experiments_used"}` (plus `belief_requested` in `after_submit_half` mode), the rules
state that nothing about success, the criteria or the hidden conditions is returned during the session; `checks`:
the old behaviour (success + pass/fail, no values); `full`: also the values.  The grade is still written to the private
JSONL log (scoring unchanged).  The post-submit `/belief` response never contained a score.

**Test.** `exp/eng/airfoil_field/test_withhold.py` starts a private referee (port 8818, temporary log/registry) in
both belief modes and checks that no response (submit, state, post-submit belief) contains `success`, `checks`,
`detail`, `world`, `truth` or a score, that the rules promise no grade, and that the grade is in the private log:
13/13 PASS.  `test_client.py` now checks the withhold behaviour when `/health` reports `feedback: withhold`.

**Deployment.** The pilot instance `mti-v3-hf-pilot` (8817) was restarted with the fix.  The evaluation instance
`mti-eng-airfoil-field` (8806) is **not** restarted now; it picks up the fix when it is restarted at the HF launch
together with `MTI_BELIEF=after_submit_half` (V3: `deploy/systemd/mti-eng-airfoil-field.service.d/belief.conf`,
`V3/exp/launch_hf.sh`, which checks `/health` for `feedback: withhold`, `belief_mode: after_submit_half`, the p2e2
`tasks_sha256` and the new `rules_sha256`).  The rules text (and hence `rules_sha256`) changes with the fix; no
evaluation session has been served with the old text.

**Audit of the other referees used by Paper A (V3).** V3 probe referee (`V3/exp/referee/server.py`, families
bs/lg/lgn/hy/af/ct/hf): `/submit` returns `{"accepted", "item"}` only, `/state` returns the player's own requests and
answers (observations the probe grants), never scores; the AF simulator endpoint returns values for a world the
agent chooses (a simulator, not the true world).  V3 Battleship full games (`fam/bs.py`, probe `full`): shot
outcomes and question answers are observations; the board is never revealed (unlike the P3 referee, which revealed
it at game end).  V3 driver prompts no longer ask the subject to report "the result" of a task.
