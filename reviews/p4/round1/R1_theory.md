# P4 "The Price of Computation: Control from Experiments, Simulator Calls and Thinking" — Referee report R1 (theory)

Referee focus: learning theory, information-based complexity (IBC), computational complexity.
Material reviewed: `papers/p4_compute/` at HEAD 20d1896 (main.tex, main_submission.pdf, 25 pp; all `sec_*.tex`, `app_proofs.tex`, NUMBERS.md, THEORY.md skimmed, `scripts/`, `results/`), `lean/MTI/MTI/Compute.lean` (unchanged since the cited commit ceb5caa), and companion P1 (cited by result name only).
What I ran (fresh clone in scratch, deleted afterwards): the full `lake build` (symlinked `.lake/packages`, under flock); `lake env lean Axioms.lean`, diffed against `lean/axioms_output.txt`; all seven theory scripts; an extended run of `diagnostic_power.py` (confusion matrices at n = 20, 50, 400); and hand checks of every proof in Appendix A.

## Summary

The paper adds two resources to P1's information currency, control Γ = log2(s/s0) bounded by revealable information R:
1. Simulator calls. A simulator is modelled as an unknown but determined function in a class F. The paper proves s ≤ B_exp·N_F(k)·s0, where N_F(k) is the adaptive information cardinality (the number of distinct answer transcripts). This is bounded by the adaptive Sauer–Shelah count Σ_{i≤d} C(k,i)(m−1)^i.
2. Internal computation. It is modelled as a restriction Q_T of the policy class, under axioms (M1)–(M4).

Built on these are:
- a resource chain rule, Γ*(m,k) ≤ min{Γ*_sim(k)+R_exp(m), Γ*_exp(m)+R_sim(k)}, with corollaries on irreducible experiments and exchange rates;
- properties of Γ*_T: a chain rule under hard-wiring, computational garbling and a Blackwell-equivalence counterexample;
- a restatement of Raz's parity theorem in control units, with a prediction corollary;
- a conditional oracle-versus-computation separation;
- a three-test diagnostic of the binding resource, with a power study;
- LLM experiments, which are outside this report except where they rely on the diagnostic.

On correctness, every theorem I checked is right as stated: Theorems 2, 3, chain (i) and (ii), Proposition exactness, Corollary Lipschitz, Proposition noise, Proposition Γ*_T, Theorem memory and Lemma Fourier sampling. The inductions in Appendix A are sound. The Lean file builds and its 12 audited statements use only the three standard axioms. Every theory number in the paper reproduces exactly from the scripts.

The problems lie in four other places:
- prose that claims more than the theorems give (the Lipschitz "log2(k+1) bits" claim in the abstract and introduction);
- the statistical logic of the diagnostic, which labels an agent "information-limited" whenever a low-powered test fails to reject;
- a worked example that contradicts the paper's own definition of "information-limited";
- novelty claims for three items that are known in essence: the prediction corollary of Raz, the Blackwell counterexample, and the m-ary transcript count.

The quantitative content of the irreducible-experiment and exchange-rate corollaries is also vacuous on the paper's only worked instance.

## Recommendation

**Major revision.** The theory is correct, honestly scoped in most places, and well supported by machine checks. The required changes are in the claims (abstract, introduction, novelty statement), the diagnostic's decision rule, and one example. None of them needs new theory beyond an equivalence test and a non-vacuous instance of the corollaries.

## MAJOR issues

**M1. The Lipschitz "log2(k+1) bits" claim is stated for all Lipschitz functions; it holds only for priors supported on the bump family.**
- Locations: Abstract ("log2(k+1) for global optimisation of Lipschitz functions even with exact answers"); Introduction, contribution 2 ("k exact evaluations give Γ ≤ log2(k+1) for every goal"); sec_sim, paragraph after Corollary `cor:lip` ("k exact real-valued evaluations reveal at most log2(k+1) bits, i.e. log2(k+1)/k → 0 bits per call"); sec_chain ("log2(k+1)/k exactly for needle classes" is fine).
- Corollary `cor:lip` itself is correctly qualified ("for every prior supported on {f_1,…,f_N}"). Without that qualifier the claim is false.
- Counterexample. Take D = 1 and f_j(x) = −L|x − c_j| with N centres spaced more than 2ε/L apart. One exact evaluation at x = 0 returns L·c_j, which identifies j. The goal "output an ε-maximiser" then gives s = 1 against s0 = 1/N, so Γ = log2 N with k = 1.
- Over the whole Lipschitz class, exact real-valued calls have unbounded revealable information. The bump construction is a minimax (worst-prior) statement, not a per-class one.
- Fix: in all three places, say "for the bump (needle) priors that realise the classical lower bound", or "in the worst case over priors". State explicitly that Theorem 3's m-level count is infinite for real-valued answers. The corollary escapes this only because each answer is a deterministic relabelling of a binary indicator ("is the needle in cell(x)?"); say so in the proof.

