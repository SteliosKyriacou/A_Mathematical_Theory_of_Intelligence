# Response to the Round-1 Reports

**Manuscript:** *A Mathematical Theory of Intelligence* (S. Kyriacou)
**Revision date:** 27 December 2026. **Files:** `paper/main.pdf` (author-list version) and `paper/main_submission.pdf` (venue-policy version, sole human author). Main body (Introduction to Conclusion) is now **29 pp**, down from 34; the total is 55 pp including the ethics, contribution and reproducibility statements, the appendices (the proofs now live in a new Appendix "Proofs") and the references.

We thank the four referees for unusually detailed and constructive reports. Below, every numbered point is listed with what we changed (section or file) or, where we did not change it, our reasons. "§" numbers refer to the revised paper.

**Structural changes overall:**
- Related work is now §2, directly after the Introduction.
- The AI contribution statement is at the end of the paper.
- There is a new Ethics and Data Statement.
- The Introduction has an explicit **Scope** paragraph and a paragraph on **how far the Shannon analogy goes**.
- There are new results:
  - attainable control Γ\* and agent efficiency ε = Γ/Γ\* (Def. `def:attainable`, Thm `thm:attainable`);
  - a variable-length chain rule (Thm `thm:tree`);
  - a sequential version (Thm `thm:sequential`);
  - general world spaces (Prop. `prop:general-theta`);
  - a joint input–output limit (Thm `thm:io`);
  - the Shtarkov identity (Thm `thm:shtarkov`);
  - a certificate lemma with a Fano-type Shannon counterpart (Lemma `lem:certificate`, Prop. `prop:fano`).
- The open problem is reformulated.
- The repository was cleaned up:
  - pinned environment;
  - raw NYT files removed;
  - answer keys published;
  - commit–reveal helper;
  - systemd templates;
  - XFOIL build script;
  - deposited LLM transcripts.

**Not changed, at the human author's decision:** the title. The author list of `main.pdf` is also kept; it lists six Claude agents, while `main_submission.pdf`, the version for submission, lists the human author only. Both decisions are discussed under R4 Recommendation, M1 and M10.

---

## Referee 1 (theory, proofs, formalization)

**M1. Open Problem 1 is ill posed (the supremum over goals makes the price of computation zero).** *Changed.* §8 (`sec_computation.tex`) is rewritten:
- **Goal-relative definition.** Def. `def:bounded` defines resource-bounded attainable control Γ\*_T and the price of computation Δ_T = Γ\* − Γ\*_T ≥ 0.
- **Asymptotic statement.** Single instances are trivial (lookup table), so everything is stated for families with polynomial T. The blind baseline is hard-wired at size O(log|A|).
- **Echo construction.** Your echo construction is Remark `rem:echo`, which explains why the goal-uniform version is trivial ("the goal contains the decoder"). This includes the one-way-permutation variant.
- **Identification goals.** For identification, Δ_T equals unpredictability entropy minus average min-entropy, which links it to known computational entropies.
- **Example `ex:owf` corrected.** Computation costs all of Γ\*, but that is about 1 bit out of 2n. The sentence claiming the price can be "the entire revealable information" is deleted.
- **New Example `ex:invert`.** Here Δ_T is at least c·R under exponential hardness.
- **Open problem restated.** It now asks for (i) characterization, (ii) a goal-uniform version over restricted goal classes and (iii) measurement. Undefined condition (iii) of the old statement is gone.
- **Citations.** HILL/unpredictability entropy and V-information are cited.

**M2. η = Γ/R is not a sound measure of intelligence.** *Changed.* §3 (§`sec:measure`):
- **New measure.** Attainable control is Γ\*(S,P) = log(s\*/s₀), with Γ ≤ Γ\* ≤ R (Thm `thm:attainable`, Lean). The agent efficiency ε = Γ/Γ\* is goal-relative; the channel relevance is κ = Γ\*/R.
- **η demoted.** η = εκ is kept only as a "ceiling ratio".
- **Interactive tasks.** Acquisition and conversion are defined through the budget-K attainable control (eq. `eq:decomp`). For identification under a uniform prior this coincides exactly with the Wordle ratio ρ.
- **Shannon acquisition.** The Shannon-entropy "acquisition efficiency" is relabelled as a different quantity.
- **No intelligence claim.** The Introduction no longer calls any single number "intelligence" (see m16).
- **Engineering.** Tables report ε_ref = Γ/Γ_ref, an upper bound on ε_K.

