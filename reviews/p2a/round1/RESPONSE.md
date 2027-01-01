# P2a — response to the round-1 report (R1)

Revised paper: `papers/p2a_logic/main.pdf` (24 pp.), `main_submission.pdf` (anonymized TMLR, 19 pp.),
`papers/P2a_Logic.pdf`. New scripts: `papers/p2a_logic/scripts/p2a_revision.py` (→ `results/p2a_revision.json`,
`tab_sens_rows.tex`), `exp/p2x/leak_scan.py`, `exp/p2x/leak_classify.py`, `exp/p2x/replay_l3bB1.py`,
`exp/p2x/noise_replay.py`. Audit additions: `exp/p2x/out/AUDIT.md` §5, `INCIDENTS.md` item 8, `out/LEAK_SCAN.md`,
`out/leak_scan.json`, `out/leak_classification.json`, `out/replay_l3bB1.json`, `out/noise_replay.json`,
`exp/p2x/revealed/push_event_commitments.json`. Every new number is listed in `NUMBERS.md` (section "Round-1 revision").

We thank the referee. The report was right on every major point. Two of its suggestions changed the paper's
conclusions: (i) the calibration diagnostic replaced the set-typicality argument, and it shows a calibration excess
in the *noisy* set that we now report; (ii) under S2 the pooled A-versus-B result holds for three, not four, models.

## MAJOR

**M1 — key-exposure pathway; incomplete audit.** Done in full.
* (a) Disclosed in §5 (Protocol: "Referees, budgets and reveals": reveal-on-submit, shared sets across tiers),
  §6 (Harness: the four shared channels of the single Unix account: scratch dirs, /tmp, process table,
  site-packages) and §13 (Audit: "Key exposure through revealed answers on disk", with times in PST).
* (b) Systematic scan (`leak_scan.py`, `leak_classify.py`; AUDIT.md §5, LEAK_SCAN.md):
  * Answer files on disk: every file ≤50 MB in all 338 subject scratch dirs and in /tmp (depth 2) was searched for the
    40 truth-table hexes: **123 files in 28 locations** (76 also contain reveal keys): 113 in 27 subjects' own dirs and
    10 in /tmp. Besides l1aB1's `/tmp/reconstruct_solutions.py` and `/tmp/final_report.py` (p2a lg01–lg10, 20:34 PST
    30 Dec) the scan found a second /tmp set the report did not mention: **n1bB2 saved its post-submission /state
    responses with the reveals of p2an lg11, lg13–lg17, lg19, lg20 to `/tmp/lg*_state.json` at 05:54 PST 31 Dec.**
    All /tmp files are left in place; sha256 and content summaries are in AUDIT.md §5 and `leak_scan.json`.
  * Reads outside the own directory: every tool call of all 128 P2a transcripts and all P2a scratch code were
    scanned for /tmp, `..`, `scratch/subjects`, `ls/find/glob/os.walk/os.listdir`, process-table commands and other
    players' ids; every hit was classified by hand. **No player read a file written by another subject.** l1aB1 and
    n1bB2 read back only their own /tmp files after their own submissions; all globbing is over own files; the
    only foreign id seen is l3bB2's command line in l3aB2's `pgrep` output.
  * Context test: for every (player, key) the first message containing the hex vs the player's own first valid
    submission (referee log, 5-s tolerance): 75 of 812 first appearances are earlier, **all of them outputs of the
    player's own sampler** (candidate lists consistent with its own answers; rank 1–3 among consistent functions in
    19 of the 23 noiseless own-task cases) or the truth table of its own design for another task that coincides with
    a key of the other set. None is a copied key. (The circuit strings of reconstruct_solutions.py were covered via
    the same truth tables.)
  * Exposure counts: by file times the key was on disk before the session started for 736 of 800 games, in /tmp for
    318.
* (c) Replay: `replay_l3bB1.py` rebuilds l3bB1's C++ sampler (same source and flags, taken from its transcript)
  and its two driver versions, and replays them against the logged referee answers. **It reproduces all 100
  queries, all 10 submitted netlists and every diagnostic line of its log.txt** (`replay_l3bB1.json`, all_match =
  true). Other B pipelines were interactive (code edited between tasks), so a full replay is not possible; stated.
