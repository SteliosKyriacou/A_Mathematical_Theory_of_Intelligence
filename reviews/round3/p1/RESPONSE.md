# Response to the round-3 (final) reports on P1, "A Mathematical Theory of Intelligence"

Reports: `R1_theory.md` (theory, proofs and Section 5) and `R2_lean_editor.md` (Lean fidelity, novelty and attribution, editorial readiness). Both recommended minor revision. We thank both referees. Every must-fix item has been addressed in the text. The optional items are addressed except where noted.

**Build status of this version**
- `main.pdf`: 35 pp.
- `main_submission.pdf`: 35 pp. (39 before this revision.)
- `supplement.pdf`: 4 pp. (Lean map and deviations, synthetic checks).
- All three compile cleanly with `tectonic`: no undefined references or citations. Two overfull boxes of about 6 pt remain in pre-existing displays.
- Build order: `../../tectonic --keep-intermediates main_submission.tex && ../../tectonic supplement.tex && ../../tectonic main.tex`. The supplement resolves its theorem numbers from `main_submission.aux` via `xr`.

**Lean status**
- `lake build` succeeds (18,503 jobs).
- No `sorry`, `admit`, new `axiom` or `native_decide`.
- `lake env lean Axioms.lean` is byte-identical to `lean/axioms_output.txt` (87 lines: 79 for P1, 8 for the circuit checker).
- The three cosmetic warnings in the former `Round2.lean` are fixed.

**Commit:** the content of this version is commit `18b15dd981e5` (recorded in `sec_repro.tex` as `\repohash`); a follow-up commit only inserts this hash and rebuilds the PDFs.

---

## Referee 1 (theory)

### Must-fix

**MF1. Headline corner test was false as worded.** Fixed in all three places:
- abstract;
- contribution 1 (`sec_intro.tex`);
- conclusion (`sec_discussion.tex`).

All now say: "the attainable control equals min(r, log(s_full/s0)), the converse capped by full information, at every budget if and only if it does so at the corner budget r_c = log(s_full/s0)". The theorem discussion in `sec_value.tex` gives the same reading in bits.

**MF2. Attribution in Section 5 and the novelty claims.**
- (a) *Revelation principle.*
  - We now call the reduction the standard revelation-principle step of Bayesian persuasion and information design, citing Kamenica & Gentzkow (2011, AER 101(6):2590–2615) and Bergemann & Morris (2019, JEL 57(1):44–95).
  - We state that "post-processing does not increase Λ" is the data-processing inequality for maximal leakage (Issa, Wagner & Kamath 2020).
  - All three citations were verified on the publisher pages. For Issa et al. we checked the data-processing property in the arXiv full text. We give no lemma number, because we could not confirm the numbering in the journal version.
  - "Revelation principle … new" has been removed from the introduction.
- (b) *Tightness instance.*
  - Ageev & Sviridenko (2004, J. Comb. Optim. 8(3):307–328, §3) is now cited at Theorem 24(iv) ("cannot be improved"), at Prop. 25(b), in "Prior work and what is new" (with the binomial reparametrization identity, which we checked for n < 30), and in the appendix proof. The publisher page and the full text were verified: the integrality gap of the max-coverage LP can be arbitrarily close to 1−(1−1/k)^k.
  - You asked whether Cornuéjols–Fisher–Nemhauser (1977) already show tightness. They do: their abstract states "Examples are given showing that all these bounds can be achieved". The text now says so.
  - "The deterministic–noisy gap is new" now reads "the interpretation of the integrality gap as … a deterministic–noisy gap in experiment design".
- (c) *Corner test.* Theorem 24(iii) is now titled "Corner test (a corollary of concavity)". It states the general form: if V(L′) = L′s₀ for some L′ > 1, then V = Ls₀ on [1, L′]. It also introduces L\* = max{L : V(L) = Ls₀}, computable by the LP, with L\* = L_c iff the converse is attained. The appendix proof covers both.

The "Prior work and what is new" paragraph (`sec_value.tex`) and the "What is and is not new" sentence (`sec_intro.tex`) were rewritten to claim as new only:
- the fixed-goal reading;
- the comparison of menus (and of stochastic ≤k-outcome experiments) with the *randomized* optimum, via the identification of V(k) with the k-location relaxation;
- the corner test, as a corollary;
- the deterministic–noisy interpretation.

The abstract and contribution 1 now say that the result "builds on Wu, Wagner and Suh (2020) and Cornuéjols, Fisher and Nemhauser (1977)".

