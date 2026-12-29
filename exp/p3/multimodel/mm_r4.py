#!/usr/bin/env python3
"""Round-4 re-analysis of the multi-model section (P3 Battleship, Section 5).  Writes out/r4_summary.json, out/r4_tables.md.

Run after analyze_ai.py --multimodel, session_var.py, analyze_mm.py and power_sim.py.
All intervals: paired board bootstrap with the same board weights as analyze_mm.py (bs_analysis.Boot, seed 2027).

(M1) answer luck on set P: realised error rates per configuration and session (exact binomial tests against the
     nominal 0.075); per-game regression of control and residual on the number of wrong answers within board
     (board and group fixed effects, number of questions and game position as covariates); luck-adjusted pooled
     control and residual  X_adj = X - beta_X * mean(wrong - 0.075 * questions), beta re-estimated in every replicate.
(M2/M7) all pairwise configuration contrasts in each cell (A/P raw and luck-adjusted, A/T, B/P), Holm across the
     family; with session variance (direct A estimate from session_var.py for A, the 0.20 plug-in for B).
(M4) effort (low vs medium, same harness) and harness (earlier subagent vs new, medium) on P and T, with TOST at +-0.2.
(M5) acquisition vs conversion per model against the reference with the same channel (noisy on P, exact on T):
     acquisition shortfall Gamma_ref - Gamma*_conv, conversion gap Gamma*_conv - Gamma = deficit - residual,
     greedy-hit deficit (luck-free conversion); between-model contrasts of each component.
(M7) contamination: luck-adjusted residual P - T per model and pooled, 90% CIs, TOST at +-0.1 / largest excluded effect.
(M8) parallel shot requests (identified in the transcripts) excluded: change in Gamma, deficit, eps_conv per group.
(M3) Section-4 statements re-run with the direct A estimate of the session SD.
"""
import itertools, json, math, os, re, sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
BS = HERE.parent / "battleship"
sys.path.insert(0, str(BS))
sys.path.insert(0, str(HERE))
os.chdir(BS)
import analyze_ai as AI       # noqa: E402
import bs_analysis as BA      # noqa: E402

OUT = HERE / "out"
OLD = "opus-5.5 (subagent)"
EPS = 0.075
CONFIGS = ["haiku-4.5", "haiku-5.5", "sonnet-5.6", "opus-5.6", "opus-5.5-low", "opus-5.5-med", OLD]
THINK = ["haiku-5.5", "sonnet-5.6", "opus-5.6", "opus-5.5-low", "opus-5.5-med", OLD]
SHOW = {"haiku-4.5": "Haiku 4.5", "haiku-5.5": "Haiku 5.5", "sonnet-5.6": "Sonnet 5.6", "opus-5.6": "Opus 5.6",
        "opus-5.5-low": "Opus 5.5 low", "opus-5.5-med": "Opus 5.5 medium", OLD: "Opus 5.5 medium (earlier harness)",
        "opus-5.5": "Opus 5.5 medium (harness check, 5 games)"}
NB = BA.NB
SV = json.load(open(OUT / "session_var.json"))
SIG_A = SV["sigma_A"]["upper95"]
SIG_A_EST = SV["sigma_A"]["est"]
SIG_A_ALL = SV["fits"]["thinking_all_PT"]["Gamma"]["sigma_session_upper95"]   # incl. the earlier-harness opus sessions
SIG_B = json.load(open(BS / "out" / "bs_analysis.json"))["session_sd_B"]["sigma_session_est"]
AIS = json.load(open(BS / "out" / "ai_summary.json"))
REF_P = AIS["groups"]["REF-qa_noisy_info/H"]["pooled"]["Gamma"]["est"]
REF_T = AIS["groups"]["REF-qa_exact_info/H"]["pooled"]["Gamma"]["est"]
Z90 = stats.norm.ppf(0.95)


def gname(lab, arm, st):
    return f"AI-{arm}/{st}" if lab == OLD else f"AI-{arm}[{lab}]/{st}"


def label_of(cond):
    if "[" in cond:
        return cond[cond.index("[") + 1:-1]
    return OLD if cond in ("AI-A", "AI-B") else None


def ci(a, est):
    d = BA.ci(a, est)
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    d["lo90"], d["hi90"] = float(np.percentile(a, 5)), float(np.percentile(a, 95))
    d["p_two_sided"] = max(d["p_two_sided"], 1.0 / NB)
    return d


def holm(ps):
    ps = np.asarray(ps, float); m = len(ps); o = np.argsort(ps)
    adj = np.empty(m); run = 0.0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (m - r) * ps[i])); adj[i] = run
    return adj


def tost(d, margin):
    return {"margin": margin, "equivalent": bool(d["lo90"] > -margin and d["hi90"] < margin),
            "largest_excluded": float(max(abs(d["lo90"]), abs(d["hi90"])))}


