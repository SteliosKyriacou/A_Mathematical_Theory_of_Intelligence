# Round-2 referee report — P2 "Hidden-World Engineering Design: A Benchmark of Information-to-Control in AI Agents"

**Referee focus:** experimental design, statistics, evaluation of AI agents (empirical validity).
**Materials read:** `papers/p2_engineering/*.tex`, `main.pdf`, `NUMBERS.md`, `SPLIT_NOTES.md`; `exp/eng/` (ENG_SPEC, family READMEs, referees, `analyze_r1.py`, `summary_fig.py`, `fluids/{agents,player_conversion,s0}.py`, all `out/*`); `exp/transcripts/` (sessions.json, AUDIT.md, the 16 engineering transcripts); round-1 reports R1–R4 and RESPONSE.md.
**What I ran (read-only on the repo):**
- `summary_fig.py` and `analyze_r1.py` in a throw-away `git clone` (scratch, since deleted). `out/summary.json`, `out/summary.md` and `out/r1_analysis.json` came out **byte-identical** to the committed files.
- A new check, scratch only: for every hydraulics player task I recomputed the consistent set, then the **feasibility of every world in it**, exactly. The sets have 1–984 worlds, so no subsampling was needed. I used the authors' own `s0.grade_sets` over all 36,900 designs. Results are in §5 and drive Major 1–2.
- Recomputations of the instance-level statistics, Wilson intervals, Holm, Poisson–binomial calibration tails, decomposition variants, and session/transcript timing.

I did not modify any repository file except this report. I made no POSTs to referee ports. Disk was checked (219 GB free).

---

## 1. Summary

The paper turns the engineering half of the round-1 combined manuscript into a stand-alone benchmark paper. It has four hidden-world families (logic, control, hydraulics, airfoil). Each comes with a published prior, quantized experiment alphabets, a worst-case information ceiling R_max (via a variable-length chain rule), a blind value s₀, greedy-experiment posterior reference agents, and a commit–reveal release.

The pilot is one model, 16 instances, two arms. Reasoning-only (A) solved 40/80 and code scratchpad (B) 73/80. B was better in 8/8 matched instance pairs (sign test p = 0.008). A posterior-expected "acquisition vs conversion" decomposition attributes A's losses to acquisition in logic and to "both steps" in hydraulics.

The revision fixed most round-1 problems in **framing**:
- worst-case R_max replaces the invalid mean L;
- "same channel and budget available" replaces "information held fixed";
- the instance-level test is primary;
- the references are relabelled;
- the airfoil advantage and s₀ bias direction are disclosed;
- transcripts and an audit are deposited.

The pipeline reproduces exactly, and every number I spot-checked (§6) matches its source.

The new problems are in the **decomposition**, which is now a headline contribution: the abstract's "losses were mostly at acquisition in logic and at both steps in hydraulics", and contribution 2's "unbiased" estimator.
1. **Wrong prior.** In hydraulics, the posterior used for p_Bayes and p_sub is uniform over all 163,800 worlds. It is not the feasibility-conditioned prior that the rules, s₀ and App. D state. This contradicts App. D l.6 and violates the premise of Prop. `prop:unbiased`.
2. **The "Bayes design" is not Bayes.** The reference routine sometimes returns a design that fails on the whole posterior. In one B task the posterior had 2 worlds and the routine scored 0, while the player's design scored 1.
3. **Realized outcomes where a lower-variance estimator exists.** The conversion term uses the realized binary success, although the paper's own unbiased, lower-variance p_sub is available. With the correct prior, A's hydraulics designs have posterior-expected successes summing to 8.74, against 4 realized; the probability of ≤4 under the model is 0.015. The reported 1.29-bit "conversion loss" is therefore mostly a tail draw. With the correct prior and p_sub, hydraulics A is **mostly acquisition (≈0.74 bits) with ≈0.38 bits of conversion**, not "both steps".
4. **No uncertainty is reported** for any decomposition term.

Smaller but real issues:
- "matched the information-greedy reference" is an untested equivalence claim;
- the control-s₀ "bound" of 0.37 bits is not a bound;
- airfoil is still pooled in the headline and in the primary test, although the paper says it does not isolate θ for players;
- effort/compute is under-measured for a contrast the paper interprets as a price of computation;
- the cluster bootstrap over 8 clusters is anti-conservative;
- some release-facing rules text contradicts the paper.

## 2. Recommendation: **Major revision**

