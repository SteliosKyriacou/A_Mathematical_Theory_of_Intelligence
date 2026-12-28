"""Reference agents for the v2 sets.

SET M (all 7776 secrets, uniform prior, s0 = 1/7776, up to 10 guesses):
  bayes    : deterministic expected-information (one-step max-entropy) guesser over ALL 7776 strings;
             ties -> prefer current candidates -> lowest lexicographic index.
  consrand : uniformly random consistent candidate; seed k is the deterministic policy
             index = blake2b(seed, feedback-history) mod |C| (20 seeds; mixture = average over seeds).
  exact ceilings: F = # feasible feedback patterns (over all guess/secret pairs); T1+T3 card. ceiling
             s_t <= min(1, F^t / 7776) (s_t = solved within t+1 guesses); Bayes Lambda_t = # distinct
             length-t feedback histories of the deterministic Bayes policy; exact optimal guess-2 ceiling
             max_g #distinct patterns(g) / 7776. This is the exact optimum of P(solved within 2 guesses), not
             just a bound: for opener g each feedback class c is hit with prob |c|/7776 and the best second guess
             (any member of c) wins with prob 1/|c|, so the total is #classes/7776 (= Lambda_1 s0, T1 tight).
SET R (the 30 R answers only; guesses from allowed.txt, 12972):
  prior (a) uniform over the original 2315 answers (s0 = 1/2315; 9 of the 30 R answers are NOT in it:
            when the posterior becomes empty the agent falls back to prior (b) candidates consistent with
            the history — documented "fallback");
  prior (b) uniform over all 12972 allowed words (contains every R answer; s0 = 1/12972).
  bayes(a), bayes(b), consrand(a), consrand(b) (20 seeds). Unsolved within TMAX=10 counted as 11 in means.
Outputs (out/): M_agent_metrics.csv, M_agent_metrics_by_seed.csv, M_per_secret.csv, M_histories_bayes.jsonl,
  M_ceilings.json, R_agents_per_word.csv, R_histories_bayes.jsonl
"""
import hashlib
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

from common2 import (ALL_GREEN, M_STRINGS, NM, OUT2, code_str, entropies, load1, load_secrets, m_pattern_matrix,
                     r_pattern_matrix)

TMAX = 10
SEEDS = list(range(20))


# ---------------------------------------------------------------- generic machinery
class Solver:
    def __init__(self, P, cand_guess_idx):
        """P: [guesses x candidates]; cand_guess_idx[c] = guess-row index of candidate c."""
        self.P = P
        self.cg = np.asarray(cand_guess_idx)
        self.memo = {}

    def bayes(self, C):
        key = C.tobytes()
        if key in self.memo:
            return self.memo[key]
        if len(C) == 1:
            g = int(self.cg[C[0]])
        else:
            H = entropies(self.P, C)
            ties = np.flatnonzero(H >= H.max() - 1e-9)
            cand = np.zeros(self.P.shape[0], bool)
            cand[self.cg[C]] = True
            tc = ties[cand[ties]]
            g = int(tc[0] if len(tc) else ties[0])
        self.memo[key] = g
        return g


def consrand_pick(seed, hist, C, cg):
    h = hashlib.blake2b(f"{seed}|{','.join(map(str, hist))}".encode(), digest_size=8).digest()
    return int(cg[C[int.from_bytes(h, "little") % len(C)]])


def play(P, answer, choose, C0, tmax, Cfb=None):
    """Simulate; C0 = initial candidate array (columns of P). Cfb: fallback candidate array if C empties.
    Returns dict with guess rows, fb codes, sizes (of C under the *primary* prior, 0 if empty), solved_at."""
    C = C0
    Cb = Cfb
    guesses, fbs, sizes, sizes_b = [], [], [len(C0)], [len(Cfb) if Cfb is not None else None]
    solved_at = None
    for k in range(tmax):
        use = C if len(C) else Cb
        g = choose(use, fbs)
        f = int(P[g, answer])
        guesses.append(g)
        fbs.append(f)
        C = C[np.asarray(P[g, C]) == f] if len(C) else C
        if Cb is not None:
            Cb = Cb[np.asarray(P[g, Cb]) == f]
            sizes_b.append(len(Cb))
        sizes.append(len(C))
        if f == ALL_GREEN:
            solved_at = k + 1
            break
    return {"guesses": guesses, "fb": fbs, "sizes": sizes, "sizes_b": sizes_b, "solved_at": solved_at}


