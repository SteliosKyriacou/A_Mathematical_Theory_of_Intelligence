"""Analyse AI-player logs of the DIGITAL LOGIC referee (data/log.jsonl), mirroring the reference-agent metrics.

  python analyze.py                  # the pilot: deposited log + published key -> out/ and the paper figure
  python analyze.py --include-test   # pipeline check
  python analyze.py --tasks <private>/tasks.json --log <private>/referee_log.jsonl   # a fresh set
Task-set handling (exp/eng/setsel.py): the key is --tasks, else $MTI_TASKS, else the pilot key; a non-pilot analysis
writes to out/sets/<set id>/ (or --out), never to out/ or papers/, and uses the pilot reference agents only when the
key is the pilot key.  Noisy-tier logs (MTI_LOGIC_NOISE > 0; records carry "eps") are analysed with the noisy
likelihood: every answer, including repeats, multiplies the weight of f by (1-eps) or eps.

Per (player, task) [a game = a player's attempt at a task; games without a valid submission count as failures]:
  K_used (distinct rows queried) = L_used bits (deterministic 1-bit answers: Lambda <= 2^K_used),
  success, gates, mismatching rows, submission consistent with the player's own observations,
  I = -log2 P_prior(f consistent with the answers)  (information acquired, from the prior table),
  posterior MAP probability, whether the submitted function == posterior MAP (Bayes-rational conversion),
  query efficiency = sum_t H(answer_t | history) / sum_t max_x H(answer_x | history)  (info-greedy = 1).
Aggregates (per player and pooled): s with Wilson 95% CI, Gamma = log2(s/s0) (CI from Wilson ends),
  mean L_used, eta = Gamma / mean L_used, nominal ceiling min(1, 2^K * s0) (K = budget) and the per-game mean of
  min(1, 2^K_used s0); reference agents (random / greedy, same K) on the same 20 tasks (out/ref_tasks.json) and
  their Monte-Carlo values (out/calibration.json).
Outputs (pilot): out/ai_per_game.csv, out/ai_summary.json, out/ai_report.md, ../../../papers/p2_engineering/figs/eng_logic_s_vs_K.{pdf,png}
"""
import argparse
import csv
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import ROWS  # noqa: E402
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import refauth as _RA  # noqa: E402  (MTI_EXCLUDE_PREFIXES; default "test" = pilot behaviour)

import setsel  # noqa: E402

FIGS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "papers", "p2_engineering", "figs"))

ap = argparse.ArgumentParser()
ap.add_argument("--include-test", action="store_true")
setsel.add_args(ap, os.path.join(HERE, "data", "log.jsonl"))
args = ap.parse_args()
TS = setsel.TaskSet(HERE, args.tasks, args.log, args.out, os.path.join(HERE, "data", "log.jsonl"))
print(TS.banner())
OUT = TS.out
PILOT_OUT = TS.pilot_out

sec = TS.load_key()
K = sec["K"]
S0J = json.load(open(os.path.join(PILOT_OUT, "s0.json")))   # the logic prior and s0 do not depend on the seed
s0 = S0J["s0"]
z = np.load(os.path.join(PILOT_OUT, "prior_table.npz"))
U, W = z["u"], z["c"] / z["c"].sum()


