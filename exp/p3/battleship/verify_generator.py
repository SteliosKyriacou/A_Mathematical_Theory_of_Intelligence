"""Verify that the BattleshipQA boards B01..B18 are exactly the first 18 draws of the authors'
FastSampler (seed 456, lengths 2..5, labels R,G,P,O, empty 8x8 board), using the authors' own code
(raw/battleship, MIT licence), and that our independent re-implementation of the generator
(bs_core.sample_generator) reproduces the same boards. This pins down the board-generating prior.
Output: out/generator_verify.json
"""
import json, sys, types
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "raw" / "battleship"
# stub IPython (only used for notebook display in board.py)
ip = types.ModuleType("IPython"); ipd = types.ModuleType("IPython.display"); ipd.display = lambda *a, **k: None
ip.display = ipd; sys.modules["IPython"] = ip; sys.modules["IPython.display"] = ipd
sys.path.insert(0, str(RAW))
from battleship.fast_sampler import FastSampler  # noqa: E402
from battleship.board import Board  # noqa: E402

sys.path.insert(0, str(HERE))
import bs_core  # noqa: E402

boards = json.load(open(RAW / "experiments/collaborative/contexts/battleship-full-v1-boards.json"))["boards"]
sampler = FastSampler(board=Board(np.full((8, 8), -1)), ship_lengths=range(2, 6),
                      ship_labels=["R", "G", "P", "O"], seed=456)
res = {"authors_code_match": [], "reimpl_match": []}
ours = bs_core.sample_generator(456, 18)
for i in range(18):
    b = sampler.populate_board().board
    # authors' current code labels the first-placed ship 1 ("R"); released boards carry code 2 for it
    # (and 1 for the second-placed). Swap 1<->2 = the relabeling documented in bs_core.PLACE_ORDER.
    b = np.select([b == 1, b == 2], [2, 1], b)
    b = np.where(b == -1, 0, b)
    ref = np.where(np.array(boards[f"B{i+1:02d}"]) == -1, 0, np.array(boards[f"B{i+1:02d}"]))  # water may be 0 or -1
    res["authors_code_match"].append(bool((b == ref).all()))
    res["reimpl_match"].append(bool((bs_core.config_to_grid(ours[i]) == np.where(ref == -1, 0, ref)).all()))
res["all_authors"] = all(res["authors_code_match"])
res["all_reimpl"] = all(res["reimpl_match"])
print(json.dumps(res))
(HERE / "out").mkdir(exist_ok=True)
json.dump(res, open(HERE / "out/generator_verify.json", "w"), indent=1)
