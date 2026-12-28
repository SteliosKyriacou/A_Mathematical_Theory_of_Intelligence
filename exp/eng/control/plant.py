"""Control-engineering family: plant prior, exact plant responses, quantized experiments, designs.

Plant (SISO, stable, positive DC gain k):
    G(s) = k * N(s) * exp(-tau s) / ((T1 s + 1)(T2 s + 1)) * R(s)
    N(s) = 1 - s/z            if the instance has a right-half-plane zero (flag rhp), else 1
    R(s) = wr^2/(s^2 + 2 zr wr s + wr^2)   if the instance has a lightly damped resonance (flag res), else 1
Prior (independent): see PRIOR below; tau is rounded to 0.01 s. Final prior = base prior conditioned on
"design-feasible" (some design of the reference grid DESIGN_GRID meets all specs on the plant).
"""
import math
import numpy as np
from scipy.linalg import expm

SEED_BASE = 2027
FAMILY_OFFSET = 300          # control family -> task seed = 2027 + 300 + task number
N_TASKS = 20
K_BUDGET = 10                # experiments per task

PRIOR = dict(
    k=(0.1, 10.0),           # DC gain, log-uniform
    T1=(0.5, 20.0),          # dominant time constant [s], log-uniform
    r2=(0.05, 0.5),          # T2 = r2*T1, r2 log-uniform
    tau=(0.05, 2.0),         # transport delay [s], log-uniform, rounded to 0.01 s
    p_res=0.3,               # P(resonance)
    wr=(0.5, 5.0),           # resonance natural frequency [rad/s], log-uniform
    zr=(0.03, 0.3),          # resonance damping ratio, log-uniform
    p_rhp=0.25,              # P(right-half-plane zero), independent of resonance
    z=(0.2, 2.0),            # RHP zero location [rad/s], log-uniform
)

# ---- specs / simulation (the referee's success test) ----
SPEC = dict(alpha=1.5,       # settling bound Ts(theta) = alpha * T*(theta) (rounded up to 0.1 s)
            OS=0.10,         # max overshoot (fraction of final value 1)
            band=0.02,       # settling band
            T_H=300.0,       # simulation horizon [s]
            Tstar_max=100.0, # prior conditioned on T*(theta) <= Tstar_max
            GM_dB=6.0, PM_deg=45.0)
DT = 0.01                    # simulation step [s]
W_MIN, W_MAX, N_W = 1e-3, 1e3, 3000   # margin frequency grid (log-spaced, inclusive)

# ---- design space: C(s) = Kp + Ki/s + Kd*s/(Tf*s + 1) ----
DESIGN_RANGE = dict(Kp=(0.0, 100.0), Ki=(0.0, 100.0), Kd=(0.0, 100.0), Tf=(0.02, 20.0))
HF_GAIN_MAX = 200.0          # Kp + Kd/Tf must not exceed this

# ---- experiments ----
FREQ_W = (0.01, 100.0)       # allowed test frequencies [rad/s]
STEP_T = (0.0, 200.0)        # allowed sampling times [s]
GAIN_DB = (-60, 20)          # 1 dB grid, plus two clip symbols
PHASE_STEP = 10              # degrees; wrapped to [-180,180) -> 36 symbols
STEP_Q = 0.05                # step-response grid
STEP_RANGE = (-2.0, 10.0)    # plus two clip symbols
N_GAIN = (GAIN_DB[1] - GAIN_DB[0]) + 1 + 2          # 83
N_PHASE = 360 // PHASE_STEP                          # 36
N_STEPV = int(round((STEP_RANGE[1] - STEP_RANGE[0]) / STEP_Q)) + 1 + 2   # 243
O_SIZE = {"freq": N_GAIN * N_PHASE, "step": N_STEPV}
LOG2_O = {k: math.log2(v) for k, v in O_SIZE.items()}

KEYS = ["k", "T1", "T2", "tau", "res", "wr", "zr", "rhp", "z"]


def sig3(x):
    """round to 3 significant digits"""
    x = float(x)
    if x == 0 or not math.isfinite(x):
        return x
    return float(f"{x:.3g}")


def _lu(rng, lo, hi, n):
    return np.exp(rng.uniform(math.log(lo), math.log(hi), n))


