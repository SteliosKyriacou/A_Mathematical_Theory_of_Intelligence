#!/usr/bin/env python3
"""New figures of the P2e preliminary report (prior tasks only).  Reads ../data/{designs,world}.pkl written by
compute.py and the recorded reference results; writes exp/eng/airfoil_field/figs/prelim_*.{pdf,png} and copies them
to ../figs/.

  $CFD/bin/python figs.py [world|tasks|ladder|all]
"""
import json
import os
import pickle
import shutil
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
AF = os.path.abspath(os.path.join(HERE, "..", "..", "..", "exp", "eng", "airfoil_field"))
sys.path.insert(0, AF)
import fieldrec as FR  # noqa: E402
import geom  # noqa: E402
import simlayer as SL  # noqa: E402

DATA = os.path.join(HERE, "..", "data")
PFIG = os.path.join(HERE, "..", "figs")
AFIG = os.path.join(AF, "figs")
plt.rcParams.update({"font.size": 7.5, "axes.titlesize": 7.5, "axes.labelsize": 7.5, "legend.fontsize": 6.2,
                     "xtick.labelsize": 6.8, "ytick.labelsize": 6.8, "pdf.fonttype": 42, "axes.grid": True,
                     "grid.alpha": 0.3})
COL = {"blind": "0.35", "engineer": "C0", "scalar": "C3", "GP-BO": "C2", "ref": "C1"}
CHECKS = ["cruise_converged", "lift_ok", "drag_ok", "cavitation_ok", "trim_ok", "takeoff_lift_ok", "no_stall_ok",
          "spar_ok", "te_ok", "rle_ok"]
CHECK_LAB = ["cruise conv.", "lift ±4 %", "Cd ≤ 0.95 Cd_ref", "cavitation", "trim |Cm|", "take-off lift",
             "no stall", "spar t(0.35)", "TE 1 mm", "LE radius"]


def key(label):
    for k in ("blind", "engineer", "scalar", "GP-BO"):
        if label.startswith(k):
            return k
    return "ref"


def short(label):
    return {"blind": "blind (K=0)", "engineer": "engineer, fields (K=1)", "scalar": "scalar reader (K=1)",
            "GP-BO": "GP-BO 91-D (K=10)"}[key(label)]


def save(fig, stem):
    for ext in ("pdf", "png"):
        p = os.path.join(AFIG, f"{stem}.{ext}")
        fig.savefig(p, dpi=150 if ext == "png" else None)
        shutil.copy(p, os.path.join(PFIG, f"{stem}.{ext}"))
    plt.close(fig)
    print("wrote", stem, flush=True)


def split(x):
    ile = int(np.argmin(x))
    return slice(0, ile + 1), slice(ile, len(x))


