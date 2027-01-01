#!/usr/bin/env python3
"""CFD-paper style figures for Bezier airfoils (P2d).  All figures are PDF under figs/ (default).

Library use:
  import viz
  r = viz.analyse(p, alpha_true, re, ncrit, mach)        # XFOIL canonical evaluation + Cp + BL dump
  viz.fig_design(p, alpha, world, out="figs/x.pdf", label=..., compare={"reference": (pref, aref), ...})
CLI:
  viz.py design  --design design.json --re 1e6 --ncrit 9 --mach 0 --delta 0 [--spec spec.json] [--out stem]
  viz.py solution --task bh01 --player test_x [--log data/referee_log.jsonl]   # submitted design at the TRUE world,
                                                  # overlaid with the reference airfoil and the task's blind design
  viz.py slices  --spec spec.json --world 17 --base design.json [--out stem]  # success-region slices
Each design figure has five panels: (a) geometry with camber line and both Bezier control polygons (thickness
polygon shown as +/- y_t about the chord in an inset axis), (b) Cp(x) upper/lower at the operating point,
(c) skin friction Cf(x) with transition locations marked, (d) delta*, theta and H along the chord, (e) lift and drag
polars (Cl-alpha, Cl-Cd) with the operating and off-design points.
"""
import argparse
import json
import os
import sys
import tempfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bez  # noqa: E402
import simlayer as SL  # noqa: E402
import world as W  # noqa: E402
import xf  # noqa: E402

plt.rcParams.update({"font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 7.5,
                     "xtick.labelsize": 8, "ytick.labelsize": 8, "figure.dpi": 150, "pdf.fonttype": 42})
COLORS = ["C0", "C3", "C2", "C1", "C4"]


def _read_table(path):
    rows = []
    for line in open(path):
        if line.lstrip().startswith("#") or not line.strip():
            continue
        try:
            rows.append([float(x) for x in line.split()])
        except ValueError:
            continue
    return rows


def analyse(p, a_true, re, ncrit, mach):
    """Canonical evaluation at the true incidence, with CPWR and DUMP of the successful pass."""
    with tempfile.TemporaryDirectory(dir=xf.TMP) as wd:
        r = xf.evaluate(p, re, ncrit, mach, a_true, extra=["CPWR cp.txt", "DUMP bl.txt"], wd=wd)
        if not r["converged"]:
            return r
        cp = np.array(_read_table(os.path.join(wd, "cp.txt")))
        bl = _read_table(os.path.join(wd, "bl.txt"))
    nsurf = len(cp)
    surf = np.array([row[:8] for row in bl[:nsurf]])
    r["cp"] = cp                 # x, Cp (panel nodes, upper TE -> LE -> lower TE)
    r["bl"] = surf               # s x y Ue Dstar Theta Cf H
    return r


def split_surfaces(x):
    ile = int(np.argmin(x))
    return slice(0, ile + 1), slice(ile, len(x))


def polar(p, re, ncrit, mach, grid=None):
    grid = W.GRID if grid is None else grid
    arr, _ = xf.polar_array(p, re, ncrit, mach, grid=grid)
    return grid, arr


def draw_geometry(ax, p, color="k", label=None, polygons=True):
    x, yu, yl = bez.surfaces(p, 200)
    ax.plot(x, yu, color=color, lw=1.2, label=label)
    ax.plot(x, yl, color=color, lw=1.2)
    xc = np.linspace(0, 1, 200)
    ax.plot(xc, bez.camber(p, xc), color=color, lw=0.7, ls="--")
    if polygons:
        cc = bez.camber_ctrl(p)
        ax.plot(bez.CAMBER_X, cc, "o:", color=color, ms=3, lw=0.6, alpha=0.8)
        tc = bez.thick_ctrl(p)
        ax.plot(bez.THICK_X, tc, "s:", color="0.45", ms=2.5, lw=0.6)
        ax.plot(bez.THICK_X, -tc, "s:", color="0.45", ms=2.5, lw=0.6)
        ax.plot(xc, bez.half_thickness(p, xc), color="0.55", lw=0.5)
        ax.plot(xc, -bez.half_thickness(p, xc), color="0.55", lw=0.5)
    ax.set_aspect("equal")
    ax.set_xlabel("x/c")
    ax.set_ylabel("y/c")


