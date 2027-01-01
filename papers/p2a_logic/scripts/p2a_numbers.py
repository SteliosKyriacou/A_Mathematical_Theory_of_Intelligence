#!/usr/bin/env python3
"""P2a derived numbers and figures (logic K=9, K=10; noisy logic eps=0.1, K=24, K=16).

Inputs (all tracked in the repository):
  exp/p2x/out/results_final.json          campaign analysis (analyze_p2x.py)
  exp/eng/logic/out/prior_table.npz       10^9-draw tabulation of the logic prior (u = truth tables, c = counts)
  exp/p2x/revealed/p2a/tasks.json         revealed answer key of set p2a (noiseless)
  exp/p2x/revealed/p2an/tasks.json        revealed answer key of set p2an (noisy)
  exp/p2x/revealed/p2a[n]/p2x_reference_per_task.json   reference agent per task
  exp/p2x/out/analysis/{logic,noisy}/ai_per_game.csv    per-game metrics

Outputs:
  papers/p2a_logic/results/p2a_derived.json   every derived number quoted in the paper (cited in NUMBERS.md)
  papers/p2a_logic/figs/*.pdf                 figures
  papers/p2a_logic/tab_*.tex                  result tables

Run:  .venv/bin/python papers/p2a_logic/scripts/p2a_numbers.py   (from the repository root)
"""
import csv
import json
import math
import os
from collections import defaultdict

import numpy as np
from scipy import stats

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = lambda *a: os.path.join(ROOT, *a)  # noqa: E731
OUTD = P("papers", "p2a_logic", "results")
FIGD = P("papers", "p2a_logic", "figs")
TABD = P("papers", "p2a_logic")
os.makedirs(OUTD, exist_ok=True)
os.makedirs(FIGD, exist_ok=True)

R = json.load(open(P("exp", "p2x", "out", "results_final.json")))
MODELS = ["claude-haiku-4-5", "claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6", "claude-opus-5-5"]
SHORT = {m: m.replace("claude-", "") for m in MODELS}
CELLS = [("logic", "a", 9), ("logic", "b", 10), ("noisy", "a", 24), ("noisy", "b", 16)]
D = {}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def holm(ps):
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    adj = [0.0] * m
    run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i]))
        adj[i] = run
    return adj


def cell(fam, tier, model, cond):
    for c in R["cells"]:
        if c["family"] == fam and c["tier"] == tier and c["model"] == model and c["cond"] == cond:
            return c
    raise KeyError((fam, tier, model, cond))


# ------------------------------------------------------------ prior table: V(L) and set typicality
z = np.load(P("exp", "eng", "logic", "out", "prior_table.npz"))
U, C = z["u"], z["c"].astype(np.float64)
W = C / C.sum()
order = np.argsort(-W, kind="stable")
cumw = np.cumsum(W[order])
V = {L: float(cumw[L - 1]) for L in (16, 32, 64, 128, 256, 512, 1024, 2048, 4096)}
D["V"] = V
D["n_functions_table"] = int(len(U))
rank_of = np.empty(len(U), dtype=np.int64)
rank_of[order] = np.arange(1, len(U) + 1)
pos = {int(u): i for i, u in enumerate(U)}  # U is sorted; use searchsorted below instead for speed


def rank_prob(tt_hex):
    x = np.uint64(int(tt_hex, 16))
    k = int(np.searchsorted(U, x))
    if k < len(U) and U[k] == x:
        return int(rank_of[k]), float(W[k])
    return None, 0.0


typ = {}
for tag in ("p2a", "p2an"):
    T = json.load(open(P("exp", "p2x", "revealed", tag, "tasks.json")))["tasks"]
    rows = {}
    for tid, t in sorted(T.items()):
        r, w = rank_prob(t["tt"])
        rows[tid] = dict(rank=r, prob=w, surprisal=(-math.log2(w) if w > 0 else None))
    ranks = [v["rank"] for v in rows.values()]
    typ[tag] = dict(
        per_task=rows,
        in_top512=sum(1 for r in ranks if r is not None and r <= 512),
        in_top1024=sum(1 for r in ranks if r is not None and r <= 1024),
        median_surprisal=float(np.median([v["surprisal"] for v in rows.values() if v["surprisal"] is not None])),
        not_in_table=sum(1 for r in ranks if r is None),
    )
    # binomial probability of at least this many top-L tasks for 20 prior draws
    for L in (512, 1024):
        k = typ[tag][f"in_top{L}"]
        typ[tag][f"p_ge_top{L}"] = float(stats.binom.sf(k - 1, 20, V[L]))
        typ[tag][f"p_le_top{L}"] = float(stats.binom.cdf(k, 20, V[L]))
