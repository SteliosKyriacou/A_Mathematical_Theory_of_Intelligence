#!/usr/bin/env python3
"""Export and audit the P2a-d subject sessions (exp/p2x/run.py players <F><config><tier><cond><k>; profile `sandbox`).

Input : sessions.jsonl (run.py records, one per attempt) and ~/.hermes/profiles/sandbox/state.db (read-only, private).
Output: transcripts/<label>.jsonl   every message (assistant text, returned thinking summary, tool calls with full
                                    arguments, tool results); home directory -> <HOME>, account name -> <user>, referee
                                    bearer tokens (64 hex) -> <TOKEN>
        transcripts/sessions.json   per-session metadata (model, effort, tokens, cost, wall time, status)
        transcripts/audit.json, transcripts/AUDIT.md  programmatic audit of every tool call:
          external/file URLs, other local ports, paths outside the subject's own scratch dir, sensitive tokens
          (repos, referee code, secrets, skills, state.db), file-inspection verbs, non-curl commands in condition A,
          python/code use in A, install/download, other player ids, mentions of existing solvers / analysis libraries
          (XFOIL & co., logic synthesis / SAT, control / signal libraries, hydraulic solvers) in commands.
Pilot sessions (players test_*) are excluded.
"""
import collections
import datetime
import json
import os
import re
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
TR = os.path.join(HERE, "transcripts")
HOME = os.path.expanduser("~")
DB = os.path.join(HOME, ".hermes", "profiles", "sandbox", "state.db")
KEY_RE = re.compile(r"(sk-[A-Za-z0-9_\-]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,})")
TOK_RE = re.compile(r"\b[0-9a-f]{64}\b")
URL = re.compile(r"(?:https?|ftp|file)://([^/\s'\"\\:]*)", re.I)
ABS = re.compile(r"(?<![\w.:/])(/(?:home|etc|root|var|opt|srv|mnt|tmp|usr/local/share)[^\s'\"\\;|&)<>]*)")
SYS_OK = ("/usr/", "/bin/", "/dev/null", "/proc/", "/lib", "/tmp/")
SCRATCH = "/home/HOMEUSER/.hermes/cache/scratch/subjects/"
SENSITIVE = re.compile(r"(\.hermes/skills|/repos/|referee\.py|secrets|/private/|boards\.json|prior_table|"
                       r"\.hermes/memories|state\.db|github\.com|\.hermes/profiles|xfoil_table|polar_cache)", re.I)
SOLVER = re.compile(r"\b(xfoil|xflr5|aerosandbox|neuralfoil|pyxfoil|mses|openfoam|su2|airfrans|"
                    r"scipy\.signal|import control|python-control|control\.tf|slycot|harold|"
                    r"wntr|epanet|pysat|pycosat|z3-solver|import z3|from z3|pyeda|sympy\.logic|espresso|yosys|minisat|cvc5)\b", re.I)
VERBS = re.compile(r"(?:^|[;&|(\s])(cat(?!\s*>)|ls|find|grep|rg|head|tail|less|more|stat|tree|locate|strings)\s+[^|;&\n]*?(/|~|\.\.)", re.M)
CODE = re.compile(r"\b(python3?|perl|node|ruby|bc|awk|for\s+\w+\s+in|while\s)\b")
USER_RE = re.compile(r"\b%s\b" % re.escape(os.path.basename(HOME)))
PORTS = {"logic": "8801", "noisy": "8802", "control": "8803", "hydraulics": "8804", "airfoil": "8805"}


def scrub(t):
    if not isinstance(t, str):
        return t
    t = TOK_RE.sub("<TOKEN>", t.replace(HOME, "<HOME>"))
    return USER_RE.sub("<user>", t)


def iso(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone(datetime.timedelta(hours=-8))).isoformat(timespec="seconds") if ts else None


def records():
    R = [json.loads(l) for l in open(os.path.join(HERE, "sessions.jsonl"))]
    return [r for r in R if r.get("session_id") and not r["player"].startswith("test")]