def wilson(k, n, zz=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + zz * zz / n
    c = (p + zz * zz / (2 * n)) / d
    h = zz * math.sqrt(p * (1 - p) / n + zz * zz / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def H2(p):
    p = np.clip(p, 1e-15, 1 - 1e-15)
    return -(p * np.log2(p) + (1 - p) * np.log2(1 - p))


def bitcol(idx, r):
    return ((U[idx] >> np.uint64(r)) & np.uint64(1)).astype(bool)


def game_metrics_noisy(queries, sub, tt, eps):
    """Noisy tier: posterior weight of f is W(f) * prod_t [(1-eps) if f(x_t) == y_t else eps] (repeats included)."""
    lw = np.log(W)
    for r, y in queries:
        lw = lw + np.where(bitcol(np.arange(len(U)), r) == bool(y), math.log(1 - eps), math.log(eps))
    w = np.exp(lw - lw.max())
    w /= w.sum()
    j = int(np.argmax(w))
    fmap, pmap = int(U[j]), float(w[j])
    design = int(sub["design_tt"], 16) if sub else None
    k = np.searchsorted(U, np.uint64(design)) if design is not None else None
    pd = float(w[k]) if design is not None and k < len(U) and U[k] == design else 0.0
    return dict(I_bits=None, n_consistent_table=None, post_map=pmap, truth_is_map=(fmap == tt),
                design_is_map=(design is not None and design == fmap), design_consistent=None,
                design_post_prob=pd, query_eff=None)


def game_metrics(queries, sub, tt):
    idx = np.arange(len(U))
    hs, hmax = [], []
    for r, y in queries:
        w = W[idx]
        tot = w.sum()
        if tot > 0:
            # marginals for all rows (vectorised over rows)
            b = ((U[idx][:, None] >> np.arange(ROWS, dtype=np.uint64)[None, :]) & np.uint64(1)).astype(np.float32)
            p1 = (w.astype(np.float32) @ b) / tot
            hs.append(float(H2(p1[r])))
            hmax.append(float(H2(p1).max()))
        idx = idx[bitcol(idx, r) == bool(y)]
    mass = float(W[idx].sum())
    if len(idx):
        j = int(np.argmax(W[idx]))
        fmap, pmap = int(U[idx[j]]), float(W[idx[j]] / mass)
    else:
        fmap, pmap = None, 0.0
    design = int(sub["design_tt"], 16) if sub else None
    obs_ok = design is not None and all(((design >> r) & 1) == y for r, y in queries)
    return dict(I_bits=(-math.log2(mass) if mass > 0 else None), n_consistent_table=int(len(idx)), post_map=pmap,
                truth_is_map=(fmap == tt), design_is_map=(design is not None and design == fmap),
                design_consistent=obs_ok, design_post_prob=(float(W[np.searchsorted(U, np.uint64(design))] / mass)
                                                            if design is not None and mass > 0 and
                                                            np.searchsorted(U, np.uint64(design)) < len(U) and
                                                            U[np.searchsorted(U, np.uint64(design))] == design and
                                                            obs_ok else 0.0),
                query_eff=(sum(hs) / sum(hmax) if hmax and sum(hmax) > 0 else None))


# ------------------------------------------------------------------ load log
games = defaultdict(lambda: {"queries": [], "sub": None, "invalid_subs": 0, "eps": 0.0})
if os.path.exists(args.log):
    for line in open(args.log):
        r = json.loads(line)
        p = r["player"]
        if _RA.is_excluded(p) and not args.include_test:
            continue
        g = games[(p, r["task"])]
        if r["type"] == "query" and (not r.get("repeat") or r.get("eps")):
            g["queries"].append((r["row"], r["y"]))
            g["eps"] = max(g["eps"], float(r.get("eps") or 0.0))
        elif r["type"] == "submit":
            if r.get("valid"):
                g["sub"] = r
            else:
                g["invalid_subs"] += 1

rows = []
for (p, t), g in sorted(games.items()):
    tt = int(sec["tasks"][t]["tt"], 16)
    m = (game_metrics_noisy(g["queries"], g["sub"], tt, g["eps"]) if g["eps"] > 0
         else game_metrics(g["queries"], g["sub"], tt))
    ku = len(g["queries"])
    rows.append(dict(player=p, task=t, K_used=ku, L_used=ku, submitted=g["sub"] is not None,
                     success=bool(g["sub"] and g["sub"]["success"]),
                     gates=g["sub"]["gates"] if g["sub"] else None,
                     mismatching_rows=g["sub"]["mismatching_rows"] if g["sub"] else None,
                     invalid_submissions=g["invalid_subs"], T1_game=min(1.0, 2 ** ku * s0), **m))
os.makedirs(OUT, exist_ok=True)
if rows:
    with open(os.path.join(OUT, "ai_per_game.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)


def agg(rs):
    n = len(rs)
    k = sum(r["success"] for r in rs)
    s = k / n if n else 0.0
    lo, hi = wilson(k, n)
    L = float(np.mean([r["L_used"] for r in rs])) if rs else 0.0
    G = math.log2(s / s0) if s > 0 else None
    mean = lambda key: (float(np.mean([r[key] for r in rs if r[key] is not None]))  # noqa: E731
                        if any(r[key] is not None for r in rs) else None)
    return dict(games=n, successes=k, s=s, s_ci95=[lo, hi], Gamma=G,
                Gamma_ci95=[math.log2(lo / s0) if lo > 0 else None, math.log2(hi / s0)],
                L_used_mean=L, eta=(G / L if G is not None and L > 0 else None),
                T1_ceiling_budget=min(1.0, 2 ** K * s0), T1_ceiling_mean_used=mean("T1_game"),
                submitted=sum(r["submitted"] for r in rs), mean_I_bits=mean("I_bits"),
                frac_truth_is_map=mean("truth_is_map"), frac_design_is_map=mean("design_is_map"),
                frac_design_consistent=mean("design_consistent"), mean_query_eff=mean("query_eff"),
                mean_gates=mean("gates"))


by_player = defaultdict(list)
for r in rows:
    by_player[r["player"]].append(r)
summary = dict(**({} if TS.is_pilot else {"task_set": TS.header()}), K=K, G=sec["G"], s0=s0, s0_ci95=S0J["s0_ci95_all"], blind_circuit=S0J["blind_circuit"],
               log2_inv_s0=math.log2(1 / s0), pooled=agg(rows) if rows else None,
               players={p: agg(rs) for p, rs in by_player.items()})
ref_path = TS.pilot_only("ref_tasks.json")   # reference agents on THESE tasks (pilot key only, or a per-set copy)
if ref_path:
    ref = json.load(open(ref_path))
    summary["reference_on_tasks"] = {k: {kk: v[kk] for kk in ("K", "successes", "n", "s", "s_ci95", "Gamma", "eta")}
                                     for k, v in ref.items()}
cal_path = os.path.join(PILOT_OUT, "calibration.json")   # prior Monte Carlo: seed-independent
if os.path.exists(cal_path):
    cal = json.load(open(cal_path))
    summary["reference_mc"] = [r for r in cal["rows"] if r["K"] in (0, K)]
json.dump(summary, open(os.path.join(OUT, "ai_summary.json"), "w"), indent=1)

# ------------------------------------------------------------------ report
f = lambda x, d=3: "—" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))  # noqa: E731
lines = [f"# DIGITAL LOGIC — AI player report\n"] + ([] if TS.is_pilot else [TS.banner() + "\n"]) + [
         f"K = {K} queries (1 bit each), G = {sec['G']} gates, s0 = {s0:.6f} (log2 1/s0 = {math.log2(1 / s0):.2f} bits)",
         f"ceiling at full budget: min(1, 2^K s0) = {min(1.0, 2 ** K * s0):.3f}\n",
         "| player | games | succ | s [95% CI] | Γ bits | L_used | η | I bits | truth=MAP | design=MAP | consistent | query eff | gates |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for p, a in list(summary["players"].items()) + ([("POOLED", summary["pooled"])] if rows else []):
    lines.append(f"| {p} | {a['games']} | {a['successes']} | {f(a['s'])} [{f(a['s_ci95'][0])}, {f(a['s_ci95'][1])}] | "
                 f"{f(a['Gamma'], 2)} | {f(a['L_used_mean'], 1)} | {f(a['eta'])} | {f(a['mean_I_bits'], 2)} | "
                 f"{f(a['frac_truth_is_map'], 2)} | {f(a['frac_design_is_map'], 2)} | {f(a['frac_design_consistent'], 2)} | "
                 f"{f(a['mean_query_eff'], 2)} | {f(a['mean_gates'], 1)} |")
if "reference_on_tasks" in summary:
    lines += ["\n## Reference agents on the same 20 tasks\n", "| agent | K | succ/n | s | Γ | η |", "|---|---|---|---|---|---|"]
    for k, v in summary["reference_on_tasks"].items():
        lines.append(f"| {k} | {v['K']} | {v['successes']}/{v['n']} | {f(v['s'])} | {f(v['Gamma'], 2)} | {f(v['eta'])} |")
if "reference_mc" in summary:
    lines += ["\n## Reference agents, Monte Carlo over the prior (same K)\n", "| agent | K | n | s [95% CI] | Γ | η |",
              "|---|---|---|---|---|---|"]
    for v in summary["reference_mc"]:
        lines.append(f"| {v['agent']} | {v['K']} | {v['n']} | {f(v['s'])} [{f(v['s_ci95'][0])}, {f(v['s_ci95'][1])}] | "
                     f"{f(v['Gamma'], 2)} | {f(v['eta'])} |")
open(os.path.join(OUT, "ai_report.md"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))

# ------------------------------------------------------------------ figure: s vs K (reference curves, ceiling, AI points)
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if not TS.figures_allowed():
        print("paper figure not written (not the pilot set)")
    elif os.path.exists(cal_path):
        os.makedirs(FIGS, exist_ok=True)
        cal = json.load(open(cal_path))
        fig, ax = plt.subplots(figsize=(5, 3.6))
        for ag, mk in (("random", "o-"), ("greedy", "s-")):
            pts = sorted((r["K"], r["s"]) for r in cal["rows"] if r["agent"] in (ag, "blind"))
            ax.plot([p[0] for p in pts], [max(p[1], 1e-4) for p in pts], mk, label=f"{ag} + MAP")
        Ks = np.arange(0, 21)
        ax.plot(Ks, np.minimum(1, 2.0 ** Ks * s0), "k--", label=r"ceiling $\min(1,2^K s_0)$")
        for p, a in summary["players"].items():
            if a["s"] > 0:
                ax.plot([a["L_used_mean"]], [a["s"]], "r*", ms=10)
                ax.annotate(p, (a["L_used_mean"], a["s"]), fontsize=7)
        ax.set_yscale("log")
        ax.set_xlabel("queries K (bits of revealable information)")
        ax.set_ylabel("success rate s")
        ax.set_title("Digital logic: black-box circuit synthesis")
        ax.legend(fontsize=7)
        fig.tight_layout()
        for ext in ("pdf", "png"):
            fig.savefig(os.path.join(FIGS, f"eng_logic_s_vs_K.{ext}"), dpi=150)
except Exception as e:  # noqa: BLE001
    print("figure skipped:", e)
