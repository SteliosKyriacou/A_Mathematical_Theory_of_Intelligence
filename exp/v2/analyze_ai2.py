"""Analyse AI-agent games logged by referee2.py (data/ai_games2.jsonl) — sets R, O and M.

  python analyze_ai2.py                 # real players only (ids starting with 'test' excluded)
  python analyze_ai2.py --include-test  # pipeline check

Per set (prior / s0 / candidate universe C_0 / guess universe):
  M : uniform over all 7776 strings, s0 = 1/7776; guesses = all 7776 strings; K = 10 guesses.
  R : prior (b) uniform over allowed.txt (12972 words; contains every R answer), s0 = 1/12972, guesses = allowed.
      s_t is also reported against prior (a) (original 2315 answers, s0 = 1/2315), but 9/30 R answers are outside
      that prior, so prior-(a) Gamma is NOT a T1-valid quantity for set R (reported for comparability only).
  O : uniform over the original 2315 answers (same as referee 1), s0 = 1/2315, guesses = allowed. K = 6.
Metrics (same as ../analyze_ai.py + pooled CIs as ../analyze_ai_pooled.py):
  s_k (solved within k guesses) and Gamma = log2(s_k/s0) with bootstrap CIs (B = 10,000 over games, seed 2027;
  cluster bootstrap over players as sensitivity); ceilings min(1, F^(k-1) s0) and the exact guess-2 ceiling;
  I_t = log2(|C_0|/|C_t|) vs the Bayes solver on the same secret; realised bits/guess vs Bayes bits/guess
  (log2|C_0| / Bayes guesses); acquisition efficiency H(fb of guess | C_t) / max_g H(fb of g | C_t);
  conversion = fraction of guesses consistent with the history (as a possible secret) and fraction in C_t;
  first-guess hit rate (vs s0: T1 forensics), opener diversity (distinct openers, opener entropy, top share).
Comparisons: (i) set O vs referee-1 games on the SAME 40 words (priming ablation: opener distribution, mean
guesses, s_k, paired by word); (ii) all sets vs the old 40 games and vs Bayes on the same secrets
(excess guesses AI - Bayes, a difficulty-normalised contamination check: R is post-cutoff, O/old are 2022 words).
Outputs: out/ai2_per_game.csv, out/ai2_per_guess.csv, out/ai2_summary.json, out/ai2_report.md,
         paper/figs/v2_ai_cdf.{pdf,png}, paper/figs/v2_ai_gamma.{pdf,png}
"""
import argparse
import json
import os
import sys
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common2 import (DATA2, EXP, FIGS, M_IDX, M_STRINGS, NM, OUT2, entropies, fb_code, feedback, load1,  # noqa: E402
                     load_secrets, m_pattern_matrix, r_pattern_matrix)

sys.path.insert(0, EXP)
from wordle import get_pattern_matrix  # noqa: E402

OUT1 = os.path.join(EXP, "out")
B = 10_000
ap = argparse.ArgumentParser()
ap.add_argument("--include-test", action="store_true")
ap.add_argument("--log", default=os.path.join(DATA2, "ai_games2.jsonl"))
args = ap.parse_args()
rng = np.random.default_rng(2027)

sec = load_secrets()
ALW = load1("allowed.txt")
ANS = load1("answers.txt")
AIDX = {w: i for i, w in enumerate(ALW)}
ANS_ID = {w: i for i, w in enumerate(ANS)}


# ------------------------------------------------------------------ set configuration
class SetCfg:
    pass


def cfg_M():
    c = SetCfg()
    c.name, c.K = "M", 10
    c.P = m_pattern_matrix()
    c.n0 = NM
    c.gidx = M_IDX                       # guess string -> row
    c.cidx = M_IDX                       # secret -> column
    c.cand_rows = np.arange(NM)          # candidate column -> guess row
    c.F = json.load(open(os.path.join(OUT2, "M_ceilings.json")))
    c.feasible = c.F["feasible_patterns"]
    c.guess2 = c.F["guess2_ceiling_max_patterns"]
    ps = pd.read_csv(os.path.join(OUT2, "M_per_secret.csv")).set_index("secret")
    c.bayes_n = ps.bayes_n.to_dict()
    c.cr = ps
    c.cr_cols = lambda k: f"consrand_p_le{k}"
    c.bayes_hist = {}
    for line in open(os.path.join(OUT2, "M_histories_bayes.jsonl")):
        d = json.loads(line)
        c.bayes_hist[d["secret"]] = d["sizes"]
    c.universe_word = lambda g: True  # every 5-string over the alphabet is a possible secret
    c.consistency_pool = M_STRINGS
    c.first_H = None
    return c


