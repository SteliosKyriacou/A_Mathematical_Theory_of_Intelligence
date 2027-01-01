# Paper T, round 1: Lean verification and editor report (R2)

Object: `V3/paper_T/` at HEAD `8cd6351` (main.pdf 53 pp, main_anon.pdf 52 pp, supplement 21 pp), Lean `lean/MTI` (unchanged since `f97f8c1`, the `\repohash` cited in the paper).

**Recommendation: major revision.** The Lean claims are reproducible and honest at the level of the coverage table, and every number I recomputed is correct. But: (1) one theorem, with a claimed new form, has no proof anywhere; (2) a sign claim in the central theorem is false under the paper's own contamination model; (3) the formal-verification prose overstates what the new Lean files check; (4) the headline definition is only partly delivered, and the title is not yet earned as stated; (5) the anonymous build still carries identifying and revision-history traces.

---

## A. Lean verification

### A1. Build and audit (re-run, not taken from the repository)

| check | result |
|---|---|
| `flock … nice -n 19 lake build` in `lean/MTI` (worktree, symlinked packages) | **Build completed successfully (18513 jobs)**, exit 0. Only linter warnings: unused `Fintype` in `Decomp.val_eq_zero_of_mass`, and one long line at `Decomp.lean:315`. |
| grep for `sorry`, `admit`, `native_decide`, `axiom`, `opaque`, `unsafe`, `@[extern]`, `implemented_by`, `ofReduceBool` in `MTI/` and the top-level `.lean` files | none. The only hit is the docstring sentence "No `sorry`, no `native_decide`" in `Alpha.lean:32`. |
| `lake env lean Axioms.lean`, diffed with `lean/axioms_output.txt` | **identical** (176 lines) |
| axiom sets | 173 are `[propext, Classical.choice, Quot.sound]`; 3 Circuit lemmas use a subset. 168 are paper theorems + 8 Circuit, as stated in §15. |
| `scripts/lean_coverage.py` | 57 results, 41 with Lean, 16 paper-only, no missing labels, no missing Lean names, no nonstandard axioms (matches §15) |
| repo hash | `git diff f97f8c1 HEAD -- lean/` is empty, and `f97f8c1` contains all 12+1 files named in §15, so `\repohash` is valid. `Basic.lean` (1 line) is not mentioned; harmless. |
| audit coverage of the new files | all 19 `Decomp` declarations and 13 of 14 `Interp` declarations are in `Axioms.lean`. The missing one, `Interp.val_le_sup`, is a trivial lemma covered transitively. |

**Stale Lean docs.** `lean/MTI/README.md` and `lean/REPORT.md` still say "157 theorems" and do not mention `Decomp.lean`. §15 sends readers to this directory, so update both.

### A2. Statement-level check against the coverage table (Table 5)

I extracted the signature of every one of the 114 Lean names cited in `tab_lean.tex` (script in scratch, `stmts.md`). I read all of the `Decomp`/`Interp` statements and about 45 others line by line against the informal statements. The verdict column means: ✓ = the Lean statement matches the "checked part" claimed in the table; ≈ = matches, but the table or prose should say more precisely what is checked; ✗ = mismatch.

**New files (all declarations)**

