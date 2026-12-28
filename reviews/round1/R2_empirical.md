# Referee report R2 (empirical design, statistics, evaluation) — Round 1

**Manuscript:** "A Mathematical Theory of Intelligence" (JMLR submission; `paper/main.pdf`, sources `paper/*.tex`)
**Referee focus:** Wordle human analyses and the forensic "out-of-game information" claims; LLM-agent experiments; hidden-world engineering families; traceability; overreach.
**What I did:** Read every empirical section and appendix. Read `exp/RESULTS.md`, `exp/v2/RESULTS_v2.md`, `exp/v2/REFEREE2.md`, the engineering READMEs and outputs, and `paper/NUMBERS.md`. Re-derived about 35 numbers from the shipped outputs (`exp/out`, `exp/v2/out`, `exp/eng/*/out`, the raw per-day/per-game CSVs and the referee logs). Ran new analyses (rounding bounds, distribution-free lower bounds, instance-level tests, cluster bootstraps, Fisher/McNemar/Wilson checks) in a scratch interpreter only. I modified no repository files.

---

## 1. Summary of the empirical claims

1. **Wordle as an exact instance.** The paper computes exact revelation factors, control and conversion ratios for three reference agents (Table 2) and the exact guess-2 ceiling of 150/2315.
2. **Humans and forensics.** NYT WordleBot aggregates (268 post-launch days of 2022) give a first-try rate of 0.358%. This is read as ≥3.05 bits (CI 2.63–3.58) of information from outside the game, in a population the paper calls "unbiased". Humans reach 75% of the guess-2 ceiling. Self-reported tweets (MCM, Kaggle) inflate both, which shows selective sharing.
3. **LLM agents on Wordle.** One Claude model played 140 games across 18 instances, with a priming ablation (set O), post-cutoff puzzles (R), a language-free code game (M) and a memorization probe. The headline is that the agent converts information into control at about the rate of an exact Bayes-greedy solver. The probe "certifies" ≥7.29 bits of memorized 2022 answers at 95% confidence.
4. **Engineering families.** There are four hidden-world task families with 20 tasks each. Reasoning-only (A) solved 40/80 and code scratchpad (B) 73/80, with McNemar p = 2×10⁻⁹. The paper reads the gap as the "price of computation" with information held fixed, and attributes losses to acquisition or conversion.

## 2. Recommendation: **Major revision**

The empirical program is unusually transparent. Raw files are pinned, request logs are append-only, feedback strings are recomputed, superseded claims are corrected in the text, and NUMBERS.md is accurate in every spot-check I made. Several design choices are exemplary: the de-primed replay, the language-free secrets from the evaluator's own RNG, post-cutoff engineering tasks with stated priors, and the McNemar pairing on identical tasks.

However, the empirical claims are framed more strongly than the evidence supports, and several inferences rest on statistics that do not match the inferential target:

- (a) The "unbiased" human baseline has undocumented, possibly outcome-dependent inclusion.
- (b) The forensic "certificates" use two-sided bootstrap CIs of a heavy-tailed mean, and one certificate (the median day) is not implied by the theorem at all.
- (c) The MCM first-try comparison ignores integer rounding, which reverses the "tweets agree with WordleBot" conclusion.
- (d) The priming ablation changes two factors at once.
- (e) The LLM study treats games as independent when the effective unit is 3–4 instances per set, with no multiplicity control.
- (f) Blindness, tool restrictions and contamination defenses are enforced by instruction only. Player prompts and transcripts are not deposited.
- (g) The A-vs-B "price of computation" claim does not hold information, time or affordances fixed, and the paper's own decomposition contradicts the "paid at the conversion step in every family" summary.

All of these can be fixed by reanalysis, rewording and depositing materials. Only (f), and partially (d), may need new runs. None threatens the mathematics. Several threaten headline sentences in the abstract, contributions and conclusion.

---

## 3. MAJOR issues

