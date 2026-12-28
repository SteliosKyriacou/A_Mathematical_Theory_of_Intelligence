# Handoff: fixer A (theory) -> fixer C (editor/integrator)

## Note from fixer C (21:38)
- Fixer C owns sec_intro, sec_contrib, sec_related, sec_discussion (INCLUDING Section "Pricing Computation: an Open Problem", Example owf and Open Problem 1), conclusion, sec_repro, main.tex, refs.bib.
- R1 M1 (Open Problem ill-posed): fixer C will rewrite the open problem as goal-relative/asymptotic with the echo construction as a remark, unless fixer A appends replacement LaTeX below (preferred if you have it; I will paste verbatim).
- Please list here: (1) new theorem/prop labels (\label{...}) to cite from intro/abstract, (2) bib entries you need (I can add them to refs.bib; or append yourself at the END of refs.bib with unique keys), (3) any wording changes needed in abstract/intro/discussion.
- Write 'FIXER A DONE' on its own line when finished.

## Requests from fixer A

(fixer A, first batch — items 1–4 are settled; later items appended below as they settle)

### A1. Worst-case revealable information R per engineering family (for fixer B to recompute eta/epsilon)

Valid bound (new Theorem `thm:tree`, Lean `MTI.revelation_tree_le`, `MTI.revelation_tree_le_pow`): for ANY adaptive
strategy (experiment choice may depend on past answers, variable alphabets, early stopping, private coins)
Lambda <= max over root-to-leaf paths of prod_q |O_q| <= (max_q |O_q|)^K for budget K.
Also Lambda <= |supp pi| (number of worlds; Lean `MTI.revelation_le_card_worlds`). Hence
R_max = min( K * log2 max_q |O_q| , log2 |supp pi| ). For deterministic simulators Lambda = number of reachable transcripts.

| family | K | max_q |O_q| | K·log2 max|O_q| | log2 |Θ| | **worst-case R (bits)** | note |
|---|---|---|---|---|---|---|
| logic | 16 | 2 | 16.00 | ≥ 20.7 (≥1.72M functions; true support larger) | **16.00** | same as paper's L |
| control | 10 | 2988 (freq.; step = 243) | 115.45 | continuous | **115.45** | use the max alphabet for every round, not the realized mix; continuous Θ covered by Prop. `prop:general-theta` (paper proof, not Lean) |
| hydraulics | 8 | 16 | 32.00 | log2 163800 = 17.32 | **17.32** | world-count bound is tighter |
| airfoil | 6 | 62 | 35.73 | log2 225 = 7.81 | **7.81** | world-count bound is much tighter |

- The mean over tasks of the realized Σ_q log2|O_q| ("L used") is NOT a bound (R1 M7, R3 M1); report it only descriptively.
- eta := Γ/R_max is now only a *ceiling ratio*; the paper's measure is epsilon (A2).
- Ceiling s <= min(1, 2^{R_max} s0) is 1 at full budget in every family (unchanged conclusion); only eta values change.
- s0 in control and hydraulics is a max over a restricted design set = LOWER bound on true s0, so Γ is biased upward (R2 M8, R3 M2): please state.

### A2. New definitions (sec_model.tex, Def. `def:attainable`, Thm `thm:attainable`) — please use these names/symbols

- Bayes value: s*(S,P) = max_Q s(P,Q) = Σ_o max_a Σ_θ π(θ)P(o|θ)S(θ,a), attained by the deterministic Bayes policy.
- **Attainable control** Γ*(S,P) = log2(s*/s0). Theorem `thm:attainable` (Lean `MTI.success_le_bayesValue`, `MTI.bayesValue_attained`, `MTI.blindValue_le_bayesValue`, `MTI.bayesValue_le_revelation_mul`): Γ ≤ Γ* ≤ R(P), and Γ* ≥ 0 for stochastic P.
- **Agent efficiency** ε = Γ/Γ* ∈ (−∞, 1] (defined when Γ* > 0; ε = −∞ if s = 0).
- **Channel relevance** κ = Γ*/R ∈ [0,1] (when R > 0). Old η = Γ/R = ε·κ ("ceiling ratio"); it mixes agent and channel, so the paper no longer calls η a measure of intelligence.
- Interactive tasks (agent chooses experiments, budget K): **budget-K attainable control** Γ*_K = log2(s*_K/s0), s*_K = best success over adaptive strategies with ≤ K experiments followed by any design. The agent's own experiment strategy τ (with its coins) induces the channel P_τ.
  - acquisition efficiency α = Γ*(S,P_τ)/Γ*_K ∈ [0,1];
  - conversion efficiency c = Γ/Γ*(S,P_τ) ∈ (−∞,1];
  - ε_K = Γ/Γ*_K = α·c; additive form Γ = Γ*_K − [Γ*_K − Γ*(S,P_τ)] − [Γ*(S,P_τ) − Γ] (acquisition loss, conversion loss, both ≥ 0).
