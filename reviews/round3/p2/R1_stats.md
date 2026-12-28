# Round-3 referee report — P2 "Hidden-World Engineering Design Tasks: Measuring How AI Agents Turn Experiments into Working Designs"

**Referee focus:** statistics, AI-agent evaluation, numerical verification (TMLR).
**Materials:** `papers/p2_engineering/*.tex`, `main.pdf` and `main_submission.pdf` (both rebuilt from the current sources; the PDF text matches the .tex), `NUMBERS.md`; `exp/eng/` (`analyze_r2.py`, `effort_r2.py`, `ladders_r2.py`, `fluids/decomp_exact.py`, `fluids/ladder.py`, `airfoil/feedback_r2.py`, `control/s0_continuous.py`, `logic/ladder.py`, all `out/*`); `exp/transcripts/*.jsonl`; reviews and responses for rounds 1 and 2.

**What I re-ran.** I used a scratch `git clone` at HEAD `d9a4409` with `.venv` symlinked, and deleted it afterwards. Nothing in the repository was modified except this report, and I made no requests to referee ports.

| script | time | result |
|---|---|---|
| `summary_fig.py` | — | `out/summary.json` and `out/summary.md` **byte-identical** |
| `analyze_r1.py` | — | `out/r1_analysis.json` byte-identical |
| `effort_r2.py` | — | `out/effort_r2.json` byte-identical |
| `analyze_r2.py` | 11 s | `out/r2_analysis.json` byte-identical |
| `airfoil/feedback_r2.py` | — | `out/airfoil_feedback.json` byte-identical |
| `ladders_r2.py` | 3 s | `out/ladder_summary.json` byte-identical |
| `fluids/decomp_exact.py players` | ≈25 min | all 40 player rows reproduce the committed `decomp_exact.json` to ≤1.1×10⁻¹⁶ |

- The two regenerated figure PDFs differ from the committed ones only in `/CreationDate`.
- The committed `decomp_exact.json` was "rebuilt from the log", but the direct run gives the same numbers. It also gives the field that the log lacked: with A's own data, the exact Bayes design succeeds on the true world in 11 of 20 hydraulics tasks (B: 20/20).

**Independent recomputations (scratch Python):**
- Newcombe intervals by hand;
- every cell of Table `tab:decomp`, recomputed from its p̄ columns;
- a paired task bootstrap of acquisition − conversion for hydraulics A;
- per-instance decomposition terms;
- Γ per USD and per minute, from `effort_r2.json` and `summary.json`;
- ladder brackets, from `ladder_summary.json`;
- noisy-tier R_max;
- a direct reading of the airfoil transcripts after each player's first submission.

---

## 1. Summary

The revision makes the corrections round 2 asked for, and in the right way.
- **Hydraulics decomposition.** It now uses the feasibility-conditioned posterior with an exhaustive Bayes design over all 36,900 designs, and I reproduced it exactly.
- **One footing.** All three terms are on the posterior-expected scale, with a separate luck term and a Poisson-binomial check.
- **Intervals.** Task-bootstrap intervals are given.
- **Comparison with the references.** The "matched the references" claim is replaced by Newcombe intervals.
- **New material.** An effort/cost table and budget ladders have been added.
- **Conclusions.** The headline conclusions follow from the data:
  - **Instance-level contrast.** The large A→B contrast is robust (8/8 and 6/6 pairs; mean difference 0.41, t-CI 0.19–0.63).
  - **"Mainly acquisition".** This holds in logic and hydraulics. In my paired bootstrap, hydraulics acquisition − conversion = 0.31 bits (95% CI 0.07–0.56; positive in 99.5% of resamples), and both A instances individually show acquisition > conversion (v1 0.55 vs 0.37; v2 0.93 vs 0.50).