D["set_typicality"] = {t: {k: v for k, v in d.items() if k != "per_task"} for t, d in typ.items()}
D["set_typicality_per_task"] = {t: d["per_task"] for t, d in typ.items()}

# ------------------------------------------------------------ reference per task (posterior-expected success on the set)
refpt = {}
for tag, Ks in (("p2a", ("9", "10")), ("p2an", ("24", "16"))):
    J = json.load(open(P("exp", "p2x", "revealed", tag, "p2x_reference_per_task.json")))
    for K in Ks:
        if K in J:
            v = J[K]
            refpt[f"{tag}/K{K}"] = dict(
                s_mean=float(np.mean([x["s"] for x in v.values()])),
                s_post_mean=(float(np.mean([x["s_post"] for x in v.values()])) if all("s_post" in x for x in v.values()) else None),
                n=len(v))
D["reference_per_task_summary"] = refpt

# ------------------------------------------------------------ per cell table (from results_final.json)
cells = {}
for fam, tier, K in CELLS:
    for cond in ("A", "B"):
        for m in MODELS:
            c = cell(fam, tier, m, cond)
            lo, hi = wilson(c["successes"], c["n_tasks"])
            cells[f"{fam}/{tier}/{SHORT[m]}/{cond}"] = dict(
                K=K, k=c["successes"], n=c["n_tasks"], s=c["s"], ci=[lo, hi], Gamma=c["Gamma"],
                Gamma_ci=c["Gamma_ci95"], eps_set=c["eps_set"], eps_prior=c["eps_prior"],
                mean_exp=c["mean_experiments"], I_bits=c.get("mean_I_bits"),
                acq=c.get("acq_s_post_bayes"), conv=c.get("conv_s_post_design"), acq_n=c.get("acq_conv_n"),
                cost_task=c["cost_per_task"], out_tok_task=c["output_tokens"] / c["n_tasks"],
                wall_task=c["wall_per_task_s"], submitted=c["submitted"], success_vector=c["success_vector"])
D["cells"] = cells
refs = {k: R["references"][k] for k in ("logic/a", "logic/b", "noisy/a", "noisy/b")}
D["references"] = refs

# ------------------------------------------------------------ ceiling tests against V(2^K) (K=9 and K=10)
ct = {}
for tier, K, L in (("a", 9, 512), ("b", 10, 1024)):
    rows = []
    for cond in ("A", "B"):
        for m in MODELS:
            c = cells[f"logic/{tier}/{SHORT[m]}/{cond}"]
            p = float(stats.binom.sf(c["k"] - 1, 20, V[L]))
            rows.append(dict(model=SHORT[m], cond=cond, k=c["k"], s=c["s"], bound=V[L], ratio=c["s"] / V[L],
                             p_exceed=p, wilson_lo=c["ci"][0], wilson_hi=c["ci"][1]))
    adj = holm([r["p_exceed"] for r in rows])
    for r, a in zip(rows, adj):
        r["p_holm10"] = a
    ct[f"K{K}"] = rows
# all 20 logic cells in one family of tests
allrows = ct["K9"] + ct["K10"]
adj = holm([r["p_exceed"] for r in allrows])
for r, a in zip(allrows, adj):
    r["p_holm20"] = a
D["ceiling_tests"] = ct
# the sample size at which a one-sided test would detect an excess of 0.10 over V with power 0.8 (normal approx.)
def n_needed(p0, d, alpha=0.05, power=0.8):
    za, zb = stats.norm.ppf(1 - alpha), stats.norm.ppf(power)
    p1 = p0 + d
    return math.ceil(((za * math.sqrt(p0 * (1 - p0)) + zb * math.sqrt(p1 * (1 - p1))) / d) ** 2)
