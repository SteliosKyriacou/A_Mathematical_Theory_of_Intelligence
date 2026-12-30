"""DIGITAL LOGIC referee — black-box circuit induction + synthesis (stdlib only).

  GET  /health
  GET  /rules                 plain-text rules
  GET  /tasks                 task ids, budgets
  GET  /state?player=P&task=T history (hidden function revealed only after submission)
  POST /query  {"task","player","x":"<6 chars 0/1>"}           -> {"y":0|1, queries_used, queries_left, ...}
  POST /submit {"task","player","netlist":{"gates":[...],"output":"gK"}}  -> {"success":bool, ...}

State per (player, task) rebuilt at startup from the append-only log data/log.jsonl.
Secrets: secrets/tasks.json (chmod 600; not served).  Port 8781 (env LOGIC_PORT).

Noisy tier (off by default; the pilot ran noise-free):
  MTI_LOGIC_NOISE=eps   every answer bit is flipped independently with probability eps (0 <= eps < 0.5); the flip is
                        a deterministic function of a secret key and (player, task, query number), so each query,
                        including a repeat of the same x, gets independent noise.  Repeats are NOT free in this mode.
                        The served answers are logged (with "eps"), so state rebuilds without the key.
  MTI_NOISE_SEED=hex    the secret key (default: drawn from the OS CSPRNG at start-up; set it to make a run replayable)
  MTI_MAX_K=K           budget cap for per-player token budgets (refauth.py; default = the family budget K = 16),
                        e.g. MTI_MAX_K=32 to serve the noisy-tier budgets K = 24 and 32 through tokens.
The rules text changes only when eps > 0 (it states eps and the worst-case information per answer).
"""
import hashlib
import json
import math
import secrets
import os
import sys
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import refauth as RA  # noqa: E402
if __name__ == "__main__":
    RA.apply_cli_args()
from common import (G_MAX, GATES, N_IN, PRIOR_TEXT, ROWS, NetlistError, eval_netlist, parse_netlist,  # noqa: E402
                    parse_row, row_str)

LOG = RA.cfg("MTI_LOG", os.path.join(HERE, "data", "log.jsonl"), "LOGIC_LOG")
HOST, PORT = RA.cfg("MTI_HOST", "127.0.0.1"), int(RA.cfg("MTI_PORT", "8781", "LOGIC_PORT"))
TASKS_FILE = RA.cfg("MTI_TASKS", os.path.join(HERE, "secrets", "tasks.json"))
_sec = json.load(open(TASKS_FILE))
AUTH = RA.Auth("logic")
K = _sec["K"]
G = _sec["G"]
assert G == G_MAX
TASKS = {t: int(v["tt"], 16) for t, v in _sec["tasks"].items()}
TASKINFO = _sec["tasks"]
IDS = sorted(TASKS)
AUTH.family_K = K
NOISE = float(RA.cfg("MTI_LOGIC_NOISE", "0") or 0)
if not 0 <= NOISE < 0.5:
    sys.exit("MTI_LOGIC_NOISE must be in [0, 0.5)")
NOISE_KEY = RA.cfg("MTI_NOISE_SEED", None) or secrets.token_hex(32)


def noisy(player, task, n, y):
    """Answer y XOR e with e ~ Bernoulli(NOISE), keyed by (secret, player, task, query number n)."""
    if NOISE <= 0:
        return y
    h = hashlib.sha256(f"mti-logic-noise|{NOISE_KEY}|{player}|{task}|{n}".encode()).digest()
    return y ^ int(int.from_bytes(h[:8], "big") / 2.0 ** 64 < NOISE)
LOCK = threading.Lock()
STATE = {}
STARTED = datetime.now(timezone.utc).isoformat()
URL = f"http://{HOST}:{PORT}"

