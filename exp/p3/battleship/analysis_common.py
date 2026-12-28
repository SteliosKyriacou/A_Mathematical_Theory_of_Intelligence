"""Shared per-move / per-game metrics for Battleship trajectories (humans and AI players).

Per shot t (decision point) with public experience h_t (length multiset, water, coloured hits, sunk flags
[+ formal question answers for AI players, 'full' posterior]):
  p_t(x)   = pi_L(tile x is a ship | h_t)              (conversion target; goal G1 = hit with this shot)
  EIG_t(x) = H(outcome of shooting x | h_t) bits         (acquisition: expected information from the shot,
                                                          outcome in {water, colour (not) sunk}, |O|<=9)
Per game:
  s       = hits / shots                    (G1 success = mean hit indicator over the game's shots)
  s0      = max_x pi_L(x)                   (blind value, exact enumeration)
  Gamma   = log2(s/s0)
  s_pred  = mean_t p_t(chosen)              (Bayes prediction of s from board-visible experience)
  s_conv  = mean_t max_x p_t(x)             (best myopic conversion of the player's own experience)
  identity: Gamma = log2(s/s_pred) [extra info, e.g. questions] + log2(s_pred/s_conv) [conversion loss <=0]
                    + Gamma_conv* [= log2(s_conv/s0), control the player's own experience made available]
"""
from __future__ import annotations
import json
import math
from pathlib import Path
import numpy as np
import bs_core as B
import bs_exact as E

HERE = Path(__file__).resolve().parent
S0_PATH = HERE / "out" / "s0_by_L.json"
_S0 = None


def s0_table():
    global _S0
    if _S0 is None:
        if not S0_PATH.exists():
            build_s0_table()
        _S0 = {tuple(json.loads(k)): v for k, v in json.load(open(S0_PATH)).items()}
    return _S0


def build_s0_table():
    out = {}
    for L in B.all_length_multisets():
        m, Z, n = B.exact_prior_marginals(L)
        out[json.dumps(list(L))] = {"s0": float(m.max()), "argmax": B.tile_name(int(m.argmax())), "pi_L": Z,
                                    "n_configs": n, "marg": [round(float(v), 6) for v in m]}
    S0_PATH.parent.mkdir(exist_ok=True)
    json.dump(out, open(S0_PATH, "w"))


def s0_of(L):
    return s0_table()[tuple(sorted(L))]["s0"]


def _question_prob(obs, q, rng, n_is):
    """P(truth of q == yes | obs) under the posterior that already conditions on obs.questions (exact mass ratio
    when the exact path is cheap, else IS weights incl. noisy-answer likelihoods; exact if IS degenerates)."""
    soft = [x for x in obs.questions if E._qeps(x) > 0]
    o2 = obs.copy(); o2.questions = list(obs.questions) + [(q[0], q[1], q[2], True)]
    if E.work_bound(obs) <= (E.EXACT_CELLS_SOFT if soft else E.EXACT_CELLS):
        return math.exp(E.logZ(o2) - E.logZ(obs))
    hard = obs.copy(); hard.questions = [x for x in obs.questions if E._qeps(x) == 0]
    try:
        post = B.posterior(hard, rng, n_is=n_is, exact_cap=0)
        lw = np.log(post["w"])
        for x in soft:
            t = B.question_truth(post["cfg"], x[:3]) == bool(x[3])
            lw = lw + np.where(t, math.log(1 - E._qeps(x)), math.log(E._qeps(x)))
        w = np.exp(lw - lw.max()); w /= w.sum()
        if 1.0 / np.sum(w ** 2) >= E.MIN_ESS:
            return float(w @ B.question_truth(post["cfg"], q[:3]))
    except ValueError:
        pass
    return math.exp(E.logZ(o2) - E.logZ(obs))


def h2(p):
    p = min(max(p, 0.0), 1.0)
    return 0.0 if p in (0.0, 1.0) else float(-p * math.log2(p) - (1 - p) * math.log2(1 - p))


