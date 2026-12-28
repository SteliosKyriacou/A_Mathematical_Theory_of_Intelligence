"""Reference agents on all 2315 answers (uniform prior), normal mode, simulated up to 10 guesses.

Agents
  bayes      : deterministic max-entropy (expected-information) guesser over the full allowed list,
               ties -> prefer candidates -> lowest index in allowed.txt. First guess by the same rule.
  consrand   : guesses a uniformly random candidate consistent with history. Each seed k is a
               *deterministic* policy: index = blake2b(seed, feedback-history) mod |C|; the randomised
               agent is the uniform mixture over seeds (so its leakage is the mean of per-seed leakages).
  blind      : ignores feedback; seed k plays a fixed random sequence of distinct answer words.

Outputs (exp/out/): histories_<agent>.jsonl, agent_metrics.csv, agents_per_word.csv, bound_check.csv
Metrics per t = 0..9 (t = rounds of feedback observed before the (t+1)-th guess):
  s_t = P(solved within t+1 guesses); Gamma_t = log2(s_t/s0), s0 = 1/2315;
  I_t = mean log2(2315/|C_t|); Lambda_t = # distinct feedback histories of length t (deterministic policy);
  ceiling_t = min(log2 2315, log2 Lambda_t, t log2 243); ratio_t = s_t / (Lambda_t s0) (must be <= 1).
"""
import hashlib
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

from wordle import ALL_GREEN, N_PATTERNS, OUT, code_str, get_pattern_matrix, load_words

TMAX = 10
SEEDS = list(range(20))  # consistent-random seeds
BLIND_SEEDS = list(range(20))
ANS = load_words("answers.txt")
ALW = load_words("allowed.txt")
NA = len(ANS)
S0 = 1.0 / NA
AIDX = {w: i for i, w in enumerate(ALW)}
ANS_IN_ALW = np.array([AIDX[w] for w in ANS])
P = get_pattern_matrix()  # [allowed, answers]
PA = P[ANS_IN_ALW]  # [answers as guesses, answers]
IS_ANS = np.zeros(len(ALW), bool)
IS_ANS[ANS_IN_ALW] = True

_memo = {}


