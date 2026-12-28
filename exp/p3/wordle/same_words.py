"""Humans (NYT WordleBot tracked plays) vs the LLM agent vs reference solvers on the SAME 40 Wordle answers.

The first-wave LLM games (exp/out/ai_per_game.csv) and the de-primed set O (exp/v2/out/ai2_per_game.csv, set O)
used 40 answers of 2022. For each answer we take the NYT WordleBot daily counts of that puzzle
(exp/v2/data/wordlebot_daily.csv; normal + hard mode, failures counted) and compare per word:
  s_k  = P(solved within k guesses), Gamma_{k-1} = log2(s_k / s0) with s0 = 1/2315,
  mean guesses with a failure counted as 7 (humans; the LLM solved every game).
Humans are a day-mean over the 40 words (every word weight 1). The LLM is pooled over games; the CI for the
LLM-minus-human difference in mean guesses resamples LLM instances only (games are clustered in instances; each
resampled instance keeps all its games/words, and the human value per word is treated as fixed, so the CI is
conditional on these 40 words). A two-stage bootstrap that also resamples words within instances, the normal/hard
split and solvers under both priors are in wordle_modes.py. Post-launch days (>= 2022-04-07, puzzle 292) are also reported separately:
before WordleBot's launch the daily counts come from later archive play (~1,100 plays/day).
Output: exp/p3/wordle/out/same_words.json, same_words.md. Deterministic (seed 2027).
"""
import json, math
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent / "out"; OUT.mkdir(exist_ok=True)
S0 = 1 / 2315
LAUNCH_ID = 292   # contest number of 2022-04-07 (WordleBot launch)


def human_rows():
    W = pd.read_csv(ROOT / "exp/v2/data/wordlebot_daily.csv")
    W = W.drop_duplicates("game").set_index("game")   # game = Wordle contest number (#0 = cigar)
    return W


def human_word(W, pid):
    r = W.loc[pid]
    c = np.array([r[f"normal_c{i}"] + r[f"hard_c{i}"] for i in range(1, 7)] + [r["normal_cX"] + r["hard_cX"]], float)
    n = c.sum()
    s = np.cumsum(c[:6]) / n
    mean = float((c * np.arange(1, 8)).sum() / n)
    return {"date": r["date"], "answer": r["answer"], "n_plays": int(n), "s": s.tolist(), "mean_guesses_fail7": mean}


def llm_games():
    a = pd.read_csv(ROOT / "exp/out/ai_per_game.csv")
    a = a.assign(set="wave1", contest=a.contest)
    b = pd.read_csv(ROOT / "exp/v2/out/ai2_per_game.csv")
    b = b[b.set == "O"]
    w2c = dict(zip(a.word, a.contest))
    b = b.assign(contest=b.word.map(w2c), set="O")
    cols = ["set", "player", "word", "contest", "solved_at"]
    return pd.concat([a[cols], b[cols]], ignore_index=True)


def main():
    W = human_rows()
    G = llm_games()
    words = sorted(G.word.unique())
    H = {w: human_word(W, int(G[G.word == w].contest.iloc[0])) for w in words}
    for w in words:
        assert H[w]["answer"] == w, (w, H[w]["answer"])
    res = {"n_words": len(words), "s0": S0, "groups": {}}

    def summarize(sub_words, label):
        hs = np.array([H[w]["s"] for w in sub_words])
        hm = np.array([H[w]["mean_guesses_fail7"] for w in sub_words])
        d = {"n_words": len(sub_words), "human_daymean_s1..6": hs.mean(0).tolist(),
             "human_mean_guesses": float(hm.mean()),
             "human_Gamma_t(t=k-1)": [math.log2(x / S0) if x > 0 else None for x in hs.mean(0)],
             "human_plays_median": float(np.median([H[w]["n_plays"] for w in sub_words]))}
        for st in ("wave1", "O"):
            g = G[(G.set == st) & G.word.isin(sub_words)]
            sk = [float((g.solved_at <= k).mean()) for k in range(1, 7)]
            d[st] = {"games": int(len(g)), "instances": int(g.player.nunique()), "s1..6": sk,
                     "Gamma_t": [math.log2(x / S0) if x > 0 else None for x in sk],
                     "mean_guesses": float(g.solved_at.mean())}
            # paired per word: LLM guesses - human mean guesses on that word; instance-cluster bootstrap
            g = g.assign(diff=[sa - H[w]["mean_guesses_fail7"] for sa, w in zip(g.solved_at, g.word)])
            est = float(g["diff"].mean())
            rng = np.random.default_rng(2027)
            players = g.player.unique()
            byp = {p: g[g.player == p]["diff"].values for p in players}
            bs = []
            for _ in range(10000):
                pick = rng.choice(players, len(players), replace=True)
                v = np.concatenate([byp[p] for p in pick])
                bs.append(v.mean())
            d[st]["llm_minus_human_mean_guesses"] = {"est": est, "lo": float(np.percentile(bs, 2.5)),
                                                     "hi": float(np.percentile(bs, 97.5))}
            # per-word sign: LLM fewer guesses than the human mean on that word
            d[st]["words_llm_better"] = int((g["diff"] < 0).sum()); d[st]["words_llm_worse"] = int((g["diff"] > 0).sum())
        res["groups"][label] = d

    summarize(words, "all40")
    post = [w for w in words if int(G[G.word == w].contest.iloc[0]) >= LAUNCH_ID]
    summarize(post, "post_launch")
    res["post_launch_words"] = len(post)
    # reference solvers on the same 40 words (from the archived pipeline, exp/RESULTS.md section 7 / ai_pooled.json)
    pooled = json.load(open(ROOT / "exp/out/ai_pooled.json"))
    res["reference_note"] = "Bayes-greedy 3.500 and consistent-random 4.150 mean guesses on these 40 words: exp/out/ai_pooled.json"
    res["ai_pooled_keys"] = sorted(pooled.keys())[:40]
    json.dump(res, open(OUT / "same_words.json", "w"), indent=1)
    L = ["# Humans (WordleBot) vs LLM on the same 40 Wordle answers", ""]
    for lab, d in res["groups"].items():
        L += [f"## {lab} ({d['n_words']} words; median WordleBot plays per word {d['human_plays_median']:.0f})", "",
              "| group | games | s1 | s2 | s3 | s4 | s5 | s6 | mean guesses | Gamma_1 = log2(s2/s0) | Gamma_2 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        hs = d["human_daymean_s1..6"]
        L.append(f"| humans (WordleBot day-mean) | – | " + " | ".join(f"{x:.4f}" for x in hs) +
                 f" | {d['human_mean_guesses']:.3f} | {math.log2(hs[1]/S0):.2f} | {math.log2(hs[2]/S0):.2f} |")
        for st in ("wave1", "O"):
            e = d[st]; sk = e["s1..6"]
            L.append(f"| LLM {st} | {e['games']} | " + " | ".join(f"{x:.3f}" for x in sk) +
                     f" | {e['mean_guesses']:.3f} | {e['Gamma_t'][1]:.2f} | {e['Gamma_t'][2]:.2f} |")
        for st in ("wave1", "O"):
            e = d[st]["llm_minus_human_mean_guesses"]
            L.append(f"\n* LLM {st} − humans, mean guesses per word: {e['est']:+.3f} [{e['lo']:+.3f}, {e['hi']:+.3f}] "
                     f"(instance-cluster bootstrap); words LLM better/worse: {d[st]['words_llm_better']}/{d[st]['words_llm_worse']}")
        L.append("")
    open(OUT / "same_words.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
