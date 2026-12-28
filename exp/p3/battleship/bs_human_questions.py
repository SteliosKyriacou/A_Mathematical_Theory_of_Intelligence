"""table of the 1,033 human questions with context, Spotter answer and gold labels (BattleshipQA).
Output: data/human_questions.jsonl (one row per question, in game order) and out/answers/human_questions_compact.txt
(compact listing used for the formal translation in bs_translate.py).
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import bs_core as B

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "raw" / "battleship"
(HERE / "out" / "answers").mkdir(parents=True, exist_ok=True)

d = pd.read_csv(RAW / "data/battleship-qa.csv", low_memory=False)
gcols = ["gold_answer", "gold_discourse", "gold_stateful", "gold_vague", "gold_ambiguous", "gold_unanswerable"]
gold = {}
for rid, g in d[d.messageType == "answer"].groupby("roundID"):
    for _, r in g.iterrows():
        gold.setdefault((rid, r.questionID), {k: (None if pd.isna(r[k]) else r[k]) for k in gcols})
qrows = {}
for rid, g in d[d.messageType == "question"].sort_values("index").groupby("roundID"):
    qrows[rid] = [(str(r.messageText), r.questionID) for _, r in g.iterrows()]

games = [json.loads(l) for l in open(HERE / "data/human_games.jsonl")]
out = []
CN = {1: "R", 2: "G", 3: "P", 4: "O"}
for gm in games:
    cfg = gm["cfg"]
    obs = B.Obs(gm["lengths"])
    qi = 0
    nshots = 0
    last = None
    ql = qrows.get(gm["round_id"], [])
    for e in gm["events"]:
        if e["type"] == "shot":
            x = B.parse_tile(e["tile"])
            obs.add_shot(x, e["outcome"])
            nshots += 1
            last = (e["tile"], e["outcome"])
        elif e["type"] == "question":
            text, qid = ql[qi] if qi < len(ql) else (None, None)
            assert text is None or text == e["text"], (text, e["text"])
            gl = gold.get((gm["round_id"], qid), {k: None for k in gcols})
            hits = {CN[c + 1]: [B.tile_name(t) for t in range(64) if (obs.hits[c] >> t) & 1] for c in range(4)}
            ctx = " ".join(f"{k}:{','.join(v)}{'(S)' if obs.sunk['RGPO'.index(k)] else ''}" for k, v in hits.items() if v)
            out.append({"round_id": gm["round_id"], "board": gm["board"], "captain": gm["captain"], "q_in_game": qi + 1,
                        "shots_before": nshots, "text": e["text"], "answer": e.get("answer"),
                        "gold_answer": gl["gold_answer"], **{k: gl[k] for k in gcols[1:]},
                        "hits": hits, "sunk": list(obs.sunk), "water": [B.tile_name(t) for t in range(64) if (obs.water >> t) & 1],
                        "last_shot": last, "ctx": ctx, "lengths": gm["lengths"]})
            qi += 1
with open(HERE / "data/human_questions.jsonl", "w") as f:
    for r in out:
        f.write(json.dumps(r, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
with open(HERE / "out/answers/human_questions_compact.txt", "w") as f:
    for i, r in enumerate(out):
        ls = f"{r['last_shot'][0]}{'~' if r['last_shot'][1] == 0 else 'x'}" if r["last_shot"] else "-"
        f.write(f"{i}|{r['text']}|{r['answer']}|{r['gold_answer']}|{r['ctx']}|last {ls}\n")
print(len(out), "questions;", sum(r["gold_answer"] is not None for r in out), "with gold answer")