* Sensitivity (requested): Table 3 repeats the A-vs-B tests on S0, S2, **E1t** (drop the 318 games whose key was in
  /tmp before the session began; this removes l3bB1) and **E3** (drop l3bB1). The strict version E1 (key anywhere on
  disk at session start) leaves 64 games, too few for any test; stated. Under E1t no A-vs-B test survives Holm
  (n falls to 482), but B wins more discordant pairs for all five models; the K=10 B cells solve 23 vs 25.2 expected
  from their own posteriors.
* (d) Limitations now recommend withholding reveals until the campaign ends (done for the series' later referee) and
  per-subject users, private /tmp and PID namespaces; the "No access to keys or grader" paragraph was reworded.
* The paper states plainly: the exposure was real; the scan and replay found no evidence that it was used.

**M2 — set-typicality explanation fragile; calibration is the right diagnostic.** Replaced (§9 "Luck from the
agent's own observations").
* Per cell and session (Poisson-binomial on `design_post_prob`; valid because a cell/session plays distinct
  independent tasks): sonnet-5-6 B K=10 15 vs 9.80 (P=0.0073; Holm over 40 cells 0.29); **l3bB1 9/10 vs 4.29
  (P=0.0006; Holm over 120 sessions 0.068)**, with successes at posteriors 0.10 (lg01) and 0.04 (lg08).
* Clustered by task (sign-flip over the 20 functions): pooled K=10 B 53 vs 44.6, p=0.11 (your value); without
  l3bB1 44 vs 40.3, p=0.27. All noiseless groups within chance after clustering.
* New finding (your pooled noisy K=16 A observation, followed up): **the noisy set shows an excess in all four noisy
  groups**; K=16 A 31 vs 23.9, clustered p=0.005 (Holm over 8 groups 0.041). We show it is not a decision effect:
  "truth is the MAP of the player's own observations" — which does not depend on the submission — is also in
  excess on the noisy set only (132 vs 116.5 and 96 vs 72.7, both p=0.004; noiseless 49 vs 50.8, 81 vs 74.4). The
  reference (no access to anything but the referee) also exceeds its own posterior on the noisy set; the excess
  appears in reasoning-only players, and in games whose key was never in /tmp (E1t: K=24 A 19 vs 16.0). We read it
  as a property of this set under the plug-in posterior and say that one set cannot separate set luck from
  posterior misspecification (Limitations).
* Tie classes reported: ranks 948–1058 (111 functions within 2 Poisson SD) around 1024 contain lg04, lg09, lg16, so
  the top-1024 count is 10–13; ranks 352–578 (227) around 512 contain lg03, so 4–5. (Our 2-SD definition gives
  slightly different edges from your 121/241; definition stated in App. B.)
* The reference's set values below its prior value (0.459/0.45 vs 0.489), the task concentration (7 of 8
  outside-top-1024 successes on lg14/lg17; lg16 1/5) and the lg20 point are reported; "needs no outside
  information" is replaced by the clustered calibration result plus the replay.

**M3 — clustering; pre-specification.** 
* New §8: logistic GLMM variance components (function 1.30, session 0.30 on the logit scale; latent ICC 0.27 and
  0.06), GEE with function or session clusters (OR for B 3.47 [2.53, 4.75] and 3.40 [2.36, 4.90]), crossed
  task × session (pigeonhole) bootstrap of the pooled rates (A 0.15–0.32, B 0.34–0.58, difference 0.10–0.36), and
  per-model task-level sign-flip tests over the 40 functions (Holm p 8e-4, 7e-5, 0.004, 0.012, 1). The four-of-five
  result survives task clustering. The 400-game Wilson CIs are labelled descriptive, and the pooled tests are
  flagged as using each function twice.
* §5 "Planned and exploratory analyses": PLAN.md (committed before the first AI session) fixed the tiers, the
  primary tiers K=9 and K=24, the references and Wilson intervals; McNemar/Holm, pooling, V-tests, calibration,
  acquisition/conversion and clustering are labelled exploratory. "Pre-committed comparison" removed (only the
  *task sets* were committed); tier paragraphs are labelled primary/secondary.

**M4 — S2 not carried through.** Done. Under S2 opus-5-5's A-vs-B tests lose significance: noisy K=24 1 vs 5
(p=0.22, Holm 0.66), pooled 5 vs 11 (p=0.21, Holm 0.42; task-level Holm 0.48). **The abstract, §7, §13 and the
conclusion now say four of five on all data and three of five under S2**; per-tier significant tests 5 → 4 of 20.
All tests under S0/S2/E1t/E3 are in Table 3 and `p2a_revision.json`.

**M5 — overstatement of the optimum.** Title changed from "at the Information Bound" to "**Under an Information
Bound**" (pending the author's confirmation — title changes are the author's decision; the old title is one macro
edit away). Abstract, contributions, §3 ("An upper bound, not the optimum"), §4, Figure 1 caption and the conclusion
now call V(2^K) an upper bound, report the brackets s*_9 ∈ [0.318, 0.347] and s*_10 ∈ [0.489, 0.548], explain that
attainment needs a depth-K tree separating the top 2^K functions, and say the noisy tiers have no binding bound and
test the models against the reference only. Proposition 1 states and proves the bound inline. We did not compute
s*_9 exactly or a non-myopic lower bound; stated as open.

