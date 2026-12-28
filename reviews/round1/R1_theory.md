# Referee report (round 1): theory, proofs and formalization

**Manuscript:** *A Mathematical Theory of Intelligence* (JMLR submission)
**Referee focus:** whether the definitions, theorems and proofs are correct and precise; whether the Lean statements match the paper; whether the conceptual claims follow from the mathematics; whether the open problem is well posed; whether the Shannon analogy is earned.
**Material read:** `paper/*.tex` (all sections and appendices), `THEORY.md`, `lean/REPORT.md`, `lean/MTI/MTI/Theory.lean` (in full), `lean/axioms_output.txt`. I did not rebuild the Lean project. Build artefacts (`.olean`) are present, and the axiom report lists the 24 theorems with only `propext`, `Classical.choice` and `Quot.sound`.

---

## 1. Summary of the claims

The paper models an agent as a prior π on a finite world set Θ, a gain function S: Θ×A→[0,1] (the "goal"), an experience channel P(o|θ) and a policy Q(a|o). It defines:
- the blind value s₀ = max_a Σ_θ π(θ)S(θ,a);
- the revelation factor Λ(P) = Σ_o max_θ P(o|θ) and the revealable information R = log Λ;
- control Γ = log(s/s₀) and efficiency η = Γ/R.

It then proves:
- **T1 (experience theorem):** s ≤ Λ(P)s₀, i.e. Γ ≤ R, for every prior, goal and policy.
- **T2 and Prop. 3 (tightness):** the bound is attained by an identity example, and Λ is the maximum of s/s₀ over priors and goals.
- **T3 (adaptive chain rule):** Λ is submultiplicative across adaptive rounds.
- **T4 (action theorem):** a one-shot converse with C_∞(W).
- **T5 and T5b:** Bayes-mixture dominance and a matching minimax converse for log-loss.
- **Smaller results:** Prop. 1 (I ≤ R), Lemma 4 (private randomness), Cor. 5 (Wordle ceiling) and Prop. 6 (consistent agents attain the bound).

The paper says plainly that T1 is the multiplicative g-leakage capacity bound of quantitative information flow (QIF). It names its own contributions as:
1. a reinterpretation (the agent is the adversary, the world is the secret);
2. an "operational measure of intelligence" (Γ, η, and an acquisition/conversion split);
3. a nature/nurture "unification";
4. a Lean formalization of "all theorems";
5. a forensic certificate of outside information and contamination;
6. Wordle and engineering experiments.

The paper closes with an open problem on pricing computation.

## 2. Recommendation: **Major revision**

**Correctness.** Every theorem that is actually stated is correct. I checked each proof line by line and found no mathematical error in T1–T5b, Prop. 1, Prop. 3, Cor. 5 or Prop. 6. The Lean statements for T1–T5b match the paper's statements and are in most respects stronger. This is a clean, honest piece of formal work, and the authors deserve credit for stating plainly that the mathematics is not new.

**Why major revision rather than minor.** The paper's weight rests on the conceptual layer, and that layer does not follow from the mathematics as claimed.

**(a) The open problem is ill posed as stated.** Because it takes a supremum over goals, a trivially computable policy attains the full revelation factor. The resource-bounded quantity therefore coincides with R, and the "price of computation" it defines is identically zero (Major 1).

**(b) The proposed measure of intelligence η is structurally flawed:**
- its denominator is the best case over all goals, not the case for the agent's goal;
- in interactive tasks the denominator depends on the agent's own policy;
- it penalizes gathering information the goal does not need;
- the paper's own data show it is uninformative (median 4%; "uninformative" in control and hydraulics).

See Major 2.

**(c) The forensic "bits" are max-leakage bits, not stored or Shannon bits.** "7.29 bits of memorized information" invites a reading that the theorem does not support (Major 3).

**(d) "Innate knowledge counted in the same currency" is relative to an arbitrary reference prior.** Knowledge of π itself is free in the theory. The nature/nurture claim is formally true but carries little content (Major 4).

