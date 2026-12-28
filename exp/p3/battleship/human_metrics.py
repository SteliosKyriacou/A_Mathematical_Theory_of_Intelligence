"""Human information-to-control metrics on BattleshipQA (126 complete games, 18 boards x 7 captains-pairs).

Run after parse_humans.py and ref_agents.py.
Outputs: out/human_moves.csv (per shot), out/human_games.csv (per game), out/human_summary.json, out/human_report.md
CIs: cluster bootstrap (B=10,000, seed 2027) over captains (42 participants; captain = pair x role parity);
robustness: over pairs (21).
"""
import json
import math
import os
from multiprocessing import Pool
from pathlib import Path
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import pandas as pd
import bs_core as B
import analysis_common as A

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"


def job(args):
    i, g = args
    steps = []
    for e in g["events"]:
        if e["type"] == "question":
            steps.append(("nlq", None))
        elif e["type"] == "shot":
            steps.append(("shot", B.parse_tile(e["tile"])))
    rows = A.analyze_game(g["cfg"], g["lengths"], steps, seed=10_000 + i)
    for r in rows:
        r.update({"round_id": g["round_id"], "board": g["board"], "pair": g["pair"], "captain": g["captain"]})
    return rows


def main():
    games = [json.loads(l) for l in open(HERE / "data/human_games.jsonl")]
    with Pool(int(os.environ.get("P3_PROCS", "10"))) as p:
        allrows = p.map(job, list(enumerate(games)), chunksize=1)
    moves = pd.DataFrame([r for rows in allrows for r in rows])
    moves.to_csv(OUT / "human_moves.csv", index=False)
    ref = json.load(open(OUT / "ref_summary.json"))
    bc = json.load(open(OUT / "blind_completion.json"))
    grows = []
    for g, rows in zip(games, allrows):
        s = A.game_summary(rows, g["lengths"])
        gh = ref["greedy_hit/per_board"][g["board"]]
        ge = ref["greedy_eig/per_board"][g["board"]]
        s.update({"round_id": g["round_id"], "board": g["board"], "pair": g["pair"], "captain": g["captain"],
                  "round_in_pair": g["round_in_pair"], "n_questions": g["n_questions"],
                  "n_move_timeouts": g["n_move_timeouts"], "lengths": json.dumps(g["lengths"]),
                  "s_star_greedy": gh["precision"], "Gamma_star_greedy": math.log2(gh["precision"] / s["s0"]),
                  "s_greedy_eig": ge["precision"]})
        s["eff_greedy"] = s["Gamma"] / s["Gamma_star_greedy"]
        s["deficit_vs_greedy_bits"] = math.log2(gh["precision"] / s["s"])
        # completion goal G2: all ships sunk within 40 moves; blind value lower bound s0_40
        s["s0_complete40_lb"] = bc[json.dumps(g["lengths"])]["40"]
        grows.append(s)
    G = pd.DataFrame(grows)
    G.to_csv(OUT / "human_games.csv", index=False)

    cl = G.captain.values
    clp = G.pair.values
    cb = A.cluster_bootstrap
    summ = {"n_games": len(G), "n_captains": int(G.captain.nunique()), "n_pairs": int(G.pair.nunique()),
            "total_shots": int(len(moves)), "total_questions": int(G.n_questions.sum())}
    for k in ["won", "precision", "s0", "Gamma", "Gamma_pred", "Gamma_conv_star", "extra_info_term", "conversion_loss",
              "eff_conv", "Gamma_star_greedy", "eff_greedy", "deficit_vs_greedy_bits", "acq_eff", "eig_chosen_mean",
              "eig_max_mean", "frac_argmax_p", "n_shots", "n_questions", "f1", "realized_bits"]:
        summ[k] = cb(G[k].values, cl)
        summ[k + "_pairCI"] = cb(G[k].values, clp)
    summ["shots_to_win_given_won"] = cb(G.loc[G.won == 1, "n_shots"].values, G.loc[G.won == 1, "captain"].values)
    summ["eff_conv_ratio_of_means"] = A.ratio_bootstrap(G.Gamma, G.Gamma_conv_star, cl)
    summ["eff_greedy_ratio_of_means"] = A.ratio_bootstrap(G.Gamma, G.Gamma_star_greedy, cl)
    # per-move calibration: actual hit vs board-state Bayes prediction; by question context and phase
    mcl = moves.captain.values
    summ["moves_hit_rate"] = cb(moves.is_hit.values, mcl)
    summ["moves_p_chosen"] = cb(moves.p_chosen.values, mcl)
    summ["moves_p_max"] = cb(moves.p_max.values, mcl)
    summ["moves_excess_hit"] = cb((moves.is_hit - moves.p_chosen).values, mcl)
    for name, sel in [("after_question", moves.q_since_last_shot > 0), ("no_question", moves.q_since_last_shot == 0),
                      ("hunting", moves.hunting == 1), ("targeting", moves.hunting == 0)]:
        sub = moves[sel]
        summ[f"moves_{name}"] = {"n": int(len(sub)), "hit": cb(sub.is_hit.values, sub.captain.values),
                                 "p_chosen": cb(sub.p_chosen.values, sub.captain.values),
                                 "excess": cb((sub.is_hit - sub.p_chosen).values, sub.captain.values),
                                 "conv_ratio": A.ratio_bootstrap(sub.p_chosen, sub.p_max, sub.captain.values),
                                 "acq_ratio": A.ratio_bootstrap(sub.eig_chosen, sub.eig_max, sub.captain.values),
                                 "frac_argmax": float((sub.rank_p == 1).mean())}
    # shot-pooled decomposition (headline; unbiased w.r.t. the stopping rule), CIs clustered by captain
    s0g = dict(zip(G.round_id, G.s0))
    summ["pooled"] = A.pooled_bootstrap(moves, s0g, "captain")
    summ["pooled_pairCI"] = A.pooled_bootstrap(moves, s0g, "pair")
    # null for the extra-information term on these 18 boards: question-free agents (board luck + IS noise)
    summ["null_excess_same_boards"] = null_excess()
    summ["posterior_exact_frac"] = float(moves.exact.mean())
    summ["posterior_min_ess_IS"] = float(moves.loc[~moves.exact, "ess"].min()) if (~moves.exact).any() else None
    # completion goal G2 (all ships sunk within 40 moves)
    s0c = G.s0_complete40_lb.values
    summ["G2_complete40"] = {"human_s": float(G.won.mean()),
                             "human_s_CI": cb(G.won.values, cl),
                             "greedy_hit_s_same_boards": float(np.mean([ref["greedy_hit/per_board"][b]["won"] for b in G.board])),
                             "greedy_eig_s_same_boards": float(np.mean([ref["greedy_eig/per_board"][b]["won"] for b in G.board])),
                             "random_s_same_boards": float(np.mean([ref["random/per_board"][b]["won"] for b in G.board])),
                             "s0_lb_mean": float(s0c.mean()),
                             "Gamma_upper_est": float(math.log2(G.won.mean() / s0c.mean())),
                             "note": "s0 is a lower bound (greedy tile removal), so Gamma is an upper estimate; "
                                     "the s0-free deficit log2(s*/s) is exact given s*."}
    summ["G2_complete40"]["deficit_vs_greedy_eig_bits"] = math.log2(summ["G2_complete40"]["greedy_eig_s_same_boards"] / G.won.mean())
    # shots-to-k ladder s_k (fraction of games with all ships sunk within k shots)
    lad = {}
    for k in range(12, 41):
        lad[k] = float(np.mean([(r.won == 1) and (r.n_shots <= k) for r in G.itertuples()]))
    summ["ladder_human"] = lad
    summ["ref"] = {k: v for k, v in ref.items() if "per_board" not in k}
    json.dump(summ, open(OUT / "human_summary.json", "w"), indent=1)
    write_report(summ)
    print(open(OUT / "human_report.md").read())