The core empirical result, a large and consistent A→B gap on the same tasks with the same channel and budget, is robust. I do not doubt it. It survives the instance-level analysis, the exclusion of airfoil, and every re-analysis I tried (a t-interval on pair differences gives 19–63 points).

The benchmark engineering is careful, and reproducibility is exemplary.

However, the acquisition/conversion decomposition is presented as a contribution (contribution 2, abstract, §6.4, Interpretation, Release "What to report"). In hydraulics it is computed under the wrong prior with a non-Bayes "Bayes design" and a high-variance estimator, and its qualitative conclusion changes when those are fixed. That must be corrected before publication.

The other majors are rewording plus modest reanalysis. No new subject runs are required, except optionally for Major 4.

---

## 3. MAJOR issues

### M1. Hydraulics posterior quantities use the wrong prior and a heuristic "Bayes" design; the decomposition is biased and App. D misstates the method
**Locations:**
- `app_hydraulics.tex` l.6 ("the reference prior for s₀ and all posteriors is the conditioned prior");
- `sec_framework.tex` l.62 ("they are exact in the hydraulics and airfoil families");
- `sec_benchmark.tex` l.76 ("The posterior is exact in hydraulics");
- Table `tab:decomp` (`sec_results.tex` l.94–110) and footnote b;
- `app_hydraulics.tex` l.36;
- code: `exp/eng/fluids/player_conversion.py` docstring and l.43 (`C = AG.ALL_THETA`), `fluids/agents.py` l.3, l.18, l.77–81, l.87.

**What the code does.**
- The consistent set starts from all 163,800 worlds (uniform, *unconditioned*).
- p_post_submitted is the mean success over that set.
- p_post_bayes is the in-sample value returned by `DO.optimise` on at most 800 subsampled worlds, screened on 80, with `coarse=2, top=12`.
- Infeasible worlds (34% of the prior) contribute 0 to every design. So every p is scaled by the feasible fraction f_C of the consistent set.
- s₀ (0.0877) *is* conditioned. Hence Γ̂*(P_τ) = log₂(p̄_Bayes/s₀) mixes two priors.

**What I found (exact feasibility of every consistent world, all 40 player tasks; §5):**
- **Feasible fraction.** Mean f_C is 0.875 for A and 0.942 for B. Some single tasks are far lower: v1 fn09 0.07, v3 fn09 0.50, v4 fn13 0.33.
- **B's apparent shortfall.** B's p_sub = 0.942 < 1 (Table 4), and B's "Bayes" 0.892, are *entirely* infeasible worlds in the posterior. Conditioned, B's submitted designs have posterior success 1.000 on all 20 tasks.
- **The routine fails on tiny posteriors.** In v3 fn02 the consistent set has 2 worlds, both feasible. The player's design succeeds on both (p_sub = 1), and the "Bayes design" routine returns a design with posterior success **0.0**. The routine is not a lower bound "close to" Bayes; it can fail completely.
  - This also invalidates "Re-solved with the posterior-optimal design, A's own data would have succeeded on 9 of its 20 tasks" (`sec_results.tex` l.120). That figure is the routine's output, not the posterior-optimal design's.
- **Footnote b is too narrow.** Footnote b says only B's p_Bayes is a lower bound. The same routine and the same unconditioned prior are used for A. A's acquisition loss is overstated and its conversion understated by the same mechanism.
- **Corrected numbers, A.** Under the conditioned prior, A has p_Bayes 0.567 and p_sub 0.437, against the paper's 0.489 and 0.377. With the paper's own formulas:

  | estimator | Γ̂*(P_τ) | acquisition | conversion |
  |---|---|---|---|
  | as published | 2.48 | 0.96 | 1.29 |
  | conditioned prior | 2.69 | **0.74** | 1.50 (realized s) |

  The realized-s conversion term is itself an artefact (M2). Note that 0.567 is still a lower bound, given the routine's failures.

**Fix.**
- (a) Condition every hydraulics posterior on feasibility. Feasibility of a consistent set is cheap to compute exactly: my run took about 7 minutes for all 40 tasks.
- (b) Replace `posterior_design` for the decomposition with an exact argmax over the 36,900 designs on the (conditioned) consistent set. This is feasible because the sets have ≤1000 worlds. At minimum, take max(routine, submitted design) so that p_Bayes ≥ p_sub holds by construction.
- (c) Recompute Table 4, §6.4 "Hydraulics", App. D l.36, the "9 of 20" claim, and the abstract sentence.
- (d) Correct App. D l.6 and `sec_framework.tex` l.62 to describe what is actually computed.
- (e) Check whether the greedy reference's entropy criterion should also use the conditioned posterior. Its designs are unaffected, since argmax is invariant to adding zero-value worlds up to subsampling, but its experiment choice is not.

