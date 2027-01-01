"""P2b (control, hard tiers K = 3 / K = 2): paper-specific analysis and figures.

Inputs: revealed set + referee log (revealed/p2b/), out/results_final.json (campaign analysis), the control
simulator and plant model (exp/eng/control/{plant,sim}.py), optional out/analysis/control/acq_conv.jsonl
(control_acq.py, in-sample; legacy) or, when complete, out/analysis/control/crossfit256.jsonl (CF_FILE; control_crossfit.py,
cross-fitted, review round 1): the acquisition-conversion numbers, table rows and figure then use the cross-fitted
Bayes value p_cf (design selected on one posterior, scored on two independent ones), the submitted design's value
averaged over three independent posteriors, and intervals that resample the posteriors within each game (particle
Monte Carlo error).  Outputs:
  out/analysis/control/p2b_numbers.json    derived numbers quoted in the paper (NUMBERS.md keys)
  papers/p2b_control/figs/*.pdf            figures
usage: .venv/bin/python exp/p2x/p2b_figs.py
"""
import json
import math
import os
import sys
from collections import Counter, defaultdict

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "exp", "eng", "control"))
import plant as PL  # noqa: E402
import sim as SM  # noqa: E402

REV = os.path.join(HERE, "revealed", "p2b")
OUTJ = os.path.join(HERE, "out", "analysis", "control", "p2b_numbers.json")
FIG = os.path.join(ROOT, "papers", "p2b_control", "figs")
os.makedirs(FIG, exist_ok=True)

MODELS = ["claude-haiku-4-5", "claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6", "claude-opus-5-5"]
CFG = {str(i + 1): m for i, m in enumerate(MODELS)}
SHORT = {m: m.replace("claude-", "") for m in MODELS}
COL = {m: c for m, c in zip(MODELS, ["#9e9ac8", "#6a51a3", "#2171b5", "#cb181d", "#fd8d3c"])}
TIERK = {"a": 3, "b": 2}
BLIND = dict(Kp=0.722, Ki=0.645, Kd=0.114, Tf=0.02)
plt.rcParams.update({"font.size": 7, "axes.titlesize": 7, "legend.fontsize": 6, "pdf.fonttype": 42,
                     "axes.labelsize": 7})


# ---------------------------------------------------------------- data
def load():
    T = json.load(open(os.path.join(REV, "tasks.json")))["tasks"]
    T = dict(T) if isinstance(T, list) else T
    q, sub = defaultdict(list), {}
    for line in open(os.path.join(REV, "referee_log.jsonl")):
        r = json.loads(line)
        p = r.get("player", "")
        if p.startswith("test"):
            continue
        if r["kind"] == "query":
            q[(p, r["task"])].append((r["query"], r["measurement"]))
        elif r["kind"] == "submit":
            sub[(p, r["task"])] = r
    games = []
    for (p, t), s in sorted(sub.items()):
        games.append(dict(player=p, task=t, model=CFG[p[1]], tier=p[2], K=TIERK[p[2]], cond=p[3], ts=s["ts"],
                          design=s["design"], grade=s["grade"], qo=q[(p, t)]))
    ref = defaultdict(dict)
    for line in open(os.path.join(REV, "p2x_ref_runs.jsonl")):
        r = json.loads(line)
        ref[r["K"]][r["instance"]] = bool(r["success"])
    return T, games, ref


# ---------------------------------------------------------------- exact binomial helpers
def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n * 2
    return min(1.0, p)


def holm(ps):
    idx = sorted(range(len(ps)), key=lambda i: ps[i])
    out = [0.0] * len(ps)
    run = 0.0
    for r, i in enumerate(idx):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        out[i] = run
    return out


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 1)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


# ---------------------------------------------------------------- closed-loop trajectory (same numerics as sim._sim)
@njit(cache=True)
def _traj(Phi, Gam, Cv, d, Kp, Ki, Kd, Tf, dt, nsteps):
    x = np.zeros(5); xn = np.zeros(5); buf = np.zeros(d + 1)
    y_out = np.zeros(nsteps + 1); u_out = np.zeros(nsteps + 1)
    e_prev = 0.0; I = 0.0; D = 0.0
    a = (2 * Tf - dt) / (2 * Tf + dt); b = 2 * Kd / (2 * Tf + dt)
    for k in range(nsteps + 1):
        y = 0.0
        for i in range(5):
            y += Cv[i] * x[i]
        y_out[k] = y
        e = 1.0 - y
        if k > 0:
            I += Ki * dt * 0.5 * (e + e_prev)
        D = a * D + b * (e - e_prev)
        e_prev = e
        u = Kp * e + I + D
        u_out[k] = u
        buf[k % (d + 1)] = u
        ud = buf[(k - d) % (d + 1)] if k >= d else 0.0
        for i in range(5):
            s = Gam[i] * ud
            for j in range(5):
                s += Phi[i, j] * x[j]
            xn[i] = s
        for i in range(5):
            x[i] = xn[i]
    return y_out, u_out


def trajectory(theta, design, tmax):
    Phi, Gam, Cv = PL.ss_disc(theta)
    d = int(round(theta["tau"] / PL.DT))
    n = int(round(tmax / PL.DT))
    y, u = _traj(Phi, Gam, Cv, d, design["Kp"], design["Ki"], design["Kd"], design["Tf"], PL.DT, n)
    return np.arange(n + 1) * PL.DT, y, u


def loop_fr(theta, design, w):
    mag, ph = PL.freq_resp(PL.th_arr([theta]), w)
    jw = 1j * w
    C = design["Kp"] + design["Ki"] / jw + design["Kd"] * jw / (design["Tf"] * jw + 1)
    Lm = mag[0] * np.abs(C)
    Lp = ph[0] + np.degrees(np.unwrap(np.angle(C)))
    return mag[0], ph[0], Lm, Lp


