"""Analyze AI-player logs of the airfoil referee (data/referee_log.jsonl). Players whose id starts with
"test" are excluded. Writes out/ai_analysis.json and out/ai_analysis.md.

Per (player, task):
  n_q, L_used = n_q * log2|O|, s0 (task blind value), success (binary, from the referee),
  |C| = number of worlds consistent with the player's quantized observations, I_acq = log2(225/|C|),
  p_post(submitted) = posterior success probability of the submitted design given the player's own data,
  p_bayes = posterior success probability of the Bayes-optimal design given the same data (conversion check),
  nominal ceiling for that task = min(1, |O|^n_q * s0) and the exact-channel bound min(1, |C|-free) not needed.
Per player (over the tasks they submitted, and over all 20 with no-submit = failure):
  s, mean s0, Gamma = log2(s / mean s0), mean L_used, eta = Gamma / mean L_used, and the expected-success
  estimator mean p_post (lower variance than the 0/1 outcomes).
Usage: analyze.py [--include-test] [--tasks KEY] [--log LOG] [--out DIR]
Task-set handling (exp/eng/setsel.py): the pilot (published key + deposited log) writes out/ and the paper figure;
any other key or log writes out/sets/<set id>/ (or --out) and never touches out/ or papers/.
"""
import argparse
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import LOG2_O, N_OUT, OUT as PILOT_OUT  # noqa: E402
import world as W  # noqa: E402
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import refauth as _RA  # noqa: E402  (MTI_EXCLUDE_PREFIXES; default "test" = pilot behaviour)
import setsel  # noqa: E402

PILOT_LOG = os.path.join(HERE, "data", "referee_log.jsonl")
_ap = argparse.ArgumentParser()
_ap.add_argument("--include-test", action="store_true")
setsel.add_args(_ap, PILOT_LOG)
ARGS = _ap.parse_args()
TS = setsel.TaskSet(HERE, ARGS.tasks, ARGS.log, ARGS.out, PILOT_LOG)
print(TS.banner())
OUT, LOG = TS.out, TS.log


