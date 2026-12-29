"""Paper assets for P4 ("The Price of Computation"): figures, LaTeX tables and the derived-numbers JSON.

Run from this directory:  /home/stelios/repos/mti/.venv/bin/python paper_assets.py
Inputs (read only):
  exp/p4/out/results.json            effort sweep + airfoil simulator-budget results (analyze_p4.py)
  exp/p4/out/airfoil_p4a_refs.json   reference agents on the fresh airfoil set p4a
  exp/eng/airfoil_sim/out/references.json  reference agents on 400 prior tasks
  papers/p4_compute/results/*.json   theory numerics (scripts in this directory)
  exp/eng/airfoil_sim/secrets/private/p4a/referee_log.jsonl  (optional, git-ignored: submission ORDER within each
      session, used only for the within-session order check; if absent, the committed values are kept)
Outputs:
  ../results/paper_numbers.json, ../figs/fig_effort.pdf, ../figs/fig_airfoil.pdf, ../figs/fig_circuit.pdf,
  ../tab_effort.tex, ../tab_airfoil.tex
Every derived number quoted in the paper text is a key of paper_numbers.json (see NUMBERS.md).
"""
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
P4 = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(P4))
RES = json.load(open(os.path.join(REPO, "exp/p4/out/results.json")))
SETREF = json.load(open(os.path.join(REPO, "exp/p4/out/airfoil_p4a_refs.json")))
PRIORREF = json.load(open(os.path.join(REPO, "exp/eng/airfoil_sim/out/references.json")))
TH = {f[:-5]: json.load(open(os.path.join(P4, "results", f))) for f in os.listdir(os.path.join(P4, "results"))
      if f.endswith(".json") and f != "paper_numbers.json"}
AF_LOG = os.path.join(REPO, "exp/eng/airfoil_sim/secrets/private/p4a/referee_log.jsonl")
OUT_JSON = os.path.join(P4, "results", "paper_numbers.json")
os.makedirs(os.path.join(P4, "figs"), exist_ok=True)
EFF = ["low", "medium", "high", "xhigh", "max"]
l2 = math.log2


def cp_lower(k, n, a=0.05):
    """One-sided (1-a) Clopper-Pearson lower bound."""
    return 0.0 if k == 0 else stats.beta.ppf(a, k, n - k + 1)


def r(x, d=3):
    return None if x is None else round(float(x), d)


num = {}
# ------------------------------------------------------------------ Battleship effort sweep
B = RES["battleship"]["per_effort"]
bs = {}
for e in EFF:
    v = B[e]
    p = v["pooled"]
    bs[e] = {"games": v["n_games"], "Gamma": r(p["Gamma"]["est"]), "Gamma_lo": r(p["Gamma"]["lo"]),
             "Gamma_hi": r(p["Gamma"]["hi"]), "s": r(p["s"]["est"]), "shots": r(v["n_shots"]["est"], 1),
             "questions": r(v["n_questions"]["est"], 1), "Gamma_conv_star": r(p["Gamma_conv_star_full"]["est"]),
             # conversion loss = greedy-hit deficit log2(s_conv_full / s_pred_full) = -conv_loss_full (>= 0)
             "conv_loss": r(-p["conv_loss_full"]["est"]), "T3_p": r(v["T3_conversion"]["p_one_sided"]),
             "q_bits_expected": r(v["q_bits_expected"]["est"], 2),
             "tok": round(v["cost"]["per_task"]["output_tokens"]), "usd": r(v["cost"]["per_task"]["cost_usd"], 2),
             "wall": round(v["cost"]["per_task"]["wall_s"])}
num["bs"] = bs
num["bs_ref_Gamma"] = r(RES["battleship"]["Gamma_star_ref_exact_q"]["Gamma"])
num["bs_paired"] = {k: {"d": r(v["dGamma"]), "lo": r(v["ci95"][0]), "hi": r(v["ci95"][1]),
                        "p": v["p_one_sided_le0"]} for k, v in RES["battleship"]["paired_board_bootstrap"].items()}
