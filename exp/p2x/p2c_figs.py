#!/usr/bin/env python3
"""P2c (hydraulics hard tiers) paper figures, from the revealed set p2c and the P2 fluids solver
(exp/eng/fluids/world.py: GGA solver validated against EPANET 2.2).

  fig_p2c_overview.pdf        success per model x condition x tier with the set/prior references; information
                              acquired per game (bits); posterior success of the submitted design (all games) vs s0
  fig_p2c_task_<fn>.pdf       one representative task: (a) network schematic with the TRUE blockages and the two
                              players' pipe replacements, junctions coloured by the successful design's pressure;
                              (b) junction pressures of the successful (B) and failed (A) designs of one model and of
                              the blind design, with the 22-32 m window; (c) tank-main flow vs pump speed for both
                              upgrade sets in the true world (lines) and over each player's consistent worlds
                              (10-90 % band over ALL consistent worlds), with the 12-16 L/s window and the submitted speeds;
                              right axis: each player's own-posterior P(success) of its upgrade set vs speed
Output: exp/p2x/figs/p2c/.  Needs numba (repo .venv):  .venv/bin/python exp/p2x/p2c_figs.py
"""
import json
import os
import sys
from collections import defaultdict

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FL = os.path.join(os.path.dirname(HERE), "eng", "fluids")
sys.path.insert(0, FL)
sys.path.insert(0, os.path.dirname(FL))
import world as W  # noqa: E402

REV = os.path.join(HERE, "revealed", "p2c")
FIG = os.path.join(HERE, "figs", "p2c")
NUM = os.path.join(HERE, "out", "analysis", "hydraulics", "p2c_numbers.json")
MODELS = {"1": "haiku-4-5", "2": "haiku-5-5", "3": "sonnet-5-6", "4": "opus-5-6", "5": "opus-5-5"}
MCOL = {"haiku-4-5": "#9e9e9e", "haiku-5-5": "#7b5ea7", "sonnet-5-6": "#2a9d8f", "opus-5-6": "#e76f51",
        "opus-5-5": "#264653"}
BLIND = ((("P2", 350), ("P13", 200)), 1.00)
# representative tasks: (task, successful player, failed player) -- same model, same tier, B vs A
CASES = [("fn01", "h3aB1", "h3aA1"), ("fn05", "h5aB1", "h5aA1"), ("fn17", "h4aB2", "h4aA4")]
_X = 1.7
POS = {"J1": (0, 1), "J2": (_X, 1), "J3": (2 * _X, 1), "J4": (3 * _X, 1), "J5": (0, 0), "J6": (_X, 0),
       "J7": (2 * _X, 0), "J8": (3 * _X, 0), "J9": (0, -1), "J10": (_X, -1), "J11": (2 * _X, -1), "J12": (3 * _X, -1),
       "R1": (-1.5, 1), "T1": (3 * _X + 1.5, 1)}
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "legend.fontsize": 6.8,
                     "pdf.fonttype": 42})


def load_log():
    qs, sub = defaultdict(list), {}
    for line in open(os.path.join(REV, "referee_log.jsonl")):
        r = json.loads(line)
        if r["player"].startswith("test"):
            continue
        if r["kind"] == "query":
            qs[(r["player"], r["task"])].append((r["query"], r["reading"]))
        elif r["kind"] == "submit":
            sub[(r["player"], r["task"])] = r
    return qs, sub


def upg_of(design):
    return tuple(sorted((W.PIPE_IDS.index(u["pipe"]), int(u["diameter_mm"])) for u in design.get("upgrades") or []))


def consistent(hist):
    C = np.arange(W.N_THETA)
    for q, obs in hist:
        closed, speed, tcv, node = W.parse_query(q)
        C = C[W.observe(C, closed, speed, tcv, node) == obs]
    return C


def sweep(idx, upg, speeds):
    """Tank flow, pmin, pmax (len(idx), len(speeds)) for one upgrade set over pump speeds."""
    idx = np.asarray(idx)
    S, n = len(idx), len(speeds)
    ii = np.repeat(idx, n)
    sp = np.tile(speeds, S)
    ok, pmn, pmx, qt, _ = W.evaluate_batch(ii, np.repeat(W.upgrade_vector(upg)[None], S * n, 0), sp,
                                           np.zeros(S * n, int))
    f = lambda a: a.reshape(S, n)  # noqa: E731
    return f(qt) * 1000.0, f(pmn), f(pmx), f(ok)