D["n_needed_detect_excess_0.10_K9"] = n_needed(V[512], 0.10)
D["n_needed_equivalence_margin_0.05_K9"] = math.ceil((stats.norm.ppf(0.95) + stats.norm.ppf(0.9)) ** 2
                                                         * V[512] * (1 - V[512]) / 0.05 ** 2)

# success on tasks whose true function is inside / outside the top-L functions
split = {}
for tier, K, L in (("a", 9, 512), ("b", 10, 1024)):
    tids = sorted(typ["p2a"]["per_task"].keys())
    inside = [i for i, t in enumerate(tids) if (typ["p2a"]["per_task"][t]["rank"] or 10 ** 9) <= L]
    for cond in ("A", "B"):
        kin = kout = 0
        nin = nout = 0
        for m in MODELS:
            sv = cells[f"logic/{tier}/{SHORT[m]}/{cond}"]["success_vector"]
            for i, s in enumerate(sv):
                if i in inside:
                    kin += s
                    nin += 1
                else:
                    kout += s
                    nout += 1
        split[f"K{K}/{cond}"] = dict(L=L, inside_tasks=len(inside), succ_inside=kin, n_inside=nin,
                                     succ_outside=kout, n_outside=nout)
D["success_by_topL"] = split

# per-task solve counts (10 players per tier: 5 models x 2 conditions)
solve = {}
for fam, tier, K in CELLS:
    tids = sorted(typ["p2a" if fam == "logic" else "p2an"]["per_task"].keys())
    cnt = np.zeros(20, dtype=int)
    for cond in ("A", "B"):
        for m in MODELS:
            cnt += np.array(cells[f"{fam}/{tier}/{SHORT[m]}/{cond}"]["success_vector"], dtype=int)
    solve[f"{fam}/{tier}"] = dict(zip(tids, cnt.tolist()))
D["solves_per_task"] = solve

# ------------------------------------------------------------ A vs B, model contrasts (copied from results_final.json)
D["a_vs_b"] = [x for x in R["a_vs_b"] if x["family"] in ("logic", "noisy")]
D["contrasts_sig"] = [x for x in R["contrasts"] if x["family"] in ("logic", "noisy") and x["p_holm"] < 0.05]

# pooled over the four P2a cells, per model and condition (80 tasks), and A vs B pooled (exact McNemar, Holm over 5)
pool = {}
ab = []
for m in MODELS:
    for cond in ("A", "B"):
        k = sum(cells[f"{f}/{t}/{SHORT[m]}/{cond}"]["k"] for f, t, _ in CELLS)
        lo, hi = wilson(k, 80)
        pool[f"{SHORT[m]}/{cond}"] = dict(k=k, n=80, s=k / 80, ci=[lo, hi])
    onlyA = onlyB = 0
    for f, t, _ in CELLS:
        a = cells[f"{f}/{t}/{SHORT[m]}/A"]["success_vector"]
        b = cells[f"{f}/{t}/{SHORT[m]}/B"]["success_vector"]
        onlyA += sum(1 for x, y in zip(a, b) if x and not y)
        onlyB += sum(1 for x, y in zip(a, b) if y and not x)
    n = onlyA + onlyB
    p = float(stats.binomtest(min(onlyA, onlyB), n, 0.5).pvalue) if n else 1.0
    ab.append(dict(model=SHORT[m], onlyA=onlyA, onlyB=onlyB, p=p))
for r, a in zip(ab, holm([r["p"] for r in ab])):
    r["p_holm"] = a
D["pooled_p2a"] = pool
D["pooled_p2a_a_vs_b"] = ab
# pooled per condition over models (400 tasks)
for cond in ("A", "B"):
    k = sum(pool[f"{SHORT[m]}/{cond}"]["k"] for m in MODELS)
    D[f"pooled_all_models_{cond}"] = dict(k=k, n=400, s=k / 400, ci=list(wilson(k, 400)))

# ------------------------------------------------------------ acquisition / conversion pooled per family x condition
ac = {}
for fam in ("logic", "noisy"):
    for cond in ("A", "B"):
        a = c_ = n = 0.0
        for f, t, _ in CELLS:
            if f != fam:
                continue
            for m in MODELS:
                c = cells[f"{f}/{t}/{SHORT[m]}/{cond}"]
                a += c["acq"] * c["acq_n"]
                c_ += c["conv"] * c["acq_n"]
                n += c["acq_n"]
        ac[f"{fam}/{cond}"] = dict(acq=a / n, conv=c_ / n, n=int(n), ratio=(c_ / a))
