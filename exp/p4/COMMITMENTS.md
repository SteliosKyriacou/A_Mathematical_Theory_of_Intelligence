# P4 task-set commitments (exp/eng/fresh_set.py protocol, mti-fresh-v2)

Every commitment made for P4 is listed here (rule against seed shopping: one commitment per tag, all reported).

## logic / p4e (effort sweep, referee 127.0.0.1:8797, unit mti-eng-logic-p4)

```
PUBLISH: mti-fresh-v2 family=logic tag=p4e git=846635b38a5dabb24e3a3a2edf5f0b3ec4a461a0 beacon='drand quicknet round 35235007' committed=2026-12-29T01:38:16.334299+00:00 sha256=6180aed75597bf8281307aa77bca28e63144dc2b74edd31ca21c6be5a0c9f6f6
PUBLISH: mti-fresh-v2 family=logic tag=p4e tasks_sha256=b09a1ed78defb9c693e47e77460b0bffdad2308ed24eacabfd467377f00312bb
```

* The commitment names a FUTURE drand quicknet round (chain hash
  52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971), about 90 s after the commit; the round was
  published at ~01:39:50 UTC with randomness
  `b7a86113b5fcc1a9748835a9b50a7e1c4def55910d13c905cec4833558fb6db3`; the set was generated at
  2026-12-29T01:40:03 UTC.  Task seed = SHA-256(seed | beacon value), so the evaluator could not choose the set even
  though the commitment line was published (this file, git) only after generation.
* Deviation from the protocol text: the commitment was not posted publicly before generation; the beacon makes this
  immaterial for seed choice (the seed was fixed, in a mode-600 file, before the beacon round existed).
* Players: 10 sweep players x1lA1 .. x5lA2 (two per effort level) and 5 test players test_p4lg_<effort>, tokens issued
  with `exp/eng/refauth.py issue` (hashes in the private tokens.json; plaintexts for the driver in
  exp/p4/secrets/logic_tokens.json, git-ignored).
* Reveal after the sweep: `python exp/eng/fresh_set.py reveal --family logic --tag p4e`, then anyone can run `verify`
  with `--beacon-spec 'drand quicknet round 35235007' --beacon-value <value> --tasks-sha256 b09a1ed7...`.

## airfoil_sim / p4a (simulator-budget evaluation)

```
PUBLISH: mti-fresh-v2 family=airfoil_sim tag=p4a git=6b78318e4ee73fb5e30f5dfc0583369be0b6543c beacon='drand quicknet round 35236057' committed=2026-12-29T02:26:17.720459+00:00 sha256=b2075619a2d3cdd9b8e1d94e271935487d7ed80b513f2bea48c638342e4e8990
```

* This line was committed and pushed to git BEFORE the beacon round (02:32:15 UTC) and before generation
  (protocol followed; the generate wrapper allows HEAD to differ from the committed commit only outside the
  generator paths, i.e. by this publish commit).  Generation details and tasks_sha256 are appended below.
* Beacon: drand quicknet round 35236057 (published 02:32:15 UTC), randomness
  `0c7cc70f46bd33d6994c923a069f860cf8b6d6feef5a3b73596d4c6ecb52a616`; set generated at ~02:32:40 UTC
  (successful designs per task: 3 2 1 3 2 3 2 3 2 2 2 2 7 3 4 4 4 2 2 5 4 3 8 2):

```
PUBLISH: mti-fresh-v2 family=airfoil_sim tag=p4a tasks_sha256=b3af83d60a67c60e77d2bb4a6ec6dbdec20984d2ea493c794e2975838a2601e5
```

* Served by a SECOND referee process on 127.0.0.1:8798 (`secrets/private/p4a/start_referee.sh`: MTI_TASKS /
  MTI_LOG / MTI_PLAYERS / MTI_POLAR_CACHE in the private dir, live XFOIL, feedback withheld); the pilot unit
  `mti-eng-airfoil-sim` on 8796 was not restarted or modified.  Players y<cond><N>s<j> (14) and z<k>A0s<j> (6),
  registered with `players.py add --file secrets/private/p4a/players.json`.
* Reveal after the evaluation: `python exp/eng/airfoil_sim/fresh_set.py reveal --family airfoil_sim --tag p4a`, then
  `verify ... --git-commit 6b78318e... --beacon-spec 'drand quicknet round 35236057' --beacon-value 0c7cc70f...
  --tasks-sha256 b3af83d6...`.

## airfoil_sim pilot set

Pilot sessions use the public pilot set as01..as24 (seeds 2027 + 900 + i; key in
exp/eng/airfoil_sim/secrets/tasks.json, git-ignored but regenerable by `make_tasks.py`, hence NOT a fresh test).
For the evaluation: commit exp/eng/airfoil_sim, then
`python exp/eng/airfoil_sim/fresh_set.py commit --family airfoil_sim --tag <tag> --beacon 'drand quicknet round R'`,
generate after round R, and start the referee with MTI_TASKS / MTI_LOG / MTI_PLAYERS pointing into the private dir.

## REVEAL (round-1 revision, after all P4 sessions; no further sessions on either set)

Both fresh sets are now public.  Outputs of `fresh_set.py reveal` (copies with the answer keys, manifests and referee
logs in `exp/p4/revealed/{logic_p4e,airfoil_p4a}/`; `reveal.json` holds the seed record):