num["bs_med_to_max_dGamma"] = r(bs["max"]["Gamma"] - bs["medium"]["Gamma"])
num["bs_tok_ratio_max_over_med"] = r(bs["max"]["tok"] / bs["medium"]["tok"], 1)
num["bs_tok_ratio_max_over_low"] = r(bs["max"]["tok"] / bs["low"]["tok"], 1)
num["bs_usd_ratio_max_over_med"] = r(bs["max"]["usd"] / bs["medium"]["usd"], 1)
num["bs_conv_loss_range"] = [min(bs[e]["conv_loss"] for e in EFF), max(bs[e]["conv_loss"] for e in EFF)]
num["bs_T3_p_min"] = min(bs[e]["T3_p"] for e in EFF)
num["bs_Gconv_low_to_med"] = [bs["low"]["Gamma_conv_star"], bs["medium"]["Gamma_conv_star"]]
num["bs_T1_p_ge_ref"] = {e: v["p_Gamma_ge_ceiling"] for e, v in RES["battleship"]["T1_ceiling"].items()}

# ------------------------------------------------------------------ logic effort sweep
L = RES["logic"]
lg = {}
for e in EFF:
    v = L["per_effort"][e]
    lg[e] = {"n": v["n"], "k": v["successes"], "s": r(v["s"], 2), "s_lo": r(v["s_ci95"][0], 2),
             "s_hi": r(v["s_ci95"][1], 2), "Gamma": r(v["Gamma"], 2), "Gamma_lo": r(v["Gamma_ci95"][0], 2),
             "Gamma_hi": r(v["Gamma_ci95"][1], 2), "queries": r(v["mean_queries"], 1),
             "s_conv": r(v["s_conv_posterior_map"], 2), "conv_loss": r(v["conversion_loss_bits"], 2),
             "T3_p": r(v["T3_conversion"]["p_one_sided"], 2), "T1_p": r(v["T1_ceiling_binom_p"], 3),
             "tok": round(v["cost"]["per_task"]["output_tokens"]), "usd": r(v["cost"]["per_task"]["cost_usd"], 2),
             "wall": round(v["cost"]["per_task"]["wall_s"])}
num["logic"] = lg
num["logic_s0"] = L["s0"]
num["logic_ceiling_bits"] = r(L["ceiling_log2_inv_s0"], 2)
num["logic_greedy"] = {"s": L["Gamma_star_16_lower"]["s"], "n": L["Gamma_star_16_lower"]["n"],
                       "Gamma": r(L["Gamma_star_16_lower"]["Gamma"], 2)}
K = sum(lg[e]["k"] for e in EFF)
N = sum(lg[e]["n"] for e in EFF)
num["logic_pooled"] = {"k": K, "n": N, "s": r(K / N, 2),
                       "binom_p_vs_greedy": float(stats.binomtest(K, N, L["Gamma_star_16_lower"]["s"],
                                                                  alternative="less").pvalue),
                       "s_conv_mean": r(sum(L["per_effort"][e]["s_conv_posterior_map"] for e in EFF) / 5, 2)}
num["logic_tok_ratio_max_over_low"] = r(lg["max"]["tok"] / lg["low"]["tok"], 1)
num["logic_tok_ratio_max_over_med"] = r(lg["max"]["tok"] / lg["medium"]["tok"], 1)
num["logic_s_conv_range"] = [min(lg[e]["s_conv"] for e in EFF), max(lg[e]["s_conv"] for e in EFF)]
# McNemar max vs low (paired by task)
rows = L["rows"]
byk = {}
for row in rows:
    byk.setdefault(row["effort"], {})[row["task"]] = row["success"]
b01 = sum(1 for t in byk["low"] if byk["low"][t] == 1 and byk["max"].get(t) == 0)
b10 = sum(1 for t in byk["low"] if byk["low"][t] == 0 and byk["max"].get(t) == 1)
num["logic_mcnemar_max_vs_low"] = {"low_only": b01, "max_only": b10,
                                   "p_one_sided_max_better": float(stats.binomtest(b10, b01 + b10, 0.5,
                                                                   alternative="greater").pvalue) if b01 + b10 else 1.0}