# ------------------------------------------------------------------------------------------------ data
def load():
    M = pd.read_csv(OUT / "ai_moves.csv"); G = pd.read_csv(OUT / "ai_games.csv")
    M = M.merge(G[["player", "game", "s0"]], on=["player", "game"], how="left")
    M["_s0"], M["_n"] = M.s0, 1
    for D in (M, G):
        D["grp"] = D.condition + "/" + D.set
        D["label"] = D.condition.map(label_of)
        D["arm"] = D.condition.str[3]
    r = M.groupby(["player", "game"]).agg(h=("is_hit", "sum"), pf=("p_chosen_full", "sum")).reset_index()
    G = G.merge(r, on=["player", "game"], how="left")
    G["resid"] = np.log2(G.h / G.pf)
    return M, G


def wrong_answers(G):
    """Per game on set P: questions asked (all, unique), wrong answers (all, unique) from the referee log."""
    players = set(G[G.set == "P"].player)
    rec = {}
    for line in open(BS / "data" / "ai_games.jsonl"):
        e = json.loads(line)
        if e.get("kind") != "question" or not e.get("valid") or e["player"] not in players or not e["game"].startswith("p"):
            continue
        q = e["q"]
        key = (q.get("kind"), str(q.get("ship", "")).lower(), tuple(sorted(t.upper() for t in q.get("tiles", []) or [])),
               q.get("length"))
        d = rec.setdefault((e["player"], e["game"]), {"asked": 0, "wrong": 0, "u": {}})
        w = e["answer"] != e["truth"]
        d["asked"] += 1; d["wrong"] += int(w)
        d["u"].setdefault(key, w)
    rows = [{"player": p, "game": g, "asked": d["asked"], "wrong": d["wrong"], "asked_u": len(d["u"]),
             "wrong_u": int(sum(d["u"].values()))} for (p, g), d in rec.items()]
    W = pd.DataFrame(rows)
    G = G.merge(W, on=["player", "game"], how="left")
    for c in ("asked", "wrong", "asked_u", "wrong_u"):
        G[c] = G[c].fillna(0).astype(int)
    return G


def positions(G):
    sess = {json.loads(l)["player"]: json.loads(l)["games"] for l in open(HERE / "sessions.jsonl")}
    pos = []
    for p, g in zip(G.player, G.game):
        if p in sess and g in sess[p]:
            pos.append(sess[p].index(g) + 1)
        else:
            pos.append(np.nan)
    G["pos"] = pos
    # earlier subagent sessions: games were played in the listed (numerical) order
    m = G.pos.isna()
    G.loc[m, "pos"] = G[m].groupby("player").game.rank(method="first")
    return G


