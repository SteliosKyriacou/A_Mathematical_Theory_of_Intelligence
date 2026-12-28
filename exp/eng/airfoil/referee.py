"""Referee for the AIRFOIL hidden-world design family (af01..af20) — stdlib HTTP + numpy table lookup.

  GET  /rules  /health  /tasks  /state?player=&task=
  POST /query  {"task","player","m","p","t","alpha_cmd"}  -> quantized (Cl, Cd, Cm) at the TRUE hidden condition
  POST /submit {"task","player","m","p","t","alpha_cmd"}  -> success + graded metrics; reveals theta

All aerodynamic values come from a frozen XFOIL 6.99 table (data/xfoil_table.npz, built by build_table.py;
isolated non-converged points filled by world.fill_isolated). Secrets: secrets/tasks.json (chmod 600).
State is rebuilt at startup from the append-only log data/referee_log.jsonl. Port 8784 (env AIRFOIL_PORT).
"""
import json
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
import numpy as np  # noqa: E402

from common import (OBS_FIELDS, ACMD, CD_HI, CD_Q, CL_HI, CL_LO, CL_Q, CM_HI, CM_LO, CM_Q, DELTAS, FLOWS, M_VALUES, N_OUT,  # noqa: E402
                    NCRITS, P_VALUES, RES, SHAPE_INDEX, T_VALUES, quantize)
import world as W  # noqa: E402

HOST, PORT = RA.cfg("MTI_HOST", "127.0.0.1"), int(RA.cfg("MTI_PORT", "8784", "AIRFOIL_PORT"))
URL = f"http://{HOST}:{PORT}"
LOG = RA.cfg("MTI_LOG", os.path.join(HERE, "data", "referee_log.jsonl"))
TASKS_FILE = RA.cfg("MTI_TASKS", os.path.join(HERE, "secrets", "tasks.json"))
_sec = json.load(open(TASKS_FILE))
AUTH = RA.Auth("airfoil")
# Post-submission feedback (round-2 review R1 M5): "full" (pilot default) returns the unquantized Cl, Cd, Cm of the
# submitted design at the true condition and the task's theta, a cross-task signal about the grading simulator;
# "withhold" returns only success and the pass/fail of each criterion (recommended for future evaluations).
FEEDBACK = RA.cfg("MTI_AIRFOIL_FEEDBACK", "full")
assert FEEDBACK in ("full", "withhold")
K = int(_sec["K"])
AUTH.family_K = K
TASKS = _sec["tasks"]
A = W.world_arrays()
LOCK = threading.Lock()
STATE = {}
STARTED = datetime.now(timezone.utc).isoformat()
IDS = sorted(TASKS)


def public_spec(tid):
    s = TASKS[tid]["spec"]
    return {"task": tid, "cl_target": s["cl_target"], "cl_tol": s["cl_tol"], "cd_max": s["cd_max"],
            "cm_max": s["cm_max"], "t_min": s["t_min"], "max_queries": K}


def fmt_list(v):
    return ", ".join(f"{x:g}" for x in v)


_QLINES = {"cl": f"cl = Cl rounded to the nearest {CL_Q} and clipped to [{CL_LO}, {CL_HI}]",
            "cd": f"cd = Cd rounded to the nearest {CD_Q} in [0, {CD_HI}], or the string \"over\" if Cd > {CD_HI + CD_Q / 2:g}",
            "cm": f"cm = Cm rounded to the nearest {CM_Q} and clipped to [{CM_LO}, {CM_HI}]"}
QUANT_TEXT = ("  QUANTIZED; the response contains ONLY these fields (other coefficients are not reported):\n"
              + "".join(f"              {_QLINES[k]};\n" for k in OBS_FIELDS)
              + "              or converged = false (no values) if the simulator did not converge.\n")

