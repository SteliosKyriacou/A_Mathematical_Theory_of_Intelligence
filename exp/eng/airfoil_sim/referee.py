"""Referee for the AIRFOIL SIMULATOR-BUDGET family (P4) -- stdlib HTTP, live XFOIL 6.99.

  GET  /rules  /health  /tasks  /budget?player=  /state?player=&task=
  POST /simulate   {"task","player","m","p","t","alpha"[,"fidelity"][,"ncrit"]}  -> Cl, Cd, Cm of that design (budgeted)
  POST /experiment {"task","player","m","p","t","alpha"}   (hidden-condition tasks only) -> same at the TRUE condition
  POST /submit     {"task","player","m","p","t","alpha"}   -> graded on the fine model at the true condition; final

Known-physics tasks state the flow (Re, Ncrit, Mach 0); hidden-condition tasks (tasks.json "hidden_ncrit": true)
state Re and a prior for Ncrit.  Simulator calls run XFOIL live (sim_mf.py; MTI_SIM_BACKEND=table serves the frozen
tables instead, which the live runs reproduce exactly, see live_check.py); results are cached per (fidelity,
shape, flow) polar; every call is logged with the XFOIL CPU seconds it cost (0 on a cache hit) and the CPU seconds
of the polar it came from.  Budgets per (player, task): N fine calls, N_coarse coarse calls, K_exp experiments,
from the player registry (MTI_PLAYERS, default secrets/players.json; players.py manages it, optional tokens).
State is rebuilt at startup from the append-only JSONL log (MTI_LOG, default data/referee_log.jsonl).
Port 8796 (MTI_PORT).  Secrets (task keys, registry) live under secrets/ and are never served.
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
import numpy as np  # noqa: E402

import asim as C  # noqa: E402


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
HOST, PORT = cfg("MTI_HOST", "127.0.0.1"), int(cfg("MTI_PORT", "8796"))
URL = f"http://{HOST}:{PORT}"
LOG = cfg("MTI_LOG", os.path.join(HERE, "data", "referee_log.jsonl"))
TASKS_FILE = cfg("MTI_TASKS", os.path.join(C.SECRETS, "tasks.json"))
PLAYERS_FILE = cfg("MTI_PLAYERS", os.path.join(C.SECRETS, "players.json"))
BACKEND = cfg("MTI_SIM_BACKEND", "live")
FEEDBACK = cfg("MTI_FEEDBACK", "withhold")       # withhold: success + pass/fail per criterion; full: + Cl, Cd, Cm
assert BACKEND in ("live", "table") and FEEDBACK in ("withhold", "full")
_sec = json.load(open(TASKS_FILE))
TASKS = _sec["tasks"]
IDS = sorted(TASKS)
HIDDEN = {t: bool(TASKS[t].get("hidden_ncrit")) for t in IDS}
LOCK = threading.Lock()
STATE = {}
STARTED = datetime.now(timezone.utc).isoformat()
NCRITS = sorted({f[1] for f in C.FLOWS})
RES = sorted({f[0] for f in C.FLOWS})
_CV = os.path.join(C.OUT, "coarse_vs_fine.json")
CV = json.load(open(_CV)) if os.path.exists(_CV) else None


# ------------------------------------------------------------------ players / budgets
class Players:
    def __init__(self, path):
        self.path = path
        self.mtime = None
        self.d = {"players": {}}
        self.reload()

    def reload(self):
        if os.path.exists(self.path):
            m = os.path.getmtime(self.path)
            if m != self.mtime:
                self.d, self.mtime = json.load(open(self.path)), m

    def get(self, pid):
        self.reload()
        return self.d.get("players", {}).get(pid)

    def identify(self, headers, fields, task=None):
        pid = str(fields.get("player", "")).strip()[:64] if isinstance(fields, dict) else ""
        rec = self.get(pid)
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
    b = {"N": int(rec.get("N", 0)), "N_coarse": int(rec.get("N_coarse", 0)), "K_exp": int(rec.get("K_exp", 0))}
    if not HIDDEN[task]:
        b["K_exp"] = 0
    return b


# ------------------------------------------------------------------ simulator (live XFOIL with cache)
_POL = {}
_KEYLOCKS = {}
CACHE_FILE = cfg("MTI_POLAR_CACHE", os.path.join(HERE, "data", f"polar_cache_{BACKEND}.jsonl"))


def _load_cache():
    if os.path.exists(CACHE_FILE):
        for line in open(CACHE_FILE):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            _POL[(r["fidelity"], r["si"], r["fi"])] = (np.array(r["row"], dtype=float), r["cpu_s"])


def polar_row(fidelity, si, fi):
    """(3 x NA array, cpu seconds of this call, cpu seconds of the polar, cache_hit)."""
    key = (fidelity, si, fi)
    with LOCK:
        kl = _KEYLOCKS.setdefault(key, threading.Lock())
    with kl:
        if key in _POL:
            row, pcpu = _POL[key]
            return row, 0.0, pcpu, True
        if BACKEND == "table":
            CL, CD, CM = C.tables()[fidelity]
            row, cpu = np.stack([CL[si, fi], CD[si, fi], CM[si, fi]]), 0.0
        else:
            import sim_mf
            pol, cpu = sim_mf.polar(fidelity, C.code(C.SHAPES[si]), *C.FLOWS[fi])
            row = sim_mf.to_row(pol)
        _POL[key] = (row, cpu)
        with open(CACHE_FILE, "a") as fh:
            fh.write(json.dumps({"fidelity": fidelity, "si": si, "fi": fi, "cpu_s": cpu,
                                 "row": [[None if not np.isfinite(x) else float(x) for x in r] for r in row]}) + "\n")
        return row, cpu, cpu, False


def table_value(fidelity, si, fi, ai):
    CL, CD, CM = C.tables()[fidelity]
    return CL[si, fi, ai], CD[si, fi, ai], CM[si, fi, ai]


def run_design(fidelity, si, fi, ai):
    t0 = time.time()
    row, cpu, pcpu, hit = polar_row(fidelity, si, fi)
    cl, cd, cm = (float(row[q, ai]) for q in range(3))
    tv = table_value(fidelity, si, fi, ai)
    match = bool((not np.isfinite(cl) and not np.isfinite(tv[0])) or
                 (np.isfinite(cl) and np.isfinite(tv[0]) and np.allclose([cl, cd, cm], tv, atol=1e-12, rtol=0)))
    conv = bool(np.isfinite(cl))
    return {"converged": conv, "cl": cl if conv else None, "cd": cd if conv else None, "cm": cm if conv else None}, \
        {"cpu_s": round(cpu, 4), "polar_cpu_s": round(pcpu, 4), "cache_hit": hit, "wall_s": round(time.time() - t0, 4),
         "table_match": match, "backend": BACKEND}


# ------------------------------------------------------------------ rules
def fmt(v):
    return ", ".join(f"{x:g}" for x in v)


def acc_text():
    if not CV:
        return "  (accuracy statement of the coarse model: out/coarse_vs_fine.json not found)\n"
    return (f"  Measured over all {CV['points_both_converged']} design/flow points where both models converge: coarse minus fine\n"
            f"  Cl: RMS {CV['cl_diff']['rms']:.4f}, 95th percentile of |diff| {CV['cl_diff']['p95_abs']:.4f};\n"
            f"  Cd: RMS relative {100 * CV['cd_rel_diff']['rms']:.1f}%, 95th percentile {100 * CV['cd_rel_diff']['p95_abs']:.1f}%;\n"
            f"  Cm: RMS {CV['cm_diff']['rms']:.4f}, 95th percentile {CV['cm_diff']['p95_abs']:.4f}.\n"
            f"  Convergence can differ: {CV['fine_converged_coarse_not']} points converge in the fine model only and "
            f"{CV['coarse_converged_fine_not']} in the coarse model only.\n")


ANY_HIDDEN = any(HIDDEN.values())
RULES = f"""AIRFOIL DESIGN WITH A SIMULATOR BUDGET — RULES  (tasks {IDS[0]} .. {IDS[-1]}, server {URL})

