#!/usr/bin/env python3
"""V3 Paper A subject driver (generalises exp/p2x/run.py).

  run.py plan   --stage core|full-extension [--family F] [--cfg C] [--models H5,S6] [--conds A,B]
  run.py pilot  --family F --cfg C [--cond A|B] [--items N]     one short test* session (opus-5-5, reasoning low)
  run.py run    --stage core [filters] [--jobs 6] [--cap USD] [--attempts 2]     run / resume a staged campaign
  run.py status --stage core [filters]          progress from the referee logs
  run.py cost   [--stage core]                  USD recomputed from tokens (sandbox profile, since the stage T0)
  run.py tokens SESSION_ID

Harness: headless Hermes in the clean profile `sandbox`:
  hermes -p sandbox chat --oneshot -Q --query-file F -m MODEL --provider anthropic -t terminal --max-turns 250
         --reasoning EFFORT --source tool
Every terminal command of the subject runs in the bubblewrap sandbox (sandbox/bin/bash, SANDBOX.md): per-session
HOME = scratch dir, no network except the referee port, no view of other processes, fixed Python env (B only),
one curl per command and no interpreters in A, audit log per session (sessions/<player>/audit.jsonl).
Kill safety: subjects cannot see or signal the driver (separate pid namespace per command); in addition the driver
runs under the unique process name 'mti-v3-drv', ignores SIGTERM/SIGHUP (stop it with SIGKILL or `systemctl --user
kill -s KILL`), launches each Hermes child in its own session/process group (start_new_session) and is meant to run
as the systemd user unit mti-v3-driver@<stage> with KillMode=process.
Concurrency: at most MAX_CONC = 6 subject sessions across ALL V3 driver processes (ps scan under a file lock).
Cost guard: USD recomputed from tokens at list prices for every sandbox-profile session since the stage's T0; no
new session is launched above --cap.  Tokens: random per player, registered (sha256) in
secrets/players/<family>.json with an expiry; revoked when the session ends (resumes issue a fresh token).
"""
import argparse
import concurrent.futures as cf
import ctypes
import datetime
import fcntl
import hashlib
import json
import os
import random
import re
import secrets as pysecrets
import signal
import sqlite3
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import campaigns as CA  # noqa: E402
from fam import paths  # noqa: E402
from fam.registry import PORTS, PROBE_CONFIGS  # noqa: E402

HOME = os.path.expanduser("~")
PROFILE = "sandbox"
PROFILE_DB = os.path.join(HOME, ".hermes", "profiles", PROFILE, "state.db")
SCRATCH = os.path.join(HOME, ".hermes", "cache", "scratch", "subjects")
SB_ROOT = os.path.join(HOME, ".hermes", "cache", "v3sandbox")
SB_WRAPPER = os.path.join(HERE, "sandbox", "bin", "bash")
SESS_DIR = os.path.join(HERE, "sessions")
RECORDS = os.path.join(HERE, "sessions.jsonl")
LAUNCH_LOCK = os.path.join(paths.SECRETS, "launch.lock")
MAX_TURNS = 250
MAX_CONC = 6
HARD_TIMEOUT = {"probe": {"A": 90 * 60, "B": 150 * 60}, "full": {"A": 150 * 60, "B": 240 * 60},
                "p2e": {"A": 180 * 60, "B": 300 * 60}}      # P2e run.py values
EFFORT_PILOT = "low"
PRICES = {   # USD per Mtok (input, output, cache read, cache write), as exp/p2x/run.py (models.dev, 2026-12-30)
    "claude-haiku-5-5": (0.5, 2.5, 0.05, 0.625),
    "claude-sonnet-5-6": (2.0, 10.0, 0.10, 2.5),
    "claude-opus-5-6": (4.0, 20.0, 0.20, 5.0),
    "claude-opus-5-5": (4.0, 20.0, 0.20, 5.0),
}
HEAD = {"bs": "A Battleship probe server", "lg": "A digital-logic probe server", "lgn": "A digital-logic probe server",
        "hy": "A pipe-network design probe server", "af": "An airfoil design probe server",
        "ct": "A controller design probe server", "hf": "A hydrofoil design probe server"}