def metrics(games, n0, agent, seed, F):
    s0 = 1 / n0
    rows = []
    for t in range(TMAX):
        solved = np.array([g["solved_at"] is not None and g["solved_at"] <= t + 1 for g in games])
        s = solved.mean()
        hist = set()
        sizes = []
        for g in games:
            fb = g["fb"] + [ALL_GREEN] * TMAX
            hist.add(tuple(fb[:t]))
            sz = g["sizes"]
            sizes.append(sz[t] if t < len(sz) else 1)
        lam = len(hist)
        rows.append({"agent": agent, "seed": seed, "t": t, "guess": t + 1, "s": s, "n_solved": int(solved.sum()),
                     "Gamma": float(np.log2(s / s0)) if s > 0 else float("-inf"),
                     "I": float(np.mean(np.log2(n0 / np.array(sizes)))),
                     "Lambda": lam, "log2Lambda": float(np.log2(lam)),
                     "ceiling_card_bits": float(min(np.log2(n0), t * np.log2(F))),
                     "ceiling_bits": float(min(np.log2(n0), np.log2(lam), t * np.log2(F))),
                     "ratio_s_over_LambdaS0": s / (lam * s0)})
    return rows


# ---------------------------------------------------------------- set M
_PM = None


def _pm():
    global _PM
    if _PM is None:
        _PM = m_pattern_matrix()
    return _PM


def m_consrand(seed):
    P = _pm()
    cg = np.arange(NM)
    return [play(P, a, lambda C, h: consrand_pick(seed, h, C, cg), np.arange(NM), TMAX) for a in range(NM)]


def run_M():
    P = _pm()
    # feasible patterns and per-guess pattern counts
    feas = np.zeros(243, bool)
    npat = np.zeros(NM, int)
    for g in range(NM):
        u = np.unique(P[g])
        feas[u] = True
        npat[g] = len(u)
    F = int(feas.sum())
    infeasible = [code_str(c) for c in range(243) if not feas[c]]
    best = np.flatnonzero(npat == npat.max())
    sol = Solver(P, np.arange(NM))
    bay = [play(P, a, lambda C, h: sol.bayes(C), np.arange(NM), TMAX) for a in range(NM)]
    print("M bayes done; memo states", len(sol.memo), flush=True)
    rows = metrics(bay, NM, "bayes", 0, F)
    with Pool(16) as pool:
        cr = pool.map(m_consrand, SEEDS)
    for s, g in zip(SEEDS, cr):
        rows += metrics(g, NM, "consrand", s, F)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT2, "M_agent_metrics_by_seed.csv"), index=False)
    agg = df.groupby(["agent", "t"]).agg(guess=("guess", "first"), s=("s", "mean"), s_sd=("s", "std"),
                                         I=("I", "mean"), Lambda=("Lambda", "mean"),
                                         max_ratio_seed=("ratio_s_over_LambdaS0", "max")).reset_index()
    agg["Gamma"] = np.log2(agg.s / (1 / NM))
    agg["log2Lambda"] = np.log2(agg.Lambda)
    agg["ceiling_card_s"] = np.minimum(1.0, float(F) ** agg.t / NM)
    agg["ceiling_card_bits"] = np.minimum(np.log2(NM), agg.t * np.log2(F))
    agg["ratio_mixture"] = agg.s / (agg.Lambda / NM)
    agg.to_csv(os.path.join(OUT2, "M_agent_metrics.csv"), index=False)
    ps = pd.DataFrame({"secret": M_STRINGS, "bayes_n": [g["solved_at"] for g in bay]})
    crn = np.array([[g["solved_at"] if g["solved_at"] else TMAX + 1 for g in G] for G in cr], float)
    ps["consrand_mean_n"] = crn.mean(0)
    for k in range(1, TMAX + 1):
        ps[f"consrand_p_le{k}"] = (crn <= k).mean(0)
    ps.to_csv(os.path.join(OUT2, "M_per_secret.csv"), index=False)
    with open(os.path.join(OUT2, "M_histories_bayes.jsonl"), "w") as fh:
        for a, g in enumerate(bay):
            fh.write(json.dumps({"secret": M_STRINGS[a], "guesses": [M_STRINGS[x] for x in g["guesses"]],
                                 "feedback": [code_str(x) for x in g["fb"]], "sizes": g["sizes"],
                                 "solved_at": g["solved_at"]}) + "\n")
    bn = ps.bayes_n.to_numpy(float)
    ceil = {"n_secrets": NM, "s0": 1 / NM, "log2_n": float(np.log2(NM)),
            "feasible_patterns": F, "infeasible_patterns": infeasible, "log2_F": float(np.log2(F)),
            "guess2_ceiling_max_patterns": int(npat.max()), "guess2_ceiling_s": float(npat.max() / NM),
            "guess2_ceiling_Gamma_bits": float(np.log2(npat.max())),
            "guess2_best_first_guesses": [M_STRINGS[i] for i in best],
            "patterns_by_first_guess_shape": {},
            "card_ceiling_s_by_guess": {int(t + 1): float(min(1.0, F ** t / NM)) for t in range(TMAX)},
            "bayes_first_guess": M_STRINGS[bay[0]["guesses"][0]],
            "bayes_first_guess_patterns": int(npat[bay[0]["guesses"][0]]),
            "bayes_first_guess_entropy": float(entropies(P[[bay[0]["guesses"][0]]], np.arange(NM))[0]),
            "bayes_mean_guesses": float(bn.mean()), "bayes_max_guesses": int(bn.max()),
            "bayes_distribution": {int(k): int(v) for k, v in pd.Series(bn).value_counts().sort_index().items()},
            "bayes_memo_states": len(sol.memo),
            "consrand_mean_guesses": float(crn.mean()), "consrand_fail_rate_10": float((crn > 10).mean()),
            "consrand_max_guesses": int(crn[crn <= TMAX].max()),
            "max_ratio_s_over_LambdaS0_any_seed": float(df.ratio_s_over_LambdaS0.max())}
    # pattern counts by the "shape" (multiset of letter multiplicities) of the first guess
    for g in range(NM):
        shape = "".join(map(str, sorted(np.unique(list(M_STRINGS[g]), return_counts=True)[1], reverse=True)))
        ceil["patterns_by_first_guess_shape"].setdefault(shape, set()).add(int(npat[g]))
    ceil["patterns_by_first_guess_shape"] = {k: sorted(v) for k, v in ceil["patterns_by_first_guess_shape"].items()}
    json.dump(ceil, open(os.path.join(OUT2, "M_ceilings.json"), "w"), indent=1)
    pd.set_option("display.width", 250)
    print(agg.to_string())
    print(json.dumps(ceil, indent=1))


