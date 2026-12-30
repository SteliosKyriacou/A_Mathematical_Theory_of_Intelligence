#!/usr/bin/env python3
"""Scripted pilot session through the LIVE referee (players test_pilot_*; excluded from analysis).

  pilot_agent.py --player test_pilot_bayes [--tier hard] [--mode decision|blind] [--url http://127.0.0.1:8800]
The reference agent (refs.Bayes over the library) chooses experiments, sends them to /experiment, updates its
posterior with the returned symbols, and submits its posterior-optimal design; the script checks that every symbol
equals the library prediction in the (hidden, read from the answer key only for this check) true world and that the
referee's grade equals the library success.  Output: out/pilot_<player>.json.
"""
import argparse
import json
import os
import subprocess
import sys
import urllib.request

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np  # noqa: E402

import refs as R  # noqa: E402
import world as W  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def post(url, body):
    r = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=900) as f:
        return json.loads(f.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--player", required=True)
    ap.add_argument("--tier", default="hard")
    ap.add_argument("--mode", default="decision")
    ap.add_argument("--url", default="http://127.0.0.1:8800")
    a = ap.parse_args()
    assert a.player.startswith("test"), "pilot players must be test*"
    subprocess.run([sys.executable, os.path.join(HERE, "players.py"), "add", "--player", a.player, "--replace"],
                   check=True, capture_output=True)
    L = R.Lib()
    tasks = json.load(open(os.path.join(W.SECRETS, "tasks.json")))["tasks"]
    with urllib.request.urlopen(a.url + "/tasks") as f:
        pub = {t["task"]: t for t in json.loads(f.read())["tasks"]}
    rows = []
    for tid in sorted(t for t in pub if pub[t]["tier"] == a.tier):
        spec = {**pub[tid], "tier": a.tier}
        wi = int(tasks[tid]["world_index"])               # used ONLY to verify the referee's answers
        S = L.success(spec)
        K = W.TIERS[a.tier]["K"] if a.mode != "blind" else 0
        ag = R.Bayes(L, S, a.mode if a.mode != "blind" else "decision", np.random.default_rng(0))
        match = True
        exps = []
        for k in range(K):
            e = ag.choose()
            q, si, ai = ag.Emeta[e]
            d = L.design(si, ai)
            r = post(a.url + "/experiment", {"task": tid, "player": a.player, **d, "quantity": q})
            sym = W.NC if r["symbol"] == "NC" else int(r["symbol"])
            match &= sym == int(L.SYM[q][si, ai, wi])
            exps.append([q, L.names[si], d["alpha"], sym])
            ag.observe(e, sym)
        si, ai, v = ag.decide()
        d = L.design(si, ai)
        r = post(a.url + "/submit", {"task": tid, "player": a.player, **d})
        lib_ok = bool(S[si, ai, wi])
        rows.append({"task": tid, "experiments": exps, "symbols_match_library": bool(match), "post_success": v,
                     "referee_success": r["success"], "library_success": lib_ok, "grade_matches": r["success"] == lib_ok,
                     "checks": r.get("checks")})
        print(tid, exps, "post", round(v, 3), "referee", r["success"], "library", lib_ok, flush=True)
    summ = {"player": a.player, "tier": a.tier, "mode": a.mode, "n": len(rows),
            "success": sum(r["referee_success"] for r in rows),
            "all_symbols_match": all(r["symbols_match_library"] for r in rows),
            "all_grades_match": all(r["grade_matches"] for r in rows), "rows": rows}
    W.save_json(summ, os.path.join(W.OUT, f"pilot_{a.player}.json"))
    print({k: v for k, v in summ.items() if k != "rows"})


if __name__ == "__main__":
    main()
