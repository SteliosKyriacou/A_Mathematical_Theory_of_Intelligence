#!/usr/bin/env python3
"""Write nc_numbers.tex (LaTeX macros cited in Sections 9 and 13) from results/p2a_noisy_checks.json and
exp/p2x/out/leak_scan_ext.json.
Run from the repository root:  python3 papers/p2a_logic/scripts/p2a_noisy_macros.py
"""
import json
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
D = json.load(open(os.path.join(ROOT, "papers", "p2a_logic", "results", "p2a_noisy_checks.json")))
N, TN, TA, NU = D["noise"], D["typicality_p2an"], D["typicality_p2a"], D["nulls"]


def f(x, d=2):
    return f"{x:.{d}f}"


def pfmt(x):
    if x < 0.001:
        return f"{x:.0e}".replace("e-0", "\\times10^{-") + "}"
    return f"{x:.3f}" if x < 0.01 else f"{x:.2f}"


def rng(a, b):
    return f"{pfmt(a)}\\text{{--}}{pfmt(b)}"


hl = [NU["K24_AB_truth_is_map"], NU["K16_AB_truth_is_map"], NU["K16_A_success"]]
pind = [h["p_param_indep"] for h in hl]
pcom = [h["p_param_comon"] for h in hl]
sizes = D["signflip_size_range"]
# per-task K=16 success excess (successes minus the summed design posteriors) against the truth's prior rank
ex = {}
for g in D["games"]:
    if g["tier"] == "b":
        ex.setdefault(g["task"], 0.0)
        ex[g["task"]] += float(g["success"]) - g["pdesign"]
rank = {t: v["rank"] for t, v in TN["per_task"].items()}
hi = [t for t in ex if rank[t] <= 100]
bot = sorted(ex, key=lambda t: ex[t])[:2]
M = {
    "NCflips": f"{N['flips']}", "NCqueries": f"{N['n_queries']:,}".replace(",", "{,}"), "NCrate": f(N["rate"], 4),
    "NCrepflips": f"{N['repeat_flips']}", "NCreps": f"{N['repeats']}", "NCreprate": f(N["repeat_rate"], 3),
    "NCdisp": f(N["per_game_dispersion"]),
    "NCumean": f(TN["mean"]), "NCulow": f"{TN['n_below_0_21']}", "NCup": f(TN["p_normal_lower"]),
    "NCks": f(TN["p_ks"]), "NCumeanA": f(TA["mean"]),
    "NChighn": str(len(hi)), "NChighex": f(sum(ex[t] for t in hi), 1), "NCallex": f(sum(ex.values()), 1),
    "NClowprior": " and ".join(f"{t} (rank {rank[t]:,})".replace(",", "{,}") for t in bot),
    "NCredrawA": f(NU["K24_AB_truth_is_map"]["E_redraw_given_truth"], 1),
    "NCredrawB": f(NU["K16_AB_truth_is_map"]["E_redraw_given_truth"], 1),
    "NCpind": "$" + ", ".join(pfmt(x) for x in pind) + "$", "NCpcom": rng(min(pcom), max(pcom)),
    "NCpcomlist": ", ".join(pfmt(x) for x in pcom),
    "NCsize": f"{sizes[0]:.2f}--{sizes[1]:.2f}",
}
M["NCpind"] = ", ".join(pfmt(x) for x in pind)
# extended leak scan (exp/p2x/leak_scan_ext.py)
X = json.load(open(os.path.join(ROOT, "exp", "p2x", "out", "leak_scan_ext.json")))
M["NXcircfirst"] = str(sum(c["enc"] == "circuit" for c in X["contexts"]))
M["NXcircearly"] = str(sum(c["enc"] == "circuit" and c["before_own_submit"] for c in X["contexts"]))
M["NXbin"] = str(sum(c["enc"].startswith("bin") for c in X["contexts"]))
M["NXncand"] = f"{X['n_candidate_files']:,}".replace(",", "{,}")
M["NXacc"] = str(len(X["access"]))
M["NXextra"] = str(len({tuple(e[:3]) for e in X["extra_exposed_games"]}))
L = ["% written by scripts/p2a_noisy_macros.py from results/p2a_noisy_checks.json; do not edit"]
L += [f"\\newcommand{{\\{k}}}{{\\ensuremath{{{v}}}}}" if k in ("NCpind", "NCpcom", "NCpcomlist")
      else f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in M.items()]
open(os.path.join(ROOT, "papers", "p2a_logic", "nc_numbers.tex"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
print("K16 per-task excess:", {t: (round(ex[t], 2), rank[t]) for t in sorted(ex, key=lambda t: -ex[t])})
