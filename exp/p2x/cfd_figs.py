#!/usr/bin/env python3
"""P2d CFD figures of the campaign designs (exp/eng/airfoil_bez/viz.py; live XFOIL, canonical evaluation at the
task's TRUE world; PDFs under exp/p2x/figs/cfd/).

  cfd_figs.py select            print the chosen tasks and the per-task success table (no XFOIL)
  cfd_figs.py designs           for 3 representative tasks (1 hard, 2 medium): one figure per model with the model's
                                condition-B design, the task's typical failed design, the decision-greedy Bayes design
                                after K library experiments (the reference) and the blind s0 design: geometry +
                                control polygons, Cp, Cf with transition, delta*/theta, H, Cl-alpha, drag polar
  cfd_figs.py gallery           geometry gallery of all successful designs, one panel per task (no XFOIL)
Inputs: revealed key and referee log (exp/p2x/revealed/p2d/), run.py plan (player -> model, condition).
Selection rule (fixed before plotting): hard = the hard task with the most condition-B successes over the 5 models
(ties: more A successes, then task id); medium = the medium task with the most B successes and the medium task whose
B success count is closest to 3 of 5 (mixed outcomes; ties as above).  Typical failed design of a task = among its
failed submissions (both conditions), one whose set of failed checks is the most frequent: the submission of the
strongest model in that set (order opus-5-5, opus-5-6, sonnet-5-6, haiku-5-5, haiku-4-5), its condition-B one if that
model has both (so the typical failure can be a condition-A design, e.g. bm01: opus-5-6 A).
  cfd_figs.py overlay           one figure per selected task with all five models' B designs, the reference, the blind
                                design and the typical failure (panels b, c, e, f, g)
"""
import collections
import json
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
HERE = os.path.dirname(os.path.abspath(__file__))
AB = os.path.join(os.path.dirname(HERE), "eng", "airfoil_bez")
sys.path.insert(0, AB)
sys.path.insert(0, HERE)
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import bez  # noqa: E402
import run as RUN  # noqa: E402
import world as W  # noqa: E402

REV = os.path.join(HERE, "revealed", "p2d")
OUTD = os.path.join(HERE, "figs", "cfd")
MODELS = ["claude-haiku-4-5", "claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6", "claude-opus-5-5"]
STRENGTH = ["claude-opus-5-5", "claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-5-5", "claude-haiku-4-5"]
COL = {m: c for m, c in zip(MODELS, ["#9e9ac8", "#6a51a3", "#2171b5", "#cb181d", "#fd8d3c"])}
CHECK_NAME = {"converged": "not converged", "cl_ok": "lift window", "cd_ok": "drag cap", "cm_ok": "moment cap",
              "off_converged": "off-design not converged", "stall_margin_ok": "lift margin at +3°",
              "t_ok": "min. thickness", "xt_ok": "thickness location", "rle_ok": "LE radius"}


def plain(checks):
    return ", ".join(CHECK_NAME.get(k, k) for k in checks)


def load():
    T = json.load(open(os.path.join(REV, "tasks.json")))["tasks"]
    P = RUN.plan(families=["airfoil"])
    subs = {}
    for line in open(os.path.join(REV, "referee_log.jsonl")):
        r = json.loads(line)
        if r.get("endpoint") == "/submit" and r.get("counted") and r["player"] in P:
            s = P[r["player"]]
            subs[(r["task"], RUN.CONFIGS[s["config"]][0], s["cond"])] = dict(player=r["player"], **r["result"])
    return T, subs


def select(T, subs):
    def score(t, cond):
        return sum(bool(subs.get((t, m, cond), {}).get("success")) for m in MODELS)
    hard = sorted((t for t in T if t.startswith("bh")), key=lambda t: (-score(t, "B"), -score(t, "A"), t))
    med = sorted((t for t in T if t.startswith("bm")), key=lambda t: (-score(t, "B"), -score(t, "A"), t))
    m1 = med[0]
    m2 = sorted((t for t in med if t != m1), key=lambda t: (abs(score(t, "B") - 3), -score(t, "A"), t))[0]
    return [hard[0], m1, m2], score


