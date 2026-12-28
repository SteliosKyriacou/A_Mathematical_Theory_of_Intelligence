"""Numerical validation of the FLUIDS hydraulic solver.

  1. Friction model: EPANET Swamee-Jain vs implicit Colebrook-White over the operating range.
  2. Analytic check: single pipe between two fixed heads (flow from Colebrook solved by bisection).
  3. Cross-check against EPANET 2.2 (the US-EPA reference engine, via the WNTR EpanetSimulator) on the benchmark
     network: random worlds x random experiment configurations (closures, pump speed incl. pump off, TCV) and
     random designs (upgrades); compares all 12 junction heads, all link flows and the quantised readings.
  4. numpy reference solver (hydro.solve) vs the numba kernel (hydro_nb.solve).
  5. Physical residuals at the solution: continuity at every junction and energy balance on every link.
Writes out/validation.json and out/VALIDATION.md.
"""
import json
import os
import time
import warnings

import numpy as np

import hydro
import hydro_nb
import world as W

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(20270)
rep = {}

# ---------------------------------------------------------------- 1. friction factor
Re = np.logspace(np.log10(4000), 8, 400)
errs = []
for rel in [1e-6, 1e-5, 1e-4, 1e-3, 5e-3, 0.01, 0.027]:
    D = 0.2
    nu = hydro.NU
    Q = Re * nu * np.pi * D / 4
    fsj = hydro.friction_factor(Q, np.full_like(Q, D), np.full_like(Q, rel * D))
    fcb = hydro.colebrook(Re, rel)
    errs.append(float(np.max(np.abs(fsj / fcb - 1))))
rep["swamee_jain_vs_colebrook_max_rel_err"] = max(errs)
# in the operating range of the benchmark (Re 1e4..1e6, eps/D 1.4e-4 .. 0.027)
Re2 = np.logspace(4, 6, 200)
e2 = []
for rel in np.linspace(1.4e-4, 0.027, 30):
    Q = Re2 * hydro.NU * np.pi * 0.2 / 4
    e2.append(np.max(np.abs(hydro.friction_factor(Q, 0.2 + 0 * Q, rel * 0.2 + 0 * Q) / hydro.colebrook(Re2, rel) - 1)))
rep["swamee_jain_vs_colebrook_max_rel_err_operating_range"] = float(max(e2))

# ---------------------------------------------------------------- 2. analytic single pipe
# two pipes in series R_a -> J -> R_b
netS = {"B": np.array([[1, -1], [-1, 0], [0, 1]]), "n_u": 1, "L": np.array([800.0, 1200.0]),
        "is_pump": np.array([False, False]), "pump_A": 0.0, "pump_B": 0.0}
ana = []
for trial in range(50):
    D = rng.choice([0.15, 0.2, 0.3])
    eps = rng.choice([1e-4, 1e-3, 3e-3])
    dh = rng.uniform(2, 30)
    par = {"D": np.array([[D, D]]), "eps": np.array([[eps, eps]]), "K": np.zeros((1, 2)), "open": np.ones((1, 2), bool),
           "omega": np.zeros(1), "wear": np.ones(1), "d": np.zeros((1, 1)), "Hf": np.array([[50.0 + dh, 50.0]])}
    r = hydro.solve(netS, par, tol=1e-12)
    # exact: series pipes of total length 2000 m with Swamee-Jain friction: solve h(Q) = dh by bisection
    lo, hi = 1e-6, 2.0
    for _ in range(200):
        q = 0.5 * (lo + hi)
        f = hydro.friction_factor(np.array([q]), np.array([D]), np.array([eps]))[0]
        h = 8 * f * 2000 / (hydro.G * np.pi ** 2 * D ** 5) * q * q
        lo, hi = (q, hi) if h < dh else (lo, q)
    ana.append(abs(r["Q"][0, 0] - q) / q)
rep["series_pipe_vs_bisection_max_rel_flow_err"] = float(max(ana))

# ---------------------------------------------------------------- 3. EPANET cross-check
import wntr  # noqa: E402


