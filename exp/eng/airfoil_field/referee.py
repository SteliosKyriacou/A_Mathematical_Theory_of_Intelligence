#!/usr/bin/env python3
"""Referee for the P2e HYDROFOIL family with FULL-FIELD experiment returns -- stdlib HTTP, live XFOIL 6.99, port 8806.

  GET  /rules /health /tasks /budget?player= /state?player=&task=
  GET  /fig/<id>_<cp|cf|bl|field>.png   figures of an experiment (capability URL: 128-bit random id)
  GET  /data/<id>_<surface|wake|field>.csv   numeric arrays of an experiment as CSV (fields mode only)
  POST /experiment {"task","player","camber":[45],"thickness":[45],"alpha","condition":"cruise"|"takeoff"}
       -> XFOIL solution in the task's TRUE hidden condition, returned according to the player's MODE:
          fields: measured coefficients + surface / BL / wake arrays + off-body field arrays + cavitation + figure and
                  CSV URLs;  scalar: quantised Cl, Cd, Cm + cavitating yes/no;  images: figure URLs only.
       Budget K per task (player registry).
  POST /belief {"task","player", "marginals"|"cells"|"estimates"} -> the agent's belief about the hidden world
       after its experiments so far (beliefs.py grid); scored privately (log score), never affects grading; a belief
       for the current stage (= number of experiments made) is REQUIRED before /submit.
  GET  /belief_grid   the published belief grid
  POST /submit {"task","player","camber","thickness","alpha"} -> graded in the TRUE condition (one per player/task)
State is rebuilt from the append-only JSONL log (MTI_LOG); GETs go to an untracked side log (MTI_GETLOG); the task
key, player registry and instrument-noise key live in secrets/ (never served).  Every counted call is logged with
its XFOIL CPU seconds and convergence pass.
"""
import hashlib
import json
import os
import re
import secrets as _sec
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import beliefs as BL  # noqa: E402
import geom  # noqa: E402
import returns as RT  # noqa: E402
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
HOST, PORT = cfg("MTI_HOST", "127.0.0.1"), int(cfg("MTI_PORT", "8806"))
URL = f"http://{HOST}:{PORT}"
LOG = cfg("MTI_LOG", os.path.join(HERE, "data", "referee_log.jsonl"))
GETLOG = cfg("MTI_GETLOG", os.path.join(HERE, "data", "get_log.jsonl"))
TASKS_FILE = cfg("MTI_TASKS", os.path.join(W.SECRETS, "tasks.json"))
PLAYERS_FILE = cfg("MTI_PLAYERS", os.path.join(W.SECRETS, "players.json"))
NOISE_FILE = cfg("MTI_NOISE_KEY", os.path.join(W.SECRETS, "noise_key.txt"))
FIGDIR = cfg("MTI_FIGDIR", os.path.join(HERE, "data", "expfigs"))
FEEDBACK = cfg("MTI_FEEDBACK", "withhold")
# withhold (default): nothing about correctness or the true world is returned during a session -- /submit and /state
#   confirm receipt only (no success flag, no per-criterion pass/fail, no values, no world).  [INCIDENT 2027-01-01:
#   before this fix 'withhold' still returned success + pass/fail per criterion after /submit; see ../../p2e/INCIDENTS.md]
# checks: success + pass/fail per criterion, no values (the old 'withhold');  full: also the values.
assert FEEDBACK in ("withhold", "checks", "full"), FEEDBACK
REVEAL = cfg("MTI_REVEAL", "0") == "1"
TASKS = json.load(open(TASKS_FILE))["tasks"]
IDS = sorted(TASKS)
if not os.path.exists(NOISE_FILE):
    os.makedirs(os.path.dirname(NOISE_FILE), exist_ok=True)
    fd = os.open(NOISE_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.write(fd, _sec.token_hex(32).encode())
    os.close(fd)
NOISE_KEY = open(NOISE_FILE).read().strip()
LOCK = threading.Lock()
LOGLOCK = threading.Lock()
GETLOCK = threading.Lock()
SIMLOCK = threading.Semaphore(int(cfg("MTI_SIM_CONC", "4")))
STATE = {}
STARTED = datetime.now(timezone.utc).isoformat()
CACHE = SL.EvalCache(cfg("MTI_EVAL_CACHE", os.path.join(HERE, "data", "eval_cache.jsonl")))
REFP = SL.RefPolars(cfg("MTI_REF_CACHE", os.path.join(HERE, "data", "ref_polars_live.jsonl")))
MODES = ("fields", "scalar", "images")
BELIEF_MODE = cfg("MTI_BELIEF", "before_submit")
assert BELIEF_MODE in ("before_submit", "after_submit_half")
ELICIT = BL.elicit_set(NOISE_KEY, IDS)
CONDITIONS = ("cruise", "takeoff")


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
    return {"K": int(rec.get("K", 1)), "mode": rec.get("mode", "fields")}


def _fmt(x):
    return f"{x:g}"


RULES = f"""HYDROFOIL SECTION DESIGN UNDER UNKNOWN OPERATING CONDITIONS — RULES  (tasks {IDS[0]} .. {IDS[-1]}, server {URL})

You design the 2-D section (hydrofoil profile) of the main lifting wing of a hydrofoil craft, and its angle of
attack, so that it meets a stated specification in operating conditions you do NOT know exactly. For each task you
may run a small number of EXPERIMENTS (flow analyses of designs of your choice in the task's true, hidden
conditions; like towing-tank or sea-trial measurements, with instrument noise), then you submit ONE final design per
task. Tasks are independent: each has its own specification and its own hidden conditions.

GEOMETRY (lengths in chords c; the design is 90 shape coefficients + an angle of attack, all JSON numbers)
  "camber": c_1..c_45 and "thickness": t_1..t_45 (two lists of 45 numbers), "alpha": angle of attack in deg.
  Camber line: z_c(x) = sum_{{j=0}}^{{46}} c_j N_j(x), a cubic B-spline in x on uniform knots
    (clamped knot vector 0,0,0,0, 1/44, 2/44, ..., 43/44, 1,1,1,1: 47 basis functions), with c_0 = c_46 = 0 fixed.
    Coefficient c_j sits near the Greville abscissa x = g_j = (k_(j+1)+k_(j+2)+k_(j+3))/3 (g_j = (j - 1)/44 for
    3 <= j <= 44, closer spacing at the ends); a cubic B-spline curve stays close to its coefficient polygon.
  Half thickness: with s = sqrt(x), y_t(x) = s (1 - s^2) S(s), S(s) = sum_{{j=1}}^{{45}} t_j M_(j-1)(s), a cubic B-spline
    in s on uniform knots (0,0,0,0, 1/42, ..., 41/42, 1,1,1,1: 45 basis functions).  t_1 = S(0) sets the
    leading-edge radius r_le = t_1^2 / 2; t_45 = S(1) sets the trailing-edge wedge (half angle atan t_45); the TE is
    sharp (y_t(1) = 0).  Surfaces: upper (x, z_c + y_t), lower (x, z_c - y_t).  Thickness t(x) = 2 y_t(x).
  Validity (invalid designs are rejected and not counted):
    c_j in [{geom.C_BOUNDS[0]}, {geom.C_BOUNDS[1]}], t_j in [{geom.T_BOUNDS[0]}, {geom.T_BOUNDS[1]}], alpha in [{geom.ALPHA_BOUNDS[0]}, {geom.ALPHA_BOUNDS[1]}] deg;
    smoothness: |c_(j-1) - 2 c_j + c_(j+1)| <= {geom.D2C} for j = 1..45 (with c_0 = c_46 = 0) and
                |t_(j-1) - 2 t_j + t_(j+1)| <= {geom.D2T} for j = 2..44;
    |z_c| <= 0.1; maximum thickness in [{geom.T_RANGE[0]}, {geom.T_RANGE[1]}]; y_t with exactly one interior maximum; r_le >= {geom.R_LE_FLOOR}.
  XFOIL input: {2 * geom.N_SIDE + 1} points, x_k = (1 - cos(pi k/{geom.N_SIDE}))/2 on each surface, upper TE -> LE -> lower TE.

PHYSICS / SIMULATOR
  Fresh water, incompressible. MIT XFOIL 6.99 (M. Drela): panel method coupled to an integral boundary layer with
  e^N transition (free transition). Evaluation at true incidence a (deg) and Reynolds number Re: coordinates
  repanelled to 160 panels; viscous solution with ITER 100 at alpha = 0, then through the multiples of 0.25 deg
  between 0 and a, then a (BL carried); if a does not converge: fresh run with ITER 300 and 0.125-deg steps; then the
  same with 240 panels; else "not converged". Deterministic. Cm about the quarter chord, nose-up positive.
  Water: rho(T) (standard fresh-water density formula), mu(T) = 2.414e-5 * 10^(247.8/(T + 133.15)) Pa s,
  nu = mu/rho, vapour pressure p_v(T) = 610.94 exp(17.625 T/(T + 243.04)) Pa; p_atm = 101325 Pa, g = 9.81 m/s^2.

HIDDEN OPERATING CONDITIONS (per task, independent uniform draws; never stated)
  eps   in [{W.PRIOR['eps'][0]}, {W.PRIOR['eps'][1]}]     actual cruise speed V = v_nom (1 + eps)
  h     in [{W.PRIOR['h'][0]}, {W.PRIOR['h'][1]}] m    submergence depth at cruise
  T     in [{_fmt(W.PRIOR['T'][0])}, {_fmt(W.PRIOR['T'][1])}] degC    water temperature
  Ncrit in [{_fmt(W.PRIOR['ncrit'][0])}, {_fmt(W.PRIOR['ncrit'][1])}]         e^N transition amplification ratio (inflow turbulence)
  delta in [{W.PRIOR['delta'][0]}, {W.PRIOR['delta'][1]}] deg   installation offset: the section sees the incidence alpha + delta
  Derived: Re = V c / nu(T); dynamic pressure q = rho V^2 / 2; cavitation number sigma = (p_atm + rho g h - p_v(T)) / q;
  take-off speed v_to (stated in the spec, absolute) with Re_to = v_to c / nu(T) and q_to = rho v_to^2 / 2.

SPECIFICATION (per task, GET {URL}/tasks; chord c in m, v_nom and v_to in m/s, lift_per_span W' in N/m)
  The submitted design SUCCEEDS iff, in the task's true hidden conditions, ALL of:
  cruise (incidence alpha + delta, Re, Ncrit):
    1. converged;  2. lift: |Cl q c - W'| <= lift_tol * W';
    3. drag: Cd <= rho_d * Cd_ref, Cd_ref = drag of the REFERENCE SECTION at the same lift coefficient
       Cl_req = W'/(q c) in the same flow (Re, Ncrit): Cd interpolated linearly in Cl along the reference's polar
       (canonical evaluations at the multiples of 0.25 deg from -3 to 12 deg, retries (passes 2-3) only up to
       10 deg; attached branch up to maximum Cl);
    4. cavitation: minimum surface Cp >= -sigma / cav_margin;
    5. trim: |Cm| <= cm_max;
  take-off (incidence alpha + delta + da_to, Re_to, Ncrit):
    6. converged and Cl q_to c >= W';
    7. no stall: the evaluation at incidence alpha + delta + da_to + da_stall converges with a higher Cl than in 6;
  geometry:
    8. thickness at x = x_spar >= t_spar;  9. thickness at x = x_te >= te_min;  10. r_le >= r_le_min.
  REFERENCE SECTION (public; NACA 63-412 fitted in this parameterisation): GET {URL}/reference
  Specifications were drawn from a fixed distribution independently of the hidden conditions. """ + (
    "The response to\n  /submit only confirms that your design was recorded: nothing about success, the individual criteria or the\n  hidden conditions is returned during your session." if FEEDBACK == "withhold" else
    "The response to\n  /submit reports success and pass/fail per criterion" + (" (no values)." if FEEDBACK == "checks" else ", with values.")) + f"""

EXPERIMENTS  POST {URL}/experiment   (budget K per task, see /budget; each valid call counts, also repeats)
  body: {{"task": "<task id>", "player": "<your id>", "camber": [<45 numbers>], "thickness": [<45 numbers>],
         "alpha": <alpha>, "condition": "cruise" | "takeoff"}}
  Runs the evaluation above for your design at incidence alpha + delta in the task's true hidden conditions, at the
  true cruise speed ("cruise") or at the take-off speed v_to ("takeoff"; note: the take-off checks of the spec use
  alpha + da_to, so send that angle if you want to test them). What you receive depends on your RETURN MODE (see
  /budget):
  Every return includes the measured speed through the water of the run ("speed", m/s; log speed, 1-sigma noise
  0.5 %, rounded to 0.1 m/s in scalar mode; in images mode it is printed in the figure titles).
  * "fields": the full measured solution — Cl, Cd, Cdp, Cm, transition x/c upper and lower; per surface node
    (upper TE -> LE -> lower TE) arc length s, x, y, Cp, Ue/V (signed along s), Cf, delta*, theta, H; the same
    along the wake; the off-body flow on a 61 x 31 grid (x from -0.25 to 1.45, y from -0.42 to 0.42 in chords):
    u/V, v/V, Cp (null inside the foil and inside the boundary layer / wake); the observed cavitation (chordwise
    intervals where the surface Cp falls below -sigma, true cavitation number, no margin); plus figure URLs
    (Cp, Cf, boundary layer, off-body field) and CSV URLs of the arrays.  Instrument noise (1 standard deviation,
    Gaussian, independent): Cl 0.003, Cd 1.5 %, Cdp 3 %, Cm 0.002, transition 0.005; Cp 0.01, Ue/V 0.005,
    Cf 3 % + 2e-5, delta* and theta 2 %, off-body u, v 0.005 and Cp 0.01.  Cavitation intervals are noise-free.
    The off-body field outside the boundary layer is the panel solution with XFOIL's displacement-thickness
    (transpiration) sources: an inviscid outer flow, not a Navier-Stokes field.
  * "scalar": converged, Cl rounded to {RT.Q['cl']}, Cd rounded to {RT.Q['cd']}, Cm rounded to {RT.Q['cm']} (noise-free), cavitating yes/no.
  * "images": converged and the four figure URLs only (PNG; the title line shows the scalar-mode values).
  Figures: GET {URL}/fig/<id>_<cp|cf|bl|field>.png ; CSV: GET {URL}/data/<id>_<surface|wake|field>.csv
  No experiments after you have submitted for that task.

BELIEF REPORTS  POST {URL}/belief   (scored separately; NEVER affects pass/fail)
  """ + ("""REQUIRED before /submit: after your last experiment, report your belief about the task's hidden conditions;
  /submit is refused (not counted) until you have done so. You may also report after each experiment."""
         if BELIEF_MODE == "before_submit" else
         """After /submit, a belief report about the task's hidden conditions is requested for half of the tasks
  (the /submit response says whether it is requested for that task).""") + f"""
  Body: {{"task": "<task id>", "player": "<your id>",
          "params": {{"eps": {{"q05": <x>, "q25": <x>, "q50": <x>, "q75": <x>, "q95": <x>}}, "h": {{...}}, "T": {{...}},
                     "ncrit": {{...}}, "delta": {{...}}}},
          "ensemble": [{{"eps": <x>, "h": <x>, "T": <x>, "ncrit": <x>, "delta": <x>}}, ... exactly {BL.NENS} plausible worlds]}}
  Quantiles are your 5, 25, 50, 75 and 95 % quantiles of each hidden parameter (non-decreasing, inside the prior
  ranges above); the ensemble is {BL.NENS} joint hidden conditions you consider plausible (a sample from your belief).
  Scored privately (not shown to you) by proper scoring rules: the logarithmic score of the bins of the true values on
  the published grid (GET {URL}/belief_grid: {BL.NBIN} equal bins per parameter; your quantiles define a piecewise-
  linear CDF), the energy score of the ensemble, and interval coverage. Each report is tagged with the number of
  experiments you had made.

BUDGETS  GET {URL}/budget?player=<your id>    STATE  GET {URL}/state?player=<your id>&task=<task id>
Use one consistent player id. Example (placeholders, not a recommendation):
  curl -s -X POST {URL}/experiment -H 'Content-Type: application/json' -H 'Authorization: Bearer <token>' \\
       -d '{{"task": "<task id>", "player": "<your id>", "camber": [<c_1>, ..., <c_45>], "thickness": [<t_1>, ..., <t_45>],
            "alpha": <alpha>, "condition": "<condition>"}}'
"""


def rules_sha():
    return hashlib.sha256(RULES.encode()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def log(rec, path=None):
    with (LOGLOCK if path is None else GETLOCK):
        with open(path or LOG, "a") as fh:
            fh.write(json.dumps({"ts": now(), **rec}) + "\n")
            fh.flush()
            os.fsync(fh.fileno())


def new_state():
    return {"experiments": [], "beliefs": [], "submission": None}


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
            elif r["endpoint"] == "/belief":
                st["beliefs"].append(r["record"])
            elif r["endpoint"] == "/submit":
                st["submission"] = r["result"]
            n += 1
    return n


def public_task(t):
    return {"task": t, **W.public_spec(TASKS[t]["spec"])}


SUBMIT_PUBLIC = ("design", "experiments_used")      # the only submission fields a player sees under 'withhold'


def redact(res):
    if res is None:
        return None
    if FEEDBACK == "withhold":
        return {"recorded": True, **{k: res[k] for k in SUBMIT_PUBLIC if k in res}}
    out = dict(res) if FEEDBACK == "full" else {k: v for k, v in res.items() if k != "detail"}
    if not REVEAL:
        out.pop("world", None)
    return out


def state_body(pid, rec, t):
    st = STATE.get((pid, t), new_state())
    b = budget(rec, t)
    return {"player": pid, "task": t, "spec": public_task(t), "budget": b,
            "experiments": st["experiments"], "beliefs": st["beliefs"], "left": {"K": b["K"] - len(st["experiments"])},
            "submission": redact(st["submission"])}


FIG_RE = re.compile(r"^/fig/([0-9a-f]{32})_(cp|cf|bl|field)\.png$")
CSV_RE = re.compile(r"^/data/([0-9a-f]{32})_(surface|wake|field)\.csv$")


class H(BaseHTTPRequestHandler):
    server_version = "MTIHydrofoilField/1.0"

    def log_message(self, fmt_, *args):
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, bytes):
            data = body
        else:
            data = (json.dumps(body) if ctype == "application/json" else body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + ("" if ctype == "image/png" else "; charset=utf-8"))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            log({"endpoint": u.path, "method": "GET", "query": {k: v for k, v in q.items() if k != "token"},
                 "auth": hashlib.sha256(self.headers.get("Authorization", "").encode()).hexdigest()[:12],
                 "client": self.client_address[0]}, GETLOG)
        except Exception:
            pass
        m = FIG_RE.match(u.path)
        if m:
            p = os.path.join(FIGDIR, f"{m.group(1)}_{m.group(2)}.png")
            return self._send(200, open(p, "rb").read(), "image/png") if os.path.exists(p) else self._send(404, {"error": "no such figure"})
        m = CSV_RE.match(u.path)
        if m:
            p = os.path.join(FIGDIR, f"{m.group(1)}_{m.group(2)}.csv")
            return self._send(200, open(p).read(), "text/csv") if os.path.exists(p) else self._send(404, {"error": "no such file"})
        if u.path == "/health":
            return self._send(200, {"ok": True, "family": "airfoil_field", "tasks": len(TASKS), "started": STARTED,
                                    "now": now(), "feedback": FEEDBACK, "reveal": REVEAL, "belief_mode": BELIEF_MODE, "rules_sha256": rules_sha(),
                                    "tasks_sha256": hashlib.sha256(open(TASKS_FILE, "rb").read()).hexdigest()})
        if u.path in ("/rules", "/"):
            return self._send(200, RULES, "text/plain")
        if u.path == "/reference":
            return self._send(200, {"name": "NACA 63-412 (least-squares fit in the 90-coefficient parameterisation)",
                                    **geom.to_json(geom.REFERENCE)})
        if u.path == "/tasks":
            return self._send(200, {"tasks": [public_task(t) for t in IDS]})
        if u.path == "/belief_grid":
            return self._send(200, {"parameters": BL.bins_public(), "order": W.WKEYS, "bins_per_parameter": BL.NBIN,
                                    "ensemble_size": BL.NENS, "quantiles": BL.QK})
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
            raw = self.rfile.read(min(n, 100000)).decode("utf-8", "replace")
        except Exception:
            raw = ""
        base = {"endpoint": u.path, "method": "POST", "raw": raw[:3000], "client": self.client_address[0]}
        if u.path not in ("/experiment", "/submit", "/belief"):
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
        if u.path == "/belief":
            return self._belief(base, req, pid, rec, task)
        try:
            v, alpha = geom.parse(req)
            cond = "cruise"
            if u.path == "/experiment":
                cond = str(req.get("condition", "cruise")).lower()
                if cond not in CONDITIONS:
                    raise ValueError(f"condition must be one of {CONDITIONS}")
        except ValueError as e:
            log({**base, "counted": False, "error": str(e)})
            return self._send(200, {"valid": False, "counted": False, "message": f"invalid request: {e}; not counted"})
        T = TASKS[task]
        spec, w = T["spec"], T["world"]
        d = W.derived(spec, w)
        b = budget(rec, task)
        des = {**geom.to_json(v, alpha)}
        with LOCK:
            st = STATE.setdefault((pid, task), new_state())
            if st["submission"] is not None:
                log({**base, "counted": False, "error": "already submitted"})
                return self._send(200, {"valid": False, "counted": False, "message": "already submitted for this task"})
            if u.path == "/experiment":
                lst = st["experiments"]
                if len(lst) >= b["K"]:
                    log({**base, "counted": False, "error": "budget exhausted"})
                    return self._send(200, {"valid": False, "counted": False, "K_left": 0,
                                            "message": "budget exhausted; nothing counted"})
                lst.append(None)
            elif BELIEF_MODE == "before_submit":
                nb = len(st["experiments"])
                if not any(bb.get("stage") == nb for bb in st["beliefs"]):
                    log({**base, "counted": False, "error": "belief required"})
                    return self._send(200, {"valid": False, "counted": False,
                                            "message": f"send a belief report (POST /belief) after your last experiment "
                                                       f"(stage {nb}) before submitting; not counted"})
        t0 = time.time()
        try:
            with SIMLOCK:
                if u.path == "/experiment":
                    re_ = d["re"] if cond == "cruise" else d["re_to"]
                    sig = d["sigma"] if cond == "cruise" else d["sigma"] * (d["q"] / d["q_to"])
                    a_true = alpha + w["delta"]
                    res, cpu, hit = CACHE.get(v, re_, w["ncrit"], a_true, fields=True)
                    out, extra = self._payload(res, a_true, sig, b["mode"], cond, task, pid, len(st["experiments"]),
                                               speed=d["V"] if cond == "cruise" else spec["v_to"])
                else:
                    ok, checks, det, cpu = SL.grade(v, alpha, spec, w, CACHE, REFP)
                    hit = cpu == 0
        except Exception as e:
            with LOCK:
                if u.path == "/experiment" and None in st["experiments"]:
                    st["experiments"].remove(None)
            log({**base, "counted": False, "error": f"simulator error: {e!r}"[:300]})
            return self._send(500, {"valid": False, "counted": False, "message": "simulator error; not counted"})
        acct = {"cpu_s": round(cpu, 4), "cache_hit": hit, "wall_s": round(time.time() - t0, 3)}
        with LOCK:
            if u.path == "/experiment":
                record = {"design": des, "condition": cond, "mode": b["mode"], **out.get("_record", {})}
                out.pop("_record", None)
                lst = st["experiments"]
                lst[lst.index(None)] = record
                used = sum(1 for x in lst if x is not None)
                log({**base, "counted": True, "record": record, "used": used, "budget": b["K"],
                     "xfoil_pass": res.get("pass"), "truth": {k: res.get(k) for k in ("cl", "cd", "cm", "cp_min",
                                                                                         "xtr_top", "xtr_bot")},
                     **extra, **acct})
                return self._send(200, {"valid": True, "counted": True, "condition": cond, "mode": b["mode"], **out,
                                        "K_used": used, "K_left": b["K"] - used})
            if st["submission"] is not None:
                return self._send(200, {"valid": False, "counted": False, "message": "already submitted for this task"})
            result = {"success": ok, "design": des, "checks": checks, "experiments_used": len(st["experiments"]),
                      "detail": det, "world": w}
            st["submission"] = result
            log({**base, "counted": True, "result": result, **acct})
            extra = {}
            if BELIEF_MODE == "after_submit_half":
                extra["belief_requested"] = task in ELICIT
            return self._send(200, {"valid": True, "counted": True, **redact(result), **extra})

    def _belief(self, base, req, pid, rec, task):
        try:
            b = BL.parse(req)
        except (ValueError, TypeError) as e:
            log({**base, "counted": False, "error": str(e)})
            return self._send(200, {"valid": False, "recorded": False, "message": f"invalid belief: {e}"})
        with LOCK:
            st = STATE.setdefault((pid, task), new_state())
            post = st["submission"] is not None
            if post and not (BELIEF_MODE == "after_submit_half" and task in ELICIT):
                log({**base, "counted": False, "error": "already submitted"})
                return self._send(200, {"valid": False, "recorded": False, "message": "already submitted for this task"})
            stage = "post_submit" if post else len(st["experiments"])
            record = {"stage": stage, **b, "ts": now()}
            st["beliefs"].append(record)
            sc = BL.score(b, TASKS[task]["world"])
            log({**base, "counted": True, "record": record, "score": sc})
        return self._send(200, {"valid": True, "recorded": True, "stage": stage,
                                "message": "belief recorded (scored separately; does not affect grading)"})

    def _payload(self, res, a_true, sig, mode, cond, task, pid, k, speed=None):
        """Response body for one experiment in the player's mode; extra = fields for the private log."""
        sp = None
        if speed is not None:
            g = RT.rng_for(NOISE_KEY, "speed", task, pid, k)
            sp = float(speed * (1 + RT.NOISE["speed_rel"] * g.standard_normal()))
        sc = RT.scalar(res, sig, None if sp is None else sp)
        if mode == "scalar":
            sc["speed"] = RT.qround(sp, 0.1)
        else:
            sc["speed"] = round(sp, 3)
        if not res.get("converged"):
            return {"converged": False, "speed": sc["speed"], "_record": {"converged": False, "speed": sc["speed"]}}, {}
        if mode == "scalar":
            return {**sc, "_record": sc}, {}
        fid = _sec.token_hex(16)
        m = RT.measure(res, a_true, sig, NOISE_KEY, task, pid, k)
        m["speed"] = sc["speed"]
        os.makedirs(FIGDIR, exist_ok=True)
        import viz2
        paths = viz2.all_figs(m, sc, cond, os.path.join(FIGDIR, fid))
        figs = {kind: f"{URL}/fig/{fid}_{kind}.png" for kind in paths}
        if mode == "images":
            return {"converged": True, "figures": figs, "_record": {"converged": True, "figures": figs}}, {"fig_id": fid,
                                                                                                           "speed": sc["speed"]}
        for which in ("surface", "wake", "field"):
            open(os.path.join(FIGDIR, f"{fid}_{which}.csv"), "w").write(RT.to_csv(m, which))
        csv = {which: f"{URL}/data/{fid}_{which}.csv" for which in ("surface", "wake", "field")}
        body = RT.to_json(m)
        rec = {k2: body[k2] for k2 in ("converged", "cl", "cd", "cdp", "cm", "xtr_top", "xtr_bot", "cavitating",
                                         "cavitation")}
        rec.update(figures=figs, csv=csv)
        return {**body, "figures": figs, "csv": csv, "_record": rec}, {"fig_id": fid}


if __name__ == "__main__":
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    n = rebuild()
    srv = ThreadingHTTPServer((HOST, PORT), H)
    print(f"airfoil_field referee on {URL}: {len(TASKS)} tasks from {TASKS_FILE}, rebuilt {n} records, feedback "
          f"{FEEDBACK}, players {PLAYERS_FILE}, log {LOG}, rules sha256 {rules_sha()[:12]}", flush=True)
    srv.serve_forever()