def draw_network(ax, theta, p_nodes, upgB, upgA, title):
    blocked = theta["blocked"]
    for k, (pid, a, b, L, dmm) in enumerate(W.PIPES):
        (x1, y1), (x2, y2) = POS[a], POS[b]
        col, lw, z = "#b0b0b0", 0.9 + dmm / 90.0, 1
        if pid in blocked:
            col = "#c0392b" if blocked[pid] == "severe" else "#f39c12"
            z = 3
        ax.plot([x1, x2], [y1, y2], color=col, lw=lw, zorder=z, solid_capstyle="round")
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        vert = x1 == x2
        ax.text(mx + (0.09 if vert else 0), my + (0 if vert else 0.08), pid, fontsize=6.3, color="#555",
                ha="left" if vert else "center", va="center" if vert else "bottom", zorder=6)
        if pid in blocked:
            ax.plot(mx, my, marker="X", ms=7, color=col, mec="k", mew=0.4, zorder=7)
        for upg, c, off in ((upgB, "#1f77b4", -1), (upgA, "#8e44ad", 1)):
            if k in dict(upg):
                d = 0.07 * off
                dx, dy = (d, 0) if vert else (0, d)
                ax.plot([x1 + dx, x2 + dx], [y1 + dy, y2 + dy], color=c, lw=1.6, ls="-" if off < 0 else (0, (2, 1)),
                        zorder=4)
    # pump and tank
    (xr, yr), (xj, yj) = POS["R1"], POS["J1"]
    ax.plot([xr, xj], [yr, yj], color="#444", lw=1.2, zorder=1)
    ax.plot((xr + xj) / 2, yr, marker="o", ms=9, mfc="w", mec="#444", zorder=5)
    ax.text((xr + xj) / 2, yr, "P", fontsize=6, ha="center", va="center", zorder=6)
    ax.plot(xr, yr, marker="s", ms=9, color="#5dade2", mec="k", mew=0.4, zorder=5)
    ax.text(xr, yr - 0.22, "R1", fontsize=6, ha="center")
    ax.plot(*POS["T1"], marker="^", ms=10, color="#5dade2", mec="k", mew=0.4, zorder=5)
    ax.text(POS["T1"][0], POS["T1"][1] - 0.25, "T1", fontsize=6, ha="center")
    ax.plot(POS["T1"][0] - 0.55, 1, marker=(2, 0, 90), ms=7, color="k", zorder=5)   # TCV tick
    cmap = plt.get_cmap("RdYlBu")
    norm = matplotlib.colors.Normalize(14, 40)
    for i, j in enumerate(W.JUNCTIONS):
        x, y = POS[j]
        p = p_nodes[i]
        ok = 22 <= p <= 32
        ax.scatter([x], [y], s=70, c=[cmap(norm(p))], edgecolors="k" if ok else "#e74c3c",
                   linewidths=0.5 if ok else 1.6, zorder=8)
        ax.text(x - 0.1, y + 0.11, j, fontsize=6.5, ha="right", va="bottom", zorder=9)
    sm = matplotlib.cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = plt.colorbar(sm, ax=ax, fraction=0.025, pad=0.0, shrink=0.8)
    cb.set_label("pressure, successful design (m)", fontsize=6.5)
    cb.ax.tick_params(labelsize=6)
    cb.ax.axhspan(22, 32, color="k", alpha=0.12)
    ax.set_xlim(-1.9, 3 * _X + 1.9)
    ax.set_ylim(-1.35, 1.75)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, loc="left")
    leg = [Line2D([0], [0], color="#c0392b", lw=2.5, marker="X", mec="k", mew=0.4, label="severe blockage (ξ=1200)"),
           Line2D([0], [0], color="#f39c12", lw=2.5, marker="X", mec="k", mew=0.4, label="moderate blockage (ξ=150)"),
           Line2D([0], [0], color="#1f77b4", lw=1.6, label="replaced, successful design"),
           Line2D([0], [0], color="#8e44ad", lw=1.6, ls=(0, (2, 1)), label="replaced, failed design")]
    ax.legend(handles=leg, loc="upper center", bbox_to_anchor=(0.5, 0.04), ncol=4, frameon=False, fontsize=6.2,
              borderaxespad=0, handlelength=2.2, columnspacing=1.2)


def fmt_design(upg, sp):
    return "+".join(f"{W.PIPE_IDS[k]}@{d}" for k, d in upg) + f", ω={sp:.2f}"