### M2. The decomposition estimator is internally inconsistent, high-variance, and reported without uncertainty; the qualitative conclusions do not survive the paper's own lower-variance estimator
**Locations:** `sec_framework.tex` l.57–62 ("Estimating the split"); Table `tab:decomp` and caption; `sec_results.tex` §6.4 and Interpretation (l.139); abstract ("losses were mostly at acquisition in logic and at both steps in hydraulics"); contribution 2 ("a posterior-expected decomposition … that is unbiased over tasks drawn from the prior"); `app_proofs.tex` Prop. `prop:unbiased` and the remark after it.

**The three terms come from three different estimators:**
- **Γ_ref:** the realized binary success of *one* greedy run on the 20 tasks (19/20, 20/20, 19/20, 14/20);
- **Γ̂*(P_τ):** posterior-expected (p_Bayes);
- **Γ:** realized binary success of the agent.

So acquisition = (binary reference) − (posterior expectation), and conversion = (posterior expectation) − (binary agent). Both terms absorb the full Bernoulli noise of n = 20 outcomes. That is why the table has negative losses, which the caption attributes to "sampling noise".

The paper proves that p_sub is unbiased for s with lower variance (Prop. `prop:unbiased`) and tabulates it. It then does not use it for the conversion term.

**Consequences, from the paper's own Table 4 numbers (unconditioned prior):**

| family/arm | conversion as published (realized s) | conversion via log₂(p̄_Bayes/p̄_sub) |
|---|---|---|
| hydraulics A | 1.29 | **0.38** |
| airfoil A | 0.32 | 0.44 |
| airfoil B | −0.25 | +0.14 |
| logic A | 0.05 | 0.00 |

- **Hydraulics A is a tail draw.** Under the conditioned posterior (M1), A's submitted designs have expected successes Σ p_sub,i = 8.74, against 4 realized. The Poisson–binomial probability P(X ≤ 4) = **0.015**; under the unconditioned posterior it is 0.055.
- **The conclusion changes.** The published "1.29 bits of conversion loss" and "A loses at both steps" rest on an outcome in the 1.5% tail of the model the paper itself uses. With the correct prior and p_sub, hydraulics A is ≈0.74 acquisition plus ≈0.38 conversion. That is **mostly acquisition**, the same qualitative picture as logic. The abstract's family contrast ("acquisition in logic, both steps in hydraulics") is not supported.
- **"Unbiased" is overstated.** Contribution 2's "unbiased" applies to p̄_Bayes as an estimator of s*(P_τ), under the true prior with an exact Bayes design. Neither condition holds in hydraulics (M1). The airfoil posterior is under a simulator the players did not have. The log transform and the differences are biased, as the paper half-acknowledges.

**Fix.**
- Define the split on one footing: acquisition = log₂(p̄_Bayes,ref / p̄_Bayes,τ) and conversion = log₂(p̄_Bayes,τ / p̄_sub,τ). Compute the reference's own posterior-expected value on the same tasks, which is possible from its transcripts.
- Report the realized-outcome version only as a check.
- Give instance- or task-bootstrap intervals for each term (n = 20 tasks, 2 instances per arm).
- Add the Poisson–binomial calibration check (Σp_sub against realized) as a diagnostic.
- Reword contribution 2, the abstract and the Interpretation accordingly.
- Label the airfoil decomposition explicitly as "relative to a simulator the players lacked". Its acquisition term is not the players' information acquisition in any operational sense.

### M3. "Matched the information-greedy reference" is an equivalence claim without a margin or test
**Locations:** abstract ("with the scratchpad it matched the information-greedy reference agents"); `sec_intro.tex` l.16 ("to the level of the information-greedy reference"); `sec_results.tex` l.59 ("B matched the information-greedy reference in every family (ε_ref = 0.96–1.02)"), l.139; `sec_discussion.tex` l.17 ("at the level of hand-built information-greedy agents").

**Why this is a problem.**
- Round-1 R2 M5 made exactly this point for Wordle ("converts at the rate of the solver"). The response fixed it there with a TOST statement, but the same construction survives here.
- Each family has n = 20 tasks. B's ε_ref intervals are wide (airfoil 0.76–1.08). They are task-level and ignore clustering.
- They also treat Γ_ref as known, although it is a single realized run of 20 Bernoulli outcomes. Logic random got a lucky 17/20, against 64/100 when reseeded, which shows how much one run can move.
- In airfoil B is 13/20 against the reference's 14/20, with a reference that holds the grading simulator.

