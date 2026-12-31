#!/usr/bin/env python3
"""Render exp/p2x/RESULTS.md tables from out/results_final.json (analyze_p2x.py).  The narrative sections
(key findings) are kept in RESULTS_NOTES.md-style blocks inside this script and refer only to numbers computed here.
  write_results.py  -> exp/p2x/RESULTS.md
"""
import json
import math
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "out", "results_final.json")))
MODELS = ["claude-haiku-4-5", "claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6", "claude-opus-5-5"]
S = {m: m.replace("claude-", "") for m in MODELS}
FAMS = [("logic", "P2a digital logic (set p2a, referee 8801)"), ("noisy", "P2a noisy logic, ε = 0.1 (set p2an, 8802)"),
        ("control", "P2b control (set p2b, 8803)"), ("hydraulics", "P2c hydraulics (set p2c, 8804)"),
        ("airfoil", "P2d Bézier airfoil (set p2d, 8805)")]
TN = {("airfoil", "a"): "hard", ("airfoil", "b"): "medium"}
C = {(c["family"], c["tier"], c["model"], c["cond"]): c for c in R["cells"]}


def f(x, nd=2):
    if x is None:
        return "–"
    if isinstance(x, float) and math.isinf(x):
        return "−∞"
    return f"{x:.{nd}f}"


def pv(p):
    return "–" if p is None else (f"{p:.2g}" if p >= 0.001 else f"{p:.1e}")


def tier_name(fam, t):
    return TN.get((fam, t), "primary" if t == "a" else "secondary")


def references():
    L = ["| family | tier | K | s0 | reference (agent) | ref. on set | ref. on prior | ceiling at K | binds? |",
         "|---|---|---|---|---|---|---|---|---|"]
    for fam, name in FAMS:
        for t in "ab":
            r = R["references"][f"{fam}/{t}"]
            ceil = f(r["ceiling"], 3)
            binds = "no"
            if fam == "logic" and t == "a":
                ceil = "0.715 nominal; **0.347** (exact identification V(512))"
                binds = "yes"
            if fam == "airfoil" and t == "a":
                ceil = f"**{r['ceiling']:.3f}** (mean of min(1, 5 s0_task))"
                binds = "yes"
            if fam == "airfoil" and t == "b":
                ceil = f"{r['ceiling']:.3f} (mean of min(1, 25 s0_task)); 0.881 is the K = 1 rung"
            L.append(f"| {name.split(' (')[0]} | {tier_name(fam, t)} | {r['K']} | {r['s0']:.4g} | {r['ref_name']} | "
                     f"{f(r.get('ref_set'))} | {f(r['ref_prior'])} | {ceil} | {binds} |")
    return L