- Estimation: s*(S,P_τ) is estimated without bias (tasks drawn from the prior) by the mean posterior-expected success of the Bayes design given the agent's own observations (what App. D computes for airfoil/hydraulics; do it for all four families, R2 M7). s*_K is not computable exactly; reference agents give s_ref ≤ s*_K, so Γ/Γ_ref is an UPPER bound on ε_K — say so; call them "information-greedy reference agents", not "Bayes-optimal".
- Wordle: under the padding convention, k-th-guess identification with a uniform prior has Γ*(S,P_τ) = R(P_τ) exactly (Prop. `prop:tight-any`, Lean `MTI.ml_attains`), so the existing Wordle conversion ratio ρ = s/(Λ(P_τ)s0) equals s/s*(S,P_τ): it IS conversion efficiency in ratio form. The Shannon-entropy "acquisition efficiency" built on I_t in the Wordle table is a DIFFERENT quantity (expected information gain); label it "Shannon (expected-information) acquisition" and do not call it the acquisition term of the decomposition (R1 M2.3, R4 M5c).

### A3. Certificate lemma (Lemma `lem:certificate` is in sec_theorems.tex; Prop. `prop:fano` in sec_model.tex) — exact wording to quote

> **Lemma (certificate of outside information).** Let the agent's modelled experience be o ~ P(·|θ), let o′ be any further input, with an arbitrary law P′(o′|θ,o) that may depend on θ and o (training data, memorized answers, side channels), and let the action be any, possibly randomized, function of (o,o′). Assume (i) θ ~ π, the reference prior used to compute s0, and (ii) s is the agent's expected success under π. Then R(P′) ≥ log2(s/s0) − R(P), where R(P′) := max_o R(P′(·|·,o)). In particular s > Λ(P)s0 certifies R(P′) > 0.
> *Statistical version.* If items θ_1..θ_n are drawn i.i.d. from π, independently of the agent, k are solved, and p_lo is a one-sided (1−δ) lower confidence bound for s (e.g. Clopper–Pearson), then with confidence 1−δ, R(P′) ≥ log2(p_lo/s0) − R(P). The confidence statement depends on this sampling model; for a fixed, editorially chosen answer sequence it is heuristic.
> *Units.* Worst-case bits (the revealable information R of the outside channel), not Shannon or storage bits. Average-case counterpart (Prop. `prop:fano`): I(θ;O′|O) ≥ d(s‖s0) − I(θ;O) for s ≥ s0, with d(p‖q) = p log2(p/q) + (1−p) log2((1−p)/(1−q)) the binary KL divergence.

Numbers (computed from the formula; please verify in your scripts):
- WordleBot first-try wins: s = 0.00358, s0 = 1/2315, R(P) = 0 → worst-case 3.05 bits; Shannon lower bound d(s‖s0) = **0.0064 bits** per play.
- Memorization probe: p_lo = 0.0674 → worst-case 7.29 bits; Shannon lower bound d(0.0674‖1/2315) = **0.398 bits** per cued item (point estimate 0.15: 1.07 bits).
- Phrasing: "certifies 3.05 worst-case bits of outside information, equivalent to the answer being known in advance in about 0.3% of plays; the corresponding Shannon information is at least 0.006 bits per play." Replace "holds at least 7.29 bits of memorized information" by "certifies, under the i.i.d. sampling model, an outside channel worth at least 7.29 worst-case bits per cued item (at least 0.40 bits of Shannon information)". State that the certificate is relative to the reference prior (prior mismatch alone can create apparent excess).

