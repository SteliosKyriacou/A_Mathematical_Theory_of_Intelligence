# Engineering-design benchmark — shared spec ("hidden-world design tasks")

Goal: hard, non-memorizable, auto-graded engineering tasks that instantiate the theory exactly:
the agent must *produce a future it selects (meet a spec) through a world it does not fully know*.
Each task = hidden world parameters θ ~ prior (fresh, procedurally generated, seeded; generated
from seeds that were never public before the evaluation; see fresh_set.py) + a budget of K experiments (queries) whose
outputs are QUANTIZED to a known finite alphabet O_q (so each query can reveal ≤ log2|O_q| bits about the world, and by
the variable-length adaptive chain rule every budget-K strategy has R ≤ R_max = min(K log2 max_q|O_q|, log2|supp π|);
[round-2 correction: the sum of log2|O_q| over the queries actually run, averaged over tasks, is NOT a bound for
adaptive strategies that stop early]) + a final design submission graded by a simulator on the
TRUE θ (success = meets spec; binary).

Measured quantities (per task family, per agent):
- s = success rate; s0 = BLIND value = max over designs of P_θ~prior(design meets spec) — the best
  robust design with zero experiments (compute it by optimization over the design space against a
  large prior sample; report the design achieving it, and an upper-confidence value).
- Γ = log2(s/s0) bits of control; L_used = Σ_q log2|O_q| over queries actually used (descriptive only — NOT a
  bound for adaptive strategies; the bound is R_max above); the round-1/2 papers report ε_ref = Γ/Γ_ref and the
  ceiling ratio Γ/R_max instead of η = Γ/L_used.
- ceiling (experience theorem): s ≤ Λ·s0 (report it; for small K this can be binding).
- Reference agents with the same query budget: (a) blind robust design (no queries) = s0;
  (b) random queries + Bayes/posterior-optimal design (approximate via prior samples / likelihood
  weighting); (c) a strong adaptive optimizer (e.g. information-greedy query selection + posterior
  design, or BO/CMA-ES on the true simulator under the same K as an "oracle-ish" baseline). Report s, Γ, η.
- Difficulty: choose spec tightness / priors so that s0 is small (≈1e-3 .. 1e-1) and K-query random
  agents mostly fail, while strong agents can succeed. Calibrate with the reference agents.

Common referee API (stdlib HTTP, one server per family, systemd --user unit, Restart=always, state
rebuilt from JSONL log, secrets outside any player-visible path, test* players excluded in analysis):
  GET /rules            plain-text rules (NO example that hints at a good design or real answer;
                        use placeholders; describe the physics/simulator precisely, units, ranges,
                        quantization, budget, success criterion)
  GET /health
  POST /query  {"task":"<id>","player":"<id>", ...experiment params...} -> quantized measurement,
               queries_used, queries_left (invalid params do not count)
  POST /submit {"task":"<id>","player":"<id>", ...design...} -> {"success":bool, ...graded metrics...}
               one submission per (player,task); afterwards reveal θ summary.
  GET /state?player=&task=
Instance sets: 20 tasks per family (ids <prefix>01..20), seed 2027 + family offset.
Analysis script per family -> exp/eng/<family>/out/*.json + markdown; figures -> paper/figs/eng_*.
Everything reproducible from a run script with seeds; write exp/eng/<family>/README.md
(rules text verbatim, priors, s0 computation, reference results, caveats).
