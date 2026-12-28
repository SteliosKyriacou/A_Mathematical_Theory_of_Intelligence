# Round 2, Paper P2: Action Editor report (novelty, significance, venue fit, citations, policy)

**Manuscript.** *Hidden-World Engineering Design: A Benchmark of Information-to-Control in AI Agents* (S. Kyriacou). `papers/p2_engineering/main.pdf` has 37 pp and lists the human author plus five Claude roles. `main_submission.pdf` has 38 pp and lists the sole human author.
**Reviewed.** All `*.tex`, `refs.bib`, `SPLIT_NOTES.md`, the round-1 reports (R1–R4) and `RESPONSE.md`. I also made read-only spot checks of `exp/eng/out/r1_analysis.json`, the figures, and the git-tracked files and remote.
**Date.** 27 Dec 2026. All web checks below were made on this date.

---

## 1. Summary

The paper is the benchmark part of the round-1 combined manuscript. It proposes a template for agent tasks with four properties:
- a hidden world θ drawn from a published prior;
- at most K experiments chosen by the agent, each with an output quantized to a published finite alphabet;
- one design, graded by a fully specified simulator on the true θ;
- binary success.

The template is instantiated in four families. Each family has 20 tasks:
- logic synthesis, with a Lean-verified reference equivalence checker;
- PID control;
- hydraulic-network rehabilitation, with a solver validated against EPANET 2.2;
- airfoil design, with XFOIL 6.99.

For each family the paper reports:
- the blind value s₀, with the direction of its bias;
- the worst-case revealable information R_max (7.8–115.5 bits);
- information-greedy and other reference agents;
- calibration over the prior.

The metrics are:
- control Γ = log₂(s/s₀);
- ε_ref = Γ/Γ_ref;
- a posterior-expected acquisition/conversion split.

The pilot evaluation used 16 blind instances of `claude-opus-5-5`:
- Condition A (reasoning only) solved 40/80 tasks; condition B (private code scratchpad) solved 73/80.
- B won 8/8 matched instance pairs (sign test p = 0.008).
- B matched the references (ε_ref 0.96–1.02).

The paper also releases referees, simulators, public answer keys and a commit–reveal seed tool.

The split has improved the work a great deal. The benchmark is now presented on its own terms, the theory is restated with attribution and proved in an appendix, and the round-1 empirical corrections are carried over. As editor, though, I do not think the paper yet supports its distinctive claim: that the information-theoretic ceiling replaces the human baseline and is what makes these tasks informative. At every budget actually evaluated, the ceiling equals 1 in all four families. The benchmark is already saturated by the tool-using configuration of the one model tested. And the closest interactive-discovery benchmarks of 2025–26 are not discussed.

## 2. Recommendation

**Major revision.** For JMLR, I would add a recommendation to redirect to TMLR, or to the NeurIPS Datasets & Benchmarks track once issues M2 and M5 are addressed.

**Justification.**
- **The engineering is strong.** The simulator validation, the bias accounting for s₀, the disclosures and the provenance file are better than most benchmark papers.
- **Significance as a benchmark is not yet established.**
  - The ceiling is vacuous at the evaluated budgets (M1).
  - The tool-enabled agent is at 20/20 in three of four families, so the benchmark cannot rank realistic agents (M2).
  - One model was evaluated, by a team whose AI contributors are the same model family (M5).
- **Novelty relative to current interactive scientific-discovery and information-acquisition benchmarks has not been argued** (M3).
- **The headline loss decomposition mixes outcome noise into "conversion"** (M4).
- **The release is not yet in publishable form.** The paper gives no repository URL, the repository has no licence, and there is no archival snapshot (M6).

None of these is fatal; each has a concrete fix. M2 and M5 need new runs.

---

## 3. MAJOR issues

**M1. The "mathematical ceiling instead of human baselines" is vacuous at every evaluated budget, so it does no work in the pilot.**
*Locations:*
- `sec_intro.tex:15` (Contribution 2: "Metrics with mathematical ceilings instead of human baselines");
- `main.tex:82` (abstract: "a ceiling that holds for every agent");
- `sec_benchmark.tex:86` ("at full budget it equals 1 in every family");
- `sec_results.tex:48` ("No agent exceeded the ceiling … does not bind");
- `sec_results.tex:139` ("The information-theoretic ceiling explains what both conditions respect");
- `sec_framework.tex:75`.

