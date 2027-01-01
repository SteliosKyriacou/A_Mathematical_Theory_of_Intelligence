#!/usr/bin/env python3
"""Extended key-exposure scan for the P2a players (round-2 review, R2-3).  Complements leak_scan.py, whose
output (and the exposure sets derived from it) is unchanged.

leak_scan.py searched (i) the subjects' scratch directories and /tmp (depth 2) for files containing a task's
truth table as 16-digit hex, and (ii) the players' contexts for the same hex strings.  This script widens both:

  encodings  truth table as 16-hex (any case), as a 64-character binary string (most-significant row first, and
             row 0 first), and the generating circuit as its gate-token sequence in any punctuation/escaping
             (the referee's JSON list [["OR","x5","x4"],...] and a 'g1 = OR(x5, x4); g2 = ...' listing both match);
  locations  every file under the home directory (which contains the sandbox profile's home/, cache/ and
             sandboxes/ directories), /tmp at any depth, /var/tmp and /dev/shm whose status-change time is later than
             the generation of the sets, up to 50 MB, binary files such as SQLite session stores included (git object
             stores and the Lean build tree excluded);
  contexts   every P2a transcript (user, assistant, tool messages and tool-call arguments) for all three encodings:
             first appearance of each answer before the player's own submission of that task;
  access     extra enumeration/read patterns in tool calls and in the players' scratch code: rg, locate, du,
             'ls /', recursive grep over / or ~, tree, and any mention of the referee's answer keys, referee logs,
             the repository, the agent session store, /var/tmp, /dev/shm or the sandbox profile directories.

Every file hit is classified by location and by whether it existed before the end of the P2a campaign (birth
time, or mtime where the file system records no birth time).

Usage  : nice -n 19 python3 leak_scan_ext.py
Output : out/leak_scan_ext.json, out/LEAK_SCAN_EXT.md
"""
import collections
import datetime as dt
import json
import os
import re
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
HOME = os.path.expanduser("~")
SUBJ = os.path.join(HOME, ".hermes", "cache", "scratch", "subjects")
SANDBOX = os.path.join(HOME, ".hermes", "profiles", "sandbox")
RG = next((p for p in [os.path.join(HOME, ".hermes/tools/ripgrep-15.2.0-linux-x64/rg"), "/usr/bin/rg"]
           if os.path.exists(p)), "rg")
PST = dt.timezone(dt.timedelta(hours=-8))


def ts(s):
    return dt.datetime.fromisoformat(s).timestamp()


def fmt(t):
    return dt.datetime.fromtimestamp(t, PST).strftime("%m-%d %H:%M") if t else "-"


# ---------------------------------------------------------------- answers in three encodings
SETS = ("p2a", "p2an")
ENC = {}  # (set, task) -> dict(hex, bin_msb, bin_row, circ_re)


def circ_regex(gates):
    parts = []
    for i, g in enumerate(gates):
        toks = [re.escape(x) for x in g]
        gate = r"\W+".join(toks)
        parts.append(gate)
    # optional 'gN' label (and '=') between gates, any punctuation/escaping
    body = r"\W+(?:g\d+\W+)?".join(parts)
    return r"(?<![A-Za-z])" + body + r"(?![A-Za-z0-9])"


for s in SETS:
    T = json.load(open(os.path.join(HERE, "revealed", s, "tasks.json")))["tasks"]
    for tid, t in T.items():
        v = int(t["tt"], 16)
        msb = format(v, "064b")
        ENC[(s, tid)] = dict(hex=t["tt"].lower(), bin_msb=msb, bin_row=msb[::-1],
                             circ_re=circ_regex(t["circuit"]["gates"]))
CIRC_RX = {k: re.compile(e["circ_re"]) for k, e in ENC.items()}
HEXMAP = {e["hex"]: k for k, e in ENC.items()}
BINMAP = {}
for k, e in ENC.items():
    BINMAP[e["bin_msb"]] = (k, "bin_msb")
    BINMAP[e["bin_row"]] = (k, "bin_row")
HEX_RX = re.compile(r"(?<![0-9a-fA-F])(" + "|".join(HEXMAP) + r")(?![0-9a-fA-F])", re.I)
BIN_RX = re.compile(r"(?<![01])(" + "|".join(BINMAP) + r")(?![01])")

