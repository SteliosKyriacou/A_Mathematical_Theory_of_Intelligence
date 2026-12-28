# Referee report, round 4: P1 "A Mathematical Theory of Intelligence". Theory referee (information theory, decision theory, statistical learning theory)

**Scope of this round.** This round covers the material added since round 3:
- Battleship as the running example: Sec. 4.1 `sec_examples.tex` and Cor. `cor:battleship`.
- Sec. "Why revealable information? The α-family" (`sec_alpha.tex`; supplement S3 `app_proofs_alpha.tex`).
- Sec. "Rates in an uncooperative world" (`sec_rates.tex`; supplement S5 `app_proofs_rates.tex`).
- Sec. "Predictions tested" (`sec_predictions.tex`).
- §"Why computation is the open question, and what P vs NP would mean" (`sec_computation.tex`, `sec:pnp`).
- Supplement S4 (`app_proofs_value.tex`) was already checked in round 3. I re-read it and found no regressions.

**Material read:**
- All the files above, plus `sec_intro.tex`, `sec_value.tex` and `NUMBERS.md`.
- `papers/p4_theory/THEORY_P4.md` and the `papers/p4_theory/scripts/` and `results/` directories.
- `exp/eng/predictions/RESULTS.md`.
- `lean/MTI/MTI/Coding.lean` and `Alpha.lean`.
- The round 1–3 reports and responses.

**Independent checks.** All were run in scratch: a clone under `~/.hermes/cache/scratch`, deleted afterwards. Python is the repository venv.
1. **Authors' scripts.**
   - `alpha_family.py`: 28 checks, "FAILS: none".
   - `battleship_example.py`: runs, and its numbers match the text.
   - `p4_theory/scripts/e7_adversarial.py`: 31 checks, all PASS (A–H, including C: 0.200 ≥ 0.152 ≥ 0.127 and D: the M-ary γ₂ values 0.71/0.32/0.12).
2. **Lean.** `lake env lean MTI/Coding.lean` and `MTI/Alpha.lean` both elaborate with exit code 0 and no errors. Every Lean name cited in S5 is defined in `Coding.lean` and appears in `axioms_output.txt`. No `sorry`, `admit`, `native_decide` or new `axiom` in `MTI/MTI/*.lean`.
3. **My own numerical checks** (script `r4_checks.py`, now deleted):
   - *α-family numbers.* C₁(BSC₀.₁)=0.5310 and C∞=0.8480. C₁(BEC₀.₆)=0.600, C₂=0.6405 and C∞=0.6781. Crossing at α\*=1.3537.
   - *Thm `thm:charR`(ii)*, on 3,000 random systems (|Θ|,|O|≤5, k≤3, random [0,1] gains, random priors and policies). 0 violations of s ≤ s₀Λ(PQ) or of Λ(PQ) ≤ Λ_k(P); the largest ratio was 1+2e-16. The formula G₂ = log(1+max TV) is exact on 200 random channels.
   - *Thm `thm:charR`(iv)*: 0 violations on 300 random channels, with α ∈ {1.2, 2, 4, 10} and C_α computed by direct maximization.
   - *Thm `thm:alphacontrol`*: 0 violations in 3,000 random (system, policy, α) instances. The smallest slack was 0.028 bits.
   - *Thm `thm:twolevel`(b) numbers.* For the fogged shot at σ=½, the per-use converse is 0.678, 0.647, 0.617, 0.606, 0.601 for n = 10 … 10⁶, matching S3.
   - *Rates numbers.*
     - Sonar cell: C=0.2781, 1/C=3.596, D_π(0.5C)=0.2841, D_π(2C)=0.0922.
     - Erasure (M=4, ε=½): R_π(0.375)=0.4512, D_π(1)=0.1893.
     - Big-erasure example: R=23.36 bits.
     - Greedy loss: log₂(e/(e−1))=0.6617.
   - *Battleship cells, q=0.17.* D\*(0.5)=0.085 and D_π(0.5)=0.0230 (both correct). The anatomy at k=0.5, however, is **not** all drift; see Major 3.
   - *Battleship strips, by exact DP.* Zero-error expected shots are 3.125 (1×10, length 3, M=8) and 4.375 (4×4, length 3, M=16). For the 1×12 strip with ships of lengths 2 and 3, I get 6.078 under a uniform prior on the 64 distinguishable occupancy patterns, but 6.042 under the generator's uniform prior on the 72 labelled placements (Minor 9).
   - *Predictions.* Every logic number I compared is in `exp/eng/predictions/RESULTS.md`: V(2⁹)=0.347 vs 0.716, i.e. 1.04 bits; 0.548 vs 1; V(2¹⁶)=0.969; AI condition B 0.960 [0.937, 0.994]; and the V-guided vs info-max range 0.017–0.47 bits.
