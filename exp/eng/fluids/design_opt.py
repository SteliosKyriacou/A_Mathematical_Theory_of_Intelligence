"""Design optimisation against a (weighted) set of worlds: used for the blind value s0 (prior sample) and for
posterior-optimal designs of the reference agents.

A design = (upgrade set U, pump speed, TCV setting).  For a world set {theta_i, weight w_i} the value of a design
is sum_i w_i * success(theta_i, design).  For each candidate U the full (speed x TCV) grid is evaluated in
batched solves, so value(U) = max over the grid.  Candidate upgrade sets: none, every single upgrade and every
pair within budget (diameters >= existing; the rules allow at most MAX_UPGRADES = 2 replacements).
"""
import itertools

import numpy as np

import world as W


def upgrade_options(k):
    return [d for d in W.CATALOG_MM if d >= W.D0[k] * 1000 - 1e-9]


def all_upgrade_sets(max_size=2, pipes=None):
    pipes = list(range(W.NP - 1)) if pipes is None else list(pipes)
    sets = [()]
    for k in pipes:
        for d in upgrade_options(k):
            sets.append(((k, d),))
    if max_size >= 2:
        for a, b in itertools.combinations(sorted(pipes), 2):
            for da in upgrade_options(a):
                for db in upgrade_options(b):
                    u = ((a, da), (b, db))
                    if W.upgrade_cost(u) <= W.BUDGET:
                        sets.append(u)
    return sets


def grid_values_multi(idx, wts, sets, speeds=None, tcvs=None, max_batch=600_000):
    """values[j, speed, tcv] = sum_i wts_i * success(idx_i, (sets[j], speed, tcv))."""
    speeds = W.DESIGN_SPEEDS if speeds is None else np.asarray(speeds)
    tcvs = np.arange(W.N_DESIGN_TCV) if tcvs is None else np.asarray(tcvs)
    idx = np.asarray(idx)
    wts = np.asarray(wts, float)
    S, ns, nt = len(idx), len(speeds), len(tcvs)
    out = np.zeros((len(sets), ns, nt))
    step = max(1, max_batch // (S * ns * nt))
    for s in range(0, len(sets), step):
        chunk = sets[s:s + step]
        nc = len(chunk)
        UV = np.repeat(np.array([W.upgrade_vector(u) for u in chunk]), S, 0)
        ok = W.evaluate_grid(np.tile(idx, nc), UV, speeds, tcvs)
        out[s:s + nc] = (ok.reshape(nc, S, ns, nt) * wts[None, :, None, None]).sum(1)
    return out, speeds, tcvs


def grid_values(idx, wts, U, speeds=None, tcvs=None):
    v, sp, tc = grid_values_multi(idx, wts, [U], speeds, tcvs)
    return v[0], sp, tc


def best_of_grid(v, speeds, tcvs):
    i, j = np.unravel_index(np.argmax(v), v.shape)
    return float(v[i, j]), float(speeds[i]), int(tcvs[j])


def optimise(idx, wts=None, sets=None, screen_n=None, coarse=2, top=20, rng=None, verbose=False):
    """Staged search.  Stage 1: every candidate set on a screening subsample (<= screen_n worlds drawn with
    the weights, coarse speed grid); stage 2: the `top` best sets on all given worlds with the full grid.
    Returns list of (value, U, speed, tcv) sorted best first (values = weighted success probabilities)."""
    idx = np.asarray(idx)
    wts = np.full(len(idx), 1.0 / len(idx)) if wts is None else np.asarray(wts, float) / np.sum(wts)
    sets = all_upgrade_sets() if sets is None else sets
    rng = np.random.default_rng(0) if rng is None else rng
    if screen_n is not None and len(idx) > screen_n:
        sel = rng.choice(len(idx), screen_n, replace=False, p=wts)
        sidx, sw = idx[sel], np.full(screen_n, 1.0 / screen_n)
    else:
        sidx, sw = idx, wts
    if len(sets) > top:
        v, sp, tc = grid_values_multi(sidx, sw, sets, speeds=W.DESIGN_SPEEDS[::coarse])
        sc = v.reshape(len(sets), -1).max(1)
        order = np.argsort(-sc, kind="stable")[:top]
        cand = [sets[i] for i in order]
        if verbose:
            print("screen top:", [(round(float(sc[i]), 3), sets[i]) for i in order[:5]], flush=True)
    else:
        cand = sets
    v, sp, tc = grid_values_multi(idx, wts, cand)
    res = []
    for j, U in enumerate(cand):
        val, s_, t_ = best_of_grid(v[j], sp, tc)
        res.append((val, U, s_, t_))
    res.sort(key=lambda t: -t[0])
    return res
