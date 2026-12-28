# Referee report (round 2), P1 *A Mathematical Theory of Intelligence*: fidelity of the Lean formalization

**Referee focus:** whether every result the paper calls machine-checked is checked, and whether each Lean statement matches the paper's statement (hypotheses, quantifiers, ℝ vs ℕ, division conventions, vacuity, definitions); whether the "not machine-checked" list is complete; the file:line map (App. B, `app_lean.tex`); the Wordle two-pass equivalence and the Wordle ceiling instantiation; whether the round-1 issues are resolved and whether the split introduced new problems.

**Material read:** `papers/p1_theory/*.tex` (all of them, closely: `sec_model`, `sec_theorems`, `sec_formal`, `sec_examples`, `app_proofs`, `app_lean`, the abstract and the intro); `lean/MTI/MTI/{Theory,Extensions,Adaptive,Guessing,Wordle}.lean` read in full; `Axioms.lean`, `lean/REPORT.md`, `lean/check_vectors.sh`, `NUMBERS.md`, `SPLIT_NOTES.md`; round-1 reports R1, R3 and R4 and `RESPONSE.md`.

## Build and audit (re-run by me, 27 Dec 2026)

| step | result |
|---|---|
| `lake build` (toolchain `v4.38.0-rc2`, Mathlib `v4.38.0-rc2`) | **success**, 18,499 jobs; only style-linter warnings |
| `lake env lean MTI/<f>.lean` for each of the five P1 files (fresh elaboration from source, not from `.olean`) | 0 errors in each |
| `lake env lean Axioms.lean` | 67 `#print axioms` lines (17 Theory + 20 Extensions + 5 Adaptive + 9 Guessing + 8 Wordle = **59**, + 8 Circuit), matching the paper's 67 = 59 + 8. All are ⊆ {`propext`, `Classical.choice`, `Quot.sound`}. Output is **byte-identical** to the committed `lean/axioms_output.txt` |
| grep for `sorry`, `admit`, `axiom`, `native_decide`, `unsafe`, `implemented_by`, `opaque`, `extern`, `csimp` | none in `MTI/*.lean` or the root `.lean` files |
| `lean/check_vectors.sh` (compiled `wordle_fb` against `exp/data/fb_vectors.txt`) | `vectors=5459241 mismatches=0` (82 s). `WordleMain` calls the verified `feedback` through `feedbackString` |
| file:line map, `app_lean.tex` Table `tab:leanmap` (≈50 entries: T, E, D, G, W) | **every entry correct** against the current sources |
| Verbatim listings in App. B against the sources | all identical (definitions, `experience_theorem`, `bayesValue*`, `ml_attains`, `chain_rule*`, the DTree block, `coinMix`, `certificate`, `input_output`, `shtarkov_lower`, `wordle_ceiling*`, the kernel) |
| scratch probe file (`lake env lean`, outside the repo, now deleted) | four short theorems that close gaps named below all compile (Appendix of this report) |

---

## 1. Summary

The formal work is sound, and it is much stronger than in round 1. Round 1 found three main problems:
- no bridge from the Wordle kernel to the theory;
- an unconditional private-randomness lemma;
- a Wordle "specification" that did not determine the function.

All three are fixed by real Lean theorems:
- `hist_kernel` and `revelation_hist` identify the adaptive kernel of a deterministic strategy with the history map, and Λ with the number of distinct histories;
- `guessing_ceiling*` and `wordle_ceiling*` instantiate T1 and the chain rule with the verified kernel;
- `solvedWithin_iff` proves the padding convention;
- `coinMix` handles coin-dependent experiments, with dependent outcome types;
- `twoPass_eq_feedback` proves that the imperative two-pass fold equals the closed form, which fixes left-to-right yellows.

New results (decision trees, the sequential theorem, attainable control, input–output, Shtarkov, certificate) are formalized with statements that match the paper, usually under weaker hypotheses. The deviations listed in App. B are correct, including the `[Nonempty O]` counterexample, which I re-derived. I found **no Lean statement that is false to, or weaker than, its paper counterpart in a way the paper hides.** I also found no vacuous statement.