# ------------------------------------------------------------------ airfoil
A = RES["airfoil"]
num["af_s0_tat"] = A["s0_tat_prior"]
num["af_s0_fixed"] = A["s0_fixed"]
num["af_ceiling_bits"] = r(l2(1 / A["s0_tat_prior"]), 2)
cells = {}
for c in ["A0", "A4", "B0", "C1", "C2", "C4", "C8"]:
    v = A["cells"][c]
    ref = v["reference_at_N"]
    cells[c] = {"N": v["N"], "k": v["successes"], "n": v["n"], "s": r(v["s"]), "s_lo": r(v["s_ci95"][0]),
                "s_hi": r(v["s_ci95"][1]), "Gamma": r(v["Gamma_vs_s0_tat_prior"], 2),
                "calls": r(v["mean_calls"], 2), "polar_cpu": r(v["mean_polar_cpu_s"], 1),
                "bo_tat": r(ref["bo_tat"], 3), "bo_plain": r(ref["bo_plain"], 3), "tat_rank": r(ref["tat_rank"], 3),
                "tok": round(v["cost"]["per_task"]["output_tokens"]), "usd_cell": r(v["cost"]["cost_usd"], 2),
                "wall": round(v["cost"]["per_task"]["wall_s"]), "failed": v["failed_criteria"]}
num["af"] = cells
num["af_eff"] = {c: {k: r(v[k], 2) for k in ("bits_per_call", "bits_per_polar_cpu_s", "dGamma_vs_baseline_bits",
                                              "bo_tat_bits_per_call", "mean_calls")} | {"baseline": v["baseline"]}
                 for c, v in A["call_efficiency"].items()}
bpc = [v["bits_per_call"] for v in A["call_efficiency"].values()]
bpcpu = [v["bits_per_polar_cpu_s"] for v in A["call_efficiency"].values()]
bob = [v["bo_tat_bits_per_call"] for v in A["call_efficiency"].values()]
num["af_bits_per_call_range"] = [r(min(bpc), 2), r(max(bpc), 2)]
num["af_bits_per_cpu_range"] = [r(min(bpcpu), 2), r(max(bpcpu), 2)]
num["af_bo_bits_per_call_range"] = [r(min(bob), 2), r(max(bob), 2)]
num["af_paired"] = A["paired"]
num["af_cert"] = {c: {k: r(v[k], 3) for k in ("p_lo_95_one_sided", "certified_bits_vs_s0_tat",
                                              "certified_bits_vs_s0_fixed", "s")} | {"k": v["successes"], "n": v["n"]}
                  for c, v in A["N0_certificate"].items()}
num["af_cert_binom_p"] = {c: float(stats.binomtest(v["successes"], v["n"], A["s0_tat_prior"],
                                                   alternative="greater").pvalue)
                          for c, v in A["N0_certificate"].items()}
num["af_A0_effort"] = {e: {"k": v["successes"], "n": v["n"], "s": r(v["s"], 2), "Gamma": r(v["Gamma_vs_s0_tat_prior"], 2),
                           "cert_bits": r(v["certified_bits_vs_s0_tat"], 2), "tok": round(v["cost"]["per_task"]["output_tokens"]),
                           "usd": r(v["cost"]["per_task"]["cost_usd"], 3)}
                       for e, v in A["A0_effort"].items()}
num["af_A0_effort_T2"] = A["A0_effort_T2"]

# within-session order check (does pass/fail feedback make later tasks easier?)
order_file = os.path.join(P4, "results", "airfoil_order_check.json")
if os.path.exists(AF_LOG):
    subs = {}
    for line in open(AF_LOG):
        e = json.loads(line)
        if e.get("endpoint") == "/submit" and e.get("counted") and isinstance(e.get("result"), dict):
            key = (e["player"], e["task"])
            if key not in subs:
                subs[key] = (e["ts"], bool(e["result"].get("success")))
    order = {}
    for cell, players in {"A0": ["yA0s1", "yA0s2"], "B0": ["yB0s1", "yB0s2"],
                          "A0low": ["z1A0s1", "z1A0s2"], "A0high": ["z3A0s1", "z3A0s2"]}.items():
        first, second, firsttask = [], [], []
        for pl in players:
            seq = sorted((ts, ok) for (p, t), (ts, ok) in subs.items() if p == pl)
            h = len(seq) // 2
            first += [ok for _, ok in seq[:h]]
            second += [ok for _, ok in seq[h:]]
            if seq:
                firsttask.append(seq[0][1])
        order[cell] = {"first_half": [sum(first), len(first)], "second_half": [sum(second), len(second)],
                       "first_task": [sum(firsttask), len(firsttask)],
                       "first_half_cert_bits": r(l2(cp_lower(sum(first), len(first)) / A["s0_tat_prior"]), 2)
                       if sum(first) else None}
    json.dump(order, open(order_file, "w"), indent=1)