def fig_design(p, alpha, world, out, spec=None, label="design", compare=None, title=None, polars=True):
    """world: dict(re, ncrit, mach, delta).  compare: {name: (p, alpha)} overlays (same world)."""
    items = [(label, p, alpha)] + [(k, v[0], v[1]) for k, v in (compare or {}).items()]
    re, nc, m, dl = world["re"], world["ncrit"], world["mach"], world.get("delta", 0.0)
    res = []
    for name, pp, aa in items:
        r = analyse(pp, aa + dl, re, nc, m)
        res.append(r)
    fig = plt.figure(figsize=(7.2, 9.6))
    gs = fig.add_gridspec(4, 2, height_ratios=[1.0, 1.25, 1.25, 1.25], hspace=1.05, wspace=0.3)
    ax = fig.add_subplot(gs[0, :])
    for k, (name, pp, aa) in enumerate(items):
        draw_geometry(ax, pp, COLORS[k], label=name, polygons=(k == 0))
    h_, l_ = ax.get_legend_handles_labels()
    fig.legend(h_, l_, loc="upper center", bbox_to_anchor=(0.5, 0.955), ncol=2, fontsize=7.5, frameon=False)
    q = bez.props(p)
    ax.set_title(f"(a) geometry and Bézier control polygons of the first design (t/c = {q['t_max']:.3f} at "
                 f"x/c = {q['x_tmax']:.2f}, r_le = {q['r_le']:.4f}, max. camber {q['camber_max']:.3f} at "
                 f"x/c = {q['x_camber_max']:.2f})", fontsize=8)
    cf_all = []
    axcp = fig.add_subplot(gs[1, 0])
    axcf = fig.add_subplot(gs[1, 1])
    axd = fig.add_subplot(gs[2, 0])
    axh = fig.add_subplot(gs[2, 1])
    for k, ((name, pp, aa), r) in enumerate(zip(items, res)):
        c = COLORS[k]
        if not r["converged"]:
            axcp.plot([], [], color=c, label=f"{name}: not converged")
            continue
        x, cpv = r["cp"][:, 0], r["cp"][:, 1]
        up, lo = split_surfaces(x)
        axcp.plot(x[up], cpv[up], color=c, lw=1.0, label="upper" if k == 0 else None)
        axcp.plot(x[lo], cpv[lo], color=c, lw=1.0, ls="--", label="lower" if k == 0 else None)
        bl = r["bl"]
        bx = bl[:, 1]
        bup, blo = split_surfaces(bx)
        for sl, ls, sname, xt in ((bup, "-", "upper", r["xtr_top"]), (blo, "--", "lower", r["xtr_bot"])):
            axcf.plot(bx[sl], bl[sl, 6], color=c, ls=ls, lw=0.9)
            if sname == "upper":     # delta*, theta: upper surface only, linear axis (readability)
                axd.plot(bx[sl], bl[sl, 4], color=c, ls="-", lw=1.0)
                axd.plot(bx[sl], bl[sl, 5], color=c, ls=":", lw=1.0)
            axh.plot(bx[sl], np.clip(bl[sl, 7], 0, 8), color=c, ls=ls, lw=0.9)
            # transition: filled down-triangle (upper) / open up-triangle (lower) on the Cf = 0 line and on H
            mk = dict(marker="v", mfc=c, mec=c) if sname == "upper" else dict(marker="^", mfc="white", mec=c)
            if xt < 0.999:
                axcf.plot([xt], [0], ls="", ms=5, zorder=5, **mk)
                axh.plot([xt], [0.6], ls="", ms=5, zorder=5, **mk)
        cf_all.append(bl[(bx > 0.05) & (bx < 0.999), 6])
    axcp.invert_yaxis()
    axcp.set_xlabel("x/c")
    axcp.set_ylabel("$C_p$")
    axcp.set_title(f"(b) $C_p$ at the true incidence $\\alpha+\\delta$\n"
                   f"Re = {re:.3g}, $N_{{crit}}$ = {nc:g}, M = {m:g}, δ = {dl:+g}°", fontsize=8)
    axcp.legend(ncol=2, fontsize=6.5, loc="lower right", title="colours as in (a)", title_fontsize=6)
    axcf.set_xlabel("x/c")
    axcf.set_ylabel("$C_f$")
    axcf.set_title("(c) skin friction $C_f$ (leading-edge peak clipped)\n"
                   "transition: ▼ upper, △ lower; $C_f<0$: separated", fontsize=8)
    axcf.axhline(0, color="k", lw=0.6)
    if cf_all:
        cc = np.concatenate(cf_all)
        cc = cc[np.isfinite(cc)]
        hi = float(np.percentile(cc, 99)) * 1.15 if len(cc) else 0.01
        lo = min(-0.0008, float(cc.min()) * 1.2) if len(cc) else -0.001
        axcf.set_ylim(lo, max(hi, 0.004))
    axd.set_xlabel("x/c")
    axd.set_ylabel("$\\delta^*/c$, $\\theta/c$")
    axd.set_title("(d) upper surface: $\\delta^*$ (solid), $\\theta$ (dotted)", fontsize=8)
    axh.set_xlabel("x/c")
    axh.set_ylabel("$H = \\delta^*/\\theta$")
    axh.set_title("(e) shape factor (solid upper, dashed lower;\nmarkers: transition)", fontsize=8)
    axh.set_ylim(0, 8.2)
    if polars:
        axl = fig.add_subplot(gs[3, 0])
        axp = fig.add_subplot(gs[3, 1])
        for a_ in (axl, axp):     # extra room for the secondary (true-incidence) axis of (f)
            b_ = a_.get_position()
            a_.set_position([b_.x0, b_.y0 - 0.025, b_.width, b_.height])
        for k, ((name, pp, aa), r) in enumerate(zip(items, res)):
            c = COLORS[k]
            g, arr = polar(pp, re, nc, m)
            axl.plot(g - dl, arr[0], color=c, lw=1.0)
            axp.plot(arr[1], arr[0], color=c, lw=1.0)
            if r["converged"]:
                axl.plot([aa], [r["cl"]], "o", color=c, ms=4)
                axp.plot([r["cd"]], [r["cl"]], "o", color=c, ms=4)
            if spec is not None:
                ro = SL.EvalCache().get(pp, W.FLOWS.index((re, nc, m)), aa + dl + spec["off_dalpha"])[0] \
                    if (re, nc, m) in W.FLOWS else None
                if ro and ro["converged"]:
                    axl.plot([aa + spec["off_dalpha"]], [ro["cl"]], "x", color=c, ms=5)
        cds = [r["cd"] for r in res if r.get("converged")]
        if spec is not None:
            t, tol = spec["cl_target"], spec["cl_tol"]
            for a_ in (axl, axp):
                a_.axhspan(t - tol, t + tol, color="0.85", zorder=0)
            axl.axhline(t + spec["dcl_off"], color="0.5", ls=":", lw=0.8)
            # label in the right margin (outside the data area, so that it never covers curves or markers)
            axl.text(1.01, t + spec["dcl_off"], "$C_l^*{+}0.2$", fontsize=6, color="0.35", ha="left", va="center",
                     transform=axl.get_yaxis_transform(), clip_on=False)
            if (re, nc, m) in W.FLOWS:
                cr = SL.cd_ref(W.FLOWS.index((re, nc, m)), t)
                cap = spec["rho"] * cr
                axp.axvline(cap, color="0.3", ls=":", lw=1.0, label="drag cap $\\rho\\,C_{d,\\mathrm{ref}}$")
                axp.plot([cr], [t], "k*", ms=6, label="NACA 2412 fit at $C_l^*$")
                cds.append(cap)
            axp.set_ylim(t - 0.45, t + 0.45)
            axl.set_ylim(min(axl.get_ylim()[0], t - 0.6), max(axl.get_ylim()[1], t + 0.5))
        if cds:
            axp.set_xlim(0.75 * min(cds), 1.45 * max(cds))
        axl.set_xlabel("body-axis angle α (deg)")
        sec = axl.secondary_xaxis("top", functions=(lambda x, d=dl: x + d, lambda x, d=dl: x - d))
        sec.set_xlabel("true incidence α + δ (deg)", fontsize=7.5)
        sec.tick_params(labelsize=7)
        axl.set_ylabel("$C_l$")
        axl.set_title("(f) lift curve (○ design point, × off-design point α+3°)", fontsize=8, pad=26)
        axp.set_xlabel("$C_d$")
        axp.set_ylabel("$C_l$")
        axp.set_title("(g) drag polar, zoomed to the design range\n(grey band: lift window)", fontsize=8)
        axp.legend(fontsize=6.5, loc="lower right")
    if title:
        fig.suptitle(title, fontsize=9, y=0.985)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return res


