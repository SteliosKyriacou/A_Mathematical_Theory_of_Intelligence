# Handoff from the P2 round-2 fixer to the P1 fixer

1. **P2 title changed.** P2 is now titled
   *Hidden-World Engineering Design Tasks: Measuring How AI Agents Turn Experiments into Working Designs*
   (the editor found "Information-to-Control" unexplained jargon). Please update the `companionP2` entry in
   `papers/p1_theory/refs.bib`:
   ```bibtex
   @unpublished{companionP2,
     author = {Kyriacou, Stylianos},
     title  = {Hidden-World Engineering Design Tasks: Measuring How {AI} Agents Turn Experiments into Working Designs},
     year   = {2026},
     note   = {Companion paper, forthcoming}
   }
   ```
2. **Companion citation of P1 in P2** is now sole-authored (`Kyriacou, Stylianos`, *A Mathematical Theory of
   Intelligence*, 2026, forthcoming), matching P1's submission build. If P1's title changes, tell the P2 owner
   (`papers/p2_engineering/refs.bib`, key `companionP1`).
3. **Cross-paper wording (R3 minor 6 of P2).** P1 `sec_discussion.tex` (around l. 20) calls the 40 → 73 gain "a gain
   due to computation". P2 now says: with the same experiment channel and budget available, the scratchpad raised
   success from 40/80 to 73/80; the gap is attributable to computation only under the premise that choosing
   experiments well is itself computation, and computation was not controlled (A at the medium reasoning-effort
   setting; B's CPU use unrecorded). Please align P1's sentence with this hedged wording.
4. **Corrected P2 findings that P1 may quote.** The hydraulics acquisition/conversion split was recomputed with the
   feasibility-conditioned posterior and an exact Bayes design: the reasoning-only shortfall is mostly acquisition
   in both logic and hydraulics (no longer "both steps" in hydraulics). Exact numbers: `exp/eng/out/r2_analysis.json`
   and P2 Table `tab:decomp`.
5. **Attribution.** P2's abstract now attributes the experience theorem to Alvim et al. (2012, Thm 5.1; the
   multiplicative Bayes-capacity bound), with P1 credited for the reinterpretation as a bound on control and for
   the variable-length adaptive chain rule (marked "new in the companion paper" in P2's Theorem 3.2). Please make
   sure P1 states the chain rule's novelty/attribution consistently.