def task_figure(task, pB, pA, tasks, qs, sub, summary):
    th = tasks[task]["theta"]
    idx = int(tasks[task]["theta_index"])
    sB, sA = sub[(pB, task)], sub[(pA, task)]
    uB, wB = upg_of(sB["design"]), float(sB["design"]["pump_speed"])
    uA, wA = upg_of(sA["design"]), float(sA["design"]["pump_speed"])
    ubl = tuple(sorted((W.PIPE_IDS.index(p), d) for p, d in BLIND[0]))
    designs = [("B (code)", uB, wB, "#1f77b4", "o"), ("A (reasoning)", uA, wA, "#8e44ad", "s"),
               ("blind $s_0$ design", ubl, BLIND[1], "#7f8c8d", "^")]
    pres = {}
    for name, u, w, _, _ in designs:
        ok, met = W.evaluate_design(np.array([idx]), u, w, 0)
        pres[name] = (bool(ok[0]), met["pressures"][0], float(met["q_tank"][0]) * 1000)
    assert pres["B (code)"][0] and not pres["A (reasoning)"][0], task
    model = MODELS[pB[1]]
    fig = plt.figure(figsize=(7.0, 5.3))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.05], hspace=0.3, wspace=0.28)
    ax0 = fig.add_subplot(gs[0, :])
    draw_network(ax0, th, pres["B (code)"][1], uB, uA,
                 f"(a) {task}: true world, {model} designs")
    txt = (f"roughness {th['old_pipe_roughness_mm']:g} mm; J10×{th['demand_multiplier_J10']:g}, "
           f"J11×{th['demand_multiplier_J11']:g}; wear {th['pump_wear_factor']:g}; district ×"
           f"{th['district_demand_factor']:g}\n{tasks[task]['n_ok_designs']} of 36,900 designs succeed")
    ax0.text(1.5 * _X, 1.72, txt, fontsize=6.5, ha="center", va="top", color="#333")
    # (b) junction pressures
    ax1 = fig.add_subplot(gs[1, 0])
    x = np.arange(12)
    ax1.axhspan(22, 32, color="#27ae60", alpha=0.13, lw=0)
    for i, (name, u, w, c, mk) in enumerate(designs):
        ok, p, q = pres[name]
        lab = f"{name}: {'pass' if ok else 'fail'}, tank {q:.1f} L/s"
        ax1.plot(x + (i - 1) * 0.12, p, marker=mk, ms=3.2, lw=0.7, color=c, label=lab,
                 mfc=c if ok else "w")
    ax1.set_xticks(x)
    ax1.set_xticklabels([j[1:] for j in W.JUNCTIONS], fontsize=6)
    ax1.set_xlabel("junction J")
    ax1.set_ylabel("pressure head (m)")
    ax1.set_title("(b) junction pressures, true world", loc="left")
    lo = min(14, min(pres[n][1].min() for n in pres) - 1)
    hi = max(38, max(pres[n][1].max() for n in pres) + 1)
    ax1.set_ylim(lo, hi)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), frameon=False, fontsize=6.3)
    # (c) tank-flow window vs pump speed
    ax2 = fig.add_subplot(gs[1, 1])
    speeds = W.DESIGN_SPEEDS
    ax2.axhspan(12, 16, color="#27ae60", alpha=0.13, lw=0)
    ax2b = ax2.twinx()
    for (name, u, w, c, mk), pl in ((designs[0], pB), (designs[1], pA)):
        C = consistent(qs[(pl, task)])
        summary[f"{task}/{pl}/consistent"] = int(len(C))
        qt, _, _, okC = sweep(C, u, speeds)            # ALL consistent worlds (review R1 M6: no subsample)
        lo_, hi_ = np.percentile(qt, [10, 90], axis=0)
        ax2.fill_between(speeds, lo_, hi_, color=c, alpha=0.16, lw=0)
        pok = okC.mean(0)                              # own-posterior P(success) of this upgrade set vs speed
        ax2b.plot(speeds, pok, color=c, lw=0.9, ls=(0, (3, 1.5)), alpha=0.9)
        qtt, pmn, pmx, okt = sweep([idx], u, speeds)
        ax2.plot(speeds, qtt[0], color=c, lw=1.2, label=f"{name} set ({len(C)} consistent worlds)")
        okw = okt[0]
        if okw.any():
            ax2.plot(speeds[okw], qtt[0][okw], color=c, lw=3.2, alpha=0.6, solid_capstyle="butt")
        qsel = np.interp(w, speeds, qtt[0])
        ax2.plot([w], [qsel], marker=mk, ms=5, color=c, mfc=c if pres[name][0] else "w", mew=1.0, zorder=5)
        k = int(np.argmin(np.abs(speeds - w)))
        ax2b.plot([w], [pok[k]], marker=mk, ms=4, color=c, mfc="w", mew=0.8, zorder=5)
        summary[f"{task}/{pl}/speeds_success"] = [float(s_) for s_ in speeds[okw]]
        summary[f"{task}/{pl}/q_tank_true"] = float(qsel)
        summary[f"{task}/{pl}/band10_90_at"] = {f"{speeds[j]:.2f}": [float(lo_[j]), float(hi_[j]), float(hi_[j] - lo_[j])]
                                                for j in range(max(0, k - 2), min(len(speeds), k + 3))}
        summary[f"{task}/{pl}/p_own_at_submitted"] = float(pok[k])
        summary[f"{task}/{pl}/p_own_by_speed"] = {f"{speeds[j]:.2f}": float(pok[j]) for j in range(len(speeds))
                                                  if pok[j] > 0}
        jb = int(np.argmax(pok))
        summary[f"{task}/{pl}/p_own_best"] = [float(speeds[jb]), float(pok[jb])]
    ax2b.set_ylim(0, 1.6)
    ax2b.set_yticks([0, 0.5, 1.0])
    ax2b.set_ylabel("own-posterior P(success), dashed", fontsize=6.5)
    ax2b.tick_params(labelsize=6)
    ax2.set_xlabel("pump speed ω (design)")
    ax2.set_ylabel("tank-main flow P15 (L/s)")
    ax2.set_title("(c) tank-flow window and own-posterior P(success)", loc="left")
    ax2.set_xlim(max(0.8, min(wB, wA) - 0.08), min(1.2, max(wB, wA) + 0.08))
    yl = ax2.get_ylim()
    ax2.set_ylim(max(yl[0], -20), min(yl[1], 40))
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), frameon=False, fontsize=6.3)
    summary[f"{task}/designs"] = {n: {"design": fmt_design(u, w), "success": pres[n][0],
                                      "pmin": float(pres[n][1].min()), "pmax": float(pres[n][1].max()),
                                      "q_tank": pres[n][2]} for n, u, w, _, _ in designs}
    out = os.path.join(FIG, f"fig_p2c_task_{task}.pdf")
    fig.savefig(out, bbox_inches="tight")
    fig.savefig(out.replace(".pdf", ".png"), bbox_inches="tight", dpi=160)
    plt.close(fig)
    print("wrote", out, flush=True)


