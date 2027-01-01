"""World, task prior and spec definitions of the Bezier airfoil family (P2d, 'airfoil_bez').

HIDDEN WORLD theta = (Re, Ncrit, Mach, delta), drawn uniformly from the published grid
  Re    in {3e5, 1e6, 3e6}      chord Reynolds number
  Ncrit in {4, 9}               e^N transition amplification ratio
  Mach  in {0, 0.25}            free-stream Mach number (XFOIL Karman-Tsien correction)
  delta in {-2, -1.5, ..., 2} deg (9 values)  installation (incidence) offset: the airfoil sees alpha + delta
  -> 3 * 2 * 2 * 9 = 108 equiprobable worlds (log2 108 = 6.75 bits).
DESIGN: 8 Bezier shape floats (bez.py) + alpha in [-1.5, 9.5] deg (continuous).
SPEC (public per task, drawn from the tier's spec prior; independent of the hidden world):
  design point   (true incidence alpha + delta):   converged, |Cl - cl_target| <= cl_tol, Cd <= rho * Cd_ref,
                                                     |Cm| <= cm_max
  off-design     (true incidence alpha + delta + 3 deg): converged and Cl >= cl_target + dcl_off (stall margin)
  geometry       t_max >= t_min, x_tmax in [0.20, 0.50], r_le >= r_le_min
  Cd_ref = drag of the PUBLIC reference airfoil (bez.REFERENCE, a Bezier fit of NACA 2412) at Cl = cl_target in
  the TRUE flow (Re, Ncrit, Mach) (simlayer.cd_ref; interpolation on its canonical polar).  rho < 1 asks for a drag
  improvement over the reference; it is never computed from the hidden optimum.
Spec prior (per task): cl_target ~ U[0.45, 0.85] (0.01); cl_tol, rho range and K per tier (TIERS);
  cm_max ~ U[0.05, 0.10] (0.005); t_min ~ U{0.10, 0.11, 0.12, 0.13}; dcl_off = 0.20; r_le_min = 0.006.
  A spec is accepted only if, in EVERY world, at least one library design meets it (rejection on all-world
  feasibility => the spec carries no information about the world).
"""
import itertools
import json
import math
import os

import numpy as np

import bez

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "out")
SECRETS = os.path.join(HERE, "secrets")
FIGS = os.path.join(HERE, "figs")

RES = [3e5, 1e6, 3e6]
NCRITS = [4.0, 9.0]
MACHS = [0.0, 0.25]
DELTAS = [-2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0]
FLOWS = list(itertools.product(RES, NCRITS, MACHS))       # 12 flows (Re, Ncrit, Mach)
NF = len(FLOWS)
WORLDS = [(fi, di) for fi in range(NF) for di in range(len(DELTAS))]   # 108 worlds
NW = len(WORLDS)
W_FI = np.array([w[0] for w in WORLDS])
W_DI = np.array([w[1] for w in WORLDS])
W_DELTA = np.array([DELTAS[d] for d in W_DI])

GRID = np.round(np.arange(-3.5, 14.5 + 1e-9, 0.25), 2)       # library polar grid (true incidence)
ALPHA_LIB = np.round(np.arange(-1.5, 9.5 + 1e-9, 0.25), 2)  # library design angles (multiples of 0.25)
OFF_DA = 3.0
XT_RANGE = (0.20, 0.50)
R_LE_MIN = 0.006
DCL_OFF = 0.20
T_MINS = [0.10, 0.11, 0.12, 0.13]

TIERS = {
    "hard": {"cl_tol": 0.03, "rho": (0.86, 0.94), "K": 1},
    "medium": {"cl_tol": 0.05, "rho": (0.94, 1.02), "K": 2},
}
if os.environ.get("MTI_TIERS_JSON"):          # calibration override
    TIERS = json.loads(os.environ["MTI_TIERS_JSON"])

