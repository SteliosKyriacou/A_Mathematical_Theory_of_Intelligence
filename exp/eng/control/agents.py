"""Reference agents for the control family (same query budget K as players).

  blind        : the s0 design (out/s0.json), no queries
  random_post  : K random queries (type 50/50, w log-uniform in [0.01,100], t uniform in [0,100]) + posterior design
  sweep_post   : K frequency queries log-spaced in [0.02, 20] rad/s + posterior design
  greedy_post  : adaptive info-greedy (max entropy of the quantized outcome over posterior particles) + posterior design
  zn / zn_tl   : classical engineer: frequency search for the -180 deg crossover (doubling + bisection) ->
                 Ku, Pu -> Ziegler-Nichols "no overshoot" PID / Tyreus-Luyben PID
  simc         : classical engineer: step tests (k from t=200 s, bisection for 28% and 63% times) ->
                 FOPDT two-point fit -> SIMC PI (tau_c = theta)
Posterior design = the reference-grid design succeeding on the most posterior particles (see infer.py).

usage: agents.py <set: official|calib> <agents comma list> [K] [n_proc]
appends records to out/ref_runs.jsonl (resumable; key = set, instance, agent, K).
"""
import json
import math
import os
import sys
import time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plant as PL  # noqa: E402

OUT = os.path.join(HERE, "out", "ref_runs.jsonl")


class Env:
    def __init__(self, t, K):
        self.t, self.K, self.queries, self.obs = t, K, [], []

    def left(self):
        return self.K - len(self.queries)

    def query(self, q):
        assert self.left() > 0
        q = PL.validate_query(q)
        o = PL.experiment(self.t, q)
        self.queries.append(q); self.obs.append(o)
        return o

    def leakage_bits(self):
        return sum(PL.LOG2_O[q["type"]] for q in self.queries)


def clamp_design(Kp, Ki, Kd, Tf):
    lo, hi = PL.DESIGN_RANGE["Kp"]
    Kp = min(max(Kp, 0.0), hi); Ki = min(max(Ki, 1e-3), PL.DESIGN_RANGE["Ki"][1])
    Kd = min(max(Kd, 0.0), PL.DESIGN_RANGE["Kd"][1]); Tf = min(max(Tf, PL.DESIGN_RANGE["Tf"][0]), PL.DESIGN_RANGE["Tf"][1])
    if Kp + Kd / Tf > PL.HF_GAIN_MAX:            # shrink derivative first
        Kd = max(0.0, (PL.HF_GAIN_MAX - Kp) * Tf * 0.999)
        if Kp > PL.HF_GAIN_MAX:
            Kp = PL.HF_GAIN_MAX * 0.999; Kd = 0.0
    d = dict(Kp=PL.sig3(Kp), Ki=PL.sig3(Ki), Kd=PL.sig3(Kd), Tf=PL.sig3(Tf))
    if not PL.design_ok(d):
        d["Kd"] = 0.0
    return d


# ---------------- classical engineers ----------------
def unwrap_next(prev, p):
    """choose phase congruent to p (mod 360) closest to prev from below (phase is non-increasing)"""
    c = p + 360 * math.floor((prev + 10 - p) / 360)
    return c


