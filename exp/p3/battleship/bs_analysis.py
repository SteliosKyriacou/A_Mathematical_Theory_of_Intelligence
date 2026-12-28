"""Battleship analyses (two-way and paired bootstraps, session variance, contamination tests, set P). Writes out/bs_analysis.md and out/bs_analysis.json.

(a) human answer-conditioned posterior (bs_human_full.py) -> human Gamma_q, residual, conversion loss comparable to
    the agent's; (b) question quality (EIG at eps 0/0.075/0.1, probability gain, order-infinity g-leakage, worst-case
    bits) for humans and agents; (c) sink-all goal (shots-to-win, misses, P(all sunk within k), Gamma_G2(k));
(d) two-way (captain x board) bootstrap for human-vs-agent contrasts, paired same-board bootstraps for agent
    contrasts, TOST; (e) session variance for condition B (b1 vs tB1 on H) in B contrasts and the 'share of the gap';
(f) agent without questions vs human shots-only proxy, agent with questions vs humans with questions;
(g) contamination test: tB1 play order, order effects; reasoning-only T run (tA1-tA4) vs a1-a3 on H;
(h) set P (persistent question noise, pA1-pA4, pB1): P vs Q and P vs H per condition (paired by board, with
    session variance), humans vs agent on P, realised error rate (bs_set_p_noise.py).
Usage: python bs_analysis.py [--procs 8]
"""
import argparse
import itertools
import json
import math
import os
from pathlib import Path
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import pandas as pd
import analyze_ai as AI

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
R2 = OUT / "answers"
NB = 10000
SEED = 2027
COLS = AI.POOL_COLS
BOARDS = [f"B{i:02d}" for i in range(1, 19)]
TA = ["tA1", "tA2", "tA3", "tA4"]


def ci(a, est=None):
    a = np.asarray(a, float)
    a = a[np.isfinite(a)]
    d = {"lo": float(np.percentile(a, 2.5)), "hi": float(np.percentile(a, 97.5)),
         "p_two_sided": float(min(1.0, 2 * min((a <= 0).mean(), (a >= 0).mean())))}
    if est is not None:
        d = {"est": float(est), **d}
    return d


def ci90(a):
    a = np.asarray(a, float)
    a = a[np.isfinite(a)]
    return float(np.percentile(a, 5)), float(np.percentile(a, 95))


# ------------------------------------------------------------------------------------------------ data
def load_ai(procs):
    M = pd.read_csv(OUT / "ai_moves.csv")
    Q = pd.read_csv(OUT / "ai_questions.csv")
    G = pd.read_csv(OUT / "ai_games.csv")
    att = [a for a in AI.load_attempts() if a["player"] in TA]
    inc = [(a["player"], a["game"]) for a in att if not a["complete"]]
    att = [a for a in att if a["complete"]]
    if att:
        Mt, Qt, Gt = AI.analyse(att, procs, cache=True)
        M = pd.concat([M[~M.player.isin(TA)], Mt], ignore_index=True)
        Q = pd.concat([Q[~Q.player.isin(TA)], Qt], ignore_index=True)
        G = pd.concat([G[~G.player.isin(TA)], Gt], ignore_index=True)
    M = M.merge(G[["player", "game", "s0"]], on=["player", "game"], how="left")
    M["_s0"], M["_n"] = M["s0"], 1
    M["grp"] = M.condition + "/" + M.set
    G["grp"] = G.condition + "/" + G.set
    Q["grp"] = Q.condition + "/" + Q.set
    return M, Q, G, inc


def load_humans(eps=0.075):
    HF = pd.read_csv(R2 / f"human_full_moves_eps{eps}.csv")
    Hg = pd.read_csv(OUT / "human_games.csv")
    HF = HF.merge(Hg[["round_id", "s0"]], on="round_id", how="left")
    HF["_s0"], HF["_n"] = HF["s0"], 1
    return HF, Hg


def cell_array(H):
    caps = sorted(H.captain.unique())
    ci_ = {c: i for i, c in enumerate(caps)}
    bi = {b: i for i, b in enumerate(BOARDS)}
    A = np.zeros((len(caps), 18, len(COLS)))
    g = H.groupby(["captain", "board"])[COLS].sum()
    for (c, b), row in g.iterrows():
        A[ci_[c], bi[b]] = row.values
    return A, caps


