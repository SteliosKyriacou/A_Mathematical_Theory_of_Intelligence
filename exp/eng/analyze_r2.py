#!/usr/bin/env python3
"""Cross-family analysis of the pilot (instance-level tests, decomposition, comparison with the references,
cost-normalized efficiency).  Reads only deposited outputs.

Task sets.  Without arguments this reproduces the PILOT analysis from the tracked pilot outputs and writes
exp/eng/out/r2_analysis.json.  For any other evaluation, pass MTI_PAIRS (JSON {family: [[A_id, B_id], ...]}) AND
--set-dir DIR, a per-set directory holding that evaluation's inputs (any subset of: summary.json [required],
r1_analysis.json, effort_r2.json, logic/ai_per_game.csv + logic/ref_tasks.json, fluids/decomp_exact.json,
airfoil/ai_analysis.json + airfoil/tasks.json, each produced for THAT set); the output goes to DIR/r2_analysis.json.
MTI_PAIRS without --set-dir is refused (it would mix new players with the pilot keys and reference outputs), and
--set-dir may not be exp/eng/out.  Families whose inputs are missing are skipped, never filled from the pilot.

1. Instance-level tests: exact sign test (with its attainable floor), Wilcoxon, paired t, t-interval and exact
   sign-flip permutation interval for the mean pair difference (8 pairs; also without airfoil, 6 pairs).
   The Mann-Whitney test ignores the pairing and is no longer reported.
2. Posterior-expected acquisition/conversion split on ONE footing (R1 M2, R3 M4):
     acquisition = log2( pbar_ref / pbar_Bayes,tau ),  conversion = log2( pbar_Bayes,tau / pbar_sub,tau )
   where pbar_ref is the information-greedy reference's own posterior-expected Bayes success on the same 20 tasks,
   pbar_Bayes,tau the arm's (Bayes design given its own transcript) and pbar_sub,tau the posterior success of the
   arm's submitted designs.  The realized-outcome term log2(pbar_sub / s) is reported separately as 'luck', with a
   Poisson-binomial calibration check P(X <= realized | p_sub).  95% CIs: task bootstrap (the 20 tasks resampled
   jointly for reference and arm, 10,000 resamples, seed 2027).  Per-instance values are also given.
     logic     : posterior = tabulated prior (plug-in; logic/out/ai_per_game.csv, logic/out/ref_tasks.json)
     hydraulics: exact, feasibility-conditioned posterior, exact Bayes design (fluids/out/decomp_exact.json)
     airfoil   : exact posterior under the XFOIL table the players did NOT have (airfoil/out/ai_analysis.json);
                 the reference is recomputed here (information-greedy, K = 6, exact table)
3. Comparison of B with the reference (R1 M3): Newcombe hybrid-score 95% interval for s_B - s_ref, with the
   reference's own sampling variability (prior Monte Carlo / pooled calibration where available); task-level,
   ignores clustering within instances.  Non-inferiority at margin 0.10 holds iff the lower bound > -0.10.
4. Cost-normalized efficiency: Gamma per USD (list price) and per wall-minute, per task (out/effort_r2.json).
Output: exp/eng/out/r2_analysis.json
"""
import csv
import json
import math
import os
import sys

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RNG = np.random.default_rng(2027)
NB = 10000
PAIRS = {'logic': [('e1', 'e3'), ('e2', 'e4')], 'control': [('h1', 'h3'), ('h2', 'h4')],
         'fluids': [('v1', 'v3'), ('v2', 'v4')], 'airfoil': [('w1', 'w3'), ('w2', 'w4')]}
PILOT_OUT = os.path.join(HERE, 'out')
SETDIR = None
if '--set-dir' in sys.argv:
    SETDIR = os.path.abspath(sys.argv[sys.argv.index('--set-dir') + 1])
    if SETDIR == PILOT_OUT:
        sys.exit('refusing: --set-dir may not be the tracked pilot output directory exp/eng/out')
