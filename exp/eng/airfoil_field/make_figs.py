#!/usr/bin/env python3
"""Paper / README figures of P2e (figs/*.pdf + .png).
  make_figs.py geometry | example | ladder | overlay | all
geometry : fig_geometry_gallery  -- reference (NACA 63-412 fit), Eppler E817 hydrofoil fit, three generator shapes,
           a random 90-coefficient perturbation; camber / thickness-shape coefficient sequences
example  : example_exp_{cp,cf,bl,field}.png -- an experiment return (fields mode figures) for a library shape in a
           prior world (pr000), exactly as the referee renders them
ladder   : fig_ladder -- success vs K per return mode (references, live-XFOIL graded, Wilson CIs), s0, GP-BO;
           fig_bits -- information per experiment per return mode
overlay  : fig_overlay -- Cp and geometry of the blind design vs the field-reading engineer's K = 3 design in the
           true world of one prior task
"""
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geom  # noqa: E402
import gpbo  # noqa: E402
import references as REF  # noqa: E402
import returns as RT  # noqa: E402
import viz2  # noqa: E402
import world as W  # noqa: E402
import xf2  # noqa: E402

FIGS = os.path.join(HERE, "figs")
OUT = os.path.join(HERE, "out")


def save(fig, stem):
    fig.savefig(os.path.join(FIGS, stem + ".pdf"))
    fig.savefig(os.path.join(FIGS, stem + ".png"), dpi=130)
    plt.close(fig)


def geometry():
    L = REF.lib()
    names = list(L.names)
    items = [("NACA 63-412 (reference)", L.V[0])]
    if "fit_e817" in names:
        items.append(("Eppler E817 (fit)", L.V[names.index("fit_e817")]))
    for nm in ("gen005", "gen020", "gen040"):
        if nm in names:
            items.append((nm, L.V[names.index(nm)]))
    v, _, _ = gpbo.decode("coef90", np.random.default_rng(3).uniform(-1, 1, 91))
    items.append(("random 90-coef. perturbation", v))
    viz2.fig_geometry(items, os.path.join(FIGS, "fig_geometry_gallery.pdf"),
                      title="90-coefficient B-spline hydrofoil sections (camber polygon of the reference shown)")
    viz2.fig_geometry(items, os.path.join(FIGS, "fig_geometry_gallery.png"),
                      title="90-coefficient B-spline hydrofoil sections (camber polygon of the reference shown)")


def example():
    L = REF.lib()
    t = REF.prior_tasks(1)["pr000"]
    spec, w = t["spec"], t["world"]
    d = W.derived(spec, w)
    s = list(L.names).index("gen020") if "gen020" in L.names else 1
    a = 2.0 + w["delta"]
    r = xf2.evaluate(L.V[s], d["re"], w["ncrit"], a, fields=True)
    m = RT.measure(r, a, d["sigma"], "example", "pr000", 1)
    sc = RT.scalar(r, d["sigma"], d["V"])
    viz2.all_figs(m, sc, "cruise", os.path.join(FIGS, "example_exp"))
    json.dump({"task": "pr000 (prior sample)", "shape": L.names[s], "alpha": 2.0, "world": w,
               "derived": {k: float(x) for k, x in d.items()}, "scalar": sc},
              open(os.path.join(FIGS, "example_exp.json"), "w"), indent=1)