def board_array(M):
    A = np.zeros((18, len(COLS)))
    g = M.groupby("source")[COLS].sum()
    for b, row in g.iterrows():
        A[BOARDS.index(b)] = row.values
    return A


def stats(T):
    return AI._pooled_from_sums(T)


# ------------------------------------------------------------------------------------------------ bootstrap engine
class Boot:
    def __init__(self, ncap, seed=SEED):
        rng = np.random.default_rng(seed)
        self.WC = rng.multinomial(ncap, np.ones(ncap) / ncap, size=NB).astype(float)
        self.VB = rng.multinomial(18, np.ones(18) / 18, size=NB).astype(float)
        self.rng = np.random.default_rng(seed + 1)

    def human(self, Hc, scheme="two-way"):
        WC = self.WC if scheme in ("two-way", "captain") else np.ones_like(self.WC)
        VB = self.VB if scheme in ("two-way", "board") else np.ones_like(self.VB)
        return stats(np.einsum("rc,rb,cbk->rk", WC, VB, Hc))

    def agent(self, Ab):
        return stats(self.VB @ Ab)


def est_h(Hc):
    return stats(Hc.sum((0, 1)))


def est_a(Ab):
    return stats(Ab.sum(0))


# ------------------------------------------------------------------------------------------------ sections
def sec_humans_full(HF, Hc, boot, res, M, Ab_groups):
    """(a) answer-conditioned human decomposition."""
    e = est_h(Hc)
    keys = ["s", "Gamma", "Gamma_shots", "Gamma_q", "luck_full", "extra_info_board", "conv_loss_board", "conv_loss_full",
            "Gamma_conv_star_board", "Gamma_conv_star_full", "s_pred_board", "s_pred_full", "s_conv_board", "s_conv_full",
            "eps_conv_full", "acq_ratio_full"]
    out = {}
    for scheme in ("captain", "two-way"):
        bs = boot.human(Hc, scheme)
        out[scheme] = {k: ci(bs[k], e[k]) for k in keys}
    # sensitivity eps = 0.15
    try:
        HF2, _ = load_humans(0.15)
        H2, _ = cell_array(HF2)
        e2 = est_h(H2)
        bs2 = boot.human(H2, "two-way")
        out["eps0.15_two-way"] = {k: ci(bs2[k], e2[k]) for k in keys}
    except FileNotFoundError:
        out["eps0.15_two-way"] = None
    # R1's analytical bound, for comparison
    out["R1_bound_log2(s*2^-luck_greedy/s_conv_board)"] = math.log2(e["s"] * 2 ** -0.0368 / e["s_conv_board"])
    out["frac_shots_after_a_used_answer"] = float((HF.p_chosen_full != HF.p_chosen).mean())
    # agent vs human conversion loss (full), two-way
    bh = boot.human(Hc, "two-way")
    comp = {}
    for g, Ab in Ab_groups.items():
        ea, ba = est_a(Ab), boot.agent(Ab)
        comp[g] = {k: ci(ba[k] - bh[k], ea[k] - e[k]) for k in ("conv_loss_full", "Gamma_q", "luck_full", "acq_ratio_full")}
        comp[g]["agent_conv_loss_full"] = float(ea["conv_loss_full"])
    out["agent_minus_human"] = comp
    res["a_human_full_posterior"] = out


