"""P2b control: cross-fitted acquisition-conversion split with Monte Carlo error (review round 1, M1/M3).

Replaces the in-sample estimator of control_acq.py / control_ref_acq.py, where the Bayes grid design was chosen AND
scored on the same 64 particles (winner's curse: biased upward, conversion biased towards loss).

For every game (the player's or a reference's queries and readings) we draw R independent particle posteriors
(exp/eng/control/infer.py posterior_particles, cold start from the best-fitting pool plants, independent MCMC seeds,
64 particles each): R = 3 for the recorded reference run (192 particles), R = 2 for the 400 player games and the
other reference runs (128 particles; compute-limited).  On each posterior r the full 6364-design grid is simulated
(settle_fast: the success matrix of sim.settle_matrix, exactly), giving
  M[r][r'] = success fraction, on posterior r', of the Bayes grid design selected on posterior r   (diag = in-sample)
  sub[r]   = success fraction, on posterior r, of the submitted design
  bayes_true[r] = success of the design selected on posterior r on the TRUE plant (the cold-start converter, ref*)
Cross-fitted Bayes value of the game: p_cf = mean over ordered pairs r != r' of M[r][r'] (select on one posterior,
score on an independent one);  submitted value p_sub = mean_r sub[r].
Aggregates and bootstrap intervals (tasks resampled, and within each game the posteriors resampled, so the particle
Monte Carlo error enters the intervals) are computed by p2b_revision.py.

Game sources:  players   referee log of the revealed set (as control_acq.py)
               ref       the recorded reference run (ref_acq.jsonl: its queries, readings and submitted design)
               refseed   reference seed re-runs (ref_seeds.jsonl, reps given on the command line)
               kg        decision-aware reference runs (ref_kg.jsonl)

usage: nice -n 19 .venv/bin/python exp/p2x/control_crossfit.py <source> [n_proc] [reps e.g. 0,1,2 | players: games per cell]
       CF_NPART=<particles per posterior> (default 64; round 2: 256)  CF_OUT=<output file name> (default crossfit.jsonl)
       players with games per cell = 4: the balanced random subsample of stratified_keys() (80 games, every plant 4x)
       -> exp/p2x/out/analysis/control/crossfit.jsonl (resumable; key = source, player, task, rep)
"""
import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CTRL = os.path.join(HERE, "..", "eng", "control")
AN = os.path.join(HERE, "out", "analysis", "control")
OUT = os.path.join(AN, os.environ.get("CF_OUT", "crossfit.jsonl"))   # round 2: CF_OUT=crossfit256.jsonl
R_BY_SOURCE = {}              # independent posteriors per game: 2 (the first 7 reference games were run with 3)
N_PART = int(os.environ.get("CF_NPART", "64"))   # particles per posterior


def settle_fast(SM, pl, designs):
    """sim.settle_matrix(pl, designs, cap_factor=2.0) restricted to what the success matrix needs: the second pass
    stops at 1.5 T_ub + 0.1 s instead of 2 T_ub.  Exact for T* (<= T_ub) and for every design with settling time
    <= T_s = ceil(15 T*)/10 <= 1.5 T_ub + 0.1 s, i.e. for the success matrix; only settling times of designs that
    cannot succeed are dropped (set to inf)."""
    import numpy as np
    P, D = pl.n, len(designs)
    sub = np.arange(0, D, 16)
    allp, alld = SM.all_pairs(P, len(sub))
    o = SM.grade_pairs(pl, designs[sub], allp, alld, early=True, mfirst=False, Ts=np.full(P, np.inf))
    ub = np.where(o[:, 0] > 0.5, o[:, 2], np.inf).reshape(P, len(sub)).min(1)
    cap = np.where(np.isfinite(ub), 1.5 * ub + 0.1 + 1e-6, SM.S["T_H"])
    allp, alld = SM.all_pairs(P, D)
    o = SM.grade_pairs(pl, designs, allp, alld, early=True, mfirst=False, Ts=cap)
    St = np.where(o[:, 0] > 0.5, o[:, 2], np.inf).reshape(P, D)
    return St, St.min(1)


settle_mf = settle_fast     # name used by control_ref_kg.py