if os.environ.get('MTI_PAIRS'):   # generic use: JSON {family: [[A_id, B_id], ...]} for a new evaluation
    if SETDIR is None:
        sys.exit('refusing: MTI_PAIRS (a new evaluation) requires --set-dir DIR with that set\'s own inputs; '
                 'without it the pilot keys and pilot reference outputs would be used')
    PAIRS = {k: [tuple(p) for p in v] for k, v in json.load(open(os.environ['MTI_PAIRS'])).items()}
elif SETDIR is not None:
    sys.exit('--set-dir requires MTI_PAIRS (the player pairs of that evaluation)')


def inp(pilot_rel, set_rel=None):
    """Input path: the pilot file, or the per-set file under --set-dir (None if absent; never the pilot's)."""
    if SETDIR is None:
        return os.path.join(HERE, pilot_rel)
    q = os.path.join(SETDIR, set_rel or os.path.basename(pilot_rel))
    return q if os.path.exists(q) else None


def lg(x):
    return math.log2(x) if x > 0 else float('-inf')


def instance_level(r1):
    A = np.array(r1['instance_level']['A_instance_successes'])
    B = np.array(r1['instance_level']['B_instance_successes'])
    fam = [p['family'] for p in r1['pairs']]

    def block(mask):
        d = (B - A)[mask] / 10.0
        n = len(d)
        t = stats.t.ppf(0.975, n - 1)
        se = d.std(ddof=1) / math.sqrt(n)
        # exact sign-flip permutation distribution of the mean (2^n flips) -> 95% interval by test inversion
        flips = np.array([[1 if (k >> i) & 1 else -1 for i in range(n)] for k in range(2 ** n)])
        grid = np.linspace(-0.2, 1.0, 1201)
        keep = []
        for mu in grid:
            x = d - mu
            obs = abs(x.mean())
            pm = (np.abs((flips * np.abs(x)).mean(1)) >= obs - 1e-12).mean()
            if pm > 0.05:
                keep.append(mu)
        nb = int((d > 0).sum())
        return {'pairs': n, 'B_better': nb, 'A_better': int((d < 0).sum()),
                'sign_test_p': float(stats.binomtest(nb, int((d != 0).sum())).pvalue),
                'sign_test_floor_p': float(2 * 0.5 ** n),
                'wilcoxon_exact_p': float(stats.wilcoxon(d, method='exact').pvalue),
                'paired_t_p': float(stats.ttest_1samp(d, 0).pvalue),
                'mean_diff': float(d.mean()), 't_ci95': [float(d.mean() - t * se), float(d.mean() + t * se)],
                'signflip_ci95': [float(min(keep)), float(max(keep))] if keep else None,
                'A': f"{int(A[mask].sum())}/{10 * n}", 'B': f"{int(B[mask].sum())}/{10 * n}"}
    allm = np.ones(len(A), bool)
    noaf = np.array([f != 'airfoil' for f in fam])
    return {'all_families': block(allm), 'excl_airfoil': block(noaf),
            'note': 'co-primary: all four families and the three families excluding airfoil'}


def poibin_cdf(ps, k):
    """P(X <= k) for X = sum of independent Bernoulli(p_i)."""
    dist = np.zeros(len(ps) + 1)
    dist[0] = 1.0
    for p in ps:
        dist[1:] = dist[1:] * (1 - p) + dist[:-1] * p
        dist[0] *= (1 - p)
    return float(dist[:k + 1].sum())