**(e) The theory covers less than the claims.** It covers a static world, a single terminal action, and finite sets. The intelligence-level claims and the engineering application (continuous θ, adaptively chosen experiment alphabets, η computed with a *mean* L) go beyond what is proved (Majors 5 and 7).

**(f) "Formalization of all theorems" overstates what was formalized.** The results that carry the interpretation and the applications (Prop. 3, Lemma 4, Cor. 5, Prop. 6) are not formalized. Lemma 4 as stated does not even cover the use made of it (Major 6).

**(g) The Shannon analogy is not earned at the level the title and framing claim (Major 8).** There is:
- no achievability result for a given goal;
- no rates or asymptotics;
- no separation theorem;
- no theorem that couples the input bound T1 with the output bound T4.

I suggest such a coupling below.

All of these can be fixed. Most fixes are rewording plus one or two small new results. Several of my suggestions would make the paper substantially stronger.

---

## 3. Major issues

### M1. Open Problem 1 is ill posed: the supremum over goals makes the price of computation zero
*Location:* `sec_discussion.tex`, Open Problem 1 (definition of Λ_T, s_{0,T}, conditions (i)–(iv)); Example 7; also the abstract and §1, "we state the pricing of computation as an open problem".

Λ_T(P) is defined as sup over (π,S) of sup over Q∈𝒬_T of s/s_{0,T}. The supremum over goals lets the goal absorb the computation, as the following construction shows.

**Generic construction.** Take A = O, the identity policy Q(a|o) = [a=o] (a circuit of size 0), π uniform on Θ, and S(θ,a) = [θ = θ̂(a)] with θ̂(a) ∈ argmax_θ P(a|θ). Then s = Λ(P)/|Θ| and s₀ = 1/|Θ|. So s/s₀ = Λ(P), and Λ_T(P) = Λ(P) for every T.

**With the restrictions the paper suggests, using its own Example 7.** The paper suggests restricting to samplable priors and efficiently computable gains. That does not help. Keep the channel of Example 7, o = f(θ) with f a one-way permutation and θ uniform on {0,1}ⁿ (efficiently samplable). Take the efficiently computable goal S(θ,a) = [a = f(θ)] with A = {0,1}ⁿ. The echo policy then gives s = 1 and s₀ = 2⁻ⁿ, so the ratio is 2ⁿ = Λ(P).

**Consequences:**
- R_T := R satisfies conditions (i), (iii) and (iv) trivially, and (ii) by T3.
- The "price of computation" R − R_T is identically 0.
- Taken literally, the problem is answered by the trivial functional.

**What Example 7 actually shows.** It does not show that "the price of computation can be the entire revealable information" (`sec_discussion.tex` l.23). For the hard-core goal, an unbounded agent gets only 1 bit of control. The other n−1 bits were never convertible for that goal. Computation costs at most log(1/s₀) = 1 bit there.

The underlying point is fundamental: **computational cost is goal-dependent, so the Shannon-style move of taking a supremum over goals destroys it.**

*Other well-posedness defects:*
- **Non-uniformity.** For one finite P, every function is computable by some finite circuit. Resource bounds only make sense for families (P_n, π_n, S_n)_n with T = T(n). The problem is stated for a single P.
- **s_{0,T} is near-vacuous.** It is defined as the maximum over actions "computable in T". Any fixed action is hard-wired by a circuit of size O(log|A|), so s_{0,T} = s₀ once T ≳ log|A|. If the intent is that the blind agent must *find* the best blind action, the model must be uniform, and then the baseline itself carries computational content.
- **Condition (iii) is undefined.** "Tight up to polynomial factors in T, in the sense of Prop. 3" has no meaning as written.

*Fix:* Recast the problem as goal-relative, i.e. a computational value of information:

V_T(P;π,S) = log [ max_{Q∈𝒬_T} s(P,Q) / s_{0,T} ], set against V_∞(P;π,S).

Alternatively, take the supremum over goals from a restricted class 𝒮 that excludes goals which "contain the decoder" (and say why the class is natural). State everything asymptotically for families. Present the echo construction as a remark explaining why the goal-agnostic version is trivial. Delete or correct the "entire revealable information" sentence. Connections worth citing: HILL and metric entropy, conditional pseudo-entropy, and Russo–Van Roy-style information ratios.

