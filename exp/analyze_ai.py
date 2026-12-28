"""Analyse AI-agent games logged by referee.py (data/ai_games.jsonl).

  python analyze_ai.py                 # real players only (player ids starting with 'test' excluded)
  python analyze_ai.py --include-test  # also include test players (for pipeline checks)

Metrics (prior: uniform over the 2315 answers.txt words, s0 = 1/2315):
  s_t, Gamma_t = log2(s_t/s0) over *finished* games (t = 0..5; solved within t+1 guesses);
  |C_t| and I_t = log2(2315/|C_t|) after t valid guesses (C_t = answers consistent with feedback so far);
  conversion  = fraction of guesses consistent with history (any allowed word that, as answer, would
                reproduce every previous feedback) and fraction that were consistent *answer candidates*;
  acquisition = realised bits per guess log2(|C_t|/|C_{t+1}|), and expected-information efficiency
                H(feedback of guess | C_t) / max_g H(feedback of g | C_t) (=1 for the Bayes solver),
                compared with the Bayes solver's realised bits/guess on the same word.
Outputs: out/ai_per_game.csv, out/ai_per_guess.csv, out/ai_summary.csv, out/ai_report.md, paper/figs/ai_vs_humans.{pdf,png}
"""
import argparse
import json
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from agents import ALW, ANS, AIDX, NA, P, entropies
from wordle import ALL_GREEN, DATA, FIGS, OUT, fb_code

S0 = 1 / NA
ap = argparse.ArgumentParser()
ap.add_argument("--include-test", action="store_true")
ap.add_argument("--log", default=os.path.join(DATA, "ai_games.jsonl"))
args = ap.parse_args()

secrets = json.load(open(os.path.join(DATA, "ai_game_secrets.json")))["games"]
ANS_ID = {w: i for i, w in enumerate(ANS)}
hum = pd.read_csv(os.path.join(OUT, "human_per_day.csv")).set_index("contest")
bay_hist = {}
for line in open(os.path.join(OUT, "histories_bayes.jsonl")):
    d = json.loads(line)
    bay_hist[d["answer"]] = d

games = defaultdict(list)
n_req = 0
if os.path.exists(args.log):
    for line in open(args.log):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        n_req += 1
        if r.get("endpoint") == "/guess" and r.get("counted"):
            if r["player"].startswith("test") and not args.include_test:
                continue
            games[(r["player"], r["game"])].append(r)

ALLP = P  # [allowed, answers]
# consistency over the full allowed list needs allowed x allowed feedback; compute lazily per guess
from wordle import feedback as fb_str  # noqa: E402

per_game, per_guess = [], []
for (player, gid), recs in sorted(games.items()):
    word = secrets[gid]["word"]
    a = ANS_ID[word]
    C = np.arange(NA)
    hist = []
    for k, r in enumerate(recs):
        g = r["guess"]
        gi = AIDX[g]
        assert fb_str(g, word) == r["feedback"], (player, gid, g)
        # consistency with history (as a word, over allowed list) and as answer candidate
        cons_word = all(fb_str(pg, g) == pf for pg, pf in hist)
        cons_cand = bool(g in ANS_ID and ANS_ID[g] in set(C.tolist()))
        H = entropies(C) if len(C) > 1 else np.zeros(len(ALW))
        Hg, Hmax = float(H[gi]), float(H.max())
        f = fb_code(r["feedback"])
        C2 = C[ALLP[gi, C] == f]
        per_guess.append({"player": player, "game": gid, "word": word, "k": k + 1, "guess": g,
                          "feedback": r["feedback"], "C_before": len(C), "C_after": len(C2),
                          "bits": float(np.log2(len(C) / len(C2))), "H_guess": Hg, "H_max": Hmax,
                          "acq_eff": Hg / Hmax if Hmax > 0 else 1.0,
                          "consistent_word": cons_word, "consistent_candidate": cons_cand})
        hist.append((g, r["feedback"]))
        C = C2
    solved_at = next((i + 1 for i, r in enumerate(recs) if r["feedback"] == "GGGGG"), None)
    over = solved_at is not None or len(recs) >= 6
    bh = bay_hist[word]
    c = int(secrets[gid]["contest"])
    pcts = hum.loc[c, ["p1", "p2", "p3", "p4", "p5", "p6", "pX"]].to_numpy(float)
    pcts = pcts / pcts.sum()
    per_game.append({"player": player, "game": gid, "word": word, "contest": c, "n_valid": len(recs),
                     "solved_at": solved_at, "finished": over,
                     "bits_total": float(np.log2(NA / len(C))),
                     "bayes_n": bh["solved_at"],
                     "bayes_bits_per_guess": float(np.log2(NA) / bh["solved_at"]),
                     "human_mean_tries": float(hum.loc[c, "mean_tries_7X"]),
                     **{f"human_s{t}": float(pcts[:t + 1].sum()) for t in range(6)}})

