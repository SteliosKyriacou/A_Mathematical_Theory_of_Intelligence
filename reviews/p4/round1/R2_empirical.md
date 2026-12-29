# P4 "The Price of Computation" — Round 1, Referee R2 (empirical methodology)

Scope: experiments with a language-model agent (Sec. "Experiments", Tables `tab_effort`, `tab_airfoil`, `tab_verdicts`,
App. "Experimental Details"), the diagnostic (Sec. "Diagnosing the Binding Resource") as applied, and the
provenance of the numbers. I don't review the theory in Secs. 3–6 except where the experiments use it (the
certificate lemma, Prop. `prop:diag`).

**Recommendation: major revision.** The engineering is careful: the numbers reproduce exactly from the logs, the
audit is thorough, the airfoil commit–reveal was done properly, and the failed prediction is reported honestly. But
two of the three headline verdicts change under a check the authors could have run themselves. (i) The digital-logic
"plateau, the loss is in query choice" verdict goes away when the ceiling is computed on the 20 evaluation tasks
instead of on prior draws. (ii) The "≥2.8 bits of built-in aerodynamic knowledge" certificate drops to about 0.6 bits
against an untuned thin-airfoil rule. The Battleship rule that labels a cell "information-limited" because the test
did not reject a lower bound does not follow from the paper's own Proposition `prop:diag`(a).

---

## 1. What I re-ran

* Fresh `git clone` of 20d1896 in `~/.hermes/cache/scratch` (deleted afterwards). I symlinked in the git-ignored
  private referee logs, read only. I also had to copy in the **uncommitted** Battleship game log (see M6).
* `exp/p4/analyze_p4.py --procs 6` regenerates `exp/p4/out/results.json` identically (0 differing leaves after a
  recursive diff). `bs_games.csv` differs only in row order.
* `papers/p4_compute/scripts/paper_assets.py` regenerates `results/paper_numbers.json` and
  `results/airfoil_order_check.json` identically. `scripts/diagnostic_power.py` reproduces `diagnostic_power.json`
  identically.
* **Spot check of 66 numbers** in the paper against NUMBERS.md/PN/RJ, with an independent recomputation from the raw
  counts. Coverage: every airfoil cell (k/24, Γ, CI), the certificates (p_lo, bits, s0_fixed variant, low/high
  effort, first-half check), every McNemar and binomial p-value quoted, the logic Γ/ceiling/conversion
  losses/token ratios, the Battleship Γ per level and the cost/token ratios, the bits per call, and the totals.
  **65/66 pass.** The one failure is a rounding error: Battleship max-effort Γ = 1.6254 is printed as **1.62** in
  Table `tab_effort` and in the text ("maximum effort reached 1.62"); it should be 1.63. Similarly, the max−low
  paired CI lower end 0.10521 is printed "0.10" (RESULTS.md says 0.11). Both look like double rounding.
* New analyses (scripts in scratch; aggregates only, no task contents disclosed):
  (a) greedy Bayes reference on the **actual 20 p4e logic tasks**;
  (b) per-shot excess-hit (contamination) test on Battleship T;
  (c) alternative blind airfoil baselines on the same 400 public prior tasks (seed 11) and on the 24 fresh tasks;
  (d) within-session position effects and cross-task design reuse in the airfoil log;
  (e) timeline of commitments, pilots and sessions; (f) harness logs of the max-effort refusals.

---

## 2. Major issues

### M1. The logic "ceiling" comes from prior draws, not the evaluation tasks. On the 20 tasks the agent matches greedy Bayes.
The paper compares success to s = 0.948, the greedy max-entropy Bayes agent on **1000 prior draws**
(`exp/eng/logic/out/calibration.json`). From that it concludes: "below the information ceiling, pooled 81/100,
p < 10⁻⁶", "plateau", and "the loss is in query choice: posterior-MAP of own queries 0.67–0.85 against 0.948".
RESULTS.md §5 itself warns "greedy reference from prior draws, not the p4e tasks". I ran the same greedy agent
(`exp/eng/logic/agents.py`, the same prior table, 5 tie-break seeds) on the 20 committed p4e tasks:

| | greedy Bayes on p4e tasks | agent low | medium | high | xhigh | max |
|---|---|---|---|---|---|---|
| success | **17/20 (0.85)**, mean post-MAP 0.857 | 15 | 17 | 17 | 17 | 15 |
| agent failures that greedy also fails | — | 2 of 5 | **3 of 3** | **3 of 3** | **3 of 3** | 3 of 5 |

On three tasks greedy fails for every seed (low-prior functions that 16 queries cannot identify). At medium, high
and xhigh the agent fails **exactly those three tasks**. Against the right reference, pooled 81/100 vs 0.85 gives
one-sided p = 0.16, and 17/20 vs 0.85 gives p = 0.60. The "MAP rate of own queries" (0.80–0.85 at medium+) is about
the same as greedy's 0.857 on these tasks. The paper compares it to 0.948, a number from different worlds. So:
* The T1 rejections (p < 10⁻⁶ pooled; 0.003 at low and max) test the wrong null.
* The "query-choice" explanation is supported only at low effort (and maybe max: two extra failures).
* By the paper's own protocol, medium–xhigh would be labelled **information-limited relative to greedy Bayes**,
  not "plateau". The "prediction failed" headline should be restated as "no detectable effect of effort; agent at
  the greedy-Bayes reference on this set from medium effort on".
**Required:** compute every reference ceiling on the evaluation tasks (or report both), and redo Table
`tab_verdicts`, the logic paragraph, the abstract and the contribution list.

### M2. Battleship: "information-limited" is inferred from failing to reject a lower bound. The low-effort label contradicts the stated protocol.
* Prop. `prop:diag`(a) says lower bounds on Γ*_{T,k} come from better agents and upper bounds only from theorems.
  The only Battleship "ceiling" is P3's `qa_exact_info` reference (Γ = 1.43), and the agent **beats** it from
  medium effort on. So nothing bounds Γ*_k from above, and "information-limited from medium effort on" has no
  evidential content. The same data are equally consistent with "plateau". The verdict should be "undetermined:
  no upper bound on Γ*_k", unless the authors supply an upper bound. Options: a per-game revealable-information /
  oracle-transcript bound, or the exact optimum on reduced boards where it is computable.
* The test design says "Not rejecting T1 labels the cell information-limited". At **low** effort T1 does not reject
  (bootstrap P(Γ ≥ 1.43) = 0.25), yet the paper labels low "computation-limited". The right argument is the one
  Prop. `prop:diag`(a) allows: the medium agent is a better agent with the same channel, so Γ*_k ≥ Γ_medium > Γ_low.
  The authors should make that argument explicitly and drop the reference-based T1 for Battleship.
* T3 uses D = p_max − is_hit, i.e. it tests with **realized** hits. The paper's conversion loss, however, is
  computed from the exact posterior (p_max − p_chosen), which is deterministic given the transcript. I recomputed
  it: mean gap per shot 0.011 / 0.0025 / 0.004 / 0.007 / 0.001 (low…max); share of shots at the posterior argmax
  0.74 / 0.82 / 0.87 / 0.80 / 0.83. Report this exact quantity. A t-test on noisy realized hits (p ≥ 0.19) adds only
  noise, and its mean is negative at 4 of 5 levels.
* Contamination (T = grid symmetries of the public BattleshipQA boards). I find **no evidence**. Pooled excess hit
  rate is is_hit − p_chosen_full = +0.009 per shot (board bootstrap 95% CI [−0.011, 0.031]; z ≈ 1.1). The first
  three shots of each game show excess +0.001. This check belongs in the paper. Note its blind spot: memorization
  exploited through **question choice** would show up as better acquisition (exactly the low→medium gain the paper
  reports), not as excess hits. Compare realized question information against its expected value, and if possible
  add a set of unpublished boards.