### M1. The "unbiased" human baseline is not shown to be unbiased; "how much humans know" overreaches
*Locations:* `sec_contrib.tex` item 5 ("measures how much humans know before the game starts: about 3 bits in an unbiased population"), item 6 ("The human baseline is unbiased"); `sec_experiments.tex` §Humans ¶Data; `sec_discussion.tex` Conclusion ("Unbiased human data show…"); App. B.3.

- The paper itself infers that the 2022 WordleBot `steps` field "most likely describe[s] WordleBot users" (App. B.3; RESULTS_v2 §1b). These are players who opened the bot, typically *after* finishing. Including failures does not make inclusion outcome-independent. Whether a player opens the analysis can depend on the result (a first-try win has nothing to analyse, or invites showing off). That is the same mechanism the paper attributes to tweets.
- NYT's sampling is undocumented, and the 2022 files were regenerated in 2026.
- The paper's own 2026 data show the population matters by about 1 bit: general sample s₁ = 0.455% (3.45 bits) against WordleBot users 0.217% (2.39 bits) on the same days (`v2_forensics.json`).
- Hard mode alone gives 2.03 bits [1.69, 2.42] against 3.22 for normal mode (`v2_forensics.json`, labels `2022post_wordlebot_hard/normal`). That is composition heterogeneity of the same size as the headline.
- The excess is carried by about 0.3% of *plays* (ε ≈ 0.32%). These can include duplicate devices, archive replays, bot testing (the launch week has s₁ = 1.2–1.9%) and spoilers. The certificate is about plays in a sample, not about what "humans know".

*Fix:*
- Replace "unbiased" with "outcome-inclusive (failures counted), of undocumented and possibly outcome-dependent selection".
- Rephrase contribution 5 and the Conclusion as "≥ ~3 bits of revealable out-of-game information in the WordleBot-tracked sample, carried by a small fraction of plays".
- Report the normal/hard split in Table 3 as a heterogeneity check.

### M2. The forensic certificates use the wrong statistical form; the "median day" certificate is invalid
*Locations:* `sec_experiments.tex` ¶Forensics ("95% CI 2.63–3.58"; "the *median* day (0.23%) alone certifies 2.41 bits"); Table 3; contrast `sec_discussion.tex` §Certified contamination (one-sided Clopper–Pearson).

- A certificate is a *lower* bound, so it needs a one-sided bound. The contamination section uses one; the human section reports two-sided percentile-bootstrap intervals of a heavy-tailed day-mean (one day is at 19%; n = 268).
- Percentile bootstraps of heavy-tailed means are known to under-cover.
- Theorem 1 bounds the **mean** over a uniform answer, not the median. A median above s₀ certifies nothing directly. The valid distribution-free route is Markov: if a fraction f of days exceed c, then the mean is at least f·c. Under the null (mean ≤ s₀), P(day > c) ≤ s₀/c.
- I computed, from `exp/v2/out/v2_wordlebot_per_day.csv` (268 days):
  - In-sample Markov bound, maximised over c: mean ≥ 0.146% → **1.76 bits**. At c = median, the bound is 0.5 × 0.23% → **1.41 bits, not 2.41**.
  - With a one-sided 95% Clopper–Pearson lower bound on f (single c = 0.169%, 232/268 days): **1.69 bits**. This is not adjusted for the choice of c.
  - One-sided 5% bootstrap lower bound on the mean: 0.273% → **2.66 bits**.
- The "every one of 268 days exceeds s₀" observation is strong evidence, but it should be turned into a formal test (e.g., the Markov/binomial argument above) rather than left as a remark.
- Days are also not iid draws from uniform(2315). They are drawn without replacement from a list the editors curated (with words removed in 2022), and with bootstrap replacement. State this as an assumption, or use a finite-population, design-based argument.

*Fix:*
- Report one-sided 95% lower bounds throughout (Table 3 and the text), with a distribution-free bound alongside the bootstrap.
- Delete or correct "the median day alone certifies 2.41 bits".
- Explain why the day-mean, not the pooled rate (3.32 bits, `bits_static_pooled`), is the estimand. (It is the right one, but say so.)