# ------------------------------------------------------------------ hidden world in the fields
def world():
    D = pickle.load(open(os.path.join(DATA, "world.pkl"), "rb"))
    res, meta, spec = D["res"], D["meta"], D["spec"]
    fig, axs = plt.subplots(2, 2, figsize=(7.2, 5.4))
    # (a) Cf, Ncrit
    ax = axs[0, 0]
    for k, (nc, c) in enumerate(((2.0, "C3"), (5.5, "C1"), (9.0, "C0"))):
        r = res[f"ncrit{nc}"]
        bl = r["bl"]
        up, _ = split(bl[:, 1])
        ax.plot(bl[up, 1], bl[up, 6], color=c, lw=0.9, label=f"Ncrit {nc:g}: x_tr {r['xtr_top']:.2f}, Cd {r['cd']:.4f}")
        ax.axvline(r["xtr_top"], color=c, ls=":", lw=0.8)
    ax.set_ylim(-0.0005, 0.008)
    ax.set_xlabel("x/c")
    ax.set_ylabel("Cf (upper surface)")
    ax.set_title("(a) inflow turbulence Ncrit moves transition and drag")
    ax.legend(loc="upper right")
    # (b) H
    ax = axs[0, 1]
    for nc, c in ((2.0, "C3"), (5.5, "C1"), (9.0, "C0")):
        bl = res[f"ncrit{nc}"]["bl"]
        up, _ = split(bl[:, 1])
        ax.plot(bl[up, 1], bl[up, 7], color=c, lw=0.9, label=f"Ncrit {nc:g}")
    for T, ls in ((5.0, "--"), (28.0, "-.")):
        r = res[f"T{T}"]
        bl = r["bl"]
        up, _ = split(bl[:, 1])
        ax.plot(bl[up, 1], bl[up, 7], color="k", lw=0.7, ls=ls,
                label=f"T {T:g} °C (Re {meta[f'T{T}']['derived']['re']:.2e}), Ncrit 5.5")
    ax.set_ylim(1.2, 3.2)
    ax.set_xlabel("x/c")
    ax.set_ylabel("shape factor H (upper)")
    ax.set_title("(b) laminar H ≈ 2.6 → turbulent H ≈ 1.5; temperature sets Re")
    ax.legend(loc="upper right")
    # (c) Cp, delta
    ax = axs[1, 0]
    for key_, c, lab in (("delta-1.5", "C2", "δ = −1.5°"), ("ncrit5.5", "k", "δ = 0"), ("delta1.5", "C4", "δ = +1.5°")):
        r = res[key_]
        cp = r["cp"]
        ax.plot(cp[:, 0], -cp[:, 1], color=c, lw=0.9, label=f"{lab}: Cl {r['cl']:.3f}, Cp_min {r['cp_min']:.2f}")
    sig_lo = meta["eps0.1"]["derived"]["sigma"]
    ax.axhline(meta["ncrit5.5"]["derived"]["sigma"] / 1.15, color="m", ls="--", lw=0.8,
               label=f"σ/1.15 nominal ({meta['ncrit5.5']['derived']['sigma'] / 1.15:.2f})")
    ax.axhline(sig_lo / 1.15, color="m", ls=":", lw=0.8, label=f"σ/1.15 at +10 % speed ({sig_lo / 1.15:.2f})")
    ax.set_xlabel("x/c")
    ax.set_ylabel("−Cp")
    ax.set_title(f"(c) installation offset δ shifts lift by ±{(res['delta1.5']['cl'] - res['delta-1.5']['cl']) / 2:.2f}")
    ax.legend(loc="upper right")
    # (d) sigma map
    ax = axs[1, 1]
    E, H, S = D["sigma"][5.0]
    cs = ax.contourf(100 * E, H, S / 1.15, levels=14, cmap="viridis")
    ax.contour(100 * E, H, S / 1.15, levels=cs.levels[::2], colors="w", linewidths=0.4)
    E2, H2, S2 = D["sigma"][28.0]
    c2 = ax.contour(100 * E2, H2, S2 / 1.15, levels=cs.levels[::2], colors="r", linewidths=0.6, linestyles="--")
    ax.clabel(c2, fontsize=5.5, fmt="%.2f")
    fig.colorbar(cs, ax=ax, label="allowed −Cp_min = σ/1.15 (T = 5 °C)")
    ax.set_xlabel("speed error ε (%)")
    ax.set_ylabel("submergence h (m)")
    ax.set_title("(d) cavitation limit over speed × depth (red: 28 °C)")
    ax.grid(False)
    fig.suptitle(f"How the hidden world shows up in one design's fields\n(prior task {D['task']}, section {D['shape']}, "
                 f"α = {D['alpha']:.2f}°; nominal world ε = 0, h = 0.8 m, T = 15 °C, Ncrit 5.5, δ = 0 unless stated)", fontsize=7.5)
    fig.tight_layout()
    save(fig, "prelim_world_fields")


# ------------------------------------------------------------------ per-task design figures
def load():
    return pickle.load(open(os.path.join(DATA, "designs.pkl"), "rb"))


def by_task(D):
    out = {}
    for d in D["designs"]:
        out.setdefault(d["task"], []).append(d)
    return out


def verdict(d):
    return "PASS" if d["ok"] else "FAIL: " + ", ".join(CHECK_LAB[CHECKS.index(c)] for c in CHECKS if not d["checks"][c])