def sec_questions(res, Hg, Gai):
    """(b) question measures."""
    out = {}
    qh = pd.read_csv(R2 / "q_measures_human.csv")
    cap = dict(zip(Hg.round_id, Hg.captain))
    qh["cluster"] = qh.id.map(cap)
    qa = pd.read_csv(R2 / "q_measures_ai.csv")
    for extra in ("q_measures_ai_tA.csv", "q_measures_ai_P.csv"):
        if (R2 / extra).exists():
            t = pd.read_csv(R2 / extra)
            qa = pd.concat([qa[~qa.id.isin(t.id)], t], ignore_index=True)
    qa["player"] = qa.id.str.split("|").str[0]
    qa["game"] = qa.id.str.split("|").str[1]
    qa = qa.merge(Gai[["player", "game", "grp", "source"]], on=["player", "game"], how="inner")
    qa["cluster"] = qa.source
    meas = ["EIG_0.0", "EIG_0.075", "EIG_0.1", "PG_0.0", "PG_0.075", "PG_0.1", "Linf_0.0", "Linf_0.075", "Linf_0.1",
            "WC_0.0", "WC_0.075", "WC_0.1"]

    def summ(df):
        d = {"n_questions": int(len(df)), "redundant_frac": float(((df.p_yes < 1e-9) | (df.p_yes > 1 - 1e-9)).mean())}
        for m in meas:
            v = df[m].values.astype(float)
            d[m] = AI.boot_mean(v, df.cluster.values)
        # actual-channel measures
        act = np.where(df.eps_actual > 0, 0.075, 0.0)
        for base in ("EIG", "PG", "Linf", "WC"):
            v = np.where(act > 0, df[f"{base}_0.075"], df[f"{base}_0.0"]).astype(float)
            d[f"{base}_actual"] = AI.boot_mean(v, df.cluster.values)
        return d

    out["humans_translated"] = summ(qh)
    # per-game totals for humans
    hq = pd.read_csv(R2 / "human_question_translation.csv")
    per_game = hq.groupby("round_id").agg(n_q=("qi", "size"), n_formal=("formal", "sum"), n_answered=("answered", "sum"))
    out["humans_questions_per_game"] = {"all": float(len(hq) / len(Hg)), "answered": float(hq.answered.sum() / len(Hg)),
                                        "formal_translatable": float(hq.formal.sum() / len(Hg)),
                                        "translated_and_answered": float(len(qh) / len(Hg))}
    out["humans_EIG0.1_per_game_translated"] = float(qh["EIG_0.1"].sum() / len(Hg))
    out["humans_per_game_sums_translated"] = {m: float(qh[m].sum() / len(Hg)) for m in ("EIG_0.075", "PG_0.075", "Linf_0.075", "WC_0.075")}
    out["humans_EIG0.075_per_game_translated"] = float(qh["EIG_0.075"].sum() / len(Hg))
    out["humans_EIG0.1_per_game_if_untranslated_like_translated"] = float(qh["EIG_0.1"].mean() * per_game.n_answered.sum() / len(Hg))
    out["translation"] = {"answered": int(hq.answered.sum()), "formal_and_answered": int((hq.formal & hq.answered).sum()),
                          "spotter_answer_eq_program_truth": float((hq.answer_formal == hq.truth_formal)[hq.truth_formal.notna()].mean()),
                          "gold_answer_eq_program_truth": json.load(open(OUT / "answers" / "translation_status.json"))["gold_check"]}
    groups = {}
    for g, df in qa.groupby("grp"):
        groups[g] = summ(df)
        groups[g]["first8"] = {m: AI.boot_mean(df[df.q_index <= 8][m].values.astype(float), df[df.q_index <= 8].cluster.values)
                               for m in ("EIG_0.1", "EIG_0.075", "PG_0.075", "Linf_0.075")}
        groups[g]["questions_per_game"] = float(df.groupby("id").size().mean())
        act = np.where(df.eps_actual > 0, 0.075, 0.0)
        groups[g]["per_game_sums"] = {m: float(df[m].sum() / df.id.nunique()) for m in ("EIG_0.075", "PG_0.075", "Linf_0.075", "WC_0.075")}
        groups[g]["per_game_sums"]["Linf_actual"] = float(np.where(act > 0, df["Linf_0.075"], df["Linf_0.0"]).sum() / df.id.nunique())
    out["agents"] = groups
    res["b_question_measures"] = out


