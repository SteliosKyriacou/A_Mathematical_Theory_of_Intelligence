"""FLUIDS family: fixed benchmark network, hidden-world prior, experiments, designs and grading.

Network "Kastri district" (fixed; SI units).  Junctions J1..J8 form two looped main rows (A: J1-J4, B: J5-J8)
with four cross-connections; J9..J12 are branch ends below J5..J8.  A source reservoir R1 (fixed head) feeds a
variable-speed pump PU1 into J1; an elevated tank T1 (fixed level) is connected to J4 through the tank main P15,
which carries a throttle control valve (TCV).
"""
import itertools

import numpy as np

import hydro
import hydro_nb

SOLVER = hydro_nb.solve      # hydro.solve is the numpy reference implementation (identical results)

# ----------------------------------------------------------------------------- network
JUNCTIONS = [f"J{i}" for i in range(1, 13)]
ELEV = np.array([20, 18, 16, 14,      # J1..J4   (main row A)
                 19, 17, 15, 13,      # J5..J8   (main row B)
                 17, 15, 13, 11], float)   # J9..J12  (branch ends below J5..J8)
BASE_DEMAND_LPS = np.array([8, 12, 12, 10,
                            12, 12, 12, 10,
                            14, 18, 16, 12], float)   # J10 and J11 are the two large customers (x theta)
BIG = (9, 10)                      # indices of the large customers J10, J11
FIXED = ["R1", "T1"]
H_R1 = 15.0       # source reservoir level (head, m)
H_T1 = 42.0       # tank water level (head, m)

# pipes: (id, from, to, length m, diameter mm)
PIPES = [
    ("P1", "J1", "J2", 600, 300), ("P2", "J2", "J3", 600, 250), ("P3", "J3", "J4", 600, 250),
    ("P4", "J5", "J6", 600, 250), ("P5", "J6", "J7", 600, 200), ("P6", "J7", "J8", 600, 200),
    ("P7", "J1", "J5", 600, 300), ("P8", "J4", "J8", 600, 200), ("P9", "J2", "J6", 600, 200),
    ("P10", "J3", "J7", 600, 200),
    ("P11", "J5", "J9", 500, 200), ("P12", "J6", "J10", 500, 200), ("P13", "J7", "J11", 500, 150),
    ("P14", "J8", "J12", 500, 150),
    ("P15", "J4", "T1", 400, 300),
]
PIPE_IDS = [p[0] for p in PIPES]
NP = len(PIPES)                    # 15 pipes; P15 = tank main (carries the TCV)
PUMP = ("PU1", "R1", "J1")
PUMP_HD, PUMP_QD = 34.0, 0.170     # single-point design: 34 m at 170 L/s (A = 4/3 Hd, B = Hd/(3 Qd^2))
PUMP_A = 4.0 / 3.0 * PUMP_HD
PUMP_B = PUMP_HD / (3.0 * PUMP_QD ** 2)
EPS_TANK_LINE = 0.1e-3             # the tank main is a newer steel pipe (its roughness is known)
NODES = JUNCTIONS + FIXED
NIDX = {n: i for i, n in enumerate(NODES)}
M = NP + 1                         # links: pipes + pump (last index)


def _incidence():
    B = np.zeros((len(NODES), M), int)
    for k, (_, a, b, _, _) in enumerate(PIPES):
        B[NIDX[a], k] -= 1
        B[NIDX[b], k] += 1
    B[NIDX["R1"], NP] -= 1
    B[NIDX["J1"], NP] += 1
    return B


NET = {"B": _incidence(), "n_u": 12, "L": np.array([p[3] for p in PIPES] + [1.0], float),
       "is_pump": np.array([False] * NP + [True]), "pump_A": PUMP_A, "pump_B": PUMP_B}
D0 = np.array([p[4] for p in PIPES], float) / 1000.0

# TCV on the tank main: setting s -> minor-loss coefficient added on that pipe
TCV_K = np.array([0.0, 2.0, 5.0, 10.0, 20.0, 40.0, 80.0, 150.0, 300.0, 600.0])
N_TCV = len(TCV_K)