def analyze_game(cfg, lengths, steps, seed=0, n_is=200000, full=False, qrows=None):
    """steps: list of ('shot', tile_index), ('q', (kind, color|None, arg, answer[, eps])) or ('nlq', None) in play
    order. Returns list of per-shot dicts. If full=True, also computes the posterior including formal question
    answers (AI players); the 'board' posterior uses only board-visible experience (comparable to humans).
    If qrows is a list, one dict per formal question is appended: P(yes) under the full posterior just before
    the question, realised information -log2 P(answer) and expected information H2(P(yes)) in bits.
    Posterior: bs_exact.posterior_tables (exact factored enumeration; IS only for broad early states)."""
    rng = np.random.default_rng(seed)
    obs = B.Obs(lengths)
    rows = []
    nq = 0
    q_since = 0
    for kind, val in steps:
        if kind == "nlq":          # natural-language question (humans): counted, not used in the posterior
            nq += 1
            q_since += 1
            continue
        if kind == "q":
            if qrows is not None:
                py = _question_prob(obs, val, rng, n_is)
                eps = E._qeps(val)
                pa = py if val[3] else 1 - py
                pa_obs = pa * (1 - eps) + (1 - pa) * eps        # prob. of the observed answer
                qrows.append({"q_index": nq + 1, "shots_before": len(rows), "kind": val[0],
                              "ship": "any" if val[1] is None else B.COLOR_NAMES[val[1]],
                              "n_tiles": bin(val[2]).count("1") if val[0] == "tiles" else None,
                              "answer": int(bool(val[3])), "p_yes": py,
                              "bits_realized": float(-math.log2(max(pa_obs, 1e-300))),
                              "bits_expected": h2(py * (1 - eps) + (1 - py) * eps) - h2(eps),
                              "redundant": int(py < 1e-12 or py > 1 - 1e-12)})
            obs.questions.append(val)
            nq += 1
            q_since += 1
            continue
        x = val
        obs_b = obs.copy(); obs_b.questions = []
        tt = E.posterior_tables(obs_b, rng, n_is=n_is)
        o = B.shot_outcome(cfg, obs.hits, x)
        hit = tt["hit"]
        r = {"t": len(rows) + 1, "tile": B.tile_name(x), "outcome": o, "is_hit": int(o > 0),
             "p_chosen": float(hit[x]), "p_max": float(np.nanmax(hit)),
             "rank_p": int(np.sum(hit[~np.isnan(hit)] > hit[x] + 1e-9)) + 1,
             "eig_chosen": float(tt["eig"][x]), "eig_max": float(np.nanmax(tt["eig"])),
             "surprisal": float(-math.log2(max(tt["P"][x, o], 1e-12))),
             "n_hidden": int(np.sum(~tt["revealed"])), "nq_before": nq, "q_since_last_shot": q_since,
             "exact": bool(tt["exact"]), "method": tt["method"], "ess": round(tt["ess"], 1),
             "n_consistent": tt["n"],
             "hunting": int(all((obs.hits[c] == 0) or obs.sunk[c] for c in range(4)))}
        if full and obs.questions:
            tf = E.posterior_tables(obs, rng, n_is=n_is)
            r.update({"p_chosen_full": float(tf["hit"][x]), "p_max_full": float(np.nanmax(tf["hit"])),
                      "eig_chosen_full": float(tf["eig"][x]), "eig_max_full": float(np.nanmax(tf["eig"])),
                      "surprisal_full": float(-math.log2(max(tf["P"][x, o], 1e-12))),
                      "rank_p_full": int(np.sum(tf["hit"][~np.isnan(tf["hit"])] > tf["hit"][x] + 1e-9)) + 1,
                      "method_full": tf["method"], "n_consistent_full": tf["n"]})
        elif full:
            r.update({"p_chosen_full": r["p_chosen"], "p_max_full": r["p_max"],
                      "eig_chosen_full": r["eig_chosen"], "eig_max_full": r["eig_max"],
                      "surprisal_full": r["surprisal"], "rank_p_full": r["rank_p"],
                      "method_full": r["method"], "n_consistent_full": r["n_consistent"]})
        rows.append(r)
        obs.add_shot(x, o)
        q_since = 0
    return rows


def game_summary(rows, lengths, max_shots=40):
    s0 = s0_of(lengths)
    m = sum(lengths)
    n = len(rows)
    hits = sum(r["is_hit"] for r in rows)
    sunk_all = hits == m
    s = hits / n if n else float("nan")
    s_pred = float(np.mean([r["p_chosen"] for r in rows])) if n else float("nan")
    s_conv = float(np.mean([r["p_max"] for r in rows])) if n else float("nan")
    g = {"n_shots": n, "hits": hits, "won": int(sunk_all), "shots_to_win": n if sunk_all else None,
         "precision": s, "recall": hits / m, "f1": (2 * s * (hits / m) / (s + hits / m)) if hits else 0.0,
         "s0": s0, "s": s, "s_pred": s_pred, "s_conv": s_conv,
         "Gamma": math.log2(s / s0) if s > 0 else float("-inf"),
         "Gamma_pred": math.log2(s_pred / s0), "Gamma_conv_star": math.log2(s_conv / s0),
         "extra_info_term": math.log2(s / s_pred) if s > 0 else float("-inf"),
         "conversion_loss": math.log2(s_pred / s_conv),
         "eig_chosen_mean": float(np.mean([r["eig_chosen"] for r in rows])),
         "eig_max_mean": float(np.mean([r["eig_max"] for r in rows])),
         "realized_bits": float(np.sum([r["surprisal"] for r in rows])),
         "frac_argmax_p": float(np.mean([r["rank_p"] == 1 for r in rows])),
         "Gamma_cap_per_shot": math.log2(1 / s0)}
    g["eff_conv"] = g["Gamma"] / g["Gamma_conv_star"] if g["Gamma_conv_star"] > 0 else float("nan")
    g["acq_eff"] = g["eig_chosen_mean"] / g["eig_max_mean"]
    return g


