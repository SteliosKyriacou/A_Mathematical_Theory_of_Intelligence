# P2e: remaining work (everything else is done; see PLAN.md)

* **References on the evaluation set p2e2.** Not run. The prior-sample references (40 tasks) are the calibration.
  To run them, add a `--set p2e2` variant of `references.py` that writes to `secrets/private/p2e2/` (the outputs
  concern evaluation tasks and must stay out of git), then report aggregates only.
* **Stronger engineer.** The field reader does not use the observed performance of its own tested candidate to
  correct the library model, which is why K = 3 gives no gain over K = 1. A verify-and-adjust policy would raise the
  K = 3 reference: submit the tested design with α corrected by the measured dCl/dα when the observed cruise checks
  pass. The same holds for a continuous 90-D refinement (CMA-ES on the identified world).
* **Full-field information (Laplace).** The reported bits are lower bounds computed from summary statistics. A
  Fisher/Laplace estimate with finite-difference XFOIL on the full arrays, over (log Re, Ncrit, δ) on about 10 tasks,
  would give the full-field value.
* **Later analysis of AI sessions.** From the referee log: L_acq, L_int, L_dec following theory/HANDOFF_interp.md.
  * B_i: `refs2.Task(worlds=ensemble).best()` + `references.refine_alpha`.
  * A_i: needs posterior particles evaluated with live XFOIL on the agent's own designs.
* **Campaign.** `run.py pilot`, then `run.py run` with `MTI_P2E_ALLOW_RUN=1` once approved. Estimated cost 365 USD.