def cfg_R():
    c = SetCfg()
    c.name, c.K = "R", 6
    c.P = np.asarray(r_pattern_matrix())
    c.n0 = len(ALW)
    c.gidx = AIDX
    c.cidx = AIDX
    c.cand_rows = np.arange(len(ALW))
    pw = pd.read_csv(os.path.join(OUT2, "R_agents_per_word.csv")).set_index("word")
    c.bayes_n = pw.bayes_b_n.to_dict()
    c.bayes_n_a = pw.bayes_a_n.to_dict()
    c.cr = pw
    c.cr_cols = lambda k: f"consrand_b_p_le{k}"
    c.bayes_hist = {}
    for line in open(os.path.join(OUT2, "R_histories_bayes.jsonl")):
        d = json.loads(line)
        if d["prior"] == "b":
            c.bayes_hist[d["answer"]] = d["sizes"]
    c.first_H = np.load(os.path.join(OUT2, "R_first_entropy_b.npy"))
    c.guess2 = guess2_cached("R_guess2_max_patterns", c.P)
    return c


def cfg_O():
    c = SetCfg()
    c.name, c.K = "O", 6
    c.P = get_pattern_matrix()  # [allowed x answers]
    c.n0 = len(ANS)
    c.gidx = AIDX
    c.cidx = ANS_ID
    c.cand_rows = np.array([AIDX[w] for w in ANS])
    pw = pd.read_csv(os.path.join(OUT1, "agents_per_word.csv")).set_index("word")
    c.bayes_n = pw.bayes_n.to_dict()
    c.cr = pw
    c.cr_cols = lambda k: f"consrand_p_le{k}"
    c.bayes_hist = {}
    for line in open(os.path.join(OUT1, "histories_bayes.jsonl")):
        d = json.loads(line)
        c.bayes_hist[d["answer"]] = d["sizes"]
    c.first_H = None
    c.guess2 = guess2_cached("O_guess2_max_patterns", c.P)
    return c


def guess2_cached(name, P):
    p = os.path.join(OUT2, name + ".json")
    if not os.path.exists(p):
        json.dump({"max_patterns_any_opener": n_patterns_max(P)}, open(p, "w"))
    return json.load(open(p))["max_patterns_any_opener"]


def n_patterns_max(P):
    best = 0
    for s in range(0, P.shape[0], 512):
        blk = np.sort(np.asarray(P[s:s + 512]), axis=1)
        best = max(best, int(((np.diff(blk, axis=1) != 0).sum(1) + 1).max()))
    return best


# ------------------------------------------------------------------ read log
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

SET_OF = {g: s for s in ("R", "O", "M") for g in sec[s]["games"]}
present = sorted({SET_OF[g] for (_, g) in games})
CFG = {}
H_cache = {}


def ent(c, C):
    key = (c.name, C.tobytes())
    if key not in H_cache:
        if len(C) == c.n0 and c.first_H is not None:
            H_cache[key] = c.first_H
        else:
            H_cache[key] = entropies(c.P, C)
    return H_cache[key]