def split(rows, s0):
    """rows: list of dicts with p_ref, p_bayes, p_sub, s (one per task)."""
    P = {k: np.array([r[k] for r in rows], float) for k in ('p_ref', 'p_bayes', 'p_sub', 's')}

    def terms(ix):
        m = {k: P[k][ix].mean() for k in P}
        return {'acq': lg(m['p_ref'] / m['p_bayes']), 'conv': lg(m['p_bayes'] / m['p_sub']),
                'luck': lg(m['p_sub'] / m['s']) if m['s'] > 0 else float('inf'),
                'total_post': lg(m['p_ref'] / m['p_sub'])}
    n = len(rows)
    point = terms(np.arange(n))
    boot = [terms(RNG.integers(0, n, n)) for _ in range(NB)]
    ci = {k: [float(np.percentile([b[k] for b in boot if np.isfinite(b[k])], q)) for q in (2.5, 97.5)] for k in point}
    m = {k: float(P[k].mean()) for k in P}
    k_real = int(round(P['s'].sum()))
    return {'n_tasks': n, 'means': m, 'Gamma_post_ref': lg(m['p_ref'] / s0), 'Gamma_star_tau_hat': lg(m['p_bayes'] / s0),
            'Gamma_post_sub': lg(m['p_sub'] / s0), 'Gamma_realized': lg(m['s'] / s0) if m['s'] > 0 else None,
            'terms_bits': {k: float(v) for k, v in point.items()}, 'terms_ci95_task_bootstrap': ci,
            'calibration': {'sum_p_sub': float(P['p_sub'].sum()), 'realized': k_real,
                            'P_X_le_realized': poibin_cdf(P['p_sub'], k_real),
                            'P_X_ge_realized': 1 - poibin_cdf(P['p_sub'], k_real - 1) if k_real > 0 else 1.0}}


def logic_rows():
    pg, rt = inp('logic/out/ai_per_game.csv', 'logic/ai_per_game.csv'), inp('logic/out/ref_tasks.json', 'logic/ref_tasks.json')
    if not (pg and rt):
        return None
    rows = list(csv.DictReader(open(pg)))
    ref = {r['task']: r['post_map'] for r in json.load(open(rt))['greedy']['per_task']}
    out = {}
    for r in rows:
        out.setdefault(r['player'], []).append({'task': r['task'], 'p_ref': float(ref[r['task']]), 'p_bayes': float(r['post_map']),
                                                'p_sub': float(r['design_post_prob']), 's': float(r['success'] == 'True')})
    return out


def fluids_rows():
    dp = inp('fluids/out/decomp_exact.json', 'fluids/decomp_exact.json')
    if not dp:
        return None, None
    d = json.load(open(dp))
    ref = {r['task']: r for r in d['greedy_official'] if r['K'] == 8}
    out = {}
    for r in d['players']:
        g = ref[r['task']]
        out.setdefault(r['who'], []).append({'task': r['task'], 'p_ref': g['p_bayes_cond'], 'p_bayes': r['p_bayes_cond'],
                                             'p_sub': r['p_sub_cond'], 's': float(r['success']),
                                             'p_bayes_uncond': r['p_bayes_uncond'], 'p_sub_uncond': r['p_sub_uncond'],
                                             'f_C': r['f_C'], 'routine_round1': r['p_bayes_routine_uncond_round1'],
                                             'bayes_success_on_truth': r['bayes_design_success_on_truth']})
    return out, ref


def airfoil_rows():
    sys.path.insert(0, os.path.join(HERE, 'airfoil'))
    import world as AW   # noqa: E402
    A = AW.world_arrays()
    kp, ap_ = inp('airfoil/secrets/tasks.json', 'airfoil/tasks.json'), inp('airfoil/out/ai_analysis.json', 'airfoil/ai_analysis.json')
    if not (kp and ap_):
        return None, None
    sec = json.load(open(kp))['tasks']
    ref = {}
    for tid, T in sec.items():
        S = AW.success_matrix(T['spec'], A)
        th = T['hidden']['theta_index']
        C = np.arange(AW.NTH)
        ch = AW.info_chooser(A['OBS'])
        for depth in range(6):
            q = ch(C, depth, ())
            C = C[A['OBS'][q, C] == A['OBS'][q, th]]
        d, v = AW.best_design(S, C)
        ref[tid] = {'p_ref': v / len(C), 'ref_success': bool(S[d, th])}
    af = json.load(open(ap_))['per_task']
    out = {}
    for r in af:
        out.setdefault(r['player'], []).append({'task': r['task'], 'p_ref': ref[r['task']]['p_ref'], 'p_bayes': r['p_bayes'],
                                                'p_sub': r['p_post'], 's': float(r['success'])})
    return out, ref


