#!/usr/bin/env python3
"""Offline scoring: referee log + private item keys -> per-(player, item) scores (A, B, C, Y, LS, KL, ...).

  score.py --family bs --set pilot-v3 [--players test_v3_bs_knowledge] [--out FILE]
  (one family per process; default output data/<family>/<set>.scores.jsonl; already-scored rows are kept)
Reference agents: score.py --family bs --set pilot-v3 --reference oracle,random  plays the demo agents on every item
(no API cost) and scores them the same way (player ids ref_oracle / ref_random).
"""
import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V3EXP = os.path.dirname(HERE)
sys.path.insert(0, V3EXP)
from fam import paths, registry  # noqa: E402
from fam.base import jdump  # noqa: E402


def load_items(family, set_name):
    for base in (os.path.join(paths.SETS, set_name), os.path.join(paths.SECRETS, "sets", set_name)):
        f = os.path.join(base, family + ".jsonl")
        if os.path.exists(f):
            return {json.loads(l)["id"]: json.loads(l) for l in open(f)}
    raise SystemExit("no item file for %s/%s" % (family, set_name))


def games(family, set_name):
    g = {}
    f = os.path.join(paths.DATA, family, set_name + ".jsonl")
    if not os.path.exists(f):
        return g
    for line in open(f):
        r = json.loads(line)
        if r.get("kind") not in ("experiment", "sim", "belief", "submit"):
            continue
        k = (r["player"], r["item"])
        e = g.setdefault(k, {"tr": [], "belief": None, "action": None, "cfg": r.get("cfg"), "cond": r.get("cond"),
                             "n_exp": 0, "n_sim": 0, "beliefs": []})
        if r["kind"] == "experiment":
            e["tr"].append({kk: vv for kk, vv in r.items() if kk not in ("player", "item", "set", "cfg", "cond", "t",
                                                                          "kind", "query", "answer")})
            e["n_exp"] += 1
        elif r["kind"] == "sim":
            e["tr"].append({"sim": r.get("sim")})
            e["n_sim"] += 1
        elif r["kind"] == "belief":
            e["belief"] = r["belief"]
            e["beliefs"].append({"stage": r.get("stage"), "n_exp": r.get("n_exp"), "belief": r["belief"]})
        else:
            e["action"] = r["action"]
            e["t_submit"] = r["t"]
    return g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", required=True)
    ap.add_argument("--set", required=True)
    ap.add_argument("--players", default="")
    ap.add_argument("--reference", default="")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    F = registry.get(a.family)
    items = load_items(a.family, a.set)
    out = a.out or os.path.join(paths.DATA, a.family, a.set + ".scores.jsonl")
    done = set()
    if os.path.exists(out):
        done = {(json.loads(l)["player"], json.loads(l)["item"]) for l in open(out)}
    rows = []
    G = games(a.family, a.set)
    want = set(a.players.split(",")) if a.players else None
    for (pid, iid), e in sorted(G.items()):
        if (want and pid not in want) or (pid, iid) in done or e["action"] is None or iid not in items:
            continue
        it = dict(items[iid])
        it["params"] = dict(registry.PROBE_CONFIGS[a.family][it["cfg"]], **(it.get("params") or {}))
        t0 = time.time()
        multi = it["probe"] in getattr(F, "multi_belief_probes", ())
        sc = F.score(it, [t for t in e["tr"] if "sim" not in t], e["beliefs"] if multi else e["belief"],
                     e["action"] or None)
        if "sim_calls" in sc:
            sc["sim_calls"] = e["n_sim"]
        rows.append({"player": pid, "item": iid, "family": a.family, "set": a.set, "cfg": it["cfg"], "cond": e["cond"],
                     "n_exp": e["n_exp"], "score_s": round(time.time() - t0, 2), **sc})
        print(pid, iid, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in sc.items()
                         if k in ("A", "B", "C", "Y", "KL", "B_format")}, flush=True)
    for ref in [r for r in a.reference.split(",") if r]:
        for iid, it in items.items():
            pid = "ref_" + ref
            if (pid, iid) in done:
                continue
            it = dict(it)
            it["params"] = dict(registry.PROBE_CONFIGS[a.family][it["cfg"]], **(it.get("params") or {}))
            sc = registry.oracle_run(F, it, ref, seed=int(it["seed"][:8], 16))
            rows.append({"player": pid, "item": iid, "family": a.family, "set": a.set, "cfg": it["cfg"], "cond": "ref",
                         **sc})
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "a") as f:
        for r in rows:
            f.write(jdump(r) + "\n")
    print(len(rows), "rows ->", out)


if __name__ == "__main__":
    main()
