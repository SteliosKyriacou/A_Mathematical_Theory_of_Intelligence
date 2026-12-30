# Engineering family P2d: BEZIER AIRFOIL DESIGN UNDER A HIDDEN FLOW CONDITION (`airfoil_bez`)

Harder successor of the P2 airfoil family (`../airfoil`) built on the live-XFOIL machinery of P4 (`../airfoil_sim`).
The design is a *continuous* Bézier airfoil (camber Bézier + thickness Bézier, 8 floats) plus an angle of attack; the
world is a hidden flow condition (Re, Ncrit, Mach, installation offset δ) drawn from a published prior; experiments are
agent-chosen XFOIL analyses in the TRUE condition returning one quantised quantity (5-symbol alphabet); the submitted
design is graded by XFOIL in the true condition against a multi-objective spec (Cl window, drag relative to a public
reference airfoil, |Cm| cap, stall margin at an off-design point, thickness / thickness location / LE radius).

## Family specification

| item | value |
|---|---|
| geometry (`bez.py`) | camber: degree-4 Bézier, control points (0,0),(¼,c1),(½,c2),(¾,c3),(1,0) ⇒ z_c(x)=Σc_iB_i⁴(x) (equally spaced abscissae: x(u)=u). Half-thickness: degree-5 Bézier, control points (0,0),(0,b1),(0.1,b2),(0.3,b3),(0.6,b4),(1,te/2), b1=√(2 r_le)/5; abscissae are the Bernstein coefficients of x=s², so y_t=Σb_iB_i⁵(s), x=s²: round LE of radius exactly r_le, curvature continuous through the LE (κ=−2/(5b1)² on both sides), y_t≥0 by the convex-hull property, finite (te>0) or sharp (te=0) TE. Surfaces z_c ± y_t (vertical superposition). |
| design vector | c1,c2 ∈ [−0.02,0.10], c3 ∈ [−0.04,0.08], r_le ∈ [0.003,0.03], b2,b3 ∈ [0.005,0.12], b4 ∈ [0.005,0.10], te ∈ [0,0.005], α ∈ [−1.5,9.5]° (JSON floats) |
| validity | t_max ∈ [0.06,0.22]; y_t>0 on (0,1) with one interior maximum; \|z_c\|≤0.1; invalid ⇒ rejected, not counted |
| XFOIL input | 2·120+1 cosine-spaced points (x_k=(1−cos πk/120)/2), Selig order, 8 decimals; LOAD → PPAR N 160 |
| simulator (`xf.py`) | MIT XFOIL 6.99 (binary of `../airfoil/build_xfoil.sh`), VISC Re, MACH M (Kármán–Tsien), VPAR N Ncrit, free transition. Canonical point evaluation at true incidence a: pass 1 ITER 100, ALFA 0 → multiples of 0.25° → a (BL carried); pass 2 fresh run ITER 300, 0.125° steps; pass 3 = pass 2 with 240 panels (panel refinement); else NOT CONVERGED. History-independent, deterministic. |
| hidden world | Re ∈ {3e5, 1e6, 3e6} × Ncrit ∈ {4, 9} × Mach ∈ {0, 0.25} × δ ∈ {−2,−1.5,…,2}° (true incidence α+δ): 108 equiprobable worlds (6.75 bits) |
| experiments | design + quantity ∈ {cl, cd, cm, xtr_top} → bin index 0..3 or NC (alphabet 5, 2.32 bits). Edges: cl 0.45/0.65/0.85; cd 0.007/0.009/0.012; cm −0.09/−0.06/−0.03; xtr_top 0.15/0.35/0.55 |
| spec (public, world-independent) | at α+δ: converged, \|Cl−cl_target\|≤cl_tol, Cd≤ρ·Cd_ref, \|Cm\|≤cm_max; at α+δ+3°: converged, Cl≥cl_target+0.20 (stall margin); t_max≥t_min, x_tmax∈[0.20,0.50], r_le≥0.006. Cd_ref = drag of the PUBLIC reference airfoil (Bézier fit of NACA 2412, max error 3e-4 c) at Cl=cl_target in the TRUE flow, interpolated on its canonical polar (`simlayer.cd_ref`, polars in `data/ref_polars.json`) — never derived from the hidden optimum (avoids the P4 spec leak). |
| spec prior | cl_target ~ U[0.45,0.85] (0.01), cm_max ~ U[0.05,0.10] (0.005), t_min ∈ {0.10,…,0.13}; hard: cl_tol 0.03, ρ ~ U[0.86,0.94]; medium: cl_tol 0.05, ρ ~ U[0.94,1.02]. Accepted only if, in EVERY world, some library design meets it (all-world feasibility ⇒ the spec carries no information about the world; acceptance 5.8 % hard, 51 % medium). |
| tiers | **hard: K = 1** experiment; **medium: K = 2** |
| pilot sets | bh01..bh20 (hard, seeds 2027+1100+i), bm01..bm20 (medium, 2027+1200+i); `secrets/tasks.json` (git-ignored, regenerable ⇒ not fresh) |
| fresh sets | `fresh_set.py` (commit–reveal of `../fresh_set.py`, family `airfoil_bez`, optional drand beacon) |