**M2. The diagnostic's decision rule treats "T1 not rejected" as evidence of being information-limited. At the paper's sample sizes this labels most below-ceiling agents information-limited.**
- Locations: sec_diagnostic, Definition `def:binding` and the "Test design" paragraph; Abstract ("Three one-sided tests decide whether…"); the experiments wherever a cell is called information-limited.
- (a) Inconsistent with the definition. Definition `def:binding` uses a margin ε (Γ ≥ Γ*_k − ε). Test T1 has no margin: it tests H0: s ≥ s*_k, and "not rejecting T1 labels the cell information-limited". That is acceptance of the null, so the label is the default whenever power is low. T2 likewise ignores ε.
- (b) Quantified with the authors' own simulator (`diagnostic_power.py`, 400 replications per cell; I added n = 20):

  | games per cell n | true type | labelled "info" | "compute" | "plateau" |
  |---|---|---|---|---|
  | 20 | info | 0.96 | 0.01 | 0.03 |
  | 20 | compute | **0.72** | 0.14 | 0.14 |
  | 20 | plateau | **0.75** | 0.04 | 0.21 |
  | 50 | compute | 0.44 | 0.35 | 0.21 |
  | 50 | plateau | 0.53 | 0.04 | 0.44 |
  | 400 | compute | 0.00 | 0.99 | 0.02 |

  The computation-limited and plateaued agents sit at s ≈ 0.23 against a ceiling of 0.35, about 0.6 bits below it. At n = 18–24, the sample size of every experimental cell, about three quarters of them are labelled information-limited.
- The paper reports only the diagonal (correct-classification rates), which hides the direction of the errors. "About 1−α by design" for information-limited agents holds only for agents exactly at the ceiling.
- Fix:
  - Replace T1 with an equivalence or non-inferiority test (e.g. a TOST-style test of H0: s < s*_k·2^{−ε} at level α), so that "information-limited" is a rejection, not a default. With n ≈ 20 most cells will then be "unresolved"; report that as a fourth label.
  - Put the same margin ε into T2.
  - Report full confusion matrices, including n = 20.
  - Soften the abstract ("decide" → "screen", or "classify when adequately powered").

**M3. The posterior-sample Battleship example calls an agent information-limited although the paper's own data show it is about 0.14 bits below the ceiling.**
- Location: sec_diagnostic, paragraph "Posterior samples as the computation budget" and Table `tab:bscompute` ("computation-limited up to about 16 samples, information-limited from about 64").
- Under Definition `def:binding`, an agent is information-limited iff Γ ≥ Γ*_k − ε, where Γ*_k is the best 4-shot strategy's attainable control. In the same table, the 1-sample agent's own experience has attainable control 0.842 bits (`battleship_compute.py`: s*_post = 0.502, s0 = 0.2803; 5,000 games). That strategy is a 4-shot strategy, so Γ*_k ≥ 0.84 bits, up to Monte Carlo error.
- The exact-posterior agent has Γ = 0.705 bits and own-experience 0.711 bits. It is therefore ≈ 0.14 bits below Γ*_k, and flat in effort from 64 samples on. In the paper's taxonomy that is an acquisition plateau, not information-limited. This is exactly the phenomenon the paragraph then describes: greedy shooting gathers less relevant information.
- Fix: relabel ("computation-limited up to ~16 samples; from ~64 samples conversion is exhausted and the residual gap to Γ*_k ≥ 0.84 bits is acquisition"). Better, compute Γ*_k exactly by dynamic programming over the 956 boards, which is cheap at this size, and add it as a table row. The example then illustrates all three labels.

