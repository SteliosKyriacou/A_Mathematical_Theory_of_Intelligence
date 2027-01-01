# P2d round 2: response to the referee (R2.md)

We thank the referee for a careful second report and for checking the numbers against the deposited files. Every point is addressed below. Revised builds: `papers/p2d_airfoil/main.pdf` (**37 pp.**, was 53) and `main_submission.pdf` (**30 pp.**, was 45); the main text now ends on p. 24 (was 28), followed by the statements, references and 8 appendix pages.

## R2-1 (must fix): the 0.588 bound and the bh10 example were not reproducible

*Done.* The world-map cache (16.6 MB) is deposited as `exp/p2x/out/analysis/airfoil/p2d_worldmap_cache.jsonl` and committed. `exp/eng/airfoil_bez/r1_prior.py` now reads it from that repository path rather than `$TMPDIR`, and `papers/p2d_airfoil/scripts/p2d_paper.py worldmap` writes to and reads from the same deposited file, so no figure or number depends on a scratch directory any more. Re-running `r1_prior.py --bound-only` on the deposited caches alone reproduces `set_ceiling_cont_lb_hard = 0.5880` (set blind value ≥ 0.1176), 14/200 hard and 7/200 medium submissions above the library blind value, and bh10: best submitted design a4aB1 (`opus-5-6`) with 12 of 108 worlds against the library's 11. The regenerated `r1_prior.json` is identical to the round-1 file in every per-task entry.

We also state how loose the bound is (§4, "The library caveat, stated once"): only 50 of the 400 games are graded in all 108 worlds, and the median hard game in 43.

## R2-2: headline ratio against the augmented ceiling

*Done.* The abstract, Main findings (i), §6.2 and the Discussion now give both ratios: the best cell is 0.71 of the library ceiling and **at most 0.66** of the true ceiling (≥ 0.588); the reference 0.80 and at most 0.74.

## R2-3: residual overstatements

- Discussion, first sentence: now "the *ceiling* on expected success ... is at least 0.588 ...; what is actually attainable is unknown and may be lower."
- "bracket the problem": replaced by "the two indices are two lower bounds on what the observations permit, not a decomposition" (Discussion; §6.6 says the same).
- "small, unbiased nuisance": removed. §3.5 now reports the direction honestly: 7 success→failure against 4 failure→success; both hard-tier changes are successes of condition-A cells (`opus-5-6`, `opus-5-5`), so the hard total can only fall (34 → 32/33). The closing sentence now reads "a nuisance at the level of single tasks, with more changes from success to failure than back, not a driver of any reported contrast".
- §6.6: "Relative to the library converter, then, the larger gap is between the observations and the design".
- §6.2 power sentence: "a cell performing exactly at the library ceiling would be flagged, falsely, with probability 0.017 (the size of the test at the boundary), and one performing 20% above it with probability 0.13". The Limitations bullet uses the same wording.

## M2 residual: the response-time side channel

*Done.* §6.1 now says: "The argument also needs the player to observe nothing else that depends on the world; the referee's response time is such a channel (passes 2 and 3 of the XFOIL protocol run only in some worlds), so the argument rests on the audit's finding that no player timed requests."

## M1 leftovers: "library information ceiling"

*Done.* Fig. 5 (success; Fig. 6 in the old numbering) legend and caption say "library ceiling"; so does the contribution bullet. "Information ceiling" no longer occurs in the paper.

## M6 residuals: grade stability

- (a) Direction reported honestly and "unbiased" removed (see R2-3).
- (b) §3.5: "Selection by proximity to a threshold misses one mechanism: three of the eleven changes come from the design or off-design point not converging at the other panel count, which can happen far from any threshold. The 11 of 400 is therefore a lower bound on the rate of discretisation-sensitive true-world grades."
- (c) **New re-grading of the headline quantities (XFOIL, the host was less loaded).** `exp/eng/airfoil_bez/r2_regrade.py` (nice 10, 6 workers, `MTI_XFOIL_TIMEOUT=3000`) re-grades at 200 and 240 panels (a) every design of the headline cell (`opus-5-6`, hard, B) in every world of its game's consistent set C (the grades behind s_post; C, i.e. what the player observed, is kept fixed) and (b) the library blind design of every hard task in all 108 worlds (the grades behind the library s0 and ceiling); 5,836 new XFOIL points, appended to `exp/p2x/out/analysis/airfoil/r2_regrade_cache.jsonl`, summary in `r2_regrade.json`. Results (canonical 160 / 200 / 240 panels): headline s̄_post **0.390 / 0.364 / 0.384**; 31 (20 s→f) and 27 (14 s→f) of the 547 world grades change, in 13 and 12 of the 20 games, by at most 0.17 in a game's s_post. Hard-set library blind value **0.109 / 0.106 / 0.102**, library ceiling **0.546 / 0.528 / 0.509**; 14 (11 s→f) and 20 (18 s→f) of the 2,160 world grades change. The headline-to-library-ceiling ratio is 0.71 / 0.69 / 0.75. Part of the drift towards failure is protocol, not physics: the re-grading protocol has two passes (at the given panel count) instead of the canonical three, and 28 and 19 of the 547 design points did not converge in it (0 in the canonical protocol). These numbers are in §3.5 and in Table 6 (new "Round 2" rows). The Bayes reference and the 0.588 bound were not re-graded; we say so.
- Scope limits are stated in §3.5 and in the Limitations: the library table as a whole, ITER and angle-step variations were not re-run.

## M7 minor: position analysis for condition A

