#!/usr/bin/env python3
"""V3 probe referee (one process per family; systemd user unit mti-v3-<family>, ports 8810-8829).

  server.py --family bs [--port 8810]

Players are registered by the driver in secrets/players/<family>.json (re-read when it changes):
  {player: {"token_sha256", "set", "items": [ids], "cfg": <probe config name>, "params": {overrides},
            "cond": "A"|"B", "expires": epoch, "revoked": bool}}
Items: sets/<set>/<family>.jsonl (pilot sets, public) or secrets/sets/<set>/<family>.jsonl (evaluation sets,
private until the reveal).  Log: data/<family>/<set>.jsonl (append-only, fsync; state is rebuilt from it).
The referee validates and logs only; it never grades online and never returns success (scores are computed
offline by analysis/score.py).  Per-player single flight: a request that arrives while another request of the same
player is being served is rejected (409) and logged ('parallel_rejected').
Per-session noise salt = HMAC(secrets/salt_key.txt, player id) (persistent noise within a session; independent
realisations across sessions).
"""
import argparse
import hashlib
import hmac
import json
import os
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
V3EXP = os.path.dirname(HERE)
sys.path.insert(0, V3EXP)
from fam import registry  # noqa: E402
from fam.base import ProbeError, jdump  # noqa: E402
from fam import paths  # noqa: E402

PROTOCOL = """PROTOCOL (all requests need the header  Authorization: Bearer <your token>):
  GET  /items                      your item ids, in the order you must do them, with their status
  GET  /item?id=ID                 the item (everything you are given for it) and your remaining budgets
  GET  /state?id=ID                your own requests and answers so far for that item
  POST /experiment {"item": ID, "query": ...}        (only where the probe allows experiments)
  POST /belief     {"item": ID, "belief": {...}}     belief report (required where stated; before /submit; once)
  POST /submit     {"item": ID, "action": {...}}     final answer for the item (exactly once)
Items are independent draws from the stated generator; nothing you do on one item affects another, and no feedback
about success is ever returned.  Do the items one at a time, each to completion (belief, then submit), in the listed
order.  Send one request at a time: a request sent while another of yours is still being served is rejected.
Invalid requests are rejected with a message and do not use budget.
"""


def now():
    return time.time()


class State:
    def __init__(self, family):
        self.family = family
        self.F = registry.get(family)
        self.items = {}            # (set, id) -> item
        self.players = {}
        self.players_mtime = None
        self.hist = {}             # (player, item) -> {"exp": [rec], "sim": [..], "belief": rec|None, "submit": rec|None}
        self.lock = threading.Lock()
        self.loglock = threading.Lock()
        self.busy = set()
        self.salt_key = open(os.path.join(paths.SECRETS, "salt_key.txt")).read().strip()
        self.log_dir = os.path.join(paths.DATA, family)
        os.makedirs(self.log_dir, exist_ok=True)
        self.load_players()
        self.rebuild()

    # ---- registry / items ----
    def reg_path(self):
        return os.path.join(paths.SECRETS, "players", self.family + ".json")

    def load_players(self):
        p = self.reg_path()
        if not os.path.exists(p):
            self.players = {}
            return
        m = os.stat(p).st_mtime_ns
        if m != self.players_mtime:
            self.players = json.load(open(p))
            self.players_mtime = m
        for s_ in {rec["set"] for rec in self.players.values()}:
            self.load_set(s_)

    def load_set(self, s):
        """(re)load a set's item file when it is new or has changed on disk."""
        self.set_mtime = getattr(self, "set_mtime", {})
        for base in (os.path.join(paths.SETS, s), os.path.join(paths.SECRETS, "sets", s)):
            f = os.path.join(base, self.family + ".jsonl")
            if os.path.exists(f):
                m = os.stat(f).st_mtime_ns
                if self.set_mtime.get(f) == m:
                    return
                for line in open(f):
                    it = json.loads(line)
                    self.items[(s, it["id"])] = it
                self.set_mtime[f] = m
                return

    def rebuild(self):
        for fn in sorted(os.listdir(self.log_dir)):
            if fn.endswith(".jsonl"):
                for line in open(os.path.join(self.log_dir, fn)):
                    self.apply(json.loads(line))

    def apply(self, r):
        if r.get("kind") not in ("experiment", "sim", "belief", "submit"):
            return
        h = self.hist.setdefault((r["player"], r["item"]), {"exp": [], "sim": [], "belief": None, "submit": None,
                                                           "beliefs": []})
        if r["kind"] == "experiment":
            h["exp"].append(r)
        elif r["kind"] == "sim":
            h["sim"].append(r)
        else:
            h[r["kind"]] = r
            if r["kind"] == "belief":
                h["beliefs"].append(r)

    def log(self, rec, set_name):
        rec["t"] = now()
        line = jdump(rec) + "\n"
        with self.loglock:
            with open(os.path.join(self.log_dir, set_name + ".jsonl"), "a") as f:
                f.write(line)
                f.flush()
                os.fsync(f.fileno())
            self.apply(rec)

    def auth(self, headers):
        self.load_players()
        a = headers.get("Authorization", "")
        if not a.startswith("Bearer "):
            raise PermissionError("missing header  Authorization: Bearer <token>")
        th = hashlib.sha256(a[7:].strip().encode()).hexdigest()
        for pid, rec in self.players.items():
            if hmac.compare_digest(rec["token_sha256"], th):
                if rec.get("revoked") or (rec.get("expires") and now() > rec["expires"]):
                    raise PermissionError("token expired")
                return pid, rec
        raise PermissionError("unknown token")

    def salt(self, pid):
        return hmac.new(self.salt_key.encode(), pid.encode(), hashlib.sha256).hexdigest()

    def params(self, rec):
        p = dict(registry.PROBE_CONFIGS[self.family][rec["cfg"]])
        p.update(rec.get("params") or {})
        return p