def typical_failure(t, subs):
    fails = [(m, c, s) for (tt, m, c), s in subs.items() if tt == t and not s["success"]]
    if not fails:
        return None
    sig = lambda s: tuple(sorted(k for k, v in (s.get("checks") or {}).items() if not v))  # noqa: E731
    mode = collections.Counter(sig(s) for _, _, s in fails).most_common(1)[0][0]
    cand = [(STRENGTH.index(m), c != "B", m, c, s) for m, c, s in fails if sig(s) == mode]
    _, _, m, c, s = sorted(cand, key=lambda x: x[:2])[0]
    return m, c, s, mode


def bayes_design(t, task):
    import refs as R
    L = R.Lib()
    spec, wi = task["spec"], int(task["world_index"])
    K = W.TIERS[task["tier"]]["K"]
    S = L.success(spec)
    out, log = R.run_bayes(L, S, wi, "decision", K, np.random.default_rng(0))
    ag = R.Bayes(L, S, "decision", None)
    for (q, si, a), sym in log:
        ag.observe(ag.Emeta.index((q, si, a)), sym)
    si, ai, v = ag.decide()
    return L.design(si, ai), bool(S[si, ai, wi]), K


def shape(d):
    return {k: float(d[k]) for k in bez.SHAPE_KEYS}


def designs():
    import viz
    T, subs = load()
    tasks, score = select(T, subs)
    os.makedirs(OUTD, exist_ok=True)
    made = []
    for t in tasks:
        task = T[t]
        wd = W.world_dict(int(task["world_index"]))
        bd, bok, K = bayes_design(t, task)
        tf = typical_failure(t, subs)
        blind = task["blind_design"]
        for m in MODELS:
            s = subs.get((t, m, "B"))
            if s is None:
                continue
            comp = {}
            if tf and not (tf[0] == m and tf[1] == "B"):
                comp[f"typical failure: {tf[0].replace('claude-', '')} {tf[1]} (fails {plain(tf[3])})"] = \
                    (shape(tf[2]), float(tf[2]["alpha"]))
            comp[f"Bayes reference after K={K} ({'succeeds' if bok else 'fails'})"] = (shape(bd), float(bd["alpha"]))
            comp[f"blind design ({'succeeds' if task['blind_success_true_world'] else 'fails'})"] = \
                (shape(blind), float(blind["alpha"]))
            failed = [k for k, v in (s.get("checks") or {}).items() if not v]
            lab = f"{m.replace('claude-', '')} B ({'succeeds' if s['success'] else 'fails ' + plain(failed)})"
            out = os.path.join(OUTD, f"fig_cfd_{t}_{m.replace('claude-', '')}.pdf")
            only = os.environ.get("CFD_ONLY")
            if only and f"{t}_{m.replace('claude-', '')}" not in only.split(","):
                continue
            viz.fig_design(shape(s), float(s["alpha"]), wd, out, spec=task["spec"], label=lab, compare=comp,
                           title=f"Task {t} ({task['tier']} tier, K = {K}), true world: Re = {wd['re']:.3g}, "
                                 f"Ncrit = {wd['ncrit']:g}, M = {wd['mach']:g}, δ = {wd['delta']:+g}°; "
                                 f"target Cl = {task['spec']['cl_target']} ± {task['spec']['cl_tol']}")
            made.append(out)
            print(out, flush=True)
    if os.environ.get("CFD_ONLY"):
        return
    json.dump({"tasks": tasks, "figures": [os.path.relpath(x, HERE) for x in made]},
              open(os.path.join(OUTD, "index.json"), "w"), indent=1)


