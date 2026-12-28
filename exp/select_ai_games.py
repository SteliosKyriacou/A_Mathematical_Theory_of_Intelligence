"""Select 40 MCM days for AI-agent games: stratified by human mean tries (quartiles, 10 each), seed 2026.
Writes data/ai_game_secrets.json (SECRET - never expose to players)."""
import json
import os

import numpy as np
import pandas as pd

from wordle import DATA, OUT, load_words

h = pd.read_csv(os.path.join(OUT, "human_per_day.csv"))
ans = set(load_words("answers.txt"))
h = h[h.word.isin(ans)].copy()
h["q"] = pd.qcut(h.mean_tries_7X, 4, labels=[1, 2, 3, 4])
rng = np.random.default_rng(2026)
pick = []
for q in [1, 2, 3, 4]:
    sub = h[h.q == q].sort_values("contest")
    idx = rng.choice(len(sub), size=10, replace=False)
    pick.append(sub.iloc[np.sort(idx)])
sel = pd.concat(pick)
order = rng.permutation(len(sel))  # shuffle so game id does not reveal the difficulty stratum
sel = sel.iloc[order].reset_index(drop=True)
games = {f"g{i + 1:02d}": {"word": r.word, "date": r.date, "contest": int(r.contest),
                           "human_mean_tries": round(float(r.mean_tries_7X), 4), "quartile": int(r.q)}
         for i, r in sel.iterrows()}
path = os.path.join(DATA, "ai_game_secrets.json")
json.dump({"seed": 2026, "method": "MCM days with word in answers.txt; quartiles of human mean tries (X=7); 10 per quartile; ids shuffled",
           "games": games}, open(path, "w"), indent=1)
print("wrote", path, "quartile counts", sel.q.value_counts().sort_index().to_dict())