### M2. The efficiency η = Γ/R is not a sound "operational measure of intelligence"
*Location:* `sec_intro.tex` contribution 2 (l.34); `sec_model.tex` §2.1, eq. (6) and the text after it; `sec_related.tex` l.10 ("one precise version of [Chollet's] proposal"); `sec_engineering.tex` Table 3 and its caption.

1. **The denominator is goal-agnostic.** By Prop. 3, R is the *maximum* of control over all goals; for the agent's actual goal the available control can be far smaller. η therefore mixes how well the agent converts with how relevant the channel is to the goal, and the second is not a property of the agent. The paper's own evidence:
   - median η of the Bayes-*optimal* agent is 0.041, and η = 0 for 34% of systems (App. synth);
   - η is "necessarily small and uninformative" in control and hydraulics (§6).

   An optimal agent scoring 4% is a measure of the channel, not of intelligence.
2. **It is policy-dependent and penalizes over-acquisition.** In interactive tasks Λ is the revelation factor of the channel the agent's own policy induces. An agent that runs one extra, unnecessary experiment and still wins every time gets a smaller η. An agent that runs no experiments has η undefined. η is not monotone in success at a fixed budget.
3. **The acquisition/conversion split is not identified.** In Γ = R + log ρ, the paper calls R "acquisition", but R counts information whether or not it is relevant to the goal. In Wordle the paper's evidence of acquisition actually uses Shannon entropy (I_t, "acquisition efficiency"), not R. The decomposition as defined and the decomposition as used are different objects.

*Fix:* Define a goal-relative efficiency, for example:
- η_S = Γ / Γ*_S(P), where Γ*_S(P) = log(max_Q s(P,Q)/s₀) is the Bayes-optimal control with the same channel; or
- for interactive tasks, with the budget-optimal adaptive policy in the denominator.

Keep R as the goal-uniform ceiling but stop calling η an intelligence measure. If Γ/R is retained, state its defects explicitly. Use one decomposition and make the Wordle measurements match it.

### M3. Forensic and contamination "bits" are max-leakage bits; the wording implies Shannon or storage bits
*Location:* abstract ("certify 3.05 bits … of information from outside the game"; "at least 7.29 bits of memorized information"); `sec_intro.tex` contribution 5; `sec_discussion.tex` §Certified contamination ("the agent holds at least log₂(p_lo/s₀) − R bits"; "7.29 bits of memorized information … per cued item"); `sec_experiments.tex` §Forensics and Defense 3.

What T1 plus T3 actually certify: write the unmodelled channel as P′. Then s ≤ Λ(P)Λ(P′)s₀, so **R(P′) ≥ log(s/s₀) − R(P)**. The certified quantity is the maximal leakage of a hypothetical outside channel. The paper knows this. Its own ε-example (§Forensics) shows 3.05 bits of R alongside 0.035 bits of mutual information.

For the memorization probe, a model that knows the answer on 15% of days and nothing otherwise has I ≈ 0.15·log₂2315 ≈ 1.7 bits per item. "Holds at least 7.29 bits of memorized information" will be read by almost every reader as storage or Shannon information, which is not what is certified. "Holds" also has no formal definition in the paper.

There are two further gaps.
- **Prior mismatch.** The certificate is relative to the analyst's prior π. If the answer process is π* ≠ π, the observed rate estimates success under π*, and the excess may reflect only the mismatch. This is mentioned in "Lessons" but not in the statement of the certificate.
- **The "95% confidence" claims need a stated sampling model.** The paper's ceilings are "in expectation over a uniformly drawn answer". The day-bootstrap over a fixed, editorially chosen sequence of 268 answers, with heavy-tailed days (e.g. *slate*, 19%), is valid only under an explicit model: answers drawn i.i.d. or exchangeably from π, independently of the players' opener distribution. State that model, and state that the confidence statement depends on it.