def overlay():
    """One figure per selected task: all five models' condition-B designs (model colours), the decision-greedy Bayes
    reference (black), the blind design (grey) and the typical failed design (brown, if it is not one of the B
    designs already shown), live XFOIL in the true world; panels (b) Cp, (c) Cf, (e) H, (f) lift curve, (g) drag
    polar of fig_design.  Output: exp/p2x/figs/cfd/fig_cfd_overlay_<task>.pdf."""
    import viz
    import simlayer as SL
    from matplotlib.lines import Line2D
    T, subs = load()
    tasks, score = select(T, subs)
    only = os.environ.get("CFD_ONLY")
    os.makedirs(OUTD, exist_ok=True)
    for t in tasks:
        if only and t not in only.split(","):
            continue
        task, spec = T[t], T[t]["spec"]
        wd = W.world_dict(int(task["world_index"]))
        re, nc, mach, dl = wd["re"], wd["ncrit"], wd["mach"], wd["delta"]
        fi = W.FLOWS.index((re, nc, mach))
        bd, bok, K = bayes_design(t, task)
        tf = typical_failure(t, subs)
        items = []   # (label, shape, alpha, colour, lw, zorder)
        for m in MODELS:
            s = subs.get((t, m, "B"))
            if s is None:
                continue
            failed = [k for k, v in (s.get("checks") or {}).items() if not v]
            tag = " [typical failure]" if tf and tf[0] == m and tf[1] == "B" else ""
            items.append((f"{m.replace('claude-', '')} B: {'succeeds' if s['success'] else 'fails ' + plain(failed)}{tag}",
                          shape(s), float(s["alpha"]), COL[m], 1.0, 3))
        items.append((f"Bayes reference after K={K}: {'succeeds' if bok else 'fails'}", shape(bd), float(bd["alpha"]),
                      "k", 1.1, 4))
        blind = task["blind_design"]
        items.append((f"blind design: {'succeeds' if task['blind_success_true_world'] else 'fails'}", shape(blind),
                      float(blind["alpha"]), "0.55", 1.0, 2))
        if tf and tf[1] != "B":
            items.append((f"typical failure: {tf[0].replace('claude-', '')} {tf[1]}: fails {plain(tf[3])}",
                          shape(tf[2]), float(tf[2]["alpha"]), "#8c510a", 1.0, 2))
        # live XFOIL results are kept in a scratch pickle so that layout-only reruns do not repeat the polars
        import pickle
        pk = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"p2d_overlay_{t}.pkl")
        memo = pickle.load(open(pk, "rb")) if os.path.exists(pk) else {}

        def _memo(key, fn):
            if key not in memo:
                memo[key] = fn()
                pickle.dump(memo, open(pk, "wb"))
            return memo[key]
        res = [_memo(("an", bez.shape_key(p), a), lambda p=p, a=a: viz.analyse(p, a + dl, re, nc, mach))
               for _, p, a, *_ in items]
        fig = plt.figure(figsize=(7.2, 8.2))
        gs = fig.add_gridspec(3, 2, hspace=0.55, wspace=0.3)
        axcp, axcf = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
        axh, axl = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
        axp, axleg = fig.add_subplot(gs[2, 0]), fig.add_subplot(gs[2, 1])
        cf_all, cds = [], []
        for (lab, p, a, c, lw, z), r in zip(items, res):
            if not r["converged"]:
                continue
            x, cpv = r["cp"][:, 0], r["cp"][:, 1]
            up, lo = viz.split_surfaces(x)
            axcp.plot(x[up], cpv[up], color=c, lw=lw, zorder=z)
            axcp.plot(x[lo], cpv[lo], color=c, lw=lw * 0.8, ls="--", zorder=z)
            bl = r["bl"]
            bx = bl[:, 1]
            bup, blo = viz.split_surfaces(bx)
            for sl, ls, sname, xt in ((bup, "-", "upper", r["xtr_top"]), (blo, "--", "lower", r["xtr_bot"])):
                axcf.plot(bx[sl], bl[sl, 6], color=c, ls=ls, lw=0.8, zorder=z)
                axh.plot(bx[sl], np.clip(bl[sl, 7], 0, 8), color=c, ls=ls, lw=0.8, zorder=z)
                mk = dict(marker="v", mfc=c, mec=c) if sname == "upper" else dict(marker="^", mfc="white", mec=c)
                if xt < 0.999:
                    axcf.plot([xt], [0], ls="", ms=4, zorder=6, **mk)
            cf_all.append(bl[(bx > 0.05) & (bx < 0.999), 6])
            g, arr = _memo(("polar", bez.shape_key(p)), lambda p=p: viz.polar(p, re, nc, mach))
            axl.plot(g - dl, arr[0], color=c, lw=lw, zorder=z)
            axp.plot(arr[1], arr[0], color=c, lw=lw, zorder=z)
            axl.plot([a], [r["cl"]], "o", color=c, ms=3.5, zorder=6)
            axp.plot([r["cd"]], [r["cl"]], "o", color=c, ms=3.5, zorder=6)
            cds.append(r["cd"])
            ro = SL.EvalCache().get(p, fi, a + dl + spec["off_dalpha"])[0]
            if ro and ro["converged"]:
                axl.plot([a + spec["off_dalpha"]], [ro["cl"]], "x", color=c, ms=4.5, zorder=6)
        tt, tol = spec["cl_target"], spec["cl_tol"]
        for a_ in (axl, axp):
            a_.axhspan(tt - tol, tt + tol, color="0.87", zorder=0)
        axl.axhline(tt + spec["dcl_off"], color="0.5", ls=":", lw=0.8)
        axl.text(1.01, tt + spec["dcl_off"], "$C_l^*{+}0.2$", fontsize=6, color="0.35", ha="left", va="center",
                 transform=axl.get_yaxis_transform(), clip_on=False)
        cr = SL.cd_ref(fi, tt)
        cap = spec["rho"] * cr
        axp.axvline(cap, color="0.3", ls=":", lw=1.0)
        axp.plot([cr], [tt], "k*", ms=6)
        cds.append(cap)
        axp.set_ylim(tt - 0.45, tt + 0.45)
        axp.set_xlim(0.75 * min(cds), 1.45 * max(cds))
        axl.set_ylim(min(axl.get_ylim()[0], tt - 0.6), max(axl.get_ylim()[1], tt + 0.5))
        axcp.invert_yaxis()
        if cf_all:
            cc = np.concatenate(cf_all)
            cc = cc[np.isfinite(cc)]
            axcf.set_ylim(min(-0.0008, float(cc.min()) * 1.2), max(float(np.percentile(cc, 99)) * 1.15, 0.004))
        axcf.axhline(0, color="k", lw=0.6)
        axh.set_ylim(0, 8.2)
        for a_, xl, yl, ti in ((axcp, "x/c", "$C_p$", "(b) $C_p$ at the true incidence (solid upper, dashed lower)"),
                               (axcf, "x/c", "$C_f$", "(c) skin friction (LE peak clipped);\ntransition ▼ upper, △ lower"),
                               (axh, "x/c", "$H=\\delta^*/\\theta$", "(e) shape factor (solid upper, dashed lower)"),
                               (axl, "body-axis angle α (deg)", "$C_l$", "(f) lift curve: ○ design point, × α+3°"),
                               (axp, "$C_d$", "$C_l$", "(g) drag polar; dotted: drag cap, ★ NACA 2412 fit")):
            a_.set_xlabel(xl, fontsize=7.5)
            a_.set_ylabel(yl, fontsize=7.5)
            a_.set_title(ti, fontsize=7.5, pad=16 if a_ is axl else 4)
            a_.tick_params(labelsize=7)
        sec = axl.secondary_xaxis("top", functions=(lambda x, d=dl: x + d, lambda x, d=dl: x - d))
        sec.tick_params(labelsize=6.5)
        axleg.axis("off")
        h = [Line2D([], [], color=c, lw=1.6, label=lab) for lab, _, _, c, _, _ in items]
        h.append(Line2D([], [], color="0.87", lw=6, label=f"lift window $C_l^*$ = {tt} ± {tol}"))
        lg = axleg.legend(handles=h, loc="upper left", fontsize=6.2, frameon=False, borderaxespad=0,
                          title=f"Task {t} ({task['tier']}, K = {K}); true world: Re = {re:.3g},\n"
                                f"$N_{{crit}}$ = {nc:g}, M = {mach:g}, δ = {dl:+g}° (top axis of (f): α+δ)",
                          title_fontsize=6.5)
        lg._legend_box.align = "left"
        out = os.path.join(OUTD, f"fig_cfd_overlay_{t}.pdf")
        fig.savefig(out, bbox_inches="tight")
        plt.close(fig)
        print(out, flush=True)