**M3. Forensic and contamination "bits" are max-leakage bits.** *Changed.*
- Lemma `lem:certificate` states the certificate R(P′) ≥ log(s/s₀) − R(P). It is stated relative to the reference prior, with an explicit i.i.d. sampling model for the confidence version and a statement of the units.
- Prop. `prop:fano` gives the Shannon counterpart: I ≥ d(s‖s₀) − I(θ;O). The values are 0.006 bits per play for WordleBot and 0.40 bits per cued item for the probe.
- All forensic numbers are now called worst-case bits.
  - Abstract: "worst-case (maximal-leakage) bits".
  - Probe: "certifies a memory channel worth at least 7.29 worst-case bits per cued item under an i.i.d. model, for that transcript". "Holds … memorized information" is deleted.
- Prior mismatch is stated in the lemma and in §9.1.

**M4. "Paid in the same currency" holds only relative to an arbitrary reference prior.** *Changed.*
- §4 (`sec:nature-nurture`) is rewritten and labelled as interpretation, not a result. It states that knowledge of π is free and that innate bits depend on a hyperprior. It works your example: a Wordle frequency prior is worth 2.49 worst-case bits relative to uniform. It also notes that the policy-as-design bound is vacuous.
- Reference-prior dependence is stated in the Introduction (Scope) and in §9 ("a property of the measure, to be reported with every number").
- The slogan is qualified in the abstract, Introduction and Conclusion.

**M5. Scope: static world, one terminal action, finite sets.** *Changed.*
- Thm `thm:sequential` covers whole action sequences against an open-loop baseline (Lean), and replaces the padding trick in the general statement.
- Prop. `prop:general-theta` covers measurable Θ and A with countable O, using sup or ess sup (paper proof, Appendix Proofs).
- A dynamics remark (θ = full response function, so Θ and R become very large) is in §3 and §9.
- The Scope paragraph in §1 states the static, single-decision scope.

**M6. "All theorems are proved in Lean" overstates; Lemma 4 does not cover its use.** *Changed.*
- §5 lists exactly what is and is not machine-checked; abstract and Introduction no longer say "all theorems".
- Lemma `lem:random` is now in conditional, coin-dependent form and is formalized.
- Formalized: Prop. 3 (`ml_attains`), Prop. 6 (`consistent_attains`) and Cor. 5. Cor. 5 instantiates T1 and the chain rule with the verified Wordle kernel (`wordle_ceiling`, `wordle_ceiling_two`, `hist_kernel`), so Wordle.lean is now connected to the theory.
- The M ≥ 1 remark is removed (it was an x/0 = 0 artefact), and the wording now says "strict positivity".
- Not formalized, as stated in §5: Props. `prop:mi`, `prop:fano`, `prop:general-theta`; the statistical part of the certificate lemma; and the randomized extension of Cor. 5.

**M7. Engineering tasks: the information bound used is not the one the theorems give.** *Changed.*
- Thm `thm:tree` gives Λ ≤ max over paths of Π|O_q| for variable-alphabet, variable-length adaptive strategies (Lean `revelation_tree_le`).
- Worst-case R per family is now used: 16 / 115.45 / 17.32 / 7.81 bits. The mean "L used" is reported only descriptively.
- "Information held fixed" is replaced throughout by "the same experiment channel and budget available". The extra premise that choosing experiments well is itself computation is stated (§7, §8).

**M8. The Shannon analogy is asserted rather than earned.** *Partly changed.*
- We proved your suggested joint input–output limit, log M + log s ≤ R(P) + C_∞(W̄_π) (Thm `thm:io`, Lean `input_output`).
- We also proved the Shtarkov identity linking T1 and T5 (Thm `thm:shtarkov`).
- The framing is toned down. §1 now has a paragraph "How far the Shannon analogy goes": one-shot converse only, no coding theorem, tightness only for the most favourable goal, no rates or separation. It cites Shannon's "The Bandwagon".
- Related work places the work in the value-of-information literature (§2).
- *Not done:* an achievability ("value of r bits") characterization for a fixed goal. We consider it a substantial new problem and mention it as open.