def overview():
    N = json.load(open(NUM))
    cells = {(c["tier"], c["model"].replace("claude-", ""), c["cond"]): c for c in N["cells"]}
    ms = list(MODELS.values())
    fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.3), gridspec_kw={"wspace": 0.38})
    for ti, (tier, K) in enumerate((("a", 4), ("b", 3))):
        ref = N["references"][tier]
        for mi, m in enumerate(ms):
            for cond, off in (("A", -0.12), ("B", 0.12)):
                c = cells[(tier, m, cond)]
                x = ti * 6 + mi + off
                lo, hi = c["ci95"]
                axs[0].plot([x, x], [lo, hi], color=MCOL[m], lw=0.8)
                axs[0].plot(x, c["s"], marker="o", ms=4, color=MCOL[m], mfc="w" if cond == "A" else MCOL[m])
        axs[0].plot([ti * 6 - 0.4, ti * 6 + 4.4], [ref["ref_set"]] * 2, color="k", lw=0.9)
        axs[0].plot([ti * 6 - 0.4, ti * 6 + 4.4], [ref["ref_prior"]] * 2, color="k", lw=0.9, ls="--")
        axs[0].plot([ti * 6 - 0.4, ti * 6 + 4.4], [0.0877] * 2, color="#7f8c8d", lw=0.8, ls=":")
        axs[0].text(ti * 6 + 2, 1.02, f"K = {K}", ha="center", fontsize=7)
    axs[0].set_xticks([])
    axs[0].set_ylim(-0.02, 1.08)
    axs[0].set_ylabel("success rate s (Wilson 95%)")
    axs[0].set_title("(a) success on the 20 tasks", loc="left")
    # (b) information acquired
    for ti, (tier, K) in enumerate((("a", 4), ("b", 3))):
        for mi, m in enumerate(ms):
            for cond, off in (("A", -0.12), ("B", 0.12)):
                g = N["games"].get(f"{m}/{tier}/{cond}")
                if not g:
                    continue
                axs[1].plot(ti * 6 + mi + off, g["mean_I_bits"], marker="o", ms=4, color=MCOL[m],
                            mfc="w" if cond == "A" else MCOL[m])
        r = N["ref_info_set"][str(K)]["mean_I_bits"]
        axs[1].plot([ti * 6 - 0.4, ti * 6 + 4.4], [r, r], color="k", lw=0.9)
        axs[1].text(ti * 6 + 2, 17.6, f"K = {K}", ha="center", fontsize=7)
    axs[1].axhline(np.log2(163800), color="#7f8c8d", lw=0.8, ls=":")
    axs[1].set_xticks([])
    axs[1].set_ylim(0, 18.5)
    axs[1].set_ylabel("information acquired I (bits)")
    axs[1].set_title("(b) bits acquired per game", loc="left")
    # (c) posterior success of own design (all games)
    for ti, (tier, K) in enumerate((("a", 4), ("b", 3))):
        for mi, m in enumerate(ms):
            for cond, off in (("A", -0.12), ("B", 0.12)):
                g = N["games"].get(f"{m}/{tier}/{cond}")
                if not g:
                    continue
                axs[2].plot(ti * 6 + mi + off, g["mean_p_sub_uncond"], marker="o", ms=4, color=MCOL[m],
                            mfc="w" if cond == "A" else MCOL[m])
                bm = N.get("rev1", {}).get("blind_matched", {}).get(f"{m}/{tier}/{cond}")
                if bm:   # blind design evaluated on the same games' consistent sets (review R1 M1)
                    axs[2].plot(ti * 6 + mi + off, bm["blind"], marker="_", ms=6, mew=1.2, color="#7f8c8d", zorder=1)
        axs[2].text(ti * 6 + 2, 0.78, f"K = {K}", ha="center", fontsize=7)
    axs[2].set_xticks([])
    axs[2].set_ylim(-0.02, 0.82)
    axs[2].set_ylabel("posterior success of own design")
    axs[2].set_title("(c) design under own posterior", loc="left")
    h = [Line2D([0], [0], color=MCOL[m], marker="o", lw=0, label=m) for m in ms]
    h += [Line2D([0], [0], color="k", marker="o", mfc="w", lw=0, label="A: reasoning only"),
          Line2D([0], [0], color="k", marker="o", lw=0, label="B: code scratchpad"),
          Line2D([0], [0], color="k", lw=0.9, label="info-greedy reference (set)"),
          Line2D([0], [0], color="k", lw=0.9, ls="--", label="reference (prior)"),
          Line2D([0], [0], color="#7f8c8d", lw=0.8, ls=":", label="$s_0$ / $\\log_2|\\Theta|$"),
          Line2D([0], [0], color="#7f8c8d", marker="_", ms=6, mew=1.2, lw=0, label="(c) blind design, same sets")]
    fig.legend(handles=h, loc="lower center", ncol=5, frameon=False, bbox_to_anchor=(0.5, -0.17), fontsize=6.3)
    out = os.path.join(FIG, "fig_p2c_overview.pdf")
    fig.savefig(out, bbox_inches="tight")
    fig.savefig(out.replace(".pdf", ".png"), bbox_inches="tight", dpi=160)
    plt.close(fig)
    print("wrote", out)


