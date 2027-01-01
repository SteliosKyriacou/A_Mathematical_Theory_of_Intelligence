"""Offline referee replay for re-executing subject scratch scripts (P2c round-1 review R1 M5).

Loaded automatically (sitecustomize) when this directory is on PYTHONPATH.  Replaces every HTTP call a subject script
makes (urllib.request.urlopen, and `curl` through subprocess.run / check_output) by an offline answer built from the
revealed referee log: a /query is answered with the reading the referee gave this player for the SAME experiment at
the same position in the task; a /submit with the recorded grade.  Nothing is sent over the network.  If a script asks
for a different experiment than the one recorded, or submits a different design, the replay records a divergence and
the call fails (the reading of an unrecorded experiment is unknown offline).

Env: REPLAY_PLAYER (player id), REPLAY_LOG (referee_log.jsonl), REPLAY_RECORD (jsonl of every served call).
Per-task replay position is kept in ./.replay_state.json so that several processes of one session share it.
"""
import io
import json
import os
import subprocess
import urllib.error
import urllib.parse
import urllib.request

_PLAYER = os.environ.get("REPLAY_PLAYER")
_LOG = os.environ.get("REPLAY_LOG")
_REC = os.environ.get("REPLAY_RECORD", "replay_record.jsonl")
_STATE = os.path.abspath(".replay_state.json")
_K = {"a": 4, "b": 3}


def _load():
    q, s = {}, {}
    for line in open(_LOG):
        r = json.loads(line)
        if r["player"] != _PLAYER:
            continue
        if r["kind"] == "query":
            q.setdefault(r["task"], []).append(r)
        elif r["kind"] == "submit":
            s[r["task"]] = r
    return q, s


_Q, _S = _load() if _PLAYER and _LOG else ({}, {})


def _norm_q(d):
    return (tuple(sorted(d.get("close") or [])), round(float(d.get("pump_speed", 1.0)), 4), int(d.get("tcv", 0)),
            str(d.get("node")))


def _norm_d(d):
    return (tuple(sorted((u["pipe"], int(u["diameter_mm"])) for u in d.get("upgrades") or [])),
            round(float(d.get("pump_speed")), 4))


def _state():
    return json.load(open(_STATE)) if os.path.exists(_STATE) else {}


def _save(st):
    json.dump(st, open(_STATE, "w"))


def _record(x):
    with open(_REC, "a") as f:
        f.write(json.dumps(x) + "\n")


def _answer(path, body):
    u = urllib.parse.urlparse(path)
    ep = u.path.strip("/")
    qs = dict(urllib.parse.parse_qsl(u.query))
    st = _state()
    K = _K[_PLAYER[2]]
    if ep == "query":
        t = body["task"]
        n = st.get(t, 0)
        rec = _Q.get(t, [])
        if n >= len(rec) or _norm_q(rec[n]["query"]) != _norm_q(body):
            _record({"ep": "query", "task": t, "n": n, "asked": body, "recorded": rec[n]["query"] if n < len(rec) else None,
                     "match": False})
            raise RuntimeError("REPLAY DIVERGENCE: query %s #%d not as recorded" % (t, n + 1))
        st[t] = n + 1
        _save(st)
        r = rec[n]["reading"]
        _record({"ep": "query", "task": t, "n": n, "asked": body, "match": True, "reading": r})
        return {"valid": True, "task": t, "query": rec[n]["query"], "reading": r,
                "pressure_interval_m": [4.0 * r, 4.0 * r + 4.0], "queries_used": n + 1, "queries_left": K - n - 1,
                "leakage_bits_used": 4.0 * (n + 1)}
    if ep == "submit":
        t = body["task"]
        rec = _S.get(t)
        ok = rec is not None and _norm_d(rec["design"]) == _norm_d(body)
        _record({"ep": "submit", "task": t, "asked": body, "recorded": rec and rec["design"], "match": ok})
        if not ok:
            raise RuntimeError("REPLAY DIVERGENCE: submit %s differs from the recorded design" % t)
        st[t + "_submitted"] = True
        _save(st)
        return dict(valid=True, task=t, design=rec["design"], **rec["grade"], queries_used=rec.get("queries_used"))
    if ep == "state":
        t = qs.get("task")
        if t is None:
            return {"player": _PLAYER, "tasks": sorted(_Q)}
        n = st.get(t, 0)
        return {"player": _PLAYER, "task": t, "budget": K, "queries_used": n, "queries_left": K - n,
                "submitted": bool(st.get(t + "_submitted")),
                "queries": [{"query": r["query"], "reading": r["reading"]} for r in _Q.get(t, [])[:n]]}
    _record({"ep": ep, "note": "unhandled endpoint answered with {}"})
    return {}


class _Resp(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def getcode(self):
        return 200


def _urlopen(req, *a, **k):
    if isinstance(req, str):
        url, data = req, None
    else:
        url, data = req.full_url, req.data
    body = json.loads(data.decode()) if data else None
    u = urllib.parse.urlparse(url)
    return _Resp(json.dumps(_answer(u.path + ("?" + u.query if u.query else ""), body)).encode())


urllib.request.urlopen = _urlopen
_run, _check_output = subprocess.run, subprocess.check_output


def _curl(cmd):
    url, data = None, None
    for i, c in enumerate(cmd):
        if c.startswith("http://") or c.startswith("https://"):
            url = c
        if c in ("-d", "--data") and i + 1 < len(cmd):
            data = cmd[i + 1]
    u = urllib.parse.urlparse(url)
    return json.dumps(_answer(u.path + ("?" + u.query if u.query else ""), json.loads(data) if data else None))


def _is_curl(cmd):
    return isinstance(cmd, (list, tuple)) and cmd and os.path.basename(str(cmd[0])) == "curl"


def run(cmd, *a, **k):
    if _is_curl(cmd):
        out = _curl(cmd)
        text = k.get("text") or k.get("universal_newlines")
        return subprocess.CompletedProcess(cmd, 0, out if text else out.encode(), "" if text else b"")
    if isinstance(cmd, str) and "curl" in cmd:
        raise RuntimeError("REPLAY: shell curl not supported: " + cmd)
    return _run(cmd, *a, **k)


def check_output(cmd, *a, **k):
    if _is_curl(cmd):
        out = _curl(cmd)
        return out if (k.get("text") or k.get("universal_newlines")) else out.encode()
    return _check_output(cmd, *a, **k)


subprocess.run, subprocess.check_output = run, check_output


# Round-2 addition: cap the size of every multiprocessing pool a player script creates (REPLAY_MAX_PROCS), so that
# several replays can share the host within a fixed worker budget.  The players' drivers split their work into chunks
# whose number does not depend on the pool size and collect results with Pool.map (order-preserving), so the pool size
# does not change any computed value.
import multiprocessing.pool as _mpp
_CAP = int(os.environ.get("REPLAY_MAX_PROCS", "0") or 0)
if _CAP > 0:
    _pool_init = _mpp.Pool.__init__

    def _capped_init(self, processes=None, *a, **k):
        processes = min(processes or os.cpu_count() or 1, _CAP)
        _pool_init(self, processes, *a, **k)

    _mpp.Pool.__init__ = _capped_init