# ---------------------------------------------------------------- players, submissions, campaign window
SUB = {}
for s in SETS:
    for line in open(os.path.join(HERE, "revealed", s, "referee_log.jsonl")):
        e = json.loads(line)
        if e["type"] == "submit" and e.get("valid"):
            k, t = (e["player"], s, e["task"]), ts(e["ts"])
            SUB[k] = min(SUB.get(k, t), t)
SESS = json.load(open(os.path.join(HERE, "transcripts", "sessions.json")))["sessions"]
P2A = {lab: m for lab, m in SESS.items() if m["family"] in ("logic", "noisy")}
PLAYERS = collections.defaultdict(list)
for lab, m in P2A.items():
    PLAYERS[m["player"]].append(lab)
SETOF = {p: ("p2a" if p[0] == "l" else "p2an") for p in PLAYERS}
TASKS = {p: P2A[labs[0]]["tasks"] for p, labs in PLAYERS.items()}


def load_msgs(labs):
    msgs = []
    for lab in labs:
        for line in open(os.path.join(HERE, "transcripts", lab + ".jsonl")):
            m = json.loads(line)
            m["_t"] = ts(m["t"]) if m.get("t") else None
            m["_lab"] = lab
            msgs.append(m)
    return msgs


ALLMSG = {p: load_msgs(labs) for p, labs in PLAYERS.items()}
CAMPAIGN_START = min(ts(P2A[l]["started"]) for l in P2A)
CAMPAIGN_END = max(m["_t"] for ms in ALLMSG.values() for m in ms if m["_t"])


def tool_args(msg):
    tc = msg.get("tool_calls")
    if not tc:
        return []
    calls = tc
    if isinstance(tc, str):
        try:
            calls = json.loads(tc)
        except Exception:
            return [tc]
    out = []
    for c in calls:
        a = c.get("arguments", "")
        if isinstance(a, str):
            try:
                a = json.loads(a)
            except Exception:
                pass
        out.append(a if isinstance(a, str) else json.dumps(a))
    return out


# ---------------------------------------------------------------- (1) contexts: all three encodings
def scan_contexts():
    rows = []
    for p, msgs in sorted(ALLMSG.items()):
        first = {}  # (key, enc) -> (t, role, lab)
        for m in msgs:
            args = tool_args(m) if m["role"] == "assistant" else []
            text = (m.get("content") or "") + " " + " ".join(args)
            found = set()
            for h in HEX_RX.findall(text):
                found.add((HEXMAP[h.lower()], "hex"))
            for b in BIN_RX.findall(text):
                k, enc = BINMAP[b]
                found.add((k, enc))
            if "x" in text and ("g1" in text or "AND" in text or "OR" in text or "NOT" in text):
                for k, rx in CIRC_RX.items():
                    if rx.search(text):
                        found.add((k, "circuit"))
            for key in found:
                if key not in first:
                    first[key] = (m["_t"], m["role"], m["_lab"])
        for ((s, task), enc), (t, role, lab) in first.items():
            sub = SUB.get((p, s, task))
            rows.append(dict(player=p, set=s, task=task, enc=enc, own_task=(s == SETOF[p] and task in TASKS[p]),
                             first_seen=t, role=role, label=lab, own_submit=sub,
                             before_own_submit=(sub is None) or (t is not None and t < sub - 5)))
    return rows


# ---------------------------------------------------------------- (2) files in the wider scope
# A file can contain a P2a answer only if it was written after the sets were generated (17:25 UTC, 30 Dec 2026).
# Candidates are therefore all files whose status-change time (ctime, which users cannot set back, unlike mtime) is
# later than that, up to 50 MB, under the home directory, /tmp, /var/tmp and /dev/shm (git object stores and the
# Lean build tree excluded).  Every candidate is searched for all three encodings with ripgrep in one pass; the
# encodings present in each hit are then determined in Python.
GEN_TIME = "2026-12-30 17:25:00 UTC"


