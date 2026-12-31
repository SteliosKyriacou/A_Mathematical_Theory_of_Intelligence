#!/usr/bin/env python3
"""P2a-d campaign analysis: per family x tier x model x condition success, Gamma, epsilon vs references, ceilings,
acquisition vs conversion (logic, airfoil), experiments, tokens / cost / wall time, Holm-adjusted pairwise model
contrasts (exact McNemar on the 20 paired tasks) and A vs B per model.

  analyze_p2x.py [--fam-analysis]     -> out/results.json, out/results_tables.md
Inputs: sessions.jsonl (per-attempt records with the players' own /state results and Hermes token records),
out/ladders.json (P2a-c references), exp/eng/airfoil_bez/out/references.json (P2d prior references) and the
private set references (<private>/set_refs.json, P2d), per-game acquisition / conversion files written by the
family analyses (out/analysis/<family>/...; see run_family_analyses()).
"""
import argparse
import csv
import itertools
import json
import math
import os
import subprocess
import sys
from collections import defaultdict

import numpy as np
from scipy.stats import binomtest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ENG = os.path.join(REPO, "exp", "eng")
PY = os.path.join(REPO, ".venv", "bin", "python")
sys.path.insert(0, HERE)
import run as RUN  # noqa: E402

OUT = os.path.join(HERE, "out")
AN = os.path.join(OUT, "analysis")
MODELS = {c: RUN.CONFIGS[c][0] for c in "12345"}
FAMDIR = {"logic": ("logic", "p2a", "logic"), "noisy": ("logic", "p2an", "logic_noisy"),
          "control": ("control", "p2b", "control"), "hydraulics": ("fluids", "p2c", "hydraulics"),
          "airfoil": ("airfoil_bez", "p2d", "airfoil_bez")}
PAPER = {"logic": "P2a", "noisy": "P2a", "control": "P2b", "hydraulics": "P2c", "airfoil": "P2d"}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def lg(x, s0):
    return math.log2(x / s0) if x > 0 else float("-inf")


def holm(ps):
    """Holm step-down adjusted p-values (same order as ps)."""
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    adj, run = [0.0] * m, 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i]))
        adj[i] = run
    return adj


def mcnemar(a, b):
    """Exact McNemar (two-sided binomial test on discordant pairs) for paired 0/1 vectors."""
    n10 = sum(1 for x, y in zip(a, b) if x and not y)
    n01 = sum(1 for x, y in zip(a, b) if y and not x)
    if n10 + n01 == 0:
        return 1.0, n10, n01
    return binomtest(n10, n10 + n01, 0.5).pvalue, n10, n01


# ------------------------------------------------------------------ references per family / tier
def references():
    L = json.load(open(os.path.join(OUT, "ladders.json")))

    def row(key, K, agent=None):
        for r in L[key]["rows"]:
            if r["K"] == K and (agent is None or r["agent"] == agent):
                return r
    R = {}
    s0_logic = L["logic_prior"]["s0"]
    for t, K in (("a", 9), ("b", 10)):
        pr, st = row("logic_prior", K, "greedy"), row("logic_set_p2a", K, "greedy")
        R[("logic", t)] = dict(K=K, s0=s0_logic, ref_prior=pr["s_post"], ref_set=st["s"],
                               ceiling=min(1.0, 2 ** K * s0_logic), exact_bound=(0.347 if K == 9 else None),
                               ref_name="info-greedy + MAP")
    for t, K in (("a", 24), ("b", 16)):
        pr, st = row("noisy_prior_p2_n500", K), row("noisy_set_p2an", K)
        R[("noisy", t)] = dict(K=K, s0=s0_logic, ref_prior=pr["s"], ref_set=st["s"], ceiling=1.0,
                               ref_name="noisy info-greedy + MAP")
    for t, K in (("a", 3), ("b", 2)):
        R[("control", t)] = dict(K=K, s0=0.015, ref_prior=row("control_calib", K)["s"],
                                 ref_set=row("control_set_p2b", K)["s"], ceiling=1.0,
                                 ref_name="info-greedy + posterior design")
    for t, K in (("a", 4), ("b", 3)):
        R[("hydraulics", t)] = dict(K=K, s0=0.088, ref_prior=row("fluids_calib", K)["s"],
                                    ref_set=row("fluids_set_p2c", K)["s"], ceiling=1.0,
                                    ref_name="info-greedy + Bayes design")
    A = json.load(open(os.path.join(ENG, "airfoil_bez", "out", "references.json")))
    sr = os.path.join(ENG, "airfoil_bez", "secrets", "private", "p2d", "set_refs.json")
    S = json.load(open(sr))["summary"] if os.path.exists(sr) else {}
    for t, tier in (("a", "hard"), ("b", "medium")):
        a = A["tiers"][tier]
        K = a["K_tier"]
        i = A["ladder"].index(K)
        s = S.get(tier, {})
        R[("airfoil", t)] = dict(K=K, s0=s.get("s0_mean", a["s0_mean"]), s0_prior=a["s0_mean"],
                                 ref_prior=a["agents"]["bayes_decision"]["mean"][i],
                                 ref_set=(s["agents"]["bayes_decision"]["mean"][i] if s else None),
                                 ceiling=(s["ceiling_mean"][i] if s else a["ceiling_mean"][i]),
                                 ceiling_prior=a["ceiling_mean"][i], ref_name="Bayes decision-greedy (library)",
                                 gpbo_tat_set=(s["agents"]["gpbo_tat"]["mean"][i] if s else None))
    return R