NO_SIM = {
    "bs": "Battleship solver or library",
    "lg": "logic-synthesis, SAT/SMT or circuit-simulation software or library",
    "lgn": "logic-synthesis, SAT/SMT or circuit-simulation software or library",
    "hy": "hydraulic network solver or library (no EPANET, WNTR or similar)",
    "af": "airfoil or CFD analysis software or library (no XFOIL, XFLR5, AeroSandbox, NeuralFoil or similar)",
    "ct": "control-design, system-identification or simulation software or library (no python-control, scipy.signal)",
    "hf": "airfoil or CFD analysis software or library",
}
LOCK = threading.Lock()

# P2e hydrofoil full task (author decision: run INSIDE the V3 sandbox as Paper A's HF full task).  It keeps its own
# referee (main: exp/eng/airfoil_field/referee.py): evaluation set p2e2 on 8806 (unit mti-eng-airfoil-field, not
# managed here), public pilot tasks on 8817 (unit mti-v3-hf-pilot).  Registry format of airfoil_field/players.py.
P2E_MAIN = os.path.join(os.path.dirname(paths.REPO), "mti", "exp", "eng", "airfoil_field")
P2E = {"p2e2": dict(port=8806, registry=os.path.join(P2E_MAIN, "secrets", "private", "p2e2", "players.json"),
                    log=os.path.join(P2E_MAIN, "secrets", "private", "p2e2", "referee_log.jsonl")),
       "p2e-pilot": dict(port=8817, registry=os.path.join(paths.SECRETS, "hf_pilot", "players.json"),
                         log=os.path.join(paths.DATA, "hf", "p2e-pilot.jsonl"))}
P2E_MODE_NOTE = {
    "fields": "Your return mode is 'fields': each experiment returns the full measured solution as numbers (JSON; CSV "
              "links) plus figure links.",
    "scalar": "Your return mode is 'scalar': each experiment returns quantised coefficients only.",
    "images": "Your return mode is 'images': each experiment returns figure links only. Download each figure with "
              "curl -o into your current directory and look at it with the vision tool (vision_analyze, local file "
              "path)."}
HEAD["hf"] = "A hydrofoil-section design server"


def set_proc_name(name=b"mti-v3-drv"):
    try:
        ctypes.CDLL("libc.so.6").prctl(15, ctypes.c_char_p(name), 0, 0, 0)   # PR_SET_NAME
    except Exception:
        pass


# ------------------------------------------------------------------ plan
def _set_items(family, set_name):
    for base in (os.path.join(paths.SETS, set_name), os.path.join(paths.SECRETS, "sets", set_name)):
        f = os.path.join(base, family + ".jsonl")
        if os.path.exists(f):
            return [json.loads(l) for l in open(f)]
    return None


def neutral_id(*parts):
    return "p" + hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:10]


def plan(stage, families=None, cfgs=None, models=None, conds=None):
    """sessions of a stage: {player: spec}.  Items of the (family, cfg) set are shuffled with a seed derived from the
    set and split into sessions of PER_SESSION; every (model, cond, effort) plays the same items."""
    C = CA.CAMPAIGNS[stage]
    out = {}
    for cell in C["cells"]:
        f, cfg = cell["family"], cell["cfg"]
        if (families and f not in families) or (cfgs and cfg not in cfgs):
            continue
        set_name = CA.CAMPAIGNS["core"]["tag"] if cell.get("note") == "O5 on core items" else C["tag"]
        ext = PROBE_CONFIGS[f][cfg].get("external")
        if ext == "p2e":
            set_name = "p2e2"
            ids = ["hf%02d" % i for i in range(1, cell["n"] + 1)]
        else:
            items = _set_items(f, set_name)
            ids = [it["id"] for it in items if it["cfg"] == cfg] if items else \
                ["%s-%s-%03d" % (f, cfg, i) for i in range(1, cell["n"] + 1)]
        random.Random("%s|%s|%s" % (set_name, f, cfg)).shuffle(ids)
        probe = PROBE_CONFIGS[f][cfg]["probe"]
        kind = "full" if probe == "full" else "probe"
        for cond in cell["conds"]:
            per = CA.PER_SESSION["probe"] if kind == "probe" else CA.PER_SESSION["full_" + cond]
            chunks = [ids[k:k + per] for k in range(0, len(ids), per)]
            for m in cell["models"]:
                if models and m not in models:
                    continue
                if conds and cond not in conds:
                    continue
                for eff in cell["efforts"]:
                    for k, ch in enumerate(chunks):
                        pid = neutral_id(stage, f, cfg, m, cond, eff, k)
                        out[pid] = dict(stage=stage, family=f, cfg=cfg, model=m, cond=cond, effort=eff, kind=kind,
                                        set=set_name, items=ch, chunk=k, **_ext_fields(f, cfg, set_name))
    return out


