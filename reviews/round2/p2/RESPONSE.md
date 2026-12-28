# P2 round-2 response to reviewers

**Paper.** *Hidden-World Engineering Design Tasks: Measuring How AI Agents Turn Experiments into Working Designs*
(formerly *Hidden-World Engineering Design: A Benchmark of Information-to-Control in AI Agents*).
**Target venue: TMLR** (following the editor's recommendation, R3 M7). `main_submission.pdf` is the
policy-compliant build (sole human author, AI contribution statement); `main.pdf` keeps the AI agents as listed
authors at the human author's decision (see R3 minor 15).

We thank the three referees. Every point is answered below. Item labels follow each report. "New" files are in
the repository; numbers are traced in `papers/p2_engineering/NUMBERS.md` (new "Round-2 revision" block).

**Summary of substantive changes**
1. Hydraulics posteriors recomputed exactly: feasibility-conditioned posterior, exact Bayes design over all 36,900
   designs (`exp/eng/fluids/decomp_exact.py`). The decomposition now uses posterior-expected success throughout,
   with task-bootstrap CIs and a separate "luck" term (`exp/eng/analyze_r2.py`). **Corrected picture: reasoning
   alone loses mainly at acquisition in both logic (0.51 bits, CI 0.26–0.83; conversion 0) and hydraulics (0.73
   bits, CI 0.51–1.00; conversion 0.42, CI 0.26–0.63).** A's hydraulics realized 4/20 against 8.74 expected
   (Poisson-binomial P = 0.015): the round-1 "both steps about equally" was largely luck. Abstract, results and
   conclusion updated.
2. "Matched the references" softened to "no detectable difference", with Newcombe CIs and the margin the data
   support (non-inferior at 15 pp, not at 10 pp).
3. Effort and cost table from transcripts (`exp/eng/effort_r2.py`): wall time, tool calls, foreground tool time,
   background processes, compiled/parallel code indicators, tokens incl. cache reads, list-price USD lower bounds,
   core-hour upper bound; `reasoning_tokens = 0` explained; computation framed as uncontrolled.
4. Airfoil made secondary: the primary instance-level test is reported co-primarily with and without airfoil; the
   post-submission feedback channel is disclosed and quantified from the transcripts (`airfoil/feedback_r2.py`).
5. XFOIL: root cause found (missing `-std=legacy`); `build_xfoil.sh` now reproduces the paper's binary byte for
   byte (same SHA-256) and self-tests 579/579 tabulated points; `sim.py` raises `XfoilError` on abnormal exits.
6. Optional player authentication for all four referees (`exp/eng/refauth.py`), per-token budgets and task
   lists, `/state` restricted to the caller, configurable test-player exclusion, rules versioning (v1 default,
   byte-identical to the pilot; v2 corrected). Tested on clone ports 8795–8798 (`test_referees_r2.sh`,
   `test_auth.py`). Live referees untouched.
7. Budget ladders with reference agents in all four families, exact Γ*_K in airfoil, tight Γ*_K brackets in logic,
   harder tiers (binding-budget, low-budget, noisy logic, conditioned airfoil), cost-normalized efficiency
   (new §8 "Budget Ladders, Binding Ceilings and Harder Tiers"; `ladders_r2.py`, Fig. `eng_ladders`). **No AI
   results on the new tiers**; the paper says so explicitly.
8. Fresh-seed protocol rebuilt (`exp/eng/fresh_set.py`, `taskseed.py`): seed via env/CLI, private outputs
   git-ignored, commitment binds family, tag, git commit, optional beacon round and seed; key hash as second
   commitment; anti-seed-shopping rule; airfoil s0 and calibration recomputed per set; fresh airfoil sets
   feasibility-conditioned. Tested end to end for logic, fluids and airfoil.
9. Related work rewritten with a feature-comparison table and 13 verified new references; bibliography fixes.
10. Release: repository URL, licence "to be stated at release", datasheet (App. G and `exp/eng/DATASHEET.md`),
    XFOIL GPL provenance, NYT-history purge disclosed.

---

## Referee 1 (empirical)

**M1. Hydraulics posterior uses the wrong prior and a heuristic "Bayes" design.** *Accepted in full.*
`fluids/decomp_exact.py` enumerates each player's consistent set C, grades every world in C against all 36,900
designs, conditions on feasible worlds (as the rules state), and takes the Bayes design by exhaustive search.
Unconditioned values follow exactly as p_cond × f_C. Mean f_C is 0.875 (A, min 0.07) and 0.942 (B), matching
the referee's §5. The exact unconditioned Bayes value for A is 0.506 (round-1 routine 0.489), conditioned 0.586.
B's apparent shortfall disappears (p_Bayes = p_sub = 1.000 conditioned). The v3 fn02 failure of the routine is
documented in App. D; the round-2 ladder uses the exact design whenever the posterior has ≤300 worlds (all tasks
at K ≥ 5), and the hydraulics greedy reference now solves 20/20 at K = 8 (was 19/20). Table 4 footnote b and
App. D's method description are replaced. *Note:* the referee's conditioned A p_Bayes was 0.567 (with the
round-1 routine); the exact search gives 0.586, so the acquisition loss is 0.73 rather than ≈0.74 bits.

**M2. Inconsistent, high-variance decomposition without uncertainty.** *Accepted.* All three terms now use
posterior-expected success: acquisition log2(p̄_ref/p̄_Bayes), conversion log2(p̄_Bayes/p̄_sub), and a separate
luck term log2(p̄_sub/s) checked by a Poisson-binomial tail. p̄_ref is the reference's own posterior-expected
value (hydraulics 0.975, airfoil 0.700; logic 0.961 from the prior Monte Carlo). CIs: bootstrap over tasks (10,000
resamples, seed 2027). The conclusion changed as the referee predicted (hydraulics mostly acquisition); abstract,
§6.3 and §9 updated; "unbiased" is qualified in §3 to the exact posterior/maximization case.

**M3. Equivalence claim without margin.** *Accepted; softened.* §6.2 now says "no detectable difference",
gives Newcombe hybrid-score CIs for B − reference (logic −0.11..0.07, control −0.13..0.10, hydraulics −0.13..0.11),
states that B is non-inferior at a 15-pp margin but not at 10 pp, and that clustering would widen them. We did
not run a formal TOST: with n = 20 per arm any defensible margin would be too wide to be useful, which is the
point the paper now makes.

**M4. Computation and effort under-measured.** *Accepted as far as the data allow.* New Table `tab:effort` and
§6.2 "Effort and cost": per family/condition wall minutes, tool calls, foreground tool minutes (B's computation),
background processes, compiled/OpenMP indicators, input tokens incl. cache reads, output tokens, list-price USD
(lower bound; cache writes unrecorded). B's CPU time was not recorded; we give the only defensible bound (16 ×
foreground time ≈ 78 core-hours over the eight B instances). `reasoning_tokens = 0` is explained (the provider's
usage records do not separate reasoning from output tokens; A's reasoning is inside its output tokens). A's
computation was capped by the medium effort setting, which we now state (§5, §9) together with the reframing:
the A–B gap is "reasoning at this setting without tools vs with a scratchpad", attributable to computation only
under the stated premise. A high-effort A arm is listed as needed future work; no new model runs were possible.

**M5. Airfoil in the headline; cross-task feedback channel.** *Accepted.* The primary sign test is reported
co-primarily for 8 pairs and for the 6 non-airfoil pairs (6/6, p = 0.031, floor), in the abstract and §6.2.
Airfoil is labelled secondary everywhere (§6.4, Table 4, Limitations). The feedback channel (unrounded Cl/Cd/Cm
and θ after each submission) is disclosed in §6.4 and the served-rules quote. Quantified from the transcripts
(`airfoil/feedback_r2.py` → `out/airfoil_feedback.json`): w1 (A) and w3 (B) used revealed values on later tasks
(w1 rescaled its moment estimates; w3 rescaled its drag model by 0.85); no use found for w2, w4. Success did not
rise in the second half of any player's ten tasks (A 6/10 → 4/10, B 8/10 → 5/10; confounded with task order).
The release can withhold feedback (`MTI_AIRFOIL_FEEDBACK=withhold`).

**M6. Control s0 "bound" is not a bound.** *Accepted.* §4.4 now says the CI is the sampling interval of the
selected grid design, not a bound on restriction bias. We estimated the continuous-design gap
(`control/s0_continuous.py`, cross-entropy search, 8638 designs): best continuous design 0.0174 in sample vs
0.0169 for the grid optimum, and 0.0146 (CI 0.0113–0.0189) held out — no evidence of a restriction bias beyond
selection noise. A sensitivity line (s0 doubled) is given. The JSON note is corrected.

**Minor**
1. *Cluster bootstrap over 8 clusters anti-conservative.* Dropped; replaced by t-interval and exact sign-flip
   permutation interval for the mean pair difference (§5, §6.2).
2. *Sign test at floor.* Stated (p = 2⁻⁷ and 2⁻⁵ are the floors) in §5, §6.2 and the abstract.
3. *Holm on clustered McNemar.* Holm removed; McNemar labelled descriptive.
4. *ε_ref intervals.* Caption/§5 now say they ignore clustering and the reference's own variability.
5. *Rules contradict paper on L_used.* Live pilot rules are not changed mid-study; §7 "Rules versions" quotes
   the v1 sentence and states it is wrong; rules v2 (opt-in) corrects it; READMEs and analysis outputs now say
   "nominal bits … not a bound" (all `T1 ceiling` labels replaced).
6. *"Not published anywhere".* Same treatment: disclosed in §7; corrected in rules v2 ("not disclosed to players").
7. *Skills-deletion timing.* App. F now gives the 56-s gap, says the deletion was not logged, and cites the
   deposited evidence (identical system-prompt hash across all 16 sessions).
8. *Logic s0 description.* §4.4 now: 0.001397 on the whole sample (pooling the 20-function orbit, hence ±1e-6),
   0.001396 selected/held out; logic README release note aligned.
9. *Hydraulics s0 CI.* We wrote and released `fluids/feasibility_all.py` (exact feasibility of all 163,800
   worlds × 36,900 designs). The full run did not finish within this revision on the shared host; the paper says
   so (§4.4, Reproducibility). The decomposition does not depend on it (exact per-posterior feasibility).
10. *Fig. 2 airfoil line.* The ceiling (red dashed, = 1) and the max-achievable 14/20 (green dash-dot) are now
   separate lines; caption updated.
11. *Figure path.* All figure scripts now write to `papers/p2_engineering/figs/`; figures regenerated.
12. *Airfoil prose "0.50 of 0.55".* Removed; airfoil split given in Table 4 as secondary with CIs.
13. *Plug-in logic posterior.* Stated in Limitations (≈0.25% Good–Turing missing mass).
14. *Table 4 footnote b.* Replaced (new table).
15. *execute_code/tool_call uses.* Added to App. F.
16. *Unwinnable airfoil tasks reduce power.* Stated in Limitations; fresh sets are feasibility-conditioned.
17. *Intro "only thing an agent does not know".* Now "the only thing not specified in the rules", with the
   airfoil qualification in place.

---

## Referee 2 (benchmark design, reproducibility)

**M1. XFOIL rebuild broken; "digit for digit" unsupported.** *Accepted; fixed.* Root cause: the round-1 script
omitted `-std=legacy`; libgfortran then aborts when XFOIL appends to a PACC polar file ("Sequential READ or WRITE
not allowed after EOF marker"), and `sim._run` swallowed the abort as "not converged". The paper's binary had been
built with the flag (its `xfoil.o` carries the legacy runtime-options word). The new `build_xfoil.sh` pins the
source (URL, size, SHA-256), toolchain (gfortran 9.4.0), the single `plotlib/config.make` patch and the flag, and
in a fresh clone reproduced the paper's binary **byte for byte** (SHA-256 8961a814…). Its self-test
(`selftest_xfoil.py`, 8 seeded polars, 579 points) reproduced every Cl, Cd, Cm and transition location exactly
(`airfoil/out/xfoil_selftest.json`). `sim.py` now raises `XfoilError` on a missing binary or abnormal exit; we
verified that a binary built without the flag fails loudly. The paper's claim is rewritten accordingly (§4.3,
App. E).

**M2. No licence.** The author is choosing the licence; the paper and datasheet say "licence to be stated at
release; none granted before then". We did not add a LICENSE file at the author's instruction. Repository URL,
maintenance statement and XFOIL GPL provenance (only tabulated output redistributed; build script downloads the
source) are now in §7.

**M3. Unauthenticated players.** *Implemented, opt-in.* `exp/eng/refauth.py`, used by all four referees: random
256-bit tokens (hash-only storage) issued offline (`refauth.py issue`) or via `POST /admin/issue` with an admin
token; every `/query`, `/submit`, `/state` requires a token; the token determines the player; unknown tokens
401, others' data 403; `/state` returns only the caller's history; per-token K and task list; reserved `test*`
ids refused unless allowed; `MTI_EXCLUDE_PREFIXES` makes exclusion explicit. Default (no token file) is the pilot
behaviour, so existing logs replay unchanged and the live referees were not restarted. Tested on ports
8795–8798 (`test_referees_r2.sh`: open-mode rules byte-identical to the live ones, smoke tests, rules v2, token
mode; `test_auth.py`). Paper: §4.1 states that R_max held per self-declared identifier in the pilot (enforced by
instruction and audit) and per authenticated player in the release; §7 documents the mode.

**M4. Saturation; inactive ceiling.** *Addressed with reference agents (no new LLM runs).* New §8 and Table
`tab:ladders`/Fig. `eng_ladders`:
- logic K = 2..9 and 16 (1000 prior functions; greedy within 0.01 bits of the ceiling for K ≤ 4, so Γ*_4 ∈
  [3.97, 4]; at K = 9 greedy 7.83 vs ceiling 9 bits; random trails by 0.1–0.9 bits);
- airfoil K = 0..6, **exact** Γ*_K (Bayes-optimal decision trees over 225 worlds): s*_1 = 0.668, s*_2 ∈
  [0.780, 0.794], s*_K = 0.794 for K ≥ 3; conditioned on feasibility s*_1 = 0.842;
- control K = 1..10 (30 calibration plants): 4/30, 10/30, 20/30, 22/30, 24/30, 29/30, 29/30 at K = 1,2,3,4,6,8,10;
- hydraulics K = 0..8 with the exact Bayes design (20 official tasks): 3,2,4,8,11,12,18,19,20 of 20.
We state plainly that the ceiling binds only in logic (K ≤ 9) and at K = 0 elsewhere (one experiment has more
outcomes than 1/s0). Harder tiers with reference calibration: binding-budget (logic K = 4, 7; airfoil K = 1),
low-budget (control K = 2, hydraulics K = 4), noisy logic (bit-flip ε, R_max = K log2(2(1−ε)); greedy reference
s = 0.65/0.88/0.97 at K = 16/24/32 for ε = 0.05 and 0.42/0.66/0.84 for ε = 0.1, n = 500 per cell, against 0.95
noiseless at K = 16; the ceiling is 1 in every cell, so the tier is graded against the reference), conditioned
airfoil (feasibility-conditioned, feedback withheld). Cost-normalized efficiency (Γ per experiment, per USD, per
minute) is defined and reported for the pilot. Larger world spaces, unequal experiment costs and 100-task sets
are not implemented (generators accept any seed; set size is a constant) — stated as future work. Only the
official tier has AI results; the orchestrator may run AI players on the tiers later.

**M5. Fresh-seed protocol fragile.** *Implemented and tested.* `exp/eng/fresh_set.py` (`commit`, `generate`,
`reveal`, `verify`) + `taskseed.py`: seed from the OS CSPRNG, passed by `MTI_TASK_SEED` (no tracked edits); outputs
to git-ignored `<family>/secrets/private/<tag>/` (`exp/eng/.gitignore`); commitment SHA-256("mti-fresh-v2" ‖
family ‖ tag ‖ git commit ‖ beacon spec ‖ seed); `generate` refuses without a commitment, on another commit or a
dirty tree; optional beacon (task seed = H(seed ‖ beacon output)); answer-key SHA-256 as second commitment;
`verify` regenerates from a git worktree at the committed version. Rules hash is reported by `/health` and the
rules are fixed by the committed git version. Anti-seed-shopping rule in §7. Airfoil s0 and the reference
calibration are recomputed per set; fresh airfoil sets are feasibility-conditioned (rules text adjusted for such
sets). Tested with tag `test-r2` for logic, fluids and airfoil (s0 0.108; decision-greedy 0.80/0.97/1.00 at
K = 1/2/6).

**Minor**
1. *Invalid bound in shipped text.* All `.py`/`.md` outputs and READMEs updated ("nominal … not a bound";
   ceiling uses R_max); live served rules unchanged mid-study and disclosed (§7); rules v2 corrected.
2. *"Not published anywhere".* As R1 minor 6.
3. *"Standard-library HTTP server".* Now "HTTP server written with the Python standard library over numpy (and
   numba) simulators".
4. *Related work mislabels the logic grader.* Fixed (exhaustive check, differential-tested against the
   Lean-verified checker); abstract likewise (R3 minor 2).
5. *Control numerics cross-check.* Not done; stated as an open validation gap (§4.3, Limitations).
6. *Hydraulics validation at experiment configurations only.* Stated (§4.3, Limitations).
7. *Dunlop interpolation not written out.* Formula added to App. D and the fluids README.
8. *Airfoil unwinnable worlds.* Fresh sets conditioned on feasibility (`MTI_FEASIBLE_ONLY=1` default for fresh
   airfoil sets); pilot set unchanged and disclosed.
9. *Extra table rows.* Disclosed (App. E, datasheet; ignored by the builder).
10. *Airfoil validation regime.* Realism claim restricted to Re ≥ 2×10⁶ (§4.3).
11. *No uncertainty on decomposition; use reference's posterior value.* Done (R1 M2).
12. *Generic analysis tooling.* Partly: `analyze_r2.py` accepts `MTI_PAIRS` (JSON pairs) for new evaluations;
   family `analyze.py` scripts work on any referee log. A full `report.py --log --arms` is future work.
13. *Repository hygiene.* `logic/run_all.sh` no longer hard-codes a mamba path (`LAKE_PATH`); `fluids/run_all.sh`
   honours `PY`; figures written to `papers/p2_engineering/figs/`; referees accept `--port/--log/--tasks` so the
   systemd templates' path assumption is documented and overridable; `difftest.json` absolute paths remain
   (declined as before: provenance only).
14. *Training-cutoff wording.* Replaced: the operative protection is secrecy (seeds, generators and keys created
   on the run date and never public before), not dates.
15. *Mann–Whitney.* Dropped.
16. *Control figure legends.* Regenerated with readable labels and no "T1".

---

## Referee 3 (action editor)

**M1. Ceiling vacuous at evaluated budgets.** (a) Binding-budget condition: run with reference agents (§8); the
ceiling binds and Γ*_K is pinned in logic K ≤ 4 and exact in airfoil. AI players were not run (no new model
runs possible); clearly marked. (b) Reframed: abstract and intro present the ceiling as a guarantee and
contamination test; the informative metrics are s0, Γ vs Γ_ref/Γ*_K, the posterior split and cost.

**M2. Saturation / little headroom.** As R2 M4: ladders, tiers, cost-normalized efficiency; Limitations and
Conclusion say the official budgets are saturated and point to the tiers.

**M3. Novelty vs interactive discovery benchmarks.** `sec_related.tex` rewritten with a feature-comparison table
(prior published, quantized channel, fully specified simulator, binary design goal, computable ceiling, reference
agents, engineering design). Added and verified (arXiv/venue checked on the web): PhysGym (2507.15550), SciGym
(2507.02083), QuestBench (2503.22674), Gravity-Bench (2501.18411), NewtonBench (2510.07172), BED-LLM (2508.21184),
CodeARC (2503.23145), Auto-Bench (2502.15224), ARC-AGI-3 (2603.24621), ControlAgent (2410.19811), ControlBench
(2404.03647), FEABench (2504.06260), EngDesign (2509.16204). BoxingGym comparison corrected (it has expert
priors/simulators and EIG-based evaluation; we no longer claim it lacks a principled information measure; the
difference is the worst-case ceiling and fully specified design success).

**M4. Decomposition mixes luck into conversion.** Accepted; see R1 M1–M2. Hydraulics conversion is now 0.42 bits
(CI 0.26–0.63) with acquisition 0.73 (CI 0.51–1.00); the realized-outcome shortfall is reported as luck
(P = 0.015).

**M5. Narrow evaluation; conflict of interest; unsandboxed.** No new model runs were possible. Limitations (§9)
and Ethics state: one model, one harness/setting, two instances per arm and family; tasks designed and calibrated
by agents of the same model family (possible unintentional tuning to it); instruction-plus-audit enforcement, no
sandbox; the release protocol requires a sandbox and authenticated players.

**M6. Release not citable/licensable.** Repository URL given
(github.com/SteliosKyriacou/A_Mathematical_Theory_of_Intelligence); licence to be stated at release (author's
decision); datasheet (App. G, `exp/eng/DATASHEET.md`); maintenance and versioning statement; XFOIL GPL provenance;
NYT history purged by force-push on 2026-12-27, old SHAs may persist in hosting caches (§7, datasheet). An
archival DOI snapshot will be made at acceptance.

**M7. Venue fit and title.** Target TMLR. Title changed to a descriptive one; P1's companion citation update is
handed to the P1 owner (`reviews/round2/p2/handoff_to_p1.md`).

**Minor**
1. *Abstract misattribution.* Abstract now credits Alvim et al. (2012) for the multiplicative bound and P1 for the
   reading as a bound on control.
2. *"Lean-verified equivalence checker".* Abstract/intro now: exhaustive check differential-tested against a
   Lean-verified checker.
3. *Training-cutoff statement.* Fixed (R2 minor 14).
4. *Companion citations.* P1 cited sole-authored (matches P1's submission build); P1 supplied to the editor as a
   supplementary file; P3 cited only qualitatively as in preparation; principle 6 no longer rests on P3.
5. *Thm 3.2 attribution.* Marked as extending Issa et al.'s adaptive composition (new in the companion paper).
6. *Cross-paper consistency (P1 "gain due to computation").* Handed to the P1 owner with the hedged wording.
7. *Airfoil Γ with heterogeneous s0.* Defined explicitly in §4.4 (Γ against the mean per-task s0 of the set).
8. *Airfoil feasibility in fresh sets.* Implemented (R2 minor 8).
9. *Control figure.* Regenerated.
10. *Bibliography.* EngDesign → NeurIPS 2025 Datasets and Benchmarks Track, doi 10.52202/085713-2372; Kapoor et al.
   → TMLR 2025; Shahriari et al. pages/DOI added; foster2021dad and gao2023pal pages added; MLAgentBench checked.
11. *Tyreus–Luyben attribution.* The PID settings are now cited to Luyben & Luyben (1997) with the formulas
   (K_c = K_u/2.2, τ_I = 2.2 P_u, τ_D = P_u/6.3); the 1992 PI paper is no longer cited for them.
12. *Logic s0 CI ±1e-6.* Explained: whole-sample estimate pooling the 20 equally likely functions of the
   relabelling orbit; the held-out single-function value (0.001396) is also given.
13. *"Only thing an agent does not know".* Qualified (R1 minor 17).
14. *Responsibility statement.* Now says the human author did not re-derive numbers by hand and that verification
   rests on byte-identical regeneration by independent reviewer instances and the Lean kernel.
15. *AI-author build.* **Not changed, by the author's decision:** `main.pdf` keeps the AI agents as listed
   authors; `main_submission.pdf` (sole human author + contribution statement) is the version submitted to TMLR.
16. *Ethics wording.* Neutral wording adopted.
17. *Cost in USD.* Table `tab:effort` (list-price lower bounds).
18. *Calibration claim.* Now gives the Monte Carlo CI and the posterior-expected value (3.975 of 4 bits).
19. *Length.* Fine for TMLR (no page limit); NeurIPS D&B not targeted. Final builds: `main.pdf` 47 pages,
   `main_submission.pdf` 48 pages (including references and appendices); companion P1 38 / 39 pages.

---

## Points we rebut or only partly address
- **High-effort A arm, other models, sandboxed runs, AI players on the new tiers** (R1 M4, R3 M1(a), M5): not
  possible in this revision (no new model runs). The paper states the limitation and the tiers are calibrated for
  later runs.
- **TOST** (R1 M3): not run; we argue any defensible margin is too wide at n = 20 and soften the claim instead.
- **Exact hydraulics s0 over all worlds** (R1 minor 9): script released, full run not completed; the existing
  screened s0 and its bias statement are kept.
- **Licence file** (R2 M2, R3 M6): deferred to the author's choice; stated in the paper.
- **Generic `report.py`, 100-task official sets, larger world spaces, unequal experiment costs, control
  cross-check against scipy** (R2): future work, stated.
- **AI authorship in `main.pdf`** (R3 minor 15): kept at the author's direction; the submission build complies.
