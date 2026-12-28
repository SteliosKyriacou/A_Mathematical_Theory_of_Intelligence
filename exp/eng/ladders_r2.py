#!/usr/bin/env python3
"""Budget-ladder summary and figure for the round-2 revision (reference agents only; no LLM players).

Reads: logic/out/calibration.json + logic/out/ladder.json, control/out/ref_runs.jsonl, fluids/out/ladder.json
(+ data/refs.jsonl for the round-1 K = 2,4,6,8 runs), airfoil/out/ladder.json, and the pilot AI results.
Writes: out/ladder_summary.json and papers/p2_engineering/figs/eng_ladders.pdf (4 panels: s vs K for the references,
the ceiling min(1, 2^{R_max(K)} s0), the attainable-control bracket where computed, and the AI players at the
official budget).
"""
import json
import math
import os
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FIGS = os.path.join(ROOT, "papers", "p2_engineering", "figs")


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def logic():
    cal = json.load(open(os.path.join(HERE, "logic", "out", "calibration.json")))
    s0 = cal["s0"]
    rows = {(r["agent"], r["K"]): {"s": r["s"], "n": r["n"], "s_post": r["mean_post_map"]} for r in cal["rows"]}
    lad = json.load(open(os.path.join(HERE, "logic", "out", "ladder.json")))
    for r in lad["ladder"]["rows"]:
        rows[(r["agent"], r["K"])] = {"s": r["s"], "n": r["n"], "s_post": r["s_post"]}
    out = []
    for K in sorted({k for _, k in rows}):
        g = rows.get(("greedy", K))
        rnd = rows.get(("random", K))
        if K == 0:
            g = {"s": s0, "n": None, "s_post": s0}
        ceil = min(1.0, 2 ** K * s0)
        e = {"K": K, "ceiling": ceil, "Gamma_ceiling": min(K, math.log2(1 / s0))}
        if g:
            e.update(greedy_s=g["s"], greedy_s_post=g["s_post"], greedy_n=g["n"],
                     Gamma_star_lo=math.log2(g["s_post"] / s0), Gamma_star_hi=min(K, math.log2(1 / s0)))
        if rnd:
            e.update(random_s=rnd["s"], random_s_post=rnd["s_post"])
        out.append(e)
    noisy = lad.get("noisy", {}).get("rows", [])
    return {"s0": s0, "ladder": out, "noisy": noisy}


def control():
    rs = [json.loads(line) for line in open(os.path.join(HERE, "control", "out", "ref_runs.jsonl"))]
    s0 = json.load(open(os.path.join(HERE, "control", "out", "s0.json")))["s0"]
    by = defaultdict(list)
    for r in rs:
        if r["set"] == "calib":
            by[(r["agent"], r["K"])].append(r)
    out = []
    for K in range(0, 11):
        e = {"K": K, "ceiling": min(1.0, 2988 ** K * s0) if K else s0}
        for a in ("greedy_post", "random_post", "sweep_post"):
            v = by.get((a, K))
            if v:
                # use the first 30 calibration plants at every K for comparability (K = 10 also has 60)
                v = sorted(v, key=lambda r: r["instance"])[:30]
                k = sum(bool(r["success"]) for r in v)
                e[a] = {"k": k, "n": len(v), "s": k / len(v), "ci": wilson(k, len(v))}
        if K == 0:
            v = by.get(("blind", 0))
            if v:
                k = sum(bool(r["success"]) for r in v)
                e["blind"] = {"k": k, "n": len(v), "s": k / len(v)}
        out.append(e)
    return {"s0": s0, "ladder": out}


def fluids():
    lad = json.load(open(os.path.join(HERE, "fluids", "out", "ladder.json")))
    refs = [json.loads(line) for line in open(os.path.join(HERE, "fluids", "data", "refs.jsonl"))]
    r1 = {}
    for which in ("official", "calib"):
        g = [r for r in refs if r["kind"] == "greedy" and r["set"] == which]
        r1[which] = {K: float(np.mean([r["designs"][str(K)]["success"] for r in g])) for K in (2, 4, 6, 8)}
    return {"s0": lad["s0"], "ladder_official": lad["sets"].get("official"), "round1_greedy": r1}


def airfoil():
    lad = json.load(open(os.path.join(HERE, "airfoil", "out", "ladder.json")))
    return lad["family"]


