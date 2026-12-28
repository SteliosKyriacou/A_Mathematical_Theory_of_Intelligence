# P2 — response to the round-4 (final) report (R1_final.md)

All must-fix items M1–M4 and should-fix items 1–3 are addressed in the text. There are no new runs. Every
number taken from the companion paper was re-read from `exp/eng/predictions/results.json`, not from
`RESULTS.md`. P1 files were not edited; P1-side items (M3 "Fix (P1)", M4(b), S4) belong to the P1 owner.

**Builds.**
- `main.pdf`: 50 pp.
- `main_submission.pdf`: 38 pp. The main body is pp. 1–19; the Ethics statement starts on p. 19.
- Both builds compile with tectonic: no undefined references or citations, and no overfull boxes. The
  "rerun seems needed, stopping at 6 passes" note in `main.tex` is pre-existing: a build of HEAD in a scratch
  copy shows the same note.

## Must-fix

**M1 (§3.4, price of computation).** `sec_framework.tex` now follows P1's current framing:
- the companion paper leaves the pricing of computation open and separates two prices;
- Δ_T = Γ\* − Γ\*_T prices the *use of the observation*;
- the price of *optimizing under the prior* needs uniform agents;
- known-physics design (Γ\* = 0) has Δ_T = 0, because 0 ≤ Γ\*_T ≤ Γ\* = 0 (a hard-wired blind design attains
  s₀), so its whole difficulty is the second price.

The intro sentence on known-physics problems now names this as "the price of optimizing under the prior".

**M2 (airfoil s\*₂ exact).** Source: `results.json`, `airfoil.uniform.opt2` = 0.79378, equal to the
full-information value on all 20 tasks; `airfoil.conditioned.opt2` = 1.0000. Changes:
- **§7 text.** "s\*_K is exact at every budget … two suffice for the full-information value 0.794 on every
  task". The exhaustive search over all 3920 first and second experiments is cited to the companion paper.
  The decision-greedy reference considers only the 48 highest-entropy experiments (`airfoil/world.py`,
  `topn=48`). It is 0.014 below s\*₂ (0.03 bits) and 0.010 below s\*₁, "where a full one-step lookahead would
  be optimal".
- **Table 6.** The K = 2 row now reads 0.794 / 3.12. The caption says "exact … at every K", and K = 2 is
  credited to the companion paper.
- **Fig. 3.** The legend now reads "attainable s\*_K (exact)" (`exp/eng/ladders_r2.py`, regenerated;
  `ladder_summary.json` is unchanged). The caption says "exact attainable success".
- **Limitations.** Γ\*_K is known exactly in airfoil at every K and in logic at K ≤ 4.
- **Tiers.** The binding/exact tier now includes airfoil K = 1 and 2. The conditioned tier now reads
  s\*₂ = 1.
- **Elsewhere.** The intro, §6.4 Efficiency and the Conclusion no longer say "estimated", and Reproducibility
  lists `predictions/run_airfoil.py` and `run_logic.py`.

**M3 (logic tie rule; P1 exact values).**
- **Tie rule stated.** §4.5 and the Table 6 caption now say that ties among maximal-entropy experiments are
  broken uniformly at random (`logic/agents.py` l.94–95, `ladder.py` l.66).
- **Deterministic tie-breaking.** §7 says that lowest-row tie-breaking (P1's info-max) reaches 0.0190 at K = 4,
  0.24 bits below. Γ_G is therefore a property of this randomized reference, not of information-greedy
  selection as such. The same caveat is added to Limitations.
- **P1's exact values cited** (`logic.V_2K`, `logic.curves.goalV`, `logic.sep`):
  - s\*_K = 2^K s₀ for K ≤ 3;
  - at K = 4 the V-guided lookahead attains V(16) = 0.02236, the upper bound, so Γ\*₄ = 3.998 bits (with P1's
    unpooled s₀ = 0.001399) and the ceiling is attained;
  - the reference is about 0.025 bits below Γ\*₄.
- **Table 6 caption.** It now gives V(2^K) = 0.045, 0.143 and 0.347 at K = 5, 7 and 9 as the tighter upper
  bound.
- **K = 9 in §7.** The reference (0.317) is within 0.13 bits of V(512), so Γ\*₉ ∈ [≈7.83, 7.96] bits: "there
  the ceiling, not the reference, is loose".
- **Γ\*₄ framing.** The Monte Carlo SE and plug-in bias remain reported as properties of the reference
  estimate. The "Γ\*₄ between 3.95 and 4" bracket is replaced by the exact value.

**M4 (anonymization).**
- **(a) Datasheet wording.**
  - `app_datasheet.tex`: "the author(s) with Claude agents under their direction"; "Maintained by the
    author(s)".
  - `exp/eng/DATASHEET.md`: "under their direction"; "Maintainer: the author(s)". The name there is
    repository-only; the scrubbing of the archive is listed below.
  - Also fixed: the CRediT row in `app_details.tex` said "(with the human author)". It is now
    `\ifsubmission author(s)\else author\fi`.
- **(b) P1 anonymized PDF.** Not edited by me (P1 owner rebuilds). `VENUE.md` notes that `main_anon.pdf` must be
  newer than the last `refs.bib` change before it is supplied.
- **(c), (d) Archive and sources.** New file `papers/p2_engineering/VENUE.md`:
  - only `main_submission.pdf` is uploaded, with no sources (`main.tex` has the name in its `\else` branch);
  - the anonymized code archive must be built from a clean export without `.git`;
  - it lists the 19 tracked `exp/` files that contain `/home/stelios`
    (`git grep -l /home/stelios -- exp/`), plus the DATASHEET and README name lines, and gives a final grep.
- **Check of `main_submission.pdf`.** I decompressed all streams and searched for stylianos, kyriacou, saisho,
  stelios, /home, reneubio, /Author and XMP: 0 hits. Info contains only Creator (tectonic) and Producer
  (xdvipdfmx). The text says "author(s)" throughout.

**M5 (licence).** Unchanged ("licence to be stated at release"). This is an author decision, recorded as open in
`VENUE.md`.

## Should-fix

1. **Fig. 4 legend** (`control/analyze.py`). "(Thm 3.1-3.2)" → "(Thms 3-4)", matching thm:experience = 3 and
   thm:tree = 4 in both builds. The figure was regenerated; the control outputs are unchanged.
2. **App. B.** "typical of the prior" → "slightly easier than average for the reference". Its posterior-expected
   success at K = 16 is 0.96 on the 20 tasks, against 0.94 over 1000 prior draws (0.9448; realized 948/1000).
   The report suggested 0.95; the posterior-expected value rounds to 0.94.
3. **§6.3 airfoil.** Now reads "B loses more by conversion than in the other families (0.14 bits, against none),
   and A about as much as in hydraulics (0.44 against 0.42 bits)".

## Other files
- **`NUMBERS.md`.** New section "Round-4 final". Every new number is mapped to a `results.json` key or a derivation,
  and the airfoil decision-greedy row is corrected.
- **Figure scripts.** `exp/eng/ladders_r2.py` and `exp/eng/control/analyze.py` have legend-only edits. They are
  committed with the figures they produce so that the figures stay reproducible.
