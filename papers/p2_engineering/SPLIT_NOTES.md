# SPLIT_NOTES — Paper 2 (P2): Hidden-World Engineering Design

**Title.** *Hidden-World Engineering Design: A Benchmark of Information-to-Control in AI Agents* (kept from the
working title; P1 already cites it under this title as `companionP2`).

**Source.** Split from the round-1-revised combined manuscript `paper/` (main.tex, sec_*.tex, app_*.tex,
refs.bib, NUMBERS.md; response letter `reviews/round1/RESPONSE.md`). `paper/` was not modified.

## Build
```
cd papers/p2_engineering
../../tectonic main.tex             # main.pdf: human author + five Claude agent roles (AI-author footnote)
../../tectonic main_submission.tex  # main_submission.pdf: sole human author + AI Contribution Statement
```
Same toggle as the combined paper (`\submissionbuild` → `\ifsubmission`). Clean compile: no undefined
references or citations, no overfull boxes (only tectonic's benign "rerun seems needed" note).

**Pages.** main.pdf 37 pp: main body (§1 Introduction – §8 Limitations and Conclusion) pp. 1–22 (≈21.5 pp,
target ≤25), then Ethics and AI statement, Author Contributions (CRediT table), Acknowledgments, Reproducibility
(pp. 22–24), Appendices A–F (pp. 24–33), References (pp. 34–37). main_submission.pdf 38 pp.

## Structure
| file | content | origin |
|---|---|---|
| sec_intro | motivation, contributions, scope, relation to P1/P3 | new |
| sec_related | agentic benchmarks, discovery/experimental-design benchmarks (BoxingGym, DiscoveryWorld, ScienceWorld, ScienceAgentBench), BOED/active learning/BO/system identification/PID, AI for engineering design (EngDesign), code-execution (PAL, PoT), information-theoretic limits, contamination | new; reuses verified refs.bib entries |
| sec_framework | Def. system, s0, R, Γ; experience theorem; variable-length chain rule and R_max; attainable control Γ*, ε, ε_ref, acquisition/conversion split and posterior-expected estimator; certificate lemma; **why the world must be hidden** (known physics ⇒ Γ* = 0, computation-pricing open problem Δ_T in P1); design principles | condensed from sec_model/sec_theorems/sec_computation + new |
| sec_benchmark | common structure and API; Table 1 families; four family summaries; simulator validation; s0 and bias direction; reference agents; calibration; Fig. 1 (logic and airfoil s vs K) | from sec_engineering + app_eng, expanded |
| sec_protocol | subjects, conditions A/B, matched design, enforcement/audit, statistics plan (post hoc) | from sec_engineering + app_data protocol |
| sec_results | Table 2 results, Fig. 2 summary, instance-level primary tests, Holm McNemar, what B did, Table 3 effort, Table 4 posterior-expected decomposition (new table), per-family loss analysis, airfoil channel lesson, disclosures, interpretation | from sec_engineering + app_eng effort; decomposition table new (numbers from r1_analysis.json) |
| sec_release | repository contents, systemd templates, public answer keys, commit_seed.py protocol, how future AIs/humans take it, what to report, contamination checks at low budget, extending the benchmark | new (from README, commit_seed.py, Repro statement) |
| sec_discussion | limitations, conclusion | from sec_discussion (eng parts) + new |
| sec_ethics, sec_contrib, sec_repro | ethics/AI statement, CRediT table (5 Claude roles), reproducibility | adapted |
| app_proofs | proofs of the recapitulated results, Lean map (Table 6), Prop. unbiased posterior estimator (new, paper proof) | from app_lean proofs + new |
| app_logic (+ app:lean-circuit) | logic family, calibration table, AI players, Lean circuit checker statements | from app_eng + app_lean |
| app_control | control family, calibration table (new), Fig. control s vs K | from app_eng + control README |
| app_hydraulics | hydraulics family, calibration table (new) | from app_eng + fluids README |
| app_airfoil | airfoil family, validation details, family-average table (new) | from app_eng + airfoil README |
| app_protocol | prompts (verbatim excerpts), batches, audit, deviations | from app_data protocol + transcripts |

## Authors (main.pdf)
Stylianos Kyriacou (https://stylianoskyriacou.ai/); Claude orchestrating agent; Claude engineering-tasks agents; Claude experiments
and analysis agents; Claude formal-proof agent (circuit checker); Claude manuscript agents. AI-author footnote;
CRediT table; the 16 engineering task-playing instances are acknowledged as blind subjects (not authors); reviewer
agents acknowledged; competing interests (Saisho.ai; evaluated model from the same company as the AI contributors,
Anthropic had no role).

## Round-1 corrections carried over (all engineering items of RESPONSE.md)
- Worst-case R_max = min(K log max|O_q|, log|supp π|) (16 / 115.45 / 17.32 / 7.81 bits) via the variable-length
  chain rule; L_used descriptive only (R3 M1, R1 M7).
- "Same channel and budget available, not same information"; premise that choosing experiments is computation
  (R1 M7, R2 M7). Effort table.
- Instance-level sign test primary (8/8, p = 0.008; MW 0.002; cluster CI 25–60 pts); McNemar secondary with Holm;
  without airfoil 6/6, p = 0.03 (R2 M7).
- Posterior-expected acquisition/conversion decomposition; family-specific statement; control not computed (R2 M7, m7).
- ε_ref = Γ/Γ_ref as upper bound on ε; η demoted to ceiling ratio (R1 M2, R2 m11).
- References relabelled greedy-experiment posterior agents; airfoil exact-table advantage disclosed; s0 restricted-set
  upward bias with sensitivity (0.37 bits control; hydraulics excluded set 0.058 < s0) (R2 M8).
- Airfoil winnable tasks (14/20; A 10/14, B 13/14) and prior-quantile infeasibility.
- Disclosures: player-created skills (h3, h4), study-describing skill in the index (never loaded), ground-rule
  deviations (e1, h2 empty loops; v1 double curl), v3 after v4, model `claude-opus-5-5` settings, transcripts audit (R2 M6).
- Public answer keys, commit_seed.py, systemd templates, XFOIL build script (R3 M3, minor 10, 12).
- General Θ for control (Prop. general, paper proof) (R3 M2).

## Corrections found during the split (P2 text differs from the combined paper here)
- Batch order: airfoil ran **concurrently with control** (not after the skill deletion); the "do not create skills"
  instruction was in the **hydraulics** prompts only (verified in `exp/transcripts/prompts.json`, `sessions.json`).
- Hydraulics: the reference prior is the feasibility-conditioned prior stated in the rules; R_max = 17.32 is
  conservative (conditioned support ≈ 16.7 bits).
- Circuit.lean is 248 lines (the combined NUMBERS.md said 238, pre-revision).
- Effort ratios stated precisely (logic 2.5–10×, control/hydraulics 2.2–3×).
- /state requests checked: only own player ids (transcript grep).

## New references (each verified by web search on 2026-12-27; entries appended to refs.bib)
AgentBench (ICLR 2024), WebArena (ICLR 2024), SWE-bench (ICLR 2024), GAIA (ICLR 2024), MLE-bench (ICLR 2025),
MLAgentBench (ICML 2024, PMLR 235), ScienceWorld (EMNLP 2022, pp. 11279–11298), DiscoveryWorld (NeurIPS 2024 D&B),
BoxingGym (arXiv:2501.01540; author list from v2), ScienceAgentBench (ICLR 2025), EngDesign "Toward Engineering AGI"
(NeurIPS 2025; arXiv:2509.16204), Ljung System Identification (2nd ed., 1999), Shahriari et al. BO review
(Proc. IEEE 104(1), 2016), Deep Adaptive Design (ICML 2021, PMLR 139), Settles active-learning survey (TR 1648, 2009),
PAL (ICML 2023, PMLR 202), Program of Thoughts (TMLR 2023), Åström & Hägglund Advanced PID Control (ISA 2006),
Kapoor et al. AI Agents That Matter (arXiv:2407.01502), Miller Adding Error Bars to Evals (arXiv:2411.00640).
Page numbers that could not be confirmed were omitted. Companion entries: `companionP1` (theory, forthcoming),
`companionP3`. Unused entries inherited from the combined refs.bib are harmless (bibtex prints only cited ones).

## Not in P2 (left to P1 / P3)
Wordle, human data, certificates on WordleBot, LLM Wordle study, memorization probe (P3); full theory, Lean
development beyond the used results, Shtarkov/learning/action/input–output theorems, open problem details (P1).

## Open items for the orchestrator
- If P1 renames its bib key or final title, update `companionP1` in refs.bib.
- Figures are copies of `paper/figs/eng_*`; `eng_control_s_vs_K` uses raw legend labels (greedy_post etc.).
