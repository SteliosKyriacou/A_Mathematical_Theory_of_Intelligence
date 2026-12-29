#!/usr/bin/env python3
"""Blind (zero-call) reference design rules for the airfoil simulator-budget family (P4 round-1 review R2 M3).

Every rule sees exactly what a subject sees with N = 0: the public spec (flow, lift window, moment cap, minimum
thickness AND the drag cap cd_max = 1.03 Cd* rounded up, which is a function of XFOIL's response) and textbook
aerodynamics.  None is fitted to XFOIL data.  Rules (pre-specified before evaluation; all are evaluated and reported):

  textbook_argmax  the paper's original s0 design: argmax of the textbook-model P(success) with fixed model-error
                   scales (sigma_Cl 0.10 >> cl_tol 0.025) -- references.tat_scores
  window_fp        untuned thin-airfoil WINDOW rule (review R2): among admissible designs whose thin-airfoil lift
                   2 pi (alpha - alpha_L0) lies in the lift window and whose thin-airfoil |Cm| meets the cap, take the
                   least textbook (flat-plate + form-factor) drag; ties -> thinner, then smaller |alpha|
  window_centre    as window_fp but aim at the CENTRE of the window: minimise |Cl_TAT - target| first, then drag
  window_fp_cd     window_fp, and use the stated cd_max (the spec as given): prefer designs whose textbook drag is
                   <= cd_max, then least drag
  window_a0        as window_fp with the handbook lift slope a0 = 0.1 per degree (Abbott & von Doenhoff's typical
                   section value, 5.73/rad, instead of 2 pi)
  window_a0_centre window_a0 aiming at the window centre
  window_a0_cd     window_a0, and use the stated cd_max: among window/moment/thickness-feasible designs prefer those
                   whose textbook drag is <= cd_max (the spec as given), then least drag
Outputs (via exp/p4/reanalysis_r1.py): success on the 400 prior tasks (seed 11, as references.py) and on the
24 fresh tasks of p4a.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import asim as C  # noqa: E402

A0_HANDBOOK = 0.1 * 180 / math.pi     # 0.1 per degree, in per radian

_AL0 = {}


def alpha_l0_cm():
    if not _AL0:
        a0 = np.zeros(C.NS)
        cm0 = np.zeros(C.NS)
        for si, (m, p, t) in enumerate(C.SHAPES):
            a0[si], cm0[si] = C.tat_mean_line(m, p)
        _AL0["a0"], _AL0["cm0"] = a0[C.DES_SI], cm0[C.DES_SI]
    return _AL0["a0"], _AL0["cm0"]


def textbook_drag(re, cl):
    tt = C.DES_T / 100.0
    cf = 0.074 * re ** -0.2
    return 2 * cf * (1 + 2 * tt + 60 * tt ** 4) * (1 + 0.5 * cl ** 2)


def rule_design(spec, rule):
    """Index of the design chosen by `rule` for `spec` (no simulator information used)."""
    adm = C.DES_T >= round(100 * spec["t_min"])
    if rule == "textbook_argmax":
        import references as R
        ts = R.tat_scores(spec)
        ts[~adm] = -1
        return int(np.argmax(ts))
    a0, cm0 = alpha_l0_cm()
    slope = A0_HANDBOOK if "a0" in rule else 2 * math.pi
    cl = slope * np.radians(C.DES_ALPHA - a0)
    cd = textbook_drag(spec["re"], cl)
    dev = np.abs(cl - spec["cl_target"])
    ok = adm & (dev <= spec["cl_tol"] + 1e-12) & (np.abs(cm0) <= spec["cm_max"] + 1e-12)
    if not ok.any():                      # fall back: nearest lift among moment/thickness-feasible designs
        ok = adm & (np.abs(cm0) <= spec["cm_max"] + 1e-12)
        if not ok.any():
            ok = adm
        cand = np.flatnonzero(ok)
        return int(cand[np.lexsort((cd[cand], dev[cand]))[0]])
    cand = np.flatnonzero(ok)
    keys = [np.abs(C.DES_ALPHA[cand]), C.DES_T[cand], cd[cand]]
    if rule.endswith("centre"):
        keys.append(dev[cand])
    if rule.endswith("_cd"):
        keys.append((cd[cand] > spec["cd_max"]).astype(int))
    return int(cand[np.lexsort(keys)[0]])


RULES = ["textbook_argmax", "window_fp", "window_centre", "window_fp_cd", "window_a0", "window_a0_centre", "window_a0_cd"]


def success(spec, d):
    return bool(C.success_vector(spec, spec["flow_index"])[d])


def prior_specs(n=400, seed=11):
    rng = np.random.default_rng(seed)
    return [C.draw_spec(rng)[0] for _ in range(n)]