**m1.** "Adds up" → "is subadditive (at most adds up)" after T3; "adds up" is removed from the abstract.
**m2.** T5 now says "at most" and has a note on overlapping worlds. The unsupported "same quantity" claim is replaced by the exact Shtarkov link (Thm `thm:shtarkov`).
**m3.** The support-only dependence is stated, and Λ ≤ min(|O|,|Θ|) is added to Cor. `cor:card` (Lean `revelation_le_card_worlds`). The Introduction displays the min.
**m4.** The Sibson/Arimoto remark is corrected (any full-support prior; the two coincide at every order).
**m5.** Conventions are stated: Γ = −∞ at s = 0; s₀ = 0 excluded; s > 0 implies s₀ > 0; Γ ≤ log(1/s₀) uses S ≤ 1.
**m6.** Prop. `prop:mi` proof is restricted to p(o) > 0, and I = I(θ;O) is defined in general.
**m7.** Prop. `prop:tight-any` is now a sup over (A, π, S) with s₀ > 0, says "over all goals" and is renamed.
**m8.** The coin law is renamed ν.
**m9.** The padding convention is Def. `def:padding`. Prop. `prop:consistent` requires the guess set to contain Θ and holds seed by seed.
**m10.** Cor. `cor:wordle` explains why k = 2 is attained. The sharper 238^{k−1}/M bound (feasible patterns) is noted.
**m11.** Example assumptions are stated (one-way permutations, non-uniform poly-size circuits, the Goldreich–Levin modification revealing r).
**m12.** Added, with full verified references (§1 "What is new" and §2):
- max-information (Dwork et al. 2015; Rogers et al. 2016);
- maximal-leakage generalization (Esposito et al. 2019, 2021);
- Chen, Guntuboyina & Zhang (JMLR 2016) and generalized Fano;
- Blackwell 1953, DeGroot 1962, Howard 1966;
- Russo & Van Roy (JMLR 2016).
**m13.** Theorem 5.1 of Alvim et al. (2012) is the result. The name "miracle theorem" appears in Alvim et al. (CSF 2014), as R4's check also found. The text says "their Theorem 5.1, later called the 'miracle theorem'", and the hypothesis of nonnegative gain functions is stated (§2).
**m14.** App. A notes that `one_le_revelation` needs only Σ_o P = 1.
**m15.** "A ceiling that no player can beat" → "no agent can beat in expectation over a uniformly drawn answer (an outcome-selected subpopulation is not such an agent)" (§6.2, §9.1).
**m16.** The Introduction now presents the opening sentence as a working definition and says explicitly that no single number is identified with intelligence. Γ, Γ\*, R and their ratios are reported together as a profile of one agent on one task.
**m17.** Fig. 1 is redrawn with the gain function as an evaluator (see R4 minor 18). The caption states that T4 is for singleton goals, and a note after T4 treats disjoint target sets.

## Referee 2 (empirical design, statistics)

**M1. The "unbiased" baseline.** *Changed.*
- "Unbiased" is removed everywhere. The sample is now described as "outcome-inclusive (failures counted), population-specific, inclusion undocumented and possibly outcome-dependent".
- Table 3 has the normal/hard split (3.22 / 2.03 bits) and the 2026 general sample versus WordleBot users (3.45 / 2.39 bits) as heterogeneity checks.
- The certificate is scoped to plays in the sample (ε ≈ 0.3% of plays), not to "what humans know" (§6.2, App. B.3, abstract, contributions, Conclusion).

**M2. Statistical form of the certificates; the median-day claim.** *Changed.*
- One-sided 95% lower bounds: 2.66 bits (percentile bootstrap) and 2.68 bits (bootstrap-t).
- A distribution-free Markov/Clopper–Pearson bound, simultaneous over 23 fixed thresholds, gives 1.61 bits. The abstract quotes 1.6.
- The median-day claim is deleted (the Markov bound at the median is 1.41 bits).
- "Every day > s₀" is turned into a binomial test.
- Day-mean versus pooled estimand is explained, and the exchangeability assumption is stated (§6.2, App. B.3, `exp/v2/forensics_r1.py`).

**M3. MCM rounding.** *Changed.*
- Interval bounds for MCM s₁ are in Table 3: [0.220, 0.836]% → [2.35, 4.28] bits.
- A matched-rounding comparison shows that tweets exceed WordleBot at t = 1, by about 1.55× (CI 1.10–1.91).
- "Tweets agree" is withdrawn.
- The s₂ interval of 78–109% is given, and the COMAP rounding convention is stated to be undocumented.

**M4. The priming ablation changes two factors.** *Changed (not rerun).*
- The rules change is disclosed (§6.3, App. B.5).
- Instance-level Fisher tests are reported (p = 0.091 for O; p = 0.026 for O + R).
- The claim is softened to "the example word and the statement of the source list together".
- The s₀ convention is made explicit: O uses 1/2315; R has an unknown distribution and is descriptive only, with both solver priors shown.
- *Not done:* a one-factor rerun. No new subjects were run for this revision; the rerun is listed as future work in §9.2.