*Problem.* min(1, 2^{R_max} s₀) = 1 for logic (K = 16), control, hydraulics and airfoil alike. Two consequences follow.
- "No agent exceeded the ceiling" is true of every agent on every benchmark with binary success.
- Every quantitative statement in the pilot is relative to the hand-built information-greedy reference (ε_ref) or to s₀. That is an oracle-baseline benchmark plus a prior-only baseline, a design that BoxingGym also uses (it reports a zero-experiment "prior" baseline and the EIG of the agent's experiments).

The worst-case ceiling binds only in logic for K ≤ 9 (Fig. 1, reference agents only) and in the zero-budget probe, and the probe was not run. As written, the claim that the ceiling replaces human baselines is not demonstrated by the paper's own data.

*Fix.* Do one of the following, or both.
- **(a) Add a binding-budget condition.** Rerun at least logic at K ∈ {4, 6, 8} and airfoil at K ∈ {1, 2}, with both A and B players where possible, and the zero-budget contamination probe the paper itself recommends (`sec_release.tex:25`). Report how close agents come to the ceiling where it binds. Where it is tractable, compute Γ*_K exactly rather than via the greedy proxy: logic for K ≤ 4, and airfoil, which has 225 worlds and an exact decision-tree evaluator already. This gives a true efficiency ε rather than the upper bound ε_ref.
- **(b) Reframe the contribution.** The ceiling is a guarantee and a contamination test. The informative metrics are s₀, Γ_ref/Γ*_K and the posterior split. Rewrite Contribution 2, the abstract and §6.6 accordingly, and delete "explains what both conditions respect".

**M2. The benchmark is saturated for the realistic agent configuration, so it has little discriminative headroom.**
*Locations:* Table 2 and §6.2 (`sec_results.tex:4–59`); design principle 5 (`sec_framework.tex:90`); §7.

*Problem.*
- Condition B (code scratchpad), the default configuration of contemporary agents, solved 20/20 in logic, control and hydraulics and 13/14 winnable airfoil tasks.
- The references are at 19–20/20, and ε_ref ∈ [0.96, 1.02].
- Design principle 5 ("loose enough that the information-greedy reference succeeds at full budget"), combined with the fact that the rules fully specify the simulator, guarantees that any agent able to reimplement the reference pipeline saturates the tasks. B did exactly this in every family (`sec_results.tex:59`).

The only headroom is in the artificial reasoning-only condition. A NeurIPS D&B or TMLR reviewer will ask what the benchmark measures for the next model generation. The effort axis (minutes, tokens; Table 3) is the only remaining differentiator, and it is reported descriptively only.

*Fix.*
- Add difficulty tiers that keep the exact-reference property but leave headroom for tool-using agents:
  - tighter budgets where the ceiling binds (links to M1);
  - larger world spaces, for example logic with 7–8 inputs and larger circuits, or hydraulics with three blockages;
  - per-experiment costs;
  - noisy channels, for which R_max is still computable;
  - simulators specified only by reference equations that are expensive to reimplement.
- Report reference-agent headroom per tier, and make cost-normalized efficiency (Kapoor et al.) a primary metric, not a footnote.
- At minimum, state the saturation explicitly in the abstract and the Limitations.

**M3. Novelty is not positioned against the closest interactive discovery and information-acquisition benchmarks.**
*Location:* `sec_related.tex:4–10`.

*Problem.* Related work covers BoxingGym, DiscoveryWorld, ScienceWorld, ScienceAgentBench and EngDesign. It misses the 2025–26 benchmarks that share the core design elements: controlled or known priors, budgeted interactive experiments on a hidden system, and procedurally generated or counterfactual worlds against contamination. I verified each of the following on 27 Dec 2026.

| Work | Venue (verified) | Overlap with P2 |
|---|---|---|
| PhysGym (Chen, Piękos, Ostaszewski, Laakom, Schmidhuber) | NeurIPS 2025 D&B | interactive physics discovery **with controlled priors** |
| Gravity-Bench-v1 (Koblischke, Jang, Menou, Ali-Dib), arXiv:2501.18411 | ICML 2025 | hidden physics, **experimental observation budget**, reference solutions |
| NewtonBench (Zheng et al.), arXiv:2510.07172 | ICLR 2026 | interactive probing of counterfactual laws, memorization-resistant |
| SciGym, "Measuring Scientific Capabilities of LMs with a Systems Biology Dry Lab" (Duan, Lu, …, Maddison) | NeurIPS 2025 D&B | experiment design on hidden simulated systems |
| QuestBench (Li, Kim, Wang), arXiv:2503.22674 | NeurIPS 2025 D&B | acquiring the missing information needed for a decision |
| BED-LLM (Choudhury, …, Rainforth), arXiv:2508.21184 | ICLR 2026 | LLM adaptive information gathering by EIG |
| CodeARC (Wei et al.), arXiv:2503.23145 | COLM 2025 | **black-box function queries + synthesis**, the closest analogue of the logic family |
| Auto-Bench / Auto-Discovery-Bench, arXiv:2502.15224 | arXiv | oracle-guided causal discovery by interventions |
| ARC-AGI-3, arXiv:2603.24621 | 2026 | interactive hidden-rule environments |
| ControlAgent / ControlEval (Guo et al.), arXiv:2410.19811; Kevian et al., ControlBench, arXiv:2404.03647 | arXiv | LLM control design, against which the control family should be positioned |
| FEABench (Mudur et al.), arXiv:2504.06260 | NeurIPS 2024 workshops | LLM + engineering simulation software |
| VerilogEval / RTLLM | — | LLM logic and RTL design from full specifications (the "computation" side of §3.5) |

The BoxingGym comparison is also too generous to P2.
- BoxingGym already scores experiments information-theoretically (EIG) and compares against a no-experiment baseline.
- P2's acquisition loss is the decision-relevant analogue of EIG. The paper should say so and explain what is gained.
- Γ relative to s₀ and the split are close to the classical expected value of sample information (EVSI) and preposterior analysis (Howard 1966 and Raiffa–Schlaifer are only partly cited). Say this explicitly.

*Fix.*
- Add a feature-comparison table with these columns: hidden world; published exact prior; budgeted experiments; quantized channel or worst-case ceiling; decision goal vs. model discovery; exact or Bayes reference; engineering-validated simulator; fresh-instance protocol.
- Cover at least BoxingGym, PhysGym, Gravity-Bench, NewtonBench, SciGym, QuestBench, CodeARC, DiscoveryWorld and EngDesign.
- State the unique combination in one sentence: a binary design goal graded on the true world, exact s₀ and posteriors, a goal-uniform worst-case ceiling, a posterior-expected decision-loss split, and validated engineering simulators. Drop any implication that budgeted hidden-world experimentation per se is new.

**M4. The acquisition/conversion decomposition puts outcome noise into "conversion"; in hydraulics the reported 1.29 bits is mostly luck.**
*Locations:* Table 4 (`sec_results.tex:91–108`); ¶"Hydraulics: both steps" (`sec_results.tex:115`); §6.6; abstract ("at both steps in hydraulics").

*Problem.* Conversion loss is defined as \hat Γ*(P_τ) − Γ, where Γ uses the realized s. Yet `sec_framework.tex:60` and Prop. A.2 establish that p_sub is an unbiased, lower-variance estimate of s. For hydraulics A (`r1_analysis.json`: p_Bayes 0.489, p_sub 0.377, realized s = 0.20):
- The conversion loss on the posterior scale is log₂(0.489/0.377) = **0.37 bits**, not 1.29 bits.
- The remaining log₂(0.377/0.20) = **0.91 bits** is outcome noise on 20 Bernoulli draws.

So A's hydraulics loss is predominantly *acquisition* (0.96 bits vs 0.37). This reverses the emphasis of the text, which says A "achieved 0.38 in posterior expectation and 0.20 in reality (1.29 bits of conversion loss)".

The same issue affects airfoil B, whose conversion is −0.25 bits because realized 0.65 > p_sub 0.497. The acquisition term mixes estimators in a similar way: Γ_ref comes from the reference's realized 19/20, not from its posterior-expected Bayes success, which produces the negative values in logic B.

*Fix.*
- Report all terms on the posterior-expected scale: p_ref,Bayes (the reference's own posterior Bayes success), then p_Bayes(τ), then p_sub.
- Report "realized minus expected" as a separate luck term.
- Give per-instance values (n = 2 per arm) and bootstrap intervals.
- Revise the text and the abstract wording on hydraulics.

**M5. Evaluation scope and the conflict of interest are inadequate for a benchmark paper.**
*Locations:* §5–§6; Limitations (`sec_discussion.tex:6`); Ethics (`sec_ethics.tex:9`); round-1 R4 M12 and R2 M5 ("not done").

*Problem.*
- **Thin evaluation.** One model, one harness, one reasoning setting and two instances per arm and family. That is acceptable for a pilot inside a theory paper. It is not acceptable for a stand-alone benchmark paper whose value is how it ranks and diagnoses agents.
- **Single-family pipeline.** The task families were designed, calibrated ("hard blind, solvable informed") and analysed by agents of the same model family that is evaluated. This is disclosed, but it is a real design-bias risk: tasks may be tuned to what Claude-with-Python does well. Only a cross-family evaluation can rule that out.
- **Unsandboxed.** Enforcement was instruction-only (R2 M6, partly resolved).

*Fix.*
- Evaluate at least three model families, including one open-weights model, under condition B, with sandboxed enforcement and ≥ 3 instances per family.
- Run the A condition for at least one non-Anthropic model.
- Report cost.
- If no new runs are possible, retitle and reframe as "a benchmark proposal with a single-model pilot" and target TMLR, not a benchmark track.

**M6. The release is not in a citable or licensable state.**
*Locations:* `sec_release.tex:4–27`; Reproducibility statement; `sec_intro.tex:17`.

*Problem.*
- **No location or snapshot.** The paper never gives a repository URL or archival DOI. The git remote is `SteliosKyriacou/A_Mathematical_Theory_of_Intelligence`, the combined-manuscript repository.
- **No licence.** The repository has **no LICENSE file** (checked: no tracked file matching `licen*`).
  - The XFOIL table is derived from GPL software, and the build script applies a patch.
  - EPANET has its own licence.
  - No terms are stated for the benchmark tasks, code or transcripts.
- **Inherited NYT history.** The benchmark ships inside a repository whose git history still contains the raw NYT WordleBot files that round-1 R4 M8 objected to (RESPONSE: "remain in git history pending the author's decision"). Releasing P2 from that repository re-exposes that issue.
- **Missing benchmark documentation.** There is no datasheet or Croissant metadata (required at NeurIPS D&B), no versioning, and no maintained private split or leaderboard. The commit–reveal tool leaves freshness to each evaluator.

*Fix.*
- Create a stand-alone benchmark repository with a LICENSE (code: MIT/Apache; data: CC BY 4.0; XFOIL-derived artefacts: GPL compatibility stated).
- Deposit a Zenodo DOI and give its URL in the paper.
- Add a datasheet, a versioned task-set registry, and an author-maintained committed private seed set for future model releases.

**M7. Venue fit and title.**
*Locations:* `main.tex:5,54`.

*Problem.* With the theory moved to P1, P2 is a benchmark paper plus a single-model pilot. JMLR has no benchmark track; MLOSS is for software papers of about 4 pages. JMLR's scope expects methodological ML contributions, and here the methodology (Γ, Γ*, the split) is restated from P1. Among the options:
- **TMLR** (JMLR's sister journal; JMLR style; no page limit; criteria are correctness and interest, not significance) is the best fit for the current paper.
- **NeurIPS D&B** (single-blind in 2025, which suits the non-anonymous companion citations; code required; 9-page main text) fits *after* M2, M5 and M6.

The title's "Information-to-Control" is idiosyncratic jargon. It is undefined for readers who have not read P1, and it echoes the round-1 objection to bespoke terminology (R4 M3g).

*Fix.*
- Choose TMLR, or NeurIPS D&B after expansion.
- Retitle descriptively, for example:
  - "Hidden-World Engineering Design: An Agent Benchmark with Exact Blind Baselines, Bayes References and Information Ceilings";
  - "Designing on an Unknown System: A Benchmark of Budgeted Experimentation for AI Agents".
- For NeurIPS D&B, cut to 9 pp. by moving §3.2–3.5 proofs, details and the release text to the appendix.

---

## 4. MINOR issues

1. **Abstract misattribution** (`main.tex:82`). "the experience theorem of the companion theory paper" should say that it is a known result of quantitative information flow (Alvim et al. 2012, Thm 5.1), restated in the companion paper. §1 (`sec_intro.tex:8`) and §3 attribute it correctly; the abstract regresses on round-1 R4 M3.
2. **"Lean-verified equivalence checker"** (abstract; `sec_intro.tex:14`). The deployed grader is Python and agrees with the verified checker on 2×10⁵ tests (`app_logic.tex:53` says so). Say "a grader differential-tested against a Lean-verified checker".
3. **The training-cutoff statement contradicts itself** (`sec_protocol.tex:4`; `sec_benchmark.tex:16`). "We could not verify the model's training cutoff … the task sets were generated … after that cutoff, so their answers could not have been in the training data." State the actual argument: the generators, seeds and repository were all created on the run date, 27 Dec 2026, after any cutoff of a model then in service. Also say that, with the keys now public, secrecy of fresh seeds is the operative property. Round-1 R4 minor 11 is only partly resolved.
4. **Companion citations** (`refs.bib`: `companionP1`, `companionP3`).
   - `companionP1` renders as "Kyriacou et al., 2026", while P1's submission build is sole-authored and P1 cites P2 as sole-authored. Make the two consistent.
   - Both companions are "forthcoming" without identifiers. Supply P1 as a supplementary file to the editor, or post it to arXiv and cite the ID.
   - P3 does not exist yet (`papers/` contains only p1 and p2), yet design principle 6 (`sec_framework.tex:91`) rests on a "lesson from the companion studies". State the evidence inline in one sentence, or cite the deposited transcripts.
5. **Self-containment** is otherwise good. Definitions, the theorems used and their proofs are restated (§3, App. A), and P1 is needed only for context. One gap: Thm 3.2 (variable-length chain rule) carries no attribution. Either note that it extends Issa et al.'s adaptive composition to variable alphabets and stopping, or mark it as new in P1.
6. **Cross-paper consistency.** P1 (`p1_theory/sec_discussion.tex:20`) calls the 40 → 73 gain "a gain due to computation", without the premise that P2 adds (`sec_results.tex:139`). Align P1 with P2's hedged wording.
7. **Airfoil Γ with heterogeneous s₀.** Γ = log₂(s / mean s₀) while per-task s₀ ranges over 0.062–0.098. Define this explicitly or use a per-task-weighted s₀.
8. **Airfoil feasibility.** Round-1 R2 M8 asked that future airfoil task sets condition on feasibility. The commit–reveal pipeline (`sec_release.tex:9`) still produces about 21% unwinnable worlds. Fix the generator, as hydraulics already does.
9. **Figure.** `figs/eng_control_s_vs_K.pdf` has raw code legends (`greedy_post`, `random_post`, `sweep_post`) and "T1 ceiling", the old combined-paper numbering. Relabel to match Table 7 and Thm 3.1.
10. **Bibliography corrections** (see §5): `guo2025engdesign` → NeurIPS 2025 **Datasets and Benchmarks Track**, doi 10.52202/085713-2372; `kapoor2024agents` → *TMLR* 2025; `shahriari2016bo` → add pp. 148–175 and its DOI; `gandhi2025boxinggym` → optionally add the NeurIPS 2025 Workshop on Scaling Environments for Agents. Add pages for the PMLR entries (`foster2021dad`, `gao2023pal`, `huang2024mlagentbench`).
11. **Tyreus–Luyben attribution.** `tyreus1992tuning` is titled "Tuning PI Controllers for Integrator/Dead Time Processes", but the paper applies "Tyreus–Luyben PID rules" to general lag–delay plants (`app_control.tex:12`). Cite the source of the PID constants used, for example Luyben & Luyben, *Essentials of Process Control* (1997), or state the constants explicitly.
12. **Logic s₀ CI of ±10⁻⁶** (`sec_benchmark.tex:64`). A naive binomial CI on the held-out half (about 1.9×10⁸ accepted draws) is about ±5×10⁻⁶. The narrower interval presumably comes from pooling over the 720-relabelling orbit. Say so in one clause.
13. **"The hidden world is the only thing an agent does not know"** (abstract; `sec_intro.tex:6`). This is true in principle, but B had to reimplement the simulators, and A could not. Write "the only thing not specified in the rules", and keep the airfoil caveat close by.
14. **Responsibility statement** (`sec_contrib.tex:13`). It still does not say what the human author personally checked: which numbers he re-ran and which transcripts he read. Round-1 R4 M10c is only partly resolved.
15. **AI-author build.** `main.pdf` lists five Claude roles as authors. TMLR, NeurIPS, arXiv and COPE do not allow AI authorship. Only `main_submission.pdf` should be circulated, and `main.pdf` should not appear in the public release while the paper is under review. Round-1 R4 M10a/b remain at the author's discretion; the editor's position is unchanged.
16. **Ethics wording** (`sec_ethics.tex:7`). "harmless for a model" asserts something the authors cannot know. Prefer neutral wording: "Subjects were not told they were part of a study, to preserve blindness; we are not aware of any welfare consideration that this raises."
17. **Effort and cost.** Report API cost per arm in US dollars, as `sec_release.tex:23` itself recommends.
18. **Calibration claim** (`sec_benchmark.tex:86`). "at K = 4 the greedy agent's control is 3.91 bits, 0.98 of the 4 revealable bits" is based on a Monte Carlo s of 0.021 from n = 1000 (about 21 successes). Give the CI.
19. **Length.** The main body is about 21.5 pp. That is fine for TMLR; NeurIPS D&B needs 9 pp. (see M7).

---

## 5. Citation verification (≥ 10 entries, including entries new in P2)

| Key | Claimed | Verified (27 Dec 2026) | Status |
|---|---|---|---|
| gandhi2025boxinggym | arXiv:2501.01540, 8 authors | arXiv v2 (14 Oct 2025): authors Gandhi, Li, Goodyear, Bhatia, Li, Bhaskar, Zaman, Goodman, all matching; poster at NeurIPS 2025 Workshop on Scaling Environments for Agents | Correct (venue could be added) |
| guo2025engdesign | NeurIPS 2025, arXiv:2509.16204 | NeurIPS 2025 **Datasets & Benchmarks Track**, doi 10.52202/085713-2372; first 8 authors match | Track and DOI missing |
| jansen2024discoveryworld | NeurIPS 2024 D&B | arXiv:2406.06769; authors Jansen, Côté, Khot, Bransom, … match | Correct |
| wang2022scienceworld | EMNLP 2022, 11279–11298 | ACL Anthology | Correct |
| kapoor2024agents | arXiv:2407.01502 | Published *TMLR* 2025 (dblp journals/tmlr/KapoorSSNN25) | Update to TMLR |
| miller2024errorbars | arXiv:2411.00640 | arXiv | Correct |
| mialon2024gaia, liu2024agentbench, zhou2024webarena, jimenez2024swebench | ICLR 2024 | standard | Correct |
| huang2024mlagentbench | ICML 2024, PMLR 235 | standard | Correct (pages missing) |
| ziegler1942optimum | Trans. ASME 64:759–768 | standard | Correct |
| tyreus1992tuning | I&EC Res. 31(11):2625–2628 | standard | Correct as a bibliographic entry, but see minor 11 (PI paper used for PID rules) |
| skogestad2003simple | J. Process Control 13(4):291–309 | standard | Correct |
| todini1988gradient | Coulbeck & Orr (eds.), RSP 1988, 1–20 | standard | Correct |
| rossman2020epanet | EPA/600/R-20/133 | EPA | Correct |
| drela1989xfoil | LNE 54, 1–12, doi 10.1007/978-3-642-84010-4_1 | Springer | Correct |
| ladson1988naca0012 | NASA TM-4074 | NTRS | Correct |
| rainforth2024modern | Stat. Sci. 39(1):100–114 | doi 10.1214/23-STS915 | Correct |
| golovin2010noisy, nowak2011geometry, lindley1956, chaloner1995bayesian | as listed | standard | Correct |
| shahriari2016bo | Proc. IEEE 104(1) | pp. 148–175 | Pages and DOI missing |
| alvim2012gain, issa2020operational, esposito2019adaptive | as listed | already verified in round 1 | Correct |
| companionP1 / companionP3 | "forthcoming" | unavailable; P3 not yet written | See minor 4 |

No fabricated entries were found. Problems: one missing venue track (EngDesign), one stale arXiv-only entry (Kapoor → TMLR), missing pages, and one attribution mismatch (Tyreus–Luyben).

---

## 6. Status of relevant round-1 issues

| Round-1 item | Status in P2 | Note |
|---|---|---|
| R4 Rec./M11: split or refocus; length | **Resolved** | Split done; 21.5 pp. main body |
| R4 M1: title overclaims | **Partly** | The "Theory of Intelligence" title is gone; the new title has jargon (M7) |
| R4 M3: attribution of known results | **Partly** | Correct in §1–§3; the abstract misattributes (minor 1); the chain rule is unattributed (minor 5) |
| R4 M5(b)/R1 M2/R2 m11: η saturates | **Resolved** | ε_ref; Γ/R_max demoted to a descriptive ceiling ratio |
| R4 M5(c)/R2 M7/R2 m7: acquisition definition; posterior-expected split | **Partly** | Definition fixed; estimator puts noise into conversion (M4) |
| R1 M7/R3 M1: worst-case R_max | **Resolved** | Thm 3.2 and Eq. (1); L_used descriptive only |
| R3 M2: continuous Θ (control) | **Resolved** | Prop. A.1 (paper proof) |
| R3 M3/R2 m15: answer keys | **Resolved** | Keys public; `commit_seed.py` protocol |
| R2 M7: "information held fixed" wording | **Resolved** | "Same channel and budget available"; premise stated; effort table |
| R2 M8: reference labelling; airfoil fairness; s₀ bias | **Resolved**, except future-set feasibility, which is **not resolved** (minor 8) | |
| R2 M5/R4 M12: more instances; second model | **Not resolved** | M5 |
| R2 M6: blindness and enforcement | **Partly** | Transcripts and audit deposited; no sandbox |
| R4 M12: model specified | **Resolved** | `claude-opus-5-5`, settings, date |
| R4 minor 11: secrecy, not date | **Partly** | Contradictory cutoff text (minor 3) |
| R4 minor 13: BED literature | **Resolved** | Rainforth, Golovin, Nowak cited; "implemented the textbook method" |
| R4 M10a/b: AI authors in main.pdf | **Not resolved** (author's decision) | minor 15 |
| R4 M10c: concrete human verification | **Partly** | minor 14 |
| R4 M10e/f: competing interests; AI review disclosure | **Resolved** | |
| R4 M8: NYT raw data in git history | **Not resolved; relevant to P2's release** | M6 (P2 ships from the same repository) |
| Combined-paper summary contradicted by the decomposition (R2 M7) | **Resolved** for logic and airfoil; **reintroduced in a different form** for hydraulics | M4 |

**New problems introduced by the split or revision:** M1 (the ceiling claim, now the headline of a stand-alone benchmark paper); M3 (a new related-work section that misses the 2025–26 literature); minor 1 (abstract attribution); minors 4 and 6 (companion citation inconsistencies); minor 9 (stale figure legend).

---

## 7. Strengths

1. **A well-specified task template.** The prior is exact, channels are quantized, the simulator is in the rules, success is binary on the true world, and rules contain placeholders only. Few agent benchmarks state their generative model this precisely.
2. **Engineering validation is real and documented.** The work includes:
   - EPANET agreement to 0.14 m;
   - an XFOIL build pinned by SHA-256, with digit-identical rebuilds;
   - checks against NACA wind-tunnel data;
   - a Lean-verified netlist checker with a 2×10⁵-case differential test.
3. **Bias-aware baselines.** The direction of the s₀ bias is stated with sensitivity analyses, and the references' structural advantages are disclosed (the control grid, the airfoil table).
4. **The argument that known-physics design benchmarks measure computation, not information (§3.5)** is crisp and useful, and it positions the work cleanly against EngDesign-style benchmarks.
5. **Statistical hygiene has improved markedly.** The instance-level sign test is primary, McNemar is secondary with a Holm adjustment, cluster bootstrap intervals are reported, and the post-hoc analyses are labelled as such.
6. **Transparency.** The paper:
   - deposits full transcripts with a programmatic audit;
   - discloses deviations per instance (skills incident, empty loops, v3 after v4);
   - traces every number to a script in `NUMBERS.md`;
   - has candid Limitations.
7. **Self-contained.** Definitions, theorems and proofs are restated, so P2 can be read without P1.