*Fix:*
- State a formal "certificate lemma": for any extension of the agent's experience by a channel P′ composed adaptively, R(P′) ≥ log(s/s₀) − R(P), with the confidence version under a stated sampling model.
- Write "revealable (max-leakage) bits" every time these numbers appear, including the abstract.
- Report alongside them the corresponding lower bound on mutual information, which is much smaller and which Fano-type arguments can give.
- Drop "memorized information … per cued item", or define it.

### M4. "Innate design, learning and instruction are paid for in the same currency" holds only relative to an arbitrary reference prior
*Location:* abstract; `sec_intro.tex` (l.~20, "Nature and nurture are paid for in the same currency", and contribution 3); `sec_model.tex` remark "Experience is anything that depends on the world"; `sec_theorems.tex` §3.4; `sec_related.tex` ("priors counted as experience").

In the formalism, the baseline s₀ is the best blind action *under π*. Knowing the distribution of worlds is therefore free. Only correlation with the *realized* θ counts as experience. This creates three problems.

1. **What counts as innate depends on where the analyst draws the line.** "Good inductive bias" in the usual sense (knowing which environments are likely) is exactly knowledge of π, which the theory does not count. To count it, the analyst must move to a hierarchical model θ = (φ, ψ) with a hyperprior over φ. The bits attributed to innate design then depend on the choice of hyperprior, an arbitrary reference measure, much as Kolmogorov complexity depends on the choice of universal machine.

   The paper itself changes reference prior between analyses:
   - in set R the agent's knowledge that answers are common words is "information relative to a uniform prior over allowed words";
   - the no-repeat prior removes about 0.3 bits;
   - "public knowledge about how the answers are chosen accounts for most of the apparent excess".

   These are three choices of reference prior, not three measurements.
2. **The policy itself is innate design.** If evolution or an engineer picks Q knowing θ, then Q is θ-dependent, which T1 excludes. The paper handles this by moving all θ-dependence into o₀. The bound then reads Γ ≤ R(P₀) + …, with R(P₀) ≤ log(number of possible designs). For any realistic agent (e.g. 10¹² parameters) this is astronomically vacuous. The "unification" is a bookkeeping identity that no example in the paper puts to work.
3. **"No control without information" is stated relative to an omniscient baseline.** s₀ is computed by a baseline that knows π and has unbounded computation. A real agent that does not know π, or cannot optimize over it, can gain "control" relative to its own blind performance by computation alone. The engineering section makes this point for fully specified design problems, but the slogan in the abstract does not carry the qualification.

*Fix:*
- State explicitly that all information accounting is relative to a reference prior π that the analyst chooses, and that knowledge of π is free.
- Give the hierarchical construction formally and work one example: how many bits of innate knowledge a Wordle player's word-frequency prior is worth relative to uniform. That would make the nature/nurture claim concrete.
- Qualify the slogan.

### M5. Scope: the theorems cover a static world, one terminal action and finite sets; several claims go beyond this
*Location:* `sec_model.tex` Def. 1 ("All sets are finite"); the paragraph after Def. 1 ("Prediction, classification, navigation, persuasion and so on are all of this form"); Cor. 5 (padding argument); §6 (the control family has a continuous prior, Table 2 "continuous").

1. **Intermediate actions.** In interactive tasks success usually depends on the whole trajectory (bandit reward, Wordle "solved within k"). The paper handles Wordle with an ad hoc padding trick. The general statement is easy and should be a theorem. Take a deterministic adaptive agent whose action sequence a(h) is a function of the observation history h over n−1 rounds, with success S(θ, a₁..a_n). Then

   s ≤ Λ(P^{policy}) · s₀^{OL}, where s₀^{OL} = max over *open-loop* sequences of E_π S(θ, ā).

   The proof is identical to T1. With T3 and Lemma 4 this covers randomized agents, removes the padding trick, and covers cumulative-reward goals once rescaled to [0,1]. Without it, "navigation, persuasion" is an assertion.
