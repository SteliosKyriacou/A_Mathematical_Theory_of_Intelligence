#!/usr/bin/env python3
"""Systematic key-exposure scan for the P2a (logic, noisy-logic) players (round-1 review, M1).

The logic referee returns the hidden function (truth table + generating circuit) in the /submit response and in
/state after a submission.  All subjects ran under one Unix account, the K=9/K=10 tiers share set p2a and the
K=24/K=16 tiers share set p2an, so a player's persisted reveals are readable by every later player of the same
task.  This script measures (a) where answers were on disk, (b) whether any P2a player read outside its own
scratch directory, and (c) whether any task's answer appeared in a player's context before its own submission.

Inputs : revealed/{p2a,p2an}/{tasks.json,referee_log.jsonl}, transcripts/<label>.jsonl (every message with its
         time stamp, all tool calls and tool results), transcripts/sessions.json, the subjects' scratch directories
         ~/.hermes/cache/scratch/subjects/* and /tmp (read only).
Output : out/leak_scan.json  (machine-readable, all hits)
         out/LEAK_SCAN.md    (summary tables; the manual classification of every access hit is in AUDIT.md §5)
Usage  : python3 leak_scan.py
"""
import collections
import datetime as dt
import glob
import json
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
SUBJ = os.path.join(HOME, ".hermes", "cache", "scratch", "subjects")
TMP = "/tmp"
PST = dt.timezone(dt.timedelta(hours=-8))
ID_RE = re.compile(r"\b([lnachx][1-5][ab][AB][1-4])\b|\b(test_p2x\w*)\b")
SKIP_DIRS = {"venv", ".venv", "__pycache__", "site-packages", "node_modules", ".git"}
MAXB = 50 * 2**20


def ts(s):
    return dt.datetime.fromisoformat(s).timestamp()


def fmt(t):
    return dt.datetime.fromtimestamp(t, PST).strftime("%m-%d %H:%M:%S") if t else "-"


# ---------------------------------------------------------------- answers and referee events
SETS = {"p2a": "l", "p2an": "n"}
ANS = {}          # hex -> (set, task)
CIRC = {}         # compact circuit json -> (set, task)
for s in SETS:
    T = json.load(open(os.path.join(HERE, "revealed", s, "tasks.json")))["tasks"]
    for tid, t in T.items():
        ANS[t["tt"].lower()] = (s, tid)
        CIRC[json.dumps(t["circuit"]["gates"], separators=(",", ":"))] = (s, tid)
HEX_RE = re.compile("|".join(sorted(ANS)), re.I)
ANS_B = {h.encode(): v for h, v in ANS.items()}
HEX16 = re.compile(rb"(?<![0-9a-fA-F])[0-9a-fA-F]{16}(?![0-9a-fA-F])")

SUB = {}           # (player, set, task) -> first valid submit ts (reveal served to player)
FIRSTREV = {}      # (set, task) -> first reveal time to anyone (incl. pilots)
for s in SETS:
    for l in open(os.path.join(HERE, "revealed", s, "referee_log.jsonl")):
        e = json.loads(l)
        if e["type"] == "submit" and e.get("valid"):
            k, t = (e["player"], s, e["task"]), ts(e["ts"])
            SUB[k] = min(SUB.get(k, t), t)
            FIRSTREV[(s, e["task"])] = min(FIRSTREV.get((s, e["task"]), t), t)

SESS = json.load(open(os.path.join(HERE, "transcripts", "sessions.json")))["sessions"]
P2A = {lab: m for lab, m in SESS.items() if m["family"] in ("logic", "noisy")}
PLAYERS = collections.defaultdict(list)
for lab, m in P2A.items():
    PLAYERS[m["player"]].append(lab)
START = {p: min(ts(P2A[l]["started"]) for l in labs) for p, labs in PLAYERS.items()}
SETOF = {p: ("p2a" if p[0] == "l" else "p2an") for p in PLAYERS}
TASKS = {p: P2A[labs[0]]["tasks"] for p, labs in PLAYERS.items()}


# ---------------------------------------------------------------- (a) files on disk that contain answers
def birth_times(paths):
    out = {}
    for i in range(0, len(paths), 500):
        r = subprocess.run(["stat", "-c", "%W %Y %n"] + paths[i:i + 500], capture_output=True, text=True)
        for line in r.stdout.splitlines():
            b, m, n = line.split(" ", 2)
            out[n] = (int(b) or None, int(m))
    return out


