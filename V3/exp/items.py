#!/usr/bin/env python3
"""Item generation (fresh prior draws) for the V3 probes.

  items.py pilot --family bs --cfg knowledge --n 4 [--workers 2]
      pilot items, PUBLIC seed sha256("mti-v3-pilot|<family>|<cfg>|<i>"), appended to sets/pilot-v3/<family>.jsonl
      (pilot items are never evaluation items: evaluation seeds come from the beacon + a private salt, fresh.py).

Library use (fresh.py): gen_items(family, cfg, n, seed_hex, set_name) -> list of item dicts.
Every item: {"id", "set", "family", "cfg", "probe", "params", "seed", "public", "private"}.
One family per process (see fam/registry.py).
"""
import argparse
import hashlib
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fam import paths, registry  # noqa: E402
from fam.base import jdump  # noqa: E402

PILOT_SET = "pilot-v3"


def item_seed(seed_hex, family, cfg, i):
    return hashlib.sha256(f"{seed_hex}|{family}|{cfg}|{i}".encode()).hexdigest()


def _one(args):
    family, cfg, i, seed, set_name = args
    F = registry.get(family)
    params = registry.PROBE_CONFIGS[family][cfg]
    rng = np.random.default_rng(int(seed[:32], 16))
    it = F.make_item(rng, params["probe"], params)
    return {"id": f"{family}-{cfg}-{i:03d}", "set": set_name, "family": family, "cfg": cfg,
            "probe": params["probe"], "params": params, "seed": seed, **it}


def gen_items(family, cfg, n, seed_hex, set_name, start=1, workers=1):
    jobs = [(family, cfg, i, item_seed(seed_hex, family, cfg, i), set_name) for i in range(start, start + n)]
    if workers <= 1:
        return [_one(j) for j in jobs]
    with get_context("fork").Pool(workers) as pool:
        return pool.map(_one, jobs)


def write_items(items, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    have = set()
    if os.path.exists(path):
        have = {json.loads(l)["id"] for l in open(path)}
    with open(path, "a") as f:
        for it in items:
            if it["id"] in have:
                continue
            f.write(jdump(it) + "\n")


def set_sha256(path):
    h = hashlib.sha256()
    for line in sorted(open(path).read().splitlines()):
        h.update((line + "\n").encode())
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["pilot"])
    ap.add_argument("--family", required=True)
    ap.add_argument("--cfg", required=True)
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()
    seed_hex = hashlib.sha256(b"mti-v3-pilot").hexdigest()
    items = gen_items(a.family, a.cfg, a.n, seed_hex, PILOT_SET, a.start, a.workers)
    path = os.path.join(paths.SETS, PILOT_SET, a.family + ".jsonl")
    write_items(items, path)
    print(len(items), "items ->", path, [it["id"] for it in items])


if __name__ == "__main__":
    main()