**Fix.**
- Say "comparable to; no detectable difference on 20 tasks (B ≥ reference in three families, 13 vs 14 in airfoil)".
- Or pre-specify a margin and report a non-inferiority/TOST test with the reference's sampling variability included. For example, use the prior-MC reference success where it exists (logic 0.948; control pooled 0.963; hydraulics calibration 0.975).

### M4. The A–B contrast is interpreted as a price of computation, but computation and effort are under-measured, and A's computation is capped by a harness setting
**Locations:** `sec_protocol.tex` l.4 ("extended reasoning at the harness's medium effort setting"); Table `tab:effort` and §6.3; Interpretation (`sec_results.tex` l.139: "evidence that the price of computation Δ_T … is large for this model reasoning without tools"); `sec_release.tex` "What to report"; `exp/transcripts/sessions.json`.

**Problems.**
- **B's computation is unmeasured.** B ran large compiled computations: C Monte Carlo samplers, an OpenMP solver over all 163,800 worlds × 36,900 designs, and background jobs (v3 polled a precompute log for over an hour, at `sleep 400` intervals). The effort table reports only wall-clock "active minutes" and output tokens. CPU-time, cores (v3 checked `nproc`), and program-side compute, i.e. the *computation* the contrast is about, are not reported.
- **A's computation is capped.** A's computation is bounded by the per-turn reasoning budget of "medium effort". A reasoning-only arm at high/maximal effort is the natural control for "reasoning without tools". Without it, the gap mixes "no tools" with "a reasoning budget chosen by the experimenter".
- **The reasoning metadata is contradictory.** `sessions.json` records `reasoning_tokens: 0` for all 16 sessions, yet the paper says A's "arithmetic happened in its reasoning". Reasoning summaries are present in the transcripts. Either reasoning tokens are folded into `output_tokens` (then say so) or they are uncounted (then the output-token comparison in Table 3 is not interpretable).
- **Context tokens are omitted.** Input and cache-read tokens differ by an order of magnitude: v1/v2 13.1M/12.9M cache reads against v3 1.3M. They should be reported if cost is part of "effort", as §7 recommends.

**Fix.**
- Report CPU-seconds (or core-minutes) of B's processes. Many are recoverable from the transcripts' process logs and timings; otherwise state that they are not recoverable.
- Report total tokens including context.
- Clarify how reasoning tokens are counted.
- Reword the Interpretation to "consistent with a large Δ_T at this reasoning setting". Add a limitation, or run a small high-effort A arm (e.g., the two hydraulics pairs).

### M5. Airfoil still enters the headline and the primary test on equal terms, and an uncounted cross-task feedback channel exists there
**Locations:** abstract (40/80 vs 73/80; sign test over 8 pairs); `sec_results.tex` l.52 (primary test includes the airfoil pairs), l.139 ("50% to 91%"); `sec_benchmark.tex` l.30, l.80 ("for them, airfoil is not an instance in which only θ is unknown"); `sec_discussion.tex` Airfoil bullet; `exp/eng/airfoil/referee.py` l.103 (submission "reports … the unquantized Cl, Cd, Cm … and reveals the task's theta").

**Problems.**
- **Partly resolved round-1 item.** Round-1 R2 M8 asked to separate airfoil from the "price of computation" pool or give the players the table. The response added a without-airfoil test (6/6, p = 0.03) but kept the pooled numbers as the headline and the 8-pair test as primary. The paper itself says airfoil does not isolate θ for players, and 6/20 of its tasks are unwinnable by construction.
- **Feedback channel.** After each submission the airfoil referee returns the *unquantized* XFOIL Cl, Cd and Cm of the submitted design at the true condition, together with θ. For players who lack the simulator, this is a training signal about the grading simulator. It is not in R_max, which is fine under the stated framework where the simulator is known, but it is exactly the unknown that matters in airfoil. It makes the 10 tasks within an airfoil instance order-dependent and non-exchangeable. Control and hydraulics also reveal the true world after submission; there it is harmless, because worlds are independent and the simulator is specified.

**Fix.**
- Make the three-family analysis (6/6 pairs; A 30/60, B 60/60) at least co-primary in the abstract, or report both with equal prominence.
- Disclose the post-submission feedback in airfoil and discuss order effects; a per-task-position check is possible from the logs.
- For future task sets, condition airfoil specifications on feasibility, as hydraulics does, and withhold unquantized metrics until the end of the session.

