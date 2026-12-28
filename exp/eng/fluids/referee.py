"""FLUIDS-family referee ('hydraulic pipe network with hidden defects') - stdlib HTTP, port 8783.

  GET  /health
  GET  /rules                         plain-text rules
  GET  /tasks                         task ids, budget
  GET  /state?player=P&task=T         history (+ result and true world after submission)
  POST /query  {"task","player","close":[...],"pump_speed":..,"tcv":..,"node":".."}
  POST /submit {"task","player","upgrades":[{"pipe":..,"diameter_mm":..},...],"pump_speed":..}

State per (player, task) is rebuilt at startup from the append-only log data/referee_log.jsonl.
Secrets: secrets/tasks.json (chmod 600, never served before submission).
"""
import json
import math
import os
import re
import sys
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import world as W  # noqa: E402

LOG = os.path.join(HERE, "data", "referee_log.jsonl")
HOST = os.environ.get("FLUIDS_HOST", "127.0.0.1")
PORT = int(os.environ.get("FLUIDS_PORT", "8783"))
URL = os.environ.get("FLUIDS_URL", f"http://{HOST}:{PORT}")
SEC = json.load(open(os.path.join(HERE, "secrets", "tasks.json")))
TASKS = SEC["tasks"]
K = SEC["K"]
LOG2_O = math.log2(W.Q_LEVELS)
LOCK = threading.Lock()
STATE = {}
STARTED = datetime.now(timezone.utc).isoformat()


def _table():
    rows = []
    for (pid, a, b, L, d) in W.PIPES:
        note = "tank main; new steel, roughness 0.1 mm known; carries the TCV; cannot be blocked or upgraded" \
            if pid == "P15" else "old cast iron"
        rows.append(f"  {pid:<4} {a:>3} -> {b:<3} {L:>5} m  {d:>4} mm   {note}")
    return "\n".join(rows)