def agent_zn(env, rule="zn"):
    pts = []        # (w, gain_db, unwrapped phase)
    prev = 0.0
    w = 0.05
    crossed = None
    while env.left() > 0 and w <= PL.FREQ_W[1]:
        o = env.query({"type": "freq", "w": w})
        g = o["gain_db"]; g = -61 if g == "below" else 21 if g == "above" else g
        ph = unwrap_next(prev, o["phase_deg"]); prev = ph
        pts.append((env.queries[-1]["w"], g, ph))
        if ph <= -180:
            crossed = len(pts) - 1
            break
        w *= 2.0
    if crossed is None:
        # no crossover found: conservative PI from the low-frequency gain
        k = 10 ** (pts[0][1] / 20)
        return clamp_design(0.3 / k, 0.3 / k / 5.0, 0.0, 1.0)
    lo = pts[crossed - 1] if crossed > 0 else (pts[0][0] / 2, pts[0][1], -170.0)
    hi = pts[crossed]
    while env.left() > 0:
        wm = math.sqrt(lo[0] * hi[0])
        o = env.query({"type": "freq", "w": wm})
        g = o["gain_db"]; g = -61 if g == "below" else 21 if g == "above" else g
        ph = unwrap_next(lo[2], o["phase_deg"])
        m = (env.queries[-1]["w"], g, ph)
        if ph <= -180:
            hi = m
        else:
            lo = m
    # interpolate in log w
    f = (lo[2] + 180) / (lo[2] - hi[2]) if hi[2] != lo[2] else 0.5
    lw = math.log(lo[0]) + f * (math.log(hi[0]) - math.log(lo[0]))
    w180 = math.exp(lw)
    gdb = lo[1] + f * (hi[1] - lo[1])
    Ku = 10 ** (-gdb / 20); Pu = 2 * math.pi / w180
    if rule == "zn":        # Ziegler-Nichols "no overshoot" PID
        Kp, Ti, Td = 0.2 * Ku, 0.5 * Pu, Pu / 3
    else:                   # Tyreus-Luyben PID
        Kp, Ti, Td = 0.45 * Ku, 2.2 * Pu, Pu / 6.3
    return clamp_design(Kp, Kp / Ti, Kp * Td, Td / 10)


def agent_simc(env):
    o = env.query({"type": "step", "t": 200.0})
    y = o["y"]; k = 0.01 if y == "below" else 10.0 if y == "above" else max(float(y), PL.STEP_Q)

    def find(level, n):
        lo, hi = 0.0, 200.0
        for _ in range(n):
            if env.left() <= 0:
                break
            tm = math.sqrt(max(lo, 0.01) * hi) if lo > 0 else hi / 8
            oo = env.query({"type": "step", "t": tm})
            yy = oo["y"]; yy = -9 if yy == "below" else 99 if yy == "above" else yy
            if yy >= level * k:
                hi = env.queries[-1]["t"]
            else:
                lo = env.queries[-1]["t"]
        return 0.5 * (lo + hi) if lo > 0 else hi / 2
    n1 = (env.left()) // 2
    t28 = find(0.283, n1)
    t63 = find(0.632, env.left())
    T = max(1.5 * (t63 - t28), 0.05)
    th = max(t63 - T, 0.05)
    tc = th
    Kc = T / (k * (tc + th))
    Ti = min(T, 4 * (tc + th))
    return clamp_design(Kc, Kc / Ti, 0.0, 1.0)


# ---------------- Bayesian agents ----------------
_CTX = {}


def ctx():
    if not _CTX:
        import prior_sample as PS
        import sim as SM
        import infer as IF
        z = PS.load()
        rng = np.random.default_rng(1)
        thm = PL.th_matrix(z["th"])[z["feas"]]
        sub = rng.choice(len(thm), size=min(6000, len(thm)), replace=False)
        _CTX["pool"] = IF.Pool(thm[sub], rng)
        _CTX["G"] = SM.design_grid()
        _CTX["IF"] = IF
    return _CTX


def post_design(env, rng, n_particles=64, init=None):
    c = ctx(); IF = c["IF"]
    thm, cf, _ = IF.posterior_particles(c["pool"], env.queries, env.obs, rng, n_out=n_particles, init=init)
    d, p = IF.posterior_design(thm, c["G"])
    return dict(zip(["Kp", "Ki", "Kd", "Tf"], map(float, d))), dict(post_consistent=cf, post_success=float(p))


def agent_random(env, rng):
    while env.left() > 0:
        if rng.uniform() < 0.5:
            env.query({"type": "freq", "w": float(np.exp(rng.uniform(np.log(0.01), np.log(100))))})
        else:
            env.query({"type": "step", "t": float(rng.uniform(0, 100))})
    return post_design(env, rng)


def agent_sweep(env, rng):
    ws = np.geomspace(0.02, 20, env.K)
    for w in ws:
        env.query({"type": "freq", "w": float(w)})
    return post_design(env, rng)


