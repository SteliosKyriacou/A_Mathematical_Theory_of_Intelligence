"""Wordle referee server for AI-agent games (stdlib only).

  GET  /health                 -> {"ok": true, ...}
  GET  /rules                  -> plain-text rules
  GET  /games                  -> list of game ids
  GET  /state?player=P&game=G  -> history so far (answer only after game over)
  POST /guess {"game":"g07","player":"p1","guess":"crane"}
       -> {"feedback","guess_number","solved","game_over","valid","message"[, "answer"]}

State is per (player, game) and is rebuilt from the append-only log data/ai_games.jsonl at
startup, so restarts do not reset games. Every request is logged with a UTC timestamp.
"""
import json
import os
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from wordle import feedback  # noqa: E402

DATA = os.path.join(HERE, "data")
LOG = os.path.join(DATA, "ai_games.jsonl")
HOST, PORT = "127.0.0.1", int(os.environ.get("REFEREE_PORT", "8777"))
MAX_GUESSES = 6

ALLOWED = set(w.strip() for w in open(os.path.join(DATA, "allowed.txt")) if w.strip())
SECRETS = {g: v["word"] for g, v in json.load(open(os.path.join(DATA, "ai_game_secrets.json")))["games"].items()}
LOCK = threading.Lock()
STATE = {}  # (player, game) -> {"guesses": [...], "feedback": [...], "solved": bool}
STARTED = datetime.now(timezone.utc).isoformat()

RULES = f"""WORDLE REFEREE — RULES
Games: {len(SECRETS)} independent games with ids {', '.join(sorted(SECRETS))}.
Each game has a fixed secret 5-letter English word, drawn from the original (2021-22) NYT Wordle
answer list (common words). The secret is the same for every player of that game id.

Play by POSTing JSON to /guess :  {{"game": "g07", "player": "<your id>", "guess": "crane"}}
  e.g. curl -s -X POST http://{HOST}:{PORT}/guess -H 'Content-Type: application/json' \\
            -d '{{"game":"g01","player":"p1","guess":"crane"}}'
Response JSON: feedback, guess_number, solved, game_over, valid, message (and answer once the game is over).

Feedback: a 5-character string, one per position of your guess:
  G = right letter, right position (green)
  Y = letter is in the word but in another position (yellow)
  B = letter not in the word, or no unmatched copies left (black/grey)
Duplicate letters: greens are assigned first; then, left to right, a letter is Y only while the
secret still has unmatched copies of that letter. E.g. guess SPEED vs secret ABIDE -> BBYBY.

Valid guesses must be 5-letter words in the standard Wordle allowed-guess list (12972 words).
Invalid words return valid=false and do NOT count as a guess.
You have at most {MAX_GUESSES} valid guesses per game. The game ends when you solve it (feedback GGGGG)
or after {MAX_GUESSES} valid guesses; then the answer is revealed. Further guesses are not counted.
State is kept per (player, game): use one consistent player id. GET /state?player=..&game=.. shows your history.
Normal mode (hints need not be reused).
"""


def now():
    return datetime.now(timezone.utc).isoformat()