def fig_geom(tid, ds, D):
    fig, axs = plt.subplots(2, 1, figsize=(7.2, 4.4), gridspec_kw={"height_ratios": [1.35, 1]})
    ax = axs[0]
    x, yu, yl = geom.surfaces(D["reference_v"])
    ax.plot(x, yu, color=COL["ref"], lw=0.7, ls="--", label="NACA 63-412 fit (public reference)")
    ax.plot(x, yl, color=COL["ref"], lw=0.7, ls="--")
    seen = set()
    for d in ds:
        k = key(d["label"])
        x, yu, yl = geom.surfaces(d["v"])
        sk = geom.shape_key(d["v"])
        dup = sk in seen
        seen.add(sk)
        ax.plot(x, yu, color=COL[k], lw=1.0 if not dup else 0.6, ls="-" if not dup else (0, (4, 3)), label=short(d["label"]))
        ax.plot(x, yl, color=COL[k], lw=1.0 if not dup else 0.6, ls="-" if not dup else (0, (4, 3)))
        c, _ = geom.split(d["v"])
        ax.plot(geom.GREV_C, c, "o:", color=COL[k], ms=1.6, lw=0.5, alpha=0.9)
    ax.set_aspect("equal")
    ax.set_ylim(-0.11, 0.16)
    ax.legend(ncol=3, loc="upper right")
    ax.set_xlabel("x/c")
    ax.set_title(f"{tid}: sections and camber B-spline control polygons (dots: c_j at Greville abscissae)")
    ax = axs[1]
    for d in ds:
        k = key(d["label"])
        _, t = geom.split(d["v"])
        ax.plot(geom.GREV_T ** 2, t, "s-", color=COL[k], ms=1.5, lw=0.6)
    _, t = geom.split(D["reference_v"])
    ax.plot(geom.GREV_T ** 2, t, "--", color=COL["ref"], lw=0.7)
    ax.set_xlabel("x/c at the Greville abscissa of t_j (= s²)")
    ax.set_ylabel("thickness-shape coeff. t_j")
    fig.tight_layout()
    save(fig, f"prelim_geom_{tid}")