The problems that remain are concentrated in the **new material added in round 2**: the airfoil feedback analysis, the effort/cost paragraph, the tiers section and two captions. Several of these are factual errors, i.e. statements contradicted by the repository's own outputs or transcripts:
1. **Airfoil feedback.** The screen in `feedback_r2.py` never examined the two scratchpad players. Player w4 demonstrably used the revealed XFOIL values, although the paper says it did not. "Not higher for any player" is false for w1.
2. **Γ per minute.** The per-minute claim is false for hydraulics, and §8 contradicts itself in the same sentence.
3. **Core-hour bound.** The "upper bound" of 78 core-hours is not an upper bound, because background processes ran outside foreground tool calls.
4. **Posterior-success pairs.** "B beat A in all eight pairs on mean posterior success" is false for one airfoil pair and undefined for the two control pairs.
5. **Hydraulics reference.** "With the exact Bayes design the same experiments give 20/20" is false. The 20/20 comes from a different greedy run. On the round-1 experiments, task fn02 still has a two-world posterior with p_Bayes = 0.5.
6. **Tiers.**
   - The noisy-logic tier is not served by the released referee.
   - Airfoil K = 1 is called a binding-budget tier where the certificate is informative, but there the ceiling is 1.
   - "Within 0.01 bits" should be 0.025.
   - "Optimal at K ≥ 2" is unproven at K = 2.

None of these needs new model runs. Except for the feedback re-screen (a script fix plus reading two transcripts), all are text or caption corrections. They do not change the main conclusions. They should not go to print, though, because each one is a claim a reader can check against the deposited outputs and find wrong.

## 2. Recommendation: **Minor revision** (accept once the must-fix items below are done)

**Why the core is sound:**
- The primary inference is instance-level and honest about its floor.
- The decomposition is now correctly defined, exactly computed, reproduced, and given intervals.
- The equivalence language is softened.
- Airfoil is secondary everywhere.
- The limits of the pilot (one model, uncontrolled computation, saturation, no AI results on the tiers) are stated plainly.

**Why not accept as is.** About a dozen specific sentences, captions and one analysis script contradict the repository. For a paper whose selling point is that "all numbers are traced", these must be corrected. In particular:
- the airfoil feedback paragraph rests on a screen that silently skipped half the players;
- the cost-normalization paragraph states the opposite of its own example.

This is the third round. I do not request further analyses beyond those listed.

---

## 3. MUST-FIX issues

### MF1. The airfoil cross-task feedback analysis is wrong: w4 used the revealed values, the screen skipped both B players, and the "no player improved" statement is false
**Locations:**
- `sec_results.tex` §6.4 ("Two of the four players used the revealed values … we found no use by w2 (A) or w4 (B)", "success in the second five was not higher than in the first five for any player");
- `sec_discussion.tex` Limitations, Airfoil bullet ("a cross-task signal that two scratchpad players used"), which contradicts §6.4 (w1 is an A player);
- `NUMBERS.md` ("airfoil feedback use w1, w3");
- `exp/eng/airfoil/feedback_r2.py` (`CONFIRMED`, first-submit detection).

**Evidence:**
- **The screen skipped both B players.** `feedback_r2.py` locates the first submission as the first message containing the string `/submit`. The B players submitted through their own shell wrappers (`./q.sh submit …`), so for w3 and w4 `idx0 = None` and the loop `if idx0 is None or i <= idx0: continue` skips **every** message. Consequently `airfoil_feedback.json` reports `n_hits_after_first_submit = 0` for both. The "not detected" verdict for w4 therefore rests on a screen that never ran.
- **The sibling output flags w4.** The repository's other screen (`out/effort_r2.json` → `airfoil_feedback`) reports `turns_using_revealed_values`: w1 0, w2 0, w3 1, **w4 5**.
- **The transcript confirms use.** In `w4.jsonl`, msg 18 is w4's first submission. It reveals Cd 0.0071, Cm −0.0515 and θ = (δ 1.5°, Re 2.5×10⁶, N_crit 4) for af11. In the very next turn (msg 19), w4 writes "I'm checking my model against an XFOIL calibration point: the 2410 airfoil at Re 2.5e6, N4, cl 0.594, where XFOIL gives Cd 0.0071, and my model gave 0.0084, about 18% high … scaled by 0.90 … I was too conservative on pitching moment". Msgs 25 and 33 recalibrate again from later submissions (drag ratios 0.81 and 0.76; camber term 0.90). This is the same kind of use the paper credits to w1 and w3.
- **The per-player halves are wrong.** By the paper's own file, w1 went 2/5 → **3/5**. Only the A-condition pool fell (6/10 → 4/10).