The remaining problems are at the boundary between the paper's text and what is checked:
- **The new abstract (written for the split) again lists unformalized results under "formally verify".** This is a regression of R1-M6 and R3-M4.
- **The certificate lemma, as stated in the paper and in Lean, puts the outside input after the modelled channel.** The paper's own motivating examples (training data, memorized answers) arrive before the in-game experiments and steer them. The repaired statement is a five-line Lean proof; I checked it compiles.
- **Several small items are claimed as checked, or left off the "not machine-checked" list, although they are only paper-level corollaries.** Examples are the abstract form of Prop. `prop:consistent`, the 238-pattern bound, the support-restricted Λ and some log forms. `lean/REPORT.md` contradicts itself on the two-pass equivalence.

## 2. Recommendation: **minor revision**

The Lean development checks what Section 5 says it checks, with faithful statements, a clean axiom audit and a correct line map. The two items marked MAJOR below are must-fix because they concern claims of verification and the scope of a headline lemma. Each is fixed with one sentence in the paper and at most about 30 lines of Lean, and I verified that the Lean code compiles against the current library. Neither affects the correctness of any machine-checked theorem. For the formalization, this is a minor revision.

---

## 3. MAJOR issues

**M1. The abstract again attributes unformalized results to the Lean verification (a regression of R1-M6 and R3-M4, introduced by the split).**
*Location:* `main.tex` l.84 (abstract): "We collect, extend and formally verify (in Lean 4) the results needed …: a variable-length adaptive chain rule, randomized agents, sequences of actions against an open-loop baseline, **general world spaces**, goal-relative attainable control …, a joint input–output limit, the Shtarkov identity …, and a certificate of outside information **with a Fano-type Shannon counterpart**."
- "General world spaces" (Prop. `prop:general-theta`) and the Fano-type bound (Prop. `prop:fano`) are not formalized. `sec_formal.tex` l.6 and App. B l.36 say so.
- The randomized Wordle extension and the statistical certificate are also not formalized, although "randomized agents" in the list could be read to cover them.
- The next sentence, "We state exactly which results are machine-checked", softens the claim but does not undo it.
- The abstract also says "finite or standard Borel world spaces", but Prop. `prop:general-theta` is stated for arbitrary measurable spaces. The two should agree.

*Fix:* split the sentence, for example: "We collect and extend the results needed …, and formally verify in Lean 4 all of them for finite sets except the general-world-space extension, the Fano-type bound and the statistical form of the certificate." Make "standard Borel" and "measurable" agree. Apply the same check to `sec_discussion.tex` l.30 ("We have collected, extended and formally verified the results needed…").

**M2. The certificate lemma (paper and Lean) covers only outside information that arrives after the modelled channel. Its own motivating examples arrive before it and steer the in-game experiments.**
*Location:* `sec_theorems.tex` Lemma `lem:certificate` l.77–83; Lean `certificate` (Extensions.lean:361) uses `success π S (adaptive2 P P') Q`, i.e. the order (o, then o′ ∼ P′(·|θ,o)).
- **What the lemma covers.** The lemma names "training data, memorized answers, side channels" as instances of o′. A memorized answer or training data precedes play. In an interactive task such as Wordle it changes which experiments the agent runs, so the modelled channel is P(o|θ,o′). This is not a fixed channel P, and the hypothesis of the lemma (and of the Lean theorem) is not met.
- **What the correct statement needs.** It needs the opposite composition: s ≤ Λ(P′)·max_{o′}Λ(P(·|·,o′))·s₀, i.e. R(P′) ≥ log(s/s₀) − max_{o′}R(P(·|·,o′)).
- **Why the numbers still stand.** For the uses in the paper the bound on Λ(P(·|·,o′)) is uniform over strategies (243^{t}, or 0 bits at guess 1 in §6.3), so the certified numbers do not change. But the lemma as stated does not cover the use the paper advertises, and the companion paper relies on the certificate.

