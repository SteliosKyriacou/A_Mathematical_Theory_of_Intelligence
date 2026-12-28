"""Cross-family summary of the hidden-world engineering design tasks.

Reads the per-family analysis outputs (run each family's analyze.py first) and writes
  exp/eng/out/summary.json, exp/eng/out/summary.md
  papers/p2_engineering/figs/eng_summary.{pdf,png}
Conditions: A = reasoning-only AI agents (curl only, no code), B = the same model with a private code scratchpad.
Player ids: logic e1,e2 (A) e3,e4 (B); control h1,h2 (A) h3,h4 (B); airfoil w1,w2 (A) w3,w4 (B);
fluids v1,v2 (A) v3,v4 (B). Each condition covers all 20 tasks of a family exactly once (two players x 10 tasks).
Gamma = log2(s/s0) (s0 point estimate; CI from the Wilson interval of s); L_used = mean over tasks of
sum_q log2|O_q| over the experiments actually used; eta = Gamma / L_used. Paired A-vs-B test: exact McNemar
(two-sided binomial test on discordant tasks).
"""
import csv
import importlib.util
import json
import math
import os
import sys

import numpy as np
from scipy.stats import binomtest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FIGS = os.path.join(ROOT, "papers", "p2_engineering", "figs")   # P2 figures (round 2: was the combined paper/)
COND = {"logic": (["e1", "e2"], ["e3", "e4"]), "control": (["h1", "h2"], ["h3", "h4"]),
        "fluids": (["v1", "v2"], ["v3", "v4"]), "airfoil": (["w1", "w2"], ["w3", "w4"])}


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def lg(x):
    return math.log2(x) if x > 0 else float("-inf")


def per_task():
    """{family: {player: {task: (success, L_used)}}}"""
    out = {}
    d = {}
    with open(os.path.join(HERE, "logic", "out", "ai_per_game.csv")) as f:
        for r in csv.DictReader(f):
            d.setdefault(r["player"], {})[r["task"]] = (r["success"] == "True", float(r["L_used"]))
    out["logic"] = d
    c = json.load(open(os.path.join(HERE, "control", "out", "analysis.json")))
    out["control"] = {}
    for p, v in c["players"].items():
        out["control"][p] = {x["task"]: (bool(x["success"]), float(x["L"])) for x in v["per_task"]}
    fl = json.load(open(os.path.join(HERE, "fluids", "out", "analysis.json")))
    out["fluids"] = {p: {t: (x["success"], 4.0 * x["queries"]) for t, x in v["per_task"].items()}
                     for p, v in fl["players"].items()}
    af = json.load(open(os.path.join(HERE, "airfoil", "out", "ai_analysis.json")))
    out["airfoil"] = {}
    for r in af["per_task"]:
        out["airfoil"].setdefault(r["player"], {})[r["task"]] = (bool(r.get("success", False)), r["L_used"])
    return out


def airfoil_info():
    """Per-task s0, and whether the hidden world admits any successful design (needs local secrets)."""
    d = os.path.join(HERE, "airfoil")
    sys.path.insert(0, d)
    spec = importlib.util.spec_from_file_location("af_world", os.path.join(d, "world.py"))
    W = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(W)
    sec = json.load(open(os.path.join(d, "secrets", "tasks.json")))["tasks"]
    A = W.world_arrays()
    info = {}
    for t, v in sec.items():
        S = W.success_matrix(v["spec"], A)
        info[t] = {"s0": float(S.mean(1).max()), "winnable": bool(S[:, v["hidden"]["theta_index"]].any())}
    sys.path.remove(d)
    return info


