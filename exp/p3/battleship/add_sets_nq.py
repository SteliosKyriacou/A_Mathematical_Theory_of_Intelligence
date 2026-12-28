"""Add the fair-comparison sets to the referee's secret boards WITHOUT touching the existing H/T/F entries.

  N  n01..n18 : the 18 BattleshipQA human boards, questions DISABLED (shots only); order permuted (seed 2028).
  Q  q01..q18 : the 18 human boards, questions answered correctly with prob 0.925 (= human Spotter accuracy),
                independently per question; order permuted (seed 2029).
Also writes secrets/noise_salt.txt (random; the referee derives the per-question noise deterministically from
HMAC(salt, player|game|question-index), so state replays identically from the log).
Idempotent: refuses to change an existing N/Q entry; verifies that H/T/F entries are unchanged.
"""
import hashlib
import json
import os
import secrets as pysecrets
from pathlib import Path
import numpy as np
import bs_core as B

HERE = Path(__file__).resolve().parent
SEC = HERE / "secrets"


def canon(d):
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()


def main():
    p = SEC / "boards.json"
    S = json.load(open(p))
    htf = {k: v for k, v in S.items() if v["set"] in "HTF"}
    h_before = canon(htf)
    ctx = json.load(open(HERE.parent / "raw/battleship/experiments/collaborative/contexts/battleship-full-v1-boards.json"))
    hb = {k: np.where(np.array(v) == -1, 0, np.array(v)) for k, v in ctx["boards"].items()}
    ids = sorted(hb)
    new = {}
    for st, seed in (("N", 2028), ("Q", 2029)):
        perm = np.random.default_rng(seed).permutation(18)
        for j, i in enumerate(perm):
            bid = ids[i]
            g = hb[bid]
            cfg = B.grid_to_config(g)
            new[f"{st.lower()}{j+1:02d}"] = {"set": st, "source": bid, "transform": 0, "grid": g.tolist(), "cfg": list(cfg),
                                             "lengths": list(B.config_lengths(cfg)),
                                             "ships": {B.COLOR_NAMES[c + 1]: [B.tile_name(t) for t in B.SPAN_TILES[s]] for c, s in enumerate(cfg)}}
    for k, v in new.items():
        if k in S and canon(S[k]) != canon(v):
            raise SystemExit(f"refusing to change existing entry {k}")
        S[k] = v
    assert canon({k: v for k, v in S.items() if v["set"] in "HTF"}) == h_before
    tmp = p.with_suffix(".tmp")
    json.dump(S, open(tmp, "w"), indent=0)
    os.chmod(tmp, 0o600)
    os.replace(tmp, p)
    salt = SEC / "noise_salt.txt"
    if not salt.exists():
        salt.write_text(pysecrets.token_hex(32))
        os.chmod(salt, 0o600)
    print("boards:", len(S), "HTF sha (canonical, unchanged):", h_before)
    print("boards.json sha256:", hashlib.sha256(p.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
