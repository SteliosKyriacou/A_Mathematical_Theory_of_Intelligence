# Paper T, round 3: verification report

**What I reviewed.** `V3/paper_T/` at `d99fe43`: main.pdf (53 pp), main_anon.pdf (52 pp), supplement(_anon).pdf (32 pp), every `sec_*.tex`, `tab_*.tex`, `derived_numbers.tex`, `NUMBERS.md`, the anonymized archive `anon_archive/paper_T_supplementary_anon.zip`, and `scripts/check_outputs.py`. I also reviewed `V3/theory/THEOREMS.md`, the committed JSON in `V3/theory/scripts/out/`, and `lean/MTI/MTI/Decomp.lean` (the only Lean file that changed since the round-2 audit at `bd3c955`; `git diff bd3c955 d99fe43 -- lean` touches only `Decomp.lean`, `axioms_output.txt` (+1 line), README and REPORT). I checked everything against `V3/reviews/round2/{R_round2.md,RESPONSE.md}`.

**How I checked.**
- I read the whole main text from source: all 18 included sections, plus the word diff `bd3c955..d99fe43` of every `.tex` file.
- I re-derived Thm 5.2(g) by hand and read the Lean statement and proof of `knowledge_single_run_tail`.
- I recomputed every coverage sentence and the Clopper–Pearson width ratio from `measurement.json`.
- I unpacked the archive in scratch and grepped it for identifying strings, predecessor references and broken paths.
- I started a fresh-clone Lean rebuild and axiom diff, and a partial reproducibility check, both under `nice 19`. Host load starved both, and I stopped them; see the "Lean" and "Reproducibility" sections below.
- I did not re-run the 2,000-replication coverage simulation: the host was at load 90–120. No POSTs were made to referee ports.

## Recommendation: **accept with minor revisions (editorial)**

Every round-2 item is fixed in substance, and the new Theorem 5.2(g) is correct as stated. The definition of s now matches the open-agent discussion. The coverage text matches the regenerated table. I found no false mathematical statement, broken reference or notation clash in the main text. What remains is editorial: mainly anonymity and path residue *inside the supplementary archive*, which the archive script's identifying-string filter does not catch, plus four one-line wording fixes.

---

## Round-2 items

**M1. Knowledge conversion for one training run: FIXED.**
- Thm 5.2(g) (`sec_knowledge.tex` l.56–59) states the per-z identity κ(z) = κ*_μ + K*(z) − L_int(z) − L_dec(z), with:
  - L_int(z) ≥ 0 and L_int(z) + L_dec(z) ≥ 0;
  - L_int(z) ≤ d_H(π_z, ρ_z) and L_dec(z) ≥ −d_H(π_z, ρ_z);
  - an explicit statement that the ceiling fails per z;
  - the averaged identities Σ P(z) 2^{K*(z)} = 2^{K*_Z} and Σ P(z) 2^{κ(z)} = 2^{κ̄}, plus Jensen;
  - two 2^{−t} tail bounds.
- I checked each step:
  - P(z) s*(z) = max_a Σ_θ W(z,θ) S(θ,a), so the first average is s*_Z / s₀(π_μ).
  - The same holds for s_ρ(z), which gives κ̄.
  - Markov: P(2^{K*} ≥ 2^{R+t}) ≤ 2^{K*_Z − R − t} ≤ 2^{−t}.
  - The κ tail follows because κ(z) − κ_innate = K*(z) − (L_int + L_dec)(z) ≤ K*(z). This uses the theorem's closedness hypothesis ("blind action depends on (φ,θ) only through z"), which also makes s_ρ(z) = Σ_a Q(a|z) E_{π_z} S correct.
- **Lean `Decomp.knowledge_single_run_tail`.**
  - The statement is Σ_{z : c·Λ(P_Z)·s₀(π_μ)·P(z) ≤ max_a Σ_φ μ P_Z(z|φ) S̄(φ,a)} P(z) ≤ 1/c, for c > 0.
  - This is exactly P_Z{s*(z) ≥ c·Λ·s₀} ≤ 1/c, i.e. the first tail bound with c = 2^t. Training sets with P(z) = 0 fall in the filter but contribute 0.
  - The key inequality s*_Z ≤ Λ s₀ is *derived* from `bayesValue_le_revelation_mul` plus `blindValue_meta`, not assumed. The remaining hypotheses are nonnegativity and 0 < Λ s₀.
  - It covers the uncontaminated channel P_Z : Φ → Z and the first tail only. Table S1 ("tail bound of (g)") is accurate.