# ----------------------------------------------------------------------------- hidden-world prior
# theta = (blocked pipe pair, severity of each, roughness class of the old pipes, two large-customer demand
#          multipliers, pump wear, district demand factor); all factors independent and uniform.
BLOCK_PIPES = list(range(NP - 1))                     # P1..P14 can be blocked (not the newer tank main)
BLOCK_PAIRS = list(itertools.combinations(BLOCK_PIPES, 2))   # 91 unordered pairs
SEV_K = np.array([150.0, 1200.0])                     # blockage = local loss coefficient (moderate, severe)
ROUGH_MM = np.array([0.5, 1.5, 4.0])                  # roughness class of the old cast-iron pipes P1..P14
MULT = np.array([0.6, 0.85, 1.1, 1.35, 1.6])          # demand multiplier for each of J10 and J11
WEAR = np.array([1.0, 0.93])                          # pump head factor (new / worn impeller)
GDEM = np.array([0.9, 1.0, 1.1])                      # district-wide demand factor (all junctions)
FNAMES = ["pair", "sev1", "sev2", "rough", "mA", "mB", "wear", "gdem"]
FACTORS = [len(BLOCK_PAIRS), 2, 2, len(ROUGH_MM), len(MULT), len(MULT), len(WEAR), len(GDEM)]
N_THETA = int(np.prod(FACTORS))                       # 91*2*2*3*5*5*2*3 = 163,800 equiprobable worlds


def decode(idx):
    """theta index (array) -> dict of factor index arrays."""
    idx = np.asarray(idx)
    out = {}
    rem = idx.copy()
    for name, n in zip(FNAMES[::-1], FACTORS[::-1]):
        out[name] = rem % n
        rem = rem // n
    return out


def encode(f):
    idx = 0
    for name, n in zip(FNAMES, FACTORS):
        idx = idx * n + np.asarray(f[name])
    return idx


def theta_summary(i):
    f = {k: int(v) for k, v in decode(i).items()}
    a, b = BLOCK_PAIRS[f["pair"]]
    sev = ["moderate", "severe"]
    return {"theta_index": int(i),
            "blocked": {PIPE_IDS[a]: sev[f["sev1"]], PIPE_IDS[b]: sev[f["sev2"]]},
            "blockage_K": {PIPE_IDS[a]: float(SEV_K[f["sev1"]]), PIPE_IDS[b]: float(SEV_K[f["sev2"]])},
            "old_pipe_roughness_mm": float(ROUGH_MM[f["rough"]]),
            f"demand_multiplier_{JUNCTIONS[BIG[0]]}": float(MULT[f["mA"]]),
            f"demand_multiplier_{JUNCTIONS[BIG[1]]}": float(MULT[f["mB"]]),
            "pump_wear_factor": float(WEAR[f["wear"]]), "district_demand_factor": float(GDEM[f["gdem"]])}


def world_arrays(idx):
    """Per-world physical arrays (no design applied): D, eps, K (S,NP), demand (S,12) m3/s, wear (S,)."""
    f = decode(np.atleast_1d(idx))
    S = len(f["pair"])
    pairs = np.array(BLOCK_PAIRS)[f["pair"]]
    K = np.zeros((S, NP))
    K[np.arange(S), pairs[:, 0]] = SEV_K[f["sev1"]]
    K[np.arange(S), pairs[:, 1]] = SEV_K[f["sev2"]]
    eps = np.repeat((ROUGH_MM[f["rough"]] / 1000.0)[:, None], NP, 1)
    eps[:, NP - 1] = EPS_TANK_LINE
    D = np.repeat(D0[None], S, 0)
    dem = np.repeat(BASE_DEMAND_LPS[None], S, 0)
    dem[:, BIG[0]] *= MULT[f["mA"]]
    dem[:, BIG[1]] *= MULT[f["mB"]]
    dem *= GDEM[f["gdem"]][:, None]
    return {"D": D, "eps": eps, "K": K, "d": dem / 1000.0, "wear": WEAR[f["wear"]]}