def sec_sinkall(res, G, Hg):
    """(c) sink-all goal."""
    blind = json.load(open(OUT / "blind_completion.json"))
    rg = pd.read_csv(OUT / "ref_nq_games_metrics.csv")
    rg["grp"] = rg.condition + "/" + rg.set
    ks = [20, 25, 30, 35, 40]

    def one(df, lengths_col="lengths"):
        n = len(df)
        won = df.won.values.astype(bool)
        stw = np.where(won, df.n_shots.values, np.inf)
        d = {"n_games": n, "win_rate": float(won.mean()), "mean_shots_won": float(df.n_shots[won].mean()) if won.any() else None,
             "median_shots_to_win(loss=inf)": float(np.median(stw)), "mean_misses": float(df.misses.mean()) if "misses" in df else None}
        L = [json.dumps(sorted(json.loads(x))) if isinstance(x, str) else json.dumps(sorted(x)) for x in df[lengths_col]]
        for k in ks:
            sk = float((stw <= k).mean())
            d[f"s_within_{k}"] = sk
            if not all(l in blind for l in L):     # blind completion computed for the human-board multisets only
                continue
            s0k = float(np.mean([blind[l][str(k)] for l in L]))
            d[f"s_within_{k}"] = sk
            d[f"s0_within_{k}_lb"] = s0k
            d[f"Gamma_G2_{k}_upper"] = math.log2(sk / s0k) if sk > 0 else None
        return d

    S = json.load(open(HERE / "secrets/boards.json"))
    G = G.copy()
    G["lengths"] = [json.dumps(S[g]["lengths"]) for g in G.game]
    Hg = Hg.copy()
    Hg["misses"] = Hg.n_shots - Hg.hits
    out = {"humans": one(Hg)}
    for g, df in G.groupby("grp"):
        out[g] = one(df)
    bl = {b: json.dumps(sorted(json.loads(l))) for b, l in zip(Hg.board, Hg.lengths)}
    rg["lengths"] = [bl.get(b) for b in rg.source]
    for g, df in rg[rg.set == "H"].groupby("grp"):
        out[g] = one(df[df.lengths.notna()])
    # per-shot Gamma vs shots-to-win for all-won groups (R1 m4): s = (sum of ship tiles)/shots
    res["c_sink_all"] = out


def sec_contrasts(res, Hc, boot, AbG, HF):
    """(d)+(f): human-vs-agent (board-only vs two-way), TOST, shots-only proxy."""
    eh = est_h(Hc)
    out = {"human_Gamma_CI": {s: ci(boot.human(Hc, s)["Gamma"], eh["Gamma"]) for s in ("captain", "board", "two-way")}}
    bh = {s: boot.human(Hc, s) for s in ("board", "two-way")}
    rows = {}
    for g, Ab in AbG.items():
        ea, ba = est_a(Ab), boot.agent(Ab)
        r = {"agent_Gamma": float(ea["Gamma"]), "human_Gamma": float(eh["Gamma"])}
        for s in ("board", "two-way"):
            r[f"diff_{s}"] = ci(ba["Gamma"] - bh[s]["Gamma"], ea["Gamma"] - eh["Gamma"])
            r[f"diff_{s}_90"] = ci90(ba["Gamma"] - bh[s]["Gamma"])
        lo, hi = r["diff_two-way_90"]
        r["TOST_margin0.2_equivalent"] = bool(lo > -0.2 and hi < 0.2)
        r["excluded_beyond"] = float(max(abs(r["diff_two-way"]["lo"]), abs(r["diff_two-way"]["hi"])))
        # shots-only proxy (f)
        r["minus_human_Gamma_shots"] = ci(ba["Gamma"] - bh["two-way"]["Gamma_shots"], ea["Gamma"] - eh["Gamma_shots"])
        rows[g] = r
    out["agent_minus_human"] = rows
    out["human_Gamma_shots_board_predicted"] = ci(bh["two-way"]["Gamma_shots"], eh["Gamma_shots"])
    # luck-adjusted proxy: human Gamma_shots + greedy residual on the same boards
    gref = res.get("_greedy_extra_info_board")
    out["human_Gamma_shots_luck_adjusted_est"] = float(eh["Gamma_shots"] + gref) if gref is not None else None
    out["human_Gamma_shots_plus_luck_full"] = float(eh["Gamma_shots"] + eh["luck_full"])
    res["d_f_human_vs_agent"] = out


