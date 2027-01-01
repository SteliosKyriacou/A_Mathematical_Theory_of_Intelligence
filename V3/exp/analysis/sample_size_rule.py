#!/usr/bin/env python3
"""Pre-specified sample-size rule (PREREG §4 + amendment A2 of §11), computed on PUBLIC pilot items only.

  sample_size_rule.py run --family bs [--n 40] [--workers 2]     -> analysis/out/sample_size_<family>.json
  sample_size_rule.py summary                                    -> analysis/out/sample_size_rule.json + table

Rule (fixed before any evaluation set exists; amendment A2):
  For every probe cell (family, cfg) of the Core and Full-extension stages (full tasks and the P2e HF full task
  excluded: n for them is fixed by the plan), draw n = 40 pilot items from the published generator with the public
  seed sha256('mti-v3-pilot-ss') (set 'pilot-ss'; never evaluation items) and score two reference agents on each
  item exactly as subjects are scored: the oracle (exact beliefs and Bayes actions; BS acquisition: the K-question
  menu-search strategy of analysis/sstar.py; LG/HY acquisition: the information-greedy queries) and the random
  agent.  The item score X is the score the cell's component is built from (knowledge/decision: C; interpretation:
  B; acquisition: A).  sigma_d is the SD of paired item differences between two agents whose pooled success differs
  by delta = 0.2 bits, modelled as the oracle and a mixture agent that plays the random agent's action on a random
  fraction lambda of the items (lambda chosen so that log2(mean X_oracle / mean X_mix) = 0.2):
      sigma_d^2 = lambda E[(X_o - X_r)^2] - lambda^2 (E[X_o - X_r])^2.
  Scale: V3/scripts/power_v3.py plans with sigma_d = 0.25 at base success 0.5 (PREREG §4 calls this '0.25 bits');
  the rule therefore compares the base-rate-normalised sigma~_d = 0.5 sigma_d / mean(X_o) with 0.35.
  Decision: a family's probe n (all its probe cells, both stages) is multiplied by 1.5 iff sigma~_d > 0.35 in ANY of
  its probe cells; otherwise n is unchanged (n is never reduced).  The pilot sessions (test players) are reported
  alongside (descriptive: 2 items per cell).
"""
import argparse
import hashlib
import json
import math
import os
import sys
import time
from multiprocessing import get_context

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V3EXP = os.path.dirname(HERE)
sys.path.insert(0, V3EXP)
sys.path.insert(0, HERE)
import campaigns as CA  # noqa: E402
import items as IT  # noqa: E402
from fam import paths, registry  # noqa: E402

OUT = os.path.join(HERE, "out")
SET = "pilot-ss"
SEED_HEX = hashlib.sha256(b"mti-v3-pilot-ss").hexdigest()
DELTA = 0.2
THRESH = 0.35
COMP = {"knowledge": "C", "dec": "C", "interp": "B", "acq": "A"}


def probe_cells(family):
    cfgs = []
    for st in ("core", "full-extension"):
        for c in CA.CAMPAIGNS[st]["cells"]:
            if c["family"] != family:
                continue
            P = registry.PROBE_CONFIGS[family][c["cfg"]]
            if P["probe"] == "full" or P.get("external"):
                continue
            if c["cfg"] not in cfgs:
                cfgs.append(c["cfg"])
    return cfgs


def _score_item(args):
    family, it = args
    F = registry.get(family)
    it = dict(it, params=dict(registry.PROBE_CONFIGS[family][it["cfg"]]))
    probe = it["probe"]
    key = COMP[probe]
    seed = int(it["seed"][:8], 16)
    r = registry.oracle_run(F, it, "random", seed=seed)
    if family == "bs" and probe == "acq":
        import sstar as SS
        K = it["params"]["K"]
        o = {"A": SS.bs_sstar_item(it, K, n=20000, seed=seed)["sstar"]} if K <= 2 else \
            {"A": SS.bs_sstar_item(it, K, n=20000, seed=seed)["sstar"]}
    else:
        o = registry.oracle_run(F, it, "oracle", seed=seed)
    return {"item": it["id"], "cfg": it["cfg"], "X_oracle": o.get(key), "X_random": r.get(key)}