# ----------------------------------------------------------------------------- experiments
PUMP_SPEEDS_Q = [0.0, 0.8, 0.85, 0.9, 0.95, 1.0, 1.05, 1.1, 1.15, 1.2]   # allowed pump speeds in experiments
Q_STEP = 4.0          # pressure gauge bin width, m
Q_LEVELS = 16         # readings 0..15: reading k <=> 4k <= p < 4k+4 (p<0 -> 0, p>=64 -> 15)
MAX_CLOSED = 2


def connected_ok(closed, pump_on):
    """Every junction must stay connected to a source (R1 via running pump, or T1) through open links."""
    adj = {n: set() for n in NODES}
    for k, (_, a, b, _, _) in enumerate(PIPES):
        if k in closed:
            continue
        adj[a].add(b)
        adj[b].add(a)
    if pump_on:
        adj["R1"].add("J1")
        adj["J1"].add("R1")
    seen, stack = {"T1", "R1"}, ["T1", "R1"]
    while stack:
        n = stack.pop()
        for m in adj[n]:
            if m not in seen:
                seen.add(m)
                stack.append(m)
    return all(j in seen for j in JUNCTIONS)


def parse_query(q):
    """Validate experiment parameters -> (closed tuple, speed, tcv, node index) or raise ValueError."""
    closed = q.get("close", [])
    if not isinstance(closed, list) or len(closed) > MAX_CLOSED:
        raise ValueError(f"'close' must be a list of at most {MAX_CLOSED} pipe ids")
    ci = []
    for c in closed:
        if c not in PIPE_IDS:
            raise ValueError(f"unknown pipe id {c!r}")
        ci.append(PIPE_IDS.index(c))
    if len(set(ci)) != len(ci):
        raise ValueError("duplicate pipe in 'close'")
    try:
        sp = float(q.get("pump_speed"))
    except (TypeError, ValueError):
        raise ValueError("'pump_speed' must be one of " + str(PUMP_SPEEDS_Q))
    match = [s for s in PUMP_SPEEDS_Q if abs(s - sp) < 1e-9]
    if not match:
        raise ValueError("'pump_speed' must be one of " + str(PUMP_SPEEDS_Q))
    tcv = q.get("tcv")
    if not isinstance(tcv, int) or isinstance(tcv, bool) or not 0 <= tcv < N_TCV:
        raise ValueError(f"'tcv' must be an integer 0..{N_TCV - 1}")
    node = q.get("node")
    if node not in JUNCTIONS:
        raise ValueError("'node' must be one of J1..J12")
    if not connected_ok(set(ci), match[0] > 0):
        raise ValueError("this valve configuration disconnects some junction from every source")
    return tuple(sorted(ci)), match[0], tcv, JUNCTIONS.index(node)


def quantize(p):
    return np.clip(np.floor(p / Q_STEP), 0, Q_LEVELS - 1).astype(int)


def run_experiment(idx, closed, speed, tcv):
    """Solve current (un-upgraded) network for worlds idx under an experiment configuration.
    Returns pressures (S,12) in m."""
    w = world_arrays(idx)
    S = len(w["wear"])
    opn = np.ones((S, M), bool)
    for c in closed:
        opn[:, c] = False
    K = w["K"].copy()
    K[:, NP - 1] += TCV_K[tcv]
    par = {"D": np.concatenate([w["D"], np.ones((S, 1))], 1),
           "eps": np.concatenate([w["eps"], np.ones((S, 1)) * 1e-4], 1),
           "K": np.concatenate([K, np.zeros((S, 1))], 1), "open": opn,
           "omega": np.full(S, speed), "wear": w["wear"], "d": w["d"],
           "Hf": np.repeat(np.array([[H_R1, H_T1]]), S, 0)}
    r = SOLVER(NET, par)
    return r["H"] - ELEV[None], r


