# Paper T, round 2: combined referee report (theory + Lean + editor)

**What I reviewed.** `V3/paper_T/` at `bd3c955`: main.pdf (51 pp), main_anon.pdf (50 pp), supplement(_anon).pdf (32 pp), all `sec_*/supp_*` sources, `NUMBERS.md`, `VENUE_NOTES.md`; `V3/theory/THEOREMS.md` and its scripts; `V3/NOTATION.md`; `lean/MTI`. I checked them against the round-1 reports and `RESPONSE.md`.

**How I checked.** Everything was re-run in a fresh scratch clone (since deleted).
- Lean: full rebuild and axiom audit.
- The five theory scripts, the engineering example, `make_tables.py` and `lean_coverage.py`.
- An independent script of my own (described below).

## Recommendation: **minor revision**

Every round-1 item is fixed in substance. The new material is correct as stated:
- knowledge conversion;
- chained prices of computation with C_dec;
- the fixed-set luck clause;
- the S2 α-control proof;
- the Birkhoff–Hopf contraction.

The Lean build is clean and the axiom audit is identical to the committed output. Section 13 is honest and does not undercut the (fixed) title.

Three items still need work before submission, none of them architectural:
1. The knowledge-conversion theorem is stated only as an average over training draws, while an evaluated agent has one training set.
2. One table (coverage) does not reproduce from the committed script, and one claim drawn from it is unsupported.
3. The definition of s presupposes closedness, which contradicts the open-agent discussion.

The rest are minor.

---

## MAJOR

**M1. Knowledge conversion has no single-training-run form, and its identification clause assumes many training runs.**
- **Where:** Thm 5.2 (`sec_knowledge.tex` §5.2); Thm 11.1(c) (`sec_measure.tex`); Intro ¶"What you know".
- **The issue.** Every term of Thm 5.2 is an expectation over z ~ P_Z: E_μ s_ρ, s*_Z and s_{q,Z} all sum over z. A deployed agent is one trained model, i.e. one realization z. Thm 11.1(c) says κ̄ "is identified by O0 over generators". Taken literally, that needs many independently trained agents. The paper never says so, and never says what holds for a single z.
- **What holds for one z (my check).** Write s*(z) = max_a E_{π_z}S, and similarly for the other successes.
  - The identity still holds.
  - L_know(z) = log(s*(z)/s_ρ(z)) ≥ 0 for closed agents.
  - L_int(z) ≤ d_H(π_z, ρ_z).
  - L_dec(z) ≥ −d_H(π_z, ρ_z).
- **What fails for one z.** The ceiling 0 ≤ K*(z) ≤ R(P_Z) fails. On 3,000 random meta-worlds I found per-z K*(z) − R(P_Z) up to **+0.90 bits** and K*(z) down to **−1.23 bits**. This is the analogue of Thm 5.1(f), which the paper states for generators but not here.
- **Fix.** Add the conditional (per-z) form: identity, L_know(z) ≥ 0, and the per-z Hilbert bounds. State that K*_Z ≤ R(P_Z) is a statement about the training process, not about one trained agent. In Thm 11.1(c) and §16, say that κ̄, K*_Z and κ^av need either (i) independent training runs, or (ii) a model of π_z for the agent's actual data.

**M2. The committed measurement output is stale, Table `tab:coverage` does not reproduce, and one recommendation drawn from it is unsupported.**
- **Where:** `V3/theory/scripts/out/measurement.json`, `tab_coverage.tex`, `sec_measure.tex` §11.4.
- **What happened.** Re-running `measurement.py` (seeded, `default_rng(12)`) at HEAD changes `measurement.json`: its tie-convention note is the pre-revision text. The cause is that the new `fixed_set_luck` test shifted the RNG stream. `make_tables.py` then changes 46 of the table's 61 numeric entries. Examples:
  - trusting + noise, n_s = 50: Γ delta 0.92 → 0.97;
  - L_int BCa at n_s = 100: 0.95 → 0.96 (trusting) and 0.93 → 0.96 (conservative).
- **The unsupported claim.** The text says "all methods under-cover at n_s ≤ 100" for near-zero L_int. It is false in both versions for BCa at n_s = 100 (old 0.95, new 0.96). With 300 replications the Monte-Carlo SE is about 0.013, so the n_s ≥ 400 rule sits inside simulation noise.
- **Fix.**
  - Regenerate `measurement.json` and the table from HEAD and commit them.
  - Raise the replications (≥ 1,000) or report MC standard errors.
  - Rephrase: delta and percentile under-cover at n_s ≤ 100; BCa is near nominal from n_s ≈ 100.
  - Add a check to `build.sh` that fails when the committed outputs differ from a re-run.