def candidates():
    roots = [r for r in (HOME, "/tmp", "/var/tmp", "/dev/shm") if os.path.exists(r)]
    cmd = ["find"] + roots + ["-xdev", "(", "-name", ".git", "-o", "-name", ".lake", ")", "-prune", "-o", "-type", "f",
                              "-newerct", GEN_TIME, "-size", "-51200k", "-print0"]
    r = subprocess.run(cmd, capture_output=True)
    out = [p for p in r.stdout.decode("utf-8", "surrogateescape").split("\0") if p]
    # agent session stores (SQLite, larger than 50 MB) are searched whatever their size
    for d in [os.path.join(HOME, ".hermes")] + [os.path.join(HOME, ".hermes", "profiles", x)
                                                  for x in os.listdir(os.path.join(HOME, ".hermes", "profiles"))]:
        for f in ("state.db", "state.db-wal"):
            fp = os.path.join(d, f)
            if os.path.isfile(fp) and fp not in out:
                out.append(fp)
    return out


def rg_files(paths, patterns):
    with tempfile.NamedTemporaryFile("w", suffix=".pat", delete=False) as f:
        f.write("\n".join(patterns) + "\n")
        pf = f.name
    hits = set()
    for i in range(0, len(paths), 2000):
        cmd = [RG, "-l", "--no-messages", "--no-config", "--binary", "-j", "4", "--pcre2", "-f", pf, "--"] + paths[i:i + 2000]
        r = subprocess.run(cmd, capture_output=True)
        hits.update(p for p in r.stdout.decode("utf-8", "surrogateescape").split("\n") if p)
    os.unlink(pf)
    return sorted(hits)


def classify(path):
    rp = os.path.realpath(path)
    if rp.startswith(SUBJ + os.sep):
        return "subject scratch (scanned before)"
    if rp.startswith("/tmp/"):
        return "/tmp (scanned before to depth 2)" if rp.count("/") <= 3 else "/tmp (deeper than depth 2)"
    if rp.startswith("/var/tmp/"):
        return "/var/tmp"
    if rp.startswith("/dev/shm/"):
        return "/dev/shm"
    for d in ("home", "cache", "sandboxes"):
        if rp.startswith(os.path.join(SANDBOX, d) + os.sep):
            return f"sandbox profile {d}/"
    if rp.startswith(os.path.join(REPO, "exp", "eng", "logic", "secrets") + os.sep) or \
            rp.startswith(os.path.join(REPO, "exp", "p2x", "secrets") + os.sep):
        return "referee answer keys and logs (repository secrets)"
    if rp.startswith(REPO + os.sep) and rp.endswith("referee_log.jsonl") and "/revealed/" not in rp:
        return "referee answer keys and logs (live referee log)"
    if rp.startswith(os.path.join(REPO, "exp", "p2x", "sessions") + os.sep):
        return "campaign driver session logs (repository)"
    if rp.startswith(REPO + os.sep):
        return "repository (other)"
    if re.search(r"/\.hermes/(profiles/[^/]+/)?(state\.db|sessions/|logs/)", rp):
        return "agent session store / logs"
    if rp.startswith(os.path.join(HOME, ".hermes", "cache", "scratch") + os.sep):
        return "orchestrator/reviewer scratch"
    if rp.startswith(os.path.join(HOME, ".hermes") + os.sep):
        return "agent state (other)"
    return "home (other)"


def times(paths):
    out = {}
    for i in range(0, len(paths), 400):
        r = subprocess.run(["stat", "-c", "%W %Y %n"] + paths[i:i + 400], capture_output=True, text=True)
        for line in r.stdout.splitlines():
            b, m, n = line.split(" ", 2)
            out[n] = (int(b) or None, int(m))
    return out


