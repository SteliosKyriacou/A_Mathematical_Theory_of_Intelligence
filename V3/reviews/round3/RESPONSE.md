# Paper T, round 3: response to the verification report

We thank the referee for the verification. The recommendation was "accept with minor (editorial) revisions"; items
A1–A5 are addressed below. No Lean file changed, so the Lean development was not rebuilt. Page counts are
unchanged: main 53 pp (named) and 52 pp (anonymous); supplement 32 pp (both builds).

## Round 3

**A1. Earlier-manuscript and provenance residue in the anonymized archive.** `scripts/make_anon_archive.py` was rewritten.
- *Extracts instead of foreign provenance files.* `aux/bounds/NUMBERS.md` and `aux/compute/NUMBERS.md` are no
  longer copies of other manuscripts' provenance files. The archive script generates them as extracts that hold only
  the rows the top-level `NUMBERS.md` cites, each keeping its original row number, under a new neutral header. The
  old headers are gone, and so are the "companion", "combined manuscript", referee-log and session-log lines and the
  stale 132-theorem / ten-file counts. Supplement section numbers in the kept rows are mapped to this submission's
  supplement.
- *Labels.* P1N/P4N are renamed BN/CN in the top-level `NUMBERS.md`, in the repository as well.
- *Files.*
  - `aux/compute/` now holds only the four scripts the paper cites (`sim_priced`, `noisy_irreducible`,
    `circuit_budget`, `parity_memory`) and their outputs. `paper_assets.py` (with the model-name captions),
    `paper_numbers.json`, `diagnostic_power.py`, `battleship_compute.py`, `fig_circuit.py` and the rest are no longer
    packed.
  - `p4lib.py` is packed as `aux/bounds/rates/ratelib.py`, with its imports rewritten.
  - Prose references to the earlier manuscripts in `aux/alpha_family.md`, `aux/interpretation.md`, the Lean comments
    and the rates README and docstrings are rewritten to "the paper". Also removed: revision-history notes ("round-1
    revision", "(was §N)", "round-4 P3 design"), the `ROADMAP.md` pointer, and `exp/...` data paths (now `data/`,
    with the data set declared not redistributed).
- *Safeguards.*
  - Prose rules are never applied to `.py`/`.json`, where `P1` and `P4` are also code identifiers.
  - A token-level check asserts that scrubbing changes no identifier, operator or number of any packed script, and
    that every script still compiles.
- *Forbidden strings.* The build now fails on any hit of an extended forbidden list:
  - author names, affiliation, email domain and home or repository paths; `github`; the repository names
    (`mti-v3`, `A_Mathematical_Theory…`, lower-case `mti`);
  - model and tool names (claude, opus, sonnet, haiku, anthropic, openai, gpt-N, gemini, hermes);
  - "Price of Computation", "companion", "referee", `secrets/`, "predecessor", "combined manuscript", "first draft",
    "reviewer", "round-N", `exp/`, `pN_theory`/`pN_compute`, `pNlib`;
  - manuscript labels `\bP[0-9]+N?\b` outside code identifiers in `.py`/`.json`;
  - commit hashes in Markdown files (they are searchable in the public repository). The stale Formalization rows of
    `NUMBERS.md` (57/176 counts, commit f97f8c1) were corrected to 59 entries / 181 audited theorems (173 + 8).
- *Verification.* The final archive (96 files) passes the build's forbidden-string check. The referee's grep on an
  unzipped copy (`\bP[1-4]\b`, "Price of Computation", companion, claude, referee) finds only code identifiers
  and channel notation (`P1 = np.array…`, `KL(P0, P1)`, `D(P0||P1)`, the JSON key `"P1"` of a random product instance).

**A2. Path rewriting.**
- The self-containment paragraph of `NUMBERS.md` is marked repository-only. In the archive it is replaced by a short
  note on the archive layout, so the tautology is gone.
- The `value_bits.py`, `alpha_family.py` and rates pointers now use full repository paths, which the archive script
  maps to `aux/bounds/…`.
- Relative `scripts/…` paths inside the extracted rows are mapped to `aux/bounds/` or `aux/compute/`.
- The smoke test now asserts that every BN/CN citation resolves to a row of the extract and that every packed path
  named in the three NUMBERS files exists in the archive. This check caught the `scripts/value_bits.py` pointer of
  the old row 82.

**A3. Reproducibility check in the archive.**
- `scripts/check_outputs.py` is now packed. It is the archive-layout version, kept in the repository as
  `V3/paper_T/scripts/check_outputs_archive.py`. It re-runs the six numerical scripts in a scratch copy and
  byte-compares each JSON output with `scripts/out/`. It then re-renders the tables and derived-number macros from
  the packed outputs and compares them with `scripts/tables/`, which holds the submitted `tab_coverage`, `tab_minibs`,
  `tab_eng` and `derived_numbers`.
- `make_tables.py` reads only the packed outputs when it runs inside the archive.
- The anonymous statement now names `scripts/check_outputs.py` ("included in the archive"), and the README documents
  it.
- Tested in an unzipped copy of the final archive in scratch: see "Verification" below.

**A4. Lean scope wording.**
- §5.2 now reads "Lean checks (a)–(c) (uncontaminated form, multiplicative (c)), with the inequalities proved, not
  assumed".
- The §15 list of substantive theorems says the knowledge-conversion theorem is checked in its parts (a)–(c)
  (uncontaminated form, multiplicative (c)).
- Both now match Table S1.

**A5. Precision fixes.**
- (i) Theorem 5.2(g) now assumes s_q(z), s_ρ(z) > 0, so that the per-z logarithms are finite; then s*_Z(z) > 0 as
  well. The averaged and tail statements use log 0 = −∞ for the remaining training sets.
- (ii) §11.4 now says "for Γ, and for L_dec of the trusting agent". It adds that the conservative agent's L_dec is
  exactly 0, so its intervals are degenerate (width 0, coverage 1).
- (iii) §11.4 now notes that the conservative agent's BCa coverage of 0.933 at n_s = 100 is about three Monte-Carlo
  standard errors below 0.95. The recommendation reads "BCa with n_s ≥ 100 (n_s ≥ 400 for coverage within 0.02 of
  nominal), or a one-sided upper bound".

**Not changed.** `\repohash` stays 615268a. The Lean development and every numerical script are unchanged since that
commit. Round 3 touches only the archive builder, a new archive-layout check script, an archive-only branch of
`make_tables.py`, NUMBERS.md and four sentences of the text.

**Verification.**
- `./build.sh`: all four PDFs built, no undefined references or citations.
- `pdftotext` of main_anon and supplement_anon: the only hits for paths, names or "claude" are the third-party
  bibliography URLs and Claude Shannon/Berrou.
- `make_anon_archive.py`: forbidden-string check, code-integrity check and smoke test passed.
- Archive `scripts/check_outputs.py`, full run in an unzipped copy of the final archive in scratch (nice 19, about
  8 minutes): all six JSON outputs SAME, all four rendered tables SAME, "reproducibility check passed". A negative
  control (one packed table altered) failed as it should, with exit 1. The scratch copy was deleted.


Update: `\repohash` bumped to e0961b2 (the commit containing the final make_tables.py), so the named build points at a byte-exact commit.
