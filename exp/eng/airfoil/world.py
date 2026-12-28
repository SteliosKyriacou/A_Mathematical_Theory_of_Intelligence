"""World model for the airfoil family: design x theta matrices, observation codes, reference agents.

Designs d = (shape index si, commanded-angle index ai), d = si*len(ACMD) + ai   (80*49 = 3920 designs)
Worlds  th = (offset index di, flow index fi), th = di*len(FLOWS) + fi        (25*9 = 225 worlds, uniform)
True angle index into ALPHA_GRID = idx(ACMD[ai]) + (DELTAS[di] / 0.25)  (always on the grid).
"""
import numpy as np

from common import (OBS_MODE, ACMD, ALPHA_GRID, CD_HI, CD_Q, CL_HI, CL_LO, CL_Q, CM_HI, CM_LO, CM_Q, DELTAS, FLOWS,
                    N_CD, N_CM, SHAPES, load_table)

NS, NA, ND, NF = len(SHAPES), len(ACMD), len(DELTAS), len(FLOWS)
NDES, NTH = NS * NA, ND * NF


def fill_isolated(CL, CD, CM, maxgap=2):
    """Deterministic fallback: interior runs of <= maxgap unconverged grid angles that are bracketed by
    converged points are filled by linear interpolation in alpha (documented). Longer runs stay NaN (=NC)."""
    CL, CD, CM = CL.copy(), CD.copy(), CM.copy()
    nfill = 0
    for s in range(CL.shape[0]):
        for f in range(CL.shape[1]):
            ok = np.isfinite(CL[s, f])
            i = 0
            n = len(ok)
            while i < n:
                if ok[i]:
                    i += 1
                    continue
                j = i
                while j < n and not ok[j]:
                    j += 1
                if i > 0 and j < n and (j - i) <= maxgap:
                    for k in range(i, j):
                        w = (k - (i - 1)) / (j - (i - 1))
                        for A in (CL, CD, CM):
                            A[s, f, k] = (1 - w) * A[s, f, i - 1] + w * A[s, f, j]
                        nfill += 1
                i = j
    return CL, CD, CM, nfill


_CACHE = {}


def world_arrays():
    """Returns dict with VCL, VCD, VCM (NDES x NTH) float (NaN = NC), OBS codes (NDES x NTH) int64, T (NDES,) thickness %."""
    if "W" in _CACHE:
        return _CACHE["W"]
    CL, CD, CM = load_table()
    CL, CD, CM, nfill = fill_isolated(CL, CD, CM)
    a0 = int(np.where(np.isclose(ALPHA_GRID, ACMD[0]))[0][0])
    si = np.repeat(np.arange(NS), NA)                       # (NDES,)
    ai = np.tile(np.arange(NA), NS)
    di = np.repeat(np.arange(ND), NF)                       # (NTH,)
    fi = np.tile(np.arange(NF), ND)
    dsteps = np.round(DELTAS / 0.25).astype(int)
    aidx = a0 + ai[:, None] + dsteps[di][None, :]           # (NDES, NTH)
    VCL = CL[si[:, None], fi[None, :], aidx]
    VCD = CD[si[:, None], fi[None, :], aidx]
    VCM = CM[si[:, None], fi[None, :], aidx]
    W = {"VCL": VCL, "VCD": VCD, "VCM": VCM, "OBS": obs_codes(VCL, VCD, VCM),
         "T": np.array([SHAPES[s][2] for s in si]), "nfill": nfill}
    _CACHE["W"] = W
    return W


def obs_codes(VCL, VCD, VCM):
    """Integer code of the quantized observation; 0 = not converged. Identical to common.quantize."""
    nc = ~np.isfinite(VCL)
    cl = np.where(nc, 0.0, VCL)
    cd = np.where(nc, 0.0, VCD)
    cm = np.where(nc, 0.0, VCM)
    clb = np.clip(np.round(np.round(cl / CL_Q) * CL_Q - CL_LO, 6) / CL_Q, 0, round((CL_HI - CL_LO) / CL_Q))
    clb = np.round(clb).astype(np.int64)
    cdb = np.round(cd / CD_Q).astype(np.int64)
    cdb = np.where(cd > CD_HI + CD_Q / 2, N_CD - 1, np.minimum(cdb, N_CD - 2))
    cmb = np.clip(np.round((np.round(cm / CM_Q) * CM_Q - CM_LO) / CM_Q), 0, round((CM_HI - CM_LO) / CM_Q)).astype(np.int64)
    code = {"full": 1 + (clb * N_CD + cdb) * N_CM + cmb, "clcm": 1 + clb * N_CM + cmb, "cl": 1 + clb}[OBS_MODE]
    return np.where(nc, 0, code)


def success_matrix(task, W=None):
    """S[d, th] boolean: design d meets task spec in world th."""
    W = W or world_arrays()
    with np.errstate(invalid="ignore"):
        S = (np.abs(W["VCL"] - task["cl_target"]) <= task["cl_tol"] + 1e-12) & (W["VCD"] <= task["cd_max"]) & \
            (np.abs(W["VCM"]) <= task["cm_max"]) & np.isfinite(W["VCL"])
    S &= (W["T"] >= round(100 * task["t_min"]))[:, None]
    return S


