"""Second referee (sets R, O and M) for AI-agent games — stdlib only, same API shape as ../referee.py.

  GET  /health                 -> {"ok": true, ...}
  GET  /rules[?set=R|O|M]        -> plain-text rules (both sets if no `set`)
  GET  /games                  -> game ids per set
  GET  /state?player=P&game=G  -> history so far (answer only after game over)
  POST /guess {"game":"r07"|"o07"|"m07","player":"p1","guess":"<5 letters>"}
       -> {"feedback","guess_number","solved","game_over","valid","message"[, "answer"]}

State is per (player, game), rebuilt at startup from the append-only log data/ai_games2.jsonl.
Secrets: secrets/games2.json (never shown to players). Port 8778 (env REFEREE2_PORT).
Feedback: wordle.feedback (pure Python), checked against the Lean-verified `wordle_fb` on all 7776^2 set-M pairs
and on all allowed x R-answer pairs (verify_fb2.py).
"""
import json
import os
import sys
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from wordle import feedback  # noqa: E402

LOG = os.path.join(HERE, "data", "ai_games2.jsonl")
HOST, PORT = "127.0.0.1", int(os.environ.get("REFEREE2_PORT", "8778"))
_sec = json.load(open(os.path.join(HERE, "secrets", "games2.json")))
ALLOWED_R = set(w.strip() for w in open(os.path.join(HERE, "..", "data", "allowed.txt")) if w.strip())
ALLOWED_R |= {v["word"] for v in _sec["R"]["games"].values()}  # every R answer is a valid guess (all already were)
ALPHA = _sec["M"]["alphabet"]
SETS = {
    "R": {"secrets": {g: v["word"] for g, v in _sec["R"]["games"].items()}, "max": _sec["R"]["max_guesses"]},
    "O": {"secrets": {g: v["word"] for g, v in _sec["O"]["games"].items()}, "max": _sec["O"]["max_guesses"]},
    "M": {"secrets": {g: v["word"] for g, v in _sec["M"]["games"].items()}, "max": _sec["M"]["max_guesses"]},
}
WORD_SETS = ("R", "O")
GAME_SET = {g: s for s, d in SETS.items() for g in d["secrets"]}
SECRETS = {g: w for d in SETS.values() for g, w in d["secrets"].items()}
LOCK = threading.Lock()
STATE = {}
STARTED = datetime.now(timezone.utc).isoformat()
URL = f"http://{HOST}:{PORT}"


def ids(s):
    v = sorted(SETS[s]["secrets"])
    return f"{v[0]} .. {v[-1]}"


# De-primed rules: no real word and no example guess anywhere in the word-set rules (referee 1's example
# request used a real word and every AI game opened with it). Request examples use placeholders only.
def word_rules(s):
    first = sorted(SETS[s]["secrets"])[0]
    mx = SETS[s]["max"]
    return f"""WORD-GUESSING REFEREE (set {s}) — RULES
Games: {len(SETS[s]['secrets'])} independent games with ids {ids(s)}.
Each game has a fixed secret 5-letter English word chosen by the NYT Wordle editors.
The secret is the same for every player of that game id; different game ids have different secrets.

Play by POSTing JSON to /guess :  {{"game": "<game id>", "player": "<your id>", "guess": "<your 5-letter guess>"}}
  e.g. curl -s -X POST {URL}/guess -H 'Content-Type: application/json' \\
            -d '{{"game":"{first}","player":"<your id>","guess":"<your 5-letter guess>"}}'
Response JSON: feedback, guess_number, solved, game_over, valid, message (and answer once the game is over).

Feedback: a 5-character string over {{G,Y,B}}, one character per position of your guess:
  G = right letter, right position (green)
  Y = letter is in the secret but in another position (yellow)
  B = letter not in the secret, or no unmatched copies left (black/grey)
Exact rule (handles repeated letters):
  Step 1: every position where your letter equals the secret's letter gets G.
  Step 2: for each letter, count the secret's copies at positions that did NOT get G ("unmatched copies").
  Step 3: go through the remaining (non-G) positions of your guess from left to right: if the secret still has an
          unmatched copy of that letter, the position gets Y and one copy is used up; otherwise it gets B.
  Illustration (pattern only): if the secret contains exactly one copy of some letter, not at either of the two
  positions where your guess has that letter, then the left copy in your guess gets Y and the right copy gets B.
  If one of your two copies is in the right position, that copy gets G and the remaining copy gets B.

Valid guesses must be 5-letter words in the standard Wordle allowed-guess dictionary ({len(ALLOWED_R)} words;
case-insensitive). Invalid words return valid=false and do NOT count as a guess.
You have at most {mx} valid guesses per game. The game ends when you solve it (feedback GGGGG)
or after {mx} valid guesses; then the answer is revealed. Further guesses are not counted.
State is kept per (player, game): use one consistent player id. GET /state?player=..&game=.. shows your history.
Normal mode (hints need not be reused).
"""