def log(rec):
    rec = {"ts": now(), **rec}
    with open(LOG, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def rebuild():
    if not os.path.exists(LOG):
        return 0
    n = 0
    for line in open(LOG):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get("endpoint") == "/guess" and r.get("counted"):
            st = STATE.setdefault((r["player"], r["game"]), {"guesses": [], "feedback": [], "solved": False})
            st["guesses"].append(r["guess"])
            st["feedback"].append(r["feedback"])
            st["solved"] = st["solved"] or r["feedback"] == "GGGGG"
            n += 1
    return n


def over(st):
    return st["solved"] or len(st["guesses"]) >= MAX_GUESSES


class H(BaseHTTPRequestHandler):
    server_version = "MTIReferee/1.0"

    def log_message(self, fmt, *args):  # silence stderr access log; we log to jsonl
        pass

    def _send(self, code, body, ctype="application/json"):
        data = (json.dumps(body) if ctype == "application/json" else body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        log({"endpoint": u.path, "method": "GET", "query": q, "client": self.client_address[0]})
        if u.path == "/health":
            return self._send(200, {"ok": True, "games": len(SECRETS), "started": STARTED, "now": now()})
        if u.path == "/rules":
            return self._send(200, RULES, "text/plain")
        if u.path == "/games":
            return self._send(200, {"games": sorted(SECRETS), "max_guesses": MAX_GUESSES})
        if u.path == "/state":
            p, g = q.get("player", ""), q.get("game", "")
            if g not in SECRETS:
                return self._send(404, {"error": "unknown game"})
            with LOCK:
                st = STATE.get((p, g), {"guesses": [], "feedback": [], "solved": False})
                body = {"player": p, "game": g, "guesses": st["guesses"], "feedback": st["feedback"],
                        "solved": st["solved"], "game_over": over(st)}
                if over(st):
                    body["answer"] = SECRETS[g]
            return self._send(200, body)
        return self._send(404, {"error": "not found; see GET /rules"})

    def do_POST(self):
        u = urlparse(self.path)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(min(n, 10000)).decode("utf-8", "replace")
        except Exception:
            raw = ""
        if u.path != "/guess":
            log({"endpoint": u.path, "method": "POST", "raw": raw[:500], "client": self.client_address[0]})
            return self._send(404, {"error": "not found; see GET /rules"})
        try:
            req = json.loads(raw)
            game = str(req["game"]).strip()
            player = str(req["player"]).strip()[:64]
            guess = str(req["guess"]).strip().lower()
        except Exception:
            log({"endpoint": "/guess", "method": "POST", "raw": raw[:500], "error": "bad request",
                 "client": self.client_address[0]})
            return self._send(400, {"valid": False, "message": "bad request: need JSON {game, player, guess}"})
        base = {"endpoint": "/guess", "method": "POST", "player": player, "game": game, "guess": guess,
                "client": self.client_address[0]}
        if game not in SECRETS or not player:
            log({**base, "valid": False, "counted": False, "error": "unknown game or empty player"})
            return self._send(400, {"valid": False, "message": "unknown game id or empty player id; see GET /games"})
        with LOCK:
            st = STATE.setdefault((player, game), {"guesses": [], "feedback": [], "solved": False})
            k = len(st["guesses"])
            if over(st):
                log({**base, "valid": guess in ALLOWED, "counted": False, "error": "game over"})
                return self._send(200, {"feedback": None, "guess_number": k, "solved": st["solved"],
                                        "game_over": True, "valid": False, "answer": SECRETS[game],
                                        "message": "game already over; guess not counted"})
            if len(guess) != 5 or guess not in ALLOWED:
                log({**base, "valid": False, "counted": False, "guess_number": k})
                return self._send(200, {"feedback": None, "guess_number": k, "solved": False, "game_over": False,
                                        "valid": False, "message": "not in word list; not counted"})
            fb = feedback(guess, SECRETS[game])
            st["guesses"].append(guess)
            st["feedback"].append(fb)
            st["solved"] = fb == "GGGGG"
            k += 1
            go = over(st)
            body = {"feedback": fb, "guess_number": k, "solved": st["solved"], "game_over": go, "valid": True,
                    "message": "solved!" if st["solved"] else ("game over" if go else f"{MAX_GUESSES - k} guesses left")}
            if go:
                body["answer"] = SECRETS[game]
            log({**base, "valid": True, "counted": True, "feedback": fb, "guess_number": k,
                 "solved": st["solved"], "game_over": go})
        return self._send(200, body)


if __name__ == "__main__":
    n = rebuild()
    log({"endpoint": "_startup", "rebuilt_guesses": n, "pid": os.getpid()})
    srv = ThreadingHTTPServer((HOST, PORT), H)
    print(f"referee on http://{HOST}:{PORT} (rebuilt {n} guesses)", flush=True)
    srv.serve_forever()