# ---------------- experiment outputs: quantised to a published alphabet ----------------
# Each experiment returns ONE quantity of the agent's choice, quantised to 4 levels (bin index 0..3) or NC:
# a coarse instrument (alphabet of 5 symbols, log2 5 = 2.32 bits per experiment).
EDGES = {
    "cl": [0.45, 0.65, 0.85],
    "cd": [0.007, 0.009, 0.012],
    "cm": [-0.09, -0.06, -0.03],
    "xtr_top": [0.15, 0.35, 0.55],
}
QUANTITIES = list(EDGES)
NBINS = 4
NSYM = NBINS + 1  # 4 bins + NC
NC = NBINS
QCOL = {"cl": 0, "cd": 1, "cm": 3, "xtr_top": 4}   # column in the (cl, cd, cdp, cm, xt, xb, pass) arrays


def quantise(q, v):
    if v is None or not np.isfinite(v):
        return NC
    return int(np.searchsorted(EDGES[q], v, side="right"))


def quantise_arr(q, v):
    s = np.searchsorted(EDGES[q], np.nan_to_num(v, nan=0.0), side="right")
    return np.where(np.isfinite(v), s, NC)


def bin_label(q, s):
    if s == NC:
        return "NC"
    e = EDGES[q]
    lo = "-inf" if s == 0 else f"{e[s - 1]:g}"
    hi = "+inf" if s == len(e) else f"{e[s]:g}"
    return f"[{lo}, {hi})"


def flow_dict(fi):
    re, nc, m = FLOWS[fi]
    return {"re": re, "ncrit": nc, "mach": m}


def world_dict(wi):
    fi, di = WORLDS[wi]
    return {**flow_dict(fi), "delta": DELTAS[di], "world_index": wi}


# ---------------- spec ----------------
def geometry_ok(spec, props):
    return {"t_ok": props["t_max"] >= spec["t_min"] - 1e-12,
            "xt_ok": XT_RANGE[0] - 1e-12 <= props["x_tmax"] <= XT_RANGE[1] + 1e-12,
            "rle_ok": props["r_le"] >= spec["r_le_min"] - 1e-12}


def check(spec, design_pt, off_pt, props, cd_ref):
    """design_pt / off_pt: evaluation dicts (converged, cl, cd, cm).  Returns (success, checks)."""
    c = design_pt.get("converged", False)
    co = off_pt.get("converged", False)
    ch = {"converged": bool(c),
          "cl_ok": bool(c and abs(design_pt["cl"] - spec["cl_target"]) <= spec["cl_tol"] + 1e-12),
          "cd_ok": bool(c and design_pt["cd"] <= spec["rho"] * cd_ref + 1e-12),
          "cm_ok": bool(c and abs(design_pt["cm"]) <= spec["cm_max"] + 1e-12),
          "off_converged": bool(co),
          "stall_margin_ok": bool(co and off_pt["cl"] >= spec["cl_target"] + spec["dcl_off"] - 1e-12),
          **geometry_ok(spec, props)}
    return all(ch.values()), ch


def draw_spec_raw(rng, tier):
    T = TIERS[tier]
    return {"tier": tier,
            "cl_target": round(float(rng.uniform(0.45, 0.85)), 2),
            "cl_tol": T["cl_tol"],
            "rho": round(float(rng.uniform(*T["rho"])), 2),
            "cm_max": round(round(float(rng.uniform(0.05, 0.10)) / 0.005) * 0.005, 3),
            "t_min": float(T_MINS[int(rng.integers(len(T_MINS)))]),
            "dcl_off": DCL_OFF, "r_le_min": R_LE_MIN, "off_dalpha": OFF_DA,
            "x_tmax_range": list(XT_RANGE)}


def public_spec(spec):
    return {k: spec[k] for k in ("cl_target", "cl_tol", "rho", "cm_max", "t_min", "dcl_off", "r_le_min",
                                 "off_dalpha", "x_tmax_range")}


def save_json(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path)
