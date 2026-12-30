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

plt.rcParams.update({"font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "legend.fontsize": 7,
                     "figure.dpi": 150, "pdf.fonttype": 42})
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
    fig = plt.figure(figsize=(7.2, 7.6))
    gs = fig.add_gridspec(4, 2, height_ratios=[1.0, 1.25, 1.25, 1.25], hspace=0.7, wspace=0.3)
    ax = fig.add_subplot(gs[0, :])
    for k, (name, pp, aa) in enumerate(items):
        draw_geometry(ax, pp, COLORS[k], label=name, polygons=(k == 0))
    h_, l_ = ax.get_legend_handles_labels()
    fig.legend(h_, l_, loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=len(items), fontsize=7, frameon=False)
    q = bez.props(p)
    ax.set_title(f"(a) geometry & Bezier control polygons ({label}: t/c={q['t_max']:.3f} at x={q['x_tmax']:.2f}, "
                 f"r_le={q['r_le']:.4f}, max camber {q['camber_max']:.3f} at x={q['x_camber_max']:.2f})")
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
            axd.plot(bx[sl], bl[sl, 4], color=c, ls=ls, lw=0.9, label=f"δ* {sname}" if k == 0 else None)
            axd.plot(bx[sl], bl[sl, 5], color=c, ls=ls, lw=0.5, alpha=0.7, label=f"θ {sname}" if k == 0 else None)
            axh.plot(bx[sl], np.clip(bl[sl, 7], 0, 8), color=c, ls=ls, lw=0.9)
            for a_ in (axcf, axh):
                a_.axvline(xt, color=c, ls=ls, lw=0.5, alpha=0.8)
            axcf.plot([xt], [0], marker="v" if sname == "upper" else "^", color=c, ms=4)
    axcp.invert_yaxis()
    axcp.set_xlabel("x/c")
    axcp.set_ylabel("Cp")
    axcp.set_title(f"(b) Cp at α+δ\nRe={re:.3g}, Ncrit={nc:g}, M={m:g}, δ={dl:+g}°")
    axcp.legend(ncol=2, fontsize=6, loc="lower right", title="colours as in (a)", title_fontsize=5)
    axcf.set_xlabel("x/c")
    axcf.set_ylabel("Cf")
    axcf.set_title("(c) skin friction Cf\n(markers/vertical lines: transition x_tr)")
    axcf.set_ylim(-0.002, max(0.012, axcf.get_ylim()[1]))
    axd.set_xlabel("x/c")
    axd.set_ylabel("δ*/c, θ/c")
    axd.set_yscale("log")
    axd.set_title("(d) δ* (thick) and θ (thin)")
    axd.legend(fontsize=5, ncol=2, loc="lower right")
    axh.set_xlabel("x/c")
    axh.set_ylabel("H = δ*/θ")
    axh.set_title("(e) shape factor")
    if polars:
        axl = fig.add_subplot(gs[3, 0])
        axp = fig.add_subplot(gs[3, 1])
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
        if spec is not None:
            t, tol = spec["cl_target"], spec["cl_tol"]
            for a_ in (axl, axp):
                a_.axhspan(t - tol, t + tol, color="0.85", zorder=0)
            axl.axhline(t + spec["dcl_off"], color="0.5", ls=":", lw=0.7)
            if (re, nc, m) in W.FLOWS:
                cr = SL.cd_ref(W.FLOWS.index((re, nc, m)), t)
                axp.axvline(spec["rho"] * cr, color="0.4", ls=":", lw=0.8)
                axp.plot([cr], [t], "k*", ms=5, label="reference @ cl_target")
        axl.set_xlabel("α (deg, body axis; true incidence α+δ)")
        axl.set_ylabel("Cl")
        axl.set_title("(f) lift curve (o design point, x off-design point)")
        axp.set_xlabel("Cd")
        axp.set_ylabel("Cl")
        axp.set_title("(g) drag polar (band: Cl window; dotted: Cd cap)")
        axp.set_xlim(0, min(0.04, np.nanmax([axp.get_xlim()[1], 0.02])))
        axp.legend(fontsize=6)
    if title:
        fig.suptitle(title, fontsize=9, y=0.97)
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
                        if cd <= spec["rho"] * cref and abs(cm) <= spec["cm_max"] and np.isfinite(clo) and \
                                clo >= spec["cl_target"] + spec["dcl_off"] and geo:
                            code = 3
                Z[i, j] = code
        cmap = matplotlib.colors.ListedColormap(["#dddddd", "#f4f4f4", "#9ecae1", "#08519c"])
        ax.pcolormesh(alphas, vals, Z, cmap=cmap, vmin=-0.5, vmax=3.5, shading="nearest")
        ax.plot([base.get("alpha", np.nan)], [base[key]], "r*", ms=7)
        ax.set_xlabel("α (deg)")
        ax.set_ylabel(key)
    np.atleast_1d(axs)[0].set_title(f"success region (dark), Cl window only (light), world: Re={re:.2g} "
                                    f"N={nc:g} M={m:g} δ={dl:+g}", fontsize=7)
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)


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