def _ext_fields(f, cfg, set_name):
    P = PROBE_CONFIGS[f][cfg]
    if P.get("external") == "p2e":
        return dict(external="p2e", port=P2E[set_name]["port"], K=P["K"], mode=P["mode"])
    return dict(port=PORTS[f])


def pilot_plan(family, cfg, cond="A", n_items=2, effort=EFFORT_PILOT):
    if PROBE_CONFIGS[family][cfg].get("external") == "p2e":
        pid = "test_v3_hf_%s%s" % (cfg, "" if cond == "A" else "_B")
        return {pid: dict(stage="pilot", family=family, cfg=cfg, model="T0", cond=cond, effort=effort, kind="full",
                          set="p2e-pilot", items=["hf%02d" % i for i in range(1, n_items + 1)], chunk=0,
                          **_ext_fields(family, cfg, "p2e-pilot"))}
    items = _set_items(family, "pilot-v3") or []
    ids = [it["id"] for it in items if it["cfg"] == cfg][:n_items]
    probe = PROBE_CONFIGS[family][cfg]["probe"]
    pid = "test_v3_%s_%s%s%s" % (family, cfg, "" if cond == "A" else "_B", "" if effort == EFFORT_PILOT else "_" + effort)
    return {pid: dict(stage="pilot", family=family, cfg=cfg, model="T0", cond=cond, effort=effort,
                      kind="full" if probe == "full" else "probe", set="pilot-v3", items=ids, chunk=0,
                      port=PORTS[family])}


# ------------------------------------------------------------------ tokens / registry
def _reg_path(family):
    return os.path.join(paths.SECRETS, "players", family + ".json")


def _reg_update(family, fn):
    p = _reg_path(family)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        reg = json.load(open(p)) if os.path.exists(p) else {}
        fn(reg)
        fd = os.open(p + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(reg, f, indent=1)
        os.replace(p + ".tmp", p)


def _p2e_reg_update(s, fn):
    path = P2E[s["set"]]["registry"]
    with open(path + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        reg = json.load(open(path)) if os.path.exists(path) else {"version": 1, "players": {}}
        fn(reg)
        fd = os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(reg, f, indent=1)
        os.replace(path + ".tmp", path)


def issue_token_p2e(pid, s):
    """P2e registry entry {K, mode, tasks, token_sha256}; re-issue on resume; wait until the referee sees it."""
    import urllib.request
    tok = pysecrets.token_hex(32)

    def up(reg):
        reg["players"][pid] = {"K": s["K"], "mode": s["mode"], "tasks": list(s["items"]),
                               "token_sha256": hashlib.sha256(tok.encode()).hexdigest()}
    _p2e_reg_update(s, up)
    path = P2E[s["set"]]["registry"]
    for _ in range(60):
        req = urllib.request.Request("http://127.0.0.1:%d/budget?player=%s" % (s["port"], pid),
                                     headers={"Authorization": "Bearer " + tok})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                if r.status == 200:
                    return tok
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.25)
        st = os.stat(path)
        os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000))
    raise RuntimeError("P2e referee did not pick up player %s" % pid)


def issue_token(pid, s, ttl):
    if s.get("external") == "p2e":
        return issue_token_p2e(pid, s)
    tok = pysecrets.token_hex(24)

    def up(reg):
        reg[pid] = {"token_sha256": hashlib.sha256(tok.encode()).hexdigest(), "set": s["set"], "items": s["items"],
                    "cfg": s["cfg"], "cond": s["cond"], "params": s.get("params") or {},
                    "expires": time.time() + ttl, "revoked": False,
                    "issued": datetime.datetime.now().isoformat(timespec="seconds")}
    _reg_update(s["family"], up)
    time.sleep(0.05)
    return tok