def run_experiments_multi(idx, configs):
    """Pressures (n_cfg, S, 12) for every experiment configuration (closed, speed, tcv) on worlds idx, solved
    in a single batched call."""
    idx = np.asarray(idx)
    S, nc = len(idx), len(configs)
    w = world_arrays(idx)
    opn = np.ones((nc, S, M), bool)
    K = np.repeat(w["K"][None], nc, 0)
    om = np.zeros((nc, S))
    for i, (closed, speed, tcv) in enumerate(configs):
        for c in closed:
            opn[i, :, c] = False
        K[i, :, NP - 1] += TCV_K[tcv]
        om[i] = speed
    rep = lambda a: np.tile(a, (nc,) + (1,) * (a.ndim - 1))  # noqa: E731
    par = {"D": rep(np.concatenate([w["D"], np.ones((S, 1))], 1)),
           "eps": rep(np.concatenate([w["eps"], np.ones((S, 1)) * 1e-4], 1)),
           "K": np.concatenate([K.reshape(nc * S, NP), np.zeros((nc * S, 1))], 1),
           "open": opn.reshape(nc * S, M), "omega": om.reshape(-1), "wear": rep(w["wear"]), "d": rep(w["d"]),
           "Hf": np.repeat(np.array([[H_R1, H_T1]]), nc * S, 0)}
    r = SOLVER(NET, par)
    return (r["H"] - ELEV[None]).reshape(nc, S, 12)


def observe(idx, closed, speed, tcv, node):
    p, _ = run_experiment(idx, closed, speed, tcv)
    return quantize(p[:, node])


# ----------------------------------------------------------------------------- designs
CATALOG_MM = [200, 250, 300, 350]
CATALOG_COST = {200: 160.0, 250: 210.0, 300: 270.0, 350: 340.0}   # EUR per metre installed
EPS_NEW = 0.05e-3                                                  # new ductile-iron pipe roughness
BUDGET = 330_000.0
MAX_UPGRADES = 2
N_DESIGN_TCV = 1                # in the graded operating point the TCV is fully open (setting 0); it is a test valve
DESIGN_SPEEDS = np.round(np.arange(0.80, 1.2001, 0.01), 2)         # 41 speeds
P_MIN, P_MAX = 22.0, 32.0       # m, required pressure window at every junction
Q_TANK_MIN, Q_TANK_MAX = 0.012, 0.016    # m3/s, required tank filling flow (into T1 through the tank main P15)


def upgrade_cost(upg):
    return sum(PIPES[k][3] * CATALOG_COST[dmm] for k, dmm in upg)


def parse_design(q):
    upg = q.get("upgrades", [])
    if not isinstance(upg, list):
        raise ValueError("'upgrades' must be a list of {pipe, diameter_mm}")
    out = []
    for u in upg:
        if not isinstance(u, dict) or u.get("pipe") not in PIPE_IDS[:NP - 1]:
            raise ValueError(f"each upgrade needs 'pipe' in P1..P{NP - 1}")
        if u.get("diameter_mm") not in CATALOG_MM:
            raise ValueError(f"'diameter_mm' must be one of {CATALOG_MM}")
        k = PIPE_IDS.index(u["pipe"])
        if u["diameter_mm"] < PIPES[k][4]:
            raise ValueError(f"{u['pipe']}: the new diameter must be >= the existing {PIPES[k][4]} mm")
        out.append((k, int(u["diameter_mm"])))
    if len(out) > MAX_UPGRADES:
        raise ValueError(f"at most {MAX_UPGRADES} pipes may be replaced")
    if len({k for k, _ in out}) != len(out):
        raise ValueError("a pipe may be upgraded at most once")
    if upgrade_cost(out) > BUDGET + 1e-6:
        raise ValueError(f"upgrade cost {upgrade_cost(out):.0f} exceeds budget {BUDGET:.0f}")
    try:
        sp = round(float(q.get("pump_speed")), 2)
    except (TypeError, ValueError):
        raise ValueError("'pump_speed' must be a number 0.80..1.20 in steps of 0.01")
    if not np.any(np.abs(DESIGN_SPEEDS - float(q.get("pump_speed"))) < 1e-9):
        raise ValueError("'pump_speed' must be 0.80..1.20 in steps of 0.01")
    extra = set(q) - {"task", "player", "upgrades", "pump_speed"}
    if extra:
        raise ValueError(f"unknown design fields {sorted(extra)}; a design is 'upgrades' + 'pump_speed'")
    return tuple(sorted(out)), sp, 0


