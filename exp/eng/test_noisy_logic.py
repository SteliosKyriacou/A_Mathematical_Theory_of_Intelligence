"""End-to-end test of the noisy-logic tier and the token budget cap (logic referee, TEST port only).

  python exp/eng/test_noisy_logic.py [--port 8795]
Starts exp/eng/logic/referee.py on the test port with MTI_LOGIC_NOISE=0.1, MTI_MAX_K=32, rules v2, a scratch log and
token file (never the live ports 8777-8794, never a tracked log), then checks:
  rules state eps and the worst-case bits per answer; /health reports noise_eps, max_K and tasks_sha256;
  /admin/issue rejects K above the cap (K=40) and returns K_effective for K=32 and K=24;
  a K=32 token gets exactly 32 queries (33rd -> 409), repeats of the same x consume budget and are re-noised
  (32 queries of one x give both answers, flip rate plausible for eps=0.1); a K=24 token gets 24;
  /state reports queries_used/left; after a restart the state is rebuilt from the log (budget still exhausted);
  logic/analyze.py on the scratch key + log writes to its per-set directory and leaves out/ and papers/ untouched.
Exit status 0 iff all checks pass.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ENG = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
FAILS = []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg, flush=True)
    if not cond:
        FAILS.append(msg)


def call(url, path, body=None, token=None):
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url + path, data=None if body is None else json.dumps(body).encode(), headers=h)
    try:
        with urllib.request.urlopen(req) as r:
            d = r.read().decode()
            return r.status, (json.loads(d) if r.headers.get_content_type() == "application/json" else d)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")


def start(env, port):
    p = subprocess.Popen([PY, "referee.py"], cwd=os.path.join(ENG, "logic"), env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    for _ in range(100):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1)
            return p
        except Exception:  # noqa: BLE001
            time.sleep(0.2)
    p.kill()
    sys.exit("referee did not start: " + p.stdout.read().decode()[-2000:])


def git_status():
    return subprocess.run(["git", "status", "--porcelain", "exp/eng/logic/out", "papers/p2_engineering/figs"],
                          cwd=os.path.dirname(os.path.dirname(ENG)), capture_output=True, text=True).stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8795)
    a = ap.parse_args()
    if 8777 <= a.port <= 8794:
        sys.exit("refusing to use a live referee port (8777-8794)")
    url = f"http://127.0.0.1:{a.port}"
    S = tempfile.mkdtemp(prefix="noisytest_", dir=os.environ.get("TMPDIR"))
    key = os.path.join(S, "tasks.json")
    shutil.copy(os.path.join(ENG, "logic", "secrets", "tasks.json"), key)   # a scratch copy of the key
    log, tok = os.path.join(S, "referee_log.jsonl"), os.path.join(S, "tokens.json")
    admin = subprocess.run([PY, os.path.join(ENG, "refauth.py"), "admin", "--tokens", tok], capture_output=True,
                           text=True, check=True).stdout.strip().split("=", 1)[1]
    env = dict(os.environ, MTI_PORT=str(a.port), MTI_LOG=log, MTI_TOKENS=tok, MTI_TASKS=key, MTI_RULES_VERSION="2",
               MTI_LOGIC_NOISE="0.1", MTI_NOISE_SEED="00" * 32, MTI_MAX_K="32", MTI_SIDE_LOG="off")
    before = git_status()
    p = start(env, a.port)
    try:
        _, rules = call(url, "/rules")
        check("eps = 0.1" in rules and "0.8480 bits" in rules and "CONSUMES budget" in rules
              and "noise-free" not in rules, "rules state eps = 0.1, log2(2(1-eps)) = 0.8480 bits, repeats consume budget")
        _, h = call(url, "/health")
        check(h.get("noise_eps") == 0.1 and h.get("max_K") == 32 and
              h.get("tasks_sha256") == hashlib.sha256(open(key, "rb").read()).hexdigest(),
              f"/health reports noise_eps, max_K and tasks_sha256 ({h.get('noise_eps')}, {h.get('max_K')})")
        c, r = call(url, "/admin/issue", {"player": "n40", "K": 40}, admin)
        check(c == 400, f"/admin/issue refuses K=40 above the cap ({c})")
        c, r32 = call(url, "/admin/issue", {"player": "n32", "K": 32}, admin)
        check(c == 200 and r32.get("K_effective") == 32, f"/admin/issue K=32 -> K_effective {r32.get('K_effective')}")
        c, r24 = call(url, "/admin/issue", {"player": "n24", "K": 24}, admin)
        check(c == 200 and r24.get("K_effective") == 24, "/admin/issue K=24 -> K_effective 24")
        ys = []
        for i in range(32):
            c, r = call(url, "/query", {"task": "lg01", "x": "101010"}, r32["token"])
            if c != 200:
                break
            ys.append(r["y"])
        check(len(ys) == 32, f"K=32 token: 32 queries of the same x accepted ({len(ys)})")
        c, r = call(url, "/query", {"task": "lg01", "x": "010101"}, r32["token"])
        check(c == 409, f"33rd query refused ({c})")
        minority = min(ys.count(0), ys.count(1))
        check(1 <= minority <= 10, f"repeats are re-noised: answers {ys.count(0)} x 0, {ys.count(1)} x 1 (eps = 0.1)")
        n24 = sum(call(url, "/query", {"task": "lg02", "x": f"{i % 64:06b}"[::-1]}, r24["token"])[0] == 200 for i in range(26))
        check(n24 == 24, f"K=24 token: exactly 24 of 26 queries accepted ({n24})")
        c, st = call(url, "/state?task=lg01", None, r32["token"])
        check(st.get("queries_used") == 32 and st.get("queries_left") == 0, "/state: 32 used, 0 left")
        c, r = call(url, "/submit", {"task": "lg01", "netlist": {"gates": [["AND", "x0", "x1"]], "output": "g1"}}, r32["token"])
        check(c == 200 and "success" in r, "submission graded")
    finally:
        p.terminate()
        p.wait()
    recs = [json.loads(line) for line in open(log)]
    check(all(r.get("eps") == 0.1 for r in recs if r["type"] == "query") and
          sum(r["type"] == "query" for r in recs) == 56, "log: 56 query records, each with eps")
    p = start(env, a.port)
    try:
        c, st = call(url, "/state?task=lg02", None, r24["token"])
        check(st.get("queries_used") == 24, f"state rebuilt from the log after restart ({st.get('queries_used')} used)")
    finally:
        p.terminate()
        p.wait()
    out = subprocess.run([PY, "analyze.py", "--tasks", key, "--log", log, "--include-test"], cwd=os.path.join(ENG, "logic"),
                         capture_output=True, text=True)
    sets = os.path.join(ENG, "logic", "out", "sets")
    made = [d for d in os.listdir(sets)] if os.path.isdir(sets) else []
    check(out.returncode == 0 and any(d.startswith("pilotkey-") for d in made),
          f"analyze.py on the scratch log wrote to logic/out/sets/ ({made})")
    check("paper figure not written" in out.stdout and "Reference agents on the same 20 tasks" in out.stdout,
          "no paper figure; pilot references used only because the key is byte-identical to the pilot key")
    check(git_status() == before, "tracked logic outputs and paper figures unchanged")
    for d in made:
        if d.startswith("pilotkey-"):
            shutil.rmtree(os.path.join(sets, d))
    shutil.rmtree(S)
    print("ALL NOISY-TIER TESTS PASSED" if not FAILS else f"{len(FAILS)} NOISY-TIER TESTS FAILED")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