# ------------------------------------------------------------------------------------------------ main
def main():
    M, G = load()
    G = wrong_answers(G)
    G = positions(G)
    HF, Hg = BA.load_humans(); Hc, caps = BA.cell_array(HF)
    boot = BA.Boot(len(caps))
    VB = boot.VB                                      # (NB, 18) board weights shared by every group
    BIDX = {b: i for i, b in enumerate(BA.BOARDS)}
    bh, eh = boot.human(Hc, "two-way"), BA.est_h(Hc)
    groups = sorted(g for g in G.grp.unique() if label_of(g.split("/")[0]) and g.split("/")[1] in ("P", "T"))
    Ab = {g: BA.board_array(M[M.grp == g]) for g in groups}
    est = {g: BA.est_a(Ab[g]) for g in groups}
    bt = {g: boot.agent(Ab[g]) for g in groups}
    nses = {g: G[G.grp == g].player.nunique() for g in groups}
    res = {"sigma_A_upper95": SIG_A, "sigma_A_est": SIG_A_EST, "sigma_B_plugin": SIG_B, "REF_P": REF_P, "REF_T": REF_T}

    # ---------------------------------------------------------------- (M1) realised error rates
    er = {}
    P = G[G.set == "P"]
    for g in sorted(P.grp.unique()):
        if not label_of(g.split("/")[0]):
            continue
        sub = P[P.grp == g]
        k, n = int(sub.wrong.sum()), int(sub.asked.sum())
        ku, nu = int(sub.wrong_u.sum()), int(sub.asked_u.sum())
        d = {"label": label_of(g.split("/")[0]), "arm": g[3], "wrong": k, "asked": n, "wrong_unique": ku, "asked_unique": nu,
             "games": int(len(sub)), "wrong_per_game": k / len(sub), "excess_wrong_per_game": float((sub.wrong_u - EPS * sub.asked_u).mean())}
        if n:
            bt_ = stats.binomtest(k, n, EPS); c = bt_.proportion_ci(method="exact")
            d.update(rate=k / n, ci=[c.low, c.high], p_binom=bt_.pvalue)
        d["sessions"] = {}
        for pl, s2 in sub.groupby("player"):
            kk, nn = int(s2.wrong.sum()), int(s2.asked.sum())
            if nn:
                b2 = stats.binomtest(kk, nn, EPS)
                d["sessions"][pl] = {"wrong": kk, "asked": nn, "rate": kk / nn, "p_binom": b2.pvalue}
        er[g] = d
    allk = sum(v["wrong"] for v in er.values()); alln = sum(v["asked"] for v in er.values())
    res["error_rates"] = er
    res["error_rate_overall"] = {"wrong": allk, "asked": alln, "rate": allk / alln}

    # ---------------------------------------------------------------- (M1) per-game regression on wrong answers (within board)
    R = G[(G.set == "P") & G.label.notna() & (G.label != "opus-5.5")].reset_index(drop=True)   # all P games, A and B
    R["e"] = R.wrong_u - EPS * R.asked_u
    grp_lv = sorted(R.grp.unique()); brd_lv = BA.BOARDS
    Xg = np.column_stack([(R.grp == g).values for g in grp_lv]).astype(float)
    Xb = np.column_stack([(R.source == b).values for b in brd_lv[1:]]).astype(float)
    Xc = np.column_stack([R.wrong_u.values, R.asked_u.values, R.pos.values - R.pos.mean()]).astype(float)
    X = np.column_stack([Xc, Xg, Xb])
    bidx = R.source.map(BIDX).values

    def fit(y, w=None):
        if w is None:
            return np.linalg.lstsq(X, y, rcond=None)[0][:3]
        sw = np.sqrt(w)
        return np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)[0][:3]

    reg = {"games": int(len(R)), "covariates": ["wrong answers (unique questions)", "questions (unique)", "position in session (centred)"],
           "fixed_effects": "board + group (configuration x condition)"}
    slopes = {}
    for yname in ("Gamma", "resid"):
        y = R[yname].values
        b0 = fit(y)
        B_ = np.array([fit(y, VB[i, bidx]) for i in range(NB)])
        slopes[yname] = (b0, B_)
        reg[yname] = {k: ci(B_[:, j], b0[j]) for j, k in enumerate(("per_wrong_answer", "per_question", "per_position"))}
        reg[yname]["mean_by_wrong"] = {int(k): float(v) for k, v in R.groupby(R.wrong_u.clip(upper=4))[yname].mean().items()}
    # Spearman after centring by board (R1's check)
    for yname in ("Gamma", "resid"):
        yc = R[yname] - R.groupby("source")[yname].transform("mean")
        wc = R.wrong_u - R.groupby("source").wrong_u.transform("mean")
        rho, pv = stats.spearmanr(wc, yc)
        reg[yname]["spearman_board_centred"] = {"rho": float(rho), "p": float(pv)}
    res["luck_regression"] = reg

    # luck-adjusted pooled Gamma and residual per P group
    def ebar(g):   # point estimate and bootstrap of mean excess wrong answers per game in group g
        sub = G[G.grp == g]
        e = (sub.wrong_u - EPS * sub.asked_u).values.astype(float)
        bi = sub.source.map(BIDX).values
        W = VB[:, bi]
        return float(e.mean()), (W @ e) / W.sum(1)

    adj = {}
    for g in groups:
        if not g.endswith("/P"):
            continue
        e0, eb = ebar(g)
        d = {"excess_wrong_per_game": e0}
        for yname, key in (("Gamma", "Gamma"), ("resid", "luck_full")):
            b0, B_ = slopes[yname]
            a0 = est[g][key] - b0[0] * e0
            ab = bt[g][key] - B_[:, 0] * eb
            d[key + "_raw"] = ci(bt[g][key], est[g][key])
            d[key + "_adj"] = ci(ab, a0)
            d["_" + key] = ab
        adj[g] = d
    res["luck_adjusted"] = {g: {k: v for k, v in d.items() if not k.startswith("_")} for g, d in adj.items()}

    # ---------------------------------------------------------------- (M2/M7) pairwise contrasts, Holm across the family
    def arr(g, key, adjusted=False):
        if adjusted:
            return adj[g]["_" + key], adj[g][key + "_adj"]["est"]
        return bt[g][key], est[g][key]

    fam = []
    cells = [("A/P raw", "A", "P", False), ("A/P luck-adjusted", "A", "P", True), ("A/T", "A", "T", False), ("B/P", "B", "P", False)]
    for cname, arm, st, ad in cells:
        labs = [l for l in CONFIGS if gname(l, arm, st) in Ab]
        for a, b in itertools.combinations(labs, 2):
            ga, gb = gname(a, arm, st), gname(b, arm, st)
            xa, ea = arr(ga, "Gamma", ad); xb, eb_ = arr(gb, "Gamma", ad)
            d = ci(xa - xb, ea - eb_)
            sig = SIG_A if arm == "A" else SIG_B
            sd = sig * math.sqrt(1 / nses[ga] + 1 / nses[gb])
            nz = boot.rng.normal(0, sd, NB)
            d_sv = ci(xa - xb + nz, ea - eb_)
            fam.append({"cell": cname, "a": a, "b": b, "diff": d, "with_session_var": d_sv, "session_sd_of_diff": sd})
    for primary in ("A/P luck-adjusted", "A/P raw"):
        sel = [i for i, f in enumerate(fam) if f["cell"] in (primary, "A/T", "B/P")]
        for key in ("diff", "with_session_var"):
            h = holm([fam[i][key]["p_two_sided"] for i in sel])
            for i, hv in zip(sel, h):
                fam[i].setdefault("holm", {})[f"{key}|family:{primary}"] = float(hv)
    res["pairwise"] = fam
    res["pairwise_family_size"] = {p: sum(f["cell"] in (p, "A/T", "B/P") for f in fam) for p in ("A/P luck-adjusted", "A/P raw")}
    # noise argument: SD of a difference of two 4-session A arms
    res["sd_diff_two_4session_arms"] = {"plugin_0.20": SIG_B * math.sqrt(2 / 4), "sigma_A_upper95": SIG_A * math.sqrt(2 / 4),
                                        "sigma_A_est": SIG_A_EST * math.sqrt(2 / 4)}
    # Haiku 4.5 -> Haiku 5.5 step
    for cname, arm, st, ad in cells:
        ga, gb = gname("haiku-5.5", arm, st), gname("haiku-4.5", arm, st)
        if ga in Ab and gb in Ab:
            xa, ea = arr(ga, "Gamma", ad); xb, eb_ = arr(gb, "Gamma", ad)
            res.setdefault("haiku_step", {})[cname] = ci(xa - xb, ea - eb_)

    # ---------------------------------------------------------------- (M4) effort and harness
    def contrast(ga, gb, key="Gamma", adjusted=False, margin=0.2):
        xa, ea = arr(ga, key, adjusted); xb, eb_ = arr(gb, key, adjusted)
        d = ci(xa - xb, ea - eb_)
        armA = ga[3] == "A" and gb[3] == "A"
        sig = SIG_A if armA else SIG_B
        sd = sig * math.sqrt(1 / nses[ga] + 1 / nses[gb])
        d_sv = ci(xa - xb + boot.rng.normal(0, sd, NB), ea - eb_)
        return {"a": ga, "b": gb, "diff": d, "with_session_var": d_sv, "tost": tost(d, margin), "tost_session_var": tost(d_sv, margin),
                "session_sd_of_diff": sd}

    eff = {}
    for st in ("P", "T"):
        eff[f"effort_medium_minus_low_{st}"] = contrast(gname("opus-5.5-med", "A", st), gname("opus-5.5-low", "A", st))
        eff[f"harness_new_minus_old_medium_{st}"] = contrast(gname("opus-5.5-med", "A", st), gname(OLD, "A", st))
        eff[f"confounded_low_new_minus_medium_old_{st}"] = contrast(gname("opus-5.5-low", "A", st), gname(OLD, "A", st))
    eff["effort_medium_minus_low_P_luck_adjusted"] = contrast(gname("opus-5.5-med", "A", "P"), gname("opus-5.5-low", "A", "P"), adjusted=True)
    eff["harness_new_minus_old_medium_P_luck_adjusted"] = contrast(gname("opus-5.5-med", "A", "P"), gname(OLD, "A", "P"), adjusted=True)
    # replicate on p01-p05: harness check session m6pA1 vs m7pA1 (same model, effort, harness)
    if gname("opus-5.5", "A", "P") in Ab:
        g6 = gname("opus-5.5", "A", "P")
        sub7 = M[(M.player == "m7pA1")]
        A7 = BA.board_array(sub7); e7 = BA.est_a(A7); b7 = boot.agent(A7)
        have = (Ab[g6][:, 0] > 0)
        e6 = est[g6]; b6 = bt[g6]
        eff["replicate_m6pA1_minus_m7pA1"] = {"diff": ci(b6["Gamma"] - b7["Gamma"], e6["Gamma"] - e7["Gamma"]),
                                              "resid_diff": ci(b6["luck_full"] - b7["luck_full"], e6["luck_full"] - e7["luck_full"]),
                                              "boards": int(have.sum()), "Gamma_m6": e6["Gamma"], "Gamma_m7pA1": e7["Gamma"],
                                              "eps_conv_m6": e6["eps_conv_full"], "eps_conv_m7pA1": e7["eps_conv_full"]}
    res["effort_harness"] = eff

    # ---------------------------------------------------------------- (M5) acquisition vs conversion against the reference
    RM = pd.read_csv(BS / "out" / "ref_nq_moves.csv")
    s0b = G.groupby("source").s0.first()
    RM["_s0"] = RM.source.map(s0b); RM["_n"] = 1
    RM = RM[RM.set == "H"]
    refA = {"P": BA.board_array(RM[RM.condition == "REF-qa_noisy_info"]), "T": BA.board_array(RM[RM.condition == "REF-qa_exact_info"])}
    refE = {k: BA.est_a(v) for k, v in refA.items()}; refB = {k: boot.agent(v) for k, v in refA.items()}
    res["reference_check"] = {"P": refE["P"]["Gamma"], "T": refE["T"]["Gamma"], "REF_P_ai_summary": REF_P, "REF_T_ai_summary": REF_T}
    ac = {}
    for g in groups:
        lab = label_of(g.split("/")[0]); st = g[-1]
        if lab is None:
            continue
        e, b = est[g], bt[g]
        def comp(e):
            return {"Gamma": e["Gamma"], "Gamma_conv_star": e["Gamma_conv_star_full"],
                    "deficit": -e["conv_loss_full"], "residual": e["luck_full"],
                    "conv_gap": e["Gamma_conv_star_full"] - e["Gamma"], "eps_conv": e["eps_conv_full"]}
        c0 = comp(e)
        cb = {"Gamma_conv_star": b["Gamma_conv_star_full"], "deficit": -b["conv_loss_full"], "residual": b["luck_full"],
              "conv_gap": b["Gamma_conv_star_full"] - b["Gamma"], "eps_conv": b["eps_conv_full"], "Gamma": b["Gamma"]}
        d = {k: ci(cb[k], c0[k]) for k in cb}
        d["acq_shortfall_vs_ref"] = ci(refB[st]["Gamma"] - b["Gamma_conv_star_full"], refE[st]["Gamma"] - e["Gamma_conv_star_full"])
        d["total_shortfall_vs_ref"] = ci(refB[st]["Gamma"] - b["Gamma"], refE[st]["Gamma"] - e["Gamma"])
        d["eps_conv_deficit_only"] = float((c0["Gamma_conv_star"] - c0["deficit"]) / c0["Gamma_conv_star"])
        if g in adj:
            d["conv_gap_luck_adjusted"] = ci(cb["Gamma_conv_star"] - adj[g]["_Gamma"], c0["Gamma_conv_star"] - adj[g]["Gamma_adj"]["est"])
        ac[g] = d
    # between-model contrasts of the components (thinking configurations, A cells)
    acc = []
    for st in ("P", "T"):
        labs = [l for l in THINK if gname(l, "A", st) in Ab]
        for a, b_ in itertools.combinations(labs, 2):
            ga, gb = gname(a, "A", st), gname(b_, "A", st)
            row = {"set": st, "a": a, "b": b_}
            for k, kk in (("Gamma_conv_star", "Gamma_conv_star_full"),):
                row["d_Gamma_conv_star"] = ci(bt[ga][kk] - bt[gb][kk], est[ga][kk] - est[gb][kk])
            row["d_deficit"] = ci(-bt[ga]["conv_loss_full"] + bt[gb]["conv_loss_full"], -est[ga]["conv_loss_full"] + est[gb]["conv_loss_full"])
            gap = lambda e: e["Gamma_conv_star_full"] - e["Gamma"]
            row["d_conv_gap"] = ci(gap(bt[ga]) - gap(bt[gb]), gap(est[ga]) - gap(est[gb]))
            row["d_Gamma"] = ci(bt[ga]["Gamma"] - bt[gb]["Gamma"], est[ga]["Gamma"] - est[gb]["Gamma"])
            acc.append(row)
    sd = {}
    for st in ("P", "T"):
        labs = [gname(l, "A", st) for l in THINK if gname(l, "A", st) in ac]
        sd[st] = {k: float(np.std([ac[g][k]["est"] for g in labs], ddof=1)) for k in ("Gamma", "Gamma_conv_star", "deficit", "conv_gap")}
        sd[st]["range_Gamma_conv_star"] = [min(ac[g]["Gamma_conv_star"]["est"] for g in labs), max(ac[g]["Gamma_conv_star"]["est"] for g in labs)]
        sd[st]["range_conv_gap"] = [min(ac[g]["conv_gap"]["est"] for g in labs), max(ac[g]["conv_gap"]["est"] for g in labs)]
    res["acq_conv"] = ac
    res["acq_conv_contrasts"] = acc
    res["acq_conv_spread"] = sd

    # ---------------------------------------------------------------- (M7) contamination with luck adjustment
    con = {}
    pooled_list = []
    for lab in CONFIGS:
        gp, gt = gname(lab, "A", "P"), gname(lab, "A", "T")
        if gp not in Ab or gt not in Ab:
            continue
        raw = ci(bt[gp]["luck_full"] - bt[gt]["luck_full"], est[gp]["luck_full"] - est[gt]["luck_full"])
        xa = adj[gp]["_luck_full"]; ea = adj[gp]["luck_full_adj"]["est"]
        ad = ci(xa - bt[gt]["luck_full"], ea - est[gt]["luck_full"])
        con[lab] = {"raw": raw, "adjusted": ad, "tost_0.1_adjusted": tost(ad, 0.1), "tost_0.2_adjusted": tost(ad, 0.2),
                    "excess_wrong_per_game_P": adj[gp]["excess_wrong_per_game"],
                    "questions_per_game_P": float(G[G.grp == gp].asked.mean())}
        if lab in THINK:
            pooled_list.append((xa - bt[gt]["luck_full"], ea - est[gt]["luck_full"]))
    labs_c = [l for l in con]
    hc_ = holm([con[l]["adjusted"]["p_two_sided"] for l in labs_c])
    hr_ = holm([con[l]["raw"]["p_two_sided"] for l in labs_c])
    for l, a_, b_ in zip(labs_c, hc_, hr_):
        con[l]["holm_adjusted"] = float(a_); con[l]["holm_raw"] = float(b_)
    pb = np.mean([x for x, _ in pooled_list], 0); pe = float(np.mean([e for _, e in pooled_list]))
    con["pooled_thinking_adjusted"] = {"diff": ci(pb, pe), "configs": len(pooled_list), "tost_0.1": tost(ci(pb, pe), 0.1)}
    # power: minimal detectable shift (80% power, two-sided 5%) from each test's own SE; planted-knowledge share
    # beta that produces it (linear interpolation of the simulated mean shift, power_sim.py)
    ps = json.load(open(OUT / "power_sim.json"))["per_beta"]
    bet = [0.0] + [float(b) for b in ps if float(b) > 0]
    shf = [0.0] + [ps[b]["mean_shift"] for b in ps if float(b) > 0]
    for lab, d in con.items():
        x = d["adjusted"] if "adjusted" in d else d["diff"]
        se = (x["hi"] - x["lo"]) / (2 * 1.96)
        mde = (1.96 + 0.8416) * se
        d["power"] = {"se": se, "mde80": mde, "beta_at_mde80": float(np.interp(mde, shf, bet))}
    con["power_sim"] = {b: {k: ps[b][k] for k in ("mean_shift", "detection_rate_95", "oracle_share") if k in ps[b]} for b in ps}
    res["contamination"] = con

    # ---------------------------------------------------------------- (M8) parallel shot requests
    SHOT_RE = re.compile(r'\\*"game\\*"\s*:\s*\\*"([a-z]\d\d)\\*"\s*,\s*\\*"tile\\*"\s*:\s*\\*"([A-Ha-h][1-8])')
    meta = json.load(open(HERE / "transcripts" / "sessions.json"))["sessions"]
    par = set()
    for labl, m in meta.items():
        if m["condition"] != "A":
            continue
        for line in open(HERE / "transcripts" / f"{labl}.jsonl"):
            r = json.loads(line)
            shots = []
            for tc in r.get("tool_calls", []):
                if "/shot" in tc["arguments"]:
                    shots += [(g, t.upper()) for g, t in SHOT_RE.findall(tc["arguments"])]
            for g, t in shots[1:]:
                par.add((m["player"], g, t))
    M["_par"] = [(a, b, c) in par for a, b, c in zip(M.player, M.game, M.tile)]
    pr = {"n_identified": len(par), "matched": int(M._par.sum()), "groups": {}}
    for g in groups:
        if g[3] != "A":
            continue
        sub = M[M.grp == g]
        if sub._par.sum() == 0:
            pr["groups"][g] = {"n_shots": int(len(sub)), "n_parallel": 0}
            continue
        e0 = BA.est_a(BA.board_array(sub)); e1 = BA.est_a(BA.board_array(sub[~sub._par]))
        pr["groups"][g] = {"n_shots": int(len(sub)), "n_parallel": int(sub._par.sum()),
                           "Gamma": [e0["Gamma"], e1["Gamma"]], "deficit": [-e0["conv_loss_full"], -e1["conv_loss_full"]],
                           "eps_conv": [e0["eps_conv_full"], e1["eps_conv_full"]], "residual": [e0["luck_full"], e1["luck_full"]]}
    res["parallel_shots"] = pr

    # ---------------------------------------------------------------- (M3) Section-4 statements with the direct A estimate
    A4 = json.load(open(BS / "out" / "bs_analysis.json"))
    s4 = {}
    for sig_name, sig in (("sigma_A_upper95", SIG_A), ("sigma_A_all_upper95", SIG_A_ALL), ("sigma_A_est", SIG_A_EST),
                          ("plugin_0.20", SIG_B)):
        d = A4["h_set_P"]["AI-A"]["P_minus_humans_two_way"]
        se = (d["hi"] - d["lo"]) / (2 * 1.96)
        sdv = math.sqrt(se ** 2 + sig ** 2 / 4)
        s4.setdefault("P_A_lead", {})[sig_name] = [d["est"] - 1.96 * sdv, d["est"] + 1.96 * sdv]
        q = A4["d_f_human_vs_agent"]["agent_minus_human"]["AI-A/Q"]["diff_two-way"]
        nq = len([p for p in AI.CONDITION if p.startswith("qA")])
        se = (q["hi"] - q["lo"]) / (2 * 1.96); sdv = math.sqrt(se ** 2 + sig ** 2 / nq)
        s4.setdefault("Q_A_lead", {})[sig_name] = [q["est"] - 1.96 * sdv, q["est"] + 1.96 * sdv]
        m = A4["d_f_human_vs_agent"]["agent_minus_human"]["AI-A/N"]
        lo90, hi90 = m["diff_two-way_90"]; e_ = m["diff_two-way"]["est"]
        se = (hi90 - lo90) / (2 * Z90); sdv = math.sqrt(se ** 2 + sig ** 2 / 2)
        c90 = [e_ - Z90 * sdv, e_ + Z90 * sdv]
        s4.setdefault("N_A_equivalence_90", {})[sig_name] = {"ci90": c90, "largest_excluded": max(abs(c90[0]), abs(c90[1]))}
    s4["P_A_lead_two_way"] = A4["h_set_P"]["AI-A"]["P_minus_humans_two_way"]
    s4["Q_A_lead_two_way"] = A4["d_f_human_vs_agent"]["agent_minus_human"]["AI-A/Q"]["diff_two-way"]
    s4["P_A_tipping_sigma"] = json.load(open(BS / "out" / "bs_checks.json"))["session"]["P_lead_tipping_point"]["AI-A"]["tipping_sigma"]
    res["section4_with_sigma_A"] = s4

    # ---------------------------------------------------------------- humans contrasts with sigma_A (A cells)
    hc = {}
    for g in groups:
        if not g.endswith("/P"):
            continue
        sig = SIG_A if g[3] == "A" else SIG_B
        nz = boot.rng.normal(0, sig / math.sqrt(nses[g]), NB)
        hc[g] = {"diff": ci(bt[g]["Gamma"] - bh["Gamma"], est[g]["Gamma"] - eh["Gamma"]),
                 "with_session_var": ci(bt[g]["Gamma"] - bh["Gamma"] + nz, est[g]["Gamma"] - eh["Gamma"]),
                 "luck_adjusted": ci(adj[g]["_Gamma"] - bh["Gamma"], adj[g]["Gamma_adj"]["est"] - eh["Gamma"]),
                 "sigma": sig, "sessions": int(nses[g])}
    res["minus_humans"] = hc

    json.dump(res, open(OUT / "r4_summary.json", "w"), indent=1, default=float)
    tables(res)


