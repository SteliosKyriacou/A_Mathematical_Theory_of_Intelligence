#!/usr/bin/env python3
"""Reference agents, blind value s0, revealable information and budget ladders for the Bezier airfoil family.

  references.py [n_tasks] [workers]     -> out/references.json, out/references.md, figs/fig_ladder.pdf
Prior tasks: per tier, n_tasks (default 300) draws (spec from the tier's spec prior with all-world feasibility on the
library; world uniform on the 108-world grid), seed 11 (hard) / 12 (medium).  Agents (same experiment budget K):
  blind            : s0 design (argmax prior success probability over the library), no experiments
  bayes_decision   : exact 108-world posterior, one-step decision-greedy experiment choice, posterior-optimal design
  bayes_info       : same, experiments chosen by maximum information gain (entropy of the next symbol)
  bayes_random     : same posterior and decision, random experiments (random design, random quantity)
  gpbo_const       : GP-BO on the Cl channel, constant prior mean, prior-averaged other constraints
  gpbo_tat         : same with the thin-airfoil prior mean Cl = 2 pi (alpha - alpha_L0)
Ladder K in LADDER.  95 % Wilson intervals over tasks.  R_max(K) = min(K log2 5, log2 108); the information actually
revealed by the greedy policies, I = H(observation sequence) over the 108 worlds, on a subset of tasks.
Ceiling (experience bound): s <= E_task[min(1, 2^R s0(spec))].
"""
import json
import os as _os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    _os.environ.setdefault(_v, "1")
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import refs as R
import world as W

LADDER = [0, 1, 2, 3, 4, 6]
KMAX = max(LADDER)
AGENTS = ["blind", "bayes_random", "bayes_info", "bayes_decision", "gpbo_const", "gpbo_tat"]
_LIB = {}


def lib():
    if "l" not in _LIB:
        _LIB["l"] = R.Lib()
    return _LIB["l"]


def draw_tasks(tier, n, seed):
    rng = np.random.default_rng(seed)
    L = lib()
    out = []
    for i in range(n):
        spec, S, k = R.draw_spec(rng, tier, L, max_tries=5000)
        w = int(rng.integers(W.NW))
        out.append((spec, w, k))
    return out


def one_task(args):
    tier, i, spec, w, hyp, seed = args
    L = lib()
    S = L.success(spec)
    rng = np.random.default_rng(seed)
    s0, si, ai = R.blind(S)
    res = {"tier": tier, "i": i, "world": w, "spec": spec, "s0": s0, "blind_ok": bool(S[si, ai, w]),
           "blind_design": [si, ai], "n_success_designs_true_world": int(S[:, :, w].sum()),
           "n_designs": int(S.shape[0] * S.shape[1])}
    for mode in ("random", "info", "decision"):
        out, log = R.run_bayes(L, S, w, mode, KMAX, rng)
        res[f"bayes_{mode}"] = [o[0] for o in out]
        res[f"bayes_{mode}_post"] = [o[1] for o in out]
    for mean in ("const", "tat"):
        res[f"gpbo_{mean}"] = R.run_gpbo(L, spec, S, w, mean, hyp[mean], KMAX)
    return res


def info_task(args):
    spec, mode, K = args
    L = lib()
    S = L.success(spec)
    return R.info_of_policy(L, S, mode, K)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    L = lib()
    hp = os.path.join(W.OUT, "gp_hyper.json")
    if os.path.exists(hp) and json.load(open(hp)).get("NS") == L.NS:
        hyp = json.load(open(hp))
    else:
        hyp = {"const": R.fit_gp_hyper(L, "const"), "tat": R.fit_gp_hyper(L, "tat"), "NS": L.NS}
        W.save_json(hyp, hp)
    print("gp hyper", {k: (v if k == "NS" else {kk: (np.round(vv, 3).tolist() if isinstance(vv, list) else round(vv, 4))
                                                for kk, vv in v.items()}) for k, v in hyp.items()}, flush=True)
    summary = {"library_shapes": L.NS, "n_designs": L.NS * L.NA, "n_worlds": W.NW, "alphabet": W.NSYM,
               "ladder": LADDER, "tiers": {}}
    allres = {}
    for tier, seed in (("hard", 11), ("medium", 12)):
        t0 = time.time()
        tasks = draw_tasks(tier, n, seed)
        acc = len(tasks) / sum(k for _, _, k in tasks)
        jobs = [(tier, i, spec, w, hyp, 1000 * seed + i) for i, (spec, w, k) in enumerate(tasks)]
        with ProcessPoolExecutor(workers) as ex:
            res = list(ex.map(one_task, jobs, chunksize=4))
        allres[tier] = res
        s0 = np.array([r["s0"] for r in res])
        tab = {}
        for ag in AGENTS:
            if ag == "blind":
                v = np.array([[r["blind_ok"]] * len(LADDER) for r in res], float)
            else:
                v = np.array([[r[ag][k] for k in LADDER] for r in res], float)
            tab[ag] = {"mean": v.mean(0).round(4).tolist(),
                       "ci95": [list(np.round(R.wilson(int(x.sum()), len(x)), 4)) for x in v.T]}
        # revealable information
        rmax = [min(K * math.log2(W.NSYM), math.log2(W.NW)) for K in LADDER]
        ceil = [float(np.mean(np.minimum(1.0, 2 ** r * s0))) for r in rmax]
        sub = [r["spec"] for r in res[:40]]
        info = {}
        with ProcessPoolExecutor(workers) as ex:
            for mode in ("info", "decision"):
                info[mode] = {}
                for K in (1, 2, 3):
                    vals = list(ex.map(info_task, [(sp, mode, K) for sp in sub]))
                    info[mode][K] = {"mean_bits": round(float(np.mean(vals)), 3), "n_tasks": len(vals)}
        T = W.TIERS[tier]
        summary["tiers"][tier] = {
            "spec_prior": T, "K_tier": T["K"], "n_tasks": n, "spec_acceptance_rate": round(acc, 4),
            "s0_mean": round(float(s0.mean()), 4), "s0_ci95": boot_ci(s0),
            "s0_quantiles_10_50_90": np.percentile(s0, [10, 50, 90]).round(4).tolist(),
            "blind_realised": tab["blind"]["mean"][0],
            "successful_designs_true_world_median": float(np.median([r["n_success_designs_true_world"] for r in res])),
            "R_max_bits": [round(x, 3) for x in rmax], "ceiling_mean": [round(x, 4) for x in ceil],
            "I_policy_bits": info, "agents": tab, "wall_s": round(time.time() - t0, 1)}
        print(tier, json.dumps(summary["tiers"][tier], indent=None)[:1500], flush=True)
    W.save_json(summary, os.path.join(W.OUT, "references.json"))
    W.save_json(allres, os.path.join(W.OUT, "references_tasks.json"))
    write_md(summary)
    plot(summary)


