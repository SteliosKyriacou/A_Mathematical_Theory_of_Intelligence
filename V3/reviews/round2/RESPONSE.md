# Paper T, round 2: response to the combined referee report

We thank the referee for a careful re-run of everything. Every point is addressed below. All scripts were re-run,
the Lean project rebuilt and the axiom audit regenerated; `./build.sh --check` now re-runs every numerical script
in a scratch copy and fails if a committed output, table or quoted derived number differs.

Page counts after the revision: main 53 pp (named), 52 pp (anonymous); supplement 32 pp (both builds).
The additions are Theorem 5.2(g) with its discussion paragraph, the measurement-text rewrite and Remark 9.4.

## MAJOR

**M1. Knowledge conversion for a single training run.** Added Theorem 5.2(g), *One trained agent*, with proof
and a discussion paragraph after the theorem. What we changed:
- For a fixed training set z (π_z the Bayes posterior-predictive prior after z), define s*_Z(z), s_q(z), s_ρ(z),
  κ(z), K*(z), L_int(z), L_dec(z). The paper now states what holds for one trained agent: the identity
  κ(z) = κ*_μ + K*(z) − L_int(z) − L_dec(z); L_int(z) ≥ 0 and L_know(z) ≥ 0; L_int(z) ≤ d_H(π_z,ρ_z) and
  L_dec(z) ≥ −d_H(π_z,ρ_z).
- The ceiling is now stated as a statement about the training process. K*(z) can be negative or exceed R(P_Z).
  It holds only on average: Σ_z P_Z(z) 2^{K*(z)} = 2^{K*_Z} ≤ 2^{R(P_Z)} and Σ_z P_Z(z) 2^{κ(z)} = 2^{κ̄}. Hence
  E K*(z) ≤ K*_Z ≤ R(P_Z). Two tail bounds are added (Markov): P_Z(K*(z) ≥ R + t) ≤ 2^{−t} and
  P_Z(κ(z) ≥ κ_innate + R + t) ≤ 2^{−t}. These are the single-agent analogue of Theorem 5.1(f).
- Identification. Thm 11.1(c), the Introduction ("What you know") and the Limitations paragraph of §16 now say:
  - κ̄ is an average over training runs. Estimating it from knowledge probes needs many independently trained
    agents, each trained on data from a generator drawn from μ, or a model of π_z for the agent's actual data.
  - The per-z terms themselves need the model of training.
  - A knowledge probe of one trained agent on its actual task distribution measures that agent's single-task κ
    (§2 with π = π_φ).
- Tested numerically (`knowledge_conversion.py`, new test `knowledge_conversion_single_training_set`). We used
  6,000 random meta-worlds, half contaminated, with 14,959 training sets:
  - the per-z identity and bounds hold to 1e−15;
  - K*(z) ranges from −1.18 bits to R(P_Z) + 0.49 bits; 0.19% of training sets exceed R and 46% are negative;
  - the averaged identities, Jensen and both tail bounds hold on every instance.
  The referee's figures (+0.90, −1.23 bits) come from a different instance generator and agree in sign and
  order of magnitude. The numbers in the text are generated from the JSON as macros (`derived_numbers.tex`).
- Lean: the finite tail bound is formalized as `Decomp.knowledge_single_run_tail`. Training sets with
  s*(z) ≥ c·Λ(P_Z)·s₀(π_μ) have probability at most 1/c, derived from `bayesValue_le_revelation_mul`, not
  assumed. It is added to Axioms.lean (181 audited theorems), to Table S1 and to lean/REPORT.md. The per-z identity
  and Hilbert bounds are instances of the existing one-history lemmas and are not separately formalized.

**M2. Stale measurement output; coverage table; BCa claim.**
- `measurement.py` now draws every test from its own named random stream, seeded (12, crc32(test name)). Each
  coverage cell also has its own stream, (12, crc32("coverage/<agent>/n<n>")). Adding, removing or reordering a
  test cannot shift any other output. `knowledge_conversion.py` got the same treatment.
- The coverage table was recomputed with **2,000 replications and 1,000 bootstrap draws** (previously 300/400).
  The bootstrap and jackknife are vectorized and the cells run in parallel with bit-identical results. The JSON
  reports the Monte-Carlo SE of every coverage; the caption states the maximum, 0.009. The table and caption are
  rendered from the JSON.