num["af_order"] = json.load(open(order_file)) if os.path.exists(order_file) else None

# ------------------------------------------------------------------ totals
num["totals"] = RES["totals"]
num["sessions_by_block"] = {}
for k, v in RES["sessions"].items():
    blk = {"bs": "battleship", "logic": "logic"}.get(v["family"])
    if blk is None:
        blk = "airfoil_effort" if k.startswith("z") else "airfoil_budget"
    b = num["sessions_by_block"].setdefault(blk, {"players": 0, "sessions": 0, "output_tokens": 0, "cost_usd": 0.0,
                                                  "wall_h": 0.0})
    b["players"] += 1
    b["sessions"] += v["attempts"]
    b["output_tokens"] += v["output_tokens"]
    b["cost_usd"] = round(b["cost_usd"] + v["cost_usd"], 2)
    b["wall_h"] = round(b["wall_h"] + v["wall_s"] / 3600, 2)

# ------------------------------------------------------------------ theory numerics (quoted)
num["theory"] = {
    "littlestone_checks": TH["littlestone"]["random_binary"]["n_checks"] + TH["littlestone"]["random_ternary"]["n_checks"],
    "littlestone_violations": TH["littlestone"]["random_binary"]["violations"] + TH["littlestone"]["random_ternary"]["violations"],
    "sparse_equal": [(x["k"], x["d"], x["N"]) for x in TH["littlestone"]["sparse"]],
    "sim_priced_random_checks": TH["sim_priced"]["random"]["n"],
    "toy_s0": r(TH["sim_priced"]["toy"]["s0"]),
    "toy_table": {k: r(v["Gamma"]) for k, v in TH["sim_priced"]["toy"]["table"].items()},
    "toy_Rexp": {k.split(",")[0]: r(v["R_exp"], 2) for k, v in TH["sim_priced"]["toy"]["table"].items()},
    "toy_Rsim": {k.split(",")[1]: r(v["R_sim"], 2) for k, v in TH["sim_priced"]["toy"]["table"].items()},
    "circuit": {k: [r(x) for x in TH["circuit_budget"][k]["curve"]] for k in
                ("clean-parity", "noisy-parity", "noisy-majority", "blackwell-id", "blackwell-perm")},
    "circuit_Gstar": {k: r(TH["circuit_budget"][k]["Gamma_star"]) for k in
                      ("clean-parity", "noisy-parity", "noisy-majority")},
    "diag_power": {n: TH["diagnostic_power"][n] for n in ("50", "100", "200", "400", "800")},
    "diag_example": {k: r(v, 6) for k, v in TH["diagnostic_power"]["example_plateau_n400"].items()},
    "bs_compute": [{"samples": x["samples"], "Gamma": r(x["Gamma"], 2), "Gstar_own": r(x["Gamma_star_own"], 2),
                    "conv": r(x["conversion_loss_bits"], 2)} for x in TH["battleship_compute"]["rows"]],
    "bs_compute_s0": r(TH["battleship_compute"]["s0"]), "bs_compute_boards": TH["battleship_compute"]["n_boards"],
}
json.dump(num, open(OUT_JSON, "w"), indent=1)

# ------------------------------------------------------------------ figures
plt.rcParams.update({"font.size": 9, "axes.titlesize": 9.5, "legend.fontsize": 7.5})
fig, ax = plt.subplots(1, 3, figsize=(10.2, 3.6))
# Battleship
x = [bs[e]["tok"] for e in EFF]
y = [bs[e]["Gamma"] for e in EFF]
yerr = [[bs[e]["Gamma"] - bs[e]["Gamma_lo"] for e in EFF], [bs[e]["Gamma_hi"] - bs[e]["Gamma"] for e in EFF]]
ax[0].errorbar(x, y, yerr=yerr, marker="o", capsize=3, color="C0", label="agent $\\Gamma$")
ax[0].plot(x, [bs[e]["Gamma_conv_star"] for e in EFF], "s--", color="C1", ms=4,
           label="$\\Gamma^*$ of own transcript")
ax[0].axhline(num["bs_ref_Gamma"], ls=":", color="k", label="best Bayes reference")
ax[0].set_xscale("log")
ax[0].set_title("Battleship (18 boards per level)")
ax[0].set_ylabel("control (bits per shot)")
ax[0].set_xlabel("output tokens per game")
for e, xx, yy in zip(EFF, x, y):
    ax[0].annotate(e, (xx, yy), textcoords="offset points", xytext=(4, -10), fontsize=7)