### M3. The airfoil s0 is a weak use of the textbook model, and the certificate's premise (Λ = 1) does not hold.
* The "textbook design" (argmax of a textbook P(success) with σ_Cl = 0.10 ≫ cl_tol = 0.025) **misses the lift window
  on 23/24 fresh tasks**. An **untuned** rule built from the same thin-airfoil lift and flat-plate drag does much
  better: choose α so that 2π(α − α_L0) is in the lift window, then take the design with the least flat-plate Cd
  that meets moment and thickness. It succeeds on **0.1675 of the same 400 prior tasks** (4/24 fresh), against the
  paper's s0_tat = 0.035. With s0 = 0.1675:
  * all Γ values fall by 2.26 bits and the ceiling is 2.58 bits, not 4.84;
  * the condition-A certificate is log₂(0.246/0.1675) = **0.56 bits** (not 2.82), and condition B gives 1.52 bits;
  * the high-effort A0 result (4/24) equals this blind rule (0 bits), and low effort (7/24) certifies nothing at 95%.
  For calibration: a rule that knows XFOIL's lift exactly but ranks drag by flat-plate theory gets 0.40, about the
  agent's 0.42. Most of the reported "knowledge" is knowing where the lift window is.
* The certificate lemma needs s0 to be the **best** blind success under the reference prior. The paper concedes
  that s0_tat is not that and calls the certificate "knowledge beyond the textbook model". But the textbook-model
  baseline is itself not optimised, so the certified bits are not invariant to how well the baseline uses its own
  model. As shown above, a sensible use of the same model removes 80% of the certificate.
* **The task statement leaks XFOIL information.** The public spec gives `cd_max` = 1.03·Cd* (seen in the z5
  transcript: `"cd_max": 0.00749`), and Cd* is the minimum **XFOIL** drag among feasible designs. A "no-call" agent
  therefore does see a function of f, so the claim "no experience about XFOIL's response (Λ = 1)" is false as stated.
  The revealable information of the spec about f has to be accounted for, or Cd* removed from the spec. Otherwise
  the certificate is not a valid lower bound on an outside channel.
* s0 itself is an estimate (14/400) and its uncertainty is not propagated. With the one-sided 95% upper bound
  s0 ≤ 0.054, the A0 certificate falls from 2.82 to **2.19 bits** (1.93 with a joint 97.5/97.5 split), even before
  the baseline issue above.
**Required:** a stronger, pre-specified blind baseline (at least the untuned thin-airfoil window rule; better, a
handbook-data rule); propagate s0 uncertainty; deal with the Cd* leak; restate the abstract's "≥2.8 bits".

### M4. Effort-sweep design: small n, effort confounded with time, clustering ignored, no multiplicity control, absence of evidence read as evidence of absence.
* Effort levels were run **in sequence, low → max**: Battleship sessions 18:27 → 20:36 PST; logic sessions
  02:27 → 05:54 UTC, one level after another. Effort is confounded with time of day and API serving conditions.
  Randomise or interleave the level order.
* There is one subject per session, and sessions are the units of dependence: 4 per Battleship level, 2 per logic
  level, 2 per airfoil cell. The CIs and McNemar tests treat tasks as independent, and the Battleship bootstrap
  clusters by board, not session. With 2 sessions per cell the design effect cannot be estimated. Report it, or at
  least a session-level sensitivity analysis.
* About 35 hypothesis tests, with no correction. With Holm over the eight airfoil contrasts, B0 vs C4 (p = 0.04)
  does not survive and B0 vs C8 (0.008) is borderline.
* "Seven times the output tokens bought nothing" (logic) and "no gain from thinking" (airfoil) are non-rejections at
  n = 20–24. With two discordant pairs each way, the CI on the max−low success difference is roughly ±0.25. Report
  CIs on the differences, or equivalence bounds, and use "no detectable gain".
* The airfoil A0 effort curve is non-monotone: medium 10/24 against high 4/24 (7 vs 1 discordant, two-sided
  p = 0.07). That suggests large session-level variance. It should temper the verdicts rather than sit in a footnote.
