"""Blind value s0 = max over designs of P_prior(success), estimated on the large feasible prior sample.

1. success matrix S (plants x reference-grid designs) from data/prior chunks;
2. split plants A (2/3, selection) / B (1/3, held-out evaluation);
3. best grid design on A, then continuous coordinate search (log-space, 3 sig. digits) around the top-10 grid
   designs, maximizing success on A;
4. s0 := held-out success of the selected design on B (unbiased for that design; a lower bound on the true max),
   with Wilson 95% CI; also report in-sample maxima (upward biased) as an upper reference.
-> out/s0.json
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
import sim as SM  # noqa: E402
import prior_sample as PS  # noqa: E402


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def evaluate(pl, d, idx=None):
    idx = np.arange(pl.n) if idx is None else idx
    o = SM.grade_pairs(pl, np.array([d]), idx, np.zeros(len(idx), dtype=np.int64), early=True, mfirst=False)
    return o[:, 0] > 0.5


def coord_search(pl, idxA, d0, max_rounds=8):
    names = ["Kp", "Ki", "Kd", "Tf"]
    cur = dict(zip(names, d0))
    best = evaluate(pl, [cur[n] for n in names], idxA).mean()
    for step in (1.5, 1.2, 1.07):
        for _ in range(max_rounds):
            improved = False
            for n in names:
                for f in (step, 1 / step):
                    c = dict(cur)
                    c[n] = PL.sig3(c[n] * f) if c[n] > 0 else (0.01 if n == "Kd" and f > 1 else 0.0)
                    if not PL.design_ok(c):
                        continue
                    v = evaluate(pl, [c[m] for m in names], idxA).mean()
                    if v > best + 1e-12:
                        best, cur, improved = v, c, True
            if not improved:
                break
    return cur, best


def main():
    t0 = time.time()
    z = PS.load()
    feas = z["feas"]
    th = {k: v[feas] for k, v in z["th"].items()}
    S = z["S"][feas]
    G = z["grid"]
    ts = z["tstar"][feas]
    P = len(ts)
    rng = np.random.default_rng(PL.SEED_BASE + PL.FAMILY_OFFSET + 77)
    perm = rng.permutation(P)
    A, B = perm[: 2 * P // 3], perm[2 * P // 3:]
    colA = S[A].mean(0)
    col_all = S.mean(0)
    jA = int(np.argmax(colA))
    print(f"P={P} feasible of {len(feas)}; grid best in-sample(all)={col_all.max():.4f}; A-best={colA[jA]:.4f} "
          f"held-out B={S[B, jA].mean():.4f}", flush=True)
    pl = SM.Plants(th, Ts=SM.ts_from_tstar(ts))
    # sanity: kernel agrees with stored matrix for the A-best design
    chk = evaluate(pl, G[jA])
    print("kernel/matrix agreement on grid-best design:", float(np.mean(chk == S[:, jA])), flush=True)
    top = np.argsort(-colA)[:10]
    results = []
    for j in top:
        d, vA = coord_search(pl, A, G[j])
        results.append((vA, d, int(j)))
        print("refined", G[j], colA[j], "->", d, vA, flush=True)
    results.sort(key=lambda r: -r[0])
    vA, dbest, j0 = results[0]
    sB = evaluate(pl, [dbest[n] for n in ["Kp", "Ki", "Kd", "Tf"]], B)
    kB, nB = int(sB.sum()), len(B)
    s_all = evaluate(pl, [dbest[n] for n in ["Kp", "Ki", "Kd", "Tf"]]).mean()
    gridB = S[B, jA]
    out = dict(
        n_base=int(len(feas)), n_feasible=int(P), feasible_rate=float(feas.mean()),
        grid_size=int(len(G)),
        grid_best_in_sample_all=float(col_all.max()), grid_best_design_all=G[int(np.argmax(col_all))].tolist(),
        grid_best_A=float(colA[jA]), grid_best_A_heldout_B=float(gridB.mean()),
        grid_best_A_heldout_B_CI=wilson(int(gridB.sum()), nB),
        blind_design=dbest, refined_in_sample_A=float(vA), refined_in_sample_all=float(s_all),
        s0=kB / nB, s0_CI95=wilson(kB, nB), s0_upper95=wilson(kB, nB)[1], nA=int(len(A)), nB=int(nB),
        s0_note="s0 = held-out (B) success of the blind design selected/refined on A; in-sample maxima are "
                "upward-biased references. Restricted to the grid plus refinement, s0 is a lower bound on the "
                "supremum over the continuous design space; the CI is the sampling interval of the selected design's "
                "held-out value, not a bound on that restriction bias. A cross-entropy search of the continuous space "
                "(s0_continuous.py, out/s0_continuous.json) found no design better than this one out of sample.",
        top_refined=[dict(in_sample_A=r[0], design=r[1], from_grid=G[r[2]].tolist()) for r in results],
        secs=round(time.time() - t0, 1))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "out", "s0.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "top_refined"}, indent=1))


if __name__ == "__main__":
    main()