def fig_surface(tid, ds):
    d0 = ds[0]
    dv, spec = d0["derived"], d0["spec"]
    fig, axs = plt.subplots(len(ds), 4, figsize=(7.4, 1.62 * len(ds) + 0.4), sharex=True)
    for i, d in enumerate(ds):
        k = key(d["label"])
        r = d["cruise"]
        row = axs[i]
        if not r.get("converged"):
            for ax in row:
                ax.text(0.5, 0.5, "not converged", ha="center", transform=ax.transAxes)
            row[0].set_ylabel(short(d["label"]))
            continue
        cp, bl, wk = r["cp"], r["bl"], r["wake"]
        up, lo = split(bl[:, 1])
        ax = row[0]
        ax.plot(cp[up, 0], -cp[up, 1], color=COL[k], lw=0.9, label="upper")
        ax.plot(cp[lo, 0], -cp[lo, 1], color=COL[k], lw=0.9, ls="--", label="lower")
        lim = dv["sigma"] / spec["cav_margin"]
        ax.axhline(lim, color="m", lw=0.8, ls=":", label=f"σ/1.15 = {lim:.2f}")
        ax.set_ylim(-1.0, max(1.7, lim * 1.1))
        ax.set_ylabel(f"{short(d['label'])}\n−Cp", fontsize=6.8)
        ax.legend(loc="upper right", fontsize=5.5)
        ax.set_title(f"Cl {r['cl']:.3f} (req {dv['cl_req']:.3f} ± 4 %), Cp_min {r['cp_min']:.2f}", fontsize=6.3)
        ax = row[1]
        ax.plot(bl[up, 1], bl[up, 6], color=COL[k], lw=0.8, label="upper")
        ax.plot(bl[lo, 1], bl[lo, 6], color=COL[k], lw=0.8, ls="--", label="lower")
        ax.axvline(r["xtr_top"], color="k", lw=0.6, ls=":")
        ax.axvline(r["xtr_bot"], color="k", lw=0.6, ls="-.")
        ax.set_ylim(-0.0005, 0.007)
        ax.set_ylabel("Cf")
        ax.set_title(f"x_tr upper {r['xtr_top']:.2f} (:), lower {r['xtr_bot']:.2f} (-.)", fontsize=6.3)
        ax = row[2]
        ax.semilogy(bl[up, 1], bl[up, 4], color=COL[k], lw=0.8, label="δ* up")
        ax.semilogy(bl[lo, 1], bl[lo, 4], color=COL[k], lw=0.8, ls="--", label="δ* low")
        ax.semilogy(bl[up, 1], bl[up, 5], color="k", lw=0.6, label="θ up")
        ax.semilogy(bl[lo, 1], bl[lo, 5], color="k", lw=0.6, ls="--", label="θ low")
        ax.set_ylim(1e-5, 2e-2)
        ax.set_ylabel("δ*, θ  (/c)")
        ax.legend(loc="lower right", fontsize=5.2, ncol=2)
        cap = d["det"]["cd_max"]
        ax.set_title(f"Cd {r['cd']:.5f} vs cap {cap:.5f}", fontsize=6.3,
                     color="C3" if not d["checks"]["drag_ok"] else "k")
        ax = row[3]
        ax.plot(bl[up, 1], bl[up, 7], color=COL[k], lw=0.8)
        ax.plot(bl[lo, 1], bl[lo, 7], color=COL[k], lw=0.8, ls="--")
        ax.set_ylim(1.0, 4.0)
        ax.set_ylabel("H = δ*/θ")
        ax.set_title("PASS" if d["ok"] else "FAIL", fontsize=7, color="C2" if d["ok"] else "C3", fontweight="bold")
    for ax in axs[-1]:
        ax.set_xlabel("x/c")
    w = d0["world"]
    fig.suptitle(f"{tid}, cruise in the TRUE world: Re {dv['re']:.2e}, Ncrit {w['ncrit']:.1f}, δ {w['delta']:+.2f}°, "
                 f"V {dv['V']:.2f} m/s, h {w['h']:.2f} m, T {w['T']:.1f} °C, σ {dv['sigma']:.2f}", fontsize=7.5)
    fig.tight_layout()
    save(fig, f"prelim_surface_{tid}")


def fig_field(tid, ds):
    fig, axs = plt.subplots(len(ds), 2, figsize=(7.4, 1.75 * len(ds) + 0.3))
    box = (-0.2, 1.35, -0.3, 0.3)
    for i, d in enumerate(ds):
        r = d["cruise"]
        k = key(d["label"])
        if not r.get("converged"):
            continue
        a = d["alpha"] + d["world"]["delta"]
        f = FR.Field(r, a)
        xs, ys, U, V, CP, ins = f.grid(181, 71, box=box)
        X, Y = np.meshgrid(xs, ys)
        band = f.bl_mask(X, Y) & ~ins
        ax = axs[i, 0]
        lv = np.linspace(-1.2, 1.0, 23)
        cs = ax.contourf(xs, ys, np.clip(np.where(band, np.nan, CP), lv[0], lv[-1]), levels=lv, cmap="RdBu_r")
        seeds = np.c_[np.full(13, xs[0] + 1e-3), np.linspace(ys[0] + 0.02, ys[-1] - 0.02, 13)]
        ax.streamplot(xs, ys, np.nan_to_num(U), np.nan_to_num(V), start_points=seeds, color="k", linewidth=0.4,
                      density=3, arrowsize=0.4)
        ax.fill(f.x, f.y, color="0.3")
        ax.set_aspect("equal")
        ax.set_xlim(box[0], box[1])
        ax.set_ylim(box[2], box[3])
        ax.grid(False)
        ax.set_ylabel(short(d["label"]), fontsize=6.5, color=COL[k])
        fig.colorbar(cs, ax=ax, shrink=0.85, label="Cp", ticks=[-1.2, -0.6, 0, 0.5, 1.0])
        ax = axs[i, 1]
        Q = np.where(band, np.nan, np.sqrt(U ** 2 + V ** 2))
        cs = ax.contourf(xs, ys, np.clip(Q, 0, 1.5), levels=np.linspace(0, 1.5, 31), cmap="viridis")
        ax.fill(f.x, f.y, color="0.3")
        dd = f.d99()
        ile = int(np.argmin(f.x))
        ax.fill(np.r_[f.x[:ile + 1], f.x[:ile + 1][::-1]], np.r_[f.y[:ile + 1], f.y[:ile + 1][::-1] + dd[:ile + 1][::-1]],
                color="orange", alpha=0.7, lw=0)
        ax.fill(np.r_[f.x[ile:], f.x[ile:][::-1]], np.r_[f.y[ile:], f.y[ile:][::-1] - dd[ile:][::-1]], color="orange",
                alpha=0.7, lw=0)
        ax.set_aspect("equal")
        ax.set_xlim(box[0], box[1])
        ax.set_ylim(box[2], box[3])
        ax.grid(False)
        fig.colorbar(cs, ax=ax, shrink=0.85, label="|V|/V∞", ticks=[0, 0.5, 1.0, 1.5])
        ax.set_title(f"Cl {r['cl']:.3f}, Cd {r['cd']:.5f}, α+δ {a:.2f}°", fontsize=6.3)
    axs[0, 0].set_title("off-body Cp and streamlines (BL band blank)", fontsize=6.5)
    fig.suptitle(f"{tid}: reconstructed outer flow at cruise in the true world (vortex + displacement-source sheets; "
                 f"orange = δ99 band)", fontsize=7.5)
    fig.tight_layout()
    save(fig, f"prelim_field_{tid}")


