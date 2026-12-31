#!/usr/bin/env python3
"""Multi-model subject driver for the P2a-c hard tiers of the engineering families (generalises
exp/p3/multimodel/run.py; token logging as exp/p4/run_effort.py).

Families / referees (fresh private sets, token authentication; exp/p2x/PLAN.md, COMMITMENTS.md):
  logic       http://127.0.0.1:8801  set p2a   tiers a: K = 9 (binding ceiling)   b: K = 10
  noisy       http://127.0.0.1:8802  set p2an  logic with answer noise eps = 0.1;  tiers a: K = 24   b: K = 16
  control     http://127.0.0.1:8803  set p2b   tiers a: K = 3   b: K = 2
  hydraulics  http://127.0.0.1:8804  set p2c   tiers a: K = 4   b: K = 3
Conditions (P2 wording, exp/transcripts/prompts.json e1/e3, h1/h3, v1/v3):
  A  reasoning only, curl only, no programs;  5 tasks per session (4 sessions per cell; tool-call cap)
  B  private Python scratchpad, no existing simulation/analysis software;  10 tasks per session (2 per cell)
Model configs (all reasoning 'medium' via Hermes --reasoning; recorded per session):
  1 claude-haiku-4-5 (Hermes sends no thinking parameter to Haiku <= 4.5)   2 claude-haiku-5-5
  3 claude-sonnet-5-6   4 claude-opus-5-6   5 claude-opus-5-5          0 = pilot: claude-opus-5-5, low
Player ids (neutral): <F><config><tier><cond><k>, F in l/n/c/h (logic/noisy/control/hydraulics), e.g. c3aB2.
Pilot ids: test_p2x_<family> (excluded from every analysis by refauth.is_excluded).

Harness (as P3/P4): headless Hermes in the clean profile `sandbox`, scrubbed environment, cwd = own scratch dir,
  hermes -p sandbox chat --oneshot -Q --query-file F -m MODEL --provider anthropic -t terminal --max-turns 250
         --reasoning LEVEL --source tool
Tokens: each player gets a referee token with its tier budget K and its task list, issued through POST /admin/issue
(admin tokens in exp/p2x/secrets/<tag>_admin.txt; plaintext player tokens in exp/p2x/secrets/<tag>_tokens.json,
git-ignored).  The driver only GETs /state with the player's own token.

Usage:
  run.py plan  [--family F] [--tiers a,b] [--configs 1,2] [--conds A,B]
  run.py pilot --family F [--cond A]            one short test* session (1 task, tier a, opus-5-5 low)
  run.py run   [filters] [--only ID,..] [--jobs 6] [--cap USD]    run / resume (skips complete sessions; resumes
                incomplete ones with the same player id, up to --attempts (default 2: one resume); stops LAUNCHING when the cumulative cost
                of sandbox sessions since MTI_P2X_T0 exceeds --cap / MTI_P2X_COST_CAP)
  run.py status [filters]      referee progress of planned sessions
  run.py cost                  cumulative USD (sandbox sessions since MTI_P2X_T0)
  run.py tokens SESSION_ID     token record of a sandbox session
"""
import argparse
import concurrent.futures as cf
import datetime
import json
import os
import re
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
HOME = os.path.expanduser("~")
import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location("p3_multimodel_run", os.path.join(REPO, "exp", "p3", "multimodel", "run.py"))
P3 = _ilu.module_from_spec(_spec)   # P3 harness (clean env, profile, session_meta), loaded under a unique name
_spec.loader.exec_module(P3)

PROFILE = P3.PROFILE
PROFILE_DB = P3.PROFILE_DB
SCRATCH = P3.SCRATCH
SESS_DIR = os.path.join(HERE, "sessions")
RECORDS = os.path.join(HERE, "sessions.jsonl")
SECRETS = os.path.join(HERE, "secrets")
MAX_TURNS = 250
HARD_TIMEOUT = {"A": 150 * 60, "B": 240 * 60}
COST_CAP = float(os.environ.get("MTI_P2X_COST_CAP", "300"))   # ~2x the central estimate of the full plan
T0_FILE = os.path.join(HERE, "campaign_t0.txt")   # start of the campaign (epoch), written by the first `run`