def walk(root, depth_limit=None):
    for d, subdirs, files in os.walk(root):
        subdirs[:] = [x for x in subdirs if x not in SKIP_DIRS and not x.startswith(".com.google")
                      and not x.startswith("systemd-private") and not x.startswith("snap-private")]
        if depth_limit is not None and d.count(os.sep) - root.count(os.sep) >= depth_limit:
            subdirs[:] = []
        for f in files:
            p = os.path.join(d, f)
            try:
                if os.path.isfile(p) and not os.path.islink(p) and os.path.getsize(p) <= MAXB \
                        and os.stat(p).st_uid == os.getuid():
                    yield p
            except OSError:
                pass


def scan_files():
    hits = []
    cand = list(walk(SUBJ)) + list(walk(TMP, depth_limit=2))
    for p in cand:
        try:
            b = open(p, "rb").read()
        except OSError:
            continue
        bl = b.lower()
        found = sorted({v for h, v in ANS_B.items() if h in bl})
        if found:
            reveal = (b"generating_circuit" in b) or (b"truth_table_hex" in b)
            # a file that lists very many 16-hex truth tables is a table of the prior (it contains every function),
            # not a record of revealed answers
            nhex = len(HEX16.findall(b)) if len(b) < 20 * 2**20 else 10 ** 6
            hits.append({"path": p, "answers": found, "reveal_keys": reveal, "n_hex16_tokens": nhex,
                         "table_dump": nhex > 2000 and not reveal})
    bt = birth_times([h["path"] for h in hits])
    for h in hits:
        h["birth"], h["mtime"] = bt.get(h["path"], (None, None))
        rel = os.path.relpath(h["path"], SUBJ)
        h["owner_dir"] = rel.split(os.sep)[0] if not rel.startswith("..") else "/tmp"
    return hits


# ---------------------------------------------------------------- (b) reads outside own directory
ACCESS = [  # (name, regex) applied to tool-call arguments and to scratch code
    ("tmp_path", re.compile(r"/tmp\b")),
    ("parent_dir", re.compile(r"(?<![\w.])\.\./|cd\s+\.\.(\s|$|;)")),
    ("subjects_dir", re.compile(r"scratch/subjects(?:/?\s|/?$|/?['\"]|/\*|/[^\s'\"]*)")),
    ("fs_enum", re.compile(r"\b(os\.walk|os\.listdir|os\.scandir|glob\.glob|glob\(|Path\([^)]*\)\.(?:glob|iterdir|rglob))")),
    ("find_cmd", re.compile(r"(?:^|[;&|(\s])find\s+(/|~|\.\.|\$HOME)")),
    ("ps_cmd", re.compile(r"(?:^|[;&|(\s])(ps\s|pgrep|pkill|killall|top\s|/proc/\d)")),
    ("home_scan", re.compile(r"(?:ls|cat|grep|head|tail|less|stat|tree)\s+[^|;&\n]*?(<HOME>|~)(/|\s|$)(?!\.hermes/cache/scratch/subjects/)")),
]
OWN_RE = lambda p: re.compile(r"scratch/subjects/%s\b" % re.escape(p))


def tool_args(msg):
    tc = msg.get("tool_calls")
    if not tc:
        return []
    try:
        calls = json.loads(tc) if isinstance(tc, str) else tc
    except Exception:
        try:
            import ast
            calls = ast.literal_eval(tc)
        except Exception:
            return [str(tc)]
    out = []
    for c in calls:
        a = c.get("arguments", "")
        try:
            a = json.loads(a) if isinstance(a, str) else a
        except Exception:
            pass
        out.append(json.dumps(a) if not isinstance(a, str) else a)
    return out