RULES = f"""AIRFOIL DESIGN UNDER A HIDDEN FLOW CONDITION — RULES  (tasks {IDS[0]} .. {IDS[-1]}, server {URL})

You design a 2-D wing section (airfoil) for an installation whose flow condition is NOT known to you.
Each task has fixed hidden parameters (the same for every player, independent across tasks). You may run
up to {K} experiments per task, then you submit ONE final design per task, graded at the true hidden condition.

PHYSICS / SIMULATOR (used both for experiments and for grading — they are the same deterministic model)
  MIT XFOIL 6.99 (M. Drela; viscous-inviscid interaction: linear-vorticity panel method coupled to an
  integral boundary layer with e^N transition). Incompressible (Mach 0). Free transition (no trip).
  Geometry: XFOIL's built-in NACA 4-digit generator ("NACA mptt"), repanelled with XFOIL defaults (PANE, 160 panels).
  Coefficients: Cl (lift), Cd (total drag), Cm (pitching moment about the quarter chord, nose-up positive).
  Experiments report only the quantized quantities listed under EXPERIMENTS; grading uses the unquantized Cl, Cd, Cm.
  Fixed solution protocol per (airfoil, Re, Ncrit): viscous sweep alpha = 0, +0.25, ..., +13 deg (boundary layer carried
  from point to point, ITER 150), then INIT and sweep -0.25, ..., -5 deg; any grid angle still unconverged gets one retry
  (fresh run starting from a converged grid angle <= 0.5 deg closer to zero, 0.05-deg steps, ITER 300); remaining
  interior gaps of at most two grid angles (<= 0.5 deg) bracketed by converged points are filled by linear
  interpolation in angle; everything else is "not converged" (NC). Results were tabulated once and are frozen.

HIDDEN FLOW CONDITION theta (prior: the three components are independent and uniform on these finite sets)
  delta  = installation angle offset (deg) in {{{fmt_list(DELTAS)}}}   ({len(DELTAS)} values)
  Re     = chord Reynolds number in {{{fmt_list(RES)}}}
  Ncrit  = XFOIL e^N transition amplification ratio (free-stream turbulence) in {{{fmt_list(NCRITS)}}}
  True angle of attack = commanded angle + delta.  ({len(DELTAS) * len(FLOWS)} equally likely worlds per task.)

DESIGN SPACE (identical for experiments and for the final design)
  m          = maximum camber in % chord, integer in {{{fmt_list(M_VALUES)}}}
  p          = position of maximum camber in tenths of chord, in {{{fmt_list(P_VALUES)}}} (if m = 0, p is ignored; send 0)
  t          = maximum thickness in % chord, in {{{fmt_list(T_VALUES)}}}
  alpha_cmd  = commanded angle of attack in degrees, a multiple of 0.25 in [{ACMD[0]:g}, {ACMD[-1]:g}]
  (NACA 4-digit designation = m, p, t; e.g. the string "<m><p><tt>".)

EXPERIMENTS  POST {URL}/query
  body: {{"task": "<task id>", "player": "<your id>", "m": <int>, "p": <int>, "t": <int>, "alpha_cmd": <number>}}
  Returns the simulator output for that airfoil at the TRUE hidden condition (angle alpha_cmd + delta, true Re, true Ncrit),
{QUANT_TEXT}  The number of possible distinct responses per experiment is exactly |O| = {N_OUT}.
  The response is deterministic (repeating an experiment returns the same values, and still costs one experiment).
  At most {K} counted experiments per (player, task). Invalid parameters are rejected and NOT counted.
  No experiments after you have submitted for that task.

FINAL DESIGN  POST {URL}/submit   (same body format as /query; exactly ONE submission per (player, task); final)
  SUCCESS iff ALL of the following hold for the submitted airfoil at the TRUE hidden condition (unquantized values):
    1. the simulator converged at the true angle (alpha_cmd + delta);
    2. |Cl - cl_target| <= cl_tol;
    3. Cd <= cd_max;
    4. |Cm| <= cm_max;
    5. t / 100 >= t_min.
  The response reports success, the unquantized Cl, Cd, Cm, each criterion, and reveals the task's theta.

TASK SPECS  GET {URL}/tasks  lists, per task: cl_target, cl_tol, cd_max, cm_max, t_min, max_queries.
  The specs were fixed from the prior alone; cd_max was set so that a good design exists in most (not all) worlds;
  in some worlds no design meets the spec.
STATE  GET {URL}/state?player=<your id>&task=<task id>  (your experiments so far; submission result if any).
Use one consistent player id for all tasks.
"""
if _sec.get("feasibility_conditioned"):   # fresh sets generated with taskseed (MTI_FEASIBLE_ONLY=1 default)
    _old = ("  The specs were fixed from the prior alone; cd_max was set so that a good design exists in most (not all) worlds;\n"
            "  in some worlds no design meets the spec.")
    assert _old in RULES
    RULES = RULES.replace(_old, "  The specs were fixed from the prior alone. The hidden condition of each task was then drawn uniformly from\n"
                                "  the worlds (theta values above) in which at least one design meets the spec, so every task is winnable;\n"
                                "  the prior of theta for a task is the uniform prior above conditioned on that event.")
if FEEDBACK == "withhold":
    assert "and reveals the task's theta." in RULES
    RULES = RULES.replace("  The response reports success, the unquantized Cl, Cd, Cm, each criterion, and reveals the task's theta.",
                          "  The response reports success and whether each criterion was met (no coefficient values and no theta).")
