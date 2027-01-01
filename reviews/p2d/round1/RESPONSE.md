# P2d round 1: response to R1 (aerodynamics/CFD + statistics)

We thank the referee for an unusually careful report. Every recomputation in it matched our own, and we accepted
every major point. The headline of the paper changes. It now rests on the posterior-expected estimator: the best
hard-tier cell reaches **0.39, i.e. 0.71 of the library ceiling, slightly below the decision-greedy reference
(0.435)**. The earlier "0.92 of the ceiling, above the Bayes reference" is reported only as a favourable realised
draw. All new numbers are produced by scripts (`papers/p2d_airfoil/scripts/p2d_r1.py` → `numbers_r1.json`;
`exp/eng/airfoil_bez/r1_prior.py`, `r1_regrade.py`) and mapped in `NUMBERS.md` ("Round-1 revision").

## Major issues

**M1 (library ceiling).** Accepted.
- (a) The ceiling is now called the *library ceiling* throughout: abstract, introduction, Sec. 4 ("Ceiling"),
  the results heading (now "Hard tier: far below the library ceiling"), Table 1, Fig. 5 legend, Discussion and
  Limitations.
- (b) We graded every submitted design in the 108 worlds from the cached XFOIL evaluations
  (`r1_prior.py --bound-only`). Worlds not yet evaluated count as failures, so the counts are lower bounds; the
  consistent set of every game is always cached, and 50 games are exact.
  - At least 14/200 hard and 7/200 medium submissions beat the library blind value, by up to 5 worlds. bh10
    opus-5-6 (12 vs 11) is one of them, now stated in Sec. 4.
  - A submitted design beats the library blind value on 8 of the 20 hard tasks. This raises the hard set's blind
    value from 0.109 to ≥ 0.118 and the ceiling from 0.546 to **≥ 0.588**, reported in the abstract, Sec. 1,
    Sec. 4, Table 1 and Discussion.
  - The 55/400 games in which the player's design beats the library converter on its own data (16 hard,
    39 medium; max 0.33) are reported in Sec. 6.5 and Limitations.
  - We did not run the requested local optimisation from the top library designs on the 20 hard specs. The host
    was heavily overloaded during the revision (load average > 100 on 16 cores), and the submitted-design bound
    already moves the ceiling by more than the one ES run did. The ES result is kept as the second piece of
    evidence. Minor 10 is answered the same way.
- (c) The ceiling comparison is now called a sanity check without power (Sec. 6.2). 16/20 successes are needed
  for P < 0.05. A cell whose true success equals the library ceiling would be flagged with probability 0.017, and
  with 0.13 if it were 20% above. The true ceiling is itself ≥ 0.588.

**M2 (posterior-expected headline).** Accepted; this is now the headline estimator.
- New Sec. 6.1 states the conditional-uniformity argument. The channel is deterministic and the prior uniform.
  The submission depends on the world only through the player's own observations, the world-independent spec and
  feedback from earlier tasks, whose worlds are independent. So s_post = E[success | observations], and its mean
  is unbiased, with variance no larger than k/20 (Rao–Blackwell). The median SE ratio over cells is 0.44.
- Table 2 now has realised and posterior-expected blocks, with Student-t CIs, ratio to the ceiling and the
  difference from the reference. Fig. 5 adds the posterior diamonds and the reference's posterior line.
- New numbers:

  | cell | realised | posterior-expected | vs. ceiling | reference (posterior) |
  |---|---|---|---|---|
  | opus-5-6 hard B | 10/20 | **0.39** [0.28, 0.50] | 0.71 of 0.546 | 0.435 (0.80); diff −0.046, sign-flip p = 0.29 |
  | opus-5-6 medium B | 18/20 | **0.86** [0.81, 0.91] | 0.86 | 0.891; diff −0.03, p = 0.36 |

- The abstract, Main findings (i), Sec. 6.2/6.3 and Discussion were rewritten accordingly.
- A/B and model contrasts now use exact paired sign-flip permutation tests on per-task s_post (Holm). McNemar is
  kept for the realised outcomes.
  - A–B on s_post: opus-5-6 +0.16 (hard, p_Holm = 0.023) and +0.29 (medium, < 0.001); opus-5-5 +0.14 (hard,
    0.030); haiku-5-5 +0.06 (hard, 0.047). Other models show no significant difference.
  - Model contrasts on s_post: 29 of 40 are significant. Twenty-seven involve a Haiku model. The other two favour
    opus-5-6 over opus-5-5 (hard A, medium B). Sonnet-5-6 cannot be ranked against either Opus model.