4. **Literature.** Checked against primary sources:
   - Issa–Wagner–Kamath (arXiv 1807.07878, Sec. VI-A).
   - Esposito–Gastpar–Issa (arXiv 1912.01439, Cor. 1 / eq. (45)).
   - Malloy–Nowak (arXiv 1212.1801, Thm 1).
   - Cohen–Zhao (IEEE TIT 2015; TSP 2015).
   - Kurri et al. (arXiv 2209.13862).

---

## 1. Summary

The paper is P1 with its round-3 core: the experience theorem s ≤ Λ(P)s₀ (Alvim et al. 2012), its adaptive chain rule, and the fixed-goal value V(2^r) of Section 5. It now adds four things.

**(a) The α-family.**
- The axioms A0–A3 (relabelling, additivity, garbling monotonicity, normalization) admit a convex set of solutions, which contains every Rényi capacity C_α and the row count U (Thm `thm:nonunique`).
- R = C∞ is the goal-uniform supremum of attainable control. With k actions it becomes log Λ_k. No finite order bounds Γ\* even up to constants (Thm `thm:charR`).
- A Sibson/Arimoto-type control bound Γ ≤ I_α + (α−1)⁻¹ log(1/s) (Thm `thm:alphacontrol`).
- A "two-level" theorem: over n independent uses the best control is nR with no reliability requirement and has rate C₁ at any fixed reliability (Thm `thm:twolevel`).

**(b) Rates in an uncooperative world.**
- A coding theorem for agent-chosen local experiments on an i.i.d. world: a single-letter D\*(k), an every-n converse, achievability, a strong converse under a hard budget and its failure under an expected budget (Thm `thm:coding`).
- A cooperative bound D\* ≥ D_π(kC).
- A telescoping decomposition of the gap into drift, garbling and mismatch (Thm `thm:anatomy`).
- Corollaries: a strict gap, isolated matched points, erasures, noisy probes.
- Locality as the source of the price.
- Adaptivity as a first-order resource.
- Chernoff-type exponents.
- Goal-dependent exploration.

**(c) Predictions tested.** Offline checks on four engineering families.

**(d) A P vs NP discussion** of resource-bounded attainable control.

**Correctness.** Every new theorem, proposition and corollary I checked is **correct**. That covers:
- Thms `nonunique`, `charR`, `alphacontrol`, `twolevel`;
- Lemma `rates-basic`;
- Thms `coding`(a–d), `coopbound`, `anatomy`;
- Cor. `strictgap`;
- Props `grv`, `erasure`, `noisy`, `universal`, `adaptivity`, `goaldep`, `oneshot-rates`;
- Thm `exponent`;
- Examples `owf`, `invert`, `fraction`.

The proofs are complete up to the minor gaps listed below. I checked the strong-converse proof (submartingale Φ_t, Azuma, then conditional Hoeffding) line by line. Its widths and exponents are right. The Lean core of the rates section elaborates.

The complexity statements in §`sec:pnp` are correctly conditional:
- the separations assume one-way permutations, which imply P ≠ NP (indeed NP ⊄ P/poly);
- the P = NP consequences go through Stockmeyer's approximate counting in the polynomial hierarchy;
- the paper correctly says that P = NP would not make exact #P inference easy;
- Heuristica is correctly cited for the worst-case/average-case gap.

