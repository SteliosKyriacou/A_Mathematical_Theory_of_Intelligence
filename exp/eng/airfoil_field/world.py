"""World, physics and specification of the P2e family: HYDROFOIL SECTION DESIGN for a foiling craft's main wing
under hidden operating conditions ('airfoil_field').

APPLICATION.  The main wing of a hydrofoil craft (foiling sail / motor boat) carries the craft's weight share W'
(N per metre of span) at cruise speed; the section (chord c, public per task) must lift that load at minimum drag
without cavitating, trim with the stabiliser sized for the incumbent section, lift the same load at the take-off
speed after the craft pitches up, and be buildable (spar depth, trailing-edge thickness, LE radius).

HIDDEN WORLD theta (per task; published prior, independent uniforms):
  eps   ~ U[-0.10, 0.10]     actual cruise speed V = V_nom (1 + eps)            (sea state / load / propulsion)
  h     ~ U[0.40, 1.20] m    submergence depth of the wing at cruise           (ride height, waves)
  T     ~ U[5, 28] degC      water temperature -> rho(T), nu(T), p_v(T)
  Ncrit ~ U[2, 9]            e^N amplification ratio (inflow turbulence / sea state; 9 = very quiet water)
  delta ~ U[-1.5, 1.5] deg   installation / trim incidence offset (the section sees alpha + delta)
DERIVED: Re = V c / nu(T);  q = 1/2 rho V^2;  sigma = (p_atm + rho g h - p_v(T)) / q  (cavitation number);
  Re_to = V_to c / nu(T) at the PUBLIC take-off speed V_to = 0.70 V_nom (spec field v_to).
Water properties (fresh water; standard correlations): rho(T) (Tanaka et al. 2001 / Thiesen), mu(T) =
  2.414e-5 * 10^(247.8 / (T + 133.15)) Pa s (Vogel), p_v(T) = 610.94 exp(17.625 T / (T + 243.04)) Pa (Magnus);
  p_atm = 101325 Pa, g = 9.81 m/s^2.

SIMULATOR: XFOIL 6.99, incompressible viscous (xf2.py canonical protocol), flow (Re, Ncrit), incidence alpha + delta.

SPECIFICATION (public per task; ALL must hold in the true world):
  cruise point (incidence alpha + delta, Re, Ncrit):
    1. converged;
    2. lift: |Cl q c - W'| <= LIFT_TOL W'                        (i.e. Cl within +-4 % of Cl_req = W' / (q c));
    3. drag: Cd <= RHO_D * Cd_ref (RHO_D = 0.95), Cd_ref = drag of the PUBLIC reference section (NACA 63-412
       fitted in this parameterisation) at Cl = Cl_req in the same true flow (Re, Ncrit)   (a new section must beat
       the incumbent by 5 % in cruise drag to be worth retooling);
    4. cavitation: Cp_min >= -sigma / CAV_MARGIN                 (15 % margin on inception);
    5. trim: |Cm| <= cm_max = |Cm of the reference at Cl_nom in the nominal flow| + 0.01 (stabiliser sized for
       the reference section);
  take-off point (incidence alpha + delta + DA_TO, Re_to, Ncrit; the craft pitches up by DA_TO = 6 deg, typical of
     a ride-height-controlled foil at take-off; with 4 deg the take-off lift Cl_req (v_nom/v_to)^2 is unreachable
     for Cl_req > ~0.3):
    6. converged and Cl q_to c >= W' (with q_to = 1/2 rho V_to^2);
    7. no stall: the point at incidence + DA_STALL = 1.5 deg further converges with a HIGHER Cl;
  geometry:
    8. thickness at the spar station x = 0.35: t(0.35) >= t_spar (task: from the spar bending requirement);
    9. trailing-edge thickness for manufacturing: t(0.95) >= 1.0 mm / c;
   10. leading-edge radius r_le >= 0.005 c (cavitation / ventilation tolerance at gusts).
Spec prior (per task): c ~ U[0.12, 0.25] m (0.01), V_nom ~ U[9, 15] m/s (0.1), Cl_nom ~ U[0.25, 0.45] (0.01)
  -> W' = Cl_nom * 1/2 * rho(15 C) * V_nom^2 * c (rounded to 1 N/m), t_spar ~ U{0.09, 0.10, 0.11}.
  The thresholds follow from the application (no tuning to a target success rate); s0 and the reference successes
  are reported as they come out (README).
"""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "out")
FIGS = os.path.join(HERE, "figs")
SECRETS = os.path.join(HERE, "secrets")

P_ATM = 101325.0
G = 9.81
PRIOR = {"eps": (-0.10, 0.10), "h": (0.40, 1.20), "T": (5.0, 28.0), "ncrit": (2.0, 9.0), "delta": (-1.5, 1.5)}
WKEYS = list(PRIOR)
V_TO_FRAC = 0.70
DA_TO = 6.0
DA_STALL = 1.5
LIFT_TOL = 0.04
RHO_D = 0.95
CAV_MARGIN = 1.15
CM_TOL = 0.01
TE_MIN_M = 0.001
X_TE = 0.95
X_SPAR = 0.35
R_LE_MIN = 0.005
T_REF_C = 15.0
NCRIT_NOM = 5.5
SPEC_PRIOR = {"chord": (0.12, 0.25), "v_nom": (9.0, 15.0), "cl_nom": (0.25, 0.45), "t_spar": [0.09, 0.10, 0.11]}


def rho_w(T):
    return 1000.0 * (1 - (T + 288.9414) / (508929.2 * (T + 68.12963)) * (T - 3.9863) ** 2)


