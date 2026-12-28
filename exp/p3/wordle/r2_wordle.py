"""Round-2 Wordle: humans (WordleBot) vs agent vs solvers on the same 40 answers, with
  (1) human means split by mode (normal / hard / all),
  (2) two bootstraps for agent-minus-human: (a) instance-cluster (as in same_words.py, words fixed) and
      (b) two-stage: resample instances, then games (words) within each resampled instance,
  (3) reference solvers under BOTH priors on the same 40 words (guesses from the 12,972 allowed words):
      bayes_a / consrand_a: uniform prior over the original 2,315-answer list (s0 = 1/2315),
      bayes_b / consrand_b: uniform prior over all 12,972 allowed words (s0 = 1/12972) -> bounds the value of
      list knowledge; agent-minus-solver contrasts under each prior (same bootstraps, solver value per word fixed).
Output: exp/p3/wordle/out/r2_wordle.json, r2_wordle.md. Deterministic (seed 2027).
"""
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "exp" / "v2"))
OUT = Path(__file__).resolve().parent / "out"
LAUNCH_ID = 292
B = 10000


def human_word(W, pid, mode):
    r = W.loc[pid]
    modes = ["normal", "hard"] if mode == "all" else [mode]
    c = np.array([sum(r[f"{m}_c{i}"] for m in modes) for i in range(1, 7)] + [sum(r[f"{m}_cX"] for m in modes)], float)
    n = c.sum()
    return {"n": int(n), "s": (np.cumsum(c[:6]) / n).tolist(), "mean": float((c * np.arange(1, 8)).sum() / n)}


def llm_games():
    a = pd.read_csv(ROOT / "exp/out/ai_per_game.csv")
    a = a.assign(set="wave1")
    b = pd.read_csv(ROOT / "exp/v2/out/ai2_per_game.csv")
    b = b[b.set == "O"]
    w2c = dict(zip(a.word, a.contest))
    b = b.assign(contest=b.word.map(w2c), set="O")
    cols = ["set", "player", "word", "contest", "solved_at"]
    return pd.concat([a[cols], b[cols]], ignore_index=True)


_P = None


def _solver_job(args):
    import ref_agents2 as R
    global _P
    a, ans_idx = args
    if _P is None:
        _P = np.asarray(R.r_pattern_matrix())
    P = _P
    cg = np.arange(P.shape[0])
    Ca, Cb = np.asarray(ans_idx), np.arange(P.shape[0])
    sa, sb = R.Solver(P, cg), R.Solver(P, cg)
    out = {"bayes_a": R.play(P, a, lambda C, h: sa.bayes(C), Ca, R.TMAX, Cfb=Cb)["solved_at"],
           "bayes_b": R.play(P, a, lambda C, h: sb.bayes(C), Cb, R.TMAX)["solved_at"],
           "consrand_a": [R.play(P, a, lambda C, h, s=s: R.consrand_pick(s, h, C, cg), Ca, R.TMAX, Cfb=Cb)["solved_at"] for s in R.SEEDS],
           "consrand_b": [R.play(P, a, lambda C, h, s=s: R.consrand_pick(s, h, C, cg), Cb, R.TMAX)["solved_at"] for s in R.SEEDS]}
    return a, out


def solvers(words):
    import common2 as C2
    cache = OUT / "r2_solvers_40.json"
    if cache.exists():
        return json.load(open(cache))
    alw = C2.load1("allowed.txt")
    aidx = {w: i for i, w in enumerate(alw)}
    ans = [aidx[w] for w in C2.load1("answers.txt")]
    with Pool(8) as p:
        res = p.map(_solver_job, [(aidx[w], ans) for w in words])
    out = {alw[a]: o for a, o in res}
    json.dump(out, open(cache, "w"), indent=0)
    return out


def boot(g, value_of_word, two_stage, seed=2027):
    """g: games (player, word, solved_at); diff = solved_at - value_of_word[word]."""
    d = g.assign(diff=[sa - value_of_word[w] for sa, w in zip(g.solved_at, g.word)])
    est = float(d["diff"].mean())
    rng = np.random.default_rng(seed)
    players = d.player.unique()
    byp = {p: d[d.player == p]["diff"].values for p in players}
    bs = np.empty(B)
    for b in range(B):
        pick = rng.choice(players, len(players), replace=True)
        if two_stage:
            v = np.concatenate([rng.choice(byp[p], len(byp[p]), replace=True) for p in pick])
        else:
            v = np.concatenate([byp[p] for p in pick])
        bs[b] = v.mean()
    return {"est": est, "lo": float(np.percentile(bs, 2.5)), "hi": float(np.percentile(bs, 97.5)),
            "p_two_sided": float(min(1, 2 * min((bs >= 0).mean(), (bs <= 0).mean())))}


