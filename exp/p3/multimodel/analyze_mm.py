#!/usr/bin/env python3
"""Multi-model analysis (P3 Battleship): per model x condition outcomes and control, humans vs models (two-way
captain x board bootstrap, as bs_analysis.py), session-variance caveat, contamination tests, scaling plot.

Run after  `python ../battleship/analyze_ai.py --multimodel`  (which writes out/ai_{moves,games,questions}.csv and
out/ai_summary.json here, including the earlier opus-5-5 subagent groups AI-A/P, AI-B/P, AI-A/T, AI-A/H) and after
`python ../battleship/bs_analysis.py` (session SD plug-in, out/bs_analysis.json).
Python: $REPO/.venv/bin/python analyze_mm.py   ->  out/mm_summary.json, out/mm_tables.md, out/fig_scaling.png
"""
import itertools, json, math, os, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
BS = HERE.parent / "battleship"
sys.path.insert(0, str(BS))
os.chdir(BS)
import analyze_ai as AI       # noqa: E402
import bs_analysis as BA      # noqa: E402

OUT = HERE / "out"
MODELS = json.load(open(HERE / "models.json"))["configs"]
LABELS = {v["label"]: v for v in MODELS.values()}
OLD = "opus-5.5 (subagent)"    # the earlier claude-opus-5-5 runs (Hermes delegate_task subagents, effort medium)
KEYS = ("s", "Gamma", "Gamma_shots", "Gamma_q", "luck_full", "eps_conv_full", "conv_loss_full", "acq_ratio_full",
        "Gamma_conv_star_full")


def label_of(cond):
    if "[" in cond:
        return cond[cond.index("[") + 1:-1], cond[3]
    if cond in ("AI-A", "AI-B"):
        return OLD, cond[3]
    return None, None


def load():
    M = pd.read_csv(OUT / "ai_moves.csv"); G = pd.read_csv(OUT / "ai_games.csv"); Q = pd.read_csv(OUT / "ai_questions.csv")
    M = M.merge(G[["player", "game", "s0"]], on=["player", "game"], how="left")
    M["_s0"], M["_n"] = M.s0, 1
    for D in (M, G, Q):
        D["grp"] = D.condition + "/" + D.set
    return M, G, Q


def fmt(d, p=3):
    if d is None:
        return "–"
    return f"{d['est']:.{p}f} [{d['lo']:.{p}f}, {d['hi']:.{p}f}]"


