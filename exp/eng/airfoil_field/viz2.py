#!/usr/bin/env python3
"""CFD-report figures for P2e (experiment returns and paper figures).  PNG for the referee (/fig/<id>_<kind>.png),
PDF/PNG for the paper (figs/).

Experiment figures (from a returns.measure() dict m, i.e. what the agent receives; title line = scalar-mode values):
  cp     -Cp(x) upper / lower with observed cavitation intervals shaded, foil outline inset
  cf     skin friction Cf(x) upper / lower, measured transition locations
  bl     delta*(x), theta(x) (upper/lower + wake), shape factor H, edge velocity Ue/V
  field  off-body pressure coefficient (filled contours) with streamlines, and velocity magnitude with the
         boundary-layer band and modelled BL velocity profiles at x = 0.2, 0.5, 0.8, 0.98 (fieldrec.py)
Paper / overlay figures: fig_geometry(v list) (90-coefficient shapes with B-spline control polygons),
  overlay_cp(list of (label, m)).
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fieldrec as FR  # noqa: E402
import geom  # noqa: E402
import returns as RT  # noqa: E402

plt.rcParams.update({"font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "legend.fontsize": 7,
                     "figure.dpi": 110, "pdf.fonttype": 42})


def _split(x):
    ile = int(np.argmin(x))
    return slice(0, ile + 1), slice(ile, len(x))


def title_line(sc, cond):
    if not sc.get("converged"):
        return f"{cond}: NOT CONVERGED"
    sp = f"V = {sc['speed']:.1f} m/s   " if sc.get("speed") is not None else ""
    return (f"{cond}:  {sp}Cl = {sc['cl']:.2f}   Cd = {sc['cd']:.4f}   Cm = {sc['cm']:+.2f}   "
            f"cavitation: {'YES' if sc['cavitating'] else 'no'}")


def fig_cp(m, sc, cond, out):
    S = m["surface"]
    up, lo = _split(S["x"])
    fig, ax = plt.subplots(figsize=(6.0, 3.6))
    ax.plot(S["x"][up], -S["cp"][up], "-", color="C0", lw=1.1, label="upper")
    ax.plot(S["x"][lo], -S["cp"][lo], "-", color="C3", lw=1.1, label="lower")
    for c in m["cavitation"]:
        ax.axvspan(c["x_start"], max(c["x_end"], c["x_start"] + 0.004), color="m", alpha=0.25,
                   label="observed cavitation" if c is m["cavitation"][0] else None)
    ax.set_xlabel("x/c")
    ax.set_ylabel("-Cp")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper right")
    ax.set_title(title_line(sc, cond))
    ins = ax.inset_axes([0.55, 0.06, 0.42, 0.22])
    ins.plot(S["x"], S["y"], "k-", lw=0.8)
    ins.set_aspect("equal")
    ins.axis("off")
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def fig_cf(m, sc, cond, out):
    S = m["surface"]
    up, lo = _split(S["x"])
    fig, ax = plt.subplots(figsize=(6.0, 3.4))
    ax.plot(S["x"][up], S["cf"][up], color="C0", lw=1.0, label="upper")
    ax.plot(S["x"][lo], S["cf"][lo], color="C3", lw=1.0, label="lower")
    ax.axvline(m["xtr_top"], color="C0", ls=":", lw=0.9, label=f"transition upper x={m['xtr_top']:.3f}")
    ax.axvline(m["xtr_bot"], color="C3", ls=":", lw=0.9, label=f"transition lower x={m['xtr_bot']:.3f}")
    ax.axhline(0, color="k", lw=0.5)
    ax.set_xlabel("x/c")
    ax.set_ylabel("Cf")
    ax.set_ylim(min(-0.001, np.nanpercentile(S["cf"], 1)), np.nanpercentile(S["cf"], 99.5) * 1.15)
    ax.grid(alpha=0.3)
    ax.legend(loc="upper right")
    ax.set_title(title_line(sc, cond))
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def fig_bl(m, sc, cond, out):
    S, Wk = m["surface"], m["wake"]
    up, lo = _split(S["x"])
    fig, axs = plt.subplots(3, 1, figsize=(6.0, 6.4), sharex=True)
    ax = axs[0]
    ax.plot(S["x"][up], S["dstar"][up], color="C0", lw=1.0, label="delta* upper")
    ax.plot(S["x"][lo], S["dstar"][lo], color="C3", lw=1.0, label="delta* lower")
    ax.plot(S["x"][up], S["theta"][up], color="C0", lw=0.8, ls="--", label="theta upper")
    ax.plot(S["x"][lo], S["theta"][lo], color="C3", lw=0.8, ls="--", label="theta lower")
    ax.plot(Wk["x"], Wk["dstar"], color="k", lw=0.9, label="delta* wake")
    ax.plot(Wk["x"], Wk["theta"], color="k", lw=0.7, ls="--", label="theta wake")
    ax.set_ylabel("thickness / c")
    ax.set_yscale("log")
    ax.grid(alpha=0.3, which="both")
    ax.legend(ncol=3, fontsize=6)
    ax.set_title(title_line(sc, cond))
    ax = axs[1]
    ax.plot(S["x"][up], S["H"][up], color="C0", lw=1.0, label="upper")
    ax.plot(S["x"][lo], S["H"][lo], color="C3", lw=1.0, label="lower")
    ax.plot(Wk["x"], Wk["H"], color="k", lw=0.9, label="wake")
    ax.set_ylabel("H = delta*/theta")
    ax.set_ylim(1.0, min(6, np.nanmax(S["H"]) * 1.1))
    ax.grid(alpha=0.3)
    ax.legend()
    ax = axs[2]
    ax.plot(S["x"][up], np.abs(S["ue"][up]), color="C0", lw=1.0, label="upper")
    ax.plot(S["x"][lo], np.abs(S["ue"][lo]), color="C3", lw=1.0, label="lower")
    ax.plot(Wk["x"], np.abs(Wk["ue"]), color="k", lw=0.9, label="wake")
    ax.set_ylabel("|Ue| / V")
    ax.set_xlabel("x/c")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def fig_field(m, sc, cond, out, a_true=None, n=(241, 121)):
    f = m["_fieldobj"]
    xs, ys, U, V, CP, ins = f.grid(*n, box=RT.FIELD_BOX)
    X, Y = np.meshgrid(xs, ys)
    band = f.bl_mask(X, Y) & ~ins
    CPm = np.where(band, np.nan, CP)
    fig, axs = plt.subplots(2, 1, figsize=(6.4, 6.0))
    ax = axs[0]
    lv = np.linspace(-1.6, 1.0, 27)
    cs = ax.contourf(xs, ys, np.clip(CPm, lv[0], lv[-1]), levels=lv, cmap="RdBu_r")
    ax.contour(xs, ys, CPm, levels=lv[::2], colors="k", linewidths=0.25)
    Us, Vs = np.nan_to_num(U), np.nan_to_num(V)
    seeds = np.c_[np.full(15, xs[0] + 1e-3), np.linspace(ys[0] + 0.02, ys[-1] - 0.02, 15)]
    ax.streamplot(xs, ys, Us, Vs, start_points=seeds, color="k", linewidth=0.5, density=3, arrowsize=0.5)
    ax.fill(f.x, f.y, color="0.3")
    fig.colorbar(cs, ax=ax, label="Cp", shrink=0.9)
    ax.set_aspect("equal")
    ax.set_xlim(xs[0], xs[-1])
    ax.set_ylim(ys[0], ys[-1])
    ax.set_title("pressure coefficient & streamlines (inviscid outer flow + displacement sources; BL band blank)\n"
                 + title_line(sc, cond), fontsize=7)
    ax = axs[1]
    Q = np.sqrt(U ** 2 + V ** 2)
    Q = np.where(band, np.nan, Q)
    cs = ax.contourf(xs, ys, np.clip(Q, 0, 1.6), levels=np.linspace(0, 1.6, 33), cmap="viridis")
    ax.fill(f.x, f.y, color="0.3")
    # BL band and modelled velocity profiles
    ile = int(np.argmin(f.x))
    for xst in (0.2, 0.5, 0.8, 0.98):
        for sl, sgn in ((slice(0, ile + 1), 1), (slice(ile, len(f.x)), -1)):
            xx = f.x[sl]
            k = int(np.argmin(np.abs(xx - xst)))
            i = np.arange(len(f.x))[sl][k]
            d99 = f.d99()[i]
            eta = np.linspace(0, 1, 30)
            u = FR.bl_profile(f.H[i], eta)
            scale = 0.06 / 1.0
            ax.plot(f.x[i] + scale * u, f.y[i] + sgn * eta * max(d99, 1e-4) * 6, color="w", lw=0.8)
            ax.plot([f.x[i], f.x[i]], [f.y[i], f.y[i] + sgn * max(d99, 1e-4) * 6], color="w", lw=0.4, ls=":")
    d99 = f.d99()
    ax.fill(np.r_[f.x[:ile + 1], f.x[:ile + 1][::-1]], np.r_[f.y[:ile + 1], f.y[:ile + 1][::-1] + d99[:ile + 1][::-1]],
            color="orange", alpha=0.5, lw=0)
    ax.fill(np.r_[f.x[ile:], f.x[ile:][::-1]], np.r_[f.y[ile:], f.y[ile:][::-1] - d99[ile:][::-1]], color="orange",
            alpha=0.5, lw=0)
    if len(f.wx):
        ww = f.wth * 4 + f.wds
        ax.fill(np.r_[f.wx, f.wx[::-1]], np.r_[f.wy + ww, (f.wy - ww)[::-1]], color="orange", alpha=0.35, lw=0)
    fig.colorbar(cs, ax=ax, label="|V| / V_inf", shrink=0.9)
    ax.set_aspect("equal")
    ax.set_xlim(xs[0], xs[-1])
    ax.set_ylim(ys[0], ys[-1])
    ax.set_title("velocity magnitude; boundary layer / wake band (orange, delta_99 true scale) and modelled BL "
                 "profiles (white, BL height x6)", fontsize=7)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def all_figs(m, sc, cond, stem):
    paths = {}
    for kind, fn in (("cp", fig_cp), ("cf", fig_cf), ("bl", fig_bl), ("field", fig_field)):
        p = f"{stem}_{kind}.png"
        fn(m, sc, cond, p)
        paths[kind] = p
    return paths


def fig_geometry(items, out, title=None):
    """items: list of (label, v).  Shapes + camber and thickness-shape control polygons of the first item."""
    fig, axs = plt.subplots(2, 1, figsize=(7.0, 4.6), gridspec_kw={"height_ratios": [1.3, 1]})
    ax = axs[0]
    for k, (lab, v) in enumerate(items):
        x, yu, yl = geom.surfaces(v)
        ax.plot(x, yu, color=f"C{k}", lw=1.0, label=lab)
        ax.plot(x, yl, color=f"C{k}", lw=1.0)
        if k == 0:
            c, _ = geom.split(v)
            ax.plot(geom.GREV_C, c, "o:", color=f"C{k}", ms=1.8, lw=0.5, alpha=0.8, label="camber coefficients c_j")
            xc = np.linspace(0, 1, 300)
            ax.plot(xc, geom.camber(v, xc), "--", color=f"C{k}", lw=0.6)
    ax.set_aspect("equal")
    ax.legend(fontsize=6, ncol=3, loc="upper right")
    ax.set_xlabel("x/c")
    ax.set_title(title or "90-coefficient B-spline sections")
    ax = axs[1]
    for k, (lab, v) in enumerate(items):
        _, t = geom.split(v)
        ax.plot(geom.GREV_T ** 2, t, "s-", color=f"C{k}", ms=1.8, lw=0.7)
    ax.set_xlabel("x/c at the Greville abscissa of t_j (s^2)")
    ax.set_ylabel("thickness-shape coefficient t_j")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
