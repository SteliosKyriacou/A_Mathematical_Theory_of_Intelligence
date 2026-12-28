# Response to the round-2 reports on P1, *A Mathematical Theory of Intelligence*

Reports: `R1_theory.md` (theory), `R2_lean.md` (formal verification), `R3_editor.md` (action editor).
Revision built from `papers/p1_theory/` (`main.pdf` 38 pp., `main_submission.pdf` 39 pp.) and `lean/MTI` (`lake build` clean; 87 audited theorems: 79 for P1 and the Wordle kernel, 8 for the companion's circuit checker; zero `sorry`, `admit`, `axiom` and `native_decide`).

## Summary of the main changes

1. **Attribution corrected.** Γ\* is now identified as the multiplicative g-leakage of Alvim et al. (2012) (prior and posterior g-vulnerabilities, Defs. 3.2–3.3). The attainable-control theorem is marked *known* (their Def. 3.3, Thm 4.1 for nonnegativity and Thm 5.1). The Fano-type bound is marked *known* (Chen–Guntuboyina–Zhang 2016, Thm 2 with KL, their inequality (5); also Han–Verdú 1994 and Gushchin 2003). The deterministic leaf-count bound is attributed to Köpf–Basin 2007 (also Köpf–Smith 2010). The maximal-leakage/Shtarkov coincidence is attributed to Rosas–Mediano–Gastpar (ITW 2020). Each source was checked against the primary PDF or the publisher/dblp record. "New" labels were removed from known results in the abstract, the introduction and the theorem headers. The contributions list now separates the one new theorem, the vocabulary built on known quantities, the small extensions and corollaries, the formalization, the exact Wordle value and the open problem.
2. **New standalone result (Section 5, Theorem 24 "Value of r worst-case bits", Proposition 25).** For a fixed prior and goal, let V(L) = sup{s\*(S,P) : Λ(P) ≤ L}, with L = 2^r.
   - (i) Revelation principle: V(L) is an explicit LP, and recommendation channels with output set A suffice.
   - (ii) Shape: V is concave and piecewise linear, V(L)/L is nonincreasing, and V(L) ≤ min(L s0, s_full).
   - (iii) The converse Γ ≤ R is attained at every budget iff it is attained at the corner L_c = s_full/s0.
   - (iv) Experiments with ≤ k outcomes are menus of k actions, and (1−(1−1/k)^k) V(k) ≤ D(k) ≤ V(k) with a tight constant. D(k) is NP-hard to compute, and NP-hard to approximate within 1−1/e+δ (Feige), whereas V is an LP.
   - Exact cases: identification, where V = min(1, L s0) (known: Saeidian et al. 2021); the hidden-m-subset family, where V(k) = 1 = k s0 but D(k) → 1−(1−1/k)^k; and a "hedge" goal far below the converse.
   - Prior work found and cited: Wu–Wagner–Suh (CNS 2020) for the cost–leakage LP and its convexity, Saeidian et al. (ITW 2021) for identification, and Cornuéjols–Fisher–Nemhauser (1977) / Nemhauser–Wolsey–Fisher (1978) for the k-location greedy and LP bound. What is new is the identification of these objects with the value of revealable information for a goal, the corner test, and the deterministic–noisy gap. We say so in the paper.
   - **The suggestion we were given turned out to be false and is rebutted:** V(r) is *not* in general attained by deterministic channels with ≤ 2^r outputs when 2^r is an integer. On K4 (the world is an edge, the goal is to name an endpoint), a noisy probe with Λ = 2 attains s\* = 1, while every 2-outcome experiment has s\* ≤ 5/6. The claim is machine-checked (`subset_gap`).
   - Checked numerically on 2,973 random systems (`papers/p1_theory/scripts/value_bits.py`, output `scripts/out/value_bits.json`): 0 violations.
   - Lean (`lean/MTI/MTI/Budget.lean`): data processing for Λ, the revelation principle, the upper bound, the mixing step behind concavity, the identification equality V(L) = L/|Θ| for every real 1 ≤ L ≤ |Θ| (attainment and converse), deterministic channels = menus, and the K4 gap.
3. **Lean additions** (`Round2.lean`): `certificate_pre` (outside input first), `chain_rule_rounds'`, `consistent_attains_solved`, `input_output_sharp`, `control_le_revelation_log'`, and `no_four_green_one_yellow` + `card_realizable` + `wordle_ceiling_238` (so the 238^{k−1}/M bound is now machine-checked). `Axioms.lean` audits all of them, `lean/axioms_output.txt` was regenerated, and `REPORT.md`/`README.md` were updated (the stale "two-pass equivalence not proved" sentence is gone).
4. **Length.** 38 pp. (main) / 39 pp. (submission), up from 34. Section 5 adds about 3 pp. and the per-goal and computation additions about 1.5 pp. To compensate, the verbatim Lean listings (≈3 pp.) were replaced by a definitions paragraph and the Wordle kernel, the synthetic-check table became text, and decorative references were pruned. JMLR's rule is that papers over 35 pp. take longer to review; we accept that cost for the new theorem, which is the editor's condition (ii). Further cuts are possible if the editor prefers (e.g. moving App. B to supplementary material).

---

## R1 (theory)

**M1 (Γ\* is g-leakage; Thm attainable is Alvim et al.'s Thm 5.1).** Accepted in full.
- Def. 3 is followed by: "s0 and s\*(S,P) are the prior and posterior g-vulnerabilities of Alvim et al. (2012, Defs. 3.2–3.3) with g = S, so Γ\* is the multiplicative g-leakage, and κ is g-leakage over min-capacity."
- Thm 8 header: "known, Alvim et al. 2012, Definition 3.3 and Theorems 4.1 and 5.1".
- Attainable control has been removed from the new results (abstract, introduction, contributions). The vocabulary (ε, κ, the acquisition–conversion split) is presented as ours and the quantities as known.
- Prop. 5 is marked known: CGZ 2016 Thm 2 (KL), extended to [0,1] gains.
- On the adaptive g-leakage of decision trees, the decomposition paragraph and Sec. 2 now cite Köpf–Basin. We did not add a pin-cite to a specific chapter of Alvim et al. 2020, because we could not verify which chapter treats adaptive adversaries.

**M2 (sequential scope sentence false).** Fixed.
- The sentence now reads: the theorem covers goals whose conditional expected value given θ and the actions does not depend on past outcomes (e.g. bandits), and any goal once θ includes all randomness of the world. Goals depending on realized outcomes beyond θ are not covered unless the outcome channel is included in θ.
- Your counterexample is given in the text (|Θ| = 1, Λ = 1, copying a fair coin gives s = 2 s0^OL), together with its lesson for feedback control.
- Kuhn's theorem (perfect recall) is cited for behavioural strategies, the final outcome after a_n is noted to be irrelevant, and the header says "a form of T1".

**M3 (2.49-bit example violates θ∼π).** Redone with the explicit hierarchical prior.
- θ = (L, w): L is a uniformly random 2,315-subset of the 12,972 words and w is uniform in L, so w is marginally uniform, s0 = 1/12972 and o0 = L.
- The text now says the success **certifies at least** 2.49 bits; the list-revealing channel has R(P0) = log2 C(12972, 2315) ≈ 8,771 bits (computed exactly; your "roughly 7,000" was an estimate), Γ\* = 2.49 bits and κ ≈ 0.03%.
- It also notes that items sharing one list are not i.i.d. from the marginal, so the statistical version does not apply.
- Sec. 6.2 was changed accordingly.

**M4 (price of computation).** (a) Option 2 plus part of Option 1:
- Def. 26 is now "price of *using* the observation". A paragraph states that hard-wiring makes Δ_T blind to the cost of optimizing under the prior, and that fully specified problems have Δ_T = 0.
- The "all difficulty is computation" sentence is deleted.
- For uniform agents we define the blind and observation-using values and split the total computational loss into "optimizing under the prior" + "using the observation".
- We define the budget-K analogue Δ_{T,K} = Γ\*_K − Γ\*_{T,K} and point the P2 remark to it ("consistent with", not "evidence").

(b) Open Problem (ii) now asks for goal classes that exclude goals *computing the channel or its inverse*. Remark 27 shows that size bounds cannot do this (the echo goal has the polynomial size of f). The two candidate formulations you suggest are listed, and the text says that finding such a class is the problem.

(c) Added Example 3 (θ = (x1, x2), o = (x1, f(x2))): Δ_T ∈ [cm, m] and Δ_T/Γ\* ∈ [cm/(n+m), m/(n+m)], so any fraction is possible. The text also notes that Examples 1–2 both have Δ_T/Γ\* → 1 and differ only in κ. The abstract now says "one bit, a constant fraction of R, or any fraction of the attainable control".

**M5 (joint input–output).** Now Corollary 19, labelled "T1 applied to each goal", stated with the sharper intermediate bound s ≤ Λ(P)(1/M)Σ_{g∈G} max_a W̄(g|a) ≤ Λ 2^{C∞}/M.
- The cyclic-shift attainment with |Θ| = M is given.
- The text says that the output side enters only through the averaged world.
- "In its direction we offer…" has been removed from the analogy paragraph.
- The per-goal form is machine-checked (`input_output_sharp`).

Minor:
1. Statistical certificate with stateful agents: the lemma now assumes an agent that carries no state across items, and the text gives the martingale (betting) alternative, certifying max_i R(P'_i).
2. "Deterministic part" is now "non-statistical (expectation) part" (Sec. 7, App. B, REPORT).
3. ρ is renamed "conversion ratio". For identification, ρ = s/s\* = 2^{−(conversion loss)}, and it is not the conversion efficiency. The soare numbers (ρ1 = 0.346 vs χ = 0.781) are now in Sec. 6.1.
4. Name clashes, now one meaning per symbol:

   | symbol / term | meaning |
   |---|---|
   | ceiling ratio | Γ/R only |
   | conversion ratio | ρ |
   | channel relevance | κ (App. C fixed) |
   | conversion efficiency | renamed χ |
   | ε | agent efficiency only; the leak probability is now β |
   | b_v | node bounds in Thm 12 |
   | c | hardness constant only |
   | earlier version's η | wording deleted |

5. Edge cases: ε ∈ [−∞, 1] with ε = −∞ at s = 0. κ ∈ [0,1] needs a stochastic P. χ is defined only when Γ\*(S,P_τ) > 0, otherwise only the additive form applies. A note on instability for small Γ\* (34% of random systems have Γ\* = 0) has been added.
6. Prop. general-theta:
   - New part (b) covers observation densities, with a measurable majorant m(o) ≥ p(o|θ) (the sup is measurable for continuous θ ↦ p on a separable Θ).
   - The Gaussian location example Λ = 1 + 2B/(σ√(2π)) is added.
   - "Standard Borel" has been removed everywhere in favour of "measurable".
   - Bayes attainment is now stated as finite-only, with a measurable-selection caveat.
7. Lemma random: an unobserved coin gives the mixture channel, and Λ(Σν_r P_r) ≤ Σν_r Λ(P_r); one sentence plus a proof line.
8. Estimator: unbiasedness now requires the posterior under π and τ, τ fixed across tasks and any coin recorded.
9. Shtarkov paragraph now reads "the largest value of information over all goals equals the minimax regret". It cites Rosas et al. and says explicitly that the identity does not link Γ\* for a given goal to T5's Bayes regret. The maximum is restricted to O+ = {o : max_θ P > 0}. The abstract no longer claims a VoI–regret link.
10. Padding: "guesses outside Θ have zero gain, so s\* is unchanged" (Sec. 3.1).
11. Thm sequential: the outcome after a_n is excluded from the history channel (and noted to be irrelevant). App. B deviation 7 states that the Lean `act` may depend on the whole leaf (non-anticipation not enforced).
12. Lookup-table size is corrected to O(2^m(m+log|A|)), or Θ(2^m log|A|/m) by Lupanov.
13. "Later so named by Alvim et al. (2014)": **not adopted, with evidence.** The 2012 CSF paper itself labels its result "Theorem 5.1 ("Miracle")". We checked the PDF text, and R3 independently confirmed it. The text now says "Theorem 5.1 of Alvim et al. (2012), which they call the 'miracle' theorem".
14. Prop. Fano: now covers randomized policies, s0 < 1 and the stronger d(s‖q).
15. Thm chain: "with a common alphabet", and "round-dependent alphabets are covered by Thm 12".
16. "Number of reachable transcripts" is now restricted to a *deterministic* quantized simulator (Sec. 4.2).

Status table: the R4 "earlier version" wording is removed (see minor 4).

## R2 (Lean)

**M1 (abstract regression).** The abstract now separates what is machine-checked: "The finite-set statements listed in the paper are machine-checked in Lean 4; the measurable-space extension, a Fano-type bound, the statistical certificate and the complexity and rounding statements have paper proofs."
- "Standard Borel" has been replaced by "measurable world spaces".
- The conclusion no longer says "formally verified the results"; it says "machine-checked the finite-set statements listed in Section 7".

**M2 (certificate order).** Lemma 14 now has both orders: (a) outside input after the modelled channel, and (b) outside input first, R(P') ≥ log(s/s0) − max_{o'} R(P(·|·,o')). It also says that any strategy-uniform bound (e.g. 243^t) may replace the maximum. `certificate_pre` (your probe, adapted) is in `Round2.lean:53` and audited. The memorized-answer/training-data motivation now points to case (b).

Minor:
1. `consistent_attains_solved` (end to end, padded game) is added (R:98); `consistent_attains` is labelled as the counting core. The randomized clause of Prop. 23 is in the not-checked list.
2. The 238 bound is now **machine-checked**: `no_four_green_one_yellow` (your probe), `card_realizable` (= 238 by `decide`, kernel reduction, no `native_decide`) and `wordle_ceiling_238`. The corollary now states min(1, 238^{k−1}/M).
3. The not-checked list now includes all log forms other than T1's (T1b, T3, certificate, input–output), the max-over-goals identity of Prop. 10, the Shtarkov minimax identity, and the parts of Thm 24 not checked. App. B deviation 1 says "all logarithmic and min/max-over-goals forms are derived on paper from the multiplicative Lean statements".
4. Support-restricted Λ: the one-line argument (apply each result to the system restricted to the support) is in Sec. 3, and the item is on the not-checked list.
5. Sequential = pure instance of T1: said in the text ("its content is the reduction") and in App. B deviation 7.
6. Labels (a)–(e) are replaced by descriptive names in Table 2 (all green on self, green iff equal, rank lemma, multiset count, two-pass, candidate filtering, indistinguishability).
7. REPORT.md: the stale sentence is replaced (it now points to `twoPass_eq_feedback`), the NOT-checked list is copied from the paper, the counts are updated, and the round-2 sections are added. README is updated.
8. `control_le_revelation_log'` derives s0 > 0 from T1 and assumes only s > 0 (R:30).
9. Randomized Wordle ceiling in Lean: **not done** (optional suggestion). It stays on the not-checked list.
10. `chain_rule_rounds'` with `0 ≤ B t` is added (R:76). App. B deviation 2 mentions both forms.
11. The `#guard`/compiled-test sentence is kept in Sec. 7.

## R3 (action editor)

**M1 (Γ\* = g-leakage; Thm 8 known).** Done; see R1-M1. The g-leakage name is added to the name map in Sec. 2 and to the "what is new" paragraph in Sec. 1.

**M2 (further attributions).**
- (a) Prop. 5 is marked known, with CGZ Thm 2 / ineq. (5), Han–Verdú and Gushchin cited.
- (b) Köpf–Basin 2007 and Köpf–Smith 2010 are cited. After Thm 12 we state what it adds over padded adaptive composition: the maximum over paths of the product of node bounds when alphabets and depths vary by branch.
- (c) Rosas–Mediano–Gastpar is cited (intro, Sec. 2, Shtarkov paragraph).
- (d) Calibration: Lemma 13 is described as a mixture computation and Thm 15 as "a form of T1"; Prop. 28 (general Θ) is listed under extensions with "paper proof". Thm 19 is now Corollary 19 ("Input–output bound"). The contributions list calls these "small extensions and corollaries", and the abstract says "restate, with attribution, the known results … and add small extensions".

**M3 (standalone contribution).** We took option 1: Section 5, Theorem 24 and Proposition 25, summarized above. The prior work we found (Wu et al., Saeidian et al., Cornuéjols et al.) is cited, and the new parts are delimited. We did not add an ML-native worked case (option 2).

**M4 (title/subtitle).** Following the human author's decision, the title is kept without a subtitle. The alternative you offered is implemented:
- The abstract's first sentence carries the scope ("We study one question about a single decision problem…").
- "Makes the analogous move for one part of intelligence" is replaced by "We borrow this move".
- The CRediT row is neutral ("posed the research question and the working definition").
- The epigraph and Fig. 1 caption ("structural only") are kept.

**M5 (abstract and machine-checking).** Done; see R2-M1.

**M6 (companion papers).**
1. Submitting P2 (and P3 when it exists) as confidential supplementary material and disclosing the split in the cover letter are actions for the author at submission. Flagged.
2. All P3 numbers are removed (40/80→73/80, "about 3 bits", "0.3%"). Sec. 9.2 now gives only qualitative pointers and says P3 is "in preparation".
3. Sec. 8 now says "consistent with" and defines Δ_{T,K}, noting that the scratchpad changes the strategy, not a fixed channel.
4. The WordleBot sentence is dropped.
5. P1's bibliography now lists both companions as "Kyriacou, Stylianos and Claude (Anthropic) agents", consistent with the multi-author main versions. **P2's own `refs.bib` entry for P1 ("and others") is outside this revision's file set**, because P2 is being revised concurrently. Flagged for the P2 fixer and integrator.

**M7 (authorship/JMLR).**
- (a) The TMLR clause "LLMs are not eligible for authorship" is quoted in the AI Contribution Statement, with arXiv and COPE.
- (b) The responsibility statement is now specific: what the author did (posed the question and working definition, set direction and constraints, reviewed outputs and decided at each milestone), and on what verification rests instead of his reading (the Lean kernel, full paper proofs in App. A, NUMBERS.md).
- (c) Credit made consistent. The acknowledgements credit the internal AI reviewer with proposing normalization by Γ\*. The contribution table credits the orchestrating agent with the efficiency ratios "built on attainable control (proposed in an internal AI review)" and with the value-of-r-bits theorem. Γ\* itself is attributed to Alvim et al.
- (d) Dual record: by the human author's decision both builds are kept. `main_submission.pdf` is the version for submission, and only it would circulate under review.
- (e) Keywords are reduced to five. E-mail and postal address: **deferred to the author** (to be confirmed). The affiliation is unchanged.

Minor:
1. ε clash: the leak probability is now β.
2. "Ceiling ratio" now means Γ/R only; ρ is the "conversion ratio" and κ is "channel relevance" (App. C fixed).
3. Revision-history wording removed: "earlier version… η" (Sec. 3), "first round of review" (caption, now "internal AI review"), "four referee reports on the combined manuscript" (acks), and "combined study from which this paper was split" (Sec. 9.2).
4. Measure-theoretic wording is now "measurable" everywhere. The abstract and scope say that only the main bound is extended to measurable spaces.
5. Alvim 2012 gains are in [0,1]. After T1 the text says nonnegative gains are covered by the same proof and by Alvim et al. 2014/2020. Sec. 2 says "gain functions g: W×X → [0,1]".
6. McIver et al. POST 2014 is cited for the Blackwell/g-leakage ordering.
7. Added and verified: Rosas et al. 2020; Köpf–Basin 2007; Köpf–Smith 2010; Saeidian et al. 2023 (TIT 69(12):8054–8080); Alvim et al. CSF 2016 (DOI 10.1109/CSF.2016.13); Lu et al. 2023 (FnT ML 16(6):733–865); Arumugam–Van Roy ICML 2021 (PMLR 139:373–382); Polani et al. ECAL 2001 (LNCS 2159:704–713); Kostina–Hassibi TAC 2019 (64(11):4525–4540).
8. Corollary 19 says "T1 per goal followed by T4's summation". The "no coding theorem" sentence is kept.
9. Probe designs are condensed to two sentences with three citations. The formal "Relation to existing tests" paragraph is kept, shortened.
10. Length: the verbatim Lean listings (≈3 pp.) were removed, and the room went to the new theorem; see summary item 4.
11. Bibliography:
    - URLs/DOIs added for `dwork2015generalization`, `oren2024proving`, `chen2016bayes` and `grunwald2007mdl`.
    - Shtarkov: we also could not confirm the translation pages 175–186. The entry now cites the original (Probl. Peredachi Inf. 23(3):3–17) and only notes that a translation exists.
    - Companion entries now read "manuscript in preparation" / "in preparation (working title)".
12. Sec. 7 keeps the explicit split (87 = 79 + 8). The number is not used alone anywhere.
13. Fig. 1 caption is kept (no subtitle was adopted).
14. "Attained … by the consistent agent (Proposition 23)" (Sec. 6.1).

## Files changed

- **Paper:** `papers/p1_theory/`
  - every `sec_*.tex` except `sec_ethics.tex` and `sec_repro.tex`;
  - new `sec_value.tex` and `app_proofs_value.tex`;
  - `app_proofs.tex`, `app_lean.tex`, `app_synth.tex`, `main.tex`, `refs.bib`, `NUMBERS.md`;
  - new `scripts/value_bits.py` and `scripts/out/value_bits.json`;
  - rebuilt `main.pdf` and `main_submission.pdf`.
- **Lean:** `lean/`
  - new `MTI/MTI/Budget.lean` and `MTI/MTI/Round2.lean`;
  - `MTI/MTI.lean`, `MTI/Axioms.lean`, `axioms_output.txt`, `REPORT.md`, `MTI/README.md`.