def fig_slices(spec, wi, base, out, n_c=13, keys=("c2", "b3"), da=0.25):
    """Success-region slices around a base design: success (true world wi) over (key, alpha) planes.
    One canonical polar per shape gives every alpha; 2 * n_c polars in total."""
    fi, di = W.WORLDS[wi]
    re, nc, m = W.FLOWS[fi]
    dl = W.DELTAS[di]
    cref = SL.cd_ref(fi, spec["cl_target"])
    alphas = np.round(np.arange(-2, 10 + 1e-9, da), 3)
    fig, axs = plt.subplots(1, len(keys), figsize=(3.6 * len(keys), 3.0))
    fig.subplots_adjust(wspace=0.38)
    reasons, nc_cells = [], []
    for ax, key in zip(np.atleast_1d(axs), keys):
        lo, hi = bez.BOUNDS[key]
        vals = np.linspace(lo, hi, n_c)
        Z = np.full((n_c, len(alphas)), np.nan)
        for i, v in enumerate(vals):
            p = dict(base)
            p[key] = float(v)
            if not bez.is_valid(p):
                continue
            g, arr = polar(p, re, nc, m)
            q = bez.props(p)
            geo = all(W.geometry_ok(spec, q).values())
            gi = {round(float(x), 3): j for j, x in enumerate(g)}
            for j, a in enumerate(alphas):
                k1, k2 = gi.get(round(a + dl, 3)), gi.get(round(a + dl + spec["off_dalpha"], 3))
                if k1 is None or k2 is None:
                    continue
                cl, cd, cm, clo = arr[0, k1], arr[1, k1], arr[3, k1], arr[0, k2]
                code = 0
                if np.isfinite(cl):
                    code = 1
                    if abs(cl - spec["cl_target"]) <= spec["cl_tol"]:
                        code = 2
                        fails = [n for n, ok in (("drag cap", cd <= spec["rho"] * cref),
                                                 ("moment cap", abs(cm) <= spec["cm_max"]),
                                                 ("lift margin", np.isfinite(clo) and
                                                  clo >= spec["cl_target"] + spec["dcl_off"]),
                                                 ("geometry", geo)) if not ok]
                        if not fails:
                            code = 3
                        else:
                            reasons.append({"key": key, "value": float(v), "alpha": float(a), "fails": fails,
                                            "cl": float(cl), "cd": float(cd), "cm": float(cm),
                                            "cd_cap": float(spec["rho"] * cref)})
                elif abs(a + dl) <= 9.0:
                    nc_cells.append({"key": key, "value": float(v), "alpha": float(a)})
                Z[i, j] = code
        cmap = matplotlib.colors.ListedColormap(["#dddddd", "#f4f4f4", "#9ecae1", "#08519c"])
        ax.pcolormesh(alphas, vals, Z, cmap=cmap, vmin=-0.5, vmax=3.5, shading="nearest")
        ax.plot([base.get("alpha", np.nan)], [base[key]], "r*", ms=7)
        ax.set_xlabel("body-axis angle α (deg)")
        ax.set_ylabel({"c2": "camber control point $c_2$", "b3": "thickness control point $b_3$",
                       "r_le": "leading-edge radius $r_{le}$"}.get(key, key))
    np.atleast_1d(axs)[0].set_title(f"success region (dark), lift in window but another criterion fails (light blue); "
                                    f"true world Re={re:.2g}, Ncrit={nc:g}, M={m:g}, δ={dl:+g}°", fontsize=7, loc="left")
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    json.dump({"light_blue_cells": reasons, "not_converged_cells_true_incidence_le_9deg": nc_cells},
              open(os.path.splitext(out)[0] + "_cells.json", "w"), indent=0)