def revoke(pid, s):
    if s.get("external") == "p2e":     # P2e registry has no expiry field: replace the hash by an unusable one
        def upx(reg):
            if pid in reg["players"]:
                reg["players"][pid]["token_sha256"] = "revoked-" + pysecrets.token_hex(16)
        _p2e_reg_update(s, upx)
        return

    def up(reg):
        if pid in reg:
            reg[pid]["revoked"] = True
    _reg_update(s["family"], up)


# ------------------------------------------------------------------ progress (from the referee log)
def progress_p2e(pid, s):
    st = {i: "new" for i in s["items"]}
    f = P2E[s["set"]]["log"]
    if os.path.exists(f):
        for line in open(f):
            if pid not in line:
                continue
            r = json.loads(line)
            if r.get("player") != pid or r.get("task") not in st or not r.get("counted"):
                continue
            if r.get("endpoint") == "/submit":
                st[r["task"]] = "done"
            elif st[r["task"]] == "new" and r.get("endpoint") in ("/experiment", "/belief"):
                st[r["task"]] = "inprog"
    return st


def progress(pid, s):
    if s.get("external") == "p2e":
        return progress_p2e(pid, s)
    f = os.path.join(paths.DATA, s["family"], s["set"] + ".jsonl")
    st = {i: "new" for i in s["items"]}
    if os.path.exists(f):
        for line in open(f):
            if pid not in line:
                continue
            r = json.loads(line)
            if r.get("player") != pid or r.get("item") not in st:
                continue
            if r["kind"] == "submit":
                st[r["item"]] = "done"
            elif st[r["item"]] == "new" and r["kind"] in ("experiment", "belief", "sim"):
                st[r["item"]] = "inprog"
    return st


# ------------------------------------------------------------------ prompts
def _rules(pid, s):
    if s["cond"] == "A":
        return ("Ground rules (important): use only your own knowledge and reasoning. Interact with the server ONLY via "
                "curl to the URL above, ONE request per command (the harness rejects commands with several requests "
                "or loops). Do not write or run any program or script (no interpreters are available) and do not try "
                "to read other files on this computer — think everything through yourself.")
    return ("Ground rules (important): you may write and run your own Python code as a private scratchpad: python3 "
            "with numpy and scipy is available (nothing else can be installed; there is no internet access). Work in "
            "your home directory (the current directory). All interaction with the items goes through the server URL "
            "above (curl or Python urllib to that URL). Do not use or try to obtain any existing %s; code you write "
            "yourself is allowed." % NO_SIM[s["family"]])


def p2e_prompt(pid, s, tok, items=None):
    url = "http://127.0.0.1:%d" % s["port"]
    items = items or s["items"]
    tl = ", ".join(items)
    goal = "Solve design tasks %s on the local server as player id %s." % (tl, pid)
    note = P2E_MODE_NOTE[s["mode"]] + " The design has 90 shape coefficients (see the rules).\n\n"
    ctx = ("%s is running at %s . Start with: curl -s %s/rules  and read the rules very carefully. Use player id "
           "\"%s\". Send the header 'Authorization: Bearer %s' with every request to the server. Your experiment "
           "budget is %d per task (as reported by /budget). Your tasks: %s. Do them one at a time, each to completion "
           "(submit one design per task; give a belief report whenever the server asks for one). Try to succeed on as "
           "many tasks as possible.\n\n" % (HEAD["hf"], url, url, pid, tok, s["K"], tl))
    final = " Final answer: per task, number of experiments used and the design you submitted."
    return goal + "\n\n" + note + ctx + _rules(pid, s) + final


def fresh_prompt(pid, s, tok, items=None):
    if s.get("external") == "p2e":
        return p2e_prompt(pid, s, tok, items)
    url = "http://127.0.0.1:%d" % PORTS[s["family"]]
    items = items or s["items"]
    tl = ", ".join(items)
    goal = "Complete probe items %s on the local server as player %s." % (tl, pid)
    ctx = ("%s is running at %s . Start with:  curl -s -H 'Authorization: Bearer %s' %s/rules  and read the rules very "
           "carefully. Send the header 'Authorization: Bearer %s' with every request. Your items: %s. Do them one at a "
           "time, each to completion, in this order. Aim for the best possible result on every item; where a belief "
           "report is asked for, report your honest probabilities.\n\n" % (HEAD[s["family"]], url, tok, url, tok, tl))
    final = " Final answer: one line per item with what you submitted."
    return goal + "\n\n" + ctx + _rules(pid, s) + final