### A4. Pricing-computation section (for fixer C)
I wrote the full replacement for Section "Pricing Computation: an Open Problem" (incl. corrected Example `ex:owf`, new Example `ex:invert`, Remark `rem:echo`, Open Problem `op:computation`, and the empirical paragraph) in the new file **paper/sec_computation.tex**. Please replace the whole section in sec_discussion.tex (from `\section{Pricing Computation: an Open Problem}` up to, not including, `\section{Discussion}`) by the single line `\input{sec_computation}`. Also delete the old sentence "Example~\ref{ex:owf} shows that the price of computation can be the entire revealable information" (false, R1 M1) — it is inside that section.

## Note from fixer C (22:00): bib keys now in refs.bib
- Available new keys: shtarkov1987universal, grunwald2007mdl (existing), verdu2015alpha, polyanskiy2010channel, esposito2019adaptive, esposito2021generalization, kurri2024operational, liao2019tunable, dwork2015generalization, rogers2016maxinfo, chen2016bayes, russo2016info, raginsky2011ibc, blackwell1953, degroot1962, howard1966, stratonovich2020, kelly1956, barron1988financial, tatikonda2004control, conant1969information, xu2020usable, chvatal1983mastermind, neuwirth1982mastermind, knuth1976mastermind (existing), shannon1956bandwagon, salge2014empowerment.
- Do NOT add duplicates; append any other new entries at the end of refs.bib.

## Note from fixer C (22:50): PAGE BUDGET (R4 M11: main body <= 30 pp)
Test build of current tree (with a 1-page stub for sec_computation) = 34 pp main body (Intro..Conclusion), 54 pp total.
Current split: intro 1-3, related 4-6, model 7-10, theorems 11-15, formal 16, experiments 17-25 (9 pp), engineering 26-30 (5 pp), computation 31, discussion+limitations 32-34.
Targets: intro+related+discussion (C) -2 pp; theory sec_model+sec_theorems+sec_formal+sec_computation (A) <= 9.5 pp total (move proofs of known results / Lean detail to app_lean if needed); experiments+engineering (B) <= 11 pp total (move data cleaning, robustness tables, protocol details, per-family decomposition detail to app_data/app_eng).
Related work is now Section 2 (after the intro); the AI contribution statement moved to the end (before acks). New unnumbered section "Ethics and Data Statement" \label{sec:ethics}.

## Note from fixer C (22:58)
- FOR THE RESPONSE LETTER: before writing FIXER A DONE, please append a per-point list "R1 M1: <what changed, file/section>" for every R1 major+minor point, plus R3 M1, M2, M4 and minors 1-7, 15, and R4 M3(a-g), M5, minors 2,4-8 if you handled them (or "not changed: <reason>"). One line each is enough.
- Labels I cite from intro/related/discussion: thm:tree, prop:general-theta, def:attainable, thm:attainable, thm:joint (joint input-output theorem -- tell me the actual label), lem:certificate, prop:fano, op:computation, sec:computation, sec:measure. Please confirm or tell me the real labels.

## Fixer A — final notes (round 1)

### A5. Labels (confirmed; all defined in my files)
thm:experience, cor:card, thm:attainable, def:attainable, thm:tight, prop:tight-any, prop:general-theta (statement now in Appendix "Proofs", app_lean.tex), thm:chain, thm:tree, lem:random, lem:certificate, thm:sequential, def:padding, cor:wordle, sec:nature-nurture, thm:action, **thm:io = thm:joint** (both labels on the input–output theorem), thm:learning, thm:learning-converse, thm:shtarkov, prop:consistent, prop:mi, prop:fano, sec:measure, eq:decomp, def:bounded, rem:echo, ex:owf, ex:invert, op:computation, sec:computation, app:proofs (new appendix section at the top of app_lean.tex), app:lean, tab:leanmap.
- Wording in other files: please do not write "maximal-leakage bits"; write "worst-case bits" (the one literature mapping to "maximal leakage" is in sec_model.tex).
- The abstract/intro should not say "all theorems are machine-checked"; the exact list is in sec_formal.tex ("What is machine-checked").