**M5. Unit of analysis, clustering, multiplicity, equivalence.** *Changed (no new instances).*
- Table 4 now reports instance-cluster CIs, instance-level tests and a Holm correction across the five contrasts (all adjusted p ≥ 0.19).
- "Converts at the rate of the solver" is replaced by "no detectable difference; equivalence within ±0.25 guesses not established" (TOST p = 0.17). The abstract and Conclusion are changed accordingly.
- Post-hoc analyses are labelled as such.
- *Not done:* ≥10 instances per set. This is acknowledged as a limitation (§9.2).

**M6. Blindness and tool restrictions are unverifiable; model unspecified.** *Changed.*
- All 36 prompts and full transcripts are deposited (`exp/transcripts/`), with a programmatic audit:
  - 0 external hosts, 0 `file://` URLs and 0 mentions of nytimes;
  - 0 skill or memory loads;
  - condition-B subjects only accessed their own scratch directories.
- The study-describing skill appeared in the engineering subjects' skill index by its one-line description and was never loaded; this is disclosed.
- Instruction-only enforcement is disclosed in §9.2.
- The model is now specified: `claude-opus-5-5` (Anthropic API, Hermes harness, 27 Dec 2026, medium reasoning effort, provider-default sampling). We state that the training cutoff could not be verified from a public source; the 0/30 recent-puzzle probe supports set R (Ethics and Data Statement, §6.3).
- *Not done:* sandboxed reruns. These are recommended for future runs (§9.2).

**M7. The A-vs-B claim does not hold information or resources fixed.** *Changed.*
- Wording is now "the same experiment channel and budget available", with the premise that choosing experiments is computation (§7, §8).
- Time, tokens and experiments per condition are in Table `tab:eng-effort`.
- The instance-level sign test is now the primary test (8/8 matched pairs, p = 0.008; Mann–Whitney p = 0.002; instance-cluster CI 25–60 points). McNemar is secondary, with Holm correction per family.
- The posterior-expected acquisition/conversion decomposition is used for logic, hydraulics and airfoil; control is not computable.
- "Paid at the conversion step in every family" and "the gap is computation, not information" are replaced by a family-specific statement: mostly acquisition in logic, both steps in hydraulics, more conversion in airfoil (n.s.), undetermined in control.
- Scripted referee calls in B (permitted), v3 starting after v4, and scratch isolation are documented.

**M8. Reference agents and s₀.** *Changed.*
- The references are relabelled "information-greedy reference agents (greedy-experiment posterior agents, not Bayes-optimal)" in the abstract, Introduction and §7.
- The airfoil references used the exact XFOIL table, which players lacked; this is disclosed, and results are also given without airfoil (6/6 pairs, p = 0.03).
- The upward bias of Γ from s₀ computed over restricted design sets is stated, with sensitivity analyses.
- Airfoil winnable-task success and prior-quantile infeasibility are stated.

**M9. The memorization probe is n = 1.** *Changed (no new runs).*
- The result is scoped to the one transcript under an i.i.d. model, in worst-case bits with the Shannon counterpart (≥0.40 bits).
- "R ≈ 0 up to calendar context" is stated.
- Set-level knowledge is not quantified, and this is stated.
- *Not done:* a multi-instance probe and a set-membership probe. Both are listed as future work in §9.2.

**Minor points.**
1. M consistent-random now reads 3.707 (same secrets), next to the same-secrets Bayes value.
2. The R ceiling argument and the R Γ values are removed; the text says "no ceiling test possible for R".
3. The share of the ceiling is also given net of ε (71%).
4. Kaggle: day-means with the CI method stated; a user-cluster CI for the regular cohort; windows labelled.
5. The estimand is explained.
6. The no-repeat row is given for all columns. *Partly:* we did not construct a prior that also removes the words NYT dropped.
7. Posterior-expected losses replace the binary logic decomposition.
8. Ground-rule breaks are listed per instance (App. B.5, `exp/transcripts/README.md`).
9. Scratch isolation and "v3 after v4" are documented.
10. "Plug-in estimate (biased low)".
11. η is removed from Table 5, which now reports ε_ref.
12. Certificates (one-sided) and descriptive quantities are marked in captions.
13. The R row shows both solver priors on an equal footing.
14. "One LLM (claude-opus-5-5)" everywhere, including the abstract and Conclusion.
15. Task sets are now public, and the commit-seed protocol is recommended (§7, Reproducibility; see R3 M3).
16. The wave-1 memory cue is discussed in the priming paragraph.

## Referee 3 (formal verification, reproducibility)

**M1. The engineering "information bound" L is not what T1 + T3 bound.** *Changed.* Option (b), formalized: Thm `thm:tree` (Lean `revelation_tree_le`, `_paths`, `_pow`). Option (a) for the reported numbers: worst-case R_max per family, min(K·log max|O_q|, log|supp π|). L_used is descriptive only, and the caption of the results table says which quantity is the ceiling (§7).