def campaign_t0(create=False):
    """Epoch from which the cost guard counts sandbox sessions: MTI_P2X_T0 if set, else exp/p2x/campaign_t0.txt
    (created by the first `run`); without either, 0 (all sandbox history: maximally conservative)."""
    if os.environ.get("MTI_P2X_T0"):
        return float(os.environ["MTI_P2X_T0"])
    if not os.path.exists(T0_FILE) and create:
        open(T0_FILE, "w").write("%.0f\n" % time.time())
    return float(open(T0_FILE).read()) if os.path.exists(T0_FILE) else 0.0


T0 = campaign_t0()

FAMILIES = {
    "logic": dict(code="l", url="http://127.0.0.1:8801", tag="p2a", prefix="lg", tiers={"a": 9, "b": 10},
                  head="A black-box digital-logic design server", what="queries/experiments"),
    "noisy": dict(code="n", url="http://127.0.0.1:8802", tag="p2an", prefix="lg", tiers={"a": 24, "b": 16},
                  head="A black-box digital-logic design server", what="queries/experiments"),
    "control": dict(code="c", url="http://127.0.0.1:8803", tag="p2b", prefix="c", tiers={"a": 3, "b": 2},
                    head="A feedback-controller design server", what="queries/experiments"),
    "hydraulics": dict(code="h", url="http://127.0.0.1:8804", tag="p2c", prefix="fn", tiers={"a": 4, "b": 3},
                       head="A pipe-network design server", what="queries/experiments"),
    # P2d: Bezier airfoil (exp/eng/airfoil_bez), fresh set p2d: tier a = hard (bh01-bh20, K = 1), b = medium
    # (bm01-bm20, K = 2).  Player registry with token hashes (players.json of the private set), not /admin/issue.
    "airfoil": dict(code="a", url="http://127.0.0.1:8805", tag="p2d", prefix={"a": "bh", "b": "bm"},
                    tiers={"a": 1, "b": 2}, head="An airfoil design server", what="experiments",
                    registry=os.path.join(REPO, "exp", "eng", "airfoil_bez", "secrets", "private", "p2d",
                                          "players.json"), tiername={"a": "hard", "b": "medium"}),
}
NO_SIM = {   # condition B: own code allowed, existing simulation / analysis software not
    "logic": "logic-synthesis, SAT/SMT or circuit-simulation software or library",
    "noisy": "logic-synthesis, SAT/SMT or circuit-simulation software or library",
    "control": "control-design, system-identification or simulation software or library (no python-control, "
               "scipy.signal, MATLAB/Octave toolboxes or similar)",
    "hydraulics": "hydraulic network solver or library (no EPANET, WNTR or similar)",
    "airfoil": "airfoil or CFD analysis software or library (no XFOIL, XFLR5, MSES, OpenFOAM, SU2, AeroSandbox, "
               "NeuralFoil or similar; do not search for, copy or run any solver binary on this computer; your own "
               "panel-method or boundary-layer code is allowed)",
}
CONFIGS = {
    "0": ("claude-opus-5-5", "low"),       # pilot only
    "1": ("claude-haiku-4-5", "medium"),   # NB Hermes sends no thinking parameter to Haiku <= 4.5 (adapter policy)
    "2": ("claude-haiku-5-5", "medium"),
    "3": ("claude-sonnet-5-6", "medium"),
    "4": ("claude-opus-5-6", "medium"),
    "5": ("claude-opus-5-5", "medium"),
}
PER_SESSION = {"A": 5, "B": 10}


def task_ids(fam, tier="a"):
    pre = FAMILIES[fam]["prefix"]
    pre = pre[tier] if isinstance(pre, dict) else pre
    return ["%s%02d" % (pre, i) for i in range(1, 21)]