**Fix:**
- Detect the first submission from the referee log timestamps (already loaded as `first_ts`) or from tool outputs containing `"theta"`.
- Re-screen and read w3 and w4.
- Report that three of four players (w1 A; w3 and w4 B) used the revealed values.
- Replace "not higher … for any player" with the per-player halves (w1 2→3, w2 4→1, w3 4→3, w4 4→2) and the pooled halves.
- Harmonize the Limitations bullet, `NUMBERS.md` and `CONFIRMED`.

The conclusion that airfoil is secondary stands, and is if anything strengthened.

### MF2. The per-minute cost claim is false for hydraulics, and §8 contradicts itself
**Locations:** `sec_results.tex` "Effort and cost" ("per wall-clock minute, A delivered more in every family"); `sec_tiers.tex` "Cost-normalized efficiency" ("less per minute in every family (for example 0.40 against 0.36 bits per minute in hydraulics …)").

**Evidence.** `r2_analysis.json` → `cost_normalized.fluids` gives B 0.401 bits/min and A 0.359. B delivered *more* control per minute in hydraulics, and the sentence's own example shows it.

**Fix.** "A delivered more control per minute in logic, control and airfoil; B slightly more in hydraulics (0.40 vs 0.36)." Also adjust `NUMBERS.md`.

### MF3. The "upper bound" on B's CPU time is not an upper bound
**Location:** `sec_results.tex` "Effort and cost" ("B's CPU time is at most 16 times its foreground tool time (about 78 core-hours …), an upper bound"); `NUMBERS.md` ("16 × 291 fg. minutes").

**Evidence.** B started background processes that ran while no foreground tool call was active. `effort_r2.json` gives background-lifetime upper bounds of 131 min for e4 (wall 72.5 min, foreground 69.9 min), 277 min summed over v3's 5 processes, and 22 min for h3 (foreground 19.1 min). A process running between tool calls consumes CPU that 16 × foreground time does not count. The script itself states the valid bound in its docstring and JSON note ("core-minute upper bound = 16 × wall minutes"), and its `core_minutes_upper_bound_16cores` fields sum to 5,263 core-minutes ≈ **88 core-hours** for the eight B instances.

**Fix.** Use 16 × session wall time (≈ 88 core-hours), or 16 × (foreground + non-overlapping background lifetime), and say which.

### MF4. "B beat A in each of the eight matched pairs … on mean posterior success" is false or undefined
**Location:** `sec_results.tex` §6.2 "Main comparison", first sentence.

**Evidence:**
- **Control.** No posterior is computed in control (the paper says so itself), so 2 of the 8 pairs have no posterior success.
- **Airfoil pair 1.** For (w1, w3), `r2_analysis.json` per-instance values give p̄_sub A 0.464 > B 0.418, and p̄_Bayes 0.564 > 0.474.
- **Where it holds.** B beats A on posterior success in the 4 logic and hydraulics pairs and in the w2/w4 pair.

**Fix.** Delete "and on mean posterior success", or restrict it to "in the four logic and hydraulics pairs".

### MF5. The hydraulics reference: the "same experiments give 20/20" claim is false, and two different greedy runs are mixed
**Locations:** Table `tab:results` caption ("with the exact Bayes design … the same experiments give 20/20"); `sec_tiers.tex` Results ("With the exact Bayes design the hydraulics reference solves all 20 official tasks at K = 8, against 19 with the round-1 design routine"); Table `tab:decomp` (p̄_ref = 0.975).

**Evidence:**
- **Round-1 run.** The decomposition's reference is the round-1 greedy run (`data/refs.jsonl`). On fn02 at K = 8 it leaves **2 feasible worlds**, with exact p_Bayes = 0.5, and the exact Bayes design **fails** on the truth (`decomp_exact.json` → `greedy_official`, fn02: `consistent 2, p_bayes_cond 0.5, bayes_design_success_on_truth false`). With the same experiments and the exact design, the realized score is therefore still 19/20 (posterior-expected 19.5).
- **Ladder run.** The 20/20 in `fluids/out/ladder.json` comes from a *new* greedy run whose experiments differ (fn02 is already down to 1 world at K = 7).
- **What follows.** The improvement is due to different experiment sequences, not to the design routine.