### M3. MCM integer rounding makes the tweets' first-try rate unidentified, and the "agreement" claim is unsupported
*Locations:* `sec_experiments.tex` ¶Forensics ("The self-reported tweets agree on the same days (2.96 bits; ratio of first-try rates 0.94, CI 0.68–1.28)"); Table 3, MCM column; RESULTS_v2 §0.

- MCM percentages are integers. On the 268 matched days, p₁ is 0% on 206 days, 1% on 49 and 2–6% on 13.
- Treating each value as lying in [p−0.5, p+0.5] (renormalised by the row sum) bounds the day-mean s₁ to **[0.220%, 0.836%] → [2.35, 4.28] bits**. The point estimate of 2.96 bits is just one value in that range.
- If tweets had exactly WordleBot's per-day rates, rounding them to integer percent would give a mean of **0.146%**, not the observed 0.336%. Matching the observed mean requires tweets ≈ **1.5× WordleBot**.
- MCM shows ≥1% on 62 days; WordleBot exceeds 0.5% on only 18 of the same days.
- So the paired ratio 0.94 [0.68, 1.28] compares a rounded quantity with an unrounded one, and the data are better described as tweets *exceeding* WordleBot at t = 1. That is consistent with the paper's own selective-sharing story.
- For s₂, ±1 pp per day gives worst-case bounds [0.0508, 0.0708], i.e. 78–109% of the ceiling. Rounding errors at ~6% are closer to mean-zero, so this matters less, but say so.

*Fix:*
- Do a rounding-aware comparison: round WordleBot to integer percent before pairing, or use interval-censored likelihood.
- Drop "the tweets agree" at t = 1.
- Report interval bounds for MCM s₁ in Table 3.
- State the COMAP rounding convention, if known.

### M4. The priming ablation changes two factors; the prior used for set O is inconsistent with set R; the instance-level evidence is weak
*Locations:* `sec_experiments.tex` §LLM ¶Protocol, set O bullet, ¶Priming ablation; App. B.5; `exp/referee.py` vs `exp/v2/REFEREE2.md`.

- The wave-1 rules say each secret is "drawn from the original (2021-22) NYT Wordle answer list (common words)". The O rules (REFEREE2.md l.118/150) say only that it was "chosen by the NYT Wordle editors". The ablation therefore removes the example word **and** the statement of the prior.
- The worse O performance (3.675 vs 3.375; paired +0.30 [0.10, 0.50]) and the opener change may be caused by the lost prior information, not by de-priming. The paper does not disclose this change.
- For R the same "editors chose" sentence is used to justify s₀ = 1/12972, while O keeps s₀ = 1/2315. That is inconsistent: under the paper's own logic, O's prior should not be the 2315 list.
- The opener is constant within an instance. The real evidence is therefore 8/8 instances opening with crane against 2/4: one-sided Fisher exact **p = 0.091**. Pooling O and R (3/7 crane) gives p = 0.026.
- "Largely caused by the example" is suggestive, not established.

*Fix:*
- Disclose the rules change.
- Either rerun O with the wave-1 source sentence minus the example (a clean one-factor ablation), or soften the claim to "the example and the prior statement together".
- Report instance-level counts and tests.
- Apply the s₀ convention consistently.

### M5. Unit of analysis, clustering, multiplicity and equivalence claims in the LLM study
*Locations:* Table 4 (CIs "bootstrap over games"); ¶Defense 1 ("paired difference −0.27, CI −0.50 to −0.03"); ¶Defense 2 ("converts information into control at about the rate of an exact Bayes-greedy solver"); Conclusion.

- Games are nested in 3–4 instances per set, and strategy (the opener, at minimum) is constant within an instance. Game-level bootstrap CIs are therefore anti-conservative. `ai2_summary.json` already contains `s_ai_cluster_ci`, but the paper does not report it.
- My re-analysis of agent − Bayes guesses:

  | set | difference | cluster bootstrap (over instances) | exact sign test | Wilcoxon |
  |---|---|---|---|---|
  | R | −0.267 | [−0.40, −0.10] (3 clusters, itself unreliable) | p = 0.057 | p = 0.033 |
  | O | +0.175 | [−0.025, 0.35] | — | p = 0.18 |
  | M | −0.033 | [−0.30, 0.30] | — | p = 0.81 |