# ---------------------------------------------------------------- analysis
def analyze(T, games, ref):
    N = {}
    # 1. regrade every submission with the simulator (checks the referee / revealed plants)
    mism = 0
    for g in games:
        r = SM.grade_one(T[g["task"]]["theta"], g["design"], T[g["task"]]["Ts"])
        g["regrade"] = r
        if r["success"] != g["grade"]["success"]:
            mism += 1
    N["regrade_n"] = len(games)
    N["regrade_mismatch"] = mism

    # 2. per cell successes (tier x model x cond) and pooled over the two tiers
    cell = defaultdict(list)
    for g in games:
        cell[(g["tier"], g["model"], g["cond"])].append(g)
    N["cells"] = {}
    for (tier, m, c), gs in sorted(cell.items()):
        k = sum(x["grade"]["success"] for x in gs)
        N["cells"][f"{tier}/{SHORT[m]}/{c}"] = dict(k=k, n=len(gs), s=k / len(gs))
    pooled = {}
    for m in MODELS:
        for c in "AB":
            gs = [g for g in games if g["model"] == m and g["cond"] == c]
            k = sum(x["grade"]["success"] for x in gs)
            pooled[f"{SHORT[m]}/{c}"] = dict(k=k, n=len(gs), s=k / len(gs), ci=wilson(k, len(gs)))
    N["pooled_tiers"] = pooled
    refk = {K: sum(ref[K].values()) for K in (1, 2, 3)}
    N["ref_set"] = {f"K{K}": dict(k=refk[K], n=len(ref[K])) for K in (1, 2, 3)}
    N["ref_pooled_K3K2"] = dict(k=refk[3] + refk[2], n=40, s=(refk[3] + refk[2]) / 40,
                                ci=wilson(refk[3] + refk[2], 40))

    # 3. model vs reference, paired by task and tier (40 pairs per model x condition), Holm over 5 models
    vs = {}
    for c in "AB":
        rows = []
        for m in MODELS:
            b = cc = 0  # b: model only, cc: reference only
            for g in games:
                if g["model"] != m or g["cond"] != c:
                    continue
                rs = ref[g["K"]][g["task"]]
                if g["grade"]["success"] and not rs:
                    b += 1
                if rs and not g["grade"]["success"]:
                    cc += 1
            rows.append((m, b, cc, mcnemar(b, cc)))
        ph = holm([r[3] for r in rows])
        for (m, b, cc, p), pp in zip(rows, ph):
            vs[f"{SHORT[m]}/{c}"] = dict(model_only=b, ref_only=cc, p=p, p_holm=pp)
    # per tier as well (exact McNemar, Holm over 5 models within tier x condition)
    vs_t = {}
    for tier in "ab":
        for c in "AB":
            rows = []
            for m in MODELS:
                b = cc = 0
                for g in cell[(tier, m, c)]:
                    rs = ref[g["K"]][g["task"]]
                    b += int(g["grade"]["success"] and not rs)
                    cc += int(rs and not g["grade"]["success"])
                rows.append((m, b, cc, mcnemar(b, cc)))
            ph = holm([r[3] for r in rows])
            for (m, b, cc, p), pp in zip(rows, ph):
                vs_t[f"{tier}/{SHORT[m]}/{c}"] = dict(model_only=b, ref_only=cc, p=p, p_holm=pp)
    N["vs_ref_pooled"] = vs
    N["vs_ref_tier"] = vs_t

    # 4. A vs B pooled over both tiers (paired by tier x task), Holm over 5 models
    ab = []
    for m in MODELS:
        sA = {(g["tier"], g["task"]): g["grade"]["success"] for g in games if g["model"] == m and g["cond"] == "A"}
        sB = {(g["tier"], g["task"]): g["grade"]["success"] for g in games if g["model"] == m and g["cond"] == "B"}
        oa = sum(sA[k] and not sB[k] for k in sA); ob = sum(sB[k] and not sA[k] for k in sA)
        ab.append((m, oa, ob, mcnemar(oa, ob)))
    ph = holm([r[3] for r in ab])
    N["A_vs_B_pooled_tiers"] = {SHORT[m]: dict(only_A=oa, only_B=ob, p=p, p_holm=pp)
                                for (m, oa, ob, p), pp in zip(ab, ph)}

    # 5. failure modes
    fm = {}
    for m in MODELS:
        for c in "AB":
            gs = [g for g in games if g["model"] == m and g["cond"] == c]
            fails = [g for g in gs if not g["grade"]["success"]]
            cnt = Counter()
            only = Counter()
            for g in fails:
                bad = [k for k, v in g["grade"]["meets"].items() if not v]
                for k in bad:
                    cnt[k] += 1
                only["+".join(sorted(bad))] += 1
            ratios = [g["grade"]["settling_time"] / g["grade"]["settling_bound_Ts"] for g in fails
                      if g["grade"]["settling_time"] is not None and all(
                          g["grade"]["meets"][k] for k in ("overshoot", "gain_margin", "phase_margin"))]
            fm[f"{SHORT[m]}/{c}"] = dict(n_fail=len(fails), spec=dict(cnt), combos=dict(only),
                                         settling_only=sum(1 for g in fails if [k for k, v in g["grade"]["meets"].items() if not v] == ["settling"]),
                                         settle_ratio_median_settling_only=(float(np.median(ratios)) if ratios else None))
    N["failure_modes"] = fm
    allf = [g for g in games if not g["grade"]["success"]]
    so = [g for g in allf if [k for k, v in g["grade"]["meets"].items() if not v] == ["settling"]]
    margins_ok = [g for g in allf if g["grade"]["meets"]["gain_margin"] and g["grade"]["meets"]["phase_margin"]]
    N["fail_total"] = len(allf)
    N["fail_settling_only"] = len(so)
    N["fail_margins_met"] = len(margins_ok)
    N["fail_settle_ratio_quartiles_settling_only"] = [float(x) for x in np.percentile(
        [g["grade"]["settling_time"] / g["grade"]["settling_bound_Ts"] for g in so if g["grade"]["settling_time"]],
        [25, 50, 75])]
    for c in "AB":
        fc = [g for g in allf if g["cond"] == c]
        N[f"fail_{c}"] = len(fc)
        N[f"fail_{c}_settling_only"] = sum(1 for g in fc if [k for k, v in g["grade"]["meets"].items() if not v] == ["settling"])
        N[f"fail_{c}_any_margin"] = sum(1 for g in fc if not (g["grade"]["meets"]["gain_margin"] and g["grade"]["meets"]["phase_margin"]))
        N[f"fail_{c}_overshoot"] = sum(1 for g in fc if not g["grade"]["meets"]["overshoot"])
    # 6. experiment choice
    ex = {}
    for m in MODELS:
        for c in "AB":
            gs = [g for g in games if g["model"] == m and g["cond"] == c]
            qs = [qq for g in gs for qq, _ in g["qo"]]
            nf = sum(qq["type"] == "freq" for qq in qs)
            # frequency tests relative to the true phase-crossover frequency of the plant
            rel = []
            for g in gs:
                w180 = phase_cross(T[g["task"]]["theta"])
                for qq, _ in g["qo"]:
                    if qq["type"] == "freq" and w180:
                        rel.append(math.log10(qq["w"] / w180))
            decade = sum(1 for qq in qs if qq["type"] == "freq" and abs(math.log10(qq["w"]) - round(math.log10(qq["w"]))) < 1e-9)
            designs = {json.dumps(g["design"], sort_keys=True) for g in gs}
            first = Counter(json.dumps(g["qo"][0][0], sort_keys=True) for g in gs if g["qo"])
            pi = [g for g in gs if g["design"]["Kd"] == 0]
            ex[f"{SHORT[m]}/{c}"] = dict(pi_frac=len(pi) / len(gs), pi_success=sum(g["grade"]["success"] for g in pi),
                                        pid_success=sum(g["grade"]["success"] for g in gs if g["design"]["Kd"] > 0),
                                        decade_frac=decade / max(1, nf), distinct_designs=len(designs),
                                        top_first_query=first.most_common(1)[0] if first else None,
                                        n_queries=len(qs), freq_frac=nf / max(1, len(qs)),
                                        step_frac=1 - nf / max(1, len(qs)),
                                        within_half_decade=float(np.mean(np.abs(rel) <= 0.5)) if rel else None,
                                        median_abs_log10=float(np.median(np.abs(rel))) if rel else None,
                                        median_log10=float(np.median(rel)) if rel else None,
                                        repeated=sum(len(g["qo"]) - len({json.dumps(q, sort_keys=True) for q, _ in g["qo"]}) for g in gs))
    N["experiments"] = ex
    # 7. per task
    pt = {}
    for t in sorted(T):
        gs = [g for g in games if g["task"] == t]
        th = T[t]["theta"]
        pt[t] = dict(k=sum(g["grade"]["success"] for g in gs), n=len(gs),
                     kB=sum(g["grade"]["success"] for g in gs if g["cond"] == "B"),
                     kA=sum(g["grade"]["success"] for g in gs if g["cond"] == "A"),
                     ref3=ref[3][t], ref2=ref[2][t], res=bool(th["res"]), rhp=bool(th["rhp"]),
                     tau_over_T1=th["tau"] / th["T1"], Ts=T[t]["Ts"], tstar=T[t]["tstar"],
                     n_grid_ok=T[t].get("n_grid_designs_ok"))
    N["per_task"] = pt
    # within-session order: the /submit response reveals the true plant and T*, so later tasks could benefit
    order = defaultdict(list)
    for g in games:
        order[g["player"]].append(g)
    pos = defaultdict(lambda: [0, 0])
    for pl_, gs in order.items():
        gs = sorted(gs, key=lambda g: g["ts"])
        n = len(gs)
        for i, g in enumerate(gs):
            half = "first" if i < n / 2 else "second"
            key = f"{g['cond']}/{half}"
            pos[key][0] += g["grade"]["success"]; pos[key][1] += 1
            key = f"{g['cond']}/pos{i + 1}"
            pos[key][0] += g["grade"]["success"]; pos[key][1] += 1
    N["session_order"] = {k: dict(k=v[0], n=v[1], s=v[0] / v[1]) for k, v in sorted(pos.items())}
    # feature effects
    feat = {}
    for name, f in (("resonance", lambda t: pt[t]["res"]), ("rhp", lambda t: pt[t]["rhp"]),
                    ("plain", lambda t: not pt[t]["res"] and not pt[t]["rhp"])):
        ts_ = [t for t in pt if f(t)]
        feat[name] = dict(tasks=len(ts_), k=sum(pt[t]["k"] for t in ts_), n=sum(pt[t]["n"] for t in ts_),
                          kB=sum(pt[t]["kB"] for t in ts_), nB=sum(pt[t]["n"] for t in ts_) // 2,
                          ref3=sum(pt[t]["ref3"] for t in ts_), ref2=sum(pt[t]["ref2"] for t in ts_))
    N["features"] = feat
    # Spearman: per-task model success vs number of grid designs that pass (task 'width')
    xs = [pt[t]["n_grid_ok"] for t in pt]; ys = [pt[t]["k"] for t in pt]
    N["spearman_gridok_vs_k"] = spearman(xs, ys)
    return N