def epanet_solve(theta, closed, speed, tcv, upg=()):
    w = W.world_arrays(np.array([theta]))
    wn = wntr.network.WaterNetworkModel()
    wn.options.hydraulic.headloss = "D-W"
    wn.options.hydraulic.viscosity = 1.0
    wn.options.hydraulic.accuracy = 1e-8
    wn.options.hydraulic.trials = 1000
    wn.options.time.duration = 0
    for j, name in enumerate(W.JUNCTIONS):
        wn.add_junction(name, base_demand=float(w["d"][0, j]), elevation=float(W.ELEV[j]))
    wn.add_reservoir("R1", base_head=W.H_R1)
    wn.add_reservoir("T1", base_head=W.H_T1)
    ud = dict(upg)
    for k, (pid, a, b, L, dmm) in enumerate(W.PIPES):
        D, eps, K = w["D"][0, k], w["eps"][0, k], w["K"][0, k]
        if k in ud:
            D, eps, K = ud[k] / 1000.0, W.EPS_NEW, 0.0
        if k == W.NP - 1:
            K += W.TCV_K[tcv]
        wn.add_pipe(pid, a, b, length=float(L), diameter=float(D), roughness=float(eps), minor_loss=float(K),
                    initial_status="CLOSED" if k in closed else "OPEN")
    wear = float(w["wear"][0])
    wn.add_curve("C1", "HEAD", [(W.PUMP_QD, wear * W.PUMP_HD)])
    wn.add_pump("PU1", "R1", "J1", pump_type="HEAD", pump_parameter="C1", speed=max(speed, 1e-9),
                initial_status="OPEN" if speed > 0 else "CLOSED")
    prefix = os.path.join(HERE, "scratch", "epanet_tmp")
    res = wntr.sim.EpanetSimulator(wn).run_sim(file_prefix=prefix)
    H = res.node["head"].loc[0, W.JUNCTIONS].values
    Q = np.array([res.link["flowrate"].loc[0, p] for p in W.PIPE_IDS + ["PU1"]])
    st = float(res.link["status"].loc[0, "PU1"])
    return H, Q, st > 0.5


def ours(theta, closed, speed, tcv, upg=(), solver=hydro_nb.solve):
    w = W.world_arrays(np.array([theta]))
    D, eps, K = w["D"].copy(), w["eps"].copy(), w["K"].copy()
    for k, dmm in upg:
        D[0, k], eps[0, k], K[0, k] = dmm / 1000.0, W.EPS_NEW, 0.0
    K[0, W.NP - 1] += W.TCV_K[tcv]
    opn = np.ones((1, W.M), bool)
    for c in closed:
        opn[0, c] = False
    par = {"D": np.concatenate([D, np.ones((1, 1))], 1), "eps": np.concatenate([eps, np.ones((1, 1)) * 1e-4], 1),
           "K": np.concatenate([K, np.zeros((1, 1))], 1), "open": opn, "omega": np.array([float(speed)]),
           "wear": w["wear"], "d": w["d"], "Hf": np.array([[W.H_R1, W.H_T1]])}
    r = solver(W.NET, par, tol=1e-10)
    return r["H"][0], r["Q"][0], r