CAND = [{"type": "freq", "w": PL.sig3(w)} for w in np.geomspace(0.01, 100, 33)] + \
       [{"type": "step", "t": round(float(t), 2)} for t in np.geomspace(0.1, 150, 24)]


def agent_greedy(env, rng):
    c = ctx(); IF = c["IF"]
    state = None
    info = []
    while env.left() > 0:
        if not env.queries:
            idx = rng.choice(len(c["pool"].thm), 400, replace=False)
            parts = c["pool"].thm[idx]
        else:
            init = None if state is None else state
            parts, cf, state = IF.posterior_particles(c["pool"], env.queries, env.obs, rng, n_out=400,
                                                      n_steps=900, init=init)
            info.append(cf)
        codes = IF.outcome_codes(parts, CAND)
        H = []
        for j in range(codes.shape[1]):
            _, cnt = np.unique(codes[:, j], return_counts=True)
            p = cnt / cnt.sum()
            H.append(-(p * np.log2(p)).sum())
        H = np.array(H)
        asked = {(q["type"], q.get("w", q.get("t"))) for q in env.queries}
        for j, q in enumerate(CAND):
            if (q["type"], q.get("w", q.get("t"))) in asked:
                H[j] = -1
        env.query(CAND[int(np.argmax(H))])
    d, extra = post_design(env, rng, init=state)
    extra["consistency_trace"] = info
    return d, extra


# ---------------- runner ----------------
def load_set(which):
    if which == "official":
        return json.load(open(os.path.join(HERE, "secrets", "tasks.json")))["tasks"]
    return json.load(open(os.path.join(HERE, "data", "calib_instances.json")))


def run_one(args):
    which, iid, inst, agent, K, seed = args
    import sim as SM
    rng = np.random.default_rng(seed)
    t = inst["theta"]
    env = Env(t, K)
    t0 = time.time()
    extra = {}
    if agent == "blind":
        s0 = json.load(open(os.path.join(HERE, "out", "s0.json")))
        d = s0["blind_design"]; env = Env(t, 0)
    elif agent in ("zn", "zn_tl"):
        d = agent_zn(env, agent)
    elif agent == "simc":
        d = agent_simc(env)
    elif agent == "random_post":
        d, extra = agent_random(env, rng)
    elif agent == "sweep_post":
        d, extra = agent_sweep(env, rng)
    elif agent == "greedy_post":
        d, extra = agent_greedy(env, rng)
    else:
        raise ValueError(agent)
    d = clamp_design(**d) if not PL.design_ok(d) else {k: PL.sig3(v) for k, v in d.items()}
    g = SM.grade_one(t, d, inst["Ts"])
    return dict(set=which, instance=iid, agent=agent, K=K, design=d, success=g["success"], grade=g,
                n_queries=len(env.queries), L_used=env.leakage_bits(),
                queries=env.queries, obs=env.obs, secs=round(time.time() - t0, 1), **extra)


def main():
    which = sys.argv[1]
    agents = sys.argv[2].split(",")
    K = int(sys.argv[3]) if len(sys.argv) > 3 else PL.K_BUDGET
    nproc = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    insts = load_set(which)
    if K != PL.K_BUDGET and which == "calib":      # budget curve: first 30 calibration instances only
        insts = dict(sorted(insts.items())[:30])
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            r = json.loads(line)
            done.add((r["set"], r["instance"], r["agent"], r["K"]))
    jobs = []
    for a in agents:
        for n, (iid, inst) in enumerate(sorted(insts.items())):
            if (which, iid, a, K) not in done:
                jobs.append((which, iid, inst, a, K, 7919 * n + 13 * K + sum(map(ord, a))))
    print(len(jobs), "jobs", flush=True)
    if nproc <= 1:
        it = map(run_one, jobs)
    else:
        import multiprocessing as mp
        pool = mp.get_context("fork").Pool(nproc)
        it = pool.imap_unordered(run_one, jobs)
    for r in it:
        with open(OUT, "a") as f:
            f.write(json.dumps(r) + "\n")
        print(r["instance"], r["agent"], r["K"], r["success"], r["secs"], flush=True)


if __name__ == "__main__":
    main()