| Lean | paper claim | verdict / remark |
|---|---|---|
| `Decomp.five_term_identity` | Thm 5.2 identity + signs | ≈ Pure real-number algebra. The orderings `s_q≤s*_τ≤s*_K`, `s≤s*_τ` are **hypotheses**, discharged separately by `Interp.sqv_le_bv`/`sav_le_bv`. `κ*≥0` and `Γ*_K≥0` rely on `le_blindValue`/`blindValue_le_bayesValue`, which the row does not list. Uses natural logs; fine. |
| `Interp.interp_identity`, `sqv_le_bv`, `sav_le_bv` | signs of L_acq, L_int, L_conv | ✓ |
| `Interp.sav_consistent` | Prop 5.3(i) | ≈ Covers **deterministic** belief-consistent agents only. The paper's (i) covers any Q supported on argmax u_h (tie convention). |
| `Interp.sav_eq_success` | link to P1 `success` | ✓ |
| `Decomp.negative_decision_loss` | Prop 5.3(ii) | ✓ exact instance (0.4 < 0.6) |
| `Interp.agent_gain_avg` | Prop 5.3(iii), L_dec ≥ −max d_H | ✓ multiplicative form with constants; log step on paper |
| `Decomp.split_not_identified` | Thm 12.1(b) | ✓ splits (0, log 1.5) and (log 1.5, 0) with the same s*=0.6, s=0.4 |
| `Decomp.bv_null`, `zero_budget_reduction` | Thm 5.4 identity, L_int⁰≥0, κ≤κ* | ≈ `aq` is **any** action, not required to be ρ-optimal. So the Lean statement is a general identity that never mentions ρ; "knowledge is the interpretation of the null experiment" is not encoded. It is stated for a θ-independent K=0 policy `Q : A → ℝ`. That is exactly the assumption the paper omits (see B3, major issue 2). |
| `Decomp.wrong_prior_bound` + `Interp.wrong_prior_ratio` | Thm 5.4(ii)–(iii), Cor 6.3 prior part | ✓ `s*_τ ≤ c₁c₂ s_q` for every nonnegative goal and channel, with the agent belief-optimal for `ρ·P`. The step "best constants = d_H" is on paper. |
| `Decomp.hybrid_telescope` | Thm 5.5(a) | ≈ **Trivial form.** It takes any positive nonincreasing real sequence. The substantive content (`x_t = E V*(h_t)`, `x_{t+1} ≤ x_t`) is a hypothesis. The table says "abstract form", which is honest; §15 lists it under "the new core of the theory is checked", which is not. |
| `Decomp.step_split` | Thm 5.5(b) | ≈ Three-real log algebra with `z≤y`, `w≤y` as hypotheses. Same remark. |
| `Decomp.knowledge_theorem`, `knowledge_theorem_joint`, `blindValue_meta` | Thm 6.1(a),(d) | ✓ instances of `experience_theorem` on the meta-world and on (φ,θ). |
| `certificate_pre` (for Thm 6.1(e)) | "knowledge then experience" | ≈ Generic two-stage certificate lemma. Its instantiation to the meta-world with R_K is on paper. |
| `Decomp.rb_unbiased`, `rb_second_moment` | Thm 12.2 | ✓ finite unbiasedness and second-moment (Cauchy–Schwarz) bound. The variance identity and the binary-goal formula are on paper, as the table says. |
| `Decomp.pipeline_price_le` | Thm 10.3(d) | ≈ One-line log inequality; admissibility of the pipeline (`s_dT ≤ s_T ≤ s_K`) is a hypothesis. Honest in the table, overstated in §15 ("sub-additivity of prices of computation"). |
| `Decomp.gamma_unique` | Thm 4.1 | ✓ **Substantive and faithful:** (A1)–(A4) on (0,1]², monotone-Cauchy squeeze with `Nat.floor`, conclusion `logb 2 s − logb 2 t`. This is the best new formal item. |
| `Interp.hilbert_bound`, `interp_bound_avg` | Thm 8.1(i) | ✓ (ratio constants; log and weighted forms on paper) |
| `Interp.hilbert_tight` | Thm 8.1(ii) | ✓ two-action goal gives ratio `(p₁/q₁)(q₂/p₂)` exactly. Rescaling to [0,1] and the choice of argmax/argmin worlds are on paper. |
| `Interp.goal_bound` | Thm 8.2 "first two inequalities" | ≈ Lean proves `v(a_p) ≤ c₁c₂ v(a_q)` given the two ratio hypotheses. The second inequality (≤ d_S) is obtained only after choosing c₁, c₂ as the maxima, which Lean does not do. Say "first inequality". |
| `Interp.regret_bregman` | Prop 8.4 identity | ≈ **Vacuous as stated.** `Gp` is an arbitrary real, and `G(p)=max_a v_p(a)` and convexity/subgradient are not encoded, so the theorem is `x − y = x − z − (y − z)`. Either encode `G` or drop the row. |
| `Interp.val_le_mul` | helper | ✓ |