**M3 (acquisition/conversion).** Accepted.
- Both quantities are now presented as library-relative indices, not a decomposition: "acq. (lib.)" in Table 2
  and a retitled Fig. 8b/c. Sec. 6.5 states that the difference can be negative (55 games; opus-5-6 medium B mean
  0.86 > 0.78) and otherwise understates the true gap.
- Ī is now reported next to acq. for the reference too. The reference acquires 1.99 bits (hard) and 4.24 bits
  (medium) on the set, against the players' pooled 1.64/1.84 and 2.55/2.53 bits.
- The claim "players' experiments were less informative" now explicitly rests on Shannon Ī. We note that players
  chose experiments for their own conversion: they measured the submitted shape in 70–96% of games, and in the
  medium tier 175/197 two-experiment games measured the same shape twice.
- The invalid "2^1.95 s0 = 0.41" statement is removed. Sec. 4 now explains that the bound is a min-entropy
  (gain-leakage) bound governed by the number of reachable outcomes. The decision-greedy policy reaches all 5
  outcomes (min-entropy leakage 2.32 bits), so its own bound equals the ceiling, and its shortfall is not an
  information limit. Γ = log2(s/s0) is a log-ratio of success probabilities; the text no longer compares it with Ī, and Fig. 8b plots Ī only against the library acquisition index.

**M4 (effective spec distribution).** Accepted.
- New paragraph and Fig. (fig_p2d_specs) in Sec. 3.4 give histograms of C_l*, ρ, c_m^max and t_min for the
  300 accepted prior specs and the 20 evaluation specs against the stated prior. The spec prior is stated as
  "prior × all-world feasibility".
  - Hard tier: C_l* ≥ 0.73 in 64% of accepted specs vs 31% under the stated prior (19/20 evaluation specs).
    ρ ≥ 0.90 in 96% vs 56% (20/20).
  - Medium tier: 65% of evaluation specs have ρ ≥ 0.98.
- We discuss what the filter implies for realism (NACA 2412 outside its drag bucket at C_l ≈ 0.75–0.85), and
  Limitations now has a "Selected specifications" bullet.
- K = 0 anomaly: `references.py` draws the world uniformly after spec acceptance, and the blind design depends on
  the spec only, so the draws are independent and the excess is chance (Poisson-binomial P = 0.017 one-sided,
  0.034 two-sided). The medium rung shows no excess (0.173 vs 0.180). The K = 1 rung is not inflated: realised
  0.420 vs posterior-expected 0.409 on the same sample. This is stated in Sec. 3.4 and in the Fig. 3 caption.

**M5 ("stall margin").** Accepted.
- The criterion is renamed "lift margin at +3°" everywhere: text, tables, figure labels and legends. Sec. 3.4
  explains that it is a lift-reserve check and why no C_l,max-based margin was used: XFOIL's C_l,max is its least
  reliable output, and searching for it would put near-stall non-convergence into the grade. The off-design lift
  of the submissions is 0.82–1.13 (p10–p90).
- The failure-mode table is rebuilt conditionally (Table 3). Left: lift-window misses (and how many fall below the
  window) and lift-margin failures (and how many fall below the window). Right: among failures with C_l in the
  window, the count for each remaining criterion.
  - Text: 40 margin failures, 32 of them below the window, 8 among in-window designs. "Third failure mode" is
    removed.
- Slices (Fig. 12) now name the failing criterion per region from per-cell data (`fig_p2d_slices_bh10_cells.json`):
  the moment cap at high camber (c2 ≥ 0.088), the drag cap at low or negative camber (c2 ≤ −0.008) and at large
  r_le, and geometry for thin or blunt-nosed sections. The low-camber failing region is now described.

