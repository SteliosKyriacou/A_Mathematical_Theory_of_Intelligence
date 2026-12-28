"""Test client for the Battleship referee (players named test_*; excluded from analysis by default).
1. edge cases (bad tile, repeat, unknown endpoint, bad question, budget, game over refusal, state view)
2. test_q: formal questions on every game, answers checked against bs_core.question_truth on the secret board
3. test_bayes: Bayes-greedy (hit) shots-only player on all 54 games over HTTP; on set H the trajectories are
   compared with the offline reference agent (same seed) -> must be identical (checks referee semantics).
Usage: python test_referee_client.py [--url http://127.0.0.1:8790] [--skip-bayes]
"""
import argparse
import time
import json
import os
import urllib.request
import urllib.error
os.environ.setdefault("OMP_NUM_THREADS", "4")
import numpy as np
import bs_core as B
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "http://127.0.0.1:8790"
RUN = time.strftime("%m%d%H%M%S")  # unique suffix so the test is re-runnable (state persists)


def req(path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(URL + path, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r) as f:
            raw = f.read().decode()
            code = f.status
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        code = e.code
    try:
        return code, json.loads(raw)
    except json.JSONDecodeError:
        return code, raw


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        check.fails += 1


check.fails = 0


def edge_cases():
    p, g = f"test_edge_{RUN}", "f01"
    code, r = req("/shot", {"player": p, "game": g, "tile": "Z9"}); check(code == 400, f"bad tile refused ({r})")
    code, r = req("/shot", {"player": p, "game": g, "tile": "a1"}); check(code == 200 and r["valid"], "lowercase tile accepted")
    code, r = req("/shot", {"player": p, "game": g, "tile": "A1"}); check(code == 409 and not r["valid"], "repeat shot refused")
    code, r = req("/question", {"player": p, "game": g, "kind": "colour", "ship": "red"}); check(code == 400, "bad kind refused")
    code, r = req("/question", {"player": p, "game": g, "kind": "tiles", "ship": "blue", "tiles": ["A2"]}); check(code == 400, "bad colour refused")
    code, r = req("/question", {"player": p, "game": g, "kind": "tiles", "ship": "any", "tiles": []}); check(code == 400, "empty tile list refused")
    for i in range(15):
        code, r = req("/question", {"player": p, "game": g, "kind": "horizontal", "ship": "red"})
    check(r.get("questions_left") == 0, "15 questions used")
    code, r = req("/question", {"player": p, "game": g, "kind": "horizontal", "ship": "red"}); check(code == 409, "16th question refused")
    code, r = req("/nothing"); check(code == 404, "unknown endpoint 404")
    code, r = req(f"/state?player=test_edge_{RUN}&game=f01"); check(code == 200 and r["shots_used"] == 1 and "board" not in r, "state hides board mid-game")
    # play out f02 by shooting all tiles row-major until over; check game over and refusal after
    p2 = f"test_exhaust_{RUN}"
    last = None
    for x in range(64):
        code, last = req("/shot", {"player": p2, "game": "f02", "tile": B.tile_name(x)})
        if last.get("game_over"):
            break
    check(last.get("game_over") and "board" in last, f"game over reveals board (won={last.get('won')}, shots={last.get('shots_used')})")
    code, r = req("/shot", {"player": p2, "game": "f02", "tile": "H8" if last['shots_used'] < 64 else "A1"}); check(code == 409, "shot after game over refused")


def secrets():
    return json.load(open(HERE / "secrets/boards.json"))


def test_questions():
    S = secrets()
    rng = np.random.default_rng(5)
    bad = 0
    n = 0
    for gid, v in sorted(S.items()):
        cfg = np.array(v["cfg"])
        for k in range(5):
            kind = ["tiles", "tiles", "horizontal", "length", "tiles"][k]
            col = int(rng.integers(1, 5))
            if kind == "tiles":
                xs = sorted(set(rng.integers(0, 64, int(rng.integers(1, 12))).tolist()))
                ship = "any" if k == 4 else B.COLOR_NAMES[col]
                body = {"kind": "tiles", "ship": ship, "tiles": [B.tile_name(x) for x in xs]}
                truth = B.question_truth(cfg, ("tiles", None if ship == "any" else col, sum(1 << x for x in xs)))[0]
            elif kind == "horizontal":
                body = {"kind": "horizontal", "ship": B.COLOR_NAMES[col]}
                truth = B.question_truth(cfg, ("horizontal", col, None))[0]
            else:
                ln = int(rng.integers(2, 6))
                body = {"kind": "length", "ship": B.COLOR_NAMES[col], "length": ln}
                truth = B.question_truth(cfg, ("length", col, ln))[0]
            body.update({"player": f"test_q_{RUN}", "game": gid})
            code, r = req("/question", body)
            n += 1
            if (r.get("answer") == "yes") != bool(truth):
                bad += 1
    check(bad == 0, f"question answers match bs_core.question_truth ({n} questions, {bad} mismatches)")


def bayes_player():
    import ref_agents as R
    S = secrets()
    ref = {}
    for line in open(HERE / "out/ref_games.jsonl"):
        r = json.loads(line)
        if r["agent"] == "greedy_hit" and r["seed"] == 1000 and r["board"].startswith("B"):
            ref[r["board"]] = r["shots"]
    same = 0
    for gid, v in sorted(S.items()):
        cfg = tuple(v["cfg"])
        rng = np.random.default_rng(1000)
        obs = B.Obs(B.config_lengths(cfg))
        shots = []
        while True:
            post = B.posterior(obs, rng, n_is=R.N_IS_AGENT)
            tt = B.tile_tables(post, obs)
            p, e = np.nan_to_num(tt["hit"], nan=-1), np.nan_to_num(tt["eig"], nan=-1)
            x = int(np.argmax(np.round(p, 9) * 1e3 + e))
            code, r = req("/shot", {"player": f"test_bayes_{RUN}", "game": gid, "tile": B.tile_name(x)})
            res = r["result"]
            o = 0 if res == "water" else B.NAME_TO_COLOR[res.split()[1]] + (4 if res.endswith("sunk") else 0)
            assert o == B.shot_outcome(cfg, obs.hits, x), (gid, res)
            obs.add_shot(x, o)
            shots.append(B.tile_name(x))
            if r.get("game_over"):
                break
        if v["set"] == "H":
            same += shots == ref.get(v["source"])
    check(same == 18, f"test_bayes on set H reproduces offline greedy_hit trajectories ({same}/18)")


def q_player(games=("h01", "h02", "t01", "t02", "f01", "f02")):
    """Greedy player that first asks 4 formal questions and conditions its posterior on the answers."""
    S = secrets()
    rng = np.random.default_rng(11)
    ok = 0
    fin = 0
    for gid in games:
        cfg = tuple(S[gid]["cfg"])
        obs = B.Obs(B.config_lengths(cfg))
        pl = f"test_qplayer_{RUN}"
        for half in (list(range(32)), [r * 8 + c for r in range(8) for c in range(4)]):
            code, r = req("/question", {"player": pl, "game": gid, "kind": "tiles", "ship": "any", "tiles": [B.tile_name(x) for x in half]})
            obs.questions.append(("tiles", None, sum(1 << x for x in half), r["answer"] == "yes"))
        code, r = req("/question", {"player": pl, "game": gid, "kind": "horizontal", "ship": "green"})
        obs.questions.append(("horizontal", 2, None, r["answer"] == "yes"))
        code, r = req("/question", {"player": pl, "game": gid, "kind": "length", "ship": "red", "length": 3})
        obs.questions.append(("length", 1, 3, r["answer"] == "yes"))
        while True:
            tt = B.tile_tables(B.posterior(obs, rng, n_is=60000), obs)
            x = int(np.nanargmax(tt["hit"]))
            code, r = req("/shot", {"player": pl, "game": gid, "tile": B.tile_name(x)})
            res = r["result"]
            o = 0 if res == "water" else B.NAME_TO_COLOR[res.split()[1]] + (4 if res.endswith("sunk") else 0)
            obs.add_shot(x, o)
            if r.get("game_over"):
                ok += r["won"]
                fin += 1
                break
    check(fin == len(games), f"q_player finished {fin}/{len(games)} games (won {ok}; myopic greedy can run out of shots)")


def nq_tests():
    """Sets N (shots only) and Q (noisy answers): rules/games endpoints, refusal of questions on N, noise rate and
    the logged truth on Q, no leakage of the true answer, greedy shots-only HTTP player on all N games reproduces
    the offline reference (ref_agents_nq greedy, same seed), noisy Bayes question-asker plays 3 Q games."""
    import ref_agents_nq as RN
    import bs_exact as E
    S = secrets()
    code, r = req("/rules?set=N"); check(code == 200 and "POST /question" not in r and "set N" in r, "rules?set=N: no question API")
    code, r = req("/rules?set=Q"); check(code == 200 and "0.925" in r and "POST /question" in r, "rules?set=Q states noise model")
    code, r0 = req("/rules"); check("set N" not in r0 and "0.925" not in r0, "default /rules unchanged (H/T/F)")
    code, r = req("/games?set=N"); check([g["game"] for g in r["games"]] == [f"n{i:02d}" for i in range(1, 19)] and r["max_questions"] == 0, "games?set=N lists n01..n18")
    code, r = req("/games?set=Q"); check([g["game"] for g in r["games"]] == [f"q{i:02d}" for i in range(1, 19)], "games?set=Q lists q01..q18")
    code, r = req("/games"); check(all(g["game"][0] in "htf" for g in r["games"]) and len(r["games"]) == 54, "default /games unchanged (54 H/T/F)")
    p = f"test_nqedge_{RUN}"
    code, r = req("/question", {"player": p, "game": "n01", "kind": "horizontal", "ship": "red"}); check(code == 409 and not r["valid"], f"question refused on N ({r.get('message')})")
    code, r = req(f"/state?player={p}&game=n01"); check(r["questions_left"] == 0 and r.get("rules") == "GET /rules?set=N", "N state: 0 questions, rules pointer")
    # noise on Q: 15 random questions per game
    rng = np.random.default_rng(9)
    n = flips = leak = 0
    for gid in [f"q{i:02d}" for i in range(1, 19)]:
        cfg = np.array(S[gid]["cfg"])
        for k in range(15):
            col = int(rng.integers(1, 5))
            xs = sorted(set(rng.integers(0, 64, int(rng.integers(1, 10))).tolist()))
            body = {"player": f"test_qnoise_{RUN}", "game": gid, "kind": "tiles", "ship": B.COLOR_NAMES[col], "tiles": [B.tile_name(x) for x in xs]}
            truth = bool(B.question_truth(cfg, ("tiles", col, sum(1 << x for x in xs)))[0])
            code, r = req("/question", body)
            n += 1
            flips += (r["answer"] == "yes") != truth
            leak += "_truth" in json.dumps(r) or "truth" in json.dumps(r)
    from math import sqrt
    check(abs(flips / n - 0.075) < 3 * sqrt(0.075 * 0.925 / n), f"Q noise rate {flips}/{n} = {flips/n:.3f} (expected 0.075)")
    check(leak == 0, "Q responses do not leak the true answer")
    code, r = req(f"/state?player=test_qnoise_{RUN}&game=q01"); check("truth" not in json.dumps(r) and r["questions_left"] == 0, "Q state hides truth; 15-question budget")
    # greedy shots-only player on N vs offline reference
    ref = {}
    p_ = OUT_REF = HERE / "out/ref_nq_games.jsonl"
    if p_.exists():
        for line in open(p_):
            rr = json.loads(line)
            if rr["agent"] == "greedy" and rr["seed"] == 7000:
                ref[rr["board"]] = [s["tile"] for s in rr["steps"] if s["type"] == "shot"]
    same = 0
    for gid in [f"n{i:02d}" for i in range(1, 19)]:
        cfg = tuple(S[gid]["cfg"])
        rng = np.random.default_rng(7000)
        obs = B.Obs(B.config_lengths(cfg))
        shots = []
        while True:
            tt = E.posterior_tables(obs, rng)
            p, e = np.nan_to_num(tt["hit"], nan=-1), np.nan_to_num(tt["eig"], nan=-1)
            x = int(np.argmax(np.round(p, 9) * 1e3 + e + 1e-7 * rng.random(64)))
            code, r = req("/shot", {"player": f"test_ngreedy_{RUN}", "game": gid, "tile": B.tile_name(x)})
            res = r["result"]
            o = 0 if res == "water" else B.NAME_TO_COLOR[res.split()[1]] + (4 if res.endswith("sunk") else 0)
            assert o == B.shot_outcome(cfg, obs.hits, x), (gid, res)
            obs.add_shot(x, o)
            shots.append(B.tile_name(x))
            if r.get("game_over"):
                break
        same += shots == ref.get(S[gid]["source"])
    check(same == 18 or not ref, f"test_ngreedy on set N reproduces offline greedy trajectories ({same}/18; ref available: {bool(ref)})")
    # noisy Bayes question-asker over HTTP on 3 Q games (exercises the noisy analysis path)
    fin = 0
    for gid in ("q01", "q02", "q03"):
        cfg = tuple(S[gid]["cfg"])
        rng = np.random.default_rng(3)
        obs = B.Obs(B.config_lengths(cfg))
        nq = 0
        pl = f"test_qbayes_{RUN}"
        while True:
            tt = E.posterior_tables(obs, rng)
            if nq < 15:
                q, gain = RN.choose_question(obs, rng, RN.EPS_NOISY, tt["hit"])
                if gain > RN.DELTA:
                    body = {"player": pl, "game": gid, "kind": q[0]}
                    if q[0] == "tiles":
                        body["ship"] = "any" if q[1] is None else B.COLOR_NAMES[q[1]]
                        body["tiles"] = [B.tile_name(x) for x in range(64) if (q[2] >> x) & 1]
                    else:
                        body["ship"] = B.COLOR_NAMES[q[1]]
                        if q[0] == "length":
                            body["length"] = q[2]
                    code, r = req("/question", body)
                    obs.questions.append((q[0], q[1], q[2], r["answer"] == "yes", RN.EPS_NOISY))
                    nq += 1
                    continue
            x = int(np.nanargmax(tt["hit"]))
            code, r = req("/shot", {"player": pl, "game": gid, "tile": B.tile_name(x)})
            res = r["result"]
            o = 0 if res == "water" else B.NAME_TO_COLOR[res.split()[1]] + (4 if res.endswith("sunk") else 0)
            obs.add_shot(x, o)
            if r.get("game_over"):
                fin += 1
                break
    check(fin == 3, f"test_qbayes finished {fin}/3 noisy-question games")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=URL)
    ap.add_argument("--skip-bayes", action="store_true")
    ap.add_argument("--nq-only", action="store_true", help="only the N/Q set tests")
    a = ap.parse_args()
    URL = a.url
    if a.nq_only:
        nq_tests()
        print("failures:", check.fails)
        raise SystemExit(0)
    edge_cases()
    test_questions()
    q_player()
    if not a.skip_bayes:
        bayes_player()
    nq_tests()
    print("failures:", check.fails)