def main():
    M, G, Q = load()
    HF, Hg = BA.load_humans()
    Hc, caps = BA.cell_array(HF)
    boot = BA.Boot(len(caps))
    eh, bh = BA.est_h(Hc), boot.human(Hc, "two-way")
    bsa = json.load(open(BS / "out" / "bs_analysis.json"))
    sigma_s = bsa["session_sd_B"]["sigma_session_est"]          # B plug-in (b1 vs tB1, 1 df): used for B cells only
    sv = json.load(open(OUT / "session_var.json"))["sigma_A"]   # direct REML estimate for A (session_var.py)
    sigma_A = sv["upper95"]                                     # conservative: 95% upper limit
    SIG = {"A": sigma_A, "B": sigma_s}
    res = {"sigma_session_plugin": sigma_s, "sigma_session_A_upper95": sigma_A, "sigma_session_A_est": sv["est"], "humans": {k: BA.ci(bh[k], eh[k]) for k in ("s", "Gamma", "Gamma_shots", "luck_full",
                                                                                     "eps_conv_full", "conv_loss_full")},
           "groups": {}, "contamination": {}, "anchor": {}}
    groups = sorted(g for g in G.grp.unique() if g.split("/")[1] in ("P", "T", "H") and label_of(g.split("/")[0])[0])
    AbG = {g: BA.board_array(M[M.grp == g]) for g in groups}
    # ---------------------------------------------------------------- per model x condition x set
    for g in groups:
        cond, st = g.split("/")
        if st not in ("P", "T", "H"):
            continue
        lab, arm = label_of(cond)
        gg, qq = G[G.grp == g], Q[Q.grp == g]
        Ab = AbG[g]
        ea, ba = BA.est_a(Ab), boot.agent(Ab)
        nsess = gg.player.nunique()
        d = {"label": lab, "arm": arm, "set": st, "players": sorted(gg.player.unique().tolist()), "n_sessions": int(nsess),
             "games": int(len(gg)), "boards": int((Ab[:, 0] > 0).sum()), "won": int(gg.won.sum()),
             "shots_per_game": float(gg.n_shots.mean()), "misses_per_game": float(gg.misses.mean()),
             "questions_per_game": float(gg.n_questions.mean()),
             "exp_bits_per_question": float(qq.bits_expected.mean()) if len(qq) else None,
             "realised_bits_per_question": float(qq.bits_realized.mean()) if len(qq) else None,
             "pooled": {k: BA.ci(ba[k], ea[k]) for k in KEYS}}
        if len(qq):
            d["exp_bits_per_question_ci"] = AI.boot_mean(qq.bits_expected.values, qq.source.values)
        if st in ("P", "H"):   # same boards as humans (T: rotated, metrics invariant, also comparable)
            pass
        d["sigma_session_used"] = SIG[arm]
        nz = boot.rng.normal(0, SIG[arm] / math.sqrt(max(1, nsess)), BA.NB)
        d["minus_humans_two_way"] = BA.ci(ba["Gamma"] - bh["Gamma"], ea["Gamma"] - eh["Gamma"])
        d["minus_humans_two_way_session_var"] = BA.ci(ba["Gamma"] - bh["Gamma"] + nz, ea["Gamma"] - eh["Gamma"])
        d["ratio_to_humans"] = BA.ci(ba["Gamma"] / bh["Gamma"], ea["Gamma"] / eh["Gamma"])
        d["Gamma_with_session_var"] = BA.ci(ba["Gamma"] + nz, ea["Gamma"])
        # paired per-board shots vs humans (mean over boards of model shots - human mean shots on that board)
        res["groups"][g] = d
    # ---------------------------------------------------------------- contamination: T vs P (same model, condition A)
    def paired(ga, gb, nsa, nsb):
        sig = SIG["A"] if (ga.startswith("AI-A") and gb.startswith("AI-A")) else sigma_s
        A_, B_ = AbG[ga], AbG[gb]
        have = (A_[:, 0] > 0) & (B_[:, 0] > 0)
        A_, B_ = A_ * have[:, None], B_ * have[:, None]
        ea_, eb_ = BA.est_a(A_), BA.est_a(B_)
        ba_, bb_ = boot.agent(A_), boot.agent(B_)
        out = {"boards": int(have.sum())}
        for k in ("Gamma", "Gamma_shots", "Gamma_q", "luck_full", "s"):
            out[k] = {"a": float(ea_[k]), "b": float(eb_[k]), "diff_a_minus_b": BA.ci(ba_[k] - bb_[k], ea_[k] - eb_[k])}
        out["luck_full_a"] = BA.ci(ba_["luck_full"], ea_["luck_full"])
        out["luck_full_b"] = BA.ci(bb_["luck_full"], eb_["luck_full"])
        v = sig ** 2 * (1 / nsa + 1 / nsb)
        out["session_sd_used"] = sig
        out["Gamma_diff_with_session_var"] = BA.ci(ba_["Gamma"] - bb_["Gamma"] + boot.rng.normal(0, math.sqrt(v), BA.NB),
                                                   ea_["Gamma"] - eb_["Gamma"])
        # per-board shots (game-level), exact sign-flip test
        sa = G[G.grp == ga].groupby("source").n_shots.mean(); sb = G[G.grp == gb].groupby("source").n_shots.mean()
        common = sorted(set(sa.index) & set(sb.index))
        dd = (sa[common] - sb[common]).values.astype(float)
        allp = np.array([np.mean(dd * np.array(sg)) for sg in itertools.product([1, -1], repeat=len(dd))])
        out["shots_per_board_a_minus_b"] = {"mean": float(dd.mean()), "n": len(dd),
                                            "signflip_p_exact": float((np.abs(allp) >= abs(dd.mean()) - 1e-12).mean())}
        return out

    nses = {g: G[G.grp == g].player.nunique() for g in groups}
    for g in groups:
        cond, st = g.split("/")
        if st != "T":
            continue
        lab, arm = label_of(cond)
        gp = f"{cond}/P"
        if gp in AbG:
            res["contamination"][f"{lab}: P - T"] = dict(paired(gp, g, nses[gp], nses[g]), a=gp, b=g,
                                                          note="P = published boards (noisy questions), T = rotated twins (exact questions)")
        gh = f"{cond}/H"
        if gh in AbG:
            res["contamination"][f"{lab}: H - T"] = dict(paired(gh, g, nses[gh], nses[g]), a=gh, b=g,
                                                          note="same channel (exact questions); H = published boards")
    # ---------------------------------------------------------------- harness anchor: new harness vs subagent runs (opus-5-5)
    for new, old in (("AI-A[opus-5.5]/P", "AI-A/P"), ("AI-A[opus-5.5-low]/P", "AI-A/P"), ("AI-A[opus-5.5-low]/T", "AI-A/T"),
                     ("AI-B[opus-5.5-low]/P", "AI-B/P"), ("AI-A[opus-5.5]/P", "AI-A[opus-5.5-low]/P"),
                     # round 4: medium effort in the new harness (config 7), full design
                     ("AI-A[opus-5.5-med]/P", "AI-A[opus-5.5-low]/P"), ("AI-A[opus-5.5-med]/T", "AI-A[opus-5.5-low]/T"),
                     ("AI-A[opus-5.5-med]/P", "AI-A/P"), ("AI-A[opus-5.5-med]/T", "AI-A/T"),
                     ("AI-A[opus-5.5]/P", "AI-A[opus-5.5-med]/P")):
        if new in AbG and old in AbG:
            res["anchor"][f"{new} - {old}"] = dict(paired(new, old, nses[new], nses[old]), a=new, b=old)
    # ---------------------------------------------------------------- B - A within model on P
    res["B_minus_A"] = {}
    for g in groups:
        cond, st = g.split("/")
        if st == "P" and cond.startswith("AI-B"):
            ga = "AI-A" + cond[4:] + "/P"
            if ga in AbG:
                res["B_minus_A"][label_of(cond)[0]] = dict(paired(g, ga, nses[g], nses[ga]), a=g, b=ga)
    json.dump(res, open(OUT / "mm_summary.json", "w"), indent=1, default=float)
    write_tables(res)
    plot(res)