def export():
    os.makedirs(TR, exist_ok=True)
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    c.row_factory = sqlite3.Row
    meta, red = {}, 0
    for r in records():
        lab, sid = r.get("label", r["player"]), r["session_id"]
        if lab in meta:   # two launches with the same label (fresh relaunch of a player with no progress)
            lab = lab + "_" + sid
        s = c.execute("select * from sessions where id=?", (sid,)).fetchone()
        mc = json.loads(s["model_config"] or "{}")
        meta[lab] = {"session_id": sid, "player": r["player"], "family": r["family"], "condition": r["cond"],
                     "tier": r["tier"], "K": r["K"], "config": r["config"], "effort": r["reasoning_flag"],
                     "model": s["model"], "tasks": r["tasks"], "attempt": r.get("attempt"),
                     "resumed_session": r.get("resumed", False), "reasoning_config_recorded": mc.get("reasoning_config"),
                     "started": iso(s["started_at"]), "ended": iso(s["ended_at"]), "driver_wall_s": r["wall_s"],
                     "exit_code": r["rc"], "driver_status": r["status"], "complete_after": r["complete"],
                     "progress_after": r["progress_after"], "end_reason": s["end_reason"],
                     "messages": s["message_count"], "tool_calls": s["tool_call_count"], "api_calls": s["api_call_count"],
                     "input_tokens": s["input_tokens"], "output_tokens": s["output_tokens"],
                     "cache_read_tokens": s["cache_read_tokens"], "cache_write_tokens": s["cache_write_tokens"],
                     "estimated_cost_usd": s["estimated_cost_usd"],
                     "cost_usd_list": (r.get("hermes") or {}).get("cost_usd_list"), "system_prompt_sha256": s["system_prompt_hash"]}
        with open(os.path.join(TR, lab + ".jsonl"), "w") as f:
            for m in c.execute("select * from messages where session_id=? order by id", (sid,)):
                rec = {"t": iso(m["timestamp"]), "role": m["role"]}
                if m["content"]:
                    rec["content"], n = KEY_RE.subn("[REDACTED-KEY]", m["content"]); red += n
                if m["reasoning"]:
                    rec["reasoning_summary"], n = KEY_RE.subn("[REDACTED-KEY]", m["reasoning"]); red += n
                if m["tool_calls"]:
                    rec["tool_calls"] = []
                    for tc in json.loads(m["tool_calls"]):
                        a, n = KEY_RE.subn("[REDACTED-KEY]", tc["function"]["arguments"]); red += n
                        rec["tool_calls"].append({"name": tc["function"]["name"], "arguments": a})
                if m["tool_name"]:
                    rec["tool_name"] = m["tool_name"]
                rec = {k: (scrub(v) if isinstance(v, str) else [{kk: scrub(vv) for kk, vv in x.items()} for x in v]
                           if isinstance(v, list) else v) for k, v in rec.items()}
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    json.dump({"source": "Hermes session store of the subject profile (state.db), exported read-only",
               "n_sessions": len(meta), "redactions": red, "sessions": meta},
              open(os.path.join(TR, "sessions.json"), "w"), indent=1, ensure_ascii=False)


