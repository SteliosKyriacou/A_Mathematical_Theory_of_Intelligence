"""Exercise the referee over HTTP with test players (ids start with 'test', excluded from analysis).
test_bayes plays all 40 games with the local max-entropy solver (it uses only feedback, never secrets);
test_rand plays 10 games guessing consistent-random candidates (seed 2026), with one invalid word thrown in."""
import json
import sys
import urllib.request

import numpy as np

from agents import ANS_IN_ALW, ALW, NA, P, bayes_choice
from wordle import fb_code

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8777"


def post(game, player, guess):
    req = urllib.request.Request(URL + "/guess", data=json.dumps({"game": game, "player": player, "guess": guess}).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req).read())


games = json.loads(urllib.request.urlopen(URL + "/games").read())["games"]
rng = np.random.default_rng(2026)
summary = {}
for player, gl in [("test_bayes", games), ("test_rand", games[:10])]:
    res = []
    for g in gl:
        C = np.arange(NA)
        if player == "test_rand":
            r = post(g, player, "qqqqq")
            assert r["valid"] is False and r["guess_number"] == 0, r
        while True:
            gi = bayes_choice(C) if player == "test_bayes" else int(ANS_IN_ALW[rng.choice(C)])
            r = post(g, player, ALW[gi])
            assert r["valid"], r
            C = C[P[gi, C] == fb_code(r["feedback"])]
            if r["game_over"]:
                res.append(r["guess_number"] if r["solved"] else None)
                assert "answer" in r
                break
    after = post(gl[0], player, "crane")
    assert after["game_over"] and after["valid"] is False
    summary[player] = res
print(json.dumps(summary))