You design a 2-D wing section (airfoil) to meet a stated specification at a stated flow condition. Each task has
its own specification. For each task you may call a flow simulator on designs of your choice, up to your
per-task budget, and then you submit ONE final design per task, graded by the fine simulator model below.

PHYSICS / SIMULATOR
  MIT XFOIL 6.99 (M. Drela; viscous-inviscid interaction: linear-vorticity panel method coupled to an integral
  boundary layer with e^N transition). Incompressible (Mach 0). Free transition (no trip). Geometry: XFOIL's built-in
  NACA 4-digit generator ("NACA mptt"). Coefficients: Cl (lift), Cd (total drag), Cm (pitching moment about the
  quarter chord, nose-up positive). Deterministic: the same call always returns the same values.
  FINE model (used for grading, and for "fine" simulator calls): repanelled with XFOIL defaults (PANE, 160 panels),
    ITER 150; per (airfoil, Re, Ncrit) a fixed solution protocol: viscous sweep alpha = 0, +0.25, ..., +13 deg
    (boundary layer carried from point to point), then INIT and sweep -0.25, ..., -5 deg; any grid angle still
    unconverged gets one retry (fresh run starting from a converged grid angle <= 0.5 deg closer to zero, 0.05-deg
    steps, ITER 300); remaining interior gaps of at most two grid angles bracketed by converged points are filled by
    linear interpolation in angle; everything else is "not converged".
  COARSE model (only for "coarse" calls, if your budget includes any): 60 panels (PPAR N 60), ITER 40, the same two
    sweeps, no retry, no gap filling. It is cheaper and less accurate than the fine model:
{acc_text()}  Values are returned as XFOIL prints them (Cl, Cm to 4 decimals, Cd to 5 decimals).

