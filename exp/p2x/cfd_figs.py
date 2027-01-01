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
failed submissions (both conditions), the one whose set of failed checks is the most frequent, preferring the
strongest model's (opus-5-5, opus-5-6, sonnet-5-6, haiku-5-5, haiku-4-5) condition-B submission.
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


def gallery():
    T, subs = load()
    os.makedirs(OUTD, exist_ok=True)
    for tier, pre in (("hard", "bh"), ("medium", "bm")):
        ts = sorted(t for t in T if t.startswith(pre))
        fig, axs = plt.subplots(5, 4, figsize=(7.4, 8.4))
        for ax, t in zip(axs.ravel(), ts):
            n = 0
            for (tt, m, c), s in sorted(subs.items()):
                if tt != t or not s["success"]:
                    continue
                x, yu, yl = bez.surfaces(shape(s), 160)
                ls = "-" if c == "B" else "--"
                ax.plot(x, yu, color=COL[m], lw=0.8, ls=ls)
                ax.plot(x, yl, color=COL[m], lw=0.8, ls=ls)
                n += 1
            x, yu, yl = bez.surfaces(shape(T[t]["blind_design"]), 160)
            ax.plot(x, yu, color="0.6", lw=0.5, ls=":")
            ax.plot(x, yl, color="0.6", lw=0.5, ls=":")
            ax.set_aspect("equal")
            ax.set_ylim(-0.1, 0.16)
            ax.set_xticks([])
            ax.set_yticks([])
            sp = T[t]["spec"]
            ax.set_title(f"{t}: {n} successful; cl*={sp['cl_target']}, t≥{sp['t_min']}", fontsize=6)
        from matplotlib.lines import Line2D
        h = [Line2D([], [], color=COL[m], lw=1, label=m.replace("claude-", "")) for m in MODELS] + \
            [Line2D([], [], color="k", lw=1, ls="--", label="condition A"),
             Line2D([], [], color="k", lw=1, label="condition B"),
             Line2D([], [], color="0.6", lw=0.6, ls=":", label="blind design")]
        fig.legend(handles=h, loc="lower center", ncol=8, fontsize=6, frameon=False, bbox_to_anchor=(0.5, -0.01))
        fig.suptitle(f"{tier.capitalize()} tier: every successful design (graded in the task's true world)", fontsize=8)
        fig.tight_layout(rect=(0, 0.02, 1, 0.98))
        out = os.path.join(HERE, "figs", f"fig_p2d_gallery_{tier}.pdf")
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