def _null_job(a):
    i, r = a
    rows = A.analyze_game(tuple(r["cfg"]), r["lengths"], [("shot", B.parse_tile(t)) for t in r["shots"]], seed=30_000 + i, n_is=60000)
    return [(r["agent"], r["board"], x["is_hit"], x["p_chosen"], x["p_max"]) for x in rows]


def null_excess():
    """Pooled (hit - p_chosen) for question-free reference agents on the 18 human boards, under the same posterior.
    Any non-zero value here is board-sample luck (+ IS noise), not information from questions."""
    rs = [json.loads(l) for l in open(OUT / "ref_games.jsonl")]
    rs = [r for r in rs if r["board"].startswith("B") and r["agent"] in ("greedy_hit", "random")]
    with Pool(int(os.environ.get("P3_PROCS", "10"))) as p:
        out = p.map(_null_job, list(enumerate(rs)), chunksize=4)
    df = pd.DataFrame([y for o in out for y in o], columns=["agent", "board", "is_hit", "p_chosen", "p_max"])
    res = {}
    for ag, sub in df.groupby("agent"):
        bb = A.cluster_bootstrap((sub.is_hit - sub.p_chosen).values, sub.board.values)
        res[ag] = {"n_shots": int(len(sub)), "hit": float(sub.is_hit.mean()), "p_chosen": float(sub.p_chosen.mean()),
                   "excess": bb, "extra_info_term_bits": float(math.log2(sub.is_hit.mean() / sub.p_chosen.mean()))}
    return res