There are precision issues (Minor 10).

**What remains.**
- Two attribution problems in Section `sec:alpha`. They affect claims listed as new in the introduction (Major 1).
- An overclaim about the anatomy theorem and an inaccurate description of Gastpar–Rimoldi–Vetterli (Major 2).
- One false quantitative claim in the Battleship-cells example (Major 3).
- The "Predictions tested" framing, which presents verifications of a theorem as empirical tests (Major 4).

All four can be fixed in the text.

## 2. Recommendation

**Minor revision.** The new mathematics is correct and the proofs are careful. The four major items are attribution, calibration and one wrong example sentence. None needs new mathematics. I would not, however, accept the paper with the current novelty list for Section `sec:alpha` or the current "main new result" wording for Thm `thm:anatomy`.

---

## 3. Major issues

### Major 1. Thm `thm:alphacontrol` and Thm `thm:twolevel`(a,b) are in the maximal-leakage literature. The paper must cite those sources and narrow its novelty claims.

**Locations:**
- `sec_alpha.tex`: Thm `thm:alphacontrol` and the remark after it; Thm `thm:twolevel` and the remark after it; the Battleship paragraph.
- `sec_intro.tex`, "What is and is not new": "new are … the two-level statement".
- Contribution 4.

**(a) Thm `thm:alphacontrol` is a known result.** Esposito, Gastpar & Issa (IEEE TIT 67(8), 2021; arXiv 1912.01439, Cor. 1, eq. (45)) prove, for every event E and α > 1:

P_{XY}(E) ≤ exp( ((α−1)/α) · [ I_α(X;Y) + log ess sup_y P_X(E_y) ] ).

- Take X = θ, Y = (o, a), and E = success. For [0,1]-valued gains, make the success event explicit with an auxiliary uniform variable.
- Then ess sup_y P_X(E_y) ≤ s₀.
- Multiplying the logarithm by α/(α−1) gives log(s/s₀) ≤ I_α + (α−1)⁻¹ log(1/s). That is exactly (eq:alphacontrol).
- `esposito2021generalization` is already in `refs.bib` and cited in Related Work for the order-∞ case. It is not cited at the theorem.
- Today the text calls the extension "routine" and attributes only the technique, to Arimoto, Polyanskiy–Verdú and Sason.
- **Fix:** attribute the statement itself to Esposito–Gastpar–Issa (2021, Cor. 1). Keep the Arimoto/Polyanskiy–Verdú lineage for the technique.

**(b) The two-level phenomenon is Issa–Wagner–Kamath, Sec. VI-A.** In IWK (IEEE TIT 66(3), 2020; arXiv v1, Sec. VI-A, Def. 7, Thm 12):
- They define *recoverable leakage* L^C_ε, the multiplicative guessing gain restricted to functions recovered with probability ≥ 1−ε.
- They prove lim_{ε→0} lim_n (1/n) L^C_ε(Xⁿ→Yⁿ) = C(P_{Y|X}).
- By additivity, maximal leakage gives nR with no reliability constraint.
- They argue in words that "a noisy communication system relies on coding, of which there is generally none in the side-channel setting", and that Shannon capacity is lower because it imposes reliability.
- Their Example 12 is the BEC with L = log(2−ε) > C.

That is Thm `thm:twolevel`(a)–(b), with ε → 0 in place of a fixed σ, and the Battleship "fogged shot" moral ("Shannon capacity does not bound one-shot control"). It is also the motivating slogan of Section `sec:rates` ("Communication has an encoder; intelligence does not").

What remains new:
- the **fixed-σ strong-converse form** of (b), obtained via (a);
- general [0,1] gains with blind value s₀ in place of guessing a function U;
- the interpolation (c), which is immediate from (a).

These are worth keeping, but the theorem should be attributed accordingly.