def plan(families=None, tiers=None, configs=None, conds=None):
    S = {}
    for fam, F in FAMILIES.items():
        if families and fam not in families:
            continue
        for t, K in F["tiers"].items():
            if tiers and t not in tiers:
                continue
            for c in "12345":
                if configs and c not in configs:
                    continue
                for cond in "AB":
                    if conds and cond not in conds:
                        continue
                    ids = task_ids(fam, t)
                    n = PER_SESSION[cond]
                    for k in range(len(ids) // n):
                        S["%s%s%s%s%d" % (F["code"], c, t, cond, k + 1)] = dict(
                            family=fam, tier=t, K=K, config=c, cond=cond, tasks=ids[k * n:(k + 1) * n])
    return S


def pilot_plan(fam, cond="A"):
    F = FAMILIES[fam]
    return {"test_p2x_%s%s" % (fam, "" if cond == "A" else "_" + cond):
            dict(family=fam, tier="a", K=F["tiers"]["a"], config="0", cond=cond, tasks=[task_ids(fam)[0]])}


# ------------------------------------------------------------------ tokens
LOCK = threading.Lock()


def _tokfile(fam):
    return os.path.join(SECRETS, FAMILIES[fam]["tag"] + "_tokens.json")


def token(pid, s):
    """Plaintext token of player pid (issued on first use via POST /admin/issue with the tier K and task list)."""
    fam = s["family"]
    F = FAMILIES[fam]
    with LOCK:
        p = _tokfile(fam)
        d = json.load(open(p)) if os.path.exists(p) else {}
        if pid in d:
            assert d[pid]["K"] == s["K"], (pid, d[pid], s["K"])
            return d[pid]["token"]
        if F.get("registry"):
            tok = _register(F, pid, s)
            d[pid] = {"token": tok, "K": s["K"], "tasks": s["tasks"],
                      "issued": datetime.datetime.now().isoformat(timespec="seconds")}
            _save_tokens(p, d)
            return tok
        admin = open(os.path.join(SECRETS, F["tag"] + "_admin.txt")).read().strip()
        body = json.dumps({"player": pid, "K": s["K"], "tasks": s["tasks"]}).encode()
        req = urllib.request.Request(F["url"] + "/admin/issue", data=body, method="POST",
                                     headers={"Authorization": "Bearer " + admin, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            res = json.load(r)
        assert res.get("K_effective") == s["K"], res
        d[pid] = {"token": res["token"], "K": s["K"], "tasks": s["tasks"],
                  "issued": datetime.datetime.now().isoformat(timespec="seconds")}
        _save_tokens(p, d)
        return res["token"]


def _save_tokens(p, d):
    fd = os.open(p + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(d, f, indent=1)
    os.replace(p + ".tmp", p)


def _register(F, pid, s):
    """airfoil_bez: register the player in the referee's registry (players.json; format of
    exp/eng/airfoil_bez/players.py: budget K for the player's tier only, its task list, SHA-256 of a fresh 256-bit
    token).  The referee re-reads the registry when it changes."""
    import fcntl
    import hashlib
    import secrets as _sec
    path = F["registry"]
    with open(path + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        reg = json.load(open(path)) if os.path.exists(path) else {"version": 1, "players": {}}
        assert pid not in reg["players"], "player %s already registered without a stored token" % pid
        tok = _sec.token_hex(32)
        reg["players"][pid] = {"N": 0, "K_" + F["tiername"][s["tier"]]: s["K"], "tasks": list(s["tasks"]),
                               "token_sha256": hashlib.sha256(tok.encode()).hexdigest()}
        fd = os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(reg, f, indent=1)
        os.replace(path + ".tmp", path)
        # the referee re-reads the registry when its mtime changes; two writes within one timestamp tick can be
        # missed, so wait until the new player is recognised (bumping the mtime if necessary)
        for i in range(40):
            req = urllib.request.Request("%s/budget?player=%s" % (F["url"], pid), headers={"Authorization": "Bearer " + tok})
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    if r.status == 200:
                        break
            except Exception:
                pass
            time.sleep(0.25)
            st = os.stat(path)
            os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000))
        else:
            raise RuntimeError("referee did not pick up player %s" % pid)
    return tok


# ------------------------------------------------------------------ prompts
_A_RULES = ("Ground rules (important): use only your own knowledge and reasoning. Interact with the server ONLY via curl "
            "to the URL above. Do not read, search, or list any files on this computer, do not download anything, and "
            "do not write or run any program or script (no python, no loops, no shell tricks, no calculators beyond "
            "doing arithmetic in your head/in your reasoning) \u2014 think everything through yourself, one request per "
            "curl call. Do not use /state for other player ids.")


def _b_rules(pid, fam):
    return ("Ground rules (important): you may write and run your own Python code as a private scratchpad (python3 is "
            "available; work only inside the directory %s/.hermes/cache/scratch/subjects/%s/ \u2014 create it). All "
            "interaction with the hidden tasks must go through the server URL above (curl or Python requests to that "
            "URL). Do NOT read, search or list any other files or directories on this computer (in particular nothing "
            "under %s/repos or any referee/grader code or data), do not download anything from the internet, and do "
            "not use /state for other player ids. Do not install, obtain or run any existing %s; code you write "
            "yourself is allowed." % (HOME, pid, HOME, NO_SIM[fam]))


def fresh_prompt(pid, s, tasks=None):
    F = FAMILIES[s["family"]]
    tasks = tasks or s["tasks"]
    tl, url = ", ".join(tasks), F["url"]
    goal = "Solve design tasks %s on the local server as player id %s." % (tl, pid)
    ctx = ("%s is running at %s . Start with: curl -s %s/rules  and read the rules very carefully. Use player id "
           "\"%s\". Send the header 'Authorization: Bearer %s' with every request to the server. Your experiment "
           "budget is %d per task (as reported by /state; it replaces the default budget stated in the rules). Your "
           "tasks: %s. Do them one at a time, each to completion (submit one design per task). Try to succeed on as "
           "many tasks as possible.\n\n" % (F["head"], url, url, pid, token(pid, s), s["K"], tl))
    rules = _A_RULES if s["cond"] == "A" else _b_rules(pid, s["family"])
    final = " Final answer: per task, number of %s used, the design you submitted, and the graded result." % F["what"]
    return goal + "\n\n" + ctx + rules + final


def resume_prompt(pid, s, inprog, remaining):
    F = FAMILIES[s["family"]]
    base = fresh_prompt(pid, s, remaining)
    note = ("You are continuing as player id \"%s\": a previous session of this player was interrupted, and the tasks "
            "listed here are the ones not yet submitted. " % pid)
    if inprog:
        note += ("Task %s is already in progress: first GET '%s/state?task=%s' (with your Authorization header) to see "
                 "its full history (your earlier requests and their answers), then continue it to completion. "
                 % (inprog, F["url"], inprog))
    goal, ctx = base.split("\n\n", 1)
    return goal + "\n\n" + note + ctx


# ------------------------------------------------------------------ referee progress / tokens / cost
def _state(pid, s, t):
    """The player's own /state for task t, normalised to submitted / queries_used / result."""
    F = FAMILIES[s["family"]]
    tok = token(pid, s)
    q = ("player=%s&task=%s" % (pid, t)) if F.get("registry") else ("task=%s" % t)
    req = urllib.request.Request("%s/state?%s" % (F["url"], q), headers={"Authorization": "Bearer " + tok})
    with urllib.request.urlopen(req, timeout=20) as r:
        st = json.load(r)
    if F.get("registry"):    # airfoil_bez: experiments list + submission (None or graded result)
        return dict(submitted=st["submission"] is not None, queries_used=len(st["experiments"]),
                    result=st["submission"])
    return st


def progress(pid, s):
    out = {}
    for t in s["tasks"]:
        st = _state(pid, s, t)
        out[t] = "done" if st["submitted"] else ("inprog" if st["queries_used"] else "new")
    return out


def results(pid, s):
    """Per-task graded result (success, queries used) from the player's own /state."""
    out = {}
    for t in s["tasks"]:
        st = _state(pid, s, t)
        res = st.get("result") or {}
        succ = None
        if isinstance(res, dict):   # logic / airfoil: result.success; control / hydraulics: result.grade.success
            succ = res["success"] if "success" in res else (res.get("grade") or {}).get("success")
        out[t] = dict(submitted=st["submitted"], queries_used=st["queries_used"], success=succ)
    return out


def token_record(sid):
    c = sqlite3.connect("file:%s?mode=ro" % PROFILE_DB, uri=True)
    c.row_factory = sqlite3.Row
    m = P3.session_meta(sid)
    rows = c.execute("select * from session_model_usage where session_id=?", (sid,)).fetchall()
    m["model_usage"] = [{k: r[k] for k in ("model", "task", "api_call_count", "input_tokens", "output_tokens",
                                           "cache_read_tokens", "cache_write_tokens", "reasoning_tokens",
                                           "estimated_cost_usd")} for r in rows]
    a = c.execute("select count(*), sum(case when reasoning is not null and length(reasoning)>0 then 1 else 0 end), "
                  "sum(coalesce(length(reasoning),0)), sum(coalesce(length(content),0)) from messages "
                  "where session_id=? and role='assistant'", (sid,)).fetchone()
    m["assistant_messages"], m["messages_with_thinking"] = a[0], a[1] or 0
    m["visible_thinking_chars"], m["visible_text_chars"] = a[2] or 0, a[3] or 0
    m["total_tokens_billed"] = sum((m.get(k) or 0) for k in ("input_tokens", "output_tokens", "cache_read_tokens",
                                                             "cache_write_tokens"))
    if m.get("started_at") and m.get("ended_at"):
        m["session_wall_s"] = round(m["ended_at"] - m["started_at"], 1)
    return m


# USD per Mtok (input, output, cache read, cache write) from the models.dev catalogue cached by Hermes
# (~/.hermes/models_dev_cache.json, read 2026-12-30).  Hermes' own estimated_cost_usd is 0 for models it has no price
# for (haiku-5-5, sonnet-5-6, opus-5-6 in P3), so cost is always recomputed from tokens here.  haiku-5-5 is charged
# at its >100k-context tier (5x) throughout: an upper bound, since per-call context sizes are not stored.
PRICES = {
    "claude-haiku-4-5": (1.0, 5.0, 0.10, 1.25),
    "claude-haiku-5-5": (0.5, 2.5, 0.05, 0.625),
    "claude-sonnet-5-6": (2.0, 10.0, 0.10, 2.5),
    "claude-opus-5-6": (4.0, 20.0, 0.20, 5.0),
    "claude-opus-5-5": (4.0, 20.0, 0.20, 5.0),
}


def list_cost(model, inp, out, cr, cw):
    p = PRICES.get(model, PRICES["claude-opus-5-5"])     # unknown model: charge at the most expensive price
    return ((inp or 0) * p[0] + (out or 0) * p[1] + (cr or 0) * p[2] + (cw or 0) * p[3]) / 1e6


def cumulative_cost():
    """USD (list price, recomputed from tokens) of all sandbox-profile sessions started since MTI_P2X_T0 (live;
    running sessions included).  The sandbox profile is shared with other drivers: set MTI_P2X_T0 to the start of
    this campaign and do not run other campaigns concurrently, or the guard is conservative (counts them too)."""
    c = sqlite3.connect("file:%s?mode=ro" % PROFILE_DB, uri=True)
    rows = c.execute("select model, input_tokens, output_tokens, cache_read_tokens, cache_write_tokens, "
                     "estimated_cost_usd from sessions where started_at >= ?", (T0,)).fetchall()
    return sum(max(list_cost(*r[:5]), r[5] or 0.0) for r in rows)


def append(rec):
    with LOCK:
        with open(RECORDS, "a") as f:
            f.write(json.dumps(rec) + "\n")


# ------------------------------------------------------------------ run
def run_one(pid, s, attempt=1, dry=False, cap=COST_CAP):
    model, effort = CONFIGS[s["config"]]
    scratch = os.path.join(SCRATCH, pid)
    os.makedirs(scratch, exist_ok=True)
    d = os.path.join(SESS_DIR, pid)
    os.makedirs(d, exist_ok=True)
    if running_elsewhere(pid):
        return pid, "running_elsewhere", None
    pr = progress(pid, s)
    if all(v == "done" for v in pr.values()):
        return pid, "already_complete", None
    if cumulative_cost() > cap:
        return pid, "skipped_cost_cap", None
    resumed = any(v != "new" for v in pr.values())
    if resumed:
        inprog = next((t for t, v in pr.items() if v == "inprog"), None)
        prompt = resume_prompt(pid, s, inprog, [t for t, v in pr.items() if v != "done"])
        label = "%s_res%d" % (pid, attempt)
    else:
        prompt, label = fresh_prompt(pid, s), pid
    qf = os.path.join(d, label + ".prompt.txt")
    open(qf, "w").write(prompt)
    cmd = ["hermes", "-p", PROFILE, "chat", "--oneshot", "-Q", "--query-file", qf, "-m", model, "--provider",
           "anthropic", "-t", "terminal", "--max-turns", str(MAX_TURNS), "--reasoning", effort, "--source", "tool"]
    if dry:
        print(" ".join(cmd))
        return pid, "dry", None
    with LAUNCH:   # global concurrency: at most MAX_CONC subject sessions of this campaign (all driver processes)
        while n_running() >= MAX_CONC:
            time.sleep(20)
        if running_elsewhere(pid):
            return pid, "running_elsewhere", None
        t0 = time.time()
        log = open(os.path.join(d, label + ".log"), "w")
        log.write("# %s\n# cmd: %s\n# cwd: %s\n\n" % (datetime.datetime.now().isoformat(timespec="seconds"), " ".join(cmd), scratch))
        log.flush()
        proc = subprocess.Popen(cmd, cwd=scratch, env=P3.clean_env(scratch), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        time.sleep(2)
    status = "exited"
    try:
        out, _ = proc.communicate(timeout=HARD_TIMEOUT[s["cond"]])
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        proc.kill()
        out, _ = proc.communicate()
        out = out or ""
        rc, status = None, "timeout"
    log.write(out)
    log.close()
    wall = time.time() - t0
    m = re.findall(r"session_id:\s*(\S+)", out)
    sid = m[-1] if m else None
    pr2 = progress(pid, s)
    rec = dict(label=label, player=pid, family=s["family"], tag=FAMILIES[s["family"]]["tag"], tier=s["tier"],
               K=s["K"], cond=s["cond"], config=s["config"], model=model, reasoning_flag=effort, tasks=s["tasks"],
               resumed=resumed, attempt=attempt, session_id=sid, rc=rc, status=status, wall_s=round(wall, 1),
               progress_before=pr, progress_after=pr2, complete=all(v == "done" for v in pr2.values()),
               results=results(pid, s), finished=datetime.datetime.now().isoformat(timespec="seconds"))
    if sid:
        try:
            rec["hermes"] = token_record(sid)
            h = rec["hermes"]
            h["cost_usd_list"] = round(list_cost(model, h.get("input_tokens"), h.get("output_tokens"),
                                                 h.get("cache_read_tokens"), h.get("cache_write_tokens")), 4)
            n = len(s["tasks"])
            rec["per_task"] = {k: round((rec["hermes"].get(k) or 0) / n, 4) for k in
                               ("output_tokens", "cache_read_tokens", "total_tokens_billed", "estimated_cost_usd", "cost_usd_list")}
        except Exception as ex:  # db busy etc.
            rec["hermes_error"] = repr(ex)
    append(rec)
    return pid, "complete" if rec["complete"] else "incomplete", rec


MAX_CONC = 6
LAUNCH = threading.Lock()


def _subject_procs():
    out = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout.splitlines()
    return [x for x in out if "chat --oneshot" in x and "--query-file" in x and SESS_DIR + "/" in x]


def n_running():
    return len(_subject_procs())


def running_elsewhere(pid):
    return any((SESS_DIR + "/" + pid + "/") in x for x in _subject_procs())


def attempts_used(pid):
    """Launches so far (one prompt file per launch, across driver processes)."""
    d = os.path.join(SESS_DIR, pid)
    return len([f for f in os.listdir(d) if f.endswith(".prompt.txt")]) if os.path.isdir(d) else 0


def run_session(pid, s, dry=False, cap=COST_CAP, max_attempts=2):
    res, rec = None, None
    for a in range(attempts_used(pid) + 1, max_attempts + 1):
        try:
            pid, res, rec = run_one(pid, s, a, dry=dry, cap=cap)
        except Exception as ex:   # never let one session's error stop the campaign
            import traceback
            traceback.print_exc()
            res, rec = "error: %r" % ex, None
        print(time.strftime("%H:%M:%S"), pid, "attempt", a, res, flush=True)
        if res in ("complete", "already_complete", "skipped_cost_cap", "dry", "running_elsewhere"):
            break
        time.sleep(30)
    return pid, res, rec


def adopt():
    """Record sessions whose driver died (SIGTERM of the driver; the Hermes child kept running): every sandbox session
    since T0 whose first user message names a planned player and whose id is not in sessions.jsonl gets a record
    with status 'driver_lost' (tokens from state.db, results from the player's own /state, wall time from state.db)."""
    P = plan()
    have = {json.loads(l).get("session_id") for l in open(RECORDS)}
    c = sqlite3.connect("file:%s?mode=ro" % PROFILE_DB, uri=True)
    rows = c.execute("select id, started_at, ended_at from sessions where started_at >= ? order by started_at", (T0,)).fetchall()
    for sid, st, en in rows:
        if sid in have:
            continue
        m = c.execute("select content from messages where session_id=? and role='user' order by id limit 1", (sid,)).fetchone()
        mm = re.search(r"as player id (\S+?)\.", (m or [""])[0] or "")
        if not mm or mm.group(1) not in P:
            continue
        pid, s = mm.group(1), P[mm.group(1)]
        if running_elsewhere(pid) and en is None:
            print("still running:", pid, sid)
            continue
        model, effort = CONFIGS[s["config"]]
        pr2 = progress(pid, s)
        rec = dict(label=pid + "_adopted_" + sid, player=pid, family=s["family"], tag=FAMILIES[s["family"]]["tag"],
                   tier=s["tier"], K=s["K"], cond=s["cond"], config=s["config"], model=model, reasoning_flag=effort,
                   tasks=s["tasks"], resumed=None, attempt=None, session_id=sid, rc=None, status="driver_lost",
                   wall_s=round((en or time.time()) - st, 1), progress_before=None, progress_after=pr2,
                   complete=all(v == "done" for v in pr2.values()), results=results(pid, s),
                   finished=datetime.datetime.now().isoformat(timespec="seconds"))
        try:
            rec["hermes"] = token_record(sid)
            h = rec["hermes"]
            h["cost_usd_list"] = round(list_cost(model, h.get("input_tokens"), h.get("output_tokens"),
                                                 h.get("cache_read_tokens"), h.get("cache_write_tokens")), 4)
        except Exception as ex:
            rec["hermes_error"] = repr(ex)
        append(rec)
        print("adopted", pid, sid, rec["complete"], rec.get("hermes", {}).get("cost_usd_list"))


def main():
    global T0
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["plan", "pilot", "run", "status", "cost", "tokens", "adopt"])
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--family", default="")
    ap.add_argument("--tiers", default="")
    ap.add_argument("--configs", default="")
    ap.add_argument("--conds", default="")
    ap.add_argument("--cond", default="A")
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--cap", type=float, default=COST_CAP)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--attempts", type=int, default=2, help="1 + number of resumes of an incomplete session")
    a = ap.parse_args()
    if a.cmd == "tokens":
        print(json.dumps(token_record(a.arg), indent=1))
        return
    if a.cmd == "adopt":
        adopt()
        return
    if a.cmd == "cost":
        print("%.3f USD since T0=%s (cap %.0f)" % (cumulative_cost(), T0, a.cap))
        return
    split = lambda x: [v for v in x.split(",") if v] or None  # noqa: E731
    if a.cmd == "pilot":
        P = pilot_plan(a.family, a.cond)
    else:
        P = plan(split(a.family), split(a.tiers), split(a.configs), split(a.conds))
    if a.only:
        P = {k: v for k, v in P.items() if k in a.only.split(",")}
    if a.cmd == "plan":
        for k, v in P.items():
            print(k, v["family"], "K=%d" % v["K"], CONFIGS[v["config"]], v["cond"], " ".join(v["tasks"]))
        print(len(P), "sessions")
        return
    if a.cmd == "status":
        for k, v in P.items():
            try:
                pr = progress(k, v)
                print("%-8s %-24s %s" % (k, "/".join(CONFIGS[v["config"]]), " ".join("%s:%s" % (t, x[0]) for t, x in pr.items())))
            except Exception as e:
                print(k, "?", e)
        return
    assert a.jobs <= 6, "at most 6 concurrent sessions"
    if a.cmd == "run":
        T0 = campaign_t0(create=True)
        # subjects (condition B) killed the driver twice with `pkill -f run.py` aimed at their OWN scripts named
        # run.py: ignore SIGTERM / SIGHUP (stop the driver with SIGKILL) and log the event
        import signal
        signal.signal(signal.SIGTERM, lambda *_: print(time.strftime("%H:%M:%S"), "SIGTERM ignored", flush=True))
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
    print("cumulative cost so far: %.2f USD (cap %.0f)" % (cumulative_cost(), a.cap), flush=True)
    # B sessions first (longest); interleave configs so concurrent sessions spread over models
    keys = sorted(P, key=lambda k: (P[k]["cond"] != "B", k[-1], P[k]["family"], P[k]["config"]))
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = [ex.submit(run_session, k, P[k], a.dry, a.cap, a.attempts) for k in keys]
        for fu in cf.as_completed(futs):
            pid, res, rec = fu.result()
            h = (rec or {}).get("hermes", {})
            print(time.strftime("%H:%M:%S"), pid, res, {k: h.get(k) for k in ("input_tokens", "output_tokens",
                  "cache_read_tokens", "cache_write_tokens", "cost_usd_list")}, (rec or {}).get("wall_s"), flush=True)


if __name__ == "__main__":
    main()