def sec_paired(res, AbG, boot, sigma_s):
    """(d)+(e): paired same-board agent contrasts, with/without session variance."""
    pairs = [("AI-A/H", "AI-A/Q"), ("AI-B/H", "AI-B/Q"), ("AI-Bss/H", "AI-B/Q"), ("AI-Bmean/H", "AI-B/Q"),
             ("AI-A/Q", "AI-A/N"), ("AI-B/Q", "AI-B/N"), ("AI-B/H", "AI-A/H"), ("AI-Bss/H", "AI-A/H"), ("AI-Bmean/H", "AI-A/H"),
             ("AI-B/N", "AI-A/N"), ("AI-B/Q", "AI-A/Q"), ("AI-B/H", "AI-Bss/H"), ("AI-A/T", "AI-A/H"), ("AI-Bss/T", "AI-Bss/H"),
             ("AI-A/P", "AI-A/Q"), ("AI-B/P", "AI-B/Q"), ("AI-A/H", "AI-A/P"), ("AI-B/H", "AI-B/P"), ("AI-Bss/H", "AI-B/P"),
             ("AI-Bmean/H", "AI-B/P"), ("AI-A/P", "AI-A/N"), ("AI-B/P", "AI-B/N"), ("AI-B/P", "AI-A/P")]
    nsess = {"AI-A/H": 3, "AI-A/Q": 2, "AI-A/N": 2, "AI-B/H": 1, "AI-Bss/H": 1, "AI-Bmean/H": 2, "AI-B/Q": 1, "AI-B/N": 1,
             "AI-A/T": 4, "AI-Bss/T": 1, "AI-A/P": 4, "AI-B/P": 1}
    out = {}
    for a, b in pairs:
        if a not in AbG or b not in AbG:
            continue
        ea, eb = est_a(AbG[a]), est_a(AbG[b])
        ba, bb = boot.agent(AbG[a]), boot.agent(AbG[b])
        d = {}
        for k in ("Gamma", "luck_full", "Gamma_q", "Gamma_shots", "s"):
            d[k] = ci(ba[k] - bb[k], ea[k] - eb[k])
        same_session = (a, b) in (("AI-Bss/T", "AI-Bss/H"),)
        if not same_session:
            v = sigma_s ** 2 * (1 / nsess.get(a, 1) + 1 / nsess.get(b, 1))
            noise = boot.rng.normal(0, math.sqrt(v), NB)
            d["Gamma_with_session_var"] = ci(ba["Gamma"] - bb["Gamma"] + noise, ea["Gamma"] - eb["Gamma"])
            d["session_sd_added"] = math.sqrt(v)
        out[f"{a} - {b}"] = d
    res["d_e_paired_agent_contrasts"] = out


def sec_gap_share(res, AbG, Hc, boot, sigma_s):
    """(e) share of the exact-question gap removed by matching answer accuracy, with session variance."""
    eh, bh = est_h(Hc), boot.human(Hc, "two-way")
    out = {}
    for name, hgrp, qgrp, kH, kQ in (("A", "AI-A/H", "AI-A/Q", 3, 2), ("B(b1)", "AI-B/H", "AI-B/Q", 1, 1),
                                     ("B(tB1)", "AI-Bss/H", "AI-B/Q", 1, 1), ("B(mean b1,tB1)", "AI-Bmean/H", "AI-B/Q", 2, 1),
                                     ("A, P", "AI-A/H", "AI-A/P", 3, 4), ("B(b1), P", "AI-B/H", "AI-B/P", 1, 1),
                                     ("B(tB1), P", "AI-Bss/H", "AI-B/P", 1, 1), ("B(mean b1,tB1), P", "AI-Bmean/H", "AI-B/P", 2, 1)):
        eH, eQ = est_a(AbG[hgrp]), est_a(AbG[qgrp])
        bH, bQ = boot.agent(AbG[hgrp]), boot.agent(AbG[qgrp])
        cost = bH["Gamma"] - bQ["Gamma"]
        gap = bH["Gamma"] - bh["Gamma"]
        e_cost, e_gap = eH["Gamma"] - eQ["Gamma"], eH["Gamma"] - eh["Gamma"]
        nH = boot.rng.normal(0, sigma_s / math.sqrt(kH), NB)
        nQ = boot.rng.normal(0, sigma_s / math.sqrt(kQ), NB)
        out[name] = {"noise_cost": ci(cost, e_cost), "exact_gap": ci(gap, e_gap), "share": ci(cost / gap, e_cost / e_gap),
                     "noise_cost_session": ci(cost + nH - nQ, e_cost),
                     "share_session": ci((cost + nH - nQ) / (gap + nH), e_cost / e_gap)}
    res["e_gap_share"] = out