**Fix:**
- Cite IWK Sec. VI-A at Thm `thm:twolevel`, in the remark after it, at the start of Section `sec:rates`, and in the introduction.
- Replace "new are … the two-level statement" with "the fixed-reliability strong-converse form for general gains".
- Rephrase contribution 4 to match.
- Check the theorem and section numbering in the TIT version. I verified arXiv v1 only.

**Related, minor.** IWK Thm 5 (maximal gain leakage equals maximal leakage, for a fixed joint distribution) is the fixed-prior half of Thm `thm:charR`(i). It should be cited next to Alvim et al. (2014).

### Major 2. Thm `thm:anatomy` is a telescoping identity. Calling it "the main new result of this section" overstates it, and the description of GRV (2003) is inaccurate.

**Locations:**
- `sec_rates.tex`: the sentence before Thm `thm:anatomy` ("its exact decomposition is the main new result of this section") and the paragraph after it ("Gastpar et al. gave conditions of the last two kinds").
- `sec_intro.tex`: "The uncooperative world" paragraph and the "new" list.

**(a) The identity is trivial.**
- kC − R_π(D) = [C·E N − I(θ;H_N)] + [I(θ;H_N) − I(θ;a)] + [I(θ;a) − R_π(D)] is the sum of the three slacks in the chain of Thm `thm:coopbound`.
- The "iff" adds a routine continuity argument.
- S5 says this itself: in Lean the identity and the "iff" are the *algebraic* `price_split` and `zero_price_iff`.

**(b) The GRV description is wrong.** Gastpar–Rimoldi–Vetterli's optimality analysis of a single uncoded use rests on the same chain R(Δ) ≤ I(S;Ŝ) ≤ I(X;Y) ≤ C(Γ). Their necessary and sufficient conditions cover all three slacks:
- the source law must be capacity-achieving for the channel, under the cost they are free to choose;
- the decoder must be information-lossless;
- P_{Ŝ|S} must achieve R(Δ).

So GRV is not restricted to "the last two kinds". Their first condition is the one-step version of the drift term.

**(c) What is genuinely new** is the *adaptive* drift term and the consequences drawn from it:
- Cor. `cor:strictgap`: a strict gap from the first experiment when π is not capacity-achieving;
- Prop. `prop:grv`: matched points are isolated;
- Prop. `prop:erasure`: the whole loss is garbling;
- Prop. `prop:noisy`: no reliable rate.

These results, not the identity, carry the section.

**Fix:**
- Call Thm `thm:anatomy` a lemma or a "decomposition", and move the "main new result" emphasis to the corollaries.
- Say that the single-use version of all three conditions is GRV's.

### Major 3. The Battleship-cells example states something false: "All of the price is drift"

**Location:** `sec_rates.tex`, paragraph "Battleship cells" (right after Cor. `cor:strictgap`).

The paragraph quotes the price at k = 0.5 (0.085 against 0.023) and then says "All of the price is drift: … 0.342 bits of each shot are wasted". At k < 1 that is false:
- The only optimal strategies shoot with a coin-decided probability k and guess water otherwise.
- Their action is a(θ) = θ if shot and 0 otherwise.
- So I(θ;H_N) = k·h(q), while I(θ;a) = h(kq) − q·h(k) is strictly smaller.

At k = 0.5, q = 0.17 I compute:

| | Total price | Drift | Garbling | Mismatch |
|---|---|---|---|---|
| bits | 0.262 | 0.171 | 0.079 | 0.011 |

S5 correctly states the anatomy only at k = 1 (1 = 0.342 + 0 + 0 + 0.658). The same caveat explains why the sonar statement is restricted to "the computed vertices of D\*": time-sharing between vertices creates garbling and mismatch.

**Fix:** say "At k = 1 all of the price is drift", or give the k = 0.5 split above. Also add one sentence noting that time-sharing between vertices always creates garbling and mismatch.

### Major 4. "Predictions tested" presents verifications of a theorem as empirical tests

**Locations:** `sec_predictions.tex`; contribution 3 in `sec_intro.tex`; the abstract, if it mentions the section.