*Done* (§6.4): "in A later tasks were only slightly above first tasks (0.225 → 0.269 realised, 0.245 → 0.262 posterior-expected)".

## Related work: Huyse/Li characterisation

*Reworded*: "show that optimising a free-form section at a finite set of Mach numbers produces localised optima that perform poorly between those points, which motivates their probabilistic formulation (expected drag over a Mach-number distribution)".

## R2-4: figure and layout defects

- **Fig. 14 (pilot bh19)**: deleted from the paper (file removed from `papers/p2d_airfoil/figs/`). To remove the id clash with evaluation task bh19, `make_figs.py` now names pilot outputs `fig_overlay_pilot_<task>.pdf` / `fig_slices_pilot_<task>.pdf`, and the three tracked pilot figures were renamed accordingly.
- **Fig. 10 caption overprint (now Fig. 9)**: the caption is cut to the design key and the non-obvious panel conventions (the panel titles carry the rest), and the float is height-limited to 0.80\textheight; the page number is clear (checked on the rendered page).
- **Fig. 7 (now Fig. 6)**: the four all-zero columns (design/off-design convergence, x_tmax, r_le) are dropped (stated in the caption) and the five remaining column labels are horizontal.
- **Fig. 6 (now Fig. 5)**: legends moved below the panels (two columns), so the ceiling line at 1.0 in (b) is fully visible; "library ceiling" wording.
- **Appendix A layout**: each subsection now opens with a sentence, tables are placed `[h!]` with `\FloatBarrier` between subsections; no run of empty headings remains. The Appendix B intro now shares its page with the first figure.
- **CFD panel (f) label**: the lift-margin label is now a short "C_l*+0.2" tag in the right margin, outside the data area (`viz.py`; applied to the regenerated Fig. 9 and to the new overlay figures). The per-model appendix figures that carried the old label are no longer in the paper (they remain in the repository).
- **Appendix CFD figures**: replaced by three full-width overlay figures (R2-5.1).
- **Typical-failure rule**: the text now states the implemented rule: among the task's failures (both conditions) with the most frequent set of violated criteria, the submission of the strongest model, its B design if that model failed in both conditions; hence bm01's typical failure is `opus-5-6` A, which the text and the Fig. 14 caption now say. The `cfd_figs.py` docstring is corrected to match the code.

## R2-5: length (53 → 37 pp.; TMLR build 45 → 30 pp.)

1. **Appendix B**: 13 one-page per-model figures replaced by 3 overlay figures (one per task; all five models' B designs in model colours, reference black, blind grey, typical failure brown when it is not a B design; panels b, c, e, f, g). New command `exp/p2x/cfd_figs.py overlay`. Per-model figures stay in `exp/p2x/figs/cfd/`.
2. **Fig. 14 deleted.**
3. **Galleries**: both tiers on one page (`cfd_figs.py gallery` → `fig_p2d_gallery.pdf`).
4. **Float layout** on the old pp. 34 and 38 fixed (see R2-4).
5. Main text: (a) the blind-rung paragraph and the ES-run details moved to Appendix A.3; (b) the library caveat is stated once, fully, in §4 ("The library caveat, stated once": the 0.588 bound, its looseness, the consequences for references and acquisition/conversion indices, the 55/400 statistic), and §1, §6.2, §6.6, §8 and Limitations refer back to it; (c) all "Source: ..." paths removed from captions into one reproducibility table (Table 4, after the Reproducibility Statement); (d) only Fig. 9 (bh10) remains in the main text; bm02 is described in two sentences and shown in Appendix Fig. 15; (e) Fig. 3 (symbol maps) moved to Appendix A.1; (f) the ladder caption now says its values are in Table 7 (appendix only). In addition the simulator, validity, audit, model-contrast, scratchpad, failure-mode, robustness, related-work and case-study paragraphs were tightened without dropping results.

## R2-6 (minor)

- **Fig. 4 (ladder) legend**: typeset as "library ceiling min(1, 2^{R_max} s_0)"; panel titles use s_0 (`references.py plot`).
- **Table 2**: the "vs. ref." column now gives the exact paired sign-flip p for every cell, e.g. opus-5-6 hard B −0.05 (.29), medium B −0.03 (.36).
- **§6.4 position analysis**: condition A added.
- **Model names**: one form throughout. The Introduction states that the common prefix `claude-` is dropped, and text, tables and figures all use `opus-5-6` etc.

## Files changed

- Paper: `papers/p2d_airfoil/*.tex`, `tab_results.tex`, figures (`fig_ladder`, `fig_p2d_success`, `fig_p2d_failmodes`, `fig_p2d_gallery`, `cfd/fig_cfd_bh10_opus-5-6`, `cfd/fig_cfd_overlay_{bh10,bm01,bm02}`), `NUMBERS.md`, PDFs (`main.pdf`, `main_submission.pdf`, `papers/P2d_Airfoil.pdf`).
- Scripts: `exp/eng/airfoil_bez/r1_prior.py` (deposited cache path), `r2_regrade.py` (new), `viz.py` (label), `references.py` (legend), `make_figs.py` (pilot ids); `exp/p2x/cfd_figs.py` (overlay, merged gallery, docstring); `papers/p2d_airfoil/scripts/p2d_paper.py` (cache path, Fig. 5/6 layout, Table 2 p column).
- Data: `exp/p2x/out/analysis/airfoil/p2d_worldmap_cache.jsonl` (deposited), `r1_prior.json` (re-run, unchanged), `r2_regrade_cache.jsonl`, `r2_regrade.json`, `r2_regrade.log`.