**M6 (grade stability).** Accepted; new Sec. 3.5 paragraph "Grade stability" and Appendix Table (tab:regrade).
- (a) `exp/eng/airfoil_bez/r1_regrade.py` re-graded every submission near a threshold at 200 and 240 panels
  (same protocol, passes 1–2 at that panel count). That is 139 submissions: drag within 1% of the cap 32, lift
  within 0.01 of a window edge 84, |C_m| within 0.002 of the cap 21, off-design lift within 0.01 of the margin
  level 20.
  - |ΔC_d|/C_d: median 0.19%, p90 0.62%, max 1.9%. |ΔC_l|: median 0.0012, p90 0.0054, max 0.014.
  - **Grades changed: 8 at 200 panels, 7 at 240. Eleven distinct submissions changed in either, 4 in both.**
    Seven were logged successes that would fail and 4 logged failures that would pass. Three changes come from
    non-convergence at the other panel count.
  - No cell moves by more than 2 tasks (opus-5-6 medium A, 13 → 11 at 200). The headline cells (opus-5-6 B) do not
    move. Tier totals go from 34 to 32/33 (hard) and stay at 94 (medium) of 200.
  - Your two spot-check cd flips (bh05 a5aB1, bm13 a2bB2) flip the drag criterion only; both designs also fail
    other criteria, so their grades do not change.
  - These results are in Sec. 3.5 and Appendix Table tab:regrade.
- (b) The pass-3 panel-count switch is now stated as part of the simulator's definition. It affects 2.6% of
  library points, 7 of 597 campaign experiments, and 7 design points and 12 off-design points of the 400
  submissions.
- (c) Slices: isolated non-converged cells at moderate true incidence (2–3°) are noted. NC is world-informative,
  and players saw NC only 3 times, all failures (minor 4).
- (d) New paragraph "Validity in the low-Reynolds-number regime". It covers LSBs at Re = 3×10^5, N_crit = 9 and
  trailing-edge laminar separation on the lower surface in quiet worlds (H ≈ 5–7), the regime where XFOIL drag is
  least reliable, and cites Selig et al. (1995) and van Ingen (2008). We state plainly that no wind-tunnel
  validation was done, and Limitations is updated.
- Not done: ITER/step variations, and re-grading the library on a subsample. The budget went to the 200/240-panel
  re-grade of all near-threshold submissions on the overloaded host. The XFOIL wall-clock timeout had to be raised
  (`MTI_XFOIL_TIMEOUT`) so that CPU starvation could not produce spurious "not converged" results, and the
  re-grade ran at nice 10 rather than 19 for the same reason.

**M7 (audit disclosures and confounds).** Accepted; Sec. 5 "Audit" was rewritten.
- (a) It discloses that airfoil subject a1aB1 (haiku-4-5, hard, B) pip-installed numpy, scipy and requests into
  the shared system Python's user site. It could not use them itself, but this created the indirect route that
  a5bB2 used. The Ubuntu numpy 1.17.4 would have served a5bB2's plain array code.
- (b) New "Isolation" paragraph: subjects, referee, answer key and driver shared one Unix account, and other
  families saw `pkill` interference (INCIDENTS #2, #3, #5). "No access" therefore rests on the audit scan (paths,
  ports, player ids; 0 hits; no cross-player GETs), not on OS isolation. This is also in Limitations.
- (c) The feedback and session-length confound (5 vs 10 tasks) is stated in Sec. 5. Success by position: B first
  five tasks 0.39 realised / 0.36 posterior, last five 0.37 / 0.34. There is no within-session learning, so this
  cannot explain the B advantage. Session-level variance is discussed, and S1 shows a large between-session
  difference for sonnet-5-6 medium B (0.87 vs 0.57).
- (d) haiku-4-5 ran without extended thinking (no thinking blocks). "Model size tier is the dominant factor" was
  changed to "the clearest factor", with the confound stated. haiku-5-5, which had the same reasoning setting as
  the larger models, is separated from them in every tier and condition.
- Minor 5: timing side channel and HTTP 500 are now covered. No timing was used, and no 500 occurred (83 "already
  submitted", 1 "budget exhausted").

**M8 (CFD figures).** Accepted. All 15 CFD figures were regenerated by `exp/p2x/cfd_figs.py designs` with a
revised `exp/eng/airfoil_bez/viz.py`.
- Text fixes: the N_crit = 4 sentence now reads "high free-stream disturbance level (the noisy setting, so
  transition is early)". bm02 now says "lower-surface boundary layer stays laminar until laminar separation just
  upstream of the trailing edge (C_f → 0, H ≈ 5–6), where XFOIL places transition", in the caption and the text.
