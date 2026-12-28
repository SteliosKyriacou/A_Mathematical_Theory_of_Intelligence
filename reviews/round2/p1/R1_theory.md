# Referee report, round 2: P1 "A Mathematical Theory of Intelligence". Theory, definitions and proofs

**Referee focus:** information theory and decision theory. I checked every definition, theorem and proof (main text and Appendix A, "Proofs"), whether the conceptual claims follow from them, and whether the round-1 theory issues (R1, plus the theory parts of R3 and R4) were resolved in this split paper.

**Material read:**
- all of `papers/p1_theory/*.tex`, `NUMBERS.md` and `SPLIT_NOTES.md`;
- `reviews/round1/{R1_theory,R3,R4,RESPONSE}.md`;
- the Lean statements of `input_output`, `certificate` and `sequential_experience_theorem` (`lean/MTI/MTI/Extensions.lean`, `Adaptive.lean`);
- `lean/axioms_output.txt`, which has 67 "depends on axioms" lines, as claimed.

I did **not** rebuild the Lean project.

**Independent computations** (throwaway scripts run with the repository venv and then deleted from scratch; each check is easy to reproduce from its description):

1. **20,000 random finite systems**, with |Θ|, |A|, |O|, |Y| ≤ 6 and Dirichlet priors and channels.
   - The following showed 0 violations above 1e-12; the maximum excess was ≤ 6.4e-16, i.e. roundoff: T1, attainable control (s ≤ s\* ≤ Λs₀ and s₀ ≤ s\*), the input–output theorem for random and Bayes-optimal goal-conditioned policies, the two-stage chain rule, Lemma `lem:random` (identity Λ = Σ_r ν(r)Λ(P_r) exact to 1e-12), I ≤ R, the Fano-type bound and the Shtarkov lower bound.
   - In addition, 5,000 random variable-length, variable-alphabet decision trees (some deterministic nodes) satisfy both inequalities of Thm `thm:tree`.
2. **Input–output theorem.** It is attained non-trivially, beyond |Θ| = 1. Take worlds that are cyclic shifts W_θ(y|a) = [y = a+θ mod M], uniform prior, and identity experience. Then s = 1 = Λ(P)·2^{C∞(W̄)}/M, with C∞(W̄) = 0 (checked for M = 3, 5, 8).
3. **Worked-example arithmetic.** All reproduced:
   - R = 2.9895, I = 0.0335, s₁ = 0.3431%, certificate 2.9895, d(s₁‖s₀) = 0.00594;
   - 150/2315 = 6.479%, log₂150 = 7.229, log₂243 = 7.925, log₂2315 = 11.177;
   - 243/2315 = 0.105, 238/2315 = 0.103, log₂(12972/2315) = 2.486;
   - ρ₁ = 44/127 = 0.346 and s₂ = 0.0190.

   For the ε-channel I also checked numerically that R = log(1+ε(M−1)) and I = ε log M (M = 50, ε = 0.1).
4. **Wordle.** Independent re-implementation of the two-pass feedback rule over all 12,972 allowed guesses × 2,315 answers.
   - n(trace) = 150 is the **unique** maximum. The runners-up are salet and crate at 148, then slate and reast at 147.
   - n(slate) = 147, n(crane) = 142, n(soare) = 127. The soare feedback entropy is 5.886 bits.
   - 238 patterns occur among answer–answer pairs.
5. **Hard-core example.** Brute force for n = 1..8 confirms s₀ = ½ + 2^{−n−1} exactly, and Γ\* = 1 − log₂(1+2^{−n}).
6. **Sequential theorem.** A two-line counterexample shows that the scope sentence after Thm `thm:sequential` is false as stated (Major 2).

---

## 1. Summary

P1 is the theory third of the combined round-1 manuscript. It restates the known multiplicative g-leakage capacity bound s ≤ Λ(P)s₀ (Alvim et al. 2012, Thm 5.1), "the experience theorem", and builds a toolkit for evaluating agents around it:

- tightness and attainment for identification;
- an adaptive chain rule and a variable-length decision-tree version;
- coin-dependent randomization;
- action sequences against an open-loop baseline;
- measurable world spaces with countable O;
- attainable control Γ\* and the factorization of Γ/R into ε·κ;
- an acquisition/conversion decomposition;
- an action theorem and a joint input–output bound;
- the learning theorem and the Shtarkov/NML identity;
- I ≤ R and a Fano-type lower bound;
- a certificate of outside information;
- exact Wordle ceilings;
- a goal-relative formulation of the "price of computation" with two cryptographic examples.

Most finite-set results are formalized in Lean. Propositions `prop:mi`, `prop:fano` and `prop:general-theta` have paper proofs.

**Correctness.** Every displayed theorem, lemma and proposition is correct as stated, and every proof in Appendix A is correct, up to the small gaps listed under Minor issues. I found no mathematical error. The numbers in the paper are right; I recomputed all of them, including the Wordle ones from scratch.

**What remains wrong is at the level of claims.**
- One of the results advertised as new is the original QIF quantity itself.
- One scope sentence is false.
- One worked example violates the hypotheses of the lemma it invokes.
- The compute-pricing definition assigns zero price exactly where the text says "all difficulty is computation".
- The "joint input–output limit" is T1 averaged over goals, and should be presented as such.

## 2. Recommendation: **Major revision (light)**

All fixes are textual or require at most one short new example; no new proofs of substance are needed. I nevertheless recommend major rather than minor revision, for two reasons:

1. The paper's contribution, as it states itself, is the **collection, extension and verification** of known results. The accounting of what is new versus known is therefore the substance of the paper, and it is currently wrong in a central place: Γ\* is exactly the multiplicative g-leakage, and Thm `thm:attainable` is the miracle theorem in its original form (Major 1).
2. Four conceptual claims do not follow from the stated mathematics: Majors 2–5.

If these are fixed, the mathematical side is acceptable. Whether the remaining genuinely new material (the variable-length tree rule, coin-dependent randomization, the open-loop sequential form, the certificate, the computation-pricing formulation and the exact Wordle guess-2 value) suffices for a JMLR theory paper is a significance judgement that I leave to the editor and R4. Every one of these results has a one- to five-line proof.

---

## 3. MAJOR issues

### M1. Attainable control Γ\* is multiplicative g-leakage; Thm `thm:attainable` is Alvim et al.'s Theorem 5.1 in its original form, not a new result

**Locations:**
- `sec_intro.tex:25`: contribution 2 lists "attainable control (Theorem `thm:attainable`)" among the **new results**;
- `sec_intro.tex:17`: "In its direction we offer goal-relative attainable control";
- `main.tex:84`: the abstract, "collect, extend …: … goal-relative attainable control";
- `sec_model.tex:56–64`: Def. `def:attainable`;
- `sec_theorems.tex:28–30`: the header of Thm `thm:attainable` is not marked "known".

**Problem.** In Alvim et al. (2012):
- the posterior g-vulnerability of prior π under channel C is V_g[π▷C] = Σ_y max_w Σ_x π(x)C(x,y)g(w,x). This is exactly s\*(S,P), with g = S, w = a and y = o;
- the prior g-vulnerability is V_g(π) = max_w Σ_x π(x)g(w,x) = s₀;
- the multiplicative g-leakage is log(V_g[π▷C]/V_g(π)) = Γ\*(S,P).

Their Theorem 5.1, the miracle theorem the paper cites for T1, is the statement L×_g(π,C) ≤ ML×(C) = R(P), i.e. Γ\* ≤ R. "s₀ ≤ s\*" is the standard non-negativity of g-leakage, and "s ≤ s\*" is optimality of the Bayes rule. Therefore:
- Thm `thm:attainable` is entirely known;
- κ = Γ\*/R is "g-leakage over capacity";
- Prop. `prop:tight-any` (correctly marked known) is the companion attainment result.