ax[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=1, frameon=False)
# logic
x = [lg[e]["tok"] for e in EFF]
y = [lg[e]["s"] for e in EFF]
yerr = [[lg[e]["s"] - lg[e]["s_lo"] for e in EFF], [lg[e]["s_hi"] - lg[e]["s"] for e in EFF]]
ax[1].errorbar(x, y, yerr=yerr, marker="o", capsize=3, color="C0", label="agent success")
ax[1].plot(x, [lg[e]["s_conv"] for e in EFF], "s--", color="C1", ms=4, label="posterior-MAP rate of own queries")
ax[1].axhline(num["logic_greedy"]["s"], ls=":", color="k", label="greedy Bayes queries (K=16)")
ax[1].set_xscale("log")
ax[1].set_ylim(0.4, 1.02)
ax[1].set_title("Digital logic (20 tasks per level)")
ax[1].set_ylabel("success rate")
ax[1].set_xlabel("output tokens per task")
for e, xx, yy, off in zip(EFF, x, y, [(4, -10), (-14, 7), (2, -11), (4, 5), (4, -10)]):
    ax[1].annotate(e, (xx, yy), textcoords="offset points", xytext=off, fontsize=7)
ax[1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=1, frameon=False)
# airfoil A0
ae = num["af_A0_effort"]
lv = ["low", "medium", "high"]
x = [ae[e]["tok"] for e in lv]
y = [ae[e]["s"] for e in lv]
lo = [A["A0_effort"][e]["s_ci95"][0] for e in lv]
hi = [A["A0_effort"][e]["s_ci95"][1] for e in lv]
ax[2].errorbar(x, y, yerr=[[a - b for a, b in zip(y, lo)], [b - a for a, b in zip(y, hi)]], marker="o",
               capsize=3, color="C0", label="agent success, no calls")
ax[2].axhline(A["s0_tat_prior"], ls=":", color="k", label="textbook design $s_0$")
ax[2].set_xscale("log")
ax[2].set_ylim(0, 1.02)
ax[2].set_title("Airfoil, $N=0$ (24 tasks per level)")
ax[2].set_ylabel("success rate")
ax[2].set_xlabel("output tokens per task")
for e, xx, yy in zip(lv, x, y):
    ax[2].annotate(e, (xx, yy), textcoords="offset points", xytext=(4, 4), fontsize=7)