*Fix:*
- State the lemma in the "outside-first" order, or in both orders, with R(P) replaced by max_{o′}R(P(·|·,o′)).
- Add the Lean version. The theorem `certificate_pre` in the Appendix below is five lines on top of `chain_rule_bound`, and I compiled it against the current library.
- Add one sentence saying that any bound on the modelled channel that is uniform over the agent's strategy (like 243^t) can be used.

---

## 4. MINOR issues

1. **Prop. `prop:consistent` is checked only as an abstract counting lemma.**
   - *Location:* `sec_formal.tex` l.6 lists Prop. `prop:consistent` as machine-checked; App. B l.30 maps it to `consistent_attains` (Guessing.lean:203).
   - *What the Lean proves:* `consistent_attains` takes an arbitrary `e : Θ → H` and `q : H → G` and proves #{θ : q(e θ) = w θ} = #image(e). It does not mention `hist`, `padded`, `solvedWithin` or the probability Λ_{k−1}/M.
   - *What is missing:* the instantiation that gives the paper's statement, "solves within k guesses with probability exactly Λ_{k−1}/M", is not stated anywhere. Neither are the randomized ("coin by coin") clause and the attainment half of Cor. `cor:wordle` for k = 2.
   - *Fix:* add `consistent_attains_solved` (Appendix, (1); about 10 lines, compiles), or say in App. B that `consistent_attains` is the combinatorial core and the instantiation is on paper. List the randomized clause as not machine-checked.

2. **The 238-pattern bound is neither checked nor on the "not machine-checked" list.**
   - *Location:* `sec_theorems.tex` l.109 and `sec_examples.tex` l.11 ("Only 238 of the 243 patterns can occur …, so 238^{k−1}/M is a valid, slightly sharper bound").
   - *Status of the claim:* it is true for every guess, not only answer–answer pairs. Its core is proved in the Appendix, (4) (`no_four_green_one_yellow`, compiles).
   - *Fix:* either add that lemma plus a cardinality step (243 − 5 = 238 realizable patterns) and instantiate `guessing_ceiling_image`, or add the 238 bound to the not-machine-checked list in `sec_formal.tex`.

3. **The "not machine-checked" list is incomplete for paper-level corollaries.** These items are proved only as their multiplicative or component forms, not as stated:
   - the log forms in Cor. `cor:card` (Γ ≤ log min(|O|,|Θ|)), Thm. `thm:chain` (Γ ≤ Σ_t max_h R(P_t) ≤ n log|O|) and Lemma `lem:certificate` (R(P′) ≥ log(s/s₀) − R(P), which follows from the Lean form by taking sup over B);
   - the identity Λ(P) = max_{A,π,S: s₀>0} s*/s₀ in Prop. `prop:tight-any` (only its two halves, `bayesValue_le_revelation_mul` and `ml_attains`, are checked);
   - the minimax identity R(P) = min_q max log(P/q) of Thm. `thm:shtarkov` (only `shtarkov_lower` and `nml_regret`/`nml_sum` are checked).

   Deviation item 1 in App. B mentions only attainable control, Shtarkov and input–output. *Fix:* extend that item to "all logarithmic and min/max-over-goals forms are derived on paper from the Lean multiplicative statements", or add the one-line log corollaries in Lean.

4. **The support-restricted Λ is an unchecked claim.**
   - *Location:* `sec_model.tex` l.45: "taking [the max] over the support of π gives a value that is no larger and for which every result below remains valid".
   - *Status:* neither Lean nor the appendix proves this. All Lean definitions take `colMax` over all of Θ.
   - *Fix:* either add the one-line argument (apply each theorem to the subtype `{θ // π θ ≠ 0}`; success and s₀ do not change), or add the remark to the not-machine-checked list.