per_game, per_guess = [], []
for (player, gid), recs in sorted(games.items()):
    s = SET_OF[gid]
    if s not in CFG:
        CFG[s] = {"M": cfg_M, "R": cfg_R, "O": cfg_O}[s]()
    c = CFG[s]
    word = sec[s]["games"][gid]["word"]
    C = np.arange(c.n0)
    hist = []
    pool = c.consistency_pool if s == "M" else ALW
    for k, r in enumerate(recs):
        g = r["guess"]
        gi = c.gidx[g]
        assert feedback(g, word) == r["feedback"], (player, gid, g)
        cons_word = all(feedback(pg, g) == pf for pg, pf in hist)
        cons_cand = bool(g in c.cidx and c.cidx[g] in set(C.tolist()))
        H = ent(c, C) if len(C) > 1 else np.zeros(c.P.shape[0])
        Hg, Hmax = float(H[gi]), float(H.max())
        f = fb_code(r["feedback"])
        C2 = C[np.asarray(c.P[gi, C]) == f]
        per_guess.append({"set": s, "player": player, "game": gid, "word": word, "k": k + 1, "guess": g,
                          "feedback": r["feedback"], "C_before": len(C), "C_after": len(C2),
                          "bits": float(np.log2(len(C) / len(C2))), "H_guess": Hg, "H_max": Hmax,
                          "acq_eff": Hg / Hmax if Hmax > 0 else 1.0,
                          "consistent_word": cons_word, "consistent_candidate": cons_cand})
        hist.append((g, r["feedback"]))
        C = C2
    solved_at = next((i + 1 for i, r in enumerate(recs) if r["feedback"] == "GGGGG"), None)
    over = solved_at is not None or len(recs) >= c.K
    bn = c.bayes_n[word]
    row = {"set": s, "player": player, "game": gid, "word": word, "n_valid": len(recs), "solved_at": solved_at,
           "finished": over, "bits_total": float(np.log2(c.n0 / len(C))), "bayes_n": bn,
           "bayes_bits_per_guess": float(np.log2(c.n0) / bn), "consrand_mean_n": float(c.cr.loc[word, "consrand_b_mean_n"
                                                                                               if s == "R" else "consrand_mean_n"]),
           "opener": recs[0]["guess"]}
    for k in range(1, c.K + 1):
        row[f"consrand_p_le{k}"] = float(c.cr.loc[word, c.cr_cols(k)])
    if s == "R":
        row["bayes_n_prior_a"] = c.bayes_n_a[word]
        row["in_original_2315"] = sec["R"]["games"][gid]["in_original_2315"]
    if s == "O":
        row["orig_game"] = sec["O"]["games"][gid]["orig_game"]
    per_game.append(row)

pg = pd.DataFrame(per_game)
pq = pd.DataFrame(per_guess)
pg.to_csv(os.path.join(OUT2, "ai2_per_game.csv"), index=False)
pq.to_csv(os.path.join(OUT2, "ai2_per_guess.csv"), index=False)


# ------------------------------------------------------------------ helpers
def ci(x):
    return [float(np.quantile(x, 0.025)), float(np.quantile(x, 0.975))]


def boot_rows(n, B=B):
    return rng.integers(0, n, size=(B, n))


def cluster_idx(players, B=B):
    up = np.unique(players)
    rows = {p: np.flatnonzero(players == p) for p in up}
    pick = rng.integers(0, len(up), size=(B, len(up)))
    return [np.concatenate([rows[up[j]] for j in pk]) for pk in pick]


def gamma(s, s0):
    s = np.asarray(s, float)
    with np.errstate(divide="ignore"):
        return np.where(s > 0, np.log2(s / s0), -np.inf)


def pooled_rate(sub, col, gi, n, idx):
    num = np.bincount(gi[sub.index], weights=sub[col].astype(float), minlength=n)
    den = np.bincount(gi[sub.index], minlength=n).astype(float)
    if den.sum() == 0:
        return {"rate": None, "n_guesses": 0}
    bs = num[idx].sum(1) / np.maximum(den[idx].sum(1), 1e-12)
    return {"rate": float(num.sum() / den.sum()), "ci": ci(bs), "n_guesses": int(den.sum())}


def opener_stats(openers):
    vc = pd.Series(openers).value_counts()
    p = vc.to_numpy(float) / vc.sum()
    return {"n": int(vc.sum()), "distinct": int(len(vc)), "entropy_bits": float(-(p * np.log2(p)).sum()),
            "top": vc.index[0], "top_share": float(p[0]), "counts": {k: int(v) for k, v in vc.items()}}