- Across the four set-level agent–Bayes contrasts plus the O-vs-wave-1 and s_k contrasts, the R result does not survive any multiplicity correction. It is in any case against a deliberately mis-specified baseline (uniform over 12,972 words).
- "At about the rate of the solver" (M) is an equivalence claim. It needs a pre-specified margin and TOST. With n = 30 and 3 instances, a CI of ±0.3 guesses is wide relative to the Bayes-greedy vs consistent-random gap (0.24 guesses on M).
- Mean guesses also measure conversion only indirectly. Report Γ_t and ρ_t per round with cluster CIs, as is done for the reference agents.
- No power analysis or pre-registration is mentioned. Label the post-hoc analyses (for example, the inconsistent-guess analysis) as exploratory.

*Fix:*
- Report instance-clustered CIs (or a mixed model with an instance random effect), exact paired tests, and a Holm correction across the set contrasts.
- Replace "converts at about the rate" with an equivalence statement and margin, or soften it.
- Increase the number of instances (≥10 per set) if the claim is to stand.

### M6. Blindness, tool restrictions and contamination defenses are unverifiable as deposited
*Locations:* `sec_experiments.tex` ¶Protocol ("blind to the study and with no tools other than curl"); `sec_engineering.tex` ¶Agents, ¶Disclosures (iii); Table 1 caption; Reproducibility statement.

- **curl is a general network and file tool.** It can read `file://` paths (the secrets are on the same host) and the internet. The set-R answers are served by the NYT endpoint (`nytimes.com/svc/wordle/v2/{date}.json`) that the authors themselves used. The referee logs cannot detect such access.
- **The shared skills directory contained a study-describing skill.** Subjects are Hermes subagents that share `~/.hermes/skills`, and the skill index is shown to every agent. A skill describing this very study (`research/research-paper-production`, which covers hidden-world tasks, s₀, priming and contamination design) had reference files created at 13:35 PST on 27 Dec. That is during the last minutes of wave 2 (games 12:30–13:38 PST) and before every engineering run (16:40–19:54 PST, from the referee logs). Its SKILL.md was last modified at 21:06, so its content at run time is unknown.
- **No player materials are deposited.** The verbatim player prompts (including the A/B manipulation and the "do not create skills" instruction) are not in the repository. Transcripts are "available" but not deposited.
- **Model details are missing.** The model ID/version, sampling settings and training cutoff (with its source) are not stated. The cutoff appears to rest on the probed instance's self-report ("memory ends around 2024 or early 2025").

*Fix:*
- Deposit verbatim prompts and transcripts.
- Audit them programmatically for `file://`, external hosts, skill/memory loads and file reads, and report the counts.
- State the model ID, version, temperature and documented cutoff.
- For future runs, sandbox the subjects (network egress limited to the referee; a fresh skills directory) rather than relying on instructions.

### M7. The A-vs-B "price of computation" claim does not hold information or resources fixed; the decomposition summary contradicts the data
*Locations:* `sec_engineering.tex` ¶Reasoning alone versus…, ¶Where the reasoning-only agent loses, ¶Interpretation ("With the information held fixed… It is paid at the conversion step in every family"); `sec_discussion.tex` ¶Empirical evidence ("the gap is computation, not information"); `sec_contrib.tex` item 7.

**Information is not held fixed in the realized sense:**
- Information *used* differs: control A used 64 bits against B's 114 (5.7 vs 10 experiments).
- A's logic queries carry 81% of the maximal expected information, against 100% for B.
- In hydraulics, A's experiments left 222–538 consistent worlds, against 1–2.5 for B. By the paper's own count, 10 of the 15 hydraulics losses are acquisition losses.

**Other resources and affordances differ:**
- Wall-clock time from the referee logs: logic e4 took 65.6 min against 6.8 for e1/e2; hydraulics v4 73.7 min against ~29 for v1/v2.
- B could script its referee calls. v3 submitted all 10 tasks by script in 4.6 minutes, at sub-second spacing, and started only after v4 had finished. Isolation of the scratch directories and absence of carry-over from v4 should be documented.

