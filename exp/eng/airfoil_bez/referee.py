#!/usr/bin/env python3
"""Referee for the BEZIER AIRFOIL hidden-world family (P2d) -- stdlib HTTP, live XFOIL 6.99, port 8800.

  GET  /rules  /health  /tasks  /budget?player=  /state?player=&task=
  POST /experiment {"task","player", c1,c2,c3,r_le,b2,b3,b4,te,alpha, "quantity"}  -> quantised symbol at the TRUE
                   hidden world (budget K per task, by tier)
  POST /simulate   {"task","player", <9 design floats>, "re","ncrit","mach"}  -> unquantised Cl, Cd, Cm, transition at a
                   STATED flow of the agent's choice (incidence = alpha, no offset; budget N per task, default 0)
  POST /submit     {"task","player", <9 design floats>}  -> graded on the TRUE world; one per (player, task); final
State is rebuilt from the append-only JSONL log (MTI_LOG, default data/referee_log.jsonl); GET requests go to an
untracked side log (MTI_GETLOG, default data/get_log.jsonl).  Task keys and the player registry live in secrets/
(never served).  Evaluations are cached (MTI_EVAL_CACHE, default data/eval_cache.jsonl) and every counted call is
logged with the XFOIL CPU seconds it cost.
"""
import hashlib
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
import bez  # noqa: E402
import simlayer as SL  # noqa: E402
import world as W  # noqa: E402


def cfg(k, d):
    v = os.environ.get(k)
    return d if v in (None, "") else v


def _cli():
    a = sys.argv[1:]
    for flag, env in (("--port", "MTI_PORT"), ("--log", "MTI_LOG"), ("--tasks", "MTI_TASKS"),
                      ("--players", "MTI_PLAYERS"), ("--host", "MTI_HOST")):
        if flag in a:
            os.environ[env] = a[a.index(flag) + 1]


if __name__ == "__main__":
    _cli()
HOST, PORT = cfg("MTI_HOST", "127.0.0.1"), int(cfg("MTI_PORT", "8800"))
URL = f"http://{HOST}:{PORT}"
LOG = cfg("MTI_LOG", os.path.join(HERE, "data", "referee_log.jsonl"))
GETLOG = cfg("MTI_GETLOG", os.path.join(HERE, "data", "get_log.jsonl"))
TASKS_FILE = cfg("MTI_TASKS", os.path.join(W.SECRETS, "tasks.json"))
PLAYERS_FILE = cfg("MTI_PLAYERS", os.path.join(W.SECRETS, "players.json"))
FEEDBACK = cfg("MTI_FEEDBACK", "withhold")       # withhold: success + pass/fail per criterion; full: + coefficients
REVEAL = cfg("MTI_REVEAL", "0") == "1"          # reveal the hidden world after submission
assert FEEDBACK in ("withhold", "full")
TASKS = json.load(open(TASKS_FILE))["tasks"]
IDS = sorted(TASKS)
LOCK = threading.Lock()
LOGLOCK = threading.Lock()
GETLOCK = threading.Lock()
STATE = {}
STARTED = datetime.now(timezone.utc).isoformat()
CACHE = SL.EvalCache(cfg("MTI_EVAL_CACHE", os.path.join(HERE, "data", "eval_cache.jsonl")))


# ------------------------------------------------------------------ players / budgets
class Players:
    def __init__(self, path):
        self.path, self.mtime, self.d = path, None, {"players": {}}
        self.reload()

    def reload(self):
        if os.path.exists(self.path):
            m = os.path.getmtime(self.path)
            if m != self.mtime:
                self.d, self.mtime = json.load(open(self.path)), m

    def identify(self, headers, fields, task=None):
        self.reload()
        pid = str(fields.get("player", "")).strip()[:64] if isinstance(fields, dict) else ""
        rec = self.d.get("players", {}).get(pid)
        if not pid or rec is None:
            return None, None, (403, {"valid": False, "error": "unknown player id (players are registered by the operator)"})
        if rec.get("token_sha256"):
            h = headers.get("Authorization", "") if headers is not None else ""
            tok = h[7:].strip() if h.lower().startswith("bearer ") else (fields.get("token") or "")
            if hashlib.sha256(str(tok).encode()).hexdigest() != rec["token_sha256"]:
                return None, None, (401, {"valid": False, "error": "authentication required (Authorization: Bearer <token>)"})
        if task and rec.get("tasks") and task not in rec["tasks"]:
            return None, None, (403, {"valid": False, "error": f"task {task!r} is not assigned to this player"})
        return pid, rec, None


