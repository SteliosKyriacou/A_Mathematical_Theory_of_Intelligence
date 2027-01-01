# V3 Paper A infrastructure — what remains before the Core campaign (and the Full extension)

Status: build + pilots done; **no evaluation set generated, no evaluation session run** (by design).

## Must do before the Core campaign
1. **s*_K engines** (PREREG §7): BS q ≤ 2 exhaustive question search over the published menu (≤ 6-tile segments,
   colour/horizontal/length questions) on evaluation items; LG greedy ladder + V(Λ) upper bound per item; HY exact
   Bayes after the reference strategy.  Today `score.py` computes A (= s*(P_τ)), B, C exactly; L_acq needs s*_K.
2. **Posterior-engine re-validation** against brute force on random instances (PLAN §2.6.5): BS
   (`exp/p3/battleship/validate_exact.py`), LG (table vs enumeration of the generator), HY (enumeration is exact;
   feasibility grading vs `decomp_exact`).
3. **HY feasibility mask for all 163,800 worlds**: running detached as the transient unit `mti-v3-hy-feasible`
   (`analysis/precompute_hy_feasible.py`, nice 19, resumable; ≈ 9+ CPU-h) → `cache/hy/feasible.npy`.  Until it is done,
   HY scoring of items with large consistent sets (acq/interp/full) is slow (~40 min per item), so the **HY pilot
   sessions are logged but not yet scored**: rerun `./score_pilots.sh hy` afterwards (and `analysis/pilot_summary.py`).
4. **Sample-size rule** (PREREG §4): σ_d from pilots is not estimable with 2 items per cell; use the reference agents
   on ≥ 40 pilot items per family (cheap, no API) + the pilot sessions, then apply the rule and log it.
5. **Set generation**: `fresh.py round-for --minutes 45` → `fresh.py commit --stage core --round R` → commit+push
   REGISTRY.jsonl/COMMITMENTS.md → `fresh.py check-pushed --tag v3core` (before R) → after R `fresh.py generate --tag
   v3core --workers 4` (CPU: BS/LG/AF minutes; HY dec hours without item 3).  Then restart the mti-v3-referee@*
   units only if needed (they reload item files on change).
6. **Cost cap**: `MTI_V3_COST_CAP=<1.5 × estimate>`; run as `systemctl --user start mti-v3-driver@core` (KillMode=process;
   stop with `systemctl --user kill -s KILL mti-v3-driver@core`).

## Full extension
7. **HF full task = P2e campaign (author decision), integrated**: cells `hf/full_K{1,3}_{fields,scalar,images}` (112
   sessions, set p2e2, referee 8806 unchanged; pilot instance 8817 `mti-v3-hf-pilot`, public pilot tasks).  Before the
   first HF evaluation session: add `Environment=MTI_BELIEF=after_submit_half` to `mti-eng-airfoil-field` via a drop-in
   (`systemctl --user edit`) and restart it (its log `secrets/private/p2e2/referee_log.jsonl` is append-only and is
   preserved); check `/health` shows `belief_mode: after_submit_half` and the p2e2 tasks_sha256.  In the pilot the
   images-B player reported a graded result after /submit although MTI_FEEDBACK=withhold — check with the P2e owner
   what 'withhold' covers before the campaign.
8. **HF probes** (knowledge/acq/interp/dec; `campaigns.EXTENSION_PENDING`): adapter pending (`fam/hf.py` docstring).
9. **BS full games** (H4; PLAN cells 'BS fresh, human channel' and 'human boards transformed') need the P3 Battleship
   referee wrapped for the V3 sandbox (per-session salts, belief reports at shots 5/15/25); **H6 public-board arm**
   (named BattleshipQA boards as knowledge items) not built.  Both hypotheses are marked contingent in PREREG.
10. CT full-task scoring uses MCMC particles from the agent's transcript (slow, MC); CT knowledge scoring grades 11,891
    plants per design (~4 min per item): parallelise before scoring 400+ items.

## Known limitations (documented)
* Pilot per-item costs come from 2-item sessions and include the per-session overhead (reading the rules): an upper
  bound for 10-item sessions.  The effort factor medium/low is measured on 3 cells (1.1×–7×; geometric mean used);
  high/medium = 2.0 is assumed.
* Belief formats: HY and AF marginal reports lose joint structure; `B_format` records the value of the exact
  posterior's marginals so L_int can be reported relative to the format (AF also accepts a joint report).
* Condition-A command filter is lexical (one `curl`, no loops); review `audit.jsonl` of the first sessions.