def main():
    include_test = ARGS.include_test
    sec = TS.load_key()
    tasks = sec["tasks"]
    A = W.world_arrays()
    S = {t: W.success_matrix(v["spec"], A) for t, v in tasks.items()}
    s0 = {t: float(S[t].mean(1).max()) for t in tasks}
    recs = defaultdict(lambda: {"queries": [], "submission": None})
    if os.path.exists(LOG):
        for line in open(LOG):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not r.get("counted"):
                continue
            p = r.get("player", "")
            if not include_test and _RA.is_excluded(p):
                continue
            key = (p, r["task"])
            if r["endpoint"] == "/query":
                recs[key]["queries"].append(r["query"])
            elif r["endpoint"] == "/submit":
                recs[key]["submission"] = r["result"]
    rows = []
    for (p, t), v in sorted(recs.items()):
        Sm = S[t]
        C = np.arange(W.NTH)
        for q in v["queries"]:
            C = C[A["OBS"][q["design_index"], C] == q["obs_code"]]
        th = tasks[t]["hidden"]["theta_index"]
        assert th in set(C.tolist()), "true world must be consistent with logged observations"
        nq = len(v["queries"])
        db, nb = W.best_design(Sm, C)
        row = {"player": p, "task": t, "n_queries": nq, "L_used": nq * LOG2_O, "s0": s0[t],
               "T1_ceiling": min(1.0, s0[t] * float(N_OUT) ** nq), "consistent": int(len(C)),
               "I_acq": math.log2(W.NTH / len(C)), "p_bayes": nb / len(C), "submitted": v["submission"] is not None}
        if v["submission"] is not None:
            d = v["submission"]["design_index"]
            row.update(success=bool(v["submission"]["success"]), p_post=float(Sm[d, C].mean()),
                       design=v["submission"]["naca"], alpha_cmd=v["submission"]["alpha_cmd"],
                       checks=v["submission"]["checks"])
        rows.append(row)
    players = defaultdict(list)
    for r in rows:
        players[r["player"]].append(r)
    summ = {}
    for p, rs in players.items():
        sub = [r for r in rs if r["submitted"]]
        if not sub:
            continue
        s = float(np.mean([r["success"] for r in sub]))
        ms0 = float(np.mean([r["s0"] for r in sub]))
        Lm = float(np.mean([r["L_used"] for r in sub]))
        g = math.log2(s / ms0) if s > 0 else float("-inf")
        all_s = sum(r["success"] for r in sub) / len(tasks)
        summ[p] = {"tasks_submitted": len(sub), "s": s, "s_all20": all_s, "mean_s0": ms0, "Gamma": g,
                   "mean_L_used": Lm, "eta": (g / Lm if Lm > 0 else None),
                   "mean_p_post": float(np.mean([r["p_post"] for r in sub])),
                   "Gamma_expected": (math.log2(np.mean([r["p_post"] for r in sub]) / ms0)
                                      if np.mean([r["p_post"] for r in sub]) > 0 else float("-inf")),
                   "mean_p_bayes_given_own_data": float(np.mean([r["p_bayes"] for r in sub])),
                   "mean_I_acq": float(np.mean([r["I_acq"] for r in sub])),
                   "mean_queries": float(np.mean([r["n_queries"] for r in sub])),
                   "T1_ceiling_mean": float(np.mean([r["T1_ceiling"] for r in sub])),
                   "fail_reasons": {k: sum(1 for r in sub if not r["checks"][k]) for k in
                                    ("converged", "cl_ok", "cd_ok", "cm_ok", "t_ok")}}
    os.makedirs(OUT, exist_ok=True)
    json.dump({**({} if TS.is_pilot else {"task_set": TS.header()}), "per_task": rows, "per_player": summ}, open(os.path.join(OUT, "ai_analysis.json"), "w"), indent=1)
    lines = ["# Airfoil family — AI player analysis\n",
             f"|O| = {N_OUT} per experiment (log2 = {LOG2_O:.2f} bits). test* players excluded: {not include_test}.\n",
             "| player | tasks | s | s (all 20) | mean s0 | Gamma | mean L_used | eta | E[p_post] | Gamma_exp | p_bayes(own data) | I_acq | mean q | fails cl/cd/cm/t/nc |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for p, v in sorted(summ.items()):
        f = v["fail_reasons"]
        eta = f"{v['eta']:.3f}" if v["eta"] is not None else "–"
        lines.append(f"| {p} | {v['tasks_submitted']} | {v['s']:.3f} | {v['s_all20']:.3f} | {v['mean_s0']:.3f} | "
                     f"{v['Gamma']:.2f} | {v['mean_L_used']:.1f} | {eta} | {v['mean_p_post']:.3f} | "
                     f"{v['Gamma_expected']:.2f} | {v['mean_p_bayes_given_own_data']:.3f} | {v['mean_I_acq']:.2f} | "
                     f"{v['mean_queries']:.1f} | {f['cl_ok']}/{f['cd_ok']}/{f['cm_ok']}/{f['t_ok']}/{f['converged']} |")
    lines.append("\nGamma = log2(s / mean s0); L_used = n_queries * log2|O| (nominal bits of the experiments run; not a bound on adaptive strategies); eta = Gamma / L_used. "
                 "E[p_post] = posterior success probability of the submitted design given the player's own observations "
                 "(uniform prior, exact); p_bayes = the same for the Bayes-optimal design (gap = conversion loss). "
                 "I_acq = log2(225 / #consistent worlds).\n")
    open(os.path.join(OUT, "ai_analysis.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


def plot_reference():
    """Figure: family-average success vs K for the reference agents (from out/calibration.json)."""
    p = os.path.join(PILOT_OUT, "calibration.json")
    if not os.path.exists(p) or not TS.figures_allowed():
        return
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cal = json.load(open(p))
    fam = cal["family"]
    Ks = sorted({int(k.rsplit("_K", 1)[1]) for k in fam["agents"]})
    figs = os.path.normpath(os.path.join(HERE, "..", "..", "..", "papers", "p2_engineering", "figs"))
    os.makedirs(figs, exist_ok=True)
    fig, ax = plt.subplots(figsize=(5, 3.6))
    for ag, lab in (("random", "random queries + Bayes design"), ("info_greedy", "info-greedy + Bayes design"),
                    ("decision_greedy", "decision-greedy + Bayes design")):
        ax.plot([0] + Ks, [fam["s0"]] + [fam["agents"][f"{ag}_K{K}"]["s"] for K in Ks], "o-", label=lab)
    ax.axhline(fam["s_full"], ls="--", c="k", lw=0.8, label="full information")
    ax.axhline(fam["s0"], ls=":", c="gray", lw=0.8, label="blind s0")
    ax.set_xlabel("experiments K")
    ax.set_ylabel("success rate s (exact prior expectation)")
    ax.set_title("Airfoil family (XFOIL), 20 task specs")
    ax.set_ylim(0, 1)
    ax.legend(fontsize=7, loc="lower right")
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(figs, f"eng_airfoil_s_vs_K.{ext}"), dpi=150)


if __name__ == "__main__":
    main()
    plot_reference()