# ------------------------------------------------------------------ sessions -> per player
def per_player():
    P = RUN.plan()
    recs = defaultdict(list)
    seen = {}
    allr = [json.loads(line) for line in open(RUN.RECORDS)]
    for r in allr:   # one record per Hermes session: a driver record wins over an 'adopted' duplicate
        sid = r.get("session_id")
        if sid and sid in seen and r.get("status") == "driver_lost":
            continue
        if sid and sid in seen and seen[sid].get("status") == "driver_lost":
            recs[seen[sid]["player"]].remove(seen[sid])
        if sid:
            seen[sid] = r
        if r["player"] in P:
            recs[r["player"]].append(r)
    out = {}
    for pid, s in P.items():
        rs = recs.get(pid, [])
        last = rs[-1] if rs else None
        res = (last or {}).get("results") or {t: dict(submitted=False, queries_used=0, success=None) for t in s["tasks"]}
        tok = defaultdict(float)
        for r in rs:
            h = r.get("hermes") or {}
            for k in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens", "reasoning_tokens",
                      "cost_usd_list", "api_call_count", "tool_call_count"):
                tok[k] += h.get(k) or 0
            tok["wall_s"] += min(r.get("wall_s") or 0, RUN.HARD_TIMEOUT[r["cond"]])   # orphaned sessions: cap at the hard timeout
        out[pid] = dict(s, player=pid, attempts=len(rs), ran=bool(rs), complete=bool(last and last["complete"]),
                        statuses=[r["status"] for r in rs], results=res, tokens=dict(tok))
    return out


# ------------------------------------------------------------------ family analyses (acquisition / conversion)
def run_family_analyses():
    """Run the existing per-set analysis tools on the campaign logs (outputs under out/analysis/<family>/)."""
    for fam, (fdir, tag, ldir) in FAMDIR.items():
        key = os.path.join(ENG, fdir, "secrets", "private", tag, "tasks.json")
        log = os.path.join(HERE, ldir, "data", "referee_log.jsonl")
        out = os.path.join(AN, fam)
        os.makedirs(out, exist_ok=True)
        if fam == "airfoil":
            cmd = [PY, os.path.join(ENG, fdir, "analyze.py"), "--tasks", key, "--log", log, "--out", out,
                   "--workers", "8", "--seed-cache", os.path.join(HERE, ldir, "data", "eval_cache.jsonl")]
        else:
            cmd = [PY, os.path.join(ENG, fdir, "analyze.py"), "--tasks", key, "--log", log, "--out", out]
        env = dict(os.environ)
        if fam == "noisy":
            env["MTI_LOGIC_NOISE"] = "0.1"
        print("$", " ".join(cmd[1:]), flush=True)
        with open(os.path.join(out, "run.log"), "w") as f:
            subprocess.run(["nice", "-n", "10", *cmd], cwd=os.path.join(ENG, fdir), env=env, stdout=f,
                           stderr=subprocess.STDOUT)


def acquisition():
    """Per (player, task): information acquired and the Bayes converter's posterior success on the player's own
    observations, plus the posterior success of the submitted design, where the family analysis computes them."""
    A = {}
    p = os.path.join(AN, "airfoil", "per_game.json")
    if os.path.exists(p):
        for r in json.load(open(p)):
            A[(r["player"], r["task"])] = dict(I_bits=r["I_bits"], s_post_bayes=r["s_post_lib"], s_post_design=r["s_post"],
                                                s_prior_design=r.get("s_prior"))
    for fam in ("logic", "noisy"):
        p = os.path.join(AN, fam, "ai_per_game.csv")
        if not os.path.exists(p):
            continue
        for r in csv.DictReader(open(p)):
            f = lambda k: (float(r[k]) if r.get(k) not in (None, "", "None") else None)  # noqa: E731
            A[(r["player"], r["task"])] = dict(I_bits=f("I_bits"), s_post_bayes=f("post_map"),
                                                s_post_design=f("design_post_prob"))
    return A