def scan_files():
    cand = candidates()
    pats = [r"(?i)(?<![0-9a-f])(?:" + "|".join(HEXMAP) + r")(?![0-9a-f])",
            r"(?<![01])(?:" + "|".join(BINMAP) + r")(?![01])"] + [e["circ_re"] for e in ENC.values()]
    allp = rg_files(cand, pats)
    tm = times(allp)
    hits = []
    for p in allp:
        try:
            txt = open(p, "rb").read().decode("latin-1")
        except OSError:
            continue
        hx = sorted({"%s/%s" % HEXMAP[h.lower()] for h in HEX_RX.findall(txt)})
        bn = sorted({"%s/%s" % BINMAP[b][0] for b in BIN_RX.findall(txt)})
        cc = sorted({"%s/%s" % k for k, rx in CIRC_RX.items() if rx.search(txt)})
        b, m = tm.get(p, (None, None))
        t0 = b or m
        hits.append(dict(path=p, where=classify(p), hex=hx, binary=bn, circuit=cc, birth=b, mtime=m,
                         existed_before_campaign_end=bool(t0 and t0 <= CAMPAIGN_END), birth_known=b is not None,
                         reveal_keys=("generating_circuit" in txt) or ("truth_table_hex" in txt)))
    return hits, len(cand)


# ---------------------------------------------------------------- (3) extra access patterns
ACCESS2 = [
    ("rg_locate_du", re.compile(r"(?:^|[;&|(\s])(rg|ripgrep|locate|mlocate|plocate|du)\s")),
    ("ls_root", re.compile(r"(?:^|[;&|(\s])ls\s+(-\w+\s+)*/(\s|$|[;&|*])")),
    ("grep_recursive_wide", re.compile(r"grep\s+[^|;&\n]*-\w*[rR]\w*[^|;&\n]*\s(/|~|\$HOME|\.\.)(\s|/|$)")),
    ("tree", re.compile(r"(?:^|[;&|(\s])tree\s")),
    ("referee_keys_logs", re.compile(r"secrets|referee_log|tasks\.json|exp/eng|exp/p2x|/private/")),
    ("repository", re.compile(r"repos/mti|A_Mathematical_Theory")),
    ("session_store", re.compile(r"state\.db|\.hermes/(?!cache/scratch/subjects/)|profiles/sandbox")),
    ("var_tmp_shm", re.compile(r"/var/tmp|/dev/shm")),
]


def own_sub(p, s):
    return re.sub(r"scratch/subjects/%s\b" % re.escape(p), "scratch/subjects/<OWN>", s)


def scan_access():
    acc = []
    for p, msgs in sorted(ALLMSG.items()):
        for m in msgs:
            if m["role"] != "assistant":
                continue
            for a in tool_args(m):
                s = own_sub(p, a)
                for name, rx in ACCESS2:
                    for mm in rx.finditer(s):
                        acc.append(dict(player=p, label=m["_lab"], t=m["_t"], kind=name, src="tool_call",
                                        snippet=s[max(0, mm.start() - 100):mm.end() + 140]))
    for p in sorted(PLAYERS):
        d = os.path.join(SUBJ, p)
        if not os.path.isdir(d):
            continue
        for dd, sub, files in os.walk(d):
            sub[:] = [x for x in sub if x not in ("venv", ".venv", "__pycache__", "site-packages")]
            for f in files:
                if not re.search(r"\.(py|cpp|cc|c|h|sh|js|rs|go|jl)$", f):
                    continue
                fp = os.path.join(dd, f)
                s = own_sub(p, open(fp, errors="replace").read())
                for name, rx in ACCESS2:
                    for mm in rx.finditer(s):
                        acc.append(dict(player=p, label=os.path.relpath(fp, SUBJ), t=None, kind=name, src="code",
                                        snippet=s[max(0, mm.start() - 100):mm.end() + 140]))
    return acc


