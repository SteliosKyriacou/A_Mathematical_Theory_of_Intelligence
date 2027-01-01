# Response to referee R1, round 1 — P2b "Tuning an Unknown Plant from Two or Three Experiments"

We thank the referee. The referee was right on the main points: the "bad luck" reading of the reference was wrong, the
split estimator had an in-sample bias, and the headline tests treated one stochastic reference run as fixed. We
withdrew the "bad luck / 0.652" analysis, re-ran the reference with further seeds, cross-fitted the split, re-did
every model-vs-reference comparison with plant-clustered tests against the reference's seed distribution, and added
stronger references. **The headline survives in weakened form.** With code the three strong configurations are
ahead of the reference's per-plant success probability by +0.16 to +0.21. After Holm correction only `opus-5-6` is
significant under the plant-clustered test (p = 0.0054); `sonnet-5-6` and `opus-5-5` have p = 0.052. Against the new
decision-aware reference (3 seeds) the margins are +0.13 to +0.18, not significant (p_Holm 0.13–0.21). All of these analyses are now labelled
exploratory.

Every number below is produced by a script and quoted in the paper through `papers/p2b_control/rev_numbers.tex`,
which `exp/p2x/p2b_revision.py` writes. NUMBERS.md maps each macro to its JSON key.

**Compute constraint.** The host was shared with higher-priority jobs. Mid-revision we were told to cap ourselves at
4 worker processes at `nice 19`. As a result:
- the information-greedy reference has **5 further seeds** per plant and budget (6 runs per plant including the
  recorded run), not ≥ 10;
- the decision-aware reference has 3 seeds;
- the cross-fitted split uses a stratified subsample of the player games: 80 of 400, 4 per tier cell, with 2
  independent 64-particle posteriors per game.

The paper states these limits, and the intervals include the Monte Carlo error they imply.

## M1. The "reference bad luck" analysis (withdrawn)

- **Withdrawn** from the abstract, contribution 1, Section 4 and Section 6. Section 6 now says explicitly that the
  first version's reading was wrong, and why: 0.652 was an in-sample maximum computed under a different (cold-start)
  converter.
- **The reference's actual designs, scored on independent posteriors** (`control_crossfit.py`, source `ref`, all 40
  games): 0.69 at K = 3 and 0.47 at K = 2 (0.58 pooled), close to its realized 0.525. Figure 5's grey markers are
  these values, and the caption says so.
- **Cross-fitted Bayes value of the recorded run's observations**: 0.72 / 0.45. The in-sample values were 0.80 / 0.52.
- **ref\*** (cold start on the same observations) is now labelled and explained as a separate reference (warm- vs
  cold-start final step). It realizes 14.5 and 10.5 of 20 on average over its posteriors. The first version's
  "18/20" was one posterior draw.
- **Calibration.** On the companion calibration plants the reference's own estimate is optimistic: 126.6 successes
  predicted vs 109 realized over 180 runs. We verified the referee's numbers and put them in a footnote. On set p2b,
  over the 200 further seed runs, it predicts 136.2 and realizes 133 (P = 0.31), so it is calibrated on average on
  this set. The paper still does not use the per-plant estimate as evidence. All split quantities use independent
  posteriors.
- **The real luck is seed luck.** The recorded 21/40 is below all 5 further runs (24–29 of 40). Under the per-plant
  frequencies of the further seeds, P(≤ 21) = 0.006. 10 plants at K = 3 and 13 at K = 2 have mixed outcomes across
  seeds. New Section 2.4 and Table 2.

## M2. Multi-seed reference, task-level tests

- `exp/p2x/control_ref_seeds.py` re-runs `greedy_post` with unchanged code. Seed formula 555000·rep + 104729·n + 13·K:
  reps 1–2 are the referee's runs (imported, with observations recomputed) and reps 3–5 are new. That gives 5 further
  seeds; ≥ 10 was not affordable under the resource cap.
- Seed means: 16.4 of 20 at K = 3 (range 16–17) and 10.2 at K = 2 (range 7–13). Per-plant probability pooled over all
  6 runs: 0.79 / 0.49 / **0.642** (pooled over tiers).
- Comparator = the per-plant probability. Test: exact plant-clustered sign-flip permutation on
  D_t = Σ_K (y − p_ref), with 2^20 patterns and Holm over the 5 models (Table 4).

| model / cond | Δ vs seed mean [plant CI] | p_Holm | session CI |
|---|---|---|---|
| sonnet-5-6 B | +0.158 [+0.03, +0.28] | 0.052 | [+0.10, +0.22] |
| opus-5-6 B | +0.208 [+0.11, +0.31] | 0.0054 | [+0.07, +0.34] |
| opus-5-5 B | +0.158 [+0.02, +0.29] | 0.052 | [+0.14, +0.17] |
| sonnet / opus-5-6 / opus-5-5 A | −0.12 / −0.02 / −0.14 | ≥ 0.13 | |