def posterior_sm(c, queries, obs, rng, n_out=N_PART):
    """one independent posterior: unique particles, multiplicity weights, feasibility, success matrix over the grid"""
    import numpy as np
    import sim as SM
    import plant as PL
    IF = c["IF"]
    thm, cf, _ = IF.posterior_particles(c["pool"], queries, obs, rng, n_out=n_out)
    u, inv = np.unique(thm, axis=0, return_inverse=True)
    w = np.bincount(inv.ravel(), minlength=len(u)).astype(float)
    pl = SM.Plants(IF.thm_dict(u))
    St, ts = settle_fast(SM, pl, c["G"])
    Ts = SM.ts_from_tstar(ts)
    feas = ts <= PL.SPEC["Tstar_max"]
    if not feas.any():
        feas[:] = True
    Sm = St <= Ts[:, None] + 1e-6
    return dict(pl=pl, w=w * feas, Ts=Ts, Sm=Sm, St=St, n_unique=int(len(u)), consistent=cf)


def bayes_pick(P):
    import numpy as np
    cnt = (P["w"][:, None] * P["Sm"]).sum(0)
    best = cnt.max()
    cand = np.flatnonzero(cnt >= best - 1e-9)
    slack = (P["w"][:, None] * np.where(P["Sm"], (P["Ts"][:, None] - P["St"]) / P["Ts"][:, None], 0)).sum(0)
    return int(cand[np.argmax(slack[cand])])


def score(P, j):
    return float((P["w"] * P["Sm"][:, j]).sum() / P["w"].sum())


def score_design(P, d):
    import numpy as np
    import sim as SM
    des = np.array([[d[k] for k in ("Kp", "Ki", "Kd", "Tf")]])
    o = SM.grade_pairs(P["pl"], des, np.arange(P["pl"].n), np.zeros(P["pl"].n, dtype=np.int64), early=True,
                       mfirst=True, Ts=P["Ts"])
    return float((P["w"] * (o[:, 0] > 0.5)).sum() / P["w"].sum())


def work(g):
    os.environ.setdefault("NUMBA_NUM_THREADS", "1")
    sys.path.insert(0, CTRL)
    import numpy as np
    import plant as PL
    import sim as SM
    import agents as AG
    t0 = time.time()
    c = AG.ctx()
    queries = [PL.validate_query(dict(q)) for q, _ in g["qo"]]
    obs = [o for _, o in g["qo"]]
    base = int(hashlib.sha256(f'cf/{g["source"]}/{g["player"]}/{g["task"]}/{g.get("rep", 0)}'.encode()).hexdigest()[:8], 16)
    R = R_BY_SOURCE.get(g["source"], 2)
    posts, picks = [], []
    for r in range(R):
        P = posterior_sm(c, queries, obs, np.random.default_rng(base + 7919 * r), n_out=N_PART)
        posts.append(P); picks.append(bayes_pick(P))
    G = c["G"]
    M = [[score(posts[rp], picks[r]) for rp in range(R)] for r in range(R)]
    sub = [score_design(P, g["design"]) for P in posts] if g.get("design") else None
    bdes = [dict(zip(["Kp", "Ki", "Kd", "Tf"], map(float, G[j]))) for j in picks]
    btrue = [bool(SM.grade_one(g["theta"], d, g["Ts"])["success"]) for d in bdes]
    p_cf = float(np.mean([M[r][rp] for r in range(R) for rp in range(R) if rp != r]))
    return dict(source=g["source"], player=g["player"], task=g["task"], rep=g.get("rep", 0), K=g["K"],
                n_queries=len(queries), success=g.get("success"), M=M, sub=sub, p_in=float(np.mean(np.diag(M))),
                p_cf=p_cf, p_sub=(None if sub is None else float(np.mean(sub))), bayes_true=btrue,
                bayes_designs=bdes, n_unique=[P["n_unique"] for P in posts],
                consistent=[P["consistent"] for P in posts], n_part=N_PART, secs=round(time.time() - t0, 1))


