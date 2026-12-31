# P2e task-set commitment (exp/eng/airfoil_field/fresh_set.py = exp/eng/fresh_set.py protocol mti-fresh-v2)

One commitment, made for the P2e evaluation set (tag p2e, family airfoil_field, 20 tasks hf01..hf20; both budget
tiers K = 1 and K = 3 are served to different players on the same tasks). It names a FUTURE drand quicknet round
(chain hash 52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971) about 330 s after the commitment. This
file is committed and pushed BEFORE that round, and the set is generated only after the round.

```
PUBLISH: mti-fresh-v2 family=airfoil_field tag=p2e git=dc3bf2ea83445b095d437dd9eb30e72f5935bb96 beacon='drand quicknet round 35317548' committed=2026-12-31T22:21:20.569084+00:00 sha256=d61b9b9c4cd1d9d8d08ea2a9f2146a13c5ecb9826f61bd24c278ba4838b2735f
```

## Generation (after the beacon)

(appended after the round)
* Commitment made 22:21:20 UTC; this file committed as 432d1a9 and pushed at 22:21:33 UTC. drand quicknet round
  35317548 (published ~22:26:50 UTC) has randomness
  `71f2195724a6cbe8444f2eb596e5c3444701522254fde9865c50aba993a7c1d9`. The set was generated at 22:27:30–22:36 UTC
  with `exp/eng/airfoil_field/fresh_set.py generate`. HEAD 432d1a9 differs from the committed dc3bf2e only outside
  the generator paths.
* Answer-key hash (the referee's `/health` also reports it as `tasks_sha256`):

```
PUBLISH: mti-fresh-v2 family=airfoil_field tag=p2e tasks_sha256=0cf8688f08450456cc7ec75c94be072abced3596f1e341e5ff8b4b49b8ffe122
```

* Private key, commit record, player registry, noise key and logs are in
  `exp/eng/airfoil_field/secrets/private/p2e/` (git-ignored).
* Reveal after the evaluation: `python exp/eng/airfoil_field/fresh_set.py reveal --family airfoil_field --tag p2e`.
  Then anyone can run `verify` with the revealed seed and the commitment above.

## Second commitment: p2e2 (replaces p2e; both reported)

The set p2e above was generated with the first version of the specification. That version made the task
infeasible in about 90 % of worlds, even for a known-world library oracle, because a 4° take-off pitch cannot reach
the take-off lift. A bug also made world.derived ignore the spec's v_to. Both are fixed
(`exp/eng/airfoil_field/out/spec_diagnostics.md`). **p2e is withdrawn before any evaluation.** No AI subject saw it;
only test_client players ran on it. It will be revealed together with p2e2. The evaluation set is p2e2:

```
PUBLISH: mti-fresh-v2 family=airfoil_field tag=p2e2 git=a90280c65ee549ac23cc30c3a33f054f352cff19 beacon='drand quicknet round 35318474' committed=2026-12-31T23:07:36.838440+00:00 sha256=1c4586cc95b8a2be1de6437157136f2a0789b7877a7b61b6f9835f91adc594b4
```

## Generation of p2e2 (after the beacon)

* Commitment made at 23:07:36 UTC; this file was committed as 90ed16e and pushed at 23:07:49 UTC. drand quicknet
  round 35318474 has randomness `ac6689663631dac26ba8584ccff586678991f6d189e0a2ec3afba5946c8f2e0a`. The set was
  generated at 23:13:40–23:23 UTC. HEAD 90ed16e differs from the committed a90280c only outside the generator paths.

```
PUBLISH: mti-fresh-v2 family=airfoil_field tag=p2e2 tasks_sha256=e3aacb8ab99376333de3a1e2f00d4e1dc48f9405ae717a4183d1654858fbb24a
```

* Referee: systemd user unit `mti-eng-airfoil-field` (127.0.0.1:8806) on p2e2; `/health` reports this tasks_sha256.