**Fix:**
- Correct both sentences, e.g. "a re-run of the greedy reference with the exact design solves 20/20; the round-1 experiments leave fn02 with a two-world posterior (p_Bayes = 0.5)".
- State which run defines p̄_ref in Table `tab:decomp`, and give the sensitivity: with the re-run reference p̄_ref = 1.0, acquisition for A becomes log₂(1/0.586) = 0.77 bits, so the conclusion is unchanged.

### MF6. The tiers section overstates what is served, what binds and what is optimal
**Locations:** `sec_tiers.tex` (Harder tiers; Results); `sec_framework.tex` "What the ceiling does and does not do"; `sec_intro.tex` contribution 2.

**(a) Noisy logic is not served by the released referee.**
- *Claim:* "We define four tiers …; each is served by the released referees".
- *Evidence:* `logic/referee.py` serves rules stating that a query "returns the single bit f(x) (exact, noise-free)", and no noise option exists in any referee or in `refauth.py`. The noisy tier exists only as a simulation in `logic/ladder.py` (`_noisy_job`).
- *Fix:* implement an `MTI_LOGIC_NOISE=ε` option (with rules text and R_max), or say "calibrated in simulation; referee support not yet released".

**(b) Airfoil K = 1 is not a binding-budget tier.**
- *Claim:* airfoil K = 1 is listed with "Here the certificate lemma is informative".
- *Evidence:* the same section says the airfoil ceiling binds only at K = 0 (62 outcomes > 1/s₀ ≈ 11), so at K = 1 the ceiling is min(1, 62 × 0.092) = 1 and the certificate cannot fire. What is true at K = 1 is that Γ\*_K is exact (s\*₁ = 0.668) and below full information.
- *Fix:* move airfoil K = 1 to a "budget-limited, exact Γ\*_K" tier, and drop the certificate sentence for it.

**(c) "Within 0.01 bits for K ≤ 4" is wrong.**
- *Evidence:* at K = 4, Γ_G = log₂(0.02197/0.0013967) = 3.975, i.e. **0.025** below the ceiling. Contribution 2 says "0.03", which is correct.
- `sec_framework.tex` says Section 8 "defines such budgets for every family and shows that there the reference agents come within a few hundredths of a bit". That is true only for logic K ≤ 4. In control and hydraulics the binding budget is the trivial K = 0, and at logic K = 7 and 9 the reference is 0.7 and 1.2 bits below.
- *Fix:* use "0.025 bits" throughout, and restrict the framework sentence to logic K ≤ 4.

**(d) "The decision-greedy reference is optimal at K ≥ 2" is unproven at K = 2.**
- *Evidence:* at K = 2, s\*₂ is only bracketed, [0.780, 0.794], and the lower end *is* the decision-greedy value.
- *Fix:* "optimal at K ≥ 3, within 0.014 at K = 2, within 0.01 at K = 1".

### MF7. The logic Γ\*_K bracket treats a Monte-Carlo plug-in estimate as a bound
**Location:** `sec_tiers.tex` ("Γ\*_K is pinned to [3.97, 4] at K = 4"); Table `tab:ladders` ("the bracket Γ_G ≤ Γ\*_K ≤ min(K, log₂(1/s₀))"); `sec_discussion.tex` ("Γ\*_K is exact or tightly bracketed … logic (K ≤ 4)").

**Evidence:**
- The lower end is the mean plug-in posterior-mode probability over 1000 prior functions. It is an estimate, with Monte-Carlo error and with the upward bias of a maximum taken over a tabulated posterior.
- **The estimate exceeds the theorem.** At K = 2, `ladder_summary.json` has `greedy_s_post` 0.005603 > ceiling 0.005587, so `Gamma_star_lo` 2.004 > `Gamma_star_hi` 2. That is impossible for true values, so the error is visible and of the same order (hundredths of a bit) as the gaps being claimed.
- **A second hint.** The decomposition's logic p̄_ref (0.961, plug-in, 20 tasks) also exceeds the reference's realized prior-MC success (948/1000) by about 1.9 SE.