def newcombe(k1, n1, k2, n2, z=1.96):
    def wil(k, n):
        p = k / n
        d = 1 + z * z / n
        c = (p + z * z / (2 * n)) / d
        h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
        return c - h, c + h
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wil(k1, n1)
    l2, u2 = wil(k2, n2)
    d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def main():
    r1p, sp = inp('out/r1_analysis.json', 'r1_analysis.json'), inp('out/summary.json', 'summary.json')
    if not sp:
        sys.exit('summary.json (successes, s0 and Gamma of the set) is required')
    summ = json.load(open(sp))
    s0 = {f: summ['s0'][f]['s0'] for f in summ['s0']}
    res = {'instance_level': instance_level(json.load(open(r1p))) if r1p else None}
    if SETDIR is not None:
        res['task_set_dir'] = SETDIR
    fam_rows = {'logic': logic_rows()}
    fam_rows['fluids'], href = fluids_rows()
    fam_rows['airfoil'], aref = airfoil_rows()
    fam_rows = {k: v for k, v in fam_rows.items() if v is not None and k in PAIRS}
    dec = {}
    for fam, rows in fam_rows.items():
        dec[fam] = {}
        for arm, idx in (('A', 0), ('B', 1)):
            pl = [p[idx] for p in PAIRS[fam]]
            allrows = sorted([dict(r, player=p) for p in pl for r in rows[p]], key=lambda r: r['task'])
            dec[fam][arm] = split(allrows, s0[fam])
            dec[fam][arm]['per_instance'] = {p: {k: float(np.mean([r[k] for r in rows[p]])) for k in ('p_ref', 'p_bayes', 'p_sub', 's')}
                                            for p in pl}
            if fam == 'fluids':
                dec[fam][arm]['unconditioned_round1_style'] = {
                    'p_bayes_uncond_exact': float(np.mean([r['p_bayes_uncond'] for r in allrows])),
                    'p_sub_uncond': float(np.mean([r['p_sub_uncond'] for r in allrows])),
                    'p_bayes_routine_round1': float(np.mean([r['routine_round1'] for r in allrows])),
                    'mean_f_C': float(np.mean([r['f_C'] for r in allrows])),
                    'min_f_C': float(np.min([r['f_C'] for r in allrows])),
                    'exact_bayes_design_successes_on_truth': (int(sum(r['bayes_success_on_truth'] for r in allrows)) if all(r['bayes_success_on_truth'] is not None for r in allrows) else None),
                    'tasks_where_routine_below_submitted': [r['task'] for r in allrows if r['routine_round1'] < r['p_sub_uncond'] - 1e-9]}
    res['decomposition'] = dec
    res['reference_posterior'] = {}
    if href:
        res['reference_posterior'].update({'fluids_greedy_K8_mean_p': float(np.mean([v['p_bayes_cond'] for v in href.values()])),
                                           'fluids_greedy_K8_realized': float(np.mean([v['success'] for v in href.values()]))})
    if aref:
        res['reference_posterior'].update({'airfoil_info_greedy_K6_mean_p': float(np.mean([v['p_ref'] for v in aref.values()])),
                                           'airfoil_info_greedy_K6_realized': float(np.mean([v['ref_success'] for v in aref.values()]))})
    # B versus reference (non-inferiority / no-detectable-difference): reference counts of the PILOT tasks only
    refs = {} if SETDIR is not None else {'logic': (948, 1000, 'greedy, prior Monte Carlo n=1000 (K=16)'),
            'control': (77, 80, 'greedy, 20 official + 60 calibration plants'),
            'fluids': (39 + 19, 40 + 20, 'greedy, 40 calibration + 20 official tasks'),
            'airfoil': (14, 20, 'greedy on the 20 official tasks (exact prior value 0.794 is not comparable: 6 unwinnable)')}
    comp = {}
    for fam, (k2, n2, src) in refs.items():
        c = summ['families'][fam]['conditions']['B']
        d, lo, hi = newcombe(c['k'], c['n'], k2, n2)
        comp[fam] = {'B': f"{c['k']}/{c['n']}", 'ref': f"{k2}/{n2}", 'ref_source': src, 'diff': d, 'ci95': [lo, hi],
                     'noninferior_margin_0.10': lo > -0.10, 'noninferior_margin_0.15': lo > -0.15}
    res['B_vs_reference'] = comp
    # cost-normalized efficiency (pilot; Kapoor et al.): control per USD at list price and per wall-minute, per task
    ep = inp('out/effort_r2.json', 'effort_r2.json')
    eff = json.load(open(ep))['sessions'] if ep else {}
    cne = {}
    for fam, prs in (PAIRS.items() if eff else []):
        for arm, idx in (('A', 0), ('B', 1)):
            pl = [p[idx] for p in prs]
            usd = sum(eff[p]['usd_list_price_lower_bound'] for p in pl) / 20
            mins = sum(eff[p]['wall_minutes'] for p in pl) / 20
            G = summ['families'][fam]['conditions'][arm]['Gamma']
            cne.setdefault(fam, {})[arm] = {'Gamma': G, 'usd_per_task': usd, 'wall_min_per_task': mins,
                                            'bits_per_usd': G / usd if G is not None else None,
                                            'bits_per_wall_min': G / mins if G is not None else None}
    res['cost_normalized'] = cne
    # paired task bootstrap of acquisition - conversion (separate RNG so the intervals above are unchanged)
    rng2 = np.random.default_rng(2028)
    pac = {}
    for fam, rows in fam_rows.items():
        pl = [pp[0] for pp in PAIRS[fam]]
        R = sorted([r for q in pl for r in rows[q]], key=lambda r: r['task'])
        P = {k: np.array([r[k] for r in R], float) for k in ('p_ref', 'p_bayes', 'p_sub')}

        def d(ix):
            return lg(P['p_ref'][ix].mean() / P['p_bayes'][ix].mean()) - lg(P['p_bayes'][ix].mean() / P['p_sub'][ix].mean())
        n = len(R)
        bs = np.array([d(rng2.integers(0, n, n)) for _ in range(NB)])
        bs = bs[np.isfinite(bs)]
        pac[fam] = {'A_acq_minus_conv_bits': float(d(np.arange(n))),
                    'ci95_task_bootstrap': [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                    'frac_resamples_positive': float((bs > 0).mean()),
                    'per_instance_acq_conv': {q: {'acq': lg(np.mean([r['p_ref'] for r in rows[q]]) / np.mean([r['p_bayes'] for r in rows[q]])),
                                                  'conv': lg(np.mean([r['p_bayes'] for r in rows[q]]) / np.mean([r['p_sub'] for r in rows[q]]))}
                                              for q in pl}}
    res['A_acquisition_minus_conversion'] = pac
    json.dump(res, open(os.path.join(SETDIR or PILOT_OUT, 'r2_analysis.json'), 'w'), indent=1)
    print(json.dumps(res['instance_level'], indent=1))
    for fam, dd in dec.items():
        for arm, v in dd.items():
            print(fam, arm, {k: round(x, 3) for k, x in v['means'].items()}, {k: round(x, 2) for k, x in v['terms_bits'].items()},
                  {k: [round(a, 2) for a in x] for k, x in v['terms_ci95_task_bootstrap'].items()}, v['calibration'])
            if 'unconditioned_round1_style' in v:
                print('   ', v['unconditioned_round1_style'])
    print(json.dumps(res['reference_posterior']))
    print(json.dumps(comp, indent=1))
    print(json.dumps(cne, indent=1))


if __name__ == '__main__':
    main()