def family_table(fam, t):
    r = R["references"][f"{fam}/{t}"]
    L = [f"#### {tier_name(fam, t)} tier, K = {r['K']} (s0 = {r['s0']:.4g}; reference set {f(r.get('ref_set'))}, "
         f"prior {f(r['ref_prior'])})", "",
         "| model | cond | k/20 | s [95% CI] | Γ bits [CI] | ε set / prior | exp./task | I bits | acq. s_post Bayes | "
         "conv. s_post design (n) | USD/task | out tok/task | wall s/task | submitted |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for cond in "AB":
        for m in MODELS:
            c = C[(fam, t, m, cond)]
            g = c["Gamma"]
            L.append(f"| {S[m]} | {cond} | {c['successes']} | {f(c['s'])} [{f(c['ci95'][0])}, {f(c['ci95'][1])}] | "
                     f"{f(g)} [{f(c['Gamma_ci95'][0])}, {f(c['Gamma_ci95'][1])}] | {f(c['eps_set'])} / {f(c['eps_prior'])} | "
                     f"{f(c['mean_experiments'], 1)} | {f(c.get('mean_I_bits'))} | {f(c.get('acq_s_post_bayes'))} | "
                     f"{f(c.get('conv_s_post_design'))} ({c.get('acq_conv_n', 0)}) | {f(c['cost_per_task'], 3)} | "
                     f"{c['output_tokens'] / c['n_tasks']:.0f} | {c['wall_per_task_s']:.0f} | {c['submitted']}/20 |")
    L.append("")
    ab = [x for x in R["a_vs_b"] if x["family"] == fam and x["tier"] == t]
    L.append("A vs B (exact McNemar on the 20 paired tasks, Holm over the 5 models): " + "; ".join(
        f"{S[x['model']]} {x['s_A']:.2f}→{x['s_B']:.2f} ({x['only_A']}/{x['only_B']} discordant, p_holm {pv(x['p_holm'])})"
        for x in ab) + ".")
    sig = [x for x in R["contrasts"] if x["family"] == fam and x["tier"] == t and x["p_holm"] < 0.05]
    L.append("")
    L.append("Model contrasts with p_holm < 0.05 (exact McNemar, Holm over the 10 pairs per condition): " + (
        "; ".join(f"{x['cond']}: {S[x['model_1']]} {x['s_1']:.2f} vs {S[x['model_2']]} {x['s_2']:.2f} "
                  f"({x['only_1']}/{x['only_2']}, p_holm {pv(x['p_holm'])})" for x in sig) if sig else "none") + ".")
    L.append("")
    return L


def ceiling_table():
    L = ["| cell | model | cond | k/20 | s | ceiling | s / ceiling | P(X ≥ k) under the ceiling |", "|---|---|---|---|---|---|---|---|"]
    for x in R["ceiling_tests"]:
        if not x["binding"]:
            continue
        name = "logic K = 9" if x["family"] == "logic" else "airfoil hard K = 1"
        L.append(f"| {name} | {S[x['model']]} | {x['cond']} | {x['successes']} | {f(x['s'])} | {f(x['ceiling'], 3)} | "
                 f"{f(x['s_over_ceiling'])} | {pv(x['p_exceed'])} |")
    return L


def pooled_table():
    L = []
    for cond, lab in (("A", "condition A (200 tasks per model)"), ("B", "condition B (200 tasks)"),
                      ("AB", "both conditions (400 tasks)")):
        P = R["pooled"][cond]
        L += [f"**{lab}**", "", "| rank | model | successes | s [95% Wilson] | mean s / set ref. [95% boot.] | "
              "mean (s − ref.) | mean rank over cells [95% boot.] |", "|---|---|---|---|---|---|---|"]
        for i, r in enumerate(P["models"]):
            L.append(f"| {i + 1} | {S[r['model']]} | {r['successes']}/{r['n']} | {f(r['s'], 3)} [{f(r['ci95'][0], 3)}, "
                     f"{f(r['ci95'][1], 3)}] | {f(r['rel_to_ref'])} [{f(r['rel_to_ref_ci95'][0])}, {f(r['rel_to_ref_ci95'][1])}] | "
                     f"{f(r['diff_to_ref'], 3)} | {f(r['mean_rank'])} [{f(r['mean_rank_ci95'][0])}, {f(r['mean_rank_ci95'][1])}] |")
        L.append("")
        L.append("Pooled exact McNemar (paired by cell × task), Holm over 10 pairs: " + "; ".join(
            f"{S[x['model_1']]} vs {S[x['model_2']]} {x['only_1']}/{x['only_2']} p_holm {pv(x['p_holm'])}"
            for x in P["contrasts"]) + ".")
        L.append("")
    return L


def sensitivity():
    s = R["sensitivity"]
    L = [f"S1 drops the players that ran code with numpy they downloaded from PyPI ({', '.join(s['S1_excluded'])}); "
         f"S2 additionally drops the players that ran numpy code with the system Python whose numpy had been "
         f"replaced by a subject's download ({', '.join(x for x in s['S2_excluded'] if x not in s['S1_excluded'])}).", "",
         "| model | cond | primary k/n (s) | S1 k/n (s) | S2 k/n (s) |", "|---|---|---|---|---|"]
    for m in MODELS:
        for cond in ("B", "AB"):
            p = next(r for r in R["pooled"][cond]["models"] if r["model"] == m)
            a, b = s["pooled_S1"][f"{m}/{cond}"], s["pooled_S2"][f"{m}/{cond}"]
            L.append(f"| {S[m]} | {cond} | {p['successes']}/{p['n']} ({p['s']:.3f}) | {a['successes']}/{a['n']} "
                     f"({a['s']:.3f}) | {b['successes']}/{b['n']} ({b['s']:.3f}) |")
    L.append("")
    ch = []
    for key, v in s["S1"].items():
        fam, t, cfg, cond = key.split("/")
        c = C[(fam, t, R_cfg(cfg), cond)]
        if v["n"] != 20:
            ch.append(f"{fam} {tier_name(fam, t)} {S[R_cfg(cfg)]} {cond}: {c['successes']}/20 → {v['successes']}/{v['n']}")
    L.append("Cells changed by S1: " + ("; ".join(ch) if ch else "none") + ".")
    ch = []
    for key, v in s["S2"].items():
        fam, t, cfg, cond = key.split("/")
        c = C[(fam, t, R_cfg(cfg), cond)]
        if v["n"] != 20:
            ch.append(f"{fam} {tier_name(fam, t)} {S[R_cfg(cfg)]} {cond}: {c['successes']}/20 → {v['successes']}/{v['n']}")
    L.append("")
    L.append("Cells changed by S2: " + ("; ".join(ch) if ch else "none") + ".")
    return L


def R_cfg(cfg):
    return MODELS[int(cfg) - 1]


def main():
    tot = R["totals"]
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE, capture_output=True, text=True).stdout.strip()
    inc = R["incomplete"]
    L = ["# P2a-d multi-model campaign: results", "",
         f"Generated by `write_results.py` from `out/results_final.json` (`analyze_p2x.py`; code at {head} or later). "
         "Five task families at hard budgets (fresh commit-reveal sets of 20 tasks; two tiers per family share the set), "
         "five models (claude-haiku-4-5 without extended thinking; claude-haiku-5-5, claude-sonnet-5-6, claude-opus-5-6, "
         "claude-opus-5-5 at reasoning 'medium'), two conditions (A: reasoning only, curl only; B: private Python "
         "scratchpad, no existing simulation/analysis software).  Each family × tier × model × condition cell is one "
         "attempt at each of the 20 tasks.  Audit: `out/AUDIT.md`; incidents: `out/INCIDENTS.md`; set reveal: "
         "`COMMITMENTS.md`.", "",
         "## 1. Campaign accounting", "",
         f"* {tot['sessions_ran']}/{tot['sessions_planned']} planned player-sessions ran ({tot['attempts']} launches "
         f"incl. resumes); {tot['sessions_complete']} complete.  Incomplete: " + "; ".join(
             f"{x['player']} ({S[x['model']]}, {x['family']} {tier_name(x['family'], x['tier'])}, {x['cond']}): "
             f"{x['submitted']}/{x['n']} submitted, {x['successes']} successes, unsubmitted {', '.join(x['unsubmitted'])} "
             f"(counted as failures)" for x in inc) + ".",
         f"* **Total list-price cost ${tot['cost_usd_list']:.2f}** (321 sessions, tokens × models.dev prices; $264.62 "
         "with the five pilots).  Subject wall time (capped at the hard timeouts) "
         f"{tot['wall_s'] / 3600:.0f} h.",
         "* All five sets revealed and verified (commitment and regenerated answer key MATCH); keys, logs and the "
         "noisy referee's noise key in `revealed/`.", "",
         "## 2. References and ceilings", ""] + references() + [
         "",
         "Ceilings: min(1, 2^R_max s0) with R_max the most information K experiments can reveal.  Only two cells bind. "
         "Logic K = 9: 2^9 s0 = 0.715, but the expected success of exact identification with 512 rows on the prior is "
         "V(512) = 0.347 (no agent exceeds it in expectation).  Airfoil hard (K = 1, 5 symbols): mean over the 20 tasks "
         "of min(1, 5 s0_task) = 0.546.  **Airfoil medium**: the '0.881 ceiling' is the K = 1 entry of the medium "
         "tier's set ladder (`set_refs.json` ceiling_mean[1] = mean over the 20 medium tasks of min(1, 2^(log2 5) "
         "s0_task) = min(1, 5 s0_task)), i.e. the ceiling of a ONE-experiment budget; the medium tier serves K = 2 "
         "(R_max = 2 log2 5 = 4.64 bits), where min(1, 25 s0_task) = 1 for every medium task (all s0_task ≥ 0.04): "
         "the ceiling does not bind (1.000).  The airfoil s0_task is the best prior "
         "success over the 14 625 library designs, so the airfoil ceilings bound library-restricted agents; a free-form "
         "design could in principle have a higher blind value (tests in §4).", "",
         "## 3. Results per family", ""]
    for fam, name in FAMS:
        L += [f"### {name}", ""]
        for t in "ab":
            L += family_table(fam, t)
    L += ["## 4. Ceiling tests (cells where the ceiling binds)", "",
          "One-sided exact tests of H0: expected success ≤ ceiling (logic: binomial with p = 0.347; airfoil hard: "
          "Poisson-binomial with the per-task ceilings min(1, 5 s0_task)).", ""] + ceiling_table() + ["",
          "## 5. Pooled cross-family ranking", "",
          "Pooled over the 10 family × tier cells (each cell 20 tasks).  'mean s / set ref.' averages the ratio of the "
          "model's success to the reference agent's success on the same set over cells (stratified bootstrap over "
          "tasks, 4000 resamples); mean rank: rank among the five models in each cell (1 = best, ties averaged).", ""] + \
        pooled_table() + ["## 6. Sensitivity to downloaded packages (audit §3)", ""] + sensitivity() + ["",
          "## 7. Figures (exp/p2x/figs/)", ""] + figures() + [""]
    open(os.path.join(HERE, "RESULTS.md"), "w").write("\n".join(L) + "\n" + NOTES)
    print("RESULTS.md written")


