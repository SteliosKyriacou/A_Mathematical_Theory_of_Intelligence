#!/usr/bin/env python3
"""Paper figures of the Bezier airfoil family (PDF, figs/).

  make_figs.py all | gallery | worlds | overlay | slices | alphabet
  gallery  : figs/fig_geometry_gallery.pdf  reference + library shapes with camber line and Bezier control polygons
  worlds   : figs/fig_world_effects.pdf     reference airfoil polars (Cl-alpha, Cl-Cd, Cm-alpha, Xtr-alpha) in all 12
                                            flows: what the hidden condition changes (no new XFOIL runs)
  overlay  : figs/fig_overlay_pilot_<task>.pdf blind design vs posterior-optimal design after K experiments (decision-
                                            greedy Bayes agent) vs reference, in the task's true world (live XFOIL)
  slices   : figs/fig_slices_pilot_<task>.pdf success-region slices around the overlay design (true world)
  alphabet : figs/fig_symbols.pdf           how the 4 quantised channels partition the 108 worlds for one design
"""
import json
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import bez  # noqa: E402
import refs as R  # noqa: E402
import simlayer as SL  # noqa: E402
import viz  # noqa: E402
import world as W  # noqa: E402

TASKS = os.path.join(W.SECRETS, "tasks.json")


def gallery():
    L = R.Lib()
    names = ["REF2412", "NACA4412fit", "NACA0012fit"] + [n for n in L.names if n.startswith("S")][:5]
    fig, axs = plt.subplots(4, 2, figsize=(7.2, 5.6))
    for ax, nm in zip(axs.ravel(), names):
        if nm not in L.names:
            ax.axis("off")
            continue
        p = L.shapes[L.names.index(nm)]
        viz.draw_geometry(ax, p, "C0")
        q = bez.props(p)
        ax.set_title(f"{nm}: t={q['t_max']:.3f}@{q['x_tmax']:.2f}, camber {q['camber_max']:.3f}, r_le={q['r_le']:.4f}",
                     fontsize=7)
        ax.set_ylim(-0.16, 0.2)
    fig.tight_layout()
    fig.savefig(os.path.join(W.FIGS, "fig_geometry_gallery.pdf"), bbox_inches="tight")
    plt.close(fig)


def worlds():
    fig, axs = plt.subplots(1, 4, figsize=(7.4, 2.3))
    for fi, (re, nc, m) in enumerate(W.FLOWS):
        a = SL.ref_arr(fi)
        c = {3e5: "C0", 1e6: "C1", 3e6: "C2"}[re]
        ls = "-" if nc == 9 else "--"
        # Mach 0.25: hollow circle markers (line styles alone were hard to tell apart at print size)
        mk = dict(marker="o", ms=2.2, mfc="white", markevery=6) if m > 0 else {}
        lw = 0.9
        lab = f"Re={re:.0e}, Ncrit={nc:g}, M={m:g}"
        axs[0].plot(W.GRID, a[0], color=c, ls=ls, lw=lw, label=lab, **mk)
        axs[1].plot(a[1], a[0], color=c, ls=ls, lw=lw, **mk)
        axs[2].plot(W.GRID, a[3], color=c, ls=ls, lw=lw, **mk)
        axs[3].plot(W.GRID, a[4], color=c, ls=ls, lw=lw, **mk)
    axs[0].set_xlabel("α+δ (deg)")
    axs[0].set_ylabel("Cl")
    axs[1].set_xlabel("Cd")
    axs[1].set_xlim(0, 0.03)
    axs[1].set_ylabel("Cl")
    axs[2].set_xlabel("α+δ (deg)")
    axs[2].set_ylabel("Cm,c/4")
    axs[3].set_xlabel("α+δ (deg)")
    axs[3].set_ylabel("x_tr upper")
    for ax in axs:
        ax.tick_params(labelsize=6)
    h, lab = axs[0].get_legend_handles_labels()
    fig.legend(h, lab, fontsize=5, ncol=6, loc="lower center", bbox_to_anchor=(0.5, -0.16))
    fig.suptitle("Reference airfoil (Bézier fit of NACA 2412) in the 12 hidden flows (δ shifts the α axis); "
                 "solid Ncrit = 9, dashed Ncrit = 4, circles M = 0.25", fontsize=7.5)
    fig.tight_layout()
    fig.savefig(os.path.join(W.FIGS, "fig_world_effects.pdf"), bbox_inches="tight")
    plt.close(fig)


