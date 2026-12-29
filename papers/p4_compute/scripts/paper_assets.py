"""Paper assets for P4 ("The Price of Computation"): figures, LaTeX tables and the derived-numbers JSON.

Run from this directory:  /home/stelios/repos/mti/.venv/bin/python paper_assets.py
Inputs (read only):
  exp/p4/out/results.json            effort sweep + airfoil simulator-budget results (analyze_p4.py)
  exp/p4/out/reanalysis_r1.json      round-1 re-analysis (exp/p4/reanalysis_r1.py): references on the evaluation
                                     tasks, exact Battleship conversion gap, contamination checks, session-level and
                                     paired intervals, Holm family, blind airfoil rules, certificates, seeded GP-BO,
                                     grading robustness, time order, max-effort usage reconciliation
  exp/p4/out/airfoil_p4a_refs.json   reference agents on the fresh airfoil set p4a
  exp/eng/airfoil_sim/out/references.json  reference agents on 400 prior tasks
  papers/p4_compute/results/*.json   theory numerics (scripts in this directory)
  referee log of p4a (private copy, else the revealed copy exp/p4/revealed/airfoil_p4a/referee_log.jsonl): submission
      ORDER within each session, for the within-session order check
Outputs:
  ../results/paper_numbers.json, ../figs/fig_effort.pdf, ../figs/fig_airfoil.pdf, ../figs/fig_circuit.pdf,
  ../tab_effort.tex, ../tab_airfoil.tex
Every derived number quoted in the experiments section is a key of paper_numbers.json (see NUMBERS.md).
Rounding: values are stored with 4 decimals and rounded once when printed (no double rounding).
"""
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from scipy import stats  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
P4 = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(P4))
RES = json.load(open(os.path.join(REPO, "exp/p4/out/results.json")))
RE = json.load(open(os.path.join(REPO, "exp/p4/out/reanalysis_r1.json")))
SETREF = json.load(open(os.path.join(REPO, "exp/p4/out/airfoil_p4a_refs.json")))
PRIORREF = json.load(open(os.path.join(REPO, "exp/eng/airfoil_sim/out/references.json")))
TH = {f[:-5]: json.load(open(os.path.join(P4, "results", f))) for f in os.listdir(os.path.join(P4, "results"))
      if f.endswith(".json") and f not in ("paper_numbers.json", "airfoil_order_check.json")}
AF_LOG = os.path.join(REPO, "exp/eng/airfoil_sim/secrets/private/p4a/referee_log.jsonl")
if not os.path.exists(AF_LOG):
    AF_LOG = os.path.join(REPO, "exp/p4/revealed/airfoil_p4a/referee_log.jsonl")
OUT_JSON = os.path.join(P4, "results", "paper_numbers.json")
os.makedirs(os.path.join(P4, "figs"), exist_ok=True)
EFF = ["low", "medium", "high", "xhigh", "max"]
l2 = math.log2


def cp_lower(k, n, a=0.05):
    """One-sided (1-a) Clopper-Pearson lower bound."""
    return 0.0 if k == 0 else stats.beta.ppf(a, k, n - k + 1)


def r(x, d=4):
    return None if x is None else round(float(x), d)


def f(x, d=2):
    return ("%%.%df" % d) % x


num = {"eps": RE["eps"]}
# ------------------------------------------------------------------ Battleship effort sweep
B = RES["battleship"]["per_effort"]
RB = RE["bs"]
bs = {}
for e in EFF:
    v = B[e]
    p = v["pooled"]
    g = RB["per_effort"][e]
    bs[e] = {"games": v["n_games"], "Gamma": r(p["Gamma"]["est"]), "Gamma_lo": r(p["Gamma"]["lo"]),
             "Gamma_hi": r(p["Gamma"]["hi"]), "s": r(p["s"]["est"]), "shots": r(v["n_shots"]["est"], 2),
             "questions": r(v["n_questions"]["est"], 2), "Gamma_conv_star": r(p["Gamma_conv_star_full"]["est"]),
             "conv_loss": r(-p["conv_loss_full"]["est"]),
             # exact conversion gap per shot (p_max - p_chosen under the exact posterior; deterministic)
             "gap": r(g["gap"]["est"], 5), "gap_lo": r(g["gap"]["lo"], 5), "gap_hi": r(g["gap"]["hi"], 5),
             "at_argmax": r(g["at_max"]["est"]), "C3_exact_p": r(g["C3_exact_t_p"], 5),
             "q_bits_expected": r(v["q_bits_expected"]["est"], 2),
             "tok": round(v["cost"]["per_task"]["output_tokens"]), "usd": r(v["cost"]["per_task"]["cost_usd"], 3),
             "wall": round(v["cost"]["per_task"]["wall_s"]),
             "session_Gamma": RB["per_session_Gamma"][e], "loso_range": [r(min(RB["leave_one_session_out"][e])),
                                                                      r(max(RB["leave_one_session_out"][e]))],
             "session_boot_ci95": RB["session_boot_ci95"][e]}