def stats(rows):
    xo = np.array([r["X_oracle"] for r in rows if r["X_oracle"] is not None and r["X_random"] is not None], float)
    xr = np.array([r["X_random"] for r in rows if r["X_oracle"] is not None and r["X_random"] is not None], float)
    if len(xo) < 2 or xo.mean() <= 0:
        return {"n": int(len(xo)), "note": "degenerate"}
    mo, mr = xo.mean(), xr.mean()
    gap = mo - mr
    lam = min(1.0, mo * (1 - 2 ** -DELTA) / gap) if gap > 0 else float("nan")
    dd = xo - xr
    s2 = lam * np.mean(dd ** 2) - lam ** 2 * np.mean(dd) ** 2 if gap > 0 else float("nan")
    sd = math.sqrt(max(s2, 0)) if gap > 0 else float("nan")
    return {"n": int(len(xo)), "mean_oracle": float(mo), "mean_random": float(mr), "lambda": float(lam),
            "sigma_d": sd, "sigma_d_norm": 0.5 * sd / mo if gap > 0 else float("nan"),
            "sd_item_oracle": float(xo.std(ddof=1)), "trigger": bool(gap > 0 and 0.5 * sd / mo > THRESH),
            "note": "" if gap > 0 else "random agent not worse than oracle on average: no delta-contrast; "
                                       "sigma_d not defined (rule not triggered)"}


def run(family, n, workers, cfgs=None):
    cfgs = cfgs or probe_cells(family)
    path = os.path.join(paths.SETS, SET, family + ".jsonl")
    res_path = os.path.join(OUT, "sample_size_%s.json" % family)
    res = json.load(open(res_path)) if os.path.exists(res_path) else {"family": family, "cells": {}}
    for cfg in cfgs:
        if res["cells"].get(cfg, {}).get("stats", {}).get("n", 0) >= n:
            continue
        t0 = time.time()
        have = {json.loads(l)["id"]: json.loads(l) for l in open(path)} if os.path.exists(path) else {}
        ids = ["%s-%s-%03d" % (family, cfg, i) for i in range(1, n + 1)]
        if not all(i in have for i in ids):
            items = IT.gen_items(family, cfg, n, SEED_HEX, SET, workers=workers)
            IT.write_items(items, path)
            have = {json.loads(l)["id"]: json.loads(l) for l in open(path)}
        its = [have[i] for i in ids]
        if workers > 1:
            with get_context("fork").Pool(workers) as pool:
                rows = pool.map(_score_item, [(family, it) for it in its])
        else:
            rows = [_score_item((family, it)) for it in its]
        res["cells"][cfg] = {"rows": rows, "stats": stats(rows), "secs": round(time.time() - t0, 1)}
        json.dump(res, open(res_path, "w"), indent=1)
        print(family, cfg, res["cells"][cfg]["stats"], flush=True)


def summary():
    out = {"rule": "n x 1.5 for a family iff sigma~_d > %.2f in any of its probe cells (amendment A2)" % THRESH,
           "families": {}}
    lines = ["| family | cfg | n | mean X oracle | mean X random | lambda | sigma_d | sigma~_d | trigger |",
             "|---|---|---|---|---|---|---|---|---|"]
    for fam in ("bs", "lg", "lgn", "hy", "af", "ct", "hf"):
        f = os.path.join(OUT, "sample_size_%s.json" % fam)
        cells = probe_cells(fam)
        if not os.path.exists(f):
            out["families"][fam] = {"status": "pending", "cells": cells}
            continue
        r = json.load(open(f))
        done = {c: r["cells"][c]["stats"] for c in cells if c in r["cells"]}
        trig = any(s.get("trigger") for s in done.values())
        complete = all(c in done and done[c].get("n", 0) >= 40 for c in cells)
        out["families"][fam] = {"status": "complete" if complete else "partial", "cells": done,
                                "multiplier": 1.5 if trig else (1.0 if complete else None)}
        for c, s in done.items():
            lines.append("| %s | %s | %d | %s | %s | %s | %s | %s | %s |" % (
                fam, c, s.get("n", 0), *["%.3f" % s[k] if isinstance(s.get(k), float) and math.isfinite(s[k]) else "–"
                                         for k in ("mean_oracle", "mean_random", "lambda", "sigma_d", "sigma_d_norm")],
                s.get("trigger")))
    json.dump(out, open(os.path.join(OUT, "sample_size_rule.json"), "w"), indent=1)
    open(os.path.join(OUT, "sample_size_rule.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print({k: (v.get("status"), v.get("multiplier")) for k, v in out["families"].items()})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "summary"])
    ap.add_argument("--family")
    ap.add_argument("--cfgs", default="")
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.cmd == "run":
        run(a.family, a.n, a.workers, [c for c in a.cfgs.split(",") if c] or None)
    else:
        summary()


if __name__ == "__main__":
    main()
