#!/usr/bin/env python3
"""P4 effort / token sweep driver: one model (claude-opus-5-5) at several reasoning-effort levels on
  (i)  Battleship set T (information-limited candidate), referee http://127.0.0.1:8790 (P3; read-only use: subjects
       POST shots/questions with new player ids, the driver only GETs /state), P3 condition-A prompt (tA1);
  (ii) digital logic (computation-limited candidate), a FRESH private set (tag p4e, drand-beacon commitment, see
       COMMITMENTS.md) served by a separate logic referee on http://127.0.0.1:8797 (unit mti-eng-logic-p4; token
       authentication), P2 condition-A prompt (e1: reasoning only) with the token header added;
  (iii) airfoil simulator-budget family (exp/eng/airfoil_sim, port 8796), conditions A/B/C (prompts.py).

Harness = exp/p3/multimodel/run.py: headless Hermes, clean 'sandbox' profile, scrubbed environment, terminal toolset,
  hermes -p sandbox chat --oneshot -Q --query-file F -m MODEL --provider anthropic -t terminal --max-turns 250
         --reasoning LEVEL --source tool
Per session the driver records (sessions.jsonl):
  wall time; the Hermes session record from ~/.hermes/profiles/sandbox/state.db (table `sessions`: input_tokens,
  output_tokens, cache_read_tokens, cache_write_tokens, reasoning_tokens, api_call_count, tool_call_count,
  estimated_cost_usd, reasoning_config); per-model rows of `session_model_usage`; and from table `messages` the
  number of assistant turns, the number carrying a thinking block and the characters of VISIBLE thinking text.
  NB: for the Anthropic provider `reasoning_tokens` is 0 -- the API bills thinking inside output_tokens and returns
  only a summarised thinking text, so thinking tokens are not separately observable; output_tokens (thinking +
  visible output + tool-call arguments) is the effort measure, visible-thinking characters a secondary proxy.

Usage:
  run_effort.py plan [--family bs|logic|airfoil]
  run_effort.py pilot --family bs|logic|airfoil [--cond A|B|C] [--effort low]   one short test* session
  run_effort.py run [--family ...] [--efforts low,medium] [--only ID,...] [--jobs 4]   (the sweep; resumes
         interrupted sessions with the same player id, up to 3 attempts; stops launching above MTI_P4_COST_CAP)
  run_effort.py cost                                                           cumulative USD of sweep sessions
  run_effort.py tokens SESSION_ID                                              token record of any sandbox session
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
sys.path.insert(0, os.path.join(REPO, "exp", "p3", "multimodel"))
import run as P3  # noqa: E402  (P3 harness: prompts, clean env, profile)
sys.path.insert(0, HERE)
import prompts as PR  # noqa: E402

HOME = os.path.expanduser("~")
MODEL = "claude-opus-5-5"
EFFORTS = ["low", "medium", "high", "xhigh", "max"]   # Hermes ladder; Anthropic adaptive thinking accepts all five
ECODE = {"low": "1", "medium": "2", "high": "3", "xhigh": "4", "max": "5"}
BS_REF, LOGIC_REF = "http://127.0.0.1:8790", "http://127.0.0.1:8797"
# airfoil referee: the evaluation runs on a fresh private set served by a second referee process (env MTI_P4_AF_REF,
# registry MTI_P4_AF_PLAYERS); the defaults are the pilot unit mti-eng-airfoil-sim and its registry.
AF_REF = os.environ.get("MTI_P4_AF_REF", "http://127.0.0.1:8796")
AF_PLAYERS = os.environ.get("MTI_P4_AF_PLAYERS", os.path.join(REPO, "exp", "eng", "airfoil_sim", "secrets", "players.json"))
COST_CAP = float(os.environ.get("MTI_P4_COST_CAP", "240"))   # stop launching sessions above this cumulative cost (USD)
SWEEP_T0 = float(os.environ.get("MTI_P4_T0", "0"))           # count sweep sessions started after this epoch
SESS_DIR = os.path.join(HERE, "sessions")
RECORDS = os.path.join(HERE, "sessions.jsonl")
SECRETS = os.path.join(HERE, "secrets")
LOGIC_TOKENS = os.path.join(SECRETS, "logic_tokens.json")      # plaintext tokens of the p4e players (git-ignored)
HARD_TIMEOUT = 240 * 60
SPLIT_T = [range(1, 6), range(6, 11), range(11, 15), range(15, 19)]


# ------------------------------------------------------------------ plan
def plan(family=None):
    S = {}
    for e in EFFORTS:
        c = ECODE[e]
        if family in (None, "bs"):
            for k, r in enumerate(SPLIT_T, 1):
                S[f"x{c}tA{k}"] = dict(family="bs", effort=e, cond="A", games=["t%02d" % i for i in r])
        if family in (None, "logic"):
            for k, r in enumerate([range(1, 11), range(11, 21)], 1):
                S[f"x{c}lA{k}"] = dict(family="logic", effort=e, cond="A", games=["lg%02d" % i for i in r])
    if family in (None, "airfoil"):
        # airfoil_sim conditions at medium effort: A (N=0, reasoning only), B (N=0, scratchpad), C (scratchpad + N)
        # evaluation design (fresh set, 24 tasks, every cell = 2 sessions x 12 tasks): A N in {0, 4}; B N = 0;
        # C N in {1, 2, 4, 8}.  A0 and B0 give the N = 0 certificate of built-in aerodynamic knowledge.
        for cond, Ns in (("A", [0, 4]), ("B", [0]), ("C", [1, 2, 4, 8])):
            for N in Ns:
                for k, r in enumerate([range(1, 13), range(13, 25)], 1):
                    S[f"y{cond}{N}s{k}"] = dict(family="airfoil", effort="medium", cond=cond, N=N,
                                                games=["as%02d" % i for i in r])
    if family in (None, "afeff"):
        # added after the medium-effort airfoil cells: condition A (N = 0) at the other effort levels, for the
        # airfoil effort trend (diagnostic T2 for the computation-limited-by-construction family)
        for e in ("low", "high", "max"):
            for k, r in enumerate([range(1, 13), range(13, 25)], 1):
                S[f"z{ECODE[e]}A0s{k}"] = dict(family="airfoil", effort=e, cond="A", N=0,
                                              games=["as%02d" % i for i in r])
    return S


def pilot_plan(family, cond, effort):
    if family == "bs":
        return {f"test_p4bs_{effort}": dict(family="bs", effort=effort, cond="A", games=["t01"])}
    if family == "logic":
        return {f"test_p4lg_{effort}": dict(family="logic", effort=effort, cond="A", games=["lg01"])}
    N = {"A": 0, "B": 0, "C": 4}[cond]
    return {f"test_p4af{cond}_{effort}": dict(family="airfoil", effort=effort, cond=cond, N=N, games=["as01"])}


# ------------------------------------------------------------------ prompts / progress
def tokens():
    return json.load(open(LOGIC_TOKENS)) if os.path.exists(LOGIC_TOKENS) else {}


def prompt(pid, s, pr=None):
    """Fresh prompt; with progress pr containing started/finished tasks, a resume prompt for the same player id."""
    if pr and any(v != "new" for v in pr.values()):
        inprog = next((g for g, v in pr.items() if v == "inprog"), None)
        remaining = [g for g, v in pr.items() if v != "done"]
        if s["family"] == "bs":
            return P3.resume_prompt(pid, dict(set="T", cond="A", games=s["games"]), inprog, remaining)
        return resume_prompt(pid, s, inprog, remaining)
    if s["family"] == "bs":
        return P3.fresh_prompt(pid, dict(set="T", cond="A", games=s["games"]))
    if s["family"] == "logic":
        return PR.logic_prompt(pid, s["games"], tokens()[pid], LOGIC_REF)
    return PR.airfoil_prompt(pid, s["games"], s["cond"], s["N"], AF_REF)


def resume_prompt(pid, s, inprog, remaining):
    """Logic / airfoil resume: the fresh prompt for the remaining tasks plus a note that a previous session of the
    same player was interrupted (the in-progress task's history is available from /state)."""
    if s["family"] == "logic":
        base, url = PR.logic_prompt(pid, remaining, tokens()[pid], LOGIC_REF), LOGIC_REF
    else:
        base, url = PR.airfoil_prompt(pid, remaining, s["cond"], s["N"], AF_REF), AF_REF
    note = ("You are continuing as player id \"%s\": a previous session of this player was interrupted, and the "
            "tasks listed here are the ones not yet submitted. " % pid)
    if inprog:
        note += ("Task %s is already in progress: first GET '%s/state?player=%s&task=%s' to see its full history "
                 "(your earlier requests and their answers), then continue it to completion. " % (inprog, url, pid, inprog))
    goal, ctx = base.split("\n\n", 1)
    return goal + "\n\n" + note + ctx


def cumulative_cost(pids):
    """USD of all sandbox-profile sessions started since MTI_P4_T0 (state.db, updated live, so sessions still running
    are included).  state.db does not record the cwd, so every sandbox session after T0 counts (conservative: the
    sandbox profile is used only by this sweep while it runs).  `pids` is kept for the interface."""
    c = sqlite3.connect("file:%s?mode=ro" % P3.PROFILE_DB, uri=True)
    r = c.execute("select sum(coalesce(estimated_cost_usd,0)) from sessions where started_at >= ?", (SWEEP_T0,)).fetchone()
    return r[0] or 0.0


def _get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def progress(pid, s):
    out = {}
    for g in s["games"]:
        if s["family"] == "bs":
            st = _get(f"{BS_REF}/state?player={pid}&game={g}")
            out[g] = "done" if st["game_over"] else ("inprog" if st["shots_used"] or st["questions_used"] else "new")
        elif s["family"] == "logic":
            st = _get(f"{LOGIC_REF}/state?player={pid}&task={g}", {"Authorization": "Bearer " + tokens()[pid]})
            out[g] = "done" if st["submitted"] else ("inprog" if st["queries_used"] else "new")
        else:
            st = _get(f"{AF_REF}/state?player={pid}&task={g}")
            used = len(st["fine_calls"]) + len(st["coarse_calls"])
            out[g] = "done" if st["submission"] else ("inprog" if used else "new")
    return out


# ------------------------------------------------------------------ token records
def token_record(sid):
    """Session-level token/cost record of a sandbox-profile Hermes session (state.db)."""
    c = sqlite3.connect("file:%s?mode=ro" % P3.PROFILE_DB, uri=True)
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


LOCK = threading.Lock()


def append(rec):
    with LOCK:
        with open(RECORDS, "a") as f:
            f.write(json.dumps(rec) + "\n")


def ensure_airfoil_player(pid, N):
    """Register an airfoil_sim player with fine budget N in the live referee's registry (re-read on change)."""
    reg = AF_PLAYERS
    d = json.load(open(reg)) if os.path.exists(reg) else {"players": {}}
    if pid in d["players"]:
        assert d["players"][pid].get("N") == N, (pid, d["players"][pid], N)
        return
    subprocess.run([sys.executable, os.path.join(REPO, "exp", "eng", "airfoil_sim", "players.py"), "add",
                    "--player", pid, "--N", str(N), "--file", reg], check=True, capture_output=True)


def run_one(pid, s, attempt=1, dry=False):
    scratch = os.path.join(P3.SCRATCH, pid)
    os.makedirs(scratch, exist_ok=True)
    d = os.path.join(SESS_DIR, pid)
    os.makedirs(d, exist_ok=True)
    if s["family"] == "airfoil":
        ensure_airfoil_player(pid, s["N"])
    pr = progress(pid, s)
    if all(v == "done" for v in pr.values()):
        return pid, "already_complete", None
    if ALLPIDS and cumulative_cost(ALLPIDS) > COST_CAP:
        return pid, "skipped_cost_cap", None
    resumed = any(v != "new" for v in pr.values())
    label = "%s_res%d" % (pid, attempt) if resumed else pid
    qf = os.path.join(d, label + ".prompt.txt")
    open(qf, "w").write(prompt(pid, s, pr))
    cmd = ["hermes", "-p", P3.PROFILE, "chat", "--oneshot", "-Q", "--query-file", qf, "-m", MODEL, "--provider",
           "anthropic", "-t", "terminal", "--max-turns", str(P3.MAX_TURNS), "--reasoning", s["effort"], "--source", "tool"]
    if dry:
        print(" ".join(cmd))
        return pid, "dry", None
    t0 = time.time()
    log = open(os.path.join(d, label + ".log"), "w")
    log.write("# %s\n# cmd: %s\n# cwd: %s\n\n" % (datetime.datetime.now().isoformat(timespec="seconds"), " ".join(cmd), scratch))
    log.flush()
    status = "exited"
    try:
        p = subprocess.run(cmd, cwd=scratch, env=P3.clean_env(scratch), stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, timeout=HARD_TIMEOUT)
        out, rc = p.stdout, p.returncode
    except subprocess.TimeoutExpired as e:
        out = (e.stdout.decode() if isinstance(e.stdout, bytes) else e.stdout) or ""
        rc, status = None, "timeout"
    log.write(out)
    log.close()
    wall = time.time() - t0
    m = re.findall(r"session_id:\s*(\S+)", out)
    sid = m[-1] if m else None
    pr2 = progress(pid, s)
    rec = dict(label=label, resumed=resumed, player=pid, family=s["family"], cond=s["cond"], N=s.get("N"), effort=s["effort"], model=MODEL,
               games=s["games"], attempt=attempt, session_id=sid, rc=rc, status=status, wall_s=round(wall, 1),
               progress_before=pr, progress_after=pr2, complete=all(v == "done" for v in pr2.values()),
               finished=datetime.datetime.now().isoformat(timespec="seconds"))
    if sid:
        try:
            rec["hermes"] = token_record(sid)
            rec["per_task"] = {k: round(rec["hermes"].get(k, 0) / len(s["games"]), 1) for k in
                               ("output_tokens", "total_tokens_billed", "estimated_cost_usd") if rec["hermes"].get(k) is not None}
        except Exception as ex:
            rec["hermes_error"] = repr(ex)
    append(rec)
    return pid, "complete" if rec["complete"] else "incomplete", rec


def run_session(pid, s, dry=False, max_attempts=3):
    res, rec = None, None
    for a in range(1, max_attempts + 1):
        pid, res, rec = run_one(pid, s, a, dry=dry)
        print(time.strftime("%H:%M:%S"), pid, "attempt", a, res, flush=True)
        if res in ("complete", "already_complete", "skipped_cost_cap", "dry"):
            break
        time.sleep(30)
    return pid, res, rec


ALLPIDS = set()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plan", "pilot", "run", "tokens", "status", "cost"])
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--family", choices=["bs", "logic", "airfoil", "afeff"])
    ap.add_argument("--cond", default="A")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--efforts", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if a.cmd == "tokens":
        print(json.dumps(token_record(a.arg), indent=1))
        return
    P = pilot_plan(a.family, a.cond, a.effort) if a.cmd == "pilot" else plan(a.family)
    if a.efforts:
        P = {k: v for k, v in P.items() if v["effort"] in a.efforts.split(",")}
    if a.only:
        P = {k: v for k, v in P.items() if k in a.only.split(",")}
    if a.cmd == "plan":
        for k, v in P.items():
            print(k, v)
        print(len(P), "sessions")
        return
    if a.cmd == "cost":
        print("%.3f" % cumulative_cost(set(plan())))
        return
    if a.cmd == "status":
        for k, v in P.items():
            try:
                print(k, progress(k, v))
            except Exception as e:
                print(k, "?", e)
        return
    assert a.jobs <= 6
    ALLPIDS.update(plan())
    print("cumulative sweep cost so far: %.2f USD (cap %.0f)" % (cumulative_cost(ALLPIDS), COST_CAP), flush=True)
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for pid, res, rec in ex.map(lambda k: run_session(k, P[k], dry=a.dry), list(P)):
            h = (rec or {}).get("hermes", {})
            print(time.strftime("%H:%M:%S"), pid, res, {k: h.get(k) for k in ("input_tokens", "output_tokens",
                  "cache_read_tokens", "cache_write_tokens", "reasoning_tokens", "estimated_cost_usd",
                  "visible_thinking_chars")}, (rec or {}).get("wall_s"), flush=True)


if __name__ == "__main__":
    main()
