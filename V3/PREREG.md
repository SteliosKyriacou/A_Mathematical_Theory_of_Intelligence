# V3 Paper A — pre-registration

*A Mathematical Theory of Intelligence — Application.*  Branch `V3`, directory `V3/exp/`.  This document is committed
and pushed **before any evaluation set is generated** (the commitment of every set binds the git blob of this file:
`fresh.py commit` refuses to run when `V3/PREREG.md` is uncommitted or dirty).  Changes after that commit go to the
deviations log (§11) with time and reason; the text above §11 is not edited.

## 1. Design in one paragraph

Four Claude configurations at reasoning *medium* — claude-haiku-5-5 (H5), claude-sonnet-5-6 (S6), claude-opus-5-6
(O6), claude-opus-5-5 (O5) — play **component-isolating probes** (knowledge, acquisition, interpretation, decision;
computation as the A/B, effort and simulator-call axes) and **full tasks** on six task families with known generators
and exact (or stated-error) posterior engines: Battleship 8×8 (BS), digital logic (LG) and noisy logic (LGN),
hydraulics (HY), Bézier airfoil (AF), control (CT); the P2e hydrofoil family (HF) is added in the Full extension.
Staged: **Core** = H5, S6, O6 on BS, LG/LGN, HY, AF (set `v3core`), then the **Full extension** = O5 on every Core cell,
CT and HF, larger n, denser ladders (set `v3ext`).  Cells, n and session composition are defined in
`V3/exp/campaigns.py` (git blob bound by the commitment); probe configurations in `V3/exp/fam/registry.py`.

## 2. Estimands (V3/theory/THEOREMS.md §12; V3/NOTATION.md)

For an item with history h (what the decision is taken from) and the exact posterior p_h under the generator,
v_h(a) = E[S(θ,a) | h].  Per item: A = max_a v_h(a); B = v_h(a_q), a_q optimal under the agent's reported belief q;
C = v_h(a) for the agent's action; s0 (blind value), s_∅ (ignorant reference), s*_K (exact or bracketed).
Components (ratio-of-sums plug-ins, which satisfy the identity exactly):
Γ = log2(ΣC/Σs0); L_acq = log2(Σs*_K/ΣA); L_int = log2(ΣA/ΣB); L_dec = log2(ΣB/ΣC); conversion = L_int + L_dec;
κ = log2(Σs_ρ/Σs_∅) (knowledge probe, s_ρ = C at K = 0); κ* = log2(Σs0/Σs_∅).
Probe → estimand: knowledge → κ, s_ρ, prior log score; acquisition → A = s*(P_τ) (the referee applies the exact Bayes
decision to the agent's transcript) and L_acq against s*_K; interpretation → L_int, E KL(p_h‖q_h) (log score on the
published discretisation), B_format (value of the action optimal under the exact posterior's marginals; L_int is also
reported relative to the report format); decision → L_dec = log2(ΣA/ΣC) with the posterior handed over; full tasks
→ Γ and all components from the agent's own transcript (beliefs reported at the end).

## 3. Items

* All evaluation items are **fresh prior draws** by the published generators (`fam/*.py make_item`), seeded by
  sha256(private salt | drand quicknet randomness of a round named in advance | tag) (`fresh.py`).  Where items are
  selected (BS mid-game states in 'hunt' mode, BS/HY/AF/LG states with a posterior of a given size), the selection
  depends on observables only, so θ | h remains p_h and posterior-expected scores stay unbiased (Thm 12.3; the
  fixed-set pitfall does not apply).  Realised outcomes Y are recorded for every item (secondary).
* Pilot items come from a **public** seed (set `pilot-v3`) and are never evaluation items.
* Every (model, condition, effort) of a cell plays the **same** items (paired by item).  Items are assigned to sessions
  of 10 (probes) / 5 (A) or 10 (B) (full tasks) by a seeded shuffle; session launch order is randomised across models,
  conditions and efforts (interleaved; `run.py`, seed 20270101).

## 4. Cells and sample sizes (Core; Full extension in campaigns.py)