**(a) Diminishing returns.**
- s ≤ V(Λ_K) is a theorem (Thm `thm:value` with Cor. `cor:card`).
- For the reference policies, success is computed exactly under the same prior used to compute V. The "939/939 checks" therefore cannot fail unless the code has a bug. They verify the implementation, not the theory.
- Only the AI-agent comparison has sampling content, and there the outcome depends on an adjustment. In `RESULTS.md`, condition B's raw truncated-posterior success at k = 16 on the 20 tasks is 0.989 [0.976, 0.996]. That is *above* V(2¹⁶) = 0.969.
- Agreement with the bound is restored only by the control-variate correction, which uses info-max on the same tasks.
- This is legitimate: the bound is a prior-average statement and the 20 tasks are easier than average. But it should be stated openly. The "test" then reduces to "the prior-averaged estimate is consistent with a theorem about prior averages".

**(b) Goal dependence.**
- Prop. `prop:goaldep` is existential: information maximization *can* be strictly suboptimal.
- Observing a gap in four families cannot falsify it. The observed reversals (logic K ≥ 7, hydraulics K = 4–5, the myopic heuristic losing to info-max) show that the theory makes no directional prediction about the heuristics being compared.

**Fix:**
- Retitle the section "Consistency checks and illustrations on engineering families", or keep the title but state, for each item, which outcome would have contradicted the theory. Where nothing could have, say so.
- Report the raw AI number next to the corrected one.
- In contribution 3, describe the content as "V is markedly below the goal-uniform ceiling on real families" and "goal-directed exploration helps at small budgets". Do not call it a confirmed prediction.

---

## 4. Minor issues

1. **Thm `thm:coding`(c), constant.** The constant is said to be c = c(D, k, d_max). In the proof it also depends on the instance, through the ε-optimal λ and through D\*(k) − D. Write c = c(π, E, d, D, k).
2. **Thm `thm:coding`, closing sentence.**
   - (a) "The operational distortion–budget function is D\*(k), under the expected- and the excess-distortion criteria" needs qualifying: the excess-distortion criterion holds under a *hard* budget only, and part (d) shows it fails under an expected budget.
   - (b) "The best number of goal classes resolved per component is R_π(D\*(k))" has no operational definition, and the agent may extract more than R_π(D\*) bits (I(θ;H_N) can be larger). Define it or delete it.
3. **Definition `def:uncoop`.** "Gains S = 1 − d give additive goals" requires d_max ≤ 1. Otherwise rescale.
4. **Prop. `prop:grv`, hypothesis (G2).** (G2) covers only experiments of capacity C. Experiments of smaller capacity need the γ′ term used in Cor. `cor:strictgap`. Write "with γ₂ := min(γ₂, γ′) > 0", or say so in the proof.
5. **Prop. `prop:adaptivity`(iii) is classical.** The non-sequential exponent is the Chernoff information and the sequential one is the KL divergence (Chernoff 1959; Wald–Wolfowitz 1948 for SPRT optimality; e.g. Tartakovsky–Nikiforov–Basseville 2014). Limit "new as stated" to (i)–(ii). Part (i), "adaptivity is worthless below one look per component", is the nice part.
6. **Related work for the local model and Prop. `prop:universal`.**
   - Sequential probing of independent processes, one at a time, under error constraints is active anomaly detection (Cohen & Zhao, IEEE TIT 61(3) 2015; IEEE TSP 63(11) 2015). Their per-process index policies are the analogue of the decomposition in Thm `thm:coding`(a,b).
   - Universal queries with posterior-matching strategies are the noisy 20-questions literature (Jedynak–Frazier–Sznitman 2012; Chung–Kaspi–Shayevitz–Javidi line).
   - For asymptotic tightness of Lagrangian relaxations of weakly coupled dynamic programs with many i.i.d. subproblems, add a modern reference, e.g. Brown & Smith (Management Science 2020) or Hu & Frazier (2017). Please verify these citations; I did not open them.
