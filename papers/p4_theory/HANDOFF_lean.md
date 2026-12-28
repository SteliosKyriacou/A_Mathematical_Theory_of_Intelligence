# HANDOFF: P4 Lean theorems (`lean/MTI/MTI/Coding.lean`, namespace `MTI.Coding`)

For the agent maintaining `lean/MTI/Axioms.lean` (not edited by the P4 agent). All theorems build
with `lake build`, no `sorry`, no `native_decide`; `#print axioms` gives only
`[propext, Classical.choice, Quot.sound]`.

| paper result (THEORY_P4.md) | Lean name | statement (informal) |
|---|---|---|
| Thm 1(a), simulation | `MTI.Coding.MStrat.sim_dist`, `MTI.Coding.MStrat.sim_cost`, `MTI.Coding.MStrat.sim_WF` | the single-component strategy that simulates the other components privately reproduces component j's distortion and real-experiment count exactly |
| product prior resampling | `MTI.Coding.sum_resample`, `MTI.Coding.prodW_update` | Σ_θ w(θ) Σ_t π(t) F(θ[j↦t]) = Σ_θ w(θ) F(θ) |
| Thm 1(a), exact-n converse (Lagrangian form) | `MTI.Coding.lagrangian_converse` | for every n, local strategy σ, λ: n·W ≤ E Σ_j (d_j + λ N_j) whenever W ≤ every single-component Lagrangian value |
| Thm 1(a), convexity step | `MTI.Coding.converse_convexity` | D\* convex antitone, Σ k_j ≤ nk, d_j ≥ D\*(k_j) ⇒ avg d ≥ D\*(k) |
| Prop 3.3 erasure converse | `MTI.Coding.erasure_converse` | (M−1) − (M−1)/M·(1−ε)·Σ_θ E_θN ≤ Σ_θ E_θ d for every finite strategy with private coins |
| Prop 3.3 ARQ | `MTI.Coding.erasure_repeat_cost`, `MTI.Coding.erasure_repeat_dist`, `MTI.Coding.erasure_repeat_tight` | repeat-until-revealed (cap L): (1−ε)E N = 1−ε^L, E d = ε^L·ham, and it meets the converse with equality |
| noiseless cell | `MTI.Coding.noiseless_cell_lagrangian` | fair bit + noiseless shot: E d + ½E N ≥ ½ |
| Thm 1(d) | `MTI.Coding.expected_budget_counterexample` | coin-flip "shoot all / shoot none": E N = n/2, P(all correct) ≥ ½; every mixture with E N ≤ n/2 has E Σ d ≥ n/4 |
| Thm 3 | `MTI.Coding.price_split`, `MTI.Coding.zero_price_iff` | kC − R = drift + garble + mismatch; zero iff all three vanish (algebra) |
| Prop 3.2 | `MTI.Coding.grv_garbling_strict` | log 2 − h((1−k)/2 + kp) < k(log 2 − h(p)), 0<k<1, p ≠ ½ |
| Prop 3.2'' | `MTI.Coding.qary_grv_garbling_strict`, `MTI.Coding.qaryEntropy_max` | strict garbling for q-ary entropy; H_M(1−1/M) = log M |
| Prop 5(i) | `MTI.Coding.bsc_risk_step`, `MTI.Coding.bsc_risk_chord`, `MTI.Coding.bsc_weight_bound`, `MTI.Coding.bsc_potential`, `MTI.Coding.bsc_chord_lower_bound` | uniform bit + BSC(p): E d + (½−p)E N ≥ ½ for every finite adaptive strategy, so D\*(k) = ½ − (½−p)k on [0,1] |

Definitions: `Strat` (single-component trees: stop / probe / private coin), `Strat.cost`,
`Strat.dist`, `Strat.WF`, `MStrat` (n-component local trees), `MStrat.mval`, `MStrat.mcount`,
`MStrat.sim`, `prodW`, `lagr`, `eras`, `ham`, `rep`, `shootAll`, `fill`, `bsc`, `wt`, `Fab`.