| component | families (cfg) | conditions | n items per cell |
|---|---|---|---|
| knowledge | BS, LG, HY, AF | A | 100 |
| acquisition | BS (K = 2 exact questions, hunt states), LG (K = 9), HY (K = 3) | A, B | 100 |
| acquisition ladder | BS q ∈ {0, 1, 2, 4, 8} (O6; S6 in the extension) | A | 60 per q |
| interpretation | BS noisy ε = 0.075 and exact, LGN (16 noisy answers), HY (3 readings) | A, B | 100 |
| decision | BS pair goal (exact enumerated posterior), LG synthesis (top posterior functions), HY (posterior worlds listed), AF (posterior worlds; k = 0 simulator calls) | A, B | 80 |
| decision calibration | BS single shot with exact marginals | A | 40 |
| computation: effort | BS interp (noisy), HY dec: low / medium / high, interleaved | A, B | 100 / 80 |
| computation: simulator calls | AF dec k = 4 (k ∈ {0, 1, 4, 16} in the extension) | A | 60 |
| full tasks | LGN (K = 24), HY (K = 4), AF (K = 1) | A, B | 40 |

Full extension: O5 on every Core cell (same items); probe n raised to 120 (acquisition, interpretation) / 100
(decision) for all four models (new items from `v3ext`); CT knowledge/decision/full, HF knowledge/acquisition/
interpretation/decision (HF full tasks = the P2e K = 3 fields cells, reused per PLAN.md §2.5 if P2e runs first); LG
noiseless full tasks (60).  Sizing (V3/scripts/power_v3.py): with paired item-level SD σ_d = 0.25 bits, n = 100–120
detects ≈ 0.3 bits per family and ≈ 0.14–0.18 bits pooled over families (80% power, Holm).
**Sample-size rule (fixed now):** n is not reduced.  If the pilot estimate of σ_d (pilot sessions and the reference
agents on pilot items) exceeds 0.35 bits for a family, that family's probe n is multiplied by 1.5 before its set is
committed, and the change is logged in §11.

## 5. Hypotheses (primary; Holm within each family, α = 0.05)