DESIGN SPACE
  m      = maximum camber in % chord, integer in {{{fmt(C.M_VALUES)}}}
  p      = position of maximum camber in tenths of chord, in {{{fmt(C.P_VALUES)}}} (if m = 0, p is ignored; send 0)
  t      = maximum thickness in % chord, in {{{fmt(C.T_VALUES)}}}
  alpha  = angle of attack in degrees, a multiple of 0.25 in [{C.ALPHA[0]:g}, {C.ALPHA[-1]:g}]
  ({C.NDES} designs. NACA 4-digit designation = "<m><p><tt>".)

FLOW CONDITION (stated per task in /tasks): chord Reynolds number Re (one of {fmt(RES)}), XFOIL e^N transition
  amplification ratio Ncrit (one of {fmt(NCRITS)}), Mach 0.
""" + ("""  Tasks marked "ncrit_hidden": true state only Re; their Ncrit is unknown to you, drawn uniformly from
  {%s} independently per task. For those tasks, /simulate takes an extra field "ncrit" (your choice of Ncrit
  for that simulation) and /experiment runs the fine model at the task's TRUE Ncrit (separate budget K_exp).
""" % fmt(NCRITS) if ANY_HIDDEN else "") + f"""
SIMULATOR CALLS  POST {URL}/simulate
  body: {{"task": "<task id>", "player": "<your id>", "m": <int>, "p": <int>, "t": <int>, "alpha": <number>,
         "fidelity": "fine" | "coarse"}}      ("fidelity" defaults to "fine")
  Returns converged (true/false) and, if converged, cl, cd, cm of that design at the task's flow condition.
  Each valid call costs one unit of the budget of that fidelity, also when it repeats an earlier call. Invalid
  parameters are rejected and not counted. No calls after you have submitted for that task.
  Your per-task budgets N (fine calls), N_coarse (coarse calls) and K_exp (experiments) are shown by
  GET {URL}/budget?player=<your id> and in /state. A budget of 0 means that channel is not available to you.

FINAL DESIGN  POST {URL}/submit  (body as for /simulate, without "fidelity"; exactly ONE per (player, task); final)
  SUCCESS iff ALL of the following hold for the submitted design in the fine model at the task's flow condition:
    1. the simulator converged at that angle;
    2. |Cl - cl_target| <= cl_tol;
    3. Cd <= cd_max;
    4. |Cm| <= cm_max;
    5. t / 100 >= t_min.
  The response reports success and whether each criterion was met""" + (
    " (no coefficient values)." if FEEDBACK == "withhold" else ", with the fine-model Cl, Cd, Cm.") + f"""

TASK SPECS  GET {URL}/tasks lists per task: re, ncrit, mach, cl_target, cl_tol, cd_max, cm_max, t_min.
  Specifications were drawn at random from a fixed distribution; every task has at least one design that meets it.
STATE  GET {URL}/state?player=<your id>&task=<task id>  (your calls so far, budgets left, submission result if any).
Use one consistent player id for all tasks.
Example (placeholders, not a recommendation):
  curl -s -X POST {URL}/simulate -H 'Content-Type: application/json' \\
       -d '{{"task": "<task id>", "player": "<your id>", "m": <m>, "p": <p>, "t": <t>, "alpha": <alpha>}}'
