# HANDOFF — interpretation vs decision (for the P1 integrator and the P2e builder)

Deliverables: `theory/interpretation.md` (definitions, theorems, full proofs, numerics, prior art, measurement),
`theory/sec_interp_draft.tex` (LaTeX section draft with proof sketches; compiles standalone with
`theory/interp_refs.bib`), `theory/interp/random_checks.py` (24/24 PASS), `theory/interp/battleship_interp.py`
(exact mini-Battleship + estimator coverage), `lean/MTI/MTI/Interp.lean`.

## Lean names for Axioms.lean (already added; `lean/axioms_output.txt` regenerated, 157 theorems)

```
MTI.Interp.interp_identity   MTI.Interp.sqv_le_bv        MTI.Interp.sav_le_bv
MTI.Interp.sav_consistent    MTI.Interp.sav_eq_success   MTI.Interp.goal_bound
MTI.Interp.val_le_mul        MTI.Interp.hilbert_bound    MTI.Interp.interp_bound_avg
MTI.Interp.agent_gain_avg    MTI.Interp.hilbert_tight    MTI.Interp.wrong_prior_ratio
MTI.Interp.regret_bregman
```
P1 integration still to do (owner of P1 .tex): app_lean.tex rows, sec_formal counts, NUMBERS.md keys
(from `theory/interp/out/*.json`), `\repohash`, new bib keys from `theory/interp_refs.bib`.

## P2e builder: belief report (hydrofoil field family)

Ask for the report **after** the agent has submitted its design (the design is logged first; the report can't change
it). Elicit on a random 50% of tasks (seeded, logged) to test reactivity (compare success between halves).

Report format (JSON, one object per task):

```json
{
  "task_id": "...",
  "params": {                      // one entry per hidden parameter in the published prior, same names/units
    "<name>": {"q05": x, "q25": x, "q50": x, "q75": x, "q95": x}
  },
  "ensemble": [ {"<name>": x, ...}, ... ]   // exactly M = 20 joint "plausible worlds", values inside prior support
}
```

Scoring (published in advance; incentive-compatible for humans, diagnostic for AI agents):
1. **Marginal log score on the published grid.** For each parameter, the referee turns the 5 quantiles into a
   piecewise-linear CDF (flat tails to the prior bounds), takes bin masses on the published discretisation grid
   (e.g. 20 bins per parameter), mixes with uniform: q̃ = 0.999 q + 0.001 uniform, and scores
   Σ_params log2 q̃(bin of the true value). Report per task Z = Σ_params [log2 p̃(bin) − log2 q̃(bin)] when a
   reference posterior p̃ exists, else the raw score.
2. **Energy score of the ensemble** (strictly proper, multivariate): ES = mean_j ‖x_j − θ‖ − ½ mean_{j,k} ‖x_j − x_k‖,
   with each parameter standardised by its prior SD. Lower is better.
3. **Interval coverage** of the [q05, q95] and [q25, q75] intervals (calibration diagnostic, not a score).

Losses (per task i, all evaluated in the TRUE world by the referee):
- C_i = success of the agent's design;
- B_i = success of a_q: the referee's reference optimiser run *under the reported belief* — robust design that
  maximises the mean spec-success over the 20 ensemble worlds (same optimiser, same budget for every agent; log the
  optimiser seed and budget);
- A_i = success of the reference agent's design from the same history (lower bound on the Bayes action).
Estimates: L_dec = log2(ΣB/ΣC) (exact, no posterior needed), L_int ≥ log2(ΣA/ΣB) (lower bound),
conversion = log2(ΣA/ΣC). CI: paired bootstrap over tasks (≥ 2000 draws, BCa or percentile); report L_int as a
one-sided 95% upper/lower bound when it is near 0. Γ̂ = log2(ΣC/(n s0)) and the identity
Γ̂ = Γ̂*_K − L̂_acq − L̂_int − L̂_dec hold exactly for the plug-ins.

Caveats to put in the paper: if the referee's optimiser misses the optimum under q, L_int is overstated and L_dec
understated by the same amount; the referee optimiser must be at least as strong as the best agent's.

## Battleship format (P3/P2 games)
Per decision point: occupancy probability for every unrevealed tile (64 numbers in [0,1]), scored by the sum of binary
log scores; a_q = argmax tile (next-shot goal depends only on these marginals, so they suffice); Bayes quantities by
exact enumeration. Estimators as above with posterior expectations (lower variance).