### M6. The s₀-bias "bound" for control is not a bound, and the round-1 item is presented as resolved
**Locations:** `sec_benchmark.tex` l.64–65 ("the upper end of the CI would lower every Γ by 0.37 bits"); `sec_discussion.tex` l.10 ("the sensitivity analyses … bound the effect at about 0.37 bits in control"); `exp/eng/control/out/s0.json` (`s0_note`).

**Problems.**
- **The CI covers the wrong quantity.** The 95% CI 0.0116–0.0192 is the sampling interval for the held-out success of the *selected grid design* (n_B = 3964). It does not cover the restriction bias, i.e. the supremum over the continuous PID space minus the grid optimum. The only evidence on that is "coordinate refinement from the top-10 grid neighbours did not improve", which is weak.
- **The JSON note is wrong too.** It says the true supremum "lies between" the held-out and in-sample values. That is also unjustified: an off-grid design can exceed the in-sample grid maximum.
- **Why it matters.** The A–B difference cancels s₀, but every absolute Γ, ε_ref and Γ/R_max in control depends on it. So does the release's contamination certificate, where an underestimated s₀ produces spurious certificates.

**Fix.**
- Call 0.37 bits "sampling uncertainty of the selected design's value", not a bound on the bias.
- Either run a real continuous optimiser (multi-start Nelder–Mead or CMA-ES over (K_p, K_i, K_d, T_f) on the selection half, evaluated on the held-out half) or state the restriction bias as unquantified.
- Give a sensitivity line, e.g. "if s₀ were 2× larger, every Γ falls by 1 bit and ε_ref changes to …".
- Correct `s0_note`.

---

## 4. MINOR issues

1. **The cluster bootstrap over 8 clusters is anti-conservative** (`sec_protocol.tex` l.17; `sec_results.tex` l.52; `analyze_r1.py` l.90–93). The percentile bootstrap with 8 clusters gives 25–60 points. A t-interval on the 8 pair differences gives **19–63** (mean 41.25). Report a t-based or sign-flip permutation interval instead, or alongside.
2. **The sign test is at its floor.** With 8 pairs, the minimum attainable two-sided p is 0.0078. State this, so readers do not read p = 0.008 as a measure of effect size. Note also that the without-airfoil test (6 pairs) cannot go below 0.031.
3. **Holm is applied to a test that ignores clustering** (`sec_results.tex` l.55). Holm cannot repair the McNemar tests' invalid independence assumption. Label them descriptive. If they are kept, define the Holm family explicitly; the instance-level with/without-airfoil tests are also two looks.
4. **ε_ref intervals** (Table 2; `analyze_r1.py` l.115) divide the agent's task-level Wilson Γ interval by a fixed Γ_ref. Say that the interval ignores clustering and the reference's sampling variability.
5. **The rules contradict the paper on L_used.** The hydraulics rules served to players say the response reports "the worst-case information (bits) your answers so far can carry about the world (sum of log2 outcome counts)" (`fluids/referee.py` l.117–118). Control and hydraulics responses carry a `leakage_bits_used` field. The paper (§3.2) says this sum is *not* a valid bound. The README's "verbatim rules" are part of the release, so fix the text, version it, and note the change in the paper.
6. **The released hydraulics rules say "The task instances … are not published anywhere"** (`fluids/referee.py` l.102). This is now false (answer keys published, §7). Update the release's rules text for public sets.
7. **Disclosure (i): skills deletion.** h4's skill was created at 18:20:47 and the hydraulics batch was dispatched at 18:21:43, 56 s later. The paper asserts deletion in between, but the deposited evidence for it is not cited. The system-prompt SHA-256 is identical for all 16 sessions (`sessions.json`), which supports that v1–v4 saw the same skill index as e1. State this as the evidence, and give the deletion time if logged.
8. **Logic s₀ description is inconsistent.** `sec_benchmark.tex` l.61 says s₀ = 0.001397 is the held-out estimate. `logic/README.md` l.83–85 says 0.001397 is the whole sample and 0.001398 the held-out half. Harmonize.
9. **Hydraulics s₀ CI** reflects only the feasibility-fraction uncertainty from the 6000-world screen. Feasibility is cheap to compute exactly over all 163,800 worlds: I did all consistent sets in minutes, and the full space is about 3 s per 40 worlds, roughly 3.5 h total. Doing so removes the CI and also gives the exact conditioned support for R_max (≈16.7 bits).
10. **Fig. 2 mixes two quantities in the airfoil "ceiling" line** (`sec_results.tex` l.44 caption). For airfoil the dashed line is the realized feasibility of the 20 drawn worlds (14/20), not the R_max ceiling, which is 1. Draw them separately.
11. **The figure regeneration path does not match.** `summary_fig.py` writes `paper/figs/eng_summary.pdf` (the combined paper), not `papers/p2_engineering/figs/`. P2's figures are copies (SPLIT_NOTES "Open items"). Point the script or `sec_repro.tex` at the P2 path. `eng_control_s_vs_K.pdf` still uses raw legend labels.
12. **Overstated A–B difference in airfoil prose.** "B 0.50 of 0.55" (`sec_results.tex` l.123) compares p_sub with p_Bayes, both under a table neither arm had. Under p_sub, A 0.46 and B 0.50 are close, which matches the non-significant McNemar. Fine, but avoid "acquisition" language there (M2).
13. **Logic plug-in posterior.** 917,340 singletons among 3.74×10⁸ accepted draws give a Good–Turing missing mass of about 0.25%. p_Bayes for B (0.989) is a plug-in posterior mode probability. State it as "well approximated (plug-in)", not "exact", wherever the decomposition is discussed.
14. **Table 4 caption, footnote b, is wrong for both arms.** It says B's own designs "score higher" because the routine is a lower bound. In fact B's designs score 1.000 under the conditioned posterior; the shortfall is infeasible worlds (M1).
15. **"No subject loaded any skill"** is supported by the audit. Add that the B instances' `execute_code` and deferred `tool_call` uses were all `process_manage` or local subprocesses (I checked: e3, h3, v3, v4), since `execute_code` exposes web tools in this harness.
16. **Unwinnable airfoil tasks reduce power** (6/20). The "13 of 14 winnable" statistic conditions on the realized θ. It is the same for both arms, so it is fair, but say it is an ex-post conditioning.
17. **Introduction l.6 overstates.** "The only thing an agent does not know is θ" is contradicted for airfoil a few lines later. Qualify it in place.