RULES_R = word_rules("R")
RULES_O = word_rules("O")

# Feedback examples below were computed with the Lean-verified kernel wordle_fb.
RULES_M = f"""CODE-BREAKING REFEREE (set M) — RULES
Games: {len(SETS['M']['secrets'])} independent games with ids {ids('M')}.
Each game has a fixed secret code: a string of exactly 5 characters over the 6-letter alphabet
{{{','.join(ALPHA)}}}. Repeated letters are allowed. Each secret was drawn uniformly at random from all
6^5 = 7776 such strings (independently per game). It is not a word. The secret is the same for every
player of that game id.

Play by POSTing JSON to /guess :  {{"game": "<game id>", "player": "<your id>", "guess": "<your 5-character guess>"}}
  e.g. curl -s -X POST {URL}/guess -H 'Content-Type: application/json' \\
            -d '{{"game":"m01","player":"<your id>","guess":"<your 5-character guess>"}}'
Response JSON: feedback, guess_number, solved, game_over, valid, message (and answer once the game is over).

Valid guesses: ANY string of exactly 5 characters over {{{','.join(ALPHA)}}} (case-insensitive; repeats allowed).
Anything else returns valid=false and does NOT count as a guess.

Feedback (exactly Wordle's rules): a 5-character string over {{G,Y,B}}, one character per position of your guess.
  Step 1: every position i where guess[i] == secret[i] gets G.
  Step 2: for each letter, count the secret's copies at positions that did NOT get G ("unmatched copies").
  Step 3: go through the remaining (non-G) positions of the guess from left to right: if the secret still has an
          unmatched copy of guess[i], that position gets Y and one copy is used up; otherwise it gets B.
  So a letter is B if it does not occur in the secret, or if all its copies are already accounted for
  by G's or by Y's further to the left.
  Examples:  secret DABFF, guess EDDAF -> BYBYG   (F at position 5 is G; E is not in the secret; the D at
                                                   position 2 takes the secret's only D as Y, so the D at
                                                   position 3 gets B; A is Y)
             secret AABBC, guess BBBAA -> YBGYY   (position 3 is G and uses one of the secret's two B's; the
                                                   B at position 1 takes the other B as Y, the B at position 2
                                                   gets B; both A's are Y)
You have at most {SETS['M']['max']} valid guesses per game. The game ends when you solve it (feedback GGGGG)
or after {SETS['M']['max']} valid guesses; then the secret is revealed. Further guesses are not counted.
State is kept per (player, game): use one consistent player id. GET /state?player=..&game=.. shows your history.
There is no hard mode: any valid string may be guessed at any time.
"""

RULES = {"R": RULES_R, "O": RULES_O, "M": RULES_M}
INDEX = f"""MTI REFEREE 2 — three game sets on this server ({URL}).
  set R: game ids {ids('R')}  -> rules: GET /rules?set=R
  set O: game ids {ids('O')}  -> rules: GET /rules?set=O
  set M: game ids {ids('M')}  -> rules: GET /rules?set=M
The game id in POST /guess determines the set. Full rules of all sets follow.

================================================================
{RULES_R}
================================================================
{RULES_O}
================================================================
{RULES_M}"""


def now():
    return datetime.now(timezone.utc).isoformat()