Candidate library (`build_lib.py`; used only by references, s0 and spec conditioning — grading is always live):
325 shapes (reference, 20 NACA 4-digit fits, 256 Sobol samples, 48 local perturbations of the most useful shapes) ×
12 flows, canonical polars on α_true ∈ [−3.5, 14.5] step 0.25 (`data/lib.npz`, 5.2 MB) → 14 625 designs
(shape × α ∈ [−1.5, 9.5] step 0.25). 3 900 polars, 22.5 CPU-s per polar on average.

## Tiers: s0, revealable information, reference ladders (`references.py` → `out/references.{json,md}`, `figs/fig_ladder.pdf`)

300 prior tasks per tier (seeds 11/12), 95 % Wilson intervals over tasks (s0: bootstrap). s0 = blind value =
E_spec[max_design P_world(success)] over the library (blind design = argmax, no experiments). R_max(K) =
min(K log2 5, log2 108). Ceiling = E[min(1, 2^R_max s0(spec))].

**Hard (K_tier = 1)**: s0 = 0.106 [0.104, 0.108] (realised blind 0.147 [0.11, 0.19]); median 28.5 of 14 625 library
designs succeed in the true world.

| agent | K=0 | 1 | 2 | 3 | 4 | 6 |
|---|---|---|---|---|---|---|
| Bayes decision-greedy | 0.147 | **0.420** [0.37,0.48] | 0.707 | 0.980 | 1.000 | 1.000 |
| Bayes info-greedy | 0.147 | 0.223 | 0.447 | 0.933 | 1.000 | 1.000 |
| Bayes, random experiments | 0.147 | 0.163 | 0.247 | 0.313 | 0.363 | 0.563 |
| GP-BO, thin-airfoil mean | 0.070 | 0.193 | 0.323 | 0.420 | 0.493 | 0.560 |
| GP-BO, constant mean | 0.053 | 0.060 | 0.193 | 0.243 | 0.293 | 0.450 |
| R_max (bits) | 0 | 2.32 | 4.64 | 6.75 | 6.75 | 6.75 |
| ceiling | 0.106 | **0.530** | 1 | 1 | 1 | 1 |

At K = 1 the ceiling binds (R_max = 2.32 < log2(1/s0) = 3.24 bits) and the strongest reference (0.42) reaches 79 % of
it. Information actually revealed (exact, policy tree over the 108 worlds, 40 tasks): info-greedy 2.27 bits at K=1
(≈ R_max), decision-greedy 1.95 bits — and 2^1.95·s0 = 0.41 ≈ its success 0.42 (it is at its own information ceiling).

**Medium (K_tier = 2)**: s0 = 0.180 [0.177, 0.182] (realised blind 0.173); median 48.5 successful designs.

| agent | K=0 | 1 | 2 | 3 | 4 | 6 |
|---|---|---|---|---|---|---|
| Bayes decision-greedy | 0.173 | 0.573 | **0.910** [0.87,0.94] | 1.000 | 1.000 | 1.000 |
| Bayes info-greedy | 0.173 | 0.307 | 0.610 | 0.943 | 1.000 | 1.000 |
| Bayes, random experiments | 0.173 | 0.267 | 0.360 | 0.427 | 0.480 | 0.597 |
| GP-BO, thin-airfoil mean | 0.180 | 0.380 | 0.547 | 0.600 | 0.677 | 0.720 |
| GP-BO, constant mean | 0.170 | 0.217 | 0.283 | 0.397 | 0.497 | 0.607 |
| ceiling | 0.180 | 0.886 | 1 | 1 | 1 | 1 |