def entropies(C):
    sub = P[:, C].astype(np.int64)
    n = len(C)
    flat = (np.arange(P.shape[0], dtype=np.int64)[:, None] * N_PATTERNS + sub).ravel()
    cnt = np.bincount(flat, minlength=P.shape[0] * N_PATTERNS).reshape(P.shape[0], N_PATTERNS).astype(np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(cnt > 0, cnt * np.log2(cnt), 0.0).sum(1)
    return np.log2(n) - t / n


def bayes_choice(C):
    """C: sorted np.array of answer indices consistent with history. Returns allowed index."""
    key = C.tobytes()
    if key in _memo:
        return _memo[key]
    if len(C) == 1:
        g = int(ANS_IN_ALW[C[0]])
    else:
        H = entropies(C)
        best = H.max()
        ties = np.flatnonzero(H >= best - 1e-9)
        cand = np.zeros(len(ALW), bool)
        cand[ANS_IN_ALW[C]] = True
        tc = ties[cand[ties]]
        g = int(tc[0] if len(tc) else ties[0])
    _memo[key] = g
    return g


def play(answer, choose):
    """choose(C, hist) -> allowed index. Returns dict with guesses, feedback codes, sizes."""
    C = np.arange(NA)
    guesses, fbs, sizes = [], [], [NA]
    solved_at = None
    for k in range(TMAX):
        g = choose(C, fbs)
        f = int(P[g, answer])
        guesses.append(ALW[g])
        fbs.append(f)
        C = C[P[g, C] == f]
        sizes.append(len(C))
        if f == ALL_GREEN:
            solved_at = k + 1
            break
    return {"answer": ANS[answer], "guesses": guesses, "feedback": [code_str(x) for x in fbs],
            "fb_codes": fbs, "sizes": sizes, "solved_at": solved_at}


def run_bayes():
    return [play(a, lambda C, h: bayes_choice(C)) for a in range(NA)]


def consrand_choice_factory(seed):
    def ch(C, hist):
        h = hashlib.blake2b(f"{seed}|{','.join(map(str, hist))}".encode(), digest_size=8).digest()
        return int(ANS_IN_ALW[C[int.from_bytes(h, "little") % len(C)]])
    return ch


def run_consrand(seed):
    ch = consrand_choice_factory(seed)
    return [play(a, ch) for a in range(NA)]


def run_blind(seed):
    rng = np.random.default_rng(1000 + seed)
    seq = ANS_IN_ALW[rng.permutation(NA)[:TMAX]]
    return [play(a, lambda C, h: int(seq[len(h)])) for a in range(NA)]


def metrics(games, agent, seed):
    rows = []
    for t in range(TMAX):
        solved = np.array([g["solved_at"] is not None and g["solved_at"] <= t + 1 for g in games])
        s = solved.mean()
        # observation after t rounds = first t feedbacks (pad solved games with GGGGG; injective anyway)
        hist = set()
        sizes = []
        for g in games:
            fb = g["fb_codes"] + [ALL_GREEN] * TMAX
            hist.add(tuple(fb[:t]))
            sz = g["sizes"]
            sizes.append(sz[t] if t < len(sz) else 1)
        lam = len(hist)
        I = float(np.mean(np.log2(NA / np.array(sizes))))
        rows.append({"agent": agent, "seed": seed, "t": t, "s": s, "n_solved": int(solved.sum()),
                     "Gamma": float(np.log2(s / S0)) if s > 0 else float("-inf"), "I": I,
                     "Lambda": lam, "log2Lambda": float(np.log2(lam)),
                     "ceiling": float(min(np.log2(NA), np.log2(lam), t * np.log2(243))),
                     "ratio_s_over_LambdaS0": s / (lam * S0)})
    return rows


def dump(games, agent, seed):
    with open(os.path.join(OUT, f"histories_{agent}.jsonl"), "a") as fh:
        for g in games:
            d = {k: v for k, v in g.items() if k != "fb_codes"}
            d["seed"] = seed
            fh.write(json.dumps(d) + "\n")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for a in ["bayes", "consrand", "blind"]:
        p = os.path.join(OUT, f"histories_{a}.jsonl")
        if os.path.exists(p):
            os.remove(p)
    rows = []
    bay = run_bayes()
    dump(bay, "bayes", 0)
    rows += metrics(bay, "bayes", 0)
    print("bayes first guess:", bay[0]["guesses"][0], "distinct states memoised:", len(_memo), flush=True)
    with Pool(16) as pool:
        cr = pool.map(run_consrand, SEEDS)
        bl = pool.map(run_blind, BLIND_SEEDS)
    for s, g in zip(SEEDS, cr):
        dump(g, "consrand", s)
        rows += metrics(g, "consrand", s)
    for s, g in zip(BLIND_SEEDS, bl):
        dump(g, "blind", s)
        rows += metrics(g, "blind", s)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT, "agent_metrics_by_seed.csv"), index=False)
    # mixture aggregates: s and Lambda averaged over seeds (Lambda of a uniform seed-mixture = mean Lambda)
    agg = df.groupby(["agent", "t"]).agg(s=("s", "mean"), s_sd=("s", "std"), I=("I", "mean"),
                                         Lambda=("Lambda", "mean"), max_ratio_seed=("ratio_s_over_LambdaS0", "max")).reset_index()
    agg["Gamma"] = np.log2(agg.s / S0)
    agg["log2Lambda"] = np.log2(agg.Lambda)
    agg["ceiling"] = np.minimum(np.minimum(np.log2(NA), agg.log2Lambda), agg.t * np.log2(243))
    agg["ratio_mixture"] = agg.s / (agg.Lambda * S0)
    agg.to_csv(os.path.join(OUT, "agent_metrics.csv"), index=False)
    # per-word results
    pw = pd.DataFrame({"word": ANS, "bayes_n": [g["solved_at"] for g in bay]})
    crn = np.array([[g["solved_at"] for g in G] for G in cr], dtype=float)  # seeds x words
    pw["consrand_mean_n"] = crn.mean(0)
    for k in range(1, 7):
        pw[f"consrand_p_le{k}"] = (crn <= k).mean(0)
    pw["consrand_p_fail6"] = (crn > 6).mean(0)
    pw.to_csv(os.path.join(OUT, "agents_per_word.csv"), index=False)
    pd.set_option("display.width", 200)
    print(agg.to_string())
    print("MAX ratio s/(Lambda s0) over all agents/seeds/t:", df.ratio_s_over_LambdaS0.max())
    print("bayes guess-count distribution:", pd.Series(pw.bayes_n).value_counts().sort_index().to_dict(),
          "mean", pw.bayes_n.mean())
    print("consrand mean guesses:", np.nanmean(crn), "fail>6 rate:", (crn > 6).mean())