def gallery():
    """Both tiers on one page: every successful design, one panel per task (no XFOIL)."""
    from matplotlib.lines import Line2D
    T, subs = load()
    os.makedirs(OUTD, exist_ok=True)
    fig, axs = plt.subplots(10, 4, figsize=(7.2, 7.0))
    for r0, (tier, pre) in ((0, ("hard", "bh")), (5, ("medium", "bm"))):
        ts = sorted(t for t in T if t.startswith(pre))
        for ax, t in zip(axs[r0:r0 + 5].ravel(), ts):
            n = 0
            for (tt, m, c), s in sorted(subs.items()):
                if tt != t or not s["success"]:
                    continue
                x, yu, yl = bez.surfaces(shape(s), 160)
                ls = "-" if c == "B" else "--"
                ax.plot(x, yu, color=COL[m], lw=0.7, ls=ls)
                ax.plot(x, yl, color=COL[m], lw=0.7, ls=ls)
                n += 1
            x, yu, yl = bez.surfaces(shape(T[t]["blind_design"]), 160)
            ax.plot(x, yu, color="0.6", lw=0.5, ls=":")
            ax.plot(x, yl, color="0.6", lw=0.5, ls=":")
            ax.set_aspect("equal")
            ax.set_xlim(-0.01, 1.01)
            ax.set_ylim(-0.09, 0.15)
            ax.set_xticks([])
            ax.set_yticks([])
            for sp_ in ax.spines.values():
                sp_.set_linewidth(0.4)
            sp = T[t]["spec"]
            ax.set_title(f"{t}: {n} successful; $C_l^*$={sp['cl_target']}, t≥{sp['t_min']}", fontsize=5.8, pad=1.5)
    h = [Line2D([], [], color=COL[m], lw=1, label=m.replace("claude-", "")) for m in MODELS] + \
        [Line2D([], [], color="k", lw=1, ls="--", label="condition A"),
         Line2D([], [], color="k", lw=1, label="condition B"),
         Line2D([], [], color="0.6", lw=0.6, ls=":", label="blind design")]
    fig.legend(handles=h, loc="lower center", ncol=8, fontsize=6, frameon=False, bbox_to_anchor=(0.5, -0.005))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.97, bottom=0.05, hspace=0.38, wspace=0.04)
    for ax in axs[5:].ravel():     # gap between the tiers
        b = ax.get_position()
        ax.set_position([b.x0, b.y0 - 0.015, b.width, b.height])
    fig.text(0.5, 0.995, "hard tier (K = 1)", ha="center", va="top", fontsize=7, weight="bold")
    p5 = axs[5, 0].get_position()
    fig.text(0.5, p5.y1 + 0.028, "medium tier (K = 2)", ha="center", va="bottom", fontsize=7, weight="bold")
    out = os.path.join(HERE, "figs", "fig_p2d_gallery.pdf")
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print(out)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "select"
    if cmd == "select":
        T, subs = load()
        tasks, score = select(T, subs)
        for t in sorted(T):
            print(t, "B", score(t, "B"), "A", score(t, "A"), "<-- selected" if t in tasks else "")
        for t in tasks:
            tf = typical_failure(t, subs)
            print(t, "typical failure:", tf and (tf[0], tf[1], tf[3]))
    elif cmd == "designs":
        designs()
    elif cmd == "gallery":
        gallery()
    elif cmd == "overlay":
        overlay()