def f(d, p=2):
    return f"{d['est']:+.{p}f} [{d['lo']:+.{p}f}, {d['hi']:+.{p}f}]"


def tables(res):
    L = ["# Round-4 re-analysis of Section 5 (generated by mm_r4.py)", "",
         f"sigma_A (REML, thinking A sessions in the new harness, P+T): est {res['sigma_A_est']:.3f}, 95% UL {res['sigma_A_upper95']:.3f}; "
         f"B plug-in {res['sigma_B_plugin']:.3f}", "", "## M1 realised answer-error rates on P", "",
         "| group | wrong/asked | rate [exact 95% CI] | binom p vs 0.075 | excess wrong/game | per-session rates |", "|---|---|---|---|---|---|"]
    for g, d in res["error_rates"].items():
        if d["asked"]:
            ss = "; ".join(f"{k} {v['wrong']}/{v['asked']}" for k, v in d["sessions"].items())
            L.append(f"| {g} | {d['wrong']}/{d['asked']} | {100*d['rate']:.1f}% [{100*d['ci'][0]:.1f}, {100*d['ci'][1]:.1f}] | {d['p_binom']:.3f} | {d['excess_wrong_per_game']:+.2f} | {ss} |")
        else:
            L.append(f"| {g} | 0/0 | – | – | 0 | |")
    r = res["luck_regression"]
    L += ["", f"Regression (n = {r['games']} P games, board + group FE): Gamma per wrong answer {f(r['Gamma']['per_wrong_answer'], 3)}; "
          f"residual per wrong answer {f(r['resid']['per_wrong_answer'], 3)}; residual per position {f(r['resid']['per_position'], 3)}; "
          f"mean residual by wrong answers {r['resid']['mean_by_wrong']}", "",
          "| P group | excess wrong/game | Gamma raw | Gamma luck-adj. | residual raw | residual luck-adj. |", "|---|---|---|---|---|---|"]
    for g, d in res["luck_adjusted"].items():
        L.append(f"| {g} | {d['excess_wrong_per_game']:+.2f} | {f(d['Gamma_raw'])} | {f(d['Gamma_adj'])} | {f(d['luck_full_raw'])} | {f(d['luck_full_adj'])} |")
    L += ["", "## M2/M7 pairwise contrasts (Holm across A/P(adj) + A/T + B/P)", "",
          "| cell | a − b | diff [95% CI] | p | Holm | + session var | Holm (sv) |", "|---|---|---|---|---|---|---|"]
    for x in res["pairwise"]:
        fam = "A/P raw" if x["cell"] == "A/P raw" else "A/P luck-adjusted"
        h = x["holm"].get(f"diff|family:{fam}", float('nan')); hs = x["holm"].get(f"with_session_var|family:{fam}", float('nan'))
        L.append(f"| {x['cell']} | {x['a']} − {x['b']} | {f(x['diff'])} | {x['diff']['p_two_sided']:.4f} | {h:.3f} | {f(x['with_session_var'])} | {hs:.3f} |")
    L += ["", "## M4 effort and harness (TOST margin 0.2 on 90% CIs)", "", "| contrast | diff [95%] | 90% | TOST | + sv 90% | TOST sv |", "|---|---|---|---|---|---|"]
    for k, d in res["effort_harness"].items():
        if "tost" not in d:
            L.append(f"| {k} | {f(d['diff'])} | | | | |"); continue
        L.append(f"| {k} | {f(d['diff'])} | [{d['diff']['lo90']:+.2f}, {d['diff']['hi90']:+.2f}] | {d['tost']['equivalent']} (excl. >{d['tost']['largest_excluded']:.2f}) | "
                 f"[{d['with_session_var']['lo90']:+.2f}, {d['with_session_var']['hi90']:+.2f}] | {d['tost_session_var']['equivalent']} (>{d['tost_session_var']['largest_excluded']:.2f}) |")
    L += ["", "## M5 acquisition vs conversion (reference: noisy on P, exact on T)", "",
          "| group | Gamma | Gamma*_conv | acq. shortfall vs ref | conv. gap | deficit | residual | eps_conv |", "|---|---|---|---|---|---|---|---|"]
    for g, d in res["acq_conv"].items():
        L.append(f"| {g} | {d['Gamma']['est']:.2f} | {f(d['Gamma_conv_star'])} | {f(d['acq_shortfall_vs_ref'])} | {f(d['conv_gap'])} | {f(d['deficit'])} | {f(d['residual'])} | {d['eps_conv']['est']:.2f} |")
    L += ["", f"spread: {json.dumps(res['acq_conv_spread'])}", "", "| set | a − b | ΔGamma | ΔGamma*_conv | Δdeficit | Δconv gap |", "|---|---|---|---|---|---|"]
    for x in res["acq_conv_contrasts"]:
        L.append(f"| {x['set']} | {x['a']} − {x['b']} | {f(x['d_Gamma'])} | {f(x['d_Gamma_conv_star'])} | {f(x['d_deficit'])} | {f(x['d_conv_gap'])} |")
    L += ["", "## M7 contamination (residual P − T)", "", "| model | raw | luck-adjusted | 90% adj | TOST 0.1 |", "|---|---|---|---|---|"]
    for k, d in res["contamination"].items():
        if k == "power_sim":
            L.append(f"| power sim | {json.dumps(d)} | | | |"); continue
        if k == "pooled_thinking_adjusted":
            L.append(f"| pooled thinking ({d['configs']}) | | {f(d['diff'])} | [{d['diff']['lo90']:+.2f}, {d['diff']['hi90']:+.2f}] | {d['tost_0.1']} power {d['power']} |")
        else:
            L.append(f"| {k} | {f(d['raw'])} (p {d['raw']['p_two_sided']:.3f}, Holm {d['holm_raw']:.2f}) | {f(d['adjusted'])} (p {d['adjusted']['p_two_sided']:.3f}, Holm {d['holm_adjusted']:.2f}) | [{d['adjusted']['lo90']:+.2f}, {d['adjusted']['hi90']:+.2f}] | {d['tost_0.1_adjusted']} power {d['power']} |")
    L += ["", "## M8 parallel shots excluded", "", "| group | parallel/shots | Gamma all→excl | deficit | eps_conv |", "|---|---|---|---|---|"]
    for g, d in res["parallel_shots"]["groups"].items():
        if d["n_parallel"]:
            L.append(f"| {g} | {d['n_parallel']}/{d['n_shots']} | {d['Gamma'][0]:.3f}→{d['Gamma'][1]:.3f} | {d['deficit'][0]:.3f}→{d['deficit'][1]:.3f} | {d['eps_conv'][0]:.3f}→{d['eps_conv'][1]:.3f} |")
    L += ["", "## Section 4 with sigma_A", "", "```", json.dumps(res["section4_with_sigma_A"], indent=1), "```", "",
          "## Humans contrasts (P)", "", "| group | diff | + session var | luck-adjusted |", "|---|---|---|---|"]
    for g, d in res["minus_humans"].items():
        L.append(f"| {g} | {f(d['diff'])} | {f(d['with_session_var'])} | {f(d['luck_adjusted'])} |")
    L += ["", "Haiku step (5.5 − 4.5): " + json.dumps({k: f(v) for k, v in res.get("haiku_step", {}).items()})]
    open(OUT / "r4_tables.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