2. **Dynamics.** Worlds that change in response to actions (MDPs) fit only if θ is taken to be the full response function, initial state plus all noise. That makes Θ and R astronomically large. Say so.
3. **Infinite and continuous Θ.** The control family has a continuous prior. T1 holds with sup in place of max for arbitrary measurable Θ (with care over measurability, or with densities and an essential supremum), and for quantized deterministic channels Λ ≤ |O| still holds. But it is not stated, and Lean covers only finite types. State the general version, at least for finite O and arbitrary Θ, where the proof is unchanged.

### M6. Fidelity between Lean and paper: "all theorems are proved in Lean" is an overstatement, and Lemma 4 does not cover its use
*Location:* abstract ("a machine-checked Lean 4 formalization of all theorems"); `sec_intro.tex` contribution 4 (l.36: "All theorems are proved in Lean"); `sec_formal.tex` l.4; `sec_theorems.tex` Lemma 4, Cor. 5, Prop. 6; App. A Table 7.

For the statements that *are* formalized, I compared every Lean statement with the paper's statement. T1, T1b, the log form, T2, T3 (two-stage and n-round), T4, T5, T5b and their log and bit forms all match. Where they differ, the Lean version has weaker hypotheses (non-normalized π and P, unbounded S), which is correct and verified by reading the proofs. I agree with the documented `[Nonempty O]` deviation and with its counterexample (O = ∅, B₀ = 1, B₁ = −1: Λ = 0 > −1).

The overstatement and fidelity gaps:
1. **Not formalized:** Prop. 1, Prop. 3, Lemma 4, Prop. 6 and Cor. 5. Prop. 3 is the result that "justifies taking R … as the measure of information". Cor. 5 and Prop. 6 are the results the Wordle experiments actually use. These are not merely "for interpretation".
2. **Lemma 4 as stated is insufficient for Cor. 5 and for the randomized agents in §5.** The lemma covers the product P ⊗ R with P *independent* of the coin. A randomized agent's experiment choices *depend on* its coins: the channel is R(r)·P(h|θ,r). What is needed is

   Λ = Σ_r R(r) Λ(P(·|·,r)) ≤ max_r Λ(P(·|·,r)).

   This follows from T3 with P₁ = R (Λ = 1), not from the lemma as stated. The equality "average over seeds = revelation factor of the seed-mixture channel" used in §5.1 (Table 4) needs this version too.
3. **The bridge is not formalized.** Lean never connects the Wordle game, the verified `feedback` kernel and the `adaptiveKernel` channel, so the main applied ceiling, 243^{k−1}/M and 150/2315, is not machine-checked. Nor is the identity "Λ of a deterministic adaptive channel = number of distinct histories".
4. **The "stronger" claim for T4 is a division-by-zero artefact.** "The Lean version needs no assumption M ≥ 1" (`sec_theorems.tex` l.118) holds only because Lean defines x/0 = 0. For G = ∅, `control_converse_avg` reads 0 ≤ 0. It should not be presented as a strengthening.
5. **Minor wording.** "T5 in multiplicative form needs neither normalization nor positivity of the prior". It does need nonnegativity (`hπ`). Write "strict positivity".

*Fix:*
- Replace "all theorems" with an exact list.
- Formalize Lemma 4 in its conditional form. It is a three-line corollary of `chain_rule_bound`.
- Formalize Prop. 3; it is a short computation.
- Ideally formalize Cor. 5 by instantiating `adaptiveKernel` with the Wordle kernel and a deterministic guess policy. That is the theorem the empirical study relies on.
- Remove the M ≥ 1 remark.

### M7. Engineering tasks: the information bound used is not the one the theorems give
*Location:* `sec_engineering.tex` §6.1 "Experience" bullet (L = Σ_q log₂|O_q|); Table 3 caption ("L is the mean information bound of the experiments actually run"); §6.2 and `sec_discussion.tex` ("With the information held fixed … the gap is computation, not information").

