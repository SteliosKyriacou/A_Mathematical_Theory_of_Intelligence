"""Budget ladder K = 0..6 and attainable control for the AIRFOIL family (round-2 revision; R2 M4, R3 M1-M2).

Exact prior expectations (decision-tree evaluation over all 225 worlds) on the 20 official task specifications:
  * information-greedy and decision-greedy agents + Bayes design at every K = 0..6;
  * the EXACT attainable value s*_1 (best single experiment of all 3920, each followed by the Bayes design);
  * s*_K = full-information value whenever a reference attains it (an upper bound for every K), so Gamma*_K is
    exact for K = 0, 1 and for every K at which the decision-greedy agent reaches full information; otherwise it
    is bracketed by [decision-greedy, full information].
  * the same quantities under the FEASIBILITY-CONDITIONED prior (worlds with a successful design), the prior
    that fresh sets now use (taskseed.py), so that 'max achievable' = 1.
  python ladder.py  -> out/ladder.json
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import world as W  # noqa: E402

KS = list(range(0, 7))


def exact_one_step(S, OBS, C):
    """max over experiments q of sum over outcome cells of max_a sum_{theta in cell} S[a, theta] (worlds C)."""
    Sf = S[:, C].astype(np.float32)
    best = 0.0
    for q in range(OBS.shape[0]):
        codes = OBS[q, C]
        u, inv = np.unique(codes, return_inverse=True)
        if len(u) == 1:
            v = float(Sf.sum(1).max())
        else:
            M = np.zeros((len(C), len(u)), np.float32)
            M[np.arange(len(C)), inv] = 1
            v = float((Sf @ M).max(0).sum())
        best = max(best, v)
    return best


def main():
    A = W.world_arrays()
    OBS = A["OBS"]
    sec = json.load(open(os.path.join(HERE, "secrets", "tasks.json")))
    out = {"tasks": {}}
    for tid, T in sorted(sec["tasks"].items()):
        S = W.success_matrix(T["spec"], A)
        th = T["hidden"]["theta_index"]
        rec = {}
        for prior in ("uniform", "conditioned"):
            C0 = np.arange(W.NTH) if prior == "uniform" else np.flatnonzero(S.any(0))
            n = len(C0)
            s0 = float(S[:, C0].mean(1).max())
            full = float(S[:, C0].any(0).mean())
            r = {"n_worlds": n, "s0": s0, "full": full, "info": {}, "dec": {}, "dec_instance": {}}
            for K in KS:
                for name, ch in (("info", W.info_chooser(OBS)), ("dec", W.greedy_chooser(S, OBS))):
                    tot, nl, L = W.run_tree(S, OBS, K, ch, C=C0)
                    r[name][K] = tot / n
                    if name == "dec" and prior == "uniform":
                        r["dec_instance"][K] = bool(any(S[d, th] for Cc, d in L if th in set(Cc.tolist())))
            r["exact_K1"] = exact_one_step(S, OBS, C0) / n
            rec[prior] = r
        out["tasks"][tid] = rec
        print(tid, {p: (round(rec[p]["s0"], 3), round(rec[p]["exact_K1"], 3), round(rec[p]["dec"][1], 3),
                        round(rec[p]["dec"][2], 3), round(rec[p]["full"], 3)) for p in rec}, flush=True)
    fam = {}
    for prior in ("uniform", "conditioned"):
        rows = [out["tasks"][t][prior] for t in sorted(out["tasks"])]
        s0 = float(np.mean([r["s0"] for r in rows]))
        full = float(np.mean([r["full"] for r in rows]))
        d = {"s0_mean": s0, "full_mean": full, "ladder": []}
        for K in KS:
            info = float(np.mean([r["info"][K] for r in rows]))
            dec = float(np.mean([r["dec"][K] for r in rows]))
            if K == 0:
                lo = hi = s0
            elif K == 1:
                lo = hi = float(np.mean([r["exact_K1"] for r in rows]))
            else:
                # per task: exact if the decision-greedy agent reaches full information, else bracketed
                lo = float(np.mean([r["dec"][K] for r in rows]))
                hi = float(np.mean([r["full"] if r["dec"][K] < r["full"] - 1e-12 else r["dec"][K] for r in rows]))
            row = {"K": K, "info_greedy": info, "decision_greedy": dec, "s_star_lo": lo, "s_star_hi": hi,
                   "Gamma_star_lo": math.log2(lo / s0), "Gamma_star_hi": math.log2(hi / s0),
                   "ceiling": min(1.0, 62 ** K * s0) if prior == "uniform" else min(1.0, 62 ** K * s0),
                   "exact": abs(hi - lo) < 1e-12}
            if prior == "uniform":
                row["dec_instance_successes"] = int(sum(r["dec_instance"][K] for r in rows))
            d["ladder"].append(row)
            print(prior, row, flush=True)
        fam[prior] = d
    out["family"] = fam
    json.dump(out, open(os.path.join(HERE, "out", "ladder.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