def fmt(d, p=3):
    return f"{d['est']:.{p}f} [{d['lo']:.{p}f}, {d['hi']:.{p}f}]"


def write_report(S):
    L = ["# BattleshipQA — human information-to-control metrics", "",
         f"{S['n_games']} complete games, {S['n_captains']} captains (participants), {S['n_pairs']} pairs, "
         f"{S['total_shots']} shots, {S['total_questions']} questions. CIs: 95% cluster bootstrap over captains.", "",
         "## Goal G1: hit with each shot — trial-level (per-game ratios; see pooled table for headline)", "",
         "| quantity | value |", "|---|---|"]
    rows = [("s (precision)", "precision"), ("s0 = max_x pi_L(x) (exact)", "s0"), ("Gamma = log2(s/s0) bits", "Gamma"),
            ("Gamma_pred = log2(mean p(chosen)/s0) (board-state Bayes prediction)", "Gamma_pred"),
            ("Gamma*_conv = log2(mean max_x p/s0) (best conversion of own experience)", "Gamma_conv_star"),
            ("extra-information term log2(s/s_pred) (questions etc.)", "extra_info_term"),
            ("conversion loss log2(s_pred/s_conv)", "conversion_loss"),
            ("efficiency eps_conv = Gamma/Gamma*_conv (trial mean)", "eff_conv"),
            ("Gamma* (Bayes-greedy agent, same board)", "Gamma_star_greedy"),
            ("efficiency eps = Gamma/Gamma*_greedy (trial mean)", "eff_greedy"),
            ("control deficit log2(s*_greedy/s) bits/shot", "deficit_vs_greedy_bits"),
            ("acquisition efficiency mean EIG(chosen)/mean max EIG", "acq_eff"),
            ("EIG of chosen shot (bits)", "eig_chosen_mean"), ("max EIG available (bits)", "eig_max_mean"),
            ("fraction of shots at argmax p", "frac_argmax_p"), ("shots per game", "n_shots"),
            ("questions per game", "n_questions"), ("F1 (paper's targeting score)", "f1"), ("all ships sunk (win)", "won")]
    for lab, k in rows:
        L.append(f"| {lab} | {fmt(S[k])} |")
    L.append(f"| **eps_conv ratio of means** (headline; trial-mean ratios are unstable when Gamma* is small) | {fmt(S['eff_conv_ratio_of_means'])} |")
    L.append(f"| **eps_greedy ratio of means** (headline) | {fmt(S['eff_greedy_ratio_of_means'])} |")
    L.append(f"| shots to win (won games) | {fmt(S['shots_to_win_given_won'], 1)} |")
    P = S["pooled"]
    L += ["", "## Shot-pooled decomposition (headline; ratio of sums over all 3,470 shots; CIs clustered by captain)", "",
          "Gamma = extra-information term + conversion loss + Gamma*_conv (exact identity).", "",
          "| quantity | value |", "|---|---|"]
    for lab, k in [("s = hits/shots", "s"), ("s0 (shot-weighted)", "s0"), ("s_pred = mean p(chosen)", "s_pred"),
                   ("s_conv = mean max p", "s_conv"), ("Gamma", "Gamma"), ("Gamma_pred", "Gamma_pred"),
                   ("Gamma*_conv", "Gamma_conv_star"), ("extra-information term log2(s/s_pred)", "extra_info_term"),
                   ("conversion loss log2(s_pred/s_conv)", "conversion_loss"), ("eps_conv = Gamma/Gamma*_conv", "eps_conv"),
                   ("eps_conv without question info = Gamma_pred/Gamma*_conv", "eps_conv_pred"),
                   ("acquisition ratio mean EIG(chosen)/mean max EIG", "acq_ratio"), ("excess hit rate s - s_pred", "excess_hit")]:
        L.append(f"| {lab} | {fmt(P[k])} |")
    L += ["", "Null for the excess/extra-information term on the same 18 boards (question-free agents, same posterior):", ""]
    for ag, v in S["null_excess_same_boards"].items():
        L.append(f"* {ag}: {v['n_shots']} shots, hit {v['hit']:.3f} vs predicted {v['p_chosen']:.3f}, excess {fmt(v['excess'])} "
                 f"(board-clustered CI), = {v['extra_info_term_bits']:.3f} bits")
    L += ["", "## Per-move: actual hit vs board-state Bayes prediction", "",
          "| subset | n | hit rate | mean p(chosen) | excess | conv ratio p/pmax | acq ratio EIG/maxEIG | frac argmax |", "|---|---|---|---|---|---|---|---|"]
    for name in ["no_question", "after_question", "hunting", "targeting"]:
        m = S[f"moves_{name}"]
        L.append(f"| {name} | {m['n']} | {fmt(m['hit'])} | {fmt(m['p_chosen'])} | {fmt(m['excess'])} | "
                 f"{fmt(m['conv_ratio'])} | {fmt(m['acq_ratio'])} | {m['frac_argmax']:.3f} |")
    g2 = S["G2_complete40"]
    L += ["", "## Goal G2: all ships sunk within 40 moves", "",
          f"human s = {fmt(g2['human_s_CI'])}; Bayes-greedy (hit) on same boards {g2['greedy_hit_s_same_boards']:.3f}; "
          f"EIG-greedy {g2['greedy_eig_s_same_boards']:.3f}; random {g2['random_s_same_boards']:.3f}; "
          f"blind s0_40 (lower bound) mean {g2['s0_lb_mean']:.4f} -> Gamma <= ~{g2['Gamma_upper_est']:.2f} bits.", "",
          "## Reference agents", "", "| agent/boards | n | win | mean shots (won) | precision | Gamma_G1 |", "|---|---|---|---|---|---|"]
    for k, v in S["ref"].items():
        L.append(f"| {k} | {v['n']} | {v['won']:.3f} | {v['mean_shots_won'] if v['mean_shots_won'] is None else round(v['mean_shots_won'],2)} | {v['precision']:.3f} | {v['Gamma_G1']:.3f} |")
    L += ["", f"Posterior: exact enumeration at {S['posterior_exact_frac']:.1%} of decision points, importance sampling "
          f"(min ESS {S['posterior_min_ess_IS']}) elsewhere."]
    open(OUT / "human_report.md", "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