def set_summary(s, d, dq):
    c = CFG[s]
    K, s0 = c.K, 1 / c.n0
    d = d.sort_values(["player", "game"]).reset_index(drop=True)
    n = len(d)
    ks = np.arange(1, K + 1)
    sa = d.solved_at.fillna(99).to_numpy()
    ai = (sa[:, None] <= ks[None, :]).astype(float)
    bay = (d.bayes_n.to_numpy()[:, None] <= ks[None, :]).astype(float)
    cr = d[[f"consrand_p_le{k}" for k in ks]].to_numpy(float)
    idx = boot_rows(n)
    cidx = cluster_idx(d.player.to_numpy())
    out = {"n_games": n, "n_players": int(d.player.nunique()), "s0": s0, "K": K}
    if s == "R":
        out["note_prior"] = ("s0 = 1/12972 (prior (b) = allowed.txt, contains all 30 answers). Prior (a) (2315) "
                             "excludes 9/30 answers; Gamma_a reported for comparability only.")
    curves = {}
    for name, m in [("ai", ai), ("bayes", bay), ("consrand", cr)]:
        pt, bs = m.mean(0), m[idx].mean(1)
        lo, hi = np.quantile(bs, 0.025, 0), np.quantile(bs, 0.975, 0)
        curves[name] = {int(k): {"s": float(pt[i]), "ci": [float(lo[i]), float(hi[i])],
                                 "Gamma": float(gamma(pt[i], s0)),
                                 "Gamma_ci": [float(gamma(lo[i], s0)), float(gamma(hi[i], s0))]}
                        for i, k in enumerate(ks)}
        if name == "ai":
            bc = np.array([m[r].mean(0) for r in cidx])
            out["s_ai_cluster_ci"] = {int(k): ci(bc[:, i]) for i, k in enumerate(ks)}
            if s == "R":
                out["s_ai_Gamma_prior_a"] = {int(k): float(gamma(pt[i], 1 / 2315)) for i, k in enumerate(ks)}
    out["s"] = curves
    F = c.feasible if s == "M" else 243
    out["ceiling"] = {"feasible_patterns": int(F) if s == "M" else "243 (238 occur on answer x answer pairs)",
                      "card_s": {int(k): float(min(1.0, float(F) ** (int(k) - 1) * s0)) for k in ks},
                      "guess2_exact_s": float(c.guess2 * s0), "guess2_max_patterns": int(c.guess2)}
    pd_ = ai - bay
    out["paired_ai_minus_bayes"] = {int(k): {"diff": float(pd_[:, i].mean()), "ci": ci(pd_[idx].mean(1)[:, i])}
                                    for i, k in enumerate(ks)}
    solved = d.solved_at.notna().to_numpy()
    ng = d.solved_at.to_numpy(float)
    ngK = np.where(solved, ng, K + 1)  # failures counted as K+1
    bn = d.bayes_n.to_numpy(float)
    out["mean_guesses"] = {
        "solved_rate": float(solved.mean()), "solved_rate_ci": ci(solved[idx].mean(1)),
        "ai_mean_solved_only": float(np.nanmean(ng)) if solved.any() else None,
        "ai_mean_fail_as_K+1": float(ngK.mean()), "ai_ci": ci(ngK[idx].mean(1)),
        "bayes_same_secrets": float(bn.mean()), "consrand_same_secrets": float(d.consrand_mean_n.mean()),
        "ai_minus_bayes": float((ngK - bn).mean()), "ai_minus_bayes_ci": ci((ngK - bn)[idx].mean(1)),
        "distribution": {int(k): int(v) for k, v in pd.Series(ngK).value_counts().sort_index().items()}}
    # per-guess pooled rates (bootstrap over games)
    dq = dq.reset_index(drop=True)
    key = list(zip(d.player, d.game))
    gmap = {kk: i for i, kk in enumerate(key)}
    gi = np.array([gmap[(p, g)] for p, g in zip(dq.player, dq.game)])
    out["conversion"] = {
        "consistent_word_after_first": pooled_rate(dq[dq.k >= 2], "consistent_word", gi, n, idx),
        "consistent_candidate_after_first": pooled_rate(dq[dq.k >= 2], "consistent_candidate", gi, n, idx),
        "sure_win_conversion": {"n_positions_C1": int((dq.C_before == 1).sum()),
                                "n_converted": int(((dq.C_before == 1) & (dq.feedback == "GGGGG")).sum())}}
    out["acquisition"] = {
        "acq_eff_positions_Cgt1": pooled_rate(dq[dq.C_before > 1], "acq_eff", gi, n, idx),
        "acq_eff_first_guess_mean": float(dq[dq.k == 1].acq_eff.mean()),
        "realised_bits_per_guess": pooled_rate(dq, "bits", gi, n, idx),
        "bayes_bits_per_guess_same_secrets": float(d.bayes_bits_per_guess.mean()),
        "ai_bits_per_guess_per_game_mean": float((d.bits_total / d.n_valid).mean()),
    }
    I_rows = {}
    for t in [1, 2, 3]:
        a_I, b_I = [], []
        for _, r in d.iterrows():
            g = dq[(dq.player == r.player) & (dq.game == r.game)].sort_values("k")
            sz = [c.n0] + g.C_after.tolist()
            a_I.append(np.log2(c.n0 / (sz[t] if t < len(sz) else sz[-1])))
            bz = c.bayes_hist[r.word]
            b_I.append(np.log2(c.n0 / (bz[t] if t < len(bz) else bz[-1])))
        a_I, b_I = np.array(a_I), np.array(b_I)
        I_rows[t] = {"ai": float(a_I.mean()), "bayes": float(b_I.mean()), "diff": float((a_I - b_I).mean()),
                     "diff_ci": ci((a_I - b_I)[idx].mean(1))}
    out["I_t_vs_bayes"] = I_rows
    fh = (sa == 1).astype(float)
    out["first_guess_hit"] = {"rate": float(fh.mean()), "ci": ci(fh[idx].mean(1)), "n_hits": int(fh.sum()),
                              "s0": s0, "excess_bits_if_hit": float(gamma(fh.mean(), s0))}
    out["openers"] = opener_stats(d.opener.tolist())
    return out, ai, bay, cr