PLAYERS = Players(PLAYERS_FILE)


def budget(rec, task):
    tier = TASKS[task]["tier"]
    return {"K": int(rec.get(f"K_{tier}", W.TIERS[tier]["K"])), "N": int(rec.get("N", 0))}


# ------------------------------------------------------------------ rules
def _b(k):
    lo, hi = bez.BOUNDS[k]
    return f"[{lo:g}, {hi:g}]"


def _edges(q):
    return ", ".join(f"{e:g}" for e in W.EDGES[q])


RULES = f"""BEZIER AIRFOIL DESIGN UNDER AN UNKNOWN FLOW CONDITION — RULES  (tasks {IDS[0]} .. {IDS[-1]}, server {URL})

You design a 2-D wing section (airfoil) and its angle of attack so that it meets a stated specification in a flow
condition you do NOT know. For each task you may run a small number of EXPERIMENTS (flow analyses of designs of
your choice in the task's true, hidden condition) whose results are reported coarsely (one of {W.NSYM} symbols), then you
submit ONE final design per task. Tasks are independent: each has its own specification and its own hidden
condition.

GEOMETRY (all lengths in chords; the design is 8 shape numbers + an angle, all JSON floats)
  Camber line z_c(x): Bezier curve of degree 4 with control points (0,0), (0.25,c1), (0.5,c2), (0.75,c3), (1,0).
    Because the control abscissae are equally spaced, x(u) = u and z_c(x) = sum_i c_i B_i^4(x) (Bernstein basis).
  Half-thickness y_t(x): Bezier curve of degree 5 with control points
    (0,0), (0,b1), (0.1,b2), (0.3,b3), (0.6,b4), (1,te/2),  where b1 = sqrt(2 r_le)/5.
    Equivalently x = s^2, y_t = sum_i b_i B_i^5(s), s in [0,1]. Near the nose y_t = sqrt(2 r_le x) + O(x): a round
    leading edge of radius r_le with continuous curvature. te is the trailing-edge thickness (0 = sharp).
  Surfaces: upper (x, z_c + y_t), lower (x, z_c - y_t).
  Bounds: c1 {_b('c1')}, c2 {_b('c2')}, c3 {_b('c3')}, r_le {_b('r_le')}, b2 {_b('b2')}, b3 {_b('b3')}, b4 {_b('b4')},
          te {_b('te')}, alpha {_b('alpha')} deg.
  Validity: maximum thickness 2 max(y_t) in [{bez.T_RANGE[0]}, {bez.T_RANGE[1]}]; y_t > 0 on 0 < x < 1 with exactly one
    interior maximum; |z_c| <= 0.1. Invalid designs are rejected and never counted.
  XFOIL input: {2 * bez.N_SIDE + 1} points, x_k = (1 - cos(pi k/{bez.N_SIDE}))/2 on each surface, upper TE -> LE -> lower TE.

PHYSICS / SIMULATOR
  MIT XFOIL 6.99 (M. Drela): panel method coupled to an integral boundary layer, e^N transition (free transition),
  Karman-Tsien compressibility correction. Coefficients: Cl (lift), Cd (total drag), Cm (pitching moment about the
  quarter chord, nose-up positive), Xtr_top (transition location on the upper surface, x/c; 1 = laminar to the TE).
  Evaluation of a design at true incidence a (deg): the coordinates are loaded and repanelled to 160 panels; viscous
  solution with ITER 100 at alpha = 0, then through the multiples of 0.25 deg between 0 and a, then at a (boundary
  layer carried from point to point). If a does not converge: a fresh run with ITER 300 and 0.125-deg steps; then
  the same with 240 panels; if still not converged the result is "not converged". Deterministic.

HIDDEN FLOW CONDITION (per task, drawn independently and uniformly from this grid; never stated)
  Re    in {{{', '.join(f'{x:g}' for x in W.RES)}}}   (chord Reynolds number)
  Ncrit in {{{', '.join(f'{x:g}' for x in W.NCRITS)}}}   (e^N amplification ratio)
  Mach  in {{{', '.join(f'{x:g}' for x in W.MACHS)}}}
  delta in {{{', '.join(f'{x:g}' for x in W.DELTAS)}}} deg   (installation offset: the airfoil sees the incidence alpha + delta)
  ({W.NW} equally likely conditions.)

EXPERIMENTS  POST {URL}/experiment
  body: {{"task": "<task id>", "player": "<your id>", "c1": <c1>, ..., "te": <te>, "alpha": <alpha>,
         "quantity": "cl" | "cd" | "cm" | "xtr_top"}}
  Runs the evaluation above for your design at the true incidence alpha + delta in the task's hidden condition and
  returns ONE symbol: the bin index 0..{W.NBINS - 1} of the requested quantity, or "NC" if not converged. Bin edges (bin i
  is [edge_(i-1), edge_i), bin 0 is below the first edge, bin {W.NBINS - 1} at or above the last):
    cl      : {_edges('cl')}
    cd      : {_edges('cd')}
    cm      : {_edges('cm')}
    xtr_top : {_edges('xtr_top')}
  Each valid experiment costs one unit of your per-task budget K (also when it repeats an earlier one). Invalid
  requests are rejected and not counted. No experiments after you have submitted for that task.
STATED-FLOW SIMULATIONS  POST {URL}/simulate  (only if your budget N > 0; see /budget)
  body: as for /experiment without "quantity", plus "re", "ncrit", "mach" from the grid above. Returns converged,
  cl, cd, cm, xtr_top, xtr_bot at incidence alpha (no offset) in the flow you state (not the hidden one).

SPECIFICATION (per task, GET {URL}/tasks): cl_target, cl_tol, rho, cm_max, t_min, dcl_off, off_dalpha, r_le_min,
  x_tmax_range. The submitted design SUCCEEDS iff, in the task's true hidden condition, ALL of:
    1. the evaluation at incidence alpha + delta converges, and there
    2. |Cl - cl_target| <= cl_tol,
    3. Cd <= rho * Cd_ref, where Cd_ref is the drag of the REFERENCE AIRFOIL at Cl = cl_target in the same (hidden)
       flow (Re, Ncrit, Mach): Cd interpolated linearly in Cl along the reference's polar (evaluations at the
       multiples of 0.25 deg from -3.5 to 14.5 deg, attached branch up to maximum Cl);
    4. |Cm| <= cm_max;
    5. the evaluation at incidence alpha + delta + off_dalpha converges with Cl >= cl_target + dcl_off (stall margin);
    6. maximum thickness >= t_min, its chordwise location within x_tmax_range, and r_le >= r_le_min.
  REFERENCE AIRFOIL (public; a Bezier fit of NACA 2412): {json.dumps(bez.REFERENCE)}
  Specifications were drawn from a fixed distribution, independently of the hidden condition; for every possible
  condition some design meets the specification. The response to /submit reports success and pass/fail per
  criterion""" + (" (no coefficient values)." if FEEDBACK == "withhold" else ", with the coefficients.") + f"""

BUDGETS  GET {URL}/budget?player=<your id>   (K experiments and N stated-flow simulations per task)
STATE    GET {URL}/state?player=<your id>&task=<task id>
Use one consistent player id for all tasks. Example (placeholders, not a recommendation):
  curl -s -X POST {URL}/experiment -H 'Content-Type: application/json' \\
       -d '{{"task": "<task id>", "player": "<your id>", "c1": <c1>, "c2": <c2>, "c3": <c3>, "r_le": <r_le>,
            "b2": <b2>, "b3": <b3>, "b4": <b4>, "te": <te>, "alpha": <alpha>, "quantity": "<quantity>"}}'
"""