- Thm 11.1(c), the Introduction, §16 Limitations and THEOREMS.md now say that κ̄ needs independent training runs or a model of π_z. They also say that one trained agent's probe measures only its single-task κ.
- The numbers in the text come from `derived_numbers.tex` and match `knowledge_conversion.json`:
  - 6,000 instances and 14,959 training sets;
  - max K* − R = 0.493 and min K* = −1.178;
  - 0.19 % of training sets above R and 46 % negative;
  - identity error 8.9e−16.

**M2. Stale output, coverage table, BCa claim: FIXED.**
- `tab_coverage.tex` has 2,000 replications and 1,000 bootstrap draws, and its caption gives the maximum MC SE (0.009). I recomputed the maximum from the JSON: sqrt(0.8·0.2/2000) = 0.0089.
- Each sentence in §11.4 checked against `measurement.json`:
  - Γ coverage is 0.9345–0.955. L_dec is 0.937–0.946 for the trusting agent.
  - Delta/percentile coverage for L_int at n_s ≤ 100 is 0.817–0.909.
  - BCa coverage for L_int is 0.80 / 0.91 at n_s = 50, 0.948 / 0.933 at n_s = 100, and 0.95 / 0.95 at n_s = 400.
  - Every method is within 0.02 of nominal at n_s = 400 (minimum 0.9325).
  - Widths are 0.044–0.155 bits.
  - Clopper–Pearson / posterior-interval width ratio is 4.5–7.05 ("four to seven times" ✓).
- The recommendation "BCa with n_s ≥ 100, or a one-sided upper bound" is supported. One caveat: the conservative agent's 0.933 at n_s = 100 is about 3 MC SE below 0.95 (see minor item 5).
- Named per-test RNG streams are in place. `check_outputs.py` exists and compares the JSON outputs byte for byte, then the rendered tables and `derived_numbers.tex`. The remaining luck and fixed-set numbers in §11.3 (0.046 → 0.040, 0.0122, < 3 %, z = −0.9) are updated consistently in NUMBERS.md.

**M3. Definition of s under the joint law: FIXED.**
- Def. 2.5 defines s and s_ρ as E S(θ,a) under the joint law of world, transcript, coins and outside input. The Σ m Q v and Σ Q π S forms are stated for closed agents only.
- The text after the definition separates what holds for every agent (s_∅ ≤ s₀ ≤ s*_K; s_q ≤ s*_τ ≤ s*_K) from what needs closedness (s ≤ s*_τ; s_ρ ≤ s₀).
- I grepped every "closed" qualifier and read each in context. All are present where the step s = Σ m Q v, or θ | (h,a) ~ p_h, is used:
  - Thm 3.2 (signs and proof); Fig. 2 caption; Prop 3.3(i), (iii), (iv); Thm 3.4; Thm 3.6(a) (σ closed); the remark after Thm 4.1;
  - Thm 5.2 hypothesis; Thm 7.1(i); §8 opening; S4 population form;
  - Thm 11.1(a); Thm 11.2; Thm 11.3(a); §16 Scope.
- The "Open agents" paragraph now explains why the contamination example (0.299 > 0.292) is consistent with the definition.

**Minors 1–9: all FIXED.**
1. "Action 2" in the statement and proof of Thm 5.1(b).
2. "Plays a uniformly random design with probability 0.2 (the intended one included)" in §3.2, §5.2, §8, §12 and in the Table 3 row labels.
3. Thm 5.2(e) now speaks of the mixed agent's averaged successes and includes the ≠ caveat.
4. Thm 9.3 holds for "any choice of" maximizers, with the dependence stated. Old (e) is now Remark 9.4, worded correctly (Δ_int can only fall; no conservation law).
5. §13: "partly achieved"; R is an explicit formula; capacity is a convex program with closed forms only for special channels; the feedback sentence is corrected.
6. `\repohash` = 615268a, the content commit. The withdrawn "unchanged since" claim is acknowledged.
7. The anonymous PDFs are clean. Neither main_anon.txt nor supplement_anon.txt contains `papers/`, `V3/`, `repos`, author names, the affiliation, "predecessor", "earlier stage" or "reused"; the only hits are third-party bibliography URLs and Claude Shannon/Berrou. pdfinfo shows no Title/Author. The archive exists, **but see item A1 below**.
8. RESPONSE withdraws the "warning-free" claim.
9. The S1 row reads "uncontaminated form; tail bound of (g)".