**M3. s (and s_ρ) are defined through the posterior value v_h, which already assumes closedness; the open-agent statements contradict that definition.**
- **Where:** Def. 2.5 (`sec_system.tex`: "s = Σ_h m(h) Σ_a Q(a|h) v_h(a): the agent's success"); §3 "Open agents"; Thm 7.1(i).
- **The issue.** For an open agent, E[S(θ,a)] ≠ Σ_h m(h) Σ_a Q(a|h) v_h(a). With the definition as written:
  - s ≤ s*_τ holds for every agent, by construction;
  - the contamination example (0.299 > s₀ = 0.292, κ > κ*) cannot occur.
- **Fix.**
  - Define s = E[S(θ,a)] under the joint law of (θ, h, coins, outside input), as in eq. (1), and s_ρ likewise. State that s = Σ m Q v exactly for closed agents; Thm 3.2's proof already uses this step.
  - Thm 7.1(i) states "L_dec ≥ −max_h d_H" without closedness. Add "for closed agents", as Prop. 3.3(iii) and Thm 5.2(c) do.

---

## MINOR

1. **Innate example names the wrong action** (Thm 5.1(b) statement and proof, `sec_knowledge.tex` l.18, l.27). With gains (0.9, 1, 0.8) on the diagonal, the uniform values are (0.3, 1/3, 0.267). The unique ignorant action is **action 2**, not action 1. Its π-success 0.1 and κ = log(0.81/0.1) = 3.02 are correct, so only the label is wrong. Fix: "action 2" in both places.
2. **"Implements the wrong design 20% of the time"** (`sec_decomp.tex` l.93, `sec_examples.tex` l.26, `sec_knowledge.tex` l.65). The script (`noisy_policy`) plays a *uniformly random design* with probability 0.2, the correct one included. If the 20% is spread over the *other* designs, the numbers change: I get L_dec^Z = 0.187 and κ̄ = −0.105, against the paper's 0.185 and −0.103. Fix: "plays a uniformly random design with probability 0.2".
3. **Thm 5.2(e), "averaged over z".** L^Z_int is log(s₀ / Σ_z P(z) s_q⁰(ρ_z)), a log of averaged successes, not the average of per-z L_int⁰. Instance: 0.701 vs 0.845 bits. Fix: "the zero-budget losses of the mixed agent (successes averaged over z)".
4. **Thm 9.3: argmax selection and part (e).**
   - Δ_int and Δ_dec are defined from "a best" τ_a and b_i; with ties, their values depend on the choice. Fix: say "for any choice", or fix a selection rule.
   - Part (e) ("making the representation cheaper moves price from interpretation to decision") is supported only by an example. It is also not a conservation law: a cheaper representation lowers Δ_int, but Δ_dec need not rise by the same amount. Fix: demote to a remark, or state it precisely (Δ_int is nonincreasing under enlarging the representation class at equal cost).
5. **§13, two statements about Shannon are inaccurate.**
   - (a) "Shannon's capacity is … an explicit formula for every channel; nothing here has that form." Capacity is a single-letter convex program with closed forms only for special (e.g. symmetric) channels. R = log Σ_o max_θ P(o|θ) *is* an explicit single-letter formula. As written, the section misstates Shannon and undersells the theory. Suggested wording: "R has a closed form; V(Λ) and D*(k) are single-letter programs comparable to capacity; what is missing is closed forms for fixed goals."
   - (b) "with an encoder feedback changes nothing". Fix: "feedback does not increase the capacity of a memoryless channel"; feedback does improve error exponents and simplifies schemes.
6. **`\repohash` = 5ff418b predates the revised `lean_coverage.py` and `make_tables.py`.** `git diff 5ff418b HEAD` shows 76+/54− lines in those two files. The paper names both, so RESPONSE's "scripts, Lean and outputs unchanged since" is inaccurate. Point the hash at the submitted commit (or a tag).
7. **Self-containment and anonymity residue.**
   - `NUMBERS.md` still traces numbers through `papers/p1_theory/NUMBERS.md` and `papers/p4_compute/...` ("P1N/P4N" rows), but the anonymous PDF says "every number is traced in NUMBERS.md". The round-1 R2-M6 self-containment part is therefore still open for the archive.
   - The anonymous text says "172 for this paper and its predecessors", "from earlier work" and "scripts reused from earlier stages of this development (reused/p1/, reused/p4/)". This signals uncited prior work by the same authors. Cite it in the third person, or use neutral wording.
   - The "anonymized archive supplied as supplementary material" (with `scripts/`, `reused/p1/`, …) does not exist yet. Build it with a script before submission (`VENUE_NOTES.md` notes this).