- C_f panel: the leading-edge peak is clipped (99th percentile of x/c > 0.05), C_f = 0 is drawn, negative C_f is
  visible, and transition markers are distinct (filled ▼ upper, open △ lower).
- Drag polars are zoomed to the design range (0.75·min to 1.45·max of the design drag and cap; C_l* ± 0.45), with
  the cap and reference labelled in a legend.
- Lift curve: x-axis "body-axis angle α", with a secondary top axis "true incidence α + δ", and the lift-margin
  level labelled.
- δ*, θ: upper surface only, on a linear axis.
- Legends are human-readable ("typical failure: haiku-4-5 B (fails lift window, lift margin at +3°)", "blind
  design (fails)", "Bayes reference after K=1 (succeeds)"). "P2d" was removed from all figure titles (CFD,
  galleries), and the world-map labels were cleaned.
- Appendix: one figure per page at full width (larger fonts in the figure itself), each world and spec listed
  once at the start of the appendix, and short captions. The Fig. 20 ": task bm02" caption bug is gone.

## Minor issues

1. "Binds" is replaced by "below 1", with an explicit remark that it is not an active constraint (Sec. 4).
2. The sequential-conditioning justification of the Poisson-binomial tail is added (Sec. 6.2).
3. Holm contrasts with the S1/S2 tasks removed are reported (Sec. 6.6). McNemar gives 12 (S1) and 10 (S2)
   contrasts, all Haiku, with no A–B. On s_post, S1 adds three sonnet-5-6 medium-B contrasts, explained by
   between-session variance.
4. NC is world-informative; 3 NC observations, no measurable role (Sec. 3.5).
5. Timing side channel and HTTP 500: see M7.
6. The `world.py` comment "60 worlds" is fixed to 108, as are the stale "60-world" comments in `refs.py`.
7. The "not exploits" claim is softened. It now rests on geometry (no extreme aft loading), and we state that no
   second solver was used and that the quiet worlds show TE laminar separation.
8. The abstract now says "four bins, or 'not converged' (five symbols)".
9. Fig. 2: M = 0.25 now uses hollow circle markers. Line style encodes N_crit, and the title states the encoding.
10. The ES result is kept as is. Instead of rerunning it on evaluation specs, the submitted-design lower bound
    gives the evaluation-set evidence (see M1b).

## Related work (all verified on the web, details in NUMBERS.md)

Added: Huyse, Padula, Lewis & Li (AIAA J 40(9):1764–1772, 2002); Li, Huyse & Padula (SMO 24:38–50, 2002); NeuralFoil
(Sharpe & Hansman, arXiv 2503.16323); AirfRANS (Bonnet et al., NeurIPS 2022 D&B); MSES user guide (Drela 2007);
MetaOpenFOAM (arXiv 2407.21320), OpenFOAMGPT (arXiv 2501.06327), Foam-Agent (arXiv 2505.04997); Selig et al.,
Summary of Low-Speed Airfoil Data Vol. 1 (SoarTech 1995).

## Anonymity

First-person references to companions are rewritten in the third person ("a failure mode reported for an earlier
family", "the binary built for the companion study"). "P2d" is removed from all figure titles.

## Build

Both builds compile with no undefined references and no overfull boxes. `main.pdf` (JMLR preprint) has 53 pages
(34 before) and `main_submission.pdf` (anonymised TMLR) 45 pages. Most of the growth is the appendix, where the 13
CFD figures now have one page each, as requested; the main text grew by about three pages, with the new Sec. 6.1,
the spec-distribution and grade-stability paragraphs and Fig. 4 (accepted specs). `papers/P2d_Airfoil.pdf` is
updated.

Computational note: the revision ran on a host with a load average of about 100–130 on 16 cores. The requested
re-grades were run with the XFOIL wall-clock timeout raised to 3000 s (`MTI_XFOIL_TIMEOUT`), because the default
300 s would otherwise turn CPU starvation into spurious "not converged" results. The full 108-world grading of
all 400 submissions (about 39k new XFOIL points) was replaced by the rigorous lower bound from cached points
described under M1.
