"""P2b control: acquisition vs conversion per game (player x task) on the revealed set p2b.

For every AI game (referee log, test* players excluded) the player's own queries/observations are fed to the
reference agents' particle posterior (exp/eng/control/infer.py, 64 particles, same settings as greedy_post's final
design step).  Recorded per game:
  acq_post   posterior-expected success of the posterior-optimal grid design  ("Bayes decision on own data")
  acq_true   success of that Bayes design on the TRUE plant (realized)
  conv_post  posterior-expected success of the player's SUBMITTED design over the same particles
  consistent fraction of particles consistent with every observation
The gap acq_post - conv_post is the conversion loss; acq_post itself measures the decision value of the
information the player acquired (given the reference converter).

usage: .venv/bin/python exp/p2x/control_acq.py [n_proc]   -> exp/p2x/out/analysis/control/acq_conv.jsonl (resumable)
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CTRL = os.path.join(HERE, "..", "eng", "control")
REV = os.path.join(HERE, "revealed", "p2b")
OUT = os.path.join(HERE, "out", "analysis", "control", "acq_conv.jsonl")


def games():
    tasks = json.load(open(os.path.join(REV, "tasks.json")))["tasks"]
    tasks = dict(tasks) if isinstance(tasks, list) else tasks
    q, sub = {}, {}
    for line in open(os.path.join(REV, "referee_log.jsonl")):
        r = json.loads(line)
        p = r.get("player", "")
        if p.startswith("test"):
            continue
        key = (p, r["task"])
        if r["kind"] == "query":
            q.setdefault(key, []).append((r["query"], r["measurement"]))
        elif r["kind"] == "submit":
            sub[key] = r
    out = []
    for key, s in sorted(sub.items()):
        out.append(dict(player=key[0], task=key[1], theta=tasks[key[1]]["theta"], Ts=tasks[key[1]]["Ts"],
                        qo=q.get(key, []), design=s["design"], success=s["grade"]["success"]))
    return out


def work(g):
    os.environ.setdefault("NUMBA_NUM_THREADS", "1")
    sys.path.insert(0, CTRL)
    import numpy as np
    import plant as PL
    import sim as SM
    import agents as AG
    t0 = time.time()
    import hashlib
    seed = int(hashlib.sha256(f'{g["player"]}/{g["task"]}'.encode()).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)
    c = AG.ctx(); IF = c["IF"]
    queries, obs = [], []
    for qq, oo in g["qo"]:
        queries.append(PL.validate_query(dict(qq)))
        obs.append(oo)
    thm, cf, _ = IF.posterior_particles(c["pool"], queries, obs, rng, n_out=64)
    # posterior-optimal grid design: identical to infer.posterior_design, but the particle settling matrix is
    # computed once and reused for the player's design
    pd = IF.thm_dict(thm)
    pl = SM.Plants(pd)
    G = c["G"]
    St, ts = SM.settle_matrix(pl, G, cap_factor=2.0)
    Ts = SM.ts_from_tstar(ts)
    feas = ts <= PL.SPEC["Tstar_max"]
    Sm = St <= Ts[:, None] + 1e-6
    cnt = Sm[feas].sum(0) if feas.any() else Sm.sum(0)
    best = cnt.max()
    cand = np.flatnonzero(cnt == best)
    slack = np.where(Sm, (Ts[:, None] - St) / Ts[:, None], 0).mean(0)
    j = cand[np.argmax(slack[cand])]
    d, p = G[j], best / max(1, feas.sum())
    dd = dict(zip(["Kp", "Ki", "Kd", "Tf"], map(float, d)))
    acq_true = SM.grade_one(g["theta"], dd, g["Ts"])["success"]
    des = np.array([[g["design"][k] for k in ("Kp", "Ki", "Kd", "Tf")]])
    o = SM.grade_pairs(pl, des, np.arange(pl.n), np.zeros(pl.n, dtype=np.int64), early=True, mfirst=True, Ts=Ts)
    okp = o[:, 0] > 0.5
    conv_post = float(okp[feas].mean()) if feas.any() else float(okp.mean())
    return dict(player=g["player"], task=g["task"], n_queries=len(queries), success=g["success"],
                acq_post=float(p), acq_true=bool(acq_true), conv_post=conv_post, consistent=cf,
                bayes_design=dd, secs=round(time.time() - t0, 1))


def main():
    nproc = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    os.environ["NUMBA_NUM_THREADS"] = "1"
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            r = json.loads(line); done.add((r["player"], r["task"]))
    todo = [g for g in games() if (g["player"], g["task"]) not in done]
    print(f"{len(todo)} games to do ({len(done)} done)", flush=True)
    from multiprocessing import Pool
    with Pool(nproc) as pool, open(OUT, "a") as f:
        for r in pool.imap_unordered(work, todo):
            f.write(json.dumps(r) + "\n"); f.flush()
            print(r["player"], r["task"], r["acq_post"], r["conv_post"], r["secs"], flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "one":
        g = games()[0]
        print(work(g))
    else:
        main()