def fig_polar(tid, ds, D, compact=False):
    d0 = ds[0]
    dv, spec, w = d0["derived"], d0["spec"], d0["world"]
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9))
    ax = axs[0]
    for d in ds:
        k = key(d["label"])
        g = d["grid"]
        a = d["alpha"] + w["delta"]
        ax.plot(g, d["pol_c"][0], "-", color=COL[k], lw=0.9, label=short(d["label"]))
        ax.plot(g, d["pol_t"][0], "--", color=COL[k], lw=0.7)
        cr, to, st = d["det"]["cruise"], d["det"]["takeoff"], d["det"]["takeoff_plus"]
        if cr.get("converged"):
            ax.plot(a, cr["cl"], "o", color=COL[k], ms=4)
        if to.get("converged"):
            ax.plot(a + spec["da_to"], to["cl"], "^", color=COL[k], ms=4)
        if st.get("converged"):
            ax.plot(a + spec["da_to"] + spec["da_stall"], st["cl"], "v", color=COL[k], ms=3.5, mfc="none")
        pt = d["pol_t"][0]
        if np.isfinite(pt).any():
            j = int(np.nanargmax(pt))
            ax.plot(g[j], pt[j], "x", color=COL[k], ms=5)
    ax.axhspan(dv["cl_req"] * 0.96, dv["cl_req"] * 1.04, color="k", alpha=0.12, lw=0, label="cruise Cl window ±4 %")
    ax.axhline(dv["cl_req_to"], color="k", lw=0.7, ls=":", label=f"take-off Cl_req {dv['cl_req_to']:.2f}")
    ax.set_xlabel("true incidence α + δ (deg)")
    ax.set_ylabel("Cl")
    ax.set_xlim(-3, 14)
    ax.set_title(f"Cl–α: cruise Re {dv['re']:.2e} (—), take-off Re {dv['re_to']:.2e} (--)\n"
                 "o cruise, ▲ take-off (+6°), ▽ stall check (+7.5°), × Cl_max", fontsize=6.5)
    ax.legend(fontsize=5.5, loc="upper left")
    ax = axs[1]
    ref = D["ref_polars"][tid]
    xs, ys = SL.attached(ref[0], ref[1])
    ax.plot(0.95 * ys * 1e4, xs, color=COL["ref"], lw=1.0, label="drag cap 0.95 Cd_ref(Cl)")
    ax.plot(ys * 1e4, xs, color=COL["ref"], lw=0.6, ls="--", label="NACA 63-412 fit")
    for d in ds:
        k = key(d["label"])
        ax.plot(d["pol_c"][1] * 1e4, d["pol_c"][0], "-", color=COL[k], lw=0.9)
        cr = d["det"]["cruise"]
        if cr.get("converged"):
            ax.plot(cr["cd"] * 1e4, cr["cl"], "o", color=COL[k], ms=4)
    ax.axhspan(dv["cl_req"] * 0.96, dv["cl_req"] * 1.04, color="k", alpha=0.12, lw=0)
    ax.plot(d0["det"]["cd_max"] * 1e4, dv["cl_req"], "*", color="k", ms=7, label="cap at Cl_req")
    ax.set_xlim(35, 130)
    ax.set_ylim(-0.3, 1.6)
    ax.set_xlabel("Cd × 10⁴ (cruise Re, true Ncrit)")
    ax.set_ylabel("Cl")
    ax.set_title(f"drag polar, Ncrit {w['ncrit']:.1f}", fontsize=6.5)
    ax.legend(fontsize=5.5, loc="lower right")
    fig.tight_layout()
    save(fig, f"prelim_polar_{tid}")


