"""Precompute the XFOIL table: every design shape x every flow condition, polar on ALPHA_GRID.
Resumable (appends one JSON line per job to data/xfoil_table.jsonl). Usage: build_table.py [workers]"""
import json
import os
import sys
import time
from multiprocessing import Pool

from common import FLOWS, SHAPES, TABLE_JSONL, ALPHA_GRID, build_npz, code
import sim


def job(args):
    s, re, nc = args
    t0 = time.time()
    p = sim.polar(code(s), re, nc, alphas=ALPHA_GRID)
    return {"shape": list(s), "code": code(s), "re": re, "ncrit": nc,
            "polar": {f"{a:.2f}": list(v) for a, v in sorted(p.items())}, "sec": round(time.time() - t0, 1)}


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    os.makedirs(os.path.dirname(TABLE_JSONL), exist_ok=True)
    done = set()
    if os.path.exists(TABLE_JSONL):
        for line in open(TABLE_JSONL):
            r = json.loads(line)
            done.add((tuple(r["shape"]), r["re"], r["ncrit"]))
    todo = [(s, re, nc) for s in SHAPES for (re, nc) in FLOWS if (s, re, nc) not in done]
    # interleave so slow (thin/low-Re) jobs are spread out
    print(f"{len(done)} done, {len(todo)} to do", flush=True)
    t0 = time.time()
    with Pool(workers) as pool, open(TABLE_JSONL, "a") as fh:
        for i, r in enumerate(pool.imap_unordered(job, todo, chunksize=1)):
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            if i % 50 == 0:
                print(f"{i + 1}/{len(todo)} {time.time() - t0:.0f}s last {r['code']} {r['re']:g} {r['ncrit']} "
                      f"conv {len(r['polar'])}/{len(ALPHA_GRID)} {r['sec']}s", flush=True)
    build_npz()
    print("npz written", flush=True)