* The paper's own power analysis says about 400 games per cell are needed, and also assumes a **known** s*_k.
  Neither holds here: n is 18–24, and s*_k is unknown (Battleship) or misestimated (logic, M1). Table
  `tab_verdicts` should not issue labels at all, or should issue them as "consistent with" statements with the
  reference caveat.

### M5. Max-effort airfoil: refusal described inaccurately, usage unrecorded, cell missing not at random.
* The harness log (`profiles/sandbox/logs/agent.log.1`) does record `native_stop_reason=refusal` for all four
  attempts. But the deposited transcripts (`transcripts/z5A0s*.jsonl`) show the harness message "Your previous
  response was truncated by the output length limit" before the final turn, and the roughly 18-minute API call that
  ended in the refusal has **no usage line** in the log. Its output tokens and cost are unknown: state.db shows
  about 450–520 output tokens and $0.05 per attempt for 18 minutes of max-effort thinking. Tokens and cost
  (Table `tab:sessions`, "US$172", "3.84 M tokens") are therefore understated by an unknown amount. Check
  provider-side usage/billing and reconcile the transcript with the log.
* Refusals on an airfoil design prompt at max effort only are informative in themselves (a content filter
  triggered by long reasoning?). The cell is missing not at random, so "in none of the three families did thinking
  above medium raise control" has no airfoil data above high. Either rerun (e.g. with a lower max_tokens or a
  continuation policy) or restrict the claim.

### M6. Reproducibility and commitment protocol.
* **The Battleship sweep's raw data are not committed.** The 2,869 P4 lines of `exp/p3/battleship/data/ai_games.jsonl`
  are an uncommitted working-tree change at the draft commit (0 `x?tA?` lines at HEAD, 2,835 in the working tree).
  `analyze_p4.py` cannot regenerate the Battleship half of `results.json` from the repository.
* The logic and airfoil referee logs and task files are git-ignored, and **neither fresh set has been revealed**, so
  at present no third party can verify any experimental number. Reveal the sets before submission (the experiments
  are finished) and deposit the logs (scrubbed of tokens).
* **Logic commitment.** The commitment was created at 01:38 UTC, the set generated at 01:40, and the commitment line
  first entered git in 2cb0696 at 01:45 UTC. The paper says this "does not allow seed choice". That is not right: a
  commitment that stays private until after the beacon lets the evaluator make several private commitments and
  publish the one whose set they prefer. The only safeguard is the authors' word. State it as a protocol violation
  that rests on trust.
* **Predictions.** The "information-/computation-limited candidate" header is in 2cb0696 (17:45:29 PST). The five
  pilots ran at 17:42–17:44 PST, before it, and the logic pilot used **evaluation task lg01**. "Committed before the
  first session" is true only for analysed sessions; say so.
* **Undisclosed design changes.** The airfoil effort block (z players) was added after the fact ("added" in
  RESULTS.md). The N ladder changed from the planned C ∈ {1, 4, 16} (README) to {1, 2, 4, 8}, and an A4 cell was
  added. Disclose these as deviations from the plan.
* **Airfoil commit–reveal.** This looks correct (9ddf924 at 02:26:39 UTC, beacon round at 02:32:15). Push time cannot
  be verified from a local clone; cite the remote push event.

### M7. The airfoil simulator tier: reference fairness and per-call metrics.
* "The agent dominates every reference curve at small budgets" holds at N = 1 and 2 only. At N = 4 it is 23/24
  against 20/24 for GP-BO with textbook mean, and at N = 8 both reach 24/24. Moreover, GP-BO's prior mean is the same
  weak textbook model as in M3. Seeding BO with the untuned window rule above, or with the agent's own N = 0
  design, would be the fair comparison.
* The bits-per-call numbers are not comparable across agents. The agent's are relative to its own N = 0 cell and
  divided by calls **used**. BO's are relative to s0_set = 1/24 (not 0.035) and divided by the **budget** N. With
  the agent starting at 3.6–4.3 of 4.84 bits, its per-call value is bounded by ceiling compression (at most 0.58
  bits in total in condition C), so "what a call is worth" describes the starting point, not the call. Use a common
  baseline and denominator, or drop the comparison.