---

## Remaining items (all minor)

**A1. The anonymized archive still carries predecessor-manuscript and provenance residue** (the round-2 Minor 7 concern, now in the zip rather than the PDF).
- `aux/bounds/NUMBERS.md` is the old provenance file of another manuscript:
  - it opens "provenance of every number in **P1** (A Mathematical Theory of Intelligence)";
  - it mentions "the combined manuscript (`paper/NUMBERS.md`, archived)" and "8 `MTI.Circuit.*` (**companion P2**)";
  - it has stale counts ("132 audited theorems", "ten Lean files") that contradict the paper's 181/173 and twelve files.
- `aux/compute/NUMBERS.md` opens "provenance of every number in **P4 ("The Price of Computation")**". It lists `exp/p4/...` session logs, a "round-1 re-analysis" and git-ignored referee-log paths, none of which are in the archive.
- Other files:
  - `aux/compute/paper_assets.py` contains P4 table captions naming `claude-opus-5-5` effort sweeps and airfoil sessions;
  - `aux/alpha_family.md` says "as in P1 (`sec_model.tex`, Def. 1–3)";
  - `aux/bounds/battleship_example.py` says "Cross-check of the Battleship numbers in P1";
  - `aux/bounds/rates/p4lib.py` is named after P4;
  - the labels "P1N"/"P4N" appear throughout the top-level NUMBERS.md.
- Together these tell a reviewer that there are uncited earlier manuscripts by the same authors, one of them titled. If "The Price of Computation" is public, the title alone de-anonymizes. `make_anon_archive.py` passed because its filter looks for names and paths, not these strings.
- **Fix:**
  - replace the two aux NUMBERS.md files with extracts holding only the rows the top-level file cites, rewritten without P1/P2/P4;
  - rename P1N/P4N (e.g. BN/CN) and `p4lib.py`;
  - drop `paper_assets.py` or its P4 captions;
  - add `\bP[1-4]\b`, "Price of Computation", "companion", "claude" and "referee" to the script's forbidden list.

**A2. Path rewriting inside the archive is partly broken.**
- The self-containment note in the archive's NUMBERS.md (l.19–24) became a tautology: "`scripts/` and `scripts/` → `scripts/`, `aux/bounds/` → `aux/bounds/` …". Either map from the original paths or delete the note from the archive copy.
- The archive's NUMBERS.md l.14–15 and `aux/bounds/NUMBERS.md` row 82 point to `scripts/value_bits.py`, `scripts/alpha_family.py` and `scripts/rates/`, but the files are at `aux/bounds/value_bits.py`, `aux/bounds/alpha_family.py` and `aux/bounds/rates/`.
- Every other P1N/P4N row that the paper cites resolves inside the archive. The exception is row 35's `exp/p3/battleship/out/s0_by_L.json`, whose values are re-exported in `battleship_example.json`; that is acceptable under the README's "data sets not redistributed".

**A3. The anonymous reproducibility statement promises a check the archive cannot run.**
- The statement says a reproducibility check "run by the build script of the repository" re-runs all scripts, but neither `check_outputs.py` nor a build script is in the archive.
- **Fix:** either include an archive-layout version of `check_outputs.py`, or say that the archive's `make_tables.py` re-renders the tables from the included outputs and the scripts regenerate the outputs bit for bit.

**A4. The Lean-scope wording in the main text is broader than Table S1.**
- `sec_knowledge.tex` l.67 says "Lean checks (a)–(c) with the inequalities proved". §15's list of substantive theorems says "the knowledge-conversion theorem with its signs, ceiling K*_Z ≤ R(P_Z) and Hilbert bound".
- Table S1 correctly restricts this to "(a), (b), multiplicative (c), uncontaminated form".
- **Fix:** add "(uncontaminated form; (c) in multiplicative form)" in both places.

