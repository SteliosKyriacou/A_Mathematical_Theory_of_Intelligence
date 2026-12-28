"""Post-build self-test: rerun the full table protocol (sim.polar, including the PACC polar files and the retry
path) with the current bin/xfoil on a set of (section, Re, Ncrit) polars and compare every point with the frozen
table data/xfoil_table.jsonl.  Exit status 0 only if every compared value is identical.

  python selftest_xfoil.py [n_polars=8] [seed=0]

Polars are drawn reproducibly from the 720 official (section, flow) jobs.  Each polar has up to 73 angles, so the
default compares ~550 points x 5 values (Cl, Cd, Cm, Top_Xtr, Bot_Xtr).  Output: out/xfoil_selftest.json.
"""
import json
import os
import random
import sys
import time

import sim
from common import FLOWS, OUT, SHAPE_INDEX, TABLE_JSONL


def main(n=8, seed=0):
    rows = []
    for line in open(TABLE_JSONL):
        r = json.loads(line)
        if tuple(r["shape"]) in SHAPE_INDEX and (r["re"], r["ncrit"]) in set(FLOWS):
            rows.append(r)
    pick = random.Random(seed).sample(rows, n)
    tot = same = 0
    missing = extra = 0
    per = []
    t0 = time.time()
    for r in pick:
        new = sim.polar(r["code"], r["re"], r["ncrit"])
        old = {round(float(a), 2): tuple(v) for a, v in r["polar"].items()}
        new = {round(float(a), 2): tuple(v) for a, v in new.items()}
        k_same = sum(1 for a in old if a in new and new[a] == old[a])
        missing += sum(1 for a in old if a not in new)
        extra += sum(1 for a in new if a not in old)
        tot += len(old)
        same += k_same
        per.append({"code": r["code"], "re": r["re"], "ncrit": r["ncrit"], "points_table": len(old),
                    "points_rebuilt": len(new), "identical": k_same})
        print(per[-1], flush=True)
    res = {"binary": sim.XFOIL, "binary_sha256": _sha(sim.XFOIL), "n_polars": n, "points_compared": tot,
           "points_identical": same, "missing_in_rebuild": missing, "extra_in_rebuild": extra,
           "seconds": round(time.time() - t0, 1), "polars": per}
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "xfoil_selftest.json"), "w"), indent=1)
    ok = same == tot and extra == 0
    print(f"{'PASS' if ok else 'FAIL'}: {same}/{tot} table points identical "
          f"(missing {missing}, extra {extra}) on {n} polars")
    return 0 if ok else 1


def _sha(p):
    import hashlib
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(main(int(a[0]) if a else 8, int(a[1]) if len(a) > 1 else 0))