**M4. Three novelty claims cover results that are known in essence.**
- Location: Introduction, "What is new and what is not"; sec_related.
- (a) Prediction corollary of Raz (Theorem `thm:memory`(b), "new … via a Fourier-sampling lemma"). Garg, Raz and Tal (STOC 2018, `garg2018extractor`, already cited for the extension), Section 4.4 "Lower bounds for weak learning", prove that a memory-bounded branching program cannot output a hypothesis h_v: A → {±1} with non-negligible correlation with the true parity. That is the prediction statement, with memory Ω(n²) for parity. The paper's Fourier-sampling reduction, from Raz's Theorem 1 with c < 1/20, is a clean self-contained derivation of the same statement (a Goldreich–Levin / Kushilevitz–Mansour-type reduction). Present it as such; it is not a new result.
- (b) Blackwell-equivalent channels with different Γ*_T (Example `ex:blackwell`, Proposition `prop:gT`(v)). Xu et al. (ICLR 2020, `xu2020usable`, already cited) state as a headline property that computation can create usable information, in violation of the data-processing inequality, using decryption, a bijection, as the example. P1's inversion goal is the same point. The exhaustive De Morgan-formula curve is a nice concrete instance; call it an illustration, not a new result, and cite Xu et al. at the example.
- (c) The m-ary transcript count (Theorem `thm:count`) is credited only to Ben-David–Pál–Shalev-Shwartz for m = 2. Rakhlin–Sridharan–Tewari (NeurIPS 2010 Thm 3; PTRF 2015; JMLR 2015, eq. (9)) give N(0,G,T) ≤ Σ_{i≤d} C(T,i)k^i for {0,…,k}-valued classes with sequential fat-shattering fat_1 = d. Their dimension is at least Daniely's multiclass Ldim, so the paper's form with Daniely's Ldim is slightly sharper. The statement is still essentially theirs; cite it. The deterministic-call part of Theorem `thm:simpriced` is also the classical decision-tree leaf-counting bound (log #leaves) composed with T1. Say so in the IBC paragraph.

**M5. The irreducible-experiment and exchange-rate corollaries give only trivial bounds on the paper's own instance; their counting content needs a non-vacuous example or a sharper form.**
- Locations: Corollaries `cor:irreducible` and `cor:exchange`; the multi-fidelity example (Table `tab:mf`); Abstract ("some real experiments cannot be replaced by any number of simulator calls").
- The qualitative statement "if Γ*_sim(∞) < γ, some experiment is needed" is definitional and does not use Theorem `thm:chain`. The theorem's content is the count ⌈(γ − Γ*_sim(∞))/r_exp⌉.
- In the multi-fidelity example r_exp = R_exp(1) = 2.81 bits, which exceeds the whole ceiling log2(1/s0) = 1.65 bits. The count is therefore 1 for every target. Likewise e(m) ≥ Γ*_exp(m)/log2 3 gives e(1) ≥ 1 and e(2) ≥ 1, against the exact 2 and 4. The sentence "three experiments … by no number of calls, as Corollary `cor:exchange` requires" restates the definition of e(m).
- Fix:
  - Add an instance where the corollaries bind non-trivially, e.g. noisy real experiments (a BSC or erasure read of f with small Λ, so r_exp is a fraction of a bit), and compare the bound with the exact minimum number of experiments from the same dynamic program.
  - Or state the sharper per-strategy form that the proof already gives, s*(τ) ≤ B_exp(τ)·s*_sim(k(τ)) with B_exp(τ) over the experiments actually used, and say plainly that the goal-uniform R_exp makes the bound loose for single goals.
  - Rephrase the abstract sentence so that it does not suggest the chain rule is needed for the qualitative claim.

## MINOR issues