**M2. The control family violates the finiteness assumption.** *Changed.* Prop. `prop:general-theta` gives the general-Θ version with finite or countable O (paper proof). The s₀ actually used is stated to be an estimate of a lower bound of the supremum, so Γ is biased upward and the ceiling check is statistical for control and logic (§7).

**M3. The answer keys are not secret.** *Changed (your option a, plus b for the future).*
- All answer keys of the sets used are now **published** in the repository: `exp/eng/{logic,control,fluids,airfoil}/secrets/tasks.json` and `exp/v2/secrets/games2.json`.
- `.gitignore` no longer excludes them; only the raw third-party snapshots behind `games2.json` stay untracked.
- The paper and README state that these sets are public. The secrecy of the seeds, not the generation date, is the operative property.
- `exp/eng/commit_seed.py` implements commit–reveal: it draws a private 256-bit seed and prints its SHA-256 commitment, with verification.
- Analysis scripts now find the keys in a fresh clone.

**M4. Formalization claims broader than formalized; Wordle spec partly vacuous.** *Changed.*
- (a) §5 gives the exact list. Wordle.lean is connected to the theory (Guessing.lean imports both), and Cor. `cor:wordle` is machine-checked for deterministic strategies with the verified kernel.
- (b) `twoPass_eq_feedback` proves that the imperative two-pass algorithm equals the closed form, which fixes left-to-right yellows.
- (c) The generic list facts are relabelled as properties of candidate filtering, not of Wordle.

**Minor points.**
1. `Axioms.lean` now audits 67 theorems, including all Circuit theorems; `axioms_output.txt` is regenerated.
2. `truthTable_eq_denote` and `rowInp_eq_toInp` are added.
3. Lean identifiers are renamed `leakage` → `revelation` throughout; REPORT.md is updated.
4. `lean/REPORT.md` is updated; `lean/MTI/README.md` now has real build instructions.
5. The `#guard` comment is corrected (a compiler test, outside the trusted kernel; §5 says so).
6. The unconditional cardinality corollary is noted in the App. A deviations.
7. T1 now says that s > 0 forces s₀ > 0.
8. **Pinned environment:** `requirements.txt` holds the exact `uv pip freeze` of the CPython 3.11.18 venv (numpy 2.4.6, scipy 1.17.1, pandas 3.1.2, …). The install command is in the README and the Reproducibility Statement.
9. **Absolute paths and side effects.** All `run_all.sh`/`run_refs.sh` scripts use `PY=${PY:-../../../.venv/bin/python}`. `systemctl` restarts of live referees are opt-in (`MTI_RESTART_REFEREE=1`); by default they are skipped with a message.
10. **Referee services.** Templates of all six units, with `%h`-relative paths, are in `deploy/systemd/`; the README gives the portable `python referee.py` entry point.
11. **Kaggle data.** `run_v2.sh` stops with a clear message when the 803 MB CSV is missing, and the README and Reproducibility Statement say it must be downloaded with `--download`.
12. **XFOIL.** `exp/eng/airfoil/build_xfoil.sh` gives the official source URL, its SHA-256 (`5c02…be40`), the one-file patch (double-precision plotlib) and the flags. We tested it: a rebuild produces digit-identical polars to the binary used for the paper (not byte-identical, because of embedded paths). `run_all.sh` builds XFOIL if it is absent.
13. **Stale outputs.** `exp/eng/airfoil/out/calibration.md` is regenerated, so the wording is now "revelation factor"; only timings changed in the JSON. *Not regenerated:* `exp/out/ai_report.md` and `ai2_report.md`. The 354 vs 355 request count differs by `/health` GETs only, and regenerating would churn otherwise identical outputs. New round-1 outputs are current.
14. **Absolute paths in outputs.** New outputs use repo-relative paths. Old committed outputs keep their absolute `exe`/`log` fields. *Not changed:* rewriting them would require rerunning the referees' analyses for no change in content.
15. **NUMBERS.md provenance.** It now says that the Lean names were checked against all six Lean files, with current file sizes and the 67-theorem audit, and it no longer uses an absolute repository path.

## Referee 4 / Action Editor (novelty, related work, presentation)

**Recommendation (reject and resubmit; refocus or split).** We have refocused rather than split:
- The paper now presents the bound and the Shtarkov identity as known background (§1, §2) and develops the evaluation methodology: attainable control, certificates compared with existing tests, and dependence on the reference prior.
- The empirical work is presented as a pilot study of one model.
- The main body is now 29 pp.
- *Not done:* a second model family and more replicates (see M12). The title is kept at the author's decision (see M1).

