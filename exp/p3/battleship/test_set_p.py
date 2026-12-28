"""Test client for set P (persistent question noise). Run against a TEST instance (default port 8791) started on a
COPY of the referee log; players are named test_P*. Usage: python test_set_p.py [--url http://127.0.0.1:8791]
Checks: rules/games endpoints for P; existing endpoints unchanged vs a reference instance (--ref); every answer equals
truth XOR persistent_flip(game, canonical question) recomputed offline from the salt; repeats (incl. permuted /
lower-case / duplicated tile lists) return the same answer within and across players; flip rate over distinct
questions ~0.075; no truth leakage in responses or /state; the log records the truth; budget/end-of-game rules.
"""
import argparse
import hashlib
import hmac
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RUN = time.strftime("%m%d%H%M%S")
ROWS = "ABCDEFGH"


def req(url, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url + path, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r) as f:
            raw, code = f.read().decode(), f.status
    except urllib.error.HTTPError as e:
        raw, code = e.read().decode(), e.code
    try:
        return code, json.loads(raw)
    except json.JSONDecodeError:
        return code, raw


FAILS = []


def check(c, msg):
    print(("PASS " if c else "FAIL ") + msg, flush=True)
    if not c:
        FAILS.append(msg)


def tn(x):
    return ROWS[x // 8] + str(x % 8 + 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8791")
    ap.add_argument("--ref", default="http://127.0.0.1:8790", help="instance with the old code (endpoint identity)")
    ap.add_argument("--log", default=None, help="log file of the test instance (truth recorded)")
    a = ap.parse_args()
    U = a.url
    S = json.load(open(HERE / "secrets/boards.json"))
    salt = (HERE / "secrets/noise_salt_P.txt").read_bytes().strip()

    def flip(gid, canon):
        h = hmac.new(salt, f"P|{gid}|{canon}".encode(), hashlib.sha256).digest()
        return int.from_bytes(h[:8], "big") / 2 ** 64 >= 0.925

    def truth(gid, q):
        b = S[gid]
        ships = {c: set(v) for c, v in b["ships"].items()}
        if q["kind"] == "tiles":
            occ = set().union(*ships.values()) if q["ship"] == "any" else ships[q["ship"]]
            return any(t.upper() in occ for t in q["tiles"])
        if q["kind"] == "horizontal":
            t = sorted(ships[q["ship"]], key=lambda s: (ROWS.index(s[0]), int(s[1])))
            return t[0][0] == t[1][0]
        return len(ships[q["ship"]]) == q["length"]

    def canon(q):
        if q["kind"] == "tiles":
            return "tiles|" + q["ship"] + "|" + ",".join(sorted(set(t.upper() for t in q["tiles"])))
        if q["kind"] == "horizontal":
            return "horizontal|" + q["ship"]
        return "length|" + q["ship"] + "|" + str(q["length"])

    # 1. endpoints
    code, r = req(U, "/rules?set=P")
    check(code == 200 and "set P" in r and "Errors are persistent" in r and "0.925" in r, "GET /rules?set=P")
    print(r)
    code, r = req(U, "/games?set=P")
    check(code == 200 and r["set"] == "P" and len(r["games"]) == 18 and r["max_questions"] == 15, "GET /games?set=P lists 18")
    for path in ("/rules", "/rules?set=N", "/rules?set=Q", "/games", "/games?set=N", "/games?set=Q"):
        c1, r1 = req(U, path)
        c2, r2 = req(a.ref, path)
        check(c1 == c2 and r1 == r2, f"{path} identical to reference instance")
    code, r = req(U, "/health")
    check(r["sets"].get("P") == 18, f"/health lists P ({r['sets']})")

    # 2. many distinct questions on every P game, answers == truth XOR flip
    rng = np.random.default_rng(7)
    n_ok = n = n_flip = 0
    asked = []
    for j in range(1, 19):
        gid = f"p{j:02d}"
        p = f"test_P_{RUN}_q{j % 3}"
        for k in range(15):
            u = rng.random()
            if u < 0.6:
                tiles = [tn(int(x)) for x in rng.choice(64, int(rng.integers(1, 9)), replace=False)]
                q = {"kind": "tiles", "ship": str(rng.choice(["any", "red", "green", "purple", "orange"])), "tiles": tiles}
            elif u < 0.8:
                q = {"kind": "horizontal", "ship": str(rng.choice(["red", "green", "purple", "orange"]))}
            else:
                q = {"kind": "length", "ship": str(rng.choice(["red", "green", "purple", "orange"])), "length": int(rng.integers(2, 6))}
            code, r = req(U, "/question", dict(player=p, game=gid, **q))
            if code != 200:
                check(False, f"question accepted {code} {r}")
                continue
            exp = truth(gid, q) ^ flip(gid, canon(q))
            n += 1
            n_ok += (r["answer"] == ("yes" if exp else "no"))
            n_flip += flip(gid, canon(q))
            check("truth" not in json.dumps(r) and "_truth" not in json.dumps(r), "no truth in response") if k == 0 else None
            asked.append((gid, q, r["answer"]))
    check(n_ok == n, f"answers equal truth XOR offline persistent flip ({n_ok}/{n})")
    print(f"flip rate over {n} questions: {n_flip/n:.3f}")
    # distinct-question flip rate on a large offline sample (no requests)
    m = 0
    tot = 0
    for j in range(1, 19):
        for i in range(2000):
            tiles = [tn(int(x)) for x in rng.choice(64, int(rng.integers(1, 9)), replace=False)]
            m += flip(f"p{j:02d}", "tiles|any|" + ",".join(sorted(tiles)))
            tot += 1
    check(abs(m / tot - 0.075) < 0.006, f"offline flip rate over {tot} distinct questions = {m/tot:.4f}")

    # 3. repeats: same player, permuted / lower-case / duplicated tiles, other players, other games
    gid, q, ans = next(x for x in asked if x[1]["kind"] == "tiles" and len(x[1]["tiles"]) >= 3)
    for variant, desc in ((list(reversed(q["tiles"])), "reversed"), ([t.lower() for t in q["tiles"]], "lower-case"),
                          (q["tiles"] + q["tiles"][:1], "duplicated tile")):
        code, r = req(U, "/question", {"player": f"test_P_{RUN}_rep", "game": gid, "kind": "tiles", "ship": q["ship"], "tiles": variant})
        check(code == 200 and r["answer"] == ans, f"repeat ({desc}, other player) returns same answer {ans}")
    # find a flipped question and verify persistence on it explicitly
    flipped = [x for x in asked if flip(x[0], canon(x[1]))]
    check(len(flipped) > 0, f"{len(flipped)} flipped answers among asked questions")
    if flipped:
        gid, q, ans = flipped[0]
        for i in range(3):
            code, r = req(U, "/question", dict(player=f"test_P_{RUN}_flip", game=gid, **q))
            check(code == 200 and r["answer"] == ans and r["answer"] != ("yes" if truth(gid, q) else "no"),
                  f"flipped question repeat {i+1}: still the (wrong) answer {ans}")
    # 4. state hides truth, has rules pointer; budget
    code, st = req(U, f"/state?player=test_P_{RUN}_flip&game={gid}")
    check(code == 200 and "_truth" not in json.dumps(st) and "truth" not in json.dumps(st) and st.get("rules") == "GET /rules?set=P",
          "state: no truth, rules pointer to set P")
    code, r = req(U, "/question", {"player": f"test_P_{RUN}_q1", "game": "p01", "kind": "horizontal", "ship": "red"})
    check(code == 409 and "budget" in r.get("message", ""), "16th question refused on P")
    # 5. play one game to the end (greedy over the true board order -> just shoot all tiles row-major)
    p = f"test_P_{RUN}_play"
    last = None
    for x in range(64):
        code, last = req(U, "/shot", {"player": p, "game": "p02", "tile": tn(x)})
        if last.get("game_over"):
            break
    check(last.get("game_over") and "board" in last, "P game ends and reveals board")
    code, r = req(U, "/question", {"player": p, "game": "p02", "kind": "horizontal", "ship": "red"})
    check(code == 409, "question after game over refused")
    # 6. log records truth for P questions
    if a.log:
        ents = [json.loads(l) for l in open(a.log) if f"test_P_{RUN}" in l]
        qs = [e for e in ents if e["kind"] == "question" and e["valid"]]
        check(all("truth" in e for e in qs) and len(qs) > 0, f"log records truth for {len(qs)} P questions")
        check(all((e["truth"] == "yes") == truth(e["game"], {**e["q"], "ship": e["q"]["ship"].lower()}) for e in qs), "logged truth correct")
    print("FAILS:", len(FAILS), FAILS)
    json.dump({"run": RUN, "fails": FAILS}, open(HERE / "out/test_set_p_result.json", "w"))


if __name__ == "__main__":
    main()
