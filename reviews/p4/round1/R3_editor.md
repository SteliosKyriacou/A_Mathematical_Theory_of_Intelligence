# P4 — Round 1 — Action Editor report (R3)

**Paper:** *The Price of Computation: Control from Experiments, Simulator Calls and Thinking*
(`papers/p4_compute/main_submission.pdf`, 25 pp. TMLR anonymous; `main.pdf`, 34 pp. named JMLR-style build).
**Target venue:** TMLR, January 2027 policies.
**Reviewed:** both PDFs (full text), all `sec_*.tex`/`app_*.tex`, `refs.bib`, `companions_*.bib`, `VENUE.md`, `NUMBERS.md`,
`paper_assets.py` (one key), `lean/MTI/MTI/Compute.lean` (statement lines, no `sorry`), `exp/p4/COMMITMENTS.md`, and the
companion sources P1 (`sec_computation.tex`, `app_pnp.tex`, `sec_theorems.tex`, `app_further.tex`), P2 (`app_logic.tex`,
abstract) and P3 (`tab_mm.tex`, `sec_battleship.tex`, `sec_mm.tex`). TMLR policy pages and blog posts and 30
bibliography entries were checked on the web (see §9).

---

## 1. Recommendation

**Major revision. Do not submit in this form.** The theory half is correct as far as I checked, honestly scoped
("known in essence", "we claim no novelty") and machine-checked where it says it is. The failed prediction is reported
openly, which is to the paper's credit. Four things block submission:

1. A **deanonymization path** that the hash-withholding misses: the drand round numbers, Lean identifiers and the
   phrase "pushed to the public repository" all lead to the named GitHub repository.
2. **Two headline empirical claims go beyond the evidence.** The "certificate of aerodynamic knowledge" sits
   uneasily with the paper's own framework, and "bought no control" is a null result with no equivalence bound.
3. The **diagnostic is applied inconsistently** with its own definition, and it treats P3's greedy reference as a
   ceiling, which P3 explicitly says it is not.
4. **Related work is missing** that bears on both halves: QIF adaptive leakage (Köpf–Basin), epiplexity, inverse
   scaling in test-time compute, BoxingGym and LLM metareasoning. Grand et al. is cited only as a data source.

None of these needs new theory. Items 1–3 are a few days of editing plus one small extra experiment (recommended,
not required).

TMLR's January 2027 changes also matter here, because P4 is substantially agent-produced:

- Submissions must be "substantially more ambitious" than what a few prompts to an agentic system can produce.
- Some authors will be **interviewed** about their own paper (greCAPTCHA).
- Authors must state how the paper **fits their broader research vision**.

The AI statement says the human author "did not re-derive the proofs or numbers by hand". That is honest. It also
means the author must be ready to defend every theorem and test in an interview (§7).

---

## 2. Novelty and significance against related work

