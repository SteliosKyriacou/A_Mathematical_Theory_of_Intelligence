# V3 Paper A — pre-launch status and launch checklist

Status (2027-01-01 ~03:00 UTC): everything is built and piloted; **no evaluation set generated, no evaluation
session run** (by design).  Budget approved (author, 2027-01-01): Full + hydrofoil probes, hard cap 4,400 USD
(Core stage cap 1,000 USD), enforced by `run.py` (`campaigns.STAGE_CAP_USD`, `TOTAL_CAP_USD`).

## Done in this round
* **s*_K engines** `analysis/sstar.py` (PREREG A1): BS menu search K ≤ 2 with exact tree values (+ greedy trees for
  K = 4, 8, ceiling 2^K·A0); LG exact greedy trees + V(Λ) bound; LGN/HY/AF/CT/HF reference-strategy brackets.
  Pilot values in `data/<family>/pilot-v3.sstar.jsonl`.
* **Posterior-engine re-validation** `analysis/validate_engines.py` → `analysis/out/validate_*.json`: BS bs_exact vs
  explicit enumeration on 30 random states with exact + noisy answers (max diff 2e-16) 2/2 PASS; LG table vs a fresh
  4.1M-draw generator sample + posterior marginals 3/3 PASS; HY consistent sets + grader vs referee 3/3 PASS.
* **Sample-size rule** `analysis/sample_size_rule.py` (PREREG A2).  Results → `analysis/out/sample_size_rule.{json,md}`.
* **HF probes** `fam/hf.py` (knowledge / acq / interp / dec), referee `mti-v3-referee@hf` on 8816, in the Full
  extension (PREREG A3); pilots run (PILOTS.md).
* **BS full games (H4)** `bs/full_fresh`, `bs/full_human` and the **public-board arm (H6)** `bs/knowledge_public`
  (PREREG A4); multi-stage beliefs in `referee/server.py`; pilots run.
* **Leakage audit** (PREREG A5): P2e referee fixed on main (commit 37fe1c5, `exp/p2e/INCIDENTS.md`,
  `test_withhold.py` 13/13); V3 sandbox tests added to `sandbox/test_escape.sh` (cross-session marker, canaries,
  no key files; all PASS in A and B); `referee/test_nofeedback.py` 17/17 PASS on the live referees; per-attempt
  unguessable scratch paths (`run.py`); documented in `SANDBOX.md`.
* **8806 unit change prepared, not applied**: `deploy/systemd/mti-eng-airfoil-field.service.d/belief.conf`,
  `launch_hf.sh` (dry run by default).
* **HY feasibility**: replaced by the exact early-exit version `analysis/precompute_hy_feasible_fast.py` (same unit
  name `mti-v3-hy-feasible`, 5 workers, nice 19; checks itself against worlds graded by the original grader).
* **Cost** `V3/scripts/cost_v3_measured.py` (measured pilots incl. HF probes and BS games): Core 924 USD; Full
  extension 3,338 USD (of which HF probes 891, BS games + public arm 182); total 4,261 USD (cap 4,400).

## Still running (transient user units; survive this session)
* `mti-v3-hy-feasible` → `cache/hy/feasible.npy`.
* `mti-v3-prelaunch` (`prelaunch_pending.sh`): sample-size rule for BS/LG/LGN/AF, then (after the HY mask)
  `./score_pilots.sh hy`, HY s*_K and sample-size rule, then CT and HF (slow).  Log: `journalctl --user -u mti-v3-prelaunch`.

**2027-01-01 15:40 UTC:** checklist items 1–3 done: A2-results logged (no Core family triggers; n unchanged);
HY pilot scores complete (42 rows).  `mti-v3-prelaunch` was stopped after HY s*_K; the CT/HF steps continue in
`mti-v3-prelaunch-ext` (`prelaunch_ext.sh`).  Operational status of the campaign: `out/STATUS.md`
(`status_line.py --append`).

**2027-01-01 19:05 UTC — Core is running.**  Items 4–6 done: `v3core` committed for drand quicknet round 35339034
(commitment 4acfdd5e…, registry commit 761924d, check-pushed before the round), sets generated 16:37 UTC (hashes in
`COMMITMENTS.md`); `sandbox/test_escape.sh` A 26/26 and B 28/28 PASS, `referee/test_nofeedback.py` 17/17 PASS;
`mti-v3-driver@core` started 16:47:10 UTC (unit file copied to `~/.config/systemd/user/`).  Running units:
`mti-v3-driver@core`; `mti-v3-sstar-core` (`sstar_v3core.sh`: s*_K on the v3core BS acq items + exhaustive K = 2 on a
10 % subsample -> `data/bs/v3core.sstar.jsonl`, private until reveal); `mti-v3-prelaunch-ext` (CT/HF sample-size
cells); timer `mti-v3-status.timer` appends an operational line to `out/STATUS.md` every 2 h (commit it).
Monitoring: `python status_line.py` (no scores).  When Core ends: `fresh.py freeze-logs --tag v3core`, commit
`logs/v3core/` + `sessions.jsonl` BEFORE any analysis.

## Launch checklist (in order)
1. `journalctl --user -u mti-v3-prelaunch` shows the core-family sample-size results; read
   `analysis/out/sample_size_rule.md`; if a family triggers (σ~_d > 0.35), multiply its probe n by 1.5 in
   `campaigns.py` and log 'A2-results' in PREREG §11 (before the commitment).  HY must be complete before `v3core`.
2. Check HY pilot scores (`data/hy/pilot-v3.scores.jsonl`, PILOTS.md via `analysis/pilot_summary.py`).
3. Commit + push everything (PREREG clean: `fresh.py commit` refuses a dirty PREREG).
4. Core: `fresh.py round-for --minutes 45` → `fresh.py commit --stage core --round R` → commit+push
   REGISTRY.jsonl/COMMITMENTS.md → `fresh.py check-pushed --tag v3core` (before R) → after R
   `fresh.py generate --tag v3core --workers 4`.  Then `analysis/sstar.py` on the v3core BS acq items (and
   `--exhaustive` on a 10 % subsample) before analysis.
5. `sandbox/test_escape.sh 8810 A` and `... B` once more; `referee/test_nofeedback.py`.
6. `systemctl --user start mti-v3-driver@core` (caps are built in: stage 1,000 USD, total 4,400 USD).
7. Full extension: CT and HF sample-size results (step 1 rule) before `v3ext`; `fresh.py commit --stage
   full-extension`; `./launch_hf.sh --apply` right before the first HF full-task session (installs
   MTI_BELIEF=after_submit_half on 8806 and restarts it with the withhold fix; verifies /health); then
   `systemctl --user start mti-v3-driver@full-extension`.

## Known limitations (documented)
* HF probe scores are particle-posterior values (M = 4,000, library model): stated MC error (ESS, SE) and library-model
  error; HF dec A is a lower bound (known-world library oracle); HF knowledge v_0 uses 12 fixed worlds per item.
* s*_K is exact only for BS K ≤ 2 (when flagged) and bracketed elsewhere; L_acq is then an interval.
* BS full-game estimand is per shot (the exploration caveat of PLAN pitfall 7 applies); humans' L_int/L_dec are not
  identified (no beliefs).
* The Hermes vision tool (HF images full-task sessions) runs outside bwrap; mitigated by unguessable paths.
* Pilot per-item costs come from 1–2-item sessions at low effort (upper bound for 10-item sessions).