5. **The sequential theorem is a pure instance of T1.** `sequential_experience_theorem` (Adaptive.lean:175) is literally `experience_theorem_det` with action set `Fin n → A` and channel `pathProb T`. `act` is arbitrary and is not tied to the experiments at the nodes. This makes the theorem stronger, not weaker, but the modelling step ("each node runs the experiment determined by the action chosen there") is not formalized. `lean/REPORT.md` says so honestly ("its content is the reduction, not a new inequality"); App. B should say the same in one clause.

6. **Labels (a)–(e) are left over from the split.** App. B rows l.31–34 ("Wordle (a), (b)", "rank lemma; (c)", "(d), (e) (generic)") refer to a list (a)–(e) that P1 never defines; it existed in the combined manuscript. *Fix:* replace them with descriptive names ("all-green on self", "green iff equal", "multiset count", "candidate-filtering soundness / indistinguishability (generic)").

7. **`lean/REPORT.md` contradicts itself.** l.≈301 still says "Equivalence to an imperative two-pass implementation is not proved in Lean; it is checked empirically by the differential test below". Forty lines later it documents `twoPass_eq_feedback`. Its NOT-checked list (l.17–20) also differs from the paper's: it omits the synthetic checks and the agents' Λ_t. *Fix:* delete the stale sentence and copy the paper's list.

8. **`control_le_revelation_log` has a redundant hypothesis.** It assumes both `0 < s` and `0 < s₀` (Theory.lean:124), whereas the paper's T1 says, correctly, that s > 0 forces s₀ > 0. The hypothesis `hs₀` could be derived inside the proof from T1. This is optional, but it would make the Lean statement literally the paper's "whenever s > 0".

9. **The randomized Wordle ceiling is now nearly free.** `randomized_experience_theorem` with `Ω r := Fin t → Pat` and `P r := adaptiveKernel (stepK fb (guess r)) t`, combined with `revelation_hist`, gives the randomized ceiling in about 20 lines. This would remove one item from the not-machine-checked list and make the abstract's "no agent" claim fully checked, except for the numeral 150. This is a suggestion, not a requirement.

10. **`[Nonempty O]` versus `0 ≤ B t`.** The documented deviation (n-round and tree chain rules need `[Nonempty O]`) is correct. A cleaner hypothesis that matches the paper ("Λ(P_t) ≤ B_t" with B_t meaningful bounds) is `∀ t, 0 ≤ B t`, under which the product form holds for every O. See `chain_rule_rounds'` in the Appendix, which compiles. Either keep the deviation note or switch.

11. **The `#guard` checks and the compiled differential test are outside the kernel.** The paper says so correctly in `sec_formal.tex` l.10. No action is needed beyond keeping this sentence in the split. I mention it only to confirm that the round-1 R3 minor 5 issue is resolved.

---

## 5. Statement-by-statement fidelity (summary of my check)