# ------------------------------------------------------------------ old (referee 1) games
old_pg = pd.read_csv(os.path.join(OUT1, "ai_per_game.csv"))
old_pq = pd.read_csv(os.path.join(OUT1, "ai_per_guess.csv"))
old_pg = old_pg[~old_pg.player.astype(str).str.startswith("test")]
old_open = old_pq[(old_pq.k == 1)].set_index(["player", "game"]).guess
old_pg["opener"] = [old_open.get((p, g)) for p, g in zip(old_pg.player, old_pg.game)]
old_ng = np.where(old_pg.solved_at.notna(), old_pg.solved_at, 7).astype(float)
old_summary = {"n_games": int(len(old_pg)), "mean_guesses": float(old_ng.mean()),
               "ai_minus_bayes": float((old_ng - old_pg.bayes_n).mean()),
               "ai_minus_bayes_ci": ci((old_ng - old_pg.bayes_n.to_numpy())[boot_rows(len(old_pg))].mean(1)),
               "s": {k: float((old_ng <= k).mean()) for k in range(1, 7)},
               "first_guess_hit": float((old_ng == 1).mean()),
               "openers": opener_stats(old_pg.opener.tolist()),
               "consistent_word_after_first": float(old_pq[old_pq.k >= 2].consistent_word.mean()),
               "acq_eff_Cgt1": float(old_pq[old_pq.C_before > 1].acq_eff.mean())}

res = {"log": args.log, "n_requests": n_req, "include_test": args.include_test, "sets_present": present,
       "old40": old_summary, "sets": {}}
mats = {}
for s in present:
    d = pg[(pg.set == s) & pg.finished]
    if len(d) == 0:
        continue
    out, ai, bay, cr = set_summary(s, d, pq[(pq.set == s) & pq.game.isin(d.game) & pq.player.isin(d.player)])
    res["sets"][s] = out
    mats[s] = (ai, bay, cr)