def figure(res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    summ = json.load(open(os.path.join(HERE, "out", "summary.json")))
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.3))
    # logic
    ax = axes[0]
    L = res["logic"]["ladder"]
    Ks = [e["K"] for e in L]
    ax.plot(Ks, [e["ceiling"] for e in L], "k--", lw=1, label="ceiling")
    ax.plot([e["K"] for e in L if "greedy_s_post" in e], [e["greedy_s_post"] for e in L if "greedy_s_post" in e], "o-",
            color="tab:green", ms=3, label="info-greedy (post.-exp.)")
    ax.plot([e["K"] for e in L if "random_s_post" in e], [e["random_s_post"] for e in L if "random_s_post" in e], "s-",
            color="0.5", ms=3, label="random (post.-exp.)")
    # linear scale: on a log axis the two AI points at K = 16 (0.65 and 1.0) are cramped against the ceiling
    ax.set_title("Logic (MC over the prior)", fontsize=9)
    # control
    ax = axes[1]
    C = res["control"]["ladder"]
    for a, col, lab in (("greedy_post", "tab:green", "info-greedy"), ("random_post", "0.5", "random"),
                        ("sweep_post", "tab:purple", "sweep")):
        pts = [(e["K"], e[a]["s"]) for e in C if a in e]
        if pts:
            ax.plot([p[0] for p in pts], [p[1] for p in pts], "o-", color=col, ms=3, label=lab)
    ax.plot([e["K"] for e in C], [e["ceiling"] for e in C], "k--", lw=1)
    ax.set_title("Control (30 calibration plants)", fontsize=9)
    # fluids
    ax = axes[2]
    F = res["fluids"]["ladder_official"] or []
    # K = 0: the exact blind value s0 = 0.088 over the prior, not the realized 3/20 of the blind design on 20 tasks
    Fs = [res["fluids"]["s0"] if e["K"] == 0 else e["s"] for e in F]
    ax.plot([e["K"] for e in F], Fs, "o-", color="tab:green", ms=3, label="info-greedy (exact design)")
    ax.plot([e["K"] for e in F], [e["ceiling"] for e in F], "k--", lw=1)
    ax.set_title("Hydraulics (20 official tasks)", fontsize=9)
    # airfoil
    ax = axes[3]
    A = res["airfoil"]["uniform"]["ladder"]
    ax.plot([e["K"] for e in A], [e["s_star_hi"] for e in A], "k-", lw=2, alpha=0.3, label="attainable $s^*_K$ (exact/bracket)")
    ax.plot([e["K"] for e in A], [e["decision_greedy"] for e in A], "o-", color="tab:green", ms=3, label="decision-greedy")
    ax.plot([e["K"] for e in A], [e["info_greedy"] for e in A], "s-", color="tab:olive", ms=3, label="info-greedy")
    ax.plot([e["K"] for e in A], [e["ceiling"] for e in A], "k--", lw=1)
    ax.set_title("Airfoil (exact, 20 task specs)", fontsize=9)
    famkey = {0: "logic", 1: "control", 2: "fluids", 3: "airfoil"}
    Kfull = {0: 16, 1: 10, 2: 8, 3: 6}
    for i, ax in enumerate(axes):
        c = summ["families"][famkey[i]]["conditions"]
        ax.plot([Kfull[i] - 0.25], [c["A"]["k"] / c["A"]["n"]], "o", color="tab:orange", ms=6, label="AI, reasoning only (A)")
        ax.plot([Kfull[i] + 0.25], [c["B"]["k"] / c["B"]["n"]], "o", color="tab:blue", ms=6, label="AI + scratchpad (B)")
        ax.set_xlabel("experiment budget $K$", fontsize=8)
        ax.tick_params(labelsize=7)
        ax.set_ylim(-0.02, 1.05)
    axes[0].set_ylabel("success $s$", fontsize=8)
    h, l = axes[0].get_legend_handles_labels()
    axes[0].legend(h[:3], l[:3], fontsize=6, loc="upper left")
    axes[3].legend(fontsize=6, loc="lower right")
    axes[1].legend(fontsize=6, loc="lower right")
    fig.tight_layout()
    os.makedirs(FIGS, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(FIGS, f"eng_ladders.{ext}"), dpi=160)


def main():
    res = {"logic": logic(), "control": control(), "fluids": fluids(), "airfoil": airfoil()}
    json.dump(res, open(os.path.join(HERE, "out", "ladder_summary.json"), "w"), indent=1)
    figure(res)
    print(json.dumps({k: (v if k != "airfoil" else {p: v[p]["ladder"] for p in v}) for k, v in res.items()}, indent=0)[:6000])


if __name__ == "__main__":
    main()