**M1. Title and framing overclaim.** *Partly changed.*
- The title is kept at the human author's decision. In its place there is an explicit scope statement in the abstract ("Our scope is narrow: single decision problems … with information, not computation, priced") and a Scope paragraph in §1 (single decision, finite or standard Borel worlds, static world, information not computation, worst-case measure, reference-prior relativity).
- "Fundamental problem of intelligence" is removed from the abstract; §1 presents it as a working definition.
- Shannon's "The Bandwagon" (IRE Trans. IT 2(1):3, 1956; verified) is cited where the analogy is discussed.
- *Rebuttal on the title:* the author's view is that the paper does state a mathematical theory of one aspect of intelligence (the information side of single decisions), and that the scope statement in the first paragraph prevents misreading. We accept that this is a judgement call that the editor may overrule.

**M2. The Shannon analogy is structurally inexact.** *Changed.* §1 has the paragraph "How far the Shannon analogy goes", which states:
- the result is a one-shot converse (Polyanskiy–Poor–Verdú);
- there is no coding theorem;
- tightness holds only for the most favourable goal;
- the measure is worst case, not average;
- there are no rates and no separation theorem.

The Figure 1 caption says the correspondence is "structural only". Goal-relevance is addressed by attainable control (Γ\*, ε, κ) and placed next to the information bottleneck, Stratonovich and semantic information (§2).

**M3. Novelty delineation incomplete.** *Changed.*
- (a) The Shtarkov/NML identity is stated and credited as Thm `thm:shtarkov` (Shtarkov 1987; Grünwald 2007, ch. 6), in §1 "What is new" and in §2.
- (b) Prop. `prop:mi` is marked known (Verdú 2015; Issa et al. 2020).
- (c) T4 is marked known as a one-shot converse (Polyanskiy et al. 2010).
- (d) The Wordle ceiling is the folklore decision-tree counting bound (Knuth; Neuwirth; Chvátal). Only the exact guess-2 value is claimed as a new computation.
- (e) T3 is pin-cited to the adaptive composition of maximal leakage (Issa et al. 2020; Esposito et al. 2019) and to max-information (Dwork et al. 2015; Rogers et al. 2016).
- (f) η is demoted to a "ceiling ratio"; ε = Γ/Γ\* is the goal-relative efficiency, and "operational measure of intelligence" is gone.
- (g) *Partly:* theorem headers give the standard names (with attributions such as "Alvim et al. 2012, Thm 5.1"). The three glosses (experience theorem, revelation factor, revealable information) are kept, each mapped once to the standard names in §1 and §2, because here the "secret" is the world and revealing it is the purpose, not a harm. The abstract now says "we collect, extend and formally verify".

**M4. Value-of-information and performance-limit literature missing.** *Changed.* New §2 paragraphs "Value of information and performance limits" and "Information and control" add the following (all verified against Crossref, publisher pages or the JMLR site):
- Kelly 1956;
- Barron & Cover 1988;
- Blackwell 1953;
- DeGroot 1962;
- Howard 1966;
- Stratonovich (Springer 2020);
- Chen, Guntuboyina & Zhang (JMLR 2016);
- Raginsky & Rakhlin 2011;
- Russo & Van Roy (JMLR 2016);
- Tatikonda & Mitter 2004;
- Conant 1969.

The text says what the multiplicative, goal-uniform form buys: it bounds success probability, holds for all goals and priors at once (so the ceiling follows from the channel alone), and composes adaptively, which is what allows certificates. The price is worst-case looseness.

**M5. η depends on the reference prior and saturates.** *Changed.*
- (a) Reference-prior dependence is analysed as a property of the measure in §1 (Scope), §4 (nature/nurture, with a worked example), the certificate lemma and §9, citing our own examples: the late-2026 human data and set R.
- (b) ε = Γ/Γ\* replaces η and does not saturate at log(1/s₀)/R.
- (c) Acquisition is now defined through Γ\*(S, P_τ); the Shannon-entropy acquisition in Wordle is relabelled as a different quantity.

**M6. Wordle forensics: Dilger (2023) and the ambiguous "bits".** *Changed.*
- (a) Dilger (arXiv:2309.02110) is cited in §1, §2 and §6.2. Our claim is narrowed to "expressing the excess as a certified lower bound in bits that composes with in-game information". The sentence "we are not aware of earlier work …" is deleted.
- Short 2022, Cunanan & Thielscher 2023, Lokshtanov & Subercaseaux (FUN 2022), Rosenbaum 2022 and DiSilvio et al. 2023 are added. "Liu 2022" is not cited: we could not identify it unambiguously.
- (b) The abstract says "worst-case (maximal-leakage) bits … carried by about 0.3% of plays", and the Shannon counterpart is given (Prop. `prop:fano`).