1. **Definition of Ldim (sec_sim, before Theorem `thm:count`).** The paper defines "Ldim(F) ≤ d iff for every x at most one class F_x^y has Ldim ≥ d", which recurses on subclasses. For infinite classes (the Lipschitz corollary uses one) this recursion is not well-founded. Recurse on d instead, as Lean does: Ldim ≤ 0 iff all members agree; Ldim ≤ d iff for every x all but at most one answer class have Ldim ≤ d−1. Or use shattered trees, and cite Daniely et al. for the multiclass tree definition.
2. **Notation clashes.** m means answer levels in Section 3 and number of experiments in Section 4 (patched with m_lev). e(τ) is the experiment count while e(m) is the exchange rate. "T1" is P1's experience theorem in Section 2 and the ceiling test in Section 7. Rename: levels → ℓ or q, exchange rate → κ(m), tests → C1–C3.
3. **Proof of Theorem `thm:chain`.** "It uses only that the single-resource values are monotone and positively homogeneous": it also uses V_sim(π',k) ≥ Σ_y V_sim(π'1_{W_y}, k−1) (query first, then play optimally on each part) and the analogous property of V_exp. State all three properties.
4. **Lean ↔ paper, chain rule.** `chain_value_later`/`chain_value_earlier` give the factor Λ̄(P₂) = Σ_{o₂} max_{θ,o₁}, a union over the adaptations of the second block. For an adaptive simulator block this can exceed N_F(k). So Lean proves two-block (i) and the Γ*_T chain rule, not two-block (ii) with N_F(k). Say so in Table `tab:lean`. The docstrings are also swapped relative to the names: `chain_value_later` is documented as "value of the earlier block". Rename one or the other.
5. **Lean scope.** Experiments in `MTree` are deterministic, and `sim_priced_control` gives |E|^e, not B_exp. Table `tab:lean` already says "same case"; spell out "deterministic experiments, bound |E|^{e(τ)}" in that row. The linter flags an unused `[DecidableEq E]` in `sim_priced_control`. `LdimLe es d univ` is over all of Θ rather than supp π, which is harmless; mention it.
6. **Proposition `prop:callcost`.** Emulating k calls by computation needs f's code, i.e. a known f (F a singleton). It also needs more than (M4): (M4) covers composition with a fixed map of the observation, not substitution of an oracle interleaved with adaptive computation. Add an "oracle substitution" axiom, or prove it for uniform RAM/TM models directly, and state the known-f premise.
7. **Proposition `prop:gT`(v), "The converse fails".** The intended statement is "Blackwell order does not imply Γ*_T order". Rephrase.
8. **Proposition `prop:gT`(vi).** "With an experiment budget, the information term splits further into P1's acquisition and conversion losses." Conversion is an agent-side loss (Proposition `prop:diag`(b) calls it computation-type), not part of the task's information shortfall log(s_full/s*). Write the five-term version explicitly, or drop the sentence.
9. **Proposition `prop:diag`.**
   - (a) uses Γ*_{T,k} without defining it (best k-experiment strategy and policy within Q_T).
   - (c) is a heuristic, not a proposition.
   - (b) assumes the strategy is non-anticipating: queries and actions depend on θ only through the transcript, so that E[S | t] is the π-posterior. Side information correlated with θ (memorised public Battleship boards, which the Limitations list as possible) breaks E D ≥ 0. State the assumption and its consequence for the contamination caveat.
10. **Thinking effort as a computation model (sec_model, sec_diagnostic).** A provider's effort setting is not shown to satisfy (M1). The bound Γ(k,T) ≤ Γ*_{T,k} needs the agent at effort T to lie in some Q_T. Say explicitly that for LLM effort levels the bound is nominal.
11. **Parity illustration (sec_memory).** For the keep-r learner, Γ_pred is log2((1+2^{r−n})/(1+2^{−n})), not log2(1+2^{r−n}); for r = 10, n = 12 these are 0.3216 vs 0.3219. Use "≈" or the exact form.
12. **Digital-logic remark (sec_instances).** "If [Ldim] is at least 8 the count is no better than the trivial 16 bits" is inaccurate: g_2(16,8) = 39,203, i.e. 15.26 bits, and the bound reaches 15.98 bits at d = 12. Say "within a bit of trivial". Better, compute N_F(16) or an upper bound on Ldim for P2's 1.72 M-function table. That would connect Theorem `thm:count` to the experiments, which it currently does not touch.
13. **Theorem `thm:memory`.** Its "Γ ≤ (1−α)n + O(1) … loss is a constant fraction of n" is true, but Raz's α is tiny and unspecified. Say "a (small) constant fraction". Also cite the general-matrix versions (Raz 2017 FOCS; Garg–Raz–Tal) where (a) generalises.
14. **Missing related work.**
    - Value-of-computation and metalevel decision theory, where computations are modelled as Bayesian information-gathering about determined but unknown quantities: Hay, Russell, Tolpin and Shimony (UAI 2012, "Selecting computations"); Horvitz (1987/1989); Lieder and Griffiths, "Strategy selection as rational metareasoning" (Psych. Rev. 2017); Gershman, Horvitz and Tenenbaum (Science 2015). The simulator-as-world stance is theirs as much as IBC's.
    - Noiseless BO and Lipschitz-optimisation lower bounds: Bull (JMLR 2011); Grünewälder et al. (AISTATS 2010); Malherbe and Vayatis (ICML 2017).
    - Noisy information in IBC: Plaskota (1996), for Proposition `prop:noise`.
