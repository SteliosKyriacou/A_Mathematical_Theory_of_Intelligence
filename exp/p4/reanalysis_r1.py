#!/usr/bin/env python3
"""P4 round-1 empirical re-analysis (review reports reviews/p4/round1/R2_empirical.md, R3_editor.md).

NO new subject runs: everything is recomputed from the deposited referee logs, session records and the revealed
answer keys of the fresh sets p4e (logic) and p4a (airfoil_sim).

  .venv/bin/python exp/p4/reanalysis_r1.py [--parts sessions,bs,logic,airfoil,robust,stats] [--procs 8]

Output: exp/p4/out/reanalysis_r1.json (parts are merged into the existing file, so parts can be re-run singly),
        exp/p4/out/bs_shots.csv.gz (per-shot exact-posterior quantities of the Battleship sweep).
Decision rule (sec_diagnostic, round-1 redesign): margin EPS = 0.25 bits; s_eps = s_ref * 2^-EPS;
  C1a (non-inferiority, H0: s <= s_eps; rejection => information-limited; needs an UPPER bound on Gamma*_k),
  C1b (H0: s >= s_eps; rejection => computation-limited; valid against any LOWER bound on Gamma*_k, i.e. a
  reference agent or a better agent with the same channel), neither => unresolved;
  C2 (H0: s(T') <= 2^EPS s(T); rejection => effort-responsive); C3 conversion (exact posterior gap).
"""
import argparse
import collections
import datetime
import json
import math
import os
import random
import re
import sys

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "out")
RJ = os.path.join(OUT, "reanalysis_r1.json")
EFF = ["low", "medium", "high", "xhigh", "max"]
ECODE = {str(i + 1): e for i, e in enumerate(EFF)}
EPS = 0.25
B = 10000
LOGIC_DIR = os.path.join(REPO, "exp/eng/logic")
AS_DIR = os.path.join(REPO, "exp/eng/airfoil_sim")
LOGIC_PRIV = os.path.join(LOGIC_DIR, "secrets/private/p4e")
AF_PRIV = os.path.join(AS_DIR, "secrets/private/p4a")
if not os.path.exists(os.path.join(LOGIC_PRIV, "tasks.json")):      # revealed copies (exp/p4/revealed/)
    LOGIC_PRIV = os.path.join(HERE, "revealed/logic_p4e")
if not os.path.exists(os.path.join(AF_PRIV, "tasks.json")):
    AF_PRIV = os.path.join(HERE, "revealed/airfoil_p4a")


# ------------------------------------------------------------------ helpers
def cp(k, n, a=0.05):
    lo = stats.beta.ppf(a / 2, k, n - k + 1) if k > 0 else 0.0
    hi = stats.beta.ppf(1 - a / 2, k + 1, n - k) if k < n else 1.0
    return float(lo), float(hi)


def cp_lo1(k, n, a=0.05):
    return float(stats.beta.ppf(a, k, n - k + 1)) if k > 0 else 0.0


def cp_hi1(k, n, a=0.05):
    return float(stats.beta.ppf(1 - a, k + 1, n - k)) if k < n else 1.0