pg = pd.DataFrame(per_game)
pq = pd.DataFrame(per_guess)
pg.to_csv(os.path.join(OUT, "ai_per_game.csv"), index=False)
pq.to_csv(os.path.join(OUT, "ai_per_guess.csv"), index=False)

# reference rows on the 40 words (all games in the secret list)
ref_words = [v["word"] for v in secrets.values()]
ref_contests = [int(v["contest"]) for v in secrets.values()]
pw = pd.read_csv(os.path.join(OUT, "agents_per_word.csv")).set_index("word").loc[ref_words]
hh = hum.loc[ref_contests]
hp = hh[["p1", "p2", "p3", "p4", "p5", "p6", "pX"]].to_numpy(float)
hp = hp / hp.sum(1, keepdims=True)
ref = {"humans(40 days)": np.cumsum(hp[:, :6], 1).mean(0),
       "bayes(40 words)": np.array([(pw.bayes_n <= t + 1).mean() for t in range(6)]),
       "consrand(40 words)": np.array([pw[f"consrand_p_le{t + 1}"].mean() for t in range(6)])}
rows = []
for name, s in ref.items():
    for t in range(6):
        rows.append({"who": name, "n_games": 40, "t": t, "s": s[t],
                     "Gamma": np.log2(s[t] / S0) if s[t] > 0 else -np.inf})
fin = pg[pg.finished] if len(pg) else pg
for player, d in (fin.groupby("player") if len(fin) else []):
    for t in range(6):
        s = float((d.solved_at.fillna(99) <= t + 1).mean())
        dd = pq[(pq.player == player) & (pq.game.isin(d.game))]
        sizes = []
        for gid in d.game:
            gq = dd[dd.game == gid].sort_values("k")
            sz = [NA] + gq.C_after.tolist()
            sizes.append(sz[t] if t < len(sz) else sz[-1])
        rows.append({"who": player, "n_games": len(d), "t": t, "s": s,
                     "Gamma": np.log2(s / S0) if s > 0 else -np.inf,
                     "I": float(np.mean(np.log2(NA / np.array(sizes))))})
summ = pd.DataFrame(rows)
summ.to_csv(os.path.join(OUT, "ai_summary.csv"), index=False)

lines = ["# AI-agent Wordle games: analysis", "",
         f"log: `{args.log}` ({n_req} logged requests); include_test={args.include_test}; "
         f"{len(pg)} (player,game) pairs, {int(pg.finished.sum()) if len(pg) else 0} finished.", ""]
if len(pq):
    agg = pq.groupby("player").agg(guesses=("k", "size"), conversion_consistent_word=("consistent_word", "mean"),
                                   conversion_consistent_candidate=("consistent_candidate", "mean"),
                                   bits_per_guess=("bits", "mean"), acq_eff_mean=("acq_eff", "mean"))
    g2 = pg.groupby("player").agg(games=("game", "size"), finished=("finished", "sum"),
                                  solved=("solved_at", lambda x: x.notna().sum()),
                                  mean_guesses_solved=("solved_at", "mean"),
                                  bayes_bits_per_guess_same_words=("bayes_bits_per_guess", "mean"),
                                  bayes_mean_n_same_words=("bayes_n", "mean"),
                                  human_mean_tries_same_words=("human_mean_tries", "mean"))
    tab = g2.join(agg)
    lines += ["## Per player", "", tab.round(4).to_markdown(), ""]
piv = summ.pivot_table(index="who", columns="t", values="s").round(4)
piv.columns = [f"s_{t} (≤{t + 1} guesses)" for t in piv.columns]
gp = summ.pivot_table(index="who", columns="t", values="Gamma").round(3)
gp.columns = [f"Γ_{t}" for t in gp.columns]
lines += ["## Cumulative success s_t", "", piv.to_markdown(), "", "## Control Γ_t = log2(s_t/s0) [bits]", "",
          gp.to_markdown(), "",
          f"Ceiling (T1+T3): Γ_t ≤ min(log2 2315 = {np.log2(NA):.3f}, t·log2 243 = 7.925 t).", ""]
open(os.path.join(OUT, "ai_report.md"), "w").write("\n".join(lines))
print("\n".join(lines))

fig, ax = plt.subplots(figsize=(6, 4))
t = np.arange(6)
for name, d in summ.groupby("who"):
    ax.plot(t + 1, d.sort_values("t").s, "o-" if "(" in name else "s--", label=f"{name} (n={d.n_games.iloc[0]})")
ax.set_xlabel("guess number")
ax.set_ylabel("P(solved by guess)")
ax.legend(fontsize=7)
ax.set_title("AI agents vs humans vs solvers on the same 40 words", fontsize=9)
fig.tight_layout()
fig.savefig(os.path.join(FIGS, "ai_vs_humans.pdf"))
fig.savefig(os.path.join(FIGS, "ai_vs_humans.png"), dpi=200)