- The text claim is corrected (§11.4):
  - Γ and L_dec: all three methods cover at 0.93–0.96 from n_s = 50.
  - Near-zero L_int: delta and percentile under-cover at n_s ≤ 100 (0.82–0.91). BCa under-covers at n_s = 50
    (0.80, 0.91) and is near nominal from n_s ≈ 100 (0.93–0.95). At n_s = 400 every method is within 0.02.
  - The recommendation is now "BCa with n_s ≥ 100, or a one-sided upper bound" (was n_s ≥ 400).
  - Clopper–Pearson is "four to seven times wider" (was five to seven, in the old stream).
- The other numbers from `measurement.json` were re-read and updated: luck SD 0.046 → 0.040, posterior SD 0.0122,
  change < 3%, fixed-set z = −0.9. Updated in §11, NUMBERS.md and THEOREMS.md. The variance ratios (0.051, 0.116)
  and fixed-set biases are unchanged.
- `build.sh --check` (`scripts/check_outputs.py`) copies all six numerical scripts to a scratch directory, re-runs
  them, compares every JSON byte for byte with the committed one, re-renders the tables and derived numbers, and
  fails on any difference. It passed on the submitted tree. `core_checks.py` and `anatomy_compute.py` still use
  one seeded stream each; the check guards them against the same failure mode.

**M3. Definition of s.**
- Def. 2.5 now defines s = E S(θ,a) under the joint law of world, transcript, private coins and any outside input,
  as in eq. (1); s_ρ likewise at K = 0. The equalities s = Σ_h m(h) Σ_a Q(a|h) v_h(a) and
  s_ρ = Σ_a Q(a) Σ_θ π(θ) S(θ,a) are stated for closed agents only.
- The sentence after the definition now separates what holds for every agent (s_∅ ≤ s₀ ≤ s*_K, s_q ≤ s*_τ ≤ s*_K,
  since s*_τ and s_q are computed from the transcript) from what holds for closed agents (s ≤ s*_τ, s_ρ ≤ s₀).
- Dependent statements checked, with closedness added where the step s = Σ m Q v is used:
  - Thm 7.1(i): "for closed agents, L_dec ≥ −max_h d_H".
  - §8 opening sentence.
  - Prop 3.3(i): belief-consistent ⇒ L_dec = 0; the proof now shows the closedness step.
  - Prop 3.3(iv): the per-history characterization.
  - The population form in S4.
  - Already conditioned on closedness: Prop 3.3(iii), Thm 3.2's signs, Thm 3.4, Thm 3.5, Thm 5.2, Thms 11.1–11.3.
  - The "Open agents" paragraph now explains that the outside input enters s and s_ρ but not s*_τ, s_q or v_h.
    The contamination example (0.299 > 0.292) is therefore consistent with the definition.

## MINOR

1. **Innate example.** The text now says "action 2" in both the statement and the proof of Thm 5.1(b).
2. **"20%" wording.** The text now says "plays a uniformly random design with probability 0.2 (the intended one
   included)" in §3.2, §5.2, §8 and §12, and in the Table 3 row labels ("random design w.p. 0.2"). The numbers
   are those of `noisy_policy` and are unchanged.
3. **Thm 5.2(e).** Now: the zero-budget losses of the mixed agent that draws z and then acts on ρ_z. Its
   *successes* are averaged over z, not the per-z losses (in general L^Z_int ≠ Σ_z P(z) L^0_int(ρ_z)). The proof
   was adjusted to match.
4. **Thm 9.3.**
   - Prices are now defined for "any choice of" maximizers τ_a, b_i. The text states that Δ_acq and Δ_comp do not
     depend on the choice, while Δ_int, C_dec and Δ_dec can. Every statement holds for each choice, with the
     upstream choice fixed when a downstream budget varies.
   - Old part (e) is now Remark 9.4 and is stated precisely. Enlarging the representation class at equal cost
     can only lower Δ_int. Δ_dec need not rise by the same amount, so there is no conservation law. The example
     shows the price moving. Old (f) is now (e).
