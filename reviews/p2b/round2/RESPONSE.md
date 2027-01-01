# Response to referee R2, round 2 — P2b "Tuning an Unknown Plant from Two or Three Experiments"

We thank the referee. Every requested change is made. The two substantive issues (non-random subsample; single
low-draw comparator) were fixed by recomputation, not only by rewording. The recomputation changed the
acquisition–conversion reading, and the paper now says less about acquisition than the round-1 revision did.

Numbers below come from `papers/p2b_control/rev_numbers.tex`. That file is written by `exp/p2x/p2b_revision.py` from
`exp/p2x/out/analysis/control/{crossfit256.jsonl,p2b_revision.json,p2b_numbers.json}`; NUMBERS.md maps each macro to
its source.

**Compute.** The new cross-fit covers 320 games with 2 × 256 particles: 80 player games, 40 recorded-reference games
and 200 seed-run games. It took 31.7 worker-hours (8 workers at `nice 19` on a shared host, about 5 h wall; driver
`exp/p2x/control_crossfit_r2.sh`). The 80 player games alone took 8.9 worker-hours, so the other 320 player games
would have needed about 36 more, which was not affordable alongside the other jobs on the host. We therefore drew a genuinely random, balanced subsample instead.

## Issue 1. Subsample not random, dominated by c01 — fixed (re-drawn)

- `control_crossfit.py:stratified_keys(4)` draws a balanced random subsample with a fixed seed (20261231). It no
  longer counts already-processed games first. Construction:
  - a seeded random permutation of the 20 plants, cut into 5 blocks of 4;
  - a seeded random order of the 5 models;
  - model i gets block i in tier a and block i+1 (mod 5) in tier b, in both conditions.
- Resulting design:
  - exactly 4 games per tier cell (80 games);
  - every plant appears exactly 4 times, so no plant is over-represented (c01 now appears 4 times, not 20);
  - the 8 games of a model × condition are on 8 distinct plants;
  - the A and B games of a model are on the same plants, so the within-model A→B comparison is paired.
- The round-1 64-particle file `crossfit.jsonl` is superseded. It is kept for provenance and no longer used.
- Particles were raised from 64 to **256 per posterior** (2 posteriors per game; `CF_NPART=256`).
- The §6 Method paragraph now describes the sample exactly (Table 3 caption: "4 games per tier cell and 8 per row").
- Subsample representativeness, subsample success vs all 40 games: sonnet-5-6 B 0.88 vs 0.80; opus-5-6 B 1.00 vs
  0.85; the other rows are within 0.05. This is sampling variation of a random draw, and Table 3 shows the
  subsample's own s.

## Issue 2. Comparator was the single low-draw recorded run — fixed (all 6 runs cross-fitted)

- All 240 information-greedy games were cross-fitted: the recorded run plus 5 seed runs per plant and budget.
  p̄_ref is now the mean over the 6 runs: **0.76 at K=3, 0.52 at K=2, 0.64 pooled**.
- **The referee's suspicion is confirmed.** The recorded run's observations are the least valuable of the six runs:
  0.59 pooled, against 0.62–0.68 for the five seed runs (rank 1 of 6). Its low realized success came partly from its
  experiments.
- Against the 6-run mean, the strong models' acquisition gains shrink:

  | model | A (bits) | B (bits) |
  |---|---|---|
  | sonnet-5-6 | −0.26 [−0.51, −0.10] | −0.34 [−0.72, +0.04] |
  | opus-5-6 | −0.02 | −0.14 |
  | opus-5-5 | −0.15 | −0.15 |

  Only sonnet-5-6 A has an interval that excludes zero, and that interval is descriptive.
- Against the recorded run alone, the same terms are −0.52 / −0.60 (sonnet-5-6), +0.01 / −0.11 (opus-5-6) and
  −0.31 / −0.30 (opus-5-5). The paper quotes one of these values to show the size of the effect.
- The abstract, §6 and the contribution list now say "than the information-greedy reference averaged over its six
  runs". The §6 acquisition heading is now "no configuration acquires detectably less than the reference, and the
  strong models at most modestly more".