def rules_text():
    ids = sorted(TASKS)
    junc = "\n".join(f"  {j:<4} elevation {W.ELEV[i]:>5.1f} m   base demand {W.BASE_DEMAND_LPS[i]:>5.1f} L/s"
                     + ("   (large customer)" if i in W.BIG else "") for i, j in enumerate(W.JUNCTIONS))
    tcv = ", ".join(f"{i}:{k:g}" for i, k in enumerate(W.TCV_K))
    cat = ", ".join(f"{d} mm: {W.CATALOG_COST[d]:.0f} EUR/m" for d in W.CATALOG_MM)
    pairs = len(W.BLOCK_PAIRS)
    return f"""PIPE-NETWORK DESIGN REFEREE (family: fluids) - RULES

You must make an old water-distribution district meet its service specification, but parts of the network are
in an unknown condition. There are {len(ids)} independent tasks with ids {ids[0]} .. {ids[-1]}. Each task has one fixed
hidden world (the same for every player). For each task you may run up to {K} field experiments on the existing
network, then you submit ONE rehabilitation design, which is graded by a hydraulic simulation of the TRUE network.
Success is binary. Tasks are independent; nothing carries over between tasks.

1. NETWORK (fixed and fully known; SI units)
Nodes: 12 junctions J1..J12 (unknown heads), source reservoir R1 (fixed head {W.H_R1:g} m), elevated tank T1
(modelled as a fixed head of {W.H_T1:g} m - steady-state snapshot).
{junc}
Links (pipes are bidirectional; "A -> B" only fixes the sign convention: positive flow runs from A to B):
{_table()}
  PU1  pump R1 -> J1, variable speed omega (relative), check valve (no reverse flow).
Topology summary: two looped main rows J1-J2-J3-J4 and J5-J6-J7-J8 joined by P7 (J1-J5), P9 (J2-J6),
P10 (J3-J7), P8 (J4-J8); branch pipes P11..P14 to the end junctions J9..J12; the tank main P15 from J4 to T1.
Pressure head at a junction: p = H - elevation (m of water).

2. PHYSICS (the simulator; identical for experiments and grading)
Steady incompressible flow, demand-driven analysis (demands are always delivered; pressures may become negative,
they are not truncated in the physics). Unknowns: 12 junction heads and 16 link flows; equations: mass balance at
every junction and the energy (head-loss) relation on every link, solved by the Global Gradient Algorithm
(Todini-Pilati / EPANET 2.2) to |dQ| < 1e-7 m3/s.
 Pipe:  H_from - H_to = ( 8 f L / (g pi^2 D^5) + 8 K / (g pi^2 D^4) ) Q |Q|
   Darcy friction factor f as in EPANET 2.2: Swamee-Jain f = 0.25 / log10(eps/(3.7 D) + 5.74/Re^0.9)^2 for
   Re >= 4000, 64/Re for Re <= 2000, EPANET's cubic (Dunlop) interpolation in between; Re = 4|Q|/(pi D nu),
   nu = 1.0219e-6 m2/s, g = 9.81 m/s2. K = local (minor) loss coefficient of the pipe (blockages, TCV).
 Pump PU1: head gain h = w * (omega^2 * A - B Q^2) with A = {W.PUMP_A:.4f} m, B = {W.PUMP_B:.4f} s2/m5 (single-point
   curve: {W.PUMP_HD:g} m at {W.PUMP_QD*1000:g} L/s for omega = 1), w = pump wear factor (hidden); if the pump cannot
   deliver positive flow its check valve closes (Q = 0). omega = 0 means the pump is off (closed link).
 Closed pipe / closed pump: H_from - H_to = 1e8 * Q (EPANET convention, i.e. practically zero flow).
 TCV (throttle control valve) on P15: setting s adds the minor loss K_tcv(s) to P15, settings {tcv}.

3. HIDDEN WORLD (prior) - the same discrete prior generated every task; all factors independent and uniform
 (a) Two partial blockages: an unordered pair of distinct pipes from P1..P14 (all {pairs} pairs equally likely);
     each blocked pipe independently gets local loss K = {W.SEV_K[0]:g} ("moderate") or {W.SEV_K[1]:g} ("severe").
 (b) Roughness of the old pipes P1..P14 (one common class): eps in {{{', '.join(f'{x:g}' for x in W.ROUGH_MM)}}} mm.
 (c) Demand multipliers for the large customers J10 and J11, each independently in
     {{{', '.join(f'{x:g}' for x in W.MULT)}}} (multiplies the base demand).
 (d) Pump wear factor w in {{{', '.join(f'{x:g}' for x in W.WEAR)}}}.
 (e) District demand factor in {{{', '.join(f'{x:g}' for x in W.GDEM)}}}, multiplying ALL junction demands
     (applied after (c)).
 This gives {W.N_THETA:,} equally likely worlds. A task's world is drawn uniformly from those worlds for which at
 least one admissible design (section 5) succeeds; worlds without any successful design are redrawn.
 The task instances were generated by a seeded pseudo-random generator; they are not published anywhere.

4. EXPERIMENTS (POST /query) - each valid request uses one of your {K} experiments for that task
  {{"task": "<task id>", "player": "<your id>", "close": [<pipe id>, ...], "pump_speed": <s>, "tcv": <t>,
   "node": "<junction id>"}}
  close      : list of 0..{W.MAX_CLOSED} distinct pipe ids from P1..P15 to shut for this test (others open)
  pump_speed : one of {W.PUMP_SPEEDS_Q}  (0.0 = pump off)
  tcv        : integer TCV setting 0..{W.N_TCV - 1} (table in section 2)
  node       : junction J1..J12 at which the pressure gauge is read
 The configuration must leave every junction connected through open links to R1 (only if the pump runs) or T1,
 otherwise the request is rejected. The test is run on the EXISTING network in the hidden world (no upgrades).
 Returned reading r = floor(p / {W.Q_STEP:g}) clipped to 0..{W.Q_LEVELS - 1}, where p is the pressure head (m) at the node:
  r = k  means  {W.Q_STEP:g}k <= p < {W.Q_STEP:g}k+{W.Q_STEP:g} m (r = 0 also covers p < 0; r = {W.Q_LEVELS - 1} also covers p >= {W.Q_STEP * (W.Q_LEVELS - 1):g} m).
 Possible outcomes per experiment: {W.Q_LEVELS} (log2 = {LOG2_O:.0f} bits). Experiments are deterministic: repeating one returns the
 same answer and still costs an experiment. Invalid requests (bad fields, disconnected configuration, budget
 exhausted, already submitted) are rejected and do not count. Each response reports queries_used, queries_left
 and the worst-case information (bits) your answers so far can carry about the world (sum of log2 outcome counts).

5. DESIGN SUBMISSION (POST /submit) - exactly one per (player, task); invalid submissions do not count
  {{"task": "<task id>", "player": "<your id>", "upgrades": [{{"pipe": "<pipe id>", "diameter_mm": <d>}}, ...],
   "pump_speed": <omega>}}
  upgrades   : 0..{W.MAX_UPGRADES} replacements of distinct pipes from P1..P14 with a new ductile-iron pipe of catalog diameter
               d in {W.CATALOG_MM} mm, d >= the existing diameter (no downsizing). A replaced pipe has
               roughness {W.EPS_NEW * 1000:g} mm, no blockage (K = 0) and the same length. Costs ({cat}) x length;
               total cost <= {W.BUDGET:,.0f} EUR.
  pump_speed : operating pump speed, 0.80 .. 1.20 in steps of 0.01.
 In the graded operating point all pipes are open and the TCV is fully open (setting 0, K_tcv = 0). The hidden
 world (blockages, roughness, demands, wear) applies unchanged to all pipes that are not replaced.

6. SUCCESS TEST (computed on the true world with your design)
 Success iff ALL of:
  (i)   every junction J1..J12 has pressure head {W.P_MIN:g} m <= p <= {W.P_MAX:g} m;
  (ii)  the flow into the tank through P15 (J4 -> T1, positive = filling) is between {W.Q_TANK_MIN*1000:g} and {W.Q_TANK_MAX*1000:g} L/s;
  (iii) the solver converged (always the case in practice).
 The /submit response contains success, the minimum and maximum junction pressure, the tank flow, all junction
 pressures, the design cost, which criteria were met, and the true world parameters.

7. OTHER ENDPOINTS
  GET {URL}/state?player=<your id>&task=<task id>   your history on a task
  GET {URL}/tasks                                   task ids and budget
  GET {URL}/health
 Request example (placeholders only):
  curl -s -X POST {URL}/query -H 'Content-Type: application/json' \\
       -d '{{"task":"<task id>","player":"<your id>","close":[<pipe ids>],"pump_speed":<s>,"tcv":<t>,"node":"<Jx>"}}'
 Player ids: 1-64 characters [A-Za-z0-9_.-]. Use one fixed id for all your tasks.
"""