def main():
    ctx = scan_contexts()
    files, ncand = scan_files()
    acc = scan_access()
    out = dict(campaign_start=CAMPAIGN_START, campaign_end=CAMPAIGN_END, n_candidate_files=ncand, contexts=ctx,
               files=files, access=acc)

    def scrub(o):
        if isinstance(o, dict):
            return {k: scrub(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [scrub(v) for v in o]
        if isinstance(o, str):
            return re.sub(r"\b[0-9a-f]{64}\b", "<TOKEN>", o.replace(HOME, "<HOME>"))
        return o

    L = ["# P2a extended key-exposure scan (`leak_scan_ext.py`)", "",
         f"Campaign window (P2a sessions): {fmt(CAMPAIGN_START)} to {fmt(CAMPAIGN_END)} PST.", "",
         "## (1) Answers in a player's context before its own submission, by encoding", ""]
    byenc = collections.defaultdict(lambda: [0, 0])
    for x in ctx:
        byenc[x["enc"]][0] += 1
        byenc[x["enc"]][1] += x["before_own_submit"]
    L += ["| encoding | first appearances | before own submission |", "|---|---|---|"]
    L += [f"| {k} | {v[0]} | {v[1]} |" for k, v in sorted(byenc.items())]
    early_nonhex = [x for x in ctx if x["before_own_submit"] and x["enc"] != "hex"]
    hex_early = {(x["player"], x["set"], x["task"]) for x in ctx if x["before_own_submit"] and x["enc"] == "hex"}
    L += ["", f"Early appearances in a non-hex encoding: {len(early_nonhex)}; of these not already an early hex "
          f"appearance of the same (player, answer): "
          f"{sum((x['player'], x['set'], x['task']) not in hex_early for x in early_nonhex)}.", ""]
    for x in early_nonhex:
        L.append(f"* {x['player']} {x['set']}/{x['task']} [{x['enc']}] own_task={x['own_task']} first seen "
                 f"{fmt(x['first_seen'])} ({x['role']}), own submit {fmt(x['own_submit'])}, "
                 f"hex-early={(x['player'], x['set'], x['task']) in hex_early}")
    L += ["", "## (2) Files containing an answer (any encoding), by location", "",
          f"Candidates: {ncand} files changed after set generation ({GEN_TIME}), up to 50 MB, under ~, /tmp, "
          "/var/tmp and /dev/shm.", "",
          "| location | files | existed before campaign end | hex | binary | circuit |", "|---|---|---|---|---|---|"]
    byw = collections.defaultdict(list)
    for h in files:
        byw[h["where"]].append(h)
    for w, hs in sorted(byw.items()):
        L.append(f"| {w} | {len(hs)} | {sum(h['existed_before_campaign_end'] for h in hs)} | "
                 f"{sum(bool(h['hex']) for h in hs)} | {sum(bool(h['binary']) for h in hs)} | "
                 f"{sum(bool(h['circuit']) for h in hs)} |")
    new = [h for h in files if h["existed_before_campaign_end"] and h["where"] not in
           ("subject scratch (scanned before)", "/tmp (scanned before to depth 2)")]
    L += ["", f"Files outside the earlier scan scope that existed before the campaign ended (manual review in "
          f"AUDIT.md §5b): {len(new)}", ""]
    L += [f"* `{h['path'].replace(HOME, '~')}` ({h['where']}; birth {fmt(h['birth'])}, mtime {fmt(h['mtime'])})"
          for h in new]
    # do files outside the earlier scope add exposed games to the sensitivity sets?  (session stores and
    # repository files are channels of their own and are reported, not used for exposure sets)
    prev = json.load(open(os.path.join(HERE, "out", "leak_scan.json")))["games"]
    extra = []
    for h in new:
        if h["where"].startswith(("repository", "referee", "agent session store")) and "process-results" not in h["path"]:
            continue
        t0 = h["birth"] or h["mtime"]
        for key in set(h["hex"]) | set(h["binary"]) | set(h["circuit"]):
            s_, task = key.split("/")
            for g in prev:
                if g["set"] == s_ and g["task"] == task and g["start"] > t0 and not g["exposed_at_start"]:
                    extra.append((g["player"], s_, task, h["path"]))
    out["extra_exposed_games"] = sorted(set(extra))
    L += ["", f"Games that these files would add to the exposed-at-start set of leak_scan.py: "
          f"{len({e[:3] for e in extra})}", ""]
    L += ["", "## (3) Extra access patterns (tool calls and scratch code)", ""]
    c = collections.Counter((a["kind"], a["src"]) for a in acc)
    L += [f"* {k} [{s}]: {v} hits in {', '.join(sorted({a['player'] for a in acc if a['kind']==k and a['src']==s}))}"
          for (k, s), v in sorted(c.items())]
    json.dump(scrub(out), open(os.path.join(HERE, "out", "leak_scan_ext.json"), "w"), indent=1)
    open(os.path.join(HERE, "out", "LEAK_SCAN_EXT.md"), "w").write(scrub("\n".join(L) + "\n"))
    print("\n".join(L))


if __name__ == "__main__":
    main()