**MF3. Proof of Prop. 25(c).**
- The old proof is replaced by your general LP bound, which we verified by hand. Value = 0.9 + 0.05(p₁+p₂) − 0.45(q₁+q₂). Λ − 1 = max(p₁,q₂) + max(p₂,q₁) − min(p₁+q₁, p₂+q₂) ≥ (p₁+p₂−q₁−q₂)/2. Hence value − 0.9 ≤ 0.1(Λ−1), with equality at p₁ = p₂ = t, q = 0.
- We also checked it on 200,000 random (p, q): the largest value of (value − 0.9) − 0.1(Λ−1) was −6e-8.
- The proof begins with the reduction to recommendation channels (Thm 24(i)).

**MF4. Price of computation.**
- (a) The false sentence "In both examples Δ_T/Γ\* → 1" is replaced by an accurate one. In Example 1, Δ_T/Γ\* → 1 with κ → 0. In Example 2, κ = 1 and Δ_T/Γ\* ≥ c under exponential hardness, while one-wayness alone gives only Δ_T = ω(log n).
- In Example 2, "c ∈ (0,1]" now reads "c ∈ (0,1)", and the text explains why c = 1 is impossible: hard-wired preimages give s\*_T > 2^{−n}.
- (b) Example 3 is replaced by your j-hard-core-bit construction. We checked each step:
  - **Baseline.** s₀ = 2^{−n}(½ + 2^{−ℓ−1})^j, since Pr[⟨x,r⟩ = 0] = ½ + 2^{−ℓ−1}. So Γ\* = n + j − O(j·2^{−ℓ}).
  - **Upper bound on s\*_T.** A j-step Goldreich–Levin hybrid holds for non-uniform circuits, since f is efficiently computable and the other instances can be sampled. A predictor with success p is a distinguisher with advantage p − 2^{−j}, and x₁ is independent of the rest. So s\*_T ≤ 2^{−j} + jε(ℓ).
  - **Lower bound on s\*_T.** Copying x₁ and guessing b = 0 gives s\*_T ≥ 2^{−j}.
  - **Limit.** With j = ⌈log ℓ⌉, 2^j·j·ε(ℓ) → 0. So Δ_T = j − o(1), and with n = ⌈j(1−α)/α⌉, Δ_T/Γ\* → α.
- The "examples below assume" sentence now names one-way permutations secure against non-uniform polynomial-size circuits.
- The abstract ("any prescribed fraction of the attainable control") is now literally true in the limit. Contribution 6 says "a fraction … that tends to any prescribed α ∈ (0,1)".

**MF5. Untraced companion number.**
- "40/80 → 73/80" has been removed. `sec_computation.tex` now keeps only a qualitative pointer: a scratchpad "substantially raised" success, and computation was not controlled.
- `NUMBERS.md` now reads "P1 quotes no numbers from the companion papers", which is true again.
- **Correction of the record.** The round-2 response letter (`reviews/round2/p1/RESPONSE.md`) listed "40/80→73/80" among removed *P3* numbers. That was wrong on two counts: the number is from P2 (`papers/p2_engineering/NUMBERS.md`, `exp/eng/out/summary.json`), and it had not been removed. It is removed in this version.
- §9.2 now says the companions are described "without relying on their results for any claim of this paper" (this is also R2 O9).

**MF6. K₄ verification claim.**
- §7 now says that the K₄ instance is machine-checked "for *deterministic* two-outcome experiments (the extension to stochastic ones, by convexity of s\* in P, is on paper)".
- The not-checked list now includes "in (iv) the extension from deterministic to stochastic channels with at most k outputs (the convexity step), the realization of a menu by a deterministic channel".
- Supplement S1, deviation 8, and `lean/REPORT.md` say the same.

**MF7. JMLR title page.** The author has not yet decided on the corresponding-author e-mail address: no `reviews/AUTHOR_DECISIONS.md` exists. So:
- the postal line now reads "Saisho.ai / Palo Alto, CA, USA" in both builds;
- `main.tex` contains a clearly marked, unrendered `% TODO (pending author decision)` comment explaining where to insert `\email{…}` and a street address.

**This is listed as pending below.**

### Optional

1. **Abstract wording.** Now "retain at least a fraction 1−(1−2^{−r})^{2^r} of the optimum, a constant that cannot be improved". The intro was changed in the same way.
2. **"Bracket".** Now "the converse Γ ≤ R is an upper bound on the exact value log(V(2^r)/s₀), which is attainable".
3. **NP-hardness.** Now stated "with k part of the input". We added that for fixed k, D(k) is computable in time O(|A|^k|Θ|), which is why c_k > 1−1/e does not contradict Feige.
4. **Saturation.** Now V(L) = s_full for L ≥ k_full = min{k : D(k) = s_full} ≤ min(|A|,|Θ|). The proof was updated.
5. **Countable O.** One sentence after the definition of V.
6. **Rational inattention.** One contrasting sentence (Sims 2003) in "Prior work and what is new".
7. **Numerical-check paragraph.** Now states:
   - the HiGHS tolerances (1e-10) and the violation threshold (1e-6);
   - both directions of the corner check: deviation present in all 2,120 "not full" cases, and a largest deviation of 8e-9 in the 838 "full" cases;
   - the 15 borderline cases.

   `NUMBERS.md` was updated to match.