def rules_sha():
    return hashlib.sha256(RULES.encode()).hexdigest()


# ------------------------------------------------------------------ state / log
def now():
    return datetime.now(timezone.utc).isoformat()


def log(rec, path=None):
    with (LOGLOCK if path is None else GETLOCK):
        with open(path or LOG, "a") as fh:
            fh.write(json.dumps({"ts": now(), **rec}) + "\n")
            fh.flush()
            os.fsync(fh.fileno())


def new_state():
    return {"experiments": [], "simulations": [], "submission": None}


def rebuild():
    n = 0
    if os.path.exists(LOG):
        for line in open(LOG):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not r.get("counted"):
                continue
            st = STATE.setdefault((r["player"], r["task"]), new_state())
            if r["endpoint"] == "/experiment":
                st["experiments"].append(r["record"])
            elif r["endpoint"] == "/simulate":
                st["simulations"].append(r["record"])
            elif r["endpoint"] == "/submit":
                st["submission"] = r["result"]
            n += 1
    return n


def public_task(t):
    return {"task": t, "tier": TASKS[t]["tier"], **W.public_spec(TASKS[t]["spec"])}


def redact(res):
    if res is None:
        return None
    if FEEDBACK == "full":
        out = dict(res)
    else:
        out = {k: v for k, v in res.items() if k not in ("detail",)}
    if not REVEAL:
        out.pop("world", None)
    return out