def blind(S):
    v = S.mean(1)
    d = int(np.argmax(v))
    return float(v[d]), d


def best_design(S, C):
    """Posterior-optimal design for uniform posterior on index set C (ties -> lowest index)."""
    v = S[:, C].sum(1)
    d = int(np.argmax(v))
    return d, int(v[d])


def partition(codes):
    """Group positions by code value -> list of index arrays."""
    order = np.argsort(codes, kind="stable")
    sc = codes[order]
    cuts = np.flatnonzero(np.diff(sc)) + 1
    return np.split(order, cuts)


def entropies(OBS, C):
    """Shannon entropy (bits) of the observation of every candidate query over uniform C."""
    sub = np.sort(OBS[:, C], axis=1)
    n = sub.shape[1]
    if n <= 1:
        return np.zeros(OBS.shape[0])
    new = np.ones_like(sub, dtype=bool)
    new[:, 1:] = sub[:, 1:] != sub[:, :-1]
    # run lengths
    H = np.zeros(OBS.shape[0])
    idx = np.arange(n)
    for r in range(OBS.shape[0]):
        starts = idx[new[r]]
        cnt = np.diff(np.append(starts, n))
        p = cnt / n
        H[r] = -(p * np.log2(p)).sum()
    return H


def entropies_fast(OBS, C):
    sub = np.sort(OBS[:, C], axis=1)
    n = sub.shape[1]
    if n <= 1:
        return np.zeros(OBS.shape[0])
    # entropy = log2 n - (1/n) sum_c cnt_c log2 cnt_c ; compute run lengths via cumulative trick
    new = np.ones_like(sub, dtype=bool)
    new[:, 1:] = sub[:, 1:] != sub[:, :-1]
    run_id = np.cumsum(new, axis=1) - 1                     # run index per entry
    rows = np.repeat(np.arange(sub.shape[0]), n)
    cnt = np.zeros((sub.shape[0], n))
    np.add.at(cnt, (rows, run_id.ravel()), 1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(cnt > 0, cnt * np.log2(np.maximum(cnt, 1)), 0).sum(1)
    return np.log2(n) - t / n


# ---------------- reference agents (exact expectation over the uniform prior via decision trees) -------------
def run_tree(S, OBS, K, chooser, C=None, depth=0, transcript=()):
    """Recursively evaluates an adaptive agent. chooser(C, depth, transcript) -> query design index.
    Returns (n_successes summed over worlds in C, n_leaves, leaves list of (C, design))."""
    if C is None:
        C = np.arange(S.shape[1])
    if depth == K or len(C) == 0:
        d, v = best_design(S, C)
        return v, 1, [(C, d)]
    q = chooser(C, depth, transcript)
    tot, leaves, L = 0, 0, []
    for part in partition(OBS[q, C]):
        Cp = C[part]
        o = int(OBS[q, Cp[0]])
        v, nl, ll = run_tree(S, OBS, K, chooser, Cp, depth + 1, transcript + ((q, o),))
        tot += v
        leaves += nl
        L += ll
    return tot, leaves, L


def random_chooser(seed):
    rng = np.random.default_rng(seed)
    seq = rng.permutation(NDES)  # queries are fixed in advance (non-adaptive), distinct

    def ch(C, depth, transcript):
        return int(seq[depth])
    return ch


def greedy_chooser(S, OBS, topn=48):
    """Decision-aware greedy: among the top-`topn` queries by observation entropy over the current
    consistent set (plus the current posterior-optimal design), pick the one maximizing the expected
    posterior-optimal success after observing it (one-step lookahead). Ties -> higher entropy, lower index."""
    Sf = S.astype(np.float32)

    def ch(C, depth, transcript):
        H = entropies_fast(OBS, C)
        cand = list(np.argsort(-H, kind="stable")[:topn])
        d0, _ = best_design(S, C)
        if d0 not in cand:
            cand.append(d0)
        best, bkey = None, None
        SC = Sf[:, C]
        for q in cand:
            parts = partition(OBS[q, C])
            M = np.zeros((len(C), len(parts)), dtype=np.float32)
            for j, p in enumerate(parts):
                M[p, j] = 1
            val = float((SC @ M).max(0).sum())
            key = (val, H[q], -q)
            if bkey is None or key > bkey:
                best, bkey = int(q), key
        return best
    return ch


def info_chooser(OBS):
    """Pure information-greedy: maximize observation entropy over the consistent set (ties -> lowest index)."""
    def ch(C, depth, transcript):
        H = entropies_fast(OBS, C)
        return int(np.argmax(H))
    return ch


def agent_on_world(S, OBS, K, chooser, th):
    """Run an agent against one true world (as the referee would); returns (success, queries, design)."""
    C = np.arange(S.shape[1])
    tr = []
    for depth in range(K):
        q = chooser(C, depth, tuple(tr))
        o = OBS[q, th]
        tr.append((q, int(o)))
        C = C[OBS[q, C] == o]
    d, _ = best_design(S, C)
    return bool(S[d, th]), tr, d