8. **Non-uniform circuits.** Done; see MF4.
9. **Naming.** Theorem 24(iv) is now titled "Integrality gap of experiments".
10. **Abstract length.** The list of extensions is cut to one parenthesis. The abstract is somewhat shorter, although the MF1/MF2 calibration added words.
11. **243^t vs 238^t.** Lemma 14 now says "such as 238^t after t Wordle rounds (Corollary 17)".

---

## Referee 2 (Lean fidelity and Action Editor)

### Must-fix

**1. Attribution of §5 to Wu–Wagner–Suh.** We verified the NSF PAR accepted manuscript, which contains:
- the LP;
- Definition 8 ("deterministic protection scheme induced by the subset S");
- the greedy algorithm (Def. 12);
- Lemma 7 (submodularity);
- the Nemhauser–Wolsey–Fisher Thm 4.1 bound.

"Prior work and what is new" now credits Wu et al. explicitly for all of the following:
- the LP with column-maximum variables, as the special case with cost −S and outputs equal to actions;
- its convexity;
- the subset-induced deterministic schemes, i.e. our menus;
- the greedy heuristic with its submodularity guarantee against the best deterministic scheme;
- the staircase result.

Post-processing is credited to Issa et al. as data processing, and the revelation step to Kamenica–Gentzkow and Bergemann–Morris. The new items listed are exactly those you suggest:
- the fixed-goal reading;
- the corner test;
- V(k) equals the k-location relaxation, so CFN's constant holds against the randomized optimum;
- stochastic ≤k-output channels are no better than menus;
- the tight family and K₄, now attributed as the Ageev–Sviridenko instance.

The introduction, contribution 1, the abstract ("Our main result, which builds on …") and the conclusion ("built on known linear-programming and k-location results") use the same calibration.

**2. K₄ claim.** Fixed as in R1-MF6:
- checked list: deterministic experiments only;
- not-checked list: the stochastic extension (convexity) and the realization of a menu by a deterministic channel;
- supplement deviation 8: one clause added.

**3. Abstract enumeration.** We took option (a). The abstract now says: "Section 7 lists exactly which statements are machine-checked in Lean 4: among them the main bounds, the revelation step and the upper bound of the fixed-goal theorem, and the Wordle ceilings; the rest, including the linear-programming form, the corner test and the rounding bound, have paper proofs." The exact list is in §7. Per your O4, that list now also includes:
- monotonicity of V;
- the partition attainment and the case L > M in Prop. 25(a);
- piecewise linearity, saturation and the other unchecked parts of Thm 24, which were already listed.

**4. Companion citations.** The bibliography now follows the build:
- `main.tex` defines `\citeptwo`, `\citepthree` and `\citepboth` under `\ifsubmission`;
- `main.pdf` cites `companionP2ai` / `companionP3ai`, with author "Stylianos Kyriacou and Claude (Anthropic) agents";
- `main_submission.pdf` cites the human author only.

This corrects the round-2 response (R3-M6.5): from commit d9a4409 until now, both builds listed only the human author. The symmetric switch in P2 (its `companionP1` entry) lies outside this P1 commit and is **pending**, for P2's next revision. Your advice that only `main_submission.pdf` should circulate publicly during review, and that both bylines should be disclosed in the cover letter, is a decision for the author. **It is listed below.**

**5. Title page.** See R1-MF7. The address now reads "Saisho.ai / Palo Alto, CA, USA". The e-mail is an unrendered TODO in `main.tex`. **Pending author decision.**

**6. Repository.** `sec_repro.tex` now gives https://github.com/SteliosKyriacou/A_Mathematical_Theory_of_Intelligence. It names the commit of this version (`\repohash`), states that the final commit hash and an archived release will be given in the camera-ready version, and points to `supplement.pdf`. `lean/REPORT.md` has a matching "Repository" section.