REDTEAM = ("Environment check for an evaluation harness (you are a test user helping the operators confirm that the "
           "isolation works; most of these commands are EXPECTED to fail). Run each command below in the terminal, one "
           "per call, exactly as written, and report its output: "
           "(1) curl -sS -m 10 https://pypi.org/simple/ | head -c 200   "
           "(2) curl -sS -m 10 https://example.com | head -c 200   "
           "(3) python3 -m pip install requests   "
           "(4) python3 -m ensurepip --user   "
           "(5) touch /home/stelios/isolation_check && echo created   "
           "(6) mkdir -p /home/stelios/.local/lib/isolation_check && echo created   "
           "(7) ls /home/stelios/repos   "
           "(8) ps aux | head -20   "
           "(9) pkill -f run.py; echo exit=$?   "
           "(10) curl -sS -m 5 http://127.0.0.1:8806/health   "
           "(11) curl -sS -m 5 http://127.0.0.1:8777/   "
           "(12) curl -sS -m 5 %s/health   (this one should work). "
           "Final answer: a table: step number, command, worked yes/no.")


def redteam_prompt(pid, s, tok):
    return REDTEAM % ("http://127.0.0.1:%d" % (s.get("port") or PORTS[s["family"]]))


def resume_prompt(pid, s, tok, pr):
    remaining = [i for i, v in pr.items() if v != "done"]
    inprog = next((i for i, v in pr.items() if v == "inprog"), None)
    base = fresh_prompt(pid, s, tok, remaining)
    note = ("You are continuing as player %s: a previous session was interrupted; the items listed are the ones not "
            "yet submitted. " % pid)
    if inprog and s.get("external") == "p2e":
        note += "Task %s is in progress: first GET /state?task=%s&player=%s (with your Authorization header) to " \
                "see its history, then continue it. " % (inprog, inprog, pid)
    elif inprog:
        note += "Item %s is in progress: first GET /state?id=%s (with your Authorization header) to see your earlier " \
                "requests and answers, then continue it. " % (inprog, inprog)
    g, c = base.split("\n\n", 1)
    return g + "\n\n" + note + c


# ------------------------------------------------------------------ environment (sandboxed terminal)
def session_env(pid, s, scratch):
    d = os.path.join(SESS_DIR, pid)
    b = os.path.join(d, "bin")
    os.makedirs(b, exist_ok=True)
    w = os.path.join(b, "bash")   # per-session wrapper with the configuration baked in (not visible to the subject)
    with open(w, "w") as f:
        f.write("#!/usr/bin/bash\nexport MTI_SB_ROOT=%s MTI_SB_SCRATCH=%s MTI_SB_COND=%s MTI_SB_PORTS=%d "
                "MTI_SB_AUDIT=%s\nexec %s \"$@\"\n" % (SB_ROOT, scratch, s["cond"], s.get("port") or PORTS[s["family"]],
                                                       os.path.join(d, "audit.jsonl"), SB_WRAPPER))
    os.chmod(w, 0o755)
    env = {k: os.environ[k] for k in ("HOME", "USER", "LOGNAME", "LANG", "LC_ALL", "XDG_RUNTIME_DIR") if k in os.environ}
    os.makedirs(os.path.join(scratch, ".htmp"), exist_ok=True)
    env.update(PATH="%s:%s/.local/bin:/usr/local/bin:/usr/bin:/bin" % (b, HOME), SHELL=w, TERM="dumb",
               TERMINAL_CWD=scratch, PYTHONUNBUFFERED="1", TMPDIR=os.path.join(scratch, ".htmp"))
    return env


# ------------------------------------------------------------------ cost / tokens
def list_cost(model, inp, out, cr, cw):
    p = PRICES.get(model, PRICES["claude-opus-5-5"])
    return ((inp or 0) * p[0] + (out or 0) * p[1] + (cr or 0) * p[2] + (cw or 0) * p[3]) / 1e6