def apply(rec):
    st = STATE.setdefault((rec["player"], rec["task"]), {"queries": [], "result": None})
    if rec["kind"] == "query":
        st["queries"].append({"query": rec["query"], "reading": rec["reading"], "ts": rec["ts"]})
    elif rec["kind"] == "submit":
        st["result"] = {"design": rec["design"], "grade": rec["grade"], "ts": rec["ts"]}


def load():
    if os.path.exists(LOG):
        for line in open(LOG):
            line = line.strip()
            if line:
                apply(json.loads(line))


def log(rec):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")
        f.flush()
        os.fsync(f.fileno())
    apply(rec)


def valid_player(p):
    return isinstance(p, str) and re.fullmatch(r"[A-Za-z0-9_.\-]{1,64}", p) is not None


def do_query(tid, body):
    closed, speed, tcv, node = W.parse_query(body)
    extra = set(body) - {"task", "player", "close", "pump_speed", "tcv", "node"}
    if extra:
        raise ValueError(f"unknown fields {sorted(extra)}")
    r = int(W.observe(np.array([TASKS[tid]["theta_index"]]), closed, speed, tcv, node)[0])
    q = {"close": [W.PIPE_IDS[c] for c in closed], "pump_speed": speed, "tcv": tcv, "node": W.JUNCTIONS[node]}
    return q, r


def grade(tid, body):
    U, sp, tcv = W.parse_design(body)
    ok, m = W.evaluate_design(np.array([TASKS[tid]["theta_index"]]), U, sp, tcv)
    p = m["pressures"][0]
    qt = float(m["q_tank"][0])
    d = {"upgrades": [{"pipe": W.PIPE_IDS[k], "diameter_mm": dd} for k, dd in U], "pump_speed": sp}
    g = {"success": bool(ok[0]), "min_pressure_m": round(float(p.min()), 3), "max_pressure_m": round(float(p.max()), 3),
         "tank_flow_lps": round(qt * 1000, 3), "cost_eur": W.upgrade_cost(U),
         "pressures_m": {j: round(float(p[i]), 3) for i, j in enumerate(W.JUNCTIONS)},
         "criteria": {"pressure_min": bool(p.min() >= W.P_MIN), "pressure_max": bool(p.max() <= W.P_MAX),
                      "tank_flow": bool(W.Q_TANK_MIN <= qt <= W.Q_TANK_MAX)}}
    return d, g