The paper never says that Γ\* is g-leakage. The only occurrence of "g-leakage" in the paper is as the name of the T1 bound (`sec_intro.tex:20`).

The issue is not cosmetic. Round 1 (R4 M3) asked for exact attribution, and the revision introduced Γ\* in response to R1 M2. The response's own framing ("new results: attainable control …") has carried an attribution error into this paper.

Two related attributions are also missing:
- **Prop. `prop:fano`** is not marked known. With KL divergence and a 0–1 type loss, it is the generalized Fano inequality relative to the blind risk: Chen, Guntuboyina and Zhang (2016, JMLR), whose f-informativity bound with f = KL gives exactly I(θ;X) ≥ d(1−R_Bayes ‖ 1−R₀); see also Han and Verdú (1994). The same data-processing-plus-binary-KL argument appears in many lower-bound texts. Contribution 2 lists it as part of a new result.
- **The interactive decomposition.** Γ\*_K − Γ\*(S,P_τ) is the gap between the agent's g-leakage and the best adaptive g-leakage at budget K. Adaptive g-leakage of decision trees is studied in QIF (e.g. Alvim et al. 2020, ch. on adaptive adversaries and composition).

**Fix:**
- Mark Thm `thm:attainable` "known (Alvim et al. 2012, Thm 5.1; Def. of multiplicative g-leakage)".
- Add to Def. `def:attainable`: "Γ\*(S,P) is the multiplicative g-leakage of P under prior π and gain function S".
- Remove attainable control from the list of new results in the abstract, `sec_intro.tex:17` and `:25`. What is new is the *use* (ε and κ as evaluation ratios, and the acquisition/conversion split), not the quantity or the inequality.
- Mark Prop. `prop:fano` as known, with the precise pointer.

### M2. Thm `thm:sequential`: "This covers trajectory goals such as rescaled cumulative rewards" is false in the theorem's own generality

**Location:** `sec_theorems.tex:91–99`.

**Problem.** The theorem lets outcome laws depend on θ, on past actions **and on past outcomes**, but requires the goal S(θ, a₁…a_n) to depend on θ and the actions only. Cumulative rewards are functions of the realized outcomes. They reduce to the required form only when E[r_t | θ, h_{<t}, a_t] is a function of (θ, a_{1..t}), as in bandits with i.i.d. rewards, or when all noise is put into θ.

**Counterexample.** Let |Θ| = 1, so Λ = 1 and R = 0. Let the first outcome y₁ be a fair coin that does not depend on θ, and let the goal (reward) be [a₂ = y₁]. The open-loop value is ½. The closed-loop agent that copies y₁ gets s = 1 > Λ·s₀^OL = ½.

This is the whole of feedback control against process noise with known dynamics. The theory covers it only by putting the noise into θ, as `sec_model.tex:22` acknowledges for "worlds that respond to actions", and then R counts the observation of the noise (cf. Touchette–Lloyd). The sentence at l.99 contradicts that remark.

**Fix.** Replace the sentence with a precise one: "This covers trajectory goals whose conditional expected reward given θ and the actions does not depend on past outcomes (e.g. bandits), and any goal once θ includes all randomness of the world. Goals that depend on realized outcomes beyond θ are not covered: with |Θ| = 1 and a goal that rewards copying a fair coin, Λ = 1 but s = 2s₀^OL."

Also state that the reduction from randomized (behavioural) agents to Lemma `lem:random` uses Kuhn's theorem (perfect recall).

### M3. The innate-knowledge example violates hypothesis (i) of the lemma it invokes

**Locations:**
- `sec_theorems.tex:114`: "against a reference prior uniform over the 12,972 allowed Wordle words, an agent that knows the 2,315-word answer list wins blind with probability 1/2315 instead of 1/12972, and Lemma `lem:certificate` certifies log₂(12972/2315) = 2.49 worst-case bits";
- repeated at `sec_examples.tex:18`.