def sample_base(rng, n):
    """n plants from the BASE prior (before feasibility conditioning). Returns dict of arrays."""
    P = PRIOR
    th = {}
    th["k"] = _lu(rng, *P["k"], n)
    th["T1"] = _lu(rng, *P["T1"], n)
    th["T2"] = th["T1"] * _lu(rng, *P["r2"], n)
    th["tau"] = np.round(_lu(rng, *P["tau"], n), 2)
    th["res"] = rng.uniform(size=n) < P["p_res"]
    th["wr"] = np.where(th["res"], _lu(rng, *P["wr"], n), 0.0)
    th["zr"] = np.where(th["res"], _lu(rng, *P["zr"], n), 0.0)
    th["rhp"] = rng.uniform(size=n) < P["p_rhp"]
    th["z"] = np.where(th["rhp"], _lu(rng, *P["z"], n), 0.0)
    return th


def th_take(th, idx):
    return {k: np.asarray(v)[idx] for k, v in th.items()}


def th_cat(a, b):
    return {k: np.concatenate([a[k], b[k]]) for k in KEYS}


def th_one(th, i):
    return {k: (bool(th[k][i]) if k in ("res", "rhp") else float(th[k][i])) for k in KEYS}


def th_arr(th_list):
    return {k: np.array([t[k] for t in th_list]) for k in KEYS}


def th_matrix(th):
    """(P,9) float matrix for numba kernels"""
    return np.stack([np.asarray(th[k], dtype=float) for k in KEYS], axis=1)


# ---------------- exact responses ----------------
@np.errstate(divide="ignore", invalid="ignore")
def freq_resp(th, w):
    """th: dict of arrays (P,), w: (W,) -> (mag (P,W), unwrapped phase deg (P,W)). Exact, delay included."""
    w = np.asarray(w, float)[None, :]
    g = lambda k: np.asarray(th[k], float)[:, None]
    k, T1, T2, tau = g("k"), g("T1"), g("T2"), g("tau")
    res, wr, zr, rhp, z = g("res") > 0.5, g("wr"), g("zr"), g("rhp") > 0.5, g("z")
    mag = k / np.sqrt(1 + (w * T1) ** 2) / np.sqrt(1 + (w * T2) ** 2)
    ph = -np.arctan(w * T1) - np.arctan(w * T2) - w * tau
    zs = np.where(rhp, z, 1.0)
    mag = mag * np.where(rhp, np.sqrt(1 + (w / zs) ** 2), 1.0)
    ph = ph - np.where(rhp, np.arctan(w / zs), 0.0)
    wrs = np.where(res, wr, 1.0)
    re = wrs ** 2 - w ** 2
    im = 2 * zr * wrs * w
    mag = mag * np.where(res, wrs ** 2 / np.sqrt(re ** 2 + im ** 2), 1.0)
    ph = ph - np.where(res, np.arctan2(im, re), 0.0)
    return mag, np.degrees(ph)


def tf_polys(t):
    """single plant dict -> (num, den) polynomials (without delay)"""
    num = np.array([t["k"]])
    den = np.polymul([t["T1"], 1.0], [t["T2"], 1.0])
    if t["rhp"]:
        num = np.polymul(num, [-1.0 / t["z"], 1.0])
    if t["res"]:
        num = num * t["wr"] ** 2
        den = np.polymul(den, [1.0, 2 * t["zr"] * t["wr"], t["wr"] ** 2])
    return num, den


def modal(t):
    """poles and residues of the delay-free step response: y0(t) = sum_i r_i (exp(p_i t)-1)/p_i"""
    num, den = tf_polys(t)
    den = den / den[0]
    num = num / tf_polys(t)[1][0]
    p = np.roots(den)
    # residues of G0(s) at simple poles
    dden = np.polyder(den)
    r = np.polyval(num, p) / np.polyval(dden, p)
    return p, r


def step_resp(t, times):
    """exact open-loop unit-step response of one plant at given times"""
    times = np.atleast_1d(np.asarray(times, float))
    s = times - t["tau"]
    p, r = modal(t)
    y = np.zeros_like(times)
    m = s > 0
    if m.any():
        y[m] = np.real(np.sum(r[None, :] * np.expm1(p[None, :] * s[m, None]) / p[None, :], axis=1))
    return y


def step_resp_many(th, times):
    """vectorized: plants dict (P,) x times (Q,) -> (P,Q). Uses modal form; poles are distinct a.s."""
    P = len(th["k"])
    out = np.zeros((P, len(times)))
    times = np.asarray(times, float)
    for i in range(P):
        out[i] = step_resp(th_one(th, i), times)
    return out