- The recorded run's position in the seed distribution is reported (see M1).
- The first version's McNemar tests against the recorded run are kept in Table 3, labelled as conditioning on one
  seed and ignoring the plant pairing.
- `sweep_post` (the referee's run, 12/20 and 3/20) is added to Table 2. A random-experiment reference was not run
  (compute).

## M3. Cross-fitted, MC-aware split

- `exp/p2x/control_crossfit.py`: for each game, independent posteriors with independent MCMC seeds, 64 particles
  each. The grid Bayes design is selected on one posterior and scored on another, over all ordered pairs. The
  submitted design is scored on all of the game's posteriors.
- Bootstrap intervals resample tasks (paired with the reference) and, within each game, the posteriors, so they
  include the particle MC error. The mean between-posterior SD of p_sub is 0.028 for players and 0.06–0.07 for the
  reference.
- Particles: 128 per game (192 for 7 reference games), against 64 before. Fewer than the ≥ 256 requested, because of
  the compute cap; stated as a limitation.
- The settling/success matrix is computed with a second-pass cap of 1.5·T_ub + 0.1 s instead of 2·T_ub. This is
  exact for T\* and for the success matrix, since T_s ≤ 1.5·T\* + 0.1 ≤ 1.5·T_ub + 0.1 (argument in the docstring).
- Bias check on the subsample: legacy in-sample 0.728; cross-fitted 0.701; realized success of the selected Bayes
  designs 0.725. For the players the bias is small. For the reference it is larger: 0.66 in-sample vs 0.59
  cross-fitted pooled, because its posteriors are more diffuse.
- **Restated findings** (Table 3, Section 6):
  - Acquisition: `sonnet-5-6` and `opus-5-6` acquire *more* than the reference in both conditions, with intervals
    excluding 0. `opus-5-5` has similar point estimates, but its intervals include 0.
  - The Haiku models are "**not detectably less**", with wide intervals; the wording is changed as requested.
  - Conversion, reasoning only: loses +0.16 (opus-5-6), +0.56 (sonnet), +0.69 (opus-5-5) and +1.69 (haiku-5-5) bits;
    haiku-4-5 is ∞ (undefined).
  - Conversion, with code: sonnet −0.12 [−0.22, −0.03] and opus-5-6 −0.18 [−0.32, −0.07] beat the grid converter;
    opus-5-5 is +0.03 [−0.19, +0.35].
- The per-cell acq/conv columns of the first version (in-sample) are withdrawn from Table 6.

## M4. Clustering, sessions, pre-specification

- Plant-clustered permutation tests and plant-cluster bootstrap CIs for every model-vs-reference comparison.
- Session-cluster bootstrap CIs (sessions resampled within tier cells) are shown in Table 4, with per-session
  successes in `p2b_revision.json`. The text says the inference is about these sessions as much as about the models,
  with 2 sessions per tier cell.
- Section 3 now separates the pre-specified comparisons (model vs model within a cell; A vs B) from the exploratory
  ones (everything vs reference, tier pooling, the split, the anatomy). The abstract and contribution 1 say
  "exploratory" and name the test.

## M5. Stronger references; ceiling

- **ref\*** (Section 2.4, Tables 2 and 4).
- **Decision-aware reference** (`control_ref_kg.py`): a one-step knowledge-gradient / value-of-information rule.
  The one-step posterior is approximated with leave-one-out nearest neighbours over the particles, because exact
  grouping is degenerate with ~3000 outcome cells. The final design is as in greedy_post.
  - It moves the tests below the phase crossover: median −0.38 decades vs +0.26 for the entropy rule, as the paper's
    explanation predicts.
  - It solves **about as many** plants as the entropy rule: per-plant mean 0.667 vs 0.642; 15.3 vs 16.4 of 20 at
    K = 3 and 11.3 vs 10.2 at K = 2.
  - The Discussion now says test placement alone does not explain the models' advantage.
- **Classical model-fit rules at K = 2, 3** (`control_classical.py`): adaptive frequency tests, an FOPDT fit, then
  SIMC, AMIGO PI/PID, ZN, ZN-no-overshoot, TL, and SIMC/IMC with τc/λ shortened until the fitted loop meets GM ≥ 6 dB
  and PM ≥ 45°. The margin routine was checked against the family's (max diff 6e-4).
  - Best result: 4/20 at both budgets.
  - "Out of reach of classical tuning rules" is now backed by these runs; the text says most of their designs are
    stable but too slow or overshooting.
- **Ceiling.** `control_outcomes.py` counts the reachable outcomes over the 11,891 feasible prior plants: one
  frequency test at any of the 33 candidate frequencies reaches 115–2648 distinct outcomes, with entropy 6.28–10.99
  bits, all above 6.07. This replaces the max_q|O_q| argument in Section 2.2. Step tests alone reach 32–230 outcomes
  (0.20–6.55 bits), which is stated.
  - Our counts differ slightly from the referee's 229–2594 / 7.35–10.98, which came from a different frequency set.
    The conclusion is the same.

## M6. Anonymity

- The anonymous build maps all archive paths to neutral prefixes (`campaign/`, `family/`, `paper/`) through the
  macros `\pX`, `\pE`, `\pP`. It drops "pushed to the public repository" (now "published with a verifiable timestamp
  (location withheld)") and replaces "Hermes agent harness" with "an agent harness".
- Companion bib entries have neutral titles ("Companion manuscript I/II/III …"). No repository URL appears.
- The drand round number was not named in the paper. Basenames of scripts remain (e.g. `p2b_figs.py`); the
  supplementary archive will use the same neutral layout.

## Control-engineering comments

1. **Gain window.** Each of the 184 successful designs was scaled by α (Kp, Ki, Kd × α; 49 log-spaced values in
   [0.25, 4]).
   - The success interval spans a median factor of 1.78 (quartiles 1.41–2.52) and is below 2 for 63% of designs.
   - For the featured designs it spans 1.50–1.78.
   - The text now says "roughly a factor of two", reports these numbers, and adds the referee's c06
     crossover-vs-shape caveat.
2. 30–50% → **30–55%**.
3. Bode caption: continuous-time C(jω)G(jω) vs the grader's ZOH/Tustin discretization, which differs visibly only
   above ~10 rad/s.
4. The featured-design rule now says what the code does: the largest min(GM/6 dB, PM/45°). The docstring is fixed.
5. The slow-failure mechanism is qualified to "in these three plants"; the general plot was not added.
6. Crossing rule stated in Section 2.1. Recomputing the margins of all 400 designs on a 30,000-point grid changes
   **0** verdicts (max |ΔPM| 0.07°, max |ΔGM| 0.01 dB).

## Minor issues

1. `verify_all.sh` now keeps the commitment line (`grep` instead of `tail -5`) and runs at nice 19. VERIFY.log was
   re-run: commitment MATCH and answer key MATCH for all five sets. The text says so.
2. Conversion rows with p̄_sub = 0 in some resamples now show "∞ (undef.)" with no interval; explained in the caption.
3. The abstract now gives conversion losses for the strong A models and says "more for the Haiku models".
4. Section 6 says the agreement check validates p_sub, and validates p_Bayes separately by the realized success of
   the selected Bayes designs.
5. Pooled p_Bayes figures are labelled as including the Haiku models.
6. Figure 5 caption: grey markers = the reference's actual design under independent posteriors.
7. Table 1 caption: the K = 1–3 calibration entries pool 30 companion runs and 30 new runs.
8. S2: opus-5-5 B remaining session vs the recorded reference, 4 won / 0 lost, exact p = 0.125.
9. Limitations: reference randomness (seed counts), split approximations (subsample, particles, grid), units of
   inference.

## Related work (verified on the web)

All added to `refs.bib` and cited in the Introduction and Section 2.4:
- Gevers & Ljung, Automatica 22(5) 1986;
- Hjalmarsson, Automatica 41(3) 2005;
- Feldbaum, Dual control theory I, Autom. Remote Control 21(9) 1960;
- Wittenmark, IFAC ACASP 1995 overview;
- Berkenkamp, Schoellig & Krause, ICRA 2016;
- Marco et al., ICRA 2016;
- Howard, IEEE TSSC 2(1) 1966;
- Frazier, Powell & Dayanik, SICON 47(5) 2008;
- Bickford Smith et al., AISTATS 2023 (PMLR 206);
- Åström & Hägglund, J. Process Control 14(6) 2004.

The Åström–Hägglund PID book was already cited. Page numbers we could not verify were omitted (both ICRA papers).
No additional LLM-controller-tuning papers were added.

## Changed files

- Paper: `papers/p2b_control/*.tex` (abstract, intro, task incl. new §2.4 and Table 2, protocol, results incl. new
  Table 4, acq, anatomy, discussion, repro, app tables), `refs.bib`, `companions_anon.bib`, `rev_numbers.tex`
  (generated), `tab_*_rows.tex` (generated), `figs/*`, `NUMBERS.md`, PDFs.
- Scripts and outputs: `exp/p2x/control_ref_seeds.py`, `control_crossfit.py`, `control_ref_kg.py`,
  `control_classical.py`, `control_outcomes.py`, `p2b_revision.py`, `p2b_figs.py` (cross-fitted split, seed-mean line
  in Figure 1); `exp/p2x/revealed/verify_all.sh`, `VERIFY.log`; `exp/p2x/out/analysis/control/{ref_seeds,
  crossfit, ref_kg, ref_sweep}.jsonl`, `{classical, outcomes, gain_window, margins_fine, p2b_revision,
  p2b_numbers}.json`, `kg_prior_bank.npz`, `ref_kg_superseded.jsonl` (4 early runs with a 96-particle look-ahead,
  superseded by 48-particle runs).