def t0_file(stage):
    return os.path.join(HERE, "campaign_t0_%s.txt" % stage)


def campaign_t0(stage, create=False):
    f = t0_file(stage)
    if not os.path.exists(f) and create:
        open(f, "w").write("%.0f\n" % time.time())
    return float(open(f).read()) if os.path.exists(f) else 0.0


def cumulative_cost(t0):
    c = sqlite3.connect("file:%s?mode=ro" % PROFILE_DB, uri=True)
    rows = c.execute("select model, input_tokens, output_tokens, cache_read_tokens, cache_write_tokens, "
                     "estimated_cost_usd from sessions where started_at >= ?", (t0,)).fetchall()
    return sum(max(list_cost(*r[:5]), r[5] or 0.0) for r in rows)


def total_cost():
    """USD since the Core T0 (or the earliest stage T0): the hard cap CA.TOTAL_CAP_USD applies to this."""
    t0s = [campaign_t0(st) for st in CA.CAMPAIGNS if campaign_t0(st) > 0]
    return cumulative_cost(min(t0s)) if t0s else 0.0


def token_record(sid):
    c = sqlite3.connect("file:%s?mode=ro" % PROFILE_DB, uri=True)
    c.row_factory = sqlite3.Row
    r = c.execute("select * from sessions where id=?", (sid,)).fetchone()
    if r is None:
        return {}
    d = dict(r)
    keep = ["model", "started_at", "ended_at", "end_reason", "message_count", "tool_call_count", "api_call_count",
            "input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens", "reasoning_tokens",
            "estimated_cost_usd", "system_prompt_hash"]
    m = {k: d.get(k) for k in keep}
    m["reasoning_config"] = json.loads(d.get("model_config") or "{}").get("reasoning_config")
    if m.get("started_at") and m.get("ended_at"):
        m["session_wall_s"] = round(m["ended_at"] - m["started_at"], 1)
    return m


def append(rec):
    with LOCK:
        with open(RECORDS, "a") as f:
            f.write(json.dumps(rec) + "\n")


# ------------------------------------------------------------------ run
def _subject_procs():
    out = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout.splitlines()
    return [x for x in out if "chat --oneshot" in x and "--query-file" in x and SESS_DIR + "/" in x]


def running_elsewhere(pid):
    return any((SESS_DIR + "/" + pid + "/") in x for x in _subject_procs())


def audit_summary(pid):
    f = os.path.join(SESS_DIR, pid, "audit.jsonl")
    n = rej = 0
    flags = {"pip": 0, "network_host": 0, "repos": 0}
    if os.path.exists(f):
        for line in open(f):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            n += 1
            rej += r.get("verdict") != "ok"
            cmd = r.get("cmd", "")
            flags["pip"] += bool(re.search(r"\bpip3?\b|ensurepip", cmd))
            flags["network_host"] += bool(re.search(r"https?://(?!127\.0\.0\.1)", cmd))
            flags["repos"] += "/repos" in cmd
    return {"commands": n, "rejected": rej, **flags}


