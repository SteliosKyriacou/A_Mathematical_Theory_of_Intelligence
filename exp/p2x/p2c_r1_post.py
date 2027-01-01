#!/usr/bin/env python3
"""P2c round-1 revision (review R1 M1, M3, M4, m9): posterior quantities for EVERY game and for the reference.

Exact cut-off: a game is 'exact' when its consistent set has |C| <= CUTOFF = 1000 worlds (this is the partition of
out/analysis/hydraulics/post_exact.json: largest exact set 987, smallest non-exact 1043; every cut-off in
[987, 1042] gives the same partition).  Exact rows are taken from post_exact.json unchanged.

For every game (player, task) with any record:
  p_blind_uncond = fraction of C on which the blind design (P2->350, P13->200, omega = 1.00) succeeds   (M1)
For games with |C| > CUTOFF (Monte Carlo approximation of the Bayes design, M4), on the UNCONDITIONED scale
(posterior uniform on C; the Bayes argmax is the same as under the feasibility-conditioned posterior because
infeasible worlds fail every design), see mc_bayes():
  stage A: all 36,900 designs graded on M_A = 60 worlds sampled from C; the TOP = 40 upgrade sets are kept
           (plus the blind upgrade set and the player's own set);
  stage B: those sets x 41 speeds graded on m_b = min(M, (|C| - M_A) // 2) further worlds; d_mc = argmax;
  mc_out  = success of d_mc on the rest of C (disjoint from both samples): unbiased for d_mc, hence a LOWER
            estimate of the Bayes value (d_mc is one admissible design);  mc_in = in-sample value (biased up);
  acquisition (lower) = max(mc_out, p_sub_uncond);  bayes_truth = d_mc succeeds on the true world.
Reference (information-greedy + Bayes design; exp/p2x/ladders.py _fluids_job replicated with the same seeds, so
its readings, consistent sets and realised outcomes are re-derived and checked against revealed/p2c/p2x_ref_runs.jsonl):
  at K = 3 and 4: exact Bayes value (conditioned) when |C| <= CUTOFF, otherwise the same Monte Carlo estimate;
  also whether the exact Bayes design at the analysis cut-off would succeed on the truth (m9).
Output: out/analysis/hydraulics/p2c_r1_post.json
  python exp/p2x/p2c_r1_post.py [games|ref|all] [--workers 8] [--m 1000]
"""
import argparse
import json
import math
import os
import sys
import time
from collections import defaultdict
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__))
FL = os.path.join(os.path.dirname(HERE), "eng", "fluids")
sys.path.insert(0, FL)
sys.path.insert(0, os.path.dirname(FL))
for _v in ("OMP_NUM_THREADS", "NUMBA_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
OUTD = os.path.join(HERE, "out", "analysis", "hydraulics")
OUT = os.path.join(OUTD, "p2c_r1_post.json")
CUTOFF = 1000
M = 1000
M_A = 60
TOP = 40
BLIND = {"upgrades": [{"pipe": "P2", "diameter_mm": 350}, {"pipe": "P13", "diameter_mm": 200}], "pump_speed": 1.0}


def mc_bayes(C, theta, seed, m_max, design=None, m_a=M_A, top=TOP):
    """Two-stage Monte Carlo Bayes design on the UNCONDITIONED posterior (uniform on C; same argmax as the
    feasibility-conditioned one, since infeasible worlds fail every design).  Stage A grades all 36,900 designs on
    m_a worlds and keeps the `top` upgrade sets; stage B grades those sets at all 41 speeds on m_b fresh worlds and
    picks the design d_mc; the rest R of C (disjoint from both samples) gives a held-out unbiased estimate of d_mc's
    posterior success, a LOWER estimate of the Bayes value."""
    import numpy as np
    import decomp_exact as DE
    import s0 as S0
    import world as W
    rng = np.random.default_rng(seed)
    perm = rng.permutation(len(C))
    m_b = int(min(m_max, (len(C) - m_a) // 2))
    SA, SB, R = C[perm[:m_a]], C[perm[m_a:m_a + m_b]], C[perm[m_a + m_b:]]
    cA, n_okA = S0.grade_sets(SA, DE.SETS, chunk_worlds=m_a, chunk_sets=30)
    keep = [int(j) for j in np.argsort(-cA.max(1), kind="stable")[:top]]
    extra = [W.parse_design(BLIND)[0]] + ([W.parse_design(design)[0]] if design is not None else [])
    for u in extra:   # always also grade the blind upgrade set and the player's own set in stage B
        j = DE.SET_INDEX.get(tuple(sorted(u)))
        if j is not None and j not in keep:
            keep.append(j)
    sets_b = [DE.SETS[j] for j in keep]
    cB, _ = S0.grade_sets(SB, sets_b, chunk_worlds=max(1, min(m_b, 1200)), chunk_sets=min(30, top))
    jb, s = np.unravel_index(np.argmax(cB), cB.shape)
    Ub, spb = sets_b[jb], float(W.DESIGN_SPEEDS[s])
    okR, _ = W.evaluate_design(R, Ub, spb, 0)
    okC, _ = W.evaluate_design(C, Ub, spb, 0)
    okT, _ = W.evaluate_design(np.array([theta]), Ub, spb, 0)
    r = {"mc_m_a": m_a, "mc_m_b": m_b, "mc_holdout": int(len(R)), "f_hat_A": float((n_okA > 0).mean()),
         "mc_in": float(cB[jb, s] / m_b), "mc_out": float(okR.mean()), "mc_fullC": float(okC.mean()),
         "mc_stageA_max": float(cA.max() / m_a),
         "mc_design": {"upgrades": [[W.PIPE_IDS[k], d] for k, d in Ub], "pump_speed": spb},
         "bayes_truth": bool(okT[0])}
    if design is not None:
        U, sp, _ = W.parse_design(design)
        ok, _ = W.evaluate_design(C, U, sp, 0)
        r["p_sub_uncond"] = float(ok.mean())
    return r


def game_job(args):
    import numpy as np
    import decomp_exact as DE
    import world as W
    p, t, theta, hist, design, prev, m_max = args
    C = DE.consistent(hist)
    Ub, spb, _ = W.parse_design(BLIND)
    ok, _ = W.evaluate_design(C, Ub, spb, 0)
    r = {"player": p, "task": t, "consistent": int(len(C)), "p_blind_uncond": float(ok.mean()),
         "exact": len(C) <= CUTOFF}
    assert r["exact"] == bool(prev["exact"]), (p, t, len(C))
    if not r["exact"]:
        seed = [2, 3, int(p[1]), ord(p[2]), ord(p[3]), int(p[4]), int(t[2:])]
        r.update(mc_bayes(C, theta, seed, m_max, design))
    return r


def ref_job(args):
    """Replicates exp/p2x/ladders.py::_fluids_job (same rng seed and call sequence) and records the readings."""
    import numpy as np
    import agents as AG
    import decomp_exact as DE
    import world as W
    n, iid, theta, m_max = args
    rng = np.random.default_rng([11, n, 7, 2])
    C = AG.ALL_THETA
    rec = {"instance": iid, "K": {}}
    hist = []
    for K in (1, 2, 3, 4):
        closed, speed, tcv, node = AG.greedy_query(C, rng)
        obs = int(W.observe(np.array([theta]), closed, speed, tcv, node)[0])
        hist.append({"close": [int(x) for x in (closed if closed is not None else [])], "pump_speed": float(speed),
                     "tcv": int(tcv), "node": int(node), "reading": obs})
        C = C[W.observe(C, closed, speed, tcv, node) == obs]
        x = {"C": int(len(C))}
        if len(C) <= 300:     # the reference's own routine (unchanged)
            e = DE.exact_post(C, None, theta)
            x.update(ref_exact=True, ref_success=bool(e["bayes_design_success_on_truth"]), p_post=e["p_bayes_cond"])
        else:
            U, sp, val = AG.posterior_design(C, rng)
            ok, _ = W.evaluate_design(np.array([theta]), U, sp, 0)
            x.update(ref_exact=False, ref_success=bool(ok[0]))
        if K in (3, 4):       # analysis-side Bayes value at the paper's cut-off (does not touch rng)
            if len(C) <= 300:
                x.update(acq_exact=True, acq=e["p_bayes_cond"], acq_uncond=e["p_bayes_uncond"],
                         bayes_truth=bool(e["bayes_design_success_on_truth"]), f_C=e["f_C"])
            elif len(C) <= CUTOFF:
                e2 = DE.exact_post(C, None, theta)
                x.update(acq_exact=True, acq=e2["p_bayes_cond"], acq_uncond=e2["p_bayes_uncond"],
                         bayes_truth=bool(e2["bayes_design_success_on_truth"]), f_C=e2["f_C"])
            else:
                mc = mc_bayes(C, theta, [5, n, K], m_max)
                x.update(acq_exact=False, acq_uncond=mc["mc_out"], acq_in=mc["mc_in"], bayes_truth=mc["bayes_truth"],
                         f_hat_A=mc["f_hat_A"])
        rec["K"][K] = x
    rec["history"] = hist
    return rec


def load_log():
    hist, sub, seen = defaultdict(list), {}, set()
    for line in open(os.path.join(HERE, "revealed", "p2c", "referee_log.jsonl")):
        r = json.loads(line)
        if r["player"].startswith("test"):
            continue
        seen.add((r["player"], r["task"]))
        if r["kind"] == "query":
            hist[(r["player"], r["task"])].append((r["query"], r["reading"]))
        elif r["kind"] == "submit":
            sub[(r["player"], r["task"])] = r
    return hist, sub, seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="?", default="all", choices=["games", "ref", "all"])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--m", type=int, default=M)
    a = ap.parse_args()
    os.chdir(FL)   # as exp/p2x/ladders.py::_family
    tasks = json.load(open(os.path.join(HERE, "revealed", "p2c", "tasks.json")))["tasks"]
    res = json.load(open(OUT)) if os.path.exists(OUT) else {}
    res.update(cutoff=CUTOFF, m=a.m, blind=BLIND)
    pool = get_context("fork").Pool(a.workers)
    if a.what in ("games", "all"):
        prev = {(r["player"], r["task"]): r for r in json.load(open(os.path.join(OUTD, "post_exact.json")))}
        hist, sub, seen = load_log()
        done = {(r["player"], r["task"]): r for r in res.get("games", [])}
        jobs = [(p, t, int(tasks[t]["theta_index"]), hist[(p, t)], (sub.get((p, t)) or {}).get("design"),
                 prev[(p, t)], a.m) for (p, t) in sorted(seen) if (p, t) not in done]
        # largest consistent sets first (longest jobs)
        jobs.sort(key=lambda j: -prev[(j[0], j[1])]["consistent"] * (not prev[(j[0], j[1])]["exact"]))
        print(len(jobs), "games;", len(done), "done", flush=True)
        rows = list(done.values())
        t0 = time.time()
        for i, r in enumerate(pool.imap_unordered(game_job, jobs)):
            rows.append(r)
            print(i, round(time.time() - t0), {k: r.get(k) for k in ("player", "task", "consistent", "p_blind_uncond",
                                                                    "mc_in", "mc_out", "mc_fullC", "p_sub_uncond")},
                  flush=True)
            if i % 10 == 0:
                res["games"] = rows
                json.dump(res, open(OUT, "w"))
        res["games"] = sorted(rows, key=lambda r: (r["player"], r["task"]))
        json.dump(res, open(OUT, "w"), indent=0)
    if a.what in ("ref", "all"):
        stored = {}
        for line in open(os.path.join(HERE, "revealed", "p2c", "p2x_ref_runs.jsonl")):
            r = json.loads(line)
            stored[r["instance"]] = r
        jobs = [(n, iid, int(T["theta_index"]), a.m) for n, (iid, T) in enumerate(sorted(tasks.items()))]
        recs = []
        for rec in pool.imap_unordered(ref_job, jobs):
            st = stored[rec["instance"]]["K"]
            rec["reproduces_stored"] = all(rec["K"][K]["C"] == st[str(K)]["C"] and
                                           rec["K"][K]["ref_success"] == st[str(K)]["success"] for K in (1, 2, 3, 4))
            recs.append(rec)
            print(rec["instance"], rec["reproduces_stored"], {K: (v["C"], v.get("acq")) for K, v in rec["K"].items()},
                  flush=True)
        res["ref"] = sorted(recs, key=lambda r: r["instance"])
        json.dump(res, open(OUT, "w"), indent=0)
    print("->", OUT)


if __name__ == "__main__":
    main()