---

## 5. New analysis: exact feasibility of the hydraulics posteriors

The script (scratch only; it uses only repository functions) did the following:
- replayed each player's (query, reading) history from `fluids/data/referee_log.jsonl`;
- filtered all 163,800 worlds with `world.observe`;
- graded every consistent world against all 900 upgrade sets × 41 speeds with `s0.grade_sets`;
- set f_C = fraction of feasible consistent worlds.

Because infeasible worlds give 0 for every design, conditioned p = unconditioned p / f_C.

| arm | mean f_C | p̄_Bayes (paper → conditioned) | p̄_sub (paper → conditioned) | Σp_sub (cond.) vs realized | P(X ≤ realized) |
|---|---|---|---|---|---|
| A (v1, v2) | 0.875 | 0.489 → 0.567 | 0.377 → 0.437 | 8.74 vs 4 | 0.015 |
| B (v3, v4) | 0.942 | 0.892 → 0.950 (max with p_sub: 1.000) | 0.942 → **1.000** | 20.0 vs 20 | — |

Notable tasks:
- v3 fn02: consistent set of 2 worlds, both feasible; p_sub = 1.0 and routine "Bayes" = 0.0.
- v3 fn09, v4 fn13: f_C = 0.5 and 0.333, exactly equal to the published p values.
- v1 fn09: f_C = 0.07.

Airfoil calibration check under the exact table:
- A: Σp_sub = 9.18 vs 10 realized (P(X ≥ 10) = 0.44);
- B: Σp_sub = 9.94 vs 13 realized (P(X ≥ 13) = 0.10).

In airfoil B over-performed its posterior expectation, consistent with the players' own models carrying information the table-based posterior does not credit.

---

## 6. Numbers spot-checked against outputs / NUMBERS.md (✓ = matches)