**Fix:**
- Call the lower end an estimate, report its standard error (n = 1000), and write "Γ\*₄ ≥ 3.97 ± SE (estimate)".
- Note the K = 2 overshoot as a measure of the estimation error.
- Keep "pinned" only in the sense "consistent with the ceiling within Monte-Carlo error".

### MF8. Logic A did not "always submit the posterior-optimal function"
**Location:** `sec_results.tex` §6.3 Results ("A always submitted the posterior-optimal function (conversion 0)").

**Evidence.** On 4 tasks (lg14, lg15, lg17, lg20), e2 submitted a non-mode function (`ai_per_game.csv`). These are exactly its four failures, as App. C (`app_logic.tex`) itself reports. Their posterior probabilities are within 0.004 of the mode's, so the posterior-expected conversion is about 0.001 bits.

**Fix.** "A submitted the posterior mode or a near-tie (within 0.004 posterior probability; e2 on 4 tasks), so the posterior-expected conversion loss is ≈0". This is also the honest place to say that realized-outcome accounting would have called e2's four failures conversion failures.

### MF9. Captions and small numbers that contradict the outputs or the response letter
- **Control s₀ note.** `exp/eng/control/out/s0.json` `s0_note` still says "The true max over the continuous design space lies between". The response letter (R1 M6) says this was corrected; it was not. Fix the note, which is part of the release.
- **Hydraulics ladder caption.** Table `tab:ladders` says "information-greedy experiments with the exact Bayes design on the 20 official tasks". The design is exact only when the posterior has ≤300 worlds: 0% of tasks at K ≤ 2, 50% at K = 3, 95% at K = 4 (`ladder_summary.json` `exact_fraction`). App. D says this correctly. Fix the caption, and note that the low-budget tier (hydraulics K = 4) is calibrated with a mostly but not fully exact design.
- **Fig. `eng_ladders` caption.** It says "the exact blind value s₀ = 0.088". The hydraulics s₀ is the screened value: `feasibility_all.py` was not completed, and there is no `s0_exact.json`. Say "blind value".
- **Effort paragraph.**
  - "2.5–90 minutes of foreground time" should be 0.4–90 (w4).
  - "2.2 against 0.5 M per logic instance" should be 2.2–2.8 against 0.5.
  - "e4, v3 and v4 wrote compiled or numba code and queried the core count" is incomplete: compile commands also appear for e3, h3, h4 and w4, and `nproc` for every B instance except w3 (`effort_r2.json`).
  - "Γ per experiment used" is announced in §8 but never reported. Report it or drop it.

---

## 4. OPTIONAL issues (recommended, not required)

1. **Post-hoc non-inferiority margin.** "Non-inferior at a margin of 15 pp but not at 10" picks the margin after seeing the CIs. It is more neutral to say "the 95% CIs exclude a deficit larger than 11–13 pp". Also replace "B was indistinguishable from the references" (§6.2, first sentence of "Comparison with the references") with "showed no detectable difference", to match the rest of the paper.
2. **Clustering in the decomposition intervals.** The task bootstrap ignores the two-instance structure. Add one sentence giving the per-instance terms, which are already in `r2_analysis.json`: logic acquisition e1 0.41, e2 0.61; hydraulics acquisition/conversion v1 0.55/0.37, v2 0.93/0.50. Add the paired bootstrap of acquisition − conversion for hydraulics A (0.31, CI 0.07–0.56). These directly support "mainly acquisition".
3. **"B's experiments were at least as informative as the reference's."** The intervals for B's acquisition include small positive values (logic up to 0.01, hydraulics up to 0.00). Say "no less informative, within the intervals".
4. **Γ per dollar.** Γ is a set-level log quantity, so dividing it by cost per task is an ad hoc unit. Consider also reporting successes per dollar, or cost per success. "Slightly less in airfoil" is 21 vs 26 bits/$ (−19%); say "less".
5. **Cache writes.** Give an order-of-magnitude estimate of the omitted cache-write cost. At $5/MTok, writes of roughly the final context length per session are small relative to cache reads, and saying so makes "lower bound" more informative.
6. **Prop. `prop:unbiased` and cross-task adaptation.** LLM players adapt between tasks (revealed θ in control, hydraulics and airfoil), so there is no single strategy τ. p̄_Bayes then estimates the average of s\*(P_τᵢ) over task-specific strategies. Say so in one line.
7. **Noisy tier.** Give the Wilson intervals (n = 500; e.g. ε = 0.1, K = 16: 0.38–0.46). Note that the max-entropy greedy rule is myopic, so the reference is a weaker proxy for Γ\*_K here than in noiseless logic.
8. **Exact hydraulics s₀.** Completing `feasibility_all.py` (estimated at a few CPU-hours) would remove the last screened quantity in the hydraulics family.
9. **Regenerate `decomp_exact.json`** with `players`, so that the committed file is the script's direct output (I confirmed it is numerically identical). This adds `bayes_design_success_on_truth` (A 11/20, B 20/20), which the paper could quote in place of the round-1 "9 of 20" it rightly removed.
10. **Licence.** "No licence is granted" until release leaves the benchmark legally unusable by the reviewers' and readers' labs. This is an editorial matter (raised by round-2 R2 M2 and R3 M6), but I recommend a licence before the camera-ready version.