def _design_from(d):
    return {k: float(d[k]) for k in bez.SHAPE_KEYS}, float(d.get("alpha", 0.0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["design", "solution", "slices"])
    ap.add_argument("--design")
    ap.add_argument("--spec")
    ap.add_argument("--re", type=float, default=1e6)
    ap.add_argument("--ncrit", type=float, default=9.0)
    ap.add_argument("--mach", type=float, default=0.0)
    ap.add_argument("--delta", type=float, default=0.0)
    ap.add_argument("--task")
    ap.add_argument("--player")
    ap.add_argument("--log", default=os.path.join(HERE, "data", "referee_log.jsonl"))
    ap.add_argument("--tasks", default=os.path.join(W.SECRETS, "tasks.json"))
    ap.add_argument("--world", type=int)
    ap.add_argument("--base")
    ap.add_argument("--out")
    a = ap.parse_args()
    os.makedirs(W.FIGS, exist_ok=True)
    if a.cmd == "design":
        p, al = _design_from(json.load(open(a.design)))
        spec = json.load(open(a.spec)) if a.spec else None
        out = a.out or os.path.join(W.FIGS, "design.pdf")
        fig_design(p, al, {"re": a.re, "ncrit": a.ncrit, "mach": a.mach, "delta": a.delta}, out, spec=spec,
                   compare={"reference": (bez.REFERENCE, al)})
        print(out)
    elif a.cmd == "solution":
        tasks = json.load(open(a.tasks))["tasks"]
        t = tasks[a.task]
        sub = None
        for line in open(a.log):
            r = json.loads(line)
            if r.get("counted") and r.get("endpoint") == "/submit" and r["task"] == a.task and r["player"] == a.player:
                sub = r["result"]
        if sub is None:
            sys.exit("no submission found")
        p, al = _design_from(sub)
        wd = W.world_dict(int(t["world_index"]))
        comp = {"reference": (bez.REFERENCE, ref_alpha(t["spec"], int(t["world_index"])))}
        if t.get("blind_design"):
            comp["blind"] = _design_from(t["blind_design"])
        out = a.out or os.path.join(W.FIGS, f"solution_{a.task}_{a.player}.pdf")
        fig_design(p, al, wd, out, spec=t["spec"], label=f"{a.player} ({'success' if sub['success'] else 'fail'})",
                   compare=comp, title=f"task {a.task} ({t['tier']}), true world Re={wd['re']:.3g} Ncrit={wd['ncrit']:g} "
                                       f"M={wd['mach']:g} δ={wd['delta']:+g}°")
        print(out)
    elif a.cmd == "slices":
        spec = json.load(open(a.spec))
        base = json.load(open(a.base))
        out = a.out or os.path.join(W.FIGS, "slices.pdf")
        fig_slices(spec, a.world, base, out)
        print(out)


def ref_alpha(spec, wi):
    """Body-axis angle at which the reference airfoil reaches cl_target in world wi (interpolated on its polar)."""
    fi, di = W.WORLDS[wi]
    a = SL.ref_arr(fi)
    xs, idx = [], []
    imax = int(np.nanargmax(np.where(np.isfinite(a[0]), a[0], -np.inf)))
    for i in range(imax + 1):
        if np.isfinite(a[0, i]) and (not xs or a[0, i] > xs[-1]):
            xs.append(a[0, i])
            idx.append(i)
    al = float(np.interp(spec["cl_target"], xs, W.GRID[idx])) - W.DELTAS[di]
    return float(np.clip(round(al / 0.25) * 0.25, *bez.BOUNDS["alpha"]))


if __name__ == "__main__":
    main()