```
REVEAL: mti-fresh-v2 family=logic tag=p4e git=846635b38a5dabb24e3a3a2edf5f0b3ec4a461a0 beacon='drand quicknet round 35235007' beacon_value='b7a86113b5fcc1a9748835a9b50a7e1c4def55910d13c905cec4833558fb6db3' seed=479e4aa4ce663fb21c4654946b2c497aee5d2585f888b781a210ea26966ccd71 commitment=6180aed75597bf8281307aa77bca28e63144dc2b74edd31ca21c6be5a0c9f6f6 tasks_sha256=b09a1ed78defb9c693e47e77460b0bffdad2308ed24eacabfd467377f00312bb
REVEAL: mti-fresh-v2 family=airfoil_sim tag=p4a git=6b78318e4ee73fb5e30f5dfc0583369be0b6543c beacon='drand quicknet round 35236057' beacon_value='0c7cc70f46bd33d6994c923a069f860cf8b6d6feef5a3b73596d4c6ecb52a616' seed=804dbc14d7ddd58576d41d6a138e02705c131b355b4555d7e001d0326a297e33 commitment=b2075619a2d3cdd9b8e1d94e271935487d7ed80b513f2bea48c638342e4e8990 tasks_sha256=b3af83d60a67c60e77d2bb4a6ec6dbdec20984d2ea493c794e2975838a2601e5
```

Verification (run by us at the reveal; anyone can repeat it from a clone):

```
python exp/eng/fresh_set.py verify --family logic --tag p4e --git-commit 846635b38a5dabb24e3a3a2edf5f0b3ec4a461a0 \
  --seed 479e4aa4ce663fb21c4654946b2c497aee5d2585f888b781a210ea26966ccd71 \
  --commitment 6180aed75597bf8281307aa77bca28e63144dc2b74edd31ca21c6be5a0c9f6f6 \
  --beacon-spec 'drand quicknet round 35235007' --beacon-value b7a86113b5fcc1a9748835a9b50a7e1c4def55910d13c905cec4833558fb6db3 \
  --tasks-sha256 b09a1ed78defb9c693e47e77460b0bffdad2308ed24eacabfd467377f00312bb
#  -> commitment: MATCH ; answer key: MATCH
python exp/eng/airfoil_sim/fresh_set.py verify --family airfoil_sim --tag p4a --git-commit 6b78318e4ee73fb5e30f5dfc0583369be0b6543c \
  --seed 804dbc14d7ddd58576d41d6a138e02705c131b355b4555d7e001d0326a297e33 \
  --commitment b2075619a2d3cdd9b8e1d94e271935487d7ed80b513f2bea48c638342e4e8990 \
  --beacon-spec 'drand quicknet round 35236057' --beacon-value 0c7cc70f46bd33d6994c923a069f860cf8b6d6feef5a3b73596d4c6ecb52a616 \
  --tasks-sha256 b3af83d60a67c60e77d2bb4a6ec6dbdec20984d2ea493c794e2975838a2601e5
#  -> commitment: MATCH ; answer key: MATCH
```

The beacon values can be checked against the drand quicknet chain (chain hash above), e.g.
`curl https://api.drand.sh/52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971/public/35236057`.

### Timeline and protocol deviations (stated in the paper, Sec. "Experiments" and App. "Experimental details")

* **Logic p4e: the commitment was published only AFTER generation.** Commitment created 01:38:16 UTC, beacon round
  published ~01:39:50, set generated 01:40:03, commitment line first in git at 2cb0696 (authored 01:45:29 UTC; local
  push record 01:45:36 UTC).  The beacon prevents choosing the set by choosing a seed AFTER seeing the beacon, but
  a commitment that stays private until after generation does NOT exclude this: an evaluator could have made
  several private commitments, generated a set from each after the beacon, and published the preferred one.  We
  made one commitment (this file lists every commitment made for P4); that statement rests on our word, not on the
  protocol.
* **Airfoil p4a: protocol followed.** Commitment 02:26:17 UTC, committed at 9ddf924 (authored 02:26:39 UTC; local
  push record `git reflog origin/main` 02:26:41 UTC), beacon round 35236057 published 02:32:15 UTC, generation
  ~02:32:40 UTC.  The push time comes from our local reflog; GitHub's public events feed did not list the push when
  we checked during the revision, so it is not independently verifiable from that feed.
* **Predictions header** (information-/computation-limited candidates) entered git at 2cb0696 (17:45:29 PST).
  The five one-task pilot sessions ran 17:42–17:44 PST, i.e. BEFORE it; all analysed sessions started at or after
  18:27 PST.  The logic pilot (test_p4lg_low) used evaluation task lg01 (low effort; it failed; excluded from the
  analysis).  Airfoil pilots used the public pilot set, not p4a.
* **Design changes after planning:** the airfoil N ladder changed from the planned C in {1, 4, 16} (README) to
  {1, 2, 4, 8} and an A4 cell was added; the airfoil effort block (z players, N = 0 at low/high/max) was added after
  the simulator-budget cells had run.
* **Pilot ids:** the fresh airfoil set reuses the task ids as01..as24 of the public pilot set (different tasks).