def spearman(x, y):
    def rank(v):
        o = np.argsort(v, kind="mergesort"); r = np.empty(len(v)); r[o] = np.arange(len(v))
        v = np.asarray(v)
        for val in np.unique(v):
            r[v == val] = r[v == val].mean()
        return r
    rx, ry = rank(x), rank(y)
    return float(np.corrcoef(rx, ry)[0, 1])


def phase_cross(theta):
    w = np.logspace(-3, 3, 6000)
    _, ph = PL.freq_resp(PL.th_arr([theta]), w)
    i = np.flatnonzero(ph[0] <= -180)
    return float(w[i[0]]) if len(i) else None


# ---------------------------------------------------------------- figures
def ref_seed_means():
    """per-budget mean success of the information-greedy reference over all its seeds on set p2b (recorded run +
    control_ref_seeds.py), or None"""
    fp = os.path.join(HERE, "out", "analysis", "control", "ref_seeds.jsonl")
    if not os.path.exists(fp):
        return None
    rs = [json.loads(l) for l in open(fp)]
    _, _, ref = load()
    out = {}
    for K in (2, 3):
        v = defaultdict(list)
        for t, y in ref[K].items():
            v[t].append(float(y))
        for r in rs:
            if r["K"] == K:
                v[r["task"]].append(float(r["success"]))
        out[K] = float(np.mean([np.mean(x) for x in v.values()]))
    return out