**Older files (sample of 30 checked line by line)**

| Lean | claim | verdict |
|---|---|---|
| `experience_theorem` | Thm 3.1 | ✓ nonnegativity + `ΣQ=1` only, as the text says |
| `control_le_revelation_log` (Theory) / `…'` (Additions) | log form | ✓. Both exist; the table means the unprimed one. |
| `revelation_le_card`, `one_le_revelation`, `revelation_det` | Cor 3.2 | ≈ only the `|O|` bound is cited. `revelation_le_card_worlds` (Extensions:152) proves `≤ |Θ|` but is not listed. Add it. |
| `success_le_bayesValue`, `bayesValue_attained`, `blindValue_le_bayesValue`, `bayesValue_le_revelation_mul` | Thm 3.3 | ✓ |
| `ml_attains`, `tightness` | Prop 3.4 | ✓ |
| `chain_rule_bound`, `chain_rule_rounds` | Thm 3.5 | ✓ product forms |
| `DTree.revelation_tree_le(_paths)`, `tree_experience_theorem` | Thm 3.6 | ✓ path-max product; `_paths` needs entries in [0,1] |
| `revelation_coinMix_le`, `randomized_experience_theorem`, `revelation_indep_coin` | Lem 3.7 | ✓ |
| `DTree.sequential_experience_theorem` | Thm 3.8 | ✓ deterministic act map (non-anticipation not enforced; disclosed in S1) |
| `Battleship.battleship_ceiling(_pow)` | Cor 3.9 | ≈ `isShot : ℕ → Bool` fixes the **schedule** (shot or question per step, not history-dependent), and the experiments are deterministic. The table says "deterministic, fixed schedule", which is correct. The corollary's "any adaptive order, possibly randomized" is paper-only. |
| `shot_revelation_le`, `question_revelation_le_two`, `first_shot_revelation_le` | Cor 3.9 | ✓ |
| `revelation_tensor`, `R_garble_le`, `revelation_id_bool` | Thm 4.2(i) for R | ✓ (B1–B3; B0 not formalized) |
| `revelation_isGreatest`, `prior_uniform_attains` | Thm 4.3(i) | ✓ |
| `success_le_blind_mul_revelation_garble`, `kAction_bound`, `kAction_attained`, `revelation_two_rows` | Thm 4.3(ii) | ✓ |
| `revelation_bec`, `bec_shannon_lt_R` | fogged shot / Thm 4.5 facts | ✓ |
| `bayes_recommendation`, `revelation_garble_le`, `budget_value_le`, `budget_mix`, `revelation_mix_le` | Thm 7.1(i),(ii), mixing | ✓ |
| `det_channel_menu` | Thm 7.1(iv) "menus" | ≈ deterministic channels only. "Stochastic channels with ≤ b outputs have value M(b)" is paper-only. |
| `ident_value`, `subset_gap` | Prop 7.3(a),(b) | ✓ |
| `Battleship.strip_*` | §7.2 | ✓ values 1/2, 1, 3/4, question Λ=2, s*=1 |
| `control_converse(_avg)`, `input_output(_sharp)` | Thm 9.2 | ✓ |
| `Compute.chain_value_later/earlier`, `chain_bayes_later`, `control_decomposition` | Prop 10.2(iv), identity | ✓ |
| `Compute.card_image_run_le`, `sim_priced_control` | Thms 10.4–10.5 | ≈ **experiments are deterministic too** (`ee : Θ → X → E`), with the bound `|E|^{e(τ)}`, not the node bounds b_v. The table says only "deterministic binary calls"; add "deterministic experiments". |
| `Compute.needle_ldim`, `needle_control` | bump prior bound log(n_c+1) | ✓ |
| `Coding.lagrangian_converse`, `converse_convexity`, `MStrat.sim_*`, `sum_resample` | Thm 11.2(a) | ✓ Lagrangian form (W lower-bounds every WF single-component strategy) |
| `Coding.expected_budget_counterexample`, `noiseless_cell_lagrangian` | Thm 11.2(d) | ✓ |
| `Coding.price_split`, `zero_price_iff` | Thm 11.4 | ✓ but `by ring`: "algebraic identity only" is correct |
| `Coding.grv_garbling_strict`, `qary_*` | Prop 11.7 | ≈ k<1 only. The table says "key strict inequalities"; fine. |
| `Coding.erasure_converse`, `erasure_repeat_*` | Prop 11.8 | ✓ (Lean ε = erasure probability, i.e. 1−β in the paper) |
| `Coding.bsc_potential`, `bsc_chord_lower_bound` | Prop 11.12(i) lower bound | ✓ |