D["acq_conv_pooled"] = ac

# per-game: design == posterior MAP, truth == MAP (pooled per family x condition)
pg = {}
for fam, sub in (("logic", "logic"), ("noisy", "noisy")):
    rows = list(csv.DictReader(open(P("exp", "p2x", "out", "analysis", sub, "ai_per_game.csv"))))
    for cond in ("A", "B"):
        rr = [r for r in rows if r["player"][3] == cond]
        dm = sum(1 for r in rr if r["design_is_map"] == "True")
        tm = sum(1 for r in rr if r["truth_is_map"] == "True")
        succ = sum(1 for r in rr if r["success"] == "True")
        gates = np.mean([float(r["gates"]) for r in rr if r["gates"] not in ("", "None")])
        qe = [float(r["query_eff"]) for r in rr if r["query_eff"] not in ("", "None")]
        inv = sum(int(r["invalid_submissions"] or 0) for r in rr)
        used = np.mean([float(r["L_used"]) for r in rr if r["L_used"] not in ("", "None")])
        pg[f"{fam}/{cond}"] = dict(n=len(rr), design_is_map=dm, truth_is_map=tm, success=succ, mean_gates=float(gates),
                                   query_eff=(float(np.mean(qe)) if qe else None), invalid_submissions=inv,
                                   mean_queries_used=float(used))
D["per_game_pooled"] = pg

# ------------------------------------------------------------ sensitivity (logic / noisy cells)
sens = {}
for key in ("S1", "S2"):
    S = R["sensitivity"][key]
    if isinstance(S, list):
        sens[key] = [x for x in S if x.get("family") in ("logic", "noisy")]
    elif isinstance(S, dict):
        sens[key] = {k: v for k, v in S.items() if k.startswith("logic") or k.startswith("noisy")}
sens["S1_excluded"] = R["sensitivity"]["S1_excluded"]
sens["S2_excluded"] = R["sensitivity"]["S2_excluded"]
D["sensitivity"] = sens

# costs
cost = defaultdict(float)
for k, c in cells.items():
    fam = k.split("/")[0]
    cost[fam] += c["cost_task"] * c["n"]
D["cost_usd_list"] = {k: round(v, 2) for k, v in cost.items()}
D["cost_usd_list_total_p2a"] = round(sum(cost.values()), 2)

# realized noise rate and repeated queries in the noisy tier (served answers vs the revealed truth tables)
T = json.load(open(P("exp", "p2x", "revealed", "p2an", "tasks.json")))["tasks"]
nz = defaultdict(lambda: [0, 0, 0])  # queries, flips, repeats
for line in open(P("exp", "p2x", "revealed", "p2an", "referee_log.jsonl")):
    r = json.loads(line)
    if r.get("type") != "query" or r.get("player", "").startswith("test"):
        continue
    tt = int(T[r["task"]]["tt"], 16)
    key = r["player"][3]  # condition letter
    nz[key][0] += 1
    nz[key][1] += int(((tt >> r["row"]) & 1) != int(r["y"]))
    nz[key][2] += int(bool(r.get("repeat")))
tot = [sum(v[i] for v in nz.values()) for i in range(3)]
D["noise_realized"] = dict(queries=tot[0], flips=tot[1], rate=tot[1] / tot[0], repeats=tot[2],
                           by_cond={k: dict(queries=v[0], flips=v[1], repeats=v[2], repeat_share=v[2] / v[0])
                                    for k, v in nz.items()})

json.dump(D, open(os.path.join(OUTD, "p2a_derived.json"), "w"), indent=1, default=float)

# ------------------------------------------------------------ figures
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

COL = {"haiku-4-5": "#8c8c8c", "haiku-5-5": "#4daf4a", "sonnet-5-6": "#377eb8", "opus-5-6": "#e41a1c", "opus-5-5": "#984ea3"}
titles = {("logic", "a"): "logic, $K=9$", ("logic", "b"): "logic, $K=10$",
          ("noisy", "a"): r"noisy logic ($\varepsilon=0.1$), $K=24$", ("noisy", "b"): r"noisy logic ($\varepsilon=0.1$), $K=16$"}