def ladder():
    R = json.load(open(os.path.join(OUT, "references.json")))
    G = json.load(open(os.path.join(OUT, "gpbo.json"))) if os.path.exists(os.path.join(OUT, "gpbo.json")) else {}
    o = R["prior"]
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    Ks = np.arange(4)
    for k, (m, c) in enumerate((("fields", "C0"), ("images", "C2"), ("scalar", "C3"))):
        y = np.array(o["readers"][m]["success"])
        ci = np.array(o["readers"][m]["ci"])
        ax.errorbar(Ks + 0.05 * (k - 1), y, yerr=[y - ci[:, 0], ci[:, 1] - y], marker="o", color=c, capsize=2,
                    label=f"reader ({m})")
    ax.axhline(o["s0_lib"], color="k", ls=":", lw=0.9, label=f"s0 (library blind value) {o['s0_lib']:.3f}")
    for sp, mk in (("coef90", "x"), ("gen8", "+")):
        if sp in G:
            ks = sorted(int(k) for k in G[sp])
            ys = [G[sp][str(k)]["success"] for k in ks]
            ax.plot([min(k, 3.6) for k in ks], ys, mk + "--", color="0.4", label=f"GP-BO {sp} (K = {', '.join(map(str, ks))})")
    ax.set_xlabel("experiments K")
    ax.set_ylabel("success (live XFOIL, true world)")
    ax.set_xticks([0, 1, 2, 3])
    ax.set_ylim(-0.02, 1.0)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=6)
    ax.set_title(f"P2e references on {o['n']} prior tasks (95 % Wilson CIs)")
    fig.tight_layout()
    save(fig, "fig_ladder")
    fig, ax = plt.subplots(figsize=(4.6, 3.0))
    for k, (m, c) in enumerate((("fields", "C0"), ("images", "C2"), ("scalar", "C3"))):
        b = o["readers"][m]["bits_per_k"]
        ax.plot([1, 2, 3], b, "o-", color=c, label=m)
    ax.axhline(np.log2(4000), color="k", ls=":", lw=0.8, label="particle cap log2 M")
    ax.set_xlabel("experiments K")
    ax.set_ylabel("cumulative information (bits)")
    ax.set_xticks([1, 2, 3])
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7)
    fig.tight_layout()
    save(fig, "fig_bits")


def overlay():
    recs = [json.loads(line) for line in open(os.path.join(OUT, "references_prior.jsonl"))]
    rec = next((r for r in recs if r["readers"]["fields"][-1]["submit"]["success"] and not r["blind"]["graded"]["success"]),
               recs[0])
    L = REF.lib()
    spec, w = rec["spec"], rec["world"]
    d = W.derived(spec, w)
    items = [("blind design", rec["blind"]["shape"], rec["blind"]["alpha"]),
             ("engineer K=3", rec["readers"]["fields"][-1]["submit"]["shape"], rec["readers"]["fields"][-1]["submit"]["alpha"]),
             ("reference section", 0, None)]
    fig, axs = plt.subplots(2, 1, figsize=(6.0, 5.2), gridspec_kw={"height_ratios": [2, 1]})
    for k, (lab, s, a) in enumerate(items):
        v = L.V[s]
        if a is None:     # reference at the alpha giving Cl_req (search)
            best = None
            for aa in np.arange(-2, 6, 0.25):
                rr = xf2.evaluate(v, d["re"], w["ncrit"], aa + w["delta"])
                if rr.get("converged") and (best is None or abs(rr["cl"] - d["cl_req"]) < abs(best[1] - d["cl_req"])):
                    best = (aa, rr["cl"])
            a = best[0]
        r = xf2.evaluate(v, d["re"], w["ncrit"], a + w["delta"], fields=True)
        if not r.get("converged"):
            continue
        cp = r["cp"]
        axs[0].plot(cp[:, 0], -cp[:, 1], color=f"C{k}", lw=1.0,
                    label=f"{lab}: Cl {r['cl']:.3f}, Cd {r['cd']:.5f}, Cm {r['cm']:+.3f}, Cp_min {r['cp_min']:.2f}")
        x, yu, yl = geom.surfaces(v)
        axs[1].plot(x, yu, color=f"C{k}", lw=0.9)
        axs[1].plot(x, yl, color=f"C{k}", lw=0.9)
    axs[0].axhline(d["sigma"] / spec["cav_margin"], color="m", ls=":", lw=0.9, label="cavitation limit sigma/1.15")
    axs[0].set_ylabel("-Cp")
    axs[0].legend(fontsize=6)
    axs[0].grid(alpha=0.3)
    axs[0].set_title(f"{rec['task']}: true world Re {d['re']:.2e}, Ncrit {w['ncrit']:.1f}, delta {w['delta']:+.2f} deg, "
                     f"Cl_req {d['cl_req']:.3f}", fontsize=7)
    axs[1].set_aspect("equal")
    axs[1].set_xlabel("x/c")
    fig.tight_layout()
    save(fig, "fig_overlay")


if __name__ == "__main__":
    os.makedirs(FIGS, exist_ok=True)
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in (("geometry", geometry), ("example", example), ("ladder", ladder), ("overlay", overlay)):
        if what in (name, "all"):
            fn()
            print("done", name, flush=True)
