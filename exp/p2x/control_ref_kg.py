"""P2b control: a decision-aware (knowledge-gradient-style) reference at K = 2 and 3 (review round 1, M5).

Same machinery as the information-greedy reference (exp/eng/control/agents.py greedy_post: particle posterior,
candidate experiments = 33 log-spaced frequencies and 24 log-spaced step times, final posterior grid design from the
warm-started chains), but the experiment rule maximizes the expected posterior success of the design chosen after
the reading instead of the entropy of the reading:
    value(q) = sum_i w_i S[i, d_i(q)] / sum_i w_i,   d_i(q) = argmax_d sum_{j in N_q(i)} w_j S[j, d]
where i, j run over the unique current particles (weights w = multiplicity x feasibility), S[i, d] = design d of the
reference grid succeeds on particle i (against the particle's own T_s), and N_q(i) = the particles whose predicted
reading of q is identical to particle i's or among its 8 nearest (distance in quantization cells: gain 1 dB, phase
10 deg circular, step 0.05), particle i itself EXCLUDED.  The leave-one-out neighbourhood is a finite-particle
approximation of the one-step posterior after observing q (with 64-400 particles and ~3000 outcome cells almost every
reading is unique to one particle, so exact grouping would report value 1 for every q).  Ties: larger entropy.
First experiment: computed on a fixed bank of 256 prior plants (pool members, seed 20261231), hence the same for
every plant and seed; later experiments on the posterior particles (48 draws, unique rows, warm-started chains as in greedy_post; compute-limited).

usage: nice -n 19 .venv/bin/python exp/p2x/control_ref_kg.py [n_proc] [rep_lo] [rep_hi]
       -> exp/p2x/out/analysis/control/ref_kg.jsonl (resumable)
"""
import json
import os
import sys
import time

os.environ["NUMBA_NUM_THREADS"] = "1"
os.environ["NUMBA_THREADING_LAYER"] = "workqueue"      # the prior bank is computed before the fork (no OpenMP in the parent)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CTRL = os.path.join(HERE, "..", "eng", "control")
AN = os.path.join(HERE, "out", "analysis", "control")
OUT = os.path.join(AN, "ref_kg.jsonl")
BANK = os.path.join(AN, "kg_prior_bank.npz")
NN = 8


