"""Write data/fb_vectors.txt: 'guess answer expected' for all 2315x2315 answer pairs,
100k random (allowed guess, answer) pairs (seed 2026), and hand-checked edge cases.
The two independent implementations in wordle.py (pure-Python `feedback` and the vectorised
`pattern_matrix`) must agree on every line."""
import os
import random
from multiprocessing import Pool

import numpy as np

from wordle import DATA, code_str, fb_code, feedback, get_pattern_matrix, load_words

# Hand-checked edge cases (expected values derived by hand from the rules; see RESULTS.md)
EDGE = [
    ("speed", "abide", "BBYBY"),  # one 'e' in answer, at pos 4 (non-green) -> first 'e' Y, second B; d yellow
    ("speed", "erase", "YBYYB"),  # s Y; p B; e(2) Y, e(3) Y (two e's in answer), d B
    ("eerie", "elder", "GYYBB"),  # e0 G; one non-green e left -> e1 Y, e4 B; r Y
    ("eerie", "eerie", "GGGGG"),
    ("eerie", "there", "YBYBG"),  # e4 G first; one other e -> e0 Y, e1 B
    ("eerie", "sheep", "YYBBB"),
    ("abbey", "kebab", "YYGYB"),  # b2 G; b at answer pos4 remains -> b1 Y
    ("babes", "abbey", "YYGGB"),
    ("lolly", "alloy", "YYGBG"),
    ("lolly", "llama", "GBYBB"),  # l0 G; one l left -> l2 Y, l3 B
    ("geese", "eerie", "BGYBG"),
    ("crane", "crane", "GGGGG"),
    ("zzzzz", "abcde", "BBBBB"),
    ("aaaaa", "aback", "GBGBB"),
    ("mamma", "madam", "GGYBY"),
    ("added", "dread", "YYBYG"),  # d4 G; one d left -> d1 Y, d2 B
]


def check_edges():
    bad = []
    for g, a, e in EDGE:
        f = feedback(g, a)
        if f != e:
            bad.append((g, a, e, f))
    return bad


def rows(args):
    i, answers = args
    g = answers[i]
    return "".join(f"{g} {a} {feedback(g, a)}\n" for a in answers)


if __name__ == "__main__":
    answers = load_words("answers.txt")
    allowed = load_words("allowed.txt")
    bad = check_edges()
    if bad:
        print("EDGE CASE DISAGREEMENTS (hand value vs implementation):")
        for b in bad:
            print("  ", b)
        raise SystemExit(1)
    M = get_pattern_matrix()
    aidx = {w: i for i, w in enumerate(allowed)}
    # cross-check vectorised vs reference on all answer pairs + random pairs
    with Pool(16) as p:
        blocks = p.map(rows, [(i, answers) for i in range(len(answers))], chunksize=32)
    n_mis = 0
    for i, blk in enumerate(blocks):
        r = M[aidx[answers[i]]]
        for j, line in enumerate(blk.splitlines()):
            if fb_code(line[12:]) != r[j]:
                n_mis += 1
    rng = random.Random(2026)
    rnd = []
    for _ in range(100_000):
        gi = rng.randrange(len(allowed))
        ai = rng.randrange(len(answers))
        f = feedback(allowed[gi], answers[ai])
        if code_str(int(M[gi, ai])) != f:
            n_mis += 1
        rnd.append(f"{allowed[gi]} {answers[ai]} {f}\n")
    assert n_mis == 0, n_mis
    path = os.path.join(DATA, "fb_vectors.txt")
    with open(path, "w") as fh:
        fh.write("".join(f"{g} {a} {e}\n" for g, a, e in EDGE))
        for blk in blocks:
            fh.write(blk)
        fh.write("".join(rnd))
    n = len(EDGE) + len(answers) ** 2 + len(rnd)
    print(f"wrote {path}: {n} lines; reference vs vectorised implementation mismatches: {n_mis}")
    # summary stats
    print("distinct patterns realised among answer pairs:", len(np.unique(M[[aidx[w] for w in answers]])))