def mu_w(T):
    return 2.414e-5 * 10 ** (247.8 / (T + 133.15))


def nu_w(T):
    return mu_w(T) / rho_w(T)


def pv_w(T):
    return 610.94 * math.exp(17.625 * T / (T + 243.04))


def derived(spec, w):
    """Flow quantities of world w (dict eps, h, T, ncrit, delta) for spec."""
    V = spec["v_nom"] * (1 + w["eps"])
    rho, nu = rho_w(w["T"]), nu_w(w["T"])
    q = 0.5 * rho * V * V
    vto = spec.get("v_to", V_TO_FRAC * spec["v_nom"])
    qto = 0.5 * rho * vto * vto
    return {"V": V, "re": V * spec["chord"] / nu, "re_to": vto * spec["chord"] / nu, "rho": rho, "nu": nu,
            "q": q, "q_to": qto, "sigma": (P_ATM + rho * G * w["h"] - pv_w(w["T"])) / q,
            "cl_req": spec["lift_per_span"] / (q * spec["chord"]),
            "cl_req_to": spec["lift_per_span"] / (qto * spec["chord"]), "ncrit": w["ncrit"], "delta": w["delta"]}


def sample_worlds(rng, n):
    return [{k: float(rng.uniform(*PRIOR[k])) for k in WKEYS} for _ in range(n)]


def world_array(ws):
    return np.array([[w[k] for k in WKEYS] for w in ws])


# ---------------- information-accounting resolution (discretised world for the theory) ----------------
RESOLUTION = {"eps": 0.02, "h": 0.10, "T": 2.5, "ncrit": 1.0, "delta": 0.25}


def n_cells():
    return int(np.prod([round((PRIOR[k][1] - PRIOR[k][0]) / RESOLUTION[k]) for k in WKEYS]))


def cell_index(W):
    """W: (n,5) array in WKEYS order -> flat cell index on the RESOLUTION grid."""
    idx = 0
    for j, k in enumerate(WKEYS):
        nk = round((PRIOR[k][1] - PRIOR[k][0]) / RESOLUTION[k])
        ik = np.clip(((W[:, j] - PRIOR[k][0]) / RESOLUTION[k]).astype(int), 0, nk - 1)
        idx = idx * nk + ik
    return idx


# ---------------- spec ----------------
def draw_spec_raw(rng):
    c = round(float(rng.uniform(*SPEC_PRIOR["chord"])), 2)
    v = round(float(rng.uniform(*SPEC_PRIOR["v_nom"])), 1)
    cl = round(float(rng.uniform(*SPEC_PRIOR["cl_nom"])), 2)
    lp = round(cl * 0.5 * rho_w(T_REF_C) * v * v * c)
    return {"chord": c, "v_nom": v, "cl_nom": cl, "lift_per_span": float(lp),
            "t_spar": float(SPEC_PRIOR["t_spar"][int(rng.integers(3))]), "x_spar": X_SPAR,
            "te_min": round(TE_MIN_M / c, 5), "x_te": X_TE, "r_le_min": R_LE_MIN, "lift_tol": LIFT_TOL,
            "rho_d": RHO_D, "cav_margin": CAV_MARGIN, "v_to": round(V_TO_FRAC * v, 3), "da_to": DA_TO,
            "da_stall": DA_STALL}


def public_spec(spec):
    keys = ["chord", "v_nom", "cl_nom", "lift_per_span", "t_spar", "x_spar", "te_min", "x_te", "r_le_min",
            "lift_tol", "rho_d", "cav_margin", "cm_max", "v_to", "da_to", "da_stall"]
    return {k: spec[k] for k in keys if k in spec}


def geometry_checks(spec, v):
    import geom
    t_sp = 2 * float(geom.half_thickness(v, np.array([spec["x_spar"]]))[0])
    t_te = 2 * float(geom.half_thickness(v, np.array([spec["x_te"]]))[0])
    r_le = geom.props(v)["r_le"]
    return ({"spar_ok": t_sp >= spec["t_spar"] - 1e-12, "te_ok": t_te >= spec["te_min"] - 1e-12,
             "rle_ok": r_le >= spec["r_le_min"] - 1e-12},
            {"t_spar_actual": t_sp, "t_te_actual": t_te, "r_le": r_le})


def check(spec, d, cruise, to, stall, cd_ref, geo_ok):
    """d: derived(spec, w); cruise/to/stall: evaluation dicts (converged, cl, cd, cm, cp_min).  -> (ok, checks)."""
    c = bool(cruise.get("converged"))
    ch = {"cruise_converged": c,
          "lift_ok": bool(c and abs(cruise["cl"] - d["cl_req"]) <= spec["lift_tol"] * d["cl_req"] + 1e-12),
          "drag_ok": bool(c and math.isfinite(cd_ref) and cruise["cd"] <= spec["rho_d"] * cd_ref + 1e-12),
          "cavitation_ok": bool(c and cruise["cp_min"] >= -d["sigma"] / spec["cav_margin"] - 1e-12),
          "trim_ok": bool(c and abs(cruise["cm"]) <= spec["cm_max"] + 1e-12),
          "takeoff_lift_ok": bool(to.get("converged") and to["cl"] >= d["cl_req_to"] - 1e-12),
          "no_stall_ok": bool(to.get("converged") and stall.get("converged") and stall["cl"] > to["cl"]),
          **geo_ok}
    return all(ch.values()), ch


def save_json(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path)


if __name__ == "__main__":
    for T in (5, 15, 20, 28):
        print(T, round(rho_w(T), 2), "%.3e" % nu_w(T), round(pv_w(T), 1))
    print("cells", n_cells(), "bits %.2f" % math.log2(n_cells()))