1. **T3 needs per-round bounds that hold for every history.** Agents choose the experiment type adaptively (control: |O| = 2988 or 243), and some stop early. The valid bound is then the maximum over root-to-leaf paths of Σ log|O_q| (for a deterministic channel, the leaf count of the decision tree is at most the maximum path product, by induction). The sum along the realized path is not a valid bound, and neither is its mean over tasks.

   η = Γ/L with L a *mean* across the 20 tasks, where Γ is computed from aggregate success, has no theorem behind it. Use the per-policy maximum, or compute Λ of the induced channel where it is enumerable (logic, hydraulics, airfoil).
2. **"Information held fixed" is not accurate.** What is held fixed is the information *available* (budget and alphabets). The information *acquired* (Λ of the induced channel) differs between conditions A and B; the paper itself attributes 10 of 15 hydraulic losses to acquisition. The theory alone cannot attribute the A/B gap to computation. The attribution rests on the (plausible) extra premise that choosing experiments well is itself computation. State that premise.
3. **Continuous θ in the control family:** see M5.3.

### M8. The Shannon analogy is asserted rather than earned
*Location:* title; abstract; `sec_intro.tex` epigraph and the paragraphs after it; Fig. 1 caption; Conclusion.

Shannon's theory earned its title through operational coding theorems:
- an achievability result for *every* source and channel;
- asymptotic rates;
- a separation principle;
- capacity as the exact boundary between possible and impossible.

The present results are one-shot inequalities with one-line proofs:
- **Tightness only in the best case.** It is attained only in the best case over goals (Prop. 3), and the paper's own data show that for a given goal the bound is typically loose by a factor of about 25 (median η 0.04).
- **No rates.** There is no asymptotic or rate version: the Discussion concedes that "rates over unbounded interaction are left open".
- **No combined theorem.** No theorem couples the input bound (T1) and the output bound (T4). The claim "Together they bound intelligence from both ends" (§3.5) is not itself a theorem, and Fig. 1's "agent transmits its goal to the future" is never formalized.

A concrete step toward earning part of the analogy, which the authors can easily prove and formalize. Let the goal g be drawn uniformly from G ⊆ Y with |G| = M, known to the agent; let the world θ ∼ π be unknown with channel W_θ; let experience be P; and let W̄_π = Σ_θ π(θ)W_θ. Then

 s = (1/M) Σ_g Σ_θ π(θ) Σ_o P(o|θ) Σ_a Q(a|o,g) W_θ(g|a) ≤ Λ(P) · 2^{C_∞(W̄_π)} / M,

that is, **log M + log s ≤ R(P) + C_∞(W̄_π)**. The proof is T1's argument followed by T4's. This is a joint input–output limit, and it would justify "both ends".

Beyond that, the paper should either:
- (a) prove an achievability statement for a fixed goal (e.g. characterize sup_P {s : R(P) ≤ r} for a given (π,S), i.e. a goal-specific "value of r bits" function, the analogue of a rate–distortion function); or
- (b) tone down the framing to "a Shannon-style *bound*" and place the work in the decision-theoretic value-of-information literature it belongs to (see m12).

---

## 4. Minor issues

**m1. "Adds up" should be "is subadditive"** (abstract; `sec_intro.tex` l.26, "Revealable information adds up across rounds"). T3 is an inequality, and equality fails in general even for non-adaptive products, because different θ can maximize different factors. Write "is subadditive (at most adds up)".

**m2. "The price of not knowing the world is its description length under the prior"** (abstract; §3.6). T5 gives only an *upper* bound log(1/π(θ)). T5b gives a matching lower bound only for the uniform prior, deterministic and distinct worlds, in the worst case. For overlapping stochastic worlds, regret can be far smaller than log(1/π(θ)). Write "is at most". Also, "This is the same quantity that bounds control in T1" holds only in the deterministic, uniform, identification case. T5 concerns log-loss, which is not a [0,1] gain, so no theorem links it to Γ. Say so, or prove a link (e.g. via the gain S(θ,q) = q(x_θ)/max).