**M6 — related work; dependence on companions.** New §2 "Related work" (exact learning with membership queries;
adaptive decision trees, greedy/information-based policies and adaptive submodularity; Rényi–Ulam search;
Bayesian experimental design; QIF min-entropy/min-capacity; exact circuit synthesis; LLM benchmarks for EDA;
experimenting agents; code-as-reasoning; live benchmarks; non-inferiority/TOST; GEE; pigeonhole bootstrap).
16 new references, each verified by web search (publisher/DBLP/arXiv pages): Angluin 1987; Bshouty 1995;
Kushilevitz & Mansour 1993; Hyafil & Rivest 1976; Kosaraju et al. 1999; Dasgupta 2004; Golovin & Krause 2011; Pelc
2002; Kojevnikov et al. 2009; Knuth TAOCP 4A; VerilogEval (ICCAD 2023); RTLLM (ASP-DAC 2024); ChipNeMo (arXiv
2311.00176); Schuirmann 1987; Liang & Zeger 1986; Owen 2007. Self-containment: the bound is proved inline
(Prop. 1); App. A gives the prior-table construction (incl. accepted draws), the reference agents, the Lean-based
grader and its differential test, and the per-game posterior quantities; App. B the statistical methods. Companion
citations remain only for provenance (task families, the one-model pilot, computation pricing).

## MINOR

1. §10 harmonized: the comparator is now the reference's posterior-expected success on the set (0.286/0.459/
   0.793/0.468); the K=24 20-rerun vs single-run difference is stated; sonnet-5-6 B vs the realized reference
   6 vs 0 (McNemar p=0.031, unadjusted) and vs the posterior-expected reference (P=0.003) reported, with the
   multiplicity caveat and the link to l3bB1. "None individually significant" removed.
2. 374,143,642 accepted draws stated (§3, App. A).
3. "Equivalence" → non-inferiority (one-sided since s ≤ V); 777 tasks at s=V, TOST ≈ 980, more if s near 0.318;
   power at n=20 added (K=10: k ≥ 16, power 0.41 at s=0.75, 0.12 at 0.65; K=9: k ≥ 12).
4. "Equally consistent" → "also inside the 95% interval".
5. Holm over the five K=10 B cells reported (min 0.27).
6. Audit times labelled PST (UTC−8), protocol times UTC.
7. l1aB1 described as a pipeline failure (batch submit in 2 s, then reveal harvesting), linked to the audit.
8. Process-table visibility listed among the shared channels (§6, §13).
9. Primary tiers named (§5 and tier paragraphs).
10. Pooled tests flagged as reusing functions (§7) and handled in §8.
11. lg20 sentence rephrased (reference posterior-expected 0.62; B designs 1.88/5).
12. Plug-in posterior validated against l3bB1's own Monte-Carlo MAP share (0.1004 vs 0.098) in §12.
13. Noise replay added (7683 answers, 0 mismatches; `noise_replay.py`, our own rerun).
14. Abstract cut from ~330 to ~255 words and restructured (bound, protocol, findings, caveat incl. the exposure).
15. §11 "What the contrast measures": session length 5 vs 10 tasks and 150 vs 240-min timeouts.
16. Remote-verifiable push time: the hosting provider's public PushEvent for commit 90f370a at
    2026-12-30T17:19:53Z, saved to `exp/p2x/revealed/push_event_commitments.json` (the events API keeps 90 days).

## Not done / open
* Exact s*_9 (DP over adaptive trees) or a non-myopic lower-bound policy — stated as open.
* Replays of the interactive B pipelines other than l3bB1.
* The noisy-set calibration excess is reported, not resolved (needs a second noisy set).
* Title change awaits the author's confirmation.
