"""Shared helpers for the v2 games (sets R and M)."""
import itertools
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, EXP)
from wordle import ALL_GREEN, N_PATTERNS, code_str, fb_code, feedback, pattern_matrix  # noqa: E402,F401

OUT2 = os.path.join(HERE, "out")
DATA2 = os.path.join(HERE, "data")
SEC2 = os.path.join(HERE, "secrets")
FIGS = os.path.abspath(os.path.join(EXP, "..", "paper", "figs"))
LEAN_FB = os.path.abspath(os.path.join(EXP, "..", "lean", "MTI", ".lake", "build", "bin", "wordle_fb"))

ALPHA = "ABCDEF"
M_STRINGS = ["".join(t) for t in itertools.product(ALPHA, repeat=5)]  # 7776, lexicographic
M_IDX = {s: i for i, s in enumerate(M_STRINGS)}
NM = len(M_STRINGS)


def load1(name):
    return [w.strip() for w in open(os.path.join(EXP, "data", name)) if w.strip()]


def load_secrets():
    return json.load(open(os.path.join(SEC2, "games2.json")))


def m_pattern_matrix():
    """[7776 guesses x 7776 secrets] uint8 pattern codes for set M (cached)."""
    p = os.path.join(OUT2, "patterns_M.npy")
    if os.path.exists(p):
        return np.load(p)
    os.makedirs(OUT2, exist_ok=True)
    low = [s.lower() for s in M_STRINGS]
    P = pattern_matrix(low, low)
    np.save(p, P)
    return P


def r_pattern_matrix():
    """[12972 allowed guesses x 12972 allowed-as-candidates] uint8 pattern codes for set R prior (b) (cached)."""
    p = os.path.join(OUT2, "patterns_allowed_x_allowed.npy")
    if os.path.exists(p):
        return np.load(p, mmap_mode="r")
    os.makedirs(OUT2, exist_ok=True)
    alw = load1("allowed.txt")
    P = np.empty((len(alw), len(alw)), np.uint8)
    for s in range(0, len(alw), 1024):
        P[s:s + 1024] = pattern_matrix(alw[s:s + 1024], alw)
    np.save(p, P)
    return P


def entropies(P, C):
    """Expected information (bits) of the feedback of every guess row of P on uniform candidates C."""
    n = len(C)
    G = P.shape[0]
    sub = np.asarray(P[:, C], dtype=np.int64)
    flat = (np.arange(G, dtype=np.int64)[:, None] * N_PATTERNS + sub).ravel()
    cnt = np.bincount(flat, minlength=G * N_PATTERNS).reshape(G, N_PATTERNS).astype(np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(cnt > 0, cnt * np.log2(cnt), 0.0).sum(1)
    return np.log2(n) - t / n


def bootstrap_ci(x, B=10_000, seed=2027, stat=np.mean):
    x = np.asarray(x, float)
    if len(x) == 0:
        return [float("nan")] * 2
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(B, len(x)))
    v = stat(x[idx], axis=1) if stat in (np.mean, np.median) else np.array([stat(x[i]) for i in idx])
    return [float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))]
