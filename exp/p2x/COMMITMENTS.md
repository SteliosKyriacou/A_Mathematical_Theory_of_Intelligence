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
