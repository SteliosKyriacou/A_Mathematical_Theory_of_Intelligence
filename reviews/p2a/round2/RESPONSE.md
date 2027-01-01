# P2a round 2: response to the referee (R2)

All items are addressed. Both builds are recompiled: `papers/p2a_logic/main.pdf` (26 pp.), `main_submission.pdf`
(21 pp.), and `papers/P2a_Logic.pdf`. New numbers are traced in `NUMBERS.md` ("Round-2 revision"). The new analyses
were run at nice 19 with at most 4 worker threads:
- `scripts/p2a_noisy_checks.py` → `results/p2a_noisy_checks.json`. This ports the referee's `noisy_diag.py` and
  `null_size.py` with the same seeds. It reproduces every number in R2-1 exactly.
- `scripts/p2a_glmm_laplace.py` → `results/p2a_glmm_laplace.json`.
- `exp/p2x/leak_scan_ext.py` → `exp/p2x/out/leak_scan_ext.json`, `LEAK_SCAN_EXT.md`, with the manual review in
  `AUDIT.md` §5b.
- `scripts/p2a_noisy_macros.py` → `nc_numbers.tex`. The text cites these macros, not hand-copied numbers.

**Title.** The author approved "Black-Box Logic Design Under an Information Bound: …". The title was already in
place and is unchanged. The note that it was "pending" has been removed.

## R2-1. Noisy-set excess

§9 has a new paragraph, "Set luck or a misspecified posterior?", with four checks.

**(a) Noise model.** The referee's flip rule and the analysis likelihood are described. The log values are reported:
- ε = 0.1 in every record.
- 763 of 7,683 answers flipped (0.0993).
- 59 of 562 repeats flipped (0.105).
- No duplicate query number.
- Dispersion 1.09 × binomial.

The conclusion follows: misspecification is possible only through the prior table, and the noiseless set, whose
calibration is close, uses the same table. The recomputed posteriors match `ai_per_game.csv` to within 3e-7.

**(b) Set typicality.** This is added as the player-independent, tie-robust diagnostic:
- p2an: mean prior mid-percentile 0.38, with 8 of 20 below 0.21. Normal approximation p = 0.03; KS p = 0.12.
- p2a: mean 0.48.

It is linked to the reference doing better on the set than on the prior (0.793 vs 0.664).

*One correction to R2.* The per-task claim that "the K=16 excess is concentrated on lg01, lg04, lg11, lg17"
does not hold on inspection, under either metric:
- For K=16 success excess, the top tasks include lg06 (rank 1,494) and lg15 (rank 851).
- lg04 carries almost none of the excess (+0.07).

The paper instead says the picture is mixed. At K=16 the 5 truths among the 100 most likely functions carry 5.9
of the 13.3 excess successes. The two largest shortfalls are on low-prior truths, lg14 (rank 1,429) and lg20
(rank 8,339).

**(c) Noise redraw given the truth.** This is added with its caveat (fixed rows ignore adaptivity, so the comparator
is biased downward). The expected counts are 116.0 at K=24 and 78.2 at K=16. So the easiness of the truths
explains about a quarter of the K=16 excess and none of the K=24 excess.

**(d) Dependence-robust nulls.** These are added:

| group | independent games | comonotone within task |
|---|---|---|
| truth-is-MAP K=24 | 0.002 | 0.097 |
| truth-is-MAP K=16 | 1e-4 | 0.043 |
| K=16 A success | 0.016 | 0.074 |

The size of the sign-flip test at 0.05 under both nulls is 0.03–0.11. The text now says the excess is "less
decisive than p = 0.004 suggests".

The last sentence of §9 and the Limitations bullet are replaced with the suggested wording, with one change. R2
proposed "the rest is within chance under worst-case dependence (p = 0.04–0.10)", but 0.043 is below 0.05. The
paper therefore says "the remaining excess has p = 0.04–0.10 under worst-case within-task dependence".

## R2-2. E1t in the abstract

The abstract now adds: "…when the 318 games whose answer was in a shared /tmp file at session start are dropped, B
still wins more discordant pairs for all five models, but none of the A-versus-B tests survives Holm correction."

## R2-3. Leak-scan coverage

I extended the scan and reran it, rather than narrowing the claim. The original `leak_scan.py` output and the
exposure sets are unchanged. The new script `leak_scan_ext.py` covers the following.

**Encodings.** The truth table as 16-hex (either case), as 64-character binary (both row orders), and the
generating circuit as its gate-token sequence in any punctuation or escaping. This is the unused `CIRC` from R2,
now searched, and it also matches a `g1 = OR(x5, x4)` listing.
- The circuits have 758 first appearances in the players' contexts, **none before the player's own submission**.
- No binary encoding appears anywhere in the contexts.
- The 75 early hex appearances remain the only early appearances in any encoding.

**Locations.** Every file whose *ctime* is later than set generation (users cannot set ctime back), up to 50 MB,
in these places:
- all of `~`, which includes the sandbox profile's `home/`, `cache/` and `sandboxes/`;
- `/tmp` at any depth;
- `/var/tmp` and `/dev/shm`;
- every profile's harness session store, whatever its size.

That is 154,802 candidate files. I reviewed by hand the 44 hits outside the earlier scope that existed before the
campaign ended (`AUDIT.md` §5b):
- The answer keys and the live referee logs.
- 37 driver session logs.
- Three harness background-process records (`~/.hermes/profiles/sandbox/logs/process-results/`), each the output
  of its owner's own job. These add no exposed game: every later game on those tasks was already exposed at
  session start.
