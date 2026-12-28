"""Analysis for the control family: AI players' referee logs + reference agents, mirroring the same metrics.

Per agent/player (over the tasks it submitted):
  s = successes / tasks;  Wilson 95% CI
  Gamma = log2(s / s0)    (bits of control; s0 from out/s0.json)
  L_used = mean over tasks of sum_q log2|O_q| (nominal bits of the queries actually used; not a bound on adaptive strategies; |O_freq| = 2988,
           |O_step| = 243; deterministic channel, so Lambda_task <= prod |O_q| and by T1/T3 s_task <= Lambda_task * s0)
  eta = Gamma / L_used
  nominal ceiling = mean over tasks of min(1, 2^{L_task} * s0) (descriptive only)
Players whose id starts with 'test' are excluded.
Outputs: out/analysis.json, out/analysis.md, ../../../papers/p2_engineering/figs/eng_control_*.png|pdf
usage: analyze.py [--tasks KEY] [--log LOG] [--out DIR]
Any key or log other than the pilot's writes to out/sets/<set id>/ (or --out), omits the reference agents (which
were run on the pilot tasks) and writes no paper figure (exp/eng/setsel.py).
"""
import argparse
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plant as PL  # noqa: E402
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import refauth as _RA  # noqa: E402  (MTI_EXCLUDE_PREFIXES; default "test" = pilot behaviour)

import setsel  # noqa: E402

FIGS = os.path.abspath(os.path.join(HERE, "..", "..", "..", "papers", "p2_engineering", "figs"))


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def metrics(recs, s0):
    """recs: list of dicts with success(bool), L (bits), n_queries, meets(dict) -> summary"""
    n = len(recs)
    k = sum(r["success"] for r in recs)
    s = k / n if n else float("nan")
    L = sum(r["L"] for r in recs) / n if n else float("nan")
    G = math.log2(s / s0) if s > 0 else float("-inf")
    ceil = sum(min(1.0, (2 ** r["L"]) * s0) for r in recs) / n if n else float("nan")
    fails = defaultdict(int)
    for r in recs:
        for kk, v in (r.get("meets") or {}).items():
            if not v:
                fails[kk] += 1
    return dict(n=n, successes=k, s=s, s_CI95=wilson(k, n), Gamma_bits=G,
                Gamma_CI95=[math.log2(c / s0) if c > 0 else float("-inf") for c in wilson(k, n)],
                L_used_bits=L, eta=(G / L if L > 0 and math.isfinite(G) else None),
                mean_queries=sum(r["n_queries"] for r in recs) / n if n else None,
                T1_ceiling=ceil, spec_failures=dict(fails))


def load_players(logfile):
    subs, queries = {}, defaultdict(list)
    if not os.path.exists(logfile):
        return {}
    for line in open(logfile):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        if _RA.is_excluded(r["player"]):
            continue
        if r["kind"] == "query":
            queries[(r["player"], r["task"])].append(r["query"])
        elif r["kind"] == "submit":
            subs[(r["player"], r["task"])] = r
    out = defaultdict(list)
    for (p, t), r in sorted(subs.items()):
        qs = queries[(p, t)]
        out[p].append(dict(task=t, success=r["grade"]["success"], meets=r["grade"]["meets"],
                           L=sum(PL.LOG2_O[q["type"]] for q in qs), n_queries=len(qs),
                           n_freq=sum(q["type"] == "freq" for q in qs), design=r["design"],
                           grade=r["grade"]))
    return out


def load_refs(fn):
    out = defaultdict(list)
    if not os.path.exists(fn):
        return out
    for line in open(fn):
        r = json.loads(line)
        out[(r["agent"], r["set"], r["K"])].append(dict(task=r["instance"], success=r["success"],
                                                        meets=r["grade"]["meets"], L=r["L_used"],
                                                        n_queries=r["n_queries"]))
    return out


def fmt(x, d=3):
    if x is None:
        return "–"
    if isinstance(x, float) and not math.isfinite(x):
        return "−∞" if x < 0 else "∞"
    return f"{x:.{d}f}"