**M7. Contamination literature.** *Changed.*
- Added: Oren et al. (ICLR 2024); Golchin & Surdeanu (ICLR 2024); Deng et al. (NAACL 2024, pp. 8706–8719); Zong et al. (ICML 2024, PMLR 235); GSM-Symbolic (ICLR 2025); GSM1k (NeurIPS 2024 D&B); Roberts et al. (ICLR 2024); LiveBench (ICLR 2025); LiveCodeBench (ICLR 2025); Carlini et al. (ICLR 2023); Shi et al. (ICLR 2024). These are in §2 and §9.1.
- The certificate is presented as the inversion of a family of one-sided binomial tests, with a formal comparison to Oren et al. (§9.1, "Relation to existing tests").
  - *What it certifies that a p-value does not:* a magnitude in worst-case bits, which composes with the task's own information. It therefore applies to interactive tasks with R > 0, needs only outcomes, and holds for every agent.
  - *What it assumes:* items drawn from the reference prior; a prior mismatch can create apparent excess, whereas the exchangeability test needs no prior.
- The "future work" probe designs are now presented as existing designs (cue-only, option-shuffle, fresh twins, post-cutoff), with citations.

**M8. NYT terms of use.** *Changed (written permission not obtained).*
- The raw WordleBot/puzzle JSON files are **removed from the repository going forward**: `git rm --cached` on `exp/v2/data/raw_wordlebot/` (4,036 files), and the directory is gitignored except for `SHA256SUMS`.
- Only the derived per-day statistics needed for the paper's tables and figures are kept (`exp/v2/data/wordlebot_daily.csv`). `wordlebot_analysis.py` falls back to them, so the pipeline runs from a fresh clone.
- `run_v2.sh --download` documents how to re-fetch the raw files, for those permitted to.
- New Ethics and Data Statement (paper) and `exp/v2/DATA_ETHICS.md` quote the robots.txt terms and state that permission was not obtained.
- **Git history** before this revision (commits `31dde0e`–`4ecd15d`) still contains the raw files. Whether to rewrite the public history is the human author's decision and has not been done.

**M9. Social-media data ethics.** *Changed.*
- (a) Per-account statements, including the "three accounts … cheating signature" sentence, are removed; findings are reported in aggregate only. No account identifiers or tweet text are released. The Ethics statement says the study used previously published data with no interaction with people, and was not IRB-reviewed.
- (b) The original Kaggle dataset is cited with its CC BY-SA 4.0 licence. The mirror and its identification (by schema and content, not by checksum) are stated, and neither raw nor per-account derived data are redistributed.
- (c) There is now an Ethics and Data Statement covering the NYT data, the social-media data and the LLM subjects.

**M10. Authorship and AI statement.**
- (a) *Partly.* `main_submission.pdf` (human author only) is the version for submission. The policy sentence now cites what we actually found: arXiv's policy (Jan 2023) and COPE's position statement say AI tools cannot be authors. We found no explicit clause in JMLR's author information, and TMLR's LLM policy makes authors fully responsible. All three are cited. `main.pdf` keeps the six Claude agents as authors at the human author's decision.
- (b) *Changed:* the sentence advertising the seven-author version is deleted from `main_submission.pdf`. The build comments no longer call the AI-author build "PRIMARY". *Rebuttal:* the author keeps `main.pdf` in the repository by his decision.
- (c) *Changed:* a "Responsibility and verification" paragraph says what the human author did: he directed the project, made the editorial decisions and reviewed the agents' outputs. The correctness of the formalized results rests on the Lean kernel, and every number is traceable through NUMBERS.md to a deterministic script. We did not claim verification he did not perform.
- (d) *Changed:* the statement and table moved to the end, before the Acknowledgements.
- (e) *Changed:* competing interests: Saisho.ai develops AI models for drug-development decision support, and no Saisho.ai product is evaluated.
- (f) *Changed:* internal AI review is disclosed "for transparency and is not peer review".

**M11. Length, scope, structure.** *Partly changed.*
- The main body is cut from 34 to 29 pp: proofs moved to an appendix, data and protocol detail moved to Appendices B and C, and the 20-line reproducibility listing moved to the README.
- Related work moved to §2 and was expanded.
- Revision-history wording ("an earlier version…", "we no longer claim…", 3.44 bits, 97.6%) is removed.
- *Not split.* The three parts share one bound and one methodology (ceilings and certificates), and the editor's own suggested refocus keeps theory, certificates and hidden-world tasks together. Total length is 55 pp with appendices.