- The session stores, which contain every subject's tool outputs.

Nothing in `/var/tmp`, `/dev/shm`, deeper `/tmp`, or the sandbox `home/`, `cache/`, `sandboxes/` held an answer.

*New finding:* a pilot's driver log held p2a/lg01's answer from 09:29 PST on 30 Dec, before any P2a session.
Counted as an on-disk exposure, it moves one game (l1aB1/lg01) out of E1 (64 → 63). E1t is unchanged. This is
stated in §13.

**Access patterns.** The scan adds `rg`, `locate`, `du`, `ls /`, recursive `grep` over `/`, `~` or `..`, and
`tree`, plus any mention of the secrets, referee logs, `tasks.json`, the repository, the session store,
`/var/tmp`, `/dev/shm` or the sandbox profile. It found 5 hits, all benign:
- `df -h` run twice;
- one A player running `cd` into the sandbox scratch directory before a curl call, twice;
- the word "tree" in prose.

**Fifth channel.** §6 now lists five shared channels. Channel (v) is the answer keys, the referee logs (with
earlier correct netlists), the driver's session logs, and the harness's session store and process records. §6
states that `chmod` does not separate processes of one user. It also states that the "no access" claim rests on
a path check of the tool calls and surviving code, not on permissions. The §13 "No access" paragraph says the
same.

**Limitations.** The bullet is extended to cover "a read by a program whose path was computed at run time is
visible only if the program's code survived".

**Own-task early appearances.** §13 adds R2's check: for the 47 early appearances on the player's own tasks,
every success came from the player's own posterior MAP design.

## R2-4. Submission hygiene and anonymity

**Revision-history wording.**
- §9 now opens "A natural way to judge the K=10 excess is to count…". The "first version" wording is gone.
- §13 now reads "found in a post-campaign audit", and so does the contributions bullet.
- Appendix B is now "Statistical methods".
- `p2a_revision.py` / `p2a_revision.json` are renamed to `p2a_stats.py` / `p2a_stats.json` (`git mv`). Every
  reference in the paper, `NUMBERS.md` and `AUDIT.md` is updated, and the docstring no longer mentions the review.
- The submission text was grepped for "revision", "first version", "in review", "round", "reviewer": no hits.

**push_event_commitments.json.**
- The anonymous build no longer cites it. A `\commitloc` macro says the commitment was published at a public
  hosting service whose event record timestamps it at 17:19:53 UTC, and that the record is available to the
  editors on request.
- A redacted copy, `exp/p2x/revealed/push_event_commitments_redacted.json`, keeps only the event type and time.
- The new `papers/p2a_logic/ANON_ARCHIVE.md` lists what to exclude or redact when building the anonymous archive.

*New finding for the AC:* the generator's git SHA (in `REVEAL.txt`, `commit.json` and `COMMITMENTS.md`) is also
searchable on the hosting service. The commitment check needs it, so the manifest says to replace it in the
archive and give it to the editors confidentially. It also lists the home-path scrub for `verify_all.sh`,
`VERIFY.log` and `difftest.json`.

**Repository paths.** The paper now routes paths through the same macros as P2b: `\pX` = campaign/, `\pE` =
family/, `\pP` = paper/. The harness name is hidden in the anonymous build (`\harness`). The submission text has
no "exp/p2x", "papers/p2a", "Hermes", "github" or author name (checked by grep), and the PDF has no author
metadata.

## R2-5. Related work

- Kushilevitz–Mansour is moved into its own sentence: "approximate learning with membership queries under the
  uniform distribution, for example of decision trees through their Fourier spectrum".
- The greedy paragraph now notes that those guarantees concern the expected identification *cost*, whereas the
  objective here is the probability of identification within a budget. That objective is not adaptive
  submodular in general, so the guarantees do not transfer to s*_K.

## R2-6. Statistics

- **Mixed model.** `scripts/p2a_glmm_laplace.py` fits the same model by Laplace-approximation ML (the glmer
  default). It is written out directly because R is not installed. Results: function variance 1.37 and session
  0.28, against 1.30 and 0.30 from VB; ICC 0.28 and 0.06. Both fits are reported in §7 and Appendix B, with the
  note that VB tends to understate variance components.
- **Alternative tests.** §9 now says that the one-sample t test and the Wilcoxon signed-rank test agree with the
  sign-flip test (K=16 A: 0.005, 0.005, 0.007).
- **Per-model session clustering.** §7 now cites the per-model GEE with session clusters, Holm-adjusted:
  - haiku-5-5, sonnet-5-6 and opus-5-5: p ≤ 0.003;
  - opus-5-6: p = 0.031;
  - haiku-4-5: p = 0.72.

## Files changed

- `papers/p2a_logic/`: `main.tex`, `nc_numbers.tex` (new), `NUMBERS.md`, `ANON_ARCHIVE.md` (new).
- `papers/p2a_logic/scripts/`: `p2a_stats.py` (renamed), `p2a_noisy_checks.py`, `p2a_glmm_laplace.py` and
  `p2a_noisy_macros.py` (all new).
- `papers/p2a_logic/results/`: `p2a_stats.json` (renamed), `p2a_noisy_checks.json` and `p2a_glmm_laplace.json`
  (new).
- PDFs: `main.pdf`, `main_submission.pdf`, `papers/P2a_Logic.pdf`.
- `exp/p2x/`: `leak_scan_ext.py` (new), `out/leak_scan_ext.json` and `out/LEAK_SCAN_EXT.md` (new),
  `out/AUDIT.md` (§5b, script rename), `revealed/push_event_commitments_redacted.json` (new).