def games(source, reps):
    tasks = json.load(open(os.path.join(HERE, "revealed", "p2b", "tasks.json")))["tasks"]
    tasks = dict(tasks) if isinstance(tasks, list) else tasks
    out = []
    if source == "players":
        sys.path.insert(0, HERE)
        import control_acq as CA
        for g in CA.games():
            g["source"] = "players"
            g["K"] = None
            out.append(g)
    elif source == "ref":
        for r in map(json.loads, open(os.path.join(AN, "ref_acq.jsonl"))):
            t = tasks[r["task"]]
            out.append(dict(source="ref", player=f'ref_K{r["K"]}', task=r["task"], K=r["K"], rep=0,
                            theta=t["theta"], Ts=t["Ts"], qo=list(zip(r["queries"], r["obs"])),
                            design=r["ref_design"], success=r["ref_success"]))
    elif source in ("refseed", "kg"):
        fn = "ref_seeds.jsonl" if source == "refseed" else "ref_kg.jsonl"
        for r in map(json.loads, open(os.path.join(AN, fn))):
            if reps and r["rep"] not in reps:
                continue
            t = tasks[r["task"]]
            out.append(dict(source=source, player=f'{source}_K{r["K"]}', task=r["task"], K=r["K"], rep=r["rep"],
                            theta=t["theta"], Ts=t["Ts"], qo=list(zip(r["queries"], r["obs"])),
                            design=r.get("design"), success=r["success"]))
    return out


def stratified_keys(per_cell, seed=20261231):
    """balanced random subsample of the 400 player games (review round 2): every model x tier x condition cell
    (player id minus session digit) gets per_cell=4 distinct plants, drawn at random with a fixed seed, so that
    every plant appears exactly 4 times in the 80 games, the two tiers of a model x condition get disjoint plants
    (8 distinct plants per model and condition) and the two conditions of a model get the same plants (paired).
    Construction: a seeded random permutation of the 20 plants cut into 5 blocks of 4; a seeded random order of
    the 5 models; model i gets block i in tier a and block i+1 (mod 5) in tier b, in both conditions.
    Returns the set of (player, task) keys."""
    import random
    allg = games("players", None)
    tasks = sorted({g["task"] for g in allg})
    models = sorted({g["player"][1] for g in allg})
    assert len(tasks) == 5 * per_cell == 20 and len(models) == 5, (len(tasks), models)
    rnd = random.Random(seed)
    perm = tasks[:]; rnd.shuffle(perm)
    blocks = [perm[per_cell * b: per_cell * (b + 1)] for b in range(5)]
    mord = models[:]; rnd.shuffle(mord)
    want = {}
    for i, m in enumerate(mord):
        for tier, b in (("a", i), ("b", (i + 1) % 5)):
            for cond in "AB":
                want[m + tier + cond] = set(blocks[b])
    keys = {(g["player"], g["task"]) for g in allg if g["task"] in want[g["player"][1:4]]}
    assert len(keys) == 20 * per_cell, len(keys)
    return keys


def main():
    source = sys.argv[1]
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    reps = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 and source != "players" else None
    per_cell = int(sys.argv[3]) if len(sys.argv) > 3 and source == "players" else None
    os.environ["NUMBA_NUM_THREADS"] = "1"
    done = set()
    if os.path.exists(OUT):
        for r in map(json.loads, open(OUT)):
            done.add((r["source"], r["player"], r["task"], r["rep"]))
    todo = [g for g in games(source, reps) if (g["source"], g["player"], g["task"], g.get("rep", 0)) not in done]
    # interleave tiers/players so partial results are balanced
    todo.sort(key=lambda g: (g["task"], g["player"]))
    if per_cell:
        todo = [g for g in todo if (g["player"], g["task"]) in stratified_keys(per_cell)]
    print(f"{len(todo)} games to do ({len(done)} done)", flush=True)
    import multiprocessing as mp
    with mp.get_context("fork").Pool(nproc) as pool, open(OUT, "a") as f:
        for r in pool.imap_unordered(work, todo):
            f.write(json.dumps(r) + "\n"); f.flush()
            print(r["source"], r["player"], r["task"], r["rep"], round(r["p_in"], 3), round(r["p_cf"], 3), r["p_sub"],
                  r["n_unique"], r["secs"], flush=True)


if __name__ == "__main__":
    main()