| Contribution | My assessment |
|---|---|
| Thm 2 (adaptive Sauer–Shelah count) | Known. Correctly credited (Ben-David–Pál–Shalev-Shwartz 2009, Lemma 12 — I checked the lemma number in the COLT PDF). |
| Thm 3 (Γ ≤ R_exp + log N_F(k)) | T1 applied to the transcript channel plus the count. The idea that the leakage of k adaptive deterministic queries is bounded by the log of the number of transcripts / partition blocks already exists in QIF: **Köpf & Basin, CCS 2007** ("An information-theoretic model for adaptive side-channel attacks": a length-n adaptive attack yields at most rⁿ blocks), and Smith 2009 (min-entropy leakage ≤ log #outputs). Neither is cited. The new parts are the Littlestone refinement and the "every goal" reading. **Novelty: modest. Cite and position.** |
| Cor 5 (Lipschitz, log₂(k+1)) | Classical bump argument, honestly labelled. Its value is didactic. |
| Thm 7 (resource chain rule) and Cors 8–9 | The cleanest new piece. The interleaved two-resource statement is simple (induction on sub-priors), but I know of no prior statement. The "irreducible experiments" corollary is the result most likely to interest the multi-fidelity / sim-to-real audience, yet the paper never tests it empirically. |
| Γ*_T axioms, Ex. 11 (Blackwell failure) | Correct and neat. However, "computation can create usable information / processing need not reduce it" is the central observation of **Xu et al. 2020** (V-information violates the data-processing inequality), and of **Finzi et al. 2026, "From Entropy to Epiplexity: Rethinking Information for Computationally Bounded Intelligence"**, which is directly on topic and not cited. Ex. 11 is the worst-case, goal-specific version; say so. |
| Thm 15(b) (prediction corollary of Raz via Fourier sampling) | Proof checked: Lemma 19 plus Jensen is fine, and Raz Thm 1 with c < 1/20 is confirmed against the arXiv text. Distinguishing / prediction lower bounds in the Raz line exist, e.g. **Garg–Kothari–Raz, APPROX-RANDOM 2020** (time–space trade-offs for distinguishing distributions). The authors should check whether (b) follows directly from those and, if so, cite and downgrade it to "restated". |
| Diagnostic (Sec. 7) | Useful framing. The power analysis is honest: about 400 games per cell would be needed, against 18–24 run. |
| Experiments | Thinking effort sweep (one model), simulator-budget airfoil tier, knowledge certificate. The bits-against-a-ceiling unit is the distinctive part. The qualitative finding (more thinking tokens beyond some point buy nothing, or hurt) is already well documented: **Gema et al., "Inverse Scaling in Test-Time Compute" (TMLR 2025)**, the "overthinking"/OptimalThinkingBench line, and Snell et al. 2025 (difficulty-dependent returns). None except Snell is cited. LLM experimental-design agents (**BoxingGym**, Gandhi et al. 2025), LLM metareasoning (**De Sabbata, Sumers & Griffiths 2024**), the value of computation as Bayesian selection (**Hay, Russell et al. 2012**), and LLM-plus-BO / engineering design (LLAMBO, Liu et al. ICLR 2024; AirfoilAgent 2025) are also absent. **Grand et al. 2026 itself studies LLM Battleship captains with and without Bayesian (Monte Carlo) computation.** It is the closest empirical precedent for the "information vs computation in Battleship" question and is cited only as the board source. Knowledge probing (Petroni et al. 2019) belongs next to the certificate. |

**Significance verdict.** It passes TMLR's "some of the audience would be interested" criterion: the
simulator-as-world / chain-rule material and the unit of measurement are interesting to the IBC, BO and agent-evaluation
communities. It does not yet meet the new "ambition" expectation on the empirical side: one model, one effort sweep
and n = 18–24. The cheapest way to raise it is in §8 (Q1–Q3).

## 3. Does it stand alone without P1?

**Mostly yes, with one fix.** Sec. 2 restates P1's model, T1, revealable information and attainable control well
enough to follow every theorem. But proofs and arguments lean on named P1 results without stating them:

- the column-maximum argument;
- "Variable-length adaptive chain rule";
- "Identification attains revealable information";
- "Private randomness cannot buy revelation";
- the tensor rule (Prop. 4b);
- the certificate lemma (§9.4);
- "Inversion goal";
- acquisition and conversion.

P1 is under review at JMLR and will not be public to reviewers except as an anonymous supplement, and TMLR
reviewers are not obliged to read supplements.

- **Required:** add a one-page appendix, "Results used from the companion theory", with statements and the short
  proofs. T1 is three lines; the identification, tensor, private-coin and certificate lemmas are a few lines each.
- **Name check:** the "We cite P1's results by name" policy fails in two places. P1 has no result named "tensor rule"
  (it is Thm `nonunique`(i)/(A1), Lean `revelation_tensor`). P1 writes "optimizing under the prior" in its
  `sec_computation.tex` remark, not a named result. Cite these by number or restate them.
- **Abstract:** the first sentence presupposes the companion ("An information theory of intelligence bounds…").
  Rephrase it so that it defines Γ and the bound directly.

## 4. Are the claims supported? (TMLR criterion)

### Major

**M1. The airfoil "certificate of aerodynamic knowledge" (abstract, Sec. 9.4, key claim 7) does not follow as stated.**

- P1's certificate lemma gives revealable information ≥ log₂(p_lo/s₀) only when s₀ is the **Bayes blind value**
  under the reference prior. The paper concedes that s₀ = 0.035 is a textbook *design rule*, "not a proven
  Bayes-optimal blind design", and that the prior over XFOIL's response "is not defined independently of the solver".
- More fundamentally, Sec. 9.3 itself says "Nothing about the world is hidden … the agent lacks only the solver's
  response", and treats airfoil as the family where "everything is computation". On that reading, success without
  calls can come from **internal computation** (reasoning through thin-airfoil and boundary-layer physics), not
  stored knowledge. Under the unbounded-policy semantics of T1, the blind agent knows f's code, F is a singleton
  (Sec. 2's own remark), and s₀ = 1.
- What 10/24 actually certifies is "knowledge **or computation** beyond the textbook rule". That is a comparison
  with a weak baseline, not an information certificate.
- **Fix:**
  - Reword to "success above the textbook rule, ≥ 2.8 bits relative to it, attributable to knowledge or internal
    computation".
  - Drop "certifies … aerodynamic knowledge" from the abstract and from key claim 7.
  - Explain why the lemma's hypothesis is met, or say it is not.
- The 0.008 "best single fixed design" alternative shows how baseline-dependent the number is (2.82 vs 4.94 bits).

**M2. "Bought no control" / "did not raise control" is asserted from non-significant differences without equivalence
bounds** (abstract, Sec. 9.2, key claim 5).

- Battleship medium→max is +0.02 bits/shot, but no CI is given for *that* contrast; the table gives only "vs low".
- Logic is 17/20 → 15/20 (n = 20). The CI on the difference spans roughly ±0.25 in success.
- With the paper's own power table (Sec. 7: power about 0.26 for a computation-limited agent at n = 50), the logic
  null is uninformative.
- **Fix:**
  - Report medium→max paired CIs for Battleship and logic.
  - Phrase the claim as "no detectable gain; the data exclude gains larger than X", or run a TOST.
  - Replace "bought no control" in the abstract with "showed no detectable gain (n = 18–20)".

**M3. The diagnostic is applied inconsistently with Definition 17 and the stated test procedure.**

- *(a) Low-effort Battleship is labelled "computation-limited",* but by the stated procedure ("Not rejecting T1 labels
  the cell information-limited") it should be **information-limited**. Low effort scores 1.37 [1.22, 1.52] against
  a reference of 1.43, and Table 6 itself says "low: at the best reference", so T1 is not rejected. The label was
  chosen from T2 alone.
- *(b) The 1.43 reference is called the "best Bayes reference agent" and used as the ceiling Γ*_k.* P3 describes the
  same number as a **myopic max-information greedy reference**: "the reference is greedy, so e_ref > 1 is possible
  and says nothing about Γ*_K" (P3 `tab_mm.tex` caption).
  - Calling medium–max "information-limited relative to the best agent we know" makes the label vacuous: any agent
    that beats a weak reference becomes information-limited.
  - Rename it "myopic max-information reference" (consistent with P3).
  - State that for Battleship T1 is **not testable**, so no information-limited / computation-limited verdict is
    possible above low effort.
  - Keep only the descriptive acquisition / conversion split.
- *(c) Choosing better questions is computation, yet the two families are treated differently.* Sec. 9.2 calls
  low-effort Battleship computation-limited because more thinking "buy[s] better choices of questions … which is
  itself computation". Logic, where poor query choice is flat in effort, is called a "plateau" and contrasted with
  computation. The conclusion — "the price that mattered … was not thinking but asking the right questions" — sets
  up a false dichotomy.
  - P2 already showed that the same model with a code scratchpad solves logic far better (73/80 vs 40/80 across
    families) and that reasoning-alone logic losses were *acquisition* losses.
  - The accurate statement is "more thinking tokens did not improve query choice; external computation (code) is
    known from P2 to close most of the gap".
  - A logic condition-B cell (scratchpad, 20 tasks, about $10) would test this directly. Strongly recommended.

**M4. The failed prediction should be put in context with P2's prior evidence.** P2's abstract states that
"Reasoning alone lost mainly by acquiring less decision-relevant information, in logic and in hydraulics". The
pre-specified prediction that logic is computation-limited therefore ran against the companion's own earlier finding.
Say so in Sec. 9.1. Also say that the predictions were committed in a git commit header (not third-party registered,
which the paper states) and were qualitative. TMLR's December 2026 post explicitly suggests "preregistering for the
next LLM" for LLM-based studies. Do it for the recommended follow-ups.

### Minor (claims)

- **m1. Airfoil per-call values use inconsistent baselines.**
  - Agent bits per call are measured against the same condition without calls.
  - GP-BO's "0.57–2.58 bits per call" (`bo_tat_bits_per_call`) matches log₂(s_N·24)/N, i.e. it is measured against
    the textbook design's 1/24 on the evaluation set, not s₀ = 0.035. For example, log₂(0.25·24)/1 = 2.58 and
    log₂(24)/8 = 0.57.
  - Define the BO baseline explicitly or use the same s₀.
  - The comparison is also apples-to-oranges, since the agent starts at 3.6–4.3 bits. Present it as such, or drop it.
- **m2.** Ceiling effects: C8 is 24/24, so per-call values at large N are bounded by the ceiling. Note this next to
  "0.22".
- **m3.** The logic McNemar "p = 0.69" (2 vs 2 discordant pairs) is the **one-sided** exact p (11/16). Say
  "one-sided", as for T2.
- **m4.** Logic "conversion loss" is negative at four of five levels, i.e. success is above the posterior-MAP rate.
  This is only possible through sampling noise or a mismatch between the 1.72 M-function Monte Carlo prior table and
  the true generator. With n = 20, "used its answers about as well as an exact Bayesian" is weakly supported. Add a
  CI, or soften.
- **m5.** Li et al. 2024 and Merrill & Sabharwal 2024 caveats:
  - Merrill–Sabharwal's P characterisation needs a generalised pre-norm. P1 states this; P4 drops it.
  - The step from "circuit size T ⇒ CoT steps T" to "a thinking-token budget is a budget in a model with (M1),
    (M2), (M4)" is an analogy for a production model. Mark it as such (as the Discussion partly does).
- **m6.** Theorem 3 is never tested empirically (the paper says so for airfoil), and Corollaries 8–9 are not tested
  at all. The experiments test the diagnostic, not the bounds. Say this plainly in the Introduction's contribution 8,
  so reviewers do not look for a link that is not there.
- **m7.** Sec. 9.2 airfoil effort: high < low (4/24 vs 7/24) together with the maximum-effort refusals hints at
  inverse scaling. Cite Gema et al. 2025 here.
- **m8.** P3 measured the same cell (Opus 5.5, set T, reasoning only): low 1.41 [1.32, 1.52], medium 1.56
  [1.47, 1.67], +0.15 medium over low. P4 reports 1.37 / 1.60 / +0.23. That is an **independent replication**;
  report it, since it strengthens M2's Battleship half.

## 5. Title, abstract, structure, length

- **Title.** Acceptable and accurate for the theory. "Thinking" is informal next to "Simulator Calls", but it matches
  the experiments. Optional alternative: "…Experiments, Simulator Calls and Internal Computation".
- **Abstract** (≈330 words):
  - Remove the dependence on P1 in sentence 1.
  - "Three one-sided tests decide…" → "classify" (pilot-scale, low power).
  - "bought no control" → see M2.
  - Certificate wording → see M1.
  - Keep the failed-prediction sentence; it is the abstract's best feature.
- **Structure.** Two papers in one: a 10-page theory paper (Secs. 2–8) and a 6-page pilot study (Sec. 9), joined by
  Sec. 7. This is acceptable for TMLR if the Introduction says up front that the experiments exercise the diagnostic,
  not the bounds (m6). Sec. 8 (formal checks) could move to an appendix, with Table 3 kept, to bring the main text
  under 15 pages.
- **Length.** Main text 17 pp (TMLR build). TMLR has no limit but warns that "unusually long" papers delay review.
  Fine; trimming Sec. 8 and the repo-path detail in Sec. 9 would help.
- **Figures.** Fig. 2's in-plot point labels overlap the lines (left panel: "medium" and "xhigh" sit on the orange
  curve) and the fonts are small at print size. Table 4's headers are dense but legible.

## 6. Anonymization of `main_submission.pdf`

**Text and metadata are clean.**

- `pdftotext` and decompressed streams contain no author name, affiliation, URL of the repository, `/home` path or
  "Saisho".
- `pdfinfo`: no Title or Author; Creator is "tectonic"; no XMP packet.
- Companions are cited as Anonymous.
- Commit hashes and commitment SHA prefixes are rendered as "[withheld for review]".

**However, three deanonymization paths remain (major):**

1. **drand round numbers 35236057 and 35235007** are printed in Sec. 9.3 and App. B. They appear verbatim in the
   public repository's `exp/p4/COMMITMENTS.md` (`PUBLISH: mti-fresh-v2 … beacon='drand quicknet round 35236057'`).
   A GitHub code search for either number finds `SteliosKyriacou/A_Mathematical_Theory_of_Intelligence`. Withholding
   the hashes but not the rounds defeats the purpose.
2. **Lean identifiers and paths** are equally searchable: namespace `MTI.Compute`, file `lean/MTI/MTI/Compute.lean`,
   theorem names such as `sim_priced_control` and `chain_value_later`, repo paths `papers/p4_compute/scripts/`,
   `exp/p4/run_effort.py`. "MTI" is also the initialism of the cited companion title.
3. **"committed and pushed to the public repository"** (Sec. 9.3) tells reviewers that such a repository exists.
   Together with the companion title "A Mathematical Theory of Intelligence" printed in full in the first line of the
   Introduction, and VENUE's own note that the repository name equals P1's title, a single web search is enough.

Options:

- **(a)** Withhold the round numbers too ("[withheld for review]"), rename the paths in the anonymous archive (e.g.
  `lean/Anon/Compute.lean`), and write "committed to a public timestamped repository (link withheld)".
- **(b)** Invoke TMLR's 2027 "contextual relaxation of author anonymity" explicitly in the submission form, arguing
  that the beacon protocol needs a public timestamp.

Option (b) is a legitimate route under the 15 Dec 2026 policy. It must be a declared choice, not a leak. Whichever
is chosen, apply it consistently across P2–P4, since all share the repository and the same issue (VENUE "AUTHOR
DECISIONS PENDING" item 2).

Also: "Hermes agent harness" plus the exact `hermes chat` command line is not identifying by itself (a public tool),
but it narrows the field. Acceptable.

## 7. TMLR format, key-claims declaration and the January 2027 policies

- **Format.** Official `tmlr.sty` in anonymous mode ("Under review as submission to TMLR" header, Latin Modern fonts
  embedded); appendices after references, as required. OK. The DejaVu mono font for code is harmless.
- **Key claims (new required field, January 2027).** TMLR states that "the listed claims must match major claims made
  in the main body … Discrepancy … may be grounds for rejection." Problems with the draft list in `VENUE.md`:
  - **Claim 5** ("did not raise control") → align with M2 ("no detectable gain; CI …").
  - **Claim 7** ("certifies ≥ 2.82 bits of knowledge") → align with M1.
  - **Missing:** the diagnostic (Sec. 7, contribution 6), and the Γ*_T decomposition / Blackwell failure listed in
    contribution 4. Claim 3 covers the latter only partly.
  - **Claim 1** says "the count is known; the control statement is ours". Add the Köpf–Basin positioning.
  - **Claim 6** ("the deficit is in query choice") → add "flat in thinking effort; external computation not tested
    for logic in this paper".
  - **Claim 8** (one model, 18–24 tasks) is good. Keep it.
- **Fee, quota.** US$20; the rolling 365-day quota applies to P2, P3 and P4 on the same human author. Already noted in
  VENUE.
- **"Fit into broader vision" field** (new). The series P1–P4 gives the author a coherent answer. Prepare it.
- **Author interviews (greCAPTCHA triage).**
  - Given "the human author(s) reviewed the agents' outputs but did not re-derive the proofs or numbers by hand", the
    author should be able to explain, without notes, why each of Thm 3, Thm 7(i)/(ii) and Prop 10(iv) holds, the
    role of (M3), what T1–T3 test, and why the certificate is relative to the textbook rule.
  - This is a real risk for an agent-written paper. I recommend a dry run.
- **"Ambition" bar** (1 Dec 2026). "If some research can be done just by putting a few generic prompts into an
  agentic system, we will classify it as a class project report." The Lean core, the beacon protocol, the live-XFOIL
  referee and the theory distinguish P4. The empirical half (one model) is where an AE could invoke this. See §8.

## 8. Ethics, AI statements, consistency with P1–P3, revision-history wording

- **Ethics / AI.**
  - Good: the AI-contribution statement, the CRediT table, the statement that subjects were "blind fresh instances",
    and the explicit conflict that the evaluated model also built the tasks.
  - The refusal episode is reported transparently.
  - TMLR's LLM policy (fetched): "LLMs may be used as general-purpose assistive tools … LLMs are not eligible for
    authorship." The submission is consistent with this. Your citation of it as `tmlr2026llmpolicy` points at the
    editorial-policies page and is accurate.
  - The named build lists four Claude roles as authors and is correctly marked as not submittable.
  - **Competing interests:** `main.tex` says "co-founder of Saisho.ai", P3 says "affiliated with Saisho.ai", and
    `AUTHOR_DECISIONS.md` says the affiliation line now reads stylianoskyriacou.ai. Harmonise across the series. Not
    in the anonymous PDF; it goes in the OpenReview form.
- **Consistency with P1–P3.**
  - P2 logic: s₀ = 0.001397, 9.48 bits, 1,720,248 functions from 10⁹ draws, 5–7 gates, 16 queries. Matches.
  - P1: 512,497,728 boards; the "Pricing Computation: an Open Problem" section exists; the circuit instance of Γ*_T
    is P1's "Resource-bounded attainable control". Match.
  - P3: set T, 18 boards, ≤ 15 questions, reference 1.428 → 1.43. Matches, **but the description conflicts** (M3b).
  - P3's own Opus 5.5 low/medium numbers on T replicate P4's (m8).
  - P2's acquisition finding in logic (M4).
  - P2's airfoil family has s₀ = 0.092 with hidden θ, while P4's simulator-budget tier has s₀ = 0.035 and nothing
    hidden. P4 says "the airfoil families come from P2"; clarify that the simulator-budget tier is **new in P4** and
    shares only P2's XFOIL protocol.
- **Text reuse.** TMLR: "There should not be any reuse of written text, figures or results between the submitted
  paper and any paper … submitted in parallel at another archival, peer-reviewed venue." The second and third
  Introduction paragraphs closely paraphrase P1 `sec_computation.tex` ("Why computation is the open question"):
  - "Many hold that intelligence is efficient computation: finding the action that one's information already
    implies" ↔ "many would say that intelligence is efficient computation, finding the action that one's information
    already implies".
  - The P = NP ladder.
  - "the gap set the field's agenda without diminishing the theorem" ↔ "The gap set the agenda of coding theory
    without weakening the theorem".

  P1 is under review at JMLR. **Rewrite these paragraphs in fresh words**, or post P1 to arXiv first (preprint
  overlap is allowed).
- **Revision-history wording.** None found: no "revised", "previous version", "v0", "round", "in response" or "we
  have added" in any source file. "What the theory **now** prices" (Discussion heading) reads as relative to P1, but
  could be taken as a revision note. Prefer "What the theory prices".

## 9. Citation verification (30 entries checked on the web; all exist)

Exact metadata was confirmed for 28. Two are only partly confirmed (marked "partly").

| Entry | What I checked |
|---|---|
| Alvim et al. 2012 (CSF, 265–279, doi CSF.2012.26) | ✓ ACM DL |
| Issa, Wagner, Kamath 2020 (IEEE TIT 66(3):1625–1657) | ✓ IEEE / dblp |
| Raz 2019 (JACM 66(1):3:1–3:18, doi 10.1145/3186563) | ✓ dblp. **Thm 1 "c < 1/20 … O(2^{−αn})" confirmed in the arXiv text** (the abstract says n²/25, which is consistent) |
| Garg, Raz, Tal 2018 (STOC, 990–1002) | ✓ ACM DL |
| Ben-David, Pál, Shalev-Shwartz 2009 (COLT) | ✓. **Lemma 12 = the expert construction, confirmed in the PDF** |
| Daniely et al. 2015 (JMLR 16) | ✓ (16(72):2377–2404; adding pages is optional) |
| Cockayne et al. 2019 (SIAM Rev. 61(4):756–789) | ✓ |
| Hennig, Osborne, Girolami 2015 (Proc. R. Soc. A 471(2179):20150142) | ✓ |
| Scarlett, Bogunovic, Cevher 2017 (COLT, PMLR 65) | ✓ |
| Steinhardt, Valiant, Wager 2016 (COLT, PMLR 49) | ✓ |
| Hsiao, Lu, Reyzin 2007 (EUROCRYPT, LNCS 4515, 169–186) | ✓ |
| Raginsky & Rakhlin 2011 (IEEE TIT 57(10):7036–7056) | ✓ |
| Ortega & Braun 2013 (Proc. R. Soc. A 469(2153)) | ✓ |
| Peherstorfer, Willcox, Gunzburger 2018 (SIAM Rev. 60(3):550–591) | ✓ |
| Kandasamy et al. 2016 (NeurIPS 29) | ✓ |
| Kennedy & O'Hagan 2000 (Biometrika 87(1):1–13) | ✓ |
| Oren et al. 2024 (ICLR) | ✓ ICLR proceedings |
| Golchin & Surdeanu 2024 (ICLR) | ✓ |
| Xu et al. 2020 (ICLR) | ✓ |
| Lieder & Griffiths 2020 (BBS 43:e1) | ✓ |
| Russell & Subramanian 1995 (JAIR 2:575–609) | ✓ |
| Russell & Wefald 1991 (AIJ 49:361–395) | ✓ |
| Drela 1989 (LN Eng. 54, doi 978-3-642-84010-4_1) | ✓ Springer |
| Garrabrant et al. 2016 (arXiv:1609.03543) | ✓ |
| Grand, Pepe, Tenenbaum, Andreas (ICLR 2026, arXiv:2510.20886) | ✓ ICLR 2026 poster, dblp `GrandPTA26` |
| Li, Liu, Zhou, Ma 2024 (ICLR) | ✓ ICLR bib. The claim (T CoT steps, constant depth, O(log n) embedding ⇒ size-T circuits) matches the paper |
| Merrill & Sabharwal 2024 (ICLR) | ✓ title and venue. **"pp. 7690–7706" partly confirmed** (the ICLR bib has no pages). Pre-norm caveat (m5) |
| Snell, Lee, Xu, Kumar 2025 (ICLR) | ✓ title, venue, arXiv id. **"pp. 10131–10165" partly confirmed** (no pages in the ICLR bib or dblp) |
| TMLR LLM policy page | ✓ wording confirmed |
| drand quicknet | ✓ exists. I also checked the timing: round 35236057 ≈ 2026-12-29 02:32:15 UTC (genesis 1692803367, period 3 s), after the commitment at 02:26:17 UTC in `COMMITMENTS.md`. Consistent with the text |

No wrong citations found. Pages for the two ICLR papers are partly confirmed: either drop them or take them from
proceedings.iclr.cc.

**Add:** Köpf & Basin 2007; Smith 2009; Finzi et al. 2026 (epiplexity); Gema et al. 2025 (inverse scaling,
TMLR); Gandhi et al. 2025 (BoxingGym); De Sabbata et al. 2024; Hay et al. 2012; Garg, Kothari & Raz 2020;
Petroni et al. 2019. Optionally LLAMBO and an LLM-airfoil agent paper.

## 10. Requested changes (priority order)

1. **Anonymity:** withhold the drand rounds and rename the Lean / repo paths in the anonymous build, or declare the
   TMLR 2027 anonymity relaxation (§6).
2. **Certificate:** reword in the abstract, Sec. 9.4 and key claim 7 to "beyond the textbook rule; knowledge or
   internal computation" (M1).
3. **Nulls:** add medium→max CIs and equivalence statements; soften "bought no control" (M2).
4. **Diagnostic:** fix the low-effort label; rename the 1.43 reference as P3 does; drop the Battleship
   information-limited verdict (M3a–b).
5. **Logic conclusion:** separate "thinking tokens" from "computation"; cite P2's acquisition finding; ideally add a
   logic scratchpad cell (M3c, M4).
6. **Related work:** add the entries listed in §9.
7. **P1 appendix:** add "results used from the companion theory"; fix the "tensor rule" and "optimising under the
   prior" references (§3).
8. **Text reuse:** rewrite the Introduction paragraphs that paraphrase P1 (§8).
9. **Key-claims declaration:** realign with the revised text; add the diagnostic and the Γ*_T items (§7).
10. **Minor:** m1–m8; Fig. 2 labels; "now prices"; competing-interests harmonisation.

**Optional, to meet the 2027 ambition bar:**

- **Q1.** A second and third model (P3 already has the harness for 5 configurations) on the logic and Battleship
  sweeps.
- **Q2.** A logic scratchpad cell.
- **Q3.** A preregistered ("for the next LLM") replication of the effort null at n ≈ 100.