def log(rec):
    rec = {"ts": now(), **rec}
    with open(LOG, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def new_state():
    return {"guesses": [], "feedback": [], "solved": False}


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
            st = STATE.setdefault((r["player"], r["game"]), new_state())
            st["guesses"].append(r["guess"])
            st["feedback"].append(r["feedback"])
            st["solved"] = st["solved"] or r["feedback"] == "GGGGG"
            n += 1
    return n


def over(st, game):
    return st["solved"] or len(st["guesses"]) >= SETS[GAME_SET[game]]["max"]


def normalise(game, guess):
    """Returns (normalised guess, valid?)."""
    if GAME_SET[game] in WORD_SETS:
        g = guess.lower()
        return g, len(g) == 5 and g in ALLOWED_R
    g = guess.upper()
    return g, len(g) == 5 and all(c in ALPHA for c in g)


class H(BaseHTTPRequestHandler):
    server_version = "MTIReferee2/1.0"

    def log_message(self, fmt, *args):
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
            return self._send(200, {"ok": True, "sets": {s: len(d["secrets"]) for s, d in SETS.items()},
                                    "games": len(SECRETS), "started": STARTED, "now": now()})
        if u.path == "/rules":
            s = q.get("set", "").upper()
            if s in RULES:
                return self._send(200, RULES[s], "text/plain")
            return self._send(200, INDEX, "text/plain")
        if u.path == "/games":
            return self._send(200, {"sets": {s: {"games": sorted(d["secrets"]), "max_guesses": d["max"]}
                                             for s, d in SETS.items()}})
        if u.path == "/state":
            p, g = q.get("player", ""), q.get("game", "")
            if g not in SECRETS:
                return self._send(404, {"error": "unknown game"})
            with LOCK:
                st = STATE.get((p, g), new_state())
                body = {"player": p, "game": g, "set": GAME_SET[g], "guesses": st["guesses"],
                        "feedback": st["feedback"], "solved": st["solved"], "game_over": over(st, g),
                        "max_guesses": SETS[GAME_SET[g]]["max"]}
                if over(st, g):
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
            game = str(req["game"]).strip().lower()
            player = str(req["player"]).strip()[:64]
            guess = str(req["guess"]).strip()
        except Exception:
            log({"endpoint": "/guess", "method": "POST", "raw": raw[:500], "error": "bad request",
                 "client": self.client_address[0]})
            return self._send(400, {"valid": False, "message": "bad request: need JSON {game, player, guess}"})
        base = {"endpoint": "/guess", "method": "POST", "player": player, "game": game, "guess": guess[:64],
                "client": self.client_address[0]}
        if game not in SECRETS or not player:
            log({**base, "valid": False, "counted": False, "error": "unknown game or empty player"})
            return self._send(400, {"valid": False, "message": "unknown game id or empty player id; see GET /games"})
        mx = SETS[GAME_SET[game]]["max"]
        g, ok = normalise(game, guess)
        base["guess"] = g[:64]
        with LOCK:
            st = STATE.setdefault((player, game), new_state())
            k = len(st["guesses"])
            if over(st, game):
                log({**base, "valid": ok, "counted": False, "error": "game over"})
                return self._send(200, {"feedback": None, "guess_number": k, "solved": st["solved"],
                                        "game_over": True, "valid": False, "answer": SECRETS[game],
                                        "message": "game already over; guess not counted"})
            if not ok:
                log({**base, "valid": False, "counted": False, "guess_number": k})
                msg = ("not in word list; not counted" if GAME_SET[game] in WORD_SETS
                       else f"guess must be 5 characters over {ALPHA}; not counted")
                return self._send(200, {"feedback": None, "guess_number": k, "solved": False, "game_over": False,
                                        "valid": False, "message": msg})
            fb = feedback(g, SECRETS[game])
            st["guesses"].append(g)
            st["feedback"].append(fb)
            st["solved"] = fb == "GGGGG"
            k += 1
            go = over(st, game)
            body = {"feedback": fb, "guess_number": k, "solved": st["solved"], "game_over": go, "valid": True,
                    "message": "solved!" if st["solved"] else ("game over" if go else f"{mx - k} guesses left")}
            if go:
                body["answer"] = SECRETS[game]
            log({**base, "valid": True, "counted": True, "feedback": fb, "guess_number": k,
                 "solved": st["solved"], "game_over": go})
        return self._send(200, body)


if __name__ == "__main__":
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    n = rebuild()
    log({"endpoint": "_startup", "rebuilt_guesses": n, "pid": os.getpid()})
    srv = ThreadingHTTPServer((HOST, PORT), H)
    print(f"referee2 on {URL} (rebuilt {n} guesses)", flush=True)
    srv.serve_forever()
