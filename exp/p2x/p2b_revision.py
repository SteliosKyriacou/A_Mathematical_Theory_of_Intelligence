"""P2b control, review round 1: reference seed distribution, calibration, stronger references, cluster-aware tests.

Inputs (out/analysis/control/): ref_seeds.jsonl (control_ref_seeds.py), crossfit256.jsonl (control_crossfit.py, PF.CF_FILE),
ref_kg.jsonl (control_ref_kg.py), classical.json (control_classical.py), ref_sweep.jsonl (the referee's sweep_post
run, copied), the recorded reference run (revealed/p2b/p2x_ref_runs.jsonl, ref_acq.jsonl), the revealed referee log.
Outputs: out/analysis/control/p2b_revision.json and papers/p2b_control/tab_refs_rows.tex, tab_vsref_rows.tex,
gain-window and fine-grid margin checks (cached in out/analysis/control/gain_window.json, margins_fine.json).

Tests (all EXPLORATORY: the model-vs-reference comparison and the tier pooling were not in the pre-specified campaign
analysis, exp/p2x/PLAN.md):
  per model x condition, d(t, K) = model success - p_ref(t, K), p_ref = the reference's success frequency over its
  seeds on plant t at budget K; pooled effect = mean d over the 40 (t, K) pairs; p-value = exact plant-clustered
  sign-flip permutation test on D_t = sum_K d(t, K) (2^20 sign patterns; the two tiers of a plant flip together);
  95% intervals: plant-cluster bootstrap; session-cluster bootstrap (sessions resampled within each tier cell);
  Holm over the five models within a condition.
  Second test (review round 2), greedy reference only: within-stratum exchangeability -- under H0 the model's outcome
  on (t, K) is exchangeable with the reference's runs there; statistic sum_(t,K) [y - mean(others)], the model's slot
  drawn at random among the n+1 outcomes of each stratum (200k Monte Carlo draws), Holm over the five models.
  Size of the sign-flip test under H0 (p_ref estimated from the runs): simulated with model and reference outcomes
  Bernoulli(p), p = smoothed per-stratum frequencies (k + 1/2)/(n + 1) and the raw frequencies.
usage: .venv/bin/python exp/p2x/p2b_revision.py
"""
import itertools
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p2b_figs as PF  # noqa: E402

AN = os.path.join(HERE, "out", "analysis", "control")
PAP = os.path.join(HERE, "..", "..", "papers", "p2b_control")
OUT = os.path.join(AN, "p2b_revision.json")
SIGNS = None


def jl(fn):
    fp = os.path.join(AN, fn)
    return [json.loads(l) for l in open(fp)] if os.path.exists(fp) else []


def poibin_cdf(ps, k):
    """P(X <= k) for X = sum of independent Bernoulli(ps)"""
    d = np.zeros(len(ps) + 1); d[0] = 1
    for p in ps:
        d[1:] = d[1:] * (1 - p) + d[:-1] * p
        d[0] *= (1 - p)
    return float(d[:k + 1].sum())


def perm_test(D):
    """exact two-sided sign-flip test of mean(D) = 0 over clusters"""
    global SIGNS
    D = np.asarray(D, float)
    n = len(D)
    if SIGNS is None or SIGNS.shape[1] != n:
        SIGNS = np.array(list(itertools.product([-1.0, 1.0], repeat=n)), dtype=np.float32) if n <= 20 else None
    obs = abs(D.sum())
    if SIGNS is not None:
        st = np.abs(SIGNS @ D.astype(np.float32))
        return float(np.mean(st >= obs - 1e-6))
    rng = np.random.default_rng(1)
    st = np.abs((rng.choice([-1, 1], size=(200000, n)) * D).sum(1))
    return float(np.mean(st >= obs - 1e-9))