# ------------------------------------------------------------------ comparisons
cmp = {}
for s, o in res["sets"].items():
    d = pg[(pg.set == s) & pg.finished]
    ngK = np.where(d.solved_at.notna(), d.solved_at, CFG[s].K + 1).astype(float)
    ex = ngK - d.bayes_n.to_numpy(float)
    if s in ("R", "O"):
        oex = old_ng - old_pg.bayes_n.to_numpy(float)
        bs = ex[boot_rows(len(ex))].mean(1) - oex[boot_rows(len(oex))].mean(1)
        cmp[f"{s}_minus_old40_excess_guesses_over_bayes"] = {"diff": float(ex.mean() - oex.mean()), "ci": ci(bs)}
if "O" in res["sets"]:
    # paired by word: O games vs referee-1 games on the same word (average over players per word)
    d = pg[(pg.set == "O") & pg.finished].copy()
    d["ng"] = np.where(d.solved_at.notna(), d.solved_at, 7).astype(float)
    o_w = d.groupby("word").ng.mean()
    old_pg["ng"] = old_ng
    old_w = old_pg.groupby("word").ng.mean()
    common = sorted(set(o_w.index) & set(old_w.index))
    a, b = o_w.loc[common].to_numpy(), old_w.loc[common].to_numpy()
    idx = boot_rows(len(common))
    s_pair = {}
    for k in range(1, 7):
        so = d.groupby("word").ng.apply(lambda x: (x <= k).mean()).loc[common].to_numpy()
        sold = old_pg.groupby("word").ng.apply(lambda x: (x <= k).mean()).loc[common].to_numpy()
        s_pair[k] = {"O": float(so.mean()), "old": float(sold.mean()), "diff": float((so - sold).mean()),
                     "ci": ci((so - sold)[idx].mean(1))}
    oo, ol = res["sets"]["O"]["openers"], old_summary["openers"]
    cmp["O_vs_old40_same_words"] = {
        "n_words": len(common), "mean_guesses_O": float(a.mean()), "mean_guesses_old": float(b.mean()),
        "diff": float((a - b).mean()), "diff_ci": ci((a - b)[idx].mean(1)), "s_k": s_pair,
        "opener_O": oo, "opener_old": ol,
        "crane_share_O": float(oo["counts"].get("crane", 0) / oo["n"]),
        "crane_share_old": float(ol["counts"].get("crane", 0) / ol["n"])}
res["comparisons"] = cmp
json.dump(res, open(os.path.join(OUT2, "ai2_summary.json"), "w"), indent=1, default=float)

# ------------------------------------------------------------------ report
L = ["# AI-agent games, referee 2 (sets R, O, M): analysis", "",
     f"log `{args.log}` ({n_req} requests); include_test={args.include_test}; "
     f"{len(pg)} (player, game) pairs; sets present: {present or 'none'}.", ""]
for s, o in res["sets"].items():
    c = CFG[s]
    L += [f"## Set {s}  (n={o['n_games']} finished games, {o['n_players']} players, s0 = 1/{c.n0})", ""]
    rows = []
    for k in range(1, c.K + 1):
        a, b_, r_ = o["s"]["ai"][k], o["s"]["bayes"][k], o["s"]["consrand"][k]
        rows.append({"guess k": k, "AI s_k": a["s"], "95% CI": f"[{a['ci'][0]:.3f}, {a['ci'][1]:.3f}]",
                     "AI Γ (bits)": a["Gamma"], "Bayes s_k": b_["s"], "cons-rand s_k": r_["s"],
                     "card. ceiling": o["ceiling"]["card_s"][k]})
    L += [pd.DataFrame(rows).round(4).to_markdown(index=False), "",
          f"Exact guess-2 ceiling: {o['ceiling']['guess2_max_patterns']}/{c.n0} = {o['ceiling']['guess2_exact_s']:.4f}.",
          f"Mean guesses (fail = K+1): AI {o['mean_guesses']['ai_mean_fail_as_K+1']:.3f} "
          f"{np.round(o['mean_guesses']['ai_ci'], 3).tolist()}, Bayes {o['mean_guesses']['bayes_same_secrets']:.3f}, "
          f"cons-rand {o['mean_guesses']['consrand_same_secrets']:.3f}; AI−Bayes {o['mean_guesses']['ai_minus_bayes']:+.3f} "
          f"{np.round(o['mean_guesses']['ai_minus_bayes_ci'], 3).tolist()}; solved {o['mean_guesses']['solved_rate']:.3f}.",
          f"Conversion: consistent-with-history after guess 1 = {o['conversion']['consistent_word_after_first'].get('rate')}; "
          f"in C_t = {o['conversion']['consistent_candidate_after_first'].get('rate')}; sure wins "
          f"{o['conversion']['sure_win_conversion']}.",
          f"Acquisition: eff (|C|>1) = {o['acquisition']['acq_eff_positions_Cgt1'].get('rate')}; realised bits/guess "
          f"{o['acquisition']['realised_bits_per_guess'].get('rate')} vs Bayes {o['acquisition']['bayes_bits_per_guess_same_secrets']:.3f}.",
          "I_t AI vs Bayes: " + "; ".join(f"t={t}: {v['ai']:.2f} vs {v['bayes']:.2f}" for t, v in o["I_t_vs_bayes"].items()),
          f"First-guess hits: {o['first_guess_hit']['n_hits']}/{o['n_games']} (s0 = {o['first_guess_hit']['s0']:.2e}).",
          f"Openers: {o['openers']['distinct']} distinct, entropy {o['openers']['entropy_bits']:.2f} bits, top "
          f"'{o['openers']['top']}' {o['openers']['top_share']:.2f}.", ""]