ax[2].annotate("max: 4/4 attempts refused", (0.03, 0.9), xycoords="axes fraction", fontsize=7)
ax[2].legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=1, frameon=False)
from matplotlib.ticker import LogLocator, NullFormatter, ScalarFormatter
for a in ax:
    a.xaxis.set_minor_formatter(NullFormatter())
    a.xaxis.set_major_locator(LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
    a.xaxis.set_major_formatter(ScalarFormatter())
    a.ticklabel_format(axis="x", style="plain")
fig.tight_layout()
fig.savefig(os.path.join(P4, "figs", "fig_effort.pdf"))
plt.close(fig)

# airfoil simulator budget
fig, ax = plt.subplots(figsize=(7.4, 3.3))
lad = SETREF["ladder"]
xs = [0.5 if n == 0 else n for n in lad]
lab = {"bo_tat": "GP-BO, textbook mean", "bo_plain": "GP-BO, constant mean", "tat_rank": "textbook-ranked enumeration",
       "random": "random search"}
for i, k in enumerate(["bo_tat", "bo_plain", "tat_rank", "random"]):
    ax.plot(xs, SETREF["summary"][k]["s"], "--", color="C%d" % (i + 1), label="reference: " + lab[k])
for c, mk, col, lbl, dx in (("A0", "s", "k", "agent, reasoning only (A)", 0.92), ("A4", "s", "k", None, 0.92),
                            ("B0", "D", "saddlebrown", "agent, own code, no simulator (B)", 1.08)):
    v = cells[c]
    xv = (0.5 if v["N"] == 0 else v["N"]) * dx
    ax.errorbar([xv], [v["s"]], yerr=[[v["s"] - v["s_lo"]], [v["s_hi"] - v["s"]]], marker=mk, color=col,
                capsize=3, ls="none", label=lbl)
cc = ["C1", "C2", "C4", "C8"]
ax.errorbar([cells[c]["N"] for c in cc], [cells[c]["s"] for c in cc],
            yerr=[[cells[c]["s"] - cells[c]["s_lo"] for c in cc], [cells[c]["s_hi"] - cells[c]["s"] for c in cc]],
            marker="o", color="m", capsize=3, label="agent, own code + simulator (C)")
ax.axhline(A["s0_tat_prior"], ls=":", color="k", label="textbook design $s_0$")
ax.set_xscale("log", base=2)
ax.set_xticks(xs)
ax.set_xticklabels(["0"] + [str(n) for n in lad[1:]])
ax.set_xlabel("simulator budget $N$ (XFOIL calls per task)")
ax.set_ylabel("success rate (24 tasks)")
ax.set_ylim(-0.02, 1.04)
ax.legend(fontsize=7, loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False)
fig.tight_layout()
fig.savefig(os.path.join(P4, "figs", "fig_airfoil.pdf"))
plt.close(fig)

# circuit budget (Gamma*_T, Blackwell failure)
fig, ax = plt.subplots(figsize=(4.6, 2.8))
T = list(range(1, 12))
C = num["theory"]["circuit"]
ax.step(T, C["blackwell-id"], where="post", label="$o=x$, goal $x_1$")
ax.step(T, C["blackwell-perm"], where="post", ls="--",
        label="$o=(x_1\\oplus x_2\\oplus x_3,x_2,x_3)$, goal $x_1$")
ax.step(T, C["noisy-parity"], where="post", ls="-.", label="noisy $o$, goal parity")
ax.step(T, C["noisy-majority"], where="post", ls=":", label="noisy $o$, goal majority")
ax.set_xlabel("formula size $T$ (literal leaves)")
ax.set_ylabel("$\\Gamma^*_T$ (bits)")
ax.set_ylim(-0.03, 1.08)
ax.legend(fontsize=6.5, loc="lower right")
fig.tight_layout()
fig.savefig(os.path.join(P4, "figs", "fig_circuit.pdf"))
plt.close(fig)


# ------------------------------------------------------------------ tables
def f(x, d=2):
    return ("%%.%df" % d) % x


tl = [r"\begin{table}[t]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{4pt}",
      r"\resizebox{\linewidth}{!}{%", r"\begin{tabular}{@{}lrrrrrrr@{}}", r"\toprule",
      r"\multicolumn{8}{@{}l}{\emph{Battleship, set T, exact answers, goal: hit with this shot (18 games per level)}}\\",
      r"effort & \shortstack[r]{output\\tokens/game} & \shortstack[r]{USD/\\game} & \shortstack[r]{$\Gamma$ (bits/shot)\\{}[95\% CI]} & shots & \shortstack[r]{$\Gamma^*$ own\\transcript} & \shortstack[r]{conversion\\loss} & \shortstack[r]{$\Delta\Gamma$ vs low\\{}[95\% CI]}\\",
      r"\midrule"]
for e in EFF:
    v = bs[e]
    d = "--" if e == "low" else "$%+.2f$ [$%.2f$, $%.2f$]" % (num["bs_paired"][e + "-low"]["d"], num["bs_paired"][e + "-low"]["lo"],
                                                        num["bs_paired"][e + "-low"]["hi"])
    tl.append("%s & %s & %s & %s [%s, %s] & %s & %s & %s & %s\\\\" % (
        e, "{:,}".format(v["tok"]), f(v["usd"]), f(v["Gamma"]), f(v["Gamma_lo"]), f(v["Gamma_hi"]),
        f(v["shots"], 1), f(v["Gamma_conv_star"]), f(v["conv_loss"], 3), d))
tl += [r"\midrule",
       r"\multicolumn{8}{@{}l}{\emph{Digital logic, fresh set, $K=16$ one-bit queries, $s_0=0.0014$ (20 tasks per level)}}\\",
       r"effort & \shortstack[r]{output\\tokens/task} & \shortstack[r]{USD/\\task} & \shortstack[r]{success\\{}[95\% CI]} & \shortstack[r]{$\Gamma$\\(bits)} & \shortstack[r]{MAP rate of\\own queries} & \shortstack[r]{conversion\\loss} & \shortstack[r]{$p$ (below\\ceiling)}\\",
       r"\midrule"]
for e in EFF:
    v = lg[e]
    tl.append("%s & %s & %s & %d/%d [%s, %s] & %s & %s & $%+.2f$ & %s\\\\" % (
        e, "{:,}".format(v["tok"]), f(v["usd"]), v["k"], v["n"], f(v["s_lo"]), f(v["s_hi"]), f(v["Gamma"]),
        f(v["s_conv"]), v["conv_loss"], ("%.3f" % v["T1_p"])))
tl += [r"\bottomrule", r"\end{tabular}}",
       r"\caption{Effort sweep (\texttt{claude-opus-5-5}, reasoning only). Tokens are output tokens (thinking, visible text and tool arguments). Battleship: $\Gamma=\log_2(s/s_0)$ pooled over shots with per-board $s_0$, cluster bootstrap over boards; ``$\Gamma^*$ own transcript'' is the control of the greedy shot under the exact posterior given the agent's own observations, and the conversion loss is the expected greedy-hit deficit $\log_2(s_{\mathrm{greedy}}/s_{\mathrm{pred}})$; $\Delta\Gamma$ is a paired board bootstrap. Best Bayes reference with questions: 1.43 bits per shot. Logic: Clopper--Pearson intervals; the MAP rate is the posterior probability of the most likely function given the agent's own 16 answers, averaged over tasks; conversion loss $\log_2(\text{MAP rate}/s)$ (negative: success above it, sampling noise); $p$: exact binomial test of $s<0.948$, the success of greedy Bayes queries. Source: \file{results/paper\_numbers.json}.}",
       r"\label{tab:effort}", r"\end{table}"]
open(os.path.join(P4, "tab_effort.tex"), "w").write("\n".join(tl) + "\n")

ta = [r"\begin{table}[t]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{3.5pt}",
      r"\resizebox{\linewidth}{!}{%", r"\begin{tabular}{@{}llrrrrrrrr@{}}", r"\toprule",
      r"condition & $N$ & \shortstack[r]{success\\{}[95\% CI]} & \shortstack[r]{$\Gamma$\\(bits)} & \shortstack[r]{calls\\used} & \shortstack[r]{XFOIL\\CPU-s} & \shortstack[r]{GP-BO\\(textbook)} & \shortstack[r]{GP-BO\\(const.)} & \shortstack[r]{output\\tokens/task} & \shortstack[r]{USD\\(cell)}\\",
      r"\midrule"]
names = {"A": "A reasoning", "B": "B own code", "C": "C code + sim."}
for c in ["A0", "A4", "B0", "C1", "C2", "C4", "C8"]:
    v = cells[c]
    ta.append("%s & %d & %d/24 [%s, %s] & %s & %s & %s & %s & %s & %s & %s\\\\" % (
        names[c[0]], v["N"], v["k"], f(v["s_lo"]), f(v["s_hi"]), f(v["Gamma"]), f(v["calls"]), f(v["polar_cpu"], 1),
        f(v["bo_tat"]), f(v["bo_plain"]), "{:,}".format(v["tok"]), f(v["usd_cell"])))
ta += [r"\bottomrule", r"\end{tabular}}",
       r"\caption{Airfoil with a simulator budget (fresh committed set of 24 tasks, \texttt{claude-opus-5-5} at medium effort, two sessions of 12 tasks per cell). $\Gamma=\log_2(s/s_0)$ against the textbook design ($s_0=0.035$ on 400 prior tasks; ceiling 4.84 bits). XFOIL CPU-s: CPU seconds of the polars the calls required, per task. GP-BO columns: success of the Bayesian-optimisation reference agents with the same budget $N$ on the same tasks. Source: \file{results/paper\_numbers.json}.}",
       r"\label{tab:airfoil}", r"\end{table}"]
open(os.path.join(P4, "tab_airfoil.tex"), "w").write("\n".join(ta) + "\n")
print("wrote", OUT_JSON)
print(json.dumps({k: num[k] for k in ("logic_pooled", "logic_mcnemar_max_vs_low", "af_order", "af_cert_binom_p",
                                      "bs_tok_ratio_max_over_med", "af_bits_per_call_range", "af_bits_per_cpu_range",
                                      "af_bo_bits_per_call_range", "sessions_by_block")}, indent=1))
print("PASS")
