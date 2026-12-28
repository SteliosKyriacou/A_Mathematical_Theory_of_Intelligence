"""Core Wordle utilities: feedback (two independent implementations), word lists, pattern matrix.

Feedback convention: string of 5 chars over {G,Y,B}. Greens are assigned first; then, left to
right, a non-green guess letter is Yellow iff the answer still has an unconsumed (non-green)
occurrence of that letter, which it then consumes; otherwise Black.
Integer code: sum_i f_i * 3**i with B=0, Y=1, G=2 (so GGGGG = 242).
"""
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "out")
FIGS = os.path.abspath(os.path.join(HERE, "..", "paper", "figs"))
ALL_GREEN = 242
N_PATTERNS = 243


def load_words(name):
    return [w.strip() for w in open(os.path.join(DATA, name)) if w.strip()]


def feedback(guess: str, answer: str) -> str:
    """Reference pure-Python implementation."""
    res = ["B"] * 5
    remaining = {}
    for i in range(5):
        if guess[i] == answer[i]:
            res[i] = "G"
        else:
            remaining[answer[i]] = remaining.get(answer[i], 0) + 1
    for i in range(5):
        if res[i] == "G":
            continue
        c = guess[i]
        if remaining.get(c, 0) > 0:
            res[i] = "Y"
            remaining[c] -= 1
    return "".join(res)


def fb_code(s: str) -> int:
    return sum({"B": 0, "Y": 1, "G": 2}[ch] * 3 ** i for i, ch in enumerate(s))


def code_str(c: int) -> str:
    out = []
    for _ in range(5):
        out.append("BYG"[c % 3])
        c //= 3
    return "".join(out)


def _enc(words):
    return np.frombuffer("".join(words).encode("ascii"), dtype=np.uint8).reshape(len(words), 5) - ord("a")


def pattern_matrix(guesses, answers):
    """Vectorised implementation (independent of `feedback`): uint8 [len(guesses), len(answers)]."""
    G = _enc(guesses).astype(np.int16)
    A = _enc(answers).astype(np.int16)
    ng, na = len(guesses), len(answers)
    out = np.zeros((ng, na), dtype=np.uint8)
    chunk = 2048
    pw = np.array([1, 3, 9, 27, 81], dtype=np.int32)
    for s in range(0, ng, chunk):
        g = G[s:s + chunk][:, None, :]  # (c,1,5)
        a = A[None, :, :]  # (1,na,5)
        green = g == a  # (c,na,5)
        # counts of each letter among non-green answer positions
        cnt = np.zeros((g.shape[0], na, 26), dtype=np.int8)
        a_b = np.broadcast_to(a, green.shape)
        for i in range(5):
            ng_mask = ~green[:, :, i]
            idx = a_b[:, :, i]
            cnt += (np.arange(26, dtype=np.int16)[None, None, :] == idx[:, :, None]) * ng_mask[:, :, None]
        code = np.zeros(green.shape[:2], dtype=np.int32)
        g_b = np.broadcast_to(g, green.shape)
        for i in range(5):
            gi = green[:, :, i]
            letter = g_b[:, :, i]
            avail = np.take_along_axis(cnt, letter[:, :, None].astype(np.int64), axis=2)[:, :, 0]
            yel = (~gi) & (avail > 0)
            # consume
            onehot = (np.arange(26)[None, None, :] == letter[:, :, None]) & yel[:, :, None]
            cnt -= onehot.astype(np.int8)
            code += pw[i] * (2 * gi + yel)
        out[s:s + chunk] = code.astype(np.uint8)
    return out


def get_pattern_matrix():
    """Cached [allowed x answers] pattern matrix (allowed.txt order x answers.txt order)."""
    path = os.path.join(OUT, "patterns_allowed_x_answers.npy")
    if os.path.exists(path):
        return np.load(path)
    os.makedirs(OUT, exist_ok=True)
    M = pattern_matrix(load_words("allowed.txt"), load_words("answers.txt"))
    np.save(path, M)
    return M