**m3. R depends on the prior's support.** The proof of T1 works with max over supp π, which gives a tighter bound. Issa et al.'s maximal leakage is also defined with the maximum over the support. The remark "depends on neither the prior nor the goal" (`sec_model.tex` l.44) should say "depends on the prior only through its support (and the stated version takes the maximum over all of Θ)". Similarly, Λ ≤ min(|O|, |Θ|), since Σ_o max_θ ≤ Σ_o Σ_θ; the |Θ| half is missing from Cor. 2.

**m4. Sibson/Arimoto remarks** (`sec_model.tex`, `sec_theorems.tex` l.120). Sibson's I_∞ depends on the prior only through its support, so "maximized over priors" is trivial: it holds for any full-support prior. Csiszár (1995) shows that the maximized Sibson and Arimoto informations coincide for *every* α, not only α = ∞. Rephrase.

**m5. Edge cases in definitions** (Def. 2, eq. (6)):
- ρ ∈ [0,1] requires s₀ > 0. If s₀ = 0, then s = 0 by T1 and ρ is undefined; state the convention.
- Γ = R + log ρ requires ρ > 0.
- Γ ≤ log(1/s₀) requires S ≤ 1, which Lean does not assume.
- "Equivalently, whenever s > 0, Γ ≤ R" should note that s > 0 implies s₀ > 0 via T1 (true, but say it).
- Define Γ = −∞ when s = 0, rather than leaving it undefined; the engineering tables use "---".

**m6. Prop. 1 proof.** The expectation and the sum must be restricted to o with p(o) > 0 (division by p(o)). Add one sentence. Also, the paper introduces I as "information acquired" for *deterministic* channels and then applies it to the stochastic ε-channel. Define I = I(θ;O) in general.

**m7. Prop. 3 statement.**
- The displayed max over (π,S) implicitly ranges over action sets A as well, and the ratio is undefined when s₀ = 0. Write sup over (A, π, S) with s₀ > 0.
- "R(P) is exactly the largest control that P can confer for any goal" is ambiguous ("for any" can be read as "for each"). Write "over all goals".
- The title "worst case over goals" is the *best* case for control. Rename.

**m8. Notation clash.** Lemma 4 uses R for a coin distribution while R(P) is the revealable information. Rename (e.g. ν).

**m9. Prop. 6 proof.** The parenthetical about the padding convention is hard to parse. State the padding convention once as a definition (it is used in Cor. 5, Prop. 6 and Table 4). Prop. 6 also needs the guess set to contain Θ, and for randomized consistent agents the claim holds seed by seed. State this, since Table 4 applies it to consistent-random.

**m10. Cor. 5.** "For k = 2 the exact bound is max_g n(g)/M" should say why it is *attained*: guess argmax n(g), then any consistent word, by Prop. 6. Note also that only 238 of the 243 patterns are feasible, so 238^{k−1}/M is a valid, slightly sharper generic bound.

**m11. Example 7.**
- State the assumption ("assuming one-way permutations exist").
- The hard-core predicate bound is asymptotic and holds for non-uniform PPT adversaries. Specify the agent class (non-uniform circuits of size poly(n)), consistent with 𝒬_T.
- "One exists, after a standard modification of f" refers to Goldreich–Levin's g(x,r) = (f(x),r). Say so, because the channel then reveals r too.

**m12. Missing related work that a JMLR theory reader will expect:**
- **Max-information and adaptive data analysis.** Dwork, Feldman, Hardt, Pitassi, Reingold, Roth (2015) and Rogers, Roth, Smith, Thakkar (2016). Their bound Pr[(S,A(S))∈E] ≤ 2^k Pr[S⊗A(S)∈E] is the same inequality, used for generalization, and they prove *adaptive composition*, the analogue of T3.
- **Maximal-leakage generalization bounds.** Esposito, Gastpar, Issa (IEEE TIT 2021).
- **Bayes-risk lower bounds relative to the blind risk.** Chen, Guntuboyina, Zhang (JMLR 2016, f-informativity) and generalized Fano (Duchi; Xu & Raginsky). This is exactly the average-case counterpart the Discussion says is "not developed".
- **Value of information and comparison of experiments.** Blackwell (1951/53), DeGroot (1962), Howard (1966). The goal-uniform ordering of channels is Blackwell's question.
- **Information ratio.** Russo & Van Roy (2016/2018), which bounds regret by information acquired.