| paper result | Lean | match? | notes |
|---|---|---|---|
| Defs: s, s₀, Λ, s* | `success`, `blindValue`, `revelation`(`colMax`), `bayesValue` | exact | max over all Θ as in eq. (revealable); real-valued; nonempty Θ, A as in §3 |
| T1 | `experience_theorem`, `_det`; log: `control_le_revelation_log` | exact, weaker hyps | log in nats (ratio-invariant); see minor 8 |
| T1b | `one_le_revelation`, `revelation_le_card`, `_card_worlds`, `experience_theorem_card`, `revelation_det` | exact | log form on paper (minor 3) |
| Thm attainable | `success_le_bayesValue`, `bayesValue_attained`, `blindValue_le_bayesValue`, `bayesValue_le_revelation_mul` | exact | attainment is ∃ deterministic f, not explicitly argmax (the `choose` is argmax) |
| T2 | `tightness` | exact, ∀k | |
| Prop tight-any | `ml_attains` | first sentence exact | "max over A,π,S" identity on paper (minor 3) |
| T3 (2-stage, n-round, \|O\|^n) | `chain_rule(_bound)`, `chain_rule_rounds`, `revelation_rounds_le_card_pow` | exact + `[Nonempty O]` (documented, counterexample correct) | minor 10 |
| Thm tree | `revelation_tree_le`, `_paths` (`supportCard`), `_pow`, `tree_experience_theorem` | exact | ambient alphabet documented (dev. 6) |
| Lemma random | `revelation_coinMix(_le)`, `revelation_indep_coin`, `randomized_experience_theorem` | exact, coin-dependent alphabets | |
| Lemma certificate (det.) | `certificate` | matches the paper's (o then o′) statement | **scope problem M2** |
| Thm sequential | `sequential_experience_theorem` | exact (more general) | minor 5 |
| Cor Wordle (det.) | `wordle_ceiling`, `wordle_ceiling_two`, `guessing_ceiling(_image,_two)`, `hist_kernel`, `solvedWithin_iff` | exact for deterministic strategies; guesses range over all `Fin 5 → Char` (stronger than 12,972 words); any M distinct answers; padding proved equivalent to "some guess at round ≤ t names the answer" | 150 = n(trace) and the randomized form not checked (listed); 238 not listed (minor 2) |
| T4 | `control_converse(_avg)` | exact; x/0 documented as an artefact | |
| Thm io | `input_output` | multiplicative (×M), documented | |
| T5, T5b | `mixture_*`, `learning_converse(_log)` | exact; positivity hyps documented | |
| Thm Shtarkov | `shtarkov_lower`, `nml_regret`, `nml_sum` | halves exact (q may even be negative) | minimax identity on paper (minor 3) |
| Prop consistent | `consistent_attains` | abstract core only | minor 1 |
| Wordle kernel | `feedback_self`, `feedback_green_iff`, `nongray_count`, `twoPass_eq_feedback` | `twoPass` is the standard two-pass algorithm (pass 1 counts non-green answer letters; pass 2 scans left to right, yellow iff count > 0, then decrements), so the closed form is pinned down | the residual trust is "twoPass = NYT rule", which the paper states plainly |
| Not formalized: Props `mi`, `fano`, `general-theta`, statistical certificate, randomized Wordle, numbers, §8 examples, App. C | — | list accurate | add the items in minors 1–4 |

---

## 6. Status of the round-1 issues relevant to the formalization

| round-1 issue | status | evidence |
|---|---|---|
| R1-M6.1 / R3-M4a: "all theorems proved in Lean" overstated | **Partly resolved.** `sec_formal`, the intro and App. B are exact; the new abstract regresses (M1) | `sec_formal.tex` l.6; `main.tex` l.84 |
| R1-M6.2: Lemma 4 needs the coin-dependent form | **Resolved** | `coinMix`, `revelation_coinMix_le`, `randomized_experience_theorem` |
| R1-M6.3 / R3-M4a: no bridge kernel ↔ theory; Λ of a det. adaptive channel = #histories | **Resolved** | `hist_kernel`, `revelation_hist`, `guessing_ceiling_image`, `wordle_ceiling(_two)`; Guessing.lean imports both |
| R1-M6: formalize Prop. 3 and Prop. 6 | **Prop. 3 resolved** (`ml_attains`); **Prop. 6 partly** (abstract core, minor 1) | |
| R1-M6.4: M ≥ 1 / x/0 presented as a strengthening | **Resolved** | App. B deviation 3; REPORT §T4 |
| R1-M6.5: "strict positivity" wording | **Resolved** | `app_lean.tex` l.52 |
| R1-m14: `one_le_revelation` needs only Σ=1 | **Resolved** | `app_lean.tex` l.52 |
| R1-M3: formal certificate lemma | **Resolved in form; scope problem** (M2) | `certificate` |
| R1-M5.1: trajectory/open-loop theorem | **Resolved** (minor 5 on presentation) | `sequential_experience_theorem` |
| R1-M5.3 / R3-M2: general Θ | **Resolved on paper**, correctly listed as not machine-checked | Prop. `prop:general-theta` |
| R1-M8: joint input–output theorem | **Resolved** | `input_output` |
| R3-M1b: variable-length / variable-alphabet chain rule | **Resolved** | `revelation_tree_le`, `_paths`, `_pow` |
| R3-M4b: specification does not determine left-to-right yellows | **Resolved** | `twoPass_eq_feedback` |
| R3-M4c: generic facts labelled as Wordle facts | **Resolved** in Lean and App. B ("generic"); labels (a)–(e) dangling (minor 6) | Wordle.lean:312 |
| R3 minor 1: circuit theorems not audited | **Resolved** (67 audited; P1 counts 59) | `Axioms.lean` |
| R3 minor 3: `leakage` naming | **Resolved** (no occurrence left in the Lean sources) | |
| R3 minor 4: stale REPORT / README | **Partly resolved** (one stale sentence, minor 7) | REPORT l.≈301 |
| R3 minor 5: `#guard` outside the kernel | **Resolved** | Wordle.lean:372; `sec_formal.tex` l.10 |
| R3 minor 6: unconditional cardinality corollary | **Resolved** | App. B deviation 2 |
| R3 minor 7: s > 0 ⇒ s₀ > 0 | **Resolved** in the paper (Lean still assumes both; minor 8) | `sec_theorems.tex` l.13 |
| R3 minor 15: NUMBERS.md line-map provenance | **Resolved**; I re-verified every T/E/D/G/W entry | `NUMBERS.md` l.14 |