def main():
    pilot_log = os.path.join(HERE, "data", "referee_log.jsonl")
    ap = argparse.ArgumentParser()
    setsel.add_args(ap, pilot_log)
    a = ap.parse_args()
    TS = setsel.TaskSet(HERE, a.tasks, a.log, a.out, pilot_log)
    print(TS.banner())
    logfile, OUT = TS.log, TS.out
    s0j = json.load(open(os.path.join(HERE, "out", "s0.json")))   # prior-only: seed-independent
    s0 = s0j["s0"]
    rp = TS.pilot_only("ref_runs.jsonl")
    refs = load_refs(rp) if rp else defaultdict(list)
    players = load_players(logfile)
    res = {"s0": s0, "s0_CI95": s0j["s0_CI95"], "K": PL.K_BUDGET,
           "log2_O": PL.LOG2_O, "reference": {}, "players": {}}
    for (a, st, K), recs in sorted(refs.items()):
        res["reference"][f"{a}|{st}|K={K}"] = metrics(recs, s0)
    # pooled official+calib at K=10
    agents = sorted({a for (a, _, _) in refs})
    for a in agents:
        pooled = refs.get((a, "official", PL.K_BUDGET), []) + refs.get((a, "calib", PL.K_BUDGET), [])
        if pooled:
            res["reference"][f"{a}|pooled|K={PL.K_BUDGET}"] = metrics(pooled, s0)
    for p, recs in sorted(players.items()):
        m = metrics(recs, s0)
        m["per_task"] = recs
        res["players"][p] = m
    if not TS.is_pilot:
        res = {"task_set": TS.header(), **res}
    json.dump(res, open(os.path.join(OUT, "analysis.json"), "w"), indent=1, default=str)

    lines = [f"# Control family — analysis\n",
             f"s0 = {s0:.4f} (95% CI {s0j['s0_CI95'][0]:.4f}–{s0j['s0_CI95'][1]:.4f}); log2(1/s0) = "
             f"{math.log2(1 / s0):.2f} bits; |O_freq| = {PL.O_SIZE['freq']} ({PL.LOG2_O['freq']:.2f} bits), "
             f"|O_step| = {PL.O_SIZE['step']} ({PL.LOG2_O['step']:.2f} bits); K = {PL.K_BUDGET}.\n",
             "| agent | set | K | n | s | 95% CI | Γ (bits) | L_used (bits) | η | nominal ceiling (descriptive) | spec failures |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, m in res["reference"].items():
        a, st, K = name.split("|")
        lines.append(f"| {a} | {st} | {K[2:]} | {m['n']} | {fmt(m['s'])} | {fmt(m['s_CI95'][0])}–{fmt(m['s_CI95'][1])} | "
                     f"{fmt(m['Gamma_bits'], 2)} | {fmt(m['L_used_bits'], 1)} | {fmt(m['eta'])} | "
                     f"{fmt(m['T1_ceiling'])} | {m['spec_failures']} |")
    lines += ["", "## AI players (official tasks c01–c20; test* excluded)", "",
              "| player | tasks | s | 95% CI | Γ (bits) | L_used | η | mean queries | nominal ceiling (descriptive) | spec failures |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for p, m in res["players"].items():
        lines.append(f"| {p} | {m['n']} | {fmt(m['s'])} | {fmt(m['s_CI95'][0])}–{fmt(m['s_CI95'][1])} | "
                     f"{fmt(m['Gamma_bits'], 2)} | {fmt(m['L_used_bits'], 1)} | {fmt(m['eta'])} | "
                     f"{fmt(m['mean_queries'], 1)} | {fmt(m['T1_ceiling'])} | {m['spec_failures']} |")
    if not res["players"]:
        lines.append("| (no AI games logged yet) | | | | | | | | | |")
    open(os.path.join(OUT, "analysis.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    try:
        if TS.figures_allowed():
            figures(res, s0)
    except Exception as e:  # figures are optional
        print("figure error:", e)


LABELS = {"greedy_post": "information-greedy + posterior", "random_post": "random + posterior",
          "sweep_post": "frequency sweep + posterior"}


def figures(res, s0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(FIGS, exist_ok=True)
    # s vs K (calibration set) with the ceiling
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    curves = defaultdict(list)
    for name, m in res["reference"].items():
        a, st, K = name.split("|")
        if st == "calib":
            curves[a].append((int(K[2:]), m["s"], m["s_CI95"]))
    for a, pts in sorted(curves.items()):
        pts.sort()
        if len(pts) < 2:
            continue
        ax.errorbar([p[0] for p in pts], [p[1] for p in pts],
                    yerr=[[p[1] - p[2][0] for p in pts], [p[2][1] - p[1] for p in pts]], marker="o", capsize=2,
                    label=LABELS.get(a, a))
    ax.axhline(s0, color="k", ls=":", label=f"s0 = {s0:.3f}")
    ks = list(range(0, 11))
    ax.plot(ks, [min(1, s0 * PL.O_SIZE["freq"] ** k) for k in ks], "k--", lw=0.8, label="ceiling min(1, 2988^K s0) (Thm 3.1-3.2)")
    ax.set_xlabel("experiments K"); ax.set_ylabel("success rate s"); ax.set_ylim(0, 1.05)
    ax.set_title("Control family: success vs experiment budget")
    ax.legend(fontsize=7)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(FIGS, f"eng_control_s_vs_K.{ext}"), dpi=150)
    # Gamma vs L_used for everything at K=10 (pooled) + players
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    for name, m in res["reference"].items():
        a, st, K = name.split("|")
        if st == "pooled" and m["s"] > 0:
            ax.scatter(m["L_used_bits"], m["Gamma_bits"], marker="s")
            ax.annotate(a, (m["L_used_bits"], m["Gamma_bits"]), fontsize=7)
    for p, m in res["players"].items():
        if m["s"] > 0:
            ax.scatter(m["L_used_bits"], m["Gamma_bits"], marker="o", color="C3")
            ax.annotate(p, (m["L_used_bits"], m["Gamma_bits"]), fontsize=7, color="C3")
    ax.axhline(math.log2(1 / s0), color="k", ls=":", lw=0.8, label="log2(1/s0)")
    ax.set_xlabel("L_used (nominal bits of the answers; not a bound)"); ax.set_ylabel("Γ = log2(s/s0) (bits)")
    ax.set_title("Control family: control gained vs revealable information"); ax.legend(fontsize=7)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(FIGS, f"eng_control_gamma_vs_L.{ext}"), dpi=150)


if __name__ == "__main__":
    main()
