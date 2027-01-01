"""Staged campaign definitions (PLAN.md §2.3; author decision: FULL plan, staged Core first, then the Full extension).

A cell = (family, probe config, models, conditions, efforts, n items).  All models/conditions/efforts of a cell play
the SAME n items (paired by item).  Sessions hold PER_SESSION items; items are assigned to sessions at random
(seeded by the set's seed) and the launch order is randomised across models, conditions and efforts
(run.py).  Stage 'core' uses commitment tag v3core; 'full-extension' uses tag v3ext (new items only: the extra
items of core cells for every model, the O5 model on all cells, the CT and HF families, the denser ladders).
"""
H5, S6, O6, O5 = "H5", "S6", "O6", "O5"
MODELS = {H5: "claude-haiku-5-5", S6: "claude-sonnet-5-6", O6: "claude-opus-5-6", O5: "claude-opus-5-5",
          "T0": "claude-opus-5-5"}          # T0 = pilot/test player config (reasoning 'low')
CORE_MODELS = [H5, S6, O6]
PER_SESSION = {"probe": 10, "full_A": 5, "full_B": 10}


def _c(fam, cfg, n, models=None, conds=("A",), efforts=("medium",), note=""):
    return dict(family=fam, cfg=cfg, n=n, models=list(models or CORE_MODELS), conds=list(conds),
                efforts=list(efforts), note=note)


CORE = [
    # knowledge (A only)
    _c("bs", "knowledge", 100), _c("lg", "knowledge", 100), _c("hy", "knowledge", 100), _c("af", "knowledge", 100),
    # acquisition (A, B)
    _c("bs", "acq", 100, conds="AB"), _c("lg", "acq", 100, conds="AB"), _c("hy", "acq", 100, conds="AB"),
    # acquisition ladder (BS, O6 only in core; q = 2 is the 'acq' cell)
    *[_c("bs", f"acq_q{q}", 60, models=[O6]) for q in (0, 1, 4, 8)],
    # interpretation (A, B); BS interp_noisy also carries the effort slice (low/high vs medium, interleaved)
    _c("bs", "interp_noisy", 100, conds="AB", efforts=("medium", "low", "high")),
    _c("bs", "interp_exact", 100, conds="AB"),
    _c("lgn", "interp", 100, conds="AB"), _c("hy", "interp", 100, conds="AB"),
    # decision (A, B); HY dec carries the effort slice; AF sim-call ladder k in {0, 4}
    _c("bs", "dec_pair", 80, conds="AB"), _c("bs", "dec_single", 40, note="calibration"),
    _c("lg", "dec", 80, conds="AB"), _c("hy", "dec", 80, conds="AB", efforts=("medium", "low", "high")),
    _c("af", "dec_k0", 80, conds="AB"), _c("af", "dec_k4", 60),
    # full tasks (whole loop; belief at the end); BS full games and HF full tasks run on their own referees
    _c("lgn", "full", 40, conds="AB"), _c("hy", "full", 40, conds="AB"), _c("af", "full", 40, conds="AB"),
]

FULL_N = {"knowledge": 100, "acq": 120, "interp": 120, "dec": 100, "full": 60}

EXTENSION = [
    # O5 on every core cell (same items as core; played from the core set)
    *[dict(c, models=[O5], note="O5 on core items") for c in CORE if c["models"] == CORE_MODELS],
    # extra items for core probe cells to reach the FULL n (all four models)
    *[dict(c, n=FULL_N[c["cfg"].split("_")[0]] - c["n"], models=CORE_MODELS + [O5], note="FULL n top-up")
      for c in CORE if c["models"] == CORE_MODELS and c["cfg"].split("_")[0] in FULL_N
      and FULL_N[c["cfg"].split("_")[0]] > c["n"] and c["cfg"] not in ("dec_single",)],
    # new families
    _c("ct", "knowledge", 100, models=CORE_MODELS + [O5]), _c("ct", "dec", 100, models=CORE_MODELS + [O5], conds="AB"),
    # HF full task = the P2e campaign (author decision): 4 models x tiers K = 1, 3 x arms A{fields, scalar},
    # B{fields, scalar, images}; 20 tasks of the committed set p2e2; MTI_BELIEF=after_submit_half on the referee
    *[_c("hf", f"full_K{K}_{m}", 20, models=CORE_MODELS + [O5], conds=conds)
      for K in (1, 3) for m, conds in (("fields", "AB"), ("scalar", "AB"), ("images", "B"))],
    _c("lg", "full", 60, models=CORE_MODELS + [O5], conds="AB"), _c("ct", "full", 60, models=CORE_MODELS + [O5], conds="AB"),
    # denser ladders
    *[_c("bs", f"acq_q{q}", 60, models=[S6]) for q in (0, 1, 4, 8)],
    _c("af", "dec_k1", 60, models=[O6, S6]), _c("af", "dec_k16", 60, models=[O6, S6]),
    _c("af", "dec_k4", 60, models=[S6]),
    # Battleship full games (H4; fam/bs.py probe 'full', referee 8810) and the public-board arm (H6); PLAN §2.3
    _c("bs", "full_fresh", 36, models=CORE_MODELS + [O5], conds="AB"),
    _c("bs", "full_human", 54, models=CORE_MODELS + [O5]),
    _c("bs", "knowledge_public", 54, models=CORE_MODELS + [O5]),
    # HF probes (fam/hf.py, referee 8816; author decision 2027-01-01: part of the Full extension, budget approved)
    _c("hf", "knowledge", 100, models=CORE_MODELS + [O5]), _c("hf", "acq", 120, models=CORE_MODELS + [O5], conds="AB"),
    _c("hf", "interp", 120, models=CORE_MODELS + [O5], conds="AB"),
    _c("hf", "dec", 100, models=CORE_MODELS + [O5], conds="AB"),
]
EXTENSION_PENDING = []

# Cost caps (author decision 2027-01-01): Core stage cap 1,000 USD; hard cap 4,400 USD over Core + Full extension
# (incl. the HF full task and HF probes), measured from the Core T0 (run.py enforces both).
STAGE_CAP_USD = {"core": 1000.0, "full-extension": 3400.0}
TOTAL_CAP_USD = 4400.0

CAMPAIGNS = {"core": {"tag": "v3core", "cells": CORE}, "full-extension": {"tag": "v3ext", "cells": EXTENSION}}


def set_cells(stage):
    """(family, cfg) -> number of NEW items the stage's set must contain (max over the stage's cells that need new
    items; 'O5 on core items' cells reuse the core set)."""
    need = {}
    for c in CAMPAIGNS[stage]["cells"]:
        if c.get("note") == "O5 on core items" or c["cfg"].startswith("full_K"):   # HF full = the P2e set p2e2
            continue
        k = (c["family"], c["cfg"])
        need[k] = max(need.get(k, 0), c["n"])
    return need


def n_items_played(stage):
    tot = 0
    for c in CAMPAIGNS[stage]["cells"]:
        tot += c["n"] * len(c["models"]) * len(c["conds"]) * len(c["efforts"])
    return tot
