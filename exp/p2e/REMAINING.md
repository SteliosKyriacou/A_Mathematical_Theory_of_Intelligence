# P2e: remaining work (status at the time of writing; see PLAN.md for what is done)

* References (prior n=40) were launched with `references.py run --set prior --n 40`. If they are still missing:
  1. rerun that command (it is resumable: `out/references_prior.jsonl`);
  2. then run `references.py run --set pilot` (the public hf set) and `references.py summary`.
* GP-BO baseline: `gpbo.py run --budgets 1,3,10,30 --spaces coef90,gen8 --n 30`, then `gpbo.py summary`.
* Pilots through the live referee: `pilot_agent.py --mode fields --K 3 --tasks hf01,...` and the same with
  `--mode scalar --K 1` (test players; excluded from analysis).
* Figures: ladder (success vs K per return mode, with CIs), bits per experiment per mode, example experiment
  figures of a 90-coefficient design (referee PNGs), and geometry overlays.
* Analysis of AI sessions (later). Acquisition, interpretation and decision losses from the referee log:
  * experiments with the true values,
  * belief reports with their private scores,
  * the posterior given each agent's history: refs2 particles with live XFOIL on the agent's own designs.
  Align the belief format with theory/interpretation.md once it exists.
