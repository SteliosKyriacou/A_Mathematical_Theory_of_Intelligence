"""Generate the 20 tasks af01..af20 and calibrate them; run reference agents (exact expectations over the prior).

Task n: rng = numpy default_rng(2027 + 500 + n).
  spec drawn from rng:  cl_target ~ U{0.30, 0.35, ..., 1.00}, cm_max ~ U{0.04, 0.06, 0.08, 0.10},
                        t_min ~ U{0.10, 0.12, 0.14}; cl_tol = 0.05 for all tasks.
  hidden world drawn from rng (independently of the spec): theta index ~ U{0..224}.
  cd_max is calibrated from the spec and the PRIOR only (never from the true theta):
     cdbest(theta) = min Cd over designs meeting all other criteria in world theta;
     cd_max = ceil_1e-5( quantile_q(cdbest over the prior) ), with q = 0.80, lowered in steps of 0.05
     (down to 0.50) while the blind value s0 > 0.10.
Writes secrets/tasks.json (chmod 600) and out/calibration.json + out/calibration.md.
Usage: calibrate.py [workers]
"""
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

from common import (ACMD, DELTAS, FLOWS, K_BUDGET, LOG2_O, N_OUT, OUT, SECRETS, SHAPES, code)
import world as W

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import taskseed as TS  # noqa: E402
HERE = os.path.dirname(os.path.abspath(__file__))
# Fresh private sets (MTI_TASK_SEED set): per-task seeds from taskseed, outputs to a git-ignored private directory,
# and the hidden world is drawn from the worlds in which SOME design meets the spec (feasibility-conditioned prior,
# as in hydraulics; round-2 review R2 minor 8 / R3 minor 8).  The pilot set (no env) is reproduced unchanged.
FEASIBLE_ONLY = TS.feasible_only()

SEED_BASE, FAMILY_OFFSET = 2027, 500
N_TASKS = 20
KS = [1, 2, 3, 4, 6]
RAND_SEEDS = [0, 1, 2, 3, 4]


def design_str(d):
    s, a = divmod(int(d), len(ACMD))
    m, p, t = SHAPES[s]
    return {"naca": code(SHAPES[s]), "m": m, "p": p, "t": t, "alpha_cmd": float(ACMD[a])}


def make_spec(n, A):
    rng = np.random.default_rng(TS.task_seed("airfoil", n, SEED_BASE + FAMILY_OFFSET + n))
    spec = {"cl_target": round(float(rng.choice(np.round(np.arange(0.30, 1.0001, 0.05), 2))), 2),
            "cm_max": float(rng.choice([0.04, 0.06, 0.08, 0.10])),
            "t_min": float(rng.choice([0.10, 0.12, 0.14])), "cl_tol": 0.05}
    # (the cd_max loop below does not use rng, so drawing theta after it gives the pilot draw unchanged)
    # cd_max calibration (prior only)
    base = dict(spec, cd_max=1.0)
    S0 = W.success_matrix(base, A)
    cd = np.where(S0, A["VCD"], np.inf)
    cdbest = cd.min(0)
    q = 0.80
    while True:
        finite = np.sort(cdbest)
        v = float(np.quantile(finite, q, method="higher"))
        if not np.isfinite(v):
            v = float(finite[np.isfinite(finite)].max())
        cdm = math.ceil(v * 1e5) / 1e5
        spec["cd_max"] = cdm
        s0, _ = W.blind(W.success_matrix(spec, A))
        if s0 <= 0.10 or q <= 0.50 + 1e-9:
            break
        q = round(q - 0.05, 2)
    spec["feas_quantile"] = q
    if FEASIBLE_ONLY:
        feas = np.flatnonzero(W.success_matrix(spec, A).any(0))
        th = int(feas[int(rng.integers(len(feas)))])
        spec["feasibility_conditioned"] = True
    else:
        th = int(rng.integers(W.NTH))
    di, fi = divmod(th, len(FLOWS))
    return spec, {"theta_index": th, "delta_deg": float(DELTAS[di]), "re": FLOWS[fi][0], "ncrit": FLOWS[fi][1]}