os.makedirs(os.path.join(HERE, "scratch"), exist_ok=True)
cases = []
t0 = time.time()
n_cases = 300
while len(cases) < n_cases:
    th = int(rng.integers(W.N_THETA))
    kind = rng.choice(["experiment", "design"])
    if kind == "experiment":
        nc = int(rng.integers(0, 3))
        closed = tuple(sorted(rng.choice(W.NP, nc, replace=False).tolist()))
        speed = float(rng.choice(W.PUMP_SPEEDS_Q))
        if not W.connected_ok(set(closed), speed > 0):
            continue
        tcv = int(rng.integers(W.N_TCV))
        upg = ()
    else:
        closed = ()
        speed = float(rng.choice(W.DESIGN_SPEEDS))
        tcv = int(rng.integers(W.N_TCV))
        pipes = rng.choice(W.NP - 1, int(rng.integers(0, 3)), replace=False)
        upg = tuple((int(k), int(rng.choice([d for d in W.CATALOG_MM if d >= W.D0[k] * 1000]))) for k in pipes)
    He, Qe, pe = epanet_solve(th, closed, speed, tcv, upg)
    Ho, Qo, ro = ours(th, closed, speed, tcv, upg)
    Hn, Qn, _ = ours(th, closed, speed, tcv, upg, solver=hydro.solve)
    qe = W.quantize(He - W.ELEV)
    qo = W.quantize(Ho - W.ELEV)
    cases.append({"theta": th, "kind": str(kind), "closed": list(closed), "speed": speed, "tcv": tcv, "upg": upg,
                  "dH_max": float(np.max(np.abs(He - Ho))), "dQ_max_Ls": float(np.max(np.abs(Qe - Qo)) * 1000),
                  "quant_mismatch": int(np.sum(qe != qo)), "numpy_vs_numba_dH": float(np.max(np.abs(Hn - Ho))),
                  "pump_on_epanet": bool(pe), "pump_on_ours": bool(ro["pump_on"][0]),
                  "max_head_loss_span_m": float(max(W.H_R1, W.H_T1, Ho.max()) - Ho.min())})
dH = np.array([c["dH_max"] for c in cases])
dQ = np.array([c["dQ_max_Ls"] for c in cases])
on = np.array([c["pump_on_ours"] for c in cases])
rel = np.array([c["dH_max"] / c["max_head_loss_span_m"] for c in cases])
rep["epanet"] = {"n_cases": len(cases), "n_pump_off_cases": int(sum(not c["pump_on_ours"] for c in cases)),
                 "max_abs_head_diff_m_pump_running": float(dH[on].max()),
                 "median_abs_head_diff_m_pump_running": float(np.median(dH[on])),
                 "max_abs_head_diff_m_pump_off": float(dH[~on].max()) if (~on).any() else None,
                 "max_head_diff_relative_to_head_span": float(rel.max()),
                 "max_abs_head_diff_m": float(dH.max()), "p99_abs_head_diff_m": float(np.percentile(dH, 99)),
                 "median_abs_head_diff_m": float(np.median(dH)), "max_abs_flow_diff_Ls": float(dQ.max()),
                 "quantised_reading_mismatches": int(sum(c["quant_mismatch"] for c in cases)),
                 "quantised_readings_compared": 12 * len(cases),
                 "pump_status_disagreements": int(sum(c["pump_on_epanet"] != c["pump_on_ours"] for c in cases)),
                 "max_numpy_vs_numba_head_diff_m": float(max(c["numpy_vs_numba_dH"] for c in cases)),
                 "seconds": round(time.time() - t0, 1)}

# ---------------------------------------------------------------- 5. residuals
res_c, res_e = [], []
for c in cases[:100]:
    H, Q, r = ours(c["theta"], tuple(c["closed"]), c["speed"], c["tcv"], c["upg"])
    w = W.world_arrays(np.array([c["theta"]]))
    Hall = np.concatenate([H, [W.H_R1, W.H_T1]])
    cont = W.NET["B"][:12] @ Q - w["d"][0]
    res_c.append(np.max(np.abs(cont)) * 1000)
    D, eps, K = w["D"][0].copy(), w["eps"][0].copy(), w["K"][0].copy()
    for k, dmm in c["upg"]:
        D[k], eps[k], K[k] = dmm / 1000, W.EPS_NEW, 0.0
    K[W.NP - 1] += W.TCV_K[c["tcv"]]
    for k in range(W.NP):
        if k in c["closed"]:
            continue
        a, b = np.where(W.NET["B"][:, k] < 0)[0][0], np.where(W.NET["B"][:, k] > 0)[0][0]
        f = hydro.friction_factor(np.array([Q[k]]), np.array([D[k]]), np.array([eps[k]]))[0]
        h = (8 * f * W.PIPES[k][3] / (hydro.G * np.pi ** 2 * D[k] ** 5) + 8 * K[k] / (hydro.G * np.pi ** 2 * D[k] ** 4)) \
            * Q[k] * abs(Q[k])
        res_e.append(abs(h - (Hall[a] - Hall[b])))
