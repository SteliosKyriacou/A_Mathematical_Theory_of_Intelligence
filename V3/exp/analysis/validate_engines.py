#!/usr/bin/env python3
"""Posterior-engine re-validation against brute force on random instances (PLAN §2.6.5, REMAINING item 2).

  validate_engines.py bs|lg|hy [--n N]      -> analysis/out/validate_<family>.json, PASS/FAIL lines on stdout
BS  bs_exact.tables (factored exact posterior used by every BS score) vs bs_core.posterior in its explicit
    enumeration mode (materialised configurations, exact_cap large) on random V3 game states (reference shooter,
    6-24 shots) with random exact and noisy (eps = 0.075) questions: max |hit marginal difference| and the exact
    answer probability (mass ratio) vs the enumerated one.  Tolerance 1e-9.
LG  the prior table (out/prior_table.npz, 2e9 generator draws) vs a fresh generator sample (common.np_sample +
    np_accept, 4e6 draws): z-scores of the 40 most probable functions; and, for random exact/noisy histories, the
    table posterior's row marginals vs rejection/likelihood-weighted MC on the fresh sample (|diff| / MC SE).
HY  (a) the true world is in the consistent set of every random greedy history; (b) C(h) by the vectorised
    W.observe over all 163,800 worlds equals a per-world loop on a random subset; (c) s0.grade_sets (the grader of
    feasibility and of the exact Bayes value) vs the referee's W.evaluate_design on random worlds x random designs.
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V3EXP = os.path.dirname(HERE)
sys.path.insert(0, V3EXP)
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
RES = []


def check(name, ok, **info):
    RES.append({"check": name, "pass": bool(ok), **info})
    print(("PASS " if ok else "FAIL ") + name, {k: (round(v, 6) if isinstance(v, float) else v) for k, v in info.items()},
          flush=True)


def val_bs(n):
    from fam import bs as BSm
    B, X = BSm.B, BSm.X
    rng = np.random.default_rng(20270101)
    done = 0
    worst, worst_a = 0.0, 0.0
    tries = 0
    while done < n and tries < 20 * n:
        tries += 1
        cfg = tuple(int(v) for v in B.sample_prior_fast(rng, 1)[0])
        L = B.config_lengths(cfg)
        shots, obs = BSm.ref_shots(cfg, L, int(rng.integers(6, 25)), rng)
        qs = []
        for _ in range(int(rng.integers(0, 4))):
            q, truth = BSm.random_question(obs, cfg, rng)
            if rng.random() < 0.5:
                qs.append((q[0], q[1], q[2], bool(truth)))
            else:
                ans = truth if rng.random() >= 0.075 else (not truth)
                qs.append((q[0], q[1], q[2], bool(ans), 0.075))
        # enumeration: bs_core.posterior filters on the EXACT answers (it treats every question as exact), the noisy
        # answers enter as explicit likelihood factors here
        obs.questions = [q for q in qs if len(q) == 4]
        post = B.posterior(obs, exact_cap=3_000_000)
        if not post["exact"]:
            continue
        obs.questions = qs
        t = X.tables(obs)
        C, w = post["cfg"], post["w"].copy()
        for q in qs:
            if len(q) > 4:
                tr_ = B.question_truth(C, q[:3]).astype(bool)
                w *= np.where(tr_ == q[3], 1 - q[4], q[4])
        w /= w.sum()
        occ = (B.SPAN_BOOL[C[:, 0]] | B.SPAN_BOOL[C[:, 1]] | B.SPAN_BOOL[C[:, 2]] | B.SPAN_BOOL[C[:, 3]]).astype(float)
        h_enum = w @ occ
        rev = t["revealed"]
        d = float(np.max(np.abs(h_enum[~rev] - t["hit"][~rev])))
        worst = max(worst, d)
        # exact answer probability of a fresh exact question: mass ratio vs enumeration
        q, _ = BSm.random_question(obs, cfg, rng)
        tr = B.question_truth(C, q).astype(bool)
        p_enum = float(w[tr].sum())
        p_x = X.answer_prob(obs, (q[0], q[1], q[2], True)) if p_enum > 0 else 0.0
        worst_a = max(worst_a, abs(p_enum - p_x))
        done += 1
    check("BS bs_exact hit marginals == explicit enumeration", worst < 1e-9 and done >= n // 2, states=done,
          max_abs_diff=worst)
    check("BS exact answer probabilities == enumeration", worst_a < 1e-9, states=done, max_abs_diff=worst_a)


def val_lg(n):
    from fam import lg as LGm
    import common as LC
    T = LGm.table()
    rng = np.random.default_rng(20270102)
    tts = []
    tot_raw = 0
    while sum(len(x) for x in tts) < n:
        raw = LC.np_sample(rng, 500_000)
        tot_raw += len(raw)
        tts.append(raw[LC.np_accept(raw)])
    tt = np.concatenate(tts)
    u, c = np.unique(tt, return_counts=True)
    top = np.argsort(-T["w"])[:40]
    zmax = 0.0
    for k in top:
        f = T["u"][k]
        j = np.searchsorted(u, f)
        obs = c[j] if j < len(u) and u[j] == f else 0
        p = T["w"][k]
        z = (obs - len(tt) * p) / math.sqrt(len(tt) * p * (1 - p))
        zmax = max(zmax, abs(z))
    check("LG prior table top-40 masses vs fresh generator sample (|z| max < 4.5)", zmax < 4.5, n=len(tt), z_max=zmax)
    in_tab = np.isin(tt, T["u"])
    check("LG fresh draws outside the table (mass omitted by the table)", in_tab.mean() > 0.995,
          frac_in_table=float(in_tab.mean()))
    bits = lambda x, r: ((x >> np.uint64(r)) & np.uint64(1)).astype(np.int64)  # noqa: E731
    zmax_p = 0.0
    for trial in range(8):
        eps = 0.0 if trial < 4 else 0.1
        rows = rng.choice(64, 4, replace=False)
        f0 = tt[rng.integers(len(tt))]
        hist = [(int(r), int(bits(f0, r))) for r in rows]
        P = LGm.Post(hist, eps)
        p1 = P.p1()
        wmc = np.ones(len(tt))
        for r, y in hist:
            b = bits(tt, r)
            wmc = wmc * (np.where(b == y, 1.0, 0.0) if eps == 0 else np.where(b == y, 1 - eps, eps))
        wmc = wmc * in_tab
        ess = wmc.sum() ** 2 / (wmc ** 2).sum()
        for r in rng.choice(64, 6, replace=False):
            b = bits(tt, int(r))
            pm = float((wmc * b).sum() / wmc.sum())
            se = math.sqrt(max(pm * (1 - pm), 1e-6) / ess)
            zmax_p = max(zmax_p, abs(pm - p1[r]) / se)
    check("LG posterior row marginals (exact and noisy histories) vs MC on the fresh sample (|z| max < 4.5)",
          zmax_p < 4.5, z_max=zmax_p)


def val_hy(n):
    from fam import hy as HYm
    W = HYm.W
    F = HYm.HY()
    rng = np.random.default_rng(20270103)
    import agents as HA
    ok_true = True
    eq_loop = True
    for _ in range(n):
        th = int(rng.integers(W.N_THETA))
        hist, C = F._greedy_hist(th, 2, rng)
        ok_true &= th in set(C.tolist())
        sub = rng.choice(W.N_THETA, 300, replace=False)
        loop = [i for i in sub if all(int(W.observe(np.array([i]), *W.parse_query(q))[0]) == r for q, r in hist)]
        eq_loop &= set(loop) == set(np.intersect1d(sub, C).tolist())
    check("HY true world always consistent with its own readings", ok_true, n=n)
    check("HY vectorised consistent set == per-world loop (300-world subsets)", eq_loop, n=n)
    import s0 as S0m
    worlds = rng.choice(W.N_THETA, 6, replace=False)
    js = rng.choice(len(HYm.SETS), 60, replace=False)
    sets = [HYm.SETS[j] for j in js]
    counts, _ = S0m.grade_sets(worlds, sets, chunk_worlds=6, chunk_sets=12)
    mism = 0
    for a, U in enumerate(sets):
        for si, sp in enumerate(W.DESIGN_SPEEDS):
            ok, _ = W.evaluate_design(worlds, tuple(sorted(U)), float(sp), 0)
            mism += int(ok.sum() != counts[a, si])
    check("HY grade_sets == referee evaluate_design (6 worlds x 60 upgrade sets x all speeds)", mism == 0,
          mismatches=mism, designs=len(sets) * len(W.DESIGN_SPEEDS))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("family", choices=["bs", "lg", "hy"])
    ap.add_argument("--n", type=int, default=0)
    a = ap.parse_args()
    t0 = time.time()
    if a.family == "bs":
        val_bs(a.n or 30)
    elif a.family == "lg":
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(V3EXP)), "exp", "eng", "logic"))
        val_lg(a.n or 4_000_000)
    else:
        val_hy(a.n or 20)
    json.dump({"family": a.family, "secs": round(time.time() - t0, 1), "checks": RES},
              open(os.path.join(OUT, "validate_%s.json" % a.family), "w"), indent=1)
    print("%d/%d PASS" % (sum(r["pass"] for r in RES), len(RES)))


if __name__ == "__main__":
    main()
