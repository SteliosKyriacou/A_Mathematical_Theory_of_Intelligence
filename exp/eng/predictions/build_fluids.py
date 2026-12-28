"""Finite surrogate of the HYDRAULICS family for the prediction tests (offline simulator only).
Worlds: a uniform random sample of the 163,800 enumerated worlds, conditioned on feasibility (some admissible
design succeeds), as in the official prior.  Designs: all 900 upgrade sets x 41 pump speeds (36,900), graded on
every sampled world.  Experiments: a fixed pool of configurations (all single closures at nominal speed, every
pump speed x TCV in {0,5,9}, plus random valid configurations) x 12 gauge nodes, plus every configuration used
by an AI player (for the AI plan-value curves).  Outcome = 4-m pressure bin (16 levels).
  python build_fluids.py [n_sample] [workers] -> cache/fluids.npz
"""
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FAM = os.path.join(os.path.dirname(HERE), "fluids")
sys.path.insert(0, FAM)
import agents as AG  # noqa: E402
import design_opt as DO  # noqa: E402
import world as W  # noqa: E402

SEED = 2027 + 400 + 77_000
N_CFG = 150


def grade_chunk(idx):
    sets = DO.all_upgrade_sets()
    ns = len(W.DESIGN_SPEEDS)
    out = np.zeros((len(sets), len(idx), ns), bool)
    UV = np.array([W.upgrade_vector(u) for u in sets])
    step = 12
    for j0 in range(0, len(sets), step):
        nc = len(UV[j0:j0 + step])
        ok = W.evaluate_grid(np.tile(idx, nc), np.repeat(UV[j0:j0 + step], len(idx), 0), W.DESIGN_SPEEDS, [0])
        out[j0:j0 + nc] = ok.reshape(nc, len(idx), ns)
    return out.transpose(0, 2, 1).reshape(len(sets) * ns, len(idx))   # design index = set * 41 + speed


def ai_configs():
    cfgs = []
    for line in open(os.path.join(FAM, "data", "referee_log.jsonl")):
        r = json.loads(line)
        if r.get("kind") != "query" or str(r.get("player", "")).startswith("test"):
            continue
        q = r["query"]
        closed = tuple(sorted(W.PIPE_IDS.index(p) for p in q.get("close", [])))
        cfgs.append((closed, float(q["pump_speed"]), int(q.get("tcv", 0))))
    return sorted(set(cfgs))


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    rng = np.random.default_rng(SEED)
    idx = np.sort(rng.choice(W.N_THETA, n, replace=False))
    t0 = time.time()
    chunks = np.array_split(idx, max(1, n // 50))
    with Pool(workers) as p:
        parts = p.map(grade_chunk, chunks)
    S = np.concatenate(parts, 1)
    feas = S.any(0)
    print("graded", S.shape, "feasible", feas.mean(), round(time.time() - t0), flush=True)
    idx, S = idx[feas], S[:, feas]
    cfgs = AG.candidate_configs(np.random.default_rng(SEED + 1), N_CFG)
    aic = ai_configs()
    allc = list(dict.fromkeys(cfgs + aic))
    P = W.run_experiments_multi(idx, allc)                  # (ncfg, N, 12)
    Q = W.quantize(P)
    OBS = Q.transpose(0, 2, 1).reshape(len(allc) * 12, len(idx)).astype(np.int8)
    os.makedirs(os.path.join(HERE, "cache"), exist_ok=True)
    np.savez_compressed(os.path.join(HERE, "cache", "fluids.npz"), idx=idx, S=np.packbits(S, axis=1),
                        nS=S.shape[1], OBS=OBS, n_pool=len(cfgs) * 12,
                        cfgs=np.array([json.dumps([list(c[0]), c[1], c[2]]) for c in allc]))
    print("saved", len(idx), "worlds", OBS.shape, "experiments (pool", len(cfgs) * 12, ")", round(time.time() - t0),
          flush=True)


if __name__ == "__main__":
    main()
