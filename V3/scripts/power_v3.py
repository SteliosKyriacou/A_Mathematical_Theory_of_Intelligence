#!/usr/bin/env python3
"""Power analysis for Paper A (V3). Planning numbers only: no subject is run, nothing is fitted to new data.

Four designs, each with the normal approximation and (where cheap) an exact/simulation check:
  F  full task, binary success, two agents paired by task (exact McNemar at the end; planning by the
     normal approximation n = [z_a sqrt(p_d) + z_b sqrt(p_d - D^2)]^2 / D^2, D = success difference,
     p_d = discordant fraction).  p_d is taken from the P2x campaign (pooled model pairs).
  G  precision of Gamma = log2(s/s0) for one cell with binary success: half-width h = z/ln2 * sqrt((1-s)/(n s)).
  R  isolating probes scored by a Rao-Blackwellised per-item score (posterior-expected success of the
     action/belief, known exactly from the exact posterior; no outcome noise).  Paired difference SD sigma_d,
     effect delta bits at base success sbar -> D = sbar (1 - 2^-delta); n = ((z_a + z_b) sigma_d / D)^2 * DEFF.
  C  binding-resource diagnostic (P4): non-inferiority test C1a at margin eps bits against an exactly known
     s*_k, per cell; binary outcome versus posterior-scored outcome.
Session clustering: DEFF = 1 + (m - 1) rho, m tasks per session, rho = intra-session correlation (planning
values 0.05 and 0.10; P3's reasoning-only sessions gave a per-game sigma_session upper limit of 0.05-0.18 bits).
Multiplicity: Bonferroni alpha / m_tests for planning (Holm in the analysis is never less powerful).
Output: out/power_v3.json and markdown on stdout.
"""
import json
import math
import os

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(20261231)
LN2 = math.log(2)


def z(p):
    return stats.norm.ppf(p)


def n_mcnemar(D, pd, alpha, power=0.8):
    za, zb = z(1 - alpha / 2), z(power)
    if pd <= D * D:
        return float("nan")
    return math.ceil((za * math.sqrt(pd) + zb * math.sqrt(pd - D * D)) ** 2 / D ** 2)


def power_mcnemar_exact(n, D, pd, alpha, reps=4000):
    """simulate: discordant count ~ Bin(n, pd); among them 'B wins' ~ Bin(nd, (1 + D/pd)/2); exact binomial test"""
    hits = 0
    q = 0.5 * (1 + D / pd)
    for _ in range(reps):
        nd = rng.binomial(n, pd)
        if nd == 0:
            continue
        b = rng.binomial(nd, q)
        if stats.binomtest(b, nd, 0.5).pvalue < alpha:
            hits += 1
    return hits / reps


def n_gamma_halfwidth(h, s, conf=0.95):
    return math.ceil((z(1 - (1 - conf) / 2) / (h * LN2)) ** 2 * (1 - s) / s)


def n_probe(delta_bits, sbar, sigma_d, alpha, power=0.8, deff=1.0):
    D = sbar * (1 - 2 ** (-delta_bits))
    return math.ceil(((z(1 - alpha / 2) + z(power)) * sigma_d / D) ** 2 * deff)


def n_noninferiority(eps_bits, s_star, sigma, alpha=0.05, power=0.8):
    D = s_star * (1 - 2 ** (-eps_bits))
    return math.ceil(((z(1 - alpha) + z(power)) * sigma / D) ** 2)


def p2x_discordance():
    p = os.path.join(REPO, "exp", "p2x", "out", "results_final.json")
    if not os.path.exists(p):
        return None
    d = json.load(open(p))
    rows = []
    for cond in ("A", "B", "AB"):
        for c in d["pooled"][cond]["contrasts"]:
            n = 200 if cond in "AB" and len(cond) == 1 else 400
            rows.append(dict(cond=cond, pair="%s|%s" % (c["model_1"], c["model_2"]),
                             pd=(c["only_1"] + c["only_2"]) / n, diff=(c["only_2"] - c["only_1"]) / n))
    top = [r for r in rows if "haiku-4-5" not in r["pair"] and "haiku-5-5" not in r["pair"]]
    return dict(all=rows, top_models_pd=[round(r["pd"], 3) for r in top],
                top_models_diff=[round(r["diff"], 3) for r in top])


def interp_coverage():
    p = os.path.join(REPO, "theory", "interp", "out", "battleship_coverage.json")
    if not os.path.exists(p):
        p = "/home/stelios/repos/mti/theory/interp/out/battleship_coverage.json"
    return json.load(open(p)) if os.path.exists(p) else None