def main():
    T, games, ref_rec = PF.load()
    tasks = sorted(T)
    N = {}

    # ------------------------------------------------ 1. reference seed distribution and calibration (M1, M2)
    seeds = jl("ref_seeds.jsonl")
    racq = {(r["K"], r["task"]): r for r in jl("ref_acq.jsonl")}
    outc = defaultdict(list)          # (K, task) -> successes over all seeds incl. the recorded run
    outc_new = defaultdict(list)
    for K in (2, 3):
        for t in tasks:
            outc[(K, t)].append(bool(ref_rec[K][t]))
    for r in seeds:
        outc[(r["K"], r["task"])].append(bool(r["success"]))
        outc_new[(r["K"], r["task"])].append(bool(r["success"]))
    reps = sorted({r["rep"] for r in seeds})
    N["ref_seeds"] = dict(reps=reps, n_runs=len(seeds))
    pref = {k: float(np.mean(v)) for k, v in outc.items()}
    for K in (3, 2):
        tot_rec = sum(ref_rec[K][t] for t in tasks)
        tots = [sum(r["success"] for r in seeds if r["K"] == K and r["rep"] == rep) for rep in reps]
        tots = [x for x, rep in zip(tots, reps) if sum(1 for r in seeds if r["K"] == K and r["rep"] == rep) == 20]
        pn = [float(np.mean(outc_new[(K, t)])) for t in tasks]
        post = [r["post_success"] for r in seeds if r["K"] == K and r["post_success"] is not None]
        real = [r["success"] for r in seeds if r["K"] == K and r["post_success"] is not None]
        mixed = sum(1 for t in tasks if 0 < np.mean(outc[(K, t)]) < 1)
        N["ref_seeds"][f"K{K}"] = dict(
            recorded=tot_rec, seed_totals=tots, seed_mean=float(np.mean(tots)) if tots else None,
            seed_min=min(tots) if tots else None, seed_max=max(tots) if tots else None,
            mean_all_seeds_per_task=float(np.mean([pref[(K, t)] for t in tasks])),
            n_seeds_per_task=int(np.median([len(outc[(K, t)]) for t in tasks])),
            recorded_rank_le=sum(x <= tot_rec for x in tots), recorded_rank_lt=sum(x < tot_rec for x in tots),
            p_le_recorded_poibin=poibin_cdf(pn, tot_rec),
            p_le_recorded_poibin_smoothed=poibin_cdf([(sum(outc_new[(K, t)]) + 0.5) / (len(outc_new[(K, t)]) + 1) for t in tasks], tot_rec),
            tasks_mixed=mixed, tasks_always=sum(1 for t in tasks if np.mean(outc[(K, t)]) == 1),
            tasks_never=sum(1 for t in tasks if np.mean(outc[(K, t)]) == 0),
            calib_pred=float(np.sum(post)), calib_real=int(np.sum(real)), calib_n=len(post),
            calib_p_le=poibin_cdf(post, int(np.sum(real))),
            recorded_own_post=float(np.mean([racq[(K, t)]["ref_post_success"] for t in tasks])) if racq else None)
    pooled_tot = [a + b for a, b in zip(N["ref_seeds"]["K3"]["seed_totals"], N["ref_seeds"]["K2"]["seed_totals"])]
    rec_pooled = N["ref_seeds"]["K3"]["recorded"] + N["ref_seeds"]["K2"]["recorded"]
    N["ref_seeds"]["pooled"] = dict(recorded=rec_pooled, seed_totals=pooled_tot,
                                    mean=float(np.mean([pref[(K, t)] for K in (2, 3) for t in tasks])),
                                    recorded_rank_le=sum(x <= rec_pooled for x in pooled_tot),
                                    p_le_recorded_poibin=poibin_cdf([float(np.mean(outc_new[(K, t)])) for K in (2, 3) for t in tasks], rec_pooled),
                                    p_le_recorded_poibin_smoothed=poibin_cdf([(sum(outc_new[(K, t)]) + 0.5) / (len(outc_new[(K, t)]) + 1)
                                                                              for K in (2, 3) for t in tasks], rec_pooled),
                                    recorded_rank_of=1 + sum(x < rec_pooled for x in pooled_tot), n_runs=1 + len(pooled_tot),
                                    recorded_is_lowest=all(x > rec_pooled for x in pooled_tot))
    allpost = [r["post_success"] for r in seeds if r["post_success"] is not None]
    allreal = [r["success"] for r in seeds if r["post_success"] is not None]
    N["ref_seeds"]["calib_pooled"] = dict(pred=float(np.sum(allpost)), real=int(np.sum(allreal)), n=len(allpost),
                                          p_le=poibin_cdf(allpost, int(np.sum(allreal))))

    # ------------------------------------------------ 2. cross-fit of the reference's own data (M1, M3)
    cf = jl(PF.CF_FILE)
    cf_ref = {(r["K"], r["task"]): r for r in cf if r["source"] == "ref"}
    cf_pl = {(r["player"], r["task"]): r for r in cf if r["source"] == "players"}
    cf_seed = defaultdict(list)
    for r in cf:
        if r["source"] == "refseed":
            cf_seed[(r["K"], r["task"])].append(r)
    if len(cf_ref) == 40:
        rr = {}
        for K in (3, 2):
            v = [cf_ref[(K, t)] for t in tasks]
            rr[f"K{K}"] = dict(p_in=float(np.mean([x["p_in"] for x in v])), p_cf=float(np.mean([x["p_cf"] for x in v])),
                               actual_design_fresh=float(np.mean([x["p_sub"] for x in v])),
                               realized=int(sum(ref_rec[K][t] for t in tasks)),
                               refstar_realized_mean=float(np.mean([np.mean(x["bayes_true"]) for x in v])) * 20,
                               own_post=float(np.mean([racq[(K, t)]["ref_post_success"] for t in tasks])),
                               n_unique_median=float(np.median([u for x in v for u in x["n_unique"]])),
                               mc_sd_sub=float(np.mean([np.std(x["sub"], ddof=1) for x in v])),
                               mc_sd_cf=float(np.mean([np.std([x["M"][a][b] for a in range(len(x["M"])) for b in range(len(x["M"])) if a != b], ddof=1) for x in v])))
        v = list(cf_ref.values())
        rr["pooled"] = dict(p_in=float(np.mean([x["p_in"] for x in v])), p_cf=float(np.mean([x["p_cf"] for x in v])),
                            actual_design_fresh=float(np.mean([x["p_sub"] for x in v])),
                            realized=sum(ref_rec[K][t] for K in (2, 3) for t in tasks),
                            refstar_realized_mean=float(np.mean([np.mean(x["bayes_true"]) for x in v])) * 40)
        N["ref_crossfit"] = rr
        N["ref_crossfit"]["n_part"] = int(v[0].get("n_part", 64))
        # all 6 runs of the information-greedy reference (recorded + seed runs), review round 2
        if len(cf_seed) == 40 and len({len(x) for x in cf_seed.values()}) == 1:
            allr = {k: [cf_ref[k]] + sorted(cf_seed[k], key=lambda x: x["rep"]) for k in cf_ref}
            ra = dict(n_runs=len(allr[(3, tasks[0])]))
            for K in (3, 2):
                ra[f"K{K}"] = float(np.mean([np.mean([x["p_cf"] for x in allr[(K, t)]]) for t in tasks]))
            ra["pooled"] = float(np.mean([np.mean([x["p_cf"] for x in v_]) for v_ in allr.values()]))
            per_run = [float(np.mean([allr[k][i]["p_cf"] for k in allr])) for i in range(ra["n_runs"])]
            ra["per_run_pooled"] = per_run
            ra["recorded_rank"] = 1 + sum(x < per_run[0] for x in per_run[1:])
            # sensitivity: runs where a posterior kept no particle consistent with every reading (MCMC failure)
            bad = [x for v_ in allr.values() for x in v_ if min(x["consistent"]) < 1]
            ra["n_games_inconsistent_posterior"] = len(bad)
            ra["pooled_consistent_only"] = float(np.mean([np.mean([x["p_cf"] for x in v_ if min(x["consistent"]) == 1])
                                                          for v_ in allr.values()]))
            ra["n_posteriors_lt32_unique"] = sum(u < 32 for v_ in allr.values() for x in v_ for u in x["n_unique"])
            ra["refstar_allruns_realized_mean"] = float(np.mean([np.mean(x["bayes_true"]) for v_ in allr.values() for x in v_])) * 40
            N["ref_crossfit"]["allruns"] = ra
    if cf_pl:
        # winner's-curse check on the players' games: in-sample vs cross-fitted vs realized Bayes-design success
        v = list(cf_pl.values())
        N["players_crossfit_bias"] = dict(p_in=float(np.mean([x["p_in"] for x in v])),
                                          p_cf=float(np.mean([x["p_cf"] for x in v])),
                                          bayes_realized=float(np.mean([np.mean(x["bayes_true"]) for x in v])),
                                          p_sub=float(np.mean([x["p_sub"] for x in v])),
                                          realized=float(np.mean([x["success"] for x in v])),
                                          mc_sd_sub=float(np.mean([np.std(x["sub"], ddof=1) for x in v])),
                                          n_unique_median=float(np.median([u for x in v for u in x["n_unique"]])),
                                          n_unique_min=int(min(u for x in v for u in x["n_unique"])), n_games=len(v))
        legacy = {(r["player"], r["task"]): r for r in jl("acq_conv.jsonl")}
        N["players_crossfit_bias"]["legacy_in_sample_64"] = float(np.mean([legacy[k]["acq_post"] for k in cf_pl]))

    # ------------------------------------------------ 3. other references (M5)
    kg = jl("ref_kg.jsonl")
    kgo = defaultdict(list)
    for r in kg:
        kgo[(r["K"], r["task"])].append(bool(r["success"]))
    sweep = {(r["K"], r["task"]): bool(r["success"]) for r in jl("ref_sweep.jsonl")}
    cls = json.load(open(os.path.join(AN, "classical.json"))) if os.path.exists(os.path.join(AN, "classical.json")) else None
    refstar = {}          # ref*: the recorded run's observations, cold-start converter (mean over its posteriors)
    for (K, t), x in cf_ref.items():
        refstar[(K, t)] = float(np.mean(x["bayes_true"]))
    N["kg"] = {}
    for K in (3, 2):
        if kg:
            reps_kg = sorted({r["rep"] for r in kg})
            ns_all = {rp: sum(1 for r in kg if r["K"] == K and r["rep"] == rp) for rp in reps_kg}
            full = [rp for rp in reps_kg if ns_all[rp] == 20]          # complete seeds only
            tots = [sum(r["success"] for r in kg if r["K"] == K and r["rep"] == rp) for rp in full]
            ns = [ns_all[rp] for rp in full]
            N["kg"][f"K{K}"] = dict(seed_totals=tots, n_per_seed=ns, n_runs=sum(ns_all.values()),
                                    mean_per_task=float(np.mean([np.mean(kgo[(K, t)]) for t in tasks if kgo[(K, t)]])),
                                    own_post=float(np.mean([r["post_success"] for r in kg if r["K"] == K])),
                                    n_tasks=sum(1 for t in tasks if kgo[(K, t)]))
    if kg:
        rel = []
        for r in kg:
            w180 = PF.phase_cross(T[r["task"]]["theta"])
            rel += [math.log10(q["w"] / w180) for q in r["queries"] if q["type"] == "freq"]
        N["kg"]["placement_median_log10"] = float(np.median(rel))
        N["kg"]["freq_frac"] = float(np.mean([q["type"] == "freq" for r in kg for q in r["queries"]]))
        N["kg"]["within_half_decade"] = float(np.mean(np.abs(rel) <= 0.5))
        N["kg"]["first_query"] = kg[0]["queries"][0]
    rel = []
    for r in seeds:
        w180 = PF.phase_cross(T[r["task"]]["theta"])
        rel += [math.log10(q["w"] / w180) for q in r["queries"] if q["type"] == "freq"]
    N["ref_seeds"]["placement_median_log10"] = float(np.median(rel)) if rel else None

    # ------------------------------------------------ 4. models vs references (M2, M4): exploratory
    sess = defaultdict(list)
    for g in games:
        sess[g["player"]].append(g)

    def compare(pr, name, runs=None):
        res = {}
        for c in "AB":
            rows = []
            for m in PF.MODELS:
                gs = [g for g in games if g["model"] == m and g["cond"] == c and (g["K"], g["task"]) in pr]
                if len(gs) < 40:
                    continue
                d = {(g["K"], g["task"]): float(g["grade"]["success"]) - pr[(g["K"], g["task"])] for g in gs}
                D = [sum(d[(K, t)] for K in (2, 3)) for t in tasks]
                delta = float(np.mean(list(d.values())))
                p = perm_test(D)
                p40 = perm_test(list(d.values())) if False else None
                rng = np.random.default_rng(7)
                bsp = [np.mean([D[i] for i in rng.integers(0, 20, 20)]) / 2 for _ in range(4000)]
                # session-cluster bootstrap: resample sessions within each tier of this model x condition
                players = sorted({g["player"] for g in gs})
                by_tier = defaultdict(list)
                for p_ in players:
                    by_tier[p_[2]].append(p_)
                bss = []
                for _ in range(4000):
                    vals = []
                    for tier, pls in by_tier.items():
                        for p_ in rng.choice(pls, len(pls)):
                            vals += [float(g["grade"]["success"]) - pr[(g["K"], g["task"])] for g in sess[p_]]
                    bss.append(np.mean(vals))
                per_sess = {p_: f'{sum(g["grade"]["success"] for g in sess[p_])}/{len(sess[p_])}' for p_ in players}
                rows.append(dict(model=PF.SHORT[m], delta=delta, p=p, ci_plant=[float(np.percentile(bsp, 2.5)), float(np.percentile(bsp, 97.5))],
                                 ci_session=[float(np.percentile(bss, 2.5)), float(np.percentile(bss, 97.5))],
                                 s=float(np.mean([g["grade"]["success"] for g in gs])), sessions=per_sess,
                                 delta_K3=float(np.mean([d[(3, t)] for t in tasks])), delta_K2=float(np.mean([d[(2, t)] for t in tasks]))))
            ph = PF.holm([r["p"] for r in rows])
            for r, q in zip(rows, ph):
                r["p_holm"] = q
                res[f'{r["model"]}/{c}'] = r
            if runs is not None and rows:
                pe = []
                for m in PF.MODELS:
                    ys = {(g["K"], g["task"]): int(g["grade"]["success"]) for g in games if g["model"] == m and g["cond"] == c}
                    pe.append(exch_test(ys, runs))
                for r, p_, q in zip(rows, pe, PF.holm(pe)):
                    r["p_exch"] = p_; r["p_exch_holm"] = q
        res["ref_mean"] = float(np.mean(list(pr.values())))
        res["ref_mean_K3"] = float(np.mean([pr[(3, t)] for t in tasks if (3, t) in pr]))
        res["ref_mean_K2"] = float(np.mean([pr[(2, t)] for t in tasks if (2, t) in pr]))
        N[f"vs_{name}"] = res
        return res

    compare(pref, "greedy_multiseed", runs=outc)
    allp = [(k, c) for c in "AB" for k in N["vs_greedy_multiseed"] if k.endswith("/" + c)]
    for k, q in zip(allp, PF.holm([N["vs_greedy_multiseed"][k]["p_exch"] for k, _ in allp])):
        N["vs_greedy_multiseed"][k[0]]["p_exch_holm10"] = q
    for k, q in zip(allp, PF.holm([N["vs_greedy_multiseed"][k]["p"] for k, _ in allp])):
        N["vs_greedy_multiseed"][k[0]]["p_holm10"] = q
    N["signflip_size"] = signflip_size(outc, tasks)
    compare({k: float(v) for k, v in ((k, ref_rec[k[0]][k[1]]) for k in pref)}, "greedy_recorded")
    if len(refstar) == 40:
        compare(refstar, "refstar")
    if kg and all(kgo[(K, t)] for K in (2, 3) for t in tasks):
        compare({k: float(np.mean(v)) for k, v in kgo.items()}, "kg")
    # best available reference per (task, K): the max over greedy (seed mean), ref*, KG (seed means)
    if len(refstar) == 40 and kg and all(kgo[(K, t)] for K in (2, 3) for t in tasks):
        best = {k: max(pref[k], refstar[k], float(np.mean(kgo[k]))) for k in pref}
        compare(best, "best_of_refs_pertask")

    # ------------------------------------------------ 5. gain window (control comment 1) and fine-grid margins
    gw_fp = os.path.join(AN, "gain_window.json")
    if not os.path.exists(gw_fp):
        import sim as SM
        import plant as PL
        alphas = np.geomspace(0.25, 4.0, 49)
        rows = []
        for g in games:
            if not g["grade"]["success"]:
                continue
            th = T[g["task"]]["theta"]; Ts = T[g["task"]]["Ts"]
            pl = SM.Plants(PL.th_arr([th]), Ts=[Ts])
            d = g["design"]
            des = np.array([[a * d["Kp"], a * d["Ki"], a * d["Kd"], d["Tf"]] for a in alphas])
            o = SM.grade_pairs(pl, des, np.zeros(len(alphas), dtype=np.int64), np.arange(len(alphas)), early=True, mfirst=True)
            ok = o[:, 0] > 0.5
            i1 = int(np.argmin(np.abs(alphas - 1)))
            lo = i1
            while lo > 0 and ok[lo - 1]:
                lo -= 1
            hi = i1
            while hi < len(alphas) - 1 and ok[hi + 1]:
                hi += 1
            rows.append(dict(player=g["player"], task=g["task"], ok_at_1=bool(ok[i1]), a_lo=float(alphas[lo]), a_hi=float(alphas[hi]),
                             ratio=float(alphas[hi] / alphas[lo]), lo_censored=lo == 0, hi_censored=hi == len(alphas) - 1))
        json.dump(rows, open(gw_fp, "w"), indent=0)
    gw = json.load(open(gw_fp))
    rat = np.array([r["ratio"] for r in gw])
    N["gain_window"] = dict(n=len(gw), median_ratio=float(np.median(rat)), q25=float(np.percentile(rat, 25)),
                            q75=float(np.percentile(rat, 75)), frac_below_2=float(np.mean(rat < 2)),
                            median_a_lo=float(np.median([r["a_lo"] for r in gw])),
                            median_a_hi=float(np.median([r["a_hi"] for r in gw])),
                            featured={f'{r["task"]}': (r["a_lo"], r["a_hi"]) for r in gw
                                      if (r["task"], r["player"]) in {(t, v["player"]) for t, v in PF_featured(games).items()}})
    mf_fp = os.path.join(AN, "margins_fine.json")
    if not os.path.exists(mf_fp):
        import sim as SM
        import plant as PL
        wf = np.logspace(math.log10(PL.W_MIN), math.log10(PL.W_MAX), 30000)
        changed = []
        for g in games:
            th = PL.th_matrix(PL.th_arr([T[g["task"]]["theta"]]))[0]
            d = g["design"]
            gm1, pm1 = SM._margins(th, d["Kp"], d["Ki"], d["Kd"], d["Tf"], SM.WGRID)
            gm2, pm2 = SM._margins(th, d["Kp"], d["Ki"], d["Kd"], d["Tf"], wf)
            v1 = gm1 >= 6 and pm1 >= 45; v2 = gm2 >= 6 and pm2 >= 45
            changed.append(dict(player=g["player"], task=g["task"], gm=[gm1, gm2], pm=[pm1, pm2], verdict_change=bool(v1 != v2)))
        json.dump(changed, open(mf_fp, "w"))
    mf = json.load(open(mf_fp))
    N["margins_fine"] = dict(n=len(mf), verdict_changes=sum(r["verdict_change"] for r in mf),
                             max_abs_pm_diff=float(max(abs(r["pm"][0] - r["pm"][1]) for r in mf if abs(r["pm"][0]) < 1e8 and abs(r["pm"][1]) < 1e8)),
                             max_abs_gm_diff=float(max(abs(r["gm"][0] - r["gm"][1]) for r in mf if abs(r["gm"][0]) < 1e8 and abs(r["gm"][1]) < 1e8)))

    # ------------------------------------------------ 6. tables
    rows = []
    ks = N["ref_seeds"]

    def frac(k, n=20):
        return f"{k}/{n}"
    rows.append(f"info-greedy, recorded run (1 seed) & {ks['K3']['recorded']}/20 & {ks['K2']['recorded']}/20 & "
                f"{ks['K3']['recorded_own_post']:.2f} / {ks['K2']['recorded_own_post']:.2f}\\\\")
    rows.append(f"info-greedy, {len(reps)} further seeds: mean [range] & {ks['K3']['seed_mean']:.1f} [{ks['K3']['seed_min']}, {ks['K3']['seed_max']}] & "
                f"{ks['K2']['seed_mean']:.1f} [{ks['K2']['seed_min']}, {ks['K2']['seed_max']}] & "
                f"{ks['K3']['calib_pred'] / ks['K3']['calib_n']:.2f} / {ks['K2']['calib_pred'] / ks['K2']['calib_n']:.2f}\\\\")
    if "ref_crossfit" in N:
        rc = N["ref_crossfit"]
        rows.append(f"ref$^*$: recorded run's data, cold-start converter (2 posteriors of {rc['n_part']} particles) & {rc['K3']['refstar_realized_mean']:.1f} & "
                    f"{rc['K2']['refstar_realized_mean']:.1f} & {rc['K3']['p_cf']:.2f} / {rc['K2']['p_cf']:.2f}\\\\")
    if N.get("kg", {}).get("K3"):
        k3, k2 = N["kg"]["K3"], N["kg"]["K2"]
        rows.append(f"decision-aware (KG), {len(k3['seed_totals'])} seeds: mean [range] & {np.mean(k3['seed_totals']):.1f} [{min(k3['seed_totals'])}, {max(k3['seed_totals'])}] & "
                    f"{np.mean(k2['seed_totals']):.1f} [{min(k2['seed_totals'])}, {max(k2['seed_totals'])}] & {k3['own_post']:.2f} / {k2['own_post']:.2f}\\\\")
    if sweep:
        rows.append(f"fixed log sweep + posterior design (1 seed) & {sum(sweep[(3, t)] for t in tasks)}/20 & {sum(sweep[(2, t)] for t in tasks)}/20 & --\\\\")
    if cls:
        names = dict(simc_pi="SIMC PI ($\\tau_c=\\theta$)", amigo_pi="AMIGO PI", amigo_pid="AMIGO PID", zn_pid="Ziegler--Nichols PID",
                     zn_noos="Ziegler--Nichols no-overshoot PID", tl_pid="Tyreus--Luyben PID",
                     simc_pi_tuned="SIMC PI, $\\tau_c$ tuned to the margins", imc_pid_tuned="IMC PID, $\\lambda$ tuned to the margins")
        rows.append("\\midrule")
        for rl, nm in names.items():
            a, b = cls["summary"][f"{rl}_K3"], cls["summary"][f"{rl}_K2"]
            rows.append(f"FOPDT fit + {nm} & {a['k']}/20 & {b['k']}/20 & --\\\\")
        N["classical"] = cls["summary"]
        N["classical_best"] = dict(K3=max(cls["summary"][f"{r}_K3"]["k"] for r in names),
                                   K2=max(cls["summary"][f"{r}_K2"]["k"] for r in names))
    open(os.path.join(PAP, "tab_refs_rows.tex"), "w").write("\n".join(rows) + "\n")

    rows = []
    for c in "AB":
        for m in PF.MODELS:
            sm = PF.SHORT[m]
            e = N["vs_greedy_multiseed"].get(f"{sm}/{c}")
            if e is None:
                continue
            fp = lambda v: (f"{v:.2g}" if v >= 1e-3 else f"{v:.1e}")
            cells = [f"{e['s']:.3f}", f"{e['delta']:+.3f} [{e['ci_plant'][0]:+.2f}, {e['ci_plant'][1]:+.2f}]", fp(e["p_holm"]),
                     (fp(e["p_exch_holm"]) if e["p_exch_holm"] > 0 else "$<10^{-5}$")]          # round 2: the 2-session-cluster interval is dropped (uninformative)
            for nm in ("refstar", "kg"):
                x = N.get(f"vs_{nm}", {}).get(f"{sm}/{c}")
                cells.append("--" if x is None else f"{x['delta']:+.2f}, {fp(x['p_holm'])}")
            rows.append(f"{c} & {sm} & " + " & ".join(cells) + "\\\\")
    open(os.path.join(PAP, "tab_vsref_rows.tex"), "w").write("\n".join(rows) + "\n")
    json.dump(N, open(OUT, "w"), indent=1, default=str)
    write_macros(N)
    brief = {k: N[k] for k in ("ref_seeds", "ref_crossfit", "players_crossfit_bias", "kg", "classical_best", "gain_window", "margins_fine") if k in N}
    print(json.dumps(brief, indent=1, default=str)[:6000])
    for nm in ("greedy_multiseed", "greedy_recorded", "refstar", "kg", "best_of_refs_pertask"):
        if f"vs_{nm}" in N:
            print(nm, {k: (round(v["delta"], 3), round(v["p_holm"], 4)) for k, v in N[f"vs_{nm}"].items() if isinstance(v, dict)},
                  round(N[f"vs_{nm}"]["ref_mean"], 3))