5. **§13.**
   - (a) The closed-forms paragraph now reads "partly achieved". R is an explicit single-letter formula. V(Λ) and
     D*(k) are single-letter programs comparable to capacity, which is a convex program with closed forms only
     for special (e.g. symmetric) channels. What is missing is closed forms for fixed goals.
   - (b) "with an encoder feedback changes nothing" is replaced by "feedback does not increase the capacity of a
     memoryless channel (though it improves error exponents and simplifies coding schemes)".
6. **Commit hash.** `\repohash` now points to 615268a, the commit of this revision that contains all numerical
   scripts, outputs, Lean files and sources. The follow-up commit sets the hash, rebuilds the PDFs and adds the
   archive and this response. It also gives `check_outputs.py` two convenience options, a `NICE` level and a
   restriction to named scripts; neither changes what the check compares. The earlier claim "scripts, Lean and outputs unchanged since" was inaccurate (round 1 revised
   `lean_coverage.py` and `make_tables.py` after 5ff418b); we withdraw it.
7. **Self-containment and anonymity.**
   - The anonymized archive now exists: `V3/paper_T/anon_archive/paper_T_supplementary_anon.zip` with
     `MANIFEST.txt` (sha256 per member). It is built by `scripts/make_anon_archive.py` from git-tracked files only
     and is not uploaded anywhere. Contents:
     - `NUMBERS.md`, `scripts/` (with outputs), `aux/bounds/`, `aux/compute/`, `aux/interp/` and `lean/`;
     - the files behind the P1N/P4N rows, packed as `aux/bounds/NUMBERS.md` and `aux/compute/NUMBERS.md` together
       with the scripts and outputs they cite.
   - How it is built and checked:
     - every repository path is rewritten to the layout printed in the anonymous PDFs;
     - names, affiliation and URLs are scrubbed;
     - the script refuses to write the zip if any identifying string survives;
     - a smoke test re-renders the tables inside the unpacked archive and compares them with the committed ones.
   - NUMBERS.md has a self-containment note with the path map. The anonymous path macros now match the archive
     layout (`aux/…`, `lean/MTI/…`, `lean/axioms_output.txt`).
   - Phrases pointing at uncited predecessors were removed from both builds:
     - "172 for this paper and its predecessors" → "173 for the theory";
     - "from earlier work" deleted;
     - "scripts reused from earlier stages of this development" → "auxiliary scripts";
     - the same wording was fixed in S2 and S7.
     - A grep of main_anon/supplement_anon for `papers/`, `V3/`, `repos`, names, "predecessor", "earlier
       stage/work" and "reused" finds only third-party URLs in the bibliography.
8. **Lean warnings.** The round-1 response said the build was "warning-free for MTI files". That was wrong and we
   withdraw it. The rebuild prints 110 linter warnings (style lints such as the short copyright header in Decomp
   and Interp, and older warnings in Coding, Guessing, Budget, Extensions and others). There are no errors, no
   `sorry`/`admit`/`native_decide` and no new axioms. The new declaration adds no warning (its one over-long line
   was wrapped). The paper makes no warning-free claim.
9. **Table S1 scope.** The knowledge-conversion row now reads "(a), (b), multiplicative (c), uncontaminated form;
   tail bound of (g); (d)–(f) and the rest of (g) paper", and lists `Decomp.knowledge_single_run_tail`.

## Verification (this revision)

- `lake build`: Build completed successfully (18513 jobs), exit 0. `lake env lean Axioms.lean` matches the
  committed `lean/axioms_output.txt`: 181 lines; the new line for `knowledge_single_run_tail` uses the three
  standard axioms. No `sorry`, `admit` or `native_decide`.
- `lean_coverage.py`: 59 entries, 42 with a Lean part, no unknown labels or names.
- `knowledge_conversion.py` 4/4 PASS; `measurement.py` 8/8 PASS; the reproducibility check passed: all six JSON
  outputs were byte-identical on re-run and the tables and derived numbers were identical. It was run in two
  passes because of host load: `core_checks`/`dual_role`, then the other four.
- `make_anon_archive.py`: 103 files; no identifying strings; smoke test passed.
- Four PDFs rebuilt; no undefined citations or references in the logs.