**Problem.** Under the reference prior uniform on 12,972 words, an agent that guesses from the 2,315-word list wins with probability **1/12972**, not 1/2315. The 1/2315 rate holds under the *true* answer distribution π\* ≠ π. Lemma `lem:certificate` explicitly assumes θ ∼ π (hypothesis (i)), and the text after the lemma (`sec_theorems.tex:87`) itself warns that "if items come from π\* ≠ π, the excess may reflect only the mismatch". In this example the excess *is* the mismatch.

The statement can be made correct only in the hierarchical model that round 1 asked for (R1 M4) and that the response says was given, but which is not in the paper:
- θ = (L, w), with L a hyperprior-random 2,315-subset of the allowed words and w uniform in L, so that the marginal of w is uniform on the 12,972 words;
- innate experience o₀ = L.

Then s₀ = 1/12972 and s = 1/2315, and T1 gives R(P₀) ≥ 2.49 bits. But R(P₀) = log C(12972, 2315), roughly 7,000 bits. The 2.49 bits is a *lower bound certified by success*, not "the worth" of the knowledge. Also, the statistical version of the lemma would not apply, because the items share one L and are not i.i.d. from the marginal.

**Fix:**
- Write the hierarchical model explicitly, as two or three sentences in §4.6.
- Say "certifies at least 2.49 worst-case bits; the channel that reveals the list has R(P₀) = log₂ C(12972, 2315)".
- Change "is worth 2.49 bits" in `sec_examples.tex:18` accordingly.

This is precisely the prior-relativity point the paper wants to make, so it should be made correctly.

### M4. Price of computation: hard-wiring the blind baseline makes Δ_T = 0 exactly where the paper says "all difficulty is computation"; part (ii) of the open problem cannot exclude the echo goal

**Location:** `sec_computation.tex:6–14, 26–30`.

**(a) The zero-price case.** The paper itself notes that a circuit of size O(log|A|) outputs a fixed best blind action (l.10), so s\*_T ≥ s₀ in the non-uniform model. Hence for a fully specified problem (|Θ| = 1, or any R = 0 channel):

- Γ\* = Γ\*_T = 0, and Δ_T = 0.

Yet l.30 says: "In fully specified design problems Γ\* = 0 and all difficulty is computation". The defined price of computation is therefore blind to the computational difficulty of finding the best action *under π*. It measures only the cost of *using the observation*.

The same paragraph then cites the companion's scratchpad gain as "evidence that Δ is large for that agent". But much of a design task's computational difficulty may be of exactly the kind Δ_T sets to zero.

Round 1 (R1 M1, "s_{0,T} is near-vacuous") flagged this. The revision chose hard-wiring without drawing the consequence.

**(b) Part (ii) of the open problem.** It proposes "goals of fixed circuit size as T grows" to exclude goals that contain the decoder. But Remark `rem:echo`'s own one-way-permutation echo goal S(θ,a) = [a = f(θ)] has the circuit size of f, which is polynomial and smaller than the agent's T. Echo attains Λ = 2ⁿ while computing nothing.

Bounding the goal's size cannot exclude goals that *compute the channel*. For families, "fixed size as T grows" is also not well defined, since the goal must read n-bit inputs.

**Fix (a), either of:**
- **Option 1.** Make agents uniform: algorithms that receive the instance description (samplers or circuits for π_n, S_n, P_n) and run in time T(n). Define a computationally bounded baseline s_{0,T}, and then distinguish the price of *using* information, Δ_T, from the price of *optimizing under the prior*, log(s₀/s_{0,T}).
- **Option 2.** Keep the non-uniform definition, say explicitly that it prices only the use of observations, and delete or rephrase the "fully specified" sentence and the inference drawn from the companion result.

**Fix (b).** Replace (ii) by a condition that excludes goals that compute the channel or its inverse. For example:
- goal classes closed under a fixed reference computation that is independent of P; or
- S that depend on θ only through a fixed statistic whose relation to o is not efficiently computable.

