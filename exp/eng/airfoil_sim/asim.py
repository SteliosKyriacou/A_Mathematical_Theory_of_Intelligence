"""Shared definitions for the AIRFOIL SIMULATOR-BUDGET family (P4, 'the price of computation').

Known-physics design: the flow condition (Re, Ncrit, Mach 0) of every task is STATED; nothing about the world is
hidden.  What the agent lacks is computation: the response of the grading simulator (XFOIL 6.99) to a design.
The agent may buy simulator calls (/simulate) up to a per-task budget N, then submits one design.

Design space (same discretisation as the P2 airfoil family, so the frozen, self-tested XFOIL table is reused):
  NACA 4-digit shape (m, p, t) in SHAPES (80 shapes) x angle of attack alpha in ALPHA_GRID (-5 .. 13 deg, 0.25)
  -> 80 * 73 = 5840 designs.  Design index d = si * NA + ai.
Flow conditions: the 9 (Re, Ncrit) pairs of the P2 table; per task one is drawn uniformly and stated.

Task prior (documented; specs are continuous so that tasks are not memorisable):
  flow        ~ uniform on FLOWS (9)
  cl_target   ~ U[0.25, 1.25], rounded to 0.01
  cl_tol      = 0.025
  cm_max      ~ U[0.02, 0.12], rounded to 0.005
  t_min       ~ uniform on {0.10, 0.12, 0.14, 0.16}
  cd_max      = (1 + EPS) * Cd*, rounded UP to 1e-5, where Cd* = min Cd over designs meeting the other constraints
                at the stated flow (fine model); specs with no such design are redrawn (rejection sampling).
SUCCESS (fine model at the stated flow): converged & |Cl - cl_target| <= cl_tol & Cd <= cd_max & |Cm| <= cm_max
  & t >= 100 t_min.

Fidelities (both are XFOIL 6.99, bin/xfoil of the P2 build):
  fine   = the P2 table protocol (sim.polar: 160 panels, ITER 150, two sweeps + retry, gaps <= 2 grid angles
           interpolated, world.fill_isolated).  Grading model.
  coarse = 60 panels (PPAR N 60), ITER 40, same two sweeps, no retry, no gap filling (sim_mf.coarse_polar).
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
AIRFOIL = os.path.join(os.path.dirname(HERE), "airfoil")
sys.path.insert(0, AIRFOIL)
import common as AC  # noqa: E402  (P2 airfoil grids and table)

DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "out")
SECRETS = os.path.join(HERE, "secrets")
COARSE_JSONL = os.path.join(DATA, "xfoil_coarse.jsonl")
COARSE_NPZ = os.path.join(DATA, "xfoil_coarse.npz")

SHAPES = AC.SHAPES
SHAPE_INDEX = AC.SHAPE_INDEX
M_VALUES, P_VALUES, T_VALUES = AC.M_VALUES, AC.P_VALUES, AC.T_VALUES
FLOWS = AC.FLOWS
ALPHA = AC.ALPHA_GRID
NS, NF, NA = len(SHAPES), len(FLOWS), len(ALPHA)
NDES = NS * NA
code = AC.code

FAMILY = "airfoil_sim"
PREFIX = "as"
N_TASKS = 24
SEED_BASE, FAMILY_OFFSET = 2027, 900
EPS = 0.03
CL_TOL = 0.025
CL_RANGE = (0.25, 1.25)
CM_RANGE = (0.02, 0.12)
T_MINS = [0.10, 0.12, 0.14, 0.16]
BUDGET_LADDER = [0, 1, 2, 4, 8, 16, 32]

# design-index helpers
DES_SI = np.repeat(np.arange(NS), NA)
DES_AI = np.tile(np.arange(NA), NS)
DES_T = np.array([SHAPES[s][2] for s in DES_SI])
DES_M = np.array([SHAPES[s][0] for s in DES_SI])
DES_P = np.array([SHAPES[s][1] for s in DES_SI])
DES_ALPHA = ALPHA[DES_AI]


def design_dict(d):
    m, p, t = SHAPES[DES_SI[d]]
    return {"m": int(m), "p": int(p), "t": int(t), "naca": code((m, p, t)), "alpha": float(DES_ALPHA[d])}


_T = {}


def tables():
    """Fine (filled) and coarse tables, each (CL, CD, CM) of shape (NS, NF, NA); NaN = not converged."""
    if "fine" not in _T:
        import world as AW
        CL, CD, CM = AC.load_table()
        CL, CD, CM, _ = AW.fill_isolated(CL, CD, CM)
        _T["fine"] = (CL, CD, CM)
        if os.path.exists(COARSE_NPZ):
            z = np.load(COARSE_NPZ)
            _T["coarse"] = (z["CL"], z["CD"], z["CM"])
    return _T


def flow_arrays(fi, fidelity="fine"):
    """(cl, cd, cm) vectors over the NDES designs at flow index fi."""
    CL, CD, CM = tables()[fidelity]
    return CL[DES_SI, fi, DES_AI], CD[DES_SI, fi, DES_AI], CM[DES_SI, fi, DES_AI]


def feasible_mask(spec, cl, cd, cm, with_cd=True):
    with np.errstate(invalid="ignore"):
        ok = np.isfinite(cl) & (np.abs(cl - spec["cl_target"]) <= spec["cl_tol"] + 1e-12) & \
             (np.abs(cm) <= spec["cm_max"] + 1e-12) & (DES_T >= round(100 * spec["t_min"]))
        if with_cd:
            ok &= cd <= spec["cd_max"] + 1e-12
    return ok


def success_vector(spec, fi):
    cl, cd, cm = flow_arrays(fi)
    return feasible_mask(spec, cl, cd, cm)


def draw_spec(rng, eps=EPS):
    """One task spec from the prior (rejection sampling on feasibility).  Returns (spec, n_tries)."""
    tries = 0
    while True:
        tries += 1
        fi = int(rng.integers(NF))
        spec = {"flow_index": fi, "re": FLOWS[fi][0], "ncrit": FLOWS[fi][1], "mach": 0.0,
                "cl_target": round(float(rng.uniform(*CL_RANGE)), 2), "cl_tol": CL_TOL,
                "cm_max": round(round(float(rng.uniform(*CM_RANGE)) / 0.005) * 0.005, 3),
                "t_min": float(T_MINS[int(rng.integers(len(T_MINS)))])}
        cl, cd, cm = flow_arrays(fi)
        ok = feasible_mask(spec, cl, cd, cm, with_cd=False)
        if not ok.any():
            continue
        cdstar = float(np.nanmin(np.where(ok, cd, np.nan)))
        spec["cd_star"] = cdstar
        spec["cd_max"] = math.ceil(cdstar * (1 + eps) * 1e5 - 1e-9) / 1e5
        return spec, tries


def public_spec(tid, spec, budget=None):
    d = {"task": tid, "re": spec["re"], "ncrit": spec["ncrit"], "mach": spec["mach"], "cl_target": spec["cl_target"],
         "cl_tol": spec["cl_tol"], "cd_max": spec["cd_max"], "cm_max": spec["cm_max"], "t_min": spec["t_min"]}
    if budget is not None:
        d.update(budget)
    return d


# ---------------- thin-airfoil theory (textbook model used by reference agents; no simulator) ----------------
def tat_mean_line(m, p):
    """alpha_L0 (deg) and Cm_c/4 of the NACA 4-digit mean line by thin-airfoil theory (numerical integrals)."""
    if m == 0:
        return 0.0, 0.0
    mm, pp = m / 100.0, p / 10.0
    th = np.linspace(0, np.pi, 4001)
    x = 0.5 * (1 - np.cos(th))
    dz = np.where(x < pp, 2 * mm / pp ** 2 * (pp - x), 2 * mm / (1 - pp) ** 2 * (pp - x))
    a0 = -np.trapezoid(dz * (np.cos(th) - 1), th) / np.pi
    A1 = 2 / np.pi * np.trapezoid(dz * np.cos(th), th)
    A2 = 2 / np.pi * np.trapezoid(dz * np.cos(2 * th), th)
    cm = np.pi / 4 * (A2 - A1)
    return float(np.degrees(a0)), float(cm)


_TAT = {}


def tat_predictions(re):
    """Textbook predictions for all designs: Cl = 2 pi (alpha - alpha_L0), Cm = TAT Cm_c/4,
    Cd = 2 Cf (1 + 2t + 60 t^4) (1 + 0.5 Cl^2) with Cf = 0.074 Re^-0.2 (turbulent flat plate).
    Crude by design: the blind 'theory' a designer has without a viscous simulator."""
    if re in _TAT:
        return _TAT[re]
    a0 = np.zeros(NS)
    cm0 = np.zeros(NS)
    for si, (m, p, t) in enumerate(SHAPES):
        a0[si], cm0[si] = tat_mean_line(m, p)
    cl = 2 * np.pi * np.radians(DES_ALPHA - a0[DES_SI])
    cm = cm0[DES_SI]
    tt = DES_T / 100.0
    cf = 0.074 * re ** -0.2
    cd = 2 * cf * (1 + 2 * tt + 60 * tt ** 4) * (1 + 0.5 * cl ** 2)
    _TAT[re] = (cl, cd, cm)
    return _TAT[re]


def load_tasks(path):
    return json.load(open(path))