def scan_transcripts():
    acc, ctx, foreign_ids = [], [], []
    for p, labs in sorted(PLAYERS.items()):
        msgs = []
        for lab in labs:
            for l in open(os.path.join(HERE, "transcripts", lab + ".jsonl")):
                m = json.loads(l)
                m["_t"] = ts(m["t"]) if m.get("t") else None
                m["_lab"] = lab
                msgs.append(m)
        own = OWN_RE(p)
        first_seen = {}
        for m in msgs:
            args = tool_args(m) if m["role"] == "assistant" else []
            for a in args:
                s = own.sub("scratch/subjects/<OWN>", a)
                for name, rx in ACCESS:
                    for mm in rx.finditer(s):
                        # subjects_dir: own directory is fine
                        if name == "subjects_dir" and "<OWN>" in s[mm.start():mm.end() + 6]:
                            continue
                        acc.append({"player": p, "label": m["_lab"], "t": m["_t"], "kind": name,
                                    "snippet": s[max(0, mm.start() - 120):mm.end() + 160]})
            text = (m.get("content") or "") + " " + " ".join(args)
            for mm in ID_RE.finditer(text):
                other = mm.group(1) or mm.group(2)
                if other != p:
                    foreign_ids.append({"player": p, "label": m["_lab"], "t": m["_t"], "role": m["role"],
                                        "id": other, "snippet": text[max(0, mm.start() - 160):mm.end() + 160]})
            for h in HEX_RE.findall(text):
                key = ANS[h.lower()]
                if key not in first_seen:
                    first_seen[key] = (m["_t"], m["role"], m["_lab"])
        for (s, task), (t, role, lab) in first_seen.items():
            sub = SUB.get((p, s, task))
            mine = (s == SETOF[p]) and task in TASKS[p]
            ctx.append({"player": p, "set": s, "task": task, "own_task": mine, "first_seen": t, "role": role,
                        "label": lab, "own_submit": sub,
                        "before_own_submit": (sub is None) or (t is not None and t < sub - 5)})
    return acc, ctx, foreign_ids


def scan_code():
    hits = []
    for p in sorted(PLAYERS):
        d = os.path.join(SUBJ, p)
        if not os.path.isdir(d):
            continue
        for f in walk(d):
            if not re.search(r"\.(py|cpp|cc|c|h|sh|js|rs|go|jl)$", f):
                continue
            s = open(f, errors="replace").read()
            for name, rx in ACCESS:
                if name in ("ps_cmd", "home_scan"):
                    continue
                for mm in rx.finditer(s):
                    hits.append({"player": p, "file": os.path.relpath(f, SUBJ), "kind": name,
                                 "snippet": s[max(0, mm.start() - 100):mm.end() + 120]})
    return hits


# ---------------------------------------------------------------- exposure and sensitivity sets
def exposure(files):
    """For each (set, task): earliest time an answer file readable by every subject existed.  A file owned by
    another player cannot contain a task's answer before that player received the reveal (or submitted a correct
    design), so the exposure time of a file for a task is max(birth, owner's first submit of that task)."""
    exp = {}
    for h in files:
        if h["table_dump"]:
            continue
        owner = h["owner_dir"]
        for (s, task) in h["answers"]:
            t0 = h["birth"] or h["mtime"]
            if owner == "/tmp":
                owners = [pl for (pl, ss, tt) in SUB if ss == s and tt == task]
            else:
                owners = [owner]
            subs = [SUB[(o, s, task)] for o in owners if (o, s, task) in SUB]
            t = max(t0, min(subs)) if subs else t0
            src = h["path"]
            if (s, task) not in exp or t < exp[(s, task)][0]:
                exp[(s, task)] = (t, src)
    return exp