def sec_order_and_T(res, M, G, boot, sigma_s):
    """(g) tB1 order; reasoning-only T vs H."""
    S = json.load(open(HERE / "secrets/boards.json"))
    first = {}
    for l in open(HERE / "data/ai_games.jsonl"):
        e = json.loads(l)
        if e["player"] == "tB1" and e.get("valid"):
            first.setdefault(e["game"], e["ts"])
    order = sorted(first, key=first.get)
    pos = {g: i + 1 for i, g in enumerate(order)}
    src = {g: S[g]["source"] for g in order}
    tb = G[G.player == "tB1"].set_index("game")
    rows = []
    for b in BOARDS:
        gh = next(g for g in order if src[g] == b and g.startswith("h"))
        gt = next(g for g in order if src[g] == b and g.startswith("t"))
        rows.append({"board": b, "h": gh, "t": gt, "pos_h": pos[gh], "pos_t": pos[gt],
                     "shots_h": int(tb.loc[gh, "n_shots"]), "shots_t": int(tb.loc[gt, "n_shots"])})
    R = pd.DataFrame(rows)
    t_first = int((R.pos_t < R.pos_h).sum())
    second_minus_first = np.where(R.pos_t < R.pos_h, R.shots_h - R.shots_t, R.shots_t - R.shots_h)
    d = second_minus_first.astype(float)
    allp = np.array([np.mean(d * np.array(s)) for s in itertools.product([1, -1], repeat=len(d))])
    p_sf = float((np.abs(allp) >= abs(d.mean()) - 1e-12).mean())
    # board FE regression: shots ~ board + H + position
    Y, X = [], []
    for _, r in R.iterrows():
        for st, sh, ps in (("H", r.shots_h, r.pos_h), ("T", r.shots_t, r.pos_t)):
            x = np.zeros(18 + 2)
            x[BOARDS.index(r.board)] = 1
            x[18] = 1.0 if st == "H" else 0.0
            x[19] = ps
            X.append(x); Y.append(sh)
    beta = np.linalg.lstsq(np.array(X), np.array(Y, float), rcond=None)[0]
    out = {"tB1_order": rows, "T_before_H_boards": t_first, "n_boards": 18,
           "second_minus_first_shots_mean": float(d.mean()), "signflip_p_exact": p_sf,
           "fe_regression_H_effect_shots": float(beta[18]), "fe_regression_position_slope": float(beta[19]),
           "identical_shot_counts_T_H": int((R.shots_h == R.shots_t).sum())}
    # reasoning-only T run
    MA_T = M[M.player.isin(TA)]
    out["tA_games_complete"] = int(G[G.player.isin(TA)].shape[0])
    out["tA_players"] = sorted(MA_T.player.unique().tolist())
    if len(MA_T):
        AT = board_array(MA_T)
        AH = board_array(M[M.grp == "AI-A/H"])
        have = AT[:, 0] > 0
        out["tA_boards_covered"] = int(have.sum())
        AHm = AH.copy(); AHm[~have] = 0   # pair on the boards the T run covered
        eT, eH = est_a(AT), est_a(AHm)
        bT, bH = boot.agent(AT), boot.agent(AHm)
        cmp_ = {}
        for k in ("Gamma", "luck_full", "Gamma_q", "Gamma_shots", "s", "conv_loss_full"):
            cmp_[k] = {"T": float(eT[k]), "H": float(eH[k]), "diff_H_minus_T": ci(bH[k] - bT[k], eH[k] - eT[k])}
        v = sigma_s ** 2 * (1 / 3 + 1 / max(1, len(out["tA_players"])))
        cmp_["Gamma_diff_with_session_var"] = ci(bH["Gamma"] - bT["Gamma"] + boot.rng.normal(0, math.sqrt(v), NB), eH["Gamma"] - eT["Gamma"])
        cmp_["session_sd_added"] = math.sqrt(v)
        # residual against the exact posterior (contamination evidence for A), each arm
        cmp_["luck_full_T"] = ci(bT["luck_full"], eT["luck_full"])
        cmp_["luck_full_H"] = ci(bH["luck_full"], eH["luck_full"])
        # per-board shots, paired
        gT = G[G.player.isin(TA)].groupby("source").n_shots.mean()
        gH = G[G.grp == "AI-A/H"].groupby("source").n_shots.mean()
        common = sorted(set(gT.index) & set(gH.index))
        dd = (gH[common] - gT[common]).values
        if len(dd) <= 20:
            allp = np.array([np.mean(dd * np.array(s)) for s in itertools.product([1, -1], repeat=len(dd))])
            cmp_["shots_H_minus_T_per_board"] = {"mean": float(dd.mean()), "n": len(dd),
                                                 "signflip_p_exact": float((np.abs(allp) >= abs(dd.mean()) - 1e-12).mean()),
                                                 "total_H": float(gH[common].sum()), "total_T": float(gT[common].sum())}
        # order within the tA sessions
        ordr = []
        for p in out["tA_players"]:
            f = {}
            for l in open(HERE / "data/ai_games.jsonl"):
                e = json.loads(l)
                if e["player"] == p and e.get("valid"):
                    f.setdefault(e["game"], e["ts"])
            for i, g in enumerate(sorted(f, key=f.get)):
                r = G[(G.player == p) & (G.game == g)]
                if len(r):
                    ordr.append({"player": p, "game": g, "pos": i + 1, "n_shots": int(r.n_shots.iloc[0]), "Gamma": float(r.Gamma.iloc[0])})
        od = pd.DataFrame(ordr)
        if len(od) > 3:
            od["pos_c"] = od.pos - od.groupby("player").pos.transform("mean")
            od["g_c"] = od.Gamma - od.groupby("player").Gamma.transform("mean")
            cmp_["within_session_position_slope_Gamma_per_game"] = float(np.polyfit(od.pos_c, od.g_c, 1)[0])
        cmp_["order"] = ordr
        out["reasoning_only_T_vs_H"] = cmp_
    res["g_contamination"] = out


