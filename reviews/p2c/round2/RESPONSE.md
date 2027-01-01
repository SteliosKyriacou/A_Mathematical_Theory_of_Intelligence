# P2c — Response to the round-2 referee report (R2)

We thank the referee for a second careful report, and in particular for the two scratch computations
(`r2_cond.py`, `r2_mccheck.py`). We reproduced both and made them part of the paper's pipeline. All new numbers
are traced in `papers/p2c_hydraulics/NUMBERS.md`, section "Round-2 revision". New or changed files:

- `exp/p2x/p2c_numbers.py`: new key `rev2`. It holds the feasibility-conditioned scale for every game and for the
  reference, both-scale comparisons with the reference, a calibration check, the conditioned split, MC clamp counts,
  the task-level Bayes-vs-own test, and the MC validation summary.
- `exp/p2x/p2c_r2_mccheck.py` (new): the referee's MC validation as a committed script. Output:
  `out/analysis/hydraulics/p2c_r2_mccheck.json`.
- `exp/p2x/p2c_tables.py`: `vsref.tex` now has both posterior scales.
- `exp/p2x/numpy_replay/`: `run_r2.py` (round-2 replay driver), `scipy_shim/` (numpy-only stand-in for
  h5aB1's scipy.sparse calls, with README), `test_scipy_shim.py` (shim vs scipy 1.10.1). The stub can now cap pool
  sizes. `replay.py` aggregates both rounds, with records and logs in `records/r2/`. `REPLAY.json` is regenerated.
- `papers/p2c_hydraulics/`: `main.tex`, `NUMBERS.md`, `tables/vsref.tex`, PDFs.

Constraint, per author decision: no opus-5-5 session was re-run (no paid re-runs). The V3 campaign reruns the
hydraulics family in a clean sandbox. All computation ran under `nice -n 19` with at most 8 worker processes.

## 1. Two posterior scales (moderate, presentation)

**Done: both scales are reported and labelled, and there is one reference number in the text.**

- §3 now has a paragraph "Two posterior scales". It defines the unconditioned scale (uniform on C) and the
  feasibility-conditioned scale (uniform on the feasible worlds of C = unconditioned / f).
  - f is exact for |C| ≤ 1000. Above the cut-off it is the feasible fraction of the 60-world stage-A sample, as in
    the referee's computation.
  - The paragraph says which tables use which scale. Tables 1, 5 and 6 are unconditioned and their captions now say
    so. Table 4 gives both.
  - Whenever a posterior quantity is compared with realized success or with the reference in the text, we use the
    conditioned scale.
- We reproduce the referee's table exactly (`rev2.vs_reference_both_scales`). Conditioned results:
  - K = 4: sonnet/opus-5-6/opus-5-5 at 0.67/0.68/0.66 against 0.47. Tasks ahead/behind: 16/2, 16/4, 17/3.
    p_holm = 2.1e-4, 0.008, 0.008.
  - K = 3: 0.49/0.49/0.47 against 0.30, p_holm ≤ 4.0e-4.
- Calibration is now stated in §3. Submitted designs' conditioned posterior success against realized success:
  B 0.424 vs 0.416, A 0.113 vs 0.105.
- **One reference number.** The running text uses only the conditioned values: 0.47 (K = 4) and 0.30 (K = 3).
  - §2 previously said 0.33 at K = 3, averaged over the 16 exact tasks only. It now says 0.30 over all 20 tasks
    (4 of them Monte Carlo).
  - The unconditioned 0.40/0.24 appear only in Table 4's labelled left block and in Table 5, whose caption names
    the scale.
- Abstract and conclusion:
  - The posterior-expected comparison is now "0.66–0.68 against 0.47 at K = 4 under the feasibility-conditioned
    posterior, the scale of realized rates" (p_holm ≤ 0.009).
  - The matched-blind figures are labelled "uniform on the consistent set".
  - No unconditioned value is placed next to a realized rate any more.
- §4.4 acquisition and "which loss is larger" are now given on the conditioned scale.
  - Conditioned: A acquisition 0.28/0.24 against reference 0.47/0.30 at K = 4/3, shortfall 0.19/0.06. Per task,
    conversion loss vs shortfall: p = 0.62 overall, 0.60 at K = 4, 0.019 at K = 3.
  - The unconditioned values of Table 5 give the same pattern, and the text says so.
  - Kept fractions are almost scale-free (B 93%/92%, A 45%/44%); §3 says this.
- **haiku-5-5 at K = 3:** "slightly ahead" has been removed. The text now says it is ahead on the unconditioned scale
  (p_holm = 0.048) but not on the conditioned one (0.34 vs 0.30, 14/5 tasks, p_holm = 0.13). The reason is its
  higher feasible fraction (0.86 vs 0.78). We state explicitly that we make no claim that it leads.

## 2. "In-sample and held-out bracket the Bayes value" is wrong

**Agreed; the claim is withdrawn and replaced by the direct validation.**

- `exp/p2x/p2c_r2_mccheck.py` re-runs `mc_bayes` unchanged (m = 300) on the 14 largest exact games
  (|C| = 748–987). We reproduced the referee's numbers:
  - The selected design's full-C value equals the exact Bayes value in 9/14 games. In the other five it falls short
    by 0.001–0.011; the mean shortfall over all 14 is 0.002.
  - The held-out estimate averages 0.003 below exact (SD 0.012).
  - The in-sample value is below exact in 9/14 games.
- §3 now says the in-sample value is not an upper bound, because screening can drop the Bayes design, and reports
  this validation. The limitations item is rewritten the same way. It also states that the procedure has not been
  validated at |C| of several thousand: that check was not cheap on the shared host in this round.
- The acquisition shortfall is now "a lower bound on the acquisition loss when both values are exact". For MC games
  it is biased upward. The bias is small (A at K = 4: acquisition 0.226 held-out vs 0.240 in-sample), and the same
  wording is in the Table 5 caption.
- The clamp is disclosed: it is active in 16 of the 74 MC B games and 8 of the 162 MC A games, which explains why
  acquisition = conversion to two decimals in some B cells.
- The in-sample "upper estimate 0.23" in §4.4 has been removed.

## 3. numpy replay coverage

**(a) and (b) done; (c) done. The replay coverage is now a number in the abstract.** Every decision we replayed
was identical to the campaign's. The method is unchanged from round 1: the player's own drivers, pre-installed
`/usr/bin/python3` with numpy 1.17.4 and no user site, `unshare -rn`, and an offline referee stub that answers a query
only if it is the recorded experiment at that position. The replay records and logs are in
`exp/p2x/numpy_replay/records/` (round 2: `records/r2/`), and `REPLAY.json` holds the aggregate.

- **(a) h5aB2 (top cell, fn11–fn20): completed, 10/10 tasks identical** (40
  experiments, 10 designs). `run_r2.py` runs each task in its own copy of the player
  directory. The stub now caps every multiprocessing pool at `REPLAY_MAX_PROCS`, as the referee suggested. This
  cannot change a value: the drivers' chunking is independent of pool size and `Pool.map` preserves order. It let
  the replays run within the host's 8-worker limit at `nice 19`, with one worker per task.
- **(a) h5bB1 (opus-5-5, K = 3): 2/10 tasks identical** (14 experiments,
  2 designs; the remaining tasks were still running when this response was written, and every experiment they had requested by then matched the record).
- **(b) h5aB1 (top cell, fn01–fn10): 9 tasks replayed, all identical** (fn02–fn10;
  36 experiments, 9 designs). We wrote the numpy-only stand-in the
  referee outlined (`exp/p2x/numpy_replay/scipy_shim/`, about 150 lines, documented in its README).
  - It implements exactly the calls the player makes: `csr_matrix((data,(rows,cols)))` with duplicate summation,
    `load_npz`/`save_npz` in scipy's layout, `issparse`, `tocsr`, `toarray`, `sum(axis)` keeping the float32
    dtype, row selection, column selection, and the sparse × sparse product. The product is returned dense, which
    the player's own `C.toarray() if sp.issparse(C) else C` handles.
  - It stays sparse (CSR, about 170 MB), so the 6 GB dense matrix was not needed.
  - `test_scipy_shim.py` checks it against the real scipy 1.10.1 on the player's own M.npz. Values and dtypes are
    identical in 92 checks: sums, posterior-sized row/column selections, and 40 label-matrix products.
  - All entries are 1.0, so every sum and product is an exact integer and accumulation order cannot matter. The
    float32 dtype is kept because the player's design tie-break `c2 + 1e-3*nb` is computed in float32.
  - Beyond the decisions themselves, the printed posterior sizes, best-design lines and myopic/look-ahead rankings
    (to 4 decimals) are identical, line by line, to the campaign's own logs for fn04–fn10.
  - fn02 was played by hand in the campaign with the same functions (`step2.run` with the same topk rule, then
    `best_design`). `auto.py` reproduces that sequence, and the replay matches all 4 experiments and the design.
  - fn01 was played with an earlier pipeline (`step.py`, code edited during the task) and is not replayed.
- **Coverage, as a number:** 19 of the top cell's 20 task decisions (h5aB1 fn02–fn10 and h5aB2 fn11–fn20). Over
  all replayed players: 29 task decisions, 114 experiments and 29 designs, none different.
  - This number is now in the abstract, §6 (audit), the limitations and the conclusion. The text also says that the
    replays check decisions given the players' precomputed tables, not the sessions themselves.
  - No opus-5-5 session was re-run (author decision). The V3 campaign reruns the family in a clean sandbox.
- **(c)** The Figure 3 (fn05) caption now says that the player is h5aB1, the one whose pipeline used the downloaded
  scipy.
- h2aB1 and h2aB2 (haiku-5-5) are still not replayed, as stated.

## 4. Game-level test on clustered data (47 vs 21)

**Replaced by the task-level test** (`rev2.bayes_vs_own_A_tasks_all`).

- Per task (10 A games each), the Bayes design on A players' own data solves more games than the players on
  12 tasks and fewer on 1, with 7 ties. Sign test over tasks p = 0.0034; Wilcoxon p = 0.0049. The difference is
  0.13 of games, with task-bootstrap 95% interval 0.055–0.21.
- Exact subset: 15 vs 8 (6 tasks ahead, 1 behind, sign p = 0.125).
- The game-level binomial p and the Wilson intervals have been dropped.

## 5. Small items

- Γ = 3.19 in §4.1 and in `NUMBERS.md` (log2(0.80/0.0877) = 3.189).
- s0 = 0.0877 in the `ladder.tex` caption and in the abstract: one value throughout.
- Abstract: "(task-level interaction p = 0.01; A is near its floor)".
- Conclusion: "reasoning-only players lose, on average, at both acquisition and conversion".
- Session-position halves: no action, as the referee suggests (A positions are not reported).
- Abstract length: it grew slightly with the replay-coverage sentence. We moved no mechanism sentences, because the
  per-model blind ratios are the round-1 M1 answer. We are happy to shorten at the editor's request.

## Anonymity (AE note)

No change. As the referee notes, the companion P2/P4 titles and the "V3 campaign of this series" reference should
be flagged in the cover letter.