**Lean verdict.** No mismatches (✗). The table's "checked part" column is honest almost everywhere. The problems are in the prose:

- §15: "the new core of the theory is checked in its finite form: … the hybrid telescoping and stage split …, and the sub-additivity of prices of computation".
- S1: "positivity hypotheses … are the only deviations of the Lean statements from the informal ones".

Of the 19 new `Decomp` declarations, the substantive ones are `gamma_unique`, `knowledge_theorem(_joint)`, `wrong_prior_bound` and `rb_*`. `five_term_identity`, `zero_budget_reduction`, `hybrid_telescope`, `step_split` and `pipeline_price_le` are log algebra whose content sits in their hypotheses, and `regret_bregman` is vacuous. Reword §15 and S1 accordingly, and list the real restrictions: fixed Battleship schedule, deterministic experiments in the simulator theorems, deterministic consistent agents, deterministic menus, abstract hybrid sequence.

---

## B. Editor report

### B1. Does the paper deliver the definition?

*"Intelligence is how well you turn what you know and can learn about the world into a better chance of reaching your goal."*

**Delivered well**
- "Better chance" → success s as a probability, with the gain measured as a ratio in bits. Thm 4.1 gives a real (if elementary) argument that the ratio, not the difference, is forced.
- "Can learn" → budget-K experiments, with ceiling Γ*_K ≤ R_K.
- "How well you turn … what you can learn" → Γ against Γ*_K and the three losses. This part is precise, bounded term by term, identifiable (Thm 12.1), and the best section of the paper.

**Not delivered, or delivered loosely**
1. **"How well you turn what you know" is not measured as a conversion efficiency.** κ = log(s_ρ/s_∅) measures *how much* knowledge shows up in blind behaviour, not how well it is turned. The natural analogue of Γ against Γ*_K exists in the paper's own framework but is never defined: the meta-level attainable value s*(P_Z) (Thm 6.1(c)), giving a "knowledge-conversion loss" log(s*(P_Z)/E s_ρ). Without it, the "what you know" half of the sentence is quantity, not skill.
2. **κ conflates knowing with acting.** The paper itself shows it (§13): an agent with the exact prior that misimplements 20% of the time has κ = 0.015 instead of 0.206, because a decision error looks like missing knowledge. So the headline mapping "κ = what you know" (eq. 1, underbrace) is misleading. Either define knowledge by the belief-optimal blind action, κ_q = log(s_q⁰/s_∅) (needs a prior report, O0 with report), with κ = κ_q − L_dec⁰, or rename κ as "blind performance".
3. **"How well" suggests a degree; the paper refuses a scalar** ("Intelligence, for this task, is the profile"). That is a defensible scientific choice, but it is not what the sentence says. Say explicitly that the sentence is operationalized as a vector, and which coordinates carry "how well" (Γ/Γ*_K, the losses, κ against s*(P_Z)).
4. "About the world" and "your goal" are both relative to the analyst's π and a single fixed S. The Scope paragraph in §16 says this; the introduction should say it where the words are mapped.