def sec_set_p(res, AbG, G, Hc, boot, sigma_s):
    """(h) set P: persistent noise vs independent noise (Q), per condition; outcomes; humans vs agent on P."""
    out = {}
    nz = HERE / "out" / "bs_set_p_noise.json"
    out["realised_noise"] = json.load(open(nz)) if nz.exists() else None
    eh, bh = est_h(Hc), boot.human(Hc, "two-way")
    for cond, kP, kQ in (("AI-A", 4, 2), ("AI-B", 1, 1)):
        P_, Q_ = f"{cond}/P", f"{cond}/Q"
        if P_ not in AbG or Q_ not in AbG:
            continue
        eP, eQ = est_a(AbG[P_]), est_a(AbG[Q_])
        bP, bQ = boot.agent(AbG[P_]), boot.agent(AbG[Q_])
        d = {k: {"P": float(eP[k]), "Q": float(eQ[k]), "diff_P_minus_Q": ci(bP[k] - bQ[k], eP[k] - eQ[k])}
             for k in ("Gamma", "Gamma_q", "Gamma_shots", "luck_full", "conv_loss_full", "acq_ratio_full", "s")}
        v = sigma_s ** 2 * (1 / kP + 1 / kQ)
        d["Gamma_diff_with_session_var"] = ci(bP["Gamma"] - bQ["Gamma"] + boot.rng.normal(0, math.sqrt(v), NB), eP["Gamma"] - eQ["Gamma"])
        d["session_sd_added"] = math.sqrt(v)
        d["P_minus_humans_two_way"] = ci(bP["Gamma"] - bh["Gamma"], eP["Gamma"] - eh["Gamma"])
        d["P_minus_humans_two_way_90"] = ci90(bP["Gamma"] - bh["Gamma"])
        d["P_minus_humans_with_session_var"] = ci(bP["Gamma"] - bh["Gamma"] + boot.rng.normal(0, sigma_s / math.sqrt(kP), NB), eP["Gamma"] - eh["Gamma"])
        d["P_minus_human_Gamma_shots"] = ci(bP["Gamma"] - bh["Gamma_shots"], eP["Gamma"] - eh["Gamma_shots"])
        d["ratio_P_over_humans"] = ci(bP["Gamma"] / bh["Gamma"], eP["Gamma"] / eh["Gamma"])
        gP, gQ = G[G.grp == P_], G[G.grp == Q_]
        d["outcomes"] = {lab: {"games": int(len(gg)), "won": int(gg.won.sum()), "shots_per_game": float(gg.n_shots.mean()),
                               "misses_per_game": float(gg.misses.mean()), "questions_per_game": float(gg.n_questions.mean())}
                         for lab, gg in (("P", gP), ("Q", gQ))}
        sP = gP.groupby("source").n_shots.mean(); sQ = gQ.groupby("source").n_shots.mean()
        common = sorted(set(sP.index) & set(sQ.index))
        dd = (sP[common] - sQ[common]).values.astype(float)
        allp = np.array([np.mean(dd * np.array(sg)) for sg in itertools.product([1, -1], repeat=len(dd))])
        d["shots_P_minus_Q_per_board"] = {"mean": float(dd.mean()), "n": len(dd),
                                          "signflip_p_exact": float((np.abs(allp) >= abs(dd.mean()) - 1e-12).mean())}
        out[cond] = d
    res["h_set_P"] = out