num["bs"] = bs
num["bs_ref_Gamma"] = r(RB["reference_Gamma"])
num["bs_contrasts"] = RB["contrasts"]
num["bs_med_to_max"] = {k: RB["contrasts"]["max-medium"][k] for k in ("dGamma", "board_ci95", "board_ci90",
                                                                      "session_ci95", "board_p_le0")}
num["bs_tok_ratio_max_over_med"] = r(bs["max"]["tok"] / bs["medium"]["tok"], 1)
num["bs_tok_ratio_max_over_low"] = r(bs["max"]["tok"] / bs["low"]["tok"], 1)
num["bs_usd_ratio_max_over_med"] = r(bs["max"]["usd"] / bs["medium"]["usd"], 1)
num["bs_gap_range"] = [min(bs[e]["gap"] for e in EFF), max(bs[e]["gap"] for e in EFF)]
num["bs_argmax_range"] = [min(bs[e]["at_argmax"] for e in EFF), max(bs[e]["at_argmax"] for e in EFF)]
num["bs_Gconv_low_to_med"] = [bs["low"]["Gamma_conv_star"], bs["medium"]["Gamma_conv_star"]]
num["bs_contamination"] = RB["contamination_excess_hits"]
num["bs_question_bits"] = RB["contamination_question_bits"]
num["bs_C1b"] = RB["C1b"]
num["bs_P3_replication"] = RB["P3_replication"]

# ------------------------------------------------------------------ logic effort sweep
L = RES["logic"]
RL = RE["logic"]
lg = {}
for e in EFF:
    v = L["per_effort"][e]
    w = RL["per_effort"][e]
    lg[e] = {"n": v["n"], "k": v["successes"], "s": r(v["s"]), "s_lo": r(v["s_ci95"][0]),
             "s_hi": r(v["s_ci95"][1]), "Gamma": r(v["Gamma"]), "queries": r(v["mean_queries"], 2),
             "s_conv": r(v["s_conv_posterior_map"]), "conv_loss": r(w["conv_loss_bits"]),
             "conv_loss_ci95": w["conv_loss_ci95"], "C3_p": r(w["C3_p"]),
             "fails": len(w["fails"]), "fails_greedy": len(w["fails_also_greedy"]),
             "p_vs_greedy_tasks": r(w["binom_p_less_vs_s_ref_tasks"]), "C1b_p": r(w["C1"]["p_C1b"]),
             "verdict": w["C1"]["verdict"],
             "tok": round(v["cost"]["per_task"]["output_tokens"]), "usd": r(v["cost"]["per_task"]["cost_usd"], 3),
             "wall": round(v["cost"]["per_task"]["wall_s"])}
num["logic"] = lg
num["logic_s0"] = L["s0"]
num["logic_ceiling_bits"] = r(L["ceiling_log2_inv_s0"])
num["logic_greedy_tasks"] = {"s": RL["greedy_on_tasks"]["s"], "k": RL["greedy_on_tasks"]["successes_mean"],
                             "post_map": RL["greedy_on_tasks"]["mean_post_map"],
                             "failed": RL["greedy_on_tasks"]["tasks_failed_every_seed"],
                             "seeds": RL["greedy_on_tasks"]["seeds"], "Gamma": r(l2(RL["greedy_on_tasks"]["s"] / L["s0"]))}
num["logic_greedy_prior"] = {"s": L["Gamma_star_16_lower"]["s"], "n": L["Gamma_star_16_lower"]["n"]}
num["logic_random_tasks"] = RL["random_on_tasks"]["s"]
num["logic_tasks_in_table"] = RL["tasks_in_prior_table"]
num["logic_pooled"] = {"k": RL["pooled"]["k"], "n": RL["pooled"]["n"],
                       "p_vs_greedy_tasks": RL["pooled"]["binom_p_less_vs_s_ref_tasks"],
                       "p_vs_greedy_prior_draws": float(stats.binomtest(RL["pooled"]["k"], RL["pooled"]["n"], 0.948,
                                                                        alternative="less").pvalue)}