def exch_test(ys, runs, B=200000, seed=0):
    """within-stratum exchangeability test: under H0 the model's outcome on each (K, task) is one of n+1 exchangeable
    draws with the reference's n runs; two-sided Monte Carlo p of sum [y - mean(reference runs)]"""
    rng = np.random.default_rng(seed)
    obs = sum(ys[k] - np.mean(runs[k]) for k in ys)
    st = np.zeros(B)
    for k in sorted(ys):
        v = np.array(list(runs[k]) + [ys[k]], float); n = len(v)
        y = v[rng.integers(0, n, B)]
        st += y - (v.sum() - y) / (n - 1)
    return float(np.mean(np.abs(st) >= abs(obs) - 1e-9))


def signflip_size(runs, tasks, reps=2000, n_signs=4000, seed=11):
    """size of the plant-clustered sign-flip test when p_ref is the frequency over n reference runs: model outcome
    and n reference outcomes Bernoulli(p) per (task, K), p = raw or smoothed per-stratum frequencies"""
    rng = np.random.default_rng(seed)
    n = len(runs[(3, tasks[0])])
    P = np.array([[np.mean(runs[(K, t)]) for K in (2, 3)] for t in tasks])
    signs = rng.choice([-1.0, 1.0], size=(n_signs, len(tasks)))
    out = {}
    for lab, Pt in (("raw", P), ("smoothed", (P * n + 0.5) / (n + 1))):
        rej05 = rej01 = 0
        for _ in range(reps):
            y = rng.random(Pt.shape) < Pt
            r = (rng.random(Pt.shape + (n,)) < Pt[:, :, None]).mean(2)
            D = (y - r).sum(1)
            p = np.mean(np.abs(signs @ D) >= abs(D.sum()) - 1e-9)
            rej05 += p <= 0.05; rej01 += p <= 0.01
        out[lab] = dict(size05=rej05 / reps, size01=rej01 / reps)
    out["reps"] = reps; out["n_runs"] = n
    return out