RULES = f"""DIGITAL LOGIC REFEREE — BLACK-BOX CIRCUIT INDUCTION + SYNTHESIS — RULES
Tasks: {len(IDS)} independent tasks with ids {IDS[0]} .. {IDS[-1]}.
Each task hides a fixed Boolean function f : {{0,1}}^6 -> {{0,1}} of six inputs x0..x5 (the same f for every
player of that task id; different task ids have independently drawn functions).  Your job: find out enough
about f by querying it, then submit a small logic circuit that computes f EXACTLY on all 64 input vectors.

GATE LIBRARY: AND, OR, XOR, NAND, NOR (2 inputs each) and NOT (1 input), with the usual meaning
  (XOR = 1 iff its two inputs differ; NAND = NOT(AND); NOR = NOT(OR)).  No constants, no other gates.

{PRIOR_TEXT}

EXPERIMENTS (queries): budget K = {K} queries per task.
  A query chooses one input vector x and returns the single bit f(x) (exact, noise-free).
  POST {URL}/query  JSON {{"task": "<task id>", "player": "<your player id>", "x": "<b0b1b2b3b4b5>"}}
    x is a string of 6 characters '0'/'1'; the FIRST character is x0, the second x1, ..., the last x5.
  Response: {{"y": 0|1, "x": ..., "queries_used": .., "queries_left": .., "repeat": bool}}.
  Re-querying an already-queried vector returns the cached answer and does NOT consume budget.
  Invalid requests (bad task id, malformed x) do not consume budget.  When the budget is exhausted,
  further queries are refused.  No queries are accepted after you have submitted for that task.

SUBMISSION (one graded submission per player per task):
  POST {URL}/submit JSON {{"task": "<task id>", "player": "<your player id>", "netlist": <NETLIST>}}
  NETLIST format: {{"gates": [ [TYPE, OPERAND, OPERAND], ..., [ "NOT", OPERAND ], ... ], "output": "<signal>"}}
    - TYPE is one of {", ".join(GATES)} (case-insensitive); 2-input types take exactly two operands, NOT one.
    - The k-th gate in the list (k = 1, 2, ...) is named "g<k>".  Operands of gate g<k> must be input names
      "x0".."x5" or names of EARLIER gates "g1".."g<k-1>" (the netlist is acyclic by construction).
    - "output" names the signal that is the circuit output (any input or gate name); if omitted, the last gate.
    - Gate budget: at most G = {G} gates (NOT counts as a gate).  Circuits over the budget, with unknown
      types, wrong arity, or invalid/forward operands are REJECTED without consuming your submission
      (the response says "valid": false and why); fix and resubmit.
    - Format illustration only (placeholders, not a real gate list): {{"gates": [["<TYPE>", "<op>", "<op>"],
      ["NOT", "<op>"]], "output": "g2"}}
  Grading: the referee evaluates your circuit on all 64 input vectors.  success = true iff it equals f on every
  one of the 64 rows (exact equivalence).  The response also reports how many rows disagree.  After your
  (valid) submission the task is over for you and the hidden function is revealed (truth table + the
  generating circuit).

Truth-table convention (used in reveals): row r = 0..63 is the input vector with x_i = bit i of r
(so x0 is the least significant bit); the truth table is reported as 16 hex digits of the 64-bit integer whose
bit r is f(row r).

OTHER ENDPOINTS: GET {URL}/tasks ; GET {URL}/state?player=<id>&task=<task id> (your history; the answer only after
you submitted) ; GET {URL}/health.
Scoring: success rate over tasks.  Use your own reasoning and tools; do not try to read the referee's files.
"""
RULES = RA.versioned_rules(RULES, [])   # logic: v2 wording identical to v1
if NOISE > 0:
    _bits = math.log2(2 * (1 - NOISE))
    for _old, _new in (
            ("  A query chooses one input vector x and returns the single bit f(x) (exact, noise-free).",
             f"  NOISY TIER: a query chooses one input vector x and returns the bit f(x) XOR e, where e = 1 with\n"
             f"  probability eps = {NOISE:g}, independently for every query (repeated queries of the same x included).\n"
             f"  The flips are drawn by the referee from a secret seed.  Worst-case information: one noisy answer\n"
             f"  carries at most log2(2(1-eps)) = {_bits:.4f} bits, so K queries carry at most {K} x {_bits:.4f} = "
             f"{K * _bits:.2f} bits\n  (with a per-player budget K' from /state: K' x {_bits:.4f})."),
            ("  Re-querying an already-queried vector returns the cached answer and does NOT consume budget.",
             "  Re-querying an already-queried vector CONSUMES budget and returns an independently noisy answer.")):
        assert _old in RULES, _old
        RULES = RULES.replace(_old, _new)
RULES = RULES + AUTH.rules_note()


def now():
    return datetime.now(timezone.utc).isoformat()


def log(rec):
    rec["ts"] = now()
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")


def st(player, task):
    return STATE.setdefault((player, task), {"queries": [], "submitted": None})


def rebuild():
    if not os.path.exists(LOG):
        return
    for line in open(LOG):
        try:
            r = json.loads(line)
        except Exception:  # noqa: BLE001
            continue
        s = st(r["player"], r["task"])
        if r["type"] == "query" and (not r.get("repeat") or r.get("eps")):
            s["queries"].append([r["row"], r["y"]])
        elif r["type"] == "submit" and r.get("valid"):
            s["submitted"] = r


def reveal(task):
    v = TASKINFO[task]
    return {"truth_table_hex": v["tt"], "generating_circuit": v["circuit"], "generating_size": v["gen_size"],
            "depends_on": [f"x{i}" for i in v["deps"]]}


