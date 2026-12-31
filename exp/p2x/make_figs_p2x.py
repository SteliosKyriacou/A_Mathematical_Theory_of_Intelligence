#!/usr/bin/env python3
"""Summary figures of the P2a-d campaign (PDF, exp/p2x/figs/), from out/results_final.json (analyze_p2x.py).

  fig_p2x_success_grid.pdf  success s (Wilson 95%) per model, A (open) and B (filled), in each family x tier, with
                            the set reference (solid), prior reference (dashed) and the binding ceilings (red)
  fig_p2x_pooled.pdf        pooled cross-family ranking: s over the 10 cells (Wilson 95%) and s / set reference
                            (stratified bootstrap 95%) per model and condition
  fig_p2x_cost.pdf          pooled s against list-price cost per task (log) per model and condition ("scaling")
  fig_p2x_acq_conv.pdf      acquisition (Bayes converter on the player's own observations) vs conversion (the
                            player's design under its own posterior), per cell, where computable
  fig_p2x_gamma.pdf         Gamma = log2(s / s0) per cell against the reference's Gamma
"""
import json
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FIGS = os.path.join(HERE, "figs")
RES = json.load(open(os.path.join(HERE, "out", "results_final.json")))
MODELS = ["claude-haiku-4-5", "claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6", "claude-opus-5-5"]
SHORT = {m: m.replace("claude-", "") for m in MODELS}
COL = {m: c for m, c in zip(MODELS, ["#9e9ac8", "#6a51a3", "#2171b5", "#cb181d", "#fd8d3c"])}
FAMS = [("logic", "P2a logic"), ("noisy", "P2a noisy logic ε=0.1"), ("control", "P2b control"),
        ("hydraulics", "P2c hydraulics"), ("airfoil", "P2d Bézier airfoil")]
TIERNAME = {("airfoil", "a"): "hard", ("airfoil", "b"): "medium"}
plt.rcParams.update({"font.size": 7, "axes.titlesize": 7, "legend.fontsize": 6, "pdf.fonttype": 42})
CELLS = {(c["family"], c["tier"], c["model"], c["cond"]): c for c in RES["cells"]}


def grid():
    fig, axs = plt.subplots(2, 5, figsize=(7.4, 3.6), sharey=True)
    for j, (fam, name) in enumerate(FAMS):
        for i, tier in enumerate("ab"):
            ax = axs[i, j]
            ref = RES["references"][f"{fam}/{tier}"]
            x = np.arange(5)
            for dx, cond, mk in ((-0.13, "A", "o"), (0.13, "B", "s")):
                for k, m in enumerate(MODELS):
                    c = CELLS[(fam, tier, m, cond)]
                    ax.errorbar(k + dx, c["s"], yerr=[[c["s"] - c["ci95"][0]], [c["ci95"][1] - c["s"]]], fmt=mk,
                                ms=3.2, color=COL[m], mfc=("white" if cond == "A" else COL[m]), lw=0.7, capsize=1.2)
            if ref.get("ref_set") is not None:
                ax.axhline(ref["ref_set"], color="0.3", lw=0.8)
            ax.axhline(ref["ref_prior"], color="0.3", lw=0.8, ls="--")
            if fam == "logic" and tier == "a":
                ax.axhline(0.347, color="red", lw=0.8, ls=":")
            if fam == "airfoil" and tier == "a":
                ax.axhline(ref["ceiling"], color="red", lw=0.8, ls=":")
            tn = TIERNAME.get((fam, tier), "primary" if tier == "a" else "secondary")
            ax.set_title(f"{name}\n{tn}, K = {ref['K']}" if i == 0 else f"{tn}, K = {ref['K']}", fontsize=6.5)
            ax.set_xticks(x)
            ax.set_xticklabels([SHORT[m] for m in MODELS], rotation=60, fontsize=5) if i == 1 else ax.set_xticklabels([])
            ax.set_ylim(-0.03, 1.03)
            ax.grid(axis="y", lw=0.3, alpha=0.5)
        axs[0, 0].set_ylabel("success s (of 20)")
        axs[1, 0].set_ylabel("success s (of 20)")
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="o", ls="", color="k", mfc="white", ms=3.5, label="A: reasoning only"),
         Line2D([], [], marker="s", ls="", color="k", ms=3.5, label="B: code scratchpad"),
         Line2D([], [], color="0.3", lw=0.8, label="reference on this set"),
         Line2D([], [], color="0.3", lw=0.8, ls="--", label="reference on the prior"),
         Line2D([], [], color="red", lw=0.8, ls=":", label="binding ceiling")]
    fig.legend(handles=h, loc="lower center", ncol=5, bbox_to_anchor=(0.5, -0.04), frameon=False)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(os.path.join(FIGS, "fig_p2x_success_grid.pdf"), bbox_inches="tight")
    plt.close(fig)


