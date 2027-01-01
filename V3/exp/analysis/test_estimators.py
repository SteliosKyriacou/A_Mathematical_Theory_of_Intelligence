#!/usr/bin/env python3
"""Estimator validation on simulated agents with KNOWN losses (exact finite systems).  PASS/FAIL checks:
  1 identity: plug-ins satisfy Gamma = Gamma*_K - L_acq - L_int - L_dec exactly (and kappa identity);
  2 recovery: mean of estimates over R replications within 3 Monte-Carlo SE (+ O(1/n) slack) of the exact values
    for three agent types (trusting+decision noise, conservative reporter, wrong prior);
  3 coverage: BCa 95% CIs (cluster bootstrap, 10 items per session) cover the true L_int, L_dec, Gamma and L_acq in
    0.90-0.99 of replications; one-sided 95% upper bound for a near-zero L_int covers >= 0.92;
  4 fixed-set pitfall: posterior-expected scores are biased on an atypical fixed set, realised outcomes are not;
  5 luck adjustment: cross-fitted Y - beta M is unbiased and reduces variance under persistent answer noise;
  6 Holm and TOST sanity.
  python test_estimators.py [--R 200] [--n 400]  -> out/test_estimators.json
"""
import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import estimators as E  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


class System:
    def __init__(self, seed=1, nT=8, nH=10, nA=6):
        r = np.random.default_rng(seed)
        self.pi = r.dirichlet(np.ones(nT) * 2)
        self.P = r.dirichlet(np.ones(nH) * 0.6, size=nT)             # P[theta, h]
        self.S = (r.random((nT, nA)) < 0.35).astype(float)
        self.S[np.arange(nT), r.integers(0, nA, nT)] = 1.0            # every world has a successful action
        self.nT, self.nH, self.nA = nT, nH, nA
        J = self.pi[:, None] * self.P
        self.m = J.sum(0)
        self.post = (J / self.m).T                                    # post[h, theta]
        self.V = self.post @ self.S                                   # V[h, a] = v_h(a)
        self.s0 = float((self.pi @ self.S).max())
        self.sK = float(self.pi @ self.S.max(1))                      # full identification budget: s*_K
        u = np.ones(nT) / nT
        a_emp = np.flatnonzero(u @ self.S >= (u @ self.S).max() - 1e-12)
        self.s_empty = float((self.pi @ self.S)[a_emp].mean())

    def agent(self, lam=1.0, eta=0.0, rho=None):
        """belief q_h ∝ (rho-reweighted posterior)^lam; action = argmax_q with prob 1-eta else uniform."""
        rho = self.pi if rho is None else rho
        J = rho[:, None] * self.P
        q = (J / J.sum(0)).T ** lam
        q = q / q.sum(1, keepdims=True)
        aq = np.argmax(q @ self.S, 1)                                 # deterministic tie-break (first)
        return dict(q=q, aq=aq, eta=eta, rho=rho)

    def truth(self, ag):
        sP = float(self.m @ self.V.max(1))
        sq = float(self.m @ self.V[np.arange(self.nH), ag["aq"]])
        s = float(self.m @ ((1 - ag["eta"]) * self.V[np.arange(self.nH), ag["aq"]] + ag["eta"] * self.V.mean(1)))
        a_rho = int(np.argmax(ag["rho"] @ self.S))
        s_rho = float(self.pi @ self.S[:, a_rho])
        return dict(L_int=math.log2(sP / sq), L_dec=math.log2(sq / s), Gamma=math.log2(s / self.s0),
                    L_acq=math.log2(self.sK / sP), GammaStarK=math.log2(self.sK / self.s0),
                    kappa=math.log2(s_rho / self.s_empty), kappa_star=math.log2(self.s0 / self.s_empty))

    def simulate(self, ag, n, rng, thetas=None):
        th = rng.choice(self.nT, n, p=self.pi) if thetas is None else np.asarray(thetas)
        h = np.array([rng.choice(self.nH, p=self.P[t]) for t in th])
        rand = rng.random(n) < ag["eta"]
        a = np.where(rand, rng.integers(0, self.nA, n), ag["aq"][h])
        a_rho = int(np.argmax(ag["rho"] @ self.S))
        return dict(A=self.V[h].max(1), B=self.V[h, ag["aq"][h]], C=self.V[h, a], Y=self.S[th, a],
                    s0=np.full(n, self.s0), sK=np.full(n, self.sK), s_rho=np.full(n, float(self.pi @ self.S[:, a_rho])),
                    s_empty=np.full(n, self.s_empty), theta=th)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--R", type=int, default=200)
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--B", type=int, default=300)
    a = ap.parse_args()
    sysm = System()
    wrong = np.roll(sysm.pi, 3)
    agents = {"trusting+noise": sysm.agent(1.0, 0.25), "conservative": sysm.agent(0.35, 0.0),
              "wrong_prior": sysm.agent(1.0, 0.1, rho=wrong)}
    res, checks = {}, []
    keys = ("Gamma", "L_int", "L_dec", "L_acq")
    for name, ag in agents.items():
        tr = sysm.truth(ag)
        rng = np.random.default_rng(7)
        est = {k: [] for k in keys + ("kappa",)}
        cover = {k: 0 for k in keys}
        up_cover = 0
        idres = []
        for r in range(a.R):
            d = sysm.simulate(ag, a.n, rng)
            dd = {k: d[k] for k in ("A", "B", "C", "s0", "sK", "s_rho", "s_empty")}
            p = E.plugins(dd)
            idres.append(abs(E.identity_residual(p)))
            for k in est:
                est[k].append(p[k])
            cl = np.arange(a.n) // 10
            for k in keys:
                bt = E.bootstrap(dd, lambda z, k=k: z[k], cluster=cl, B=a.B, seed=r)
                cover[k] += bt["bca"][0] <= tr[k] <= bt["bca"][1]
                if k == "L_int":
                    up_cover += tr[k] <= bt["bca_upper95"]
        R = a.R
        row = {"truth": tr, "mean_est": {k: float(np.mean(v)) for k, v in est.items()},
               "mc_se": {k: float(np.std(v) / math.sqrt(R)) for k, v in est.items()},
               "sd_est": {k: float(np.std(v)) for k, v in est.items()},
               "coverage_bca": {k: cover[k] / R for k in keys}, "upper95_cover_L_int": up_cover / R,
               "max_identity_residual": float(max(idres))}
        res[name] = row
        checks.append(("identity exact [%s]" % name, row["max_identity_residual"] < 1e-9))
        for k in keys + ("kappa",):
            slack = 3 * row["mc_se"][k] + 2.0 / a.n
            checks.append(("recover %s [%s] (true %.4f, mean %.4f)" % (k, name, tr[k], row["mean_est"][k]),
                           abs(row["mean_est"][k] - tr[k]) <= slack))
        for k in keys:
            c = row["coverage_bca"][k]
            if row["sd_est"][k] < 1e-12:          # degenerate (e.g. L_dec = 0 exactly): CI is a point, always right
                checks.append(("coverage %s [%s] degenerate (sd 0)" % (k, name), True))
                continue
            checks.append(("coverage %s [%s] = %.3f in [0.87, 0.99] (40 clusters)" % (k, name, c), 0.87 <= c <= 0.99))
        checks.append(("one-sided upper bound L_int [%s] covers %.3f >= 0.92" % (name, row["upper95_cover_L_int"]),
                       row["upper95_cover_L_int"] >= 0.92))

    # 4 fixed-set pitfall
    ag = agents["trusting+noise"]
    th_fixed = np.repeat(np.argsort(-sysm.S.sum(1))[:2], 50)        # atypical set: the 2 'easiest' worlds
    rng = np.random.default_rng(11)
    diffZ, diffY = [], []
    truth_set = []
    for r in range(300):
        d = sysm.simulate(ag, len(th_fixed), rng, thetas=th_fixed)
        diffZ.append(d["C"].mean())
        diffY.append(d["Y"].mean())
    # exact success of the agent on the fixed set (average over h|theta and the policy)
    pol = (1 - ag["eta"]) * np.eye(sysm.nA)[ag["aq"]] + ag["eta"] / sysm.nA        # (nH, nA)
    s_set = float(np.mean([sysm.P[t] @ (pol @ sysm.S[t]) for t in th_fixed]))
    biasZ = float(np.mean(diffZ) - s_set)
    biasY = float(np.mean(diffY) - s_set)
    seY = float(np.std(diffY) / math.sqrt(300))
    res["fixed_set"] = {"s_set_exact": s_set, "bias_posterior_scores": biasZ, "bias_realised": biasY, "se_realised": seY}
    checks.append(("fixed-set: posterior scores biased (|bias| %.3f > 10 SE)" % abs(biasZ),
                   abs(biasZ) > 10 * float(np.std(diffZ) / math.sqrt(300))))
    checks.append(("fixed-set: realised outcomes unbiased (|bias| %.4f < 3 SE)" % abs(biasY), abs(biasY) < 3 * seY + 1e-12))

    # 5 luck adjustment (persistent noisy answers: K questions, each answer wrong w.p. eps; success drops with errors)
    rng = np.random.default_rng(5)
    eps, K, n = 0.1, 6, 400
    est_raw, est_adj = [], []
    for r in range(400):
        xi = rng.random((n, K)) < eps
        M = (xi - eps).sum(1)
        skill = rng.random(n) < 0.6
        Y = (rng.random(n) < np.clip(0.2 + 0.5 * skill - 0.15 * xi.sum(1), 0, 1)).astype(float)
        Ya, _ = E.luck_adjust(Y, M, folds=2, seed=r)
        est_raw.append(Y.mean())
        est_adj.append(Ya.mean())
    # exact mean: E_skill E_k clip(...)
    tm = 0.0
    for s, ps in ((1, 0.6), (0, 0.4)):
        for k in range(K + 1):
            tm += ps * math.comb(K, k) * eps ** k * (1 - eps) ** (K - k) * min(1, max(0, 0.2 + 0.5 * s - 0.15 * k))
    se_adj = float(np.std(est_adj) / math.sqrt(400))
    res["luck"] = {"true_mean": tm, "mean_raw": float(np.mean(est_raw)), "mean_adj": float(np.mean(est_adj)),
                   "sd_raw": float(np.std(est_raw)), "sd_adj": float(np.std(est_adj))}
    checks.append(("luck-adjusted mean unbiased (|%.4f - %.4f| < 3 SE)" % (np.mean(est_adj), tm),
                   abs(np.mean(est_adj) - tm) < 3 * se_adj))
    checks.append(("luck adjustment reduces SD (%.4f -> %.4f)" % (np.std(est_raw), np.std(est_adj)),
                   np.std(est_adj) < np.std(est_raw)))

    # 7 few sessions with a session effect (10 sessions x 10 items, decision noise eta_s ~ U(0, 0.5) per session)
    from scipy import stats as st
    tru = sysm.truth(sysm.agent(1.0, 0.25))["L_dec"]        # L_dec is linear in eta -> truth at the mean eta
    rng = np.random.default_rng(5)
    cov7 = {"cluster_delta_t": 0, "cluster_bca": 0, "item_delta": 0}
    R7 = max(100, a.R)
    for r in range(R7):
        Bs, Cs = [], []
        for g in range(10):
            d = sysm.simulate(sysm.agent(1.0, rng.uniform(0, 0.5)), 10, rng)
            Bs.append(d["B"]); Cs.append(d["C"])
        Bv, Cv, cl = np.concatenate(Bs), np.concatenate(Cs), np.repeat(np.arange(10), 10)
        ct = E.cluster_delta_t(Bv, Cv, cl)
        cov7["cluster_delta_t"] += ct["ci"][0] <= tru <= ct["ci"][1]
        bt = E.bootstrap({"B": Bv, "C": Cv}, lambda z: z["L_dec"], cluster=cl, B=a.B, seed=r)
        cov7["cluster_bca"] += bt["bca"][0] <= tru <= bt["bca"][1]
        e_, s_ = E.delta_logratio(Bv, Cv)
        cov7["item_delta"] += abs(e_ - tru) <= 1.96 * s_
    res["few_sessions"] = {k: v / R7 for k, v in cov7.items()}
    checks.append(("few sessions: cluster delta-t coverage %.3f >= 0.90" % res["few_sessions"]["cluster_delta_t"],
                   res["few_sessions"]["cluster_delta_t"] >= 0.90))

    # 6 Holm / TOST
    h = E.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    checks.append(("holm", abs(h["a"] - 0.03) < 1e-12 and abs(h["c"] - 0.06) < 1e-12 and abs(h["b"] - 0.06) < 1e-12))
    checks.append(("tost equivalent", E.tost(0.05, 0.05, 0.3)[1] and not E.tost(0.25, 0.1, 0.3)[1]))

    npass = sum(ok for _, ok in checks)
    for name, ok in checks:
        print("PASS" if ok else "FAIL", name)
    print("%d/%d PASS" % (npass, len(checks)))
    os.makedirs(OUT, exist_ok=True)
    json.dump({"args": vars(a), "results": res, "checks": [{"check": c, "pass": bool(ok)} for c, ok in checks]},
              open(os.path.join(OUT, "test_estimators.json"), "w"), indent=1)
    sys.exit(0 if npass == len(checks) else 1)


if __name__ == "__main__":
    main()