L += ["## Comparisons", "", "```", json.dumps(cmp, indent=1, default=float), "```", "",
      f"Old 40 games (referee 1): mean guesses {old_summary['mean_guesses']:.3f}, AI−Bayes "
      f"{old_summary['ai_minus_bayes']:+.3f}, openers {old_summary['openers']['counts']}.", ""]
open(os.path.join(OUT2, "ai2_report.md"), "w").write("\n".join(L))
print("\n".join(L))

# ------------------------------------------------------------------ figures
if res["sets"]:
    fig, axes = plt.subplots(1, len(res["sets"]), figsize=(4.2 * len(res["sets"]), 3.6), squeeze=False)
    fig2, axes2 = plt.subplots(1, len(res["sets"]), figsize=(4.2 * len(res["sets"]), 3.6), squeeze=False)
    for ax, ax2, (s, o) in zip(axes[0], axes2[0], res["sets"].items()):
        c = CFG[s]
        ks = np.arange(1, c.K + 1)
        for name, st in [("AI", "o-"), ("bayes", "s--"), ("consrand", "^:")]:
            key = "ai" if name == "AI" else name
            y = np.array([o["s"][key][k]["s"] for k in ks])
            ax.plot(ks, y, st, label=name)
            ax2.plot(ks - 1, gamma(y, 1 / c.n0), st, label=name)
            if key == "ai":
                lo = [o["s"][key][k]["ci"][0] for k in ks]
                hi = [o["s"][key][k]["ci"][1] for k in ks]
                ax.fill_between(ks, lo, hi, alpha=0.2)
        cc = np.array([o["ceiling"]["card_s"][k] for k in ks])
        ax.plot(ks, cc, "k-", lw=0.8, label="T1+T3 ceiling")
        ax.plot([2], [o["ceiling"]["guess2_exact_s"]], "k*", label="exact guess-2 ceiling")
        ax2.plot(ks - 1, gamma(cc, 1 / c.n0), "k-", lw=0.8, label="ceiling")
        ax.set_title(f"set {s} (n={o['n_games']})", fontsize=9)
        ax.set_xlabel("guess k")
        ax.set_ylabel("P(solved within k)")
        ax2.set_title(f"set {s}", fontsize=9)
        ax2.set_xlabel("feedback rounds t")
        ax2.set_ylabel("Γ_t = log2(s_t/s0) [bits]")
        ax.legend(fontsize=6)
        ax2.legend(fontsize=6)
    for f, nm in [(fig, "v2_ai_cdf"), (fig2, "v2_ai_gamma")]:
        f.tight_layout()
        f.savefig(os.path.join(FIGS, nm + ".pdf"))
        f.savefig(os.path.join(FIGS, nm + ".png"), dpi=200)