def main():
    os.makedirs(FIG, exist_ok=True)
    overview()
    tasks = json.load(open(os.path.join(REV, "tasks.json")))["tasks"]
    qs, sub = load_log()
    summary = {}
    # how often the submitted upgrade set is the blind set, and the pump-speed-only failures
    ubl = tuple(sorted((W.PIPE_IDS.index(p), d) for p, d in BLIND[0]))
    cnt = defaultdict(lambda: [0, 0, 0])
    for (p, t), s in sub.items():
        cond = p[3]
        blind_set = upg_of(s["design"]) == ubl
        cnt[cond][0] += 1
        cnt[cond][1] += blind_set
        cnt[cond][2] += blind_set and bool(s["grade"]["success"])
    summary["blind_upgrade_set"] = {c: {"submitted": v[0], "blind_set": v[1], "blind_set_success": v[2]}
                                    for c, v in cnt.items()}
    # for each task: does SOME pump speed make the blind upgrade set succeed in the true world?
    ok_any = 0
    for t in sorted(tasks):
        _, _, _, ok = sweep([int(tasks[t]["theta_index"])], ubl, W.DESIGN_SPEEDS)
        ok_any += bool(ok.any())
    summary["blind_set_rescuable_by_speed_tasks"] = ok_any
    # realised success of the blind design itself on the evaluation set (review R1 M1)
    summary["blind_design_success_on_set"] = int(sum(bool(W.evaluate_design(np.array([int(tasks[t]["theta_index"])]),
                                                                               ubl, BLIND[1], 0)[0][0]) for t in tasks))
    for task, pB, pA in CASES:
        task_figure(task, pB, pA, tasks, qs, sub, summary)
    json.dump(summary, open(os.path.join(FIG, "task_figs_summary.json"), "w"), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
