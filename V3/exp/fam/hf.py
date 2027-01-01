"""HF: 90-parameter B-spline hydrofoil with full flow fields (P2e family 'airfoil_field', built on main by another
agent; exp/eng/airfoil_field, exp/p2e).  STATUS: adapter pending (Full extension only; not needed for Core).

Plan (REMAINING.md): the HF full-task cells are the P2e campaign's K = 3 fields cells (its referee on port 8806 with
the belief endpoint; reused as-is per PLAN.md §2.5).  The HF probes need, from the P2e engine once frozen on main:
  knowledge  blind design + prior belief (P2e 5-quantile + 20-world format, beliefs.py); v_0(design) by live XFOIL
             over a fixed prior-world sample (MC, stated error) — cost ~1-10 s per world and design;
  acq        agent chooses experiments (P2e /experiment, fields mode); the referee's reference optimiser is applied to
             the transcript (refs2 particle posterior, 4000 particles) -> A (lower bound: optimiser error, as
             HANDOFF_interp.md);
  interp     transcript = P2e responses to the reference engineer's experiments; belief scored by beliefs.score
             (grid log score vs the particle posterior histogram, energy score);
  dec        particle posterior handed over (20-50 weighted worlds); v_h(design) by live XFOIL on the particles.
The code is imported from exp/eng/airfoil_field after `git checkout main -- exp/eng/airfoil_field/*.py` in this
worktree (code only, never data) once the P2e owner freezes it.
"""
from .base import Family


class HF(Family):
    name = "hf"
    title = "Hydrofoil section design with full flow fields (P2e)"
    probes = ()

    def __init__(self):
        raise NotImplementedError("HF probe adapter pending: see fam/hf.py docstring and V3/exp/REMAINING.md")
