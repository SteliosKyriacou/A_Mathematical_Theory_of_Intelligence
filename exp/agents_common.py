"""Small shared helpers that need the pattern matrix."""
import numpy as np

from wordle import N_PATTERNS, get_pattern_matrix, load_words


def entropies_first_guess():
    """dict answer-word -> entropy (bits) of its feedback partition over the 2315 answers."""
    ans = load_words("answers.txt")
    alw = load_words("allowed.txt")
    idx = {w: i for i, w in enumerate(alw)}
    P = get_pattern_matrix()[[idx[w] for w in ans]].astype(np.int64)
    n = P.shape[1]
    cnt = np.zeros((len(ans), N_PATTERNS))
    for i in range(len(ans)):
        cnt[i] = np.bincount(P[i], minlength=N_PATTERNS)
    with np.errstate(divide="ignore", invalid="ignore"):
        H = np.log2(n) - np.where(cnt > 0, cnt * np.log2(cnt), 0).sum(1) / n
    return dict(zip(ans, H))