Reference agents: Bayes agents hold the exact 108-world posterior and the library model (they "know XFOIL"); the
decision-greedy one picks the experiment maximising the expected posterior success of the next decision (one-step
look-ahead over all shapes × α step 0.5° × 4 quantities), info-greedy maximises the entropy of the next symbol.
GP-BO agents model only the true-world Cl with a GP (ARD RBF, type-II ML hyperparameters, `out/gp_hyper.json`), take
quantised Cl readings as bin centres (variance width²/12), and use prior-averaged probabilities for the other
constraints; query = submission rule = argmax P(Cl in window)·p_other. Physics-informed mean: thin-airfoil
Cl = 2π(α − α_L0) of the Bézier camber line.

Blind-design continuous refinement (`blind_opt.py` → `out/blind_opt.json`): on the first hard prior spec, a (1+6)-ES over the 8 shape numbers from the library s0 design (12 live polars per candidate, 5 generations, 12 240 CPU-s) raised s0 from 0.0926 to 0.1019 (+1 of 108 worlds): the library s0 is a slight (≈10 % relative) underestimate of the continuous blind value; the ceiling at K=1 rises accordingly (5·s0).

## Referee (`referee.py`, port 8800, unit `mti-eng-airfoil-bez`)

* `http://127.0.0.1:8800` — systemd user unit `mti-eng-airfoil-bez` (template `deploy/systemd/mti-eng-airfoil-bez.service`,
  Restart=always). JSONL state log `data/referee_log.jsonl` (state rebuilt at start-up), GETs to the untracked side log
  `data/get_log.jsonl`, evaluation cache `data/eval_cache.jsonl`; every counted call logged with its XFOIL CPU seconds
  and the pass that converged. Secrets (task key, player registry) in `secrets/` (git-ignored, never served).
* `GET /rules /health /tasks /budget?player= /state?player=&task=`;
  `POST /experiment {task, player, c1..te, alpha, quantity}` (budget K per task by tier),
  `POST /simulate {task, player, c1..te, alpha, re, ncrit, mach}` (stated-flow XFOIL, unquantised; budget N, default 0),
  `POST /submit {task, player, c1..te, alpha}` (one per player and task; feedback = success + pass/fail per criterion;
  `MTI_FEEDBACK=full` adds coefficients; `MTI_REVEAL=1` reveals the world after submission).
* Players: `players.py add --player ID [--K-hard 1] [--K-medium 2] [--N 0] [--tasks ...] [--token]`.
* Rules are neutral: physics, geometry, prior, alphabet, spec and protocol stated precisely; the only example uses
  placeholders.
* `test_client.py --restart`: 19/19 PASS on the live unit (auth, validation, budgets, single submission, rebuild).
* `pilot_agent.py` (players `test_pilot_*` only): the Bayes reference playing through the live referee — every returned
  symbol and every grade equals the library prediction (hard 9/20, medium 18/20, blind hard 2/20).

## XFOIL robustness (`live_check.py` → `out/live_check.json`)

* Referee point evaluation vs library sweep: 60/60 random grid points bit-identical (same command path).
* Library (325 × 12 polars × 73 angles = 284 700 points; first 277 shapes in live_check): converged in pass 1 89.4 %,
  pass 2 (ITER 300, 0.125° steps) 6.5 %, pass 3 (240 panels) 2.6 %, not converged 1.6 % (1.1 % for α_true ≤ 11.5°;
  most at Re 3e5 / Ncrit 9: 5.7 %, laminar-separation bubbles; elsewhere ≤ 2.4 %).
* Off-grid continuous angles (30 random): 30/30 converged (28 pass 1, 1 pass 2, 1 pass 3); 2.0 CPU-s mean, 2.6 p90.
* Polar CPU: 12 s median, 38 s p90, 325 s p99 (post-stall retries). Failure modes: post-stall α (no attached solution),
  low-Re laminar bubbles (Ncrit 9), very thin / strongly cambered shapes; NC is part of the alphabet and an NC design
  point fails the spec. XFOIL abnormal exit raises (never silently "not converged"); the referee then counts nothing
  (HTTP 500).