def fig_success(N, R):
    fig, axs = plt.subplots(1, 2, figsize=(6.6, 2.35), sharey=True)
    rsm = ref_seed_means()
    for ax, tier in zip(axs, "ab"):
        K = TIERK[tier]
        rr = R["references"][f"control/{tier}"]
        if rsm:
            ax.axhline(rsm[K], color="k", lw=1.2)
        for i, m in enumerate(MODELS):
            for j, c in enumerate("AB"):
                e = N["cells"][f"{tier}/{SHORT[m]}/{c}"]
                lo, hi = wilson(e["k"], e["n"])
                x = i + (j - 0.5) * 0.3
                ax.errorbar(x, e["s"], yerr=[[e["s"] - lo], [hi - e["s"]]], fmt="o" if c == "A" else "s", ms=4,
                            color=COL[m], mfc="white" if c == "A" else COL[m], lw=0.8, capsize=1.5)
        ax.axhline(rr["ref_set"], color="0.3", lw=0.8, ls="-.")
        ax.axhline(rr["ref_prior"], color="0.3", lw=0.8, ls="--")
        ax.axhline(rr["s0"], color="0.6", lw=0.8, ls=":")
        ax.set_xticks(range(5)); ax.set_xticklabels([SHORT[m] for m in MODELS], fontsize=6)
        ax.set_title(f"{'primary' if tier == 'a' else 'secondary'} tier, K = {K}")
        ax.set_ylim(-0.03, 1.03)
    axs[0].set_ylabel("success s (20 tasks, Wilson 95%)")
    h = [Line2D([], [], marker="o", ls="", color="k", mfc="white", ms=3.5, label="A: reasoning only"),
         Line2D([], [], marker="s", ls="", color="k", ms=3.5, label="B: code scratchpad"),
         Line2D([], [], color="k", lw=1.2, label="info-greedy ref., this set, mean over seeds"),
         Line2D([], [], color="0.3", lw=0.8, ls="-.", label="ref., recorded run"),
         Line2D([], [], color="0.3", lw=0.8, ls="--", label="ref., calibration plants"),
         Line2D([], [], color="0.6", lw=0.8, ls=":", label="blind s0")]
    axs[1].legend(handles=h, loc="upper left", fontsize=5.5, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig_p2b_success.pdf")); plt.close(fig)


def fig_failmodes(N, games):
    """stacked bars: failing specs per model x condition (both tiers pooled), plus settling ratio distribution"""
    fig, axs = plt.subplots(1, 2, figsize=(6.6, 2.4), gridspec_kw=dict(width_ratios=[1.35, 1]))
    ax = axs[0]
    cats = [("settling", "settling only", "#fdae6b"), ("overshoot", "overshoot (+settling)", "#e6550d"),
            ("margin", "a margin violated", "#756bb1")]
    xs, labels = [], []
    for i, m in enumerate(MODELS):
        for j, c in enumerate("AB"):
            gs = [g for g in games if g["model"] == m and g["cond"] == c and not g["grade"]["success"]]
            so = sum(1 for g in gs if [k for k, v in g["grade"]["meets"].items() if not v] == ["settling"])
            mg = sum(1 for g in gs if not (g["grade"]["meets"]["gain_margin"] and g["grade"]["meets"]["phase_margin"]))
            ov = len(gs) - so - mg
            x = i * 2.6 + j
            bottom = 0
            for val, (_, lab, col) in zip((so, ov, mg), cats):
                ax.bar(x, val, bottom=bottom, color=col, width=0.85, edgecolor="none",
                       label=lab if (i == 0 and j == 0) else None)
                bottom += val
            ax.text(x, bottom + 0.4, c, ha="center", fontsize=5.5)
        xs.append(i * 2.6 + 0.5); labels.append(SHORT[m])
    ax.set_xticks(xs); ax.set_xticklabels(labels, fontsize=6)
    ax.set_ylabel("failed tasks (of 40; K = 3 and K = 2)")
    ax.legend(fontsize=5.5, frameon=False, loc="upper right")
    ax.set_title("which specification failed")
    ax = axs[1]
    for c, mk in (("A", "o"), ("B", "s")):
        for m in MODELS:
            gs = [g for g in games if g["model"] == m and g["cond"] == c]
            x = [max(g["grade"]["phase_margin_deg"] if g["grade"]["phase_margin_deg"] is not None else -10, -10) for g in gs]
            y = [min((g["grade"]["settling_time"] or 1e9) / g["grade"]["settling_bound_Ts"], 30) for g in gs]
            ax.scatter(x, y, s=5, marker=mk, facecolor="none" if c == "A" else COL[m], edgecolor=COL[m], lw=0.5,
                       alpha=0.8)
    ax.axhline(1, color="k", lw=0.6); ax.axvline(45, color="k", lw=0.6)
    ax.set_yscale("log"); ax.set_ylim(0.1, 35); ax.set_xlim(-12, 100)
    ax.set_xlabel("phase margin (deg)"); ax.set_ylabel("settling time / Ts")
    ax.set_title("all 400 submitted designs")
    ax.text(47, 0.12, "success region: PM ≥ 45°, t_s ≤ Ts\n(also needs GM ≥ 6 dB, OS ≤ 10%)", fontsize=5)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig_p2b_failmodes.pdf")); plt.close(fig)


def fig_experiments(N, games, T):
    """where the agents place their frequency tests relative to the plant's phase-crossover frequency"""
    fig, axs = plt.subplots(1, 2, figsize=(6.6, 2.2), gridspec_kw=dict(width_ratios=[1, 1.3]))
    ax = axs[0]
    for i, m in enumerate(MODELS):
        for j, c in enumerate("AB"):
            e = N["experiments"][f"{SHORT[m]}/{c}"]
            ax.bar(i * 2.6 + j, e["freq_frac"], color=COL[m], alpha=1 if c == "B" else 0.45, width=0.85)
            ax.text(i * 2.6 + j, e["freq_frac"] + 0.02, c, ha="center", fontsize=5.5)
    ax.set_xticks([i * 2.6 + 0.5 for i in range(5)]); ax.set_xticklabels([SHORT[m] for m in MODELS], fontsize=6)
    ax.set_ylim(0, 1.12); ax.set_ylabel("share of frequency tests")
    ax.set_title("experiment type")
    ax = axs[1]
    data, pos, cols, fills = [], [], [], []
    for i, m in enumerate(MODELS):
        for j, c in enumerate("AB"):
            rel = []
            for g in games:
                if g["model"] != m or g["cond"] != c:
                    continue
                w180 = phase_cross(T[g["task"]]["theta"])
                rel += [math.log10(qq["w"] / w180) for qq, _ in g["qo"] if qq["type"] == "freq"]
            data.append(rel); pos.append(i * 2.6 + j); cols.append(COL[m]); fills.append(c == "B")
    bp = ax.boxplot(data, positions=pos, widths=0.7, patch_artist=True, showfliers=True,
                    flierprops=dict(marker=".", ms=2, alpha=0.5), medianprops=dict(color="k", lw=0.8))
    for patch, col, fl in zip(bp["boxes"], cols, fills):
        patch.set_facecolor(col if fl else "white"); patch.set_edgecolor(col)
    ax.axhline(0, color="k", lw=0.5); ax.axhspan(-0.5, 0.5, color="0.92", lw=0, zorder=0)
    ax.set_xticks([i * 2.6 + 0.5 for i in range(5)]); ax.set_xticklabels([SHORT[m] for m in MODELS], fontsize=6)
    rfp = os.path.join(HERE, "out", "analysis", "control", "ref_acq.jsonl")
    if os.path.exists(rfp):
        rel = []
        for line in open(rfp):
            r = json.loads(line)
            w180 = phase_cross(T[r["task"]]["theta"])
            rel += [math.log10(q["w"] / w180) for q in r["queries"] if q["type"] == "freq"]
        ax.axhline(float(np.median(rel)), color="0.3", ls="--", lw=0.8)
        ax.text(12.6, float(np.median(rel)) + 0.08, "reference median", fontsize=5, ha="right")
    ax.set_ylabel("log10(ω_test / ω_180)")
    ax.set_title("frequency-test placement vs plant phase crossover (open A, filled B)")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig_p2b_experiments.pdf")); plt.close(fig)


def pick_designs(games, t):
    """successful design of the strongest cell, the median settling-only failure, and, among the other failures, the
    one with the most comfortable margins (largest min(GM/6 dB, PM/45 deg))"""
    order = {m: i for i, m in enumerate(["claude-opus-5-6", "claude-sonnet-5-6", "claude-opus-5-5",
                                         "claude-haiku-5-5", "claude-haiku-4-5"])}
    gs = [g for g in games if g["task"] == t]
    succ = sorted([g for g in gs if g["grade"]["success"]], key=lambda g: (g["cond"] != "B", order[g["model"]], g["tier"]))
    fails = [g for g in gs if not g["grade"]["success"]]
    so = [g for g in fails if [k for k, v in g["grade"]["meets"].items() if not v] == ["settling"]]
    so = sorted(so, key=lambda g: g["grade"]["settling_time"] or 1e9)
    other = [g for g in fails if g not in so]
    def closeness(g):
        gm_ = g["grade"]["gain_margin_dB"]; pm_ = g["grade"]["phase_margin_deg"]
        gm_ = -99 if gm_ is None else gm_; pm_ = -99 if pm_ is None else pm_
        return min(gm_ / 6.0, pm_ / 45.0)
    other = sorted(other, key=lambda g: -closeness(g))
    out = []
    if succ:
        out.append(("success", succ[0]))
    if so:
        out.append(("fail: too slow", so[len(so) // 2]))
    if other:
        lab = ",".join(k.replace("_margin", "M").replace("overshoot", "OS").replace("settling", "ts")
                       for k, v in other[0]["grade"]["meets"].items() if not v)
        out.append((f"fail: {lab}", other[0]))
    return out


def lab(g):
    return f"{SHORT[g['model']]} {g['cond']} K={g['K']}"


def fig_task(T, games, acq, t, fname):
    th = T[t]["theta"]; Ts = T[t]["Ts"]
    sel = pick_designs(games, t)
    curves = [("oracle grid design (T*)", T[t]["oracle_design"], "k", "-"),
              ("blind s0 design", BLIND, "0.55", ":")]
    if acq and (sel[0][1]["player"], t) in acq:
        pass
    cols = {"success": "#1a9850"}
    fcols = ["#d73027", "#fc8d59"]
    fi = 0
    for name, g in sel:
        if name == "success":
            curves.append((f"{name}: {lab(g)}", g["design"], cols["success"], "-"))
        else:
            curves.append((f"{name}: {lab(g)}", g["design"], fcols[fi % 2], "--")); fi += 1
    w = np.logspace(-2.5, 2.5, 1500)
    fig = plt.figure(figsize=(6.8, 4.6))
    gsp = fig.add_gridspec(2, 3, height_ratios=[1, 1], bottom=0.22, top=0.9, left=0.08, right=0.98, wspace=0.42, hspace=0.12)
    axG = fig.add_subplot(gsp[0, 0]); axGp = fig.add_subplot(gsp[1, 0], sharex=axG)
    axL = fig.add_subplot(gsp[0, 1]); axLp = fig.add_subplot(gsp[1, 1], sharex=axL)
    axy = fig.add_subplot(gsp[:, 2])
    # plant Bode + what the two featured players measured
    gm, gp, _, _ = loop_fr(th, BLIND, w)
    axG.semilogx(w, 20 * np.log10(gm), color="k", lw=1)
    axGp.semilogx(w, gp, color="k", lw=1)
    for name, g in sel[:2]:
        colr = cols["success"] if name == "success" else fcols[0]
        for qq, oo in g["qo"]:
            if qq["type"] == "freq" and isinstance(oo.get("gain_db"), (int, float)):
                axG.plot(qq["w"], oo["gain_db"], "o", ms=4, mfc="none", color=colr)
                # phase is reported modulo 360: show the congruent value nearest to the true unwrapped phase
                ptrue = float(np.interp(math.log10(qq["w"]), np.log10(w), gp))
                pp = oo["phase_deg"] + 360 * round((ptrue - oo["phase_deg"]) / 360)
                axGp.plot(qq["w"], pp, "o", ms=4, mfc="none", color=colr)
    axG.set_ylabel("|G| (dB)"); axGp.set_ylabel("∠G (deg)"); axGp.set_xlabel("ω (rad/s)")
    axG.set_title("plant G; featured players' frequency tests (o)", fontsize=6)
    ylo = max(-80, 20 * np.log10(gm).min()); axG.set_ylim(ylo, 20 * np.log10(gm).max() + 10)
    axGp.set_ylim(max(-720, gp.min()), 10)
    tmax = min(max(3 * Ts, 10), 300)
    for name, d, c, ls in curves:
        _, _, Lm, Lp = loop_fr(th, d, w)
        axL.semilogx(w, 20 * np.log10(Lm), color=c, ls=ls, lw=1)
        axLp.semilogx(w, Lp, color=c, ls=ls, lw=1)
        tt, y, u = trajectory(th, d, tmax)
        bad = np.flatnonzero(np.abs(y - 1) > 1.5)
        if len(bad):                          # diverging / violently oscillating: end the trace (marker x)
            y = y.copy(); y[bad[0] + 1:] = np.nan
            axy.plot(tt[bad[0]], 1.58 if y[bad[0]] > 1 else -0.08, "x", color=c, ms=5)
        axy.plot(tt, y, color=c, ls=ls, lw=1, label=name)
    axL.axhline(0, color="0.5", lw=0.5); axLp.axhline(-180, color="0.5", lw=0.5)
    axL.set_ylim(-60, 60); axLp.set_ylim(-540, 0)
    axL.set_ylabel("|L| = |CG| (dB)"); axLp.set_ylabel("∠L (deg)"); axLp.set_xlabel("ω (rad/s)")
    axL.set_title("loop transfer function L = C·G")
    axy.axhspan(0.98, 1.02, color="0.85", lw=0); axy.axhline(1.1, color="0.5", lw=0.5, ls="--")
    axy.axvline(Ts, color="0.3", lw=0.7, ls="-.")
    axy.text(Ts, 0.05, " Ts", fontsize=6)
    axy.set_ylim(-0.1, 1.6); axy.set_xlim(0, tmax)
    axy.text(tmax * 0.98, 1.12, "OS bound", fontsize=5, ha="right")
    axy.set_xlabel("t (s)"); axy.set_ylabel("closed-loop step response y(t)")
    parts = [f"k={th['k']:.2f}", f"T1={th['T1']:.2f}", f"T2={th['T2']:.2f}", f"τ={th['tau']:.2f}"]
    if th["res"]:
        parts.append(f"ωr={th['wr']:.2f}, ζr={th['zr']:.2f}")
    if th["rhp"]:
        parts.append(f"RHP zero z={th['z']:.2f}")
    fig.suptitle(f"task {t} (true plant revealed after the campaign): " + ", ".join(parts)
                 + f";  Ts = {Ts:.1f} s", fontsize=7)
    axy.set_title("closed loop on the true plant")
    h, l = axy.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=5.8, frameon=False, bbox_to_anchor=(0.5, 0.0))
    for a in (axG, axL):
        plt.setp(a.get_xticklabels(), visible=False)
    fig.savefig(os.path.join(FIG, fname)); plt.close(fig)
    wq = np.logspace(-3, 3, 20000)

    def wc(d):
        _, _, Lm, _ = loop_fr(th, d, wq)
        i = np.flatnonzero(np.diff(np.sign(np.log(Lm))))
        return float(wq[i[0]]) if len(i) else None
    out = [dict(label=name, player=g["player"], model=g["model"], cond=g["cond"], K=g["K"], design=g["design"],
                grade=g["grade"], queries=[qq for qq, _ in g["qo"]], crossover=wc(g["design"])) for name, g in sel]
    out.append(dict(label="oracle", design=T[t]["oracle_design"], crossover=wc(T[t]["oracle_design"])))
    return out


def gcc_scan():
    """keyword scan of B-session tool-call arguments for a gcc call (indicative only)"""
    import glob
    import re
    res = defaultdict(lambda: [0, 0])
    for f in sorted(glob.glob(os.path.join(HERE, "transcripts", "c*B*.jsonl"))):
        code = ""
        for line in open(f):
            r = json.loads(line)
            if r["role"] == "assistant":
                for tc in r.get("tool_calls") or []:
                    code += tc.get("arguments", "") + "\n"
        m = SHORT[CFG[os.path.basename(f)[1]]]
        res[m][1] += 1
        res[m][0] += bool(re.search(r"\bgcc\b", code.lower()))
    return {k: dict(sessions_with_gcc=v[0], sessions=v[1]) for k, v in res.items()}


def fig_acq(acq, games, N):
    if not acq:
        return
    fig, axs = plt.subplots(1, 2, figsize=(6.6, 2.5))
    ax = axs[0]
    rows = {}
    for g in games:
        a = acq.get((g["player"], g["task"]))
        if a is None:
            continue
        rows.setdefault((g["model"], g["cond"], g["tier"]), []).append(a)
    for (m, c, tier), rs in rows.items():
        x = np.mean([r["acq_post"] for r in rs]); y = np.mean([r["conv_post"] for r in rs])
        ax.plot(x, y, "o" if tier == "a" else "^", ms=4, color=COL[m], mfc="white" if c == "A" else COL[m])
    ax.plot([0, 1], [0, 1], color="0.5", lw=0.6)
    ra = N.get("ref_acq")
    if ra:
        for K, mk in ((3, "o"), (2, "^")):
            e = ra[f"K{K}"]
            ax.plot(e["acq_post"], e["conv_post"], mk, ms=6, color="k", mfc="0.75")
        ax.text(0.03, 0.93, "grey: reference (own experiments; its actual design)", fontsize=5.5)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.set_xlabel("acquisition: posterior success of the Bayes design\non the player's own observations")
    ax.set_ylabel("conversion: posterior success of\nthe player's submitted design")
    ax.set_title("cells (circle K = 3, triangle K = 2; open A, filled B)")
    ax = axs[1]
    for i, m in enumerate(MODELS):
        for j, c in enumerate("AB"):
            rs = [acq[(g["player"], g["task"])] for g in games if g["model"] == m and g["cond"] == c
                  and (g["player"], g["task"]) in acq]
            if not rs:
                continue
            x = i * 2.6 + j
            a_ = np.mean([r["acq_post"] for r in rs]); cv = np.mean([r["conv_post"] for r in rs])
            tr = np.mean([g["grade"]["success"] for g in games if g["model"] == m and g["cond"] == c])
            ax.bar(x, a_, color=COL[m], alpha=0.35, width=0.85)
            ax.bar(x, cv, color=COL[m], alpha=1 if c == "B" else 0.7, width=0.5)
            ax.plot(x, tr, "k_", ms=7)
            ax.text(x, a_ + 0.02, c, ha="center", fontsize=5.5)
    ax.set_xticks([i * 2.6 + 0.5 for i in range(5)]); ax.set_xticklabels([SHORT[m] for m in MODELS], fontsize=6)
    ax.axhline(N["ref_pooled_K3K2"]["s"], color="0.3", lw=0.8)
    ax.text(-0.6, N["ref_pooled_K3K2"]["s"] - 0.045, "reference, realized", fontsize=5, ha="left")
    ra = N.get("ref_acq")
    if ra:
        pr = (ra["K3"]["acq_post"] + ra["K2"]["acq_post"]) / 2
        lab_ = "reference, Bayes value of its own data"
        if "K3_crossfit_allruns" in ra:
            pr = (ra["K3_crossfit_allruns"]["acq_post"] + ra["K2_crossfit_allruns"]["acq_post"]) / 2
            lab_ = f"reference, Bayes value ({ra['K3_crossfit_allruns']['n_runs']} runs)"
        ax.axhline(pr, color="0.3", lw=0.8, ls="--")
        ax.text(-0.6, pr + 0.015, lab_, fontsize=5, ha="left")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("success (both tiers pooled)")
    ax.set_title("wide: acquisition; narrow: conversion; –: realized")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig_p2b_acq_conv.pdf")); plt.close(fig)


def acq_numbers(acq, games, ref):
    if not acq:
        return None
    out = {}
    for m in MODELS:
        for c in "AB":
            rs = [(g, acq[(g["player"], g["task"])]) for g in games if g["model"] == m and g["cond"] == c
                  and (g["player"], g["task"]) in acq]
            if not rs:
                continue
            out[f"{SHORT[m]}/{c}"] = dict(n=len(rs), acq_post=float(np.mean([a["acq_post"] for _, a in rs])),
                                         acq_true=float(np.mean([a["acq_true"] for _, a in rs])),
                                         conv_post=float(np.mean([a["conv_post"] for _, a in rs])),
                                         s=float(np.mean([g["grade"]["success"] for g, _ in rs])),
                                         consistent=float(np.mean([a["consistent"] for _, a in rs])))
    # Bayes converter on the player's own data vs the reference (own experiments + same converter), paired by task
    for c in "AB":
        rows = []
        for m in MODELS:
            rs = [(g, acq[(g["player"], g["task"])]) for g in games if g["model"] == m and g["cond"] == c
                  and (g["player"], g["task"]) in acq]
            b = sum(1 for g, a in rs if a["acq_true"] and not ref[g["K"]][g["task"]])
            cc = sum(1 for g, a in rs if ref[g["K"]][g["task"]] and not a["acq_true"])
            # player's own design vs the Bayes design on the player's own data
            pb = sum(1 for g, a in rs if g["grade"]["success"] and not a["acq_true"])
            bp = sum(1 for g, a in rs if a["acq_true"] and not g["grade"]["success"])
            rows.append((m, b, cc, mcnemar(b, cc), pb, bp, mcnemar(pb, bp)))
        h1 = holm([r[3] for r in rows]); h2 = holm([r[6] for r in rows])
        for (m, b, cc, p1, pb, bp, p2), q1, q2 in zip(rows, h1, h2):
            if f"{SHORT[m]}/{c}" in out:
                out[f"{SHORT[m]}/{c}"].update(bayes_own_vs_ref=dict(bayes_only=b, ref_only=cc, p=p1, p_holm=q1),
                                              player_vs_bayes_own=dict(player_only=pb, bayes_only=bp, p=p2, p_holm=q2))
    for tier in "ab":
        for c in "AB":
            rs = [(g, acq[(g["player"], g["task"])]) for g in games if g["cond"] == c and g["tier"] == tier
                  and (g["player"], g["task"]) in acq]
            if rs:
                out[f"tier{tier}/{c}"] = dict(n=len(rs), acq_post=float(np.mean([a["acq_post"] for _, a in rs])),
                                              acq_true=float(np.mean([a["acq_true"] for _, a in rs])),
                                              conv_post=float(np.mean([a["conv_post"] for _, a in rs])),
                                              s=float(np.mean([g["grade"]["success"] for g, _ in rs])))
    for c in "AB":
        rs = [(g, acq[(g["player"], g["task"])]) for g in games if g["cond"] == c and (g["player"], g["task"]) in acq]
        out[f"all/{c}"] = dict(n=len(rs), acq_post=float(np.mean([a["acq_post"] for _, a in rs])),
                               acq_true=float(np.mean([a["acq_true"] for _, a in rs])),
                               conv_post=float(np.mean([a["conv_post"] for _, a in rs])),
                               s=float(np.mean([g["grade"]["success"] for g, _ in rs])))
        # games where the player's own observations would have let the Bayes converter succeed on the true plant
        # but the player failed, and the reverse
        out[f"all/{c}"]["bayes_only"] = sum(1 for g, a in rs if a["acq_true"] and not g["grade"]["success"])
        out[f"all/{c}"]["player_only"] = sum(1 for g, a in rs if g["grade"]["success"] and not a["acq_true"])
        out[f"all/{c}"]["p_mcnemar"] = mcnemar(out[f"all/{c}"]["bayes_only"], out[f"all/{c}"]["player_only"])
    return out


def fmt(x, d=2):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "$-\\infty$" if (isinstance(x, float) and x == -np.inf) else "--"
    return f"{x:.{d}f}"


def tables(N, R, T, acq):
    s0 = R["references"]["control/a"]["s0"]
    rows = []
    for tier in "ab":
        K = TIERK[tier]
        rr = R["references"][f"control/{tier}"]
        gref = math.log2(rr["ref_set"] / s0)
        N.setdefault("gamma_ref", {})[tier] = gref
        N.setdefault("gamma_ref_prior", {})[tier] = math.log2(rr["ref_prior"] / s0)
        rows.append("\\midrule\n\\multicolumn{9}{l}{\\emph{" + ("primary" if tier == "a" else "secondary")
                    + f" tier, $K={K}$: information-greedy reference {round(rr['ref_set']*20)}/20 $= {rr['ref_set']:.2f}$, "
                    + f"$\\Gamma_{{\\mathrm{{ref}}}}={gref:.2f}$ bits" + "}}\\\\")
        for c in "AB":
            for m in MODELS:
                key = f"{tier}/{SHORT[m]}/{c}"
                cc = N["campaign_cells"][key]
                e = N["cells"][key]
                v = N["vs_ref_tier"][key]
                G = cc["Gamma"]
                Gs = "$-\\infty$" if (G is None or G == -np.inf or (isinstance(G, float) and not np.isfinite(G))) else f"{G:.2f}"
                eps = (G / gref) if (isinstance(G, float) and np.isfinite(G)) else None
                N["cells"][key]["eps_ref"] = eps
                N["cells"][key]["Gamma"] = G if (isinstance(G, float) and np.isfinite(G)) else None
                a = [acq[(g["player"], g["task"])] for g in GAMES if g["tier"] == tier and g["model"] == m
                     and g["cond"] == c and (g["player"], g["task"]) in acq]
                ac = f"{np.mean([x['acq_post'] for x in a]):.2f}" if len(a) == 20 else "--"
                cv = f"{np.mean([x['conv_post'] for x in a]):.2f}" if len(a) == 20 else "--"
                if len(a) == 20:
                    N["cells"][key]["acq_post"] = float(np.mean([x['acq_post'] for x in a]))
                    N["cells"][key]["conv_post"] = float(np.mean([x['conv_post'] for x in a]))
                    N["cells"][key]["acq_true"] = float(np.mean([x['acq_true'] for x in a]))
                lo, hi = cc["ci95"]
                rows.append(f"{c} & {SHORT[m]} & {e['k']}/20 & {e['s']:.2f} [{lo:.2f}, {hi:.2f}] & {Gs} & "
                            f"{fmt(eps)} & {v['model_only']}/{v['ref_only']} & "
                            f"{cc['cost_per_task']:.3f} & {cc['wall_per_task_s']:.0f}\\\\")
    open(os.path.join(FIG, "..", "tab_cells_rows.tex"), "w").write("\n".join(rows) + "\n")
    # pooled over the two tiers: model x condition, vs reference (paired by plant and budget)
    rows = []
    rk = N["ref_pooled_K3K2"]
    for c in "AB":
        for m in MODELS:
            e = N["pooled_tiers"][f"{SHORT[m]}/{c}"]; v = N["vs_ref_pooled"][f"{SHORT[m]}/{c}"]
            ab = N["A_vs_B_pooled_tiers"][SHORT[m]]
            cost = sum(N["campaign_cells"][f"{t}/{SHORT[m]}/{c}"]["cost_usd"] for t in "ab")
            pv = v["p_holm"]
            ps = f"{pv:.2g}" if pv >= 1e-3 else f"{pv:.1e}"
            abs_ = (f"{ab['only_A']}/{ab['only_B']}, {ab['p_holm']:.2g}" if c == "B" else "")
            rows.append(f"{c} & {SHORT[m]} & {e['k']}/40 & {e['s']:.3f} [{e['ci'][0]:.2f}, {e['ci'][1]:.2f}] & "
                        f"{e['s'] - rk['s']:+.3f} & {v['model_only']}/{v['ref_only']} & {ps} & {abs_} & {cost:.2f}\\\\")
    open(os.path.join(FIG, "..", "tab_pooled_rows.tex"), "w").write("\n".join(rows) + "\n")

    # per task
    rows = []
    for t in sorted(T):
        th = T[t]["theta"]; pt = N["per_task"][t]
        feat = ("res " if th["res"] else "") + ("RHP" if th["rhp"] else "")
        rows.append(f"{t} & {th['k']:.2f} & {th['T1']:.2f} & {th['T2']:.2f} & {th['tau']:.2f} & {feat or '--'} & "
                    f"{T[t]['tstar']:.2f} & {T[t]['Ts']:.1f} & {pt['n_grid_ok']} & {int(pt['ref2'])}/{int(pt['ref3'])} & "
                    f"{pt['kA']}/10 & {pt['kB']}/10\\\\")
    open(os.path.join(FIG, "..", "tab_tasks_rows.tex"), "w").write("\n".join(rows) + "\n")


def ref_acq_numbers(games, N):
    fp = os.path.join(HERE, "out", "analysis", "control", "ref_acq.jsonl")
    if not os.path.exists(fp):
        return None
    rs = [json.loads(l) for l in open(fp)]
    out = {}
    star = {}
    for K in (2, 3):
        v = [r for r in rs if r["K"] == K]
        out[f"K{K}"] = dict(n=len(v), ref_success=sum(r["ref_success"] for r in v),
                            acq_post=float(np.mean([r["acq_post"] for r in v])),
                            acq_true=sum(r["acq_true"] for r in v),
                            conv_post=float(np.mean([r["conv_post"] for r in v])),
                            ref_post_success_own=float(np.mean([r["ref_post_success"] for r in v])))
        for r in v:
            star[(K, r["task"])] = bool(r["acq_true"])
    rel = []
    nf = 0
    for r in rs:
        th = json.load(open(os.path.join(REV, "tasks.json")))["tasks"]
        th = dict(th) if isinstance(th, list) else th
        w180 = phase_cross(th[r["task"]]["theta"])
        for q in r["queries"]:
            if q["type"] == "freq":
                nf += 1
                rel.append(math.log10(q["w"] / w180))
    rel = np.array(rel)
    first = Counter(json.dumps(r["queries"][0], sort_keys=True) for r in rs)
    out["placement"] = dict(freq_frac=nf / sum(len(r["queries"]) for r in rs),
                            within_half_decade=float(np.mean(np.abs(rel) <= 0.5)), median_log10=float(np.median(rel)),
                            iqr_log10=[float(x) for x in np.percentile(rel, [25, 75])], top_first=first.most_common(1)[0])
    out["pooled_refstar"] = dict(k=sum(star.values()), n=len(star), ci=wilson(sum(star.values()), len(star)))
    # models vs the re-converted reference (same experiments as the reference, fresh posterior + grid Bayes design)
    for c in "AB":
        rows = []
        for m in MODELS:
            gs = [g for g in games if g["model"] == m and g["cond"] == c]
            b = sum(1 for g in gs if g["grade"]["success"] and not star[(g["K"], g["task"])])
            cc = sum(1 for g in gs if star[(g["K"], g["task"])] and not g["grade"]["success"])
            rows.append((m, b, cc, mcnemar(b, cc)))
        ph = holm([r[3] for r in rows])
        for (m, b, cc, pp), q in zip(rows, ph):
            out[f"vs_refstar/{SHORT[m]}/{c}"] = dict(model_only=b, refstar_only=cc, p=pp, p_holm=q)
    return out


CF_FILE = os.environ.get("P2B_CF_FILE", "crossfit256.jsonl")      # review round 2: 256 particles per posterior (round 1: crossfit.jsonl, 64)


def split_table(acq, games, N, refcf=None, write=True):
    """acquisition / conversion split in bits on the posterior scale (companion P2, Eq. split-est), per model x
    condition pooled over both tiers.  With the cross-fitted inputs (acq entries carry M and sub, refcf maps
    (K, task) -> the reference's cross-fit record): p_ref = cross-fitted Bayes value of the reference's own
    observations; p_Bayes = cross-fitted Bayes value of the player's observations; p_sub = value of the submitted
    design.  Intervals: 2000 bootstrap replicates resampling tasks (paired with the reference) and, within each game,
    the posteriors (ordered selection/scoring pairs for p_cf, posteriors for p_sub), so they include the particle
    Monte Carlo error.  Legacy in-sample inputs (no refcf): task bootstrap only.
    refcf values may be one record or a list of records (review round 2: all 6 runs of the information-greedy
    reference on that plant and budget); p_ref is then the mean over the runs, and each bootstrap replicate averages
    one posterior-resampled draw per run."""
    fp = os.path.join(HERE, "out", "analysis", "control", "ref_acq.jsonl")
    if not acq or (refcf is None and not os.path.exists(fp)):
        return None
    if refcf is None:
        rr = {(r["K"], r["task"]): dict(p_cf=r["acq_post"]) for r in (json.loads(l) for l in open(fp))}
    else:
        rr = {k: (v if isinstance(v, list) else [v]) for k, v in refcf.items()}
    rr = {k: (v if isinstance(v, list) else [v]) for k, v in rr.items()}
    rng = np.random.default_rng(12345)
    out, rows = {}, []

    def cf_draw(rec):
        M = rec.get("M")
        if M is None:
            return rec.get("p_cf", rec.get("acq_post"))
        R = len(M)
        pairs = [M[a][b] for a in range(R) for b in range(R) if a != b]
        return float(np.mean(np.array(pairs)[rng.integers(0, len(pairs), len(pairs))]))

    def sub_draw(rec):
        v = rec.get("sub")
        if v is None:
            return rec.get("conv_post")
        return float(np.mean(np.array(v)[rng.integers(0, len(v), len(v))]))

    for c in "AB":
        for m in MODELS:
            gs = [g for g in games if g["model"] == m and g["cond"] == c and (g["player"], g["task"]) in acq]
            A = [acq[(g["player"], g["task"])] for g in gs]
            Rr = [rr[(g["K"], g["task"])] for g in gs]
            pb = np.array([a["acq_post"] for a in A])
            ps = np.array([a["conv_post"] for a in A])
            sr = np.array([float(g["grade"]["success"]) for g in gs])
            pr = np.array([np.mean([x["p_cf"] for x in r]) for r in Rr])
            lg = lambda a, b: (math.log2(a / b) if a > 0 and b > 0 else (math.inf if b == 0 and a > 0 else None))
            est = dict(p_ref=pr.mean(), p_bayes=pb.mean(), p_sub=ps.mean(), s=sr.mean(),
                       acq_bits=lg(pr.mean(), pb.mean()), conv_bits=lg(pb.mean(), ps.mean()),
                       luck_bits=lg(ps.mean(), sr.mean()))
            bs = {"acq_bits": [], "conv_bits": [], "p_bayes": [], "p_sub": []}
            n_inf = 0
            for _ in range(2000):
                i = rng.integers(0, len(gs), len(gs))
                pb_ = np.mean([cf_draw(A[k]) for k in i]); ps_ = np.mean([sub_draw(A[k]) for k in i])
                pr_ = np.mean([np.mean([cf_draw(x) for x in Rr[k]]) for k in i])
                a_ = lg(pr_, pb_); c_ = lg(pb_, ps_)
                bs["p_bayes"].append(pb_); bs["p_sub"].append(ps_)
                if a_ is not None and np.isfinite(a_):
                    bs["acq_bits"].append(a_)
                if c_ is not None and np.isfinite(c_):
                    bs["conv_bits"].append(c_)
                else:
                    n_inf += 1
            for k in bs:
                est[k + "_ci"] = [float(np.percentile(bs[k], 2.5)), float(np.percentile(bs[k], 97.5))] if len(bs[k]) > 1900 else None
            est["conv_bits_n_infinite_replicates"] = n_inf
            out[f"{SHORT[m]}/{c}"] = est
            f2 = lambda x: "$\\infty$" if x == math.inf else ("--" if x is None else f"{x:+.2f}")
            ci = lambda v: "" if v is None else f" [{v[0]:+.2f}, {v[1]:+.2f}]"
            cvs = (f"{f2(est['conv_bits'])}{ci(est.get('conv_bits_ci'))}" if est.get("conv_bits_ci") is not None
                   else f"{f2(est['conv_bits'])} (undef.)")
            pv = N["acq"][f"{SHORT[m]}/{c}"]["player_vs_bayes_own"]
            est["n"] = len(gs)
            est["n_ref_runs"] = int(np.median([len(r) for r in Rr])) if Rr else 0
            rows.append(f"{c} & {SHORT[m]} ({len(gs)}) & {est['p_bayes']:.2f} & {est['p_sub']:.2f} & {est['s']:.2f} & "
                        f"{f2(est['acq_bits'])}{ci(est.get('acq_bits_ci'))} & {cvs} & "
                        f"{pv['player_only']}/{pv['bayes_only']} & {pv['p_holm']:.2g}\\\\")
    if write:
        open(os.path.join(FIG, "..", "tab_split_rows.tex"), "w").write("\n".join(rows) + "\n")
    return out


def load_crossfit():
    """cross-fitted records (control_crossfit.py): players keyed (player, task) in the acq_conv format, the
    recorded reference keyed (K, task), and all information-greedy runs (recorded + seed runs) keyed (K, task) ->
    list of records (None unless every plant and budget has the recorded run and all seed runs)"""
    fp = os.path.join(HERE, "out", "analysis", "control", CF_FILE)
    if not os.path.exists(fp):
        return None, None, None
    acq, ref, seeds = {}, {}, {}
    for r in map(json.loads, open(fp)):
        if r["source"] == "players":
            acq[(r["player"], r["task"])] = dict(r, acq_post=r["p_cf"], conv_post=r["p_sub"],
                                                 acq_true=bool(r["bayes_true"][0]),
                                                 acq_true_mean=float(np.mean(r["bayes_true"])),
                                                 consistent=float(np.mean(r["consistent"])))
        elif r["source"] == "ref":
            ref[(r["K"], r["task"])] = dict(r, acq_post=r["p_cf"], conv_post=r["p_sub"])
        elif r["source"] == "refseed":
            seeds.setdefault((r["K"], r["task"]), {})[r["rep"]] = r
    if not acq or len(ref) < 40:          # players: the balanced random subsample (compute-limited)
        return None, None, None
    nrep = max((len(v) for v in seeds.values()), default=0)
    refall = None
    if nrep and len(seeds) == 40 and all(len(v) == nrep for v in seeds.values()):
        refall = {k: [ref[k]] + [seeds[k][rp] for rp in sorted(seeds[k])] for k in ref}
    return acq, ref, refall


def main():
    global GAMES
    T, games, ref = load()
    GAMES = games
    R = json.load(open(os.path.join(HERE, "out", "results_final.json")))
    N = analyze(T, games, ref)
    ap = os.path.join(HERE, "out", "analysis", "control", "acq_conv.jsonl")
    acq = {}
    if os.path.exists(ap):
        for line in open(ap):
            r = json.loads(line); acq[(r["player"], r["task"])] = r
    cf_acq, cf_ref, cf_refall = load_crossfit()
    N["acq_source"] = "in-sample (control_acq.py)"
    if cf_acq is not None:
        acq = cf_acq
        N["acq_source"] = "cross-fitted (control_crossfit.py)"
    N["acq_n_games"] = len(acq)
    N["acq"] = acq_numbers(acq, games, ref)
    fig_success(N, R)
    fig_failmodes(N, games)
    fig_experiments(N, games, T)
    N["ref_acq"] = ref_acq_numbers(games, N)
    if cf_ref is not None:
        for K in (2, 3):
            v = [r for (k, _), r in cf_ref.items() if k == K]
            N["ref_acq"][f"K{K}_crossfit"] = dict(n=len(v), acq_post=float(np.mean([r["p_cf"] for r in v])),
                                                  p_in=float(np.mean([r["p_in"] for r in v])),
                                                  conv_post=float(np.mean([r["p_sub"] for r in v])))
        N["ref_acq"]["K3_insample"], N["ref_acq"]["K2_insample"] = dict(N["ref_acq"]["K3"]), dict(N["ref_acq"]["K2"])
        N["ref_acq"]["K3"].update(N["ref_acq"]["K3_crossfit"]); N["ref_acq"]["K2"].update(N["ref_acq"]["K2_crossfit"])
    if cf_refall is not None:
        # primary: acquisition against all 6 runs of the information-greedy reference (review round 2)
        for K in (2, 3):
            v = [r for (k, _), r in cf_refall.items() if k == K]
            N["ref_acq"][f"K{K}_crossfit_allruns"] = dict(n=len(v), n_runs=len(v[0]),
                                                          acq_post=float(np.mean([np.mean([x["p_cf"] for x in r]) for r in v])))
        N["split"] = split_table(acq, games, N, refcf=cf_refall)
        N["split_recorded"] = split_table(acq, games, N, refcf=cf_ref, write=False)
        N["split_ref"] = "all information-greedy runs (recorded + seeds)"
    else:
        N["split"] = split_table(acq, games, N, refcf=cf_ref)
        N["split_ref"] = "recorded run"
    fig_acq(acq, games, N)
    N["task_figs"] = {}
    for t, fn in (("c03", "fig_p2b_task_c03.pdf"), ("c06", "fig_p2b_task_c06.pdf"), ("c10", "fig_p2b_task_c10.pdf")):
        N["task_figs"][t] = fig_task(T, games, acq, t, fn)
    # cost / tokens per cell from the campaign analysis
    N["campaign_cells"] = {f"{c['tier']}/{SHORT[c['model']]}/{c['cond']}": {k: c[k] for k in (
        "successes", "s", "ci95", "Gamma", "Gamma_ci95", "eps_set", "eps_prior", "cost_per_task", "output_tokens",
        "wall_per_task_s", "cost_usd")} for c in R["cells"] if c["family"] == "control"}
    N["cost_control_total"] = sum(v["cost_usd"] for v in N["campaign_cells"].values())
    tables(N, R, T, acq)
    N["gcc_scan_B_transcripts"] = gcc_scan()
    json.dump(N, open(OUTJ, "w"), indent=1, default=lambda o: None if (isinstance(o, float) and not np.isfinite(o)) else str(o))
    print(json.dumps({k: N[k] for k in ("regrade_n", "regrade_mismatch", "ref_set", "vs_ref_pooled", "A_vs_B_pooled_tiers",
                                        "fail_total", "fail_settling_only", "fail_margins_met", "features",
                                        "spearman_gridok_vs_k", "acq_n_games", "cost_control_total")}, indent=1, default=str))


if __name__ == "__main__":
    main()