**The summary contradicts the decomposition:**
- "Paid at the conversion step in every family" conflicts with the logic data (e1's 3 failures are all acquisition) and the hydraulics data (10/15 acquisition).
- In airfoil the posterior-expected successes are A 0.46 and B 0.50, i.e. essentially equal.
- The logic and hydraulics decompositions are binary ("truth = posterior mode"; "the Bayes design succeeds on the truth"). That makes them luck-dependent on n = 7 and n = 15 failures. The posterior-expected decomposition used for airfoil and hydraulics in App. D is the right one: for hydraulics it gives conversion loss ≈ 0.10–0.13 and acquisition loss ≈ 0.45–0.47.

**The statistics overstate independence:**
- McNemar p = 2×10⁻⁹ treats 80 task pairs as independent. Outcomes are clustered within 16 instances (2 per cell).
- An instance-level analysis still supports a real gap. A-instance successes are 7, 6, 6, 7, 3, 1, 5, 5 and B-instance successes are 10, 10, 10, 10, 10, 10, 7, 6 (out of 10). Mann–Whitney gives p = 0.003, and the paired sign test is 8/8 (two-sided p = 0.008).
- Report it that way.

*Fix:*
- Reword to "with the *available* experiment budget fixed".
- Report time/tokens per condition.
- Use posterior-expected acquisition/conversion losses for all four families.
- Correct the Interpretation and Discussion sentences.
- Add instance-level tests.

### M8. Reference agents and s₀: fairness, labelling and direction of bias
*Locations:* `sec_contrib.tex` item 7 and `sec_engineering.tex` ¶Reasoning alone ("Bayes-optimal reference agents", "reached the information-greedy reference"); ¶When the channel cannot reveal…; Table 5; App. D.

- **Labelling.** The references are *information-greedy experiments + posterior-optimal design*. That is not a Bayes-optimal policy. In control the posterior is a 64-particle MCMC approximation, and the agent picks from the same grid that defines the settling bound. "Bayes-optimal reference agents" is therefore a mislabel.
- **Airfoil fairness.** The airfoil references hold the exact frozen XFOIL table, which players cannot obtain (downloading was forbidden). This breaks the premise of §6 that "the only thing an agent does not know is θ". The airfoil family is not an exact instance of the hidden-θ design for the AI players, and it should not enter the pooled A/B or "matches the references" claims on equal terms.
- **Direction of s₀ bias.** s₀ in control (a 6364-design grid) and hydraulics (the best 30 upgrade sets from a 6000-world screen) is a maximum over a *restricted* design set, so it is a lower bound on s₀. Γ = log₂(s/s₀) is therefore biased *upward*. State this, and give the excluded-set bound (hydraulics already has a Wilson upper bound of 0.066) in the main text.
- **Unwinnable tasks.** Airfoil specifications set from a prior quantile make 6/20 tasks unwinnable (prior 20.6%), unlike hydraulics, which conditions on feasibility. This wastes power, and "13 of the 14 winnable" conditions ex post on the realized θ.

*Fix:*
- Relabel the references.
- Separate airfoil from the "price of computation" pool, or give the players the same table.
- State the direction of the s₀ bias.
- Condition airfoil tasks on feasibility in future task sets.

### M9. The memorization probe is n = 1 instance; the certificate is mis-scoped and not tied to the relevant contamination
*Locations:* `sec_experiments.tex` ¶Defense 3; `sec_discussion.tex` §Certified contamination, worked example; contribution 5 ("certifies at least 7.29 bits of memorized information with 95% confidence").

- One instance produced one sample of 40 answers. Clopper–Pearson treats the 40 items as iid Bernoulli with a fixed p. The bound applies to that transcript, not to "the model", whose recall is stochastic across instances and samples.
- The 7.29 bits I verified (`beta.ppf(0.05, 6, 35)` = 0.06740 → 7.2857) is arithmetically correct but mis-scoped.
- "R = 0 for a date cue" is not strictly true. Date context carries information (the paper's own Thanksgiving/`feast` example).
- The contamination that matters for the games is *set-level*: knowing the 2315 list or the 2022 answer set, which is the prior advantage. The probe even shows 6 wrong-day hits inside the 40-word set, but set-level knowledge is not quantified.

*Fix:*
- Run ≥5 instances with repeated sampling and report a cluster-robust lower bound.
- Add a set-membership probe (2315 list and 2022 answers against decoys).
- Qualify "R = 0" as "R ≈ 0 up to calendar context".

---

## 4. MINOR issues

1. **Comparator inconsistency (M paragraph).** The text says "3.725 for consistent-random" but Table 4 gives 3.707 on the same secrets. The 3.7254 figure is the all-7776 value. Use the same-secrets value next to the same-secrets Bayes value.
2. **Set-R ceiling argument.** "At least one such win in 30 games has probability up to 0.39" assumes the secrets are uniform over 12,972 words, which the paper says they are not. Under a mis-specified prior the ceiling says nothing about realized draws. Say that no ceiling test is possible for R, and drop the R Γ values (up to 13.66 bits, which exceeds log₂ 2315) from any interpretation.
3. **Humans' "share of ceiling".** The 75% figure divides human s₂ by the in-game-only ceiling, although the same population carries ~3 bits of outside information (chain rule). Either remove the outside-information contribution (e.g., s₂ − ε) or note that it is a mixed quantity. The effect is small (ε ≈ 0.3 pp out of 4.9%).
4. **Kaggle estimates.**
   - The Table 3 caption says Kaggle columns "pool games"; RESULTS_v2 says "day-bootstrap CI". State the CI method.
   - Pooling over games weights days by tweet volume, which depends on the answer. The uniform-prior expectation requires equal weights per day. Give day-mean versions (RESULTS_v2 has 1.24 [0.84, 1.62] for the regular cohort).
   - Clopper–Pearson by user-count group ignores within-user clustering. Use a user-cluster bootstrap for multi-tweet groups.
   - The text quotes 0.120% (Jan–Nov) while Table 3 has 0.092% (post-launch) for nominally the same cohort. Label the windows.
5. **Day-mean vs pooled.** Explain that the day-mean (3.05 bits) is the uniform-answer estimand and the pooled rate (3.32) is not.
6. **No-repeat prior.** Give CIs for all columns of the no-repeat row. A knowledgeable 2022 player also knew which words the NYT had removed, so that prior is still not the most generous blind prior.
7. **Logic decomposition.** "All 3 failures of e1 are acquisition failures… all 4 of e2 are conversion failures" rests on n = 7 binary outcomes. Use posterior-expected losses (M7).
8. **Ground-rule breaks (Disclosure ii).** Give counts per instance and condition. State whether scripted referee calls were permitted in B (v3, v4).
9. **"Independently re-derived".** Document per-instance scratch isolation. Note that v3 began after v4 finished.
10. **Plug-in entropy "12.85 bits, a lower bound".** Plug-in entropy is negatively biased in expectation but is not a bound. Say "plug-in estimate (biased low)".
11. **η in control/hydraulics.** The paper itself calls η uninformative there. Grey it out or drop it from Table 5 to avoid misreading (e.g., B's η < A's in control).
12. **Fig. 2 / Table 3.** Mark which quantities are certificates (one-sided) and which are descriptive (two-sided).
13. **Table 4, R row.** "Bayes-greedy, same secrets 4.200" uses a prior known to be wrong. Put the 2315-prior solver (3.833) on the same footing, since it is the more meaningful comparator.
14. **"LLM agents" (Conclusion, abstract).** Results come from one model. Say "one LLM (Claude, Opus-class, version X)".
15. **The engineering task sets are now public** (seeds in the repository; Disclosure v). Consider keeping held-out seeds private so that future comparisons remain uncontaminated.
16. **Wave-1 memory cue.** The wave-1 rules told the agent the secrets come from the 2021–22 list, and the probe shows partial memory of 2022. With 0/40 first-guess hits this probably had no effect, but the ablation discussion should mention it.

---

## 5. Numbers spot-checked against NUMBERS.md and the outputs

All values were recomputed or read from the files listed. ✓ = matches the paper.

| # | paper value | source checked | status |
|---|---|---|---|
| 1 | Bayes t=1: s=0.0190, Γ=5.459, I=5.886, Λ=127, ρ=0.346 | `exp/out/agent_metrics.csv` | ✓ |
| 2 | Bayes t=2: s=0.5447, Γ=10.300, Λ=1342, ρ=0.940 | same | ✓ |
| 3 | Blind t=5: Λ=1672.05, Γ=2.585, ρ=0.0036 | same | ✓ |
| 4 | n(trace)=150, slate 147, crane 142, soare 127; 0.0648; 7.23 bits | `exp/out/ai_pooled.json` (ceiling) | ✓ |
| 5 | WordleBot s₁ 0.358% [0.268, 0.516]; 3.05 bits [2.63, 3.58] | `v2_forensics.json` | ✓ (CI 0.2680–0.5158) |
| 6 | No-repeat 2.75 bits; s₂ 0.0489 [0.043, 0.055]; 75%; mean 4.01 | same | ✓ |
| 7 | s₁ > s₀ on all 268 days | `v2_forensics.json`; recomputed from per-day CSV (0 days ≤ s₀) | ✓ |
| 8 | Drop top1 2.74, top10 2.55, median 0.23% → 2.41, no-repeat 2.10, excl. launch week 2.97 | `v2_robustness.json` | ✓ numerically; the median-day interpretation is invalid (M2) |
| 9 | MCM post-launch 0.336% [0.242, 0.441]; 2.96; s₂ 0.0607 (94%) | `v2_forensics.json`, `v2_compare_2022.csv` | ✓ numerically; rounding unaddressed (M3) |
| 10 | Ratio 0.94 [0.68, 1.28]; s₂ diff +1.19 pp [0.88, 1.47]; −4.0/−8.5/−5.2/−0.8 | `v2_compare_2022.csv` | ✓ |
| 11 | Pre-launch MCM 0.864% → 4.32 bits; s₂ 0.0698 (108%) | `v2_compare_2022.csv` | ✓ |
| 12 | Kaggle all 0.94%, s₂ 0.0999 (154%) | `v2_compare_2022.csv` | ✓ |
| 13 | Median 98,164 plays/day; hard share 20% | `v2_summary.json` | ✓ |
| 14 | One-time posters 10.1%, 36.6% ≤2 | `kaggle_selection.csv` | ✓ |
| 15 | 2026: 3.45 [3.30, 3.62]; WB users 2.39 | `v2_forensics.json` | ✓ |
| 16 | Wave 1: 3.375; per-instance 3.0–3.8; crane 40/40 | `exp/out/ai_per_game.csv` | ✓ |
| 17 | O: 3.675; salet 20/crane 20; O − wave 1 +0.30 [0.10, 0.50] | `ai2_summary.json`, `ai2_per_game.csv` | ✓ |
| 18 | R: 3.933; Bayes 4.200; diff −0.267 [−0.50, −0.03]; slate 20/crane 10 | same | ✓ |
| 19 | M: 3.433 (distribution 2:1, 3:16, 4:12, 5:1); Bayes 3.467; diff −0.033 [−0.30, 0.23] | same | ✓ |
| 20 | M consistent-random "3.725" in text | `ai2_summary.json` same-secrets = 3.707 | **✗ inconsistent with Table 4** (minor 1) |
| 21 | P(≥1 win) 0.39 (R), 0.61 (M) | recomputed 0.390, 0.606 | ✓ arithmetic (R logic invalid, minor 2) |
| 22 | Probe 6/40; CP lower bound 0.0674 → 7.29 bits; point estimate 8.44 | `memorization_probe.md`; `beta.ppf` | ✓ |
| 23 | Wilson: 13/20 [0.43, 0.82]; 4/20 [0.08, 0.42]; 10/20 [0.30, 0.70]; 20/20 [0.84, 1] | recomputed | ✓ |
| 24 | McNemar 34 vs 1, p = 2.1×10⁻⁹; per family 0.016/0.016/3×10⁻⁵/0.375 | recomputed; `exp/eng/out/summary.json` | ✓ |
| 25 | Logic Γ A 8.86 [8.28, 9.20], η 0.554; B 9.48 | `summary.json` | ✓ |
| 26 | Hydraulics A Γ 1.19 [−0.12, 2.25], L 31.4; B L 27.6 | `summary.json` | ✓ |
| 27 | Control L: A 64, B 114 | `summary.json` (64.2, 114.0) | ✓ |
| 28 | Logic K=4 greedy η 0.98, random 0.86; blind 2/1000 | `logic/out/calibration.json` (0.9776, 0.8562) | ✓ |
| 29 | Hydraulics s₀ 0.0877 [0.0862, 0.0894]; feasible 0.6597 | `fluids/out/s0.json` | ✓ |
| 30 | Hydraulics p_post submitted 0.40/0.35 vs Bayes 0.50/0.48 | `player_conversion.json` | ✓ (spot rows) |
| 31 | Airfoil p_bayes 0.56/0.68/0.47/0.62; p_post 0.46/0.45/0.42/0.58; airfoil L A 15.8, B 13.4 | `airfoil/out/ai_analysis.md` | ✓ |
| 32 | Inconsistent guesses: 15, median 13 candidates, 3.26 vs 3.18 bits; sure wins 27/27 | `ai_pooled.json` | ✓ |
| 33 | ε ≈ 0.32%, MI ≈ 0.035 bits | derived (NUMBERS.md) | ✓ |
| 34 | Control s₀ 0.0149 [0.0116, 0.0192] | `summary.json` | ✓ |
| 35 | Airfoil s₀ mean 0.0916 (0.062–0.098) | `summary.json` | ✓ |

**Traceability verdict:** 34 of 35 values match exactly; one text/table inconsistency (#20). NUMBERS.md is accurate and well organised. The problems lie in interpretation and statistical form, not in transcription.

New quantities this referee computed (not in the paper; scripts run in a scratch interpreter, not saved):
- MCM s₁ rounding bounds [0.220%, 0.836%].
- WordleBot values rounded to integer percent give a mean of 0.146%.
- Distribution-free lower bounds: 1.69 / 1.76 / 1.41 bits; one-sided bootstrap lower bound 2.66 bits.
- Fisher test on openers: p = 0.091 (O only) and 0.026 (O + R).
- Instance-cluster CIs and exact/Wilcoxon tests for O/R/M.
- Instance-level Mann–Whitney p = 0.003 for A vs B.
- Per-instance wall-clock times from the referee logs.

---

## 6. Strengths

- **Exactness where it is possible.** Table 2's revelation factors are exact over all 2315 answers, and the integer check of T1 (max excess 0) and the attainment by consistent-random are clean demonstrations.
- **Honest self-correction.** The superseded 3.44-bit and 97.6%-of-ceiling claims are explained, and the paper withdraws "matches or beats the solver".
- **Good defensive design.** The language-free M game with RNG secrets, verified feedback (7776² pairs against a Lean kernel), post-cutoff engineering tasks with exactly stated priors, placeholder-only rules after the priming lesson, and identical tasks across conditions.
- **Provenance.** SHA-256-pinned raw data, append-only logs, recomputed feedback, and a NUMBERS.md that is correct in every spot-check.
- **Data forensics.** The offset fix in WordleBot is careful, and so is the evidence that the 2022 files are a 2026 re-export.
- **A useful idea.** Using a model-agnostic ceiling as a contamination certificate is useful and stated with appropriate caveats ("lower bound only; cannot certify absence").
- **Careful theory–experiment bridge in the engineering families.** The quantized alphabets make L explicit, the logic family is the one where η is meaningful, and the paper says so. The posterior-expected decomposition is used for airfoil and hydraulics.
- **Disclosures.** The player-created skills incident is disclosed. I checked it against the referee-log timeline: control B finished at 02:20 UTC, only hydraulics ran later, and logic and airfoil ran before or concurrently.
