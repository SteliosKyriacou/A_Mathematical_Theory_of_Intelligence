"""Shared definitions for the airfoil hidden-world family (grids, prior, table access, success test)."""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "out")
SECRETS = os.path.join(HERE, "secrets")
TABLE_JSONL = os.path.join(DATA, "xfoil_table.jsonl")
TABLE_NPZ = os.path.join(DATA, "xfoil_table.npz")

# ---------------- design space (NACA 4-digit, discretized) ----------------
M_VALUES = [0, 1, 2, 3, 4, 5]          # max camber, % chord
P_VALUES = [2, 4, 6]             # position of max camber, tenths of chord (ignored if m = 0)
T_VALUES = [10, 12, 14, 16, 18]        # max thickness, % chord
SHAPES = [(0, 0, t) for t in T_VALUES] + [(m, p, t) for m in M_VALUES[1:] for p in P_VALUES for t in T_VALUES]
SHAPE_INDEX = {s: i for i, s in enumerate(SHAPES)}


def code(s):
    m, p, t = s
    return f"{m:d}{(p if m else 0):d}{t:02d}"


# commanded angle (deg) — what the player sets
ACMD = np.round(np.arange(-2.0, 10.0 + 1e-9, 0.25), 2)       # 49 values
# ---------------- hidden world theta (uniform, independent) ----------------
DELTAS = np.round(np.arange(-3.0, 3.0 + 1e-9, 0.25), 2)      # installation angle offset (deg), 25 values
RES = [4.0e5, 1.0e6, 2.5e6]                                   # chord Reynolds number, 3 values
NCRITS = [4.0, 7.0, 10.0]                                     # e^N amplification ratio (free-stream turbulence)
FLOWS = [(re, nc) for re in RES for nc in NCRITS]              # 9 flow conditions
# true angle = commanded + delta, always on this grid:
ALPHA_GRID = np.round(np.arange(-5.0, 13.0 + 1e-9, 0.25), 2)  # 73 values
THETAS = [(d, f) for d in range(len(DELTAS)) for f in range(len(FLOWS))]  # indices; 225 worlds, uniform

# ---------------- quantization of experiment outputs ----------------
CL_Q, CL_LO, CL_HI = 0.05, -1.00, 2.00     # Cl rounded to nearest 0.05, clipped -> 61 levels
CD_Q, CD_HI = 0.0005, 0.0300               # Cd rounded to nearest 0.0005 in [0, 0.0300], >0.0300 -> "over"; 61+1
CM_Q, CM_LO, CM_HI = 0.01, -0.25, 0.10     # Cm rounded to nearest 0.01, clipped -> 36 levels
N_CL = int(round((CL_HI - CL_LO) / CL_Q)) + 1
N_CD = int(round(CD_HI / CD_Q)) + 1 + 1
N_CM = int(round((CM_HI - CM_LO) / CM_Q)) + 1
# which quantized quantities an experiment returns ("full" = Cl, Cd, Cm; "clcm" = Cl, Cm; "cl" = Cl only)
OBS_MODE = os.environ.get("AIRFOIL_OBS", "cl")  # deployed: Cl only
OBS_FIELDS = {"full": ("cl", "cd", "cm"), "clcm": ("cl", "cm"), "cl": ("cl",)}[OBS_MODE]
N_OUT = {"full": N_CL * N_CD * N_CM, "clcm": N_CL * N_CM, "cl": N_CL}[OBS_MODE] + 1  # +1: "not converged" symbol
LOG2_O = float(np.log2(N_OUT))
K_BUDGET = 6


def quantize(cl, cd, cm):
    """Returns the tuple of quantized OBS_FIELDS exactly as the referee reports them, or None if NC."""
    if cl is None or not np.isfinite(cl):
        return None
    clq = round(min(max(round(cl / CL_Q) * CL_Q, CL_LO), CL_HI), 2)
    cdq = "over" if cd > CD_HI + CD_Q / 2 else round(round(cd / CD_Q) * CD_Q, 4)
    cmq = round(min(max(round(cm / CM_Q) * CM_Q, CM_LO), CM_HI), 2)
    full = {"cl": clq, "cd": cdq, "cm": cmq}
    return tuple(full[k] for k in OBS_FIELDS)


def load_table():
    """Returns arrays CL, CD, CM of shape (n_shapes, n_flows, n_alpha) with NaN = no convergence."""
    z = np.load(TABLE_NPZ)
    return z["CL"], z["CD"], z["CM"]


def build_npz():
    ns, nf, na = len(SHAPES), len(FLOWS), len(ALPHA_GRID)
    CL = np.full((ns, nf, na), np.nan)
    CD = np.full((ns, nf, na), np.nan)
    CM = np.full((ns, nf, na), np.nan)
    aidx = {float(a): i for i, a in enumerate(ALPHA_GRID)}
    fidx = {f: i for i, f in enumerate(FLOWS)}
    seen = set()
    for line in open(TABLE_JSONL):
        r = json.loads(line)
        if tuple(r["shape"]) not in SHAPE_INDEX or (r["re"], r["ncrit"]) not in fidx:
            continue  # job from an earlier, larger pilot grid
        si = SHAPE_INDEX[tuple(r["shape"])]
        fi = fidx[(r["re"], r["ncrit"])]
        seen.add((si, fi))
        for a, v in r["polar"].items():
            ai = aidx.get(float(a))
            if ai is not None:
                CL[si, fi, ai], CD[si, fi, ai], CM[si, fi, ai] = v[0], v[1], v[2]
    assert len(seen) == ns * nf, f"table incomplete: {len(seen)}/{ns * nf}"
    np.savez_compressed(TABLE_NPZ, CL=CL, CD=CD, CM=CM)
    return CL, CD, CM


def success_arrays(task, CL, CD, CM):
    """Boolean array S[shape, acmd, theta] for a task spec dict (Cl_target, cl_tol, cd_max, cm_max, t_min)."""
    ns, na, nt = len(SHAPES), len(ACMD), len(THETAS)
    S = np.zeros((ns, na, len(DELTAS), len(FLOWS)), dtype=bool)
    tok = np.array([s[2] >= task["t_min"] for s in SHAPES])
    a0 = int(np.where(ALPHA_GRID == ACMD[0])[0][0])
    for di, d in enumerate(DELTAS):
        off = a0 + int(round(d / 0.25))
        sl = slice(off, off + na)
        cl, cd, cm = CL[:, :, sl], CD[:, :, sl], CM[:, :, sl]  # (ns, nf, na)
        with np.errstate(invalid="ignore"):
            ok = (np.abs(cl - task["cl_target"]) <= task["cl_tol"] + 1e-12) & (cd <= task["cd_max"]) & \
                 (np.abs(cm) <= task["cm_max"]) & np.isfinite(cl)
        ok &= tok[:, None, None]
        S[:, :, di, :] = np.transpose(ok, (0, 2, 1))
    return S.reshape(ns, na, nt)  # theta index = di*len(FLOWS)+fi, matches THETAS order