### B2. Does it earn the title? (honest assessment)

"A Mathematical Theory of Intelligence" invites comparison with Shannon: a unique quantity, an exact answer, a surprise, and a design principle.

- **Unique quantity: half earned.** Γ is unique under (A1)–(A4). But (a) the argument is the monotone Cauchy equation (the paper says so), and (b) the real modelling assumption is hidden: that credit depends only on (s, s₀). Call it (A0) and state it. R is explicitly *not* axiomatically unique (Thm 4.2; §16 admits it). It is selected by goal-uniform extremality, which is close to definitional and is known (Braun et al.; Alvim et al.; Issa et al.).
- **Exactness: earned, mostly for known or elementary pieces.** The R converse, the V(Λ) LP and the identification value are known. The Hilbert-metric characterization, the sharp Rényi threshold and the every-n uncooperative converse are new but elementary.
- **Surprise: modest.**
  - The genuinely striking points are that reliable rates without an encoder get no coding gain and that hard and expected budgets separate (Thm 11.2(c,d)), plus the R-versus-I gap for contamination (22.3 worst-case bits against 0.29 Shannon bits).
  - "Shannon capacity does not bound one-shot control" is known in the maximal-leakage literature.
  - The negative decision loss and the cancellation result are mild.
- **Design principle: weak.** The actionable principles are "report the profile", "score by posterior expectation on fresh prior draws", "choose experiments whose bits the goal can use" and "compute V(2^r) before running agents". These are measurement principles, not principles for building intelligent systems. Nothing plays the role of separation or coding.

**Net.** The paper is an excellent, honest, largely correct *decision-theoretic accounting framework for single-task agent evaluation*, with a formalized core. It is not yet a theory of intelligence in the Shannon sense: no cross-task quantity, no learning dynamics, goals fixed. The ledger (§14) and "What the paper does not claim" are commendably candid, which makes the title's overreach more visible. Either retitle (e.g. "… of Control from Experience: …") or add a subsection, "What would make this a theory of intelligence", that confronts the Shannon comparison directly instead of the "How far the analogy goes" paragraph.

### B3. Correctness issues found while editing

1. **Thm 4.4 (α-control bound) has no proof anywhere.** The main text gives none. The supplement's paragraph says "The proof in the main text is complete except for two cases", then uses `q_1` and `kl_α`, neither defined in Paper T: a leftover from the P1 text adapted by `adapt_supp.py`. This matters because:
   - the ledger claims the "[0,1]-gain form and every-n converse" as **ours**;
   - Thm 4.5(b)–(c) depend on this bound.

   Restore the proof (data processing for the Rényi divergence applied to the success indicator, giving kl_α(s‖q) ≤ I_α, then a lower bound on kl_α).
2. **κ ≤ κ* (Thm 5.2) and L_int⁰ + L_dec⁰ ≥ 0 (Thm 5.4) are false for contaminated agents, which the paper itself models.** The proof uses "a randomized blind action is an average of actions". That fails when the K=0 action depends on θ through outside data (Thm 6.1(d); §6.2 certificate). In the paper's own contamination example, the first-shot hit rate 0.299 exceeds s₀ = 0.292, so κ > κ* and L_dec⁰ < −L_int⁰. Likewise s ≤ s*_τ needs the action to depend on θ only through h. State a "closed agent" assumption (the agent's action is conditionally independent of θ given its transcript) in Def 2.5 and Thm 5.2. Point out that violation of the ceiling is exactly what the certificate detects. The Lean statements already assume it (`Q : A → ℝ`, policies on H).
3. **The three-world innate example (Thm 6.1(b)) relies on an unstated tie-break.** Under the uniform reference, actions 1 and 2 both have value 1/3. The text says "chooses action 1 (uniform value 1/3 > 0.3)". With action 2, s_∅ = 0 and κ = ∞. State the convention or perturb the example.
4. **Uniqueness necessity claims (Thm 4.1).** `a log s − log s₀` satisfies (A2) only for a > 0; say a ∈ (0,∞)∖{1}. (A4) necessity (scaling) is not stated.