ST = None


class H(BaseHTTPRequestHandler):
    server_version = "mti-v3-referee"

    def log_message(self, *a):
        pass

    def _send(self, code, obj, text=False):
        body = (obj if text else json.dumps(obj, indent=1)).encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8" if text else "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _guard(self, fn):
        try:
            pid, rec = ST.auth(self.headers)
        except PermissionError as e:
            return self._send(401, {"error": str(e)})
        with ST.lock:
            clash = pid in ST.busy
            if not clash:
                ST.busy.add(pid)
        if clash:
            ST.log({"kind": "parallel_rejected", "player": pid, "path": self.path}, rec["set"])
            return self._send(409, {"error": "one request at a time: your previous request is still being served"})
        try:
            return fn(pid, rec)
        except ProbeError as e:
            return self._send(400, {"error": str(e)})
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            return self._send(500, {"error": "internal error: %r" % e})
        finally:
            with ST.lock:
                ST.busy.discard(pid)

    def _item(self, rec, iid):
        if iid not in rec["items"]:
            raise ProbeError(f"unknown item {iid!r} (yours: {', '.join(rec['items'])})")
        it = ST.items.get((rec["set"], iid))
        if it is None:
            raise ProbeError("item not loaded")
        return it

    def _status(self, pid, iid):
        h = ST.hist.get((pid, iid))
        if not h:
            return "new"
        return "done" if h["submit"] else "in progress"

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/health":
            return self._send(200, {"ok": True, "family": ST.family, "sets": sorted({k[0] for k in ST.items}),
                                    "n_items": len(ST.items)})

        def g(pid, rec):
            P = ST.params(rec)
            if u.path == "/rules":
                return self._send(200, ST.F.rules(P["probe"], P) + "\n" + PROTOCOL, text=True)
            if u.path == "/items":
                return self._send(200, {"player": pid, "items": [{"id": i, "status": self._status(pid, i)}
                                                                  for i in rec["items"]]})
            if u.path == "/library" and hasattr(ST.F, "library"):
                return self._send(200, ST.F.library())
            if u.path in ("/item", "/state"):
                iid = q.get("id") or q.get("item")
                it = self._item(rec, iid)
                h = ST.hist.get((pid, iid), {"exp": [], "sim": [], "belief": None, "submit": None, "beliefs": []})
                bud = {"experiments_used": len(h["exp"]), "experiments_left": max(0, P.get("K", 0) - len(h["exp"]))
                       if P["probe"] in ("acq", "full") else 0}
                if P.get("sim_k"):
                    bud.update(sim_used=len(h["sim"]), sim_left=max(0, P["sim_k"] - len(h["sim"])))
                if u.path == "/item":
                    return self._send(200, {"id": iid, "probe": P["probe"], **it["public"], "budget": bud,
                                            "status": self._status(pid, iid)})
                return self._send(200, {"id": iid, "experiments": [{"query": r["query"], "answer": r["answer"]}
                                                                    for r in h["exp"]],
                                        "sim_calls": [{"request": r["request"], "answer": r["answer"]} for r in h["sim"]],
                                        "belief_submitted": h["belief"] is not None,
                                        "submitted": h["submit"] is not None, "budget": bud})
            return self._send(404, {"error": "unknown path"})
        return self._guard(g)

    def do_POST(self):
        u = urlparse(self.path)
        try:
            n = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(body, dict):
                raise ValueError
        except Exception:  # noqa: BLE001
            return self._send(400, {"error": "body must be a JSON object"})

        def p(pid, rec):
            P = ST.params(rec)
            iid = body.get("item")
            it = self._item(rec, iid)
            it = dict(it, params=P)
            key = (pid, iid)
            h = ST.hist.get(key, {"exp": [], "sim": [], "belief": None, "submit": None, "beliefs": []})
            multi = P["probe"] in getattr(ST.F, "multi_belief_probes", ())
            it["_transcript"] = h["exp"]
            if h["submit"]:
                raise ProbeError("this item is already submitted")
            base = {"player": pid, "item": iid, "set": rec["set"], "cfg": rec["cfg"], "cond": rec.get("cond")}
            if u.path == "/experiment":
                if P["probe"] not in ("acq", "full"):
                    raise ProbeError("no experiments in this probe")
                if len(h["exp"]) >= P.get("K", 0):
                    raise ProbeError(f"experiment budget exhausted (K = {P.get('K', 0)})")
                if hasattr(ST.F, "check_experiment"):
                    ST.F.check_experiment(it, body.get("query"), h["exp"], h["beliefs"])
                ans, priv = ST.F.experiment(it, body.get("query"), h["exp"], ST.salt(pid))
                ST.log({**base, "kind": "experiment", "query": body.get("query"), "answer": ans, **priv}, rec["set"])
                return self._send(200, {**ans, "experiments_used": len(h["exp"]) + 1,
                                        "experiments_left": P.get("K", 0) - len(h["exp"]) - 1})
            if u.path == "/sim":
                k = P.get("sim_k", 0)
                if not k:
                    raise ProbeError("no simulator calls in this probe")
                if len(h["sim"]) >= k:
                    raise ProbeError(f"simulator budget exhausted (k = {k})")
                ans, priv = ST.F.sim(it, body)
                req = {kk: vv for kk, vv in body.items() if kk != "item"}
                ST.log({**base, "kind": "sim", "request": req, "answer": ans, **priv}, rec["set"])
                return self._send(200, {**ans, "sim_used": len(h["sim"]) + 1, "sim_left": k - len(h["sim"]) - 1})
            if u.path == "/belief":
                stage = ST.F.belief_stage(it, h["exp"]) if multi else None
                if h["belief"] and not multi:
                    raise ProbeError("a belief report was already recorded for this item")
                if multi and any(bb.get("stage") == stage for bb in h["beliefs"]):
                    raise ProbeError("a belief report was already recorded at this point of the game")
                b = ST.F.parse_belief(it, body.get("belief"))
                ST.log({**base, "kind": "belief", "raw": body.get("belief"), "belief": b, "n_exp": len(h["exp"]),
                        **({"stage": stage} if multi else {})}, rec["set"])
                return self._send(200, {"accepted": True})
            if u.path == "/submit":
                if ST.F.needs_belief.get(P["probe"]) and not h["belief"]:
                    raise ProbeError("report your belief (POST /belief) before submitting")
                if multi and not any(bb.get("stage") == ST.F.belief_stage(it, h["exp"]) for bb in h["beliefs"]):
                    raise ProbeError("report your final belief (POST /belief) before submitting")
                if multi and hasattr(ST.F, "game_over") and not ST.F.game_over(it, h["exp"]):
                    raise ProbeError("the game is not over yet (sink all ships or use all shots)")
                a = ST.F.parse_action(it, body.get("action"))
                ST.log({**base, "kind": "submit", "raw": body.get("action"), "action": a}, rec["set"])
                return self._send(200, {"accepted": True, "item": iid})
            return self._send(404, {"error": "unknown path"})
        return self._guard(p)


def main():
    global ST
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", required=True)
    ap.add_argument("--port", type=int)
    ap.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args()
    port = a.port or registry.PORTS[a.family]
    assert 8810 <= port <= 8829, "V3 referees use ports 8810-8829 only"
    ST = State(a.family)
    srv = ThreadingHTTPServer((a.host, port), H)
    print(f"mti-v3 referee {a.family} on {a.host}:{port}; {len(ST.items)} items; {len(ST.players)} players", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