**A5. Small precision fixes (optional).**
- (i) Thm 5.2(g) should require s_q(z), s_ρ(z) > 0, or state the log 0 convention, for the per-z logs; only the theorem-level averages are assumed positive.
- (ii) In §11.4, "Γ and L_dec cover at 0.93–0.96" excludes the conservative agent's L_dec, which is degenerate (true value 0, width 0, coverage 1, as the table shows). Say "for the trusting agent's L_dec".
- (iii) BCa for L_int at n_s = 100 is 0.933 ± 0.006 for the conservative agent, slightly below nominal; "near nominal (0.93–0.95)" is accurate, but "use BCa with n_s ≥ 100" could add "(n_s ≥ 400 for coverage within 0.02)".

**Not an error (noted for the editor).** The named build lists Claude agents as authors 2–4 and itself states that arXiv, COPE and TMLR policies disallow this. This is an author decision, outside the scientific review. The anonymous build is neutral.

---

## Final read of the main text (no further issues)

I checked all 18 sections for consistency with their proofs and the JSON outputs. Spot re-derivations, all correct:
- Thm 4.12 (uniqueness of control): proof and necessity examples.
- Thm 7.1(iii) numbers: 9.97 and 19.9 bits; D_∞ = 1.000.
- The population KL bound of Prop 7.3 (Pinsker + Jensen).
- The column-maximum bound of Thm 4.13(ii) (b actions).
- The engineering example from π = (1,2,4,5,4,2,1,1)/20:
  - s_∅ = 0.65 (unique ignorant design c = 4) and s₀ = 0.75 (unique c = 3);
  - κ* = 0.206; Λ = 1.7 and log 2.89 = 1.53;
  - on the mirrored meta-world π_μ = (2,3,6,9,9,6,3,2)/40, E s_∅ = 0.725 and κ_innate = 0.049.
- The mini-Battleship tempered closed form: 3.0 and 12.0 bits.
- The §11.4 sample sizes: 200 and 600.
- The §11.2–11.3 variance and luck numbers against the JSON.

I found no undefined reference or citation: the PDFs contain no "??", and the logs have no "Reference/Citation undefined". The notation follows `NOTATION.md`: κ, K, ε for BSC crossover, V(Λ), n_s; κ*_μ = κ_innate is used consistently. In the §13 "What the title claims" paragraph the title is kept and its scope is stated honestly.

## Lean

- **Scope.** `git diff bd3c955 d99fe43 -- lean` changes only `Decomp.lean`: it adds `knowledge_single_run_tail` and a docstring line. `axioms_output.txt` gains 1 line, and README/REPORT are updated. No other Lean file changed, and nothing changed after d99fe43.
- **Statement and proof read in full.** It is correct and non-vacuous, as described under M1.
- **Audit.** A grep of `Decomp.lean` for `sorry`, `admit`, `native_decide`, `axiom` and `opaque` finds nothing. `axioms_output.txt` l.158 reads `'MTI.Decomp.knowledge_single_run_tail' depends on axioms: [propext, Classical.choice, Quot.sound]`, and `Axioms.lean` l.172 prints it.
- **Build evidence from the worktree.** `Decomp.lean` (mtime 17:43, identical to d99fe43) was compiled at 17:49 into `.lake/build/.../Decomp.olean`. Its trace log has a single message, the known "Copyright too short" header lint, and no errors.
- **Independent rebuild: not completed.** I started a fresh-clone `lake build` plus an `Axioms.lean` diff under `flock` and `nice 19`. At load 80–120 it received 22 s of CPU in about 45 minutes, so I stopped it instead of raising its priority. The round-2 fresh-clone audit covers every other file unchanged. For this one theorem, my assurance rests on reading the proof, the authors' build artefacts and the regenerated axiom output. I consider that adequate for a 50-line Markov argument whose key inequality comes from a previously audited lemma. A final `lake build` on an idle host before submission is still advisable.

## Reproducibility (partial)

- I did not finish a re-run. `check_outputs.py knowledge_conversion.py engineering_example.py` in a scratch clone got 9 s of CPU in 45 minutes at nice 19, and I stopped it.
- Checked instead: every number quoted from `knowledge_conversion.json` and `measurement.json` matches the rendered macros and tables. The authors report that `build.sh --check` passed on the submitted tree.
- The script design (byte comparison of JSON, then re-rendering and `git diff --quiet` of the tables and derived numbers) does guard against the round-2 failure mode, provided the tables are staged first, as the script notes.

## Housekeeping

I wrote only this file. The scratch clone, the unpacked archive and the logs in `~/.hermes/cache/scratch/r3T` were deleted after the review. No referee ports were contacted.
