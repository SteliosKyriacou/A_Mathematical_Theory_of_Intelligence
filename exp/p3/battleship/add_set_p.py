"""Add set P (persistent question noise) to the referee's boards WITHOUT touching the existing H/T/F/N/Q entries.

  P  p01..p18 : the 18 BattleshipQA human boards, order permuted (seed 2030). Each answer is correct with
                probability 0.925; errors are PERSISTENT: the flip for a question is a deterministic function of
                (game id, canonical question) = HMAC-SHA256(P salt, "P|game|canonical") >= 0.925, where canonical =
                kind + ship + sorted tile set (tiles) / length (length) / nothing (horizontal). Repeats return the same
                answer, for every player.
Also writes secrets/noise_salt_P.txt (random, git-ignored until the P study is complete).
Idempotent: refuses to change an existing P entry; verifies that all other entries are unchanged.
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
    old = {k: v for k, v in S.items() if v["set"] != "P"}
    before = canon(old)
    ctx = json.load(open(HERE.parent / "raw/battleship/experiments/collaborative/contexts/battleship-full-v1-boards.json"))
    hb = {k: np.where(np.array(v) == -1, 0, np.array(v)) for k, v in ctx["boards"].items()}
    ids = sorted(hb)
    perm = np.random.default_rng(2030).permutation(18)
    new = {}
    for j, i in enumerate(perm):
        bid = ids[i]
        g = hb[bid]
        cfg = B.grid_to_config(g)
        new[f"p{j+1:02d}"] = {"set": "P", "source": bid, "transform": 0, "grid": g.tolist(), "cfg": list(cfg),
                             "lengths": list(B.config_lengths(cfg)),
                             "ships": {B.COLOR_NAMES[c + 1]: [B.tile_name(t) for t in B.SPAN_TILES[s]] for c, s in enumerate(cfg)}}
    for k, v in new.items():
        if k in S and canon(S[k]) != canon(v):
            raise SystemExit(f"refusing to change existing entry {k}")
        S[k] = v
    assert canon({k: v for k, v in S.items() if v["set"] != "P"}) == before
    # the new order must differ from the other permutations of the human boards
    for st in "HNQ":
        o = [S[f"{st.lower()}{j:02d}"]["source"] for j in range(1, 19)]
        assert o != [new[f"p{j:02d}"]["source"] for j in range(1, 19)], st
    tmp = p.with_suffix(".tmp")
    json.dump(S, open(tmp, "w"), indent=0)
    os.chmod(tmp, 0o600)
    os.replace(tmp, p)
    salt = SEC / "noise_salt_P.txt"
    if not salt.exists():
        salt.write_text(pysecrets.token_hex(32))
        os.chmod(salt, 0o600)
    print("boards:", len(S), "non-P canonical sha (unchanged):", before)
    print("boards.json sha256:", hashlib.sha256(p.read_bytes()).hexdigest())
    print("P order:", [new[f"p{j:02d}"]["source"] for j in range(1, 19)])


if __name__ == "__main__":
    main()