def boot_ci(x, nb=4000, seed=0):
    """95 % percentile-bootstrap interval of the mean over tasks."""
    rng = np.random.default_rng(seed)
    m = rng.choice(np.asarray(x, float), size=(nb, len(x))).mean(1)
    return [round(float(np.percentile(m, 2.5)), 4), round(float(np.percentile(m, 97.5)), 4)]


def resummarise():
    """Recompute s0 intervals from out/references_tasks.json and rewrite the markdown and the figure."""
    s = json.load(open(os.path.join(W.OUT, "references.json")))
    allres = json.load(open(os.path.join(W.OUT, "references_tasks.json")))
    for tier, res in allres.items():
        s["tiers"][tier]["s0_ci95"] = boot_ci([r["s0"] for r in res])
    W.save_json(s, os.path.join(W.OUT, "references.json"))
    write_md(s)
    plot(s)


def write_md(s):
    L = [f"# Bezier airfoil family: reference agents (library {s['library_shapes']} shapes, {s['n_designs']} designs, "
         f"{s['n_worlds']} worlds, alphabet {s['alphabet']})", ""]
    for tier, t in s["tiers"].items():
        L += [f"## tier {tier} (K_tier = {t['K_tier']}; spec prior {t['spec_prior']}; {t['n_tasks']} prior tasks)", "",
              f"s0 = {t['s0_mean']} (95% CI {t['s0_ci95']}; quantiles {t['s0_quantiles_10_50_90']}); realised blind "
              f"{t['blind_realised']}; spec acceptance {t['spec_acceptance_rate']}; median successful library designs in "
              f"the true world {t['successful_designs_true_world_median']}", "",
              "| agent | " + " | ".join(f"K={k}" for k in s["ladder"]) + " |",
              "|---|" + "---|" * len(s["ladder"])]
        for ag, v in t["agents"].items():
            L.append(f"| {ag} | " + " | ".join(f"{m:.3f} [{c[0]:.2f},{c[1]:.2f}]" for m, c in zip(v["mean"], v["ci95"])) + " |")
        L.append("| R_max (bits) | " + " | ".join(f"{x:.2f}" for x in t["R_max_bits"]) + " |")
        L.append("| ceiling E[min(1, 2^R s0)] | " + " | ".join(f"{x:.3f}" for x in t["ceiling_mean"]) + " |")
        L += ["", f"Information revealed by the greedy policies (bits, mean over tasks): {json.dumps(t['I_policy_bits'])}", ""]
    open(os.path.join(W.OUT, "references.md"), "w").write("\n".join(L) + "\n")


AGENT_LABEL = {"blind": "blind design (K = 0), realised", "bayes_random": "Bayes, random experiments",
               "bayes_info": "Bayes, info-greedy", "bayes_decision": "Bayes, decision-greedy",
               "gpbo_const": "GP-BO, constant mean", "gpbo_tat": "GP-BO, thin-airfoil mean"}


def plot(s):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.8), sharey=True)
    for ax, (tier, t) in zip(axs, s["tiers"].items()):
        K = s["ladder"]
        for ag, v in t["agents"].items():
            m = np.array(v["mean"])
            c = np.array(v["ci95"])
            ax.errorbar(K, m, yerr=[m - c[:, 0], c[:, 1] - m], marker="o", ms=3, capsize=2, lw=1,
                        label=AGENT_LABEL.get(ag, ag))
        ax.plot(K, t["ceiling_mean"], "k--", lw=1, label="library ceiling $\\min(1,2^{R_{\\max}}s_0)$")
        ax.axvline(t["K_tier"], color="0.7", ls=":")
        ax.set_title(f"{tier} tier ($s_0$ = {t['s0_mean']:.3f})", fontsize=8)
        ax.set_xlabel("experiments K")
        ax.set_ylim(0, 1.02)
    axs[0].set_ylabel("success rate")
    axs[1].legend(fontsize=6, loc="center left", bbox_to_anchor=(1.02, 0.5))
    os.makedirs(W.FIGS, exist_ok=True)
    fig.savefig(os.path.join(W.FIGS, "fig_ladder.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(W.OUT, "fig_ladder.png"), bbox_inches="tight", dpi=130)


if __name__ == "__main__":
    if sys.argv[1:] == ["--resummarise"]:
        resummarise()
    else:
        main()