num["logic_contrasts"] = RL["contrasts"]
num["logic_tok_ratio_max_over_low"] = r(lg["max"]["tok"] / lg["low"]["tok"], 1)
num["logic_tok_ratio_max_over_med"] = r(lg["max"]["tok"] / lg["medium"]["tok"], 1)
num["logic_s_conv_range"] = [min(lg[e]["s_conv"] for e in EFF), max(lg[e]["s_conv"] for e in EFF)]
num["logic_sessions"] = RL["per_session_successes"]

# ------------------------------------------------------------------ airfoil
A = RES["airfoil"]
RA = RE["airfoil"]
S0R = RA["s0_R"]
num["af_s0_tat"] = A["s0_tat_prior"]
num["af_s0_fixed"] = A["s0_fixed"]
num["af_s0_R"] = S0R
num["af_best_rule"] = RA["best_rule"]
num["af_rules"] = {k: {kk: v[kk] for kk in ("prior_k", "prior_n", "s_prior", "s_prior_hi95_one_sided", "fresh_k")}
                   for k, v in RA["rules"].items()}
num["af_ceiling_R"] = r(RA["ceiling_R"])
num["af_ceiling_textbook"] = r(l2(1 / A["s0_tat_prior"]))
RF = RA["references_fresh"]
cells = {}
for c in ["A0", "A4", "B0", "C1", "C2", "C4", "C8"]:
    v = A["cells"][c]
    ref = v["reference_at_N"]
    N = v["N"]
    seeded_rule = RF["curves"]["bo_seeded_rule"][RF["N"].index(N)] if N in RF["N"] else None
    seeded_agent = RF["curves"]["bo_seeded_agentB0"][RF["N"].index(N)] if (N in RF["N"] and c[0] == "C") else None
    cells[c] = {"N": N, "k": v["successes"], "n": v["n"], "s": r(v["s"]), "s_lo": r(v["s_ci95"][0]),
                "s_hi": r(v["s_ci95"][1]), "Gamma_R": r(RA["cells"][c]["Gamma_R"]),
                "Gamma_textbook": r(v["Gamma_vs_s0_tat_prior"]),
                "calls": r(v["mean_calls"], 3), "polar_cpu": r(v["mean_polar_cpu_s"], 2),
                "bo_tat": r(ref["bo_tat"]), "bo_plain": r(ref["bo_plain"]), "bo_rule": r(seeded_rule),
                "bo_agent": r(seeded_agent),
                "tok": round(v["cost"]["per_task"]["output_tokens"]), "usd_cell": r(v["cost"]["cost_usd"], 2),
                "wall": round(v["cost"]["per_task"]["wall_s"]), "failed": v["failed_criteria"],
                "C1": RA["C1_vs_exact_optimum"][c]}
num["af"] = cells
num["af_eff_own_baseline"] = {c: {k: r(v[k]) for k in ("bits_per_call", "bits_per_polar_cpu_s",
                                                         "dGamma_vs_baseline_bits", "mean_calls")}
                              | {"baseline": v["baseline"]} for c, v in A["call_efficiency"].items()}
num["af_refs_fresh"] = RF
num["af_paired"] = RA["paired"]
num["af_cert"] = RA["certificates"]
num["af_A0_effort"] = {e: {"k": v["successes"], "n": v["n"], "s": r(v["s"]),
                           "tok": round(v["cost"]["per_task"]["output_tokens"]),
                           "usd": r(v["cost"]["per_task"]["cost_usd"], 3)} for e, v in A["A0_effort"].items()}
num["af_A0_effort_tests"] = RA["A0_effort"]
num["af_knife_edge"] = RA["knife_edge_original_protocol"]
num["af_spec_leak"] = RA["spec_leak"]
num["af_robust"] = RE.get("robust", {})
num["af_C1"] = RA["C1_vs_exact_optimum"]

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
        k1 = sum(first)
        order[cell] = {"first_half": [k1, len(first)], "second_half": [sum(second), len(second)],
                       "first_task": [sum(firsttask), len(firsttask)],
                       "first_half_cert_bits_textbook": r(l2(cp_lower(k1, len(first)) / A["s0_tat_prior"]), 2)
                       if k1 else None,
                       "first_half_cert_bits_R": r(max(0.0, l2(cp_lower(k1, len(first)) / S0R)), 2) if k1 else None}
    json.dump(order, open(order_file, "w"), indent=1)