def wilson(k, n, z):
    if n == 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def newcombe_paired(x1, x2, conf=0.95):
    """CI for p1 - p2 from paired binary outcomes (Newcombe 1998, method 10)."""
    x1, x2 = np.asarray(x1, int), np.asarray(x2, int)
    n = len(x1)
    a = int(np.sum((x1 == 1) & (x2 == 1)))
    b = int(np.sum((x1 == 1) & (x2 == 0)))
    c = int(np.sum((x1 == 0) & (x2 == 1)))
    d = n - a - b - c
    z = stats.norm.ppf(1 - (1 - conf) / 2)
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n, z)
    l2, u2 = wilson(a + c, n, z)
    den = (a + b) * (c + d) * (a + c) * (b + d)
    phi = (a * d - b * c) / math.sqrt(den) if den > 0 else 0.0
    th = p1 - p2
    dl = math.sqrt(max((p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2, 0))
    du = math.sqrt(max((u1 - p1) ** 2 - 2 * phi * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2, 0))
    return {"diff": th, "lo": th - dl, "hi": th + du, "discordant": [b, c], "n": n, "conf": conf}


def mcnemar(x1, x2, alternative="two-sided"):
    """Exact McNemar on paired binary outcomes; 'greater' tests x1 better than x2."""
    x1, x2 = np.asarray(x1, int), np.asarray(x2, int)
    b = int(np.sum((x1 == 1) & (x2 == 0)))
    c = int(np.sum((x1 == 0) & (x2 == 1)))
    if b + c == 0:
        return {"b": b, "c": c, "p": 1.0, "alternative": alternative}
    return {"b": b, "c": c, "p": float(stats.binomtest(b, b + c, 0.5, alternative=alternative).pvalue),
            "alternative": alternative}


def holm(pvals):
    """pvals: dict name -> p.  Returns dict name -> Holm-adjusted p."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    adj, run = {}, 0.0
    for i, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        adj[k] = run
    return adj


def l2(x):
    return math.log2(x) if x and x > 0 else None


def jload(p, default=None):
    return json.load(open(p)) if os.path.exists(p) else default


def rnd(x, d=5):
    if isinstance(x, dict):
        return {str(k): rnd(v, d) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rnd(v, d) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), d)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def c1(k, n, s_ref, eps=EPS, upper_bound_available=False):
    """C1a/C1b exact binomial tests against s_eps = s_ref 2^-eps; three-way verdict."""
    se = min(1.0, s_ref * 2 ** -eps)
    p_a = float(stats.binomtest(k, n, se, alternative="greater").pvalue) if se < 1 else 1.0
    p_b = float(stats.binomtest(k, n, se, alternative="less").pvalue)
    if p_b < 0.05:
        v = "computation-limited"
    elif upper_bound_available and p_a < 0.05:
        v = "information-limited"
    else:
        v = "unresolved"
    # smallest margin at which C1b would reject (= log2(s_ref / one-sided 95% upper bound of s))
    hi = cp_hi1(k, n)
    eps_b = l2(s_ref / hi) if hi < s_ref else None
    lo = cp_lo1(k, n)
    eps_a = (l2(s_ref / lo) if lo > 0 else None) if upper_bound_available else None
    return {"k": k, "n": n, "s": k / n, "s_ref": s_ref, "eps": eps, "s_eps": se, "p_C1a": p_a if upper_bound_available
            else None, "p_C1b": p_b, "verdict": v, "eps_min_for_C1b": eps_b, "eps_min_for_C1a": eps_a,
            "upper_bound_available": upper_bound_available}


def c2_binary(x_hi, x_lo, eps=EPS):
    """C2 for paired binary outcomes: H0 s_hi <= 2^eps s_lo, by a paired bootstrap of log2(s_hi/s_lo)."""
    x_hi, x_lo = np.asarray(x_hi, float), np.asarray(x_lo, float)
    rng = np.random.default_rng(3)
    idx = rng.integers(len(x_hi), size=(B, len(x_hi)))
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.log2(x_hi[idx].mean(1) / x_lo[idx].mean(1))
    r = r[np.isfinite(r)]
    est = l2(x_hi.mean() / x_lo.mean()) if x_lo.mean() > 0 and x_hi.mean() > 0 else None
    return {"dGamma_bits": est, "ci90": [float(np.percentile(r, 5)), float(np.percentile(r, 95))],
            "ci95": [float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))],
            "p_C2": float(np.mean(r <= eps)), "p_gain_gt0": float(np.mean(r <= 0)), "eps": eps}


# ------------------------------------------------------------------ sessions, time order, refusals
def part_sessions():
    R = [json.loads(l) for l in open(os.path.join(HERE, "sessions.jsonl"))]
    rows = []
    for r in R:
        h = r.get("hermes") or {}
        t0 = h.get("started_at")
        rows.append({"player": r["player"], "family": r["family"], "effort": r["effort"], "cond": r["cond"],
                     "N": r.get("N"), "attempt": r["attempt"], "games": r["games"],
                     "start_utc": datetime.datetime.fromtimestamp(t0, datetime.timezone.utc).isoformat() if t0 else None,
                     "start_pst": datetime.datetime.fromtimestamp(t0, datetime.timezone(datetime.timedelta(hours=-8)))
                     .strftime("%H:%M") if t0 else None,
                     "wall_s": r["wall_s"], "output_tokens": h.get("output_tokens"),
                     "cost_usd": h.get("estimated_cost_usd"), "api_calls": h.get("api_call_count"),
                     "session_id": r.get("session_id"), "test": r["player"].startswith("test")})
    order = {}
    for fam in ("bs", "logic", "airfoil"):
        for e in EFF:
            rs = [x for x in rows if x["family"] == fam and x["effort"] == e and not x["test"] and x["start_utc"]
                  and (fam != "airfoil" or x["cond"] == "A" and x["N"] == 0)]
            if rs:
                order.setdefault(fam, {})[e] = {"first_start_pst": min(x["start_pst"] for x in rs),
                                                "last_start_pst": max(x["start_pst"] for x in rs),
                                                "first_start_utc": min(x["start_utc"] for x in rs),
                                                "sessions": len(rs)}
    pilots = [x for x in rows if x["test"]]
    # max-effort airfoil attempts: harness records (state.db usage) + transcript reconciliation (see RESULTS.md)
    z5 = [x for x in rows if x["player"].startswith("z5")]
    refusal = {"attempts": len(z5), "recorded_output_tokens": [x["output_tokens"] for x in z5],
               "recorded_cost_usd": [x["cost_usd"] for x in z5], "wall_s": [x["wall_s"] for x in z5],
               "api_calls_with_usage": [x["api_calls"] for x in z5],
               "harness_max_tokens": 128000, "price_output_usd_per_mtok": 20.0,
               "sequence": "3 short calls with usage; one ~18-min call with NO usage record that the harness treated as "
                           "truncated at the output-length limit (it inserted its 'truncated by the output length "
                           "limit' continuation prompt); the continuation call returned stop_reason=refusal with no "
                           "text after 1-3 s (agent.log: finish_reason=content_filter, native_stop_reason=refusal)"}
    refusal["unrecorded_output_tokens_upper"] = refusal["attempts"] * refusal["harness_max_tokens"]
    refusal["unrecorded_cost_upper_usd"] = refusal["unrecorded_output_tokens_upper"] * 20.0 / 1e6
    return {"sessions": rows, "time_order": order, "pilots": pilots, "max_effort_airfoil": refusal}


# ------------------------------------------------------------------ Battleship
def part_bs(procs):
    import pandas as pd
    sys.path.insert(0, os.path.join(REPO, "exp/p3/battleship"))
    import analyze_ai as AA
    atts = [a for a in AA.load_attempts() if re.match(r"^x[1-5]tA[1-4]$", a["player"]) and a["set"] == "T"]
    atts = [a for a in atts if a["complete"]]
    for a in atts:
        a["condition"] = ECODE[a["player"][1]]
    M, Q, G = AA.analyse(atts, procs, cache=True)
    M = M.assign(_s0=M.game.map(dict(zip(G.game, G.s0))))
    M["shot_idx"] = M.groupby(["player", "game"]).cumcount()
    keep = ["player", "game", "condition", "source", "shot_idx", "is_hit", "p_chosen_full", "p_max_full", "_s0",
            "p_chosen", "p_max", "eig_chosen_full", "eig_max_full"]
    M[keep].to_csv(os.path.join(OUT, "bs_shots.csv.gz"), index=False, compression="gzip")
    if len(Q):
        Q[["player", "game", "condition", "bits_realized", "bits_expected"]].to_csv(
            os.path.join(OUT, "bs_questions.csv.gz"), index=False, compression="gzip")
    rng = np.random.default_rng(11)
    res = {"per_effort": {}}
    games = sorted(M.game.unique())
    # exact conversion gap per shot (deterministic given the transcript) and share of shots at the posterior argmax
    for e in EFF:
        m = M[M.condition == e].assign(gap=lambda d: d.p_max_full - d.p_chosen_full,
                                       at_max=lambda d: (d.p_chosen_full >= d.p_max_full - 1e-9).astype(float),
                                       excess=lambda d: d.is_hit - d.p_chosen_full)
        g = m.groupby("game")[["gap", "at_max", "excess"]].agg(["sum", "count"])
        gs = {k: (g[(k, "sum")].values, g[(k, "count")].values) for k in ("gap", "at_max", "excess")}
        W = rng.multinomial(len(g), np.ones(len(g)) / len(g), size=B)
        out = {}
        for k, (s, c) in gs.items():
            bs = (W @ s) / (W @ c)
            out[k] = {"est": float(s.sum() / c.sum()), "lo": float(np.percentile(bs, 2.5)),
                      "hi": float(np.percentile(bs, 97.5))}
        # conversion loss in bits from the exact posterior: log2(mean p_max / mean p_chosen)
        out["conv_loss_bits_exact"] = float(np.log2(m.p_max_full.mean() / m.p_chosen_full.mean()))
        out["shots"] = int(len(m))
        # C3 on the exact gap: one-sided t-test over games of per-game mean gap (gap >= 0 by construction, so the
        # test only says whether the mean is distinguishable from 0; the estimate itself is what matters)
        gm = m.groupby("game").gap.mean()
        out["C3_exact_t_p"] = float(stats.ttest_1samp(gm.values, 0.0, alternative="greater").pvalue)
        res["per_effort"][e] = out
    # contamination: excess hits over the exact posterior's prediction of the chosen shot, pooled over levels
    m = M.assign(excess=M.is_hit - M.p_chosen_full)
    gsum = m.groupby("game").excess.agg(["sum", "count"])
    W = rng.multinomial(len(gsum), np.ones(len(gsum)) / len(gsum), size=B)
    bs = (W @ gsum["sum"].values) / (W @ gsum["count"].values)
    est = float(gsum["sum"].sum() / gsum["count"].sum())
    se = float(np.std(bs))
    first3 = m[m.shot_idx < 3]
    res["contamination_excess_hits"] = {"est": est, "lo": float(np.percentile(bs, 2.5)),
                                        "hi": float(np.percentile(bs, 97.5)), "z": est / se,
                                        "p_two_sided": float(2 * stats.norm.sf(abs(est / se))),
                                        "first3_shots_est": float(first3.excess.mean()), "shots": int(len(m)),
                                        "boards": int(len(gsum))}
    # question informativeness: realised minus expected bits per question (memorisation exploited through question
    # choice would make answers more surprising than the posterior predicts)
    if len(Q):
        q = Q.assign(ex=Q.bits_realized - Q.bits_expected)
        qs = q.groupby("game").ex.agg(["sum", "count"])
        W = rng.multinomial(len(qs), np.ones(len(qs)) / len(qs), size=B)
        bq = (W @ qs["sum"].values) / (W @ qs["count"].values)
        eq = float(qs["sum"].sum() / qs["count"].sum())
        res["contamination_question_bits"] = {"excess_bits_per_question": eq, "lo": float(np.percentile(bq, 2.5)),
                                              "hi": float(np.percentile(bq, 97.5)), "questions": int(len(q)),
                                              "mean_expected_bits": float(q.bits_expected.mean()),
                                              "p_two_sided": float(2 * stats.norm.sf(abs(eq / np.std(bq))))}
    # session-level analysis: Gamma per session, leave-one-session-out, session-pair bootstrap of contrasts
    cols = AA.POOL_COLS
    Mm = M.assign(_n=1)
    per_game = {e: Mm[Mm.condition == e].groupby("game")[cols].sum() for e in EFF}
    sess_of_game = {}
    for p, gdf in M.groupby("player"):
        for gm_ in gdf.game.unique():
            sess_of_game.setdefault(int(p[4]), set()).add(gm_)
    sess = {j: sorted(v) for j, v in sess_of_game.items()}
    gam = lambda A: float(AA._pooled_from_sums(A)["Gamma"])  # noqa: E731
    per_session = {e: {f"x{EFF.index(e) + 1}tA{j}": gam(per_game[e].loc[sess[j]].values.sum(0)) for j in sess}
                   for e in EFF}
    loso = {e: [gam(per_game[e].loc[[g_ for jj in sess if jj != j for g_ in sess[jj]]].values.sum(0)) for j in sess]
            for e in EFF}
    S_ = {e: np.array([per_game[e].loc[sess[j]].values.sum(0) for j in sorted(sess)]) for e in EFF}
    rngs = np.random.default_rng(5)
    Ws = rngs.multinomial(len(sess), np.ones(len(sess)) / len(sess), size=B)
    sboot = {e: AA._pooled_from_sums(Ws @ S_[e])["Gamma"] for e in EFF}
    # board-paired bootstrap (as analyze_p4) for every contrast of interest, with 90% and 95% intervals
    boards = sorted(set.intersection(*[set(per_game[e].index) for e in EFF]))
    A_ = {e: per_game[e].loc[boards].values.astype(float) for e in EFF}
    Wb = np.random.default_rng(1).multinomial(len(boards), np.ones(len(boards)) / len(boards), size=B)
    bboot = {e: AA._pooled_from_sums(Wb @ A_[e])["Gamma"] for e in EFF}
    estG = {e: gam(A_[e].sum(0)) for e in EFF}
    contr = {}
    for hi_, lo_ in (("medium", "low"), ("high", "low"), ("xhigh", "low"), ("max", "low"), ("max", "medium"),
                     ("high", "medium"), ("xhigh", "medium")):
        d = bboot[hi_] - bboot[lo_]
        ds = sboot[hi_] - sboot[lo_]
        contr[f"{hi_}-{lo_}"] = {
            "dGamma": estG[hi_] - estG[lo_],
            "board_ci95": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
            "board_ci90": [float(np.percentile(d, 5)), float(np.percentile(d, 95))],
            "board_p_le0": float(np.mean(d <= 0)), "board_p_le_eps": float(np.mean(d <= EPS)),
            "board_p_ge_eps": float(np.mean(d >= EPS)), "board_p_ge_minus_eps": float(np.mean(d >= -EPS)),
            "session_ci95": [float(np.percentile(ds, 2.5)), float(np.percentile(ds, 97.5))],
            "session_ci90": [float(np.percentile(ds, 5)), float(np.percentile(ds, 95))],
            "session_p_le0": float(np.mean(ds <= 0)),
            "per_session_pair": [per_session[hi_][f"x{EFF.index(hi_) + 1}tA{j}"] -
                                 per_session[lo_][f"x{EFF.index(lo_) + 1}tA{j}"] for j in sorted(sess)]}
    ref = AA.json.load(open(os.path.join(REPO, "exp/p3/battleship/out/ai_summary.json")))["Gamma_star_ref"]["exact_q/H"][1]
    # C1b against the myopic max-information reference (a lower bound on Gamma*_k) and against the best observed
    # level (also a lower bound, Prop. diag (a)); C1a not testable (no upper bound on Gamma*_k)
    c1b = {}
    for e in EFF:
        c1b[e] = {"vs_reference": {"Gamma_ref": ref, "p_C1b": float(np.mean(bboot[e] >= ref - EPS)),
                                   "p_below_ref": float(np.mean(bboot[e] >= ref)),
                                   "eps_min": float(ref - np.percentile(bboot[e], 95))}}
    best = max(EFF, key=lambda e: estG[e])
    for e in EFF:
        if e == best:
            continue
        d = bboot[best] - bboot[e]
        c1b[e]["vs_best_level"] = {"best": best, "dGamma": estG[best] - estG[e], "p_C1b": float(np.mean(d <= EPS)),
                                   "eps_min": float(np.percentile(d, 5))}
    res.update({"Gamma": estG, "per_session_Gamma": per_session, "leave_one_session_out": loso,
                "session_boot_ci95": {e: [float(np.percentile(sboot[e], 2.5)), float(np.percentile(sboot[e], 97.5))]
                                      for e in EFF},
                "contrasts": contr, "C1b": c1b, "reference_Gamma": ref, "sessions_of_boards": sess, "eps": EPS,
                "P3_replication": {"source": "papers/p3_human_vs_agent/tab_mm.tex (Opus 5.5, condition A, set T)",
                                   "low": [1.41, 1.32, 1.52], "medium": [1.56, 1.47, 1.67]}})
    return res


# ------------------------------------------------------------------ logic
def part_logic():
    sys.path.insert(0, LOGIC_DIR)
    import agents as LA
    tasks = json.load(open(os.path.join(LOGIC_PRIV, "tasks.json")))["tasks"]
    ids = sorted(tasks)
    T = LA.table()
    in_table = {t: bool(np.any(T["u"] == np.uint64(int(tasks[t]["tt"], 16)))) for t in ids}
    seeds = [0, 1, 2, 3, 4]
    greedy = {t: [] for t in ids}
    rand = {t: [] for t in ids}
    for t in ids:
        tt = int(tasks[t]["tt"], 16)
        for s in seeds:
            r = LA.run_agent("greedy", 16, lambda x: (tt >> x) & 1, random.Random(f"r1-greedy-{t}-{s}"), do_synth=False)
            greedy[t].append({"success": int(r["design_tt"] == tt), "post_map": r["post_map"]})
            r = LA.run_agent("random", 16, lambda x: (tt >> x) & 1, random.Random(f"r1-random-{t}-{s}"), do_synth=False)
            rand[t].append({"success": int(r["design_tt"] == tt), "post_map": r["post_map"]})
    g_s = {t: float(np.mean([x["success"] for x in greedy[t]])) for t in ids}
    g_map = {t: float(np.mean([x["post_map"] for x in greedy[t]])) for t in ids}
    s_ref = float(np.mean(list(g_s.values())))
    # agent outcomes
    R = jload(os.path.join(OUT, "results.json"))["logic"]["rows"]
    agent = {e: {r["task"]: r["success"] for r in R if r["effort"] == e} for e in EFF}
    pmap = {e: {r["task"]: r["p_map"] for r in R if r["effort"] == e} for e in EFF}
    greedy_fail = [t for t in ids if g_s[t] < 0.5]
    per = {}
    for e in EFF:
        x = [agent[e][t] for t in ids]
        k = sum(x)
        fails = [t for t in ids if not agent[e][t]]
        gmaj = [int(g_s[t] >= 0.5) for t in ids]
        D = np.array([pmap[e][t] - agent[e][t] for t in ids])
        rng = np.random.default_rng(7)
        bi = rng.integers(len(ids), size=(B, len(ids)))
        sm = np.array([pmap[e][t] for t in ids])
        xs = np.array(x, float)
        with np.errstate(divide="ignore"):
            cl_boot = np.log2(sm[bi].mean(1) / xs[bi].mean(1))
        per[e] = {"k": k, "n": len(ids), "fails": fails, "fails_also_greedy": [t for t in fails if t in greedy_fail],
                  "binom_p_less_vs_s_ref_tasks": float(stats.binomtest(k, len(ids), s_ref, alternative="less").pvalue),
                  "binom_p_less_vs_prior_greedy": float(stats.binomtest(k, len(ids), 0.948, alternative="less").pvalue),
                  "mcnemar_vs_greedy_majority": mcnemar(x, gmaj),
                  "C1": c1(k, len(ids), s_ref),
                  "map_rate_own": float(sm.mean()),
                  "conv_loss_bits": l2(sm.mean() / (k / len(ids))),
                  "conv_loss_ci95": [float(np.nanpercentile(cl_boot[np.isfinite(cl_boot)], 2.5)),
                                     float(np.nanpercentile(cl_boot[np.isfinite(cl_boot)], 97.5))],
                  "C3_mean_D": float(D.mean()),
                  "C3_p": float(stats.ttest_1samp(D, 0.0, alternative="greater").pvalue) if D.std() > 0 else None}
    pooled_k = sum(per[e]["k"] for e in EFF)
    contr = {}
    for hi_, lo_ in (("max", "low"), ("max", "medium"), ("medium", "low"), ("xhigh", "medium")):
        x1 = [agent[hi_][t] for t in ids]
        x0 = [agent[lo_][t] for t in ids]
        contr[f"{hi_}-{lo_}"] = {"newcombe95": newcombe_paired(x1, x0, 0.95),
                                 "newcombe90": newcombe_paired(x1, x0, 0.90),
                                 "mcnemar_one_sided_greater": mcnemar(x1, x0, "greater"),
                                 "mcnemar_two_sided": mcnemar(x1, x0, "two-sided"),
                                 "C2": c2_binary(x1, x0)}
    # session-level: per-session success (sessions = task blocks lg01-10 / lg11-20)
    sess = {e: {"s1": sum(agent[e][t] for t in ids[:10]), "s2": sum(agent[e][t] for t in ids[10:])} for e in EFF}
    return {"tasks_in_prior_table": sum(in_table.values()), "n_tasks": len(ids),
            "greedy_on_tasks": {"seeds": len(seeds), "s": s_ref, "successes_mean": s_ref * len(ids),
                                "mean_post_map": float(np.mean(list(g_map.values()))),
                                "tasks_failed_every_seed": [t for t in ids if g_s[t] == 0],
                                "tasks_failed_some_seed": [t for t in ids if 0 < g_s[t] < 1],
                                "per_task_success": g_s},
            "random_on_tasks": {"s": float(np.mean([np.mean([x["success"] for x in rand[t]]) for t in ids]))},
            "greedy_prior_draws": {"s": 0.948, "n": 1000, "source": "exp/eng/logic/out/calibration.json"},
            "per_effort": per, "pooled": {"k": pooled_k, "n": 5 * len(ids),
                                          "binom_p_less_vs_s_ref_tasks": float(stats.binomtest(
                                              pooled_k, 5 * len(ids), s_ref, alternative="less").pvalue),
                                          "binom_p_less_vs_prior_greedy": float(stats.binomtest(
                                              pooled_k, 5 * len(ids), 0.948, alternative="less").pvalue)},
            "contrasts": contr, "per_session_successes": sess, "eps": EPS}


# ------------------------------------------------------------------ airfoil
def af_submissions():
    subs = {}
    for l in open(os.path.join(AF_PRIV, "referee_log.jsonl")):
        e = json.loads(l)
        p = e.get("player") or ""
        if e.get("endpoint") == "/submit" and e.get("counted") and isinstance(e.get("result"), dict) and \
                re.match(r"^(y[ABC]\d+|z[1-5]A0)s[12]$", p):
            subs.setdefault((p, e["task"]), e)
    return subs


def cell_of(p):
    if p.startswith("y"):
        return re.match(r"^y([ABC]\d+)s", p).group(1)
    return "A0" + {"1": "low", "3": "high", "5": "max"}[p[1]]


def _bo_job(args):
    spec, hyper, seed_design, nmax = args
    return run_bo_seeded(spec, hyper, seed_design, nmax)


def run_bo_seeded(spec, hyper, seed_design, nmax=8):
    """references.run_bo('tat') whose zero-call submission and FIRST query are `seed_design` (a blind rule's or the
    agent's own N = 0 design); afterwards the same GP acquisition (posterior probability of success)."""
    sys.path.insert(0, AS_DIR)
    import asim as C
    import references as R
    fi = spec["flow_index"]
    o = R.outputs(fi)
    ok = C.success_vector(spec, fi)
    adm = np.flatnonzero(C.DES_T >= round(100 * spec["t_min"]))
    tcl, tcd, tcm = C.tat_predictions(spec["re"])
    prior = {"cl": tcl, "lcd": np.log(tcd), "cm": tcm}
    hp = hyper[str(fi)]
    gps = {k: R.GP(**{q: hp[f"tat:{k}"][q] for q in ("ls", "sf2", "sn2")}) for k in ("cl", "lcd", "cm")}
    evald, succ_at, found = [], {}, None
    ladder = (0, 1, 2, 4, 8)
    for n in range(nmax + 1):
        if found is not None:
            if n in ladder:
                succ_at[n] = 1.0
            continue
        idx = np.array([d for d in evald if np.isfinite(o["cl"][d])], dtype=int)
        mean, var = {}, {}
        for k, g in gps.items():
            g.fit(R.X_ALL[idx], o[k][idx] - prior[k][idx])
            mu, v = g.predict(R.X_ALL[adm])
            mean[k], var[k] = prior[k][adm] + mu, v
        ps = R.p_success(spec, mean, var)
        ps[np.isin(adm, evald)] = -1.0
        choice = int(seed_design) if n == 0 else int(adm[int(np.argmax(ps))])
        if n in ladder:
            succ_at[n] = float(ok[choice])
        if n == nmax:
            break
        evald.append(choice)
        if ok[choice]:
            found = choice
    return succ_at


def part_airfoil(procs):
    from multiprocessing import Pool
    sys.path.insert(0, AS_DIR)
    import asim as C
    import blind_rules as BR
    import references as R
    tasks = json.load(open(os.path.join(AF_PRIV, "tasks.json")))["tasks"]
    ids = sorted(tasks)
    specs = {t: tasks[t]["spec"] for t in ids}
    P = BR.prior_specs()
    rules = {}
    for r in BR.RULES:
        sp = [int(BR.success(s, BR.rule_design(s, r))) for s in P]
        sf = {t: int(BR.success(specs[t], BR.rule_design(specs[t], r))) for t in ids}
        k = sum(sp)
        rules[r] = {"prior_k": k, "prior_n": len(P), "s_prior": k / len(P), "s_prior_hi95_one_sided": cp_hi1(k, len(P)),
                    "s_prior_hi975_one_sided": cp_hi1(k, len(P), 0.025), "fresh_k": sum(sf.values()),
                    "fresh_per_task": sf}
    best = max(BR.RULES, key=lambda r: rules[r]["s_prior"])
    s0R = rules[best]["s_prior"]
    s0T = rules["textbook_argmax"]["s_prior"]
    # agent outcomes per cell (first counted submission per task)
    subs = af_submissions()
    cells = collections.defaultdict(dict)
    for (p, t), e in subs.items():
        cells[cell_of(p)][t] = int(e["result"]["success"])
    res = {"rules": rules, "best_rule": best, "s0_R": s0R, "s0_textbook": s0T, "ceiling_R": l2(1 / s0R),
           "ceiling_textbook": l2(1 / s0T), "cells": {}}
    for c, d in sorted(cells.items()):
        k, n = sum(d.values()), len(d)
        res["cells"][c] = {"k": k, "n": n, "s": k / n, "Gamma_R": l2(k / n / s0R),
                           "Gamma_R_ci95": [l2(cp(k, n)[0] / s0R), l2(cp(k, n)[1] / s0R)],
                           "Gamma_textbook": l2(k / n / s0T)}
    # certificates relative to each reference rule, with s0 uncertainty propagated
    cert = {}
    for c in ("A0", "B0", "A0low", "A0high"):
        if c not in cells:
            continue
        k, n = sum(cells[c].values()), len(cells[c])
        plo = cp_lo1(k, n)
        plo975 = cp_lo1(k, n, 0.025)
        cert[c] = {"k": k, "n": n, "p_lo95": plo}
        for r in ("textbook_argmax", best):
            s0, s0hi, s0hi975 = rules[r]["s_prior"], rules[r]["s_prior_hi95_one_sided"], rules[r]["s_prior_hi975_one_sided"]
            cert[c][r] = {"bits_point_s0": l2(plo / s0) if plo > s0 else 0.0,
                          "bits_s0_upper95": l2(plo / s0hi) if plo > s0hi else 0.0,
                          "bits_joint_975_975": l2(plo975 / s0hi975) if plo975 > s0hi975 else 0.0,
                          "binom_p_vs_s0": float(stats.binomtest(k, n, s0, alternative="greater").pvalue),
                          "fresh_rule_k": rules[r]["fresh_k"],
                          "mcnemar_agent_vs_rule_on_fresh": mcnemar([cells[c][t] for t in ids],
                                                                    [rules[r]["fresh_per_task"][t] for t in ids],
                                                                    "greater")}
    res["certificates"] = cert
    # verdicts for airfoil cells: no hidden information, so with unbounded computation s* = 1 at every budget
    # (exact optimum reachable); C1a/C1b against s_ref = 1 (an exact upper bound) with margin EPS
    res["C1_vs_exact_optimum"] = {c: c1(v["k"], v["n"], 1.0, upper_bound_available=True)
                                  for c, v in res["cells"].items()}
    # A0 effort curve and its non-monotonicity
    if all(x in cells for x in ("A0low", "A0", "A0high")):
        xl, xm, xh = ([cells[c][t] for t in ids] for c in ("A0low", "A0", "A0high"))
        res["A0_effort"] = {"low": sum(xl), "medium": sum(xm), "high": sum(xh),
                            "medium_vs_high": mcnemar(xm, xh, "two-sided"),
                            "high_vs_low": mcnemar(xh, xl, "greater"),
                            "high_minus_low_newcombe95": newcombe_paired(xh, xl, 0.95),
                            "high_minus_low_newcombe90": newcombe_paired(xh, xl, 0.90),
                            "medium_minus_low_newcombe95": newcombe_paired(xm, xl, 0.95),
                            "high_minus_medium_newcombe95": newcombe_paired(xh, xm, 0.95),
                            "C2_high_vs_low": c2_binary(xh, xl), "C2_medium_vs_low": c2_binary(xm, xl)}
    # paired McNemar family (two-sided) with Holm
    fam = {}
    for a, b in (("A0", "B0"), ("B0", "C1"), ("B0", "C2"), ("B0", "C4"), ("B0", "C8"), ("C1", "C8"), ("A0", "A4"),
                 ("A4", "C4")):
        m = mcnemar([cells[b][t] for t in ids], [cells[a][t] for t in ids], "two-sided")
        fam[f"{a}_vs_{b}"] = m
    adj = holm({k: v["p"] for k, v in fam.items()})
    for k in fam:
        fam[k]["p_holm_within_8"] = adj[k]
    res["paired"] = fam
    # GP-BO references: original textbook-mean BO, and BO seeded with (i) the best blind rule's design and
    # (ii) the agent's own condition-B N = 0 design (its first query and zero-call submission)
    hyper = R.fit_hyper()
    refs = jload(os.path.join(OUT, "airfoil_p4a_refs.json"))["summary"]
    lad = [0, 1, 2, 4, 8]
    b0design = {}
    for (p, t), e in subs.items():
        if p.startswith("yB0"):
            r_ = e["result"]
            b0design[t] = C.SHAPE_INDEX[(r_["m"], r_["p"], r_["t"])] * C.NA + int(np.argmin(np.abs(C.ALPHA - r_["alpha"])))
    jobs_rule = [(specs[t], hyper, BR.rule_design(specs[t], best), 8) for t in ids]
    jobs_agent = [(specs[t], hyper, b0design[t], 8) for t in ids]
    with Pool(procs) as pool:
        bo_rule = pool.map(_bo_job, jobs_rule)
        bo_agent = pool.map(_bo_job, jobs_agent)
    curves = {"bo_textbook": [refs["bo_tat"]["s"][refs["bo_tat"]["N"].index(N)] for N in lad],
              "bo_constant": [refs["bo_plain"]["s"][refs["bo_plain"]["N"].index(N)] for N in lad],
              "bo_seeded_rule": [float(np.mean([r[N] for r in bo_rule])) for N in lad],
              "bo_seeded_agentB0": [float(np.mean([r[N] for r in bo_agent])) for N in lad],
              "random": [refs["random"]["s"][refs["random"]["N"].index(N)] for N in lad]}
    agentC = {0: res["cells"]["B0"]["s"], 1: res["cells"]["C1"]["s"], 2: res["cells"]["C2"]["s"],
              4: res["cells"]["C4"]["s"], 8: res["cells"]["C8"]["s"]}
    curves["agent_C"] = [agentC[N] for N in lad]
    curves["agent_A"] = [res["cells"]["A0"]["s"], None, None, res["cells"]["A4"]["s"], None]
    # bits per call on a COMMON baseline: Gamma relative to s0_R for everyone, gain over the same curve's N = 0
    # value, divided by the BUDGET N (and, for the agent, also by calls used)
    calls_used = {N: v for N, v in zip(lad, [0, 1.0, 1.625, 1.667, 2.667])}
    bpc = {}
    for a, cv in curves.items():
        if a == "agent_A":
            continue
        g = [l2(s / s0R) if s else None for s in cv]
        bpc[a] = {"Gamma_R": g,
                  # control relative to the COMMON blind baseline s0_R per budget call (defined for every agent)
                  "Gamma_R_per_budget_call": [None] + [(g[i] / lad[i]) if g[i] is not None else None
                                                       for i in range(1, len(lad))],
                  # marginal: gain over the same curve's zero-call value per budget call (undefined if s(0) = 0)
                  "bits_per_budget_call": [None] + [
            ((g[i] - g[0]) / lad[i]) if (g[i] is not None and g[0] is not None) else None for i in range(1, len(lad))]}
    res["references_fresh"] = {"N": lad, "curves": curves, "bits_per_call_common": bpc,
                               "agent_calls_used": calls_used,
                               "note": "bo_seeded_*: GP-BO (textbook prior mean, leave-one-flow-out hyperparameters) "
                                       "whose zero-call submission and first query are the seed design"}
    # knife-edge at the original protocol: drag-cap factor 1.01 and 1.05 instead of 1.03; interpolated angles
    CLr, CDr, CMr = C.AC.load_table()
    raw_nan = ~np.isfinite(CLr)
    CL, CD, CM = C.tables()["fine"]
    ke = collections.defaultdict(lambda: {"n": 0, "succ": 0, "succ_cap101": 0, "succ_cap105": 0, "succ_interp": 0,
                                          "cd_margin": []})
    for (p, t), e in subs.items():
        r_ = e["result"]
        sp = specs[t]
        si = C.SHAPE_INDEX[(r_["m"], r_["p"], r_["t"])]
        ai = int(np.argmin(np.abs(C.ALPHA - r_["alpha"])))
        fi = sp["flow_index"]
        cl, cd, cm = CL[si, fi, ai], CD[si, fi, ai], CM[si, fi, ai]
        base = np.isfinite(cl) and abs(cl - sp["cl_target"]) <= sp["cl_tol"] + 1e-12 and abs(cm) <= sp["cm_max"] + 1e-12 \
            and r_["t"] >= round(100 * sp["t_min"])
        c_ = ke[cell_of(p)]
        c_["n"] += 1
        c_["succ"] += int(r_["success"])
        c_["succ_cap101"] += int(bool(base and cd <= math.ceil(sp["cd_star"] * 1.01 * 1e5 - 1e-9) / 1e5 + 1e-12))
        c_["succ_cap105"] += int(bool(base and cd <= math.ceil(sp["cd_star"] * 1.05 * 1e5 - 1e-9) / 1e5 + 1e-12))
        if r_["success"]:
            c_["succ_interp"] += int(raw_nan[si, fi, ai])
            c_["cd_margin"].append(float((sp["cd_max"] - cd) / sp["cd_max"]))
    for c_ in ke.values():
        cm_ = c_.pop("cd_margin")
        c_["median_cd_margin_success"] = float(np.median(cm_)) if cm_ else None
    res["knife_edge_original_protocol"] = dict(ke)
    # spec leak: how much could cd_max reveal?  distinct cd_max values over the prior sample (an upper bound on the
    # revealable information of the drag cap is log2 of the number of distinct values it takes)
    cdm = [round(s["cd_max"], 5) for s in P]
    res["spec_leak"] = {"distinct_cd_max_prior400": len(set(cdm)), "log2_distinct": l2(len(set(cdm))),
                        "rule_using_cd_max": "window_fp_cd", "window_fp_cd_prior_k": rules["window_fp_cd"]["prior_k"],
                        "window_fp_prior_k": rules["window_fp"]["prior_k"]}
    return res


# ------------------------------------------------------------------ robustness re-grade (perturbed XFOIL protocols)
def part_robust():
    sys.path.insert(0, AS_DIR)
    import asim as C
    tasks = json.load(open(os.path.join(AF_PRIV, "tasks.json")))["tasks"]
    subs = af_submissions()
    out = {}
    CLb, CDb, CMb = C.tables()["fine"]
    for prot in ("pane200", "pane120", "iter300", "ncm05", "ncp05"):
        fn = os.path.join(AS_DIR, "out", "robust", f"{prot}.npz")
        if not os.path.exists(fn):
            continue
        z = np.load(fn)
        CL, CD, CM = z["CL"], z["CD"], z["CM"]
        per = collections.defaultdict(lambda: {"n": 0, "orig": 0, "fixed_spec": 0, "rederived_cap": 0,
                                               "flip_fixed": 0, "flip_rederived": 0})
        cdstar_shift = []
        for t, v in tasks.items():
            sp = v["spec"]
            fi = sp["flow_index"]
            cl, cd, cm = CL[C.DES_SI, fi, C.DES_AI], CD[C.DES_SI, fi, C.DES_AI], CM[C.DES_SI, fi, C.DES_AI]
            ok = C.feasible_mask(sp, cl, cd, cm, with_cd=False)
            v["_cdstar_p"] = float(np.nanmin(np.where(ok, cd, np.nan))) if ok.any() else float("nan")
            v["_cdmax_p"] = math.ceil(v["_cdstar_p"] * 1.03 * 1e5 - 1e-9) / 1e5 if ok.any() else float("nan")
            cdstar_shift.append(v["_cdstar_p"] / sp["cd_star"] - 1)
        for (p, t), e in subs.items():
            r_ = e["result"]
            sp = tasks[t]["spec"]
            si = C.SHAPE_INDEX[(r_["m"], r_["p"], r_["t"])]
            ai = int(np.argmin(np.abs(C.ALPHA - r_["alpha"])))
            fi = sp["flow_index"]
            cl, cd, cm = CL[si, fi, ai], CD[si, fi, ai], CM[si, fi, ai]
            base = bool(np.isfinite(cl) and abs(cl - sp["cl_target"]) <= sp["cl_tol"] + 1e-12 and
                        abs(cm) <= sp["cm_max"] + 1e-12 and r_["t"] >= round(100 * sp["t_min"]))
            s_fixed = int(base and cd <= sp["cd_max"] + 1e-12)
            s_red = int(base and cd <= tasks[t]["_cdmax_p"] + 1e-12)
            c_ = per[cell_of(p)]
            c_["n"] += 1
            c_["orig"] += int(r_["success"])
            c_["fixed_spec"] += s_fixed
            c_["rederived_cap"] += s_red
            c_["flip_fixed"] += int(s_fixed != int(r_["success"]))
            c_["flip_rederived"] += int(s_red != int(r_["success"]))
        # how many of the ORIGINAL successful designs per task stay successful under the perturbed protocol
        keep = []
        for t, v in tasks.items():
            sp = v["spec"]
            fi = sp["flow_index"]
            cl, cd, cm = CL[C.DES_SI, fi, C.DES_AI], CD[C.DES_SI, fi, C.DES_AI], CM[C.DES_SI, fi, C.DES_AI]
            okp = C.feasible_mask(dict(sp, cd_max=v["_cdmax_p"]), cl, cd, cm)
            orig = C.success_vector(sp, fi)
            keep.append(float((okp & orig).sum() / orig.sum()))
        out[prot] = {"cells": dict(per), "cd_star_rel_shift": {"median": float(np.median(cdstar_shift)),
                                                               "min": float(np.min(cdstar_shift)),
                                                               "max": float(np.max(cdstar_shift))},
                     "orig_success_set_retained_mean": float(np.mean(keep)), "protocol": str(z["protocol"])}
    return out


# ------------------------------------------------------------------ multiplicity over the reported test family
def part_stats(R):
    fam = {}
    bs, lg, af = R.get("bs"), R.get("logic"), R.get("airfoil")
    if bs:
        c = bs["contrasts"]
        fam["bs_medium_gt_low"] = max(c["medium-low"]["board_p_le0"], 1e-4)
        fam["bs_max_gt_low"] = max(c["max-low"]["board_p_le0"], 1e-4)
        fam["bs_max_vs_medium_two_sided"] = min(1.0, 2 * min(c["max-medium"]["board_p_le0"],
                                                            1 - c["max-medium"]["board_p_le0"]))
        fam["bs_contamination_excess_hits"] = bs["contamination_excess_hits"]["p_two_sided"]
        if "contamination_question_bits" in bs:
            fam["bs_contamination_question_bits"] = bs["contamination_question_bits"]["p_two_sided"]
    if lg:
        fam["logic_max_gt_low_mcnemar"] = lg["contrasts"]["max-low"]["mcnemar_one_sided_greater"]["p"]
        fam["logic_max_vs_medium_mcnemar"] = lg["contrasts"]["max-medium"]["mcnemar_two_sided"]["p"]
        fam["logic_pooled_below_greedy_tasks"] = lg["pooled"]["binom_p_less_vs_s_ref_tasks"]
    if af:
        for k, v in af["paired"].items():
            fam[f"af_{k}"] = v["p"]
        e = af.get("A0_effort")
        if e:
            fam["af_A0_high_gt_low"] = e["high_vs_low"]["p"]
            fam["af_A0_medium_vs_high"] = e["medium_vs_high"]["p"]
        for c in ("A0", "B0"):
            fam[f"af_cert_{c}_vs_best_rule"] = af["certificates"][c][af["best_rule"]]["binom_p_vs_s0"]
    adj = holm(fam)
    return {"family_size": len(fam), "raw": fam, "holm": adj,
            "rejected_holm_0.05": sorted(k for k, v in adj.items() if v < 0.05)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts", default="sessions,bs,logic,airfoil,robust,stats")
    ap.add_argument("--procs", type=int, default=8)
    a = ap.parse_args()
    R = jload(RJ, {})
    parts = a.parts.split(",")
    if "sessions" in parts:
        R["sessions"] = part_sessions()
    if "bs" in parts:
        R["bs"] = part_bs(a.procs)
    if "logic" in parts:
        R["logic"] = part_logic()
    if "airfoil" in parts:
        R["airfoil"] = part_airfoil(a.procs)
    if "robust" in parts:
        R["robust"] = part_robust()
    if "stats" in parts:
        R["stats"] = part_stats(R)
    R["eps"] = EPS
    cur = jload(RJ, {})                    # merge at write time (parts may run concurrently)
    cur.update({k: R[k] for k in parts if k in R})
    cur["eps"] = EPS
    json.dump(rnd(cur), open(RJ, "w"), indent=1)
    print("wrote", RJ)


if __name__ == "__main__":
    main()