def pooled():
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.4))
    for dx, cond, mk in ((-0.2, "A", "o"), (0.0, "B", "s"), (0.2, "AB", "D")):
        rows = {r["model"]: r for r in RES["pooled"][cond]["models"]}
        for k, m in enumerate(MODELS):
            r = rows[m]
            fc = "white" if cond == "A" else (COL[m] if cond == "B" else "0.6")
            axs[0].errorbar(k + dx, r["s"], yerr=[[r["s"] - r["ci95"][0]], [r["ci95"][1] - r["s"]]], fmt=mk, ms=3.5,
                            color=COL[m], mfc=fc, lw=0.8, capsize=1.5, label=cond if k == 0 else None)
            lo, hi = r["rel_to_ref_ci95"]
            axs[1].errorbar(k + dx, r["rel_to_ref"], yerr=[[r["rel_to_ref"] - lo], [hi - r["rel_to_ref"]]], fmt=mk,
                            ms=3.5, color=COL[m], mfc=fc, lw=0.8, capsize=1.5)
    axs[0].set_ylabel("pooled success (200 tasks per condition)")
    axs[1].set_ylabel("mean over cells of s / set reference")
    axs[1].axhline(1, color="0.3", lw=0.8)
    for ax in axs:
        ax.set_xticks(range(5))
        ax.set_xticklabels([SHORT[m] for m in MODELS], fontsize=6)
        ax.grid(axis="y", lw=0.3, alpha=0.5)
    axs[0].legend(title="condition (AB: both, 400 tasks)", fontsize=6, title_fontsize=6)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig_p2x_pooled.pdf"), bbox_inches="tight")
    plt.close(fig)


def cost():
    fig, ax = plt.subplots(figsize=(3.6, 2.7))
    for m in MODELS:
        for cond, mk in (("A", "o"), ("B", "s")):
            cs = [c for c in RES["cells"] if c["model"] == m and c["cond"] == cond]
            usd = sum(c["cost_usd"] for c in cs) / sum(c["n_tasks"] for c in cs)
            r = next(r for r in RES["pooled"][cond]["models"] if r["model"] == m)
            ax.errorbar(usd, r["s"], yerr=[[r["s"] - r["ci95"][0]], [r["ci95"][1] - r["s"]]], fmt=mk, ms=4,
                        color=COL[m], mfc="white" if cond == "A" else COL[m], lw=0.8, capsize=1.5)
            ax.annotate(SHORT[m] if cond == "B" else "", (usd, r["s"]), fontsize=5, xytext=(3, 3),
                        textcoords="offset points")
    ax.set_xscale("log")
    ax.set_xlabel("list-price USD per task (pooled over the 10 cells)")
    ax.set_ylabel("pooled success")
    ax.set_title("success vs cost (open: A reasoning only, filled: B code)")
    ax.grid(lw=0.3, alpha=0.5)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig_p2x_cost.pdf"), bbox_inches="tight")
    plt.close(fig)


def acq_conv():
    fams = [f for f, _ in FAMS if any(c.get("acq_s_post_bayes") is not None for c in RES["cells"] if c["family"] == f)]
    if not fams:
        return
    fig, axs = plt.subplots(1, len(fams), figsize=(1.9 * len(fams), 2.1), squeeze=False)
    for ax, fam in zip(axs[0], fams):
        for c in RES["cells"]:
            if c["family"] != fam or c.get("acq_s_post_bayes") is None:
                continue
            ax.plot(c["acq_s_post_bayes"], c["conv_s_post_design"], "o" if c["tier"] == "a" else "^", ms=3.5,
                    color=COL[c["model"]], mfc="white" if c["cond"] == "A" else COL[c["model"]])
        ax.plot([0, 1], [0, 1], color="0.5", lw=0.6)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_aspect("equal")
        ax.set_title(dict(FAMS)[fam], fontsize=6.5)
        ax.set_xlabel("acquisition: Bayes s_post\non own observations", fontsize=6)
    axs[0, 0].set_ylabel("conversion: own design s_post", fontsize=6)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig_p2x_acq_conv.pdf"), bbox_inches="tight")
    plt.close(fig)


def gamma():
    fig, ax = plt.subplots(figsize=(3.6, 3.0))
    for c in RES["cells"]:
        ref = RES["references"][f"{c['family']}/{c['tier']}"]
        if ref.get("ref_set") is None or c["s"] <= 0:
            continue
        gref = math.log2(ref["ref_set"] / ref["s0"])
        ax.plot(gref, c["Gamma"], "o" if c["cond"] == "B" else "o", ms=3, color=COL[c["model"]],
                mfc="white" if c["cond"] == "A" else COL[c["model"]], alpha=0.85)
    lim = [0, 10]
    ax.plot(lim, lim, color="0.5", lw=0.6)
    ax.set_xlabel("Γ of the reference on the set (bits)")
    ax.set_ylabel("Γ = log2(s / s0) of the model (bits; cells with s > 0)")
    ax.grid(lw=0.3, alpha=0.5)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig_p2x_gamma.pdf"), bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(FIGS, exist_ok=True)
    grid()
    pooled()
    cost()
    acq_conv()
    gamma()
    print("figures ->", FIGS)