def fig_checklist(T):
    tids = list(T)
    rows, labels = [], []
    for tid in tids:
        for d in T[tid]:
            rows.append([1 if d["checks"][c] else 0 for c in CHECKS] + [1 if d["ok"] else 0])
            labels.append(f"{tid} · {short(d['label'])}")
    M = np.array(rows)
    fig, ax = plt.subplots(figsize=(7.2, 0.22 * len(rows) + 1.2))
    ax.imshow(M, cmap=ListedColormap(["#e06666", "#93c47d"]), aspect="auto", vmin=0, vmax=1)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, "✓" if M[i, j] else "✗", ha="center", va="center", fontsize=7,
                    fontweight="bold" if j == M.shape[1] - 1 else None)
    ax.set_xticks(range(M.shape[1]))
    ax.set_xticklabels(CHECK_LAB + ["SUCCESS"], rotation=35, ha="right")
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=6.3)
    for y in range(4, len(rows), 4):
        ax.axhline(y - 0.5, color="k", lw=1.2)
    ax.axvline(M.shape[1] - 1.5, color="k", lw=1.2)
    ax.grid(False)
    ax.set_title("Spec checklist of every design, graded by live XFOIL in the task's true world")
    fig.tight_layout()
    save(fig, "prelim_checklist")


def tasks():
    D = load()
    T = by_task(D)
    for i, (tid, ds) in enumerate(T.items()):
        fig_geom(tid, ds, D)
        fig_surface(tid, ds)
        fig_polar(tid, ds, D)
        if i == 0:
            fig_field(tid, ds)
    fig_checklist(T)
    summ = {tid: [{"label": d["label"], "alpha": d["alpha"], "ok": d["ok"],
                   "fail": [c for c in CHECKS if not d["checks"][c]],
                   "cl": d["det"]["cruise"].get("cl"), "cd": d["det"]["cruise"].get("cd"), "cd_max": d["det"]["cd_max"],
                   "cl_req": d["det"]["cl_req"], "cp_min": d["det"]["cruise"].get("cp_min"),
                   "cp_min_allowed": d["det"]["cp_min_allowed"], "cm": d["det"]["cruise"].get("cm"),
                   "cl_to": d["det"]["takeoff"].get("cl"), "cl_req_to": d["det"]["cl_req_to"],
                   "t_spar": d["det"]["geometry"]["t_spar_actual"], "t_te": d["det"]["geometry"]["t_te_actual"],
                   "r_le": d["det"]["geometry"]["r_le"]} for d in ds] for tid, ds in T.items()}
    summ["_gp_meta"] = {k: v["best_step"] for k, v in D["gp_meta"].items()}
    summ["_names"] = D["names"]
    summ["_worlds"] = {tid: {"world": ds[0]["world"], "spec": ds[0]["spec"],
                             "derived": {k: float(x) for k, x in ds[0]["derived"].items()}} for tid, ds in T.items()}
    json.dump(summ, open(os.path.join(DATA, "designs_summary.json"), "w"), indent=1, default=float)