7. **Overclaim in the α-section opening.** "The reliability demanded of the agent selects the order": only the endpoints have an operational characterization, α = ∞ with no reliability demanded and α = 1 at fixed reliability. Intermediate orders appear only in the converse (c), and the text itself says achievability in (c) is open. Soften to "selects between the endpoints".
8. **Thm `thm:nonunique`.**
   - The axiom literature now includes a generalized axiomatic QIF framework that covers Sibson's I_α and maximal α-leakage (arXiv 2409.04108, 2024). Cite it next to Alvim et al. (2016).
   - The BSC/BEC rank reversal in (iv) echoes IWK Example 12; acknowledge it.
9. **Battleship strips in Section `sec:rates`.** "Each component uniform over its M placements" with M = 64 for the 1×12 strip with ships of lengths 2 and 3 means uniform over the 64 distinguishable occupancy patterns. The game's generator has 72 labelled placements, and under that prior the zero-error expected number of shots is 6.042, not 6.078. State the prior used.
10. **Precision in §`sec:pnp`.**
    - (a) The "If P ≠ NP" paragraph ends with conclusions that need one-way permutations ("Computation is then a second, independent currency …"). Move them under a separate heading, "Under one-way functions".
    - (b) Feige's 1 − 1/e threshold rules out deterministic polynomial-time algorithms under P ≠ NP. Ruling out randomized agents needs NP ⊄ BPP. Ruling out the *circuits* of Def. `def:bounded` needs NP ⊄ P/poly. The menu gap therefore concerns uniform agents (the "price of optimizing under the prior"), as the text partly says; make that explicit.
    - (c) Make "the price of thinking would be polynomial" precise. For example: for every polynomial p there is a polynomial T with Δ_{T(n)} ≤ log(1 + 1/p(n)), assuming likelihoods and gains are rationals with poly(n)-bit encodings.
    - (d) "Whether the static-world case is easier … is not known" is too broad. For explicitly listed worlds and deterministic tests, an optimal adaptive strategy is a decision tree with at most |Θ| leaves, so the decision problem is in NP (and NP-hard: Hyafil–Rivest 1976), and P = NP *would* make it easy. The open case is succinct priors and noisy outcomes.
11. **Thm `thm:charR`(ii).** The bound s ≤ s₀Λ(PQ) is the column-max step in Alvim et al.'s proof applied to the induced world-to-action channel. "May be folklore" is fair; the closed form G_k = log Λ_k does look new. One more remark would help: by IWK Thm 4 and Kurri et al. (2209.13862), allowing k *guesses* does not change maximal leakage, whereas restricting to k *actions* gives log Λ_k. This contrast is worth a sentence.
12. **Lemma `lem:rates-basic`(ii).** For λ = 0, W₀ involves strategies with E N = ∞. State that Fenchel–Moreau is applied on [0,∞) with D\* extended by +∞ for k < 0, and that λ ≥ 0 suffices because D\* is nonincreasing.
13. **Thm `thm:exponent`(b).** "Equality under the assumptions of Chernoff (1959) or Naghshvar–Javidi (2013)" should name the assumption, e.g. positivity of all pairwise divergences under some experiment, and give the theorem number.
14. **Prop. `prop:oneshot-rates`(a).** The attainment claim needs kn to be an integer. This is said in S5 but not in the statement.
15. **Notation.** "D" denotes the distortion, the menu value D(k) of Sec. 5, the KL divergence D(p‖q), and D\*_θ, all within a few pages. Consider 𝔇 or M(k) for the menu value.

---

## 5. Verified claims

Here "verified" means one of: proof read line by line (P), independent numerical check (N), the authors' script re-run (S), or Lean elaborated (L).

