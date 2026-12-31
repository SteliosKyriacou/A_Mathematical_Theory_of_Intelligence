# P2a-c task-set commitments (exp/p2x/fresh.py = exp/eng/fresh_set.py protocol mti-fresh-v2)

Every commitment made for P2a (logic), P2b (control) and P2c (hydraulics) is listed here (one commitment per tag,
all reported).  All four name the same FUTURE drand quicknet round (chain hash
52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971), about 300 s after the commitments were made;
this file is committed and pushed BEFORE that round, and the sets are generated only after it.

```
PUBLISH: mti-fresh-v2 family=logic tag=p2a git=8be46663b6cad8071c14c46c6cf096b9d4e45469 beacon='drand quicknet round 35282704' committed=2026-12-30T17:19:37.366172+00:00 sha256=b51b6231bcb7fca25de85154e96324f969e3df3b1c639b2d9e0baebaefddb5cd
PUBLISH: mti-fresh-v2 family=logic tag=p2an git=8be46663b6cad8071c14c46c6cf096b9d4e45469 beacon='drand quicknet round 35282704' committed=2026-12-30T17:19:37.404168+00:00 sha256=2b52abef1eba31e63f7e639fbb2a89607207a26972029336354ed31733ef9c8a
PUBLISH: mti-fresh-v2 family=control tag=p2b git=8be46663b6cad8071c14c46c6cf096b9d4e45469 beacon='drand quicknet round 35282704' committed=2026-12-30T17:19:37.442038+00:00 sha256=25a9bec05f17c64b2a0d0e76122a338398a4e4e21d55c0b1678f2807242c0fce
PUBLISH: mti-fresh-v2 family=fluids tag=p2c git=8be46663b6cad8071c14c46c6cf096b9d4e45469 beacon='drand quicknet round 35282704' committed=2026-12-30T17:19:37.479476+00:00 sha256=f4159042da2e09fae91c6d5e8f1efa626bcc3666cf13ec6cbf0e6c4d32062e94
```

| tag | family | tiers served (per-player token budgets) | referee |
|---|---|---|---|
| p2a | logic | K = 9 (binding ceiling), K = 10 | 127.0.0.1:8801, unit mti-p2a-logic |
| p2an | logic, noisy eps = 0.1 | K = 24, K = 16 | 127.0.0.1:8802, unit mti-p2a-logic-noisy |
| p2b | control | K = 3, K = 2 | 127.0.0.1:8803, unit mti-p2b-control |
| p2c | hydraulics | K = 4, K = 3 | 127.0.0.1:8804, unit mti-p2c-hydraulics |

Generation records (beacon value, tasks_sha256) are appended below after the beacon round.

## Generation (after the beacon)

* Commitments made 17:19:37 UTC; this file committed as 90f370a and pushed at 17:19:53 UTC (local push record);
  drand quicknet round 35282704 published ~17:24:39 UTC with randomness
  `f4293e62239f1f01af2324dd22f14330bf5b872615fba1c30f0b4de9840aa64a`; sets generated 17:25:24-17:25:52 UTC with
  `exp/p2x/fresh.py generate` (HEAD 90f370a differs from the committed 8be4666 only outside the generator paths).