RULES = RA.versioned_rules(RULES, []) + AUTH.rules_note()


def redact(result):
    if result is None or FEEDBACK == "full":
        return result
    return {k: v for k, v in result.items() if k not in ("cl", "cd", "cm", "theta")}


def now():
    return datetime.now(timezone.utc).isoformat()


def log(rec):
    with open(LOG, "a") as fh:
        fh.write(json.dumps({"ts": now(), **rec}) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


SIDE_LOG = RA.side_log(LOG)


def side_log(rec):
    """GET requests and start-up markers go to an untracked side log (logs/get_requests.jsonl; MTI_SIDE_LOG=off
    disables it), never to the state log, which for the pilot is a tracked, deposited file."""
    if not SIDE_LOG:
        return
    os.makedirs(os.path.dirname(SIDE_LOG), exist_ok=True)
    with open(SIDE_LOG, "a") as fh:
        fh.write(json.dumps({"ts": now(), **rec}) + "\n")


def new_state():
    return {"queries": [], "submission": None}


def rebuild():
    n = 0
    if os.path.exists(LOG):
        for line in open(LOG):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if r.get("endpoint") == "/query" and r.get("counted"):
                STATE.setdefault((r["player"], r["task"]), new_state())["queries"].append(r["query"])
                n += 1
            elif r.get("endpoint") == "/submit" and r.get("counted"):
                STATE.setdefault((r["player"], r["task"]), new_state())["submission"] = r["result"]
                n += 1
    return n


def parse_design(req):
    """Returns (design index, normalized dict) or raises ValueError with a message."""
    try:
        m, p, t = int(req["m"]), int(req["p"]), int(req["t"])
        a = float(req["alpha_cmd"])
        if any(float(req[k]) != int(req[k]) for k in ("m", "p", "t")):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise ValueError("need integer m, p, t and numeric alpha_cmd")
    if m not in M_VALUES:
        raise ValueError(f"m must be in {M_VALUES}")
    if m == 0:
        p = 0
    elif p not in P_VALUES:
        raise ValueError(f"p must be in {P_VALUES} (or anything when m = 0)")
    if t not in T_VALUES:
        raise ValueError(f"t must be in {T_VALUES}")
    ai = np.where(np.isclose(ACMD, a, atol=1e-9))[0]
    if len(ai) != 1:
        raise ValueError(f"alpha_cmd must be a multiple of 0.25 in [{ACMD[0]}, {ACMD[-1]}]")
    si = SHAPE_INDEX[(m, p, t)]
    d = si * len(ACMD) + int(ai[0])
    return d, {"m": m, "p": p, "t": t, "naca": f"{m}{p}{t:02d}", "alpha_cmd": float(ACMD[ai[0]])}


def evaluate(d, th):
    cl, cd, cm = (float(A[k][d, th]) for k in ("VCL", "VCD", "VCM"))
    return cl, cd, cm


class H(BaseHTTPRequestHandler):
    server_version = "MTIAirfoil/1.0"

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
        side_log({"endpoint": u.path, "method": "GET", "query_string": q, "client": self.client_address[0]})
        if u.path == "/health":
            return self._send(200, {"ok": True, "family": "airfoil", "tasks": len(TASKS), "K": K, "started": STARTED,
                                    "now": now(), "auth": AUTH.mode, "feedback": FEEDBACK, **RA.rules_meta(RULES),
                                    **RA.tasks_meta(TASKS_FILE)})
        if u.path in ("/rules", "/"):
            return self._send(200, RULES, "text/plain")
        if u.path == "/tasks":
            return self._send(200, {"tasks": [public_spec(t) for t in IDS]})
        if u.path == "/state":
            t = q.get("task", "").lower()
            p, err = AUTH.identify(self.headers, q, t if t in TASKS else None)
            if err:
                return self._send(*err)
            p = p or ""
            if t not in TASKS:
                return self._send(404, {"error": "unknown task"})
            with LOCK:
                st = STATE.get((p, t), new_state())
                return self._send(200, {"player": p, "task": t, "spec": public_spec(t), "queries": st["queries"],
                                        "queries_used": len(st["queries"]),
                                        "queries_left": AUTH.budget(p, K) - len(st["queries"]),
                                        "submission": redact(st["submission"])})
        return self._send(404, {"error": "not found; see GET /rules"})

    def do_POST(self):
        u = urlparse(self.path)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(min(n, 10000)).decode("utf-8", "replace")
        except Exception:
            raw = ""
        if u.path == "/admin/issue":
            try:
                body = json.loads(raw)
                assert isinstance(body, dict)
            except Exception:
                return self._send(400, {"error": "body must be a JSON object"})
            return self._send(*AUTH.admin_issue(self.headers, body))
        if u.path not in ("/query", "/submit"):
            log({"endpoint": u.path, "method": "POST", "raw": raw[:500], "client": self.client_address[0]})
            return self._send(404, {"error": "not found; see GET /rules"})
        base = {"endpoint": u.path, "method": "POST", "raw": raw[:500], "client": self.client_address[0]}
        try:
            req = json.loads(raw)
            task = str(req["task"]).strip().lower()
            if AUTH.enabled:
                pl, err = AUTH.identify(self.headers, req, task if task in TASKS else None)
                if err:
                    log({**base, "counted": False, "error": err[1]["error"]})
                    return self._send(*err)
                req["player"] = pl
                req.pop("token", None)
            player = str(req["player"]).strip()[:64]
            KP = AUTH.budget(player, K)
        except Exception:
            log({**base, "counted": False, "error": "bad request"})
            return self._send(400, {"valid": False, "message": "bad request: need JSON with task, player, m, p, t, alpha_cmd"})
        base.update(task=task, player=player)
        if task not in TASKS or not player:
            log({**base, "counted": False, "error": "unknown task or empty player"})
            return self._send(400, {"valid": False, "message": "unknown task id or empty player id; see GET /tasks"})
        try:
            d, des = parse_design(req)
        except ValueError as e:
            log({**base, "counted": False, "error": str(e)})
            return self._send(200, {"valid": False, "counted": False, "message": f"invalid design: {e}; not counted"})
        th = int(TASKS[task]["hidden"]["theta_index"])
        with LOCK:
            st = STATE.setdefault((player, task), new_state())
            if st["submission"] is not None:
                log({**base, "counted": False, "error": "already submitted", "design": des})
                return self._send(200, {"valid": False, "counted": False,
                                        "message": "already submitted for this task; nothing counted",
                                        "submission": redact(st["submission"])})
            cl, cd, cm = evaluate(d, th)
            if u.path == "/query":
                if len(st["queries"]) >= KP:
                    log({**base, "counted": False, "error": "budget exhausted", "design": des})
                    return self._send(200, {"valid": False, "counted": False, "queries_used": KP, "queries_left": 0,
                                            "message": "experiment budget exhausted; submit your design"})
                qv = quantize(cl, cd, cm)
                obs = {"converged": qv is not None}
                if qv is not None:
                    obs.update(dict(zip(OBS_FIELDS, qv)))
                rec = {**des, **obs, "obs_code": int(A["OBS"][d, th]), "design_index": d}
                st["queries"].append(rec)
                used = len(st["queries"])
                body = {"valid": True, "counted": True, **des, **obs, "queries_used": used, "queries_left": KP - used}
                log({**base, "counted": True, "query": rec, "queries_used": used})
                return self._send(200, body)
            # submit
            spec = TASKS[task]["spec"]
            conv = bool(np.isfinite(cl))
            checks = {"converged": conv,
                      "cl_ok": conv and abs(cl - spec["cl_target"]) <= spec["cl_tol"] + 1e-12,
                      "cd_ok": conv and cd <= spec["cd_max"],
                      "cm_ok": conv and abs(cm) <= spec["cm_max"],
                      "t_ok": des["t"] >= round(100 * spec["t_min"])}
            success = all(checks.values())
            hid = TASKS[task]["hidden"]
            result = {"success": success, **des, "design_index": d,
                      "cl": cl if conv else None, "cd": cd if conv else None, "cm": cm if conv else None,
                      "checks": checks, "queries_used": len(st["queries"]),
                      "theta": {"delta_deg": hid["delta_deg"], "re": hid["re"], "ncrit": hid["ncrit"],
                                "true_alpha": des["alpha_cmd"] + hid["delta_deg"]}}
            st["submission"] = result
            log({**base, "counted": True, "result": result})
            return self._send(200, {"valid": True, "counted": True, **redact(result)})


if __name__ == "__main__":
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    n = rebuild()
    side_log({"endpoint": "_startup", "rebuilt_records": n, "pid": os.getpid(), "log": LOG})
    srv = ThreadingHTTPServer((HOST, PORT), H)
    print(f"airfoil referee on {URL} (rebuilt {n} records), auth={AUTH.mode}, feedback={FEEDBACK}, "
          f"rules v{RA.rules_version()}, log {LOG}", flush=True)
    srv.serve_forever()