fig, axs = plt.subplots(1, 4, figsize=(13, 3.4), sharey=True)
for ax, (fam, tier, K) in zip(axs, CELLS):
    ref = refs[f"{fam}/{tier}"]
    for j, m in enumerate(MODELS):
        for dx, cond, mk in ((-0.15, "A", "o"), (0.15, "B", "s")):
            c = cells[f"{fam}/{tier}/{SHORT[m]}/{cond}"]
            x = j + dx
            ax.errorbar(x, c["s"], yerr=[[c["s"] - c["ci"][0]], [c["ci"][1] - c["s"]]], fmt=mk, color=COL[SHORT[m]],
                        mfc=("white" if cond == "A" else COL[SHORT[m]]), ms=6, capsize=2, lw=1)
    ax.axhline(ref["ref_set"], color="k", ls="--", lw=1, label="reference (set)")
    ax.axhline(ref["ref_prior"], color="k", ls=":", lw=1, label="reference (prior)")
    if fam == "logic":
        L = 512 if K == 9 else 1024
        ax.axhline(V[L], color="#d95f02", lw=1.6, label=r"$V(2^K)$ (identification bound)")
        if K == 9:
            ax.axhline(min(1, 2 ** 9 * 0.001397), color="#d95f02", lw=1, ls="-.", label=r"$\min(1,2^K s_0)$")
    ax.set_xticks(range(5))
    ax.set_xticklabels([SHORT[m] for m in MODELS], rotation=40, ha="right", fontsize=8)
    ax.set_title(titles[(fam, tier)], fontsize=10)
    ax.set_ylim(0, 1.02)
    ax.grid(axis="y", alpha=0.3)
axs[0].set_ylabel("success $s$ (20 tasks; Wilson 95%)")
h, l = axs[0].get_legend_handles_labels()
from matplotlib.lines import Line2D  # noqa: E402
h += [Line2D([], [], marker="o", color="k", mfc="white", ls=""), Line2D([], [], marker="s", color="k", ls="")]
l += ["A: reasoning only", "B: code scratchpad"]
fig.legend(h, l, loc="upper center", ncol=6, fontsize=8, frameon=False, bbox_to_anchor=(0.5, 1.06))
fig.tight_layout()
fig.savefig(os.path.join(FIGD, "fig_p2a_success.pdf"), bbox_inches="tight")
plt.close(fig)

# acquisition vs conversion
fig, axs = plt.subplots(1, 2, figsize=(8.6, 3.9))
for ax, fam, ttl in ((axs[0], "logic", "logic ($K=9$: circles, $K=10$: triangles)"),
                     (axs[1], "noisy", r"noisy logic ($K=24$: circles, $K=16$: triangles)")):
    for f, t, K in CELLS:
        if f != fam:
            continue
        for m in MODELS:
            for cond in ("A", "B"):
                c = cells[f"{f}/{t}/{SHORT[m]}/{cond}"]
                ax.plot(c["acq"], c["conv"], marker=("o" if t == "a" else "^"), color=COL[SHORT[m]],
                        mfc=("white" if cond == "A" else COL[SHORT[m]]), ms=7, ls="")
    ax.plot([0, 1], [0, 1], color="k", lw=0.8)
    ax.set_xlim(0, 0.9)
    ax.set_ylim(0, 0.9)
    ax.set_xlabel("acquisition: posterior success of the Bayes design\non the player's own observations")
    ax.set_title(ttl, fontsize=9)
    ax.grid(alpha=0.3)
axs[0].set_ylabel("conversion: posterior success\nof the submitted design")
hh = [Line2D([], [], marker="s", color=COL[SHORT[m]], ls="") for m in MODELS]
fig.legend(hh, [SHORT[m] for m in MODELS], loc="upper center", ncol=5, fontsize=8, frameon=False,
           bbox_to_anchor=(0.5, 1.04))
fig.tight_layout()
fig.savefig(os.path.join(FIGD, "fig_p2a_acqconv.pdf"), bbox_inches="tight")
plt.close(fig)

