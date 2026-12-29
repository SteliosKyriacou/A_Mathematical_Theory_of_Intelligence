# P4 "price of computation" — handoff

Date: 28 Dec 2026. Scope: theory, numerics, Lean core. No paper LaTeX yet.

## Files

* `THEORY.md` — model, theorems with proofs or marked gaps, numerics, prior-art map, novelty,
  status table (§12), Lean map (§11).
* `PLAN.md` — paper structure; experiments mapped to the sibling referee
  `exp/eng/airfoil_sim/` (not committed by this agent; owned by the sibling).
* `scripts/*.py` → `results/*.json`; each script prints PASS (all seven do). Run from
  `scripts/` with `/home/stelios/repos/mti/.venv/bin/python`. Runtimes: < 1 min each
  (`battleship_compute.py` ≈ 40 s, `diagnostic_power.py` ≈ 15 s).
* `lean/MTI/MTI/Compute.lean` (namespace `MTI.Compute`), imported from `lean/MTI/MTI.lean`;
  12 theorems added to `lean/MTI/Axioms.lean`; `lean/axioms_output.txt` regenerated (144
  lines); `lean/REPORT.md` (status line, Compute paragraph, NOT-checked list, embedded output,
  table) and `lean/MTI/README.md` updated. `lake build` passes (flock'd); no sorry /
  native_decide.

## Lean theorem names (for Axioms / app_lean tables)

`det_experience` (44), `lsum_succ` (83), `LdimLe.mono` (139), `LdimLe.succ` (146),
`card_image_run_le` (173), `sim_priced_control` (305), `needle_ldim` (316),
`needle_control` (330), `chain_value_later` (357), `chain_value_earlier` (388),
`chain_bayes_later` (418), `control_decomposition` (435). Defs: `lsum`, `MTree`, `MTree.nexp`,
`MTree.nsim`, `MTree.run`, `LdimLe`, `seq2`. (Line numbers at commit time; re-point by name.)
P1 counts (sec_formal.tex, app_lean.tex, NUMBERS.md) were NOT updated: P1 does not describe
Compute.lean; if P4 material is folded into P1, add the rows there.

## Key results (see THEORY §0)

1. Thm 1: Γ ≤ R_exp + R_sim(k), R_sim(k) = log N_F(k) ≤ log Σ_{i≤d} C(k,i)(m−1)^i.
2. Thm 2: Γ\*(m,k) ≤ min{Γ\*_sim(k) + R_exp(m), Γ\*_exp(m) + R_sim(k)}; Cor 2.1 irreducible
   experiments.
3. Cor 1.5: Lipschitz optimisation, Γ ≤ log(k+1) for k exact calls (Lean finite core).
4. Prop 3.1: Γ\*_T axioms, hard-wiring chain rule, failure of Blackwell monotonicity.
5. Thm 4.2: Raz in control units; prediction control → 0 (Fourier-sampling Lemma 4.3).
6. §5 diagnostic with power study; Battleship posterior-sample table.

## Things to fix elsewhere (not done; outside this agent's paths)

* `papers/p4_theory/PLAN.md` §8 says the memory-bounded agent's control is "about 0" while
  experience allows m bits. Correct statement (THEORY §4.1): for identification the loss is a
  constant fraction, Γ ≤ (1−α)n + O(1) with Raz's unspecified α; "≈ 0" holds for the one-bit
  prediction goal (Thm 4.2(b)).
* P1's "Pricing computation" section could cite Thm 1 / Cor 1.5 for "oracle calls" and
  Thm 4.2 for "memory" in its closing paragraph.

## Open items (THEORY §10)

G1 noisy calls in Thm 2(ii); G2 R_sim for continuous classes; G3 Prop 4.4 is a sketch; G4 no
uniform-model chain rule; G5 P1's open problem (natural goal classes) untouched; G6 diagnostic
needs exact or MC-quantified s\*_k; G7 exchange-rate conjecture. Literature still to read in
full: the composition chapters of Alvim et al. 2020 (is Thm 2's non-adaptive case stated
there?), Novak 1988 §1 for the exact form of the Lipschitz optimisation bound.