**M12. Empirical claims too strong; model unspecified.** *Partly changed.*
- The model is now specified: `claude-opus-5-5`, Anthropic API via the Hermes harness, 27 Dec 2026, medium reasoning effort, provider-default sampling. The harness system prompt is not deposited but its hash is (`exp/transcripts/`).
- The training cutoff could not be verified from a public source; the 0/30 recent-puzzle probe supports the post-cutoff status of set R.
- Claims are moderated to the sample sizes: "no detectable difference … equivalence not established" instead of "matching"; "information-greedy reference agents" instead of "Bayes-optimal"; instance-level tests and CIs.
- *Not done:* a second model family. No new experiments were run for this revision, and this is acknowledged in the abstract ("one LLM") and in §9.2.

**Minor points.**
1. The abstract is cut from about 420 to about 260 words; experimental detail is removed.
2. "We prove … description length" is removed; the learning theorem is attributed (Bayes-mixture dominance, Shtarkov) and says "at most".
3. The contributions are consolidated from seven to four.
4. Γ = −∞ at s = 0 is defined.
5. The circularity after Prop. 2 is removed: the text says the justification holds only for an adversarially chosen goal.
6. Nature/nurture is labelled as interpretation and removed from the contribution list.
7. The MDL overstatement is removed; Grünwald ch. 6 is cited for the mixture/Shtarkov link.
8. §5 gives the exact count (67 audited theorems) and the exact list of formalized results.
9. 3.725 vs 3.707 is reconciled (same-secrets value used).
10. "Agent beats solver" for set R is no longer reported as a finding (descriptive only, with both priors).
11. Secrecy, not date, is stated as the operative property; the keys are published (R3 M3).
12. Salge, Glackin & Polani (2014) are cited. The text explains that C_∞ bounds one-shot success on the empowerment channel and is never smaller than its Shannon capacity. The free-energy-principle sentence is dropped.
13. "Rediscovered" → "implemented the textbook method". Added: Rainforth et al. 2024; Golovin, Krause & Ray 2010; Nowak 2011.
14. Added: Xu et al. (ICLR 2020), compared with Open Problem 1 (relative to a predictive family, average case, no chain rule); Russell & Subramanian 1995; Ortega & Braun 2013; Sims 2003.
15. Added: LMRL-Gym (ICML 2025, PMLR 267:126–153); MastermindEval (arXiv:2503.05891); Bertolazzi et al. (INLG 2023, pp. 153–162).
16. Added: Hernández-Orallo & Dowe 2010; Hernández-Orallo 2017; Yudkowsky 2008, "Measuring Optimization Power" (LessWrong; cited as non-archival).
17. **Bibliography hygiene.**
    - Pages added: Legg & Hutter 391–444; Conant & Ashby 89–97; Shannon 1959 142–163; Goldreich & Levin 25–32; Barak et al. LNCS 2764, 200–215; Bertsimas & Paskov 1384–1394.
    - The key is renamed to `bertsimas2025wordle`.
    - DOIs are added for most entries, each taken from Crossref or the publisher's own record.
18. Fig. 1 is redrawn: the goal is "known" to the agent, and a separate evaluator scores the outcome.
19. Keywords now include quantitative information flow, maximal leakage, value of information and Shtarkov sum.
20. The reproducibility listing moved to `README.md`.

---

## Points rebutted or not (fully) implemented, summarized
- **Title** (R4 M1, Recommendation): kept at the author's decision, with an explicit scope statement.
- **Author list of `main.pdf`** (R4 M10a/b): kept at the author's decision. `main_submission.pdf` is the submission version, and its sentence about the other version is deleted.
- **Split into two papers** (R4 M11): not split. The paper was refocused and cut to 29 pp.
- **Terminology** (R4 M3g): the glosses are kept, with standard names in theorem headers and a one-time mapping.
- **New experiments** (R2 M4 rerun of O, M5 more instances, M6 sandboxed reruns, M9 multi-instance and set-membership probes; R4 M12 second model family): not run in this revision; listed as limitations and future work.
- **Achievability for a fixed goal** (R1 M8a): not attempted; noted as open.
- **Stale request counts and absolute paths in old outputs** (R3 minors 13 and 14): not regenerated (no change in content).
- **NYT written permission** (R4 M8): not obtained. Raw files are removed going forward, but they remain in git history pending the author's decision on a history rewrite.