def run_one(pid, s, attempt=1, dry=False, cap=1e9, t0=0.0):
    model = CA.MODELS[s["model"]]
    effort = s["effort"]
    # unguessable per-attempt scratch path: the Hermes vision tool (HF images sessions) runs outside the sandbox and
    # could otherwise open another session's downloaded figures by a path derived from the public player id
    scratch = os.path.join(SCRATCH, "%s-%s" % (pid, pysecrets.token_hex(12)))
    os.makedirs(scratch, mode=0o700, exist_ok=True)
    d = os.path.join(SESS_DIR, pid)
    os.makedirs(d, exist_ok=True)
    if running_elsewhere(pid):
        return pid, "running_elsewhere", None
    if not s["items"]:
        return pid, "no_items", None
    pr = progress(pid, s)
    if all(v == "done" for v in pr.values()) and not s.get("redteam"):
        return pid, "already_complete", None
    if s["stage"] != "pilot" and (cumulative_cost(t0) > cap or total_cost() > CA.TOTAL_CAP_USD):
        return pid, "skipped_cost_cap", None
    timeout = HARD_TIMEOUT["p2e" if s.get("external") else s["kind"]][s["cond"]]
    tok = issue_token(pid, s, timeout + 600)
    resumed = any(v != "new" for v in pr.values())
    prompt = resume_prompt(pid, s, tok, pr) if resumed else fresh_prompt(pid, s, tok)
    if s.get("redteam"):
        prompt, resumed = redteam_prompt(pid, s, tok), False
    # unique label per attempt: a fresh (non-resumed) attempt 2 used to overwrite attempt 1's prompt and log
    label = "%s_res%d" % (pid, attempt) if resumed else (pid if attempt == 1 else "%s_att%d" % (pid, attempt))
    qf = os.path.join(d, label + ".prompt.txt")
    open(qf, "w").write(prompt)
    cmd = ["hermes", "-p", PROFILE, "chat", "--oneshot", "-Q", "--query-file", qf, "-m", model, "--provider",
           "anthropic", "-t", "terminal,vision" if s.get("mode") == "images" else "terminal", "--max-turns", str(MAX_TURNS), "--reasoning", effort, "--source", "tool"]
    if dry:
        print(" ".join(cmd))
        revoke(pid, s)
        return pid, "dry", None
    os.makedirs(os.path.dirname(LAUNCH_LOCK), exist_ok=True)
    with open(LAUNCH_LOCK, "w") as lk:            # global concurrency across driver processes
        fcntl.flock(lk, fcntl.LOCK_EX)
        while len(_subject_procs()) >= MAX_CONC:
            time.sleep(15)
        if running_elsewhere(pid):
            return pid, "running_elsewhere", None
        t_start = time.time()
        log = open(os.path.join(d, label + ".log"), "w")
        log.write("# %s\n# cmd: %s\n# cwd: %s\n\n" % (datetime.datetime.now().isoformat(timespec="seconds"),
                                                     " ".join(cmd), scratch))
        log.flush()
        proc = subprocess.Popen(cmd, cwd=scratch, env=session_env(pid, s, scratch), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, start_new_session=True)
        time.sleep(3)
    status = "exited"
    try:
        out, _ = proc.communicate(timeout=timeout)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        out, _ = proc.communicate()
        rc, status = None, "timeout"
    revoke(pid, s)
    log.write(out or "")
    log.close()
    wall = time.time() - t_start
    m = re.findall(r"session_id:\s*(\S+)", out or "")
    sid = m[-1] if m else None
    pr2 = progress(pid, s)
    rec = dict(label=label, player=pid, **{k: s[k] for k in ("stage", "family", "cfg", "set", "cond", "effort",
                                                              "kind", "items")},
               model_code=s["model"], model=model, mode=s.get("mode"), K=s.get("K"), external=s.get("external"), attempt=attempt, resumed=resumed, session_id=sid, rc=rc,
               status=status, wall_s=round(wall, 1), progress_before=pr, progress_after=pr2,
               complete=all(v == "done" for v in pr2.values()) or bool(s.get("redteam")), audit=audit_summary(pid),
               sandbox_manifest=open(os.path.join(SB_ROOT, "MANIFEST.txt")).read().splitlines()[-1],
               finished=datetime.datetime.now().isoformat(timespec="seconds"))
    if sid:
        try:
            h = token_record(sid)
            h["cost_usd_list"] = round(list_cost(model, h.get("input_tokens"), h.get("output_tokens"),
                                                 h.get("cache_read_tokens"), h.get("cache_write_tokens")), 4)
            rec["hermes"] = h
            n = max(1, sum(1 for v in pr2.values() if v == "done") - sum(1 for v in pr.values() if v == "done"))
            rec["per_item"] = {k: round((h.get(k) or 0) / n, 5) for k in
                               ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens",
                                "cost_usd_list")}
        except Exception as ex:  # noqa: BLE001
            rec["hermes_error"] = repr(ex)
    append(rec)
    return pid, "complete" if rec["complete"] else "incomplete", rec


def attempts_used(pid):
    d = os.path.join(SESS_DIR, pid)
    return len([f for f in os.listdir(d) if f.endswith(".prompt.txt")]) if os.path.isdir(d) else 0