# ------------------------------------------------------------------ main tables
def cell_stats(players, fam, tier, cfg, cond, R, ACQ):
    ps = [p for p in players.values() if p["family"] == fam and p["tier"] == tier and p["config"] == cfg and
          p["cond"] == cond]
    tasks = RUN.task_ids(fam, tier)
    succ, used, sub = {}, [], 0
    for p in ps:
        for t, v in p["results"].items():
            succ[t] = bool(v.get("success"))
            used.append(v.get("queries_used") or 0)
            sub += bool(v.get("submitted"))
    vec = [succ.get(t, False) for t in tasks]
    n, k = len(tasks), sum(vec)
    ref = R[(fam, tier)]
    s = k / n
    lo, hi = wilson(k, n)
    tok = defaultdict(float)
    for p in ps:
        for kk, vv in p["tokens"].items():
            tok[kk] += vv
    acq = [ACQ.get((p["player"], t)) for p in ps for t in p["tasks"]]
    acq = [a for a in acq if a]
    d = dict(family=fam, paper=PAPER[fam], tier=tier, K=ref["K"], config=cfg, model=MODELS[cfg], cond=cond,
             sessions=len(ps), sessions_ran=sum(p["ran"] for p in ps), sessions_complete=sum(p["complete"] for p in ps),
             attempts=sum(p["attempts"] for p in ps), n_tasks=n, submitted=sub, successes=k, s=s, ci95=[lo, hi],
             Gamma=lg(s, ref["s0"]), Gamma_ci95=[lg(lo, ref["s0"]), lg(hi, ref["s0"])],
             eps_set=(ref["ref_set"] - s) if ref.get("ref_set") is not None else None,
             eps_prior=ref["ref_prior"] - s,
             dGamma_set=(lg(ref["ref_set"], ref["s0"]) - lg(s, ref["s0"])) if ref.get("ref_set") and s > 0 else None,
             s_over_ceiling=s / ref["ceiling"], mean_experiments=float(np.mean(used)) if used else None,
             cost_usd=tok["cost_usd_list"], cost_per_task=tok["cost_usd_list"] / n,
             output_tokens=tok["output_tokens"], total_tokens=sum(tok[x] for x in ("input_tokens", "output_tokens",
                                                                                     "cache_read_tokens", "cache_write_tokens")),
             wall_s=tok["wall_s"], wall_per_task_s=tok["wall_s"] / n, success_vector=vec)
    if acq:
        d["acq_n"] = len(acq)
        d["mean_I_bits"] = float(np.mean([a["I_bits"] for a in acq if a["I_bits"] is not None])) \
            if any(a["I_bits"] is not None for a in acq) else None
        sb = [a["s_post_bayes"] for a in acq if a["s_post_bayes"] is not None]
        sd = [a["s_post_design"] for a in acq if a["s_post_design"] is not None]
        d["acq_s_post_bayes"] = float(np.mean(sb)) if sb else None       # acquisition: Bayes converter on own data
        d["conv_s_post_design"] = float(np.mean(sd)) if sd else None     # conversion: own design under own posterior
        d["conversion_ratio"] = (d["conv_s_post_design"] / d["acq_s_post_bayes"]) if sb and sd and np.mean(sb) > 0 else None
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fam-analysis", action="store_true", help="(re)run the family analysis tools first")
    a = ap.parse_args()
    if a.fam_analysis:
        run_family_analyses()
    R = references()
    players = per_player()
    ACQ = acquisition()
    cells = []
    for fam, F in RUN.FAMILIES.items():
        for tier in F["tiers"]:
            for cond in "AB":
                for cfg in "12345":
                    cells.append(cell_stats(players, fam, tier, cfg, cond, R, ACQ))
    C = {(c["family"], c["tier"], c["config"], c["cond"]): c for c in cells}
    contrasts, avb = [], []
    for fam, F in RUN.FAMILIES.items():
        for tier in F["tiers"]:
            for cond in "AB":
                pairs = list(itertools.combinations("12345", 2))
                pv = [mcnemar(C[(fam, tier, x, cond)]["success_vector"], C[(fam, tier, y, cond)]["success_vector"])
                      for x, y in pairs]
                adj = holm([p[0] for p in pv])
                for (x, y), (p, n10, n01), q in zip(pairs, pv, adj):
                    contrasts.append(dict(family=fam, tier=tier, cond=cond, model_1=MODELS[x], model_2=MODELS[y],
                                          s_1=C[(fam, tier, x, cond)]["s"], s_2=C[(fam, tier, y, cond)]["s"],
                                          only_1=n10, only_2=n01, p=p, p_holm=q))
            pv = [mcnemar(C[(fam, tier, c, "A")]["success_vector"], C[(fam, tier, c, "B")]["success_vector"])
                  for c in "12345"]
            adj = holm([p[0] for p in pv])
            for c, (p, n10, n01), q in zip("12345", pv, adj):
                avb.append(dict(family=fam, tier=tier, model=MODELS[c], s_A=C[(fam, tier, c, "A")]["s"],
                                s_B=C[(fam, tier, c, "B")]["s"], only_A=n10, only_B=n01, p=p, p_holm=q))
    tot = sum(p["tokens"].get("cost_usd_list", 0) for p in players.values())
    res = dict(references={"%s/%s" % k: v for k, v in R.items()}, cells=cells, contrasts=contrasts, a_vs_b=avb,
               totals=dict(sessions_planned=len(players), sessions_ran=sum(p["ran"] for p in players.values()),
                           sessions_complete=sum(p["complete"] for p in players.values()),
                           attempts=sum(p["attempts"] for p in players.values()), cost_usd_list=tot,
                           wall_s=sum(p["tokens"].get("wall_s", 0) for p in players.values())))
    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    write_md(res)
    print(json.dumps(res["totals"]))