**Section `sec:alpha` / S3**
- Thm `nonunique`(i)–(iv). (P) The Erdős-type argument for f(m) = log m, F ≤ U and F ≥ 0 is correct. (N) The BSC/BEC values and α\* = 1.354. (S)
- Thm `charR`(i)–(iv). (P) (N) on random channels. The M-ary erasure ratios 2.25 and 5.04 were recomputed.
- Thm `alphacontrol`, including the s = 1 and α < 1 cases. (P) (N)
- Thm `twolevel`(a)–(c). (P) The fixed-σ converse sequence 0.678 → 0.601 was recomputed. (N)
- Battleship paragraph:
  - I_α of a deterministic channel equals the Rényi entropy of order 1/α. (P)
  - s\* = (1+β)/2. (P)
  - C₂(BEC₀.₆) = 0.640. (N)

**Section `sec:rates` / S5**
- Lemma `rates-basic`(i)–(iii). (P)
- Thm `coding`:
  - (a) simulation argument, (P) and Lagrangian form `lagrangian_converse` (L);
  - (b) (P);
  - (c) Azuma and conditional Hoeffding, with the stated exponents (P);
  - (d) the counterexample, D\*(½) = ¼ (P) and `expected_budget_counterexample` (L).
- Pooling numbers 0.200 / 0.152 / 0.127. (S)
- Thm `coopbound`. (P)
- Thm `anatomy`: the identity and the iff. (P) (L, algebraic part)
- Cor. `strictgap`. (P) The cell numbers D\*(0.5) = 0.085 and D_π(0.5) = 0.023 (N). The anatomy at k = 1 is correct; at k < 1 it is wrong (Major 3).
- Prop. `grv`, with the binary and M-ary instances. (P) γ₂ = 0.71 / 0.32 / 0.12. (S) Sonar values 0.284, 0.092, 1/C = 3.60. (N)
- Prop. `erasure`: the formula, the strictness, and "garbling only" with uniform guessing. (P) The values 0.375, 0.451, 0.549 and 0.189. (N)
- Prop. `noisy`(a), (b), (b′). (P) The Malloy–Nowak Thm 1 paraphrase, including the "uniform coordinate-wise" restriction, is accurate (checked in the source).
- Prop. `universal`. (P, modulo the block version of Thm `coopbound`, which is standard)
- Prop. `adaptivity`(i)–(iii). (P) (S) The values 0.832 and 0.223 nats, ratio 3.7. (N)
- Thm `exponent`: (a) converse and SPRT achievability; (b) converse. (P) The asymmetric limit 0.898. (N)
- Prop. `goaldep`: the minimal four-world example. (P)
- Prop. `oneshot-rates`(a)–(c). (P) Λ(BSC₀.₂^(k)) = 1.6, 1.6, 1.792, 1.792 (P, S). R = 23.4 and C₁ = 0.3. (N)
- Battleship strip shot counts 3.125 and 4.375 (N). 6.078 is correct under the 64-pattern prior (N; Minor 9).

**Section `sec:examples` (Battleship)**
- One-ship 1×5 strip: s\* = 1 with one question; s\* = 3/4 with a shot at tile 1, 2, 4 or 5; s\* = ½ at tile 3. (P)
- Shot Λ ≤ 2k + 1 = 9, and the first shot has at most 5 outcomes. (P)

**Section `sec:computation` / §`sec:pnp`**
- Remark `rem:echo`. (P)
- Examples `owf`, `invert` (including "c = 1 impossible") and `fraction`. (P) The hybrid bound gives s\*_T ≤ 2^{−j} + jε, and 2^j·j·ε → 0.
- "One-way permutations ⇒ P ≠ NP". (P)
- Stockmeyer, and PH collapse to P under P = NP. (P)
- PSPACE-completeness of finite-horizon POMDPs (Papadimitriou–Tsitsiklis). (P)
- Feige's (1 − 1/e + δ) threshold under P ≠ NP. (P)
- Greedy loss 0.66 bits. (N)
- Merrill–Sabharwal: polynomially many chain-of-thought steps recognize exactly P, with generalized pre-norm. (P)
- Raz: parity learning needs quadratic memory or exponentially many samples. (P)

**Section `sec:predictions`**
- The quoted logic numbers match `RESULTS.md`. The airfoil, hydraulics and control numbers were not independently recomputed.