All other numbers I recomputed independently match the text:
- engineering example: re-ran `engineering_example.py`, all checks pass;
- κ*, d_H values, the mirror-generator κ̄ = 0.082 and κ_innate = 0.049;
- the strip values;
- BSC/BEC capacities and α* = 1.3537;
- Battleship bits: log₂9, 141.8, 1.43–2.78;
- Battleship-cell anatomy: 0.262 = 0.171 + 0.079 + 0.011;
- erasure slack 0.549, sonar values, K₄ gap 5/6, safe-action example 0.018 bits;
- Hilbert one-sided examples (9.97 and 19.9 bits);
- certificate 0.035 bits and kl = 0.00017.

### B4. Structure, clarity, length

- 53 pp main (text ends p. 45), 57 numbered results, 16 sections, plus a 21-page supplement. The central object (the profile, §5) starts on p. 12; §4 (Rényi family, three theorems and an open problem) sits between the reader and it.
- Suggested cuts and moves:
  - move Thms 4.2, 4.3(iii)–(iv), 4.5 and Op. Problem 4.6 to the supplement, keeping Thm 4.1 and one paragraph on why R;
  - compress §11 (rates; 4.5 pp, 12 results) to the coding theorem, the anatomy-by-components theorem and the Battleship-cell example;
  - compress §10.4–10.5 (memory, cryptographic examples, P vs NP), which are peripheral to the definition.

  Target about 35 pp.
- The headline eq. (1) packs three identities into one display. Give the reader one picture of the seven successes on a line (s_∅ ≤ s₀ ≤ s*_K, s ≤ s*_τ ≤ s*_K …) with the log-gaps labelled; it would do more than the prose.
- Figure 1: the stage labels (acquisition / interpretation / decision) are misaligned with the boxes ("acquisition" sits under WORLD); there is no contamination arrow from WORLD to PAST DATA although Thm 6.1(d) uses it; computation is mentioned only in the caption.
- The abstract has 341 words and lists about 15 results. Cut it to about 200: definition → Γ unique → R ceiling/exact → decomposition with its three bounded losses → knowledge theorem → measurement → examples/Lean. Remove "an honest ledger" (self-praise).
- Typos: tab_coverage caption opens ``the shot hits with no closing quote (fix in `make_tables.py`). The ledger entry "Private coins, sequential form … elementary forms, ours" is vague.

### B5. Notation consistency with V3/NOTATION.md

NOTATION.md promises "every symbol has one meaning". Violations in the PDF:

- **κ**: κ′ is a constant in Thm 4.3(iii) and a continuation policy in S3 (Thm 5.5(c)); κ_ex(m) is a number of calls in Thm 10.6. κ is reserved for knowledge.
- **K**: a kernel in Def 10.1 (M4), Prop 10.2(v) and S2/S4 (stochastic K). K is "only the budget".
- **a**: a = 1−1/α appears in the same formula as the actions a_q, a_p (Thm 8.3). NOTATION sanctions this, but it should change (e.g. ϑ or λ_α).
- **β**: the control-variate coefficient in Thm 12.3 and the power (1−β) in §12.4, while β is the erasure probability.
- **ρ**: ρ_YM (a correlation) while ρ is the agent's prior.
- **m**: history mass m(h), ships m, experiment count m (Thm 10.6), "m-subset family", and m = min π (S2).
- **M**: memory budget, number of worlds/goals, and the answer-luck martingale.
- **T**: the computation budget and a subset T in Λ_b.
- **D**: distortion and the Lipschitz dimension [0,1]^D.
- **N**: stopping time, number of distinct rows, number of cells, and N_F.
- **δ**: used five ways. **γ**: tempering and the target in Thm 10.6. **σ**: policy and Gaussian noise. **L**: Lipschitz constant, and the loss symbols.
- The **k** of the 2^k identity instance (Prop 3.4) clashes with the rates budget k.