def leaf_of(leaves, th):
    for C, d in leaves:
        if th in set(C.tolist()):
            return d
    raise KeyError


def calib_task(n):
    t0 = time.time()
    A = W.world_arrays()
    spec, hidden = make_spec(n, A)
    S = W.success_matrix(spec, A)
    OBS = A["OBS"]
    th = hidden["theta_index"]
    C0 = np.flatnonzero(S.any(0)) if FEASIBLE_ONLY else np.arange(W.NTH)   # support of the (conditioned) prior
    NW = len(C0)
    v0 = S[:, C0].mean(1)
    d0 = int(np.argmax(v0))
    s0 = float(v0[d0])
    sfull = float(S[:, C0].any(0).mean())
    r = {"task": f"af{n:02d}", "spec": spec, "hidden": hidden, "s0": s0, "blind_design": design_str(d0),
         "n_designs_with_s0": int((S.mean(1) >= s0 - 1e-12).sum()), "s_full_info": sfull,
         "blind_success_on_instance": bool(S[d0, th]), "agents": {}}
    for K in KS:
        res = {}
        # random queries + posterior-optimal design (average over seeds)
        vals, leaves_n, inst = [], [], []
        for sd in RAND_SEEDS:
            tot, nl, L = W.run_tree(S, OBS, K, W.random_chooser(1000 * n + sd), C=C0)
            vals.append(tot / NW)
            leaves_n.append(nl)
            inst.append(bool(S[leaf_of(L, th), th]))
        res["random"] = {"s": float(np.mean(vals)), "s_by_seed": vals, "Lambda": float(np.mean(leaves_n)),
                         "instance_success_rate": float(np.mean(inst))}
        tot, nl, L = W.run_tree(S, OBS, K, W.info_chooser(OBS), C=C0)
        res["info_greedy"] = {"s": tot / NW, "Lambda": nl, "instance_success": bool(S[leaf_of(L, th), th])}
        tot, nl, L = W.run_tree(S, OBS, K, W.greedy_chooser(S, OBS), C=C0)
        res["decision_greedy"] = {"s": tot / NW, "Lambda": nl, "instance_success": bool(S[leaf_of(L, th), th])}
        r["agents"][f"K{K}"] = res
    r["sec"] = round(time.time() - t0, 1)
    print(f"af{n:02d} s0={s0:.3f} full={sfull:.3f} K6 rand={r['agents']['K6']['random']['s']:.3f} "
          f"info={r['agents']['K6']['info_greedy']['s']:.3f} dec={r['agents']['K6']['decision_greedy']['s']:.3f} "
          f"({r['sec']}s)", flush=True)
    return r