# V(L) curve with ceilings and the served budgets
fig, ax = plt.subplots(figsize=(5.2, 3.4))
Ks = np.arange(0, 15)
Ls = 2 ** Ks
vv = [float(cumw[min(L, len(cumw)) - 1]) for L in Ls]
ax.plot(Ks, np.minimum(1, (2.0 ** Ks) * 0.001397), "-.", color="#d95f02", label=r"$\min(1,2^K s_0)$")
ax.plot(Ks, vv, "-", color="#d95f02", lw=1.8, label=r"$V(2^K)$: mass of the $2^K$ likeliest functions")
ladder = json.load(open(P("exp", "p2x", "out", "ladders.json")))
ax.plot([9, 10], [refs["logic/a"]["ref_prior"], refs["logic/b"]["ref_prior"]], "k^", label="info-greedy reference (prior)")
for tier, K in (("a", 9), ("b", 10)):
    best = max(cells[f"logic/{tier}/{SHORT[m]}/{c}"]["s"] for m in MODELS for c in ("A", "B"))
    ax.plot(K, best, "r*", ms=10, label=("best AI cell (20 tasks)" if K == 9 else None))
ax.axvspan(8.6, 10.4, color="0.9", zorder=0)
ax.set_yscale("log")
ax.set_xlabel("budget $K$ (one-bit queries)")
ax.set_ylabel("success")
ax.legend(fontsize=7, loc="lower right")
ax.grid(alpha=0.3, which="both")
fig.tight_layout()
fig.savefig(os.path.join(FIGD, "fig_p2a_bound.pdf"), bbox_inches="tight")
plt.close(fig)

# ------------------------------------------------------------ LaTeX result tables
def fmtG(g):
    if g is None or (isinstance(g, float) and (math.isinf(g) or math.isnan(g))):
        return r"$-\infty$"
    return f"{g:.2f}"


lines = []
for fam, tier, K in CELLS:
    ref = refs[f"{fam}/{tier}"]
    name = {"logic": "Logic", "noisy": r"Noisy logic ($\varepsilon=0.1$)"}[fam]
    lines.append(r"\midrule")
    lines.append(r"\multicolumn{11}{l}{\textbf{%s, $K=%d$} \quad reference: set %.2f, prior %.2f%s}\\" % (
        name, K, ref["ref_set"], ref["ref_prior"],
        (r"; bound $V(2^{%d})=%.3f$" % (K, V[512 if K == 9 else 1024])) if fam == "logic" else "; ceiling 1"))
    for cond in ("A", "B"):
        for m in MODELS:
            c = cells[f"{fam}/{tier}/{SHORT[m]}/{cond}"]
            g = c["Gamma"]
            gl, gh = c["Gamma_ci"]
            gci = (r"[%s, %s]" % (fmtG(gl), fmtG(gh)))
            lines.append(r"%s & %s & %d & %.2f & [%.2f, %.2f] & %s %s & %.2f & %.1f & %.2f & %.2f & %.3f\\" % (
                SHORT[m], cond, c["k"], c["s"], c["ci"][0], c["ci"][1], fmtG(g), gci, c["s"] - ref["ref_set"], c["mean_exp"],
                c["acq"], c["conv"], c["cost_task"]))
open(os.path.join(TABD, "tab_results_rows.tex"), "w").write("\n".join(lines) + "\n")

lines = []
for key in ("K9", "K10"):
    for r in ct[key]:
        lines.append(r"%s & %s & %s & %d & %.2f & %.3f & %.2f & %.2f & %.3g & %.3g\\" % (
            key.replace("K", "$K=") + "$", r["model"], r["cond"], r["k"], r["s"], r["bound"], r["ratio"],
            r["wilson_lo"], r["p_exceed"], r["p_holm20"]))
    if key == "K9":
        lines.append(r"\midrule")
open(os.path.join(TABD, "tab_ceiling_rows.tex"), "w").write("\n".join(lines) + "\n")

print(json.dumps({k: D[k] for k in ("V", "set_typicality", "reference_per_task_summary", "success_by_topL",
                                     "pooled_p2a_a_vs_b", "acq_conv_pooled", "per_game_pooled", "cost_usd_list",
                                     "n_needed_detect_excess_0.10_K9", "n_needed_equivalence_margin_0.05_K9",
                                     "pooled_all_models_A", "pooled_all_models_B")}, indent=1, default=float))
print(json.dumps(ct, indent=0))
print(json.dumps(solve))