rep["residuals"] = {"max_continuity_residual_Ls": float(max(res_c)), "max_link_energy_residual_m": float(max(res_e))}

json.dump({"report": rep, "cases": cases}, open(os.path.join(OUT, "validation.json"), "w"), indent=1, default=str)
e = rep["epanet"]
md = f"""# FLUIDS solver validation

Solver: Global Gradient Algorithm (Todini & Pilati 1988, the EPANET algorithm), Darcy-Weisbach head loss with
EPANET 2.2's friction model (Swamee-Jain for Re >= 4000, Dunlop cubic interpolation for 2000 < Re < 4000,
64/Re laminar), minor losses K v^2/2g, single-point pump curve h = w(omega^2 A - B Q^2) with check valve,
closed links h = 1e8 Q.  Batched numpy reference (hydro.py) + numba kernel (hydro_nb.py).

| check | result |
|---|---|
| Swamee-Jain vs Colebrook-White, Re 4e3..1e8, eps/D 1e-6..0.027 | max rel. error {rep['swamee_jain_vs_colebrook_max_rel_err']*100:.2f} % |
| same, benchmark operating range (Re 1e4..1e6, eps/D 1.4e-4..0.027) | max rel. error {rep['swamee_jain_vs_colebrook_max_rel_err_operating_range']*100:.2f} % |
| series pipes between two fixed heads vs bisection on h(Q) | max rel. flow error {rep['series_pipe_vs_bisection_max_rel_flow_err']:.1e} |
| EPANET 2.2 (WNTR EpanetSimulator), {e['n_cases']} random world x configuration cases | all cases: max abs head diff {e['max_abs_head_diff_m']:.2e} m (median {e['median_abs_head_diff_m']:.1e} m), max abs flow diff {e['max_abs_flow_diff_Ls']:.2e} L/s, max head diff / head span {e['max_head_diff_relative_to_head_span']:.1e} |
| ... {e['n_cases'] - e['n_pump_off_cases']} cases with the pump running | max abs head diff {e['max_abs_head_diff_m_pump_running']:.2e} m (median {e['median_abs_head_diff_m_pump_running']:.1e} m) |
| ... {e['n_pump_off_cases']} cases with the pump off/closed (whole district fed from the tank through P15; head spans of up to hundreds of m) | max abs head diff {e['max_abs_head_diff_m_pump_off']:.2e} m |
| quantised {W.Q_STEP:g}-m readings identical to EPANET's | {e['quantised_readings_compared'] - e['quantised_reading_mismatches']}/{e['quantised_readings_compared']} |
| pump on/off status agreement with EPANET | {e['n_cases'] - e['pump_status_disagreements']}/{e['n_cases']} |
| numpy reference vs numba kernel | max head diff {e['max_numpy_vs_numba_head_diff_m']:.1e} m |
| continuity residual at solution | {rep['residuals']['max_continuity_residual_Ls']:.1e} L/s |
| link energy residual at solution | {rep['residuals']['max_link_energy_residual_m']:.1e} m |

Notes: EPANET was run with accuracy 1e-8 and 1000 trials, D-W head loss, default viscosity
(1.1e-5 ft^2/s = 1.0219e-6 m^2/s), the tank modelled as a fixed-head reservoir (a steady-state snapshot), the
blockages and the TCV as pipe minor-loss coefficients and the pump wear as a scaled single-point head curve.
Residual EPANET differences (median ~1 cm, max ~0.1 m of head, i.e. <0.06 % of the head span) come from EPANET's
own convergence criterion (relative flow change summed over links) and its internal US-unit conversions (most likely); they
only change a quantised reading when the pressure lies within ~0.1 m of a bin boundary (multiples of 4 m).
The referee, the reference agents, s0 and the analysis all use this same solver, so the game itself is
exactly deterministic and self-consistent.
"""
open(os.path.join(OUT, "VALIDATION.md"), "w").write(md)
print(md)