def summarize(rows):
    lines = ["# Airfoil family — calibration and reference agents\n",
             f"|O| per query = {N_OUT} (log2 = {LOG2_O:.2f} bits); budget K = {K_BUDGET}; |Theta| = {W.NTH} "
             f"(uniform); |designs| = {W.NDES}. All s values are EXACT expectations over the prior "
             "(decision-tree evaluation over all 225 worlds); random agent averaged over 5 query seeds.\n",
             "| task | Cl* | cd_max | cm_max | t_min | q | s0 | s_full | rand K6 | info K6 | dec K6 | dec K2 | dec K1 | blind design |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        sp, a = r["spec"], r["agents"]
        bd = r["blind_design"]
        lines.append(f"| {r['task']} | {sp['cl_target']:.2f} | {sp['cd_max']:.5f} | {sp['cm_max']:.2f} | {sp['t_min']:.2f} | "
                     f"{sp['feas_quantile']:.2f} | {r['s0']:.3f} | {r['s_full_info']:.3f} | {a['K6']['random']['s']:.3f} | "
                     f"{a['K6']['info_greedy']['s']:.3f} | {a['K6']['decision_greedy']['s']:.3f} | "
                     f"{a['K2']['decision_greedy']['s']:.3f} | {a['K1']['decision_greedy']['s']:.3f} | "
                     f"NACA {bd['naca']} @ {bd['alpha_cmd']:+.2f} |")
    fam = {"s0": float(np.mean([r["s0"] for r in rows])), "s_full": float(np.mean([r["s_full_info"] for r in rows]))}
    lines.append("\n## Family averages (mean over the 20 task specs; exact prior expectations)\n")
    lines.append("| agent | K | s | Gamma = log2(s/s0) | L_used = K log2|O| | eta | ceiling min(1, |O|^K s0) | mean Lambda (distinct transcripts) | Lambda*s0 | instance successes /20 |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    inst0 = sum(r["blind_success_on_instance"] for r in rows)
    lines.append(f"| blind robust | 0 | {fam['s0']:.4f} | 0 | 0 | – | {fam['s0']:.4f} | 1 | {fam['s0']:.4f} | {inst0} |")
    fam["agents"] = {}
    for K in KS:
        for ag in ("random", "info_greedy", "decision_greedy"):
            s = float(np.mean([r["agents"][f"K{K}"][ag]["s"] for r in rows]))
            lam = float(np.mean([r["agents"][f"K{K}"][ag]["Lambda"] for r in rows]))
            lams0 = float(np.mean([r["agents"][f"K{K}"][ag]["Lambda"] * r["s0"] for r in rows]))
            g = math.log2(s / fam["s0"]) if s > 0 else float("-inf")
            L = K * LOG2_O
            inst = (sum(r["agents"][f"K{K}"][ag]["instance_success_rate"] for r in rows) if ag == "random"
                    else sum(r["agents"][f"K{K}"][ag]["instance_success"] for r in rows))
            fam["agents"][f"{ag}_K{K}"] = {"s": s, "Gamma": g, "L_used": L, "eta": g / L, "Lambda_mean": lam,
                                            "Lambda_s0_mean": lams0, "instance_successes": inst}
            lines.append(f"| {ag} | {K} | {s:.4f} | {g:.2f} | {L:.1f} | {g / L:.3f} | {min(1.0, fam['s0'] * N_OUT ** K):.3f} | "
                         f"{lam:.1f} | {min(1, lams0):.3f} | {inst:.1f} |")
    lines.append(f"| full information (oracle) | – | {fam['s_full']:.4f} | {math.log2(fam['s_full'] / fam['s0']):.2f} | – | – | – | – | – | – |")
    lines.append("\nThe worst-case ceiling |O|^K s0 is not binding for K >= 1 (|O| = 62). The exact revelation factor of a "
                 "deterministic channel equals the number of distinct transcripts Lambda <= |Theta| = 225; "
                 "per-agent ceilings Lambda*s0 (per task, then averaged) are shown.\n")
    return fam, "\n".join(lines) + "\n"


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    outd = TS.out_dir(HERE) if TS.fresh() else OUT
    os.makedirs(outd, exist_ok=True)
    os.makedirs(SECRETS, exist_ok=True)
    W.world_arrays()  # warm cache before fork
    with Pool(workers) as pool:
        rows = pool.map(calib_task, range(1, N_TASKS + 1))
    fam, md = summarize(rows)
    tasks = {r["task"]: {"spec": r["spec"], "hidden": r["hidden"],
                         "seed": TS.task_seed("airfoil", int(r["task"][2:]), SEED_BASE + FAMILY_OFFSET + int(r["task"][2:])),
                         "s0": r["s0"], "blind_design": r["blind_design"]} for r in rows}
    p = TS.tasks_path(HERE)
    doc = {"K": K_BUDGET, "tasks": tasks}
    if TS.fresh():
        doc.update(provenance=TS.provenance(), feasibility_conditioned=FEASIBLE_ONLY)
    json.dump(doc, open(p, "w"), indent=1)
    os.chmod(p, 0o600)
    json.dump({"rows": rows, "family": fam, "N_OUT": N_OUT, "LOG2_O": LOG2_O, "K": K_BUDGET,
               "nfill": int(W.world_arrays()["nfill"]), "feasibility_conditioned": FEASIBLE_ONLY},
              open(os.path.join(outd, "calibration.json"), "w"), indent=1)
    open(os.path.join(outd, "calibration.md"), "w").write(md)
    print(md)