def main():
    res = {}
    disc = p2x_discordance()
    res["p2x_discordance"] = disc
    # ---- F: full tasks, paired by task
    F = []
    for pd in (0.30, 0.40):
        for D in (0.08, 0.10, 0.15, 0.20):
            for m in (1, 6):
                a = 0.05 / m
                n = n_mcnemar(D, pd, a)
                F.append(dict(pd=pd, D=D, tests=m, alpha=a, n=n,
                              exact_power=round(power_mcnemar_exact(n, D, pd, a, reps=2000), 3)))
    res["F_full_task_paired"] = F
    # ---- G: precision of Gamma per cell
    res["G_gamma_halfwidth"] = [dict(s=s, h=h, n=n_gamma_halfwidth(h, s))
                                for s in (0.1, 0.25, 0.5) for h in (0.1, 0.2, 0.3)]
    # ---- R: Rao-Blackwellised probes
    R = []
    for sigma in (0.15, 0.25, 0.35, 0.50):
        for delta in (0.1, 0.2, 0.3):
            for m in (1, 6):
                for deff in (1.0, 1.45):
                    R.append(dict(sigma_d=sigma, delta_bits=delta, sbar=0.5, tests=m, deff=deff,
                                  n=n_probe(delta, 0.5, sigma, 0.05 / m, deff=deff)))
    res["R_probe_paired"] = R
    # ---- C: diagnostic non-inferiority, s* = 0.35 (P4 synthetic design), eps = 0.1, 0.2, 0.3
    C = []
    for eps in (0.1, 0.2, 0.3):
        C.append(dict(eps=eps, s_star=0.35,
                      n_binary=n_noninferiority(eps, 0.35, math.sqrt(0.35 * 0.65)),
                      n_posterior_scored_sigma020=n_noninferiority(eps, 0.35, 0.20),
                      n_posterior_scored_sigma010=n_noninferiority(eps, 0.35, 0.10)))
    res["C_diagnostic"] = C
    res["interp_coverage_reference"] = interp_coverage()
    json.dump(res, open(os.path.join(OUT, "power_v3.json"), "w"), indent=1)

    print("P2x pooled discordance among the three top models:", disc and disc["top_models_pd"],
          "differences:", disc and disc["top_models_diff"])
    print("\n## F. Full task, binary success, paired by task (80% power)\n")
    print("| p_d | D | tests | n per arm (tasks) | simulated exact power |")
    print("|---|---|---|---|---|")
    for r in F:
        print("| %.2f | %.2f | %d | %d | %.2f |" % (r["pd"], r["D"], r["tests"], r["n"], r["exact_power"]))
    print("\n## G. Tasks for a 95%% half-width h on Gamma (binary success)\n")
    print("| s | h = 0.1 | 0.2 | 0.3 |")
    print("|---|---|---|---|")
    for s in (0.1, 0.25, 0.5):
        print("| %.2f | %s |" % (s, " | ".join(str(r["n"]) for r in res["G_gamma_halfwidth"] if r["s"] == s)))
    print("\n## R. Probes, Rao-Blackwellised score, paired (sbar = 0.5, 80% power)\n")
    print("| sigma_d | delta bits | tests=1, DEFF 1 | tests=6, DEFF 1 | tests=6, DEFF 1.45 |")
    print("|---|---|---|---|---|")
    for sigma in (0.15, 0.25, 0.35, 0.50):
        for delta in (0.1, 0.2, 0.3):
            g = {(r["tests"], r["deff"]): r["n"] for r in R if r["sigma_d"] == sigma and r["delta_bits"] == delta}
            print("| %.2f | %.1f | %d | %d | %d |" % (sigma, delta, g[(1, 1.0)], g[(6, 1.0)], g[(6, 1.45)]))
    print("\n## C. Diagnostic C1a (non-inferiority at margin eps, s* = 0.35 known)\n")
    print("| eps | binary outcome | posterior-scored sigma 0.20 | sigma 0.10 |")
    print("|---|---|---|---|")
    for r in C:
        print("| %.1f | %d | %d | %d |" % (r["eps"], r["n_binary"], r["n_posterior_scored_sigma020"],
                                         r["n_posterior_scored_sigma010"]))
    cov = res["interp_coverage_reference"]
    if cov:
        print("\nReference (theory/interp, mini-Battleship): 95% CI width of L_int at n = 100 games:",
              "posterior-scored %.4f bits vs realised-outcome %.3f bits" % (
                  cov["coverage"]["100"]["width_int_post"], cov["coverage"]["100"]["width_int_real"]))


if __name__ == "__main__":
    main()