---

## 7. Strengths

- **A clean audit that reproduces.** The build succeeds, every file elaborates from source, the 67-theorem axiom report is byte-identical to the committed one, nothing forbidden appears, and the differential test passes on 5,459,241 vectors.
- **Exact bookkeeping.** All ≈50 file:line entries and all Verbatim listings in App. B match the sources. The deviations list is honest and correct, including the `[Nonempty O]` counterexample and the x/0 artefact.
- **Statements under minimal hypotheses.** T1 needs neither normalization nor S ≤ 1. `success_le_bayesValue` needs no sign conditions. `shtarkov_lower` allows negative q. Coin-dependent channels have dependent outcome types.
- **The Wordle work is now real formal mathematics.** `hist_kernel` and `solvedWithin_iff` formalize exactly the step that round 1 found missing: deterministic adaptive play, the padding convention, and Λ as the number of histories. `twoPass_eq_feedback` is a non-trivial invariant proof that removes the one degree of freedom (yellow allocation) that testing alone left open.
- **Careful separation of what is not proved.** `sec_formal.tex` gives a precise list of checked and unchecked results, and it correctly places the compiled executable and `#guard` outside the trusted base.

---

## Appendix: probe theorems (compiled with `lake env lean` against the current `MTI` library; scratch file deleted afterwards)

