"""Middle bracket for the Wordle prior: the information-greedy solver under WORD-FREQUENCY priors over the
12,972 allowed words, on the same 40 answers as the agent and the humans (Section 4.4 of the paper).

The uniform allowed-word prior (bayes_b in wordle_modes.py) understates what 2022 players knew (answers are
common words); the answer-list prior (bayes_a) overstates it. A frequency prior is a middle bracket.

Priors (fixed before running; not tuned on the answers):
  freq     w(x) ∝ wordfreq word_frequency(x, 'en')  (zero-frequency words get 1/10 of the smallest nonzero value)
  sigmoid  w(x) = 1 / (1 + exp((rank(x) - 3000) / 300)), rank by wordfreq Zipf frequency (descending): roughly
           "one of the ~3000 most common five-letter words", a common choice for Wordle solvers.
Solver: at each state, the posterior over consistent allowed words is the prior restricted to them; the guess
(any allowed word) maximizes the expected information (Shannon) of the feedback under that posterior, ties broken
toward the candidate with the largest posterior weight. Unsolved within 10 counted as 11 (none occurred).

Frequency source: wordfreq 3.1.1 (data frozen in 2021, i.e. before Wordle's popularity). Frequencies are dumped once
to data/allowed_wordfreq.csv (tracked), so re-running does not need the wordfreq package.
Output: out/wordle_freq_prior.json. Deterministic.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "exp" / "v2"))
sys.path.insert(0, str(HERE))
import common2 as C2  # noqa: E402

FREQ = HERE / "data" / "allowed_wordfreq.csv"
OUT = HERE / "out"
TMAX = 10
NP = C2.N_PATTERNS


def load_freq(alw):
    if not FREQ.exists():
        import wordfreq  # only needed once
        FREQ.parent.mkdir(exist_ok=True)
        pd.DataFrame({"word": alw, "freq": [wordfreq.word_frequency(w, "en") for w in alw],
                      "zipf": [wordfreq.zipf_frequency(w, "en") for w in alw]}).to_csv(FREQ, index=False)
    d = pd.read_csv(FREQ, keep_default_na=False)
    assert list(d.word) == list(alw)
    return d


def priors(d):
    f = d.freq.to_numpy(float)
    floor = f[f > 0].min() / 10
    w_freq = np.where(f > 0, f, floor)
    order = np.lexsort((np.arange(len(d)), -d.zipf.to_numpy(float), -f))  # by frequency desc, stable
    rank = np.empty(len(d))
    rank[order] = np.arange(1, len(d) + 1)
    w_sig = 1.0 / (1.0 + np.exp((rank - 3000) / 300))
    return {"freq": w_freq / w_freq.sum(), "sigmoid": w_sig / w_sig.sum()}


def w_entropies(P, C, w):
    """Expected feedback information of every guess row under posterior weights w on candidates C."""
    w = w / w.sum()
    G = P.shape[0]
    H = np.empty(G)
    for s in range(0, G, 512):
        sub = np.asarray(P[s:s + 512, C], dtype=np.int64)
        g = sub.shape[0]
        flat = (np.arange(g, dtype=np.int64)[:, None] * NP + sub).ravel()
        m = np.bincount(flat, weights=np.tile(w, g), minlength=g * NP).reshape(g, NP)
        with np.errstate(divide="ignore", invalid="ignore"):
            H[s:s + g] = -np.where(m > 0, m * np.log2(m), 0.0).sum(1)
    return H


def play(P, answer, W, memo):
    C = np.arange(P.shape[1])
    hist = []
    for k in range(1, TMAX + 1):
        key = C.tobytes()
        if key not in memo:
            if len(C) == 1:
                g = int(C[0])
            else:
                H = w_entropies(P, C, W[C])
                ties = np.flatnonzero(H >= H.max() - 1e-9)
                inC = np.isin(ties, C)
                if inC.any():
                    tc = ties[inC]
                    g = int(tc[np.argmax(W[tc])])
                else:
                    g = int(ties[0])
            memo[key] = g
        g = memo[key]
        hist.append(g)
        if g == answer:
            return k, hist
        f = P[g, answer]
        C = C[np.asarray(P[g, C]) == f]
    return TMAX + 1, hist


def main():
    alw = C2.load1("allowed.txt")
    aidx = {w: i for i, w in enumerate(alw)}
    ans_list = set(C2.load1("answers.txt"))
    d = load_freq(alw)
    PR = priors(d)
    P = C2.r_pattern_matrix()
    same = json.load(open(OUT / "wordle_modes.json"))
    S40 = json.load(open(OUT / "solvers_40.json"))
    words = sorted(S40)
    assert len(words) == 40
    res = {"n_words": 40, "source": "wordfreq 3.1.1 (en)", "priors": {}}
    cached = json.load(open(OUT / "wordle_freq_prior.json")) if (OUT / "wordle_freq_prior.json").exists() else None
    for name, W in PR.items():
        if cached and name in cached.get("priors", {}):
            res["priors"][name] = cached["priors"][name]
            continue
        memo = {}
        per = {}
        for w in words:
            k, h = play(P, aidx[w], W, memo)
            per[w] = {"solved_at": k, "guesses": [alw[x] for x in h]}
        mean = float(np.mean([v["solved_at"] for v in per.values()]))
        top = np.argsort(-W)[:2315]
        res["priors"][name] = {
            "mean_guesses": mean, "opener": per[words[0]]["guesses"][0],
            "prior_mass_on_answer_list": float(sum(W[aidx[x]] for x in ans_list)),
            "answer_list_share_of_top2315": float(np.mean([alw[i] in ans_list for i in top])),
            "per_word": per}
        print(name, "mean", round(mean, 3), "opener", res["priors"][name]["opener"],
              "mass on list", round(res["priors"][name]["prior_mass_on_answer_list"], 3), flush=True)
    sv = same["groups"]["all40"]["solvers_mean_guesses"]
    res["bracket"] = {"bayes_answer_list_prior": sv["bayes_a"], "bayes_allowed_uniform_prior": sv["bayes_b"],
                      "humans_all": same["groups"]["all40"]["humans"]["all"]["mean_guesses"],
                      "agent_wave1": same["groups"]["all40"]["wave1"]["mean_guesses"],
                      "agent_O": same["groups"]["all40"]["O"]["mean_guesses"]}
    # agent minus frequency-prior solver, same bootstraps as wordle_modes.py (instance; two-stage)
    import wordle_modes as WM
    G = WM.llm_games()
    for name in PR:
        vw = {w: v["solved_at"] for w, v in res["priors"][name]["per_word"].items()}
        for st in ("wave1", "O"):
            g = G[G.set == st]
            res["priors"][name][f"{st}_minus_solver"] = {"instance_boot": WM.boot(g, vw, False),
                                                         "two_stage_boot": WM.boot(g, vw, True)}
            e = res["priors"][name][f"{st}_minus_solver"]
            print(name, st, {k: (round(v["est"], 3), round(v["lo"], 3), round(v["hi"], 3)) for k, v in e.items()})
        hum = same["groups"]["all40"]["humans"]["all"]["mean_guesses"]
        res["priors"][name]["humans_minus_solver"] = hum - res["priors"][name]["mean_guesses"]
    json.dump(res, open(OUT / "wordle_freq_prior.json", "w"), indent=1)
    print(json.dumps(res["bracket"], indent=1))


if __name__ == "__main__":
    main()