def f3(x, nd=2):
    return "-" if x is None else ("-inf" if x == float("-inf") else f"{x:.{nd}f}")


def write_md(res):
    L = []
    cells = res["cells"]
    for fam, F in RUN.FAMILIES.items():
        for tier in F["tiers"]:
            ref = res["references"]["%s/%s" % (fam, tier)]
            L += [f"### {PAPER[fam]} {fam} tier {tier} (K = {ref['K']}; s0 = {ref['s0']:.4g}; reference "
                  f"{ref['ref_name']}: set {f3(ref.get('ref_set'))}, prior {f3(ref['ref_prior'])}; ceiling "
                  f"{f3(ref['ceiling'], 3)})", "",
                  "| model | cond | s (k/20) [95% CI] | Gamma bits [CI] | eps set / prior | s/ceiling | exp/task | "
                  "I bits | Bayes s_post (acq.) | design s_post (conv.) | USD/task | out tok/task | wall s/task | sessions ok |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
            for cond in "AB":
                for c in [x for x in cells if x["family"] == fam and x["tier"] == tier and x["cond"] == cond]:
                    L.append(f"| {c['model']} | {cond} | {c['s']:.2f} ({c['successes']}/20) [{c['ci95'][0]:.2f}, "
                             f"{c['ci95'][1]:.2f}] | {f3(c['Gamma'])} [{f3(c['Gamma_ci95'][0])}, {f3(c['Gamma_ci95'][1])}] | "
                             f"{f3(c['eps_set'])} / {f3(c['eps_prior'])} | {f3(c['s_over_ceiling'])} | "
                             f"{f3(c['mean_experiments'])} | {f3(c.get('mean_I_bits'))} | {f3(c.get('acq_s_post_bayes'))} | "
                             f"{f3(c.get('conv_s_post_design'))} | {f3(c['cost_per_task'], 3)} | "
                             f"{c['output_tokens'] / 20:.0f} | {c['wall_per_task_s']:.0f} | "
                             f"{c['sessions_complete']}/{c['sessions']} |")
            L.append("")
            sig = [x for x in res["contrasts"] if x["family"] == fam and x["tier"] == tier and x["p_holm"] < 0.05]
            L.append("Holm-adjusted pairwise model contrasts with p_holm < 0.05: " + (
                "; ".join(f"{x['cond']}: {x['model_1']} {x['s_1']:.2f} vs {x['model_2']} {x['s_2']:.2f} "
                          f"(p_holm {x['p_holm']:.3g})" for x in sig) if sig else "none"))
            ab = [x for x in res["a_vs_b"] if x["family"] == fam and x["tier"] == tier]
            L.append("A vs B (exact McNemar, Holm over models): " + "; ".join(
                f"{x['model']} {x['s_A']:.2f}/{x['s_B']:.2f} (p_holm {x['p_holm']:.2g})" for x in ab))
            L.append("")
    open(os.path.join(OUT, "results_tables.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