def sec_heterogeneity(res, HF, G):
    caps = HF.groupby("captain").agg(h=("is_hit", "sum"), n=("_n", "sum"), s0=("_s0", "sum"))
    g = np.log2((caps.h / caps.n) / (caps.s0 / caps.n))
    pp = G[G.grp.isin(["AI-A/H", "AI-B/H", "AI-A/N", "AI-B/N", "AI-A/Q", "AI-B/Q", "AI-Bss/H", "AI-A/T", "AI-A/P", "AI-B/P"])]
    res["captain_heterogeneity"] = {"n_captains": int(len(g)), "quantiles_0_10_25_50_75_90_100": [float(x) for x in np.quantile(g, [0, .1, .25, .5, .75, .9, 1])],
                                    "n_captains_ge_0.70": int((g >= 0.70).sum()), "n_captains_ge_1.0": int((g >= 1.0).sum())}


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=8)
    a = ap.parse_args()
    M, Qa, G, inc = load_ai(a.procs)
    HF, Hg = load_humans()
    Hc, caps = cell_array(HF)
    boot = Boot(len(caps))
    res = {"n_human_games": int(HF.round_id.nunique()), "n_captains": len(caps), "incomplete_tA_attempts": inc}
    groups = ["AI-A/H", "AI-B/H", "AI-Bss/H", "AI-Bss/T", "AI-A/N", "AI-B/N", "AI-A/Q", "AI-B/Q", "AI-A/T", "AI-A/P", "AI-B/P"]
    AbG = {g: board_array(M[M.grp == g]) for g in groups if (M.grp == g).any()}
    AbG["AI-Bmean/H"] = AbG["AI-B/H"] + AbG["AI-Bss/H"]
    # greedy reference residual on H (luck of the boards)
    RM = pd.read_csv(OUT / "ref_nq_moves.csv")
    RG = pd.read_csv(OUT / "ref_nq_games_metrics.csv")
    RM = RM.merge(RG[["player", "game", "s0"]], on=["player", "game"], how="left")
    RM["_s0"], RM["_n"] = RM.s0, 1
    gr = RM[(RM.condition == "REF-greedy") & (RM.set == "H")]
    res["_greedy_extra_info_board"] = float(est_a(board_array(gr))["extra_info_board"])
    # session SD from b1 vs tB1 on H (same boards, same condition)
    bb = boot.agent(AbG["AI-B/H"])["Gamma"] - boot.agent(AbG["AI-Bss/H"])["Gamma"]
    dhat = est_a(AbG["AI-B/H"])["Gamma"] - est_a(AbG["AI-Bss/H"])["Gamma"]
    sig2 = max(0.0, (dhat ** 2 - np.var(bb)) / 2)
    sigma_s = math.sqrt(sig2)
    res["session_sd_B"] = {"b1_minus_tB1_H": ci(bb, dhat), "board_var_of_diff": float(np.var(bb)),
                           "sigma_session_est": sigma_s, "naive_d_over_sqrt2": abs(dhat) / math.sqrt(2),
                           "note": "method of moments from ONE pair of sessions (1 df); plug-in, not a precise estimate"}
    sec_humans_full(HF, Hc, boot, res, M, {g: AbG[g] for g in ("AI-A/H", "AI-B/H", "AI-Bss/H", "AI-A/Q", "AI-B/Q", "AI-A/T", "AI-A/P", "AI-B/P") if g in AbG})
    sec_questions(res, Hg, G)
    sec_sinkall(res, G, Hg)
    sec_contrasts(res, Hc, boot, AbG, HF)
    sec_paired(res, AbG, boot, sigma_s)
    sec_gap_share(res, AbG, Hc, boot, sigma_s)
    sec_order_and_T(res, M, G, boot, sigma_s)
    sec_set_p(res, AbG, G, Hc, boot, sigma_s)
    sec_heterogeneity(res, HF, G)
    json.dump(res, open(OUT / "bs_analysis.json", "w"), indent=1, default=float)
    print("wrote out/bs_analysis.json")


if __name__ == "__main__":
    main()