Alternatively, state openly that finding such a class *is* the open problem.

**(c) The two examples do not bracket anything in the goal-relative sense.** Both have Δ_T/Γ\* → 1: exactly in Example `ex:owf`, and ≥ c in Example `ex:invert`. They differ only in κ = Γ\*/R, which the paper (Remark `rem:echo`) argues is the wrong normalizer. The abstract's "its answer can range from one bit to a constant fraction of R" is therefore a statement about channel relevance, not about computation.

An example with an intermediate fraction of Γ\* is easy. Take θ = (x₁, x₂) ∈ {0,1}^{n+m}, o = (x₁, f(x₂)) with f exponentially hard, and S = [a = (x₁, x₂)]. Then:
- Γ\* = n + m;
- Γ\*_T ≤ n + (1−c)m, and Γ\*_T ≥ n by guessing x₂ blind;
- Δ_T ∈ [cm, m], an arbitrary fraction of Γ\*.

Add this example, or rephrase the abstract and contribution 5 in terms of Δ_T/Γ\*.

**Checked and correct:**
- Remark `rem:echo` (both constructions);
- the identification identity Γ\* = log|Θ| − H̃∞(θ|O) = R, and Δ_T = H^unp_T − H̃∞;
- Example `ex:owf`: s₀ = ½ + 2^{−n−1} (brute-forced for n ≤ 8), Γ\* = 1 − O(2^{−n}), Δ_T → 1 under Goldreich–Levin for non-uniform adversaries;
- Example `ex:invert`: Δ_T = log(1/s\*_T) = ω(log n), and ≥ cR under 2^{−cn} hardness.

### M5. The "joint input–output limit" is T1 applied per goal and averaged; the sharper bound actually proved should be stated, and the claimed coupling should be calibrated

**Locations:**
- `sec_theorems.tex:126–133`, Thm `thm:io`;
- `sec_intro.tex:17` ("In its direction we offer … a joint input–output limit");
- contribution 2;
- the abstract.

**Problem.** Fix g. Then Q(·|o,g) is a policy for the goal S_g(θ,a) = W_θ(g|a), and T1 gives s_g ≤ Λ(P)·max_a W̄_π(g|a). Averaging over g gives

  **s ≤ Λ(P) · (1/M) Σ_{g∈G} max_a W̄_π(g|a) ≤ Λ(P)·2^{C∞(W̄_π)}/M.**

The Lean proof (`Extensions.lean:319–323`, `hg`) proceeds exactly this way. Two consequences:
- **No interaction.** The theorem has no interaction between the input and output sides beyond T1. The output side enters only through the blind values of the averaged world.
- **A sharper bound is proved but not stated.** The intermediate bound is strictly sharper whenever G ≠ Y, or whenever the column maxima of W̄ are unequal. On 20,000 random instances its median ratio to the stated bound was 0.60, and the minimum was 0.001.

The theorem is correct, and attained non-trivially: the cyclic-shift worlds above give s = 1 = bound with |Θ| = M. The paper's attainment remark (`sec_theorems.tex:133`) covers only |Θ| = 1 and should mention this case. But R1 M8 asked for a coupling to "earn part of the analogy", and presenting this corollary as a joint limit overstates what it adds. In particular, it uses C∞ of the *averaged* world, not of the world the agent will face. The agent's learning of θ appears only through Λ(P).

**Fix:**
- State the sharper intermediate bound.
- Say "an immediate consequence of T1 applied to each goal".
- Give the cyclic-shift example as non-trivial attainment.
- Drop "in its direction we offer" from the Shannon-analogy paragraph, or keep the theorem and the claim but in proportion.

---

## 4. MINOR issues