MS = {"haiku-4-5": "hfour", "haiku-5-5": "hfive", "sonnet-5-6": "son", "opus-5-6": "osix", "opus-5-5": "ofive"}


def write_macros(N):
    """papers/p2b_control/rev_numbers.tex: every revision number quoted in the text, as LaTeX macros
    (NUMBERS.md maps each macro to its key in p2b_revision.json / p2b_numbers.json)"""
    M = {}

    def put(name, v, fmt="{:.2f}"):
        x = v if isinstance(v, str) else fmt.format(v)
        if x.startswith(("-", "+", "\\infty")):
            x = "\\ensuremath{" + x + "}"          # proper minus sign in text
        M[name] = x
    ks = N["ref_seeds"]
    put("RefSeeds", str(len(ks["reps"])))
    for K, w in ((3, "three"), (2, "two")):
        e = ks[f"K{K}"]
        put(f"RefRecK{w}", str(e["recorded"])); put(f"RefSeedMeanK{w}", e["seed_mean"], "{:.1f}")
        put(f"RefSeedMinK{w}", str(e["seed_min"])); put(f"RefSeedMaxK{w}", str(e["seed_max"]))
        put(f"RefMeanK{w}", e["mean_all_seeds_per_task"]); put(f"RefMixedK{w}", str(e["tasks_mixed"]))
        put(f"RefAlwaysK{w}", str(e["tasks_always"])); put(f"RefNeverK{w}", str(e["tasks_never"]))
        put(f"RefRankK{w}", str(e["recorded_rank_le"])); put(f"RefPpbK{w}", e["p_le_recorded_poibin"], "{:.2g}")
        put(f"RefCalPredK{w}", e["calib_pred"], "{:.1f}"); put(f"RefCalRealK{w}", str(e["calib_real"]))
        put(f"RefCalNK{w}", str(e["calib_n"])); put(f"RefOwnPostK{w}", e["recorded_own_post"])
        put(f"RefNSeedsK{w}", str(e["n_seeds_per_task"]))
    put("RefMeanPooled", ks["pooled"]["mean"], "{:.3f}")
    put("RefSeedMinPooled", str(min(ks["pooled"]["seed_totals"]))); put("RefSeedMaxPooled", str(max(ks["pooled"]["seed_totals"])))
    put("RefSeedMeanPooled", float(np.mean(ks["pooled"]["seed_totals"])), "{:.1f}")
    put("RefRankPooled", str(ks["pooled"]["recorded_rank_le"])); put("RefPpbPooled", ks["pooled"]["p_le_recorded_poibin"], "{:.1g}")
    put("RefPpbSmPooled", ks["pooled"]["p_le_recorded_poibin_smoothed"], "{:.3f}")
    put("RefRankOfPooled", str(ks["pooled"]["recorded_rank_of"])); put("RefNRunsPooled", str(ks["pooled"]["n_runs"]))
    sz = N["signflip_size"]
    put("SFsize", f'{sz["reps"]:,}'.replace(",", "{,}"))
    put("SFsizeLo", min(sz["raw"]["size05"], sz["smoothed"]["size05"]), "{:.3f}")
    put("SFsizeHi", max(sz["raw"]["size05"], sz["smoothed"]["size05"]), "{:.3f}")
    put("SFsizeOneLo", min(sz["raw"]["size01"], sz["smoothed"]["size01"]), "{:.3f}")
    put("SFsizeOneHi", max(sz["raw"]["size01"], sz["smoothed"]["size01"]), "{:.3f}")
    c = ks["calib_pooled"]
    put("RefCalPred", c["pred"], "{:.1f}"); put("RefCalReal", str(c["real"])); put("RefCalN", str(c["n"])); put("RefCalP", c["p_le"], "{:.2f}")
    put("RefPlaceMed", ks["placement_median_log10"], "{:+.2f}")
    if "ref_crossfit" in N:
        rc = N["ref_crossfit"]
        for K, w in ((3, "three"), (2, "two")):
            put(f"RefPinK{w}", rc[f"K{K}"]["p_in"]); put(f"RefPcfK{w}", rc[f"K{K}"]["p_cf"])
            put(f"RefActK{w}", rc[f"K{K}"]["actual_design_fresh"]); put(f"RefStarK{w}", rc[f"K{K}"]["refstar_realized_mean"], "{:.1f}")
        put("RefPin", rc["pooled"]["p_in"]); put("RefPcf", rc["pooled"]["p_cf"]); put("RefAct", rc["pooled"]["actual_design_fresh"])
        put("RefStar", rc["pooled"]["refstar_realized_mean"], "{:.1f}")
        put("RefMCsdSub", rc["K3"]["mc_sd_sub"]); put("RefMCsdCf", rc["K3"]["mc_sd_cf"])
        put("CFnpart", str(rc["n_part"]))
        if "allruns" in rc:
            a = rc["allruns"]
            put("RefAllN", str(a["n_runs"])); put("RefAllPcf", a["pooled"]); put("RefAllPcfKthree", a["K3"]); put("RefAllPcfKtwo", a["K2"])
            put("RefAllRank", str(a["recorded_rank"]))
            put("RefAllBad", str(a["n_games_inconsistent_posterior"])); put("RefAllPcfCons", a["pooled_consistent_only"])
            put("RefAllLowU", str(a["n_posteriors_lt32_unique"]))
            put("RefAllRunMin", min(a["per_run_pooled"][1:])); put("RefAllRunMax", max(a["per_run_pooled"][1:]))   # the other runs
            put("RefAllRec", a["per_run_pooled"][0]); put("RefStarAll", a["refstar_allruns_realized_mean"], "{:.1f}")
    if "players_crossfit_bias" in N:
        b = N["players_crossfit_bias"]
        put("PlPin", b["p_in"], "{:.3f}"); put("PlPcf", b["p_cf"], "{:.3f}"); put("PlBayesReal", b["bayes_realized"], "{:.3f}")
        put("PlPsub", b["p_sub"], "{:.3f}"); put("PlReal", b["realized"], "{:.3f}"); put("PlLegacy", b["legacy_in_sample_64"], "{:.3f}")
        put("PlMCsd", b["mc_sd_sub"], "{:.3f}"); put("PlN", str(b["n_games"]))
    for nm, tag in (("greedy_multiseed", "G"), ("greedy_recorded", "R"), ("refstar", "S"), ("kg", "KG"), ("best_of_refs_pertask", "Best")):
        v = N.get(f"vs_{nm}")
        if not v:
            continue
        put(f"Vs{tag}Ref", v["ref_mean"], "{:.3f}")
        for k, e in v.items():
            if not isinstance(e, dict):
                continue
            m, cnd = k.split("/")
            base = f"Vs{tag}{MS[m]}{cnd}"
            put(base + "d", e["delta"], "{:+.3f}"); put(base + "p", e["p_holm"], "{:.2g}")
            put(base + "lo", e["ci_plant"][0], "{:+.2f}"); put(base + "hi", e["ci_plant"][1], "{:+.2f}")
            put(base + "slo", e["ci_session"][0], "{:+.2f}"); put(base + "shi", e["ci_session"][1], "{:+.2f}")
            put(base + "dKthree", e["delta_K3"], "{:+.2f}"); put(base + "dKtwo", e["delta_K2"], "{:+.2f}")
            for f_, nm_ in (("p_exch", "pe"), ("p_exch_holm", "peh"), ("p_exch_holm10", "peht"), ("p_holm10", "pht")):
                if f_ in e:
                    put(base + nm_, e[f_], "{:.2g}")
    kg = N.get("kg", {})
    if kg.get("K3"):
        for K, w in ((3, "three"), (2, "two")):
            e = kg[f"K{K}"]
            put(f"KGMeanK{w}", float(np.mean(e["seed_totals"])), "{:.1f}"); put(f"KGSeeds", str(len(e["seed_totals"])))
            put(f"KGMinK{w}", str(min(e["seed_totals"]))); put(f"KGMaxK{w}", str(max(e["seed_totals"])))
            put(f"KGPostK{w}", e["own_post"])
        put("KGPlaceMed", kg["placement_median_log10"], "{:+.2f}"); put("KGHalfDec", 100 * kg["within_half_decade"], "{:.0f}")
        put("KGFirst", f'{kg["first_query"].get("w", kg["first_query"].get("t"))}')
    if "classical" in N:
        put("ClassBestKthree", str(N["classical_best"]["K3"])); put("ClassBestKtwo", str(N["classical_best"]["K2"]))
    g = N["gain_window"]
    put("GWmed", g["median_ratio"]); put("GWlo", g["q25"]); put("GWhi", g["q75"]); put("GWbelowTwo", 100 * g["frac_below_2"], "{:.0f}")
    put("GWn", str(g["n"]))
    fr = sorted(a_hi / a_lo for a_lo, a_hi in g["featured"].values())
    put("GWfeatLo", fr[0]); put("GWfeatHi", fr[-1])
    mf = N["margins_fine"]
    put("MFchanges", str(mf["verdict_changes"])); put("MFpm", mf["max_abs_pm_diff"], "{:.2f}"); put("MFgm", mf["max_abs_gm_diff"], "{:.2f}")
    # split (p2b_numbers.json, written by p2b_figs.py from the cross-fitted records)
    PN = json.load(open(os.path.join(AN, "p2b_numbers.json")))
    if PN.get("split"):
        for k, e in PN["split"].items():
            m, cnd = k.split("/")
            base = f"Sp{MS[m]}{cnd}"
            for f_, nm_ in (("acq_bits", "a"), ("conv_bits", "c")):
                v = e.get(f_)
                put(base + nm_, "\\infty" if v == "inf" or v == math.inf else ("--" if v is None else float(v)), "{:+.2f}")
                if isinstance(v, (int, float)) and math.isfinite(v):
                    put(base + nm_ + "u", abs(float(v)), "{:.2f}")
                ci = e.get(f_ + "_ci")
                if ci:
                    put(base + nm_ + "lo", ci[0], "{:+.2f}"); put(base + nm_ + "hi", ci[1], "{:+.2f}")
            put(base + "pb", e["p_bayes"]); put(base + "ps", e["p_sub"])
        put("SpPref", float(np.mean([e["p_ref"] for e in PN["split"].values()])), "{:.3f}")
        if PN.get("split_recorded"):
            put("SpPrefRec", float(np.mean([e["p_ref"] for e in PN["split_recorded"].values()])), "{:.3f}")
            for k, e in PN["split_recorded"].items():
                m, cnd = k.split("/")
                v = e.get("acq_bits")
                if isinstance(v, (int, float)) and math.isfinite(v):
                    put(f"SpR{MS[m]}{cnd}a", float(v), "{:+.2f}")
                ci = e.get("acq_bits_ci")
                if ci:
                    put(f"SpR{MS[m]}{cnd}alo", ci[0], "{:+.2f}"); put(f"SpR{MS[m]}{cnd}ahi", ci[1], "{:+.2f}")
        put("AcqSource", PN.get("acq_source", ""))
        for cnd in "AB":
            a = PN["acq"].get(f"all/{cnd}")
            if a:
                put(f"AllPb{cnd}", a["acq_post"]); put(f"AllPs{cnd}", a["conv_post"]); put(f"AllS{cnd}", a["s"])
                put(f"AllBayesOnly{cnd}", str(a["bayes_only"])); put(f"AllPlayerOnly{cnd}", str(a["player_only"]))
                put(f"AllMcN{cnd}", a["p_mcnemar"], "{:.1g}")
            for tier, w in (("a", "three"), ("b", "two")):
                t_ = PN["acq"].get(f"tier{tier}/{cnd}")
                if t_:
                    put(f"TierPb{cnd}K{w}", t_["acq_post"])
    lines = ["% generated by exp/p2x/p2b_revision.py -- do not edit"]
    for k, v in sorted(M.items()):
        lines.append(f"\\newcommand{{\\{k}}}{{{v}}}")
    open(os.path.join(PAP, "rev_numbers.tex"), "w").write("\n".join(lines) + "\n")


def PF_featured(games):
    T, _, _ = PF.load()
    out = {}
    for t in ("c03", "c06", "c10"):
        sel = PF.pick_designs(games, t)
        if sel and sel[0][0] == "success":
            out[t] = sel[0][1]
    return out


if __name__ == "__main__":
    main()
