# Paper T, round 1: theory referee report

**Scope.** Information theory, decision theory and learning theory. I checked every theorem and proof in `main.pdf` (53 pp) and `supplement.pdf` (21 pp) against the sources (`sec_*.tex`, `supp_*.tex`), the ledger `V3/theory/THEOREMS.md`, the Lean statements I needed (`Decomp.lean`: `gamma_unique`, `pipeline_price_le`) and the scripts. I re-ran `V3/theory/scripts/{core_checks,dual_role,anatomy_compute}.py` and `V3/paper_T/scripts/engineering_example.py` on copies in scratch: 16/16, 6/6 and 9/9 checks pass, and the engineering example reproduces every number in the paper. I also wrote independent checks (`mychecks.py`, since deleted) for the items marked [N] in the verified list. Attributions were checked against the literature: EGI TIT 2021 Cor. 1, Good's weight of evidence, Kakade–Langford, the Hilbert metric in filtering and robust Bayes, AIVAT, and rational inattention.

## Summary

The mathematics is sound. I found no false theorem in the core: the experience theorem and its chain rules, the characterization of R, the uniqueness of Γ, the decomposition and its signs, the zero-budget reduction, the knowledge theorem, the value LP, the Hilbert, goal-coarsened and α-interpretation bounds, the rates results and RB scoring. Every proof I checked goes through, several of them line by line (Thm 4.1, 4.2(ii), 4.3(ii)–(iv), 5.3, 5.4, 6.1, 7.1(i) and (iv), 8.1–8.4, 11.1(c), 11.3, 11.4, 12.2). The new results hold up. They are:

- the α-interpretation bound (Hölder with f^{α'} ≤ f; correct, including the asymmetric weight a·ã);
- Hilbert tightness via a two-action construction (exact to 1e-15 in my check);
- the zero-budget reduction;
- the sequential hybrid decomposition, including the stepwise Hilbert bound through max-of-linear functionals.

The problems sit in three places:

1. the **per-component prices of computation** (Thm 10.3), whose definitions do not support parts (c)/(d) as stated and whose decision price is not a price of computation;
2. one **false measurement claim** (luck-adjusted posterior scores on fixed sets, Thm 12.3);
3. a set of smaller statement, tie-breaking and cross-reference defects, many of them left over from adapting P1/P4 text.

## Recommendation

**Minor revision.** The three MAJOR items below are must-fix, but each is local: definitions and wording, not the architecture. No headline result changes.

---

## MAJOR

**M1. Per-component prices of computation: the definitions do not support Theorem 10.3(c)–(d) as stated** (`sec_compute.tex`, display before Thm `thm:prices`; ledger 10.11).

- **What the text says.** Δ_int(T_i) = log(s*_τ / max_b s_q(b)) is defined for the *agent's* channel τ, and Δ_dec(T_d) = log(s_q / max_d s(q,d)) for the *agent's* beliefs q.
- **What (d) needs.** (d) claims Δ_comp(T) ≤ Δ_acq(T_a) + Δ_int(T_i) + Δ_dec(T_d). With agent-relative definitions the right side does not telescope to log(s*_K / s_pipeline), and the inequality can fail.
- **Counterexample.** Take an agent whose τ is uninformative. Then Δ_int = Δ_dec = 0, so the right side is just Δ_acq(T_a), and Δ_acq(T_a) = 0 if T_a buys the optimal strategy. But interpreting that strategy's transcript may need a large T_i, so Δ_comp(T) > 0.
- **What the proof and Lean actually use.** The supplement proof ("evaluated on the best bounded belief map and the best bounded strategy"), `anatomy_compute.py` (Δ_dec is computed relative to the best bounded belief) and Lean `pipeline_price_le` (chain s_aT → s_iT → s_dT) all use **chained** definitions.
- **Fix.** Define two families and say which theorem uses which:
  - pipeline prices, chained: Δ_int^pipe(T_a,T_i) = log(s*(τ_{T_a}) / s_q(b_{T_i}; τ_{T_a})) and Δ_dec^pipe = log(s_q(b_{T_i}) / s(d_{T_d}; b_{T_i})). These serve (b) and (d).
  - agent-relative prices. These serve (c).
- Also note that (d) is only checked numerically in a one-shot setting with no acquisition stage (the script fixes the channel), and that "joint" there is a maximum over pipeline agents only.

**M2. Δ_dec is not a price of computation, and the stage attribution depends on how beliefs are represented** (Thm 10.3(a)–(c), Example `ex:invert`, `sec_decision.tex` last paragraph).

- **The decision price does not vanish at full budget.** Decision maps are (h, q_h) ↦ Q(·|h), and the classes "contain every map" beyond T_max. So at full budget Δ_dec(T_max) = log(s_q / max_d s(q,d)) = log(s_q/s*_τ) = −L_int ≤ 0 (the best map recomputes the posterior from h).
  - Even with maps of q alone, the limit is log(s_q / max_{d:q↦a} s) ≤ 0, nonzero whenever beliefs are systematically wrong.
  - (a) rightly omits Δ_dec from "vanish at T_max". But then the sentence "the price of computation is the part of each loss that no T-bounded component avoids" is false for the decision stage: at unlimited computation it is a belief-error *correction*, not a computational price.
- **The attribution depends on belief representation.** Example 10.4 (inversion) asserts that "the whole price sits at the decision stage: the posterior is a point mass, so interpretation is free". That holds only if a belief may be represented implicitly ("the posterior given o", cost O(|o|)). If beliefs must be explicit distributions or samplers, computing q_h = δ_{f⁻¹(o)} *is* inversion, and the whole price moves to interpretation.
- **Fix, in two parts:**
  1. Define the decision price relative to the unbounded optimum of the same class, Δ_dec(T) = log(max_{d∈D_∞} s(q,d) / max_{d∈D_T} s(q,d)) ≥ 0, and report the signed quantity log(s_q / max_{d∈D_T} s(q,d)) separately under another name ("decision-stage correction"). Alternatively restrict D to belief-measurable maps and state that the limit is then ≤ 0, not 0.
  2. Make the belief representation part of the computation model (explicit vector / sampler / implicit), and say that the stage split of Δ_comp depends on that choice. Reword Example 10.4 accordingly, and the §8 sentence "the decision stage alone loses ω(log n)" with it.

**M3. The luck-adjusted posterior score is *not* unbiased on fixed evaluation sets** (Thm `thm:luck`(a); §12.2 "fixed-set pitfall" paragraph).

- **The error.** Thm 12.3(a) states that "Y − βM **and Z − βM** are unbiased … also conditionally on θ, so on fixed evaluation sets". Since E[M|θ] = 0, E[Z − βM | θ] = E[Z|θ], which is exactly the biased quantity of the fixed-set pitfall (per-board bias up to 0.121 in `measurement.py`). Only Y − βM is unbiased for the set's success on a fixed set. The ledger (12.4) states the correct version ("Y − βM is unbiased (even on fixed sets)"). The paper added Z.
- **How the script missed it.** `luck_checks` draws boards from the prior, so it cannot detect the error.
- **A second problem.** The preceding paragraph ("on a curated set use realized outcomes, or the luck adjustment below") reads as if the adjustment rescues posterior scores on curated sets.
- **Fix.** Restrict the fixed-set clause to Y − βM. Say explicitly that on curated sets the recommended estimator is Y − β̂M with a cross-fitted β̂. Rephrase the pitfall paragraph.

---

## MINOR

1. **Thm 4.1 necessity** (`sec_why.tex`): the family a·log s − log s₀ satisfies (A2) only for a > 0; write a > 0, a ≠ 1. The Lean statement `gamma_unique` matches (A1)–(A4) on (0,1]² exactly. On novelty: the argument is the classical log-ratio characterization (Good 1968 for the weight of evidence; Aczél–Daróczy 1975 for gain-of-information measures). "New as stated" is fine, but cite Aczél–Daróczy alongside Aczél 1966.
2. **Tie-breaking of s_∅ is used inconsistently with Def. 2.3:**
   - (a) In the innate-term example (Thm 6.1(b)) actions 1 and 2 both have uniform value 1/3. The text says the reference "chooses action 1 (1/3 > 0.3)" and ignores the tie with action 2, under which s_∅ = 0 and κ = ∞. State the tie rule or perturb the instance.
   - (b) In Thm 12.1(c) the values κ = 0.49 and −0.74 come from s_∅ = 0.5, the *average* over the tie (`measurement.py`: "taken as 0.5 midpoint for ties"). Def. 2.3 instead prescribes a fixed action. Either adopt the randomized-tie convention in Def. 2.3, or recompute with a fixed tie-break. With π = (0.7, 0.3): if the reference picks world 0, κ = 0 and log(0.3/0.7) = −1.22; if it picks world 1, κ = 1.22 and 0.
3. **"In expectation over task generators, κ ≤ R(P_Z) + κ_innate"** (Intro, Abstract paraphrase). The theorem bounds κ̄ = log(E_μ s_ρ / E_μ s_∅), a log of a ratio of expectations, not E_μ κ; Jensen gives no general ordering. Reword. Also, Thm 6.1(b) reuses π_∅ as "the marginal π_μ", which conflicts with Def. 2.3 (uniform). Name it differently, e.g. "reference r".
4. **Posterior (RB) scores and contamination** (§12.2 vs Prop. `prop:certificate`). RB unbiasedness requires the action to depend only on (h, coins), which is exactly what fails for an agent with an outside channel. Z = v_h(a) then ignores the outside information (E Z ≠ E Y), so RB scores *hide* contamination. State that certificates of outside knowledge must use realized outcomes Y.
5. **Birkhoff misattribution** (proof of Thm 7.2). "Each ratio v(a)/u(a) is a weighted average of p/q" is the non-expansiveness of positive linear maps, not Birkhoff's contraction. A real improvement is available: for S with positive entries, the Birkhoff–Hopf theorem gives d_S(p,q) ≤ tanh(Δ(S)/4)·d_H(p,q), with Δ(S) the projective diameter of S^T's image. This is a strictly contracting, goal-dependent form of the goal-coarsened bound and worth adding.
6. **Hilbert-metric prior art** (Cor. `cor:wrongprior`, Thm 5.3(iii)). The propagation d_H(p_h,q_h) ≤ d_H(π,ρ), with additivity of likelihood misspecification, is standard in nonlinear-filter stability (Atar–Zeitouni 1997; Le Gland–Oudjane 2004, AAP). Cite it next to DeRobertis–Hartigan/Wasserman.
7. **Novelty claims to tone down:**
   - Thm 5.4: the "multiplicative form" of the performance-difference lemma is the logarithm of the same hybrid telescope; say "log-ratio form of the standard hybrid argument".
   - Prop 7.4: "regret ≤ 2TV" is folklore (plug-in decision rules); drop "new as stated" for the TV bounds.
   - Ledger: "Private coins, sequential form … ours" is elementary; fine but marginal.
8. **Rational inattention is not cited** (`sims2003rational` is in refs.bib but unused). Sims 2003, Matějka–McKay 2015 and Caplin–Dean are the economics literature on information-cost-constrained acquisition and decisions, closest to "acquisition + decision with information budget" and to Thm 11.4's Shannon decomposition. Add them to §13 under value of information.
9. **Stale cross-references from the P1/P4 adaptation (supplement):**
   - S2 "Thm 4.4 … The proof in the main text is complete except for two cases": the main text has no proof of Thm 4.4 (it only cites EGI), and kl_α, q₁ are undefined. Insert the 4-line data-processing proof (Sibson DPI applied to Z ~ Bern(S(θ,a)), which also covers α ∈ (0,1] for s = 1; I checked that case numerically).
   - S4 Prop. 6.3(a) "The stated channel P_c": it is not stated in the main text.
   - S7 Prop. `prop:grv` uses conditions (G1)–(G3) that are never stated, although the main text promises "a general sufficient condition is in S7". State them.
   - S7 "Every number … traced in `papers/p1_theory/NUMBERS.md`" should point to `V3/paper_T/NUMBERS.md`.
10. **Reproducibility hash.** `\repohash` = f97f8c1 does not contain `V3/paper_T/scripts/engineering_example.py` (added in 7bfb041), which the paper names. Update the hash to the submitted commit. Supplement scripts live under `papers/p1_theory`, `papers/p4_compute` and `theory/interp`; they exist, but say that they are reused from P1/P4.
11. **Mini-Battleship table** (`tab_minibs`). The trusting agent's max d_H = 83.69 bits is an artifact of the 1e-9 smoothing in `battleship_exact` (the text of §7.1 correctly says d_H = ∞ for an agent that treats noisy answers as noiseless). Report ∞, or footnote the smoothing. The same applies to E D = 15.2 bits.
12. **§11 "components at the rate level"**: "an agent whose prior is wrong operates at a different point of the same curve" is inaccurate. A wrong prior gives distortion *above* the curve D*(k), not another point on it.
13. **Thm 5.4 example**: the 3×3 ceiling "s* = 0.637 ≤ Λ s_OL = 7×0.546 = 3.82" is vacuous. Say so, or drop it as evidence.
14. **Needle corollary (§10.3)**: "success s needs n_c ≥ sN − 1" holds for a *uniform* bump prior. For general priors the bound is n_c ≥ s/s₀ − 1. The preceding "for every prior on the bumps" refers to the Γ bound only.
15. **Wording**: "the value of r revealable bits … is a concave linear program" (Abstract) should read "is the value of a linear program, concave in the budget". Thm 4.3(iii) uses κ' for a constant, which clashes with κ (knowledge).
16. **Def. 2.3 / Thm 5.3**: s_q^0 is defined with an arbitrary a_ρ ∈ argmax, which is inconsistent with the §2.1 tie convention for a_q. Apply the same convention. Nothing changes in the bounds, which hold for every argmax element.

---

## Verified (correct as stated; [N] = independently re-computed by me)

- **§3.** Experience theorem, cardinality, attainable control, identification attains R, adaptive and path-maximum chain rules (induction checked), private coins, sequential theorem (with the copy-the-coin counterexample for outcome-dependent goals), Battleship ceiling counts.
  - Fano with [0,1] gains (DPI via Z ~ Bern(S)) and I ≤ R (Jensen).
  - Peeking example: R = 22.29, I ≤ 0.29. [N]
- **§4.**
  - Thm 4.1: proof step by step; Lean hypotheses match.
  - Thm 4.2:
    - (i)–(ii) proofs, including F ≥ 0 and F ≤ U;
    - (iii) strict monotonicity of C_α(BEC) [N];
    - (iv) C₁ = 0.531 and C_∞ = 0.848 for BSC₀.₁, crossover α* = 1.3537 against BEC₀.₆ [N].
  - Thm 4.3:
    - (ii) Λ(PQ) ≤ Λ_b, G₂ = log(1 + max TV);
    - (iii) the M-ary erasure construction (C_α = α/(α−1)·log(2−β) bounded);
    - (iv) the gap bound (derived independently).
  - Thm 4.4 = EGI TIT 2021 Cor. 1 with 1/γ = (α−1)/α, algebra checked. No violations in 9,000 random [0,1]-gain instances, nor in the s = 1, α < 1 case [N].
  - Thm 4.5(a)–(c); fogged-shot numbers (C₂ = 0.640) [N].
- **§5.**
  - Thm 5.1: signs.
  - Prop 5.2:
    - (i)–(iv): both numerical examples [N];
    - (iii): −max d_H and −L_int bounds.
  - Thm 5.3: identity; (ii)/(iii) via joint-weight ratio invariance; (i)/(iv) reproduced: 55.1% and 59.4%, explicit L_int(K) sequence.
  - Thm 5.4:
    - (a)–(e) proofs (hybrid x_t, stage split, stepwise Hilbert via max of nonnegative linear functionals, static reduction, ceiling);
    - (f) 1×5 per-shot charge 0.415;
    - 3×3 numbers (δ = 0.496, 0.961, 0); s* = 0.637.
- **§6.**
  - Thm 6.1:
    - (a)–(e) via meta-goal S̄;
    - innate example κ = 3.018 (modulo minor 2);
    - 4,000-instance ratios 0.996 / 0.9985 / 0.836 reproduced.
  - Prop 6.2 certificate; Battleship contamination numbers (0.299, 0.035 bits, kl = 1.7e-4) [N].
  - Cor 6.3: including "equality on full-support histories", the wrong-likelihood bound and the tempering closed form.
  - Engineering knowledge example: 0.7675, κ̄ = 0.082, κ_innate = 0.049.
- **§7.**
  - Thm 7.1 (value of r revealable bits):
    - (i)–(iv), including the V/Λ monotonicity argument (uses V ≤ Λs₀) and the rounding proof of (iv);
    - V shape on 200 random systems [N].
  - Prop 7.2:
    - (a), (b) (K₄: miss 1/6 [N]);
    - (c) LP: V(10/9) = 0.9111, Γ* = 0.0177 vs R = 0.152 [N].
  - Strip: 1, 0.585, 0 bits [N].
  - Prop 7.3 (parity/partition example) and Prop 7.4 (greedy, 2/(j+2)).
- **§8.**
  - Thm 8.1: (i), (ii) two-action tightness [N, error 2e-15], (iii) 9.97 / 19.9 bits, unequal supports (S5).
  - Thm 8.2.
  - Thm 8.3: proof re-derived; no violation in 20,000 random instances [N].
  - Prop 8.4: Bregman identity, TV range [TV, 2TV] (the sup can exceed TV; checked by hand), population KL form.
  - Prop 8.5 log-score decomposition and unbiased per-task estimate.
- **§9.** Prop 9.1 subjective/objective (|Δ| ≤ d_H); action theorem, both forms; engineering decision-noise numbers.
- **§10.** Prop 10.2 (iv)/(v). Thm 10.5 (Pascal induction). Thm 10.6 (leaf/call/experiment induction). Resource chain rule (sub-prior induction). Noisy-call Λ (uniform, Gaussian). Memory theorem: (a) via identification ⇒ Λ bound, (b) Fourier sampling; n = 12 values R = 11.29 / 11.82 / 11.99, Γ_pred = 0.69 / 0.91 / 0.99 [N, exact rank distribution]. Oracle proposition. Prices (a), (b), (e) numerics reproduced (0.140/−0.140; 17%; 2,286 strict).
- **§11.**
  - Thm 11.1: (a) simulation argument, (b), (c) submartingale/Azuma/Hoeffding chain, (d).
  - Thm 11.2; Thm 11.3 identity and iff (both directions).
  - Thm 11.4 identity and (i)–(iv): tempered L_int = 0.193, −1 bit, 1 bit.
  - Battleship cells: price 0.262 = drift 0.171 + garbling 0.079 + mismatch 0.011 [N by hand + script].
  - Cor 11.5; Prop 11.6 (BSC: matched at k = 1).
  - Prop 11.7: erasures 0.375 vs 0.189, slack 0.549, zero drift and mismatch.
  - Prop 11.8 (a)/(b)/(b′); Prop 11.9.
  - Prop 11.10: (i) chord argument; (iii) exponent ratio 3.73 [N]; D_na(4) = 0.0810 as a hull of 3/5 looks [N].
  - Prop 11.11.
- **§12.**
  - Thm 12.1 (a)–(d), including the split instance (0, log 1.5)/(log 1.5, 0).
  - Thm 12.2 (tower rule + total variance; E v(1−v) for 0/1 goals); plug-ins satisfy the identity exactly.
  - Thm 12.3 martingale argument, for Y only (see M3).
  - Delta-method SE and sample-size formulas: 200 items at s = 0.5, 600 at s = 0.25.
- **Attributions confirmed:** EGI Cor. 1 (TIT 67(8), 2021); IWK Sec. VI-A / Thm 4 / Thm 5; Good's weight-of-evidence uniqueness (additive in independent evidence, via Cauchy's equation); Kakade–Langford (additive PDL); AIVAT/Zinkevich (RB/control variates in games); Cornuéjols–Fisher–Nemhauser / Ageev–Sviridenko (1 − (1 − 1/b)^b).
