#!/usr/bin/env python3
"""MTI Paper-3 Battleship referee (stdlib only). Serves the 18 BattleshipQA human boards (set H), the same boards
under rotations/reflections (set T) and 18 fresh boards from the same generator (set F), and the fair-comparison
sets on the human boards: N (n01..n18, questions disabled, shots only) and Q (q01..q18, each answer correct with
probability 0.925 independently; noise = HMAC(secret salt, player|game|question index), so it replays exactly)
and P (p01..p18, the human boards again, PERSISTENT noise: each distinct question on a board has one fixed answer,
wrong with probability 0.075; flip = HMAC(secret P salt, game|canonical question), canonical = kind + ship +
sorted tile set / length, so a repeat returns the same answer for every player).
Rules: GET /rules (sets H/T/F, unchanged), GET /rules?set=N|Q|P. GET /games lists H/T/F;
GET /games?set=N|Q|P lists that set.

State is rebuilt at start-up by replaying the append-only JSONL log (data/ai_games.jsonl).
Secrets: secrets/boards.json (mode 600). Port 8790 (env MTI_P3_BS_PORT).
"""
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

HERE = Path(__file__).resolve().parent
SECRETS = HERE / "secrets" / "boards.json"
LOG = Path(os.environ.get("MTI_P3_BS_LOG", str(HERE / "data" / "ai_games.jsonl")))
SALT_FILE = HERE / "secrets" / "noise_salt.txt"
SALT_FILE_P = HERE / "secrets" / "noise_salt_P.txt"
PORT = int(os.environ.get("MTI_P3_BS_PORT", "8790"))
MAX_SHOTS = 40
MAX_QUESTIONS = 15
QMODE = {"H": "exact", "T": "exact", "F": "exact", "N": "none", "Q": "noisy", "P": "persistent"}
P_CORRECT_Q = 0.925
COLORS = ["red", "green", "purple", "orange"]
ROWS = "ABCDEFGH"
LOCK = threading.Lock()
STARTED = time.strftime("%Y-%m-%dT%H:%M:%S")

RULES = """BATTLESHIP REFEREE — RULES (sets H, T, F)

You are the Captain in a game of Battleship played against this referee. You cannot see the board.

BOARD
- 8x8 grid. Rows are letters A..H (top to bottom), columns are numbers 1..8 (left to right).
  A tile is written <row letter><column number>, e.g. the pattern <letter A-H><digit 1-8>.
- Exactly four ships are hidden on the board: red, green, purple, orange.
- Each ship occupies a straight line of consecutive tiles, horizontal or vertical, of length 2, 3, 4 or 5.
  Several ships may have the same length. Ships never overlap; they may touch (be adjacent).
- The ships were placed at random. Every game id has one fixed hidden board, the same for every player.
- Ship tracker: for each game you are told, from the start, the multiset of the four ship lengths
  (which lengths occur, NOT which colour has which length). When a ship is sunk you are told its colour
  and length.

ACTIONS (each game: at most 40 shots and at most 15 questions; questions do not use up shots)
1) Shot at one tile that you have not shot before. The referee answers:
   - "water" if no ship occupies the tile, or
   - "hit <colour>" if a ship occupies it; additionally "sunk" when that was the ship's last unrevealed tile.
2) Yes/no question about the hidden board, answered truthfully and exactly. Three question forms:
   - kind "tiles":      does <ship> occupy at least one of the listed tiles?   (<ship> = "any" or a colour)
   - kind "horizontal": is the <colour> ship horizontal?   (answer "no" means vertical)
   - kind "length":     is the <colour> ship exactly <n> tiles long?
The game ends when all four ships are sunk (you win) or when you have used 40 shots (you lose).

GOAL
Sink all four ships using as few shots as possible. Every shot counts; misses are costly.
You decide when to shoot and when (and whether) to ask questions.

HTTP API (JSON). Use your own player id (letters/digits/_/-), the same for all your games.
  GET  /games                                   -> list of game ids, their ship-length multisets
  GET  /state?player=<id>&game=<game>           -> your board view, ship tracker, history, counters
  POST /shot      {"player": "<id>", "game": "<game>", "tile": "<tile>"}
  POST /question  {"player": "<id>", "game": "<game>", "kind": "tiles", "ship": "<any|colour>", "tiles": ["<tile>", "..."]}
  POST /question  {"player": "<id>", "game": "<game>", "kind": "horizontal", "ship": "<colour>"}
  POST /question  {"player": "<id>", "game": "<game>", "kind": "length", "ship": "<colour>", "length": <n>}
Board view legend in /state: '.' not yet shot, '~' water, 'R' 'G' 'P' 'O' = hit on the red/green/purple/orange ship.
Invalid requests (bad tile, tile already shot, unknown colour, budget exhausted, game over) are refused and do
not count. Play each game once; the hidden board is revealed when the game ends.
"""