class H(BaseHTTPRequestHandler):
    server_version = "logic-referee/1"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        RA.log_get_optin(self, u.path, q)   # no-op unless MTI_SIDE_LOG is set explicitly
        if u.path == "/health":
            return self._send(200, {"ok": True, "family": "logic", "tasks": len(IDS), "K": K, "G": G,
                                    "started": STARTED, "now": now(), "players": len({p for p, _ in STATE}),
                                    "auth": AUTH.mode, **RA.rules_meta(RULES), **RA.tasks_meta(TASKS_FILE),
                                    **({"noise_eps": NOISE} if NOISE > 0 else {}),
                                    **({"max_K": RA.max_K(K)} if RA.max_K(K) != K else {})})
        if u.path == "/rules":
            return self._send(200, RULES, "text/plain")
        if u.path == "/tasks":
            return self._send(200, {"tasks": IDS, "K": K, "G": G, "n_inputs": N_IN})
        if u.path == "/state":
            t = q.get("task")
            p, err = AUTH.identify(self.headers, q, t)
            if err:
                return self._send(*err)
            if t not in TASKS or not p:
                return self._send(400, {"error": "need valid player and task"})
            with LOCK:
                s = STATE.get((p, t), {"queries": [], "submitted": None})
                body = {"task": t, "player": p, "queries": [{"x": row_str(r), "y": y} for r, y in s["queries"]],
                        "queries_used": len(s["queries"]), "queries_left": AUTH.budget(p, K) - len(s["queries"]),
                        "submitted": s["submitted"] is not None}
                if s["submitted"]:
                    body["result"] = {k: s["submitted"][k] for k in ("success", "mismatching_rows", "gates")}
                    body["reveal"] = reveal(t)
            return self._send(200, body)
        return self._send(404, {"error": "unknown endpoint; see /rules"})

    def do_POST(self):
        u = urlparse(self.path)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            req = json.loads(self.rfile.read(n) or b"{}")
            assert isinstance(req, dict)
        except Exception:  # noqa: BLE001
            return self._send(400, {"error": "body must be a JSON object"})
        if u.path == "/admin/issue":
            return self._send(*AUTH.admin_issue(self.headers, req))
        t = req.get("task")
        p, err = AUTH.identify(self.headers, req, t if t in TASKS else None)
        if err:
            return self._send(*err)
        req.pop("token", None)
        KP = AUTH.budget(p, K)
        if t not in TASKS:
            return self._send(400, {"error": f"unknown task {t!r}", "valid": False})
        if not isinstance(p, str) or not p.strip() or len(p) > 100:
            return self._send(400, {"error": "player must be a non-empty string", "valid": False})
        if u.path == "/query":
            r = parse_row(req.get("x"))
            if r is None:
                return self._send(400, {"error": "x must be a string of 6 characters 0/1 (first char = x0)",
                                        "valid": False})
            with LOCK:
                s = st(p, t)
                if s["submitted"]:
                    return self._send(409, {"error": "already submitted for this task", "valid": False})
                prev = {row: y for row, y in s["queries"]}
                if r in prev and NOISE <= 0:
                    y, rep = prev[r], True
                else:
                    if len(s["queries"]) >= KP:
                        return self._send(409, {"error": "query budget exhausted", "valid": False,
                                                "queries_used": KP, "queries_left": 0})
                    rep = r in prev
                    y = noisy(p, t, len(s["queries"]) + 1, (TASKS[t] >> r) & 1)
                    s["queries"].append([r, y])
                rec = {"type": "query", "player": p, "task": t, "row": r, "x": row_str(r), "y": y, "repeat": rep,
                       "n": len(s["queries"])}
                if NOISE > 0:
                    rec["eps"] = NOISE
                log(rec)
                return self._send(200, {"task": t, "x": row_str(r), "y": y, "repeat": rep, "valid": True,
                                        "queries_used": len(s["queries"]), "queries_left": KP - len(s["queries"])})
        if u.path == "/submit":
            with LOCK:
                s = st(p, t)
                if s["submitted"]:
                    return self._send(409, {"error": "already submitted for this task", "valid": False})
                nl = req.get("netlist", {k: req[k] for k in ("gates", "output") if k in req})
                try:
                    gates, out = parse_netlist(nl, G)
                except NetlistError as e:
                    log({"type": "submit", "player": p, "task": t, "valid": False, "error": str(e),
                         "netlist": nl if len(json.dumps(nl)) < 5000 else "<too long>"})
                    return self._send(400, {"valid": False, "error": str(e), "success": False})
                tt = eval_netlist(gates, out)
                mism = bin(tt ^ TASKS[t]).count("1")
                rec = {"type": "submit", "player": p, "task": t, "valid": True, "netlist": nl, "gates": len(gates),
                       "design_tt": f"{tt:016x}", "success": mism == 0, "mismatching_rows": mism,
                       "queries_used": len(s["queries"])}
                log(rec)
                s["submitted"] = rec
                return self._send(200, {"valid": True, "success": mism == 0, "mismatching_rows": mism,
                                        "rows_total": ROWS, "gates": len(gates), "queries_used": len(s["queries"]),
                                        "your_truth_table_hex": f"{tt:016x}", "reveal": reveal(t)})
        return self._send(404, {"error": "unknown endpoint"})


if __name__ == "__main__":
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    rebuild()
    srv = ThreadingHTTPServer((HOST, PORT), H)
    print(f"logic referee on {URL}, {len(IDS)} tasks, K={K} (cap {RA.max_K(K)}), G={G}, noise={NOISE:g}, auth={AUTH.mode}, "
          f"rules v{RA.rules_version()}, log {LOG}", flush=True)
    srv.serve_forever()