def cluster_bootstrap(values, clusters, B_=10000, seed=2027, stat=np.mean):
    values = np.asarray(values, dtype=float)
    clusters = np.asarray(clusters)
    ok = np.isfinite(values)
    values, clusters = values[ok], clusters[ok]
    if len(values) == 0:
        return {"est": float("nan"), "lo": float("nan"), "hi": float("nan"), "n": 0, "clusters": 0}
    uc = np.unique(clusters)
    idx = {c: np.nonzero(clusters == c)[0] for c in uc}
    rng = np.random.default_rng(seed)
    est = float(stat(values))
    bs = np.empty(B_)
    for b in range(B_):
        pick = rng.choice(uc, len(uc), replace=True)
        bs[b] = stat(values[np.concatenate([idx[c] for c in pick])])
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return {"est": est, "lo": float(lo), "hi": float(hi), "n": int(len(values)), "clusters": int(len(uc))}


def ratio_bootstrap(num, den, clusters, B_=10000, seed=2027):
    """ratio of means sum(num)/sum(den) with cluster bootstrap."""
    num = np.asarray(num, float); den = np.asarray(den, float); clusters = np.asarray(clusters)
    uc = np.unique(clusters)
    idx = {c: np.nonzero(clusters == c)[0] for c in uc}
    rng = np.random.default_rng(seed)
    est = num.mean() / den.mean()
    bs = []
    for _ in range(B_):
        ii = np.concatenate([idx[c] for c in rng.choice(uc, len(uc), replace=True)])
        bs.append(num[ii].mean() / den[ii].mean())
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return {"est": float(est), "lo": float(lo), "hi": float(hi)}


def pooled_decomp(moves, s0_by_game, game_col="round_id"):
    """Shot-pooled (ratio-of-sums) G1 decomposition. moves: DataFrame with is_hit, p_chosen, p_max, eig_chosen,
    eig_max and game_col; s0_by_game: dict game->s0. Pooling over shots avoids the stopping-time bias of per-game
    ratios (games end right after the final hit, so per-game hits/shots over-weights lucky games), because
    E[sum_t (hit_t - p_t)] = 0 by optional stopping when the posterior is correct."""
    N = len(moves)
    s = moves.is_hit.sum() / N
    s0 = np.mean([s0_by_game[g] for g in moves[game_col]])
    sp = moves.p_chosen.mean()
    sc = moves.p_max.mean()
    d = {"s": s, "s0": s0, "s_pred": sp, "s_conv": sc, "Gamma": math.log2(s / s0), "Gamma_pred": math.log2(sp / s0),
         "Gamma_conv_star": math.log2(sc / s0), "extra_info_term": math.log2(s / sp), "conversion_loss": math.log2(sp / sc),
         "acq_ratio": moves.eig_chosen.mean() / moves.eig_max.mean(), "excess_hit": s - sp}
    d["eps_conv"] = d["Gamma"] / d["Gamma_conv_star"]
    d["eps_conv_pred"] = d["Gamma_pred"] / d["Gamma_conv_star"]
    return d


def pooled_bootstrap(moves, s0_by_game, cluster_col, game_col="round_id", B_=10000, seed=2027):
    """Cluster bootstrap of pooled_decomp using additive per-cluster sums (fast)."""
    est = pooled_decomp(moves, s0_by_game, game_col)
    m = moves.assign(_s0=[s0_by_game[g] for g in moves[game_col]], _n=1)
    agg = m.groupby(cluster_col)[["_n", "is_hit", "p_chosen", "p_max", "eig_chosen", "eig_max", "_s0"]].sum().values
    rng = np.random.default_rng(seed)
    C = agg.shape[0]
    W = rng.multinomial(C, np.ones(C) / C, size=B_)          # B x C cluster counts
    T = W @ agg                                              # B x 7 sums
    n, h, pc, pm, ec, em, s0 = T.T
    s, sp, sc, s0m = h / n, pc / n, pm / n, s0 / n
    bs = {"s": s, "s0": s0m, "s_pred": sp, "s_conv": sc, "Gamma": np.log2(s / s0m), "Gamma_pred": np.log2(sp / s0m),
          "Gamma_conv_star": np.log2(sc / s0m), "extra_info_term": np.log2(s / sp), "conversion_loss": np.log2(sp / sc),
          "acq_ratio": ec / em, "excess_hit": s - sp}
    bs["eps_conv"] = bs["Gamma"] / bs["Gamma_conv_star"]
    bs["eps_conv_pred"] = bs["Gamma_pred"] / bs["Gamma_conv_star"]
    return {k: {"est": float(est[k]), "lo": float(np.percentile(bs[k], 2.5)), "hi": float(np.percentile(bs[k], 97.5))} for k in est}