num["af_order"] = json.load(open(order_file)) if os.path.exists(order_file) else None

# ------------------------------------------------------------------ sessions, time order, refusal, multiplicity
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
    b["cost_usd"] += v["cost_usd"]          # summed exactly, rounded once below
    b["wall_h"] += v["wall_s"] / 3600
for b in num["sessions_by_block"].values():
    b["cost_usd"], b["wall_h"] = round(b["cost_usd"], 2), round(b["wall_h"], 2)
num["time_order"] = RE["sessions"]["time_order"]
num["max_effort_airfoil"] = RE["sessions"]["max_effort_airfoil"]
mx = num["max_effort_airfoil"]
num["cost_upper_if_truncated_calls_at_cap"] = r(RES["totals"]["cost_usd"] + mx["unrecorded_cost_upper_usd"], 2)
num["tokens_upper_if_truncated_calls_at_cap"] = RES["totals"]["output_tokens"] + mx["unrecorded_output_tokens_upper"]
num["holm"] = RE["stats"]

# ------------------------------------------------------------------ theory numerics (quoted; tolerant of schema updates)
TB = {}
try:
    TB["littlestone_checks"] = TH["littlestone"]["random_binary"]["n_checks"] + TH["littlestone"]["random_ternary"]["n_checks"]
    TB["littlestone_violations"] = TH["littlestone"]["random_binary"]["violations"] + TH["littlestone"]["random_ternary"]["violations"]
    TB["sparse_equal"] = [(x["k"], x["d"], x["N"]) for x in TH["littlestone"]["sparse"]]
    TB["sim_priced_random_checks"] = TH["sim_priced"]["random"]["n"]
    TB["toy_s0"] = r(TH["sim_priced"]["toy"]["s0"], 3)
    TB["toy_table"] = {k: r(v["Gamma"], 3) for k, v in TH["sim_priced"]["toy"]["table"].items()}
    TB["toy_Rexp"] = {k.split(",")[0]: r(v["R_exp"], 2) for k, v in TH["sim_priced"]["toy"]["table"].items()}
    TB["toy_Rsim"] = {k.split(",")[1]: r(v["R_sim"], 2) for k, v in TH["sim_priced"]["toy"]["table"].items()}
    TB["circuit"] = {k: [r(x, 3) for x in TH["circuit_budget"][k]["curve"]] for k in
                     ("clean-parity", "noisy-parity", "noisy-majority", "blackwell-id", "blackwell-perm")}
    TB["circuit_Gstar"] = {k: r(TH["circuit_budget"][k]["Gamma_star"], 3) for k in
                           ("clean-parity", "noisy-parity", "noisy-majority")}
    TB["bs_compute"] = [{"samples": x["samples"], "Gamma": r(x["Gamma"], 2), "Gstar_own": r(x["Gamma_star_own"], 2),
                         "conv": r(x["conversion_loss_bits"], 2)} for x in TH["battleship_compute"]["rows"]]
    TB["bs_compute_s0"] = r(TH["battleship_compute"]["s0"], 3)
    TB["bs_compute_boards"] = TH["battleship_compute"]["n_boards"]
except KeyError as ex:  # theory files are owned by the theory scripts; record, do not fail
    TB["error"] = f"missing key {ex}"
dp = TH.get("diagnostic_power", {})
TB["diag_power"] = {k: dp[k] for k in ("confusion", "n_needed") if k in dp} or \
    {n: dp[n] for n in ("50", "100", "200", "400", "800") if n in dp}
num["theory"] = TB
json.dump(num, open(OUT_JSON, "w"), indent=1)

# ------------------------------------------------------------------ figures
plt.rcParams.update({"font.size": 9, "axes.titlesize": 9.5, "legend.fontsize": 7.5})
from matplotlib.ticker import LogLocator, NullFormatter, ScalarFormatter  # noqa: E402

fig, ax = plt.subplots(1, 3, figsize=(10.4, 3.9))
ABBR = {"low": "L", "medium": "M", "high": "H", "xhigh": "X", "max": "Mx"}
# Battleship
x = [bs[e]["tok"] for e in EFF]
y = [bs[e]["Gamma"] for e in EFF]
yerr = [[bs[e]["Gamma"] - bs[e]["Gamma_lo"] for e in EFF], [bs[e]["Gamma_hi"] - bs[e]["Gamma"] for e in EFF]]
ax[0].errorbar(x, y, yerr=yerr, marker="o", capsize=3, color="C0", label="agent $\\Gamma$ (board-bootstrap CI)")
ax[0].plot(x, [bs[e]["Gamma_conv_star"] for e in EFF], "s--", color="C1", ms=4,
           label="$\\Gamma^*$ of own transcript")