# ---------------------------------------------------------------- set R
_PR = None


def _pr():
    global _PR
    if _PR is None:
        _PR = np.asarray(r_pattern_matrix())
    return _PR


def r_one(args):
    """All R agents for one answer (index into allowed)."""
    a, answers_idx = args
    P = _pr()
    nall = P.shape[0]
    cg = np.arange(nall)
    Ca, Cb = np.asarray(answers_idx), np.arange(nall)
    out = {}
    sa = Solver(P, cg)
    sb = Solver(P, cg)
    out["bayes_a"] = play(P, a, lambda C, h: sa.bayes(C), Ca, TMAX, Cfb=Cb)
    out["bayes_b"] = play(P, a, lambda C, h: sb.bayes(C), Cb, TMAX)
    out["consrand_a"] = [play(P, a, lambda C, h, s=s: consrand_pick(s, h, C, cg), Ca, TMAX, Cfb=Cb)["solved_at"]
                         for s in SEEDS]
    out["consrand_b"] = [play(P, a, lambda C, h, s=s: consrand_pick(s, h, C, cg), Cb, TMAX)["solved_at"]
                         for s in SEEDS]
    return a, out


def run_R():
    sec = load_secrets()["R"]["games"]
    alw = load1("allowed.txt")
    aidx = {w: i for i, w in enumerate(alw)}
    ans = [aidx[w] for w in load1("answers.txt")]
    words = sorted({v["word"] for v in sec.values()})
    P = _pr()
    # cache first-guess entropies (shared by every game) for both priors
    for name, C in [("a", np.asarray(ans)), ("b", np.arange(len(alw)))]:
        p = os.path.join(OUT2, f"R_first_entropy_{name}.npy")
        if not os.path.exists(p):
            np.save(p, entropies(P, np.sort(C)))
    with Pool(10) as pool:
        res = pool.map(r_one, [(aidx[w], ans) for w in words])
    rows = []
    with open(os.path.join(OUT2, "R_histories_bayes.jsonl"), "w") as fh:
        for a, o in res:
            w = alw[a]
            for pr in "ab":
                b = o[f"bayes_{pr}"]
                fh.write(json.dumps({"answer": w, "prior": pr, "guesses": [alw[x] for x in b["guesses"]],
                                     "feedback": [code_str(x) for x in b["fb"]], "sizes": b["sizes"],
                                     "sizes_b": b["sizes_b"], "solved_at": b["solved_at"]}) + "\n")
            row = {"word": w, "in_original_2315": w in set(load1("answers.txt")),
                   "bayes_a_n": o["bayes_a"]["solved_at"], "bayes_a_fallback_used": 0 in o["bayes_a"]["sizes"],
                   "bayes_b_n": o["bayes_b"]["solved_at"],
                   "bayes_a_first": alw[o["bayes_a"]["guesses"][0]], "bayes_b_first": alw[o["bayes_b"]["guesses"][0]]}
            for pr in "ab":
                n = np.array([x if x else TMAX + 1 for x in o[f"consrand_{pr}"]], float)
                row[f"consrand_{pr}_mean_n"] = n.mean()
                for k in range(1, 7):
                    row[f"consrand_{pr}_p_le{k}"] = (n <= k).mean()
            rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT2, "R_agents_per_word.csv"), index=False)
    print(df.to_string())
    print(df[["bayes_a_n", "bayes_b_n", "consrand_a_mean_n", "consrand_b_mean_n"]].mean())


if __name__ == "__main__":
    os.makedirs(OUT2, exist_ok=True)
    which = sys.argv[1:] or ["M", "R"]
    if "M" in which:
        run_M()
    if "R" in which:
        run_R()