1. **Certificate, statistical version** (`sec_theorems.tex:82`, `sec_discussion.tex:§8.1`). Clopper–Pearson requires i.i.d. Bernoulli(s) outcomes. Items drawn i.i.d. from π are not enough if the agent carries state across items (memory, learning, "answers don't repeat"). Outcomes are then dependent, and the outside channel P′_i varies with i.
   - *Fix:* assume an agent whose state is fixed across items, or use a martingale (betting or Freedman) lower confidence bound for the average conditional success. The latter certifies max_i R(P′_i) ≥ log(p_lo/s₀) − R(P).
2. **"Deterministic part" of Lemma `lem:certificate`** (`sec_formal.tex:6`, `app_lean.tex:22`, `sec_intro.tex:26`). The non-statistical certificate is not "deterministic": it is the in-expectation statement with randomized policies, and Lean's `certificate` allows stochastic Q. Write "non-statistical (expectation) part".
3. **ρ is called "the conversion efficiency"** (`sec_model.tex:72`, `sec_examples.tex:13`), but the conversion efficiency is c = Γ/Γ\*(S,P_τ) (`sec_model.tex:70`). For identification under a uniform prior, ρ = s/s\* = 2^{Γ−Γ\*}, which is not c. For soare at t = 1, ρ₁ = 0.346 but c = log₂44/log₂127 = 0.781. Write "ρ = 2^{−(conversion loss)}, the conversion ratio", not "equals the conversion efficiency".
4. **Name clashes:**
   - "ceiling ratio" is used both for Γ/R (`sec_model.tex:64`) and for ρ = s/(Λs₀) (`sec_model.tex:72`);
   - "conversion efficiency" was "an earlier version's η" (l.64) and is now c (l.70). This revision-history wording should go, as R4 asked in round 1;
   - ε is both the agent efficiency and the leak probability of the ε-channel (`sec_model.tex:86`, `sec_examples.tex:23`). This repeats the clash R1 m8 fixed for the coin law;
   - c is the conversion efficiency, the node bound c_v (Thm `thm:tree`) and the hardness constant (Example `ex:invert`).
5. **Edge cases of ε, κ, α and c** (`sec_model.tex:56, 70`):
   - c is undefined when Γ\*(S,P_τ) = 0, so ε_K = αc fails there;
   - κ ∈ [0,1] needs P stochastic (Γ\* ≥ 0);
   - ε = −∞ when s = 0.

   State these. Also note that ε is a ratio of logarithms, and is numerically unstable when Γ\* is small (e.g. 34% of random systems have Γ\* = 0).
6. **Prop. `prop:general-theta`** (`app_proofs.tex:10–14`):
   - Correct (Tonelli on a jointly measurable, non-negative integrand), but it covers only countable O. Observations with densities (e.g. Gaussian noise) are the usual continuous case. Add the dominated version Λ = ∫ sup_θ p(o|θ) μ(do), with a measurability condition: θ ↦ p(o|θ) continuous on a separable Θ, so that the supremum is over a countable dense set, or use ess sup.
   - Give one example, e.g. a Gaussian location model with θ ∈ [−B, B]: Λ = 1 + 2B/(σ√(2π)).
   - Harmonize "standard Borel" (`main.tex:84`, `sec_intro.tex:15`) with "arbitrary measurable" (the proposition needs no standard-Borel assumption).
   - Note that Bayes attainment (Thm `thm:attainable`) is finite-only; in general s\* is a supremum and needs a measurable-selection argument.