ORDER = ["haiku-4.5", "haiku-5.5", "sonnet-5.6", "opus-5.6", "opus-5.5-low", "opus-5.5-med", "opus-5.5", OLD]


def gkey(d):
    return (ORDER.index(d["label"]) if d["label"] in ORDER else 99, d["set"], d["arm"])


def write_tables(res):
    h = res["humans"]
    L = ["## Table MM1 — outcomes and control per model x condition x set (shot-pooled; 95 % CI = board bootstrap)", "",
         f"Humans (BattleshipQA, 126 games, two-way captain x board bootstrap): Gamma = {fmt(h['Gamma'])}, "
         f"eps_conv = {fmt(h['eps_conv_full'], 2)}.", "",
         "| model | cond | set | sessions | games | won | shots/game | misses/game | q/game | EIG/question (bits) | s | Gamma | Gamma_shots | Gamma_q | residual | eps_conv | Gamma - humans (two-way) | ... + session var | Gamma/humans |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for g, d in sorted(res["groups"].items(), key=lambda kv: gkey(kv[1])):
        P = d["pooled"]
        eig = "–" if d["exp_bits_per_question"] is None else f"{d['exp_bits_per_question']:.2f}"
        L.append(f"| {d['label']} | {d['arm']} | {d['set']} | {d['n_sessions']} | {d['games']} | {d['won']} | {d['shots_per_game']:.1f} | "
                 f"{d['misses_per_game']:.1f} | {d['questions_per_game']:.1f} | {eig} | {P['s']['est']:.3f} | **{fmt(P['Gamma'])}** | "
                 f"{fmt(P['Gamma_shots'])} | {fmt(P['Gamma_q'])} | {fmt(P['luck_full'])} | {fmt(P['eps_conv_full'], 2)} | "
                 f"{fmt(d['minus_humans_two_way'])} | {fmt(d['minus_humans_two_way_session_var'])} | {fmt(d['ratio_to_humans'], 2)} |")
    L += ["", f"Session variance added as N(0, sigma^2/n_sessions) in the 'session var' column: condition A sigma_A = "
          f"{res['sigma_session_A_upper95']:.3f} (95% upper limit of the REML estimate {res['sigma_session_A_est']:.3f}, session_var.py); "
          f"condition B plug-in sigma_s = {res['sigma_session_plugin']:.3f} bits/shot (bs_analysis.py, b1 vs tB1, 1 df).", "",
          "## Table MM2 — contamination: published-orientation boards vs rotated twins (paired by source board)", "",
          "Residual = log2(s / s_pred,full): hits beyond what the exact posterior given everything the player saw predicts. "
          "An uncontaminated player has residual ~ 0 on both (board luck cancels in the paired difference).", "",
          "| model | comparison | boards | Gamma a | Gamma b | Gamma a-b [CI] | +session var | residual a | residual b | residual a-b [CI] | shots/board a-b (sign-flip p) |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, d in res["contamination"].items():
        L.append(f"| {k.split(':')[0]} | {d['a']} − {d['b']} | {d['boards']} | {d['Gamma']['a']:.3f} | {d['Gamma']['b']:.3f} | "
                 f"{fmt(d['Gamma']['diff_a_minus_b'])} | {fmt(d['Gamma_diff_with_session_var'])} | {fmt(d['luck_full_a'])} | "
                 f"{fmt(d['luck_full_b'])} | {fmt(d['luck_full']['diff_a_minus_b'])} | "
                 f"{d['shots_per_board_a_minus_b']['mean']:+.2f} (p={d['shots_per_board_a_minus_b']['signflip_p_exact']:.3f}) |")
    for title, sec in (("## Table MM3 — harness anchor and reasoning effort (claude-opus-5-5)", "anchor"),
                       ("## Table MM4 — code scratchpad (B) minus reasoning only (A), set P, per model", "B_minus_A")):
        L += ["", title, "", "| comparison | boards | Gamma a | Gamma b | Gamma a-b [CI] | +session var | shots/board a-b (p) |",
              "|---|---|---|---|---|---|---|"]
        for k, d in res[sec].items():
            L.append(f"| {d['a']} − {d['b']} | {d['boards']} | {d['Gamma']['a']:.3f} | {d['Gamma']['b']:.3f} | "
                     f"{fmt(d['Gamma']['diff_a_minus_b'])} | {fmt(d['Gamma_diff_with_session_var'])} | "
                     f"{d['shots_per_board_a_minus_b']['mean']:+.2f} ({d['shots_per_board_a_minus_b']['signflip_p_exact']:.3f}) |")
    open(OUT / "mm_tables.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def plot(res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cats = ["haiku-4.5", "haiku-5.5", "opus-5.5-low", "opus-5.5-med", OLD, "sonnet-5.6", "opus-5.6"]   # by release date
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.4), sharey=True)
    tiers = {"haiku": "o", "sonnet": "s", "opus": "^"}
    for ax, arm in zip(axs, ("A", "B")):
        for g, d in res["groups"].items():
            if d["set"] != "P" or d["arm"] != arm or d["label"] not in cats:
                continue
            lab = d["label"]
            info = LABELS.get(lab) or LABELS["opus-5.5"]
            x = cats.index(lab)
            P = d["pooled"]["Gamma"]; se = d["Gamma_with_session_var"]
            col = "C3" if lab == OLD else ("C1" if lab.endswith("-low") else "C0")
            ax.errorbar([x], [P["est"]], yerr=[[P["est"] - P["lo"]], [P["hi"] - P["est"]]], fmt=tiers[info["tier"]],
                        color=col, capsize=4, ms=8, lw=2)
            ax.errorbar([x + 0.18], [P["est"]], yerr=[[P["est"] - se["lo"]], [se["hi"] - P["est"]]], fmt="none",
                        ecolor=col, alpha=.45, capsize=2, lw=1)
            if d["games"] < 18:
                ax.annotate(f"n={d['games']}", (x, P["est"]), textcoords="offset points", xytext=(8, -3), fontsize=7)
        h = res["humans"]["Gamma"]
        ax.axhspan(h["lo"], h["hi"], color="0.88"); ax.axhline(h["est"], color="0.4", lw=1)
        ax.text(-0.4, h["est"] + 0.03, "humans", fontsize=8, color="0.3")
        ticks = []
        for c in cats:
            info = LABELS.get(c) or LABELS["opus-5.5"]
            ticks.append(f"{c}\n{info['release_date'][:7]}")
        ax.set_xticks(range(len(cats))); ax.set_xticklabels(ticks, fontsize=7, rotation=30, ha="right")
        ax.set_title(f"condition {arm} ({'reasoning only' if arm == 'A' else 'code scratchpad'}), set P", fontsize=10)
        ax.grid(alpha=.3, axis="y")
    axs[0].set_ylabel("Γ = log2(s/s0), bits per shot")
    fig.text(0.01, 0.01, "x: model (release month); o haiku, s sonnet, ^ opus; orange = opus-5.5 low effort; red = earlier "
             "subagent harness (opus-5.5, medium). Bars: 95 % board bootstrap; faint bars: + session-variance plug-in.", fontsize=7)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(OUT / "fig_scaling.png", dpi=150)


if __name__ == "__main__":
    main()