* The README's coarse-sweep reference (about 4,100 coarse calls, about 17 CPU-s, no fine calls) reaches 0.963. The
  computation needed is cheap, and the real manipulation in condition B is "no existing solver". This deserves a
  sentence.
* **XFOIL fidelity.** Success sets of 1–8 designs out of about 4,100, a 3% drag margin on values reported to 1e-5,
  and grading on a polar with up to two interpolated non-converged angles: success is knife-edge with respect to
  one XFOIL build and protocol. The reproduction check (8/8 polars identical) ran on the same machine. Please
  re-grade the A0/B0/C1 submissions under a perturbed protocol (e.g. PANE 200, ITER 200, or a 5% margin), and say
  what fraction of successful designs lie on interpolated angles. The certificate measures knowledge of *XFOIL's*
  behaviour under this protocol; the paper says so once, and it should also say it in the abstract.

---

## 3. Checks that came out in the authors' favour

* **Within-session learning (airfoil).** First-half vs second-half success per cell is flat: A0 6→4, A4 11→12,
  B0 8→8, C1 10→11, C2 11→11, C4 12→11, C8 12→12. Calls used are also flat. In each session 4 of 12 tasks share a
  flow with an earlier task, but no submitted design had been simulated on another task in the same session. There
  is no sign of cross-task leakage through calls. (Logic submissions return `mismatching_rows`, a weak
  cross-task signal; mention it.)
* **Task reuse across cells.** Using the same 24/20/18 tasks across cells is a sound paired design (McNemar). The
  cost is that conclusions are conditional on a small fixed set, and logic in particular is dominated by three
  unidentifiable tasks (M1). Treat tasks as a random effect when generalising.
* **Audit.** The flags and the manual review are thorough. I found no file access outside scratch in the audit
  table.
* **Cost accounting** is internally consistent (RJ total 172.14; Table `tab:sessions` 172.20 from rounded
  per-block sums; say which), apart from M5.

## 4. Minor

1. Γ max 1.625 → "1.62" (Table `tab_effort`, text, Fig. caption); max−low CI "0.10" vs 0.105/0.11 (fix the double
   rounding in `paper_assets.py`).
2. Logic conversion loss is negative at 4 of 5 levels. As the caption says, that is sampling noise, but it can also
   come from prior-table mismatch (the 1.72M-function Monte Carlo table). All 20 true functions are in the table; say so.
3. The fresh airfoil set reuses the pilot ids as01–as24 (the public pilot set has the same ids). Rename them to avoid
   confusing readers and logs.
4. State the Battleship reference policy in the paper (P3 `qa_exact_info`: myopic max-information questions plus
   greedy shots), and that it was evaluated on H, not T.
5. "T3 never rejected, p ≥ 0.19" (Battleship) should be replaced by the exact gap (M2).
6. Fig. `fig:effort` should mark the airfoil max-effort cell as censored by refusal, not just mention it in the caption.
7. The power study's synthetic "computation-limited" agent has large effects (q = 0.5e^{−T/3}). Add a scenario with
   effect sizes like the observed ones (Δs ≈ 0.1).
8. The airfoil B condition gave subjects python3 without numpy or scipy; say whether this was intended, since it
   shapes what "own code" means.

## 5. Requested analyses (summary)
1. Logic: all references and T1 on the evaluation tasks (M1).
2. Battleship: an upper bound on Γ*_k or relabel as undetermined; exact conversion gap; question-informativeness
   contamination test (M2).
3. Airfoil: a stronger pre-specified blind baseline; s0 uncertainty; the Cd* leak; grading robustness (M3, M7).
4. Randomised effort order, session-clustered inference, multiplicity, CIs on differences (M4).
5. Provider-side usage for the refused calls; rerun or censor the max cell (M5).
6. Commit the Battleship logs; reveal p4e/p4a; disclose the protocol deviations accurately (M6).
