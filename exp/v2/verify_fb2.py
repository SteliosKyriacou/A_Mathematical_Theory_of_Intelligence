"""Differential test of the v2 feedback implementations against the Lean-verified executable `wordle_fb`.

  M: ALL 7776 x 7776 = 60,466,176 (guess, secret) pairs: Lean vs vectorised pattern matrix (used by the reference
     agents) vs pure-Python `wordle.feedback` (used by referee2.py).
  R: all 12972 allowed guesses x 30 R answers (Lean vs vectorised vs pure-Python), plus 2,000,000 random
     (allowed, allowed) pairs (seed 2027) checking the allowed x allowed matrix used by the prior-(b) Bayes solver.
Output: out/fb_verify2.json
"""
import json
import os
import subprocess
from multiprocessing import Pool

import numpy as np

from common2 import (LEAN_FB, M_STRINGS, OUT2, code_str, feedback, load1, load_secrets, m_pattern_matrix,
                     r_pattern_matrix)


def lean(lines):
    r = subprocess.run([LEAN_FB], input=("\n".join(lines) + "\n").encode(), capture_output=True, check=True)
    out = r.stdout.decode().split()
    assert len(out) == len(lines)
    return out


def m_block(gi):
    """Rows gi..gi+63 of the M matrix: returns (#lean_vs_vec mismatches, #python_vs_lean mismatches, n)."""
    low = [s.lower() for s in M_STRINGS]
    P = np.load(os.path.join(OUT2, "patterns_M.npy"), mmap_mode="r")
    bad_v = bad_p = n = 0
    for g in range(gi, min(gi + 64, len(low))):
        lines = [f"{low[g]} {a}" for a in low]
        L = lean(lines)
        vec = [code_str(int(c)) for c in P[g]]
        py = [feedback(low[g], a) for a in low]
        bad_v += sum(x != y for x, y in zip(L, vec))
        bad_p += sum(x != y for x, y in zip(L, py))
        n += len(lines)
    return bad_v, bad_p, n


def r_block(args):
    pairs, rows = args
    alw = load1("allowed.txt")
    P = np.load(os.path.join(OUT2, "patterns_allowed_x_allowed.npy"), mmap_mode="r")
    L = lean([f"{alw[i]} {alw[j]}" for i, j in pairs])
    return sum(L[k] != code_str(int(P[i, j])) for k, (i, j) in enumerate(pairs)), len(pairs)


if __name__ == "__main__":
    m_pattern_matrix()
    r_pattern_matrix()
    res = {}
    with Pool(16) as pool:
        out = pool.map(m_block, range(0, 7776, 64))
    res["M"] = {"pairs": sum(o[2] for o in out), "lean_vs_vectorised_mismatch": sum(o[0] for o in out),
                "lean_vs_python_mismatch": sum(o[1] for o in out)}
    print(res, flush=True)
    sec = load_secrets()
    alw = load1("allowed.txt")
    Rw = [v["word"] for v in sec["R"]["games"].values()]
    lines = [f"{g} {a}" for g in alw for a in Rw]
    L = lean(lines)
    aidx = {w: i for i, w in enumerate(alw)}
    P = r_pattern_matrix()
    vec = [code_str(int(P[i, aidx[a]])) for i in range(len(alw)) for a in Rw]
    py = [feedback(g, a) for g in alw for a in Rw]
    res["R_allowed_x_30"] = {"pairs": len(lines), "lean_vs_vectorised_mismatch": sum(x != y for x, y in zip(L, vec)),
                             "lean_vs_python_mismatch": sum(x != y for x, y in zip(L, py))}
    rng = np.random.default_rng(2027)
    ij = rng.integers(0, len(alw), size=(2_000_000, 2))
    chunks = [([tuple(map(int, p)) for p in ij[s:s + 100_000]], None) for s in range(0, len(ij), 100_000)]
    with Pool(16) as pool:
        out = pool.map(r_block, chunks)
    res["R_allowed_x_allowed_random"] = {"pairs": sum(o[1] for o in out), "lean_vs_vectorised_mismatch": sum(o[0] for o in out)}
    print(json.dumps(res, indent=1))
    json.dump(res, open(os.path.join(OUT2, "fb_verify2.json"), "w"), indent=1)
    assert all(v for v in res.values()) and all(x == 0 for d in res.values() for k, x in d.items() if "mismatch" in k)
    print("ALL OK")
