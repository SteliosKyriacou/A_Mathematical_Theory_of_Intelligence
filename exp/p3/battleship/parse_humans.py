"""Parse BattleshipQA (Grand et al. 2025; MIT licence) into complete per-game human trajectories.

Input : raw/battleship/data/battleship-qa.csv (Empirica export, 126 games = 21 pairs x 6 boards)
        raw/battleship/experiments/collaborative/contexts/battleship-full-v1-boards.json (boards B01..B18)
Output: data/human_games.jsonl  (one line per game)
        out/parse_report.json
Board identity is recovered by matching every revealed tile of the game to the 18 true boards (unique match
required) and cross-checked against the authors' block design (each pair's 6 boards = one treatment row).
Captain identity: players alternate Captain/Spotter across rounds within a pair, so captain = (pair, round parity).
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import bs_core as B

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "raw" / "battleship"
(HERE / "data").mkdir(exist_ok=True)
(HERE / "out").mkdir(exist_ok=True)

ctx = json.load(open(RAW / "experiments/collaborative/contexts/battleship-full-v1-boards.json"))
boards = {k: np.where(np.array(v) == -1, 0, np.array(v)) for k, v in ctx["boards"].items()}
treat_sets = [frozenset(v.values()) for v in ctx["treatments"].values()]

d = pd.read_csv(RAW / "data/battleship-qa.csv")
d = d[d.name.str.startswith("shared_stage") | (d.name == "timeout")]
games = []
problems = []
for rid, g in d.groupby("roundID"):
    g = g.sort_values("index")
    moves = g[g.messageType == "move"]
    if len(moves) == 0:
        continue
    events = []
    for _, r in g.iterrows():
        mt = r.messageType
        if mt == "question":
            events.append({"type": "question", "text": str(r.messageText), "gold_answer": None if pd.isna(r.gold_answer) else str(r.gold_answer)})
        elif mt == "answer":
            if events and events[-1]["type"] == "question" and "answer" not in events[-1]:
                events[-1]["answer"] = str(r.messageText)
            else:
                events.append({"type": "answer_orphan", "text": str(r.messageText)})
        elif mt == "move" and str(r.messageText).strip().startswith("("):
            events.append({"type": "timeout", "text": str(r.messageText).strip()})  # e.g. (firing timed out): move used, no shot
        elif mt == "move":
            occ = np.array(json.loads(r.occTiles))
            events.append({"type": "shot", "tile": str(r.messageText).strip().upper(), "occ_after": occ.tolist()})
    final = np.array(json.loads(moves.iloc[-1].occTiles))
    cands = [b for b, tb in boards.items() if ((final == -1) | (final == tb)).all()]
    if len(cands) != 1:
        problems.append({"round": rid, "candidates": cands})
        continue
    bid = cands[0]
    cfg = B.grid_to_config(boards[bid])
    # replay and verify every shot
    obs = B.Obs(B.config_lengths(cfg))
    shots = []
    ok = True
    for e in events:
        if e["type"] != "shot":
            continue
        x = B.parse_tile(e["tile"])
        if (obs.revealed >> x) & 1:
            e["repeat"] = True
            ok = False
            problems.append({"round": rid, "repeat_tile": e["tile"]})
            continue
        o = B.shot_outcome(cfg, obs.hits, x)
        occ = np.array(e["occ_after"]).reshape(-1)
        if occ[x] != (0 if o == 0 else (o if o <= 4 else o - 4)):
            ok = False
            problems.append({"round": rid, "mismatch_tile": e["tile"]})
        obs.add_shot(x, o)
        e["outcome"] = o
        del e["occ_after"]
    won = all(obs.sunk)
    games.append({"round_id": rid, "pair": g.gameID.iloc[0], "board": bid, "cfg": list(cfg),
                  "lengths": list(B.config_lengths(cfg)), "t_first": float(pd.to_datetime(g.messageTime, errors="coerce").min().timestamp()) if g.messageTime.notna().any() else None,
                  "events": events, "n_shots": sum(e["type"] == "shot" for e in events),
                  "n_questions": sum(e["type"] == "question" for e in events),
                  "n_move_timeouts": sum(e["type"] == "timeout" for e in events), "won": won, "replay_ok": ok})

# round order within pair (ULID round ids are time-ordered), captain proxy by parity
gdf = pd.DataFrame([{"i": i, "pair": x["pair"], "rid": x["round_id"]} for i, x in enumerate(games)])
for pair, sub in gdf.groupby("pair"):
    for k, (_, row) in enumerate(sub.sort_values("rid").iterrows()):
        games[row.i]["round_in_pair"] = k
        games[row.i]["captain"] = f"{pair}:{k % 2}"
design_ok = {}
for pair, sub in gdf.groupby("pair"):
    s = frozenset(games[i]["board"] for i in sub.i)
    design_ok[pair] = s in treat_sets
with open(HERE / "data/human_games.jsonl", "w") as f:
    for x in games:
        f.write(json.dumps(x) + "\n")
rep = {"n_games": len(games), "n_pairs": gdf.pair.nunique(), "boards": pd.Series([x["board"] for x in games]).value_counts().to_dict(),
       "won": sum(x["won"] for x in games), "replay_ok": sum(x["replay_ok"] for x in games),
       "design_rows_matched": sum(design_ok.values()), "problems": problems,
       "shots_total": sum(x["n_shots"] for x in games), "questions_total": sum(x["n_questions"] for x in games)}
json.dump(rep, open(HERE / "out/parse_report.json", "w"), indent=1)
print(json.dumps({k: v for k, v in rep.items() if k != "problems"}), "problems:", len(problems), problems[:5])