- haiku-4-5 now has positive point estimates: it acquires less, +0.43 (A) and +0.32 (B) bits, with intervals
  [−0.11, +0.94] and [−0.23, +0.87]. The text says "not detectably less on eight games, which is weaker than 'as
  much'".
- Disclosed in §6 Method:
  - in 4 of the 240 reference games, one posterior found no particle consistent with every reading (an MCMC failure).
    Dropping those games moves the pooled p̄_ref from 0.64 to 0.65;
  - 75 of 480 reference posteriors kept fewer than 32 distinct particles (mostly informative K=3 runs);
  - all player posteriors were consistent.
- ref\* (recorded run's data, cold-start converter) is recomputed at 256 particles: 15.0 / 10.0 of 20 (was
  14.5 / 10.5). Over all six runs it is 26.3 of 40.
- Against ref\*, opus-5-6 B: Δ = +0.225, Holm p = 0.016. sonnet-5-6 B and opus-5-5 B: +0.175, p = 0.11.

## Issue 3. Per-model intervals; Bayes comparator — fixed

- §6 Method now says that percentile intervals on eight games under-cover and that the per-row intervals are
  **descriptive, not tests**. The Table 3 caption says "descriptive 95% intervals".
- The conversion text now reads "their designs beat a **256-particle grid converter**". It adds that part of that
  margin is the converter's selection noise (its cross-fitted value is biased down), and that in realized outcomes
  the player and Bayes designs disagree on only 1–3 of the 8 games of each strong B row.
- The Limitations wording "128–192 particles per game" is replaced by "two independent 256-particle posteriors per
  game (the Bayes design is selected on one and scored on the other)". This now matches the Method text and this
  response.
- New conversion values:
  - B (strong models): sonnet −0.35 [−0.61, −0.14], opus-5-6 −0.21 [−0.40, −0.06], opus-5-5 −0.19 [−0.42, −0.04].
    All three strong B models now beat the grid converter descriptively; round 1 had two.
  - A: opus-5-6 +0.07, sonnet +0.41, opus-5-5 +1.02, haiku-5-5 +3.24, haiku-4-5 +5.56.
- Winner's-curse check on the new subsample: in-sample at 256 particles 0.693, cross-fitted 0.668, realized
  success of the selected Bayes designs 0.681 (legacy 64-particle in-sample: 0.709).

## Issue 4. §6 "Reading" and Discussion overreached — rewritten

- §6 Reading is restricted to the within-model statement, **the scratchpad changes conversion, not acquisition**,
  which the paired subsample supports directly:

  | model | acquisition A→B (bits) | conversion A→B (bits) |
  |---|---|---|
  | sonnet-5-6 | −0.26 → −0.34 | +0.41 → −0.35 |
  | opus-5-6 | −0.02 → −0.14 | +0.07 → −0.21 |
  | opus-5-5 | −0.15 → −0.15 | +1.02 → −0.19 |

  Pooled over models: p̄_Bayes 0.66 → 0.68, p̄_sub 0.33 → 0.60.
- It now states two readings that are **not** supported:
  - equal acquisition across models: haiku-4-5's terms lie 0.3–0.8 bits above the strong models'. The rows are on
    different plants and the intervals overlap;
  - apportioning the strong B models' advantage over the reference: the acquisition gains (−0.14 to −0.34 bits) and
    the conversion gains (−0.19 to −0.35) are of similar size.
- The sentence "what separates the configurations is not which experiments they run but what they do with the
  readings" is removed.
- Discussion, "What the results say": the split "does not say how much of the strong models' advantage over the
  reference comes from better experiments and how much from better designs".
- The "at least as much in conversion … as in acquisition" sentence is replaced by "the split does not apportion it
  either", with the numbers above. The contribution list says the division "is not resolved at this sample size".

## Issue 5. Session-cluster intervals — fixed

- The session CI column of Table 4 is removed. It is replaced by the Holm-adjusted p of the second test (issue 6).
- §3 now says that a session-cluster interval is not reported: with two sessions per B tier cell, the session
  bootstrap takes only three distinct values per tier, so session-level uncertainty cannot be estimated from these
  data.