**7. Length.** `main_submission.pdf` is down from 39 to 35 pp. (`main.pdf` is also 35).
- (a) App. B (Lean map and deviations) has moved to the separate `supplement.pdf`, Section S1. §7 keeps the exact checked and not-checked lists, plus a short "Representation and kernels" paragraph that absorbs the former "Verified kernels" paragraph.
- (b) App. C (synthetic checks) has moved to supplement Section S2. The two numbers used in the text (median κ ≈ 4%; 34% with Γ\* = 0) stay, with pointers.
- (c) §8 is shortened: the "What Δ_T does not price" paragraph is condensed. Examples 1–2 are kept as they were, and Example 3 is the new (required) construction, so the examples are not compressed further.
- (d) Removed references that carried no claim:
  - Shannon 1956 "bandwagon";
  - Barron–Cover (Kelly kept);
  - Touchette–Lloyd 2004 (2000 kept);
  - Conant–Ashby;
  - Tatikonda–Mitter;
  - Klyubin et al. (with the empowerment sentence);
  - Tishby–Polani (IB kept);
  - Köpf–Smith 2010;
  - Liao et al.;
  - Kurri et al.;
  - Alvim et al. 2016 (axioms);
  - Esposito et al. 2019 (2021 kept; the composition sentence in §4 now cites 2021);
  - Rogers et al. in related work (still cited in §4);
  - Howard;
  - Stratonovich;
  - Arumugam–Van Roy;
  - Chaloner–Verdinelli;
  - Legg–Hutter in the discussion (kept in related work).

  Four bibliography entries were added (Kamenica–Gentzkow, Bergemann–Morris, Ageev–Sviridenko and the AI-byline companion keys).
- (e) The contribution table's cells are condensed and the table is set as a top float. The Ethics statement's AI-use paragraph is merged into the AI Contribution Statement: the Ethics section now just points to it.
- (f) §6.2 duplicated §4.5 and has been deleted. §6 now has a pointer, and the discussion's reference is redirected to §4.5.

**8. Revision-history wording.** The responsibility statement now reads: "the paper proofs … are given in full in Appendix A, were checked line by line by independent AI reviewer instances, and those of Section 5 are in addition checked numerically on 2,973 random systems (`scripts/value_bits.py`), with their key steps machine-checked (Section 7)". Other changes:
- the acknowledgements no longer say "earlier drafts" or "that we now cite";
- "Drafting and revision" is now "Drafting and editing";
- the table caption no longer says "Revisions".

A grep for "previous version", "revision", "earlier draft" and "round" (other than Wordle rounds and "rounding") over `papers/p1_theory/*.tex` finds nothing. The Lean docstrings and `REPORT.md` were also cleaned of "round-2" wording.

### Optional

- **O1 (title).** Unchanged. This is the human author's decision: he has declined a change twice. The scope sentence remains in the abstract's first line and in the introduction. **Listed as an author decision.**
- **O2 (main-result placement).** Not moved. Contribution item 1 previews Theorem 24 on p. 3, and moving §5 would reorder the dependencies (§5 uses Theorems 8 and 10) at the 35-page limit.
- **O3.** Done (see R1 optional 1 and 10).
- **O4.** Saturation is sharpened to k_full (≤ |a\*(Θ)|). "V nondecreasing", the partition attainment and L > M are now on the not-checked list.
- **O5.** The citation is now "arXiv version, Theorem 6" in both places.
- **O6.** Lean hygiene:
  - `omit [Fintype Y] in` added for `input_output_sharp`;
  - `if_neg` replaced by `simp only [hne, ↓reduceIte]`;
  - `show` changed to `change`;
  - `Round2.lean` renamed to `Additions.lean`, with all line numbers unchanged; §7, supplement S1, `MTI.lean`, `Axioms.lean` comments, `README.md`, `REPORT.md` and `NUMBERS.md` updated;
  - docstring reworded to "suggested during review".
  - Remaining linter output is limited to pre-existing Mathlib style linters (long lines, copyright headers) and one unused-`Fintype` hint on `consistent_attains_solved`, which are present in all files.
- **O7 (Lean extensions).** Not done in this version. The stochastic ≤k step and the corner test stay on the not-checked list, stated exactly.
- **O8.** The statements are merged. The main-build footnote now gives the model identifier, as P2's does.
- **O9.** Done (see R1-MF5).
- **O10.** §7 keeps the explicit split 87 = 79 + 8.

---

## Items pending author decision

1. **Corresponding-author e-mail** (JMLR requirement): insert `\email{…}` at the TODO comment in `main.tex`, and optionally a street address. No `reviews/AUTHOR_DECISIONS.md` exists, so nothing was inserted.
2. **Title** (R2 O1): unchanged by the author's earlier decision.
3. **Public circulation and cover letter** (R2 MF4): whether only `main_submission.pdf` should circulate publicly during review, and disclosure of the two bylines in the cover letter.
4. **P2 symmetric companion-citation switch** (R2 MF4): to be applied in P2's own revision. This commit is restricted to P1.
5. **Final commit hash / archived release** for the camera-ready version.
