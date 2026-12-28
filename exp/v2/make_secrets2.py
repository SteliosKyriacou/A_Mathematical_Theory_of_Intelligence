"""Build the secret file for the second referee (sets R and M).  Run once; output is deterministic.

  SET R  (ids r01..r30): actual NYT Wordle answers 2026-11-27 .. 2026-12-26 (contests #1987..#2016), taken from
         the NYT endpoint https://www.nytimes.com/svc/wordle/v2/YYYY-MM-DD.json (field `solution`; raw responses
         kept in secrets/raw/nyt_*.json) and cross-checked against an independent public archive
         (beebom.com/puzzle/past-wordle-answers, snapshot secrets/raw/beebom_past_answers.md).
         The id order is a random permutation of the 30 days (numpy default_rng(2027).permutation(30)).
  SET O  (ids o01..o40): the same 40 words as referee 1 (g01..g40), re-ordered by default_rng(2028).permutation(40).
  SET M  (ids m01..m30): uniformly random strings of length 5 over {A..F} (iid, repeats allowed), drawn with the
         SAME generator right after the permutation: rng.integers(0, 7776, size=30), decoded base-6 with the
         first character most significant (index i -> lexicographic i-th string of itertools.product('ABCDEF', 5)).

Output: secrets/games2.json   (never put this path in anything shown to players)
"""
import datetime
import glob
import itertools
import json
import os
import re

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SEC = os.path.join(HERE, "secrets")
RAW = os.path.join(SEC, "raw")
DATA1 = os.path.join(HERE, "..", "data")
D0 = datetime.date(2026, 11, 27)
C0 = 1987


def main():
    ans2315 = set(open(os.path.join(DATA1, "answers.txt")).read().split())
    allowed = set(open(os.path.join(DATA1, "allowed.txt")).read().split())
    # NYT raw
    days = []
    for i in range(30):
        d = D0 + datetime.timedelta(i)
        j = json.load(open(os.path.join(RAW, f"nyt_{d}.json")))
        assert j["print_date"] == str(d) and j["days_since_launch"] == C0 + i, j
        days.append({"date": str(d), "contest": C0 + i, "word": j["solution"].lower(), "editor": j.get("editor")})
    # cross-check with the independent archive snapshot
    md = open(os.path.join(RAW, "beebom_past_answers.md")).read()
    arch = {int(n): w.lower() for n, w in re.findall(r"\|\s*\w+ \d+, 2026\s*\|\s*(\d+)\s*\|\s*([A-Z]{5})\s*\|", md)}
    for d in days:
        assert arch[d["contest"]] == d["word"], (d, arch.get(d["contest"]))
    rng = np.random.default_rng(2027)
    perm = rng.permutation(30)
    R = {}
    for k, p in enumerate(perm):
        d = days[p]
        R[f"r{k + 1:02d}"] = {**d, "in_original_2315": d["word"] in ans2315, "in_allowed_12972": d["word"] in allowed}
    strings = ["".join(t) for t in itertools.product("ABCDEF", repeat=5)]
    mi = rng.integers(0, 7776, size=30)
    M = {f"m{k + 1:02d}": {"word": strings[i], "index": int(i)} for k, i in enumerate(mi)}
    # SET O: the 40 words of the first referee (g01..g40), new order (seed 2028)
    old = json.load(open(os.path.join(DATA1, "ai_game_secrets.json")))["games"]
    gids = sorted(old)
    perm_o = np.random.default_rng(2028).permutation(len(gids))
    O = {f"o{k + 1:02d}": {**old[gids[p]], "orig_game": gids[p]} for k, p in enumerate(perm_o)}
    extra_valid = sorted(d["word"] for d in days if d["word"] not in allowed)
    out = {"seed": 2027,
           "R": {"source": "https://www.nytimes.com/svc/wordle/v2/YYYY-MM-DD.json (solution); cross-checked vs "
                           "beebom.com/puzzle/past-wordle-answers (all 30 agree)",
                 "dates": [str(D0), str(D0 + datetime.timedelta(29))], "contests": [C0, C0 + 29],
                 "extra_valid_guesses_not_in_allowed": extra_valid,
                 "n_in_original_2315": sum(v["in_original_2315"] for v in R.values()),
                 "max_guesses": 6, "games": R},
           "M": {"alphabet": "ABCDEF", "length": 5, "n_secrets": 7776, "max_guesses": 10, "games": M},
           "O": {"source": "exp/data/ai_game_secrets.json (same 40 words as referee 1 g01..g40), "
                           "order numpy default_rng(2028).permutation(40) of sorted g-ids",
                 "max_guesses": 6, "games": O}}
    json.dump(out, open(os.path.join(SEC, "games2.json"), "w"), indent=1)
    print(json.dumps({k: (v if k != "games" else None) for k, v in out["R"].items()}, indent=1))
    print({g: v["word"] for g, v in M.items()})
    print("distinct M secrets:", len(set(v["word"] for v in M.values())))


if __name__ == "__main__":
    main()