- §4 and the Limitations item "Units of inference" now say the same thing. The round-1 sentences "of similar or
  smaller width" and "are wide" are gone.
- The session intervals are still computed in `p2b_revision.json` (`ci_session`) for provenance.

## Issue 6 and Holm scope. P(≤21), test size, second test — fixed

- §2.4 no longer quotes 0.006. It reports:
  - the **rank**: the recorded run is the lowest of 6 runs, with probability 1/6 under exchangeability;
  - the **smoothed** Poisson-binomial value with (k+½)/(n+1) frequencies: **0.052**;
  - why the raw plug-in value is much smaller: on two plant–budget pairs the recorded run failed where all five
    further runs succeeded;
  - "a low draw … not an extreme one";
  - that the per-plant mixed / always / never counts from six runs are "descriptive only".
- **Sign-flip test size**, now computed by `p2b_revision.py:signflip_size` (2000 null replicates; model and 6
  reference outcomes Bernoulli with the raw or smoothed per-stratum frequencies): **0.038–0.043 at nominal 0.05**
  and 0.009 at 0.01. The test is slightly conservative. §3 states this. The Limitations item now says that
  reference sampling error does enter the test through D_t, but not the bootstrap intervals.
- **Second test**: within-stratum exchangeability (`exch_test`, 200k Monte Carlo draws) is reported in §3, §4 and in
  the new Table 4 column.

  | model (B) | raw p | Holm over 5 models | Holm over all 10 tests |
  |---|---|---|---|
  | opus-5-6 | 0.0010 | 0.0029 | 0.0058 |
  | sonnet-5-6 | 0.020 | 0.039 | 0.098 |
  | opus-5-5 | 0.021 | 0.039 | 0.098 |

  The sign-flip test with Holm over 10 gives 0.0094 / 0.13 / 0.17. This reproduces the referee's values up to
  Monte Carlo error. §4 states that opus-5-6 B stays below 0.01 under both tests and both Holm families, and the
  other two lie between 0.098 and 0.17.
- **Holm scope note** (§3): the Holm family is the five models within a condition; it does not extend over the
  three references (seed mean, ref\*, decision-aware); the comparator was chosen after the campaign; the two tests
  are reported side by side, not combined.

## Minor

1. `p2x` basenames in the anonymous build: `analyze_p2x.py` and `p2x_ref_runs.jsonl` now go through the macros
   `\anafile` and `\refrunsfile` (anonymous: `campaign/analyze_campaign.py`, `campaign/revealed/p2b/ref_runs.jsonl`).
   The anonymized archive must use the same names. The `main_submission.pdf` text contains no `p2x`, name, GitHub
   URL or harness name (checked with pdftotext).
2. The abstract now reads "than the information-greedy reference averaged over its six runs". It no longer compares
   against the recorded run, because acquisition is now measured against all six runs.
3. The Table 3 caption says "4 games per tier cell and 8 per row". The Method text says "exactly four per tier cell".
4. Fig. 5: c01 is no longer special (4 of 80 games). The dashed line in the right panel is now the 6-run p̄_ref.
5. The particle count is consistent across Method, Limitations and this response: 2 × 256 per game.

## Changed files

- `exp/p2x/control_crossfit.py` (`CF_OUT`, `stratified_keys`), `exp/p2x/control_crossfit_r2.sh` (new),
  `exp/p2x/p2b_figs.py` (split against all reference runs, `split_recorded`, `CF_FILE`), `exp/p2x/p2b_revision.py`
  (6-run p_ref, smoothed P(≤21) and rank, exchangeability test, size simulation, Holm-10, new macros).
- `exp/p2x/out/analysis/control/{crossfit256.jsonl,crossfit256.log,p2b_numbers.json,p2b_revision.json}`.
- `papers/p2b_control/`: sec_abstract, sec_intro, sec_task, sec_protocol, sec_results, sec_acq, sec_discussion,
  sec_repro, main.tex (anonymous filename macros), tables, figures, rev_numbers.tex, NUMBERS.md, PDFs;
  `papers/P2b_Control.pdf`.
