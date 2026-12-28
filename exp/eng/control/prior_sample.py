"""Large prior sample with per-plant settling times of every reference-grid design (sparse), for s0 and
for the reference agents' particle pools.  Chunked: data/prior/chunk_XXX.npz (resumable).

usage: prior_sample.py <n_chunks> [chunk_size=500] [seed_offset=1000]
Each chunk: base-prior plants (all, incl. infeasible) + T* + sparse (plant, design, settle) for settle <= 3*T_ub.
"""
import os
import sys
import time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plant as PL  # noqa: E402
import sim as SM  # noqa: E402

OUT = os.path.join(HERE, "data", "prior")


def run_chunk(c, size, seed_off, G):
    fn = os.path.join(OUT, f"chunk_{c:03d}.npz")
    if os.path.exists(fn):
        return
    rng = np.random.default_rng(PL.SEED_BASE + PL.FAMILY_OFFSET + seed_off + c)
    th = PL.sample_base(rng, size)
    pl = SM.Plants(th)
    t0 = time.time()
    St, ts = SM.settle_matrix(pl, G)
    pi, di = np.nonzero(np.isfinite(St))
    np.savez_compressed(fn + ".tmp.npz", thm=PL.th_matrix(th), tstar=ts, pi=pi.astype(np.int32),
                        di=di.astype(np.int32), st=St[pi, di].astype(np.float32), grid=G)
    os.replace(fn + ".tmp.npz", fn)
    print(f"chunk {c} done in {time.time() - t0:.0f}s feasible={np.mean(ts <= PL.SPEC['Tstar_max']):.3f}", flush=True)


def load(dirname=OUT, alpha=None):
    """concatenate chunks -> dict(th, tstar, feasible mask, S (bool P x D at alpha), St sparse, grid)"""
    alpha = PL.SPEC["alpha"] if alpha is None else alpha
    fs = sorted(f for f in os.listdir(dirname) if f.startswith("chunk_") and f.endswith(".npz") and "tmp" not in f)
    thm, ts, S, G = [], [], [], None
    for f in fs:
        z = np.load(os.path.join(dirname, f))
        G = z["grid"]
        P = len(z["tstar"])
        Ts = SM.ts_from_tstar(z["tstar"])
        m = np.zeros((P, len(G)), bool)
        ok = z["st"] <= Ts[z["pi"]] + 1e-6
        m[z["pi"][ok], z["di"][ok]] = True
        thm.append(z["thm"]); ts.append(z["tstar"]); S.append(m)
    thm = np.concatenate(thm); ts = np.concatenate(ts); S = np.concatenate(S)
    th = {k: thm[:, i] for i, k in enumerate(PL.KEYS)}
    th["res"] = th["res"] > 0.5; th["rhp"] = th["rhp"] > 0.5
    feas = ts <= PL.SPEC["Tstar_max"]
    return dict(th=th, tstar=ts, feas=feas, S=S, grid=G, files=fs)


if __name__ == "__main__":
    n = int(sys.argv[1]); size = int(sys.argv[2]) if len(sys.argv) > 2 else 500
    off = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
    os.makedirs(OUT, exist_ok=True)
    G = SM.design_grid()
    for c in range(n):
        run_chunk(c, size, off, G)