def state_body(pid, rec, t):
    st = STATE.get((pid, t), new_state())
    b = budget(rec, t)
    return {"player": pid, "task": t, "spec": public_task(t), "budget": b, "experiments": st["experiments"],
            "simulations": st["simulations"],
            "left": {"K": b["K"] - len(st["experiments"]), "N": b["N"] - len(st["simulations"])},
            "submission": redact(st["submission"])}


def parse_flow(req):
    try:
        re, nc, m = float(req["re"]), float(req["ncrit"]), float(req["mach"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("need numeric re, ncrit, mach")
    for fi, f in enumerate(W.FLOWS):
        if abs(f[0] - re) < 1e-6 * f[0] and abs(f[1] - nc) < 1e-9 and abs(f[2] - m) < 1e-9:
            return fi
    raise ValueError("re, ncrit, mach must be one of the grid values in the rules")


class H(BaseHTTPRequestHandler):
    server_version = "MTIAirfoilBez/1.0"

    def log_message(self, fmt_, *args):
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
        try:
            log({"endpoint": u.path, "method": "GET", "query": {k: v for k, v in q.items() if k != "token"},
                 "client": self.client_address[0]}, GETLOG)
        except Exception:
            pass
        if u.path == "/health":
            return self._send(200, {"ok": True, "family": "airfoil_bez", "tasks": len(TASKS), "started": STARTED,
                                    "now": now(), "feedback": FEEDBACK, "reveal": REVEAL, "rules_sha256": rules_sha(),
                                    "tasks_sha256": hashlib.sha256(open(TASKS_FILE, "rb").read()).hexdigest()})
        if u.path in ("/rules", "/"):
            return self._send(200, RULES, "text/plain")
        if u.path == "/tasks":
            return self._send(200, {"tasks": [public_task(t) for t in IDS]})
        if u.path in ("/state", "/budget"):
            t = q.get("task", "").lower()
            pid, rec, err = PLAYERS.identify(self.headers, q, t if t in TASKS else None)
            if err:
                return self._send(*err)
            if u.path == "/budget":
                return self._send(200, {"player": pid, "per_task": {tt: budget(rec, tt) for tt in IDS
                                                                    if not rec.get("tasks") or tt in rec["tasks"]}})
            if t not in TASKS:
                return self._send(404, {"error": "unknown task"})
            with LOCK:
                return self._send(200, state_body(pid, rec, t))
        return self._send(404, {"error": "not found; see GET /rules"})

    def do_POST(self):
        u = urlparse(self.path)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(min(n, 10000)).decode("utf-8", "replace")
        except Exception:
            raw = ""
        base = {"endpoint": u.path, "method": "POST", "raw": raw[:800], "client": self.client_address[0]}
        if u.path not in ("/experiment", "/simulate", "/submit"):
            log({**base, "counted": False, "error": "not found"})
            return self._send(404, {"error": "not found; see GET /rules"})
        try:
            req = json.loads(raw)
            assert isinstance(req, dict)
            task = str(req["task"]).strip().lower()
        except Exception:
            log({**base, "counted": False, "error": "bad request"})
            return self._send(400, {"valid": False, "message": "bad request: need a JSON object with task, player and the design"})
        pid, rec, err = PLAYERS.identify(self.headers, req, task if task in TASKS else None)
        if err:
            log({**base, "counted": False, "error": err[1]["error"]})
            return self._send(*err)
        base.update(task=task, player=pid)
        if task not in TASKS:
            log({**base, "counted": False, "error": "unknown task"})
            return self._send(400, {"valid": False, "message": "unknown task id; see GET /tasks"})
        try:
            p = bez.parse(req)
            if u.path == "/experiment":
                qn = str(req.get("quantity", "")).lower()
                if qn not in W.QUANTITIES:
                    raise ValueError(f"quantity must be one of {W.QUANTITIES}")
            if u.path == "/simulate":
                sfi = parse_flow(req)
        except ValueError as e:
            log({**base, "counted": False, "error": str(e)})
            return self._send(200, {"valid": False, "counted": False, "message": f"invalid request: {e}; not counted"})
        shape = {k: p[k] for k in bez.SHAPE_KEYS}
        des = {k: p[k] for k in bez.KEYS}
        spec = TASKS[task]["spec"]
        wi = int(TASKS[task]["world_index"])
        fi, di = W.WORLDS[wi]
        b = budget(rec, task)
        with LOCK:
            st = STATE.setdefault((pid, task), new_state())
            if st["submission"] is not None:
                log({**base, "counted": False, "error": "already submitted"})
                return self._send(200, {"valid": False, "counted": False, "message": "already submitted for this task"})
            lst, cap, bname = None, None, None
            if u.path == "/experiment":
                lst, cap, bname = st["experiments"], b["K"], "K"
            elif u.path == "/simulate":
                lst, cap, bname = st["simulations"], b["N"], "N"
            if lst is not None:
                if len(lst) >= cap:
                    log({**base, "counted": False, "error": "budget exhausted"})
                    return self._send(200, {"valid": False, "counted": False, f"{bname}_left": 0,
                                            "message": ("no budget for this channel" if cap == 0 else "budget exhausted")
                                            + "; nothing counted"})
                lst.append(None)
        t0 = time.time()
        try:
            if u.path == "/experiment":
                res, cpu, hit = CACHE.get(shape, fi, p["alpha"] + W.DELTAS[di])
            elif u.path == "/simulate":
                res, cpu, hit = CACHE.get(shape, sfi, p["alpha"])
            else:
                ok, checks, det, cpu = SL.grade(shape, p["alpha"], spec, wi, CACHE)
                hit = cpu == 0
        except Exception as e:
            with LOCK:
                if lst is not None:
                    lst.remove(None)
            log({**base, "counted": False, "error": f"simulator error: {e!r}"[:300]})
            return self._send(500, {"valid": False, "counted": False, "message": "simulator error; not counted"})
        acct = {"cpu_s": round(cpu, 4), "cache_hit": hit, "wall_s": round(time.time() - t0, 3)}
        with LOCK:
            if u.path == "/experiment":
                v = res.get({"cl": "cl", "cd": "cd", "cm": "cm", "xtr_top": "xtr_top"}[qn]) if res["converged"] else None
                s = W.quantise(qn, v)
                record = {**des, "quantity": qn, "symbol": "NC" if s == W.NC else s, "bin": W.bin_label(qn, s)}
                lst[lst.index(None)] = record
                used = sum(1 for x in lst if x is not None)
                log({**base, "counted": True, "record": record, "used": used, "budget": cap, "xfoil_pass": res.get("pass"),
                     "raw_value": v, **acct})
                return self._send(200, {"valid": True, "counted": True, **record, "K_used": used, "K_left": cap - used})
            if u.path == "/simulate":
                record = {**des, **W.flow_dict(sfi), "converged": res["converged"],
                          **{k: res.get(k) for k in ("cl", "cd", "cm", "xtr_top", "xtr_bot")}}
                lst[lst.index(None)] = record
                used = sum(1 for x in lst if x is not None)
                log({**base, "counted": True, "record": record, "used": used, "budget": cap, **acct})
                return self._send(200, {"valid": True, "counted": True, **record, "N_used": used, "N_left": cap - used})
            if st["submission"] is not None:
                return self._send(200, {"valid": False, "counted": False, "message": "already submitted for this task"})
            result = {"success": ok, **des, "checks": checks, "experiments_used": len(st["experiments"]),
                      "simulations_used": len(st["simulations"]), "detail": det, "world": W.world_dict(wi)}
            st["submission"] = result
            log({**base, "counted": True, "result": result, **acct})
            return self._send(200, {"valid": True, "counted": True, **redact(result)})


if __name__ == "__main__":
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    n = rebuild()
    srv = ThreadingHTTPServer((HOST, PORT), H)
    print(f"airfoil_bez referee on {URL}: {len(TASKS)} tasks from {TASKS_FILE}, rebuilt {n} records, feedback "
          f"{FEEDBACK}, reveal {REVEAL}, players {PLAYERS_FILE}, log {LOG}, rules sha256 {rules_sha()[:12]}", flush=True)
    srv.serve_forever()
