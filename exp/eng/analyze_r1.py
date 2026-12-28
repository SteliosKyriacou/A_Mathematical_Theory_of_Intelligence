#!/usr/bin/env python3
"""Round-1 revision: instance-level inference, posterior-expected loss decomposition, worst-case
information bounds, attainable-control efficiency, and effort per condition for the four
hidden-world engineering families.

Inputs: the per-family analysis outputs (via summary_fig.per_task), exp/eng/out/summary.json,
        logic/out/ai_per_game.csv, fluids/out/player_conversion.json, airfoil/out/ai_analysis.json,
        exp/transcripts/*.jsonl and sessions.json (timing and tokens).
Output: exp/eng/out/r1_analysis.json (+ printed summary). Deterministic (default_rng(2027)).

Unit of analysis. Outcomes are clustered within 16 instances (2 per condition x family); each A
instance played exactly the 10 tasks of one B instance, so instances form 8 matched pairs.
Worst-case information bound. For a budget of K experiments with per-experiment alphabets O_q
(the agent may choose the experiment type adaptively), the revelation factor of any strategy is at
most the maximum over decision-tree paths of prod |O_q|, hence R_max = K * log2 max_q |O_q|
(stopping early cannot increase it); also Lambda <= |supp pi| (Theorem thm:tree and the world-count
bound), so R_max = min(K log2 max_q|O_q|, log2|supp pi|). eta_max = Gamma / R_max (the 'ceiling ratio').
Attainable control. Gamma*_ref = log2(s_ref / s0) with s_ref the success of the information-greedy
reference agent on the same 20 tasks (a lower bound on the attainable optimum s*), and
eps_ref = Gamma / Gamma*_ref; eps_ref > 1 means the agent beat the reference (s* is not known exactly).
"""
import json, os, math, sys, datetime, importlib.util
import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TR = os.path.join(ROOT, 'exp', 'transcripts')
RNG = np.random.default_rng(2027)

spec = importlib.util.spec_from_file_location('summary_fig', os.path.join(HERE, 'summary_fig.py'))
SF = importlib.util.module_from_spec(spec)
spec.loader.exec_module(SF)

PAIRS = {'logic': [('e1', 'e3'), ('e2', 'e4')], 'control': [('h1', 'h3'), ('h2', 'h4')],
         'fluids': [('v1', 'v3'), ('v2', 'v4')], 'airfoil': [('w1', 'w3'), ('w2', 'w4')]}
# worst-case per-experiment alphabets (rules): logic 2; control max(2988 freq, 243 step); fluids 16; airfoil 62
KMAX = {'logic': (16, 2), 'control': (10, 2988), 'fluids': (8, 16), 'airfoil': (6, 62)}
# number of worlds in the prior support (Lambda <= |supp pi|); None = unbounded/continuous or not enumerated
NWORLDS = {'logic': None, 'control': None, 'fluids': 163800, 'airfoil': 225}
# information-greedy reference successes on the 20 official tasks at full budget (summary.json / READMEs)
S_REF = {'logic': 19 / 20, 'control': 20 / 20, 'fluids': 19 / 20, 'airfoil': 14 / 20}


def lg(x):
    return math.log2(x) if x > 0 else float('-inf')


def wall(pid):
    ts = [json.loads(l)['t'] for l in open(os.path.join(TR, pid + '.jsonl'))]
    t0 = datetime.datetime.fromisoformat(ts[0]); t1 = datetime.datetime.fromisoformat(ts[-1])
    return (t1 - t0).total_seconds() / 60


