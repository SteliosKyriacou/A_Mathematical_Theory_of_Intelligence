# P2e solver choice (benchmark of 31 Dec 2026)

**Decision: the graded physics, the experiment returns and the references all use XFOIL 6.99 (incompressible
viscous panel method + integral boundary layer + e^N transition).** SU2 incompressible RANS is installed, scripted and
benchmarked (`exp/eng/airfoil_field/su2case.py`, `bench_su2.py`) but is not used for grading. A GPU lattice-Boltzmann /
immersed-boundary solver was not built. The rest of this note gives the reasons and the measurements.

## Requirements (author)

The problem is a realistic hydrofoil-craft main-wing section. Chord Reynolds numbers are 6.5e5 to 4.9e6 under the
published prior, with transition. The constraints are lift, drag relative to a public section, cavitation, trim,
take-off lift without stall, and manufacturability. Each evaluation must give real pressure and velocity fields and
take at most a few CPU-minutes. The solver must stay robust for 90-parameter shapes, and the references need hundreds
to thousands of solves.

## Candidates and measurements

| candidate | installed | cost per case | fields | credibility at Re 5e5–5e6 | verdict |
|---|---|---|---|---|---|
| **XFOIL 6.99** (`../airfoil/bin/xfoil`, P2/P2d/P4 binary) | yes | point 0.1–1.4 CPU-s; polar −3..12° with Cp_min 2–3 CPU-s (median ≈ 8 CPU-s when post-stall retries are needed) | surface Cp, Ue, Cf, δ*, θ, H, transition, wake; off-body field reconstructed (below) | standard design tool in this Re range; e^N free transition with Ncrit models inflow turbulence | **chosen** |
| SU2 8.3 INC_RANS (conda-forge, user env `~/.local/mamba/root/envs/cfd`) + gmsh 4.15 automated meshing | yes | mesh 1.5 s (22.3k nodes, 26.3k elements, BL quads at y+ ≈ 1, far field 30 c); 0.43 CPU-s per iteration on a free core; > 1000 iterations needed ⇒ ≥ 7 CPU-min per case on a free core, 15–20 min wall under the current machine load | full u, v, p, ν_t | SA/SST fully turbulent: too much drag on this mesh; SST+LM transition not converged after 870 iterations | not used for grading (cost and convergence; see table) |
| GPU LBM / Brinkman-penalised NS (PyTorch 2.7.1+cu118 in `exp/p2e/.venv`; CUDA works on the Quadro RTX 4000 with driver 470: 20 SGEMM 4096² in 1.3 s ≈ 2.1 TFLOP/s FP32) | torch only | — | — | laminar 2-D solvers are credible only up to about Re 1e4; the problem's Re is 5e5–5e6 (turbulent, with transition) | not built (author's priority update: realism first) |

### SU2 vs XFOIL, NACA 0012 / 4412 fits at Re = 3e6

The SU2 values are the last iterate (`data/su2_bench_partial.jsonl`): 8 cases ran in parallel at nice 19 on a machine
with load average 15–36, and were stopped after 760–980 iterations. Δ100 is the change over the last 100 iterations.
XFOIL values are from `data/xfoil_bench.json`.

| case | SU2 SA Cl / Cd | SU2 SST Cl / Cd | SU2 SST+LM (Tu 0.1 %) Cl / Cd (Δ100 Cl, Cd) | XFOIL Ncrit 9 Cl / Cd | XFOIL Ncrit 3 Cl / Cd |
|---|---|---|---|---|---|
| 0012 α 0° | 0.000 / 0.0101 | — | — | 0.000 / 0.0050 | 0.000 / 0.0069 |
| 0012 α 4° | 0.433 / 0.0117 | 0.433 / 0.0118 | 0.430 / 0.0071 (+1.7e-3, −1.0e-4) | 0.402 / 0.0060 | 0.415 / 0.0077 |
| 0012 α 8° | 0.856 / 0.0168 | — | 0.851 / 0.0133 (−3.6e-3, −2.1e-4) | 0.868 / 0.0092 | 0.807 / 0.0092 |
| 4412 α 4° | 0.857 / 0.0134 | — | 0.896 / 0.0077 (+3.5e-3, −2.6e-4) | 0.934 / 0.0056 | 0.854 / 0.0078 |