## Figures (`viz.py`, `make_figs.py`; PDF in `figs/`)

* Per design / per solution (`viz.py design ...`, `viz.py solution --task T --player P`): (a) geometry with camber
  line and both Bézier control polygons, (b) Cp upper/lower, (c) Cf with transition marked, (d) δ*, θ, (e) H,
  (f) Cl–α with design and off-design points and the Cl window, (g) Cl–Cd with the Cd cap and the reference point;
  overlays of agent design vs reference vs blind design. Examples: `solution_bh19_test_pilot_bayes_hard.pdf`,
  `solution_bh01_test_pilot_bayes_hard.pdf`, `example_design.pdf`.
* Paper: `fig_ladder.pdf` (success vs K with CIs and ceiling), `fig_world_effects.pdf` (reference polars in the 12
  hidden flows), `fig_symbols.pdf` (how the four channels partition the 108 worlds), `fig_geometry_gallery.pdf`,
  `fig_overlay_bh19.pdf` (Bayes K=1 vs blind vs reference in the true world), `fig_slices_bh19.pdf` (success-region
  slices in (c2, α), (b3, α), (r_le, α)).

## Files

| file | role |
|---|---|
| `bez.py`, `test_bez.py` | geometry library, validation, NACA fits; 9 unit tests |
| `xf.py` | XFOIL driver: canonical evaluation, polar sweeps, CPU accounting |
| `world.py` | world grid, alphabet, spec prior, success test |
| `simlayer.py` | Cd_ref, evaluation cache, grading |
| `build_lib.py`, `select_top.py` | candidate library (stage 1 + local stage 2) |
| `refs.py`, `references.py` | task model, s0, Bayes / GP-BO agents, ladders, information |
| `blind_opt.py` | continuous refinement of the blind design |
| `make_tasks.py`, `fresh_set.py` | pilot / fresh task sets |
| `referee.py`, `players.py`, `test_client.py`, `pilot_agent.py` | referee, registry, end-to-end checks |
| `viz.py`, `make_figs.py` | CFD-style figures |
| `live_check.py`, `calib_quick.py` | consistency / robustness, quick tier calibration |
| `cost_estimate.py` | per-session cost estimate for AI runs |

Cost estimate for AI-subject runs (`cost_estimate.py`, method of `exp/p2x/cost_estimate.py`: historical P2 airfoil
opus-5-5-medium usage re-priced, P3 per-model multipliers, condition A scaled by (K+3)/(6+3) averaged with unscaled;
20 tasks per tier; sessions of 5 (A) / 10 (B) tasks). USD per session / per 20-task cell:

| tier (K) | cond | haiku-4.5 | haiku-5.5 | sonnet-5.6 | opus-5.6 | opus-5.5 medium |
|---|---|---|---|---|---|---|
| hard (1) | A | 0.07 / 0.3 | 0.06 / 0.2 | 0.09 / 0.4 | 0.22 / 0.9 | 0.26 / 1.1 |
| hard (1) | B | 0.25 / 0.5 | 0.21 / 0.4 | 0.35 / 0.7 | 0.86 / 1.7 | 1.02 / 2.0 |
| medium (2) | A | 0.07 / 0.3 | 0.06 / 0.2 | 0.10 / 0.4 | 0.24 / 1.0 | 0.28 / 1.1 |
| medium (2) | B | 0.25 / 0.5 | 0.21 / 0.4 | 0.35 / 0.7 | 0.86 / 1.7 | 1.02 / 2.0 |

Total ≈ 17 USD for 5 models × 2 conditions × 2 tiers × 20 tasks; likely a lower-to-central figure (continuous
9-float designs probably need more reasoning than P2's discrete NACA designs). XFOIL cost is negligible (≤ ~10 CPU-s
per experiment, 1–3 s per submission, cached).

Caveats: the library (325 shapes) bounds s0 and the references from below in the continuous design space (blind_opt:
≈10 % relative on one spec); spec acceptance conditions on library feasibility (hard specs are biased towards the easier part of the ρ
range); realised blind success on the hard prior sample (0.147) is 2.3 σ above s0 (sampling); Bayes references know
the simulator exactly, GP-BO references know only the prior-averaged non-Cl constraints.