def _codes_dist(IF, PL, thm, q):
    """pairwise distances (cells) between particles' predicted readings of query q"""
    import numpy as np
    pr = IF.predict(thm, [q])[0]
    if pr[0] == "freq":
        g = np.clip(np.round(pr[1]), PL.GAIN_DB[0] - 1, PL.GAIN_DB[1] + 1)
        p = np.round(pr[2] / PL.PHASE_STEP)
        dg = g[:, None] - g[None, :]
        dp = np.abs(p[:, None] - p[None, :]) % (360 // PL.PHASE_STEP)
        dp = np.minimum(dp, 360 // PL.PHASE_STEP - dp)
        return np.sqrt(dg ** 2 + dp ** 2)
    y = np.round(np.clip(pr[1], PL.STEP_RANGE[0] - PL.STEP_Q, PL.STEP_RANGE[1] + PL.STEP_Q) / PL.STEP_Q)
    return np.abs(y[:, None] - y[None, :])


def kg_values(IF, PL, thm, w, S, cands):
    import numpy as np
    n = len(thm)
    WS = (w[:, None] * S).astype(np.float32)
    vals = []
    for q in cands:
        D = _codes_dist(IF, PL, thm, q)
        np.fill_diagonal(D, np.inf)
        k = min(NN, n - 1)
        kth = np.partition(D, k - 1, axis=1)[:, k - 1:k] if k > 0 else np.zeros((n, 1))
        A = ((D <= kth) | (D == 0)).astype(np.float32)
        np.fill_diagonal(A, 0)
        best = np.argmax(A @ WS, axis=1)
        vals.append(float((w * S[np.arange(n), best]).sum() / max(w.sum(), 1e-12)))
    return np.array(vals)


def particle_S(c, thm):
    import numpy as np
    import sim as SM
    import plant as PL
    import control_crossfit as CF
    u, inv = np.unique(thm, axis=0, return_inverse=True)
    w = np.bincount(inv.ravel(), minlength=len(u)).astype(float)
    pl = SM.Plants(c["IF"].thm_dict(u))
    St, ts = CF.settle_fast(SM, pl, c["G"])
    Ts = SM.ts_from_tstar(ts)
    feas = ts <= PL.SPEC["Tstar_max"]
    return u, w * feas, St <= Ts[:, None] + 1e-6


def prior_bank(c):
    import numpy as np
    if os.path.exists(BANK):
        z = np.load(BANK)
        return z["u"], z["w"], z["S"]
    rng = np.random.default_rng(20261231)
    idx = rng.choice(len(c["pool"].thm), 256, replace=False)
    u, w, S = particle_S(c, c["pool"].thm[idx])
    np.savez_compressed(BANK, u=u, w=w, S=S)
    return u, w, S


def _bank_child():
    sys.path.insert(0, CTRL)
    import agents as AG
    prior_bank(AG.ctx())


def agent_kg(env, rng):
    import numpy as np
    import agents as AG
    import plant as PL
    c = AG.ctx(); IF = c["IF"]
    state = None
    trace = []
    while env.left() > 0:
        if not env.queries:
            u, w, S = prior_bank(c)
        else:
            parts, cf, state = IF.posterior_particles(c["pool"], env.queries, env.obs, rng, n_out=48, n_steps=900,
                                                      init=state)
            u, w, S = particle_S(c, parts)
        v = kg_values(IF, PL, u, w, S, AG.CAND)
        codes = IF.outcome_codes(u, AG.CAND)
        H = []
        for j in range(codes.shape[1]):
            _, cnt = np.unique(codes[:, j], return_counts=True)
            p = cnt / cnt.sum(); H.append(-(p * np.log2(p)).sum())
        H = np.array(H)
        asked = {(q["type"], q.get("w", q.get("t"))) for q in env.queries}
        for j, q in enumerate(AG.CAND):
            if (q["type"], q.get("w", q.get("t"))) in asked:
                v[j] = -1
        j = int(np.lexsort((H, v))[-1])
        trace.append(dict(n_unique=int(len(u)), value=float(v[j]), value_max_entropy_query=float(v[int(np.argmax(H))]),
                          current=float((w[:, None] * S).sum(0).max() / max(w.sum(), 1e-12))))
        env.query(AG.CAND[j])
    d, extra = AG.post_design(env, rng, init=state)
    extra["kg_trace"] = trace
    return d, extra


def job(a):
    os.environ["NUMBA_NUM_THREADS"] = "1"
    sys.path.insert(0, CTRL)
    import numpy as np
    import agents as AG
    import plant as PL
    import sim as SM
    iid, inst, K, rep, seed = a
    t0 = time.time()
    rng = np.random.default_rng(seed)
    env = AG.Env(inst["theta"], K)
    d, extra = agent_kg(env, rng)
    d = AG.clamp_design(**d) if not PL.design_ok(d) else {k: PL.sig3(v) for k, v in d.items()}
    g = SM.grade_one(inst["theta"], d, inst["Ts"])
    return dict(task=iid, K=K, rep=rep, seed=seed, success=bool(g["success"]), post_success=extra.get("post_success"),
                design=d, queries=env.queries, obs=env.obs, kg_trace=extra["kg_trace"], secs=round(time.time() - t0, 1))


def main():
    nproc = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    lo = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    hi = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    sys.path.insert(0, CTRL)
    if not os.path.exists(BANK):           # build the shared prior bank once, in a child (no OpenMP before the fork)
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(1) as p1:
            p1.apply(_bank_child)
    tasks = json.load(open(os.path.join(HERE, "revealed", "p2b", "tasks.json")))["tasks"]
    tasks = dict(tasks) if isinstance(tasks, list) else tasks
    done = set()
    if os.path.exists(OUT):
        done = {(r["task"], r["K"], r["rep"]) for r in map(json.loads, open(OUT))}
    jobs = []
    for rep in range(lo, hi + 1):
        for K in (3, 2):
            for n, (iid, inst) in enumerate(sorted(tasks.items())):
                if (iid, K, rep) not in done:
                    jobs.append((iid, inst, K, rep, 777000 * rep + 104729 * n + 13 * K))
    print(len(jobs), "jobs", flush=True)
    import multiprocessing as mp
    with mp.get_context("fork").Pool(nproc) as pool, open(OUT, "a") as f:
        for r in pool.imap_unordered(job, jobs):
            f.write(json.dumps(r) + "\n"); f.flush()
            print(r["task"], r["K"], r["rep"], r["success"], [q.get("w", q.get("t")) for q in r["queries"]], r["secs"],
                  flush=True)


if __name__ == "__main__":
    main()