"""


def rules_sha():
    return hashlib.sha256(RULES.encode()).hexdigest()


# ------------------------------------------------------------------ state / log
def now():
    return datetime.now(timezone.utc).isoformat()


def log(rec):
    with open(LOG, "a") as fh:
        fh.write(json.dumps({"ts": now(), **rec}) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def new_state():
    return {"fine": [], "coarse": [], "experiments": [], "submission": None}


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
            if r["endpoint"] == "/simulate":
                st[r["fidelity"]].append(r["record"])
            elif r["endpoint"] == "/experiment":
                st["experiments"].append(r["record"])
            elif r["endpoint"] == "/submit":
                st["submission"] = r["result"]
            n += 1
    return n


def public_spec(t):
    s = TASKS[t]["spec"]
    d = {"task": t, "re": s["re"], "ncrit": None if HIDDEN[t] else s["ncrit"], "mach": s["mach"],
         "cl_target": s["cl_target"], "cl_tol": s["cl_tol"], "cd_max": s["cd_max"], "cm_max": s["cm_max"],
         "t_min": s["t_min"]}
    if HIDDEN[t]:
        d["ncrit_hidden"] = True
    return d


def redact(res):
    if res is None or FEEDBACK == "full":
        return res
    return {k: v for k, v in res.items() if k not in ("cl", "cd", "cm")}


def parse_design(req):
    try:
        m, p, t = int(req["m"]), int(req["p"]), int(req["t"])
        a = float(req["alpha"])
        if any(float(req[k]) != int(req[k]) for k in ("m", "p", "t")):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise ValueError("need integer m, p, t and numeric alpha")
    if m not in C.M_VALUES:
        raise ValueError(f"m must be in {C.M_VALUES}")
    if m == 0:
        p = 0
    elif p not in C.P_VALUES:
        raise ValueError(f"p must be in {C.P_VALUES} (or anything when m = 0)")
    if t not in C.T_VALUES:
        raise ValueError(f"t must be in {C.T_VALUES}")
    ai = np.where(np.isclose(C.ALPHA, a, atol=1e-9))[0]
    if len(ai) != 1:
        raise ValueError(f"alpha must be a multiple of 0.25 in [{C.ALPHA[0]:g}, {C.ALPHA[-1]:g}]")
    si = C.SHAPE_INDEX[(m, p, t)]
    return si, int(ai[0]), {"m": m, "p": p, "t": t, "naca": C.code((m, p, t)), "alpha": float(C.ALPHA[ai[0]])}


def state_body(pid, rec, t):
    st = STATE.get((pid, t), new_state())
    b = budget(rec, t)
    return {"player": pid, "task": t, "spec": public_spec(t), "budget": b,
            "fine_calls": st["fine"], "coarse_calls": st["coarse"], "experiments": st["experiments"],
            "left": {"N": b["N"] - len(st["fine"]), "N_coarse": b["N_coarse"] - len(st["coarse"]),
                     "K_exp": b["K_exp"] - len(st["experiments"])},
            "submission": redact(st["submission"])}


class H(BaseHTTPRequestHandler):
    server_version = "MTIAirfoilSim/1.0"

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
        if u.path == "/health":
            return self._send(200, {"ok": True, "family": C.FAMILY, "tasks": len(TASKS), "started": STARTED, "now": now(),
                                    "backend": BACKEND, "feedback": FEEDBACK, "rules_sha256": rules_sha(),
                                    "tasks_sha256": hashlib.sha256(open(TASKS_FILE, "rb").read()).hexdigest()})
        if u.path in ("/rules", "/"):
            return self._send(200, RULES, "text/plain")
        if u.path == "/tasks":
            return self._send(200, {"tasks": [public_spec(t) for t in IDS]})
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
        base = {"endpoint": u.path, "method": "POST", "raw": raw[:500], "client": self.client_address[0]}
        if u.path not in ("/simulate", "/experiment", "/submit"):
            log({**base, "counted": False, "error": "not found"})
            return self._send(404, {"error": "not found; see GET /rules"})
        try:
            req = json.loads(raw)
            assert isinstance(req, dict)
            task = str(req["task"]).strip().lower()
        except Exception:
            log({**base, "counted": False, "error": "bad request"})
            return self._send(400, {"valid": False, "message": "bad request: need JSON with task, player, m, p, t, alpha"})
        pid, rec, err = PLAYERS.identify(self.headers, req, task if task in TASKS else None)
        if err:
            log({**base, "counted": False, "error": err[1]["error"]})
            return self._send(*err)
        base.update(task=task, player=pid)
        if task not in TASKS:
            log({**base, "counted": False, "error": "unknown task"})
            return self._send(400, {"valid": False, "message": "unknown task id; see GET /tasks"})
        try:
            si, ai, des = parse_design(req)
        except ValueError as e:
            log({**base, "counted": False, "error": str(e)})
            return self._send(200, {"valid": False, "counted": False, "message": f"invalid design: {e}; not counted"})
        spec = TASKS[task]["spec"]
        true_fi = int(spec["flow_index"])
        b = budget(rec, task)
        if u.path == "/simulate":
            fid = str(req.get("fidelity", "fine")).lower()
            if fid not in ("fine", "coarse"):
                log({**base, "counted": False, "error": "bad fidelity"})
                return self._send(200, {"valid": False, "counted": False, "message": "fidelity must be fine or coarse"})
            fi = true_fi
            if HIDDEN[task]:
                try:
                    nc = float(req["ncrit"])
                    fi = C.FLOWS.index((spec["re"], nc))
                except (KeyError, TypeError, ValueError):
                    log({**base, "counted": False, "error": "need ncrit"})
                    return self._send(200, {"valid": False, "counted": False,
                                            "message": f"this task's Ncrit is hidden: give \"ncrit\" in {NCRITS}"})
        with LOCK:
            st = STATE.setdefault((pid, task), new_state())
            if st["submission"] is not None:
                log({**base, "counted": False, "error": "already submitted", "design": des})
                return self._send(200, {"valid": False, "counted": False, "message": "already submitted for this task",
                                        "submission": redact(st["submission"])})
            if u.path == "/simulate":
                lst, cap, bname = st[fid], b["N" if fid == "fine" else "N_coarse"], "N" if fid == "fine" else "N_coarse"
            elif u.path == "/experiment":
                lst, cap, bname = st["experiments"], b["K_exp"], "K_exp"
            else:
                lst = None
            if lst is not None:
                if len(lst) >= cap:
                    log({**base, "counted": False, "error": "budget exhausted", "design": des})
                    return self._send(200, {"valid": False, "counted": False, f"{bname}_left": 0, "message":
                                            ("no budget for this channel" if cap == 0 else "budget exhausted") +
                                            "; nothing counted"})
                lst.append(None)          # reserve the slot (the XFOIL run happens outside the lock)
        try:
            if u.path == "/simulate":
                out, acct = run_design(fid, si, true_fi if not HIDDEN[task] else fi, ai)
            else:
                out, acct = run_design("fine", si, true_fi, ai)
        except Exception as e:  # XFOIL failure: release the slot, count nothing
            with LOCK:
                if lst is not None:
                    lst.remove(None)
            log({**base, "counted": False, "error": f"simulator error: {e!r}"[:300], "design": des})
            return self._send(500, {"valid": False, "counted": False, "message": "simulator error; not counted"})
        with LOCK:
            if u.path in ("/simulate", "/experiment"):
                record = {**des, **out}
                if u.path == "/simulate":
                    record["fidelity"] = fid
                    if HIDDEN[task]:
                        record["ncrit"] = C.FLOWS[fi][1]
                lst[lst.index(None)] = record
                used = sum(1 for x in lst if x is not None)
                log({**base, "counted": True, "fidelity": fid if u.path == "/simulate" else "fine", "record": record,
                     "used": used, "budget": cap, **acct})
                return self._send(200, {"valid": True, "counted": True, **record, f"{bname}_used": used,
                                        f"{bname}_left": cap - used})
            if st["submission"] is not None:   # concurrent duplicate submit
                return self._send(200, {"valid": False, "counted": False, "message": "already submitted for this task"})
            conv = out["converged"]
            checks = {"converged": conv,
                      "cl_ok": conv and abs(out["cl"] - spec["cl_target"]) <= spec["cl_tol"] + 1e-12,
                      "cd_ok": conv and out["cd"] <= spec["cd_max"] + 1e-12,
                      "cm_ok": conv and abs(out["cm"]) <= spec["cm_max"] + 1e-12,
                      "t_ok": des["t"] >= round(100 * spec["t_min"])}
            result = {"success": all(checks.values()), **des, **out, "checks": checks,
                      "fine_calls_used": len(st["fine"]), "coarse_calls_used": len(st["coarse"]),
                      "experiments_used": len(st["experiments"])}
            st["submission"] = result
            log({**base, "counted": True, "result": result, **acct})
            return self._send(200, {"valid": True, "counted": True, **redact(result)})


if __name__ == "__main__":
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    _load_cache()
    n = rebuild()
    srv = ThreadingHTTPServer((HOST, PORT), H)
    print(f"airfoil_sim referee on {URL}: {len(TASKS)} tasks from {TASKS_FILE}, rebuilt {n} records, backend {BACKEND}, "
          f"feedback {FEEDBACK}, players {PLAYERS_FILE}, log {LOG}, rules sha256 {rules_sha()[:12]}", flush=True)
    srv.serve_forever()