def main():
    pt = per_task()
    lo = json.load(open(os.path.join(HERE, "logic", "out", "ai_summary.json")))
    co = json.load(open(os.path.join(HERE, "control", "out", "analysis.json")))
    fl = json.load(open(os.path.join(HERE, "fluids", "out", "analysis.json")))
    afi = airfoil_info()
    s0 = {"logic": (lo["s0"], lo["s0_ci95"]), "control": (co["s0"], co["s0_CI95"]),
          "fluids": (fl["s0"], fl["s0_CI95"]),
          "airfoil": (float(np.mean([v["s0"] for v in afi.values()])),
                      [min(v["s0"] for v in afi.values()), max(v["s0"] for v in afi.values())])}
    n_win = sum(v["winnable"] for v in afi.values())
    refs = {
        "logic": {"blind (official)": (0, 20), "random+posterior": (17, 20), "info-greedy+posterior": (19, 20),
                  "_mc": {"random+posterior": (537, 1000), "info-greedy+posterior": (948, 1000)}},
        "control": {"blind (official)": (0, 20), "Ziegler-Nichols": (0, 20), "Tyreus-Luyben": (0, 20),
                    "SIMC": (2, 20), "random+posterior": (14, 20), "info-greedy+posterior": (20, 20),
                    "_mc": {"SIMC": (3, 80), "random+posterior": (57, 80), "info-greedy+posterior": (77, 80)}},
        "fluids": {"blind (official)": (3, 20), "random+posterior": (10, 40), "info-greedy+posterior": (19, 20),
                   "_mc": {"random+posterior": (40, 120), "info-greedy+posterior": (58, 60)}},
        "airfoil": {"blind (official)": (1, 20), "random+posterior": (14, 20), "info-greedy+posterior": (14, 20),
                    "decision-greedy+posterior": (14, 20),
                    "_prior_exact": {"blind": 0.0916, "random+posterior": 0.7725, "info-greedy+posterior": 0.7938,
                                     "decision-greedy+posterior": 0.7938, "full information": 0.7938}},
    }
    # consistency checks against the family analyses
    ref_c = co["reference"]
    assert ref_c["greedy_post|official|K=10"]["successes"] == 20 and ref_c["random_post|official|K=10"]["successes"] == 14
    assert ref_c["simc|official|K=10"]["successes"] == 2 and ref_c["zn|official|K=10"]["successes"] == 0
    assert fl["references"]["official/greedy/K=8"]["k"] == 19 and fl["references"]["official/blind/K=0"]["k"] == 3
    res = {"s0": {f: {"s0": v[0], "ci_or_range": v[1]} for f, v in s0.items()}, "families": {},
           "airfoil_winnable_tasks": n_win,
           "airfoil_winnable": {t: v["winnable"] for t, v in sorted(afi.items())}}
    totA = [0, 0]
    totB = [0, 0]
    for fam, (pa, pb) in COND.items():
        s0v = s0[fam][0]
        fr = {"conditions": {}}
        succ = {}
        for cname, players in (("A", pa), ("B", pb)):
            rows = {}
            for p in players:
                for t, x in pt[fam][p].items():
                    assert t not in rows, (fam, t)
                    rows[t] = x
            assert len(rows) == 20, (fam, cname, len(rows))
            k = sum(x[0] for x in rows.values())
            n = len(rows)
            L = float(np.mean([x[1] for x in rows.values()]))
            s = k / n
            ci = wilson(k, n)
            G = lg(s / s0v)
            Gci = (lg(ci[0] / s0v), lg(ci[1] / s0v))
            entry = {"players": players, "k": k, "n": n, "s": s, "s_ci95": ci, "Gamma": G, "Gamma_ci95": Gci,
                     "L_used_mean": L, "eta": G / L if L > 0 else None,
                     "eta_ci95": (Gci[0] / L, Gci[1] / L) if L > 0 else None}
            if fam == "airfoil":
                kw = sum(rows[t][0] for t in rows if afi[t]["winnable"])
                entry["winnable"] = n_win
                entry["share_of_winnable"] = kw / n_win
            fr["conditions"][cname] = entry
            succ[cname] = {t: x[0] for t, x in rows.items()}
            tot = totA if cname == "A" else totB
            tot[0] += k
            tot[1] += n
        b = sum(1 for t in succ["A"] if succ["B"][t] and not succ["A"][t])
        c = sum(1 for t in succ["A"] if succ["A"][t] and not succ["B"][t])
        fr["paired"] = {"B_only": b, "A_only": c,
                        "mcnemar_exact_p": binomtest(b, b + c, 0.5).pvalue if b + c else 1.0}
        fr["references"] = refs[fam]
        res["families"][fam] = fr
    allb = sum(r["paired"]["B_only"] for r in res["families"].values())
    alla = sum(r["paired"]["A_only"] for r in res["families"].values())
    res["pooled"] = {"A": totA, "B": totB, "B_only": allb, "A_only": alla,
                     "mcnemar_exact_p": binomtest(allb, allb + alla, 0.5).pvalue}
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, "out", "summary.json"), "w"), indent=1)

    L = ["# Hidden-world engineering tasks: cross-family summary", "",
         "| family | s0 | cond | players | succ | s [Wilson 95%] | Gamma [95%] | L_used | eta [95%] |",
         "|---|---|---|---|---|---|---|---|---|"]
    for fam, fr in res["families"].items():
        for cn, e in fr["conditions"].items():
            eta = "-" if e["eta"] is None else f"{e['eta']:.3f} [{e['eta_ci95'][0]:.3f}, {e['eta_ci95'][1]:.3f}]"
            L.append(f"| {fam} | {s0[fam][0]:.4g} | {cn} | {','.join(e['players'])} | {e['k']}/{e['n']} | "
                     f"{e['s']:.2f} [{e['s_ci95'][0]:.2f}, {e['s_ci95'][1]:.2f}] | {e['Gamma']:.2f} "
                     f"[{e['Gamma_ci95'][0]:.2f}, {e['Gamma_ci95'][1]:.2f}] | {e['L_used_mean']:.1f} | {eta} |")
    L += ["", "Paired A vs B (same 20 tasks): " + "; ".join(
        f"{f}: B-only {r['paired']['B_only']}, A-only {r['paired']['A_only']}, McNemar p={r['paired']['mcnemar_exact_p']:.3g}"
        for f, r in res["families"].items()),
          f"Pooled: A {totA[0]}/{totA[1]}, B {totB[0]}/{totB[1]}; B-only {allb}, A-only {alla}, "
          f"McNemar p={res['pooled']['mcnemar_exact_p']:.3g}",
          f"Airfoil: {n_win}/20 tasks winnable; A {res['families']['airfoil']['conditions']['A']['share_of_winnable']:.3f}, "
          f"B {res['families']['airfoil']['conditions']['B']['share_of_winnable']:.3f} of winnable."]
    open(os.path.join(HERE, "out", "summary.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))

    # ---- figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    titles = {"logic": "Digital logic (K=16, 1 bit/query)", "control": "PID control (K=10)",
              "fluids": "Hydraulic network (K=8, 4 bits/query)", "airfoil": "Airfoil, XFOIL (K=6)"}
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.4))
    for ax, fam in zip(axes, ["logic", "control", "fluids", "airfoil"]):
        fr = res["families"][fam]
        items = []
        for name, val in fr["references"].items():
            if name.startswith("_"):
                continue
            k, n = val
            items.append((name.replace(" (official)", ""), k, n, "0.55"))
        items.append(("AI reasoning-only (A)", fr["conditions"]["A"]["k"], 20, "tab:orange"))
        items.append(("AI + code scratchpad (B)", fr["conditions"]["B"]["k"], 20, "tab:blue"))
        y = np.arange(len(items))[::-1]
        for yi, (name, k, n, col) in zip(y, items):
            s = k / n
            lo_, hi_ = wilson(k, n)
            ax.errorbar(s, yi, xerr=[[s - lo_], [hi_ - s]], fmt="o", color=col, ms=6, capsize=3)
        ax.set_yticks(y)
        ax.set_yticklabels([it[0] for it in items], fontsize=8)
        ax.axvline(s0[fam][0], color="k", ls=":", lw=1.2, label="blind value $s_0$")
        ax.axvline(1.0, color="tab:red", ls="--", lw=1.2, label="revealable-information ceiling $\\min(1,2^{R_{\\max}} s_0)$")
        if fam == "airfoil":   # realized feasibility of the 20 drawn worlds: a different quantity from the ceiling
            ax.axvline(n_win / 20, color="tab:green", ls="-.", lw=1.2, label="max achievable on these tasks (14/20)")
        ax.set_xlim(-0.02, 1.05)
        ax.set_title(titles[fam], fontsize=9)
        ax.set_xlabel("success rate on the 20 tasks", fontsize=8)
        ax.tick_params(axis="x", labelsize=8)
    from matplotlib.lines import Line2D
    hs = [Line2D([], [], color="k", ls=":", label="blind value $s_0$"),
          Line2D([], [], color="tab:red", ls="--", label="ceiling $\\min(1,2^{R_{\\max}}s_0)$ (= 1 in every family)"),
          Line2D([], [], color="tab:green", ls="-.", label="airfoil: max achievable on the 20 drawn worlds (14/20)"),
          Line2D([], [], color="0.55", marker="o", ls="", label="reference agents (same 20 tasks)"),
          Line2D([], [], color="tab:orange", marker="o", ls="", label="AI, reasoning only (A)"),
          Line2D([], [], color="tab:blue", marker="o", ls="", label="AI + private code scratchpad (B)")]
    fig.legend(handles=hs, loc="lower center", ncol=3, fontsize=7.5, frameon=False)
    fig.tight_layout(rect=(0, 0.12, 1, 1))
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(FIGS, f"eng_summary.{ext}"), dpi=160)
    print("figure written")


if __name__ == "__main__":
    main()
