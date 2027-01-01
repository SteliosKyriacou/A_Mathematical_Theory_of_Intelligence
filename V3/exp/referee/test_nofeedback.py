#!/usr/bin/env python3
"""No-feedback test of the live V3 probe referees (leakage audit, exp/p2e/INCIDENTS.md on main, SANDBOX.md).

Registers short-lived test players on PUBLIC pilot items through the driver's own token path (run.issue_token) and
checks that no response of /experiment, /belief, /submit or /state carries a grade or the true world: no key among
FORBIDDEN at any depth (the /item payload is exempt only where the probe hands the world over by design: HF/AF/BS/LG/HY
decision probes give the posterior or the world itself, which is the probe's input, not feedback).
  test_nofeedback.py         (referees must be running: bs 8810, lg 8811, hf 8816)      exit 0 = PASS
"""
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
V3EXP = os.path.dirname(HERE)
sys.path.insert(0, V3EXP)
import run as RUN  # noqa: E402
from fam.registry import PORTS  # noqa: E402

FORBIDDEN = {"success", "correct", "score", "scores", "C", "A", "B", "Y", "truth", "cfg", "tt", "theta", "world",
             "KL", "LS", "grade", "checks", "detail", "pass", "board_true", "ships"}
RES = []


def check(name, ok, extra=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  " + extra[:300]), flush=True)


def keys(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from keys(v)
    elif isinstance(o, list):
        for v in o:
            yield from keys(v)


def call(port, path, tok, body=None):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), headers={"Authorization": "Bearer " + tok,
                                 "Content-Type": "application/json"},
                                 data=None if body is None else json.dumps(body).encode(),
                                 method="GET" if body is None else "POST")
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


def session(family, cfg, steps):
    pid = "test_nofeedback_%s_%s" % (family, cfg)
    s = RUN.pilot_plan(family, cfg, "A", 1)
    s = dict(list(s.values())[0])
    if not s["items"]:
        check(f"{family}/{cfg}: pilot item available", False)
        return
    tok = RUN.issue_token(pid, s, 1800)
    iid = s["items"][0]
    port = PORTS[family]
    try:
        for path, body in steps(iid):
            r = call(port, path, tok, body)
            bad = FORBIDDEN & set(keys(r))
            check(f"{family}/{cfg} {path}: no grade/world in the response", not bad, "%s %s" % (bad, r))
        r = call(port, "/state?id=" + iid, tok)
        check(f"{family}/{cfg} /state: no grade/world", not (FORBIDDEN & set(keys(r))), str(r))
    finally:
        RUN.revoke(pid, s)


def bs_belief(occ_tiles):
    return {"occupancy": {t: 0.2 for t in occ_tiles}}


ALL = [r + str(c) for r in "ABCDEFGH" for c in range(1, 9)]


def main():
    session("bs", "knowledge", lambda i: [("/belief", {"item": i, "belief": bs_belief(ALL)}),
                                          ("/submit", {"item": i, "action": {"tile": "D4"}})])
    session("bs", "knowledge_public", lambda i: [("/belief", {"item": i, "belief": bs_belief(ALL)}),
                                                 ("/submit", {"item": i, "action": {"tile": "D4"}})])

    def full(i):
        st = [("/experiment", {"item": i, "query": {"kind": "tiles", "ship": "any", "tiles": ["A1", "A2"]}})]
        for t in ("A1", "C3", "E5", "G7", "B2"):
            st.append(("/experiment", {"item": i, "query": {"shot": t}}))
        return st
    session("bs", "full_fresh", full)
    session("lg", "dec", lambda i: [("/submit", {"item": i, "action": {"netlist": {"gates": [["AND", "x0", "x1"]],
                                                                                    "output": "g1"}}})])
    if os.environ.get("MTI_TEST_HF", "1") == "1":
        session("hf", "dec", lambda i: [("/submit", {"item": i, "action": {"shape": "ref_n63412", "alpha": 2.0}})])
    print("%d/%d PASS" % (sum(RES), len(RES)))
    sys.exit(0 if all(RES) else 1)


if __name__ == "__main__":
    main()