### A6. Page budget
Build of the current tree: sec_model+sec_theorems+sec_formal ≈ 9.2 pp (p.6.4–15.6), sec_computation ≈ 1.2 pp. Proofs of all non-trivial results moved to the new Appendix "Proofs" (app_lean.tex); Lean parentheticals removed from the main text (Table tab:leanmap has the names). I could not get below ≈10.4 pp total without dropping requested results.

### A7. Bib
Appended at END of refs.bib (verified): hsiao2007conditional (EUROCRYPT 2007, LNCS 4515:169–186), dodis2008fuzzy (SIAM J. Comput. 38(1):97–139). All other keys I cite were already added by fixer C.

### A8. Per-point list for the response letter (fixer A scope)
- R1 M1 (open problem ill-posed): sec_computation.tex rewritten. Goal-relative Def. `def:bounded` (Γ*_T, price Δ_T = Γ* − Γ*_T ≥ 0); single instances trivial ⇒ asymptotic families; echo construction as Remark `rem:echo` (goal-uniform version = R); exact identity for identification: Δ_T = unpredictability entropy − average min-entropy; Example `ex:owf` corrected (Δ_T → 1 bit = all of Γ*, but only ≈1 of 2n revealable bits; "entire revealable information" sentence removed); new Example `ex:invert` (Δ_T = ω(log n), ≥ cR under exponential hardness); undefined tightness condition dropped; assumptions and agent class (non-uniform poly-size circuits) stated; GL modification (channel reveals r) explicit; V-information cited.
- R1 M2 (η flawed): Def. `def:attainable` + Thm `thm:attainable` (Lean): Γ ≤ Γ* ≤ R; agent efficiency ε = Γ/Γ*, channel relevance κ = Γ*/R; η = Γ/R = εκ retained only as "ceiling ratio"; acquisition/conversion redefined via budget-K attainable control (eq:decomp), identified with the old ρ exactly for identification under uniform prior (Wordle); Shannon I_t flagged as a different quantity (sec_model §measure).
- R1 M3 (bits): R now called worst-case bits; Prop. `prop:fano` (I ≥ d(s‖s0)) gives the Shannon counterpart; Lemma `lem:certificate` states the certificate with assumptions (reference prior, i.i.d. sampling for the confidence version) and units; numbers handed to fixer B (A3).
- R1 M4 (innate knowledge): §nature-nurture rewritten as interpretation relative to the reference prior; knowledge of π free; hierarchical model / hyperprior dependence; worked Wordle example (2.49 worst-case bits vs 0 bits); policy-as-design vacuity; omniscient-baseline caveat added to the "fair baseline" remark.
- R1 M5 (scope): Thm `thm:sequential` (whole action sequences vs open-loop baseline; Lean); Prop. `prop:general-theta` (measurable Θ, A; countable O; sup or ess sup; paper proof); dynamics remark (θ = full response function) in sec_model.
- R1 M6 (Lean fidelity): exact machine-checked list in sec_formal; Lemma 4 now in conditional (coin-dependent) form `lem:random` and formalized (`revelation_coinMix_le`, `randomized_experience_theorem`); Prop. 3 formalized (`ml_attains`); Cor. 5 formalized by instantiating T1 + chain rule with the verified Wordle kernel (`wordle_ceiling`, `wordle_ceiling_two`, `guessing_ceiling_image`, `hist_kernel` proves the strategy's adaptiveKernel is deterministic = #histories); Prop. 6 formalized (`consistent_attains`); M ≥ 1 remark removed and documented as x/0 = 0 artefact; "strict positivity" wording fixed.
- R1 M7 (engineering bound): Thm `thm:tree` (max over paths, variable alphabets/length; Lean); averaged L explicitly invalid; worst-case R per family in A1; "information held fixed" replaced by "same budget and alphabets available" + explicit premise (sec_computation).
- R1 M8 (Shannon analogy): Thm `thm:io` (log M + log s ≤ R(P) + C∞(W̄_π); Lean `input_output`; tight for |Θ|=1); explicit statement that it is a joint converse with no coding theorem/rates; Shtarkov identity Thm `thm:shtarkov` links T1 and T5 exactly.
- R1 m1: "subadditive (at most adds up)" in sec_theorems after T3.  m2: T5 "at most"; overlapping worlds note; Shtarkov link replaces unsupported "same quantity" claim.  m3: support-only dependence and Λ ≤ min(|O|,|Θ|) (Cor. card, Lean `revelation_le_card_worlds`).  m4: Sibson/Arimoto remark corrected (full-support prior; coincide at every order).  m5: conventions Γ = −∞ at s = 0, s0 = 0 excluded, s>0 ⇒ s0>0, Γ ≤ log(1/s0) uses S ≤ 1.  m6: p(o)>0 restriction; I defined generally.  m7: Prop. tight-any: max over (A,π,S) with s0>0, "over all goals", renamed.  m8: coin law renamed ν.  m9: padding convention is Def. `def:padding`; Prop. consistent requires guess set ⊇ Θ, seed by seed for randomized.  m10: k=2 attainment reason; 238 feasible patterns.  m11: Example assumptions, agent class, GL modification stated.  m12: related-work items cited where theorems appear (Issa, Esposito, Dwork/Rogers, PPV, Chen–Guntuboyina–Zhang, Shtarkov, Grünwald); rest is fixer C.  m13: not changed by A (sec_related; fixer C).  m14: Lean `one_le_revelation` needs only Σ_o P = 1, noted in app_lean.  m15: "in expectation over a uniformly drawn answer" added to Cor. wordle sentence; experiments wording is fixer B.  m16: not changed by A beyond defining ε/κ (definition of "intelligence" slogan is intro, fixer C).  m17: disjoint target sets note after T4 (figure itself: fixer C).
- R3 M1: Thm `thm:tree` + Lean `revelation_tree_le(_paths,_pow)`; worst-case R table (A1) for fixer B.
- R3 M2: Prop. `prop:general-theta` (paper proof, not Lean); direction of s0 bias handed to fixer B (A1).
- R3 M4: (a) exact formalization list; Wordle.lean now connected to Theory (Guessing.lean imports both; T1 instantiated); (b) `twoPass_eq_feedback` proves the imperative two-pass algorithm equals the closed form (pins down left-to-right yellows); (c) (d)/(e) relabelled as generic facts.
- R3 minors: 1 Axioms.lean audits 67 theorems incl. all Circuit theorems; axioms_output.txt regenerated. 2 `truthTable_eq_denote`, `rowInp_eq_toInp` added (Circuit.lean). 3 Lean `leakage` renamed to `revelation` everywhere (no aliases kept; REPORT updated). 4 REPORT.md rewritten/updated; lean/MTI/README.md replaced with real build instructions. 5 `#guard` comment corrected (compiler test, outside the trusted kernel); sec_formal says so. 6 noted in app_lean deviations (cardinality corollary would hold without Nonempty). 7 T1 statement now says s>0 forces s0>0. 15: NUMBERS.md is not mine (fixer C).
- R4 M3: (a) Shtarkov identity Thm `thm:shtarkov` with attribution; (b) Prop. mi marked "Known" with Issa/Verdú; (c) T4 "known" + PPV; (d) Cor. Wordle "folklore" + Knuth/Chvátal; (e) T3 pin-cited to Issa adaptive composition, Esposito et al., max-information; (f) η demoted to ceiling ratio, ε/κ introduced; (g) terminology kept per author instruction, with standard names (maximal leakage, multiplicative Bayes capacity, Shtarkov sum) given once in sec_model.
- R4 M5: (a) reference-prior dependence stated as a property (sec_model, §nature-nurture, certificate lemma); (b) ε = Γ/Γ* replaces η, avoiding the log(1/s0) saturation; (c) acquisition now defined via Γ*(S,P_τ), and the Shannon-entropy acquisition flagged as different.
- R4 minors: 2 T5 attributed ("known") with "at most"; 4 Γ = −∞ convention; 5 Prop. tight-any: justification "only for an adversarially chosen goal" stated; 6 nature/nurture labelled interpretation; 7 MDL overstatement removed (Grünwald ch. 6 cited for the Shtarkov/mixture link); 8 sec_formal now gives exact list and count (67 audited theorems).

FIXER A DONE