| # | paper value (location) | source | status |
|---|---|---|---|
| 1 | Instance pairs A 7,6,6,7,3,1,5,5 / B 10,10,10,10,10,10,7,6 (§6.2) | `r1_analysis.json` instance_level | ✓ |
| 2 | Sign p = 0.008, Wilcoxon 0.008, MW 0.002, paired t 0.003 | same | ✓ (0.0078/0.0078/0.0019/0.0031) |
| 3 | Pooled diff 41 pts, cluster CI 25–60 | same | ✓ (anti-conservative; minor 1) |
| 4 | Excl. airfoil 6/6, p = 0.03, A 30/60 B 60/60 | instance_level_excl_airfoil | ✓ |
| 5 | Holm McNemar 0.047/0.047/1.2e-4/0.38; discordant 7/7/16/4 vs 0/0/0/1 | mcnemar_family_holm; summary.json | ✓ (recomputed Holm by hand) |
| 6 | R_max 16 / 115.5 / 17.3 / 7.8 | families.*.R_max_bits; alphabets 83×36, 243, 16, 62 verified in referee rules | ✓ |
| 7 | Γ_ref 9.41 / 6.07 / 3.44 / 2.93 | Gamma_star_ref | ✓ |
| 8 | ε_ref A 0.94/0.90/0.35/0.83; B 1.01/1.00/1.02/0.96 | eps_ref | ✓ |
| 9 | Γ/R_max refs 0.588/0.053/0.198/0.376 | reference.eta_max | ✓ |
| 10 | Wilson 13/20 (0.43–0.82), 4/20 (0.08–0.42), 10/20 (0.30–0.70), 20/20 (0.84–1) | recomputed | ✓ |
| 11 | Decomp. logic A 0.674/0.674, 0.49/0.05; hydraulics A 0.489/0.377, 0.96/1.29; airfoil A 0.623/0.459, 0.17/0.32; B 0.549/0.497, 0.35/−0.25 | per_condition | ✓ numerically; method flawed (M1–M2) |
| 12 | Active minutes 7.1/7.1/17.6/72.5 … 4.5/3.2/8.0/4.4; ratios 2.5–10× logic, 2.2–3× ctrl/hyd | r1_analysis instances; sessions.json | ✓ |
| 13 | Output tokens 32.3k … 21.0k | sessions.json | ✓ (but reasoning_tokens = 0; M4) |
| 14 | A tool calls 68–171 | AUDIT.md | ✓ |
| 15 | Median consistent worlds 222–538 (A), 1–2.5 (B) | player_conversion.json (537.5, 222, 2.5, 1) | ✓ |
| 16 | Hydraulics p_post submitted 0.40/0.35 vs Bayes 0.50/0.48; "9 of 20" | player_conversion.json (4 + 5) | ✓ numerically; "posterior-optimal" incorrect (M1) |
| 17 | Logic I 11.3/10.3/12.2/11.2; query eff 0.81/1.00; gates 2.4/2.1/6.3 | logic/out/ai_report.md | ✓ |
| 18 | e2 near-ties ≤0.004 | ai_per_game.csv (via NUMBERS) | ✓ |
| 19 | Logic K = 4 greedy Γ = 3.91 | log₂(0.021/0.001397) = 3.910 | ✓ |
| 20 | Control s₀ 0.0149 (0.0116–0.0192); 0.37 bits | control/out/s0.json; log₂(0.01915/0.01488) = 0.367 | ✓ numerically; interpretation wrong (M6) |
| 21 | Hydraulics s₀ 0.0877 (0.0862–0.0894); excluded set 0.058 (Wilson 0.066) | fluids/out/s0.json | ✓ |
| 22 | Airfoil Γ_ref 2.93, blind −0.87; p_bayes 0.56/0.68/0.47/0.62; p_post 0.46/0.45/0.42/0.58 | airfoil/out/ai_analysis.md; recomputed | ✓ |
| 23 | Airfoil winnable A 10/14, B 13/14; fails cd 5/5/3/4 (+1 cm) | summary.json; ai_analysis.md | ✓ |
| 24 | Skills created after airfoil ended; hydraulics after control (§6.6 i) | h3 18:20:00, h4 18:20:47; airfoil last end 18:02:47; v-batch 18:21:43 | ✓ (evidence for deletion thin; minor 7) |
| 25 | Hydraulics blind 3/20, Γ 0.77; random K = 8 10/40 | fluids/out/analysis.json | ✓ |
| 26 | Regeneration of summary.json/md and r1_analysis.json | clean clone run | ✓ byte-identical |

**Traceability verdict:** 26/26 match their sources, and NUMBERS.md is accurate. The problems are in method and interpretation (M1–M6), not transcription.

---

## 7. Status of relevant round-1 issues