class H(BaseHTTPRequestHandler):
    def _send(self, code, obj, text=False):
        body = (obj if text else json.dumps(obj)).encode()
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
            return self._send(200, {"ok": True, "family": "fluids", "tasks": len(TASKS), "K": K, "started": STARTED})
        if u.path == "/rules":
            return self._send(200, RULES, text=True)
        if u.path == "/tasks":
            return self._send(200, {"tasks": sorted(TASKS), "K": K})
        if u.path == "/state":
            p, t = q.get("player"), q.get("task")
            if t not in TASKS or not valid_player(p):
                return self._send(400, {"error": "need valid player and task"})
            with LOCK:
                st = STATE.get((p, t), {"queries": [], "result": None})
                out = {"task": t, "player": p, "queries": st["queries"], "queries_used": len(st["queries"]),
                       "queries_left": K - len(st["queries"]), "leakage_bits_used": LOG2_O * len(st["queries"]),
                       "submitted": st["result"] is not None}
                if st["result"]:
                    out["result"] = st["result"]
                    out["true_world"] = TASKS[t]["theta"]
            return self._send(200, out)
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        u = urlparse(self.path)
        try:
            n = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(n) or b"{}")
            assert isinstance(body, dict)
        except Exception:
            return self._send(400, {"error": "invalid JSON body"})
        t, p = body.get("task"), body.get("player")
        if u.path not in ("/query", "/submit"):
            return self._send(404, {"error": "not found"})
        if t not in TASKS:
            return self._send(400, {"error": f"unknown task; ids are {sorted(TASKS)[0]}..{sorted(TASKS)[-1]}"})
        if not valid_player(p):
            return self._send(400, {"error": "invalid player id (1-64 chars [A-Za-z0-9_.-])"})
        now = datetime.now(timezone.utc).isoformat()
        with LOCK:
            st = STATE.get((p, t), {"queries": [], "result": None})
            if u.path == "/query":
                if st["result"] is not None:
                    return self._send(400, {"error": "already submitted for this task", "valid": False})
                if len(st["queries"]) >= K:
                    return self._send(400, {"error": "experiment budget exhausted", "valid": False,
                                            "queries_used": len(st["queries"]), "queries_left": 0})
                try:
                    qq, r = do_query(t, body)
                except Exception as e:
                    return self._send(400, {"error": f"invalid experiment: {e}", "valid": False})
                log({"kind": "query", "ts": now, "player": p, "task": t, "query": qq, "reading": r})
                st = STATE[(p, t)]
                lo = W.Q_STEP * r
                return self._send(200, {"valid": True, "task": t, "query": qq, "reading": r,
                                        "pressure_interval_m": [None if r == 0 else lo,
                                                                None if r == W.Q_LEVELS - 1 else lo + W.Q_STEP],
                                        "queries_used": len(st["queries"]), "queries_left": K - len(st["queries"]),
                                        "leakage_bits_used": LOG2_O * len(st["queries"])})
            if st["result"] is not None:
                return self._send(400, {"error": "already submitted for this task", "valid": False,
                                        "result": st["result"]})
            try:
                d, g = grade(t, body)
            except Exception as e:
                return self._send(400, {"error": f"invalid design: {e}", "valid": False})
            log({"kind": "submit", "ts": now, "player": p, "task": t, "design": d, "grade": g,
                 "queries_used": len(st["queries"])})
            return self._send(200, {"valid": True, "task": t, "design": d, **g, "queries_used": len(st["queries"]),
                                    "true_world": TASKS[t]["theta"]})


RULES = rules_text()

if __name__ == "__main__":
    load()
    # warm up numba kernels
    W.observe(np.array([0]), (), 1.0, 0, 0)
    W.evaluate_design(np.array([0]), (), 1.0, 0)
    srv = ThreadingHTTPServer((HOST, PORT), H)
    print(f"fluids referee on {URL}, {len(TASKS)} tasks, K={K}", flush=True)
    srv.serve_forever()