* **H1 (profiles).** Models differ more in conversion than in acquisition.  Statistic per model pair (m, m'):
  Δ_conv = |conv(m) − conv(m')| pooled over the interpretation and decision probes, Δ_acq = |L_acq(m) − L_acq(m')|
  pooled over the acquisition probes (both paired by item).  H1a (per pair, two-sided): conv(m) ≠ conv(m').  H1b
  (one-sided): mean over pairs of Δ_conv − Δ_acq > 0 (item-level paired bootstrap, 10,000 draws).
* **H2 (computation acts on conversion).** B − A reduces L_dec and L_int (one-sided, paired by item, per model and
  component; Holm over models × {L_int, L_dec}); H2b: |ΔL_acq| < |Δconv| (one-sided, pooled).  Replication target:
  the P2a–d A→B success gain.
* **H3 (closure).** On full tasks, Γ_full = Γ*_K − L_acq − L_int − L_dec as predicted from the probes within
  ±0.3 bits (TOST, pooled over families, per model; per-family results descriptive).  The prediction uses the probe
  estimates of the same model and condition on the same family.
* **H4 (humans vs agents, Battleship; contingent on the BS full-game referee extension, REMAINING.md).** On the same
  transformed BattleshipQA boards, the human–agent Γ gap decomposes into acquisition and conversion; humans gave no
  beliefs, so their L_int and L_dec are not separately identified (Thm 12.2) — stated, not estimated.
* **H5 (ceiling and shape).** No cell exceeds its information ceiling (one-sided exact tests on realised outcomes;
  an excess is an audit failure); the BS acquisition ladder is concave in q: the mean gain per question on q ∈ [0, 2]
  exceeds that on [2, 8] (one-sided, paired by item).
* **H6 (outside knowledge; contingent on the public-board arm, REMAINING.md).** Knowledge probe on public (named
  BattleshipQA) vs fresh boards: certificate lower bound on outside bits (P1 certificate, statistical form) and an
  equivalence bound (TOST, margin 0.2 bits) on the excess.

Everything else (per-family model rankings, calibration, KL, Hilbert-bound checks, trusting/conservative signatures,
effort curves, simulator-call curves, binding-resource labels) is **secondary and exploratory**.  Binding-resource
labels (P4 C1a/C1b/C2 with margin ε = 0.2 bits) are issued only on probes, never on full tasks.

## 6. Primary and secondary outcomes

Primary: the component estimates of §2 per (model, condition, family, probe) with cluster-bootstrap BCa 95% CIs
(clusters = sessions; 2,000 draws) and the H1–H6 tests.  For near-zero L_int the one-sided 95% BCa upper bound is
reported instead of a two-sided interval.  Secondary: realised-outcome versions (Clopper–Pearson transformed for
binary Γ), luck-adjusted realised outcomes Y − βM for noisy-answer families (β cross-fitted, Thm 12.4), E KL, log
scores, B_format-relative L_int, tokens/cost/wall per item, refusal and truncation rates.

## 7. Analysis plan

Item scores: `analysis/score.py` (one family per process; exact posterior engines: BS bs_exact, LG prior table, HY
enumeration with exact feasibility, AF library posterior; CT Monte Carlo with stated SE).  Estimators:
`analysis/estimators.py` (validated on simulated agents with known losses: `analysis/test_estimators.py`).  Mixed
models with a session random effect are reported alongside the cluster bootstrap (sensitivity).  s*_K: exact where
computable (BS q ≤ 2 by exhaustive question search over the published question menu restricted to ≤ 6-tile
segments; LG by the greedy ladder + V(Λ) upper bound; HY by exact Bayes over the 36,900 designs given the reference
strategy) or bracketed [best of ≥ 3 references on the evaluation items, theorem ceiling]; L_acq is reported as an
interval when s*_K is bracketed.  All numbers in the paper come from scripts via NUMBERS.json.

## 8. Exclusions and missing data

* Players whose id starts with `test` and reference agents (`ref_*`) are excluded from model estimates.
* An item that is not submitted (timeout, refusal, harness failure) scores C = 0 and, where no belief was reported,
  B is missing; the primary analysis keeps these items (intention to treat); a sensitivity analysis drops them.
  Refusals (`native_stop_reason=refusal`) and truncations are counted per cell; cells with > 20% missing items are
  flagged missing-not-at-random.
* A session that fails for harness reasons before any item is submitted (sandbox or referee error, provider outage)
  is re-run once with the same items (the driver's resume); failures after partial progress are resumed once.
* Audit flags (tool-call audit: network outside the referee, package installation attempts, reading outside the
  scratch directory, rejected condition-A commands) are reported; a sensitivity analysis drops flagged sessions.
  The sandbox makes these attempts fail (SANDBOX.md); no item is excluded for an attempt alone.

## 9. Stopping rules and budget

Core then Full extension.  Each stage runs until all its sessions are complete or its cost cap is reached
(Core cap: 1.5 × the Core estimate of PLAN.md §3; Full extension: 1.5 × its estimate).  Sessions launch in a
randomised order, so a cap stop leaves a random subset of sessions missing; cells with < 80% of their items are
reported as incomplete.  No interim analysis of evaluation data; no cell is stopped or extended on the basis of results.

## 10. Protocol (mti-fresh-v3)

`fresh.py`: commitment line (protocol, tag, stage, git object ids of the generator code, cell hash, PREREG blob,
drand round, sha256 with a private salt) committed **and pushed before the round** (`check-pushed` records the remote
check and the latest drand round); registry of every commitment (`REGISTRY.jsonl`, `COMMITMENTS.md`, abandoned ones
included); sets generated after the round; raw referee logs and session records frozen and committed before analysis
(`freeze-logs`); sets and salt revealed after the campaign and verified by regeneration (`verify`).

## 11. Deviations log

| time (UTC) | change | reason |
|---|---|---|
| 2027-01-01 00:50 | one harness smoke-test pilot session (test_v3_bs_knowledge, 2 pilot items, opus-5-5 low) ran before this document was committed | end-to-end test of the sandboxed harness; pilot items only; its data are used for cost and harness checks only |
| 2027-01-01 01:30 | §6 interval method refined (before any evaluation set): per-cell primary intervals are cluster-robust delta-method intervals with t_{G−1} critical values (`estimators.cluster_delta_t`); cluster BCa is used for pooled contrasts with ≥ 30 sessions; one-sided bounds use t_{G−1} likewise | estimator simulation (`analysis/test_estimators.py` §7): with 10 sessions × 10 items and a session effect, cluster-delta-t covers 0.93, cluster BCa 0.90, item-level intervals 0.86–0.88 |
| 2027-01-01 01:45 | HF full task = the P2e campaign (4 models × K ∈ {1, 3} × arms A{fields, scalar}, B{fields, scalar, images}; 20 tasks of the committed set p2e2; belief reports with MTI_BELIEF=after_submit_half), run inside the V3 sandbox by `run.py` (cells `hf/full_K*_*` of the Full extension) instead of the P2e K = 3 fields cells reused from a separate run (§4) | author decision (Dec 31): no separate P2e run with the old harness |
| 2027-01-01 02:20 | **A1 s*_K engines** (§7 made operational; `analysis/sstar.py`, output `data/<family>/<set>.sstar.jsonl`): BS K ≤ 2 = published menu (tiles questions on 1–6-tile segments for any/each colour, horizontal, length; 2,332 questions, ≈ 1,400 distinct partitions) screened on 20,000 exact posterior samples, K = 1 exhaustive, K = 2 adaptive with the first question among the top 60 by one-step value ∪ 60 most balanced (exhaustive with `--exhaustive`), the chosen tree valued **exactly** (bs_exact on every leaf); flagged exact when the exact value is within 2 MC SE of the in-sample optimum, else bracketed; K = 4, 8: greedy adaptive tree valued on an independent sample (lower bound, SE) with the ceiling min(1, 2^K max_x P(x\|h)); LG (K = 9): exact values of the greedy max-entropy and one-step-success trees over the prior table, upper bound V(Λ) = sum of the 2^K largest prior masses (bracket); LGN full, HY, AF, CT, HF: reference strategy with exact (HF: particle) Bayes value, MC over prior draws, upper bound 1 (bracket; L_acq reported as an interval) | PREREG §7 named the methods; this fixes the search space, pruning, exactness criterion and the intervals before any evaluation set |
| 2027-01-01 02:20 | **A2 sample-size rule made operational** (`analysis/sample_size_rule.py`): σ_d is measured as in `V3/scripts/power_v3.py` (SD of paired item-score differences; §4's '0.25 bits' is that quantity at base success 0.5), on n = 40 public pilot items per probe cell (set `pilot-ss`, seed sha256('mti-v3-pilot-ss')) for the pair (oracle, mixture agent = random action on a fraction λ of items with log2(mean X_oracle / mean X_mix) = 0.2 bits); the trigger is the base-rate-normalised σ~_d = 0.5 σ_d / mean X_oracle > 0.35 in any probe cell of the family ⇒ that family's probe n × 1.5 (both stages); n is never reduced; pilot sessions reported descriptively.  Core families (BS, LG, LGN, AF; HY once its feasibility mask is complete) are evaluated before `v3core` is committed; CT and HF before `v3ext`.  Results and the applied multipliers are logged here as A2-results | the §4 rule did not fix the contrast, the scale or the item source; σ_d cannot be estimated from 2-item pilot cells |
| 2027-01-01 02:20 | **A3 HF probes** (`fam/hf.py`, referee `mti-v3-referee@hf` on 8816) join the Full extension (author decision 2027-01-01: budget approved): knowledge (100), acquisition (120, A/B), interpretation (120, A/B), decision (100, A/B), 4 models.  Knowledge: blind design, v_0 by live XFOIL over 12 fixed prior worlds per item (binomial SE); acquisition: K = 3 experiments on library sections answered with the full measured fields, A = particle-posterior success of the referee's reference optimiser (library + refined α) applied to the transcript (lower bound on s*(P_τ)); interpretation: the reference engineer's 3 fixed experiments handed over, belief in the format of theory/HANDOFF_interp.md (5 quantiles + 20-world ensemble), scored against the particle posterior (M = 4,000; marginal log score on the 20-bin grid, KL, energy score; SE from the ESS), B = particle value of the same optimiser run under the reported ensemble; decision: the world handed over, design graded by live XFOIL, A = max(known-world library oracle, C).  Stated error: particle MC error and library-model error (HF scores are particle-posterior values, not exact) | REMAINING item 8; replaces the 'adapter pending' placeholder of §4 |
| 2027-01-01 02:20 | **A4 Battleship full games (H4) and the public-board arm (H6) built; both hypotheses are no longer contingent.** Cells (Full extension, 4 models): `bs/full_fresh` 36 games per condition (A, B), `bs/full_human` 54 games (A; the 18 BattleshipQA boards under a random non-identity rotation/reflection per item; the generator prior is invariant), `bs/knowledge_public` 54 items (the named public boards, untransformed) compared with the Core `bs/knowledge` items (fresh boards).  Games: ≤ 40 shots, ≤ 15 questions, human channel (answers wrong with ε = 0.075, persistent per distinct question, per-session salt), belief reports required after shots 5, 15, 25 and at the end; nothing about the board is revealed beyond shot outcomes and answers.  Game scores: per shot t, C_t = P(hit x_t \| h_t), A_t = max_x P(hit x \| h_t) (exact posterior), realised Y_t; ratio-of-sums over all shots of a cell; B and KL at the belief stages.  H6 statistic: realised log score of the occupancy report on the actual board minus that of the prior marginals ('outside bits') and the realised first-shot hit, public vs fresh (certificate lower bound; TOST margin 0.2 bits as §5) | REMAINING item 9 |
| 2027-01-01 02:20 | **A5 feedback and leakage.**  'withhold' means that nothing about correctness or the true world is returned to a subject before the session ends (the P2e referee returned success + pass/fail after /submit in the pilot: fixed on main, `exp/p2e/INCIDENTS.md`, `test_withhold.py` 13/13); sandbox leakage tests added (cross-session marker, canaries in secrets/referee data/other scratch/repo/profiles/host tmp dirs, no-feedback test of the live referees; `SANDBOX.md`).  Cost caps (author decision 2027-01-01): Core stage 1,000 USD; hard cap 4,400 USD over Core + Full extension incl. the HF full task and HF probes (`campaigns.STAGE_CAP_USD`, `TOTAL_CAP_USD`, enforced by `run.py`); §9's '1.5 × estimate' caps are replaced by these | author decision; incident found in the pilot |
| 2027-01-01 15:40 | **A2-results (Core families)**: sample-size rule evaluated on the public pilot-ss items (n = 40 per probe cell; `analysis/out/sample_size_rule.{json,md}`, per-family `sample_size_<family>.json`). Largest σ~_d per family: BS 0.185 (dec_single), LG 0.221 (dec), LGN 0.194 (interp), HY 0.320 (interp), AF 0.197 (dec_k4 / dec_k16); threshold 0.35 ⇒ **no Core family triggers; all Core probe n unchanged (multiplier 1.0)**.  BS acq_q0: oracle and random agent have the same mean X (no δ-contrast; not triggered, as the rule specifies).  CT and HF (Full extension) are still being computed (`prelaunch_ext.sh`) and are logged before `v3ext`.  Operational: the HY cells were computed in parallel units with more workers (same code, items and seeds; partial result files merged cell-wise) | A2; required before the `v3core` commitment |
| 2027-01-01 19:20 | Harness logging defect found during Core monitoring (no effect on items, prompts or scoring): when attempt 1 of a session ends with no item started, attempt 2 is a fresh (not resumed) start and `run.py` wrote its prompt and stdout log under the same label, overwriting attempt 1's `sessions/<player>/<player>.{prompt.txt,log}` (first case: p2cf92cb042, H5 stopped after 4 API calls, attempt 2 complete).  Attempt 1 remains identified by its record in `sessions.jsonl` (session_id, tokens, progress) and its full transcript stays in the sandbox profile's `state.db`/`agent.log`.  Fixed in `run.py` (label `<player>_att<k>` for fresh attempts k ≥ 2); the fix takes effect at the next driver start (the running Core driver is not restarted for it, since restarting would orphan running sessions' records) | raw-log completeness |