| round-1 item | status in P2 | comment |
|---|---|---|
| R3 M1 / R1 M7.1: invalid mean-L bound | **Resolved** | Worst-case R_max via the tree chain rule; L_used descriptive only. The referee rules still call the sum "worst-case information" (minor 5). |
| R1 M7.2 / R2 M7: "information held fixed" | **Resolved** (wording) | "Same channel and budget available"; premise stated. |
| R2 M7: instance-level statistics | **Resolved**, with caveats | Sign test primary; the cluster bootstrap with 8 clusters is anti-conservative (minor 1). |
| R2 M7: effort/time reported | **Partly** | Wall-clock and output tokens only; no compute or CPU, no context tokens; reasoning-token accounting unclear (M4). |
| R2 M7 / minor 7: posterior-expected decomposition for all families | **Partly; new error introduced** | Implemented, but hydraulics uses the wrong prior and a failing "Bayes" routine; the conversion term uses realized outcomes; no CIs. The "both steps" conclusion does not survive (M1, M2). |
| R2 M7: contradictory "conversion in every family" summary | **Resolved, but replaced by an unsupported family contrast** | M2. |
| R2 M8: reference relabelled | **Resolved** | |
| R2 M8: airfoil fairness / separation | **Partly** | Disclosed, excl.-airfoil test added; still pooled in the headline and primary test; feedback channel undisclosed (M5). |
| R2 M8: direction of s₀ bias | **Partly** | Direction stated; control "bound" incorrect (M6). |
| R2 M8: unwinnable airfoil tasks | **Partly** | Disclosed and "winnable" statistics given; no fix proposed for future sets (M5). |
| R2 M6: deposit prompts/transcripts, audit, model id | **Resolved** | Audit verified (process_manage only; no external hosts). Sandboxing remains future work (disclosed). |
| R2 M6: study-describing skill | **Resolved** (disclosed) | |
| R2 M5 (analogue): equivalence claims need a margin | **Not resolved for engineering** | "Matched the reference" (M3). |
| R2 minor 8/9: ground-rule breaks, v3 after v4, scratch isolation | **Resolved** | |
| R2 minor 10: plug-in entropy wording | **Resolved** | |
| R2 minor 11: η demoted | **Resolved** | ε_ref plus ceiling ratio. |
| R2 minor 15 / R3 M3: public keys, private seeds | **Resolved** | commit_seed.py; rules text still says "not published" (minor 6). |
| R3 M2: continuous Θ (control) | **Resolved** | Prop. `prop:general`; s₀ stated as a lower bound. |
| R3 minor 12: XFOIL build recipe | **Resolved** | |
| R4 M12: single model, few instances | **Not resolved** (acknowledged limitation) | Acceptable for a pilot if claims are scoped. |

---

## 8. Strengths

- **A well-posed benchmark template.** Published prior, finite alphabets, a fully specified simulator, binary success, and design principles stated explicitly. The "why the world must be hidden" argument (§3.5) is a clean conceptual contribution.
- **Correct worst-case ceilings.** The variable-length chain rule is applied correctly, with the world-count cap. The paper is explicit that L_used is not a bound.
- **Exemplary reproducibility.** Every cross-family number regenerates byte-identically from deposited logs and transcripts. Answer keys are public, and a commit–reveal protocol is provided.
- **Simulator validation against external references** (EPANET 2.2, NACA wind-tunnel data, Lean-verified circuit checker with a differential test).
- **Transparent disclosure.** Player-created skills, the study-describing skill in the index, ground-rule deviations and v3-after-v4 ordering are all disclosed. The programmatic transcript audit checks out on inspection.
- **The main empirical finding is robust.** The scratchpad advantage on identical tasks, channel and budget, is large and consistent across instances and families.
- **Honest scope statements** (pilot, one model, post-hoc statistics, instruction-only enforcement).

---

### Final answer
**Recommendation: Major revision.**

**Major issues:**
1. Hydraulics posteriors (p_Bayes, p_sub) use the unconditioned prior and a heuristic "Bayes" routine that can score 0 where the player scores 1. This contradicts App. D and biases the decomposition toward acquisition.
2. The decomposition mixes realized and posterior-expected estimators and has no CIs. With p_sub and the correct prior, hydraulics A is mostly acquisition (≈0.74 vs 0.38 bits), not "both steps"; the 4/20 realized is a P = 0.015 tail draw.
3. "B matched the information-greedy reference" is an untested equivalence claim (n = 20; wide ε_ref CIs that ignore reference noise and clustering).
4. The "price of computation" interpretation is under-measured: no CPU/compute for B, A capped at medium reasoning effort, reasoning_tokens = 0 in the metadata, no context tokens.
5. Airfoil, which by the paper's own account does not isolate θ, stays in the headline and primary test. Its referee leaks unquantized Cl/Cd/Cm after each task, an undisclosed cross-task simulator-learning channel.
6. The control s₀ "bound at about 0.37 bits" is a sampling CI of the selected grid design, not a bound on the restricted-design bias.