---

## 5. Prior major issues: status verified against the current text and code

| # | Issue (source) | Status | Evidence / remark |
|---|---|---|---|
| R1-1 | L (mean of log outcome counts) is not the bound proved by the theory (round-1 R3 M1) | **Resolved** | Worst-case R_max with the tree chain rule (Table 1, Thm `thm:tree`); L_used is descriptive only. |
| R1-2 | Control (continuous θ) not covered by the theory (round-1 R3 M2) | **Resolved** | Prop. `prop:general` (measurable Θ, finite O); s₀ bias direction stated. |
| R1-3 | Answer keys not secret (round-1 R3 M3) | **Resolved** | Pilot keys public; commit–reveal `fresh_set.py`; §7. |
| R1-4 | Engineering clustering and unit of analysis (round-1 R2 M5/M7) | **Resolved** | Instance-level sign test is primary, with its floor stated; t and sign-flip intervals reproduced. |
| R1-5 | Blindness/tools unverifiable; model unspecified (round-1 R2 M6, R4 M12) | **Resolved** (no sandbox; disclosed) | Transcripts and audit deposited; model ID and setting stated. |
| R1-6 | "Information held fixed" / price of computation (round-1 R2 M7) | **Resolved** | "Same channel and budget available"; computation uncontrolled (§5, §9). |
| R1-7 | Reference labelling, airfoil fairness, s₀ bias (round-1 R2 M8) | **Resolved** | Relabelled; airfoil secondary; bias direction stated; fresh airfoil sets feasibility-conditioned. |
| R1-8 | η as a measure (round-1 R4 M5) | **Resolved** | Γ/R_max demoted to descriptive (§3 "Ceiling ratio"). |
| R2-R1-M1 | Wrong hydraulics prior; non-Bayes design | **Resolved** | `decomp_exact.py` re-run: identical to 1e-16; conditioned posterior; exhaustive argmax. |
| R2-R1-M2 | Inconsistent, high-variance split without CIs | **Resolved** | One footing, luck term, Poisson-binomial check, bootstrap CIs; all cells recomputed. Residual: MF5 (which reference), MF8 (wording). |
| R2-R1-M3 | Equivalence claim without margin | **Resolved** (optional polish: Opt. 1) | Newcombe CIs reproduced exactly; wording is "no detectable difference". |
| R2-R1-M4 | Computation and effort under-measured | **Partly** | Table `tab:effort` reproduced and reasoning tokens explained, but the CPU "upper bound" is invalid (MF3), plus small errors (MF9). High-effort A arm not run (disclosed). |
| R2-R1-M5 | Airfoil in headline; feedback channel | **Partly** | Co-primary 6-pair test done. The feedback analysis is factually wrong (MF1). |
| R2-R1-M6 | Control s₀ "bound" | **Mostly resolved** | Text corrected; continuous search reproduced from JSON; `s0.json` note not corrected although the response says it was (MF9). |
| R2-R2-M1 | XFOIL rebuild | **Resolved (from deposited evidence)** | `xfoil_selftest.json`: SHA-256 8961a814…, 579/579 points identical. Not rebuilt by me (needs download). |
| R2-R2-M2 | No licence | **Not resolved** (author's decision; disclosed) | Opt. 10; editor's call. |
| R2-R2-M3 | Unauthenticated players | **Resolved (code present; not exercised by me)** | `refauth.py`. Tests post to ports 8795–8798, which I was not permitted to use. |
| R2-R2-M4 | Saturation; inactive ceiling | **Partly** | Ladders and tiers added and reproduced, but the noisy tier is not served, airfoil K = 1 is mislabelled as binding, and "within 0.01" and "optimal at K ≥ 2" are wrong (MF6). The logic bracket is an estimate (MF7). No AI results on the tiers (disclosed). |
| R2-R2-M5 | Fresh-seed protocol | **Resolved (by inspection)** | `fresh_set.py` and `taskseed.py`; not exercised end to end by me. |
| R2-R3-M1 | Ceiling vacuous at evaluated budgets | **Partly (inherent)** | Reframed as guarantee and test; binding budgets defined; no AI data where it binds. Acceptable for a benchmark proposal. |
| R2-R3-M2 | Little headroom | **Partly (inherent)** | As R2-R2-M4. |
| R2-R3-M3 | Novelty vs interactive benchmarks | **Addressed in text** (outside my remit) | Feature table and new references. |
| R2-R3-M4 | Luck inside "conversion" | **Resolved** | Hydraulics conversion 0.42 bits (CI 0.26–0.63), luck P = 0.015, both reproduced. |
| R2-R3-M5 | Narrow evaluation; conflict of interest | **Partly (disclosed; cannot be fixed without runs)** | Limitations bullet. |
| R2-R3-M6 | Release not citable/licensable | **Partly** | URL and datasheet present; licence deferred. |
| R2-R3-M7 | Venue and title | **Resolved** | TMLR; descriptive title. |

## 6. Numbers spot-checked (all against regenerated outputs or by hand; ✓ = matches)

1. Sign test p = 2⁻⁷ = 0.0078, Wilcoxon 0.0078, paired t 0.0031 ✓
2. Mean pair difference 0.41: t-CI 0.19–0.63, sign-flip 0.20–0.65 ✓
3. Without airfoil: 6/6, p = 0.031, 0.50 (t-CI 0.24–0.76) ✓. The sign-flip interval (0.30–0.90) is in `NUMBERS.md` but not quoted in the text; fine.
4. McNemar 0.016 / 0.016 / 3×10⁻⁵ / 0.38; discordant counts 7/7/16/4 vs 0/0/0/1 ✓
5. Newcombe B − ref: logic −0.110..0.068 (hand-computed), control −0.126..0.105, hydraulics −0.130..0.114, airfoil −0.317..0.226 ✓
6. Table `tab:decomp`: all acquisition, conversion, total and luck cells equal the log₂ ratios of the p̄ columns (e.g. hydraulics A 0.735, 0.423, 1.157, 1.128) ✓
7. Bootstrap CIs in Table `tab:decomp` ✓ (regenerated byte-identically)
8. Hydraulics A Σp_sub = 8.74 vs 4, Poisson-binomial P = 0.0150 ✓; logic A 13.48 vs 13 ✓
9. Mean f_C A 0.875 (min 0.070), B 0.942 ✓, hence "12% (≤93%) and 6%" ✓
10. Round-1 routine 0.489 → exact 0.506 unconditioned / 0.586 conditioned ✓
11. Effort table: every cell equals the sum of the two instances in `effort_r2.json` ✓
12. Hydraulics cost per task $0.90 (A) / $0.14 (B) ✓
13. Γ per $: 208/54, 43/22, 24/1.3; airfoil 21 (B) vs 26 (A) ✓ (but "slightly" is generous)
14. Γ per minute: hydraulics B 0.40 vs A 0.36 ✓ as numbers; the directional claim ✗ (MF2)
15. Core-hours 78 = 16 × 291.2 fg. minutes ✓ arithmetic; not a bound ✗ (MF3)
16. Table `tab:results`: logic A Γ 8.86; hydraulics A CI (−0.12, 2.25); airfoil blind −0.87/−0.30; SIMC 2.75; greedy hydraulics 3.44 ✓
17. Control s₀ CI shift 0.37 bits; s₀ doubled → A's ε_ref 0.90 → 0.88 ✓
18. Continuous PID search 0.0174 / 0.0169 / 0.0146 (0.0113–0.0189), 8638 evaluations ✓
19. Ladder: logic Γ_G 2.00 / 3.00 / 3.98 / 4.88 / 6.30 / 7.83 / 9.40 ✓; K = 4 is 3.975 (text "within 0.01" ✗)
20. Control ladder 4, 10, 20, 22, 24, 29, 29 of 30; Γ 3.2 … 6.0 ✓
21. Hydraulics ladder 2, 4, 8, 11, 12, 18, 20 of 20 ✓ (round-1 0.20 / 0.45 / 0.80 / 0.95 in §4.6 is a different design routine and is labelled as such)
22. Airfoil s\*₁ 0.668, s\*₂ ∈ [0.780, 0.794], Γ\* 2.87 / 3.12; decision-greedy 0.658 at K = 1 ✓
23. Noisy tier: R_max 16·log₂1.9 = 14.82 and 16·log₂1.8 = 13.57 ✓; s 0.646 / 0.876 / 0.972 and 0.42 / 0.664 / 0.838 ✓
24. Airfoil halves A 6/10 → 4/10, B 8/10 → 5/10 ✓; per-player claim ✗ (MF1)
25. XFOIL self-test 579/579 points, SHA-256 8961a814… ✓ (from JSON)
26. Logic e2 near-ties 0.2276/0.2269, 0.2104/0.2099, 0.2949/0.2943, 0.2746/0.2708 ✓ (contradicting "always submitted the optimum", MF8)

## 7. Strengths

- **Exemplary reproducibility.** Every analysis output I regenerated, including the 25-minute exact hydraulics enumeration, came out byte- or float-identical, and `NUMBERS.md` points to the right keys.
- **The decomposition is now done right.** Exact feasibility-conditioned posteriors, exhaustive Bayes designs, posterior-expected terms on one footing, an explicit luck term with a calibration check, and intervals. The authors let it overturn their own round-1 conclusion and say so in the text, which is commendable.
- **Honest primary inference.** Instance-level tests with their attainable floors stated; descriptive status of the McNemar tests; t and permutation intervals for effect size; airfoil co-primary exclusion.
- **Candid limitations.** One model, the same model family as the designers, computation uncontrolled, saturation at the official budgets, no AI results on the tiers, no sandbox.
- **Useful new calibration.** Exact Γ\*_K in airfoil, a near-tight bracket in logic at small K, and ladders for all four families give future evaluations a meaningful scale beyond the saturated official tier.
- **Cost reporting.** Effort and cost reporting at the level of tokens, cache reads, list price and foreground computation is better than most agent-benchmark papers. The point that cost-normalized rankings depend on the scarce resource is well made, once MF2 is fixed.

---

**Final answer: Minor revision.** Must-fix:
1. Fix the airfoil feedback screen, which skipped w3 and w4. w4 used the revealed values (msg 19). w1 improved 2/5 → 3/5. Make the Limitations bullet and NUMBERS.md agree.
2. The per-minute claim is false for hydraulics (B 0.40 > A 0.36). Fix both §6.2 and §8.
3. The CPU "upper bound" must be 16 × wall time (≈88 core-h), not 16 × foreground time (78).
4. Delete "B beat A in all eight pairs on mean posterior success": control has no posterior and the w1/w3 pair is reversed.
5. The hydraulics "same experiments give 20/20" is false (fn02 two-world posterior). State which greedy run defines p̄_ref, and give the sensitivity (acquisition 0.77).
6. Tiers: the noisy tier is not served by the referee; airfoil K = 1 is not binding-ceiling; "within 0.01" should be 0.025; "optimal at K ≥ 2" should be K ≥ 3. Restrict the framework's "every family" claim.
7. The logic Γ\*_K lower end is an MC plug-in estimate (it exceeds the ceiling at K = 2). Report its SE and stop calling it a bound.
8. "A always submitted the posterior-optimal function" is false (e2 submitted near-ties on 4 tasks).
9. Captions and small numbers: control `s0.json` note not corrected; Table 6 "exact Bayes design" is exact only at ≤300 worlds; Fig. 3 "exact s₀"; foreground range, token range, compiled-code list; "Γ per experiment" never reported.