ax[0].axhline(num["bs_ref_Gamma"], ls=":", color="k", label="myopic max-information reference\n(a lower bound on $\\Gamma^*_k$)")
ax[0].set_xscale("log")
ax[0].set_ylim(1.15, 1.8)
ax[0].set_title("Battleship (18 boards per level)")
ax[0].set_ylabel("control (bits per shot)")
ax[0].set_xlabel("output tokens per game")
for e, xx in zip(EFF, x):
    ax[0].annotate(ABBR[e], (xx, 1.17), ha="center", fontsize=7, color="0.3")
ax[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=1, frameon=False)
# logic
x = [lg[e]["tok"] for e in EFF]
y = [lg[e]["s"] for e in EFF]
yerr = [[lg[e]["s"] - lg[e]["s_lo"] for e in EFF], [lg[e]["s_hi"] - lg[e]["s"] for e in EFF]]
ax[1].errorbar(x, y, yerr=yerr, marker="o", capsize=3, color="C0", label="agent success (Clopper-Pearson)")
ax[1].plot(x, [lg[e]["s_conv"] for e in EFF], "s--", color="C1", ms=4, label="posterior-MAP rate of own queries")
ax[1].axhline(num["logic_greedy_tasks"]["s"], ls=":", color="k", label="greedy Bayes queries, same 20 tasks")
ax[1].axhline(num["logic_greedy_prior"]["s"], ls="-.", color="0.6", lw=0.9,
              label="greedy Bayes queries, 1000 prior draws")
ax[1].set_xscale("log")
ax[1].set_ylim(0.4, 1.02)
ax[1].set_title("Digital logic (20 tasks per level)")
ax[1].set_ylabel("success rate")
ax[1].set_xlabel("output tokens per task")
for e, xx in zip(EFF, x):
    ax[1].annotate(ABBR[e], (xx, 0.42), ha="center", fontsize=7, color="0.3")
ax[1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=1, frameon=False)
# airfoil A0
ae = num["af_A0_effort"]
lv = ["low", "medium", "high"]
x = [ae[e]["tok"] for e in lv]
y = [ae[e]["s"] for e in lv]
lo = [A["A0_effort"][e]["s_ci95"][0] for e in lv]
hi = [A["A0_effort"][e]["s_ci95"][1] for e in lv]
ax[2].errorbar(x, y, yerr=[[a - b for a, b in zip(y, lo)], [b - a for a, b in zip(y, hi)]], marker="o",
               capsize=3, color="C0", label="agent success, no calls")
ax[2].axhline(S0R, ls=":", color="k", label="untuned thin-airfoil window rule")
ax[2].axhline(A["s0_tat_prior"], ls="-.", color="0.6", lw=0.9, label="textbook argmax design")
xmax = max(x) * 2.2
ax[2].plot([xmax], [0.03], marker="x", color="C3", ms=7, ls="none", label="max: no data (4/4 attempts\ntruncated, then refused)")
ax[2].set_xscale("log")
ax[2].set_xlim(min(x) / 1.6, xmax * 1.6)
ax[2].set_ylim(0, 1.02)
ax[2].set_title("Airfoil, $N=0$ (24 tasks per level)")
ax[2].set_ylabel("success rate")
ax[2].set_xlabel("output tokens per task")
for e, xx in zip(lv, x):
    ax[2].annotate(ABBR[e], (xx, 0.9), ha="center", fontsize=7, color="0.3")