8. **RESPONSE claims the Lean build is "warning-free for MTI files".** The rebuild prints 110 linter warnings. Decomp and Interp have only a "Copyright too short" header lint; Coding (36), Guessing (19), Budget (11), Extensions (11) and others carry older warnings. This does not affect the paper, which makes no such claim, but correct the response.
9. **Lean scope of knowledge conversion** (no action needed beyond one word). `Decomp.knowledge_conversion` covers the uncontaminated form. The ignorant reference `s_null` is an arbitrary positive real, so κ*_μ ≥ 0 is not checked. Table S1 says "(a), (b), multiplicative (c); (d)–(f) paper", which is accurate. Adding "uncontaminated" would make it exact.

---

## Verified

**Round-1 items (R1 theory)**
- **M1.** Pipeline (chained) prices for (b)/(d) and agent-relative prices for (c); the proof, `anatomy_compute.py` and `pipeline_price_le` are aligned.
  - Re-run: 9/9 PASS; 218 negative C_dec cells, most negative −0.4155 = −Δ_int; 15,171 of 30,000 strict; fixed-algorithm non-monotone in 11.3% of instances.
  - I checked the algebra: identity; C_dec ≤ 0 (the face-value map is belief-measurable); C_dec ≥ −Δ_int (every pipeline is at most s*(τ_a)); residuals ≥ 0; (d).
  - (d) is stated as checked in the one-shot setting only.
- **M2.** Δ_dec is now relative to the unbounded belief-measurable class, so it is ≥ 0 and vanishes at T_max. The signed term is renamed C_dec and explicitly called not a price. The representation dependence is stated, and the inversion example is reworded (implicit ⇒ Δ_dec; explicit ⇒ Δ_int).
- **M3.** Thm 11.3(a) now restricts the fixed-set clause to Y − χΥ and states E[Z − χΥ | θ] = E[Z | θ].
  - The martingale proof is correct: new questions are independent of the past given θ, with at most K terms.
  - `fixed_set_luck` re-run: Y − χ̂Υ = 0.4002 vs set success 0.4017 (z = −0.68; χ̂ cross-fitted on independent sessions); Z and Z − χ̂Υ = 0.494 (z ≈ 110).
  - The pitfall paragraph is fixed.
- **Minors 1–16:**
  - necessity examples (a > 0, a ≠ 1) and the Aczél–Daróczy citation;
  - randomized tie convention in Def. 2.3; the innate example is tie-free (its label is wrong, see Minor 1); κ = 0.485 / −0.737 with s_∅ = 0.5 re-derived;
  - κ̄ wording and π_μ; RB scores and contamination;
  - Birkhoff–Hopf attribution; Atar–Zeitouni / Le Gland–Oudjane;
  - novelty toned down; rational inattention cited (Sims, Matějka–McKay, Caplin–Dean);
  - S4 defines P_c; S7 states (G1)–(G3); the S7 NUMBERS pointer is fixed;
  - mini-Battleship ∞ with a footnote on the 1e−9 smoothing; the §10 "above the curve" wording;
  - 3.82 called vacuous; needle corrected (s/s₀ − 1, and sN_cell − 1 for the uniform bump prior);
  - abstract reads "linear program, concave in the budget", 202 words; c₁, c₂; s_q⁰ tie convention.

**Round-1 items (R2 Lean/editor)**
- **M1.** The S2 α-control proof is written out and I checked it line by line:
  - Z ~ Bern(S(θ,a)) is a kernel on (θ,o); r_q ≤ s₀; data processing for D_α;
  - dropping the second term (α > 1) gives α/(α−1)·log s − log s₀ ≤ I_α;
  - the α = ∞ case reduces to Thm 3.1;
  - the s = 1, α ∈ (0,1) case holds (0^α = 0; the singular case is infinite on both sides);
  - the attribution (EGI Cor. 1, 1/γ = (α−1)/α) matches.
- **M2.** Def. 2.4 (closed agent) is invoked in Thm 3.2, Thm 3.4, Prop. 3.3(iii), Thm 3.5, Thm 5.2 (hypothesis), Thm 11.1(a), Thm 11.2, Thm 11.3, Prop. 5.3 (realized outcomes) and §16. See M3 for the definition of s.
- **M3.** §15 now separates substantive theorems, identities whose content is in their hypotheses, and instances. S1 lists all deviations: fixed Battleship schedule; deterministic experiments and binary calls; deterministic agents and channels; abstract telescoping; first inequality for `goal_bound`; arbitrary action in `zero_budget_reduction`. `regret_bregman` now encodes `bayesG`, the Bregman identity, the subgradient and nonnegativity; it is no longer vacuous.
- **M4.** Thm 5.2 is present and correct as an average statement. I checked it by hand:
  - (a) telescopes;
  - (b) K*_Z ∈ [0, R(P_Z)] by Thms 3.3/3.1 on the meta-world; s_{q,Z} ≤ s*_Z termwise; E s_ρ ≤ s*_Z for closed agents;
  - (c) the per-z Hilbert bound gives L^Z_int ≤ log Σ w_z 2^{d_z} ≤ max d_z, and L^Z_dec ≥ −L^Z_int ≥ −max d_z;
  - (d) the max–sum exchange;
  - (e) W = P(z) π_μ;
  - (f) the meta-world on (φ,θ).
  - κ_q and κ = κ_q − L_dec⁰ are added (Thm 3.4).