def overlay(task=None, K=None):
    L = R.Lib()
    T = json.load(open(TASKS))["tasks"]
    task = task or sorted(t for t in T if t.startswith("bh"))[0]
    t = T[task]
    spec, wi = t["spec"], int(t["world_index"])
    K = K if K is not None else W.TIERS[t["tier"]]["K"]
    S = L.success(spec)
    out, log = R.run_bayes(L, S, wi, "decision", K, np.random.default_rng(0))
    ag = R.Bayes(L, S, "decision", None)
    for (q, si, a), sym in log:
        e = ag.Emeta.index((q, si, a))
        ag.observe(e, sym)
    si, ai, v = ag.decide()
    bayes_d = L.design(si, ai)
    blind_d = t["blind_design"]
    wd = W.world_dict(wi)
    pb = {k: blind_d[k] for k in bez.SHAPE_KEYS}
    pd = {k: bayes_d[k] for k in bez.SHAPE_KEYS}
    res = viz.fig_design(pd, bayes_d["alpha"], wd, os.path.join(W.FIGS, f"fig_overlay_pilot_{task}.pdf"), spec=spec,
                         label=f"Bayes K={K} ({'ok' if S[si, ai, wi] else 'fail'})",
                         compare={"blind s0 design": (pb, blind_d["alpha"]),
                                  "reference": (bez.REFERENCE, viz.ref_alpha(spec, wi))},
                         title=f"task {task} ({t['tier']}): true world Re={wd['re']:.0e} Ncrit={wd['ncrit']:g} "
                               f"M={wd['mach']:g} δ={wd['delta']:+g}°; experiments: "
                               + "; ".join(f"{q}@{L.names[s_]},α={a_:g}→{W.bin_label(q, sy)}"
                                           for (q, s_, a_), sy in [((q, s_, W.ALPHA_LIB[a_]), sy)
                                                                   for (q, s_, a_), sy in log]))
    W.save_json({"task": task, "K": K, "experiments": [[q, L.names[s_], float(W.ALPHA_LIB[a_]), int(sy)]
                                                       for (q, s_, a_), sy in log],
                 "bayes_design": bayes_d, "blind_design": blind_d, "bayes_success": bool(S[si, ai, wi]),
                 "blind_success": t["blind_success_true_world"]},
                os.path.join(W.OUT, f"overlay_pilot_{task}.json"))
    return pd, bayes_d["alpha"], spec, wi, task


def slices(task=None):
    pd, al, spec, wi, task = overlay(task)
    viz.fig_slices(spec, wi, {**pd, "alpha": al}, os.path.join(W.FIGS, f"fig_slices_pilot_{task}.pdf"),
                   n_c=11, keys=("c2", "b3", "r_le"))


def alphabet():
    L = R.Lib()
    si = L.names.index("REF2412")
    ai = int(np.where(np.isclose(W.ALPHA_LIB, 3.0))[0][0])
    fig, axs = plt.subplots(1, 4, figsize=(7.4, 2.2), sharey=True)
    for ax, q in zip(axs, W.QUANTITIES):
        s = L.SYM[q][si, ai].reshape(W.NF, len(W.DELTAS))
        im = ax.imshow(s, cmap="viridis", vmin=0, vmax=W.NC, aspect="auto")
        ax.set_title(q, fontsize=7)
        ax.set_xticks(range(len(W.DELTAS)))
        ax.set_xticklabels([f"{d:g}" for d in W.DELTAS], fontsize=5)
        ax.set_xlabel("δ (deg)", fontsize=6)
    axs[0].set_yticks(range(W.NF))
    axs[0].set_yticklabels([f"{r:.0e},{n:g},{m:g}" for r, n, m in W.FLOWS], fontsize=5)
    fig.colorbar(im, ax=axs, fraction=0.02, label=f"symbol ({W.NC} = NC)")
    fig.suptitle("Experiment symbol of the reference airfoil at α=3° in each of the 108 worlds", fontsize=8, y=1.06)
    fig.savefig(os.path.join(W.FIGS, "fig_symbols.pdf"), bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(W.FIGS, exist_ok=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    arg = sys.argv[2] if len(sys.argv) > 2 else None
    if cmd in ("gallery", "all"):
        gallery()
    if cmd in ("worlds", "all"):
        worlds()
    if cmd in ("alphabet", "all"):
        alphabet()
    if cmd == "overlay":
        overlay(arg)
    if cmd in ("slices", "all"):
        slices(arg)
    print("done")