def evaluate_batch(idx, upd, speed, tcv):
    """Fully vectorised grading.  idx (S,) world indices; upd (S,NP) upgrade diameter in mm (0 = keep pipe);
    speed (S,) pump speed; tcv (S,) TCV setting.  Returns (success (S,), pmin, pmax, q_tank, pressures)."""
    idx = np.asarray(idx)
    S = len(idx)
    w = world_arrays(idx)
    upd = np.asarray(upd, float)
    up = upd > 0
    D = np.where(up, upd / 1000.0, w["D"])
    eps = np.where(up, EPS_NEW, w["eps"])
    K = np.where(up, 0.0, w["K"])
    K[:, NP - 1] += TCV_K[np.asarray(tcv, int)]
    par = {"D": np.concatenate([D, np.ones((S, 1))], 1),
           "eps": np.concatenate([eps, np.ones((S, 1)) * 1e-4], 1),
           "K": np.concatenate([K, np.zeros((S, 1))], 1), "open": np.ones((S, M), bool),
           "omega": np.broadcast_to(np.asarray(speed, float), (S,)).copy(), "wear": w["wear"], "d": w["d"],
           "Hf": np.repeat(np.array([[H_R1, H_T1]]), S, 0)}
    r = SOLVER(NET, par)
    p = r["H"] - ELEV[None]
    qt = r["Q"][:, NP - 1]
    ok = (p.min(1) >= P_MIN) & (p.max(1) <= P_MAX) & (qt >= Q_TANK_MIN) & (qt <= Q_TANK_MAX) & r["conv"]
    return ok, p.min(1), p.max(1), qt, p


def evaluate_grid(idx, upd, speeds, tcvs):
    """Success flags (S, len(speeds), len(tcvs)) for items (world idx[s], upgrade vector upd[s]) over a grid of
    pump speeds x TCV settings (numba kernel with warm starts; same criteria as evaluate_batch)."""
    idx = np.asarray(idx)
    S = len(idx)
    w = world_arrays(idx)
    upd = np.asarray(upd, float)
    up = upd > 0
    D = np.where(up, upd / 1000.0, w["D"])
    eps = np.where(up, EPS_NEW, w["eps"])
    K = np.where(up, 0.0, w["K"])
    par = {"D": np.concatenate([D, np.ones((S, 1))], 1),
           "eps": np.concatenate([eps, np.ones((S, 1)) * 1e-4], 1),
           "K": np.concatenate([K, np.zeros((S, 1))], 1), "wear": w["wear"], "d": w["d"],
           "Hf": np.repeat(np.array([[H_R1, H_T1]]), S, 0)}
    return hydro_nb.solve_grid(NET, par, np.asarray(speeds, float), TCV_K[np.asarray(tcvs, int)], NP - 1, ELEV,
                               (P_MIN, P_MAX, Q_TANK_MIN, Q_TANK_MAX))


def upgrade_vector(upg):
    v = np.zeros(NP)
    for k, dmm in upg:
        v[k] = dmm
    return v


def evaluate_design(idx, upg, speed, tcv):
    """Grade one design on worlds idx. Returns (success bool (S,), metrics dict of arrays)."""
    idx = np.atleast_1d(idx)
    S = len(idx)
    ok, pmn, pmx, qt, p = evaluate_batch(idx, np.repeat(upgrade_vector(upg)[None], S, 0), np.full(S, speed),
                                         np.full(S, tcv, int))
    return ok, {"pmin": pmn, "pmax": pmx, "q_tank": qt, "pressures": p}