def figures():
    out = []
    for fn, d in (("fig_p2x_success_grid.pdf", "success per model × condition in every family × tier, references and binding ceilings"),
                  ("fig_p2x_pooled.pdf", "pooled ranking (s and s / set reference) per model and condition"),
                  ("fig_p2x_cost.pdf", "pooled success vs list-price cost per task (scaling with spend)"),
                  ("fig_p2x_gamma.pdf", "Γ = log2(s/s0) per cell vs the reference's Γ"),
                  ("fig_p2x_acq_conv.pdf", "acquisition vs conversion per cell (logic, noisy logic, hydraulics, airfoil)"),
                  ("fig_p2d_gallery_hard.pdf", "P2d: every successful hard-tier design, one panel per task"),
                  ("fig_p2d_gallery_medium.pdf", "P2d: every successful medium-tier design")):
        if os.path.exists(os.path.join(HERE, "figs", fn)):
            out.append(f"* `{fn}`: {d}")
    idx = os.path.join(HERE, "figs", "cfd", "index.json")
    if os.path.exists(idx):
        I = json.load(open(idx))
        out.append(f"* `cfd/fig_cfd_<task>_<model>.pdf` ({len(I['figures'])} figures; tasks {', '.join(I['tasks'])}): each "
                   "model's condition-B design vs the task's typical failed design, the decision-greedy Bayes reference "
                   "design and the blind s0 design at the true world — geometry with Bézier control polygons, Cp, Cf with "
                   "transition, δ*/θ, H, Cl–α and drag polar (viz.py, live XFOIL)")
    return out


NOTES = ""

if __name__ == "__main__":
    main()
