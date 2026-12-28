"""Make the referee's secret boards (deterministic). Run once; output secrets/boards.json (mode 600, dir 700).

Sets (18 games each):
  H  h01..h18 : the 18 BattleshipQA boards B01..B18 exactly as humans played them (order permuted).
  T  t01..t18 : the same 18 boards under a fixed non-identity rotation/reflection each (prior and every
                metric are invariant under grid symmetries; colours untouched because the generator's
                placement order makes colour permutations non-invariant). Defeats lookup of the public boards.
  F  f01..f18 : fresh boards from the identical generator (bs_core.sample_generator, seed 31337),
                never published — contamination control.
"""
import json
import os
from pathlib import Path
import numpy as np
import bs_core as B

HERE = Path(__file__).resolve().parent
SEC = HERE / "secrets"


def transform(grid, k):
    """k in 1..7: rot90^r with optional transpose."""
    g = np.array(grid)
    if k >= 4:
        g = g.T
    return np.rot90(g, k % 4)


def main():
    ctx = json.load(open(HERE.parent / "raw/battleship/experiments/collaborative/contexts/battleship-full-v1-boards.json"))
    hb = {k: np.where(np.array(v) == -1, 0, np.array(v)) for k, v in ctx["boards"].items()}
    rng = np.random.default_rng(2027)
    ids = sorted(hb)
    perm_h = rng.permutation(18)
    perm_t = rng.permutation(18)
    tr = rng.integers(1, 8, 18)
    out = {}
    for j, i in enumerate(perm_h):
        bid = ids[i]
        out[f"h{j+1:02d}"] = {"set": "H", "source": bid, "transform": 0, "grid": hb[bid].tolist()}
    for j, i in enumerate(perm_t):
        bid = ids[i]
        g = transform(hb[bid], int(tr[j]))
        out[f"t{j+1:02d}"] = {"set": "T", "source": bid, "transform": int(tr[j]), "grid": g.tolist()}
    fresh = B.sample_generator(31337, 18)
    for j, cfg in enumerate(fresh):
        out[f"f{j+1:02d}"] = {"set": "F", "source": f"gen31337_{j}", "transform": 0, "grid": B.config_to_grid(cfg).tolist()}
    for gid, v in out.items():
        cfg = B.grid_to_config(v["grid"])
        v["cfg"] = list(cfg)
        v["lengths"] = list(B.config_lengths(cfg))
        v["ships"] = {B.COLOR_NAMES[c + 1]: [B.tile_name(t) for t in B.SPAN_TILES[s]] for c, s in enumerate(cfg)}
    SEC.mkdir(exist_ok=True)
    os.chmod(SEC, 0o700)
    p = SEC / "boards.json"
    json.dump(out, open(p, "w"), indent=0)
    os.chmod(p, 0o600)
    print("wrote", p, len(out))


if __name__ == "__main__":
    main()