RULES_N = (RULES
           .replace("BATTLESHIP REFEREE — RULES (sets H, T, F)", "BATTLESHIP REFEREE — RULES (set N: shots only)")
           .replace("ACTIONS (each game: at most 40 shots and at most 15 questions; questions do not use up shots)",
                    "ACTIONS (each game: at most 40 shots; there are no questions in this set)")
           .replace(RULES[RULES.index("2) Yes/no question"):RULES.index("The game ends when")], "")
           .replace("You decide when to shoot and when (and whether) to ask questions.", "You decide where to shoot.")
           .replace("  GET  /games                                   -> list of game ids, their ship-length multisets",
                    "  GET  /games?set=N                             -> list of game ids, their ship-length multisets")
           .replace(RULES[RULES.index("  POST /question  {\"player\": \"<id>\", \"game\": \"<game>\", \"kind\": \"tiles\""):RULES.index("Board view legend")], "")
           .replace("Invalid requests (bad tile, tile already shot, unknown colour, budget exhausted, game over)",
                    "Invalid requests (bad tile, tile already shot, budget exhausted, game over)"))
RULES_Q = (RULES
           .replace("BATTLESHIP REFEREE — RULES (sets H, T, F)", "BATTLESHIP REFEREE — RULES (set Q: noisy questions)")
           .replace("2) Yes/no question about the hidden board, answered truthfully and exactly. Three question forms:",
                    "2) Yes/no question about the hidden board. Each answer is correct with probability 0.925 and wrong (the\n"
                    "   opposite of the true answer) with probability 0.075, independently for every question (also when a\n"
                    "   question is repeated). You are never told whether an answer was wrong. Three question forms:")
           .replace("  GET  /games                                   -> list of game ids, their ship-length multisets",
                    "  GET  /games?set=Q                             -> list of game ids, their ship-length multisets"))
RULES_P = (RULES
           .replace("BATTLESHIP REFEREE — RULES (sets H, T, F)", "BATTLESHIP REFEREE — RULES (set P: noisy questions, persistent errors)")
           .replace("2) Yes/no question about the hidden board, answered truthfully and exactly. Three question forms:",
                    "2) Yes/no question about the hidden board. Each answer is correct with probability 0.925 and wrong (the\n"
                    "   opposite of the true answer) with probability 0.075. Errors are persistent: every distinct question on a\n"
                    "   game has one fixed answer, so asking the same question again returns the same answer (same kind, same\n"
                    "   ship and the same set of tiles, in any order, or the same length). Different questions err independently.\n"
                    "   You are never told whether an answer was wrong. Three question forms:")
           .replace("  GET  /games                                   -> list of game ids, their ship-length multisets",
                    "  GET  /games?set=P                             -> list of game ids, their ship-length multisets"))
RULES_BY_SET = {"N": RULES_N, "Q": RULES_Q, "P": RULES_P}


def _salt():
    try:
        return SALT_FILE.read_bytes().strip()
    except OSError:
        return b""


SALT = _salt()


def _salt_p():
    try:
        return SALT_FILE_P.read_bytes().strip()
    except OSError:
        return b""


SALT_P = _salt_p()


def canonical_question(norm):
    """canonical form of a normalised question (kind + ship + sorted tile set / length) for set P."""
    if norm["kind"] == "tiles":
        return "tiles|" + norm["ship"] + "|" + ",".join(sorted(norm["tiles"]))
    if norm["kind"] == "horizontal":
        return "horizontal|" + norm["ship"]
    return "length|" + norm["ship"] + "|" + str(norm["length"])


