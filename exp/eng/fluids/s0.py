"""Blind value s0 for the FLUIDS family.

Prior: uniform over the N_THETA = 163,800 enumerated worlds, conditioned on FEASIBILITY (some admissible design
succeeds on the world); the official tasks are drawn from this conditioned prior.
Design space: 900 upgrade sets x 41 pump speeds = 36,900 designs (finite).

Stage A (screen + feasibility): a uniform sample of N_A worlds is graded against ALL 36,900 designs
         -> per-design sample success counts, per-world feasibility (n_ok > 0) -> p_feas estimate (Wilson CI).
Stage B (exact): the TOP_B best upgrade sets of stage A are graded with all 41 speeds on EVERY one of the
         163,800 worlds -> exact unconditioned success counts n(d) for those designs.
Since success implies feasibility, P(success | feasible) = n(d) / (N_THETA * p_feas).
s0 = max_d n(d) / (N_THETA * p_feas); CI from the Wilson interval on p_feas.  A screening upper bound for every
set NOT carried to stage B (Wilson 95% upper bound of its best stage-A sample rate) is also reported.
Outputs out/s0.json, out/s0_stageA.npz.
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design_opt as DO  # noqa: E402
import world as W  # noqa: E402

OUT = os.path.join(HERE, "out")
N_A = 6000
TOP_B = 30
SEED = 2027 + 400 + 9000


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - h, c + h


def grade_sets(idx, sets, chunk_worlds=1200, chunk_sets=12):
    """ok-count per (set, speed) and per-world n_ok over the given sets."""
    ns = len(W.DESIGN_SPEEDS)
    counts = np.zeros((len(sets), ns), np.int64)
    n_ok = np.zeros(len(idx), np.int32)
    t0 = time.time()
    for j0 in range(0, len(sets), chunk_sets):
        chunk = sets[j0:j0 + chunk_sets]
        nc = len(chunk)
        UVc = np.array([W.upgrade_vector(u) for u in chunk])
        for w0 in range(0, len(idx), chunk_worlds):
            ii = idx[w0:w0 + chunk_worlds]
            S = len(ii)
            ok = W.evaluate_grid(np.tile(ii, nc), np.repeat(UVc, S, 0), W.DESIGN_SPEEDS, [0]).reshape(nc, S, ns)
            counts[j0:j0 + nc] += ok.sum(1)
            n_ok[w0:w0 + S] += ok.sum((0, 2)).astype(np.int32)
        if (j0 // chunk_sets) % 10 == 0:
            print(f"   sets {j0 + nc}/{len(sets)}  {time.time() - t0:.0f}s", flush=True)
    return counts, n_ok


def main():
    sets = DO.all_upgrade_sets()
    rng = np.random.default_rng(SEED)
    idxA = np.sort(rng.choice(W.N_THETA, N_A, replace=False))
    print("stage A", len(sets), "sets x", N_A, "worlds", flush=True)
    cA, nokA = grade_sets(idxA, sets)
    feasA = nokA > 0
    nf = int(feasA.sum())
    pf = nf / N_A
    pf_lo, pf_hi = wilson(nf, N_A)
    np.savez_compressed(os.path.join(OUT, "s0_stageA.npz"), idx=idxA, counts=cA, n_ok=nokA, sets=np.array(
        [str(s) for s in sets]))
    best_per_set = cA.max(1)
    order = np.argsort(-best_per_set, kind="stable")
    top = [sets[j] for j in order[:TOP_B]]
    excl_best = int(best_per_set[order[TOP_B]])
    print("stage A done: p_feas", pf, "top sample rates (|feasible)",
          [round(best_per_set[j] / nf, 4) for j in order[:5]], flush=True)
    print("stage B", TOP_B, "sets x all", W.N_THETA, "worlds", flush=True)
    cB, _ = grade_sets(np.arange(W.N_THETA), top)
    flat = np.argsort(-cB.ravel(), kind="stable")[:10]
    nfe = W.N_THETA * pf
    top10 = []
    for f in flat:
        j, s = np.unravel_index(f, cB.shape)
        n = int(cB[j, s])
        top10.append({"upgrades": [{"pipe": W.PIPE_IDS[k], "diameter_mm": d} for k, d in top[j]],
                      "pump_speed": float(W.DESIGN_SPEEDS[s]), "n_success_all_worlds": n,
                      "p_success_unconditioned": n / W.N_THETA, "p_success_feasible": n / nfe})
    b = top10[0]
    nb = b["n_success_all_worlds"]
    res = {"N_THETA": W.N_THETA, "n_designs": len(sets) * len(W.DESIGN_SPEEDS), "n_upgrade_sets": len(sets),
           "stageA_worlds": N_A, "stageA_feasible": nf, "p_feasible": pf, "p_feasible_CI95": [pf_lo, pf_hi],
           "s0": nb / nfe, "s0_CI95": [nb / (W.N_THETA * pf_hi), nb / (W.N_THETA * pf_lo)],
           "s0_unconditioned_exact": nb / W.N_THETA,
           "s0_design": {"upgrades": b["upgrades"], "pump_speed": b["pump_speed"]},
           "excluded_sets_best_sample_rate_feasible": excl_best / nf,
           "excluded_sets_wilson_upper_feasible": wilson(excl_best, nf)[1],
           "top10": top10}
    json.dump(res, open(os.path.join(OUT, "s0.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "top10"}, indent=1))


if __name__ == "__main__":
    main()