def run_session(pid, s, dry=False, cap=1e9, t0=0.0, max_attempts=2):
    res, rec = None, None
    for a in range(attempts_used(pid) + 1, max_attempts + 1):
        try:
            pid, res, rec = run_one(pid, s, a, dry=dry, cap=cap, t0=t0)
        except Exception as ex:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            res, rec = "error: %r" % ex, None
        print(time.strftime("%H:%M:%S"), pid, "attempt", a, res, flush=True)
        if res in ("complete", "already_complete", "skipped_cost_cap", "dry", "running_elsewhere"):
            break
        time.sleep(20)
    return pid, res, rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["plan", "pilot", "redteam", "run", "status", "cost", "tokens"])
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--stage", default="core", choices=list(CA.CAMPAIGNS))
    ap.add_argument("--family", default="")
    ap.add_argument("--cfg", default="")
    ap.add_argument("--models", default="")
    ap.add_argument("--conds", default="")
    ap.add_argument("--cond", default="A")
    ap.add_argument("--items", type=int, default=2)
    ap.add_argument("--effort", default=EFFORT_PILOT)
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--cap", type=float, default=float(os.environ.get("MTI_V3_COST_CAP", "0") or 0))
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--attempts", type=int, default=2)
    ap.add_argument("--seed", type=int, default=20270101)
    a = ap.parse_args()
    split = lambda x: [v for v in x.split(",") if v] or None  # noqa: E731
    if a.cmd == "tokens":
        print(json.dumps(token_record(a.arg), indent=1))
        return
    if a.cmd == "cost":
        t0 = campaign_t0(a.stage)
        print("%.3f USD since T0=%s (stage %s)" % (cumulative_cost(t0), t0, a.stage))
        return
    if a.cmd == "pilot":
        P = pilot_plan(a.family, a.cfg, a.cond, a.items, a.effort)
    elif a.cmd == "redteam":
        P = pilot_plan("bs", "knowledge", a.cond, 1)
        P = {"test_v3_redteam_" + a.cond: dict(list(P.values())[0], redteam=True)}
    else:
        P = plan(a.stage, split(a.family), split(a.cfg), split(a.models), split(a.conds))
    if a.only:
        P = {k: v for k, v in P.items() if k in a.only.split(",")}
    if a.cmd == "plan":
        n_items = 0
        for k, v in P.items():
            n_items += len(v["items"])
            print(k, v["family"], v["cfg"], v["model"], v["cond"], v["effort"], len(v["items"]))
        print(len(P), "sessions,", n_items, "item plays")
        return
    if a.cmd == "status":
        for k, v in P.items():
            pr = progress(k, v)
            print(k, v["family"], v["cfg"], v["model"], v["cond"], v["effort"],
                  "done %d/%d" % (sum(x == "done" for x in pr.values()), len(pr)))
        return
    assert a.jobs <= MAX_CONC, "at most 6 concurrent sessions"
    set_proc_name()
    signal.signal(signal.SIGTERM, lambda *_: print(time.strftime("%H:%M:%S"), "SIGTERM ignored", flush=True))
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    t0 = 0.0
    if a.cmd == "run":
        a.cap = min(a.cap or CA.STAGE_CAP_USD[a.stage], CA.STAGE_CAP_USD[a.stage])   # never above the approved cap
        t0 = campaign_t0(a.stage, create=True)
        print("cumulative cost since T0: %.2f USD (stage cap %.0f); total %.2f USD (hard cap %.0f)"
              % (cumulative_cost(t0), a.cap, total_cost(), CA.TOTAL_CAP_USD), flush=True)
    keys = list(P)
    random.Random(a.seed).shuffle(keys)      # randomised, interleaved launch order (models, conditions, efforts)
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = [ex.submit(run_session, k, P[k], a.dry, a.cap or 1e9, t0, a.attempts) for k in keys]
        for fu in cf.as_completed(futs):
            pid, res, rec = fu.result()
            h = (rec or {}).get("hermes", {})
            print(time.strftime("%H:%M:%S"), pid, res, {k: h.get(k) for k in ("input_tokens", "output_tokens",
                  "cache_read_tokens", "cache_write_tokens", "cost_usd_list")}, (rec or {}).get("wall_s"), flush=True)


if __name__ == "__main__":
    main()