def persistent_flip(gid, canon):
    """set P: deterministic per (game, canonical question), identical for every player and on repeats."""
    import hmac, hashlib
    if not SALT_P:
        raise RuntimeError("set P noise salt missing")
    h = hmac.new(SALT_P, f"P|{gid}|{canon}".encode(), hashlib.sha256).digest()
    u = int.from_bytes(h[:8], "big") / 2 ** 64
    return u >= P_CORRECT_Q


def noisy_flip(player, gid, qidx):
    """deterministic per (player, game, question index): True -> the answer is flipped (prob 1-P_CORRECT_Q)."""
    import hmac, hashlib
    h = hmac.new(SALT, f"{player}|{gid}|{qidx}".encode(), hashlib.sha256).digest()
    u = int.from_bytes(h[:8], "big") / 2 ** 64
    return u >= P_CORRECT_Q


def tname(x):
    return ROWS[x // 8] + str(x % 8 + 1)


def tparse(s):
    s = str(s).strip().upper()
    if len(s) != 2 or s[0] not in ROWS or s[1] not in "12345678":
        raise ValueError(f"bad tile {s!r}: use a row letter A-H followed by a column number 1-8")
    return ROWS.index(s[0]) * 8 + int(s[1]) - 1


def load_boards():
    raw = json.load(open(SECRETS))
    boards = {}
    for gid, v in raw.items():
        g = [c for row in v["grid"] for c in row]
        ships = {COLORS[c - 1]: [i for i, val in enumerate(g) if val == c] for c in range(1, 5)}
        boards[gid] = {"grid": g, "ships": ships, "lengths": sorted(len(t) for t in ships.values()), "set": v["set"]}
    return boards


BOARDS = load_boards()
GAMES = {}  # (player, game) -> state


def new_state(gid):
    return {"shots": [], "questions": [], "hits": {c: [] for c in COLORS}, "sunk": [], "over": False, "won": False,
            "invalid": 0, "t_start": None, "t_end": None, "set": BOARDS[gid]["set"]}


def max_q(st):
    return 0 if QMODE.get(st.get("set"), "exact") == "none" else MAX_QUESTIONS


def get_state(player, gid):
    k = (player, gid)
    if k not in GAMES:
        GAMES[k] = new_state(gid)
    return GAMES[k]


def do_shot(player, gid, tile, ts, replay=False):
    b = BOARDS[gid]
    st = get_state(player, gid)
    if st["over"]:
        return {"valid": False, "message": "game over"}
    x = tparse(tile)
    if x in [s["x"] for s in st["shots"]]:
        return {"valid": False, "message": f"tile {tname(x)} already shot"}
    if st["t_start"] is None:
        st["t_start"] = ts
    c = b["grid"][x]
    res = {"valid": True, "tile": tname(x)}
    if c == 0:
        res["result"] = "water"
    else:
        col = COLORS[c - 1]
        st["hits"][col].append(x)
        res["result"] = f"hit {col}"
        if len(st["hits"][col]) == len(b["ships"][col]):
            st["sunk"].append(col)
            res["result"] += " sunk"
            res["sunk_ship"] = {"colour": col, "length": len(b["ships"][col])}
    st["shots"].append({"x": x, "tile": tname(x), "result": res["result"], "q_before": len(st["questions"])})
    if len(st["sunk"]) == 4:
        st["over"], st["won"] = True, True
    elif len(st["shots"]) >= MAX_SHOTS:
        st["over"] = True
    if st["over"]:
        st["t_end"] = ts
    res.update(counters(st))
    if st["over"]:
        res["game_over"] = True
        res["won"] = st["won"]
        res["board"] = reveal(gid)
    return res


def do_question(player, gid, q, ts, replay=False):
    b = BOARDS[gid]
    st = get_state(player, gid)
    if st["over"]:
        return {"valid": False, "message": "game over"}
    mode = QMODE.get(b["set"], "exact")
    if mode == "none":
        return {"valid": False, "message": "questions are disabled in this game (shots only)"}
    if len(st["questions"]) >= MAX_QUESTIONS:
        return {"valid": False, "message": "question budget (15) exhausted"}
    kind = q.get("kind")
    ship = str(q.get("ship", "")).strip().lower()
    if kind == "tiles":
        tiles = q.get("tiles")
        if not isinstance(tiles, list) or not tiles:
            raise ValueError("'tiles' must be a non-empty list of tiles")
        xs = sorted(set(tparse(t) for t in tiles))
        if ship == "any":
            occ = set(i for i, v in enumerate(b["grid"]) if v)
        elif ship in COLORS:
            occ = set(b["ships"][ship])
        else:
            raise ValueError("'ship' must be 'any' or one of red/green/purple/orange")
        ans = any(x in occ for x in xs)
        norm = {"kind": "tiles", "ship": ship, "tiles": [tname(x) for x in xs]}
    elif kind == "horizontal":
        if ship not in COLORS:
            raise ValueError("'ship' must be one of red/green/purple/orange")
        t = b["ships"][ship]
        ans = (t[1] - t[0]) == 1
        norm = {"kind": "horizontal", "ship": ship}
    elif kind == "length":
        if ship not in COLORS:
            raise ValueError("'ship' must be one of red/green/purple/orange")
        n = int(q.get("length"))
        ans = len(b["ships"][ship]) == n
        norm = {"kind": "length", "ship": ship, "length": n}
    else:
        raise ValueError("'kind' must be 'tiles', 'horizontal' or 'length'")
    if st["t_start"] is None:
        st["t_start"] = ts
    truth = ans
    if mode == "noisy" and noisy_flip(player, gid, len(st["questions"])):
        ans = not ans
    elif mode == "persistent" and persistent_flip(gid, canonical_question(norm)):
        ans = not ans
    norm["answer"] = "yes" if ans else "no"
    norm["shots_before"] = len(st["shots"])
    norm["_truth"] = "yes" if truth else "no"
    st["questions"].append(norm)
    res = {"valid": True, "answer": norm["answer"], "question": {k: v for k, v in norm.items() if k not in ("answer", "shots_before", "_truth")}}
    res.update(counters(st))
    return res


def counters(st):
    return {"shots_used": len(st["shots"]), "shots_left": MAX_SHOTS - len(st["shots"]),
            "questions_used": len(st["questions"]), "questions_left": max_q(st) - len(st["questions"])}


def reveal(gid):
    return {c: [tname(x) for x in t] for c, t in BOARDS[gid]["ships"].items()}


def view(player, gid):
    st = get_state(player, gid)
    b = BOARDS[gid]
    g = [["."] * 8 for _ in range(8)]
    for s in st["shots"]:
        x = s["x"]
        g[x // 8][x % 8] = "~" if s["result"] == "water" else s["result"].split()[1][0].upper()
    lines = ["  " + " ".join(str(i) for i in range(1, 9))] + [ROWS[r] + " " + " ".join(g[r]) for r in range(8)]
    out = {"game": gid, "player": player, "board_view": "\n".join(lines),
           "ship_lengths_multiset": b["lengths"],
           "sunk": [{"colour": c, "length": len(b["ships"][c])} for c in st["sunk"]],
           "history": [{"type": "shot", "tile": s["tile"], "result": s["result"]} for s in st["shots"]],
           "questions": [{k: v for k, v in q.items() if k not in ("shots_before", "_truth")} for q in st["questions"]],
           "game_over": st["over"], "won": st["won"]}
    # history interleaved in play order (a question asked after k shots precedes shot k+1)
    seq = []
    qi = 0
    for i, s in enumerate(st["shots"]):
        while qi < len(st["questions"]) and st["questions"][qi]["shots_before"] <= i:
            seq.append(dict({k: v for k, v in st["questions"][qi].items() if k not in ("shots_before", "_truth")}, type="question"))
            qi += 1
        seq.append({"type": "shot", "tile": s["tile"], "result": s["result"]})
    seq += [dict({k: v for k, v in q.items() if k not in ("shots_before", "_truth")}, type="question") for q in st["questions"][qi:]]
    out["history"] = seq
    del out["questions"]
    out.update(counters(st))
    if st["over"]:
        out["board"] = reveal(gid)
    if b["set"] in RULES_BY_SET:
        out["rules"] = f"GET /rules?set={b['set']}"
    return out


def log(entry):
    LOG.parent.mkdir(exist_ok=True)
    with open(LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")


def replay_log():
    if not LOG.exists():
        return 0
    n = 0
    for line in open(LOG):
        try:
            e = json.loads(line)
        except Exception:
            continue
        if not e.get("valid"):
            continue
        try:
            if e["kind"] == "shot":
                do_shot(e["player"], e["game"], e["tile"], e["ts"], replay=True)
            elif e["kind"] == "question":
                r = do_question(e["player"], e["game"], e["q"], e["ts"], replay=True)
                if r.get("answer") != e.get("answer"):
                    print("replay answer mismatch", e, r, file=sys.stderr)
            n += 1
        except Exception as ex:  # pragma: no cover
            print("replay error", ex, e, file=sys.stderr)
    return n


def valid_player(p):
    return isinstance(p, str) and 0 < len(p) <= 64 and all(ch.isalnum() or ch in "_-." for ch in p)


class H(BaseHTTPRequestHandler):
    server_version = "mti-p3-battleship/1"

    def _send(self, code, obj, text=False):
        body = obj.encode() if text else json.dumps(obj, indent=1).encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8" if text else "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/health":
            return self._send(200, {"ok": True, "sets": {s: sum(1 for b in BOARDS.values() if b["set"] == s) for s in "HTFNQP"},
                                    "attempts": len(GAMES), "started": STARTED, "now": time.strftime("%Y-%m-%dT%H:%M:%S")})
        sset = str(q.get("set", "")).upper()
        if u.path in ("/", "/rules"):
            if sset in RULES_BY_SET:
                return self._send(200, RULES_BY_SET[sset], text=True)
            return self._send(200, RULES, text=True)
        if u.path == "/games":
            if sset in RULES_BY_SET:
                return self._send(200, {"set": sset, "max_shots": MAX_SHOTS, "max_questions": 0 if QMODE[sset] == "none" else MAX_QUESTIONS,
                                        "games": [{"game": g, "ship_lengths_multiset": b["lengths"]} for g, b in sorted(BOARDS.items()) if b["set"] == sset]})
            return self._send(200, {"max_shots": MAX_SHOTS, "max_questions": MAX_QUESTIONS,
                                    "games": [{"game": g, "ship_lengths_multiset": b["lengths"]} for g, b in sorted(BOARDS.items()) if b["set"] in "HTF"]})
        if u.path == "/state":
            p, g = q.get("player"), q.get("game")
            if not valid_player(p) or g not in BOARDS:
                return self._send(400, {"error": "need valid player and game"})
            with LOCK:
                return self._send(200, view(p, g))
        return self._send(404, {"error": "unknown endpoint; see GET /rules"})

    def do_POST(self):
        u = urlparse(self.path)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return self._send(400, {"error": "body must be JSON"})
        p, g = body.get("player"), body.get("game")
        if not valid_player(p) or g not in BOARDS:
            return self._send(400, {"error": "need valid 'player' (letters/digits/_-.) and existing 'game'"})
        ts = time.time()
        with LOCK:
            try:
                if u.path == "/shot":
                    res = do_shot(p, g, body.get("tile"), ts)
                    log({"ts": ts, "kind": "shot", "player": p, "game": g, "tile": body.get("tile"),
                         "valid": res.get("valid", False), "result": res.get("result"), "message": res.get("message")})
                elif u.path == "/question":
                    q = {k: body.get(k) for k in ("kind", "ship", "tiles", "length") if k in body}
                    res = do_question(p, g, q, ts)
                    ent = {"ts": ts, "kind": "question", "player": p, "game": g, "q": q, "valid": res.get("valid", False),
                           "answer": res.get("answer"), "message": res.get("message")}
                    if res.get("valid") and BOARDS[g]["set"] in ("Q", "P"):
                        ent["truth"] = GAMES[(p, g)]["questions"][-1]["_truth"]
                    log(ent)
                else:
                    return self._send(404, {"error": "unknown endpoint; see GET /rules"})
            except (ValueError, TypeError) as ex:
                log({"ts": ts, "kind": u.path.strip("/"), "player": p, "game": g, "body": body, "valid": False, "message": str(ex)})
                return self._send(400, {"valid": False, "error": str(ex)})
        return self._send(200 if res.get("valid") else 409, res)


def main():
    n = replay_log()
    print(f"replayed {n} events; {len(GAMES)} attempts; serving 127.0.0.1:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()


if __name__ == "__main__":
    main()
