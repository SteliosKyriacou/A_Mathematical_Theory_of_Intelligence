"""HTTP test client for referee2 (player ids start with 'test' -> excluded from analysis by default).

  test_cons  : plays every game of all sets with the first (lexicographic) candidate consistent with the history
               (R/O: over allowed.txt; M: over all 7776 strings); checks every feedback against the local kernel
               once the answer is revealed.
  test_bayes : plays all 30 M games with the Bayes info-greedy agent (client side, only from feedback) and checks
               that the trajectory equals out/M_histories_bayes.jsonl for the revealed secret.
  edge cases : invalid guesses not counted, case-insensitivity, unknown game, post-game guesses refused,
               answer hidden until game over.
"""
import json
import os
import urllib.error
import urllib.request

import numpy as np

from common2 import M_STRINGS, OUT2, feedback, fb_code, load1, m_pattern_matrix
from ref_agents2 import Solver

URL = os.environ.get("REFEREE2_URL", "http://127.0.0.1:8778")


def get(path):
    return json.loads(urllib.request.urlopen(URL + path, timeout=30).read())


def post(game, player, guess):
    req = urllib.request.Request(URL + "/guess", data=json.dumps({"game": game, "player": player, "guess": guess}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=30).read())
    except urllib.error.HTTPError as e:
        return {"http": e.code, **json.loads(e.read())}


def cons_play(game, player, pool):
    hist = []
    while True:
        g = next(w for w in pool if all(feedback(pg, w) == pf for pg, pf in hist))
        r = post(game, player, g)
        assert r["valid"], r
        hist.append((g, r["feedback"]))
        if r["game_over"]:
            ans = r["answer"]
            assert all(feedback(pg, ans) == pf for pg, pf in hist), (game, hist, ans)
            st = get(f"/state?player={player}&game={game}")
            assert st["guesses"] == [h[0] for h in hist] and st["answer"] == ans
            return len(hist), r["solved"]


def main():
    sets = get("/games")["sets"]
    alw = load1("allowed.txt")
    out = {}
    # edge cases on fresh test players
    assert post("r01", "test_edge", "zzzzz")["valid"] is False
    assert post("m01", "test_edge", "ABCDG")["valid"] is False
    assert post("m01", "test_edge", "abcd")["valid"] is False
    assert post("x99", "test_edge", "AAAAA").get("http") == 400
    st = get("/state?player=test_edge&game=r01")
    assert st["guesses"] == [] and "answer" not in st
    r = post("m01", "test_edge", "aaaaa")  # lower case accepted, normalised
    assert r["valid"] and r["guess_number"] == 1 and "answer" not in r, r
    out["edge"] = "ok"
    for s, d in sets.items():
        pool = alw if s in ("R", "O") else M_STRINGS
        res = [cons_play(g, "test_cons", pool) for g in d["games"]]
        out[f"test_cons_{s}"] = {"games": len(res), "solved": sum(x[1] for x in res),
                                 "mean_guesses": float(np.mean([x[0] for x in res]))}
        g0 = d["games"][0]
        r = post(g0, "test_cons", "AAAAA" if s == "M" else alw[0])
        assert r["game_over"] and r["valid"] is False and r["message"].startswith("game already over"), r
    # Bayes on M from feedback only
    P = m_pattern_matrix()
    sol = Solver(P, np.arange(len(M_STRINGS)))
    ref = {}
    for line in open(os.path.join(OUT2, "M_histories_bayes.jsonl")):
        x = json.loads(line)
        ref[x["secret"]] = x
    ok = 0
    for g in sets["M"]["games"]:
        C = np.arange(len(M_STRINGS))
        gs = []
        while True:
            gi = sol.bayes(C)
            r = post(g, "test_bayes", M_STRINGS[gi])
            gs.append(M_STRINGS[gi])
            C = C[P[gi, C] == fb_code(r["feedback"])]
            if r["game_over"]:
                break
        ok += gs == ref[r["answer"]]["guesses"]
    out["test_bayes_M_matches_reference"] = f"{ok}/{len(sets['M']['games'])}"
    print(json.dumps(out, indent=1))
    assert ok == len(sets["M"]["games"])


if __name__ == "__main__":
    main()