def main():
    pt = SF.per_task()
    summ = json.load(open(os.path.join(HERE, 'out', 'summary.json')))
    s0 = {f: summ['s0'][f]['s0'] for f in summ['s0']}
    meta = json.load(open(os.path.join(TR, 'sessions.json')))['sessions']
    res = {'instances': {}, 'pairs': [], 'families': {}}
    for fam, prs in PAIRS.items():
        for a, b in prs:
            ka = sum(v[0] for v in pt[fam][a].values()); kb = sum(v[0] for v in pt[fam][b].values())
            na = len(pt[fam][a]); nb = len(pt[fam][b])
            assert set(pt[fam][a]) == set(pt[fam][b])
            for p, k, n in ((a, ka, na), (b, kb, nb)):
                m = meta[p]
                res['instances'][p] = {'family': fam, 'arm': m['arm'], 'successes': int(k), 'tasks': n,
                                       'active_minutes': round(wall(p), 1), 'output_tokens': m['output_tokens'],
                                       'tool_calls': m['tool_calls'],
                                       'mean_L_used': float(np.mean([v[1] for v in pt[fam][p].values()]))}
            res['pairs'].append({'family': fam, 'A': a, 'B': b, 'A_succ': int(ka), 'B_succ': int(kb)})
    A = np.array([p['A_succ'] for p in res['pairs']]); Bv = np.array([p['B_succ'] for p in res['pairs']])
    d = Bv - A
    res['instance_level'] = {
        'A_instance_successes': A.tolist(), 'B_instance_successes': Bv.tolist(),
        'sign_test_pairs_B_better': [int((d > 0).sum()), int((d < 0).sum())],
        'sign_test_p_two_sided': float(stats.binomtest(int((d > 0).sum()), int((d != 0).sum())).pvalue),
        'wilcoxon_signed_rank_exact_p': float(stats.wilcoxon(d, method='exact').pvalue) if (d != 0).all() else float(stats.wilcoxon(d[d != 0]).pvalue),
        'mannwhitney_exact_p': float(stats.mannwhitneyu(Bv, A, alternative='two-sided', method='exact').pvalue),
        'paired_t_p': float(stats.ttest_rel(Bv, A).pvalue),
    }
    # excluding airfoil (players lacked the exact simulator the references used)
    keep = np.array([p['family'] != 'airfoil' for p in res['pairs']])
    d2 = d[keep]
    res['instance_level_excl_airfoil'] = {'pairs': int(keep.sum()), 'B_better': int((d2 > 0).sum()),
                                          'sign_test_p_two_sided': float(stats.binomtest(int((d2 > 0).sum()), int((d2 != 0).sum())).pvalue),
                                          'A': f"{int(A[keep].sum())}/{10 * int(keep.sum())}", 'B': f"{int(Bv[keep].sum())}/{10 * int(keep.sum())}"}
    # cluster bootstrap over the 8 instance pairs of the pooled success-rate difference
    idx = RNG.integers(0, len(d), size=(10000, len(d)))
    db = (Bv[idx].sum(1) - A[idx].sum(1)) / (10 * len(d))
    res['instance_level']['pooled_diff'] = float(d.sum() / (10 * len(d)))
    res['instance_level']['pooled_diff_cluster_ci95'] = np.percentile(db, [2.5, 97.5]).tolist()
    # per-family McNemar p (from summary) with Holm
    fams = list(PAIRS)
    ps = [summ['families'][f]['paired']['mcnemar_exact_p'] for f in fams]
    order = sorted(range(4), key=lambda i: ps[i]); adj = [0] * 4; run = 0
    for r, i in enumerate(order):
        run = max(run, min(1, (4 - r) * ps[i])); adj[i] = run
    res['mcnemar_family_holm'] = {f: {'p': ps[i], 'p_holm': adj[i]} for i, f in enumerate(fams)}
    # worst-case R, eta_max, attainable-control efficiency
    for fam in fams:
        K, O = KMAX[fam]
        Rpath = K * math.log2(O)
        Rmax = min(Rpath, math.log2(NWORLDS[fam])) if NWORLDS[fam] else Rpath
        g_ref = lg(S_REF[fam] / s0[fam])
        fr = {'K': K, 'max_alphabet': O, 'R_path_bits': Rpath, 'log2_worlds': math.log2(NWORLDS[fam]) if NWORLDS[fam] else None, 'R_max_bits': Rmax, 's0': s0[fam], 'log2_1_over_s0': -math.log2(s0[fam]),
              's_ref_greedy': S_REF[fam], 'Gamma_star_ref': g_ref, 'conditions': {}}
        for cond in ('A', 'B'):
            c = summ['families'][fam]['conditions'][cond]
            G = c['Gamma']; lo, hi = c['Gamma_ci95']
            fr['conditions'][cond] = {'k': c['k'], 'n': c['n'], 'Gamma': G, 'Gamma_ci95': [lo, hi],
                                      'eta_max': G / Rmax, 'eta_max_ci95': [lo / Rmax, hi / Rmax],
                                      'eta_Lused_old': c['eta'], 'L_used_mean': c['L_used_mean'],
                                      'eps_ref': G / g_ref, 'eps_ref_ci95': [lo / g_ref, hi / g_ref]}
        fr['reference'] = {'Gamma': g_ref, 'eta_max': g_ref / Rmax, 'kappa_ref': g_ref / Rmax}
        res['families'][fam] = fr
    # posterior-expected acquisition / conversion losses (Bayes design given the agent's own data)
    dec = {}
    import csv
    rows = list(csv.DictReader(open(os.path.join(HERE, 'logic', 'out', 'ai_per_game.csv'))))
    dec['logic'] = {p: {'p_bayes': float(np.mean([float(r['post_map']) for r in rows if r['player'] == p])),
                        'p_submitted': float(np.mean([float(r['design_post_prob']) for r in rows if r['player'] == p]))}
                    for p in ('e1', 'e2', 'e3', 'e4')}
    pc = json.load(open(os.path.join(HERE, 'fluids', 'out', 'player_conversion.json')))['rows']
    dec['fluids'] = {p: {'p_bayes': float(np.mean([r['p_post_bayes'] for r in pc if r['player'] == p])),
                         'p_submitted': float(np.mean([r['p_post_submitted'] for r in pc if r['player'] == p]))}
                     for p in sorted({r['player'] for r in pc})}
    af = json.load(open(os.path.join(HERE, 'airfoil', 'out', 'ai_analysis.json')))['per_task']
    dec['airfoil'] = {p: {'p_bayes': float(np.mean([r['p_bayes'] for r in af if r['player'] == p])),
                          'p_submitted': float(np.mean([r['p_post'] for r in af if r['player'] == p]))}
                      for p in sorted({r['player'] for r in af})}
    for fam, dd in dec.items():
        for p, v in dd.items():
            v['acquisition_loss'] = 1 - v['p_bayes']
            v['conversion_loss'] = v['p_bayes'] - v['p_submitted']
    # per condition averages
    decc = {}
    for fam, dd in dec.items():
        for cond, prs in (('A', [a for a, _ in PAIRS[fam]]), ('B', [b for _, b in PAIRS[fam]])):
            have = [p for p in prs if p in dd]
            if have:
                decc.setdefault(fam, {})[cond] = {k: float(np.mean([dd[p][k] for p in have])) for k in ('p_bayes', 'p_submitted', 'acquisition_loss', 'conversion_loss')}
    # the same decomposition in bits: Gamma*_tau = log2(mean p_bayes / s0) estimates the attainable control
    # of the agent's own experiment channel; acquisition loss ~ Gamma*_ref - Gamma*_tau (Gamma*_ref <= Gamma*_K),
    # conversion loss = Gamma*_tau - Gamma; alpha = Gamma*_tau / Gamma*_ref, c = Gamma / Gamma*_tau
    for fam, cc in decc.items():
        g_ref = lg(S_REF[fam] / s0[fam])
        for cond, v in cc.items():
            G = summ['families'][fam]['conditions'][cond]['Gamma']
            gt = lg(v['p_bayes'] / s0[fam])
            v.update({'Gamma_star_tau': gt, 'Gamma': G, 'Gamma_star_ref': g_ref,
                      'acq_loss_bits': g_ref - gt, 'conv_loss_bits': gt - G,
                      'alpha_ref': gt / g_ref, 'conversion_eff': G / gt})
    res['posterior_expected_decomposition'] = {'per_player': dec, 'per_condition': decc,
                                               'control': 'not computed (continuous posterior; only a particle approximation exists)'}
    # effort per condition
    eff = {}
    for fam in fams:
        for cond, prs in (('A', [a for a, _ in PAIRS[fam]]), ('B', [b for _, b in PAIRS[fam]])):
            eff.setdefault(fam, {})[cond] = {'active_minutes': [res['instances'][p]['active_minutes'] for p in prs],
                                             'output_tokens': [res['instances'][p]['output_tokens'] for p in prs],
                                             'mean_L_used': float(np.mean([res['instances'][p]['mean_L_used'] for p in prs]))}
    res['effort'] = eff
    json.dump(res, open(os.path.join(HERE, 'out', 'r1_analysis.json'), 'w'), indent=1)
    print(json.dumps(res['instance_level'])); print(json.dumps(res['instance_level_excl_airfoil']))
    print(json.dumps(res['mcnemar_family_holm']))
    for fam, fr in res['families'].items():
        print(fam, 'Rmax %.2f Gref %.2f etaref %.3f' % (fr['R_max_bits'], fr['Gamma_star_ref'], fr['reference']['eta_max']),
              {c: ('eta_max %.3f eps %.3f [%.2f,%.2f]' % (v['eta_max'], v['eps_ref'], *v['eps_ref_ci95'])) for c, v in fr['conditions'].items()})
    print(json.dumps(decc, indent=0))
    print(json.dumps(eff))


if __name__ == '__main__':
    main()