def main():
    W = pd.read_csv(ROOT / "exp/v2/data/wordlebot_daily.csv").drop_duplicates("game").set_index("game")
    G = llm_games()
    words = sorted(G.word.unique())
    contest = {w: int(G[G.word == w].contest.iloc[0]) for w in words}
    S = solvers(words)
    res = {"n_words": len(words), "groups": {}}
    md = ["# Round-2 Wordle: same 40 answers — humans by mode, two-stage bootstrap, solvers under both priors", ""]
    for lab, sub in (("all40", words), ("post_launch", [w for w in words if contest[w] >= LAUNCH_ID])):
        d = {"n_words": len(sub)}
        hum = {m: {w: human_word(W, contest[w], m) for w in sub} for m in ("all", "normal", "hard")}
        d["humans"] = {m: {"mean_guesses": float(np.mean([hum[m][w]["mean"] for w in sub])),
                           "s1..6": np.mean([hum[m][w]["s"] for w in sub], 0).tolist(),
                           "plays_total": int(sum(hum[m][w]["n"] for w in sub))} for m in hum}
        d["hard_share_of_plays"] = d["humans"]["hard"]["plays_total"] / d["humans"]["all"]["plays_total"]
        sol = {}
        for k in ("bayes_a", "bayes_b"):
            sol[k] = {w: (S[w][k] if S[w][k] is not None else 11) for w in sub}
        for k in ("consrand_a", "consrand_b"):
            sol[k] = {w: float(np.mean([x if x is not None else 11 for x in S[w][k]])) for w in sub}
        d["solvers_mean_guesses"] = {k: float(np.mean(list(v.values()))) for k, v in sol.items()}
        for st in ("wave1", "O"):
            g = G[(G.set == st) & G.word.isin(sub)]
            e = {"games": int(len(g)), "instances": int(g.player.nunique()), "mean_guesses": float(g.solved_at.mean())}
            for m in ("all", "normal", "hard"):
                vw = {w: hum[m][w]["mean"] for w in sub}
                e[f"minus_humans_{m}"] = {"instance_boot": boot(g, vw, False), "two_stage_boot": boot(g, vw, True)}
            for k in sol:
                e[f"minus_{k}"] = {"instance_boot": boot(g, sol[k], False), "two_stage_boot": boot(g, sol[k], True)}
            d[st] = e
        res["groups"][lab] = d
        H = d["humans"]
        md += [f"## {lab} ({len(sub)} words)", "",
               f"Humans, mean guesses (failure = 7), day-mean over words: all {H['all']['mean_guesses']:.3f}, "
               f"normal {H['normal']['mean_guesses']:.3f}, hard {H['hard']['mean_guesses']:.3f} "
               f"(hard-mode share of plays {d['hard_share_of_plays']:.3f}; plays {H['all']['plays_total']:,}).", "",
               "Solvers on the same words (guesses from the 12,972 allowed words): " +
               ", ".join(f"{k} {v:.3f}" for k, v in d["solvers_mean_guesses"].items()) +
               " (a = 2,315-answer-list prior, b = 12,972 allowed-word prior; consrand = mean of 20 seeds).", "",
               "| agent set | games | agent mean | contrast | est | CI instance-boot | CI two-stage boot |", "|---|---|---|---|---|---|---|"]
        for st in ("wave1", "O"):
            e = d[st]
            for k in ["minus_humans_all", "minus_humans_normal", "minus_humans_hard", "minus_bayes_a", "minus_bayes_b",
                      "minus_consrand_a", "minus_consrand_b"]:
                a, b2 = e[k]["instance_boot"], e[k]["two_stage_boot"]
                md.append(f"| {st} | {e['games']} | {e['mean_guesses']:.3f} | {k.replace('minus_', 'agent − ')} | {a['est']:+.3f} | "
                          f"[{a['lo']:+.3f}, {a['hi']:+.3f}] | [{b2['lo']:+.3f}, {b2['hi']:+.3f}] |")
        md.append("")
    g40 = res["groups"]["all40"]
    sv = g40["solvers_mean_guesses"]
    md += ["Reading: list knowledge is worth bayes_b − bayes_a = "
           f"{sv['bayes_b'] - sv['bayes_a']:.3f} guesses per game to an information-greedy solver on these 40 words "
           f"(consrand: {sv['consrand_b'] - sv['consrand_a']:.3f}). Humans ({g40['humans']['all']['mean_guesses']:.3f}; normal "
           f"{g40['humans']['normal']['mean_guesses']:.3f}) are close to the solver WITHOUT list knowledge (bayes_b {sv['bayes_b']:.3f}); the wave-1 "
           f"agent ({g40['wave1']['mean_guesses']:.3f}) is close to the solver WITH it (bayes_a {sv['bayes_a']:.3f}). The agent-minus-human "
           "difference is therefore of the size of the value of the prior, and the comparison cannot separate conversion from prior "
           "information (feedback channel identical, prior not).", ""]
    md += ["Notes: the human value per word is treated as fixed (≈93k plays per word); both bootstraps are therefore "
           "conditional on these 40 words. The two-stage bootstrap additionally resamples the words (games) within each "
           "resampled agent instance. Prior knowledge: the wave-1 agent was told the answers come from the original "
           "2021–22 list; bayes_a has that knowledge, bayes_b does not, so bayes_b − bayes_a bounds what list knowledge is "
           "worth to an information-greedy solver on these words."]
    json.dump(res, open(OUT / "r2_wordle.json", "w"), indent=1)
    open(OUT / "r2_wordle.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