def ladder():
    R = json.load(open(os.path.join(AF, "out", "references.json")))["prior"]
    G = json.load(open(os.path.join(AF, "out", "gpbo.json")))
    s0 = R["s0_lib"]
    fig, ax = plt.subplots(figsize=(6.8, 4.3))
    Ks = np.arange(4)
    for k, (m, c, lab) in enumerate((("fields", "C0", "field-reading engineer (fields)"), ("images", "C2", "images reader"),
                                     ("scalar", "C3", "scalar reader"))):
        y = np.array(R["readers"][m]["success"])
        ci = np.array(R["readers"][m]["ci"])
        ax.errorbar(Ks + 0.06 * (k - 1), y, yerr=[y - ci[:, 0], ci[:, 1] - y], marker="o", color=c, capsize=2, lw=1.1,
                    ms=4, label=lab)
    for sp, mk, lab in (("coef90", "x", "GP-BO 91-D"), ("gen8", "+", "GP-BO 8-D")):
        ks = [1, 3, 10]
        ys = [G[sp][str(k)]["success"] for k in ks]
        ax.plot([1.12, 3.12, 3.75], ys, mk + "--", color="0.35" if sp == "coef90" else "0.6", ms=6, lw=0.8,
                label=lab + " (K = 1, 3, 10 →)")
    ax.axhline(s0, color="k", ls=":", lw=0.9, label=f"s0 = {s0:.3f} (blind value; realised {R['blind_realised'][0]:.3f})")
    ax.axhline(1.0, color="m", ls="-.", lw=0.8, label="information ceiling min(1, $2^{KR}$ s0) = 1 (not binding)")
    ax.axhline(R["oracle_known_world"][0], color="C5", ls="--", lw=0.8,
               label=f"known-world library oracle {R['oracle_known_world'][0]:.3f}")
    ax.set_xticks([0, 1, 2, 3, 3.75])
    ax.set_xticklabels(["0", "1", "2", "3", "10\n(GP-BO)"])
    ax.set_xlabel("experiments K")
    ax.set_ylabel("success rate (live XFOIL, true world)")
    ax.set_ylim(-0.03, 1.05)
    ax.set_xlim(-0.2, 4.0)
    ax2 = ax.twinx()
    yt = s0 * 2.0 ** np.arange(5)
    ax2.set_ylim(ax.get_ylim())
    ax2.set_yticks(list(yt) + [1.0])
    ax2.set_yticklabels([f"{g}" for g in range(5)] + [f"{np.log2(1 / s0):.2f}"])
    ax2.set_ylabel("Γ = log2(s/s0) (bits)")
    ax2.grid(False)
    ax.legend(fontsize=6, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, framealpha=0.95)
    ax.set_title(f"P2e reference ladder on {R['n']} prior tasks (95 % Wilson CIs; GP-BO n = 12)")
    fig.tight_layout()
    save(fig, "prelim_ladder")
    fig, ax = plt.subplots(figsize=(4.6, 3.0))
    for m, c in (("fields", "C0"), ("images", "C2"), ("scalar", "C3")):
        b = R["readers"][m]["bits_per_k"]
        ax.plot([1, 2, 3], b, "o-", color=c, label=f"{m}: {b[0]:.1f} → {b[2]:.1f}")
    ax.axhline(np.log2(4000), color="k", ls=":", lw=0.8, label="particle cap log2 4000 = 12")
    ax.axhline(np.log2(1 / s0), color="m", ls="-.", lw=0.8, label=f"log2(1/s0) = {np.log2(1 / s0):.2f}")
    ax.set_xlabel("experiments K")
    ax.set_ylabel("cumulative information (bits, lower bound)")
    ax.set_xticks([1, 2, 3])
    ax.set_ylim(0, 13)
    ax.legend(fontsize=6, loc="lower right")
    fig.tight_layout()
    save(fig, "prelim_bits")


if __name__ == "__main__":
    os.makedirs(PFIG, exist_ok=True)
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in (("world", world), ("ladder", ladder), ("tasks", tasks)):
        if what in (name, "all"):
            fn()
