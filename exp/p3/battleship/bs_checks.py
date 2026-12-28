"""Additional Battleship checks (Section 5 of the paper). Output: out/bs_checks.json (+ printed summary).

(a) Question-answer residual (contamination via questions). With exact answers, 1[yes] - P(yes) and the realized minus
    expected surprisal, -log P(answer) - h2(P(yes)), are martingale differences under the exact posterior, so their
    means are zero for a player without outside information. Groups with exact answers: reasoning-only players on
    the published boards (a1-a3, H) and on the transformed boards (tA1-tA4, T), the scratchpad programs b1 (H) and
    tB1 (H and T), and the max-information question-asking references with exact answers on H. H - T: paired by source
    board, board bootstrap (B = 10,000, seed 2027), question-weighted means.
(b) Are the humans' off-argmax shots information-seeking? Share of shots at the posterior's most probable tile and
    mean ratio of the chosen shot's expected Shannon information to the largest available, for humans (board
    posterior and translated-answer posterior), Bayes-greedy, the agent without questions, and question-asking
    references; among human off-argmax shots, the share at a maximum-information tile. Captain-cluster CIs for humans.
(c) Session variance (normal approximation from the board/two-way intervals of bs_analysis.json):
    tipping-point sigma_session at which each P lead over the humans loses significance; the equivalence margin
    for the no-question arm once session variance is added; the session SD of the residual from the b1/tB1 pair and
    the H - T residual interval with it.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
B = 10_000
Z95, Z90 = 1.959964, 1.644854


def h2(p):
    p = np.clip(np.asarray(p, float), 1e-300, 1 - 1e-16)
    return -(p * np.log2(p) + (1 - p) * np.log2(1 - p))


def q_stats(df):
    p = df.p_yes.to_numpy(float)
    y = df.answer.to_numpy(float)
    pa = np.where(y == 1, p, 1 - p)
    surpr = -np.log2(np.clip(pa, 1e-300, 1))
    d_yes = y - p
    d_bits = surpr - h2(p)
    return {"n": int(len(df)), "yes_minus_p": float(d_yes.mean()),
            "z_yes": float(d_yes.sum() / math.sqrt((p * (1 - p)).sum())),
            "realized_minus_expected_bits": float(d_bits.mean())}, d_yes, d_bits


def paired_board_boot(dH, dT, seed=2027):
    """dH, dT: DataFrames with columns source, v (per-question values). Question-weighted mean difference H - T."""
    boards = sorted(set(dH.source) & set(dT.source))
    sH = dH.groupby("source").v.agg(["sum", "count"]).reindex(boards)
    sT = dT.groupby("source").v.agg(["sum", "count"]).reindex(boards)
    est = sH["sum"].sum() / sH["count"].sum() - sT["sum"].sum() / sT["count"].sum()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(boards), (B, len(boards)))
    w = np.zeros((B, len(boards)))
    for j in range(len(boards)):
        w[:, j] = (idx == j).sum(1)
    bh = (w @ sH["sum"].to_numpy()) / (w @ sH["count"].to_numpy())
    bt = (w @ sT["sum"].to_numpy()) / (w @ sT["count"].to_numpy())
    bs = bh - bt
    return {"est": float(est), "lo": float(np.percentile(bs, 2.5)), "hi": float(np.percentile(bs, 97.5)),
            "p_two_sided": float(min(1, 2 * min((bs >= 0).mean(), (bs <= 0).mean()))), "n_boards": len(boards)}


def sec_questions():
    aq = pd.read_csv(OUT / "ai_questions.csv")
    rq = pd.read_csv(OUT / "ref_nq_questions.csv")
    groups = {
        "A/H (a1-a3)": aq[(aq.set == "H") & aq.player.isin(["a1", "a2", "a3"])],
        "A/T (tA1-tA4)": aq[(aq.set == "T") & aq.player.isin(["tA1", "tA2", "tA3", "tA4"])],
        "b1 (B, H)": aq[(aq.set == "H") & (aq.player == "b1")],
        "tB1 (B, H)": aq[(aq.set == "H") & (aq.player == "tB1")],
        "tB1 (B, T)": aq[(aq.set == "T") & (aq.player == "tB1")],
    }
    for c in sorted(rq.condition.unique()):
        if "exact" in c:
            groups[f"{c} (H)"] = rq[(rq.condition == c) & (rq.set == "H")]
    res = {}
    vals = {}
    for k, df in groups.items():
        if len(df) == 0:
            continue
        s, dy, db = q_stats(df)
        res[k] = s
        vals[k] = (df.source.to_numpy(), dy, db)
    hk, tk = "A/H (a1-a3)", "A/T (tA1-tA4)"
    res["H_minus_T"] = {}
    for j, name in ((1, "yes_minus_p"), (2, "realized_minus_expected_bits")):
        dH = pd.DataFrame({"source": vals[hk][0], "v": vals[hk][j]})
        dT = pd.DataFrame({"source": vals[tk][0], "v": vals[tk][j]})
        res["H_minus_T"][name] = paired_board_boot(dH, dT)
    return res


def _shot_summary(df, pc, pm, ec, em, cluster=None, seed=2027):
    at_max = (df[pc].to_numpy() >= df[pm].to_numpy() - 1e-12)
    ratio = np.where(df[em].to_numpy() > 0, df[ec].to_numpy() / df[em].to_numpy(), 1.0)
    out = {"n_shots": int(len(df)), "argmax_share": float(at_max.mean()), "eig_ratio": float(ratio.mean())}
    off = ~at_max
    out["off_argmax_at_max_info"] = float((df[ec].to_numpy()[off] >= df[em].to_numpy()[off] - 1e-9).mean()) if off.any() else None
    out["off_argmax_eig_ratio"] = float(ratio[off].mean()) if off.any() else None
    if cluster is not None:
        rng = np.random.default_rng(seed)
        cl = pd.Series(cluster)
        ids = cl.unique()
        grp = {c: np.flatnonzero(cl.to_numpy() == c) for c in ids}
        bs_a, bs_r = np.empty(2000), np.empty(2000)
        for b in range(2000):
            ix = np.concatenate([grp[c] for c in rng.choice(ids, len(ids))])
            bs_a[b], bs_r[b] = at_max[ix].mean(), ratio[ix].mean()
        out["argmax_share_ci"] = [float(np.percentile(bs_a, 2.5)), float(np.percentile(bs_a, 97.5))]
        out["eig_ratio_ci"] = [float(np.percentile(bs_r, 2.5)), float(np.percentile(bs_r, 97.5))]
    return out


def sec_shots():
    hm = pd.read_csv(OUT / "human_moves.csv")
    hf = pd.read_csv(OUT / "answers" / "human_full_moves_eps0.075.csv")
    am = pd.read_csv(OUT / "ai_moves.csv")
    rm = pd.read_csv(OUT / "ref_nq_moves.csv")
    res = {
        "humans, translated-answer posterior": _shot_summary(hf, "p_chosen_full", "p_max_full", "eig_chosen_full",
                                                             "eig_max_full", hf.captain.to_numpy()),
        "humans, board posterior": _shot_summary(hm, "p_chosen", "p_max", "eig_chosen", "eig_max", hm.captain.to_numpy()),
    }
    for c in sorted(rm.condition.unique()):
        d = rm[(rm.condition == c) & (rm.set == "H")]
        if len(d):
            res[f"{c} (H)"] = _shot_summary(d, "p_chosen_full", "p_max_full", "eig_chosen_full", "eig_max_full")
    for (cond, st), d in am.groupby(["condition", "set"]):
        res[f"{cond}/{st}"] = _shot_summary(d, "p_chosen_full", "p_max_full", "eig_chosen_full", "eig_max_full")
    return res


def _se(lo, hi, z):
    return (hi - lo) / (2 * z)


def sec_session():
    A = json.load(open(OUT / "bs_analysis.json"))
    sig = A["session_sd_B"]["sigma_session_est"]
    res = {"sigma_session_est": sig, "method": "normal approximation; session variance sigma^2/k added for k sessions"}
    tip = {}
    for arm, k in (("AI-A", 4), ("AI-B", 1)):
        d = A["h_set_P"][arm]["P_minus_humans_two_way"]
        se = _se(d["lo"], d["hi"], Z95)
        s2 = ((d["est"] / Z95) ** 2 - se ** 2) * k
        tip[arm] = {"k_sessions": k, "est": d["est"], "two_way_ci": [d["lo"], d["hi"]],
                    "tipping_sigma": float(math.sqrt(s2)) if s2 > 0 else 0.0,
                    "ci_at_sigma_est": [d["est"] - Z95 * math.sqrt(se ** 2 + sig ** 2 / k),
                                        d["est"] + Z95 * math.sqrt(se ** 2 + sig ** 2 / k)]}
    res["P_lead_tipping_point"] = tip
    eq = {}
    for g, k in (("AI-A/N", 2), ("AI-B/N", 1)):
        m = A["d_f_human_vs_agent"]["agent_minus_human"][g]
        lo90, hi90 = m["diff_two-way_90"]
        est = m["diff_two-way"]["est"]
        se = _se(lo90, hi90, Z90)
        sd = math.sqrt(se ** 2 + sig ** 2 / k)
        ci90 = [est - Z90 * sd, est + Z90 * sd]
        eq[g] = {"k_sessions": k, "est": est, "two_way_90": [lo90, hi90], "with_session_90": ci90,
                 "equivalence_margin_with_session": max(abs(ci90[0]), abs(ci90[1])),
                 "TOST_0.2_with_session": bool(ci90[0] > -0.2 and ci90[1] < 0.2)}
    res["N_equivalence"] = eq
    # residual session SD from the replicated scratchpad cell (b1 vs tB1 on H, same boards, same condition)
    r = A["d_e_paired_agent_contrasts"]["AI-B/H - AI-Bss/H"]["luck_full"]
    se_r = _se(r["lo"], r["hi"], Z95)
    s2r = max(0.0, (r["est"] ** 2 - se_r ** 2) / 2)
    sr = math.sqrt(s2r)
    c = A["g_contamination"]["reasoning_only_T_vs_H"]["luck_full"]["diff_H_minus_T"]
    se_c = _se(c["lo"], c["hi"], Z95)
    nT = len(A["g_contamination"]["tA_players"])
    sd = math.sqrt(se_c ** 2 + s2r * (1 / 3 + 1 / nT))
    res["residual_session"] = {"b1_minus_tB1_residual_H": r, "sigma_residual_session": sr,
                               "H_minus_T_residual_board": c,
                               "H_minus_T_residual_with_session": [c["est"] - Z95 * sd, c["est"] + Z95 * sd]}
    return res


def main():
    res = {"questions_residual": sec_questions(), "shots_argmax_eig": sec_shots(), "session": sec_session()}
    json.dump(res, open(OUT / "bs_checks.json", "w"), indent=1)
    print(json.dumps(res["questions_residual"], indent=1))
    for k, v in res["shots_argmax_eig"].items():
        print(f"{k:45s} n={v['n_shots']:5d} argmax {v['argmax_share']:.3f} eig_ratio {v['eig_ratio']:.3f} "
              f"off-argmax at max-info {v['off_argmax_at_max_info']}")
    print(json.dumps(res["session"], indent=1))


if __name__ == "__main__":
    main()