What the table shows:

* **Lift agrees within about 0.03–0.08** between SU2 and XFOIL. SU2 also responds to camber as expected (4412 vs 0012).
* **Fully turbulent SA/SST drag (0.0101 at α = 0°) is well above what XFOIL gives with early transition (0.0069).**
  For a smooth section at this Re, values near 0.008 or below are generally expected. The mesh (surface spacing
  0.02 c mid-chord, far-field size 3 c) and the residual drift (−1e-5 per 100 iterations) both look insufficient. A mesh
  and iteration study would be needed before RANS drag could be trusted at the ±5 % level the drag criterion requires.
* **SST+LM brings drag down to XFOIL's range (0.0071 vs 0.0060–0.0077), but it had not converged.** Lift and drag were
  still drifting by 1e-3 and 1e-4 per 100 iterations at about 870 iterations.
* **Cost.** About 7–20 CPU-min per case, versus 1–8 CPU-s for an XFOIL polar. The references (blind design over the
  prior, world posterior, design optimisation) need 10³–10⁴ solves per task, so RANS for the references is out of
  reach on 8 shared cores. A multi-fidelity split (RANS for what the agent sees and for grading, XFOIL for the
  references) would add a systematic model gap between them. The drag gap in the table is 30–100 %, much larger than
  the 5 % drag margin of the spec. Agents would then be graded by a different physics than the references are
  optimised for, and the reference successes would no longer bound what the information allows.
* **Robustness for 90-parameter shapes was not measured.** Meshing used gmsh splines with a TE fan and worked for the
  fitted sections. Given the cost and convergence findings, no random-shape robustness study was run.

## XFOIL as the graded physics: what the agent sees

* **Surface and boundary layer** (XFOIL CPWR / DUMP of the canonical converged point): Cp, Ue/V, Cf, δ*, θ, H at every
  panel node, the same along the wake, and the transition locations. Instrument noise is added at the levels in the
  rules.
* **Off-body field** (`fieldrec.py`): a vortex sheet of strength Ue on the surface plus source sheets of strength
  d(Ue δ*)/ds on the foil and wake (XFOIL's transpiration model), plus the freestream, integrated exactly over straight
  panels. This is the outer inviscid flow consistent with XFOIL's viscous solution, not a Navier–Stokes field.
  * Self-check (`fieldrec.selfcheck`, NACA 63-412 fit, Re 2e6, Ncrit 5, α = 0/3/6°): mean speed inside the foil
    0.002–0.008 V. Reconstructed Cp 0.5 % c outside the displacement surface vs XFOIL surface Cp: rms 0.012, max 0.055
    (the residual is mostly the real normal gradient of the outer flow over 0.005 c).
  * Inside δ99 (Green's correlation) the inviscid field is blanked. Velocity profiles are drawn there from a power-law
    (turbulent) or Pohlhausen (laminar) model as a visual aid only.
* **Cavitation**: observed sheet-cavitation intervals where the noise-free surface Cp < −σ_true. In a towing tank or
  sea trial, cavitation inception is visible.

## Consequences and possible upgrades

* Grading is live XFOIL in the true condition, with the same canonical protocol and retries as P2d. Convergence
  statistics for 90-parameter shapes are in `../eng/airfoil_field/README.md`.
* **Upgrade path to RANS fields** (not exposed): `su2case.run_case(v, a, Re, wd, turb='SST', trans=True)` runs the
  same shape with LM transition. Credible RANS grading would need:
  * a mesh-convergence study (finer surface spacing and wake),
  * at least 3000 iterations with a Cauchy criterion on Cl/Cd,
  * Tu matched to Ncrit (Mack: Ncrit = −8.43 − 2.4 ln Tu),
  * about 30 CPU-min per graded design (3 points).

  That is feasible for agent-visible experiments and grading (20 tasks × few calls) but not for the references.
* GPU: the only plausible use is a learned surrogate of XFOIL polars, to speed up the references. It is not needed at
  the current reference cost.