def ss_disc(t, dt=DT):
    """5-state padded discrete (Phi, Gam, C) of the delay-free plant, exact ZOH."""
    from scipy.signal import tf2ss
    num, den = tf_polys(t)
    A, B, C, D = tf2ss(num, den)
    n = A.shape[0]
    M = np.zeros((n + 1, n + 1))
    M[:n, :n] = A * dt
    M[:n, n] = B[:, 0] * dt
    E = expm(M)
    Phi = np.zeros((5, 5)); Gam = np.zeros(5); Cv = np.zeros(5)
    Phi[:n, :n] = E[:n, :n]; Gam[:n] = E[:n, n]; Cv[:n] = C[0]
    assert abs(D[0, 0]) < 1e-12
    return Phi, Gam, Cv


def ss_disc_many(th, dt=DT):
    P = len(th["k"])
    Phi = np.zeros((P, 5, 5)); Gam = np.zeros((P, 5)); Cv = np.zeros((P, 5))
    for i in range(P):
        Phi[i], Gam[i], Cv[i] = ss_disc(th_one(th, i), dt)
    d = np.rint(np.asarray(th["tau"]) / dt).astype(np.int64)
    return Phi, Gam, Cv, d


# ---------------- quantized experiments ----------------
def q_gain(mag):
    g = 20 * np.log10(np.maximum(mag, 1e-300))
    q = np.rint(g)
    return np.where(g < GAIN_DB[0] - 0.5, -999, np.where(g >= GAIN_DB[1] + 0.5, 999, q)).astype(int)


def q_phase(ph_deg):
    q = PHASE_STEP * np.rint(np.asarray(ph_deg) / PHASE_STEP)
    return (((q + 180) % 360) - 180).astype(int)


def q_step(y):
    y = np.asarray(y, float)
    q = np.round(np.rint((y - STEP_RANGE[0]) / STEP_Q) * STEP_Q + STEP_RANGE[0], 2)
    return np.where(y < STEP_RANGE[0] - STEP_Q / 2, -999.0, np.where(y >= STEP_RANGE[1] + STEP_Q / 2, 999.0, q))


def experiment(t, q):
    """q = {'type':'freq','w':..} or {'type':'step','t':..} (already validated/rounded). Returns dict."""
    th = th_arr([t])
    if q["type"] == "freq":
        mag, ph = freq_resp(th, [q["w"]])
        gq = int(q_gain(mag)[0, 0]); pq = int(q_phase(ph)[0, 0])
        return {"gain_db": ("below" if gq == -999 else "above" if gq == 999 else gq), "phase_deg": pq}
    y = step_resp(t, [q["t"]])
    v = float(q_step(y)[0])
    return {"y": ("below" if v == -999 else "above" if v == 999 else v)}


def validate_query(body):
    typ = body.get("type")
    if typ == "freq":
        w = sig3(float(body["w"]))
        if not (FREQ_W[0] <= w <= FREQ_W[1]):
            raise ValueError(f"w must be in [{FREQ_W[0]}, {FREQ_W[1]}] rad/s")
        return {"type": "freq", "w": w}
    if typ == "step":
        t = round(float(body["t"]), 2)
        if not (STEP_T[0] <= t <= STEP_T[1]):
            raise ValueError(f"t must be in [{STEP_T[0]}, {STEP_T[1]}] s")
        return {"type": "step", "t": t}
    raise ValueError("type must be 'freq' or 'step'")


def validate_design(body):
    d = {}
    for k, (lo, hi) in DESIGN_RANGE.items():
        v = float(body[k])
        if not math.isfinite(v):
            raise ValueError(f"{k} not finite")
        v = sig3(v)
        if not (lo <= v <= hi):
            raise ValueError(f"{k} must be in [{lo}, {hi}]")
        d[k] = v
    if d["Ki"] <= 0:
        raise ValueError("Ki must be > 0 (integral action is required)")
    if d["Kp"] + d["Kd"] / d["Tf"] > HF_GAIN_MAX:
        raise ValueError(f"Kp + Kd/Tf must be <= {HF_GAIN_MAX}")
    return d


def design_ok(d):
    try:
        validate_design(d)
        return True
    except Exception:
        return False