```lean
import MTI
open Finset MTI MTI.Wordle

-- (1) Prop. consistent end-to-end (minor 1)
open Classical in
theorem consistent_attains_solved {Θ G Pat : Type*} [Fintype Θ] [Nonempty Θ] [Fintype Pat]
    [DecidableEq Pat] (fb : G → Θ → Pat) (guess : (t : ℕ) → (Fin t → Pat) → G)
    (w : Θ → G) (allGreen : Pat) (hG : ∀ g θ, fb g θ = allGreen ↔ g = w θ)
    (hw : Function.Injective w) (t : ℕ)
    (hq : ∀ θ, ∃ θ', hist fb guess t θ' = hist fb guess t θ ∧
      padded guess allGreen t (hist fb guess t θ) = w θ') :
    (univ.filter fun θ => solvedWithin fb guess w t θ).card =
      (univ.image (hist fb guess t)).card := by
  have h := consistent_attains (w := w) (e := hist fb guess t)
    (q := padded guess allGreen t) hw hq
  rw [← h]; congr 1; ext θ; simp [solvedWithin_iff fb guess w allGreen hG]

-- (2) certificate with the outside input FIRST (M2)
theorem certificate_pre {Θ A O O' : Type*} [Fintype Θ] [Fintype A] [Fintype O] [Fintype O']
    [Nonempty Θ] [Nonempty A] (π : Θ → ℝ) (S : Θ → A → ℝ) (P' : Θ → O' → ℝ)
    (P : Θ → O' → O → ℝ) (Q : O' × O → A → ℝ) (hπ : ∀ θ, 0 ≤ π θ) (hS : ∀ θ a, 0 ≤ S θ a)
    (hP' : ∀ θ o', 0 ≤ P' θ o') (hP : ∀ θ o' o, 0 ≤ P θ o' o)
    (hQ : ∀ x a, 0 ≤ Q x a) (hQ1 : ∀ x, ∑ a, Q x a = 1) (Bm B : ℝ) (hBm : 0 ≤ Bm)
    (hPB : ∀ o', revelation (fun θ o => P θ o' o) ≤ Bm)
    (h : B * Bm * blindValue π S < success π S (adaptive2 P' P) Q) :
    B < revelation P' := by
  by_contra hc; push Not at hc
  have h1 := experience_theorem π S (adaptive2 P' P) Q hπ hS
    (fun θ x => mul_nonneg (hP' θ x.1) (hP θ x.1 x.2)) hQ hQ1
  have h2 := chain_rule_bound P' P hP' hP Bm hPB
  have h3 : revelation P' * Bm ≤ B * Bm := mul_le_mul_of_nonneg_right hc hBm
  have h4 := mul_le_mul_of_nonneg_right (h2.trans h3) (blindValue_nonneg hπ hS)
  linarith

-- (3) n-round chain rule with `0 ≤ B t` instead of `[Nonempty O]` (minor 10)
theorem chain_rule_rounds' {Θ O : Type*} [Fintype Θ] [Nonempty Θ] [Fintype O]
    (step : (t : ℕ) → Θ → (Fin t → O) → O → ℝ) (hs : ∀ t θ h o, 0 ≤ step t θ h o)
    (B : ℕ → ℝ) (hB0 : ∀ t, 0 ≤ B t)
    (hB : ∀ t (h : Fin t → O), revelation (fun θ o => step t θ h o) ≤ B t) :
    ∀ n, revelation (adaptiveKernel step n) ≤ ∏ t ∈ range n, B t
  | 0 => by simp [revelation, colMax, adaptiveKernel]
  | n + 1 => by
      rw [revelation_adaptiveKernel_succ, prod_range_succ]
      calc revelation (adaptive2 (adaptiveKernel step n) (step n))
          ≤ revelation (adaptiveKernel step n) * B n :=
            chain_rule_bound _ _ (adaptiveKernel_nonneg step hs n) (hs n) _ (hB n)
        _ ≤ (∏ t ∈ range n, B t) * B n :=
            mul_le_mul_of_nonneg_right (chain_rule_rounds' step hs B hB0 hB n) (hB0 n)

-- (4) core of the 238-pattern remark: 4 greens + 1 yellow never occurs, for ANY guess (minor 2)
theorem no_four_green_one_yellow {n : ℕ} (g a : Word n) (i : Fin n)
    (hi : feedback g a i = .yellow) (hj : ∀ j, j ≠ i → feedback g a j = .green) : False := by
  have hne : g i ≠ a i := fun h => by
    have := (feedback_green_iff g a i).mpr h; rw [this] at hi; cases hi
  have hlt : rank g a i < avail g a (g i) := by
    unfold feedback at hi; rw [if_neg hne] at hi; split_ifs at hi with h; exact h
  obtain ⟨j, hj'⟩ := card_pos.mp (lt_of_le_of_lt (Nat.zero_le _) hlt)
  simp only [mem_filter, mem_univ, true_and] at hj'
  by_cases hji : j = i
  · subst hji; exact hne hj'.1.symm
  · exact hj'.2 ((feedback_green_iff g a j).mp (hj j hji))
```