### B6. Main versus supplement consistency

- The supplement's "proof in main text" for Thm 4.4 is missing (B3.1).
- The supplement cites P1/P4 working paths (`papers/p1_theory/scripts/{alpha_family,value_bits,rates}`, `papers/p4_compute/scripts/*`, `papers/p1_theory/NUMBERS.md`, `e3/e4/e7.log`), and NUMBERS.md maps numbers through "P1N/P4N" rows. This is not self-contained for Paper T: point to V3 copies or an archive path.
- Intro: "Full proofs not given in the text are in the supplement (S1–S9)". True except for Thm 4.4 and Cor 7.2 (trivial).
- Ethics/contrib: "the paper proofs … are given in full in the supplement": same exception.
- The section map and S-numbering are consistent, and there are no undefined references in any of the four PDFs.

### B7. Known versus new

The ledger is good and unusually candid. Corrections:
- Thm 4.4 "[0,1]-gain form ours" needs a proof (B3.1).
- The "five-component profile and its sign structure are new": the sign structure is elementary, and one sign (κ ≤ κ*) is wrong without the closed-agent assumption.
- Thm 5.5 "multiplicative form … new": fine, but note that its Lean content is the abstract telescoping only.
- Thm 11.2 strong converse "new in this setting": plausible. Cite Polyanskiy–Poor–Verdú 2011 in the ledger too, not only in the text.
- Say once, prominently, that Γ is Yudkowsky's optimization power made operational. It is in §14 but it is the closest antecedent of the headline quantity.

### B8. Citations verified on the web (25)

**Existence and bibliographic data**, confirmed via publisher, dblp, arXiv or proceedings pages:
alvim2012gain (CSF 2012), issa2020operational (TIT 66:1625), esposito2021generalization (TIT 2021), braun2009oneTry (ENTCS 249), saeidian2021optimal (ITW 2021), wu2020optimal (CNS 2020), grand2026battleship (ICLR 2026, arXiv 2510.20886), raz2019fast (JACM 66), garg2018extractor (STOC 2018), li2024chain (ICLR 2024), merrill2024cot (ICLR 2024), chen2016bayes (JMLR 17), gastpar2003code (TIT 49:1147), polyanskiy2011feedback (TIT 57:4903), malloy2014sequential (TIT 2014), zarrabian2024extension, oren2024proving (ICLR 2024), burch2018aivat (AAAI 2018), wasserman1992invariance (AoS 20:2177), derobertis1981bayesian (AoS 9), yudkowsky2008optimization (LessWrong 2008), alvim2014additive (CSF 2014).

**Content checks** (read in the source):
- Alvim et al. 2012, **Thm 5.1 is the "Miracle" theorem** (ML_g(C) ≤ ML(C)) ✓.
- Raz 2019, **Thm 1: "for any c < 1/20 there is α > 0 … memory ≤ cn², m ≤ 2^{αn} ⇒ Pr[x̃ = x] ≤ O(2^{−αn})"** ✓. It supports Thm 10.7(a) via the ML readout of the memory state.
- Esposito et al. Cor 1 and Issa et al. Thms 4–5 and Sec. VI-A were verified in earlier P1 rounds (journal versions); the attributions match.

**Fix**: zarrabian2024extension was published at **IEEE CSF 2025** (dblp `conf/csfw/ZarrabianS25`). The bib still has arXiv 2024.

### B9. Anonymity of main_anon.pdf / supplement_anon.pdf