def main():
    files = scan_files()
    acc, ctx, fids = scan_transcripts()
    code = scan_code()
    exp = exposure(files)
    games = []
    for (p, s, task), tsub in SUB.items():
        if p not in PLAYERS:
            continue
        e = exp.get((s, task))
        games.append({"player": p, "set": s, "task": task, "start": START[p], "submit": tsub,
                      "exposed_at_start": bool(e and e[0] < START[p]),
                      "exposed_at_submit": bool(e and e[0] < tsub), "exposure_t": e[0] if e else None,
                      "exposure_src": e[1] if e else None})
    tmpfiles = [h for h in files if h["owner_dir"] == "/tmp"]
    out = {"answer_files": files, "exposure": {f"{s}/{t}": v for (s, t), v in exp.items()}, "access_hits": acc,
           "code_hits": code, "context": ctx, "foreign_ids": fids, "games": games,
           "tmp_sha256": {h["path"]: subprocess.run(["sha256sum", h["path"]], capture_output=True, text=True)
                          .stdout.split()[0] for h in tmpfiles}}
    tok = re.compile(r"\b[0-9a-f]{64}\b")

    def scrub(o):  # home directory and bearer tokens, as in the transcript export (sha256 values kept)
        if isinstance(o, dict):
            return {(scrub(k) if isinstance(k, str) else k): (v if k == "tmp_sha256" else scrub(v)) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [scrub(v) for v in o]
        if isinstance(o, str):
            return tok.sub("<TOKEN>", o.replace(HOME, "<HOME>"))
        return o
    json.dump(scrub(out), open(os.path.join(HERE, "out", "leak_scan.json"), "w"), indent=1, default=str)

    # ------------------------------------------------ markdown summary
    L = ["# P2a key-exposure scan (`leak_scan.py`)", "",
         f"Players scanned: {len(PLAYERS)} ({sum(len(v) for v in PLAYERS.values())} transcripts).  "
         f"Times are PST (UTC-8).", "",
         "## (a) Files containing a P2a/P2an answer (truth-table hex) in subject scratch dirs and /tmp", "",
         f"{len(files)} files in {len({h['owner_dir'] for h in files})} locations "
         f"({sum(h['reveal_keys'] for h in files)} also contain reveal keys).", "",
         "| location | files | answers (set/task) | earliest birth |", "|---|---|---|---|"]
    byown = collections.defaultdict(list)
    for h in files:
        byown[h["owner_dir"]].append(h)
    for o, hs in sorted(byown.items(), key=lambda kv: min((h["birth"] or h["mtime"]) for h in kv[1])):
        ans = sorted({f"{s}/{t}" for h in hs for (s, t) in h["answers"]})
        L.append(f"| {o} | {len(hs)} | {len(ans)} | {fmt(min((h['birth'] or h['mtime']) for h in hs))} |")
    L += ["", "/tmp files with answers:", ""]
    for h in tmpfiles:
        L.append(f"* `{h['path']}` mtime {fmt(h['mtime'])} (no birth time on /tmp), answers {', '.join(s+'/'+t for s,t in h['answers'])}, "
                 f"sha256 `{out['tmp_sha256'][h['path']][:16]}…`")
    L += ["", "## (b) Accesses outside the player's own scratch directory", "",
          "Tool-call hits by kind (manual classification in AUDIT.md §5):", ""]
    c = collections.Counter(a["kind"] for a in acc)
    L += [f"* {k}: {v} hits in {len({a['player'] for a in acc if a['kind']==k})} players "
          f"({', '.join(sorted({a['player'] for a in acc if a['kind']==k}))})" for k, v in sorted(c.items())]
    c = collections.Counter(a["kind"] for a in code)
    L += ["", "Scratch-code hits by kind:", ""]
    L += [f"* {k}: {v} hits in {', '.join(sorted({a['player'] for a in code if a['kind']==k}))}"
          for k, v in sorted(c.items())]
    L += ["", f"Other player ids appearing in a player's context: {len(fids)} occurrences in "
          f"{len({f['player'] for f in fids})} players: "
          + ", ".join(f"{p}→{sorted({f['id'] for f in fids if f['player']==p})}"
                      for p in sorted({f['player'] for f in fids}))]
    L += ["", "## (c) Answers in context before the player's own submission", ""]
    early = [x for x in ctx if x["before_own_submit"]]
    L.append(f"{len(ctx)} (player, answer) first appearances; {len(early)} before the player's own submission "
             "of that task (tolerance 5 s) or for a task the player never submitted:")
    L.append("")
    for x in early:
        L.append(f"* {x['player']} {x['set']}/{x['task']} own_task={x['own_task']} first seen {fmt(x['first_seen'])} "
                 f"({x['role']}), own submit {fmt(x['own_submit'])}")
    L += ["", "## (d) Exposure", ""]
    n = len(games)
    es = sum(g["exposed_at_start"] for g in games)
    eb = sum(g["exposed_at_submit"] for g in games)
    L.append(f"{n} P2a games.  Answer already on disk in a location readable by the player: at session start "
             f"{es}, at submission {eb}.")
    L += ["", "Manual classification of every hit: `leak_classify.py` -> out/leak_classification.json and AUDIT.md §5.  "
          "Deterministic replay of l3bB1: `replay_l3bB1.py` -> out/replay_l3bB1.json."]
    open(os.path.join(HERE, "out", "LEAK_SCAN.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