ax[2].annotate("Mx", (xmax, 0.9), ha="center", fontsize=7, color="0.3")
ax[2].legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=1, frameon=False)
for a in ax:
    a.xaxis.set_minor_formatter(NullFormatter())
    a.xaxis.set_major_locator(LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
    a.xaxis.set_major_formatter(ScalarFormatter())
    a.ticklabel_format(axis="x", style="plain")
fig.tight_layout()
fig.savefig(os.path.join(P4, "figs", "fig_effort.pdf"))
fig.savefig(os.path.join(os.environ.get("TMPDIR", "/tmp"), "fig_effort_check.png"), dpi=110)
plt.close(fig)

# airfoil simulator budget
fig, ax = plt.subplots(figsize=(7.9, 3.4))
lad = RF["N"]
xs = [0.5 if n == 0 else n for n in lad]
lab = {"bo_textbook": "GP-BO, textbook mean", "bo_constant": "GP-BO, constant mean",
       "bo_seeded_rule": "GP-BO seeded with window rule", "bo_seeded_agentB0": "GP-BO from agent's B0 design"}
sty = {"bo_textbook": ("C1", "--"), "bo_constant": ("C2", "--"), "bo_seeded_rule": ("C0", "-."),
       "bo_seeded_agentB0": ("C3", ":")}
for k in ["bo_textbook", "bo_constant", "bo_seeded_rule", "bo_seeded_agentB0"]:
    ax.plot(xs, RF["curves"][k], ls=sty[k][1], color=sty[k][0], label="reference: " + lab[k])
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
ax.axhline(S0R, ls=":", color="k", lw=0.9, label="window rule $s_0$ (400 prior tasks)")
ax.set_xscale("log", base=2)
ax.set_xticks(xs)
ax.set_xticklabels(["0"] + [str(n) for n in lad[1:]])
ax.set_xlabel("simulator budget $N$ (XFOIL calls per task)")
ax.set_ylabel("success rate (24 tasks)")
ax.set_ylim(-0.02, 1.04)
ax.legend(fontsize=7, loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False)
fig.tight_layout()
fig.savefig(os.path.join(P4, "figs", "fig_airfoil.pdf"))
fig.savefig(os.path.join(os.environ.get("TMPDIR", "/tmp"), "fig_airfoil_check.png"), dpi=110)
plt.close(fig)

# circuit budget (Gamma*_T, Blackwell failure)
if "circuit" in TB:
    fig, ax = plt.subplots(figsize=(4.6, 2.8))
    T = list(range(1, 12))
    C = TB["circuit"]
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
def ci(lo, hi, d=2):
    return "[%s, %s]" % (f(lo, d), f(hi, d))


tl = [r"\begin{table}[t]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{4pt}",
      r"\resizebox{\linewidth}{!}{%", r"\begin{tabular}{@{}lrrrrrrr@{}}", r"\toprule",
      r"\multicolumn{8}{@{}l}{\emph{Battleship, set T, exact answers, goal: hit with this shot (18 games per level)}}\\",
      r"effort & \shortstack[r]{output\\tokens/game} & \shortstack[r]{USD/\\game} & \shortstack[r]{$\Gamma$ (bits/shot)\\{}[95\% CI]} & shots & \shortstack[r]{$\Gamma^*$ own\\transcript} & \shortstack[r]{posterior gap\\per shot} & \shortstack[r]{$\Delta\Gamma$ vs low\\{}[95\% CI]}\\",
      r"\midrule"]
for e in EFF:
    v = bs[e]
    c_ = RB["contrasts"].get(e + "-low")
    d = "--" if e == "low" else "$%+.2f$ [$%.2f$, $%.2f$]" % (c_["dGamma"], c_["board_ci95"][0], c_["board_ci95"][1])
    tl.append("%s & %s & %s & %s %s & %s & %s & %s & %s\\\\" % (
        e, "{:,}".format(v["tok"]), f(v["usd"]), f(v["Gamma"]), ci(v["Gamma_lo"], v["Gamma_hi"]),
        f(v["shots"], 1), f(v["Gamma_conv_star"]), f(v["gap"], 4), d))
tl += [r"\midrule",
       r"\multicolumn{8}{@{}l}{\emph{Digital logic, fresh set, $K=16$ one-bit queries, $s_0=0.0014$ (20 tasks per level)}}\\",
       r"effort & \shortstack[r]{output\\tokens/task} & \shortstack[r]{USD/\\task} & \shortstack[r]{success\\{}[95\% CI]} & \shortstack[r]{$\Gamma$\\(bits)} & \shortstack[r]{MAP rate of\\own queries} & \shortstack[r]{conversion\\loss (bits)} & \shortstack[r]{failures (also\\failed by greedy)}\\",
       r"\midrule"]
for e in EFF:
    v = lg[e]
    tl.append("%s & %s & %s & %d/%d %s & %s & %s & $%+.2f$ & %d (%d)\\\\" % (
        e, "{:,}".format(v["tok"]), f(v["usd"]), v["k"], v["n"], ci(v["s_lo"], v["s_hi"]), f(v["Gamma"]),
        f(v["s_conv"]), v["conv_loss"], v["fails"], v["fails_greedy"]))
gt = num["logic_greedy_tasks"]
tl += [r"\bottomrule", r"\end{tabular}}",
       (r"\caption{Effort sweep (\texttt{claude-opus-5-5}, reasoning only). Tokens are output tokens (thinking, visible text and tool arguments); costs are the harness's estimates. "
        r"Battleship: $\Gamma=\log_2(s/s_0)$ pooled over shots with per-board $s_0$, cluster bootstrap over boards; ``$\Gamma^*$ own transcript'' is the control of the greedy shot under the exact posterior given the agent's own observations; "
        r"the posterior gap is the mean of $p_{\max}-p_{\mathrm{chosen}}$ per shot under the exact posterior (the exact conversion loss, deterministic given the transcript); $\Delta\Gamma$ is a paired board bootstrap. "
        r"Myopic max-information reference (P3): %s bits per shot. "
        r"Logic: Clopper--Pearson intervals; the MAP rate is the posterior probability of the most likely function given the agent's own 16 answers, averaged over tasks; conversion loss $\log_2(\text{MAP rate}/s)$ (negative: success above it, by sampling noise). "
        r"Greedy Bayes queries on the same 20 tasks: %d/20 (mean MAP rate %s), failing the same three tasks for every tie-break seed. Source: \file{results/paper\_numbers.json}.}") % (
           f(num["bs_ref_Gamma"]), round(gt["k"]), f(gt["post_map"])),
       r"\label{tab:effort}", r"\end{table}"]
open(os.path.join(P4, "tab_effort.tex"), "w").write("\n".join(tl) + "\n")

ta = [r"\begin{table}[t]", r"\centering\footnotesize", r"\setlength{\tabcolsep}{3.5pt}",
      r"\resizebox{\linewidth}{!}{%", r"\begin{tabular}{@{}llrrrrrrrrr@{}}", r"\toprule",
      r"condition & $N$ & \shortstack[r]{success\\{}[95\% CI]} & \shortstack[r]{$\Gamma$ vs\\rule (bits)} & \shortstack[r]{calls\\used} & \shortstack[r]{XFOIL\\CPU-s} & \shortstack[r]{GP-BO\\(textbook)} & \shortstack[r]{GP-BO\\(rule seed)} & \shortstack[r]{GP-BO\\(agent seed)} & \shortstack[r]{output\\tokens/task} & \shortstack[r]{USD\\(cell)}\\",
      r"\midrule"]
names = {"A": "A reasoning", "B": "B own code", "C": "C code + sim."}
for c in ["A0", "A4", "B0", "C1", "C2", "C4", "C8"]:
    v = cells[c]
    ta.append("%s & %d & %d/24 %s & %s & %s & %s & %s & %s & %s & %s & %s\\\\" % (
        names[c[0]], v["N"], v["k"], ci(v["s_lo"], v["s_hi"]), f(v["Gamma_R"]), f(v["calls"]), f(v["polar_cpu"], 1),
        f(v["bo_tat"]), f(v["bo_rule"]), "--" if v["bo_agent"] is None else f(v["bo_agent"]),
        "{:,}".format(v["tok"]), f(v["usd_cell"])))
ta += [r"\bottomrule", r"\end{tabular}}",
       (r"\caption{Airfoil with a simulator budget (fresh committed set of 24 tasks, \texttt{claude-opus-5-5} at medium effort, two sessions of 12 tasks per cell). "
        r"$\Gamma=\log_2(s/s_0)$ against the untuned thin-airfoil window rule ($s_0=%s$ on 400 prior tasks; ceiling %s bits); against the textbook argmax design of the first draft ($s_0=0.035$) every $\Gamma$ is %s bits larger. "
        r"XFOIL CPU-s: CPU seconds of the polars the calls required, per task. GP-BO columns: success of Bayesian-optimisation reference agents with the same budget $N$ on the same tasks, with the textbook model as prior mean, and with that prior but the window rule's design (rule seed) or the agent's own condition-B design (agent seed, condition C only) as zero-call submission and first query. Source: \file{results/paper\_numbers.json}.}") % (
           f(S0R, 4), f(RA["ceiling_R"]), f(l2(S0R / A["s0_tat_prior"]))),
       r"\label{tab:airfoil}", r"\end{table}"]
open(os.path.join(P4, "tab_airfoil.tex"), "w").write("\n".join(ta) + "\n")
# Holm family (appendix)
HN = {"bs_medium_gt_low": "Battleship: medium $>$ low (board bootstrap, one-sided)",
      "bs_max_gt_low": "Battleship: max $>$ low (board bootstrap, one-sided)",
      "bs_max_vs_medium_two_sided": "Battleship: max vs medium (two-sided)",
      "bs_contamination_excess_hits": "Battleship: excess hits $\\ne0$ (contamination)",
      "bs_contamination_question_bits": "Battleship: excess question information $\\ne0$",
      "logic_max_gt_low_mcnemar": "Logic: max $>$ low (McNemar, one-sided)",
      "logic_max_vs_medium_mcnemar": "Logic: max vs medium (McNemar, two-sided)",
      "logic_pooled_below_greedy_tasks": "Logic: pooled success $<$ greedy on the tasks (one-sided)",
      "af_A0_high_gt_low": "Airfoil A0: high $>$ low (McNemar, one-sided)",
      "af_A0_medium_vs_high": "Airfoil A0: medium vs high (McNemar, two-sided)",
      "af_cert_A0_vs_best_rule": "Airfoil A0 $>$ window rule (binomial, one-sided)",
      "af_cert_B0_vs_best_rule": "Airfoil B0 $>$ window rule (binomial, one-sided)"}
H = RE["stats"]
rows_h = []
for k in sorted(H["raw"], key=lambda k: H["raw"][k]):
    lab = HN.get(k) or ("Airfoil " + k[3:].replace("_vs_", " vs ") + " (McNemar, two-sided)")
    pr = H["raw"][k]
    rows_h.append("%s & %s & %s%s\\\\" % (lab, ("$<10^{-4}$" if pr < 1e-4 else ("%.4f" % pr if pr < 0.01 else "%.3f" % pr)),
                                          "%.3f" % H["holm"][k] if H["holm"][k] >= 0.001 else "$<0.001$",
                                          " $\\ast$" if H["holm"][k] < 0.05 else ""))
th = [r"\begin{table}[h]", r"\centering\footnotesize", r"\begin{tabular}{@{}lrr@{}}", r"\toprule",
      r"test & raw $p$ & Holm-adjusted $p$\\", r"\midrule"] + rows_h + [
      r"\bottomrule", r"\end{tabular}",
      r"\caption{The family of %d inferential tests quoted in Section~\ref{sec:experiments}, with Holm's step-down adjustment ($\ast$: below 0.05 after adjustment). Bootstrap $p$-values have resolution $10^{-4}$. Source: \file{results/paper\_numbers.json} (\texttt{holm}).}" % H["family_size"],
      r"\label{tab:holm}", r"\end{table}"]
open(os.path.join(P4, "tab_holm.tex"), "w").write("\n".join(th) + "\n")

# blind rules (appendix)
RN = {"textbook_argmax": "textbook argmax (first draft's $s_0$)", "window_fp": "window rule, least textbook drag ($R$)",
      "window_centre": "window rule, aim at window centre", "window_fp_cd": "window rule, prefer drag below stated cap",
      "window_a0": "window rule, handbook slope 0.1/deg", "window_a0_centre": "handbook slope, aim at centre",
      "window_a0_cd": "handbook slope, prefer drag below cap"}
trr = [r"\begin{table}[h]", r"\centering\footnotesize", r"\begin{tabular}{@{}lrrr@{}}", r"\toprule",
       r"zero-call rule & prior (of 400) & 95\% upper bound & fresh (of 24)\\", r"\midrule"]
for k in ["textbook_argmax", "window_fp", "window_centre", "window_fp_cd", "window_a0", "window_a0_centre", "window_a0_cd"]:
    v = RA["rules"][k]
    trr.append("%s & %d (%.4f) & %.3f & %d\\\\" % (RN[k], v["prior_k"], v["s_prior"], v["s_prior_hi95_one_sided"], v["fresh_k"]))
trr += [r"\bottomrule", r"\end{tabular}",
        r"\caption{Zero-call design rules for the airfoil family, fixed in the revision before they were evaluated (textbook aerodynamics and the stated specification only; nothing fitted to XFOIL). Prior tasks: the 400 tasks (seed 11) of the reference study. Code: \anonpath{exp/eng/airfoil\_sim/blind\_rules.py}{experiments/airfoil/blind\_rules.py}.}",
        r"\label{tab:rules}", r"\end{table}"]
open(os.path.join(P4, "tab_rules.tex"), "w").write("\n".join(trr) + "\n")

print("wrote", OUT_JSON)
print(json.dumps({k: num[k] for k in ("logic_pooled", "af_order", "bs_med_to_max", "sessions_by_block",
                                      "cost_upper_if_truncated_calls_at_cap")}, indent=1))
print("PASS")
