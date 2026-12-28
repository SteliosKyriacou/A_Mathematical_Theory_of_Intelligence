"""Reference agents for the FLUIDS family (exact Bayesian filtering over the finite prior).

The prior is uniform over N_THETA enumerated worlds and every experiment is deterministic, so the posterior
after a history is uniform over the consistent set C (worlds that reproduce every quantised reading).
  blind   : no experiments; the robust design (s0 design from s0.py).
  random  : K uniformly random valid experiments, then the posterior-optimal design.
  greedy  : K information-greedy experiments (max entropy of the quantised reading over C, from a candidate
            pool of experiment configurations), then the posterior-optimal design.
Posterior-optimal design = design_opt.optimise on C (subsampled to <= N_DESIGN_WORLDS worlds).
"""
import itertools

import numpy as np

import design_opt as DO
import world as W

ALL_THETA = np.arange(W.N_THETA)
N_DESIGN_WORLDS = 800
SCREEN_N = 80
N_EVAL_QUERY = 600     # subsample of C used to score candidate experiments
CLOSE_SETS = [()] + [(k,) for k in range(W.NP)] + list(itertools.combinations(range(W.NP), 2))


def random_query(rng):
    while True:
        nc = int(rng.integers(0, W.MAX_CLOSED + 1))
        closed = tuple(sorted(rng.choice(W.NP, nc, replace=False).tolist()))
        speed = float(rng.choice(W.PUMP_SPEEDS_Q))
        if W.connected_ok(set(closed), speed > 0):
            return closed, speed, int(rng.integers(W.N_TCV)), int(rng.integers(12))


def readings_all_nodes(idx, closed, speed, tcv):
    p, _ = W.run_experiment(idx, closed, speed, tcv)
    return W.quantize(p)


def entropy_rows(R):
    """R (S, nodes) integer readings -> entropy (bits) per node of the empirical distribution."""
    out = []
    for j in range(R.shape[1]):
        _, c = np.unique(R[:, j], return_counts=True)
        p = c / c.sum()
        out.append(float(-(p * np.log2(p)).sum()))
    return np.array(out)


def candidate_configs(rng, n=120):
    cfgs = set()
    # structured: single closures at nominal speed, pump-off / throttled-tank tests
    for k in range(W.NP):
        cfgs.add(((k,), 1.0, 0))
    for sp in W.PUMP_SPEEDS_Q:
        for t in (0, 5, 9):
            cfgs.add(((), sp, t))
    while len(cfgs) < n:
        c, s, t, _ = random_query(rng)
        cfgs.add((c, s, t))
    out = [c for c in cfgs if W.connected_ok(set(c[0]), c[1] > 0)]
    return out


def greedy_query(C, rng, n_cfg=120):
    sub = C if len(C) <= N_EVAL_QUERY else rng.choice(C, N_EVAL_QUERY, replace=False)
    best = (-1.0, None)
    cfgs = candidate_configs(rng, n_cfg)
    P = W.run_experiments_multi(sub, cfgs)
    for i, cfg in enumerate(cfgs):
        h = entropy_rows(W.quantize(P[i]))
        j = int(np.argmax(h))
        if h[j] > best[0] + 1e-12:
            best = (h[j], (cfg[0], cfg[1], cfg[2], j))
    return best[1]


def posterior_design(C, rng):
    sub = C if len(C) <= N_DESIGN_WORLDS else rng.choice(C, N_DESIGN_WORLDS, replace=False)
    res = DO.optimise(sub, screen_n=SCREEN_N, coarse=2, top=12, rng=rng)
    val, U, sp, _ = res[0]
    return U, sp, val


def run_agent(theta, kind, K, rng, checkpoints=None, s0_design=None):
    """Play one task.  Returns dict with history, |C_t| and the design (and success) at each checkpoint."""
    checkpoints = sorted(set(checkpoints or [K]))
    C = ALL_THETA
    hist = []
    out = {"theta": int(theta), "kind": kind, "K": K, "history": hist, "C_sizes": [len(C)], "designs": {}}
    if kind == "blind":
        U, sp, _ = s0_design
        ok, m = W.evaluate_design(np.array([theta]), U, sp, 0)
        out["designs"][0] = {"U": U, "speed": sp, "success": bool(ok[0])}
        return out
    for t in range(1, max(checkpoints) + 1):
        if kind == "random":
            q = random_query(rng)
        else:
            q = greedy_query(C, rng)
        closed, speed, tcv, node = q
        obs = int(W.observe(np.array([theta]), closed, speed, tcv, node)[0])
        rC = W.observe(C, closed, speed, tcv, node)
        C = C[rC == obs]
        assert theta in set(C.tolist())
        hist.append({"close": [W.PIPE_IDS[c] for c in closed], "pump_speed": speed, "tcv": tcv,
                     "node": W.JUNCTIONS[node], "reading": obs})
        out["C_sizes"].append(len(C))
        if t in checkpoints:
            U, sp, val = posterior_design(C, rng)
            ok, _ = W.evaluate_design(np.array([theta]), U, sp, 0)
            out["designs"][t] = {"U": [list(u) for u in U], "speed": sp, "post_value": val,
                                 "success": bool(ok[0]), "C": len(C)}
    return out