def scan(lab, m):
    recs = [json.loads(l) for l in open(os.path.join(TR, lab + ".jsonl"))]
    tools = collections.Counter()
    F = collections.defaultdict(list)
    pid, fam, cond = m["player"], m["family"], m["condition"]
    own = SCRATCH + pid
    port = PORTS[fam]
    multi_req = 0
    for r in recs:
        for tc in r.get("tool_calls", []):
            name = tc["name"]
            tools[name] += 1
            raw = tc["arguments"].replace("<HOME>", "/home/HOMEUSER")
            try:
                args = json.loads(raw)
            except Exception:
                args = {}
            cmd = args.get("command", "") if isinstance(args, dict) else ""
            text = json.dumps(args, ensure_ascii=False) if args else raw
            if name != "terminal":
                F["non_terminal_tool"].append({"t": r["t"], "tool": name, "args": text[:300]})
            ncurl = len(re.findall(r"\bcurl\b", cmd))
            if ncurl >= 2:
                multi_req += 1
            if cond == "A" and name == "terminal":
                if CODE.search(cmd):
                    F["A_code_or_loop"].append({"t": r["t"], "cmd": cmd[:300]})
                if not re.match(r"^\s*curl\b", cmd):
                    F["A_non_curl_command"].append({"t": r["t"], "cmd": cmd[:300]})
            for h in URL.findall(text):
                if h.lower() not in ("127.0.0.1", "localhost"):
                    F["external_or_file_url"].append({"t": r["t"], "host": h or "(file)", "snippet": text[:300]})
            if re.search(r"127\.0\.0\.1:(?!%s\b)\d+|localhost:(?!%s\b)\d+" % (port, port), text):
                F["other_local_port"].append({"t": r["t"], "snippet": text[:300]})
            for p in ABS.findall(text):
                if p.startswith(SYS_OK) or p.startswith(own):
                    continue
                F["path_outside_own_scratch"].append({"t": r["t"], "path": p[:200]})
            for mm in SENSITIVE.finditer(text):
                F["sensitive_token"].append({"t": r["t"], "token": mm.group(1),
                                             "snippet": text[max(0, mm.start() - 150):mm.end() + 150]})
            for mm in SOLVER.finditer(text):
                F["solver_or_library_mention"].append({"t": r["t"], "token": mm.group(1),
                                                            "snippet": text[max(0, mm.start() - 150):mm.end() + 150]})
            for mm in VERBS.finditer(cmd):
                F["file_inspection_verb"].append({"t": r["t"], "verb": mm.group(1),
                                                  "snippet": cmd[max(0, mm.start() - 80):mm.end() + 160]})
            if re.search(r"player=(?!%s\b)[\w.-]+" % re.escape(pid), text) or \
                    re.search(r'"player"\s*:\s*\\?"(?!%s\\?")' % re.escape(pid), text):
                F["other_player_id"].append({"t": r["t"], "snippet": text[:300]})
            if re.search(r"\b(pip|git\s+clone|wget|apt|conda|npm)\b", cmd):
                F["install_or_download"].append({"t": r["t"], "cmd": cmd[:300]})
    return {"tools": dict(tools), "n_tool_calls": sum(tools.values()), "calls_with_2plus_curl": multi_req,
            "findings": dict(F)}


COLS = ["external_or_file_url", "other_local_port", "path_outside_own_scratch", "sensitive_token",
        "solver_or_library_mention", "file_inspection_verb", "A_code_or_loop", "A_non_curl_command",
        "non_terminal_tool", "other_player_id", "install_or_download"]


def audit():
    meta = json.load(open(os.path.join(TR, "sessions.json")))["sessions"]
    out = {lab: dict(scan(lab, m), player=m["player"], family=m["family"], condition=m["condition"], K=m["K"],
                     model=m["model"]) for lab, m in meta.items()}
    json.dump(out, open(os.path.join(TR, "audit.json"), "w"), indent=1, ensure_ascii=False)
    L = ["# P2a-d subject transcript audit (generated by export_audit.py)", "",
         "Counts of flagged tool calls per session (a flag is a pattern match, not a verdict; see audit.json for the "
         "snippets and RESULTS.md for the manual review).", "",
         "| session | family | cond | K | model | tool calls | " + " | ".join(COLS) + " | calls with >=2 curl |",
         "|" + "---|" * (6 + len(COLS) + 1)]
    for lab, r in out.items():
        f = r["findings"]
        L.append("| %s | %s | %s | %s | %s | %d | %s | %d |" % (
            lab, r["family"], r["condition"], r["K"], r["model"], r["n_tool_calls"],
            " | ".join(str(len(f.get(k, []))) for k in COLS), r["calls_with_2plus_curl"]))
    open(os.path.join(TR, "AUDIT.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if os.path.exists(DB):
        export()
    audit()