* Answer-key hashes (also reported by each referee's `/health` as `tasks_sha256`):

```
PUBLISH: mti-fresh-v2 family=logic tag=p2a tasks_sha256=71692e5592807492c0aa3e5776dbe5bf6306aaf21f68103ab4df0bfc390efc04
PUBLISH: mti-fresh-v2 family=logic tag=p2an tasks_sha256=44326aae1959f1e67e0f1775531e195ce235964c9c1cfba1ce4a008648b0b37e
PUBLISH: mti-fresh-v2 family=control tag=p2b tasks_sha256=b52f5aa8f0e0174992ff3e2cdac0b43d34e00a18cd80efd162a76001a33d2258
PUBLISH: mti-fresh-v2 family=fluids tag=p2c tasks_sha256=c454be17202b2f1e7d91aed340efde4198e8ecdb51a8130cac207af3b2ddbce0
```

* Pilot sessions (players test_p2x_*, one task each, excluded from analysis) use task 01 of each set.
* Reveal after the evaluation: `python exp/p2x/fresh.py reveal --family F --tag T`; anyone can then run
  `python exp/p2x/fresh.py verify --family F --tag T --git-commit 8be46663b6cad8071c14c46c6cf096b9d4e45469 --seed S
  --commitment C --beacon-spec 'drand quicknet round 35282704' --beacon-value f4293e62... --tasks-sha256 H`.
  The noisy referee's noise key (private `noise.env`) is revealed with the seed so that noisy answers can be replayed.

## P2d (Bézier airfoil, `exp/eng/airfoil_bez/fresh_set.py`, protocol mti-fresh-v2)

One commitment, tag p2d (both tiers: bh01-bh20 hard K = 1, bm01-bm20 medium K = 2), naming a FUTURE drand quicknet
round (same chain); this section is committed and pushed BEFORE that round and the set is generated only after it.

```
PUBLISH: mti-fresh-v2 family=airfoil_bez tag=p2d git=b449d271163eb9f37539bb94e6388d5a820d6feb beacon='drand quicknet round 35287126' committed=2026-12-30T21:00:15.625911+00:00 sha256=013ad417122bf763a691e53ebd436cdb782534b8f5286d932c0346a305c3214f
```

Referee: 127.0.0.1:8805, unit mti-p2d-airfoil (the pilot unit mti-eng-airfoil-bez on 8800 is left untouched).

Generation (after the beacon): commitment made 21:00:15 UTC, this section committed as 966fb4e and pushed at
21:00:23 UTC (latest drand round then 35287019); round 35287126 published ~21:05:45 UTC with randomness
`09ddd6439a33dc88a3bf61797a563c86a400b607904513fd4fac779d366fbf09`; set generated 21:06 UTC with
`exp/eng/airfoil_bez/fresh_set.py generate` (HEAD 966fb4e differs from the committed b449d27 only outside the
generator paths).  Answer-key hash (also reported by the referee's `/health` as `tasks_sha256`):

```
PUBLISH: mti-fresh-v2 family=airfoil_bez tag=p2d tasks_sha256=d4328b8387c2bc954c05ae1e0f55fa219eb7b8e6f037c5fdc9555b67d919b894
```

Pilot (player test_p2x_airfoil, excluded from analysis) uses task bh01.

## Reveal (after the evaluation; 31 Dec 2026)

All 300 planned sessions had finished (driver units stopped) when the five sets were revealed with
`exp/p2x/fresh.py reveal` (p2a, p2an, p2b, p2c) and `exp/eng/airfoil_bez/fresh_set.py reveal` (p2d).  Each reveal was
checked with `verify --tasks-sha256` (commitment recomputed; answer key regenerated in a git worktree at the
committed generator commit and hashed): **all five MATCH** (commitment and answer key; log `revealed/VERIFY.log`,
script `revealed/verify_all.sh`).

```
REVEAL: mti-fresh-v2 family=logic tag=p2a git=8be46663b6cad8071c14c46c6cf096b9d4e45469 beacon='drand quicknet round 35282704' beacon_value='f4293e62239f1f01af2324dd22f14330bf5b872615fba1c30f0b4de9840aa64a' seed=870c126adfcb703194e86ee0b70f3ae81d042d5aedd50a95968b213e2c21ab4b commitment=b51b6231bcb7fca25de85154e96324f969e3df3b1c639b2d9e0baebaefddb5cd tasks_sha256=71692e5592807492c0aa3e5776dbe5bf6306aaf21f68103ab4df0bfc390efc04
REVEAL: mti-fresh-v2 family=logic tag=p2an git=8be46663b6cad8071c14c46c6cf096b9d4e45469 beacon='drand quicknet round 35282704' beacon_value='f4293e62239f1f01af2324dd22f14330bf5b872615fba1c30f0b4de9840aa64a' seed=7797d87f656d3fb1a031841bd4e4edc8ae443680b9cc0be5df532ebfb192faa8 commitment=2b52abef1eba31e63f7e639fbb2a89607207a26972029336354ed31733ef9c8a tasks_sha256=44326aae1959f1e67e0f1775531e195ce235964c9c1cfba1ce4a008648b0b37e
REVEAL: mti-fresh-v2 family=control tag=p2b git=8be46663b6cad8071c14c46c6cf096b9d4e45469 beacon='drand quicknet round 35282704' beacon_value='f4293e62239f1f01af2324dd22f14330bf5b872615fba1c30f0b4de9840aa64a' seed=9460bac3f42c732124b6bf90cb8b40bcfdbcc5e96497973376c7c89d80692816 commitment=25a9bec05f17c64b2a0d0e76122a338398a4e4e21d55c0b1678f2807242c0fce tasks_sha256=b52f5aa8f0e0174992ff3e2cdac0b43d34e00a18cd80efd162a76001a33d2258
REVEAL: mti-fresh-v2 family=fluids tag=p2c git=8be46663b6cad8071c14c46c6cf096b9d4e45469 beacon='drand quicknet round 35282704' beacon_value='f4293e62239f1f01af2324dd22f14330bf5b872615fba1c30f0b4de9840aa64a' seed=f823e3e979f0b9f805f1b0c5798a01a034139a52337915f3cde4f780c5cf282a commitment=f4159042da2e09fae91c6d5e8f1efa626bcc3666cf13ec6cbf0e6c4d32062e94 tasks_sha256=c454be17202b2f1e7d91aed340efde4198e8ecdb51a8130cac207af3b2ddbce0
REVEAL: mti-fresh-v2 family=airfoil_bez tag=p2d git=b449d271163eb9f37539bb94e6388d5a820d6feb beacon='drand quicknet round 35287126' beacon_value='09ddd6439a33dc88a3bf61797a563c86a400b607904513fd4fac779d366fbf09' seed=dd59336c656799fc65a64af8931c27873ea9c7f4385640309b0f03312871cf06 commitment=013ad417122bf763a691e53ebd436cdb782534b8f5286d932c0346a305c3214f tasks_sha256=d4328b8387c2bc954c05ae1e0f55fa219eb7b8e6f037c5fdc9555b67d919b894
```

Published with the reveal in `exp/p2x/revealed/<tag>/`: commit record (seed), manifest, answer key `tasks.json`,
the referee state log and GET side log of the campaign, the per-set reference records, for p2an the noisy
referee's noise key `noise.env` (MTI_NOISE_SEED: replays every noisy answer), for p2d the set references
`set_refs.json` and the referee's XFOIL evaluation cache.  Player tokens (`tokens.json`, `players.json`) are not
published (they authenticate players; the referees were stopped and disabled after this reveal was recorded).