7. **Lemma `lem:random`.** If the coin r influences the experiment but is *not* observed, the channel is the mixture Σ_r ν(r)P_r. Its Λ is still ≤ Σ ν(r)Λ(P_r), by post-processing or subadditivity of the maximum. One sentence would cover agents that forget their seed.
8. **Interactive-task estimator** (`sec_model.tex:70`). "The mean posterior-expected success of the Bayes action … is an unbiased estimate of s\*(S,P_τ)" requires the posterior under π and the strategy τ, with any coin observed, and τ fixed across tasks. Say so.
9. **Shtarkov paragraph** (`sec_theorems.tex:153`). "The experience and learning theorems are two faces of one quantity" overstates. The identity links R to the *minimax* regret (T5b's generalization), not to T5's Bayes-mixture regret log(1/π(θ)), and not to Γ for a given goal. The abstract's "linking the value of information to the regret of learning" has the same problem, since the value of information for a goal is Γ\*. Write "the largest value of information over all goals equals the minimax regret". In Thm `thm:shtarkov`, restrict the maximum over o to o with max_θ P(o|θ) > 0, to avoid log(0/0).
10. **Prop. `prop:tight-any` and the Wordle padding** (`sec_model.tex:72`). With padding, the Wordle action set is the 12,972 allowed words ⊋ Θ, whereas Prop. `prop:tight-any` takes A = Θ. Add "(actions outside Θ have zero gain, so s\* is unchanged)".
11. **Thm `thm:sequential` statement.** The outcome after a_n is irrelevant. Λ(P_pol) should be defined on the histories that precede the actions, or the paper should say that a final observation does not change Λ, by Lemma `lem:random`-type marginalization. The Lean version lets `act` depend on the whole leaf, i.e. it does not enforce non-anticipation. That is a harmless generalization, but say so in App. B deviations.
12. **Def. `def:bounded`.** A lookup table for an arbitrary f: {0,1}^m → A needs Θ(2^m log|A| / m) gates (Lupanov) or O(|O|·(m + log|A|)) naive, not O(|O| log|A|). This is immaterial to the argument; fix the order.
13. **Attribution of the name "miracle theorem"** (R1 m13). The response says the text reads "their Theorem 5.1, later called the 'miracle theorem'". In P1 that qualifier was lost in the split: `sec_intro.tex:13` says "the 'miracle theorem' of Alvim et al. (2012)", and `sec_related.tex:4` says "whose Theorem 5.1 (the 'miracle theorem')". Restore "later so named by Alvim et al. (2014)".
14. **Prop. `prop:fano` statement.** It holds for randomized policies and any s₀ < 1. Mention that the proof gives the slightly stronger d(s‖q), with q the success of the agent's action marginal under the product law.
15. **Thm `thm:chain` statement.** It says "for stochastic rounds Λ ≤ |O|^n". With a nonempty O this matches Lean; with round-dependent alphabets it should be Π_t |O_t|, which is covered by Thm `thm:tree`. Cross-reference.
16. **`sec_theorems.tex:46`.** "where Λ is the number of reachable transcripts" is true only for a *deterministic* quantized simulator. Say so here, as the proposition does.

---

## 5. Status of round-1 theory issues

| Round-1 item | Status in P1 | Comment |
|---|---|---|
| R1 M1, open problem ill posed (sup over goals) | **Partly** | Goal-relative Def. `def:bounded`, asymptotic families, echo remark and corrected examples: done and correct. New: hard-wired baseline gives Δ_T = 0 where "all difficulty is computation"; (ii) cannot exclude echo by goal size; both examples have Δ_T/Γ\* → 1 (Major 4). |
| R1 M2, η unsound | **Resolved** | ε = Γ/Γ\*, κ, acquisition/conversion via Γ\*_K; η demoted. Residual: ρ ≠ c terminology, name clashes (Minor 3–5); Γ\* is known g-leakage (Major 1). |
| R1 M3, forensic bits are max-leakage bits | **Resolved** | Lemma `lem:certificate` with units, prior-mismatch caveat, sampling model and Shannon counterpart. Residual: i.i.d.-outcome assumption with stateful agents (Minor 1). |
| R1 M4, reference prior | **Partly** | Relativity stated throughout (good). The hierarchical construction asked for is not given, and the worked 2.49-bit example violates the lemma's hypothesis (Major 3). |
| R1 M5, scope (sequences, dynamics, general Θ) | **Partly** | Thm `thm:sequential` and Prop. `prop:general-theta` added and correct; dynamics remark added. "Covers rescaled cumulative rewards" is false (Major 2); only countable O (Minor 6). |
| R1 M6, Lean fidelity and Lemma 4 | **Resolved** (not rebuilt by me) | Exact list; conditional Lemma `lem:random`; Prop. `prop:tight-any`, Prop. `prop:consistent` and Cor. `cor:wordle` formalized; M ≥ 1 artefact removed. I checked that the `certificate`, `input_output` and `sequential_experience_theorem` statements match the paper. 67 axiom lines present. |
| R1 M7, engineering information bound | **Resolved** (theory side) | Thm `thm:tree` gives the valid max-path bound; the application moved to P2. |
| R1 M8, Shannon analogy not earned | **Partly** | Joint I/O theorem added (but it is per-goal T1; Major 5); Shtarkov identity added; analogy paragraph and Bandwagon citation are good. Title kept; no fixed-goal achievability, though Bayes attainment trivially gives it at Γ\*. |
| R1 m1 "adds up" | Resolved | `sec_theorems.tex:56`. |
| R1 m2 description length "at most" | Resolved | Residual "two faces" overstatement (Minor 9). |
| R1 m3 support, min(\|O\|,\|Θ\|) | Resolved | |
| R1 m4 Sibson/Arimoto | Resolved | |
| R1 m5 edge conventions | Resolved | New edge cases for ε/κ/c (Minor 5). |
| R1 m6 I ≤ R proof, p(o) > 0 | Resolved | Proof checked. |
| R1 m7 Prop. 3 statement | Resolved | |
| R1 m8 notation clash (coin R) | Resolved, **new clash** | ε used twice; c used three times (Minor 4). |
| R1 m9 padding definition, guess set ⊇ Θ | Resolved | |
| R1 m10 k = 2 attained, 238 patterns | Resolved | Independently verified: 150 unique maximum; 238 patterns. |
| R1 m11 example assumptions | Resolved | |
| R1 m12 related work | Resolved | |
| R1 m13 "miracle theorem" attribution | **Partly** (regressed in split) | "Later called" qualifier missing (Minor 13). |
| R1 m14 `one_le_revelation` hypotheses | Resolved | `app_lean.tex:52`. |
| R1 m16 which number is intelligence | Resolved | "Profile, no single number". |
| R1 m17 set-valued goals in Fig. 1 / T4 | Resolved | |
| R3 M2 continuous Θ | Resolved (countable O) | See Minor 6. |
| R4 M3 novelty and attribution | **Partly** | Most headers attributed; Γ\*/Thm `thm:attainable` and Prop. `prop:fano` are presented as new (Major 1). |
| R4 minor "earlier version" wording | **Not** | `sec_model.tex:64` "which an earlier version of this paper called conversion efficiency η". |

## 6. Strengths

- **Correct mathematics.** I verified every proof line by line and found no errors. Every inequality held on 20,000 random instances plus 5,000 random adaptive trees. Every quoted number reproduces, including a from-scratch Wordle recomputation (n(trace) = 150 is the unique maximum over all 12,972 guesses).
- **Minimal hypotheses.** Theorems are stated with the hypotheses their proofs use. The `[Nonempty O]` counterexample and the x/0 artefact are documented honestly.
- **Real improvements since round 1.**
  - The variable-length tree chain rule fixes a genuine error of the combined paper.
  - The coin-dependent Lemma `lem:random` now covers its uses.
  - The certificate lemma states its units, prior relativity and sampling model.
  - The Fano-type Shannon counterpart gives a sober comparison: 2.99 worst-case bits versus 0.0059 bits.
- **Well-formulated open problem.** The goal-relative reformulation, with the echo remark and the identification case reduced to known computational entropies, is a clear and useful formulation, apart from the baseline issue in Major 4.
- **Precise formal claims.** The scope statement and the exact list of what is machine-checked are models of precision.
- **Short and focused.** The split paper is much shorter than the combined manuscript, keeps the theory self-contained, and quotes companion results only as such.