- **M5.** §13 is written. The title is kept (author decision). The section is honest: "achieved / partly / not achieved" for each property, and it ends by stating what the title does and does not claim. It does not undercut the title. See Minor 5 for two factual corrections.
- **M6.** No repository paths, names, hashes or URLs (beyond third-party ones) in main_anon or supplement_anon text. pdfinfo shows no Title or Author; a raw and zlib-decompressed stream scan for names, home paths, `mti-v3`, `paper_T` and `A_Mathematical` found 0 hits. The AI statement is neutral. Residue: see Minor 7.
- **M7.** Notation spot-checked: no κ′, κ_ex, ρ_YM, βM luck or kernel-K leftovers; λ_α replaces a = 1 − 1/α.
- **M8.** The decomposition is on p. 6 (Thm 3.2), Def. 2.5 on p. 5, and the abstract has 202 words. The Rényi family, rates extras and crypto material are in the supplement.
- **Minors:** `revelation_le_card_worlds` and the Table S1 wording; README and REPORT (180 theorems, Decomp described); Zarrabian at CSF 2025 (pp. 585–600); the tab_coverage quote; Figure 1 contamination arrow and labels.

**New material, independent re-computation** (my own script, written from the paper's text; it computes the meta-world at the φ level rather than through W)
- Knowledge conversion on 6,000 random meta-worlds (half contaminated, sparse gains, arbitrary priors and policies):
  - identity error 7.8e−16;
  - K*_Z ≥ −8e−16 and K*_Z − R ≤ 6e−16;
  - L^Z_int ≥ 0 and L_know ≥ 0;
  - L^Z_int ≤ the weighted bound; weighted bound ≤ max d_H; L^Z_dec ≥ −max d_H;
  - (d) holds without contamination and fails in 607 of 3,000 contaminated instances (the paper says "(d) can fail").
- The engineering example rebuilt from its description reproduces: s*_Z = 0.7675, s₀(π_μ) = 0.75, κ*_μ = 0.0489, K*_Z = 0.0333, κ^av = 0.0822, unavailable 0.0140; ignores-data L^Z_int = 0.0333 (max d_H 0.7885); trusts-data L = 0 (d_H 0.2115).
- Birkhoff–Hopf, d_S ≤ tanh(ln2·Δ/4)·d_H with Δ = max over row pairs (Birkhoff's formula): 20,000 random positive goals, max excess −8e−8. ℓ_int ≤ d_S holds as well.
- α-control: 20,000 [0,1]-gain instances (α ∈ {1.2, …, 10}), max excess −0.057; the s = 1, α < 1 case, max excess −2e−5.
- Authors' scripts re-run, all PASS: `knowledge_conversion.py` 3/3, `anatomy_compute.py` 9/9, `measurement.py` 8/8 (but see M2), `core_checks.py` 18/18, `dual_role.py` 6/6, `engineering_example.py` (output identical to the committed JSON).

**Lean**
- `lake build` in a fresh clone with symlinked packages, under flock and nice: **Build completed successfully (18513 jobs)**, exit 0.
- grep for `sorry`, `admit`, `native_decide`, `axiom`, `opaque`, `unsafe`, `@[extern]`, `implemented_by`, `ofReduceBool`: none. The only hit is the docstring at `Alpha.lean:32`.
- `lake env lean Axioms.lean` diffed against `lean/axioms_output.txt`: **identical** (180 lines). 177 results use the 3 standard axioms; 3 Circuit lemmas use a subset.
- `lean_coverage.py` regenerates `tab_lean.tex` and `coverage_counts.tex` unchanged: 59 entries, 42 with a Lean part, no unknown names.
- New or changed rows checked against their statements:
  - `Decomp.knowledge_conversion`: inequalities derived from `success_le_bayesValue`, `blindValue_le_bayesValue` and `bayesValue_le_revelation_mul`, not assumed.
  - `knowledge_conversion_hilbert`: through `interp_bound_avg` and `agent_gain_avg`.
  - `pipeline_price_le`: orderings as hypotheses, as the table says.
  - `regret_bregman`: as described above.
- No undefined citations or references in the four logs.

**Housekeeping.** Scratch clone and scripts in `~/.hermes/cache/scratch/r2T` deleted after the review. No referee ports were contacted.