**m13. Attribution.** Please check that the "miracle theorem" is Theorem 5.1 of Alvim et al. (2012) rather than of Alvim et al. (2014), where I believe the name is introduced, and give the hypotheses (nonnegative gains).

**m14. Corollary 2 versus Lean.** The paper says T1b assumes a "stochastic channel". Lean's `one_le_leakage` needs only Σ_o P = 1, not nonnegativity. This is harmless, but the table could note it.

**m15. Kaggle selection effects.** "A ceiling that no player can beat" (`sec_experiments.tex`, Selective sharing). The ceiling is an expectation over a uniform answer. An individual user's single tweeted result, or any outcome-selected subpopulation, is not an agent in the sense of T1. The statement is correct only as "no agent can beat in expectation". Keep the wording that "selection on outcomes is a channel" consistently.

**m16. The intelligence definition is not quantified.** "Intelligence is the conversion of information … into control" is stated as a definition, but the paper never says which quantity *is* intelligence: Γ, η, ρ, or a profile over goals. Either commit (see M2) or present it as a slogan.

**m17. Fig. 1.** The gain S(θ,a) = Pr[y∈g | θ,a] uses set-valued goals, but T4 treats singleton goals ("succeeds if the outcome equals g"). For goal *sets*, the "number of distinct futures" interpretation must be restated: reliably hitting M disjoint sets is still bounded via the merged channel, but overlapping sets are not. Clarify.

---

## 5. Strengths

- **Honesty about novelty.** Prior QIF and Bayesian-prediction results are credited explicitly and prominently ("we state plainly that the mathematics … is not new"). This is exemplary.
- **Correct, clean proofs.** All of T1–T5b and Prop. 1, Prop. 3, Cor. 5 and Prop. 6 are correct. The minimal-hypothesis presentation (T1 needs only nonnegativity and Σ_a Q = 1) is instructive.
- **Faithful Lean formalization.** For the formalized results, statements match the paper and are often stronger. The axiom audit is clean. The documented deviations, especially the `[Nonempty O]` counterexample, are correct and show care. The verified Wordle kernel with a closed-form two-pass rule, plus a differential test, is a nice touch.
- **A natural reading.** Reading the QIF adversary as the agent is natural and potentially useful for evaluation methodology, especially the forensic idea: success above a provable ceiling certifies an outside channel. Once its units are stated correctly (M3), the certificate is a genuinely useful, model-agnostic contamination tool.
- **A good test case.** Wordle and set M are well chosen: every quantity is exactly computable, and Prop. 6 together with Table 4 shows the bound attained by consistent agents.
- **Honest scope statements.** The paper says up front that the theory does not price computation, and the engineering tasks are a thoughtful attempt to separate information from computation empirically.

---

## 6. Summary of requested changes (priority order)

1. Reformulate Open Problem 1 as goal-relative and asymptotic. Include the echo construction showing that the goal-uniform version is trivial. Correct the claims drawn from Example 7. (M1)
2. Replace η with a goal-relative efficiency, or demote it from "measure of intelligence". Align the acquisition/conversion decomposition with what is measured. (M2)
3. State the certificate lemma formally. Label all forensic numbers as max-leakage bits, give the sampling model behind the confidence claims, and soften "memorized information". (M3)
4. Make the dependence on the reference prior explicit, and qualify the nature/nurture and "no control without information" slogans. (M4)
5. Add the trajectory (open-loop baseline) version of T1 and the general-Θ version. State the static-world scope. (M5)
6. Formalize conditional Lemma 4 and Prop. 3 (and ideally Cor. 5). Replace "all theorems". Drop the M ≥ 1 remark. (M6)
7. Use valid information bounds (maximum over paths) in the engineering tasks, and qualify "information held fixed". (M7)
8. Add the joint input–output theorem log M + log s ≤ R(P) + C_∞(W̄_π), and either add a goal-specific achievability result or tone down the Shannon framing. Add the missing related work. (M8, m12)