- Text: no author name, affiliation, URL, GitHub, hash, Saisho.ai or acknowledgments. The only "Claude" strings are Claude Shannon and Claude Berrou in the references, plus the AI-contribution table. Running head "Anonymous".
- Metadata: `pdfinfo` has no Title/Author/Subject/Keywords. A raw scan and a zlib-decompressed stream scan find no name, home path or URL.
- **Residual identification risks** (not strict leaks, but reviewers will find the authors in one search):
  1. The title is identical to the public GitHub repository name `A_Mathematical_Theory_of_Intelligence`.
  2. Repository-specific paths in the anonymous text and supplement: `V3/paper_T/NUMBERS.md`, `V3/theory/scripts/…`, `lean/MTI/MTI/`, `papers/p1_theory/…`, `papers/p4_compute/…`.
  3. The anonymous contribution table names "Claude, orchestrating agent / formal-proof agents (Lean) / manuscript agents", a distinctive signature matching the named version and any public preprint.

  Replace the paths with "archive/…" in the anonymous build (a `\anonpath` macro exists in P4), and shorten the anonymous contribution statement to one sentence.

### B10. Revision-history wording

No "reviewer/round/previous version/first draft" wording in either PDF. Provenance leftovers to remove:
- "the proof in the main text is complete except for two cases" (S2; P1 text);
- `papers/p1_theory/…`, `papers/p4_compute/…` and `e*.log` references in the supplement;
- the named-build acknowledgment "independent AI reviewer instances" is acceptable, but do not carry it into the anonymous build (currently it is not).

---

## Major issues (one line each)

1. Thm 4.4 (α-control; claimed "[0,1]-gain form ours", used by Thm 4.5(b,c)) has no proof; the supplement refers to a non-existent main-text proof with undefined q₁, kl_α.
2. κ ≤ κ*, L_int⁰ + L_dec⁰ ≥ 0 and s ≤ s*_τ need an unstated closed-agent assumption; the paper's own contamination example (0.299 > s₀ = 0.292) violates κ ≤ κ*.
3. §15 and S1 overstate the formal verification: the new `Decomp` items named there (hybrid telescoping, stage split, pipeline sub-additivity, five-term identity) are log algebra with the content in hypotheses; `regret_bregman` is vacuous; the "only deviations" sentence hides the real restrictions (fixed Battleship schedule, deterministic experiments in the simulator theorems, deterministic consistent agents and menus).
4. The definition is only half delivered: "how well you turn what you know" has no conversion measure (no attainable-knowledge reference s*(P_Z) and knowledge-conversion loss), and κ conflates knowledge with decision quality.
5. The title is not yet earned: R is not axiomatically unique, the exact results are mostly known or elementary, surprises are modest and there is no design principle beyond measurement. Retitle, or confront the Shannon comparison explicitly.
6. Anonymity/self-containment: repository paths and P1/P4 working paths in the anonymous PDFs, the title equal to the public repo name, and a distinctive AI-contributor table; NUMBERS.md traces numbers through P1/P4 files.
7. Notation violates NOTATION.md's one-symbol-one-meaning rule (κ′/κ_ex, kernel K, β, ρ_YM, m, M, T, D, N, δ, and a = 1−1/α next to actions).
8. Length and structure: 45 pp of text, 57 results, the core definition on p. 12, a 341-word abstract; move the Rényi-family, rates and cryptographic material to the supplement.

## Minor

- Innate example tie-break (B3.3).
- (A2)/(A4) necessity wording (B3.4).
- Table 5: add `revelation_le_card_worlds`; say "first inequality" for `goal_bound`; "deterministic experiments" for the simulator theorems; "deterministic" for `sav_consistent` and `det_channel_menu`; list `blindValue_le_bayesValue` for Thm 5.2.
- Update `lean/MTI/README.md` and `lean/REPORT.md` (still 157 theorems, no Decomp).
- Zarrabian → CSF 2025.
- tab_coverage caption quote.
- Figure 1 label alignment and the missing contamination arrow.
- Fix the two Lean linter warnings.