15. **refs.bib.** `merrill2024cot` lists "pages 7690–7706" for an ICLR paper; ICLR proceedings have no page numbers. Remove or verify. Add the RST, GRT §4.4 and Hay et al. entries.
16. **Proposition `prop:exact`(a).** "The transcript bound is attained by an adversarial goal": attainment is of Λ(transcript channel) under the uniform prior on the support, not of B_exp·N_F(k) or under the given π. Make this explicit; (b) already covers when the two coincide.

## Verified claims

- **Lean:** fresh clone, `lake build` passed (18,509 jobs, exit 0). `lake env lean Axioms.lean` output is identical to `lean/axioms_output.txt`. All 12 `MTI.Compute` statements depend only on propext, Classical.choice and Quot.sound. There is no sorry, admit or native_decide in Compute.lean. Line numbers 44/83/139/146/173/305/316/330/357/388/418/435 and the 449-line count match; Compute.lean is unchanged between ceb5caa and HEAD. Statement semantics checked by hand: `LdimLe` is the correct binary recursive Littlestone characterisation; `card_image_run_le` is Theorem `thm:count` for m = 2 with deterministic interleaved experiments; `sim_priced_control` = T1 ∘ count; `needle_control` gives s ≤ (k+1)s0; `chain_value_*` are as described, subject to minor 4.
- **Proofs checked by hand and correct:** Theorem `thm:count` (Pascal induction; (m−1)^d(ek/d)^d tail); Theorem `thm:simpriced` (Λ_W ≤ B_exp·N(W,k) induction, both node types); Theorem `thm:chain` (i) and (ii) (sub-prior induction); Corollaries `cor:irreducible` and `cor:exchange` (including the cost formula); Proposition `prop:exact`(a)–(d); Corollary `cor:lip` (n < L/(2ε) ⇒ h > 2ε/L; ε-optimal sets disjoint and inside cells; answers are a relabelling of a needle indicator); Proposition `prop:noise` (uniform 1 + B/(2δ), Gaussian 1 + B/(σ√2π), quantiser cell count); Proposition `prop:gT`(i)–(vi); Theorem `thm:memory`(a) and (b) and Lemma `lem:fourier` (Parseval normalisation, Jensen, randomized labelling as a mixture). Raz's Theorem 1 is quoted correctly (c < 1/20, m ≤ 2^{αn}, Pr[x̃ = x] ≤ O(2^{−αn}); arXiv 1602.05161 / FOCS 2016). Proposition `prop:oracle` is correct, and conditional as stated. The s0 and s* formulas for parity prediction are correct.
- **Numerics (all scripts PASS; outputs identical to `results/*.json` and the paper):**
  - `littlestone.py`: 2,300 random checks; sparse-class equalities; needle s* = (k+1)/N for N = 6, 9.
  - `noise_lambda.py`: 9 pairs; numerical integration matches the formulas to < 10⁻³.
  - `circuit_budget.py`: exhaustive De Morgan DP is correct (exact-size combination). Min formula size of ⊕3 = 10 (≥ Khrapchenko's 9). Curve 0, 0, .32, .32, .58, .58, .58, .81, .81, 1. Noisy parity saturates at 0.596 bits (T = 10), noisy majority at 0.789 bits (T = 5).
  - `parity_memory.py`: R = 11.29/11.82/11.99 bits and Γ*_pred = 0.69/0.91/0.99 bits; Fourier lemma, 900 trials, min slack ≥ 0.
  - `sim_priced.py`: Table `tab:mf` reproduced exactly; exchange map {1→2, 2→4, 3→none}; 1,350 + 360 checks with 0 violations.
  - `diagnostic_power.py`: diagonal rates as reported (see M2 for off-diagonals).
  - `battleship_compute.py`: Table `tab:bscompute` reproduced; 956 boards, s0 = 0.2803.
- **Anonymity:** main_submission.pdf (25 pp) shows "[withheld for review]" for all hashes and contains no author or GitHub-repository strings for the authors.
